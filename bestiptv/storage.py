"""Локальные настройки: источники плейлистов, избранное, родительский пароль, опции."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sys
import time
from pathlib import Path
from typing import Any

from . import APP_ID

DEFAULTS: dict[str, Any] = {
    "favorites": [],          # список Channel.uid
    "private": [],            # каналы под родительским паролем
    "parental_hash": "",      # pbkdf2_sha256$итерации$соль$хэш
    "last_group": None,
    "last_channel": None,
    "open_startup": True,     # открыть последний канал при запуске
    "video_ratio": "original",  # original | stretch | 16:9 | 4:3
    "audio_volume": 80,
    "audio_mute": False,
    "show_adult": False,
    "epg_days_forward": 2,
    "epg_days_back": 3,
    "window_geometry": None,
    "history": [],            # последние просмотренные каналы (Channel.uid)
    "panels_modern": {},      # ширины боковых панелей (состояние сплиттера)
    "epg_spacing": 8,         # «Плотность списка программы»: расстояние между строками, 0–24 px (8 = «Обычно»)
    "channel_spacing": 16,    # «Плотность списка каналов», 0–24 px
    "language": "system",     # system | ru | en | fr | de | nl
    "theme": "system",        # system | light | dark
    "restore_group": True,    # при запуске открыть последнюю выбранную категорию (группу)
    "playlist_refresh": "1d",  # автообновление плейлиста: 1h | 3h | 6h | 12h | 1d | 2d | 3d | 7d
    "last_refresh": 0,        # unix-время последней загрузки плейлиста
    "bar_transparency": 20,   # прозрачность панели управления над видео, % (0 — непрозрачная)
    "strip_transparency": 20,  # прозрачность ленты каналов в полноэкранном режиме, %
    "mica": True,
    "player_backend": "auto",  # проигрыватель: auto (VLC, если есть) | vlc | qt (встроенный)
    "restart_resume": {},      # что включить после перезапуска программы (канал, место архива)
    "mica_level": 10,          # сколько обоев просвечивает под окном, % (0…40)
    "text_high_contrast": False,  # высокий контраст текста
    "normalize_volume": True,  # выравнивание громкости (фильтр VLC)
    "remember_volume": True,   # громкость — своя у каждого канала
    "remember_ratio": True,    # пропорции — свои у каждого канала
    "chan_prefs": {},          # uid канала → {"vol": 0..100, "ratio": "16:9" | "4:3" | "crop" | …}
    "pip_geom": [],            # где было окно «картинка в картинке»: [x, y, w, h]
    "accent": "green",        # цвет акцента: green | blue | orange | purple | windows
    "channel_view": "list",   # вид списка каналов: list | tiles
    "tile_size": 1,           # плитки: 0 — мелкие, 1 — средние, 2 — крупные
    "vlc_checked": 0,
    "vlc_offer_declined": 0,  # когда нажали «Не сейчас» на предложении скачать VLC         # unix-время последней проверки встроенного VLC (см. vlcupdate)             # фон окна в стиле Windows 11 (размытые обои рабочего стола)
    "window_keep_bar": False,  # в окне панель над видео не прячется (в полном экране — прячется)
    "fs_hide_ms": 3000,       # панель над видео прячется через столько мс (окно: курсор ушёл с видео; полный экран: мышь не двигается)
    "buffer_ms": 1000,        # сетевой буфер VLC, мс (см. hls.BUFFER_CHOICES)
    "check_updates": True,    # при запуске спросить GitHub, нет ли новой версии (appupdate)
    "update_skipped": "",     # версия, на которую нажали «Позже» (про неё больше не спрашиваем)
    "settings_rev": 2,        # версия формата настроек (2 — буфер по умолчанию стал 1 с)
    "video_quality": 0,       # HLS: 0 — авто, иначе максимальная высота кадра (1080, 720, 480)
    "subtitle_tracks": {},    # выбранные субтитры по каналам: {uid: {"id": int, "name": str}}; id -1 — выкл.
    "audio_tracks": {},       # выбранная аудиодорожка по каналам: {uid: {"id": int, "name": str}}
    "source": {},             # открытый плейлист: {"type": "m3u", "id": "m3u-…"}; {} — спросить
    "m3u_sources": [],        # сохранённые плейлисты M3U: [{id, kind: file|url, location, name, epg, …}]
    "ext_epg": [],            # сторонний EPG (XMLTV), дополняет программу плейлиста: [{id, kind: url|file, location}] по порядку
    "ext_epg_stamp": 0,       # метка default_epg.txt из установщика, уже добавленная в ext_epg (st_mtime_ns)
    "epg_primary": "builtin",  # главный EPG: builtin (url-tvg плейлиста) | ext (сторонний, дыры — встроенным)
    "epg_prefer_ru": True,     # встроенная программа не на русском, а сторонняя на русском — берём стороннюю
    "ext_epg_refresh": "12h",  # сторонний EPG скачивается заново: 6h | 12h | 1d | 2d
    "ext_epg_offered": [],    # дополнительные источники (extepg.EXTRA_OFF), уже добавленные один раз выключенными
    "chan_sort": "site",      # порядок каналов: site | az | za | manual | recent | often | fav | archive | number
    "chan_order": {},         # ручной порядок каналов: {id категории | "__all__": [uid, …]}
    "cat_sort": "site",       # порядок категорий: site | az | za | manual | count | recent
    "cat_order": [],          # ручной порядок категорий (id; "__fav__" — «Избранное»)
    "cat_hidden": [],         # скрытые категории (их каналы остаются во «Все» и в поиске)
    "cat_recent": {},         # id категории → когда её открывали (unix)
    "watch_counts": {},       # uid канала → сколько раз включали
    "ext_epg_map": {},        # ручное сопоставление: {имя канала (нормализованное): "id_источника|id_канала_XMLTV" | "-"}
}

TRANSPARENCY_MAX = 80                            # дальше текст на панели уже не читается
RATIOS = ("original", "stretch", "crop", "16:9", "4:3")
FS_HIDE_CHOICES = tuple(range(500, 5001, 500))   # 0,5 … 5 с с шагом 0,5 с   # 0,5 … 5 с с шагом 0,5 с
LANGUAGES = ("system", "ru", "en", "fr", "de", "nl", "es", "uk")
THEMES = ("system", "light", "dark")
REFRESH_INTERVALS = {"1h": 3600, "3h": 3 * 3600, "6h": 6 * 3600, "12h": 12 * 3600, "1d": 24 * 3600, "2d": 2 * 24 * 3600, "3d": 3 * 24 * 3600, "7d": 7 * 24 * 3600}
AUDIO_TRACKS_LIMIT = 500

PBKDF2_ITERATIONS = 300_000
PARENTAL_MAX_TRIES = 3        # после стольких ошибок подряд — пауза
PARENTAL_LOCK_BASE = 30       # секунд, удваивается с каждой следующей серией ошибок


def config_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home())
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    d = base / APP_ID
    d.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
    return d


def _same_type(value: Any, default: Any) -> bool:
    if default is None:
        return value is None or isinstance(value, (str, int))
    if isinstance(default, bool):
        return isinstance(value, bool)
    if isinstance(default, int):
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, type(default))


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or (config_dir() / "settings.json")
        self.data: dict[str, Any] = dict(DEFAULTS)
        self._fail_count = 0
        self._locked_until = 0.0
        self._lock_round = 0
        self.load()

    # -- файл ----------------------------------------------------------------
    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text("utf-8"))
        except (OSError, ValueError):
            raw = {}
        if not isinstance(raw, dict):
            raw = {}
        # берём только известные ключи с правильными типами — остальное отбрасываем
        for k, default in DEFAULTS.items():
            if k in raw and _same_type(raw[k], default):
                self.data[k] = raw[k]
        for k in ("favorites", "private", "history"):
            self.data[k] = [x for x in self.data[k] if isinstance(x, str)][:5000]
        self.data["audio_volume"] = max(0, min(100, self.data["audio_volume"]))
        for k in ("epg_spacing", "channel_spacing"):
            self.data[k] = max(0, min(24, self.data[k]))
        from .hls import BUFFER_CHOICES, QUALITY_CHOICES
        if self.data["buffer_ms"] not in BUFFER_CHOICES:
            self.data["buffer_ms"] = DEFAULTS["buffer_ms"]
        if self.data["video_ratio"] not in RATIOS:
            self.data["video_ratio"] = "original"            # пропорции меняются кнопкой на панели плеера
        for k in ("bar_transparency", "strip_transparency"):
            v = self.data[k]
            self.data[k] = DEFAULTS[k] if isinstance(v, bool) or not isinstance(v, int) \
                else max(0, min(TRANSPARENCY_MAX, v))
        if self.data["fs_hide_ms"] == 0:                 # 1.6.14: «Не скрывать» (везде) → только в окне
            self.data["fs_hide_ms"] = DEFAULTS["fs_hide_ms"]
            self.data["window_keep_bar"] = True
        if self.data["fs_hide_ms"] not in FS_HIDE_CHOICES:
            self.data["fs_hide_ms"] = DEFAULTS["fs_hide_ms"]
        if raw.get("settings_rev", 1) < 2 and self.data["buffer_ms"] == 1500:
            self.data["buffer_ms"] = DEFAULTS["buffer_ms"]      # прежнее значение по умолчанию → новое
        self.data["settings_rev"] = DEFAULTS["settings_rev"]
        if self.data["video_quality"] not in QUALITY_CHOICES:
            self.data["video_quality"] = 0
        for k, allowed in (("language", LANGUAGES), ("theme", THEMES), ("playlist_refresh", REFRESH_INTERVALS),
                           ("accent", ("green", "blue", "orange", "purple", "windows")),
                           ("channel_view", ("list", "tiles")), ("tile_size", (0, 1, 2)),
                           ("mica_level", tuple(range(0, 41, 5))),
                           ("player_backend", ("auto", "vlc", "qt")),
                           ("ext_epg_refresh", ("6h", "12h", "1d", "2d")),
                           ("epg_primary", ("builtin", "ext"))):
            if self.data[k] not in allowed:
                self.data[k] = DEFAULTS[k]
        self.data["last_refresh"] = max(0, self.data["last_refresh"])
        prefs = {}
        for uid, p in list(self.data["chan_prefs"].items())[-2000:]:
            if not isinstance(uid, str) or len(uid) > 300 or not isinstance(p, dict):
                continue
            q = {}
            if isinstance(p.get("vol"), int) and not isinstance(p.get("vol"), bool):
                q["vol"] = max(0, min(100, p["vol"]))
            if p.get("ratio") in RATIOS:
                q["ratio"] = p["ratio"]
            if q:
                prefs[uid] = q
        self.data["chan_prefs"] = prefs
        r = self.data["restart_resume"]
        self.data["restart_resume"] = {k: r[k] for k in ("channel", "group", "archive")
                                       if isinstance(r, dict) and k in r
                                       and isinstance(r[k], (str, int)) and not isinstance(r[k], bool)} \
            if isinstance(r, dict) else {}
        g = self.data["pip_geom"]
        if not (isinstance(g, list) and len(g) == 4 and all(isinstance(x, int) and not isinstance(x, bool) for x in g)):
            self.data["pip_geom"] = []
        from .sorting import clean_settings
        clean_settings(self.data)
        from .extepg import valid_ext_source
        if not isinstance(self.data["ext_epg_stamp"], int) or isinstance(self.data["ext_epg_stamp"], bool):
            self.data["ext_epg_stamp"] = 0
        self.data["ext_epg"] = [x for x in self.data["ext_epg"] if valid_ext_source(x)][:10]
        if not isinstance(self.data["ext_epg_offered"], list):
            self.data["ext_epg_offered"] = []
        self.data["ext_epg_offered"] = [x for x in self.data["ext_epg_offered"] if isinstance(x, str) and len(x) < 2000][:50]
        self.data["ext_epg_map"] = {k: v for k, v in self.data["ext_epg_map"].items()
                                    if isinstance(k, str) and isinstance(v, str) and len(k) < 200 and len(v) < 600}
        from .local import MAX_SOURCES, valid_source
        self.data["m3u_sources"] = [x for x in self.data["m3u_sources"] if valid_source(x)][:MAX_SOURCES]
        src = self.data["source"]
        if src.get("type") == "m3u" and not any(x["id"] == src.get("id") for x in self.data["m3u_sources"]):
            src = {}
        if src.get("type") != "m3u":
            src = {}
        self.data["source"] = {k: v for k, v in src.items() if k in ("type", "id")}
        for key in ("audio_tracks", "subtitle_tracks"):
            self.data[key] = {
                k: {"id": v["id"], "name": str(v.get("name", ""))[:120]}
                for k, v in list(self.data[key].items())[-AUDIO_TRACKS_LIMIT:]
                if isinstance(k, str) and isinstance(v, dict) and isinstance(v.get("id"), int)
                and not isinstance(v.get("id"), bool)}
        for k in ("epg_days_forward", "epg_days_back"):
            self.data[k] = max(0, min(14, self.data[k]))
        if set(raw) - set(DEFAULTS):
            self.save()                            # вычистить старые ключи с диска

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        data = json.dumps(self.data, ensure_ascii=False, indent=2)
        if os.name == "posix":
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data)
        else:
            tmp.write_text(data, "utf-8")
        tmp.replace(self.path)

    def __getitem__(self, k: str) -> Any:
        return self.data.get(k, DEFAULTS.get(k))

    def __setitem__(self, k: str, v: Any) -> None:
        self.data[k] = v
        self.save()

    # -- избранное / приватные -----------------------------------------------
    def refresh_interval(self) -> int:
        """Интервал автообновления плейлиста, секунды."""
        return REFRESH_INTERVALS.get(self["playlist_refresh"], REFRESH_INTERVALS["1d"])

    def remember_audio_track(self, uid: str, track_id: int, name: str) -> None:
        self._remember_track("audio_tracks", uid, track_id, name)

    def remember_subtitle_track(self, uid: str, track_id: int, name: str) -> None:
        """track_id -1 — субтитры выключены."""
        self._remember_track("subtitle_tracks", uid, track_id, name)

    def _remember_track(self, key: str, uid: str, track_id: int, name: str) -> None:
        tracks = dict(self[key])
        tracks.pop(uid, None)                     # свежие — в конец (старые вытесняются)
        tracks[uid] = {"id": int(track_id), "name": str(name)[:120]}
        while len(tracks) > AUDIO_TRACKS_LIMIT:
            tracks.pop(next(iter(tracks)))
        self[key] = tracks

    def toggle_in(self, key: str, uid: str) -> bool:
        items = list(self[key])
        if uid in items:
            items.remove(uid)
            res = False
        else:
            items.append(uid)
            res = True
        self[key] = items
        return res

    # -- родительский пароль ---------------------------------------------------
    @staticmethod
    def _pbkdf2(p: str, salt: bytes, iterations: int) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", p.encode("utf-8"), salt, iterations)

    def has_parental(self) -> bool:
        return bool(self["parental_hash"])

    def parental_lock_left(self) -> int:
        """Сколько секунд ещё нельзя вводить пароль после серии ошибок."""
        return max(0, int(self._locked_until - time.monotonic() + 0.999))

    def check_parental(self, p: str) -> bool:
        if not self.has_parental() or self.parental_lock_left():
            return False
        stored = self["parental_hash"]
        ok = False
        try:
            algo, it, salt_hex, hash_hex = stored.split("$")
            if algo == "pbkdf2_sha256":
                ok = hmac.compare_digest(self._pbkdf2(p, bytes.fromhex(salt_hex), int(it)).hex(), hash_hex)
        except ValueError:
            ok = False
        if ok:
            self._fail_count = 0
            self._lock_round = 0
        else:
            self._fail_count += 1
            if self._fail_count >= PARENTAL_MAX_TRIES:
                self._fail_count = 0
                self._locked_until = time.monotonic() + PARENTAL_LOCK_BASE * (2 ** self._lock_round)
                self._lock_round = min(self._lock_round + 1, 6)
        return ok

    def set_parental(self, p: str | None) -> None:
        if not p:
            self["parental_hash"] = ""
            return
        salt = secrets.token_bytes(16)
        h = self._pbkdf2(p, salt, PBKDF2_ITERATIONS)
        self["parental_hash"] = f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${h.hex()}"
