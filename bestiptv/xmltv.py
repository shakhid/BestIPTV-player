"""Телепрограмма XMLTV (обычный или сжатый .gz файл) для каналов M3U-плейлиста.

Файл разбирается потоково (iterparse) и в памяти остаются только передачи нужных каналов
в окне «N дней назад — N дней вперёд»: файлы EPG у провайдеров бывают на сотни мегабайт.
Сопоставление каналов: по tvg-id ↔ id канала XMLTV, иначе по названию (tvg-name / имя канала)
↔ display-name без учёта регистра, пробелов, знаков и суффиксов HD/FHD/4K."""
from __future__ import annotations

import datetime as _dt
import gzip
import io
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from .models import Program

MAX_PROGRAMMES = 5_000_000          # защита от «бесконечного» файла


@dataclass
class Wanted:
    epg_id: int
    tvg_id: str
    names: tuple[str, ...]


def norm(s: str) -> str:
    return re.sub(r"[^0-9a-zа-я]+", "", (s or "").lower().replace("ё", "е"))


def norm_short(s: str) -> str:
    return re.sub(r"(fullhd|fhd|uhd|hd|4k|sd|orig|\+\d+)$", "", norm(s))


def parse_time(v: str) -> _dt.datetime | None:
    """«20261021120000 +0300» → aware datetime (без пояса — UTC)."""
    m = re.match(r"^\s*(\d{12})(\d{2})?\s*([+-]\d{4})?", v or "")
    if not m:
        return None
    try:
        t = _dt.datetime.strptime(m.group(1) + (m.group(2) or "00"), "%Y%m%d%H%M%S")
    except ValueError:
        return None
    tz = _dt.timezone.utc
    if m.group(3):
        sign = 1 if m.group(3)[0] == "+" else -1
        tz = _dt.timezone(sign * _dt.timedelta(hours=int(m.group(3)[1:3]), minutes=int(m.group(3)[3:5])))
    return t.replace(tzinfo=tz).astimezone(_dt.timezone.utc)


def open_maybe_gzip(data: bytes) -> io.BufferedIOBase:
    bio = io.BytesIO(data)
    return gzip.GzipFile(fileobj=bio) if data[:2] == b"\x1f\x8b" else bio


def parse(data: bytes, wanted: list[Wanted], back_days: int = 15, fwd_days: int = 15,
          now: _dt.datetime | None = None, catalog: dict[str, str] | None = None,
          matched: dict[int, str] | None = None, desc_limit: int = 2000) -> dict[int, list[Program]]:
    """Вернуть {epg_id: [Program]} для запрошенных каналов. Ошибка формата — ValueError.
    catalog (если передан) — заполняется всеми каналами файла: {id: первое display-name};
    matched — {epg_id: id канала XMLTV} для сопоставленных каналов (даже без передач)."""
    now = now or _dt.datetime.now(_dt.timezone.utc)
    lo, hi = now - _dt.timedelta(days=back_days), now + _dt.timedelta(days=fwd_days)
    by_id: dict[str, list[int]] = {}
    for w in wanted:
        if w.tvg_id:
            by_id.setdefault(w.tvg_id.lower(), []).append(w.epg_id)
    xml_names: dict[str, str] = {}           # нормализованное display-name → id канала XMLTV
    xml_ids: set[str] = set()
    route: dict[str, list[int]] | None = None
    out: dict[int, list[Program]] = {}
    count = 0

    def build_route() -> dict[str, list[int]]:
        r: dict[str, list[int]] = {}
        lower_ids = {x.lower(): x for x in xml_ids}
        for w in wanted:
            target = lower_ids.get(w.tvg_id.lower()) if w.tvg_id else None
            if target is None:
                for name in w.names:
                    target = xml_names.get(norm(name)) or xml_names.get(norm_short(name)) \
                        or lower_ids.get(name.lower())
                    if target:
                        break
            if target is not None:
                r.setdefault(target, []).append(w.epg_id)
        return r

    n_el = 0
    try:
        root = None
        for event, el in ET.iterparse(open_maybe_gzip(data), events=("start", "end")):
            if event == "start":
                if root is None:
                    root = el
                continue
            tag = el.tag
            n_el += 1
            if n_el % 100 == 0:
                time.sleep(0)                    # отдать GIL окну программы (разбор идёт в фоне)
            if tag == "channel":
                cid = el.get("id") or ""
                if cid:
                    xml_ids.add(cid)
                    if catalog is not None and cid not in catalog:
                        catalog[cid] = (el.findtext("display-name") or cid).strip()
                    for dn in el.findall("display-name"):
                        for key in (norm(dn.text or ""), norm_short(dn.text or "")):
                            if key:
                                xml_names.setdefault(key, cid)
                el.clear()
            elif tag == "programme":
                count += 1
                if count > MAX_PROGRAMMES:
                    break
                if route is None:
                    route = build_route()
                    if matched is not None:
                        for xid, eids in route.items():
                            for eid in eids:
                                matched[eid] = xid
                targets = route.get(el.get("channel") or "")
                if targets:
                    start, stop = parse_time(el.get("start", "")), parse_time(el.get("stop", ""))
                    if start and stop and stop > start and stop >= lo and start <= hi:
                        title = (el.findtext("title") or "").strip()
                        desc = (el.findtext("desc") or "").strip()
                        p = Program(title=title[:300], desc=desc[:desc_limit], start=start, stop=stop)
                        for eid in targets:
                            out.setdefault(eid, []).append(p)
                el.clear()
                if root is not None and count % 2000 == 0:
                    root.clear()
    except (ET.ParseError, EOFError, OSError, gzip.BadGzipFile) as e:
        if not out:
            raise ValueError(str(e)) from e
    if route is None and matched is not None:           # в файле нет ни одной передачи
        for xid, eids in build_route().items():
            for eid in eids:
                matched[eid] = xid
    for lst in out.values():
        lst.sort(key=lambda p: p.start)
    return out


# --------------------------------------------------------------------------- быстрый разбор
# Тот же результат, что parse(), но без построения дерева XML: файл (обычный или .gz) читается
# кусками, каналы и передачи находятся регулярными выражениями (работают в C), разбираются только
# передачи нужных каналов. Для файла 700 МБ (4000 каналов) — в 3–4 раза быстрее parse(), память —
# кусок файла, а не весь файл. Если формат не тот (другая кодировка, нет ни одного канала и
# передачи) — ValueError, и вызывающий берёт обычный parse().
_CHANNEL_RE = re.compile(rb"<channel\b([^>]*)>(.*?)</channel>", re.S)
_PROG_OPEN_RE = re.compile(rb"<programme\b([^>]*)>")
_ATTR_RE = re.compile(rb"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_DN_RE = re.compile(rb"<display-name\b[^>]*>(.*?)</display-name>", re.S)
_TITLE_RE = re.compile(rb"<title\b[^>]*>(.*?)</title>", re.S)
_DESC_RE = re.compile(rb"<desc\b[^>]*>(.*?)</desc>", re.S)
_ENC_RE = re.compile(rb"""<\?xml[^>]*encoding\s*=\s*["']([\w.-]+)["']""", re.I)
CHUNK = 32 * 1024 * 1024


def _attrs(raw: bytes) -> dict[str, str]:
    return {m.group(1).decode("ascii", "replace"): (m.group(2) if m.group(2) is not None else m.group(3) or b"")
            .decode("utf-8", "replace") for m in _ATTR_RE.finditer(raw)}


def _text(raw: bytes | None) -> str:
    if not raw:
        return ""
    t = raw.decode("utf-8", "replace").strip()
    if t.startswith("<![CDATA[") and t.endswith("]]>"):
        return t[9:-3].strip()
    if "&" in t:
        import html
        t = html.unescape(t).strip()
    return t


_TZ: dict[bytes, _dt.timezone] = {}
_UTC = _dt.timezone.utc


def _fast_time(v: bytes) -> _dt.datetime | None:
    """«20261021120000 +0300» → aware datetime в UTC (как parse_time, но без strptime — быстрее)."""
    v = v.strip()
    try:
        t = _dt.datetime(int(v[0:4]), int(v[4:6]), int(v[6:8]), int(v[8:10]), int(v[10:12]),
                         int(v[12:14]) if v[12:14].isdigit() else 0)
    except (ValueError, IndexError):
        return parse_time(v.decode("ascii", "replace"))
    off = v[14:].strip()[:5]
    if not off:
        return t.replace(tzinfo=_UTC)
    tz = _TZ.get(off)
    if tz is None:
        try:
            sign = 1 if off[:1] == b"+" else -1
            tz = _dt.timezone(sign * _dt.timedelta(hours=int(off[1:3]), minutes=int(off[3:5])))
        except ValueError:
            return parse_time(v.decode("ascii", "replace"))
        _TZ[off] = tz
    return t.replace(tzinfo=tz).astimezone(_UTC)


def _attr(raw: bytes, name: bytes) -> bytes | None:
    i = raw.find(name + b'="')
    if i < 0:
        return None
    j = raw.find(b'"', i + len(name) + 2)
    return raw[i + len(name) + 2:j] if j >= 0 else None


def parse_fast(data: bytes, wanted: list[Wanted], back_days: int = 15, fwd_days: int = 15,
               now: _dt.datetime | None = None, catalog: dict[str, str] | None = None,
               matched: dict[int, str] | None = None, desc_limit: int = 2000) -> dict[int, list[Program]]:
    import time as _time
    now = now or _dt.datetime.now(_dt.timezone.utc)
    lo, hi = now - _dt.timedelta(days=back_days), now + _dt.timedelta(days=fwd_days)
    src = open_maybe_gzip(data)
    head = src.read(4096)
    m = _ENC_RE.search(head)
    if m and m.group(1).lower().replace(b"_", b"-") not in (b"utf-8", b"utf8", b"us-ascii", b"ascii"):
        raise ValueError("encoding")                 # не UTF-8 — пусть разбирает обычный парсер
    xml_names: dict[str, str] = {}
    xml_ids: set[str] = set()
    route: dict[str, list[int]] | None = None
    out: dict[int, list[Program]] = {}
    seen_prog = 0

    def build_route() -> dict[str, list[int]]:
        r: dict[str, list[int]] = {}
        lower_ids = {x.lower(): x for x in xml_ids}
        for w in wanted:
            target = lower_ids.get(w.tvg_id.lower()) if w.tvg_id else None
            if target is None:
                for name in w.names:
                    target = xml_names.get(norm(name)) or xml_names.get(norm_short(name)) \
                        or lower_ids.get(name.lower())
                    if target:
                        break
            if target is not None:
                r.setdefault(target, []).append(w.epg_id)
        return r

    def channels(seg: bytes):
        for cm in _CHANNEL_RE.finditer(seg):
            cid = _attrs(cm.group(1)).get("id", "")
            if not cid:
                continue
            xml_ids.add(cid)
            names = [_text(x) for x in _DN_RE.findall(cm.group(2))]
            if catalog is not None and cid not in catalog:
                catalog[cid] = (names[0] if names else cid)
            for n in names:
                for key in (norm(n), norm_short(n)):
                    if key:
                        xml_names.setdefault(key, cid)

    def programmes(seg: bytes):
        nonlocal route, seen_prog
        pos = 0
        while True:
            pm = _PROG_OPEN_RE.search(seg, pos)
            if pm is None:
                return
            seen_prog += 1
            if seen_prog % 5000 == 0:
                _time.sleep(0)                       # разбор идёт в фоне — дать поработать окну
            if route is None:
                route = build_route()
                if matched is not None:
                    for xid, eids in route.items():
                        for eid in eids:
                            matched[eid] = xid
            raw = pm.group(1)
            i = raw.find(b'channel="')
            if i >= 0:
                j = raw.find(b'"', i + 9)
                cid = raw[i + 9:j].decode("utf-8", "replace")
            else:
                cid = _attrs(raw).get("channel", "")
            end = seg.find(b"</programme>", pm.end())
            if end < 0 or raw.rstrip().endswith(b"/"):
                pos = pm.end()
                continue
            pos = end + 12
            targets = route.get(cid)
            if not targets:
                continue
            sa, so = _attr(raw, b"start"), _attr(raw, b"stop")
            if sa is None or so is None:
                a = _attrs(raw)
                start, stop = parse_time(a.get("start", "")), parse_time(a.get("stop", ""))
            else:
                start, stop = _fast_time(sa), _fast_time(so)
            if not (start and stop and stop > start and stop >= lo and start <= hi):
                continue
            body = seg[pm.end():end]
            t = _TITLE_RE.search(body)
            d = _DESC_RE.search(body)
            p = Program(title=_text(t.group(1) if t else b"")[:300], desc=_text(d.group(1) if d else b"")[:desc_limit],
                        start=start, stop=stop)
            for eid in targets:
                out.setdefault(eid, []).append(p)

    def process(seg: bytes):
        if b"<channel" in seg:
            channels(seg)
        programmes(seg)

    buf = head
    try:
        while True:
            chunk = src.read(CHUNK)
            if chunk:
                buf += chunk
            cut = max(buf.rfind(b"</programme>") + 12, buf.rfind(b"</channel>") + 10)
            if not chunk:
                process(buf)
                break
            if cut > 12:
                process(buf[:cut])
                buf = buf[cut:]
    except (EOFError, OSError, gzip.BadGzipFile, zlib_error()) as e:
        if not out:
            raise ValueError(str(e)) from e
    if not xml_ids and not seen_prog:
        raise ValueError("no channels")
    if route is None and matched is not None:
        for xid, eids in build_route().items():
            for eid in eids:
                matched[eid] = xid
    for lst in out.values():
        lst.sort(key=lambda p: p.start)
    return out


def zlib_error():
    import zlib
    return zlib.error
