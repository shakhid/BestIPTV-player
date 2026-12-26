"""Сторонний EPG (XMLTV) — дополняет программу из плейлиста.

Главная программа — из XMLTV, указанного в плейлисте (url-tvg) или у источника. Сторонний EPG
используется для каналов, у которых такой программы нет: у канала нет EPG в плейлисте (epg_id = 0),
программа пуста, одни заглушки («EPG not found», «N/A») или ошибка загрузки.

- Источники — ссылки или файлы XMLTV (.xml / .xml.gz). Канал берёт программу из источника с самым
  длинным архивом (передачи дальше всего в прошлое); поровну — из того, что выше в списке.
- Программа плейлиста и сторонняя сравниваются так же (archive_start): у сторонней архив длиннее
  (на час и больше) — канал берёт её, иначе программу плейлиста; дыры заполняются другой (fill_gaps).
- Скачанное кэшируется (папка epg, файлы ext_*.xmltv), обновляется раз в 12 ч (настройка
  ext_epg_refresh: 6 ч, 12 ч, день, 2 дня).
- Сопоставление каналов — по названию (без регистра, пробелов, знаков, приписок HD/FHD/4K/+2), как
  у M3U; несовпавшие можно сопоставить вручную (ext_epg_map: имя канала → источник|канал XMLTV,
  «-» — не использовать). Ключ — нормализованное имя канала: одно сопоставление на все группы и
  плейлисты, где канал с таким названием есть.
- Каналам без EPG в плейлисте (epg_id = 0) выдаётся свой номер ≥ EXT_BASE — по нему программа
  берётся только из стороннего EPG.

Разбор файла — в фоновом потоке (файлы бывают на сотни МБ), в памяти — только передачи каналов
текущего плейлиста в окне «дней назад — дней вперёд» из настроек."""
from __future__ import annotations

import re

import datetime as _dt
import hashlib
import secrets
import threading
import time
import zlib

from . import xmltv
from .models import Program, drop_placeholders
from .i18n import tr

EXT_BASE = 1_900_000_000          # номера EPG «только сторонний» (у плейлиста таких нет)
MAX_AGE = 12 * 3600               # скачанный файл обновляется раз в 12 ч (по умолчанию)
EPG_REFRESH = {"6h": 6 * 3600, "12h": 12 * 3600, "1d": 24 * 3600, "2d": 2 * 24 * 3600}
DESC_LIMIT = 400                  # описание передачи в памяти — не длиннее (файлы огромные)
SNAPSHOT = "ext_snapshot.json.gz"  # результат разбора: при запуске — сразу, без разбора файла заново
KINDS = ("url", "file")


def valid_ext_source(x) -> bool:
    return isinstance(x, dict) and x.get("kind") in KINDS and isinstance(x.get("location"), str) \
        and 0 < len(x["location"]) <= 4096 and isinstance(x.get("id"), str) and 0 < len(x["id"]) <= 40


def new_source(kind: str, location: str) -> dict:
    return {"id": "x" + secrets.token_hex(4), "kind": kind, "location": location.strip()}


DEFAULTS_FILE = "default_epg.txt"   # кладёт установщик (галочка «Добавить рекомендуемые EPG»): по ссылке в строке


def seed_defaults(settings, folder=None) -> int:
    """Установщик положил рядом с программой default_epg.txt — добавить его ссылки в сторонний EPG.
    Один раз на каждую установку с галочкой (метка — время файла); ссылки, что уже есть, не дублируются;
    удалённые пользователем вернутся только при новой установке с галочкой. Возвращает число добавленных."""
    import sys
    from pathlib import Path
    try:
        base = Path(folder) if folder else (Path(sys.executable).parent if getattr(sys, "frozen", False) else None)
        f = base / DEFAULTS_FILE if base else None
        if not f or not f.is_file():
            return 0
        stamp = f.stat().st_mtime_ns
        if settings["ext_epg_stamp"] == stamp:
            return 0
        urls = [ln.strip() for ln in f.read_text("utf-8-sig").splitlines()]
    except (OSError, ValueError):
        return 0
    cur = list(settings["ext_epg"])
    have = {x["location"].rstrip("/").lower() for x in cur if x.get("kind") == "url"}
    added = 0
    for u in urls:
        off = u.lower().startswith("off ")              # «off <ссылка>» — добавить выключенным (галочка снята)
        if off:
            u = u[4:].strip()
        if not u or u.startswith("#") or not u.lower().startswith(("http://", "https://")) or len(u) > 2000:
            continue
        if u.rstrip("/").lower() in have or len(cur) >= 10:
            continue
        src = new_source("url", u)
        if off:
            src["off"] = True
        cur.append(src)
        have.add(u.rstrip("/").lower())
        added += 1
    settings["ext_epg"] = cur
    settings["ext_epg_stamp"] = stamp
    try:
        settings.save()
    except Exception:
        pass
    return added


# Дополнительные источники: у всех (и у старых установок) появляются один раз, выключенными — включить
# можно галочкой в «Настройки → Сторонний EPG». Удалённый пользователем не возвращается.
EXTRA_OFF = ("http://epg.it999.ru/edem.xml.gz", "https://epgx.net/epg.xml.gz")
# Раньше предлагались, теперь убраны из программы: у старых установок удаляются из списка один раз.
RETIRED = ("http://epg.it999.ru/ru2.xml.gz",)


def drop_retired(settings, retired=RETIRED) -> int:
    """Убрать из списка источники RETIRED, которые добавила сама программа (они есть в ext_epg_offered).
    Добавленный потом вручную остаётся. Возвращает число удалённых."""
    gone = [u for u in settings["ext_epg_offered"] if u in retired]
    if not gone:
        return 0
    urls = {u.rstrip("/").lower() for u in gone}
    cur = list(settings["ext_epg"])
    ids = [x["id"] for x in cur if x.get("kind") == "url" and x["location"].rstrip("/").lower() in urls]
    settings["ext_epg"] = [x for x in cur if x["id"] not in ids]
    settings["ext_epg_map"] = {k: v for k, v in settings["ext_epg_map"].items() if v.split("|", 1)[0] not in ids}
    settings["ext_epg_offered"] = [u for u in settings["ext_epg_offered"] if u not in gone]
    try:
        settings.save()
    except Exception:
        pass
    return len(ids)


def seed_extras(settings, extras=EXTRA_OFF) -> int:
    """Добавить в конец списка выключенными источники EXTRA_OFF, которых ещё не предлагали.
    Возвращает число добавленных."""
    offered = [x for x in settings["ext_epg_offered"] if isinstance(x, str)]
    cur = list(settings["ext_epg"])
    have = {x["location"].rstrip("/").lower() for x in cur if x.get("kind") == "url"}
    added = 0
    for u in extras:
        if u in offered:
            continue
        offered.append(u)
        if u.rstrip("/").lower() in have or len(cur) >= 10:
            continue
        src = new_source("url", u)
        src["off"] = True
        cur.append(src)
        added += 1
    if offered != list(settings["ext_epg_offered"]):
        settings["ext_epg"] = cur
        settings["ext_epg_offered"] = offered
        try:
            settings.save()
        except Exception:
            pass
    return added


def key_of(name: str) -> str:
    """Ключ канала для сопоставления (одно на все группы с тем же названием)."""
    return xmltv.norm(name)


def _mark(p: Program) -> Program:
    p.ext = True
    return p


def fill_gaps(primary: list[Program], alt: list[Program], slack: float = 60.0) -> list[Program]:
    """Программа плейлиста с дырами (обрывается раньше, чем «сейчас», или пропущены часы): её передачи
    остаются как есть, а в пустые промежутки добавляются передачи стороннего EPG — те, что не
    пересекаются с передачами плейлиста (допуск slack секунд на расхождение часов)."""
    if not primary:
        return list(alt)
    spans = sorted((p.start_ts, p.stop_ts) for p in primary)
    out = list(primary)
    for p in alt:
        a, b = p.start_ts + slack, p.stop_ts - slack
        if not any(x < b and y > a for x, y in spans):
            out.append(p)
    out.sort(key=lambda p: p.start)
    return out


ARCHIVE_TIE = 3600                 # архив длиннее меньше чем на час — «поровну» (берётся программа плейлиста)


def archive_start(progs: list[Program], lo: float = 0.0, now: float | None = None) -> float:
    """Самое раннее начало прошедших передач (не раньше lo); нет прошедших — «сейчас»."""
    now = time.time() if now is None else now
    past = [p.start_ts for p in progs or () if p.start_ts < now]
    return max(min(past), lo) if past else now


def window_floor(back_days: int, now: float | None = None) -> float:
    """Начало окна «дней назад» (местная полночь): у плейлиста и сторонних источников окно
    запрошено разное (+1 день у стороннего), сравнивать архив — только в одном окне."""
    d = _dt.datetime.fromtimestamp(time.time() if now is None else now).replace(hour=0, minute=0, second=0,
                                                                              microsecond=0)
    return (d - _dt.timedelta(days=max(0, int(back_days)))).timestamp()


def longer_archive(alt: list[Program], primary: list[Program], back_days: int, now: float | None = None) -> bool:
    """У alt архив длиннее, чем у primary (на ARCHIVE_TIE и больше) в окне back_days."""
    lo = window_floor(back_days, now)
    return archive_start(alt, lo, now) + ARCHIVE_TIE <= archive_start(primary, lo, now)


def synthetic_id(key: str) -> int:
    return EXT_BASE + zlib.crc32(key.encode("utf-8")) % 90_000_000


class ExternalEpg:
    def __init__(self, settings):
        self.s = settings
        self._lock = threading.Lock()
        self._progs: dict[str, list[Program]] = {}            # ключ канала → передачи
        self.match: dict[str, tuple[str, str, str]] = {}      # ключ → (источник, канал XMLTV, "auto"|"manual")
        self.catalog: dict[str, list[tuple[str, str]]] = {}   # источник → [(id канала XMLTV, название)]
        self.status: dict[str, dict] = {}                     # источник → {ok, channels, matched, error, when}
        self.loaded_at = 0.0
        self.loaded_key: tuple = ()                           # что загружено (источники, каналы, сопоставление)
        self.busy = False
        self._ids: dict[int, str] = {}                        # номер EPG канала → ключ
        self._names: dict[str, str] = {}                      # ключ → название (как в плейлисте)
        self.used: set[int] = set()                           # номера EPG, показанные из стороннего EPG

    # --- источники
    def all_sources(self) -> list[dict]:
        """Все источники, в том числе выключенные (галочка в окне «Сторонний EPG»)."""
        return [dict(x) for x in self.s["ext_epg"]]

    def sources(self) -> list[dict]:
        """Включённые источники — только из них берётся программа."""
        return [x for x in self.all_sources() if not x.get("off")]

    def enabled(self) -> bool:
        return bool(self.sources())

    @staticmethod
    def is_synthetic(epg_id: int) -> bool:
        return epg_id >= EXT_BASE

    # --- каналы (главный поток)
    def assign(self, channels) -> None:
        """Каналы плейлиста загружены: запомнить названия; каналам без EPG в плейлисте — свои номера."""
        ids: dict[int, str] = {}
        names: dict[str, str] = {}
        on = self.enabled()
        for c in channels:
            k = key_of(c.name)
            if not k:
                continue
            names.setdefault(k, c.name)
            if on and not c.epg_id:
                c.epg_id = synthetic_id(k)
            if c.epg_id:
                ids.setdefault(c.epg_id, k)
        with self._lock:
            self._ids, self._names = ids, names

    def channel_names(self) -> dict[str, str]:
        with self._lock:
            return dict(self._names)

    def load_key(self) -> tuple:
        return (tuple((x["id"], x["location"]) for x in self.sources()),
                tuple(sorted(self.channel_names())), tuple(sorted(self.s["ext_epg_map"].items())))

    def needs_load(self) -> bool:
        return self.enabled() and not self.busy and (
            self.load_key() != self.loaded_key or time.time() - self.loaded_at > self.max_age())

    def max_age(self) -> int:
        """Как часто скачивать источники заново (Сторонний EPG → «Обновлять»)."""
        try:
            return EPG_REFRESH.get(self.s["ext_epg_refresh"], MAX_AGE)
        except KeyError:
            return MAX_AGE

    # --- загрузка (фоновый поток)
    def load(self, force: bool = False, back: int = 4, fwd: int = 4) -> None:
        from .local import PlaylistError
        sources = self.sources()
        names = self.channel_names()
        manual = dict(self.s["ext_epg_map"])
        key = self.load_key()
        progs: dict[str, list[Program]] = {}
        match: dict[str, tuple[str, str, str]] = {}
        catalog: dict[str, list[tuple[str, str]]] = {}
        status: dict[str, dict] = {}
        remaining = [k for k in names if manual.get(k) != "-"]
        best: dict[str, float] = {}                       # ключ → начало архива выбранного источника
        lo = window_floor(back)
        for src in sources:
            st = {"ok": False, "channels": 0, "matched": 0, "error": "", "when": 0.0}
            status[src["id"]] = st
            try:
                data, st["when"] = self._data(src, force)
            except PlaylistError as e:
                st["error"] = str(e)
                continue
            wanted, order = [], []
            for k in remaining:
                m = manual.get(k)
                if m and m != "-":
                    sid, _, xid = m.partition("|")
                    if sid != src["id"]:
                        continue                          # вручную выбран канал из другого источника
                    wanted.append(xmltv.Wanted(len(order), xid, ()))
                else:
                    wanted.append(xmltv.Wanted(len(order), "", (names[k],)))
                order.append(k)
            cat: dict[str, str] = {}
            matched: dict[int, str] = {}
            out = None
            for parser in (xmltv.parse_fast, xmltv.parse):     # быстрый; не вышло — обычный
                cat, matched = {}, {}
                try:
                    out = parser(data, wanted, back_days=back, fwd_days=fwd, catalog=cat, matched=matched,
                                 desc_limit=DESC_LIMIT)
                    break
                except ValueError:
                    continue
            del data
            if out is None:
                st["error"] = tr("файл программы повреждён или не в формате XMLTV")
                continue
            for i, xid in matched.items():
                k = order[i]
                pr = [_mark(p) for p in drop_placeholders(out.get(i, []))]
                a = archive_start(pr, lo)
                if k in best and not (pr and a + ARCHIVE_TIE <= best[k]):
                    continue                              # у источника выше архив не короче
                how = "manual" if manual.get(k, "-") != "-" else "auto"
                match[k] = (src["id"], xid, how)
                progs[k] = pr
                best[k] = a
            # вручную сопоставленные — только из своего источника; остальные ищутся во всех
            # (берётся источник с самым длинным архивом)
            done = {order[i] for i in matched if manual.get(order[i], "-") != "-"}
            remaining = [k for k in remaining if k not in done]
            catalog[src["id"]] = sorted(cat.items(), key=lambda x: x[1].lower())
            st.update(ok=True, channels=len(cat), matched=len(matched))
        with self._lock:
            self._progs, self.match, self.catalog, self.status = progs, match, catalog, status
            self.loaded_at, self.loaded_key = time.time(), key
        self._save_snapshot(names, manual)

    # --- снимок результата (чтобы при запуске не разбирать файл заново)
    def _snapshot_path(self):
        from .local import epg_dir
        return epg_dir() / SNAPSHOT

    def _save_snapshot(self, names: dict, manual: dict) -> None:
        import gzip
        import json
        from .local import _write_atomic
        with self._lock:
            progs = {k: [[p.start_ts, p.stop_ts, p.title, p.desc] for p in v] for k, v in self._progs.items()}
            data = {"v": 1, "sources": [[x["id"], x["kind"], x["location"]] for x in self.sources()],
                    "names": sorted(names), "map": sorted(manual.items()), "loaded_at": self.loaded_at,
                    "status": self.status, "catalog": self.catalog,
                    "match": {k: list(v) for k, v in self.match.items()}, "progs": progs}
        try:
            raw = gzip.compress(json.dumps(data, ensure_ascii=False).encode("utf-8"), compresslevel=3)
            _write_atomic(self._snapshot_path(), raw)
        except (OSError, TypeError, ValueError):
            pass

    def load_snapshot(self) -> bool:
        """При запуске (фоновый поток): взять сохранённый результат разбора, если он для тех же
        источников. Если с тех пор изменились каналы или сопоставление — needs_load() попросит
        разобрать заново, но до тех пор программа уже есть."""
        import gzip
        import json
        try:
            data = json.loads(gzip.decompress(self._snapshot_path().read_bytes()).decode("utf-8"))
            if data.get("v") != 1:
                return False
            if [tuple(x) for x in data["sources"]] != [(x["id"], x["kind"], x["location"]) for x in self.sources()]:
                return False
            utc = _dt.timezone.utc
            progs = {k: [Program(title=t, desc=d, start=_dt.datetime.fromtimestamp(a, utc),
                                 stop=_dt.datetime.fromtimestamp(b, utc), ext=True) for a, b, t, d in v]
                     for k, v in data["progs"].items()}
            match = {k: tuple(v) for k, v in data["match"].items()}
            catalog = {k: [tuple(x) for x in v] for k, v in data["catalog"].items()}
            key = (tuple((x["id"], x["location"]) for x in self.sources()), tuple(data["names"]),
                   tuple(tuple(x) for x in data["map"]))
            loaded_at = float(data["loaded_at"])
            status = data["status"]
        except (OSError, ValueError, KeyError, TypeError, EOFError):
            return False
        with self._lock:
            self._progs, self.match, self.catalog, self.status = progs, match, catalog, status
            self.loaded_at, self.loaded_key = loaded_at, key
        return True

    def _data(self, src: dict, force: bool) -> tuple[bytes, float]:
        from .local import MAX_EPG_BYTES, PlaylistError, _write_atomic, epg_dir, fetch, read_file
        if src["kind"] == "file":
            data = read_file(src["location"], MAX_EPG_BYTES)
            try:
                import os
                return data, os.path.getmtime(src["location"])
            except OSError:
                return data, time.time()
        path = epg_dir() / ("ext_" + hashlib.sha1(src["location"].encode("utf-8")).hexdigest()[:16] + ".xmltv")
        try:
            mtime = path.stat().st_mtime
            if not force and time.time() - mtime < self.max_age():
                return path.read_bytes(), mtime
        except OSError:
            pass
        try:
            data = fetch(src["location"], MAX_EPG_BYTES, timeout=90)
        except PlaylistError as e:
            try:
                return path.read_bytes(), path.stat().st_mtime     # нет сети — старая программа лучше
            except OSError:
                raise e from None
        try:
            _write_atomic(path, data)
        except OSError:
            pass
        return data, time.time()

    def clear(self) -> None:
        with self._lock:
            self._progs, self.match, self.catalog, self.status = {}, {}, {}, {}
            self.loaded_at, self.loaded_key = 0.0, ()
        try:
            self._snapshot_path().unlink()
        except OSError:
            pass

    # --- программа (любой поток)
    def get(self, epg_id: int, fwd: int, back: int) -> list[Program] | None:
        """Передачи канала из стороннего EPG; None — канал там не найден."""
        with self._lock:
            k = self._ids.get(epg_id)
            progs = self._progs.get(k) if k else None
        if progs is None:
            return None
        now = _dt.datetime.now(_dt.timezone.utc)
        lo, hi = now - _dt.timedelta(days=back + 1), now + _dt.timedelta(days=fwd + 1)
        return [p for p in progs if p.stop >= lo and p.start <= hi]

    def taken(self) -> dict[str, int]:
        """Источник → число каналов, чья программа сейчас взята из него: каналы без EPG в плейлисте,
        что нашлись в источнике, и каналы, где сторонняя программа заменила или дополнила программу плейлиста
        (те, чья программа уже запрашивалась). Сумма значений — всего каналов со сторонним EPG."""
        with self._lock:
            ids, match = dict(self._ids), dict(self.match)
        used = set(self.used)
        keys = {k for e, k in ids.items() if (self.is_synthetic(e) or e in used) and k in match}
        out: dict[str, int] = {}
        for k in keys:
            sid = match[k][0]
            out[sid] = out.get(sid, 0) + 1
        return out

    def key_for(self, epg_id: int) -> str | None:
        with self._lock:
            return self._ids.get(epg_id)

    def summary(self) -> str:
        """Строка для настроек: «2 источника · совпало 120 · обновлено 21:10»."""
        src = self.sources()
        if not src:
            return tr("выключен") if self.all_sources() else tr("не используется")
        if self.busy:
            return tr("загрузка…")
        parts = [tr("источников: {n}", n=len(src))]
        if self.loaded_at:
            parts.append(tr("каналов найдено: {n}", n=len(self.match)))
            parts.append(tr("обновлено {time}", time=f"{_dt.datetime.fromtimestamp(self.loaded_at):%H:%M}"))
        errors = sum(1 for x in self.status.values() if x.get("error"))
        if errors:
            parts.append(tr("ошибок: {n}", n=errors))
        return " · ".join(parts)


_UK_ONLY = re.compile(r"[іїєґ]", re.I)       # украинские буквы: такой текст — не русский


def russian_share(progs, sample: int = 40) -> float:
    """Доля кириллицы среди букв названий (как в версии для webOS): sample передач из середины
    списка — по ним видно язык «сейчас», а не самых старых дней архива. Программа, где заметная
    доля названий с украинскими буквами, русской не считается (0)."""
    progs = list(progs or ())
    if not progs:
        return 0.0
    lo = max(0, len(progs) // 2 - sample // 2)
    titles = [p.title or "" for p in progs[lo:lo + sample]]
    if sum(1 for t in titles if _UK_ONLY.search(t)) >= 0.15 * max(1, len(titles)):
        return 0.0
    cyr = lat = 0
    for t in titles:
        for ch in t:
            o = ord(ch)
            if 0x400 <= o <= 0x4FF:
                cyr += 1
            elif ch.isalpha() and o <= 0x24F:
                lat += 1
    return cyr / (cyr + lat) if cyr + lat else 0.0


def prefer_russian(alt, progs) -> bool:
    """Встроенная программа не на русском (например, TLC — на немецком), а сторонняя — на русском."""
    return bool(alt) and bool(progs) and russian_share(progs) < 0.3 and russian_share(alt) >= 0.3
