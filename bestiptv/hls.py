"""Качество видео HLS и сетевой буфер.

HLS-поток с несколькими вариантами качества — это «главный» плейлист m3u8 со строками
#EXT-X-STREAM-INF (RESOLUTION=1920x1080, BANDWIDTH=…), после каждой — адрес варианта.
Чтобы выбрать качество независимо от проигрывателя (VLC или Qt Multimedia), главный
плейлист скачивается, разбирается, и проигрывается адрес нужного варианта напрямую.
«Авто» — главный плейлист как есть (проигрыватель сам подстраивается под скорость сети)."""
from __future__ import annotations

import re
import socket
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

from . import APP_ID, __version__
from .i18n import tr

BUFFER_CHOICES = (500, 1000, 1500, 3000, 5000, 10000)  # мс
DEFAULT_BUFFER = 1000
QUALITY_CHOICES = (0, 1080, 720, 480)                 # 0 — авто, иначе максимальная высота кадра
STREAM_USER_AGENT = f"{APP_ID}/{__version__}"          # User-Agent плеера для потоков
MAX_MASTER_BYTES = 512 * 1024
PROBE_TIMEOUT = 6

_ATTR = re.compile(r'([A-Z0-9-]+)=("[^"]*"|[^,]*)')


@dataclass(frozen=True)
class Variant:
    url: str
    height: int          # 0 — неизвестно (нет RESOLUTION)
    width: int
    bandwidth: int

    @property
    def label(self) -> str:
        if self.height:
            return f"{self.height}p"
        if self.bandwidth:
            return f"{self.bandwidth / 1_000_000:.1f} Mbit/s"
        return "?"


def quality_label(h: int) -> str:
    return tr("Авто") if not h else f"{h}p"


def parse_master(text: str, base_url: str) -> list[Variant]:
    """Варианты главного плейлиста (от лучшего к худшему). Пусто — это не главный плейлист
    или вариант всего один (выбирать нечего)."""
    if not text.lstrip("﻿ \t\r\n").startswith("#EXTM3U"):
        return []
    out: list[Variant] = []
    attrs = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXT-X-STREAM-INF"):
            attrs = dict((k, v.strip('"')) for k, v in _ATTR.findall(line.partition(":")[2]))
            continue
        if line.startswith("#"):
            continue
        if attrs is not None:
            w = h = 0
            m = re.fullmatch(r"(\d{1,5})x(\d{1,5})", attrs.get("RESOLUTION", ""))
            if m:
                w, h = int(m.group(1)), int(m.group(2))
            bw = attrs.get("AVERAGE-BANDWIDTH") or attrs.get("BANDWIDTH") or "0"
            url = urljoin(base_url, line)
            if urlsplit(url).scheme.lower() in ("http", "https"):
                out.append(Variant(url, h, w, int(bw) if bw.isdigit() else 0))
            attrs = None
    # одинаковые варианты (часто — запасные серверы) — один раз, лучший битрейт
    best: dict[tuple[int, int], Variant] = {}
    for v in out:
        key = (v.height, v.bandwidth if not v.height else 0)
        if key not in best or v.bandwidth > best[key].bandwidth:
            best[key] = v
    res = sorted(best.values(), key=lambda v: (v.height, v.bandwidth), reverse=True)
    return res if len(res) > 1 else []


def pick(variants: list[Variant], max_height: int) -> Variant | None:
    """Лучший вариант не выше max_height; если все выше — самый низкий. None — «авто»."""
    if not max_height or not variants:
        return None
    known = [v for v in variants if v.height]
    if not known:
        return None
    fit = [v for v in known if v.height <= max_height]
    return max(fit, key=lambda v: (v.height, v.bandwidth)) if fit else min(known, key=lambda v: (v.height, v.bandwidth))


def available_heights(variants: list[Variant]) -> list[int]:
    """Пункты меню качества: авто + стандартные высоты, которые реально есть (или ближайшие)."""
    hs = sorted({v.height for v in variants if v.height}, reverse=True)
    return [0] + hs


def _looks_like_playlist(url: str, ctype: str) -> bool:
    path = urlsplit(url).path.lower()
    return path.endswith((".m3u8", ".m3u")) or "mpegurl" in ctype.lower()


def probe(url: str, timeout: float = PROBE_TIMEOUT) -> list[Variant]:
    """Скачать и разобрать главный плейлист. Ничего не бросает: при любой ошибке — [].
    Бесконечный поток (TS) не читается: смотрим тип ответа и первые байты."""
    try:
        p = urlsplit(url)
        if p.scheme.lower() not in ("http", "https") or not p.netloc:
            return []
        ctx = ssl.create_default_context()
        opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
        req = urllib.request.Request(url, headers={"User-Agent": STREAM_USER_AGENT, "Accept": "*/*"})
        with opener.open(req, timeout=timeout) as resp:
            final = resp.geturl() or url
            if urlsplit(final).scheme.lower() not in ("http", "https"):
                return []
            ctype = resp.headers.get("Content-Type", "")
            head = resp.read(4096)
            if not head.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"#EXTM3U"):
                return []
            if not _looks_like_playlist(final, ctype) and b"#EXT-X-" not in head:
                return []
            data = head + resp.read(MAX_MASTER_BYTES - len(head))
        return parse_master(data.decode("utf-8", "replace"), final)
    except (OSError, ValueError, urllib.error.URLError, socket.timeout, ssl.SSLError, UnicodeError):
        return []
    except Exception:  # noqa: BLE001 — http.client.* и прочее: качество просто не выбирается
        return []
