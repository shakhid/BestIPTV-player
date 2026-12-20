"""Поток долго не начинается — подсказка «Медленное соединение…» по центру видео; заиграл — исчезает.
Прежний поток ждём недолго (1,5 с). Запуск: python tests/test_slow_start.py"""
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
from bestiptv import player as P, ui_bar
from fake_source import FakeSource
from bestiptv.modern import ModernWindow
from bestiptv.storage import Settings
from bestiptv.i18n import set_language
set_language("ru")
assert P.Player.STOP_WAIT_MS == 1500 and ui_bar.SLOW_START_MS == 5000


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
pump(1.2)
w._slow_timer.setInterval(300)
w.current = w.channels[0]                    # (без настоящего потока — состояния задаём сами)
pl = w.player
pl._set_state("opening")
pump(0.15)
assert not w.ov_slow.isVisible()                   # ещё рано
pl._set_state("buffering")
pump(0.35)
assert w.ov_slow.isVisible() and "Медленное соединение" in w.ov_slow.text(), w.ov_slow.text()
g, v = w.ov_slow.geometry(), w.video.rect()
assert v.contains(g) and abs(g.center().x() - v.center().x()) <= 2   # по центру видео
pl._set_state("playing")
pump(0.05)
assert not w.ov_slow.isVisible()
# новый канал — отсчёт заново; ошибка/остановка — подсказка исчезает
pl._set_state("opening")
pump(0.4)
assert w.ov_slow.isVisible()
w._slow_watch("opening")                          # переключили канал (как в play_channel)
assert not w.ov_slow.isVisible()
pump(0.4)
assert w.ov_slow.isVisible()
pl._set_state("idle")
assert not w.ov_slow.isVisible() and not w._slow_timer.isActive()
w.close()
pump(0.2)
print("SLOW START OK")
