"""Пауза, когда плеер (VLC) не может поставить поток на паузу: «мягкая» пауза — кадр на экране,
поток остановлен; «Продолжить» — эфир с момента паузы через архив (или эфир), архив — с той же секунды.
Запуск: python tests/test_soft_pause.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)

from fake_source import FakeSource
from bestiptv.modern import ModernWindow
from bestiptv.storage import Settings


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


api = FakeSource()
st = Settings()
st.data.update(open_startup=False, mica=False)
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
pump(1.5)
ch = next(c for c in w.channels if c.have_archive)
pl = w.player
pl.can_pause = lambda: False                       # как VLC с прямым эфиром
calls = []
real_play = w.play_channel
w.play_channel = lambda c, archive_start=None, program=None: (calls.append((c.uid, archive_start)),
                                                               real_play(c, archive_start, program))
real_play(ch)
pump(0.3)
pl._set_state("playing")                           # поток «играет»

# --- пауза эфира: «мягкая»
w.toggle_play()
pump(0.3)
assert pl.soft_paused and pl.state == "paused", (pl.soft_paused, pl.state)
assert pl._stack.currentWidget() is pl.still
assert w._live_paused_at is not None
w._live_paused_at -= 120                           # «прошло 2 минуты»
paused_at = int(w._live_paused_at)
w.toggle_play()
pump(0.3)
assert calls[-1] == (ch.uid, paused_at), calls[-1]   # с момента паузы через архив
assert w.archive_mode and not pl.soft_paused and pl._stack.currentWidget() is pl.surface
print("live soft pause → archive OK")

# --- пауза в архиве: продолжение с той же секунды
pl._set_state("playing")
pos = int(w.current_position())
w.toggle_play()
pump(0.3)
assert pl.soft_paused
time.sleep(1.2)
w.toggle_play()
pump(0.3)
assert calls[-1][0] == ch.uid and abs(calls[-1][1] - pos) <= 1, (calls[-1], pos)
print("archive soft pause OK")

# --- короткая пауза эфира — просто эфир
real_play(ch)
pump(0.2)
pl._set_state("playing")
w.toggle_play()
pump(0.3)
assert pl.soft_paused
n = len(calls)
w.toggle_play()
pump(0.3)
assert calls[n] == (ch.uid, None) and not w.archive_mode
print("short pause → live OK")

# --- канал без архива: эфир
ch2 = next((c for c in w.channels if not c.have_archive), None)
if ch2 is not None:
    real_play(ch2)
    pump(0.2)
    pl._set_state("playing")
    w.toggle_play()
    pump(0.3)
    assert pl.soft_paused
    w._live_paused_at = (w._live_paused_at or time.time()) - 300
    w.toggle_play()
    pump(0.3)
    assert calls[-1] == (ch2.uid, None)
    print("no archive → live OK")

# --- плеер умеет паузу, но VLC «промолчал» (поток играет) — через 0,7 с «мягкая» пауза
pl.can_pause = lambda: True
pl.backend_name = "vlc"
real_play(ch)
pump(0.2)
pl._set_state("playing")
pl.toggle_pause = lambda: None                      # ничего не происходит
w.toggle_play()
pl._set_state("playing")                            # (поток здесь ненастоящий — состояние задаём сами)
w._check_paused()
pump(0.3)
assert pl.soft_paused and pl.state == "paused"
# переключили канал на паузе — пауза снимается
real_play(ch)
pump(0.2)
assert not pl.soft_paused and pl._stack.currentWidget() is pl.surface

# --- настоящая пауза VLC, а поток оборвался на паузе (сервер закрыл соединение) — НЕ в эфир
pl.toggle_pause = lambda: pl._set_state("paused" if pl.state != "paused" else "playing")
if hasattr(pl, "_poll"):
    pl._poll.stop()                                    # состояние задаём сами (поток здесь ненастоящий)
for bad in ("ended", "error"):
    real_play(ch)
    pump(0.2)
    pl._set_state("playing")
    w.toggle_play()
    pump(0.1)
    assert pl.state == "paused" and not pl.soft_paused and w._live_paused_at is not None, (pl.state, pl.soft_paused, w._live_paused_at)
    w._live_paused_at -= 300
    paused_at = int(w._live_paused_at)
    n = len(calls)
    pl._set_state(bad)                                 # VLC: поток кончился / ошибка
    pump(0.4)
    assert len(calls) == n, calls[n:]                  # никакого переподключения к эфиру
    assert not w._reconnect_timer.isActive()
    assert pl.soft_paused and pl.state == "paused", (pl.soft_paused, pl.state)
    w.toggle_play()
    pump(0.3)
    assert calls[-1] == (ch.uid, paused_at), (calls[-1], paused_at)
    print(f"stream {bad} during pause → resume from pause point OK")

# --- на паузе сменилось звуковое устройство (поток надо переоткрыть) — пауза остаётся
real_play(ch)
pump(0.2)
pl._set_state("playing")
w.toggle_play()
pump(0.1)
w._live_paused_at -= 200
paused_at = int(w._live_paused_at)
n = len(calls)
pl.restartNeeded.emit()
pump(0.4)
assert len(calls) == n and pl.soft_paused, calls[n:]
w.toggle_play()
pump(0.3)
assert calls[-1] == (ch.uid, paused_at)
print("audio device change during pause → stays paused OK")

# --- пауза в архиве, поток оборвался — продолжение с той же секунды
real_play(ch, archive_start=int(time.time()) - 3600)
pump(0.2)
pl._set_state("playing")
pos = int(w.current_position())
w.toggle_play()
pump(0.1)
pl._set_state("ended")
pump(0.4)
assert pl.soft_paused
w.toggle_play()
pump(0.3)
assert calls[-1][0] == ch.uid and abs(calls[-1][1] - pos) <= 1, (calls[-1], pos)
print("archive pause + stream ended → same second OK")
w.close()
pump(0.2)
print("SOFT PAUSE OK")
