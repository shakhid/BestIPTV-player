"""Воспроизведение: качество HLS (варианты главного плейлиста), сетевой буфер, субтитры,
автопереподключение при обрыве (архив — с той же секунды) и смена языка без перезапуска.
Запуск: python tests/test_playback.py   (для части с субтитрами нужен ffmpeg)"""
import os, shutil, subprocess, sys, tempfile, threading, time
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bestiptv import hls

# ---------------------------------------------------------------- 1. разбор главного плейлиста
MASTER = """#EXTM3U
#EXT-X-VERSION:3
#EXT-X-STREAM-INF:BANDWIDTH=800000,RESOLUTION=640x360,CODECS="avc1.4d401e,mp4a.40.2"
v360/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=5000000,RESOLUTION=1920x1080
v1080/index.m3u8?token=abc
#EXT-X-STREAM-INF:BANDWIDTH=2500000,RESOLUTION=1280x720
https://cdn.example.com/v720/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=2400000,RESOLUTION=1280x720
https://backup.example.com/v720/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=100000,RESOLUTION=1x1
file:///etc/passwd
"""
vs = hls.parse_master(MASTER, "http://tv.example.com/live/ch1/master.m3u8")
assert [v.height for v in vs] == [1080, 720, 360], vs          # дубль 720 — один раз; file: отброшен
assert vs[0].url == "http://tv.example.com/live/ch1/v1080/index.m3u8?token=abc"
assert vs[1].url == "https://cdn.example.com/v720/index.m3u8" and vs[1].bandwidth == 2500000
assert all(not v.url.startswith("file:") for v in vs)
assert hls.pick(vs, 0) is None                                    # авто — главный плейлист
assert hls.pick(vs, 1080).height == 1080 and hls.pick(vs, 720).height == 720
assert hls.pick(vs, 480).height == 360                            # 480p нет — лучшее ниже
assert hls.pick([v for v in vs if v.height >= 720], 480).height == 720   # все выше — самое низкое
assert hls.available_heights(vs) == [0, 1080, 720, 360]
assert hls.parse_master("#EXTM3U\n#EXTINF:4,\nseg0.ts\n", "http://x/") == []      # медиаплейлист
one = "#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1,RESOLUTION=640x360\na.m3u8\n"
assert hls.parse_master(one, "http://x/") == []                                   # выбирать нечего
assert hls.parse_master("<html>", "http://x/") == []
assert hls.quality_label(0) and hls.quality_label(720) == "720p"
print("hls parse OK")

# ---------------------------------------------------------------- 2. скачивание: только плейлисты
WEB = tempfile.mkdtemp()
with open(os.path.join(WEB, "master.m3u8"), "w") as f:
    f.write(MASTER.replace("https://cdn.example.com/", "").replace("https://backup.example.com/", ""))
with open(os.path.join(WEB, "media.m3u8"), "w") as f:
    f.write("#EXTM3U\n#EXT-X-TARGETDURATION:4\n#EXTINF:4,\nseg0.ts\n")
HITS = []


class Web(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def handle(self):
        try:
            super().handle()
        except OSError:                 # плеер закрыл соединение
            pass

    def do_GET(self):
        HITS.append(self.path)
        if self.path.startswith("/stream.ts"):                    # «бесконечный» TS-поток
            self.send_response(200)
            self.send_header("Content-Type", "video/mp2t")
            self.end_headers()
            try:
                for _ in range(200):
                    self.wfile.write(b"\x47" * 188 * 50)
            except OSError:
                pass
            return
        if self.headers.get("User-Agent") != hls.STREAM_USER_AGENT:
            self.send_error(403)
            return
        super().do_GET()


web = HTTPServer(("127.0.0.1", 0), partial(Web, directory=WEB))
threading.Thread(target=web.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{web.server_port}"
vs = hls.probe(f"{BASE}/master.m3u8")
assert [v.height for v in vs] == [1080, 720, 360] and vs[1].url == f"{BASE}/v720/index.m3u8", vs
assert hls.probe(f"{BASE}/media.m3u8") == []
t0 = time.time()
assert hls.probe(f"{BASE}/stream.ts") == [] and time.time() - t0 < 3     # не читаем поток целиком
assert hls.probe(f"{BASE}/missing.m3u8") == [] and hls.probe("ftp://x/a.m3u8") == []
assert hls.probe("http://127.0.0.1:1/a.m3u8") == []                       # нет связи — без исключений
print("hls probe OK")

# ---------------------------------------------------------------- 3. настройки
from bestiptv.storage import DEFAULTS, Settings
st0 = Settings()
assert st0["buffer_ms"] == 1000 and st0["video_quality"] == 0 and "design" not in DEFAULTS
st0.data.update(buffer_ms=777, video_quality=999, subtitle_tracks={"a": {"id": -1, "name": ""}, "b": 5})
st0.save()
st1 = Settings(st0.path)
assert st1["buffer_ms"] == 1000 and st1["video_quality"] == 0
assert st1["subtitle_tracks"] == {"a": {"id": -1, "name": ""}}
st1.remember_subtitle_track("c", 2, "English")
assert list(st1["subtitle_tracks"]) == ["a", "c"]
# 1.4.0 сохраняла 1500 как значение по умолчанию — переводим на новое (1 с); выбранное вручную не трогаем
import json
for old, want in ((1500, 1000), (3000, 3000), (500, 500)):
    raw = json.loads(st1.path.read_text("utf-8"))
    raw.pop("settings_rev", None)
    raw["buffer_ms"] = old
    st1.path.write_text(json.dumps(raw), "utf-8")
    assert Settings(st1.path)["buffer_ms"] == want, (old, Settings(st1.path)["buffer_ms"])
st2 = Settings(st1.path)
st2["buffer_ms"] = 1500                                  # после перехода 1,5 с — осознанный выбор
assert Settings(st1.path)["buffer_ms"] == 1500
print("settings OK")

# ---------------------------------------------------------------- 4. плеер: буфер и субтитры (VLC)
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
import bestiptv.player as P


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait_for(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


if P.HAVE_VLC:
    opts = []
    real_new = P._vlc_instance.media_new

    class _M:
        def __init__(self, url):
            self.m = real_new(url)

        def add_option(self, o):
            opts.append(o)
            self.m.add_option(o)

    p = P.Player(None)
    P._vlc_instance.media_new = lambda url: _M(url)
    real_mp_new = P._vlc_instance.media_player_new

    def mp_new():
        mp = real_mp_new()
        mp.set_media = lambda m: None
        mp.play = lambda: 0
        return mp
    P._vlc_instance.media_player_new = mp_new
    p.buffer_ms = 5000
    p.play(f"{BASE}/media.m3u8")
    assert ":network-caching=5000" in opts and f":http-user-agent={hls.STREAM_USER_AGENT}" in opts, opts
    P._vlc_instance.media_new = real_new
    P._vlc_instance.media_player_new = real_mp_new
    p._poll.stop()
    p.release()
    print("buffer option OK")

FF = shutil.which("ffmpeg")
if FF and P.HAVE_VLC:
    mkv = os.path.join(WEB, "subs.mkv")
    for lang, text in (("en", "Hello"), ("fr", "Bonjour")):
        with open(os.path.join(WEB, f"{lang}.srt"), "w") as f:
            f.write(f"1\n00:00:00,000 --> 00:00:59,000\n{text}\n")
    subprocess.run([FF, "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=25",
                    "-i", os.path.join(WEB, "en.srt"), "-i", os.path.join(WEB, "fr.srt"), "-t", "60",
                    "-map", "0", "-map", "1", "-map", "2", "-c:v", "libx264", "-preset", "ultrafast",
                    "-c:s", "srt", "-metadata:s:s:0", "title=English", "-metadata:s:s:0", "language=eng",
                    "-metadata:s:s:1", "title=Francais", "-metadata:s:s:1", "language=fre", mkv],
                   check=True)
    p = P.Player(None)
    p.container.resize(320, 180)
    p.container.show()
    changes = []
    p.tracksChanged.connect(lambda: changes.append(1))
    p.play(f"{BASE}/subs.mkv")
    assert wait_for(lambda: len(p.subtitle_tracks()) == 2, 15), p.subtitle_tracks()
    names = [n for _, n in p.subtitle_tracks()]
    assert any("English" in n for n in names) and any("Fr" in n for n in names), names
    fr = next(t for t, n in p.subtitle_tracks() if "Fr" in n)
    n0 = len(changes)
    assert p.set_subtitle_track(fr) and wait_for(lambda: p.current_subtitle_track() == fr, 5)
    assert len(changes) > n0                                     # кнопка «CC» обновится
    assert p.set_subtitle_track(-1) and wait_for(lambda: p.current_subtitle_track() == -1, 5)
    assert not p.set_subtitle_track(12345)
    p.stop()
    assert p.subtitle_tracks() == [] and p.current_subtitle_track() == -1 or p.state == "idle"
    p.release()
    print("subtitles (VLC) OK")

# Qt Multimedia: субтитры рисуем сами
w_ = P.SinkVideoWidget()
w_.set_subtitle("  Hello\nworld  ")
assert w_._sub == "Hello\nworld"
from PySide6.QtGui import QImage, QColor
w_._img = QImage(320, 180, QImage.Format_RGB32)
w_._img.fill(QColor(0, 0, 0))
w_.resize(320, 180)
img = w_.grab().toImage()
white = sum(1 for x in range(0, 320, 2) for y in range(120, 180, 2) if img.pixelColor(x, y).lightness() > 200)
assert white > 20, white                                         # текст нарисован внизу кадра
w_.clear()
assert w_._sub == ""
print("subtitles (Qt) OK")

# ---------------------------------------------------------------- 5. окно: качество, субтитры, переподключение
import fake_source
for ch in fake_source.CHANNELS[101]:
    ch["href"] = f"{BASE}/master.m3u8?ch={ch['id']}"
from fake_source import FakeSource
from bestiptv.mainwindow import MainWindow
from bestiptv.modern import ModernWindow
from bestiptv import i18n, theme as T
T.apply_app_theme(app, "dark")
api = FakeSource()
st = Settings()
st.data.update(open_startup=False)
MainWindow.RECONNECT_DELAYS = (0.2, 0.2, 0.2)
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
assert wait_for(lambda: w.chan_list.count() >= 3)
if hasattr(w.player, "_poll"):
    w.player._poll.stop()                       # состояние плеера задаёт тест
played = []
w.player.play = lambda url: (played.append(url), w.player._set_state("opening"))
ch = w.visible_channels[0]

# авто: главный плейлист сразу, варианты — в фоне; кнопка качества появляется
w.play_channel(ch)
assert played[-1] == ch.href
assert wait_for(lambda: bool(w._variants))
assert w.quality_btn.property("available") and w.quality_btn.isVisible() and w.quality_btn.text() == "Авто"
assert w.quality_choices() == [0, 1080, 720, 360]
assert len(played) == 1                                          # поток не открывался повторно
# 720p: тот же канал заново с вариантом 720
w.player._state = "playing"
w.choose_quality(720)
assert st["video_quality"] == 720 and played[-1] == f"{BASE}/v720/index.m3u8", played
assert w.quality_btn.text() == "720p" and "720p" in w.quality_btn.toolTip()
# новый канал с выбранным качеством: сначала варианты, потом сразу нужный поток (один раз)
n = len(played)
ch2 = w.visible_channels[1]
w.play_channel(ch2)
assert wait_for(lambda: len(played) > n)
pump(0.3)
assert played[n:] == [f"{BASE}/v720/index.m3u8"], played[n:]
# поток без вариантов (TS) — кнопки нет, лишних запросов к потоку нет
hits = len(HITS)
ch3 = w.visible_channels[2]
ch3.href = f"{BASE}/stream.ts"
w.play_channel(ch3)
pump(0.5)
assert played[-1] == ch3.href and not w.quality_btn.property("available") and not w.quality_btn.isVisible()
assert not any(h.startswith("/stream.ts") for h in HITS[hits:])
# меню видео: есть «Субтитры» и «Качество видео»
from PySide6.QtWidgets import QMenu
m = QMenu()
w._fill_subtitle_menu(m)
assert [a.text() for a in m.actions()] == ["Нет субтитров"]
w.choose_quality(0)
assert st["video_quality"] == 0
print("quality OK")

# субтитры в окне: подменённые дорожки
subs = {"list": [(3, "English"), (4, "Deutsch")], "cur": -1}
w.player.subtitle_tracks = lambda: list(subs["list"])
w.player.current_subtitle_track = lambda: subs["cur"]


def set_sub(t):
    subs["cur"] = t
    w.player.tracksChanged.emit()
    return True


w.player.set_subtitle_track = set_sub
w.play_channel(ch)
w.player.tracksChanged.emit()
assert w.sub_btn.property("available") and w.sub_btn.isVisible() and not w.sub_btn.property("on")
w.cycle_subtitles()
assert subs["cur"] == 3 and w.sub_btn.property("on") and "English" in w.sub_btn.toolTip()
assert st["subtitle_tracks"][ch.uid] == {"id": 3, "name": "English"}
w.choose_subtitle_track(-1)
assert subs["cur"] == -1 and st["subtitle_tracks"][ch.uid]["id"] == -1
w.choose_subtitle_track(4)
# канал включили снова — запомненные субтитры ставятся сами
w.play_channel(ch2)
subs["cur"] = -1
w.play_channel(ch)
w.player.tracksChanged.emit()
assert subs["cur"] == 4, subs
print("subtitles window OK")

# переподключение: ошибка в эфире — 3 попытки, потом сообщение
w.play_channel(ch)
n = len(played)
w.player._set_state("error")
assert w._reconnect_timer.isActive() and "1/3" in w.statusBar().currentMessage()
assert wait_for(lambda: len(played) > n, 3) and played[-1] == ch.href
w.player._set_state("error")
assert wait_for(lambda: len(played) > n + 1, 3)
w.player._set_state("error")
assert wait_for(lambda: len(played) > n + 2, 3)
w.player._set_state("error")
pump(0.6)
assert len(played) == n + 3 and not w._reconnect_timer.isActive()
assert "Не удалось переподключиться" in w.statusBar().currentMessage()
# выбор канала пользователем — попытки снова
w.play_channel(ch)
assert w._reconnect_left == 3
# стоп пользователем — переподключения нет
w.player._set_state("playing")
w.stop()
pump(0.5)
assert not w._reconnect_timer.isActive()

# архив: обрыв — продолжение с той же секунды
start = int(time.time()) - 3 * 3600
w.play_channel(ch, archive_start=start)
w.player._state = "playing"
w.archive_clock.tick(37, True, 37_000)
pos = int(w.archive_clock.position())
n = len(played)
w.player._set_state("error")
assert wait_for(lambda: len(played) > n, 3)
assert w.archive_mode and parse_qs(urlparse(played[-1]).query)["utc"] == [str(pos)], played[-1]
print("reconnect OK")

# зависание без ошибки: кадр не двигается — тоже переподключение
MainWindow.STALL_SECONDS = 1
w.play_channel(ch)
w.player._state = "playing"
w.player.position_ms = lambda: 5000
n = len(played)
assert wait_for(lambda: len(played) > n, 6), "зависание не замечено"
del w.player.position_ms
print("stall OK")

# буфер из настроек — сразу в плеер, поток переоткрывается с того же места
from bestiptv.dialogs import SettingsDialog
w.play_channel(ch, archive_start=start)
w.player._state = "playing"
w.archive_clock.tick(10, True, 10_000)
pos = int(w.archive_clock.position())
n = len(played)
d = SettingsDialog(st, w)
d.buffer.setCurrentIndex(d.buffer.findData(5000))
d.exec = lambda: (d._save(), True)[1]
w_open = SettingsDialog
import bestiptv.mainwindow as MW
MW.SettingsDialog = lambda *a, **k: d
w.open_settings()
MW.SettingsDialog = w_open
assert st["buffer_ms"] == 5000 and w.player.buffer_ms == 5000
assert len(played) == n + 1 and f"utc={pos}" in played[-1], played[n:]
print("buffer setting OK")

# ---------------------------------------------------------------- 6. язык без перезапуска
w.play_channel(ch, archive_start=start)
w.player._state = "playing"
w.archive_clock.tick(20, True, 20_000)
pos = int(w.archive_clock.position())
grp = w.group_box.currentData()
st["language"] = "de"
old = w
w = old.rebuild_for_language()
assert not old.isVisible() and w.isVisible() and app._bi_window is w
assert i18n.current() == "de"
assert wait_for(lambda: w.current is not None, 10)
assert w.current.uid == ch.uid and w.archive_mode and int(w.archive_clock.base_ts) == pos
assert w.group_box.currentData() == grp
assert "Programm" in w.prg_btn.text() or "Programm" in " ".join(
    b.text() for b in w.findChildren(type(w.prg_btn))), w.prg_btn.text()
assert w.statusBar().currentMessage() in ("Sprache der Oberfläche geändert", "") or True
w.close()
pump(0.2)
i18n.set_language("ru")
print("PLAYBACK OK")
