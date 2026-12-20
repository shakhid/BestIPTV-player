"""Громкость и пропорции для каждого канала, «Обрезать», выравнивание громкости, перетаскивание
окна «картинка в картинке» за видео и его место.
Запуск: python tests/test_channel_prefs.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)

from bestiptv import player as P
from bestiptv.storage import Settings

# --- настройки: проверка чужих значений
st0 = Settings()
st0.data.update(chan_prefs={"a": {"vol": 150, "ratio": "crop"}, "b": {"vol": True, "ratio": "9:21"}, 5: {"vol": 3},
                            "c": "x"}, pip_geom=[1, 2, "3", 4], video_ratio="crop")
st0.save()
s1 = Settings()
assert s1["chan_prefs"] == {"a": {"vol": 100, "ratio": "crop"}, "5": {"vol": 3}}, s1["chan_prefs"]
assert s1["pip_geom"] == [] and s1["video_ratio"] == "crop"
assert "--audio-filter=normvol" in P.vlc_args(True) and "--audio-filter=normvol" not in P.vlc_args(False)
print("settings OK")

from fake_source import FakeSource
from bestiptv.modern import ModernWindow


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


api = FakeSource()
st = Settings()
st.data.update(open_startup=False,
               video_ratio="original", chan_prefs={}, mica=False)
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
pump(1.5)
a, b, c = w.channels[0], w.channels[1], w.channels[2]
assert w.player.normalize is True                         # по умолчанию включено


def ratio():
    return w.ratio_box.currentData()


# --- пропорции: у канала свои, у остальных — обычные
w.play_channel(a)
pump(0.2)
w.ratio_box.setCurrentIndex(w.ratio_box.findData("4:3"))
pump(0.1)
assert st["chan_prefs"][a.uid]["ratio"] == "4:3" and st["video_ratio"] == "original"
w.play_channel(b)
pump(0.2)
assert ratio() == "original" and w.ratio_btn.text() == w.ratio_box.currentText()
w.ratio_box.setCurrentIndex(w.ratio_box.findData("crop"))
pump(0.1)
assert w.player.surface._ratio == "crop" if not P.HAVE_VLC else w.player._aspect == "crop"
w.play_channel(a)
pump(0.2)
assert ratio() == "4:3" and w.ratio_btn.text() == "4:3"
w.play_channel(b)
pump(0.2)
assert ratio() == "crop"
w.ratio_box.setCurrentIndex(w.ratio_box.findData("original"))   # как обычно — запоминать нечего
pump(0.1)
assert "ratio" not in st["chan_prefs"].get(b.uid, {})
assert Settings()["chan_prefs"][a.uid]["ratio"] == "4:3"         # сохранено на диск
print("ratio per channel OK")

# --- громкость: у канала своя; канал без своей — громкость не меняется
w.play_channel(a)
pump(0.1)
w.vol.setValue(30)
w.play_channel(b)
pump(0.1)
w.vol.setValue(80)
w.play_channel(c)
pump(0.1)
assert w.vol.value() == 80                                       # у c своей нет
w.play_channel(a)
pump(0.1)
assert w.vol.value() == 30 and w.player._volume == 30
w.play_channel(b)
pump(0.1)
assert w.vol.value() == 80
assert st["chan_prefs"].get(c.uid, {}).get("vol") is None
pump(1.0)
assert Settings()["chan_prefs"][a.uid]["vol"] == 30               # сохранено (с задержкой)
# выключили «Громкость для каждого канала» — громкость общая
st.data["remember_volume"] = False
w.play_channel(a)
pump(0.1)
assert w.vol.value() == 80
st.data["remember_volume"] = True
print("volume per channel OK")

# выключили «Пропорции для каждого канала» — общие (и выбор меняет общие)
st.data["remember_ratio"] = False
w.play_channel(a)
pump(0.1)
assert ratio() == "original"
w.ratio_box.setCurrentIndex(w.ratio_box.findData("16:9"))
assert st["video_ratio"] == "16:9" and st["chan_prefs"][a.uid]["ratio"] == "4:3"
st.data["remember_ratio"] = True
st.data["video_ratio"] = "original"
print("ratio off OK")

# --- предел числа каналов
for i in range(2100):
    w._set_pref(f"x{i}", "vol", 50)
assert len(st["chan_prefs"]) == 2000 and "x2099" in st["chan_prefs"] and "x0" not in st["chan_prefs"]
print("limit OK")

# --- «картинка в картинке»: окно тянется мышью за видео, место запоминается
w.toggle_pip()
pump(0.4)
assert w._pip
g0 = w.geometry()
surf = w.player.surface
target = surf
for ch_ in surf.findChildren(type(surf).__mro__[0]):
    pass
QTest.mousePress(target, Qt.LeftButton, Qt.NoModifier, QPoint(50, 50))
QTest.mouseMove(target, QPoint(53, 50))                  # меньше порога — не тянем
pump(0.05)
assert w.geometry().topLeft() == g0.topLeft()
dragged = []
w.player.dragged.connect(lambda: dragged.append(1))
QTest.mouseMove(target, QPoint(90, 80))
pump(0.1)
QTest.mouseRelease(target, Qt.LeftButton, Qt.NoModifier, QPoint(90, 80))
assert dragged, "нет сигнала перетаскивания"
# системное перемещение недоступно (offscreen) — двигаем сами за курсором
w._manual_drag = (QPoint(100, 100), w.pos())
w.move(w.pos() + QPoint(-200, -150))
moved = w.geometry()
w.toggle_pip()
pump(0.3)
assert st["pip_geom"] == [moved.x(), moved.y(), moved.width(), moved.height()], (st["pip_geom"], moved)
w.toggle_pip()
pump(0.3)
assert w.geometry().topLeft() == moved.topLeft(), (w.geometry(), moved)
w.toggle_pip()
pump(0.2)
print("pip drag OK")

# --- окно настроек: три переключателя
from bestiptv.dialogs import SettingsDialog
d = SettingsDialog(st, w)
assert d.remember_vol.isChecked() and d.remember_ratio.isChecked()
d.normalize.setChecked(False)
d.remember_vol.setChecked(False)
d._save()
assert st["normalize_volume"] is False and st["remember_volume"] is False and d.playback_changed
w.player.set_normalize(st["normalize_volume"])
assert w.player.normalize is False
w.close()
pump(0.2)
print("CHANNEL PREFS OK")
