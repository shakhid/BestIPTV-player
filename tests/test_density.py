"""Плотность списка программы/каналов: пресеты, ползунок, применение без перезапуска, сохранение.
Запуск: python tests/test_density.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from bestiptv import density as D
from fake_source import FakeSource
from bestiptv.dialogs import SettingsDialog
from bestiptv.mainwindow import MainWindow
from bestiptv.storage import Settings
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811

api = FakeSource()
st = Settings()
assert st["epg_spacing"] == D.EPG_DEFAULT == 8 and st["channel_spacing"] == 16   # нет ключа — «Обычно»
st.data.update(open_startup=False)


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait_for(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


w = MainWindow(api, st)
w.resize(1440, 900)
w.show()
assert wait_for(lambda: w.chan_list.count() == 3)
w.play_channel(w.visible_channels[0])
view = w.prog_list


def rows():
    return [view.visualItemRect(view.item(i)) for i in range(view.count())]
    tops = [view.topLevelItem(i) for i in range(view.topLevelItemCount())]
    top = next((t for t in tops if t.isExpanded()), None)
    return [view.visualItemRect(top.child(i)) for i in range(top.childCount())] if top else []


assert wait_for(lambda: len(rows()) > 5)
pump(0.3)


def playing_rect():
    for i in range(view.count()):
        if w.is_playing_program(view.item(i).data(Qt.UserRole)):
            return view.visualItemRect(view.item(i))
    return view.visualItemRect(view.currentItem())


heights = {}
for key, title, sp in D.EPG_PRESETS:
    st.data["epg_spacing"] = sp
    w.apply_density()                               # без перезапуска
    pump(0.15)
    rs = rows()
    h = {r.height() for r in rs}
    assert len(h) == 1, h                           # все строки одной высоты
    heights[key] = rs[0].height()
    # строки идут вплотную: нет «мёртвых» зон между ними
    assert all(rs[i + 1].top() == rs[i].bottom() + 1 for i in range(len(rs) - 1))
    # текущая передача остаётся видимой
    assert view.viewport().rect().contains(playing_rect().center()), key
    assert heights[key] == D.epg_row(sp), (key, heights[key])
print("heights", heights)
assert heights["compact"] < heights["normal"] < heights["spacious"]

# ползунок — любое значение 0..24
st.data["epg_spacing"] = 13
w.apply_density()
pump(0.1)
assert rows()[0].height() == D.epg_row(13)

# окно настроек: пресет выставляет ползунок, предпросмотр сразу, «Отмена» возвращает, «ОК» сохраняет
st["epg_spacing"] = 8
w.apply_density()
d = SettingsDialog(st, w)
assert d.epg_preset.currentData() == "normal" and d.epg_slider.value() == 8
d.epg_preset.setCurrentIndex(d.epg_preset.findData("compact"))
assert d.epg_slider.value() == 2 and st["epg_spacing"] == 2
pump(0.1)
h_compact = rows()[0].height()
d.epg_slider.setValue(17)
assert d.epg_preset.currentData() == "custom" and "17 px" in d.epg_value.text()
d.reject()
pump(0.1)
assert st["epg_spacing"] == 8 and rows()[0].height() > h_compact
d = SettingsDialog(st, w)
d.epg_preset.setCurrentIndex(d.epg_preset.findData("spacious"))
d.chan_slider.setValue(4)
d._save()
pump(0.1)
assert Settings(st.path)["epg_spacing"] == 24 and Settings(st.path)["channel_spacing"] == 4   # на диске
assert w.chan_list.visualItemRect(w.chan_list.item(0)).height() == D.channel_row(4)
print("dialog OK")

# значения вне диапазона из файла — обрезаются
st.data["epg_spacing"] = 999
st.save()
assert Settings(st.path)["epg_spacing"] == 24
print("DENSITY OK")
w.close()
