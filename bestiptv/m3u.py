"""Плейлисты M3U/M3U8: разбор и архив (catchup).

Поддерживается то, что встречается у IPTV-провайдеров:
  #EXTM3U url-tvg="…" x-tvg-url="…" catchup="…" catchup-source="…" catchup-days="…"
  #EXTINF:-1 tvg-id="…" tvg-name="…" tvg-logo="…" group-title="…" catchup="…" catchup-days="…"
             catchup-source="…" tvg-rec="…",Название
  #EXTGRP:Группа
  http://…/stream.m3u8

Архив: shift (…?utc=&lutc=), flussonic (…/index-<utc>-<dur>.m3u8,
…/timeshift_abs-<utc>.ts), xc (Xtream Codes …/timeshift/…), append (ссылка + шаблон),
default (шаблон целиком). Шаблоны — в стиле Kodi/TiviMate: {utc}, ${start}, {lutc}, ${end},
{duration}, {offset}, {Y}{m}{d}{H}{M}{S}, ${(b)yyyy}…${(e)ss}, {duration:60} и т. п.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import re
import time
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from .models import IMAGE_SCHEMES, Channel, _int_or_zero, is_safe_url
from .i18n import tr

MAX_CHANNELS = 50_000
DEFAULT_CATCHUP_DAYS = 7
CATCHUP_TYPES = {"shift", "flussonic", "flussonic-hls", "flussonic-ts", "fs", "xc", "append", "default"}
ADULT_GROUP = re.compile(r"(18\+|xxx|adult|взросл|эрот|для взрослых)", re.I)
_ATTR = re.compile(r'([A-Za-z0-9_-]+)\s*=\s*"([^"]*)"')
_ATTR_BARE = re.compile(r"([A-Za-z0-9_-]+)\s*=\s*([^\s\",]+)")


class PlaylistError(Exception):
    """Понятная пользователю ошибка загрузки/разбора плейлиста."""


@dataclass
class M3UChannel(Channel):
    tvg_id: str = ""
    tvg_name: str = ""
    group_title: str = ""
    catchup: str = ""            # тип архива ("" — нет архива)
    catchup_source: str = ""
    archive_days: int = 0

    def archive_url(self, start_ts: int, now_ts: int | None = None) -> str:
        url = catchup_url(self.href, self.catchup, self.catchup_source, int(start_ts),
                          int(now_ts or time.time()))
        return url if is_safe_url(url) else ""


@dataclass
class ParsedPlaylist:
    channels: list[M3UChannel] = field(default_factory=list)
    groups: list[str] = field(default_factory=list)          # в порядке появления
    epg_urls: list[str] = field(default_factory=list)        # из url-tvg / x-tvg-url
    have_archive: bool = False


# --------------------------------------------------------------------------- разбор
def _attrs(text: str) -> dict[str, str]:
    d = {k.lower(): v.strip() for k, v in _ATTR.findall(text)}
    for k, v in _ATTR_BARE.findall(_ATTR.sub(" ", text)):
        d.setdefault(k.lower(), v.strip())
    return d


def _split_extinf(line: str) -> tuple[dict[str, str], str]:
    """«#EXTINF:-1 a="x, y",Название» → ({a: "x, y"}, "Название") — запятая внутри кавычек не делит."""
    body = line.split(":", 1)[1] if ":" in line else ""
    quoted = False
    for i, ch in enumerate(body):
        if ch == '"':
            quoted = not quoted
        elif ch == "," and not quoted:
            return _attrs(body[:i]), body[i + 1:].strip()
    return _attrs(body), ""


def decode(data: bytes) -> str:
    if b"\x00" in data[:4096]:
        raise PlaylistError(tr("Это не плейлист M3U (двоичный файл)"))
    for enc in ("utf-8-sig", "cp1251", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _days(v: str) -> int:
    try:
        return max(0, min(365, int(float(v))))
    except (TypeError, ValueError):
        return 0


def _stable_id(name: str, tvg_id: str, url: str) -> str:
    """Идентификатор канала, устойчивый к обновлению плейлиста (для избранного и истории):
    по tvg-id, иначе по названию; ссылки часто содержат меняющийся токен — их не берём."""
    key = tvg_id or name or url
    return hashlib.sha1(key.encode("utf-8", "replace")).hexdigest()[:12]


def parse(text: str, playlist_id: str = "m3u") -> ParsedPlaylist:
    lines = [ln.strip() for ln in text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    lines = [ln for ln in lines if ln]
    if not lines:
        raise PlaylistError(tr("Плейлист пуст"))
    res = ParsedPlaylist()
    head: dict[str, str] = {}
    if lines[0].upper().startswith("#EXTM3U"):
        head = _attrs(lines[0][7:])
        for key in ("url-tvg", "x-tvg-url", "tvg-url"):
            for u in head.get(key, "").split(","):
                u = u.strip()
                if u and is_safe_url(u, {"http", "https"}) and u not in res.epg_urls:
                    res.epg_urls.append(u)
    elif not any(ln.upper().startswith("#EXTINF") for ln in lines[:50]) and \
            not any(is_safe_url(ln) for ln in lines[:50]):
        raise PlaylistError(tr("Это не плейлист M3U"))

    pending: dict | None = None
    group_hint = ""
    seen: dict[str, int] = {}
    skipped = 0
    for ln in lines:
        up = ln.upper()
        if up.startswith("#EXTINF"):
            attrs, title = _split_extinf(ln)
            pending = {"attrs": attrs, "title": title}
            continue
        if up.startswith("#EXTGRP:"):
            group_hint = ln.split(":", 1)[1].strip()
            continue
        if ln.startswith("#"):
            continue
        url = ln
        info = pending or {"attrs": {}, "title": ""}
        pending = None
        if not is_safe_url(url):
            skipped += 1
            group_hint = ""
            continue
        a = info["attrs"]
        name = (info["title"] or a.get("tvg-name") or "").strip() or _name_from_url(url)
        group = (a.get("group-title") or group_hint or "").strip() or tr("Без группы")
        group_hint = ""
        tvg_id = a.get("tvg-id", "").strip()
        logo = a.get("tvg-logo", "").strip()
        catchup = (a.get("catchup") or a.get("catchup-type") or head.get("catchup") or "").strip().lower()
        source = a.get("catchup-source") or head.get("catchup-source") or ""
        rec = _days(a.get("tvg-rec") or "")
        days = _days(a.get("catchup-days") or a.get("timeshift") or "") or rec or _days(head.get("catchup-days") or "")
        if not catchup and source:
            catchup = "default"
        if not catchup and rec:
            catchup = "shift"                     # tvg-rec — архив в формате ?utc=&lutc=
        if catchup not in CATCHUP_TYPES or (catchup in ("append", "default") and not source):
            catchup = ""
        if catchup:
            days = days or rec or DEFAULT_CATCHUP_DAYS
        cid = _stable_id(name, tvg_id, url)
        n = seen.get(cid, 0)
        seen[cid] = n + 1
        if n:
            cid = f"{cid}-{n}"
        if group not in res.groups:
            res.groups.append(group)
        res.channels.append(M3UChannel(
            id=cid, name=name[:200], href=url, group_id=group, epg_id=0,
            pict=logo if is_safe_url(logo, IMAGE_SCHEMES) else "",
            adult=bool(ADULT_GROUP.search(group)) or a.get("adult", "") in ("1", "true"),
            playlist_id=playlist_id, have_archive=bool(catchup),
            tvg_id=tvg_id, tvg_name=a.get("tvg-name", "").strip(), group_title=group,
            catchup=catchup, catchup_source=source, archive_days=days if catchup else 0,
            number=_int_or_zero(a.get("tvg-chno") or a.get("channel-number") or a.get("tvg-num"))))
        if len(res.channels) >= MAX_CHANNELS:
            break
    if not res.channels:
        raise PlaylistError(tr("В плейлисте нет каналов") if not skipped else
                            tr("В плейлисте нет каналов с поддерживаемыми ссылками"))
    res.have_archive = any(c.have_archive for c in res.channels)
    return res


def _name_from_url(url: str) -> str:
    path = urlsplit(url).path.rstrip("/")
    base = path.rsplit("/", 1)[-1] if path else ""
    return base.rsplit(".", 1)[0] or urlsplit(url).netloc or url[:60]


# --------------------------------------------------------------------------- архив
def _fill(template: str, start: int, now: int) -> str:
    """Подставить время в шаблон catchup-source."""
    dur = max(60, now - start)
    end = start + dur
    b = _dt.datetime.fromtimestamp(start, _dt.timezone.utc)
    e = _dt.datetime.fromtimestamp(end, _dt.timezone.utc)
    nw = _dt.datetime.fromtimestamp(now, _dt.timezone.utc)

    def fmt_parts(t: _dt.datetime, spec: str) -> str:
        for a, b_ in (("yyyy", "%Y"), ("MM", "%m"), ("dd", "%d"), ("HH", "%H"), ("mm", "%M"), ("ss", "%S")):
            spec = spec.replace(a, b_)
        return t.strftime(spec)

    s = template
    # ${(b)yyyy-MM-dd…}, ${(e)…}, ${(n)…}: части времени начала / конца / сейчас
    s = re.sub(r"\$\{\((b|e|n)\)([^}]*)\}",
               lambda m: fmt_parts({"b": b, "e": e, "n": nw}[m.group(1)], m.group(2)), s)
    # {utc:Y-m-d…} — время начала в заданном виде
    s = re.sub(r"\{(utc|start|lutc|utcend|end):([^}]*)\}",
               lambda m: ({"utc": b, "start": b, "lutc": nw, "utcend": e, "end": e}[m.group(1)])
               .strftime("".join("%" + ch if ch.isalpha() else ch for ch in m.group(2))), s)
    # {duration:60}, ${offset:60} — с делителем
    s = re.sub(r"\$?\{(duration|offset):(\d+)\}",
               lambda m: str((dur if m.group(1) == "duration" else now - start) // max(1, int(m.group(2)))), s)
    values = {"utc": start, "start": start, "timestamp": start, "lutc": now, "now": now,
              "utcend": end, "end": end, "duration": dur, "offset": now - start}
    s = re.sub(r"\$?\{(utc|start|timestamp|lutc|now|utcend|end|duration|offset)\}",
               lambda m: str(values[m.group(1)]), s)
    for k, v in (("Y", "%Y"), ("m", "%m"), ("d", "%d"), ("H", "%H"), ("M", "%M"), ("S", "%S")):
        s = s.replace("{" + k + "}", b.strftime(v))
    return s


def catchup_url(href: str, kind: str, source: str, start: int, now: int) -> str:
    if not kind:
        return ""
    if kind == "shift":
        sep = "&" if "?" in href else "?"
        return f"{href}{sep}utc={start}&lutc={now}"
    if kind == "append":
        return href + _fill(source, start, now)
    if kind == "default":
        return _fill(source, start, now)
    if kind == "xc":
        return _xc(href, start, now)
    return _flussonic(href, kind, start, now)


def _flussonic(href: str, kind: str, start: int, now: int) -> str:
    """Flussonic: …/chan/index.m3u8 → …/chan/index-<utc>-<dur>.m3u8, …/chan/mpegts → …/chan/timeshift_abs-<utc>.ts"""
    dur = max(60, now - start)
    p = urlsplit(href)
    q = f"?{p.query}" if p.query else ""
    path = p.path
    base = f"{p.scheme}://{p.netloc}"
    m = re.match(r"^(.*)/([^/]+)\.m3u8$", path)
    if m and kind != "flussonic-ts":
        return f"{base}{m.group(1)}/{m.group(2)}-{start}-{dur}.m3u8{q}"
    m = re.match(r"^(.*?)/(?:mpegts|[^/]+\.ts)$", path)
    if m:
        return f"{base}{m.group(1)}/timeshift_abs-{start}.ts{q}"
    if kind in ("flussonic-ts", "fs"):
        return f"{base}{path.rstrip('/')}/timeshift_abs-{start}.ts{q}"
    return f"{base}{path.rstrip('/')}/index-{start}-{dur}.m3u8{q}"


def _xc(href: str, start: int, now: int) -> str:
    """Xtream Codes: http://host/[live/]user/pass/123.ts → http://host/timeshift/user/pass/<мин>/<Y-m-d:H-M>/123.ts"""
    p = urlsplit(href)
    parts = [x for x in p.path.split("/") if x]
    if parts and parts[0] == "live":
        parts = parts[1:]
    if len(parts) < 3:
        return ""
    user, pw, last = parts[-3], parts[-2], parts[-1]
    sid, _, ext = last.partition(".")
    minutes = max(1, (now - start) // 60)
    t = _dt.datetime.fromtimestamp(start, _dt.timezone.utc).strftime("%Y-%m-%d:%H-%M")
    return f"{p.scheme}://{p.netloc}/timeshift/{user}/{pw}/{minutes}/{t}/{sid}.{ext or 'ts'}"
