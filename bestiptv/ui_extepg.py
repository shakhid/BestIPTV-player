"""Окна «Сторонний EPG»: источники (ссылки и файлы XMLTV), сопоставление каналов, выбор канала из
стороннего EPG для одного канала. Логика — extepg.ExternalEpg; изменения сохраняются сразу и
программа перезагружается в фоне (MainWindow.ext_epg_reload)."""
from __future__ import annotations

import datetime as dt

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView,
                               QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

from . import APP_NAME, theme as T
from .extepg import key_of, new_source
from .i18n import tr


def _style() -> str:
    """Цвета списков и таблицы — из темы окна (иначе в светлой теме текст мог стать белым)."""
    return f"""
QListWidget, QTableWidget {{ background: {T.PANEL}; color: {T.TEXT}; border: 1px solid {T.BORDER};
    border-radius: 8px; }}
QListWidget::item {{ padding: 6px 8px; border-radius: 6px; color: {T.TEXT}; }}
QListWidget::item:selected, QTableWidget::item:selected {{ background: {T.ACCENT_DARK}; color: {T.TEXT}; }}
QHeaderView::section {{ background: {T.CARD}; color: {T.MUTED}; border: none; padding: 4px 6px; }}
QLabel#muted {{ color: {T.MUTED}; }}
"""


def _is_url(text: str) -> bool:
    from .local import is_http_url
    return is_http_url(text)


class ExtEpgDialog(QDialog):
    """Список источников стороннего EPG и их состояние."""

    def __init__(self, win, parent=None):
        super().__init__(parent or win)
        self.win = win
        self.ext = win.ext_epg
        self.setWindowTitle(tr("Сторонний EPG"))
        self.setMinimumWidth(640)
        self.setStyleSheet(_style())
        v = QVBoxLayout(self)
        v.setContentsMargins(18, 16, 18, 14)
        v.setSpacing(10)
        info = QLabel(tr("Сторонний EPG (XMLTV) дополняет программу из плейлиста: для каналов без программы "
                         "в плейлисте и для каналов, где у стороннего EPG архив длиннее (передачи дальше в "
                         "прошлое). Поровну — остаётся программа плейлиста. Из нескольких источников канал "
                         "берёт тот, где архив длиннее; поровну — тот, что выше в списке.") + " " +
                      tr("Снимите галочку, чтобы выключить источник, не удаляя его. Где программа взята "
                         "из стороннего EPG, рядом стоит жёлтая метка «EPG»."))
        info.setWordWrap(True)
        v.addWidget(info)
        h = QHBoxLayout()
        h.setSpacing(10)
        self.list = QListWidget()
        self.list.setMinimumHeight(170)
        self.list.setWordWrap(True)
        self.list.currentRowChanged.connect(self._sync_buttons)
        self.list.itemChanged.connect(self._toggled)
        h.addWidget(self.list, 1)
        col = QVBoxLayout()
        col.setSpacing(6)
        self.add_url = QPushButton(tr("Добавить ссылку…"))
        self.add_file = QPushButton(tr("Добавить файл…"))
        self.remove = QPushButton(tr("Удалить"))
        self.up = QPushButton(tr("Выше"))
        self.down = QPushButton(tr("Ниже"))
        for b, fn in ((self.add_url, self._add_url), (self.add_file, self._add_file), (self.remove, self._remove),
                      (self.up, lambda: self._move(-1)), (self.down, lambda: self._move(1))):
            b.clicked.connect(fn)
            col.addWidget(b)
        col.addStretch(1)
        h.addLayout(col)
        v.addLayout(h)
        self.state = QLabel()
        self.state.setObjectName("muted")
        self.state.setWordWrap(True)
        v.addWidget(self.state)
        every = QHBoxLayout()
        every.addWidget(QLabel(tr("Скачивать программу заново:")))
        self.every = QComboBox()
        for k, t in (("6h", tr("Раз в 6 часов")), ("12h", tr("Раз в 12 часов")), ("1d", tr("Раз в день")),
                     ("2d", tr("Раз в 2 дня"))):
            self.every.addItem(t, k)
        self.every.setCurrentIndex(max(0, self.every.findData(self.win.s["ext_epg_refresh"])))
        self.every.currentIndexChanged.connect(self._every_changed)
        every.addWidget(self.every)
        every.addStretch(1)
        v.addLayout(every)
        prim = QHBoxLayout()
        prim.addWidget(QLabel(tr("Главный EPG:")))
        self.primary = QComboBox()
        self.primary.addItem(tr("Из плейлиста (url-tvg)"), "builtin")
        self.primary.addItem(tr("Сторонний"), "ext")
        self.primary.setToolTip(tr("Чья программа передач основная. Где в главной нет передач, "
                                   "дыры заполняются другой."))
        self.primary.setCurrentIndex(max(0, self.primary.findData(self.win.s["epg_primary"])))
        self.primary.currentIndexChanged.connect(self._rules_changed)
        prim.addWidget(self.primary)
        prim.addStretch(1)
        v.addLayout(prim)
        self.prefer_ru = QCheckBox(tr("Если встроенная программа не на русском, а сторонняя на русском — "
                                      "брать стороннюю"))
        self.prefer_ru.setChecked(bool(self.win.s["epg_prefer_ru"]))
        self.prefer_ru.toggled.connect(self._rules_changed)
        v.addWidget(self.prefer_ru)
        row = QHBoxLayout()
        self.refresh = QPushButton(tr("Обновить сейчас"))
        self.refresh.clicked.connect(lambda: self.win.ext_epg_reload(force=True))
        self.map_btn = QPushButton(tr("Сопоставить каналы…"))
        self.map_btn.clicked.connect(lambda: ExtEpgMapDialog(self.win, self).exec())
        close = QPushButton(tr("Закрыть"))
        close.setDefault(True)
        close.clicked.connect(self.accept)
        row.addWidget(self.refresh)
        row.addWidget(self.map_btn)
        row.addStretch(1)
        row.addWidget(close)
        v.addLayout(row)
        self._taken: dict[str, int] = {}
        self._fill()
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self._update_state)
        self.timer.start()

    # --- список
    def _src_text(self, src: dict) -> str:
        st = self.ext.status.get(src["id"])
        kind = tr("Файл") if src["kind"] == "file" else tr("Ссылка")
        if src.get("off"):
            state = tr("выключен — программа из него не берётся")
        elif self.ext.busy:
            state = tr("загрузка…")
        elif st is None:
            state = tr("ещё не загружен")
        elif st.get("error"):
            state = tr("ошибка: {reason}", reason=st["error"])
        else:
            when = dt.datetime.fromtimestamp(st["when"]).strftime("%d.%m %H:%M") if st.get("when") else "—"
            state = tr("каналов в файле: {n}, совпало с вашими: {m} · данные от {when}",
                       n=st["channels"], m=st["matched"], when=when)
            state += "\n    " + tr("программа взята для каналов: {n}", n=self._taken.get(src["id"], 0))
        return f"{kind}: {src['location']}\n    {state}"

    def _fill(self):
        row = self.list.currentRow()
        self.list.blockSignals(True)
        self.list.clear()
        for src in self.ext.all_sources():
            it = QListWidgetItem(self._src_text(src))
            it.setData(Qt.UserRole, src["id"])
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked if src.get("off") else Qt.Checked)
            it.setToolTip(src["location"] + "\n" + tr("Галочка — использовать этот источник (снимите, чтобы "
                                                     "выключить, не удаляя)"))
            if src.get("off"):
                it.setForeground(QColor(T.MUTED))
            self.list.addItem(it)
        self.list.blockSignals(False)
        if self.list.count():
            self.list.setCurrentRow(max(0, min(row, self.list.count() - 1)))
        self._sync_buttons()
        self._update_state()

    def _update_state(self):
        self._taken = self.ext.taken()
        for i, src in enumerate(self.ext.all_sources()):
            it = self.list.item(i)
            if it is not None:
                text = self._src_text(src)
                if it.text() != text:
                    it.setText(text)
        total = sum(self._taken.values())
        text = self.ext.summary()
        if self.ext.enabled() and self.ext.loaded_at and not self.ext.busy:
            text += "\n" + tr("Всего каналов с программой из стороннего EPG: {n}", n=total) + " " + \
                tr("(учитываются каналы без EPG в плейлисте и те, чья программа уже открывалась)")
        self.state.setText(text)
        self.refresh.setEnabled(self.ext.enabled() and not self.ext.busy)
        self.map_btn.setEnabled(self.ext.enabled())

    def _rules_changed(self, *_):
        self.win.s["epg_primary"] = self.primary.currentData()
        self.win.s["epg_prefer_ru"] = self.prefer_ru.isChecked()
        self.win.epg_rules_changed()

    def _every_changed(self, *_):
        self.win.s["ext_epg_refresh"] = self.every.currentData()
        if self.ext.needs_load():                      # интервал стал короче, чем возраст программы
            self.win.ext_epg_reload()

    def _sync_buttons(self, *_):
        r, n = self.list.currentRow(), self.list.count()
        self.remove.setEnabled(r >= 0)
        self.up.setEnabled(r > 0)
        self.down.setEnabled(0 <= r < n - 1)

    def _save(self, sources: list[dict]):
        self.win.s["ext_epg"] = sources
        self._fill()
        self.win.ext_epg_reload()

    # --- кнопки
    def _add_url(self):
        clip = (QGuiApplication.clipboard().text() or "").strip()
        url, ok = QInputDialog.getText(self, tr("Сторонний EPG"),
                                       tr("Ссылка на программу XMLTV (.xml или .xml.gz):"),
                                       text=clip if _is_url(clip) else "")
        url = (url or "").strip()
        if not ok or not url:
            return
        if not _is_url(url):
            QMessageBox.warning(self, APP_NAME, tr("Нужна ссылка, начинающаяся с http:// или https://"))
            return
        if any(x["location"] == url for x in self.ext.all_sources()):
            return
        self._save(self.ext.all_sources() + [new_source("url", url)])

    def _add_file(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Файл программы XMLTV"), "",
                                              tr("Программа XMLTV") + " (*.xml *.gz *.xmltv);;" + tr("Все файлы") + " (*)")
        if not path or any(x["location"] == path for x in self.ext.all_sources()):
            return
        self._save(self.ext.all_sources() + [new_source("file", path)])

    def _remove(self):
        r = self.list.currentRow()
        srcs = self.ext.all_sources()
        if 0 <= r < len(srcs):
            sid = srcs[r]["id"]
            del srcs[r]
            # ручные сопоставления с удалённым источником больше не действуют
            self.win.s["ext_epg_map"] = {k: v for k, v in self.win.s["ext_epg_map"].items()
                                         if not v.startswith(sid + "|")}
            self._save(srcs)

    def _toggled(self, it: QListWidgetItem):
        """Галочка у источника: выключить (не удаляя) или включить снова."""
        sid = it.data(Qt.UserRole)
        off = it.checkState() != Qt.Checked
        srcs = self.ext.all_sources()
        for x in srcs:
            if x["id"] == sid:
                if bool(x.get("off")) == off:
                    return
                if off:
                    x["off"] = True
                else:
                    x.pop("off", None)
        self._save(srcs)

    def _move(self, d: int):
        r = self.list.currentRow()
        srcs = self.ext.all_sources()
        if 0 <= r < len(srcs) and 0 <= r + d < len(srcs):
            srcs[r], srcs[r + d] = srcs[r + d], srcs[r]
            self.list.setCurrentRow(r + d)
            self._save(srcs)
            self.list.setCurrentRow(r + d)


class ExtEpgMapDialog(QDialog):
    """Таблица: канал плейлиста → канал стороннего EPG (авто / вручную / не найден)."""

    def __init__(self, win, parent=None):
        super().__init__(parent or win)
        self.win = win
        self.ext = win.ext_epg
        self.setWindowTitle(tr("Сопоставление каналов"))
        self.resize(760, 560)
        self.setStyleSheet(_style())
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 12)
        v.setSpacing(8)
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("Поиск канала"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._fill)
        self.only_missing = QCheckBox(tr("Только каналы без программы в плейлисте"))
        self.only_missing.setChecked(True)
        self.only_missing.toggled.connect(self._fill)
        top.addWidget(self.search, 1)
        top.addWidget(self.only_missing)
        v.addLayout(top)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([tr("Канал"), tr("Программа из стороннего EPG"), tr("Как")])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.cellDoubleClicked.connect(lambda r, _c: self._pick(r))
        v.addWidget(self.table, 1)
        self.hint = QLabel(tr("Двойной щелчок по строке — выбрать канал вручную"))
        self.hint.setObjectName("muted")
        v.addWidget(self.hint)
        row = QHBoxLayout()
        pick = QPushButton(tr("Выбрать…"))
        pick.clicked.connect(lambda: self._pick(self.table.currentRow()))
        close = QPushButton(tr("Закрыть"))
        close.clicked.connect(self.accept)
        row.addWidget(pick)
        row.addStretch(1)
        row.addWidget(close)
        v.addLayout(row)
        self._keys: list[str] = []
        self._fill()
        self._loaded_at = self.ext.loaded_at
        self.timer = QTimer(self)                          # после перезагрузки EPG — обновить таблицу
        self.timer.setInterval(700)
        self.timer.timeout.connect(self._maybe_refill)
        self.timer.start()

    def _maybe_refill(self):
        if self.ext.loaded_at != self._loaded_at and not self.ext.busy:
            self._loaded_at = self.ext.loaded_at
            self._fill()

    def missing_keys(self) -> set[str]:
        """Каналы без программы в плейлисте: у канала нет EPG или программа пуста."""
        out = set()
        for c in self.win.channels:
            k = key_of(c.name)
            eid = c.epg_id
            if not eid or self.ext.is_synthetic(eid) or eid in self.ext.used:
                out.add(k)
                continue
            entry = self.win.epg_cache.get(eid) or getattr(self.win, "_now_cache", {}).get(eid)
            if entry is not None and not entry[1]:
                out.add(k)
        return out

    def _fill(self, *_):
        names = self.ext.channel_names()
        q = key_of(self.search.text())
        keys = sorted(names, key=lambda k: names[k].lower())
        if self.only_missing.isChecked():
            miss = self.missing_keys()
            keys = [k for k in keys if k in miss]
        if q:
            keys = [k for k in keys if q in k]
        manual = self.win.s["ext_epg_map"]
        titles = {sid: dict(cat) for sid, cat in self.ext.catalog.items()}
        self._keys = keys
        self.table.setRowCount(len(keys))
        for r, k in enumerate(keys):
            m = self.ext.match.get(k)
            if manual.get(k) == "-":
                target, how = tr("не использовать"), tr("вручную")
            elif m:
                target = titles.get(m[0], {}).get(m[1], m[1])
                how = tr("вручную") if m[2] == "manual" else tr("авто")
            else:
                target, how = "—", tr("не найден")
            for c, text in enumerate((names[k], target, how)):
                it = QTableWidgetItem(text)
                if c == 2 and how == tr("не найден"):
                    it.setForeground(Qt.gray)
                self.table.setItem(r, c, it)

    def _pick(self, row: int):
        if 0 <= row < len(self._keys):
            k = self._keys[row]
            if pick_channel(self.win, self, k, self.ext.channel_names().get(k, k)):
                self._fill()


def pick_channel(win, parent, key: str, name: str) -> bool:
    """Выбрать для канала (по названию) канал стороннего EPG вручную. True — сопоставление изменено."""
    ext = win.ext_epg
    if not ext.catalog:
        QMessageBox.information(parent, APP_NAME, tr("Сторонний EPG ещё не загружен — подождите немного "
                                                       "или нажмите «Обновить сейчас»"))
        return False
    d = QDialog(parent)
    d.setWindowTitle(tr("Программа из стороннего EPG — {name}", name=name))
    d.resize(520, 560)
    d.setStyleSheet(_style())
    v = QVBoxLayout(d)
    v.setContentsMargins(16, 14, 16, 12)
    v.setSpacing(8)
    title = QLabel(name)
    title.setFont(T.font(11, QFont.Bold))
    v.addWidget(title)
    search = QLineEdit()
    search.setPlaceholderText(tr("Поиск канала в стороннем EPG"))
    search.setClearButtonEnabled(True)
    search.setText(name)
    v.addWidget(search)
    lst = QListWidget()
    v.addWidget(lst, 1)
    many = len(ext.catalog) > 1
    src_no = {x["id"]: i + 1 for i, x in enumerate(ext.sources())}
    entries = [(sid, xid, title_) for sid, cat in ext.catalog.items() for xid, title_ in cat]
    current = win.s["ext_epg_map"].get(key)

    def fill():
        q = key_of(search.text())
        lst.clear()
        for label, data in ((tr("Автоматически (по названию)"), None), (tr("Не использовать сторонний EPG"), "-")):
            it = QListWidgetItem(label)
            it.setData(Qt.UserRole, data)
            f = it.font()
            f.setItalic(True)
            it.setFont(f)
            lst.addItem(it)
        shown = 0
        for sid, xid, t in entries:
            if q and q not in key_of(t) and q not in key_of(xid):
                continue
            it = QListWidgetItem(t + (f"   [{src_no.get(sid, '?')}]" if many else "") + f"   ({xid})")
            it.setData(Qt.UserRole, f"{sid}|{xid}")
            lst.addItem(it)
            if f"{sid}|{xid}" == current:
                lst.setCurrentItem(it)
            shown += 1
            if shown >= 500:
                break
        if lst.currentItem() is None:
            lst.setCurrentRow(1 if current == "-" else (2 if lst.count() > 2 and q else 0))

    search.textChanged.connect(lambda _t: fill())
    fill()
    if not key_of(name) or lst.count() <= 2:        # по названию ничего — показать всё
        search.setText("")
    row = QHBoxLayout()
    ok = QPushButton(tr("Выбрать"))
    ok.setDefault(True)
    cancel = QPushButton(tr("Отмена"))
    row.addStretch(1)
    row.addWidget(ok)
    row.addWidget(cancel)
    v.addLayout(row)
    ok.clicked.connect(d.accept)
    cancel.clicked.connect(d.reject)
    lst.itemDoubleClicked.connect(lambda _it: d.accept())
    if d.exec() != QDialog.Accepted or lst.currentItem() is None:
        return False
    choice = lst.currentItem().data(Qt.UserRole)
    m = dict(win.s["ext_epg_map"])
    if choice is None:
        m.pop(key, None)
    else:
        m[key] = choice
    if m == win.s["ext_epg_map"]:
        return False
    win.s["ext_epg_map"] = m
    win.ext_epg_reload()
    return True
