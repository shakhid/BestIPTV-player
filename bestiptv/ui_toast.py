"""Уведомление в углу окна (справа внизу, над программой передач — не над видео): загрузка
встроенного VLC, «готово — перезапустить», ошибка, смена проигрывателя.
Одно уведомление на окно; новое заменяет старое. В полноэкранном режиме и «картинке в картинке»
не показывается (видео на весь экран) — появится, когда окно вернётся в обычный вид."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout,
                               QWidget)

from . import theme as T

WIDTH = 340
MARGIN = 18


class Toast(QFrame):
    def __init__(self, win: QWidget):
        super().__init__(win)
        self.win = win
        self.setObjectName("toast")
        self.setAttribute(Qt.WA_StyledBackground, True)
        # отдельное маленькое окно поверх главного (как панель управления над видео): обычный
        # виджет внутри окна мог оказаться «под» панелями, ставшими окнами Windows (видео, полный
        # экран), — его было видно, а щелчки уходили в список программы под ним
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint
                            | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.kind = ""
        self.closed_by_user = False
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 12, 12, 12)
        lay.setSpacing(12)
        self._lay = lay
        self.icon = QLabel()
        self.icon.setObjectName("toastIcon")
        self.icon.setFixedSize(32, 32)
        self.icon.setAlignment(Qt.AlignCenter)
        self.icon.setFont(T.font(12, QFont.Bold))
        lay.addWidget(self.icon, 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(4)
        self.title = QLabel()
        self.title.setObjectName("toastTitle")
        self.title.setFont(T.font(9.5, QFont.DemiBold))
        self.title.setWordWrap(True)
        self.title.setFixedWidth(WIDTH - 14 - 12 - 32 - 12 - 12 - 22)
        self.text = QLabel()
        self.text.setObjectName("toastText")
        self.text.setFont(T.font(8.5))
        self.text.setWordWrap(True)
        # ширина текста задана — высота уведомления считается верно (перенос строк)
        self.text.setFixedWidth(WIDTH - 14 - 12 - 32 - 12 - 12 - 22)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(4)
        self.buttons = QHBoxLayout()
        self.buttons.setSpacing(8)
        col.addWidget(self.title)
        col.addWidget(self.text)
        col.addWidget(self.bar)
        col.addSpacing(2)
        col.addLayout(self.buttons)
        lay.addLayout(col, 1)
        self.close_btn = QPushButton("✕")
        self.close_btn.setObjectName("toastClose")
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setFixedSize(22, 22)
        self.close_btn.setToolTip("✕")
        self.close_btn.clicked.connect(self.dismiss)
        lay.addWidget(self.close_btn, 0, Qt.AlignTop)
        self.setFixedWidth(WIDTH)
        self.hide()
        self._watch = _Follow(self)
        win.installEventFilter(self._watch)
        self.restyle()

    # ------------------------------------------------------------------ вид
    def restyle(self):
        col = T.RED if self.kind == "error" else T.ACCENT
        c = QColor(col)
        self.setStyleSheet(f"""
#toast {{ background: {T.CARD}; border: 1px solid {T.BORDER}; border-radius: 12px; }}
#toast QLabel {{ background: transparent; }}
#toastTitle {{ color: {T.TEXT}; }}
#toastText {{ color: {T.MUTED}; }}
#toast #toastIcon {{ background: rgba({c.red()},{c.green()},{c.blue()},40); color: {col}; border-radius: 16px; }}
#toast QProgressBar {{ background: {T.TRACK}; border: none; border-radius: 2px; }}
#toast QProgressBar::chunk {{ background: {T.ACCENT}; border-radius: 2px; }}
#toastPrimary {{ background: {T.ACCENT}; color: {T.ON_ACCENT}; border: none; border-radius: 8px;
                 padding: 6px 14px; font-weight: 600; }}
#toastPrimary:hover {{ background: {T.ACCENT_HOVER}; }}
#toastGhost {{ background: transparent; color: {T.MUTED}; border: 1px solid {T.BORDER}; border-radius: 8px;
               padding: 6px 12px; }}
#toastGhost:hover {{ color: {T.TEXT}; }}
#toastClose {{ background: transparent; color: {T.DIM}; border: none; border-radius: 11px; }}
#toastClose:hover {{ color: {T.TEXT}; background: {T.CARD_HOVER}; }}
""")

    def _set(self, kind: str, icon: str, title: str, text: str, percent: int | None = None,
             buttons: tuple = ()):
        same = kind == self.kind and self.isVisible()
        if kind != self.kind:
            self.closed_by_user = False
        self.kind = kind
        self.icon.setText(icon)
        self.title.setText(title)
        self.text.setText(text)
        self.bar.setVisible(percent is not None)
        if percent is not None:
            self.bar.setValue(max(0, min(100, int(percent))))
        if not same or buttons:
            while self.buttons.count():
                it = self.buttons.takeAt(0)
                wd = it.widget()
                if wd is not None:
                    wd.hide()
                    wd.setParent(None)
                    wd.deleteLater()
            for i, (label, fn, primary) in enumerate(buttons):
                b = QPushButton(label)
                b.setObjectName("toastPrimary" if primary else "toastGhost")
                b.setCursor(Qt.PointingHandCursor)
                b.clicked.connect(fn)
                self.buttons.addWidget(b)
            if buttons:
                self.buttons.addStretch(1)
        self.restyle()
        self._relayout()
        if not self.closed_by_user:
            self._show_if_allowed()

    def _relayout(self):
        self.text.setFixedHeight(self.text.heightForWidth(self.text.width()))
        self.title.setFixedHeight(self.title.heightForWidth(self.title.width()))
        h = 12 + self.title.height() + 4 + self.text.height() + 2 + 12
        if self.bar.isVisibleTo(self) or not self.bar.isHidden():
            h += 4 + self.bar.height()
        btns = [self.buttons.itemAt(i).widget() for i in range(self.buttons.count())
                if self.buttons.itemAt(i).widget() is not None]
        if btns:
            for b in btns:
                b.ensurePolished()
            h += 4 + max(b.sizeHint().height() for b in btns)
        self.setFixedHeight(max(56, h))
        from .ui_widgets import rounded_region
        self.setMask(rounded_region(self.width(), self.height(), 12))   # своё окно — скруглить края
        self._lay.invalidate()
        self._lay.activate()
        self.place()

    # ------------------------------------------------------------------ состояния
    def progress(self, title: str, text: str, percent: int):
        self._set("progress", "↓", title, text, percent)

    def done(self, title: str, text: str, buttons: tuple):
        self._set("done", "✓", title, text, None, buttons)

    def error(self, title: str, text: str, buttons: tuple = ()):
        self._set("error", "!", title, text, None, buttons)

    def dismiss(self):
        self.closed_by_user = True
        self.hide()

    def clear(self):
        self.kind = ""
        self.hide()

    # ------------------------------------------------------------------ место
    def _blocked(self) -> bool:
        w = self.win
        return bool(getattr(w, "_fs", False) or getattr(w, "_pip", False))

    def _show_if_allowed(self):
        w = self.win
        if not w.isVisible() or w.isMinimized():
            self.hide()
            return
        if self.kind and not self.closed_by_user and not self._blocked():
            self.place()
            self.show()
            self.raise_()
        elif self._blocked():
            self.hide()

    def place(self):
        w = self.win
        bottom = w.height() - MARGIN
        sb = w.statusBar() if hasattr(w, "statusBar") else None
        if sb is not None and sb.isVisible():
            bottom -= sb.height()
        self.move(w.mapToGlobal(QPoint(w.width() - self.width() - MARGIN, bottom - self.height())))


class _Follow(QObject):
    """Окно изменило размер или режим — уведомление на своё место (или скрыть в полном экране)."""

    def __init__(self, toast: Toast):
        super().__init__(toast)
        self.t = toast

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Hide:
            self.t.hide()
        if e.type() in (QEvent.Resize, QEvent.Move, QEvent.WindowStateChange, QEvent.Show):
            self.t._show_if_allowed() if self.t.kind else None
            if self.t.isVisible():
                self.t.place()
        return False
