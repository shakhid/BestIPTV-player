"""Источник «плейлист M3U»: файл на компьютере или прямая ссылка (http/https).

Интерфейс для главного окна: get_playlists / get_groups / get_channels / get_epg. Сохранённые
плейлисты — это «плейлисты» в списке слева; между ними можно переключаться.

Плейлист по ссылке кэшируется на диске (%APPDATA%\\BestIPTV\\playlists) и скачивается заново
по интервалу автообновления или по F5; если сервер недоступен — открывается сохранённая копия.
Программа XMLTV (url-tvg из плейлиста или ссылка, указанная вручную) кэшируется так же."""
from __future__ import annotations

import datetime as _dt
import hashlib
import os
import re
import secrets
import socket
import ssl
import threading
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from . import APP_ID, __version__
from .models import Playlist, Program, drop_placeholders
from .i18n import tr
from .m3u import M3UChannel, ParsedPlaylist, PlaylistError, decode, parse
from . import xmltv

MAX_PLAYLIST_BYTES = 50 * 1024 * 1024
MAX_EPG_BYTES = 150 * 1024 * 1024
TIMEOUT = 25
EPG_MAX_AGE = 12 * 3600
EPG_RETRY_AFTER = 300            # после ошибки загрузки EPG не повторять раньше, чем через 5 мин
MAX_SOURCES = 30
USER_AGENT = f"{APP_ID}/{__version__}"


# --------------------------------------------------------------------------- сеть
class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Перенаправления только на http/https (не на file:, ftp: и т. п.)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).scheme.lower() not in ("http", "https"):
            raise PlaylistError(tr("Сервер перенаправил на недопустимый адрес"))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def is_http_url(url: str) -> bool:
    try:
        p = urlsplit(url.strip())
    except ValueError:
        return False
    return p.scheme.lower() in ("http", "https") and bool(p.netloc) and len(url) <= 4096 \
        and not any(ch in url for ch in "\r\n\x00 ")


def fetch(url: str, limit: int, timeout: float = TIMEOUT) -> bytes:
    """Скачать url; любая ошибка — PlaylistError с понятным текстом."""
    if not is_http_url(url):
        raise PlaylistError(tr("Нужна ссылка, начинающаяся с http:// или https://"))
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), _SafeRedirect())
    req = urllib.request.Request(url.strip(), headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    try:
        with opener.open(req, timeout=timeout) as resp:
            data = resp.read(limit + 1)
    except PlaylistError:
        raise
    except urllib.error.HTTPError as e:
        names = {401: tr("нужна авторизация"), 403: tr("доступ запрещён"), 404: tr("не найдено"),
                 410: tr("удалено"), 429: tr("слишком много запросов"), 500: tr("ошибка сервера"),
                 502: tr("ошибка сервера"), 503: tr("сервер недоступен")}
        raise PlaylistError(tr("Сервер ответил {code} ({reason})", code=e.code,
                               reason=names.get(e.code, e.reason or ""))) from e
    except (socket.timeout, TimeoutError) as e:
        raise PlaylistError(tr("Сервер не отвечает (истекло время ожидания)")) from e
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, (socket.timeout, TimeoutError)):
            raise PlaylistError(tr("Сервер не отвечает (истекло время ожидания)")) from e
        if isinstance(reason, ssl.SSLError):
            raise PlaylistError(tr("Ошибка защищённого соединения: {reason}", reason=reason)) from e
        if isinstance(reason, socket.gaierror):
            raise PlaylistError(tr("Не удалось найти сервер {host}", host=urlsplit(url).hostname or "")) from e
        raise PlaylistError(tr("Нет связи с сервером: {reason}", reason=reason)) from e
    except (OSError, ValueError, http_client_errors()) as e:
        raise PlaylistError(tr("Нет связи с сервером: {reason}", reason=e)) from e
    if len(data) > limit:
        raise PlaylistError(tr("Файл слишком большой (больше {mb} МБ)", mb=limit // (1024 * 1024)))
    return data


def http_client_errors():
    import http.client
    return http.client.HTTPException


def read_file(path: str, limit: int = MAX_PLAYLIST_BYTES) -> bytes:
    try:
        p = Path(path)
        if p.stat().st_size > limit:
            raise PlaylistError(tr("Файл слишком большой (больше {mb} МБ)", mb=limit // (1024 * 1024)))
        return p.read_bytes()
    except PlaylistError:
        raise
    except FileNotFoundError as e:
        raise PlaylistError(tr("Файл не найден: {path}", path=path)) from e
    except PermissionError as e:
        raise PlaylistError(tr("Нет доступа к файлу: {path}", path=path)) from e
    except OSError as e:
        raise PlaylistError(tr("Не удалось прочитать файл: {reason}", reason=e.strerror or e)) from e


def ungzip(data: bytes, limit: int) -> bytes:
    """Плейлист, отданный сжатым (.m3u.gz) — распаковать (с ограничением размера)."""
    if data[:2] != b"\x1f\x8b":
        return data
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)
    out = d.decompress(data, limit + 1)
    if len(out) > limit:
        raise PlaylistError(tr("Файл слишком большой (больше {mb} МБ)", mb=limit // (1024 * 1024)))
    return out


def parse_bytes(data: bytes, playlist_id: str) -> ParsedPlaylist:
    return parse(decode(ungzip(data, MAX_PLAYLIST_BYTES)), playlist_id)


# --------------------------------------------------------------------------- сохранённые источники
def new_source(kind: str, location: str, name: str = "", epg: str = "") -> dict:
    """kind: file | url. id стабилен — от него зависят избранное и история."""
    sid = "m3u-" + hashlib.sha1(f"{kind}:{location}".encode("utf-8")).hexdigest()[:10]
    if not name:
        if kind == "file":
            base = re.split(r"[\\/]", location.rstrip("\\/"))[-1]     # и C:\…\a.m3u, и /home/…/a.m3u
            name = base.rsplit(".", 1)[0] if "." in base else base or location
        else:
            p = urlsplit(location)
            base = p.path.rstrip("/").rsplit("/", 1)[-1]
            name = (p.hostname or "") + (f" · {base}" if base else "")
    return {"id": sid, "kind": kind, "location": location, "name": name[:80], "epg": epg,
            "used": int(time.time()), "channels": 0, "archive": False}


def valid_source(d: Any) -> bool:
    return isinstance(d, dict) and d.get("kind") in ("file", "url") \
        and isinstance(d.get("id"), str) and d["id"].startswith("m3u-") \
        and isinstance(d.get("location"), str) and 0 < len(d["location"]) <= 4096 \
        and (d["kind"] == "file" or is_http_url(d["location"])) \
        and isinstance(d.get("name", ""), str) and isinstance(d.get("epg", ""), str) \
        and (not d.get("epg") or is_http_url(d["epg"]))


def remember_source(settings, src: dict) -> None:
    """Добавить/обновить источник в списке недавних (свежий — первым)."""
    lst = [x for x in settings["m3u_sources"] if x.get("id") != src["id"]]
    src = dict(src, used=int(time.time()))
    settings["m3u_sources"] = ([src] + lst)[:MAX_SOURCES]


def forget_source(settings, sid: str) -> None:
    settings["m3u_sources"] = [x for x in settings["m3u_sources"] if x.get("id") != sid]
    cache = cache_dir() / f"{sid}.m3u"
    try:
        cache.unlink()
    except OSError:
        pass
    if settings["source"].get("id") == sid:
        settings["source"] = {}


def cache_dir() -> Path:
    from .storage import config_dir
    d = config_dir() / "playlists"
    d.mkdir(exist_ok=True)
    return d


def epg_dir() -> Path:
    from .storage import config_dir
    d = config_dir() / "epg"
    d.mkdir(exist_ok=True)
    return d


def _write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + f".{secrets.token_hex(4)}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


# --------------------------------------------------------------------------- провайдер
class LocalProvider:
    """Источник «плейлист M3U» (файл или ссылка)."""

    kind = "m3u"
    session = ""

    def __init__(self, settings):
        self.s = settings
        self._lock = threading.Lock()
        self._parsed: dict[str, ParsedPlaylist] = {}
        self._force = False                 # следующий get_channels — скачать заново
        self.warning = ""                   # «показана сохранённая копия…»
        self.current_id: str | None = None
        self._epg_lock = threading.Lock()
        self._epg_for: str | None = None    # для какого источника загружена программа
        self._epg: dict[int, list[Program]] = {}
        self._epg_error: tuple[float, str] | None = None
        self.loaded_meta: dict[str, dict] = {}   # id → {channels, archive} — сохранит GUI-поток

    # --- источники
    def sources(self) -> list[dict]:
        return list(self.s["m3u_sources"])

    def source(self, sid) -> dict | None:
        return next((x for x in self.s["m3u_sources"] if x.get("id") == sid), None)

    def current_source(self) -> dict | None:
        return self.source(self.current_id) if self.current_id else None

    def title(self) -> str:
        src = self.current_source() or self.source(self.s["source"].get("id"))
        return src["name"] if src else "M3U"

    def request_refresh(self, force: bool = True) -> None:
        self._force = force

    # --- интерфейс для главного окна
    def get_playlists(self) -> list[Playlist]:
        return [Playlist(id=x["id"], name=x["name"], have_archive=bool(x.get("archive"))) for x in self.sources()]

    def get_groups(self) -> list:
        return []

    def take_refresh(self) -> bool:
        """Забрать флаг «скачать заново» (в GUI-потоке, в момент запроса — чтобы его не «съел»
        другой, уже ненужный запрос каналов)."""
        force, self._force = self._force, False
        return force

    def get_channels(self, pl: Playlist, force: bool | None = None) -> list[M3UChannel]:
        src = self.source(pl.id)
        if src is None:
            raise PlaylistError(tr("Плейлист не найден в списке источников"))
        if force is None:
            force = self.take_refresh()
        parsed = self.load(src, force=force)
        with self._epg_lock:
            if self._epg_for != src["id"]:
                self._epg_for, self._epg, self._epg_error = None, {}, None
        self.current_id = src["id"]
        has_epg = bool(src.get("epg") or parsed.epg_urls)
        base = (zlib.crc32(src["id"].encode()) & 0x3FFF) * 100_000
        for i, c in enumerate(parsed.channels, 1):
            c.epg_id = base + i if has_epg else 0
        self.loaded_meta[src["id"]] = {"channels": len(parsed.channels), "archive": parsed.have_archive}
        return list(parsed.channels)

    def load(self, src: dict, force: bool = False) -> ParsedPlaylist:
        """Прочитать/скачать и разобрать плейлист (без обращения к GUI)."""
        self.warning = ""
        if src["kind"] == "file":
            parsed = parse_bytes(read_file(src["location"]), src["id"])
        else:
            parsed = parse_bytes(self._url_data(src, force), src["id"])
        with self._lock:
            self._parsed[src["id"]] = parsed
        return parsed

    def _url_data(self, src: dict, force: bool) -> bytes:
        cache = cache_dir() / f"{src['id']}.m3u"
        try:
            age = time.time() - cache.stat().st_mtime
        except OSError:
            age = None
        if age is not None and not force and age < self.s.refresh_interval():
            try:
                return cache.read_bytes()
            except OSError:
                pass
        try:
            data = fetch(src["location"], MAX_PLAYLIST_BYTES)
            parse_bytes(data, src["id"])               # битый ответ не должен затереть хорошую копию
        except PlaylistError as e:
            if age is None:
                raise
            try:
                data = cache.read_bytes()
            except OSError:
                raise e
            when = _dt.datetime.fromtimestamp(cache.stat().st_mtime).strftime("%d.%m %H:%M")
            self.warning = tr("Не удалось обновить плейлист: {reason}. Показана сохранённая копия от {when}.",
                              reason=e, when=when)
            return data
        try:
            _write_atomic(cache, data)
        except OSError:
            pass
        return data

    # --- программа
    def epg_urls(self) -> list[str]:
        src = self.current_source()
        if not src:
            return []
        parsed = self._parsed.get(src["id"])
        urls = ([src["epg"]] if src.get("epg") else []) + (parsed.epg_urls if parsed else [])
        return list(dict.fromkeys(urls))

    def get_epg(self, epg_id: int, fwd: int, back: int) -> list[Program]:
        with self._epg_lock:
            sid = self.current_id
            if self._epg_for != sid:
                if self._epg_error and time.time() - self._epg_error[0] < EPG_RETRY_AFTER:
                    raise PlaylistError(self._epg_error[1])
                try:
                    self._epg = self._load_epg()
                    self._epg_for, self._epg_error = sid, None
                except PlaylistError as e:
                    self._epg_error = (time.time(), str(e))
                    raise
            progs = list(self._epg.get(epg_id, []))
        now = _dt.datetime.now(_dt.timezone.utc)
        lo, hi = now - _dt.timedelta(days=back + 1), now + _dt.timedelta(days=fwd + 1)
        return drop_placeholders([p for p in progs if p.stop >= lo and p.start <= hi])

    def _load_epg(self) -> dict[int, list[Program]]:
        src = self.current_source()
        parsed = self._parsed.get(src["id"]) if src else None
        if not src or not parsed:
            return {}
        wanted = [xmltv.Wanted(c.epg_id, c.tvg_id, tuple(x for x in (c.tvg_name, c.name) if x))
                  for c in parsed.channels if c.epg_id]
        errors = []
        for url in self.epg_urls():
            try:
                data = self._epg_data(url)
                return xmltv.parse(data, wanted)
            except PlaylistError as e:
                errors.append(str(e))
            except ValueError:
                errors.append(tr("файл программы повреждён или не в формате XMLTV"))
        raise PlaylistError(tr("Не удалось загрузить программу: {reason}", reason="; ".join(errors) or "—"))

    def _epg_data(self, url: str) -> bytes:
        path = epg_dir() / (hashlib.sha1(url.encode("utf-8")).hexdigest()[:16] + ".xmltv")
        try:
            if time.time() - path.stat().st_mtime < min(EPG_MAX_AGE, self.s.refresh_interval()):
                return path.read_bytes()
        except OSError:
            pass
        try:
            data = fetch(url, MAX_EPG_BYTES, timeout=60)
        except PlaylistError as e:
            try:
                return path.read_bytes()             # нет сети — старая программа лучше, чем никакой
            except OSError:
                raise e from None
        try:
            _write_atomic(path, data)
        except OSError:
            pass
        return data

    def logout(self) -> None:
        pass
