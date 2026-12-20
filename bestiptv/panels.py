"""Изменяемые по ширине боковые панели: «Телеканалы» | центр | «Программа».

Все размеры — в логических пикселях Qt, поэтому при
масштабе 100–200 % панели физически пропорциональны.
"""
from __future__ import annotations

from PySide6.QtCore import QByteArray, QObject, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import QLabel, QSizePolicy, QSplitter, QSplitterHandle, QWidget

LEFT, CENTER, RIGHT = 0, 1, 2

LEFT_MIN, LEFT_MAX, LEFT_DEFAULT = 240, 480, 300
RIGHT_MIN, RIGHT_MAX, RIGHT_DEFAULT = 260, 520, 340
CENTER_MIN = 480
HANDLE_WIDTH = 7           # зона захвата; видимая линия — 1 px по центру

LIMITS = {LEFT: (LEFT_MIN, LEFT_MAX, LEFT_DEFAULT), RIGHT: (RIGHT_MIN, RIGHT_MAX, RIGHT_DEFAULT)}


class ElidedLabel(QLabel):
    """Однострочная метка: текст обрезается с «…» по фактической ширине (без жёстких пикселей)."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.setMinimumWidth(10)

    def minimumSizeHint(self):
        return QSize(10, super().minimumSizeHint().height())

    def paintEvent(self, e):
        p = QPainter(self)
        p.setFont(self.font())
        p.setPen(self.palette().color(self.foregroundRole()))
        r = self.contentsRect()
        text = QFontMetrics(self.font()).elidedText(self.text(), Qt.ElideRight, r.width())
        p.drawText(r, int(self.alignment()) | Qt.TextSingleLine, text)
        if text != self.text():
            self.setToolTip(self.text())
        elif self.toolTip():
            self.setToolTip("")
        p.end()


class PanelHandle(QSplitterHandle):
    """Ручка разделителя: тонкая линия, подсветка при наведении, двойной клик — ширина по умолчанию."""

    def __init__(self, orientation, splitter: "PanelSplitter"):
        super().__init__(orientation, splitter)
        self._hover = False
        self._pressed = False
        self.setCursor(Qt.SizeHorCursor)
        self.setAttribute(Qt.WA_Hover, True)

    def sizeHint(self):
        return QSize(HANDLE_WIDTH, super().sizeHint().height())

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def mousePressEvent(self, e):
        self._pressed = True
        self.update()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        self._pressed = False
        self.update()

    def mouseDoubleClickEvent(self, e):
        sp = self.splitter()
        idx = next((i for i in range(sp.count()) if sp.handle(i) is self), -1)
        # ручка 1 — между каналами и центром, ручка 2 — между центром и программой
        sp.reset_panel(LEFT if idx == 1 else RIGHT)
        e.accept()

    def paintEvent(self, e):
        sp: PanelSplitter = self.splitter()
        if not sp.themed:
            super().paintEvent(e)          # классическое оформление — системная ручка
            return
        p = QPainter(self)
        lit = self._hover or self._pressed
        col = QColor(sp.accent if lit else sp.line)
        x = self.width() // 2
        p.fillRect(x, 0, 1, self.height(), col)
        if lit:   # мягкое свечение вокруг линии
            p.fillRect(x - 1, 0, 3, self.height(), QColor(col.red(), col.green(), col.blue(), 70))
        p.end()


class PanelSplitter(QSplitter):
    """Горизонтальный сплиттер из трёх виджетов: левая панель, центр, правая панель.

    themed=True — рисуем свою ручку (тёмная тема), False — системная (классическое оформление).
    """

    panelsChanged = Signal()

    def __init__(self, left: QWidget, center: QWidget, right: QWidget, *, themed: bool,
                 line: str = "#242a28", accent: str = "#3ddc84", parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.themed, self.line, self.accent = themed, line, accent
        self._last = {LEFT: LEFT_DEFAULT, RIGHT: RIGHT_DEFAULT}   # ширина до сворачивания
        self.setOpaqueResize(True)                                # плеер перерисовывается сразу
        self.setHandleWidth(HANDLE_WIDTH)
        for w in (left, center, right):
            self.addWidget(w)
        left.setMinimumWidth(LEFT_MIN)
        left.setMaximumWidth(LEFT_MAX)
        right.setMinimumWidth(RIGHT_MIN)
        right.setMaximumWidth(RIGHT_MAX)
        center.setMinimumWidth(CENTER_MIN)
        self.setCollapsible(LEFT, True)
        self.setCollapsible(CENTER, False)
        self.setCollapsible(RIGHT, True)
        self.setStretchFactor(LEFT, 0)
        self.setStretchFactor(CENTER, 1)
        self.setStretchFactor(RIGHT, 0)
        self.splitterMoved.connect(self._moved)
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self.panelsChanged.emit)

    def createHandle(self):
        return PanelHandle(self.orientation(), self)

    # ------------------------------------------------------------------ состояние
    def _moved(self, *_):
        sizes = self.sizes()
        for i in (LEFT, RIGHT):
            if sizes[i] > 0:
                self._last[i] = sizes[i]
        self._save_timer.start()

    def is_collapsed(self, i: int) -> bool:
        return self.sizes()[i] == 0

    def _apply(self, left: int, right: int):
        total = sum(self.sizes()) or max(self.width() - 2 * HANDLE_WIDTH, 0)
        center = max(total - left - right, 0)
        self.setSizes([left, center, right])
        for i, w in ((LEFT, left), (RIGHT, right)):
            if w > 0:
                self._last[i] = w
        self._save_timer.start()

    def reset_panel(self, i: int):
        """Вернуть панели ширину по умолчанию (двойной клик по разделителю)."""
        sizes = self.sizes()
        sizes[i] = LIMITS[i][2]
        self._apply(sizes[LEFT], sizes[RIGHT])

    def reset_all(self):
        self._last = {LEFT: LEFT_DEFAULT, RIGHT: RIGHT_DEFAULT}
        self._apply(LEFT_DEFAULT, RIGHT_DEFAULT)

    def set_collapsed(self, i: int, collapsed: bool):
        sizes = self.sizes()
        if collapsed:
            if sizes[i] > 0:
                self._last[i] = sizes[i]
            sizes[i] = 0
        else:
            lo, hi, _ = LIMITS[i]
            sizes[i] = min(max(self._last.get(i) or LIMITS[i][2], lo), hi)
        self._apply(sizes[LEFT], sizes[RIGHT])

    def toggle(self, i: int):
        self.set_collapsed(i, self.sizes()[i] > 0)

    # ------------------------------------------------------------------ сохранение
    def save(self) -> dict:
        return {"state": bytes(self.saveState()).hex(), "left": int(self._last[LEFT]),
                "right": int(self._last[RIGHT])}

    def valid(self) -> bool:
        """Сохранённые ширины помещаются и в лимиты, и в текущее окно."""
        s = self.sizes()
        if len(s) != 3:
            return False
        left_ok = s[LEFT] == 0 or LEFT_MIN <= s[LEFT] <= LEFT_MAX
        right_ok = s[RIGHT] == 0 or RIGHT_MIN <= s[RIGHT] <= RIGHT_MAX
        return left_ok and right_ok and s[CENTER] >= CENTER_MIN

    def restore(self, data) -> bool:
        """Восстановить ширины; при любых сомнениях — значения по умолчанию."""
        ok = False
        if isinstance(data, dict):
            for i, k in ((LEFT, "left"), (RIGHT, "right")):
                v = data.get(k)
                lo, hi, d = LIMITS[i]
                self._last[i] = v if isinstance(v, int) and lo <= v <= hi else d
            try:
                ok = self.restoreState(QByteArray(bytes.fromhex(str(data.get("state", "")))))
            except ValueError:
                ok = False
            ok = ok and self.valid()
        if not ok:
            self.reset_all()
        return ok


class Choice(QObject):
    """Список вариантов с выбранным (текст + данные) без виджета — модель категорий и пропорций.
    Интерфейс — как у QComboBox (addItem, currentData, findData, setCurrentIndex…), чтобы общая
    логика окна не зависела от того, как варианты показаны (чипы, кнопка, меню)."""

    currentIndexChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._items: list[tuple[str, object]] = []
        self._cur = -1

    def addItem(self, text: str, data=None) -> None:
        self._items.append((text, data))
        if self._cur < 0:
            self._cur = 0
            self.currentIndexChanged.emit(0)

    def clear(self) -> None:
        self._items.clear()
        if self._cur != -1:
            self._cur = -1
            self.currentIndexChanged.emit(-1)

    def count(self) -> int:
        return len(self._items)

    def currentIndex(self) -> int:
        return self._cur

    def setCurrentIndex(self, i: int) -> None:
        i = i if 0 <= i < len(self._items) else -1
        if i != self._cur:
            self._cur = i
            self.currentIndexChanged.emit(i)

    def currentData(self):
        return self._items[self._cur][1] if self._cur >= 0 else None

    def currentText(self) -> str:
        return self._items[self._cur][0] if self._cur >= 0 else ""

    def itemText(self, i: int) -> str:
        return self._items[i][0] if 0 <= i < len(self._items) else ""

    def itemData(self, i: int):
        return self._items[i][1] if 0 <= i < len(self._items) else None

    def findData(self, data) -> int:
        return next((i for i, (_, d) in enumerate(self._items) if d == data), -1)

    def findText(self, text: str) -> int:
        return next((i for i, (t, _) in enumerate(self._items) if t == text), -1)
