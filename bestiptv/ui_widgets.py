"""Общие виджеты окна: раскладка «чипов», кнопки-значки, меню аккаунта, заголовок окна."""
from __future__ import annotations

import sys

from typing import TYPE_CHECKING

import datetime as dt
from importlib import resources

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPixmap,
                           QRegion)
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLayout, QLineEdit,
                               QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from . import APP_NAME, theme as T, winframe
from .dialogs import esc
from .i18n import tr
from .panels import ElidedLabel


if TYPE_CHECKING:
    from .modern import ModernWindow


def rounded_region(w: int, h: int, r: float) -> QRegion:
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), r, r)
    return QRegion(path.toFillPolygon().toPolygon())


def set_round_mask(w: QWidget, r: float) -> None:
    """Скруглить окно-ребёнок поверх видео. В Windows — регион в физических пикселях
    (CreateRoundRectRgn): маска Qt задаётся в логических пикселях и при масштабе 125–200 %
    даёт «ступеньки» в несколько пикселей на углах видео и значков."""
    W, H = w.width(), w.height()
    if W <= 0 or H <= 0:
        return
    if sys.platform == "win32":
        try:
            import ctypes
            gdi, user = ctypes.windll.gdi32, ctypes.windll.user32
            gdi.CreateRoundRectRgn.restype = ctypes.c_void_p
            gdi.CreateRoundRectRgn.argtypes = [ctypes.c_int] * 6
            user.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
            gdi.DeleteObject.argtypes = [ctypes.c_void_p]
            dpr = w.devicePixelRatioF() or 1.0
            pw, ph, d = round(W * dpr), round(H * dpr), max(2, round(2 * r * dpr))
            if w.mask().isEmpty() is False:
                w.clearMask()
            rgn = gdi.CreateRoundRectRgn(0, 0, pw + 1, ph + 1, d, d)
            if rgn:
                if user.SetWindowRgn(int(w.winId()), rgn, 1):
                    return                               # регион теперь принадлежит окну
                gdi.DeleteObject(rgn)
        except Exception:   # noqa: BLE001 — нет ctypes/окна: обычная маска Qt
            pass
    w.setMask(rounded_region(W, H, r))


def clear_round_mask(w: QWidget) -> None:
    w.clearMask()
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.SetWindowRgn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
            ctypes.windll.user32.SetWindowRgn(int(w.winId()), None, 1)
        except Exception:   # noqa: BLE001
            pass


def drop_widget(w: QWidget) -> None:
    """Убрать виджет сразу: deleteLater удаляет только на следующем витке событий, и до этого
    старый виджет ещё виден поверх нового (наложение текста в меню, днях, чипах)."""
    w.hide()
    w.setParent(None)
    w.deleteLater()


def draw_marked(p: QPainter, pos: QPointF, text: str, query: str, fm: QFontMetrics, width: float,
                mark_color: str) -> None:
    """Текст с обрезкой «…» и подсвеченным совпадением с поиском (без учёта регистра и ё/е).
    Цвет основного текста — текущее перо."""
    shown = fm.elidedText(text, Qt.ElideRight, int(width))
    q = query.lower().replace("ё", "е")
    low = shown.lower().replace("ё", "е")
    # редкие буквы меняют длину при lower() (İ → i̇) — тогда без подсветки, чтобы не сдвинуть текст
    i = low.find(q) if q and len(low) == len(shown) else -1
    if i < 0:
        p.drawText(pos, shown)
        return
    head, mid, tail = shown[:i], shown[i:i + len(q)], shown[i + len(q):]
    x = pos.x()
    p.drawText(QPointF(x, pos.y()), head)
    x += fm.horizontalAdvance(head)
    pen = p.pen()
    p.setPen(QColor(mark_color))
    p.drawText(QPointF(x, pos.y()), mid)
    p.setPen(pen)
    x += fm.horizontalAdvance(mid)
    p.drawText(QPointF(x, pos.y()), tail)


def hhmm(ts: float) -> str:
    return dt.datetime.fromtimestamp(int(ts)).strftime("%H:%M")


class FlowLayout(QLayout):
    """Раскладка «в строку с переносом» — для чипов групп."""

    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items: list = []
        self._sp = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, w):
        return self._do(QRect(0, 0, w, 0), True)

    def setGeometry(self, r):
        super().setGeometry(r)
        self._do(r, False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        return s

    def _do(self, r, test):
        x, y, line_h = r.x(), r.y(), 0
        for it in self._items:
            hint = it.sizeHint()
            if x + hint.width() > r.right() + 1 and line_h > 0:
                x, y, line_h = r.x(), y + line_h + self._sp, 0
            if not test:
                it.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self._sp
            line_h = max(line_h, hint.height())
        return y + line_h - r.y()

    def clear(self):
        while self._items:
            it = self._items.pop()
            if it.widget():
                drop_widget(it.widget())


class StatusLabel(QLabel):
    """Строка состояния под списком каналов: видна, только когда есть что сказать."""

    def setText(self, text: str) -> None:
        super().setText(text)
        self.setVisible(bool(text))


class IconButton(QToolButton):
    """Кнопка-значок. color/active — роль палитры («MUTED», «OV_TEXT») или цвет «#rrggbb»."""

    def __init__(self, name: str, tip: str = "", size: int = 20, color: str = "TEXT", box: int = 34,
                 parent=None, active: str | None = None):
        super().__init__(parent)
        self.name, self.color, self.isz, self.active = name, color, size, active
        self.refresh_icon()
        self.setIconSize(QSize(size, size))
        self.setToolTip(tip)
        self.setFixedSize(box, box)
        self.setCursor(Qt.PointingHandCursor)
        self.setAutoRaise(True)
        self.setFocusPolicy(Qt.NoFocus)

    def set_icon_name(self, name: str):
        if name != self.name:
            self.name = name
            self.refresh_icon()

    def refresh_icon(self):
        self.setIcon(T.icon(self.name, T.c(self.color), self.isz, T.c(self.active) if self.active else None))


class MenuRow(QPushButton):
    """Строка меню аккаунта: значок, подпись, справа — сочетание клавиш одной плашкой («Ctrl P»)
    или значок внешней ссылки. Подсвеченная строка (мышь или стрелки) — синим: фон, текст и значки."""

    def __init__(self, action: QAction, icon: str, keys: tuple = (), danger: bool = False,
                 external: bool = False, parent=None):
        super().__init__(parent)
        self.action = action
        self.icon_name, self.danger, self.external = icon, danger, external
        self.setObjectName("menuRow")
        self.setProperty("danger", danger)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumHeight(30)
        h = QHBoxLayout(self)
        h.setContentsMargins(12, 0, 10, 0)
        h.setSpacing(12)
        self.ic = QLabel()
        self.ic.setFixedSize(18, 18)
        self.text_label = text = QLabel(action.text().split("\t")[0])
        text.setObjectName("menuRowText")
        text.setFont(T.font(10))
        h.addWidget(self.ic)
        h.addWidget(text, 1)
        self.cap = None
        if keys:
            self.cap = QLabel(" ".join(keys))           # одна плашка: «Ctrl P»
            self.cap.setObjectName("keycap")
            self.cap.setFont(T.font(8.5, QFont.DemiBold))
            self.cap.setAlignment(Qt.AlignCenter)
            self.cap.setFixedHeight(20)
            h.addWidget(self.cap, 0, Qt.AlignVCenter)
        self.ex = None
        if external:
            self.ex = QLabel()
            self.ex.setFixedSize(16, 16)
            h.addWidget(self.ex)
        for w in self.findChildren(QLabel):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAccessibleName(text.text())
        self._paint_state(False)

    def _paint_state(self, hl: bool):
        """Цвета подписи и значков: обычные, красные («Выйти») или синие (подсвечено)."""
        col = T.DANGER if self.danger else (T.MENU_HL_TEXT if hl else T.TEXT)
        self.ic.setPixmap(T.icon(self.icon_name, col, 20).pixmap(18, 18))
        self.text_label.setStyleSheet(f"color:{col};")
        if self.ex is not None:
            self.ex.setPixmap(T.icon("external", T.MENU_HL_TEXT if hl else T.MUTED, 16).pixmap(16, 16))

    def focusInEvent(self, e):
        self._paint_state(True)
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        self._paint_state(False)
        super().focusOutEvent(e)

    def enterEvent(self, e):
        self.setFocus(Qt.MouseFocusReason)          # подсветка мышью и клавишами — одна и та же
        super().enterEvent(e)


class AccountMenu(QWidget):
    """Меню аккаунта (по щелчку на аватар): шапка с аватаром и устройством/плейлистом, пункты со
    значками, клавиши справа, «Выйти из аккаунта» красным. Пункты — обычные QAction окна: их
    горячие клавиши, видимость и тексты (Скрыть/Показать каналы) задаются как раньше."""

    def __init__(self, win: "ModernWindow"):
        # непрозрачное всплывающее окно: системная тень (Qt.Popup) и скругление Windows 11 (winframe)
        super().__init__(win, Qt.Popup | Qt.FramelessWindowHint)
        self.win = win
        self.entries: list = []          # (action, icon, keys, danger, external) или None — разделитель
        self.rows: list[MenuRow] = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.card = QFrame()
        self.card.setObjectName("menuCard")
        outer.addWidget(self.card)
        self.lay = QVBoxLayout(self.card)
        self.lay.setContentsMargins(5, 4, 5, 4)
        self.lay.setSpacing(2)
        self.setMinimumWidth(380)

    def add(self, action: QAction, icon: str, keys: tuple = (), danger: bool = False, external: bool = False):
        self.addAction(action)
        self.entries.append((action, icon, keys, danger, external))
        return action

    def separator(self):
        self.entries.append(None)

    # --- построение при каждом открытии (тема, язык, видимость пунктов)
    def _clear(self):
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                drop_widget(it.widget())
        self.rows = []

    def _line(self):
        ln = QFrame()
        ln.setObjectName("menuSep")
        ln.setFixedHeight(1)
        wrap = QWidget()
        v = QVBoxLayout(wrap)
        v.setContentsMargins(0, 3, 0, 3)              # линия — почти во всю ширину меню
        v.addWidget(ln)
        return wrap

    def _header(self) -> QWidget:
        """Шапка: аватар, название плейлиста жирным, под ним — откуда он (файл или ссылка)."""
        win = self.win
        name = win.api.title() or "—"
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(10, 6, 10, 2)
        h.setSpacing(12)
        av = QLabel()
        av.setFixedSize(32, 32)
        av.setPixmap(T.initials_avatar("" if name == "—" else name, 32).pixmap(32, 32))
        h.addWidget(av, 0, Qt.AlignVCenter)
        v = QVBoxLayout()
        v.setSpacing(1)
        title = ElidedLabel(name)
        title.setFont(T.font(11, QFont.Bold))
        title.setObjectName("menuTitle")
        v.addWidget(title)
        src = win.api.current_source()
        kind = tr("Прямая ссылка") if src and src.get("kind") == "url" else tr("Файл")
        text = f"{tr('Плейлист M3U')} · {kind}"
        lb = ElidedLabel(text)
        lb.setObjectName("menuSub")
        lb.setFont(T.font(9, QFont.DemiBold))
        lb.setToolTip(text)
        v.addWidget(lb)
        h.addLayout(v, 1)
        return w

    def rebuild(self):
        self._clear()
        self.setStyleSheet(f"""
#menuCard {{ background: {T.MENU_BG}; border: {"none" if winframe.IS_WINDOWS else f"1px solid {T.BORDER}"}; }}
#menuTitle {{ color: {T.TEXT}; }}
#menuSub {{ color: {T.MUTED}; }}
#menuAvatar {{ background: {T.ACCENT_DARK}; color: {T.ACCENT_TEXT}; border-radius: 24px; }}
#menuSep {{ background: {T.BORDER}; }}
#menuRow {{ background: transparent; border: none; border-radius: 8px; text-align: left; }}
#menuRow:focus, #menuRow:hover {{ background: {T.MENU_HL_BG}; }}
#menuRow[danger="true"]:focus, #menuRow[danger="true"]:hover {{ background: {T.RED_DARK}; }}
#keycap {{ background: {T.KEYCAP}; color: {T.MUTED}; border: none; border-radius: 6px;
           padding: 1px 8px; min-width: 14px; }}
""")
        self.lay.addWidget(self._header())
        self.lay.addWidget(self._line())
        pending_sep = False
        for e in self.entries:
            if e is None:
                pending_sep = bool(self.rows)
                continue
            action, icon, keys, danger, external = e
            if not action.isVisible():
                continue
            if pending_sep:
                self.lay.addWidget(self._line())
                pending_sep = False
            row = MenuRow(action, icon, keys, danger, external)
            row.clicked.connect(lambda _=False, a=action: self._activate(a))
            self.lay.addWidget(row)
            self.rows.append(row)
        self.adjustSize()

    def _activate(self, action: QAction):
        self.hide()
        QTimer.singleShot(0, action.trigger)          # диалоги — уже после закрытия меню

    def popup_under(self, anchor: QWidget):
        self.win._update_panel_actions()               # «Скрыть/Показать каналы» — по текущему состоянию
        self.rebuild()
        m = self.layout().contentsMargins()
        pos = anchor.mapToGlobal(QPoint(anchor.width(), anchor.height() + 6))
        x = pos.x() - self.width() + m.right()
        y = pos.y() - m.top()
        scr = anchor.screen().availableGeometry()
        x = max(scr.left(), min(x, scr.right() - self.width()))
        y = max(scr.top(), min(y, scr.bottom() - self.height()))
        self.move(x, y)
        winframe.apply(self, "popup", T.BORDER)
        self.show()
        self.setFocus()                                # подсветка — по наведению или стрелкам

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Down, Qt.Key_Up) and self.rows:
            cur = next((i for i, r in enumerate(self.rows) if r.hasFocus()), -1)
            i = (cur + (1 if k == Qt.Key_Down else -1)) % len(self.rows)
            self.rows[i].setFocus(Qt.TabFocusReason)
            return
        if k in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            row = next((r for r in self.rows if r.hasFocus()), None)
            if row:
                self._activate(row.action)
                return
        if k == Qt.Key_Escape:
            self.hide()
            return
        super().keyPressEvent(e)


class TitleBar(QFrame):
    """Свой заголовок окна: логотип, поиск, аватар, кнопки окна. Тянуть — перемещать окно."""

    def __init__(self, win: "ModernWindow"):
        super().__init__(win)
        self.win = win
        self.setObjectName("titleBar")
        self.setFixedHeight(48)
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 0, 6, 0)
        h.setSpacing(10)
        logo = QLabel()
        pm = QPixmap(str(resources.files("bestiptv").joinpath("assets/icon.png")))
        dpr = win.devicePixelRatioF() or 1
        pm = pm.scaled(int(28 * dpr), int(28 * dpr), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        pm.setDevicePixelRatio(dpr)
        logo.setPixmap(pm)
        name = QLabel(APP_NAME)
        name.setFont(T.font(11.5, QFont.Bold))
        h.addWidget(logo)
        h.addWidget(name)
        h.addStretch(1)

        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText(tr("Канал, передача…"))
        self.search_icon = self.search.addAction(T.icon("search", T.MUTED, 16), QLineEdit.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumWidth(260)
        self.search.setMaximumWidth(440)
        self.search.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        h.addWidget(self.search, 3)
        self.hint = QLabel("Ctrl K", self.search)
        self.hint.setObjectName("kbd")
        self.hint.setFont(T.font(8, mono=True))
        self.search.textChanged.connect(lambda t: self.hint.setVisible(not t))
        h.addStretch(1)

        self.avatar = QToolButton()
        self.avatar.setObjectName("avatar")
        self.avatar.setFixedSize(30, 30)
        self.avatar.setIconSize(QSize(30, 30))
        self.avatar.setIcon(T.avatar_icon(30))
        self.avatar.setCursor(Qt.PointingHandCursor)
        self.avatar.setFocusPolicy(Qt.NoFocus)
        h.addWidget(self.avatar)
        h.addSpacing(8)
        self.btn_min = IconButton("min", tr("Свернуть"), 16, "MUTED", 40)
        self.btn_max = IconButton("max", tr("Развернуть"), 14, "MUTED", 40)
        self.btn_close = IconButton("close", tr("Закрыть"), 16, "MUTED", 40)
        self.btn_close.setObjectName("winClose")
        self.btn_min.clicked.connect(win.showMinimized)
        self.btn_max.clicked.connect(win.toggle_maximized)
        self.btn_close.clicked.connect(win.close)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            h.addWidget(b)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        sh = self.hint.sizeHint()
        self.hint.move(self.search.width() - sh.width() - 34, (self.search.height() - sh.height()) // 2)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.win.windowHandle():
            self.win.windowHandle().startSystemMove()
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseDoubleClickEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.win.toggle_maximized()


class FloatPanel(QFrame):
    """Полупрозрачная панель над видео (панель управления, лента каналов).

    Видео VLC рисуется в своё окно Windows, и обычные виджеты Qt (даже отдельные окна-дети)
    просвечивать сквозь него не умеют. Поэтому панель — отдельное окно верхнего уровня без рамки
    с прозрачным фоном, принадлежащее главному окну (всегда над ним, сворачивается вместе с ним,
    фокус не забирает). Положение задаётся в координатах виджета видео (host), как у ребёнка.
    Фон рисуется сам с прозрачностью alpha (0–255); кнопки и текст остаются непрозрачными."""

    RADIUS = 12

    def __init__(self, owner: QWidget, host: QWidget, name: str):
        super().__init__(owner, Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setObjectName(name)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setFocusPolicy(Qt.NoFocus)
        self._owner, self._host = owner, host
        self._want = False
        self._local = QRect()
        self.alpha = 255
        self.color = QColor(T.OV_BG)

    # --- видимость: «логическая» (как у обычного виджета) и настоящая — только при видимом окне
    def setVisible(self, on: bool):
        self._want = bool(on)
        self.sync()

    def isVisible(self) -> bool:
        return self._want

    def setGeometry(self, *a):
        self._local = QRect(*a)
        self.sync()

    def geometry(self) -> QRect:
        return QRect(self._local)

    def sync(self):
        """Поставить окно панели над нужным местом видео и показать/спрятать по состоянию окна."""
        o, h = self._owner, self._host
        show = (self._want and o.isVisible() and not o.isMinimized() and h.isVisible()
                and self._local.width() > 0 and self._local.height() > 0)
        if self._local.width() > 0 and self._local.height() > 0:
            g = QRect(h.mapToGlobal(self._local.topLeft()), self._local.size())
            if super().geometry() != g:
                super().setGeometry(g)
        if show:
            wh, oh = self.windowHandle(), o.windowHandle()
            if wh is not None and oh is not None and wh.transientParent() is not oh:
                wh.setTransientParent(oh)        # главное окно пересоздано (PiP) — снова «владелец»
            if not super().isVisible():
                super().setVisible(True)
                winframe.no_round(self)
        elif super().isVisible():
            super().setVisible(False)

    def lift(self):
        """Поверх главного окна (после смены полного экрана). Только когда главное окно активно —
        иначе панель вылезла бы поверх чужих окон."""
        if super().isVisible() and self._owner.isActiveWindow():
            super().raise_()

    def set_alpha(self, a: int):
        a = max(0, min(255, int(a)))
        if a != self.alpha:
            self.alpha = a
            self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        c = QColor(self.color)
        c.setAlpha(self.alpha)
        p.setBrush(c)
        p.drawRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
        p.end()
