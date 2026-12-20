"""Переключение каналов не ждёт остановки прежнего потока VLC: libVLC при stop() ждёт свои потоки
(тяжёлый 4K — секунды, а в Windows окно видео при этом шлёт сообщения окну программы — ожидание
в главном потоке могло зависнуть насовсем). Старый плеер останавливается в фоне, его окно сразу
прячется; новый поток запускается сразу. Плеер VLC имитируется («stop» длится 2 с).
Запуск: python tests/test_vlc_switch.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
import bestiptv.player as P



def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


# --- без VLC (Qt Multimedia): переводится только последний кадр и не чаще, чем позволяет бюджет
from PySide6.QtCore import QSize
from PySide6.QtMultimedia import QVideoFrame, QVideoFrameFormat
sw = P.SinkVideoWidget()
sw.resize(800, 450)
sw.show()


def frame4k():
    f = QVideoFrame(QVideoFrameFormat(QSize(3840, 2160), QVideoFrameFormat.Format_YUV420P))
    f.map(QVideoFrame.WriteOnly)
    f.unmap()
    return f


conv = []
_orig = P.SinkVideoWidget._convert


def counted(self, *a, **k):
    conv.append(time.monotonic())
    _orig(self, *a, **k)


P.SinkVideoWidget._convert = counted
frames = [frame4k() for _ in range(3)]
for i in range(10):
    sw.sink.setVideoFrame(frames[i % 3])         # 4K подряд: первый — сразу, остальные пропускаются
assert len(conv) == 1 and sw._img is not None and sw._src_size == QSize(3840, 2160)
assert sw._img.width() <= 800 * 1.5 * sw.devicePixelRatioF()        # уменьшен под окно
pump(0.3)
assert len(conv) == 2                            # последний пропущенный — показан позже (кадр из sink)
# поток 4K 50 к/с в течение 1 с: перевод занимает не больше ~половины времени, окно отвечает
conv.clear()
t0 = time.monotonic()
ticks = []
while time.monotonic() - t0 < 1.0:
    sw.sink.setVideoFrame(frames[len(ticks) % 3])
    t = time.monotonic()
    app.processEvents()
    ticks.append(time.monotonic() - t)
    time.sleep(0.02)
assert 1 <= len(conv) <= 50 and max(ticks) < 0.5, (len(conv), max(ticks))
# Full HD — каждый кадр сразу и без уменьшения (как раньше)
conv.clear()
fhds = []
for _ in range(5):
    fhd = QVideoFrame(QVideoFrameFormat(QSize(1920, 1080), QVideoFrameFormat.Format_YUV420P))
    fhd.map(QVideoFrame.WriteOnly)
    fhd.unmap()
    fhds.append(fhd)
sw.resize(400, 225)
for fhd in fhds:
    sw.sink.setVideoFrame(fhd)
assert len(conv) == 5 and sw._img.width() == 1920
sw.clear()
assert sw._img is None
sw.close()
P.SinkVideoWidget._convert = _orig
print("qt frames OK")

if not P.HAVE_VLC:
    print("VLC не установлен — проверка VLC пропущена")
    sys.exit(0)


made = []


class FakeMp:
    def __init__(self):
        self.calls, self.stopped, self.released, self.media = [], False, False, None
        self.thread_of_stop = None
        made.append(self)

    def __getattr__(self, name):          # прочие вызовы (громкость, дорожки…) — ничего не делают
        return lambda *a, **k: self.calls.append((name, a)) or 0

    def set_media(self, m):
        self.media = m

    def play(self):
        self.calls.append(("play", ()))

    def get_state(self):
        return P.vlc.State.Playing if self.media and not self.stopped else P.vlc.State.Stopped

    def stop(self):
        self.thread_of_stop = threading.current_thread()
        time.sleep(2.0)                   # «тяжёлый 4K»: остановка долгая
        self.stopped = True

    def release(self):
        self.released = True


class FakeInst:
    def media_player_new(self):
        return FakeMp()

    def media_new(self, url):
        class M:
            def add_option(self, *_):
                pass
        m = M()
        m.url = url
        return m


P._vlc_instance = FakeInst()
p = P.Player()
p.STOP_WAIT_MS = 4000             # здесь прежний поток останавливается медленно, но в срок (≈1,2 с)
p.container.resize(640, 360)
p.container.show()
p.set_volume(40)
pump(0.1)
p.play("http://127.0.0.1:1/a.ts")
pump(0.2)
first, c1 = p._mp, p._canvas
assert first.media.url.endswith("a.ts") and c1 is not None and c1.isVisible()
assert ("audio_set_volume", (40,)) in first.calls
# переключение на другой канал: вызов возвращается сразу, прежний поток останавливается в фоне
t = time.monotonic()
p.play("http://127.0.0.1:1/b.ts")
assert time.monotonic() - t < 0.3, time.monotonic() - t
assert not c1.isVisible() and p._canvas is None and not p._mp     # старое видео спрятано
assert p.state == "opening"
# пока прежний останавливается, к libVLC из окна не обращаемся: всё — заглушки, окно отзывается
assert p.position_ms() == -1 and p.audio_tracks() == [] and p.stream_info() == {}
p.set_volume(55)
p.set_rate(1.0)
p.set_aspect("16:9")
ticks = []
end = time.time() + 1.0
while time.time() < end:
    t = time.monotonic()
    app.processEvents()
    ticks.append(time.monotonic() - t)
    time.sleep(0.01)
assert max(ticks) < 0.2 and not first.stopped and len(made) == 1  # новый плеер ещё не создан
assert ("audio_set_mute", (True,)) in first.calls                 # звук старого — сразу выключен
pump(1.5)
assert first.stopped and first.released and first.thread_of_stop is not threading.main_thread()
second = p._mp
assert second is not first and second.media.url.endswith("b.ts") and ("play", ()) in second.calls
assert ("audio_set_volume", (55,)) in second.calls                # громкость — последняя заданная
assert ("video_set_aspect_ratio", ("16:9",)) in second.calls      # пропорции — тоже
assert p._canvas is not None and p._canvas.isVisible()
pump(0.2)
import shiboken6
assert not shiboken6.isValid(c1)                                  # окно старого плеера удалено
print("switch OK")

# быстрое листание каналов: включится последний, промежуточные не создаются
n0 = len(made)
t = time.monotonic()
for i in range(5):
    p.play(f"http://127.0.0.1:1/c{i}.ts")
assert time.monotonic() - t < 0.5
pump(2.5)
assert len(made) == n0 + 1 and p._mp.media.url.endswith("c4.ts"), [m.media.url for m in made[n0:]]
p.stop()                                                          # «стоп» тоже не ждёт
assert time.monotonic() - t < 3.5 and p.state == "idle" and p._canvas is None
pump(2.5)
assert len(made) == n0 + 1                                        # после «стопа» ничего не включилось
assert P.wait_stopped(5) and all(m.released for m in made)
pump(0.2)
print("fast zapping OK")

# прежний поток завис насовсем: через 4 с новый включается в отдельном экземпляре libVLC
hang = threading.Event()
FakeMp.stop = lambda self: hang.wait(30)
p.STOP_WAIT_MS = 600
P.vlc.Instance = lambda *a: FakeInst()
p.play("http://127.0.0.1:1/d.ts")
pump(0.3)
p.play("http://127.0.0.1:1/e.ts")
pump(0.3)
assert not p._mp
pump(0.6)
assert p._mp and p._mp.media.url.endswith("e.ts") and p._inst is not P._vlc_instance
# выход из программы: зависший поток не задерживает выход больше заданного
p.release()
t = time.monotonic()
assert P.wait_stopped(0.5) is False and time.monotonic() - t < 1.0
hang.set()
assert P.wait_stopped(3)
print("VLC SWITCH OK")
