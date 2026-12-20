"""Контраст текста: серый текст подстраивается под фон Mica; «Высокий контраст»; прозрачность Mica.
Запуск: python tests/test_contrast.py"""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
from bestiptv import mica, theme as T

# обычный фон темы — прежние цвета, все подписи читаемы
for dark in (True, False):
    T.set_mode(dark)
    base = T.DARK if dark else T.LIGHT
    assert T.TEXT == base["TEXT"] and T.MUTED == base["MUTED"]
    assert T.contrast(T.MUTED, T.PANEL) >= 4.5 and T.contrast(T.DIM, T.PANEL) >= 3.0
# светлый пёстрый фон под панелями (тёмная тема) — серый текст светлеет
T.set_mode(True)
assert T.set_text_bg({True: "#4a4f4c", False: "#c9cfcc"})
assert T.contrast(T.MUTED, "#4a4f4c") >= 4.5 and T.contrast(T.DIM, "#4a4f4c") >= 3.0
assert T.contrast(T.TEXT, "#4a4f4c") >= 7.0
T.set_mode(False)
assert T.contrast(T.MUTED, "#c9cfcc") >= 4.5
assert not T.set_text_bg({True: "#4a4f4c", False: "#c9cfcc"})       # то же — ничего не меняется
# высокий контраст
T.set_mode(True)
assert T.set_text_contrast(True)
assert T.TEXT == "#ffffff" and T.contrast(T.MUTED, "#4a4f4c") >= 7.0 and T.SUB_WEIGHT != T.QFont.Normal
T.set_mode(False)
assert T.contrast(T.TEXT, "#c9cfcc") >= 7.0
T.set_text_contrast(False)
T.set_text_bg(None)
T.set_mode(True)
assert T.MUTED == T.DARK["MUTED"]
print("text tokens OK")

# прозрачность Mica: тонировка плотнее при меньшем значении, у светлой — сильнее просвет
assert mica.tint_alpha(True, 10) == 0.9 and mica.tint_alpha(True, 0) == 1.0
assert mica.tint_alpha(False, 10) == 0.75 and mica.tint_alpha(False, 40) == 0.35
# фон под текстом: самый светлый участок обоев (с тонировкой и плотностью панели)
b = mica.backdrop()
img = QImage(240, 135, QImage.Format_RGB32)
img.fill(QColor("#101010"))
for x in range(100, 140):
    for y in range(50, 80):
        img.setPixelColor(x, y, QColor("#ffffff"))      # светлое пятно
b._blur = img
mica._state["on"] = True
mica._state["level"] = 10
hi = QColor(b.text_bg(True))
mica._state["level"] = 40
hi40 = QColor(b.text_bg(True))
assert hi40.lightness() > hi.lightness() > QColor("#101010").lightness(), (hi.name(), hi40.name())
mica._state["on"] = False
assert b.text_bg(True) is None
print("CONTRAST OK")
