"""Проверка сети до сервера потока: почему видео останавливается.

Что измеряется (в фоновом потоке, не дольше ~10 с):
- DNS — сколько ищется адрес сервера;
- задержка — время установки TCP-соединения с сервером (3 раза, как «пинг»);
- ответ сервера — время до первого байта ответа на запрос потока;
- HLS (m3u8): скачиваются последние сегменты потока — видно и скорость загрузки, и битрейт
  потока (байты сегмента / его длительность), а значит — запас: во сколько раз интернет быстрее,
  чем нужно потоку. Запас меньше 1 — видео будет останавливаться;
- непрерывный поток (TS): несколько секунд читаются данные. Сервер отдаёт такой поток со скоростью
  показа, поэтому скорость ≈ битрейт потока, а запас не измерить; зато видно самый долгий
  перерыв в данных — если он больше секунды-двух, поток прерывается на стороне сервера или сети.

Для HLS это обычные запросы сегментов. Непрерывный поток открывается вторым подключением —
у провайдеров с ограничением одновременных подключений это может на секунду прервать просмотр,
поэтому такая проверка запускается только кнопкой."""
from __future__ import annotations

import re
import socket
import ssl
import time
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

from .hls import STREAM_USER_AGENT, parse_master

TIMEOUT = 6
TS_SECONDS = 5.0
HLS_SEGMENTS = 3
MAX_BYTES = 60 * 1024 * 1024
_EXTINF = re.compile(r"#EXTINF:\s*([\d.]+)")


@dataclass
class NetResult:
    host: str = ""
    ip: str = ""
    kind: str = ""                       # "hls" | "stream"
    dns_ms: float | None = None
    connect_ms: list[float] = field(default_factory=list)
    ttfb_ms: float | None = None
    speed_kbps: float | None = None      # скорость загрузки
    stream_kbps: float | None = None     # битрейт потока (HLS: по сегментам)
    segments: list[tuple[int, float, float]] = field(default_factory=list)   # (байт, загрузка с, длительность с)
    max_gap_ms: float | None = None      # непрерывный поток: самый долгий перерыв в данных
    error: str = ""

    @property
    def latency_ms(self) -> float | None:
        return min(self.connect_ms) if self.connect_ms else None

    @property
    def headroom(self) -> float | None:
        """Во сколько раз скорость загрузки больше битрейта потока (только HLS)."""
        if self.kind == "hls" and self.speed_kbps and self.stream_kbps:
            return self.speed_kbps / self.stream_kbps
        return None


def _opener():
    return urllib.request.build_opener(urllib.request.HTTPSHandler(context=ssl.create_default_context()))


def _get(opener, url: str):
    req = urllib.request.Request(url, headers={"User-Agent": STREAM_USER_AGENT, "Accept": "*/*"})
    return opener.open(req, timeout=TIMEOUT)


def _media_playlist(text: str, base: str) -> list[tuple[float, str]]:
    """Сегменты плейлиста варианта: [(длительность с, адрес)]."""
    out, dur = [], None
    for raw in text.splitlines():
        line = raw.strip()
        m = _EXTINF.match(line)
        if m:
            dur = float(m.group(1))
            continue
        if line and not line.startswith("#") and dur is not None:
            url = urljoin(base, line)
            if urlsplit(url).scheme.lower() in ("http", "https"):
                out.append((dur, url))
            dur = None
    return out


def measure(url: str) -> NetResult:
    """Проверить сеть до сервера потока url. Ничего не бросает: ошибка — в NetResult.error."""
    r = NetResult()
    try:
        p = urlsplit(url)
        if p.scheme.lower() not in ("http", "https") or not p.hostname:
            r.error = "unsupported"
            return r
        r.host = p.hostname
        port = p.port or (443 if p.scheme.lower() == "https" else 80)
        t = time.monotonic()
        infos = socket.getaddrinfo(r.host, port, type=socket.SOCK_STREAM)
        r.dns_ms = (time.monotonic() - t) * 1000
        family, _, _, _, addr = infos[0]
        r.ip = addr[0]
        for _ in range(3):
            t = time.monotonic()
            try:
                with socket.socket(family, socket.SOCK_STREAM) as s:
                    s.settimeout(TIMEOUT)
                    s.connect(addr)
                r.connect_ms.append((time.monotonic() - t) * 1000)
            except OSError:
                pass
        opener = _opener()
        t = time.monotonic()
        with _get(opener, url) as resp:
            r.ttfb_ms = (time.monotonic() - t) * 1000
            final = resp.geturl() or url
            head = resp.read(4096)
            if head.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"#EXTM3U"):
                r.kind = "hls"
                text = (head + resp.read(512 * 1024)).decode("utf-8", "replace")
            else:
                r.kind = "stream"
                _read_stream(r, resp, len(head))
                return r
        variants = parse_master(text, final)
        if variants or "#EXT-X-STREAM-INF" in text:
            if not variants:                     # один вариант
                m = re.search(r"#EXT-X-STREAM-INF[^\n]*\n\s*([^#\s][^\n]*)", text)
                vurl = urljoin(final, m.group(1).strip()) if m else ""
            else:
                vurl = variants[0].url           # лучший вариант — самый тяжёлый для сети
            if not vurl:
                r.error = "no segments"
                return r
            with _get(opener, vurl) as resp:
                final = resp.geturl() or vurl
                text = resp.read(512 * 1024).decode("utf-8", "replace")
        segs = _media_playlist(text, final)[-HLS_SEGMENTS:]
        if not segs:
            r.error = "no segments"
            return r
        total_b = 0
        total_t = total_d = 0.0
        for dur, surl in segs:
            t = time.monotonic()
            n = 0
            with _get(opener, surl) as resp:
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    n += len(chunk)
                    if total_b + n > MAX_BYTES:
                        break
            el = max(1e-3, time.monotonic() - t)
            r.segments.append((n, el, dur))
            total_b, total_t, total_d = total_b + n, total_t + el, total_d + dur
            if total_t > 12 or total_b > MAX_BYTES:
                break
        if total_b and total_t:
            r.speed_kbps = total_b * 8 / total_t / 1000
        if total_b and total_d:
            r.stream_kbps = total_b * 8 / total_d / 1000
    except Exception as e:  # noqa: BLE001 — сеть: любая ошибка — результат проверки
        r.error = f"{type(e).__name__}: {str(e)[:160]}"
    return r


def _read_stream(r: NetResult, resp, already: int) -> None:
    """Непрерывный поток: читать TS_SECONDS, считать скорость и самый долгий перерыв."""
    t0 = last = time.monotonic()
    n = already
    gap = 0.0
    while time.monotonic() - t0 < TS_SECONDS and n < MAX_BYTES:
        try:
            chunk = resp.read1(64 * 1024)
        except (socket.timeout, TimeoutError):
            gap = max(gap, time.monotonic() - last)
            break
        if not chunk:
            break
        now = time.monotonic()
        gap = max(gap, now - last)
        last = now
        n += len(chunk)
    el = max(1e-3, time.monotonic() - t0)
    r.speed_kbps = n * 8 / el / 1000
    r.stream_kbps = r.speed_kbps
    r.max_gap_ms = gap * 1000
