"""Тема «Современное» оформления: цвета, шрифты, стили Qt и векторные иконки."""
from __future__ import annotations

import hashlib
import math
from importlib import resources

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QIcon, QPainter, QPainterPath, QPen,
                           QPixmap)

# ---------------------------------------------------------------- палитры
# Тёмная — по макету. Светлая — те же роли в светлых тонах. Значения копируются в глобальные
# имена модуля (BG, TEXT…) функцией set_mode(), поэтому код рисования берёт T.BG и т.п. в момент
# отрисовки и сразу видит новую тему.
DARK = {
    "BG": "#0e1110",          # фон окна
    "RAIL": "#111413",        # левая рейка
    "PANEL": "#141817",       # панели каналов/программы
    "CARD": "#1a1f1d",        # карточки, поля ввода
    "CARD_HOVER": "#20262a",
    "BORDER": "#242a28",
    "TEXT": "#e8ece9",
    "MUTED": "#8b928f",
    "DIM": "#5d6461",
    "ACCENT": "#3ddc84",
    "ACCENT_TEXT": "#3ddc84",   # акцент для текста (на светлом фоне нужен темнее)
    "ACCENT_HOVER": "#52e595",
    "ON_ACCENT": "#06110b",     # текст/значок на акцентной заливке
    "ACCENT_DARK": "#163a28",   # выбранный чип, кнопка рейки
    "ACCENT_LINE": "#2f9e63",
    "RED": "#ef4444",
    "RED_DARK": "#3a1416",
    "PLAYING_BG": "#16201b",    # карточка играющего канала
    "SUB_PLAYING": "#b9c9c0",
    "TRACK": "#262d2a",         # дорожка прогресса передачи
    "TRACK_FILL": "#7d8682",
    "PROG_PLAYING_BG": "#18211c",
    "PREV_TEXT": "#c9cfcc",     # прошедшая передача
    "AVATAR": "#2a302e",
    "LOGO_BG": "#1f2523",
    "SCROLL": "#2b3230",
    "SCROLL_HOVER": "#3a4340",
    "SLIDER_TRACK": "#2c3330",
    "HANDLE_BORDER": "#ffffff",
    "ERROR": "#ff6b5e",
    "DANGER": "#ff7b72",        # «Выйти из аккаунта» в меню
    "MENU_BG": "#1a1f1d",
    "KEYCAP": "#262c2a",
    "MENU_HL_BG": "#0d2b4a",    # подсвеченный пункт меню аккаунта
    "MENU_HL_TEXT": "#5aa9ff",
}
LIGHT = {
    "BG": "#f2f4f3",
    "RAIL": "#e8ecea",
    "PANEL": "#fafbfa",
    "CARD": "#e9edeb",
    "CARD_HOVER": "#dfe5e2",
    "BORDER": "#d5dcd8",
    "TEXT": "#16201b",
    "MUTED": "#59645f",
    "DIM": "#97a19c",
    "ACCENT": "#1fae62",
    "ACCENT_TEXT": "#0d7a40",
    "ACCENT_HOVER": "#26c06e",
    "ON_ACCENT": "#ffffff",
    "ACCENT_DARK": "#d3f1df",
    "ACCENT_LINE": "#43bf7c",
    "RED": "#dc2626",
    "RED_DARK": "#fde2e2",
    "PLAYING_BG": "#e2f4e9",
    "SUB_PLAYING": "#3d5a49",
    "TRACK": "#d3dbd7",
    "TRACK_FILL": "#8c9893",
    "PROG_PLAYING_BG": "#e2f4e9",
    "PREV_TEXT": "#55605b",
    "AVATAR": "#d9e0dd",
    "LOGO_BG": "#e2e7e5",
    "SCROLL": "#c3ccc8",
    "SCROLL_HOVER": "#a9b4af",
    "SLIDER_TRACK": "#cfd7d3",
    "HANDLE_BORDER": "#b8c2bd",
    "ERROR": "#c0392b",
    "DANGER": "#a8323a",
    "MENU_BG": "#ffffff",
    "KEYCAP": "#eef1f0",
    "MENU_HL_BG": "#e3eefc",
    "MENU_HL_TEXT": "#1a5fb4",
}

# Поверх видео (панель управления, значки, полноэкранные панели) — всегда тёмное, в любой теме.
OV_BG = "#101413"
OV_CARD = "#1a1f1d"
OV_BORDER = "#242a28"
OV_TEXT = "#e8ece9"
OV_MUTED = "#8b928f"
OV_DIM = "#5d6461"
OV_HOVER = "#1f2624"
OV_ITEM = "#121614"
OV_BADGE = "#131816"
OV_ITEM_PLAYING = "#16201b"
VIDEO_BG = "#0a0d0c"

IS_DARK = True


def set_mode(dark: bool) -> None:
    """Включить тёмную или светлую палитру (значения попадают в глобальные имена модуля)."""
    global IS_DARK
    IS_DARK = bool(dark)
    globals().update(DARK if dark else LIGHT)
    globals().update(accent_tokens(_accent["name"], IS_DARK))
    globals().update(text_tokens(IS_DARK))


# ---------------------------------------------------------------- контраст текста
# Серый текст (подписи, время, номера) подстраивается под фон: при Mica — под самый светлый
# (тёмная тема) / самый тёмный (светлая) участок обоев под панелями. «Высокий контраст» — белый
# (чёрный) основной текст и более светлые (тёмные) подписи.
_text = {"high": False, "bg": None}
SUB_WEIGHT = QFont.Normal


def text_tokens(dark: bool) -> dict:
    global SUB_WEIGHT
    base = DARK if dark else LIGHT
    bg = (_text["bg"] or {}).get(dark) or base["PANEL"]
    high = _text["high"]
    SUB_WEIGHT = QFont.Medium if high else QFont.Normal
    text = ("#ffffff" if dark else "#0b0d0c") if high else base["TEXT"]
    text = _readable(QColor(text), bg, 7.0, darker=not dark).name()
    muted = _readable(QColor(base["MUTED"]), bg, 7.0 if high else 4.5, darker=not dark).name()
    dim = _readable(QColor(base["DIM"]), bg, 4.5 if high else 3.0, darker=not dark).name()
    return {"TEXT": text, "MUTED": muted, "DIM": dim}


def set_text_bg(bgs: dict | None) -> bool:
    """Фон под текстом ({тёмная: цвет, светлая: цвет}) или None — фон темы. True — если изменилось."""
    if bgs == _text["bg"]:
        return False
    _text["bg"] = bgs
    globals().update(text_tokens(IS_DARK))
    return True


def set_text_contrast(high: bool) -> bool:
    if bool(high) == _text["high"]:
        return False
    _text["high"] = bool(high)
    globals().update(text_tokens(IS_DARK))
    return True


# ---------------------------------------------------------------- цвет акцента
# Зелёный — исходные цвета темы (как раньше). Остальные выводятся из одного базового цвета:
# под тёмную тему — светлее, под светлую — темнее; текст на заливке — чёрный или белый по яркости.
ACCENT_CHOICES = ("green", "blue", "orange", "purple", "windows")
ACCENT_BASE = {"green": ("#3ddc84", "#1fae62"), "blue": ("#3b9eff", "#1a73e8"),
               "orange": ("#ff8a3d", "#e8590c"), "purple": ("#a78bfa", "#7c3aed")}   # (тёмная, светлая)
WINDOWS_FALLBACK = "#0078d4"
_ACCENT_KEYS = ("ACCENT", "ACCENT_TEXT", "ACCENT_HOVER", "ON_ACCENT", "ACCENT_DARK", "ACCENT_LINE",
                "PLAYING_BG", "PROG_PLAYING_BG", "SUB_PLAYING")
_accent = {"name": "green", "windows": None}


def windows_accent() -> str:
    """Цвет акцента Windows («Персонализация → Цвета»): HKCU\\…\\DWM\\AccentColor (0xAABBGGRR)."""
    import os
    import sys
    if sys.platform.startswith("win"):
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as k:
                v, _ = winreg.QueryValueEx(k, "AccentColor")
            v = int(v) & 0xFFFFFFFF
            return "#{:02x}{:02x}{:02x}".format(v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)
        except (OSError, ValueError, TypeError):
            return WINDOWS_FALLBACK
    env = os.environ.get("BESTIPTV_ACCENT", "")                        # для проверок
    return env if QColor(env).isValid() and env.startswith("#") else WINDOWS_FALLBACK


def _lum(c: QColor) -> float:
    """Относительная яркость (WCAG)."""
    def ch(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(QColor(a)), _lum(QColor(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _mix(a: QColor, b: QColor, t: float) -> str:
    """a → b на долю t."""
    return QColor(round(a.red() + (b.red() - a.red()) * t), round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t)).name()


def _with_light(c: QColor, lo: float, hi: float) -> QColor:
    h, sat, l, _ = c.getHslF()
    return QColor.fromHslF(max(0.0, h), sat, min(hi, max(lo, l)))


def _readable(c: QColor, bg: str, need: float, darker: bool) -> QColor:
    """Сдвигать светлоту, пока контраст с фоном bg не станет не меньше need."""
    h, sat, l, _ = c.getHslF()
    for _ in range(40):
        col = QColor.fromHslF(max(0.0, h), sat, l)
        if contrast(col.name(), bg) >= need:
            return col
        l = max(0.0, l - 0.02) if darker else min(1.0, l + 0.02)
    return QColor.fromHslF(max(0.0, h), sat, l)


def derive_accent(base: str, dark: bool) -> dict:
    """Шесть оттенков акцента из одного цвета."""
    c = QColor(base)
    if not c.isValid():
        c = QColor(WINDOWS_FALLBACK)
    pal = DARK if dark else LIGHT
    if dark:
        a = _readable(_with_light(c, 0.50, 0.72), pal["PANEL"], 4.5, darker=False)
        text = a
        hover = a.lighter(112)
        line = QColor(_mix(a, QColor("#000000"), 0.25))
        sel = _mix(a, QColor(pal["BG"]), 0.78)
    else:
        a = _with_light(c, 0.35, 0.58)
        text = _readable(a, pal["PANEL"], 4.5, darker=True)
        hover = a.lighter(110)
        line = QColor(_mix(a, QColor("#ffffff"), 0.2))
        sel = _mix(a, QColor("#ffffff"), 0.82)
    # как у зелёного: на тёмной теме — тёмный текст на заливке, на светлой — белый (если читается)
    if dark:
        on = "#06110b" if contrast("#06110b", a.name()) >= 4.5 else "#ffffff"
    else:
        on = "#ffffff" if contrast("#ffffff", a.name()) >= 2.8 else "#06110b"
    if dark:
        playing = {"PLAYING_BG": _mix(a, QColor(pal["BG"]), 0.89), "PROG_PLAYING_BG": _mix(a, QColor(pal["BG"]), 0.87),
                   "SUB_PLAYING": _mix(a, QColor(pal["TEXT"]), 0.72)}
    else:
        playing = {"PLAYING_BG": _mix(a, QColor("#ffffff"), 0.87), "PROG_PLAYING_BG": _mix(a, QColor("#ffffff"), 0.87),
                   "SUB_PLAYING": _mix(a, QColor("#1b1f1d"), 0.62)}
    return {"ACCENT": a.name(), "ACCENT_TEXT": text.name(), "ACCENT_HOVER": hover.name(), "ON_ACCENT": on,
            "ACCENT_DARK": sel, "ACCENT_LINE": line.name(), **playing,
            "OV_ITEM_PLAYING": _mix(a, QColor("#121614"), 0.88)}


def accent_tokens(name: str, dark: bool) -> dict:
    if name not in ACCENT_CHOICES or name == "green":
        return {**{k: (DARK if dark else LIGHT)[k] for k in _ACCENT_KEYS}, "OV_ITEM_PLAYING": "#16201b"}
    base = (_accent["windows"] or windows_accent()) if name == "windows" else ACCENT_BASE[name][0 if dark else 1]
    return derive_accent(base, dark)


def set_accent(name: str) -> bool:
    """Выбрать цвет акцента (green | blue | orange | purple | windows). Возвращает: изменились ли цвета
    (для «windows» — и при смене цвета в Windows)."""
    name = name if name in ACCENT_CHOICES else "green"
    win = windows_accent() if name == "windows" else None
    changed = (name, win) != (_accent["name"], _accent["windows"])
    _accent["name"], _accent["windows"] = name, win
    globals().update(accent_tokens(name, IS_DARK))
    return changed


def accent_preview(name: str) -> str:
    """Цвет кружка в настройках."""
    return accent_tokens(name, IS_DARK)["ACCENT"]


def system_is_dark() -> bool:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    try:
        hints = QGuiApplication.styleHints()
        return hints.colorScheme() == Qt.ColorScheme.Dark
    except Exception:
        return False


def resolve_dark(setting: str) -> bool:
    """Настройка theme (system | light | dark) → тёмная ли тема сейчас."""
    if setting == "dark":
        return True
    if setting == "light":
        return False
    return system_is_dark()


set_mode(True)

FONT = "Inter"
MONO = "JetBrains Mono"

BADGE_COLORS = ["#1f9d55", "#2563eb", "#c2410c", "#a16207", "#7c3aed", "#0e7490", "#be123c",
                "#4d7c0f", "#b91c1c", "#374151"]


_SCALE = 1.0          # масштаб экрана Windows (devicePixelRatio): 1.0 = 100 %, 1.25 = 125 %…


def load_fonts() -> None:
    """Встроенные шрифты (OFL): Inter для текста (сборка «Inter Hinted for Windows» — с хинтингом,
    иначе мелкий текст в Windows размыт), JetBrains Mono для времени."""
    global _SCALE
    root = resources.files("bestiptv").joinpath("assets/fonts")
    for name in ("Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold",
                 "JetBrainsMono-Regular", "JetBrainsMono-Medium", "JetBrainsMono-SemiBold"):
        try:
            QFontDatabase.addApplicationFontFromData(root.joinpath(f"{name}.ttf").read_bytes())
        except Exception:
            pass
    try:
        from PySide6.QtGui import QGuiApplication
        scr = QGuiApplication.primaryScreen()
        _SCALE = float(scr.devicePixelRatio()) if scr else 1.0
    except Exception:
        _SCALE = 1.0


def snap_pt(size: float) -> float:
    """Размер в пунктах, подогнанный так, чтобы на экране (с учётом масштаба Windows) высота шрифта
    была целым числом пикселей: дробный размер (9,5 pt = 12,7 px) делает буквы мягче."""
    scale = _SCALE or 1.0
    px = max(1, round(size * 96 / 72 * scale))
    return px * 72 / 96 / scale


def font(size: float = 10, weight: QFont.Weight = QFont.Normal, mono: bool = False) -> QFont:
    f = QFont(MONO if mono else FONT)
    f.setPointSizeF(snap_pt(size))
    f.setWeight(weight)
    f.setStyleStrategy(QFont.PreferAntialias)
    # при масштабе Windows больше 100 % Qt по умолчанию отключает хинтинг — текст «плывёт»
    f.setHintingPreference(QFont.PreferFullHinting)
    if mono:
        f.setStyleHint(QFont.Monospace)
    return f


def badge_color(key: str) -> QColor:
    h = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:6], 16)
    return QColor(BADGE_COLORS[h % len(BADGE_COLORS)])


def abbrev(name: str) -> str:
    """«Матч! Футбол 2 HD» → «МФ2», «Матч ТВ» → «МТВ»."""
    words = [w for w in name.replace("!", " ").replace("-", " ").split() if w]
    digits = "".join(ch for w in words for ch in w if ch.isdigit())[:2]
    letters = [w for w in words if w[0].isalpha() and w.upper() not in ("HD", "FHD", "UHD", "4K", "SD")]
    if len(letters) >= 2:
        s = letters[0][0] + letters[1][0]
        if len(letters) > 2 and not digits and letters[2].isupper():
            s += letters[2][0]
        elif not digits and len(letters) == 2 and len(letters[1]) <= 3 and letters[1].isupper():
            s = letters[0][0] + letters[1][:2]
    elif letters:
        s = letters[0][:3]
    else:
        s = name[:3]
    return (s + digits)[:3].upper()


# ---------------------------------------------------------------- стили
def apply_palette(app) -> None:
    """Цвета ссылок и выделения для виджетов, которые берут их из палитры."""
    from PySide6.QtGui import QPalette
    pal = app.palette()
    for role, col in ((QPalette.Window, BG), (QPalette.Base, CARD), (QPalette.AlternateBase, PANEL),
                      (QPalette.Text, TEXT), (QPalette.WindowText, TEXT), (QPalette.ButtonText, TEXT),
                      (QPalette.Button, CARD), (QPalette.Highlight, ACCENT_LINE),
                      (QPalette.HighlightedText, "#ffffff"), (QPalette.ToolTipBase, CARD),
                      (QPalette.ToolTipText, TEXT), (QPalette.Link, ACCENT_TEXT), (QPalette.LinkVisited, ACCENT_TEXT),
                      (QPalette.PlaceholderText, DIM)):
        pal.setColor(role, QColor(col))
    app.setPalette(pal)


def stylesheet() -> str:
    return f"""
* {{ font-family: "{FONT}"; color: {TEXT}; }}
QMainWindow, QDialog, QMessageBox {{ background: {BG}; }}
QWidget#root {{ background: {BG}; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 5px 8px; border-radius: 6px; }}
QLabel {{ background: transparent; }}
QLabel#muted {{ color: {MUTED}; }}
QLineEdit, QSpinBox, QComboBox {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; padding: 6px 10px;
    selection-background-color: {ACCENT_LINE};
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border-color: {ACCENT_LINE}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{ background: {CARD}; border: 1px solid {BORDER}; selection-background-color: {ACCENT_DARK};
    outline: none; padding: 4px; }}
QPushButton {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px; padding: 7px 14px; }}
QPushButton:hover {{ background: {CARD_HOVER}; }}
QPushButton:pressed {{ background: {BORDER}; }}
QPushButton:disabled {{ color: {DIM}; }}
QPushButton:default {{ background: {ACCENT}; color: {ON_ACCENT}; border: none; font-weight: 600; }}
QPushButton:default:hover {{ background: {ACCENT_HOVER}; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; border: 1px solid {DIM}; background: {CARD}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT};
    image: url("{icon_file('check', ON_ACCENT, 16)}"); }}
QSpinBox::up-button, QSpinBox::down-button {{ width: 0; border: none; }}
QSpinBox {{ padding-right: 10px; }}
QMenu {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 7px 18px 7px 12px; border-radius: 6px; }}
QMenu::item:selected {{ background: {CARD_HOVER}; }}
QMenu::item:disabled {{ color: {MUTED}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 5px 6px; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {SCROLL}; border-radius: 3px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {SCROLL_HOVER}; }}
QScrollBar::handle:horizontal:hover {{ background: {SCROLL_HOVER}; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {SCROLL}; border-radius: 3px; min-width: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QListWidget {{ background: transparent; border: none; outline: none; }}
QListWidget::item {{ border: none; }}
QStatusBar {{ background: {BG}; color: {MUTED}; border-top: 1px solid {BORDER}; }}
QStatusBar::item {{ border: none; }}
QSlider::groove:horizontal {{ height: 4px; background: {SLIDER_TRACK}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; background: #fff;
    border: 1px solid {HANDLE_BORDER}; }}
QSplitter::handle {{ background: {BORDER}; }}
"""


# ---------------------------------------------------------------- иконки
def _pen(p: QPainter, color: str, w: float):
    pen = QPen(QColor(color), w)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)


def _draw(name: str, p: QPainter, s: float, color: str):
    """Нарисовать иконку в квадрате 24×24 (масштаб s). Стиль — тонкие линии, как в макете."""
    p.scale(s / 24.0, s / 24.0)
    w = 1.8
    _pen(p, color, w)
    if name == "tv":
        p.drawRoundedRect(QRectF(3, 6, 18, 13), 3, 3)
        p.drawLine(QPointF(8, 3), QPointF(12, 6))
        p.drawLine(QPointF(16, 3), QPointF(12, 6))
    elif name in ("star", "star_filled"):
        path = QPainterPath()
        for i in range(10):
            r = 9 if i % 2 == 0 else 4
            a = -math.pi / 2 + i * math.pi / 5
            pt = QPointF(12 + r * math.cos(a), 12.5 + r * math.sin(a))
            path.moveTo(pt) if i == 0 else path.lineTo(pt)
        path.closeSubpath()
        if name == "star_filled":
            p.setBrush(QColor(color))
        p.drawPath(path)
    elif name == "history":
        path = QPainterPath()
        path.arcMoveTo(QRectF(3.5, 3.5, 17, 17), 160)
        path.arcTo(QRectF(3.5, 3.5, 17, 17), 160, -340)
        p.drawPath(path)
        p.drawLine(QPointF(3.6, 9), QPointF(4.2, 12.3))
        p.drawLine(QPointF(4.2, 12.3), QPointF(7.2, 11))
        p.drawLine(QPointF(12, 8), QPointF(12, 12))
        p.drawLine(QPointF(12, 12), QPointF(15, 14))
    elif name == "search":
        p.drawEllipse(QRectF(4, 4, 13, 13))
        p.drawLine(QPointF(15.5, 15.5), QPointF(20, 20))
    elif name == "play":
        path = QPainterPath()
        path.moveTo(8, 5.5)
        path.lineTo(19, 12)
        path.lineTo(8, 18.5)
        path.closeSubpath()
        p.setBrush(QColor(color))
        p.drawPath(path)
    elif name == "pause":
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(7, 5.5, 3.4, 13), 1, 1)
        p.drawRoundedRect(QRectF(13.6, 5.5, 3.4, 13), 1, 1)
    elif name in ("volume", "mute"):
        path = QPainterPath()
        path.moveTo(4, 9.5)
        path.lineTo(7.5, 9.5)
        path.lineTo(12, 5.5)
        path.lineTo(12, 18.5)
        path.lineTo(7.5, 14.5)
        path.lineTo(4, 14.5)
        path.closeSubpath()
        p.drawPath(path)
        if name == "volume":
            p.drawArc(QRectF(11, 8.5, 6, 7), -60 * 16, 120 * 16)
            p.drawArc(QRectF(11, 5.5, 10, 13), -60 * 16, 120 * 16)
        else:
            p.drawLine(QPointF(15.5, 9.5), QPointF(20.5, 14.5))
            p.drawLine(QPointF(20.5, 9.5), QPointF(15.5, 14.5))
    elif name == "pip":
        p.drawRoundedRect(QRectF(3, 5, 18, 14), 2.5, 2.5)
        p.setBrush(QColor(color))
        p.drawRoundedRect(QRectF(12, 11.5, 6.5, 5), 1, 1)
    elif name in ("fullscreen", "fullscreen_exit"):
        segs = [((4, 9), (4, 4), (9, 4)), ((15, 4), (20, 4), (20, 9)),
                ((20, 15), (20, 20), (15, 20)), ((9, 20), (4, 20), (4, 15))]
        if name == "fullscreen_exit":
            segs = [((9, 4), (9, 9), (4, 9)), ((15, 4), (15, 9), (20, 9)),
                    ((20, 15), (15, 15), (15, 20)), ((9, 20), (9, 15), (4, 15))]
        for a, b, c in segs:
            p.drawPolyline([QPointF(*a), QPointF(*b), QPointF(*c)])
    elif name == "replay":
        path = QPainterPath()
        path.arcMoveTo(QRectF(4.5, 4.5, 15, 15), 120)
        path.arcTo(QRectF(4.5, 4.5, 15, 15), 120, 300)
        p.drawPath(path)
        p.drawPolyline([QPointF(5.2, 4.8), QPointF(7.9, 6.0), QPointF(6.9, 8.8)])
    elif name == "back":
        p.drawPolyline([QPointF(14, 6), QPointF(8, 12), QPointF(14, 18)])
    elif name == "chevron":
        p.drawPolyline([QPointF(7, 10), QPointF(12, 15), QPointF(17, 10)])
    elif name == "min":
        p.drawLine(QPointF(6, 12), QPointF(18, 12))
    elif name == "max":
        p.drawRect(QRectF(6.5, 6.5, 11, 11))
    elif name == "restore":
        p.drawRect(QRectF(6, 9, 9, 9))
        p.drawPolyline([QPointF(9, 9), QPointF(9, 6), QPointF(18, 6), QPointF(18, 15), QPointF(15, 15)])
    elif name == "close":
        p.drawLine(QPointF(6.5, 6.5), QPointF(17.5, 17.5))
        p.drawLine(QPointF(17.5, 6.5), QPointF(6.5, 17.5))
    elif name == "check":
        pen = QPen(QColor(color), 2.6)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawPolyline([QPointF(6, 12.5), QPointF(10, 16.5), QPointF(18, 8)])
    elif name == "file_up":                       # документ с загнутым углом и стрелкой вверх
        path = QPainterPath()
        path.moveTo(6, 3.5)
        path.lineTo(14, 3.5)
        path.lineTo(18.5, 8)
        path.lineTo(18.5, 20.5)
        path.lineTo(6, 20.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawPolyline([QPointF(13.5, 3.8), QPointF(13.5, 8.5), QPointF(18.2, 8.5)])
        p.setBrush(QColor(color))
        arrow = QPainterPath()
        arrow.moveTo(12.25, 10.2)
        arrow.lineTo(15.4, 13.6)
        arrow.lineTo(13.4, 13.6)
        arrow.lineTo(13.4, 17.2)
        arrow.lineTo(11.1, 17.2)
        arrow.lineTo(11.1, 13.6)
        arrow.lineTo(9.1, 13.6)
        arrow.closeSubpath()
        p.setPen(Qt.NoPen)
        p.drawPath(arrow)
    elif name == "link":                          # два звена цепочки (как в Material «link»)
        pen = QPen(QColor(color), 2.2)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        left = QPainterPath()
        left.moveTo(10.5, 7.5)
        left.lineTo(7, 7.5)
        left.arcTo(QRectF(2.5, 7.5, 9, 9), 90, 180)
        left.lineTo(10.5, 16.5)
        right = QPainterPath()
        right.moveTo(13.5, 7.5)
        right.lineTo(17, 7.5)
        right.arcTo(QRectF(12.5, 7.5, 9, 9), 90, -180)
        right.lineTo(13.5, 16.5)
        p.drawPath(left)
        p.drawPath(right)
        p.drawLine(QPointF(8.5, 12), QPointF(15.5, 12))
    elif name == "user":                          # голова и плечи
        p.drawEllipse(QRectF(8.2, 3.8, 7.6, 7.6))
        path = QPainterPath()
        path.moveTo(4.5, 20)
        path.lineTo(4.5, 18.2)
        path.cubicTo(4.5, 15.2, 7.5, 13.6, 12, 13.6)
        path.cubicTo(16.5, 13.6, 19.5, 15.2, 19.5, 18.2)
        path.lineTo(19.5, 20)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "refresh":
        path = QPainterPath()
        path.arcMoveTo(QRectF(5, 5, 14, 14), 40)
        path.arcTo(QRectF(5, 5, 14, 14), 40, 290)
        p.drawPath(path)
        p.drawPolyline([QPointF(17.6, 4.6), QPointF(17.6, 8.6), QPointF(13.6, 8.6)])
    elif name == "database":                      # «Сменить источник»
        p.drawEllipse(QRectF(5, 3.5, 14, 5))
        p.drawLine(QPointF(5, 6), QPointF(5, 18))
        p.drawLine(QPointF(19, 6), QPointF(19, 18))
        p.drawArc(QRectF(5, 9.5, 14, 5), 180 * 16, 180 * 16)
        p.drawArc(QRectF(5, 15.5, 14, 5), 180 * 16, 180 * 16)
    elif name == "devices":                       # планшет + телефон
        p.drawPolyline([QPointF(14.5, 7.5), QPointF(14.5, 4.5), QPointF(3.5, 4.5),
                        QPointF(3.5, 19.5), QPointF(10.5, 19.5)])
        p.drawRoundedRect(QRectF(13, 9.5, 7.5, 10), 1.5, 1.5)
    elif name == "skip":                          # ▷▷ следующий
        p.drawPolygon([QPointF(4, 6.5), QPointF(11.5, 12), QPointF(4, 17.5)])
        p.drawPolygon([QPointF(12.5, 6.5), QPointF(20, 12), QPointF(12.5, 17.5)])
    elif name == "cloud_up":
        path = QPainterPath()
        path.moveTo(8, 18.5)
        path.lineTo(7.2, 18.5)
        path.cubicTo(4.6, 18.5, 3, 16.6, 3, 14.5)
        path.cubicTo(3, 12.3, 4.7, 10.7, 6.8, 10.6)
        path.cubicTo(7.5, 7.6, 9.9, 5.5, 12.8, 5.5)
        path.cubicTo(16.3, 5.5, 18.8, 8.2, 18.9, 11.3)
        path.cubicTo(20.5, 11.7, 21.5, 13.1, 21.5, 14.8)
        path.cubicTo(21.5, 16.9, 19.9, 18.5, 17.8, 18.5)
        path.lineTo(16, 18.5)
        p.drawPath(path)
        p.drawLine(QPointF(12, 12.3), QPointF(12, 20.5))
        p.drawPolyline([QPointF(9.3, 15), QPointF(12, 12.3), QPointF(14.7, 15)])
    elif name == "external":
        p.drawPolyline([QPointF(10.5, 5.5), QPointF(5, 5.5), QPointF(5, 19), QPointF(18.5, 19), QPointF(18.5, 13.5)])
        p.drawPolyline([QPointF(14, 5), QPointF(19, 5), QPointF(19, 10)])
        p.drawLine(QPointF(19, 5), QPointF(11.5, 12.5))
    elif name in ("panel_left", "panel_right"):
        if name == "panel_right":
            p.translate(24, 0)
            p.scale(-1, 1)
        p.drawRoundedRect(QRectF(3.5, 4.5, 17, 15), 2.5, 2.5)
        p.drawLine(QPointF(9, 4.5), QPointF(9, 19.5))
        p.drawPolyline([QPointF(15.5, 9.5), QPointF(13, 12), QPointF(15.5, 14.5)])
    elif name == "sort":                          # ↑↓ — порядок каналов
        p.drawLine(QPointF(8, 5), QPointF(8, 19))
        p.drawPolyline([QPointF(4.5, 8.5), QPointF(8, 5), QPointF(11.5, 8.5)])
        p.drawLine(QPointF(16, 5), QPointF(16, 19))
        p.drawPolyline([QPointF(12.5, 15.5), QPointF(16, 19), QPointF(19.5, 15.5)])
    elif name == "grid":
        for x, y in ((4, 4), (13, 4), (4, 13)):
            p.drawRoundedRect(QRectF(x, y, 7, 7), 1.5, 1.5)
        p.drawRoundedRect(QRectF(13.5, 13.5, 6, 6), 3, 3)
    elif name == "gear":
        path = QPainterPath()
        teeth = 8
        for i in range(teeth * 4):
            a = i * math.pi * 2 / (teeth * 4) - math.pi / 2
            r = 9 if (i % 4) in (1, 2) else 7
            pt = QPointF(12 + r * math.cos(a), 12 + r * math.sin(a))
            path.moveTo(pt) if i == 0 else path.lineTo(pt)
        path.closeSubpath()
        p.drawPath(path)
        p.drawEllipse(QRectF(9, 9, 6, 6))
    elif name == "info":
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawLine(QPointF(12, 11), QPointF(12, 16.5))
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(11, 6.8, 2, 2))
    elif name == "logout":
        p.drawPolyline([QPointF(10.5, 4.5), QPointF(5.5, 4.5), QPointF(5.5, 19.5), QPointF(10.5, 19.5)])
        p.drawLine(QPointF(10, 12), QPointF(20, 12))
        p.drawPolyline([QPointF(16.5, 8.5), QPointF(20, 12), QPointF(16.5, 15.5)])
    elif name == "power":
        path = QPainterPath()
        path.arcMoveTo(QRectF(4.5, 5, 15, 15), 60)
        path.arcTo(QRectF(4.5, 5, 15, 15), 60, -300)
        p.drawPath(path)
        p.drawLine(QPointF(12, 3.5), QPointF(12, 11))
    elif name == "monitor":
        p.drawRoundedRect(QRectF(3.5, 4.5, 17, 11.5), 1.5, 1.5)
        p.drawLine(QPointF(12, 16), QPointF(12, 19.5))
        p.drawLine(QPointF(8.5, 19.5), QPointF(15.5, 19.5))
    elif name == "globe":
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.drawEllipse(QRectF(8, 3.5, 8, 17))
        p.drawLine(QPointF(3.5, 12), QPointF(20.5, 12))
    elif name == "theme":                         # круг, правая половина залита
        p.drawEllipse(QRectF(4, 4, 16, 16))
        p.setBrush(QColor(color))
        p.drawPie(QRectF(4, 4, 16, 16), -90 * 16, 180 * 16)
    elif name == "layout":
        p.drawRoundedRect(QRectF(3.5, 4.5, 17, 15), 2.5, 2.5)
        p.drawLine(QPointF(9.5, 4.5), QPointF(9.5, 19.5))
        p.drawLine(QPointF(9.5, 10.5), QPointF(20.5, 10.5))
    elif name == "rows":
        for y in (7, 12, 17):
            p.drawLine(QPointF(4, y), QPointF(20, y))
    elif name == "play_circle":
        p.drawEllipse(QRectF(3.5, 3.5, 17, 17))
        p.setBrush(QColor(color))
        p.drawPolygon([QPointF(10, 8.5), QPointF(15.5, 12), QPointF(10, 15.5)])
    elif name == "folder":
        path = QPainterPath()
        path.moveTo(3.5, 6.5)
        path.lineTo(9.5, 6.5)
        path.lineTo(11.5, 8.5)
        path.lineTo(20.5, 8.5)
        path.lineTo(20.5, 18.5)
        path.lineTo(3.5, 18.5)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "aspect":
        p.drawRoundedRect(QRectF(3.5, 5.5, 17, 13), 2.5, 2.5)
        p.drawPolyline([QPointF(7, 11), QPointF(7, 9), QPointF(9.5, 9)])
        p.drawPolyline([QPointF(17, 13), QPointF(17, 15), QPointF(14.5, 15)])
    elif name == "lock":
        p.drawRoundedRect(QRectF(5.5, 10.5, 13, 10), 2, 2)
        path = QPainterPath()
        path.moveTo(8.5, 10.5)
        path.lineTo(8.5, 8)
        path.arcTo(QRectF(8.5, 4.5, 7, 7), 180, -180)
        path.lineTo(15.5, 10.5)
        p.drawPath(path)
    elif name == "calendar":
        p.drawRoundedRect(QRectF(4, 5.5, 16, 14.5), 2, 2)
        p.drawLine(QPointF(4, 10), QPointF(20, 10))
        p.drawLine(QPointF(8.5, 3.5), QPointF(8.5, 7))
        p.drawLine(QPointF(15.5, 3.5), QPointF(15.5, 7))
    elif name == "stop":
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(6.5, 6.5, 11, 11), 1.5, 1.5)
    elif name in ("prev", "next"):
        if name == "prev":
            p.translate(24, 0)
            p.scale(-1, 1)
        p.setBrush(QColor(color))
        path = QPainterPath()
        path.moveTo(5.5, 6)
        path.lineTo(15, 12)
        path.lineTo(5.5, 18)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(18, 6), QPointF(18, 18))
    elif name == "dot":
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(8, 8, 8, 8))


AVATAR_GRADIENTS = (                      # приятные пары цветов (верх-лево → низ-право)
    ("#22c55e", "#0ea5e9"), ("#6366f1", "#a855f7"), ("#f97316", "#ec4899"), ("#06b6d4", "#3b82f6"),
    ("#10b981", "#84cc16"), ("#f43f5e", "#f59e0b"), ("#8b5cf6", "#ec4899"), ("#0ea5e9", "#6366f1"),
)


def avatar_letter(name: str) -> str:
    """Первая буква/цифра имени (для email — первая буква до @)."""
    s = (name or "").strip()
    return next((ch.upper() for ch in s if ch.isalnum()), "")


def initials_avatar(name: str, size: int = 30) -> QIcon:
    """Аватар как в Google/Discord: круг с градиентом (цвет — от имени, всегда один и тот же)
    и белая первая буква. Без имени — силуэт человека."""
    letter = avatar_letter(name)
    if not letter:
        return avatar_icon(size)
    import hashlib
    from PySide6.QtGui import QLinearGradient
    c1, c2 = AVATAR_GRADIENTS[int(hashlib.md5(name.strip().lower().encode()).hexdigest(), 16)
                              % len(AVATAR_GRADIENTS)]
    ic = QIcon()
    for scale in (1, 2, 3):
        px = size * scale
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)
        g = QLinearGradient(0, 0, px, px)
        g.setColorAt(0, QColor(c1))
        g.setColorAt(1, QColor(c2))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(QRectF(0, 0, px, px))
        p.setBrush(QColor(255, 255, 255, 38))                     # лёгкий блик сверху
        p.drawEllipse(QRectF(px * 0.08, px * 0.04, px * 0.84, px * 0.5))
        f = QFont(FONT)
        f.setPixelSize(max(6, int(px * 0.46)))
        f.setWeight(QFont.Bold)
        p.setFont(f)
        p.setPen(QColor("#ffffff"))
        p.drawText(QRectF(0, 0, px, px * 1.02), Qt.AlignCenter, letter)
        p.end()
        pm.setDevicePixelRatio(scale)
        ic.addPixmap(pm)
    return ic


def avatar_icon(size: int = 30) -> QIcon:
    """Аватар без фото: серый круг с белым силуэтом человека (голова и плечи, обрезаны кругом)."""
    bg, fg = ("#59605d", "#e9edeb") if IS_DARK else ("#bfc6c3", "#ffffff")
    ic = QIcon()
    for scale in (1, 2, 3):
        px = size * scale
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.scale(px / 24.0, px / 24.0)
        circle = QPainterPath()
        circle.addEllipse(QRectF(0, 0, 24, 24))
        p.fillPath(circle, QColor(bg))
        p.setClipPath(circle)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(fg))
        p.drawEllipse(QRectF(7.6, 4.4, 8.8, 8.8))                 # голова
        p.drawEllipse(QRectF(3.4, 14.6, 17.2, 14.0))              # плечи
        p.end()
        pm.setDevicePixelRatio(scale)
        ic.addPixmap(pm)
    return ic


def dark_titlebar(widget, dark: bool | None = None) -> None:
    """Тёмная (или светлая) системная рамка окна в Windows 10/11 — по текущей теме."""
    import sys
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        hwnd = int(widget.winId())
        val = ctypes.c_int(1 if (IS_DARK if dark is None else dark) else 0)
        for attr in (20, 19):   # DWMWA_USE_IMMERSIVE_DARK_MODE (новые и старые сборки Windows 10)
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(val), 4) == 0:
                break
    except Exception:
        pass


def icon(name: str, color: str | None = None, size: int = 24, active: str | None = None) -> QIcon:
    """QIcon из векторной иконки; active — цвет для состояния «включено» (checked)."""
    color = color or TEXT
    ic = QIcon()
    for c, mode, state in ((color, QIcon.Normal, QIcon.Off), (active or color, QIcon.Normal, QIcon.On),
                           (DIM, QIcon.Disabled, QIcon.Off)):
        for scale in (1, 2):
            pm = QPixmap(size * scale, size * scale)
            pm.fill(Qt.transparent)
            pm.setDevicePixelRatio(scale)
            p = QPainter(pm)
            p.setRenderHint(QPainter.Antialiasing)
            _draw(name, p, size, c)
            p.end()
            ic.addPixmap(pm, mode, state)
    return ic


def icon_file(name: str, color: str, size: int = 16) -> str:
    """Иконка как PNG-файл (для стилей Qt, где нужен url()). Кэшируется в папке настроек."""
    from .storage import config_dir
    d = config_dir() / "ui"
    d.mkdir(exist_ok=True)
    path = d / f"{name}-{color.strip('#')}-{size}.png"
    if not path.exists():
        pm = QPixmap(size * 2, size * 2)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        _draw(name, p, size * 2, color)
        p.end()
        pm.save(str(path))
    return path.as_posix()


def paint_icon(p: QPainter, name: str, rect: QRectF, color: str):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(rect.topLeft())
    _draw(name, p, rect.width(), color)
    p.restore()


def rounded_rect_brush(p: QPainter, rect: QRectF, radius: float, fill: str | QColor,
                       border: str | None = None, width: float = 1.0):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QBrush(QColor(fill)))
    if border:
        p.setPen(QPen(QColor(border), width))
    else:
        p.setPen(Qt.NoPen)
    p.drawRoundedRect(rect, radius, radius)
    p.restore()


def set_color_scheme(setting: str) -> None:
    """Сообщить Qt выбранную схему (рамки окон Windows, стиль windows11). Для «Как в системе» —
    сброс, чтобы Qt снова следил за системой и присылал colorSchemeChanged."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    try:
        QGuiApplication.styleHints().setColorScheme(
            {"dark": Qt.ColorScheme.Dark, "light": Qt.ColorScheme.Light}.get(setting, Qt.ColorScheme.Unknown))
    except Exception:
        pass


def apply_modern(app, dark: bool) -> None:
    """Современное оформление: палитра, стиль Qt и цвета значков для выбранной темы."""
    set_mode(dark)
    apply_palette(app)
    app.setStyleSheet(stylesheet())


def c(color: str) -> str:
    """Цвет по имени роли («MUTED», «OV_TEXT») или как есть («#ffffff») — для значков, которые
    перерисовываются при смене темы."""
    return color if color.startswith("#") else globals()[color]


def apply_app_theme(app, setting: str, accent: str | None = None, high_contrast: bool | None = None) -> bool:
    """Применить тему (system | light | dark) и цвет акцента к приложению. Возвращает: тёмная ли
    она сейчас."""
    if accent is not None:
        set_accent(accent)
    if high_contrast is not None:
        set_text_contrast(high_contrast)
    set_color_scheme(setting)
    dark = resolve_dark(setting)
    apply_modern(app, dark)
    return dark
