"""Проверка сети до сервера потока (nettest) и раздел «Сеть и показ» окна информации о потоке.
Локальные серверы: HLS с ограничением скорости (быстрый — запас большой, медленный — интернет
медленнее потока) и непрерывный поток с перерывом в данных.
Запуск: python tests/test_nettest.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SEG = bytes(range(256)) * 1024 * 2          # 512 КБ на сегмент
SEG_DUR = 4.0                                # → поток ≈ 1 Мбит/с
RATE = {"fast": 20_000_000, "slow": 600_000}  # байт/с… (fast) и бит/с ≈ 0.6 Мбит/с (slow)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body: bytes, ctype: str, bps: float | None = None):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if not bps:
            self.wfile.write(body)
            return
        step = 16 * 1024
        for i in range(0, len(body), step):
            self.wfile.write(body[i:i + step])
            time.sleep(step * 8 / bps)

    def do_GET(self):
        path = self.path
        if path == "/master.m3u8":
            self.send(b"#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1000000,RESOLUTION=1280x720\nfast/index.m3u8\n"
                      b"#EXT-X-STREAM-INF:BANDWIDTH=500000,RESOLUTION=640x360\nfast/low.m3u8\n",
                      "application/vnd.apple.mpegurl")
        elif path.endswith(".m3u8"):
            kind = path.split("/")[1]
            body = "#EXTM3U\n#EXT-X-TARGETDURATION:4\n" + "".join(
                f"#EXTINF:{SEG_DUR:.1f},\nseg{i}.ts\n" for i in range(10))
            self.send(body.encode(), "application/vnd.apple.mpegurl")
        elif path.endswith(".ts") and path.startswith(("/fast/", "/slow/")):
            kind = path.split("/")[1]
            self.send(SEG, "video/mp2t", 8 * RATE["fast"] if kind == "fast" else RATE["slow"])
        elif path == "/live.ts":                     # непрерывный поток ~1 Мбит/с с перерывом 2 с
            self.send_response(200)
            self.send_header("Content-Type", "video/mp2t")
            self.end_headers()
            try:
                for i in range(60):
                    self.wfile.write(b"\x47" + bytes(188 * 80 - 1))
                    self.wfile.flush()
                    time.sleep(2.0 if i == 10 else 0.12)
            except OSError:
                pass
        else:
            self.send_error(404)


srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_port}"

from bestiptv import nettest

# --- HLS, быстрый сервер: главный плейлист → лучший вариант → последние сегменты
r = nettest.measure(BASE + "/master.m3u8")
assert not r.error, r.error
assert r.kind == "hls" and r.host == "127.0.0.1" and len(r.connect_ms) == 3 and r.latency_ms < 100
assert len(r.segments) == 3 and all(b == len(SEG) for b, _, _ in r.segments)
assert 900 < r.stream_kbps < 1200, r.stream_kbps            # 512 КБ за 4 с ≈ 1 Мбит/с
assert r.headroom > 5, r.headroom
print("hls fast OK", f"x{r.headroom:.1f}")

# --- HLS, медленный: интернет медленнее потока
r = nettest.measure(BASE + "/slow/index.m3u8")
assert r.kind == "hls" and r.headroom is not None and r.headroom < 1.0, (r.headroom, r.error)
print("hls slow OK", f"x{r.headroom:.2f}")

# --- непрерывный поток: скорость ≈ битрейт, видно перерыв в данных
t = time.monotonic()
r = nettest.measure(BASE + "/live.ts")
assert r.kind == "stream" and r.headroom is None and r.speed_kbps > 0, r
assert r.max_gap_ms > 1500, r.max_gap_ms
assert time.monotonic() - t < 9
print("ts gap OK", f"{r.max_gap_ms:.0f} ms")

# --- ошибки: сервер недоступен — не бросает
r = nettest.measure("http://127.0.0.1:1/x.m3u8")
assert r.error and r.speed_kbps is None
r = nettest.measure("rtsp://example/x")
assert r.error == "unsupported"
print("errors OK")

# --- окно «Информация о потоке»: раздел «Сеть и показ» и вывод
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
from bestiptv.streaminfo import StreamInfoDialog
from bestiptv.i18n import set_language
set_language("ru")


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


class FakePlayer:
    backend_name = "qt"
    buffer_ms = 1000
    state = "playing"
    url = BASE + "/slow/index.m3u8"

    def __init__(self):
        self.shown = 0
        self.stalls = (2, 7.0)

    def stream_info(self):
        self.shown += 12                     # ~12 кадров за обновление (раз в ~0,5 с ниже)
        return {"width": 1920, "height": 1080, "fps": 50.0, "shown_frames": self.shown}

    def stall_stats(self):
        return self.stalls


class Ch:
    name = "TLC HD"
    href = BASE + "/slow/index.m3u8"


from PySide6.QtWidgets import QWidget


class FakeWin(QWidget):
    def __init__(self):
        super().__init__()
        self.player = FakePlayer()
        self.current = Ch()
        self.archive_mode = False
        self.archive_clock = None
        self._rate = 1.0
        self._variants = []
        self._variant_label = ""
        self.s = {"video_quality": 0}

    @staticmethod
    def speed_label(r):
        return f"{r:g}×"


win = FakeWin()
d = StreamInfoDialog(win)
d.timer.stop()
assert d.rows["latency"].text() == "нажмите «Проверить сеть»" or d.net_busy
end = time.time() + 15
while time.time() < end and (d.net is None or d.net_busy):     # HLS — проверка запускается сама
    pump(0.1)
assert d.net is not None and d.net.kind == "hls"
for _ in range(5):
    d.refresh()
    pump(0.5)
rows = {k: d.rows[k].text() for k in ("latency", "speed", "headroom", "stalls", "frames", "verdict")}
assert "ms" in rows["latency"] and "bit/s" in rows["speed"] and rows["headroom"].startswith("×0."), rows
assert rows["stalls"] == "2 раз, всего 7 с", rows["stalls"]
assert "/ 50 к/с" in rows["frames"], rows["frames"]
v = rows["verdict"]
assert "Интернет медленнее потока" in v, v
assert "Компьютер не успевает" not in v                   # при остановках сети — не вина компьютера
assert "Сеть и показ" in d.text() or "Вывод:" in d.text()
assert "Вывод: " in d.text() and "Запас скорости: ×0." in d.text()
print("dialog slow OK")

# компьютер не успевает: сеть быстрая, остановок нет, кадров 24 из 50
win.player.url = Ch.href = BASE + "/master.m3u8"
win.player.stalls = (0, 0.0)
d.run_net_test()
end = time.time() + 15
while time.time() < end and d.net_busy:
    pump(0.1)
for _ in range(5):
    d.refresh()
    pump(0.5)
v = d.rows["verdict"].text()
assert "Компьютер не успевает показывать видео" in v and "Интернет" not in v, v
print("dialog decode OK")

# всё хорошо
FakePlayer.stream_info = lambda self: (setattr(self, "shown", self.shown + 25) or
                                       {"fps": 50.0, "shown_frames": self.shown})
d._frames_hist.clear()
for _ in range(5):
    d.refresh()
    pump(0.5)
assert d.rows["verdict"].text() == "Проблем не видно", d.rows["verdict"].text()
d.close()
print("NETTEST OK")
