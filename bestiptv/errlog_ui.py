"""Окна «О программе» и «Журнал ошибок»."""
from __future__ import annotations

import platform

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QGuiApplication, QIcon, QPainter, QPixmap, QColor
from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                               QMessageBox, QPlainTextEdit, QPushButton, QSplitter, QVBoxLayout)

from . import APP_NAME, __version__, errlog, theme as T
from .i18n import tr

KIND_NAMES = {"crash": "Сбой программы", "freeze": "Аварийное завершение", "error": "Ошибка",
              "playback": "Воспроизведение", "qt": "Qt", "info": "Сведения"}
KIND_COLORS = {"crash": "#ef4444", "freeze": "#f59e0b", "error": "#f97316", "playback": "#3b82f6",
               "qt": "#a855f7", "info": "#9ca3af"}


def kind_name(kind: str) -> str:
    return tr(KIND_NAMES.get(kind, "Ошибка"))


def _dot(color: str) -> QIcon:
    pm = QPixmap(24, 24)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(6, 6, 12, 12)
    p.end()
    return QIcon(pm)


def _when(e: errlog.Entry) -> str:
    if not e.when:
        return tr("старая запись")
    try:
        d, t = e.when.split(" ")
        y, m, dd = d.split("-")
        return f"{dd}.{m}.{y} {t}"
    except ValueError:
        return e.when


class ErrorLogDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Журнал ошибок"))
        self.resize(900, 560)
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(10)
        top = QHBoxLayout()
        self.summary = QLabel()
        self.summary.setFont(T.font(10, QFont.DemiBold))
        self.filter = QComboBox()
        for key, text in (("all", tr("Все записи")), ("crash", tr("Сбои и аварийные завершения")),
                          ("error", tr("Ошибки")), ("playback", tr("Воспроизведение"))):
            self.filter.addItem(text, key)
        self.filter.currentIndexChanged.connect(self._fill)
        top.addWidget(self.summary, 1)
        top.addWidget(self.filter)
        v.addLayout(top)
        split = QSplitter(Qt.Vertical)
        self.list = QListWidget()
        self.list.setIconSize(QSize(12, 12))
        self.list.currentRowChanged.connect(self._show)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.text.setFont(T.font(9, mono=True))
        split.addWidget(self.list)
        split.addWidget(self.text)
        split.setSizes([260, 300])
        v.addWidget(split, 1)
        b = QHBoxLayout()
        self.path = QLabel(str(errlog.log_path()))
        self.path.setObjectName("muted")
        self.path.setFont(T.font(8.5))
        self.path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        copy = QPushButton(tr("Копировать запись"))
        copy.clicked.connect(self.copy)
        folder = QPushButton(tr("Открыть папку"))
        folder.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(errlog.log_path().parent))))
        self.clear_btn = QPushButton(tr("Очистить журнал"))
        self.clear_btn.clicked.connect(self.clear)
        close = QPushButton(tr("Закрыть"))
        close.clicked.connect(self.accept)
        b.addWidget(self.path, 1)
        for w in (copy, folder, self.clear_btn, close):
            w.setAutoDefault(False)
            b.addWidget(w)
        close.setDefault(True)
        v.addLayout(b)
        self.reload()

    def reload(self):
        self.entries = errlog.read_entries()
        self._fill()

    def _visible(self):
        f = self.filter.currentData()
        if f == "all":
            return self.entries
        if f == "crash":
            return [e for e in self.entries if e.kind in ("crash", "freeze")]
        if f == "error":
            return [e for e in self.entries if e.kind in ("error", "qt")]
        return [e for e in self.entries if e.kind == f]

    def _fill(self, *_):
        self.list.clear()
        shown = self._visible()
        crashes = sum(1 for e in self.entries if e.kind in ("crash", "freeze"))
        self.summary.setText(tr("Записей: {n} · сбоев: {c}", n=len(self.entries), c=crashes)
                             if self.entries else tr("Ошибок не записано — всё работает"))
        for e in shown:
            it = QListWidgetItem(_dot(KIND_COLORS.get(e.kind, "#9ca3af")),
                                 f"{_when(e)}   {kind_name(e.kind)} — {e.title}")
            it.setToolTip(e.title)
            self.list.addItem(it)
        self.clear_btn.setEnabled(bool(self.entries))
        if shown:
            self.list.setCurrentRow(0)
        else:
            self.text.setPlainText("")

    def _show(self, row: int):
        shown = self._visible()
        if 0 <= row < len(shown):
            e = shown[row]
            head = f"{_when(e)} · {kind_name(e.kind)}\n{e.title}\n"
            self.text.setPlainText(head + ("\n" + e.details if e.details else ""))

    def current_text(self) -> str:
        info = f"{APP_NAME} {__version__} · Windows {platform.release()} · Python {platform.python_version()}\n"
        return info + self.text.toPlainText()

    def copy(self):
        QGuiApplication.clipboard().setText(self.current_text())

    def clear(self):
        if QMessageBox.question(self, APP_NAME, tr("Удалить все записи журнала ошибок?")) == QMessageBox.Yes:
            errlog.clear()
            self.reload()


class AboutDialog(QDialog):
    def __init__(self, parent=None, backend: str = ""):
        super().__init__(parent)
        from PySide6 import __version__ as pyside_version
        self.setWindowTitle(tr("О программе {app}", app=APP_NAME))
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 18)
        v.setSpacing(14)
        h = QHBoxLayout()
        h.setSpacing(18)
        icon = QLabel()
        ic = parent.windowIcon() if parent is not None else QGuiApplication.windowIcon()
        if ic is not None and not ic.isNull():
            icon.setPixmap(ic.pixmap(72, 72))
        icon.setAlignment(Qt.AlignTop)
        h.addWidget(icon)
        t = QVBoxLayout()
        t.setSpacing(4)
        name = QLabel(APP_NAME)
        name.setFont(T.font(17, QFont.Bold))
        ver = QLabel(tr("Версия") + f" {__version__}")
        ver.setFont(T.font(10, QFont.DemiBold))
        desc = QLabel(tr("Плеер IPTV-плейлистов M3U."))
        tech = QLabel(f"{tr('Видео')}: {backend or '—'}\nPython {platform.python_version()} · "
                      f"Qt (PySide6) {pyside_version}")
        tech.setObjectName("muted")
        tech.setFont(T.font(9))
        for w in (name, ver, desc, tech):
            w.setTextFormat(Qt.PlainText)
            t.addWidget(w)
        h.addLayout(t, 1)
        v.addLayout(h)

        # --- инструкция: что где и как настроить (assets/manual, на языке интерфейса)
        mn = QHBoxLayout()
        mn.setSpacing(10)
        ml = QLabel(tr("Инструкция: что где находится и как настроить — каналы, порядок, EPG, звук, вид."))
        ml.setWordWrap(True)
        self.manual_btn = QPushButton(tr("Инструкция…"))
        self.manual_btn.clicked.connect(self.open_manual)
        self.manual_btn.setEnabled(bool(manual_text()))
        mn.addWidget(ml, 1)
        mn.addWidget(self.manual_btn)
        v.addLayout(mn)

        # --- описание программы (README)
        rd = QHBoxLayout()
        rd.setSpacing(10)
        rl = QLabel(tr("Описание возможностей, горячие клавиши, настройки и решение проблем."))
        rl.setWordWrap(True)
        self.readme_btn = QPushButton(tr("Описание (README)…"))
        self.readme_btn.clicked.connect(self.open_readme)
        self.readme_btn.setEnabled(bool(readme_text()))
        rd.addWidget(rl, 1)
        rd.addWidget(self.readme_btn)
        v.addLayout(rd)

        # --- журнал ошибок
        entries = errlog.read_entries()
        crashes = sum(1 for e in entries if e.kind in ("crash", "freeze"))
        box = QHBoxLayout()
        box.setSpacing(10)
        lab = QLabel()
        lab.setWordWrap(True)
        if entries:
            last = entries[0]
            lab.setText(tr("Журнал ошибок: записей {n}, сбоев {c}.", n=len(entries), c=crashes) + "\n"
                        + tr("Последняя: {when} — {what}", when=_when(last), what=kind_name(last.kind)))
        else:
            lab.setText(tr("Журнал ошибок: ошибок не записано."))
        lab.setTextFormat(Qt.PlainText)
        self.log_btn = QPushButton(tr("Журнал ошибок…"))
        self.log_btn.clicked.connect(self.open_log)
        box.addWidget(lab, 1)
        box.addWidget(self.log_btn)
        v.addLayout(box)
        close = QPushButton(tr("Закрыть"))
        close.setDefault(True)
        close.clicked.connect(self.accept)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(close)
        v.addLayout(row)
        self.setMinimumWidth(480)

    def open_log(self):
        ErrorLogDialog(self).exec()

    def open_readme(self):
        ReadmeDialog(self).exec()

    def open_manual(self):
        ReadmeDialog(self, text=manual_text(), title=tr("Инструкция {app}", app=APP_NAME)).exec()


def manual_text(lang: str | None = None) -> str:
    """Инструкция на языке интерфейса (assets/manual/MANUAL.<язык>.md); нет такой — английская."""
    from importlib import resources
    from . import i18n
    lang = lang or i18n.current()
    base = resources.files("bestiptv").joinpath("assets/manual")
    for code in (lang, "en"):
        try:
            f = base.joinpath(f"MANUAL.{code}.md")
            if f.is_file():
                return f.read_text("utf-8")
        except (OSError, ValueError):
            pass
    return ""


def readme_text(lang: str | None = None) -> str:
    """README на языке интерфейса (assets/readme/README.<язык>.md); нет такого — английский, затем
    README.md из корня проекта (запуск из исходников)."""
    from importlib import resources
    from pathlib import Path
    from . import i18n
    lang = lang or i18n.current()
    base = resources.files("bestiptv").joinpath("assets/readme")
    for code in (lang, "en"):
        try:
            f = base.joinpath(f"README.{code}.md")
            if f.is_file():
                return f.read_text("utf-8")
        except (OSError, ValueError):
            pass
    p = Path(__file__).resolve().parent.parent / "README.md"
    try:
        return p.read_text("utf-8")
    except OSError:
        return ""


class ReadmeDialog(QDialog):
    """README программы: оформленный текст с оглавлением-ссылками, поиск по Ctrl+F."""

    def __init__(self, parent=None, text: str | None = None, title: str | None = None):
        super().__init__(parent)
        from PySide6.QtGui import QKeySequence, QShortcut, QTextDocument
        from PySide6.QtWidgets import QLineEdit, QTextBrowser
        self.setWindowTitle(title or tr("Описание {app}", app=APP_NAME))
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 14)
        v.setSpacing(10)
        self.find = QLineEdit()
        self.find.setPlaceholderText(tr("Поиск по описанию (Enter — следующее)"))
        self.find.setClearButtonEnabled(True)
        self.find.returnPressed.connect(self.find_next)
        self.find.textChanged.connect(lambda _t: self.find_next(restart=True))
        v.addWidget(self.find)
        self.view = QTextBrowser()
        self.view.setOpenExternalLinks(True)
        self.view.document().setDefaultStyleSheet(
            f"h1,h2,h3 {{ color: {T.TEXT}; }} code {{ background: {T.CARD}; }} a {{ color: {T.ACCENT_TEXT}; }}"
            "p, li { line-height: 135%; }")
        self.view.document().setDocumentMargin(18)
        self.view.setMarkdown((text if text is not None else readme_text()) or tr("Описание не найдено"))
        self.view.setFont(T.font(10))
        v.addWidget(self.view, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        close = QPushButton(tr("Закрыть"))
        close.setDefault(False)
        close.clicked.connect(self.accept)
        row.addWidget(close)
        v.addLayout(row)
        QShortcut(QKeySequence.Find, self, activated=lambda: (self.find.setFocus(), self.find.selectAll()))
        self._flags = QTextDocument.FindFlag(0)
        scr = (parent.screen() if parent is not None else None) or self.screen()
        avail = scr.availableGeometry() if scr else None
        w, h = 820, 720
        if avail is not None:
            w, h = min(w, int(avail.width() * 0.9)), min(h, int(avail.height() * 0.85))
        self.resize(w, h)

    def find_next(self, restart: bool = False):
        text = self.find.text()
        if not text:
            return
        if restart:
            c = self.view.textCursor()
            c.movePosition(c.MoveOperation.Start)
            self.view.setTextCursor(c)
        if not self.view.find(text, self._flags):          # дошли до конца — с начала
            c = self.view.textCursor()
            c.movePosition(c.MoveOperation.Start)
            self.view.setTextCursor(c)
            self.view.find(text, self._flags)
