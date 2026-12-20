"""Общие модели: плейлист, канал, передача; проверка ссылок из плейлиста и EPG."""
from __future__ import annotations

import datetime as _dt
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

# Какие ссылки разрешено открывать плееру. file://, smb://, \\сервер\папка и т.п. запрещены:
# через них вредоносный плейлист может читать локальные файлы или заставить Windows
# отправить NTLM-хэш пароля на чужой сервер.
STREAM_SCHEMES = {"http", "https", "rtmp", "rtmps", "rtsp", "rtp", "udp", "mms", "mmsh"}
IMAGE_SCHEMES = {"http", "https"}


def is_safe_url(url: str, schemes: set[str] = STREAM_SCHEMES) -> bool:
    """Ссылка из плейлиста/EPG безопасна для открытия (разрешённая схема, есть хост)."""
    if not isinstance(url, str) or not url or len(url) > 4096:
        return False
    if any(ch in url for ch in "\r\n\x00") or url.startswith(("\\\\", "-")):
        return False
    try:
        parts = urlsplit(url)
    except ValueError:
        return False
    return parts.scheme.lower() in schemes and bool(parts.netloc)


# --------------------------------------------------------------------------- модели
@dataclass
class Playlist:
    id: Any
    name: str
    have_archive: bool = False


@dataclass
class Channel:
    id: Any
    name: str
    href: str
    group_id: Any
    epg_id: int = 0
    pict: str = ""
    adult: bool = False
    playlist_id: Any = None
    have_archive: bool = False
    number: int = 0           # номер канала из плейлиста (tvg-chno); 0 — нет

    @property
    def uid(self) -> str:
        """Устойчивый идентификатор для избранного/истории."""
        return f"{self.playlist_id}:{self.group_id}:{self.id}"

    def archive_url(self, start_ts: int, now_ts: int | None = None) -> str:
        now_ts = int(now_ts or _dt.datetime.now(_dt.timezone.utc).timestamp())
        sep = "&" if "?" in self.href else "?"
        return f"{self.href}{sep}utc={int(start_ts)}&lutc={now_ts}"


@dataclass
class Program:
    title: str
    desc: str
    start: _dt.datetime  # aware, UTC
    stop: _dt.datetime
    ext: bool = field(default=False, compare=False)   # из стороннего EPG (жёлтая метка «EPG»)

    @property
    def start_ts(self) -> int:
        return int(self.start.timestamp())

    @property
    def stop_ts(self) -> int:
        return int(self.stop.timestamp())

    def state(self, now: _dt.datetime | None = None) -> str:
        now = now or _dt.datetime.now(_dt.timezone.utc)
        if now < self.start:
            return "next"
        if now >= self.stop:
            return "previous"
        return "current"


_PLACEHOLDER_RE = None


def is_placeholder_program(title: str) -> bool:
    """Заглушка провайдера вместо передачи: «EPG not found», «No EPG», «Нет программы», «N/A»…
    Такие строки не показываем — вместо них «Нет программы»."""
    global _PLACEHOLDER_RE
    import re
    if _PLACEHOLDER_RE is None:
        _PLACEHOLDER_RE = re.compile(
            r"^\W*(?:"
            r"(?:no\s+)?epg(?:\s+(?:data|info(?:rmation)?))?(?:\s+(?:not\s+)?(?:found|available|missing|unavailable))?"
            r"|no\s+(?:program(?:me)?|programs|programmes|information|info|data|epg|schedule)(?:\s+\w+)?"
            r"|(?:program(?:me)?|schedule|information)\s+(?:not\s+)?(?:found|available|unavailable)"
            r"|n\s*/\s*a|tba|tbd|unknown|none|null|-+"
            r"|нет\s+(?:программы|программ|данных|информации|epg|телепрограммы)"
            r"|программа\s+(?:отсутствует|не\s+найдена|недоступна)|нет|—"
            r")\W*$", re.IGNORECASE)
    t = " ".join((title or "").split())
    return not t or bool(_PLACEHOLDER_RE.match(t))


def drop_placeholders(progs: list) -> list:
    return [p for p in progs if not is_placeholder_program(p.title)]


def _int_or_zero(v: Any) -> int:
    try:
        n = int(str(v).strip())
    except (TypeError, ValueError):
        return 0
    return n if 0 < n < 1_000_000 else 0
