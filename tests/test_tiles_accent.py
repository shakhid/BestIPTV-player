"""Цвет акцента (5 вариантов, цвет Windows) и вид «Плитки» списка каналов.
Запуск: python tests/test_tiles_accent.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
os.environ["BESTIPTV_ACCENT"] = "#8a2be2"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)

from bestiptv import theme as T

# --- цвета акцента: читаемы в обеих темах, зелёный — прежние цвета
for dark in (True, False):
    T.set_mode(dark)
    base = T.DARK if dark else T.LIGHT
    for name in T.ACCENT_CHOICES:
        t = T.accent_tokens(name, dark)
        assert set(t) >= {"ACCENT", "ACCENT_TEXT", "ACCENT_HOVER", "ON_ACCENT", "ACCENT_DARK", "ACCENT_LINE",
                          "PLAYING_BG", "SUB_PLAYING", "OV_ITEM_PLAYING"}, t
        assert T.contrast(t["ACCENT_TEXT"], base["PANEL"]) >= 4.5, (dark, name, t)
        assert T.contrast(t["ON_ACCENT"], t["ACCENT"]) >= 2.8, (dark, name, t)
        if name == "green":
            assert all(t[k] == base[k] for k in ("ACCENT", "ACCENT_TEXT", "ACCENT_DARK", "PLAYING_BG"))
    assert len({T.accent_tokens(n, dark)["ACCENT"] for n in T.ACCENT_CHOICES}) == 5
print("accent tokens OK")

# --- цвет Windows (здесь — из переменной окружения) и смена цвета
T.set_mode(True)
assert T.windows_accent() == "#8a2be2"
assert T.set_accent("windows") is True and T.set_accent("windows") is False
h = T.QColor(T.ACCENT).hslHueF()
assert abs(h - T.QColor("#8a2be2").hslHueF()) < 0.03, T.ACCENT
os.environ["BESTIPTV_ACCENT"] = "#e81123"
assert T.set_accent("windows") is True                   # сменили в Windows → заметили
assert T.set_accent("nonsense") is True and T.ACCENT == T.DARK["ACCENT"]   # неизвестное → зелёный
T.set_accent("blue")
T.set_mode(False)                                         # смена темы сохраняет акцент
assert T.ACCENT == T.accent_tokens("blue", False)["ACCENT"] != T.LIGHT["ACCENT"]
T.set_accent("green")
T.set_mode(True)
print("windows accent OK")

from bestiptv.storage import Settings
st0 = Settings()
st0.data.update(accent="pink", channel_view="grid", tile_size=7)
st0.save()
st1 = Settings()
assert (st1["accent"], st1["channel_view"], st1["tile_size"]) == ("green", "list", 1)
print("settings OK")

# --- окно: плитки
from bestiptv.models import Channel
from fake_source import FakeSource
from bestiptv.mainwindow import FAV_GROUP
from bestiptv.modern import ModernWindow
from bestiptv.i18n import set_language
set_language("ru")


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


api = FakeSource()
st = Settings()
st.data.update(open_startup=False, mica=False)
T.apply_app_theme(app, "dark", "green")
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
pump(1.5)
pl = w.channels[0].playlist_id if w.channels else None
w.api.get_epg = lambda eid, a, b: []
w.channels = [Channel(id=i, name=f"Канал {i}", href=f"http://127.0.0.1:1/{i}.ts", group_id=str(i % 3),
                      epg_id=0, pict=f"http://127.0.0.1:1/logo{i}.png", playlist_id=pl) for i in range(300)]
w._fill_groups()
pump(0.3)
lst = w.chan_list
assert lst.viewMode() == lst.ViewMode.ListMode and w.view_btn.toolTip() == "Плитки"
w.view_btn.click()
pump(0.3)
assert st["channel_view"] == "tiles" and lst.viewMode() == lst.ViewMode.IconMode
assert w.view_btn.toolTip() == "Список"
assert Settings()["channel_view"] == "tiles"               # запомнилось


def columns():
    y0 = lst.visualRect(lst.model().index(0, 0)).y()
    return sum(1 for i in range(min(40, lst.count())) if lst.visualRect(lst.model().index(i, 0)).y() == y0)


w.split.setSizes([700, 400, 200])
pump(0.4)
c_wide = columns()
w.split.setSizes([330, 770, 200])
pump(0.4)
c_narrow = columns()
assert c_wide > c_narrow >= 1, (c_wide, c_narrow)
g = lst.gridSize()
assert g.width() * c_narrow <= lst.viewport().width()
st.data["tile_size"] = 2
w.apply_density()
pump(0.3)
assert lst.gridSize().height() > g.height() and columns() <= c_narrow
st.data["tile_size"] = 0
w.apply_density()
pump(0.3)
assert columns() >= c_narrow
print("tiles layout OK", c_wide, c_narrow, columns())

# клавиши: вправо — следующая плитка, вниз — через ряд
cols = columns()
lst.setFocus()
lst.setCurrentRow(0)
app.sendEvent(lst, QKeyEvent(QEvent.KeyPress, Qt.Key_Right, Qt.NoModifier))
assert lst.currentRow() == 1, lst.currentRow()
app.sendEvent(lst, QKeyEvent(QEvent.KeyPress, Qt.Key_Down, Qt.NoModifier))
assert lst.currentRow() == 1 + cols, (lst.currentRow(), cols)
print("keys OK")

# логотипы — только для видимых плиток
asked = set()
real = w.request_icon
w.request_icon = lambda ch: asked.add(ch.uid)
lst.viewport().repaint()
pump(0.2)
assert 0 < len(asked) < 120, len(asked)
w.request_icon = real
print("lazy logos OK", len(asked))

# избранное в плитках не перетаскивается; в списке — да
st.data["favorites"] = [w.channels[0].uid, w.channels[1].uid]
w.group_box.setCurrentIndex(w.group_box.findData(FAV_GROUP))
pump(0.2)
assert lst.dragDropMode() == lst.DragDropMode.NoDragDrop
w.toggle_channel_view()
pump(0.2)
assert lst.viewMode() == lst.ViewMode.ListMode and lst.dragDropMode() == lst.DragDropMode.InternalMove
print("favorites OK")

# --- окно настроек: выбор акцента сразу виден, «Отмена» возвращает
from bestiptv.dialogs import SettingsDialog
d = SettingsDialog(st, w)
d.show()
pump(0.3)
r = d.accent._rect(T.ACCENT_CHOICES.index("orange")).center().toPoint()
from PySide6.QtTest import QTest
QTest.mouseClick(d.accent, Qt.LeftButton, Qt.NoModifier, r)
pump(0.2)
assert st["accent"] == "orange" and T.ACCENT == T.accent_tokens("orange", T.IS_DARK)["ACCENT"]
assert T.ACCENT in w.styleSheet() or T.ACCENT in app.styleSheet()
d.tile_size.setCurrentIndex(2)
assert st["tile_size"] == 2
d.reject()
pump(0.2)
assert st["accent"] == "green" and T.ACCENT == (T.DARK if T.IS_DARK else T.LIGHT)["ACCENT"] and st["tile_size"] == 0
d = SettingsDialog(st, w)
d.accent.setValue("purple", emit=True)
d._save()
pump(0.2)
assert Settings()["accent"] == "purple" and T.ACCENT == T.accent_tokens("purple", T.IS_DARK)["ACCENT"]
print("settings dialog OK")
w.close()
pump(0.2)
print("TILES ACCENT OK")
