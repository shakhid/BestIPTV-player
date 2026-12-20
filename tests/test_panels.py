"""Изменяемые боковые панели: перетаскивание, лимиты, двойной клик, сворачивание, сохранение,
полный экран. Запуск: python tests/test_panels.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from fake_source import FakeSource
from bestiptv.mainwindow import MainWindow
from bestiptv.panels import CENTER_MIN, LEFT, LEFT_MAX, RIGHT, RIGHT_MAX
from bestiptv.storage import Settings
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811,E402
KEY = "panels_modern"

api = FakeSource()
st = Settings()
st.data.update(open_startup=False)


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def make(width=1440):
    w = MainWindow(api, st)
    w.resize(width, 900)
    w.show()
    pump(0.6)
    return w


def drag(win, handle_idx, dx):
    """Перетащить ручку разделителя мышью на dx логических пикселей."""
    h = win.split.handle(handle_idx)
    c = QPointF(h.width() / 2, h.height() / 2)
    g = QPointF(h.mapToGlobal(c.toPoint()))
    for kind, off, btns in ((QEvent.MouseButtonPress, 0, Qt.LeftButton),
                            (QEvent.MouseMove, dx / 2, Qt.LeftButton),
                            (QEvent.MouseMove, dx, Qt.LeftButton),
                            (QEvent.MouseButtonRelease, dx, Qt.NoButton)):
        lp = QPointF(c.x() + off, c.y())
        gp = QPointF(g.x() + off, g.y())
        QApplication.sendEvent(h, QMouseEvent(kind, lp, gp, Qt.LeftButton, btns, Qt.NoModifier))
    pump(0.15)


def sizes(win):
    return win.split.sizes()


w = make()
s = sizes(w)
print("start", s)
assert s[LEFT] == 300 and s[RIGHT] == 340 and s[1] >= CENTER_MIN, s

# 1. перетаскивание обоих разделителей
drag(w, 1, 80)
assert sizes(w)[LEFT] == 380, sizes(w)
drag(w, 2, 60)                       # тянем вправо — «Программа» уже
assert sizes(w)[RIGHT] == 280, sizes(w)
print("drag OK", sizes(w))

# 2. лимиты
drag(w, 1, 400)
assert sizes(w)[LEFT] == LEFT_MAX, sizes(w)
drag(w, 2, -400)
assert sizes(w)[RIGHT] == RIGHT_MAX, sizes(w)
# центр не меньше минимума; левая панель при этом могла подвинуться (стандартно для QSplitter)
assert sizes(w)[1] >= CENTER_MIN and 240 <= sizes(w)[LEFT] <= LEFT_MAX
print("limits OK", sizes(w))

# 3. двойной клик — ширина по умолчанию у соседней панели
QTest.mouseDClick(w.split.handle(1), Qt.LeftButton)
pump(0.1)
assert sizes(w)[LEFT] == 300, sizes(w)
QTest.mouseDClick(w.split.handle(2), Qt.LeftButton)
pump(0.1)
assert sizes(w)[RIGHT] == 340, sizes(w)
print("double-click OK", sizes(w))

# 4. утянуть за минимум — панель сворачивается; вернуть — перетаскиванием и клавишами
drag(w, 1, -290)
assert sizes(w)[LEFT] == 0, sizes(w)
drag(w, 1, 320)
assert sizes(w)[LEFT] >= 240, sizes(w)
before = sizes(w)[RIGHT]
QTest.keyClick(w, Qt.Key_BracketRight, Qt.ControlModifier)       # Ctrl+]
pump(0.1)
assert sizes(w)[RIGHT] == 0, sizes(w)
QTest.keyClick(w, Qt.Key_BracketRight, Qt.ControlModifier)
pump(0.1)
assert sizes(w)[RIGHT] == before, (sizes(w), before)
QTest.keyClick(w, Qt.Key_BracketLeft, Qt.ControlModifier)        # Ctrl+[
pump(0.1)
assert sizes(w)[LEFT] == 0
w._update_panel_actions()
assert w.act_left.text().startswith("Показать каналы")
w.act_left.trigger()
pump(0.1)
assert sizes(w)[LEFT] >= 240
print("collapse OK", sizes(w))

# 5. окно шире — лишнее получает только центр
drag(w, 1, 60)
s0 = sizes(w)
w.resize(1700, 900)
pump(0.3)
s1 = sizes(w)
assert s1[LEFT] == s0[LEFT] and s1[RIGHT] == s0[RIGHT] and s1[1] > s0[1], (s0, s1)
print("stretch OK", s0, "->", s1)

# 6. текст обрезается по фактической ширине: вид списка следует за шириной панели
lw0 = w.chan_list.viewport().width()
drag(w, 1, 100)
assert w.chan_list.viewport().width() > lw0
drag(w, 1, -100)

# 7. полный экран: панели скрыты, при выходе — прежние ширины
w.resize(1440, 900)
pump(0.3)
drag(w, 1, 40)
drag(w, 2, -30)
keep = sizes(w)
w.toggle_fullscreen()
pump(0.4)
assert not w.left_panel.isVisible() and not w.right_panel.isVisible()
w.exit_fullscreen()
pump(0.05)
w.resize(1440, 900)         # offscreen-платформа сама прежний размер не возвращает (Windows — возвращает)
pump(0.5)
assert sizes(w) == keep, (sizes(w), keep)
print("fullscreen OK", keep)

# 8. сохранение между запусками
w.close()
pump(0.2)
saved = st[KEY]
assert saved and "state" in saved, saved
w2 = make()
assert sizes(w2)[LEFT] == keep[LEFT] and sizes(w2)[RIGHT] == keep[RIGHT], (sizes(w2), keep)
print("restore OK", sizes(w2))

# 9. свёрнутая панель тоже сохраняется
w2.toggle_left_panel()
pump(0.6)
w2.close()
pump(0.2)
w3 = make()
assert sizes(w3)[LEFT] == 0, sizes(w3)
w3.toggle_left_panel()
pump(0.2)
assert sizes(w3)[LEFT] == keep[LEFT], (sizes(w3), keep)
w3.close()
pump(0.2)

# 10. не помещается в окно / испорчено — значения по умолчанию
st[KEY] = {"state": "00ff", "left": 9999, "right": -5}
w4 = make()
assert sizes(w4)[LEFT] == 300 and sizes(w4)[RIGHT] == 340, sizes(w4)
w4.split._apply(470, 510)
w4.close()
pump(0.2)
w5 = make(1100)                                  # узкое окно: сохранённое не помещается
s5 = sizes(w5)
assert s5[1] >= CENTER_MIN and (s5[LEFT] in (0, 300) or 240 <= s5[LEFT] <= 480), s5
print("fallback OK", s5)

# 11. «Сбросить расположение панелей» (окно 1100 px: 300+340 рядом с центром 480 не помещаются —
#     Qt ужимает панели, но не ниже их минимумов)
w5.reset_panels()
pump(0.1)
s = sizes(w5)
assert 240 <= s[LEFT] <= 300 and 260 <= s[RIGHT] <= 340 and s[1] >= CENTER_MIN, s
w5.resize(1440, 900)
pump(0.2)
w5.reset_panels()
pump(0.1)
assert sizes(w5)[LEFT] == 300 and sizes(w5)[RIGHT] == 340, sizes(w5)
assert st[KEY]["left"] == 300 and st[KEY]["right"] == 340
print("reset OK", sizes(w5), "min window:", w5.minimumSizeHint().width())
w5.close()
print("PANELS OK")
