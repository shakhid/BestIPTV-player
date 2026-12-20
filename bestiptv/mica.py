"""Фон в стиле Windows 11 (Mica): под окном — размытые обои рабочего стола, затонированные по теме.

Настоящий Mica (DwmSetWindowAttribute) требует, чтобы окно рисовалось прозрачным, а Qt для этого
делает окно «многослойным» — видео VLC (родное дочернее окно) в таком окне не показывается. Поэтому
фон рисует сама программа: обои читаются, уменьшаются и размываются один раз (в фоне), а окно
показывает ту их часть, над которой стоит, — при перемещении фон «стоит на месте», как у Windows.
Неактивное окно — сплошного цвета темы (так делает и Windows)."""
from __future__ import annotations

import os
import sys
import threading

from PySide6.QtCore import QObject, QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPixmap

from . import theme as T

SCALE = 8                    # размытая картинка хранится в 1/8 размера рабочего стола
TINT_COLOR = {True: QColor(32, 32, 32), False: QColor(243, 243, 243)}
LEVEL_DEFAULT = 10            # сколько обоев просвечивает, % (настройка «Прозрачность фона Mica»)
LEVEL_MAX = 40
# поверхности поверх фона: (тёмная, светлая). Панели «Каналы» и «Программа» — плотнее, чем центр
# окна: там много текста, фон под ним должен быть спокойным.
SURFACES = {
    "PANEL": ("#a00e1110", "#c8fafbfa"),
    "CARD": ("#12ffffff", "#cfffffff"),
    "CARD_HOVER": ("#1cffffff", "#e6ffffff"),
    "RAIL": ("#00000000", "#00000000"),
}


def surface(name: str) -> str:
    """Цвет поверхности главного окна: полупрозрачный при включённом Mica, иначе — цвет темы."""
    if enabled():
        d, l = SURFACES[name]
        return d if T.IS_DARK else l
    return getattr(T, name)


_state = {"on": False, "level": LEVEL_DEFAULT}


def tint_alpha(dark: bool, level: int | None = None) -> float:
    """Плотность тонировки: тёмная — обоев видно level %, светлая — в 2,5 раза больше (светлой
    теме нужно больше цвета, чтобы фон не казался просто серым)."""
    lv = _state["level"] if level is None else level
    lv = max(0, min(LEVEL_MAX, int(lv)))
    return 1 - lv / 100 if dark else max(0.35, 1 - lv * 2.5 / 100)


def enabled() -> bool:
    return _state["on"]


def wallpaper() -> tuple[str, QColor | None]:
    """(путь к обоям, цвет рабочего стола). Пустой путь — обоев нет (сплошной цвет)."""
    if sys.platform.startswith("win"):
        import ctypes
        buf = ctypes.create_unicode_buffer(520)
        path = ""
        try:
            if ctypes.windll.user32.SystemParametersInfoW(0x73, 520, buf, 0):   # SPI_GETDESKWALLPAPER
                path = buf.value
        except Exception:
            path = ""
        if not path or not os.path.isfile(path):
            tw = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Themes",
                              "TranscodedWallpaper")
            path = tw if os.path.isfile(tw) else ""
        color = None
        try:
            c = ctypes.windll.user32.GetSysColor(1)                              # COLOR_DESKTOP
            color = QColor(c & 0xFF, (c >> 8) & 0xFF, (c >> 16) & 0xFF)
        except Exception:
            pass
        return path, color
    path = os.environ.get("BESTIPTV_WALLPAPER", "")                             # для проверок
    return (path if os.path.isfile(path) else ""), QColor("#3a5f8a")


def _signature() -> tuple:
    path, color = wallpaper()
    try:
        st = os.stat(path) if path else None
    except OSError:
        st = None
    screens = tuple((s.geometry().x(), s.geometry().y(), s.geometry().width(), s.geometry().height())
                    for s in QGuiApplication.screens())
    return path, (st.st_mtime, st.st_size) if st else None, color.name() if color else None, screens


def build_blurred(path: str, color: QColor | None, screens: list[QRect]) -> tuple[QImage, QPoint]:
    """Размытый рабочий стол в 1/SCALE: обои «заполнением» на каждом экране. Можно звать из потока."""
    left = min(r.x() for r in screens)
    top = min(r.y() for r in screens)
    right = max(r.x() + r.width() for r in screens)
    bottom = max(r.y() + r.height() for r in screens)
    out = QImage(max(1, (right - left) // SCALE + 1), max(1, (bottom - top) // SCALE + 1),
                 QImage.Format_RGB32)
    out.fill(color or QColor("#1e3a5a"))
    src = QImage(path) if path else QImage()
    if not src.isNull():
        p = QPainter(out)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        for r in screens:
            tgt = QRectF((r.x() - left) / SCALE, (r.y() - top) / SCALE, r.width() / SCALE, r.height() / SCALE)
            k = max(tgt.width() / src.width(), tgt.height() / src.height())      # «заполнение»
            sw, sh = tgt.width() / k, tgt.height() / k
            p.drawImage(tgt, src, QRectF((src.width() - sw) / 2, (src.height() - sh) / 2, sw, sh))
        p.end()
    # размытие: уменьшить в 6 раз и плавно увеличить обратно — дважды
    w, h = out.width(), out.height()
    for _ in range(2):
        small = out.scaled(max(1, w // 6), max(1, h // 6), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        out = small.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return out.convertToFormat(QImage.Format_RGB32), QPoint(left, top)


class Backdrop(QObject):
    """Размытые обои + тонировка по теме; готовый фон для участка экрана."""
    changed = Signal()
    _built = Signal(object, object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._blur: QImage | None = None
        self._origin = QPoint()
        self._tinted: dict[bool, QImage] = {}
        self._sig = None
        self._busy = False
        self._built.connect(self._on_built)

    text_bg_changed = Signal()

    def set_enabled(self, on: bool, level: int | None = None) -> None:
        on = bool(on)
        lv = _state["level"] if level is None else max(0, min(LEVEL_MAX, int(level)))
        if on == _state["on"] and lv == _state["level"]:
            if on:
                self.refresh()
            return
        _state["on"], _state["level"] = on, lv
        self._tinted.clear()
        if on:
            self.refresh()
        self._update_text_bg()
        self.changed.emit()

    def text_bg(self, dark: bool) -> str | None:
        """Самый «неудобный» для текста цвет под панелями (с учётом тонировки и плотности панели):
        для тёмной темы — самый светлый участок, для светлой — самый тёмный. None — Mica нет."""
        if not enabled() or self._blur is None:
            return None
        small = self._blur.scaled(48, 27, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        tint, a = TINT_COLOR[dark], tint_alpha(dark)
        best, best_l = None, None
        for y in range(small.height()):
            for x in range(small.width()):
                c = small.pixelColor(x, y)
                r, g, b = (c.red() * (1 - a) + tint.red() * a, c.green() * (1 - a) + tint.green() * a,
                           c.blue() * (1 - a) + tint.blue() * a)
                lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
                if best_l is None or (lum > best_l if dark else lum < best_l):
                    best, best_l = (r, g, b), lum
        panel = QColor(SURFACES["PANEL"][0 if dark else 1])
        pa = panel.alphaF()
        r, g, b = (best[0] * (1 - pa) + panel.red() * pa, best[1] * (1 - pa) + panel.green() * pa,
                   best[2] * (1 - pa) + panel.blue() * pa)
        return QColor(round(r), round(g), round(b)).name()

    def _update_text_bg(self):
        """Серый текст — по реальному фону под окном (см. theme.set_text_bg)."""
        bgs = {d: self.text_bg(d) for d in (True, False)}
        if T.set_text_bg(bgs if any(bgs.values()) else None):
            self.text_bg_changed.emit()

    def ready(self) -> bool:
        return self._blur is not None

    def refresh(self) -> None:
        """Перечитать обои, если они (или экраны) поменялись. Тяжёлая часть — в фоне."""
        if not enabled() or self._busy:
            return
        sig = _signature()
        if sig == self._sig and self._blur is not None:
            return
        self._busy = True
        path, color = wallpaper()
        screens = [s.geometry() for s in QGuiApplication.screens()] or [QRect(0, 0, 1920, 1080)]

        def work():
            try:
                img, origin = build_blurred(path, color, screens)
            except Exception:
                img, origin = None, QPoint()
            self._built.emit(sig, img, origin)
        threading.Thread(target=work, daemon=True, name="mica").start()

    def _on_built(self, sig, img, origin):
        self._busy = False
        if img is None:
            return
        self._sig, self._blur, self._origin = sig, img, origin
        self._tinted.clear()
        self._update_text_bg()
        self.changed.emit()

    def _tinted_image(self) -> QImage | None:
        if self._blur is None:
            return None
        dark = T.IS_DARK
        img = self._tinted.get(dark)
        if img is None:
            img = QImage(self._blur)
            col, a = TINT_COLOR[dark], tint_alpha(dark)
            p = QPainter(img)
            p.setOpacity(a)
            p.fillRect(img.rect(), col)
            p.end()
            self._tinted[dark] = img
        return img

    def render(self, global_rect: QRect, dpr: float = 1.0) -> QPixmap | None:
        """Фон для прямоугольника экрана (логические координаты) — картинка размера окна."""
        img = self._tinted_image()
        if img is None:
            return None
        pm = QPixmap(max(1, int(global_rect.width() * dpr)), max(1, int(global_rect.height() * dpr)))
        pm.setDevicePixelRatio(dpr)
        p = QPainter(pm)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        # часть окна за пределами экранов — средним цветом фона (а не чёрным)
        p.fillRect(QRectF(0, 0, global_rect.width(), global_rect.height()),
                   img.scaled(1, 1, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).pixelColor(0, 0))
        src = QRectF((global_rect.x() - self._origin.x()) / SCALE, (global_rect.y() - self._origin.y()) / SCALE,
                     global_rect.width() / SCALE, global_rect.height() / SCALE)
        p.drawImage(QRectF(0, 0, global_rect.width(), global_rect.height()), img, src)
        p.end()
        return pm


_backdrop: Backdrop | None = None


def backdrop() -> Backdrop:
    global _backdrop
    if _backdrop is None:
        _backdrop = Backdrop()
    return _backdrop
