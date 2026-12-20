"""Окно выбора источника плейлиста: «Файл», «Прямая ссылка» + недавние.

Результат (если окно приняли): dlg.provider — источник для главного окна (LocalProvider),
а в настройках записан выбранный плейлист, чтобы при следующем запуске открыть его сразу."""
from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont, QGuiApplication, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QFileDialog, QHBoxLayout,
                               QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu,
                               QMessageBox, QPushButton, QSizePolicy, QVBoxLayout)

from . import APP_NAME, theme as T
from .dialogs import error_text, run_async
from .i18n import tr
from .local import (LocalProvider, forget_source, is_http_url, new_source, remember_source)

def _icon(name: str, size: int = 32):
    """Значок цветом текста текущей темы."""
    return T.icon(name, T.TEXT, size)


class SourceRow(QPushButton):
    """Строка списка источников: значок слева, крупная подпись справа (современное оформление).
    Вся строка — одна кнопка: подсветка при наведении и щелчок по всей ширине и высоте."""

    def __init__(self, icon: str, text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("sourceRow")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(68)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAccessibleName(text)
        h = QHBoxLayout(self)
        h.setContentsMargins(18, 0, 18, 0)
        h.setSpacing(30)
        self.icon_label = QLabel()
        self.icon_label.setFixedSize(36, 36)
        self.icon_label.setPixmap(_icon(icon, 36).pixmap(36, 36))
        self.text_label = QLabel(text)
        self.text_label.setObjectName("sourceRowText")
        self.text_label.setFont(T.font(16, QFont.Medium))
        for lb in (self.icon_label, self.text_label):
            lb.setAttribute(Qt.WA_TransparentForMouseEvents)
        h.addWidget(self.icon_label)
        h.addWidget(self.text_label, 1)

    def text(self) -> str:                       # подпись строки (для тестов и доступности)
        return self.text_label.text()


class UrlDialog(QDialog):
    """Адрес плейлиста (http/https) + необязательная ссылка на программу XMLTV."""

    def __init__(self, loader, parent=None, url: str = "", epg: str = ""):
        super().__init__(parent)
        self.loader = loader            # (url, epg) -> вызывается в фоне, бросает PlaylistError
        self.result_src = None
        self.setWindowTitle(tr("Прямая ссылка на плейлист"))
        self.setMinimumWidth(520)
        self.url = QLineEdit(url)
        self.url.setPlaceholderText("https://example.com/playlist.m3u8")
        self.url.setClearButtonEnabled(True)
        paste = QPushButton(tr("Вставить из буфера"))
        paste.clicked.connect(self._paste)
        self.epg = QLineEdit(epg)
        self.epg.setPlaceholderText(tr("необязательно: ссылка на программу XMLTV (.xml или .xml.gz)"))
        self.epg.setClearButtonEnabled(True)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        self.load_btn = QPushButton(tr("Загрузить"))
        self.load_btn.setDefault(True)
        self.load_btn.clicked.connect(self._load)
        cancel = QPushButton(tr("Отмена"))
        cancel.clicked.connect(self.reject)

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(tr("Адрес плейлиста M3U:")))
        row = QHBoxLayout()
        row.addWidget(self.url, 1)
        row.addWidget(paste)
        lay.addLayout(row)
        lay.addWidget(QLabel(tr("Программа передач (EPG):")))
        lay.addWidget(self.epg)
        lay.addWidget(self.status)
        btns = QHBoxLayout()
        btns.addStretch(1)
        btns.addWidget(self.load_btn)
        btns.addWidget(cancel)
        lay.addLayout(btns)
        if not url:
            clip = (QGuiApplication.clipboard().text() or "").strip()
            if is_http_url(clip):
                self.url.setText(clip)            # ссылку обычно копируют прямо перед этим
        self.url.setFocus()

    def _paste(self):
        self.url.setText((QGuiApplication.clipboard().text() or "").strip())

    def _error(self, text: str):
        self.status.setStyleSheet(f"color:{T.ERROR};")
        self.status.setText(text)

    def _load(self):
        url, epg = self.url.text().strip(), self.epg.text().strip()
        if not is_http_url(url):
            self._error(tr("Нужна ссылка, начинающаяся с http:// или https://"))
            return
        if epg and not is_http_url(epg):
            self._error(tr("Ссылка на программу должна начинаться с http:// или https://"))
            return
        self.load_btn.setEnabled(False)
        self.status.setStyleSheet("")
        self.status.setText(tr("Загрузка плейлиста…"))

        def ok(src):
            self.result_src = src
            self.accept()

        def fail(e):
            self.load_btn.setEnabled(True)
            self._error(error_text(e))

        run_async(lambda: self.loader(url, epg), ok, fail)


class SourceDialog(QDialog):
    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.provider = None
        self._busy = False
        self.setWindowTitle(APP_NAME)
        self.setMinimumWidth(460)
        self.setObjectName("sourceDialog")

        title = QLabel(APP_NAME)
        title.setFont(T.font(17, QFont.Bold))
        sub = QLabel(tr("Откуда загрузить плейлист?"))
        sub.setObjectName("muted")

        rows = [("file_up", tr("Файл"), tr("Плейлист M3U на этом компьютере"), self.choose_file),
                ("link", tr("Прямая ссылка"), tr("Плейлист по адресу http(s)"), self.choose_url)]
        self.rows = []
        lay = QVBoxLayout(self)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(6)
        lay.addWidget(title)
        lay.addWidget(sub)
        lay.addSpacing(8)
        for icon, text, desc, slot in rows:
            b = SourceRow(icon, text)
            b.setToolTip(desc)
            b.clicked.connect(slot)
            lay.addWidget(b)
            self.rows.append(b)

        self.recent_label = QLabel(tr("Недавние"))
        self.recent_label.setObjectName("muted")
        self.recent = QListWidget()
        self.recent.setObjectName("recentList")
        self.recent.setIconSize(QSize(20, 20))
        self.recent.setSelectionMode(QAbstractItemView.SingleSelection)
        self.recent.setContextMenuPolicy(Qt.CustomContextMenu)
        self.recent.customContextMenuRequested.connect(self._recent_menu)
        self.recent.itemActivated.connect(self._open_recent)
        QShortcut(QKeySequence.Delete, self.recent, activated=self._forget_selected)
        lay.addSpacing(10)
        lay.addWidget(self.recent_label)
        lay.addWidget(self.recent)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.PlainText)
        lay.addWidget(self.status)
        self._fill_recent()
        self.setStyleSheet(f"""
#sourceDialog {{ background: {T.PANEL}; }}
#sourceRow {{ background: transparent; border: none; border-radius: 12px; }}
#sourceRowText {{ color: {T.TEXT}; letter-spacing: 0.3px; }}
#sourceRow:hover {{ background: {T.CARD}; }}
#sourceRow:pressed {{ background: {T.CARD_HOVER}; }}
#recentList {{ background: {T.BG}; border: 1px solid {T.BORDER}; border-radius: 10px; padding: 4px; }}
#recentList::item {{ padding: 6px 6px; border-radius: 6px; }}
#recentList::item:hover {{ background: {T.CARD}; }}
#recentList::item:selected {{ background: {T.ACCENT_DARK}; color: {T.TEXT}; }}
""")

    # --- недавние
    def _fill_recent(self):
        self.recent.clear()
        for src in self.s["m3u_sources"]:
            icon = "file_up" if src["kind"] == "file" else "link"
            extra = []
            if src.get("channels"):
                extra.append(tr("каналов: {n}", n=src["channels"]))
            if src.get("archive"):
                extra.append("⏪")
            text = src["name"] + (f"   ({', '.join(extra)})" if extra else "")
            it = QListWidgetItem(_icon(icon, 20), text)
            it.setData(Qt.UserRole, src["id"])
            tip = src["location"] + (f"\nEPG: {src['epg']}" if src.get("epg") else "")
            it.setToolTip(tip)
            self.recent.addItem(it)
        has = self.recent.count() > 0
        self.recent_label.setVisible(has)
        self.recent.setVisible(has)
        if has:                                          # высота по содержимому, не больше 5 строк
            row = max(self.recent.sizeHintForRow(0) + 14, 24)
            self.recent.setFixedHeight(min(5, self.recent.count()) * row + 14)
        if has:
            cur = self.s["source"]
            want = cur.get("id")
            for i in range(self.recent.count()):
                if self.recent.item(i).data(Qt.UserRole) == want:
                    self.recent.setCurrentRow(i)

    def _recent_menu(self, pos):
        it = self.recent.itemAt(pos)
        if not it:
            return
        key = it.data(Qt.UserRole)
        m = QMenu(self)
        m.addAction(tr("Открыть"), lambda: self._open_recent(it))
        m.addAction(tr("Переименовать…"), lambda: self._rename(key))
        m.addAction(tr("Ссылка на программу (EPG)…"), lambda: self._set_epg(key))
        m.addSeparator()
        m.addAction(tr("Удалить из списка"), lambda: self._forget(key))
        m.exec(self.recent.mapToGlobal(pos))

    def _src(self, sid):
        return next((x for x in self.s["m3u_sources"] if x["id"] == sid), None)

    def _update_src(self, sid, **kw):
        self.s["m3u_sources"] = [dict(x, **kw) if x["id"] == sid else x for x in self.s["m3u_sources"]]
        self._fill_recent()

    def _rename(self, sid):
        src = self._src(sid)
        if not src:
            return
        name, ok = QInputDialog.getText(self, tr("Переименовать"), tr("Название плейлиста:"), text=src["name"])
        if ok and name.strip():
            self._update_src(sid, name=name.strip()[:80])

    def _set_epg(self, sid):
        src = self._src(sid)
        if not src:
            return
        url, ok = QInputDialog.getText(self, tr("Программа передач (EPG)"),
                                       tr("Ссылка на программу XMLTV (.xml или .xml.gz), пусто — из плейлиста:"),
                                       text=src.get("epg", ""))
        if not ok:
            return
        url = url.strip()
        if url and not is_http_url(url):
            self._show_error(tr("Ссылка на программу должна начинаться с http:// или https://"))
            return
        self._update_src(sid, epg=url)

    def _forget_selected(self):
        it = self.recent.currentItem()
        if it:
            self._forget(it.data(Qt.UserRole))

    def _forget(self, sid):
        forget_source(self.s, sid)
        self._fill_recent()

    def _open_recent(self, it):
        src = self._src(it.data(Qt.UserRole))
        if src:
            self._open_m3u(src)

    # --- пункты
    def _show_error(self, text: str):
        self.status.setStyleSheet(f"color:{T.ERROR};")
        self.status.setText(text)

    def _set_busy(self, busy: bool, text: str = ""):
        self._busy = busy
        for b in self.rows:
            b.setEnabled(not busy)
        self.recent.setEnabled(not busy)
        self.status.setStyleSheet("")
        self.status.setText(text)
        if busy:
            self.setCursor(Qt.BusyCursor)
        else:
            self.unsetCursor()

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Выберите плейлист"), "",
            tr("Плейлисты (*.m3u *.m3u8 *.txt);;Все файлы (*)"))
        if path:
            src = self._src(new_source("file", path)["id"]) or new_source("file", path)
            self._open_m3u(src)

    def url_loader(self, url: str, epg: str):
        """Выполняется в фоне: скачать и разобрать плейлист по ссылке (ошибка — PlaylistError)."""
        src = self._src(new_source("url", url)["id"]) or new_source("url", url)
        src = dict(src, epg=epg)
        prov = LocalProvider(self.s)
        parsed = prov.load(src, force=True)
        return src, prov, parsed

    def choose_url(self):
        cur = self._src(self.s["source"].get("id"))
        dlg = UrlDialog(self.url_loader, self)
        if cur and cur["kind"] == "url" and not dlg.url.text():
            dlg.url.setText(cur["location"])
            dlg.epg.setText(cur.get("epg", ""))
        if dlg.exec() and dlg.result_src:
            src, prov, parsed = dlg.result_src
            self._done_m3u(src, prov, parsed)

    def _open_m3u(self, src: dict):
        if self._busy:
            return
        self._set_busy(True, tr("Загрузка плейлиста «{name}»…", name=src["name"]))
        prov = LocalProvider(self.s)

        def ok(parsed):
            self._set_busy(False)
            self._done_m3u(src, prov, parsed)

        def fail(e):
            self._set_busy(False)
            self._show_error(error_text(e))

        run_async(lambda: prov.load(src, force=False), ok, fail)

    def _done_m3u(self, src: dict, prov: LocalProvider, parsed):
        src = dict(src, channels=len(parsed.channels), archive=parsed.have_archive)
        remember_source(self.s, src)
        self.s["source"] = {"type": "m3u", "id": src["id"]}
        prov.current_id = src["id"]
        self.provider = prov
        if prov.warning:
            QMessageBox.warning(self, APP_NAME, prov.warning)
        self.accept()
