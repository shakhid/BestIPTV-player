"""Порядок каналов и категорий в окне: кнопка «Сортировка» над списком каналов, ручной порядок
(выбрать несколько каналов и переместить вверх/вниз/в начало/в конец, перетащить мышью),
окно «Категории» (свой порядок, в том числе «★ Избранное», и скрытие категорий).
Логика сортировок — sorting.py; окно — ModernWindow."""
from __future__ import annotations

from PySide6.QtCore import QItemSelectionModel, Qt
from PySide6.QtGui import QActionGroup, QKeySequence, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QMenu, QPushButton, QVBoxLayout)

from . import sorting
from .i18n import tr
from .mainwindow import FAV_GROUP, HISTORY_GROUP

MOVE_LABELS = (("up", "Переместить выше", "Alt+Up"), ("down", "Переместить ниже", "Alt+Down"),
               ("top", "Переместить в начало", "Alt+Home"), ("bottom", "Переместить в конец", "Alt+End"))


class SortingMixin:
    # --- кнопка и меню
    def _init_sorting(self, head_layout, before_widget=None):
        from .ui_widgets import IconButton
        self.sort_btn = IconButton("sort", tr("Порядок каналов и категорий"), 16, "MUTED", 26)
        self.sort_btn.clicked.connect(self._show_sort_menu)
        i = head_layout.indexOf(before_widget) if before_widget is not None else -1
        if i >= 0:
            head_layout.insertWidget(i, self.sort_btn)
        else:
            head_layout.addWidget(self.sort_btn)
        for where, _text, keys in MOVE_LABELS:
            sc = QShortcut(QKeySequence(keys), self.chan_list)
            sc.setContext(Qt.WidgetShortcut)
            sc.activated.connect(lambda w=where: self.move_selected_channels(w))
        sc = QShortcut(QKeySequence(Qt.Key_Escape), self.chan_list)
        sc.setContext(Qt.WidgetShortcut)
        sc.activated.connect(self._collapse_selection)
        self.chan_list.model().rowsMoved.connect(self._channels_dragged)
        # подсказка над списком: как выбрать несколько и переместить; сколько выбрано
        self.sort_hint = QLabel()
        self.sort_hint.setObjectName("muted")
        self.sort_hint.setWordWrap(True)
        self.sort_hint.setTextFormat(Qt.PlainText)
        from . import theme as T
        self.sort_hint.setFont(T.font(8.5))
        lv = getattr(self, "_left_lv", None)
        if lv is not None:
            lv.insertWidget(max(0, lv.indexOf(self.chan_list)), self.sort_hint)
        self.sort_hint.hide()
        self.chan_list.itemSelectionChanged.connect(self._selection_changed)
        self._update_sort_tooltip()

    def _update_sort_tooltip(self):
        if hasattr(self, "sort_btn"):
            self.sort_btn.setToolTip(tr("Порядок каналов: {mode}", mode=sorting.label(sorting.CHANNEL_SORTS,
                                                                                         self.s["chan_sort"]))
                                     + "\n" + tr("Порядок категорий: {mode}",
                                                 mode=sorting.label(sorting.CATEGORY_SORTS, self.s["cat_sort"])))

    def _show_sort_menu(self):
        m = QMenu(self)
        self.fill_sort_menu(m)
        m.exec(self.sort_btn.mapToGlobal(self.sort_btn.rect().bottomLeft()))

    @staticmethod
    def _menu_header(m: QMenu, text: str):
        """Заголовок раздела меню: в оформлении Windows addSection рисует только линию — поэтому
        отдельная строка жирным (не нажимается)."""
        a = m.addAction(text)
        a.setEnabled(False)
        f = a.font()
        f.setBold(True)
        a.setFont(f)
        return a

    def fill_sort_menu(self, m: QMenu):
        self._menu_header(m, tr("Порядок каналов (в категории)"))
        g = QActionGroup(m)
        for key, text in sorting.CHANNEL_SORTS:
            a = m.addAction(tr(text))
            a.setCheckable(True)
            a.setChecked(self.s["chan_sort"] == key)
            g.addAction(a)
            a.triggered.connect(lambda _=False, k=key: self.set_channel_sort(k))
        mv = m.addMenu(tr("Переместить выбранные"))
        can = self._can_move()
        for where, text, keys in MOVE_LABELS:
            a = mv.addAction(tr(text), lambda w=where: self.move_selected_channels(w))
            a.setShortcut(QKeySequence(keys))
            a.setEnabled(can)
        hint = mv.addAction(tr("Выбрать несколько: Ctrl + щелчок, подряд: Shift + щелчок"))
        hint.setEnabled(False)
        m.addSeparator()
        self._menu_header(m, tr("Порядок категорий"))
        g2 = QActionGroup(m)
        for key, text in sorting.CATEGORY_SORTS:
            a = m.addAction(tr(text))
            a.setCheckable(True)
            a.setChecked(self.s["cat_sort"] == key)
            g2.addAction(a)
            a.triggered.connect(lambda _=False, k=key: self.set_category_sort(k))
        m.addAction(tr("Порядок и скрытие категорий…"), self.edit_categories)

    def set_channel_sort(self, key: str):
        if key not in sorting.CHANNEL_SORT_KEYS:
            return
        self.s["chan_sort"] = key
        self._update_sort_tooltip()
        self._fill_channels()
        self.statusBar().showMessage(tr("Порядок каналов: {mode}", mode=sorting.label(sorting.CHANNEL_SORTS, key))
                                     + ("  ·  " + tr("Выделите каналы (Ctrl, Shift) и перетащите мышью или "
                                                     "нажмите Alt+↑ / Alt+↓") if key == "manual" else ""), 6000)

    def set_category_sort(self, key: str):
        if key not in sorting.CATEGORY_SORT_KEYS:
            return
        self.s["cat_sort"] = key
        self._update_sort_tooltip()
        self._fill_groups()

    # --- ручной порядок каналов
    def _can_move(self) -> bool:
        gid = self.group_box.currentData()
        return gid != HISTORY_GROUP and not self.search.text().strip()

    def _manual_drag_allowed(self) -> bool:
        """Перетаскивать каналы мышью: свой порядок (или «Избранное» в его порядке), вид «Список»,
        без поиска."""
        if not self._can_move() or self.s["channel_view"] == "tiles":
            return False
        gid = self.group_box.currentData()
        return self.s["chan_sort"] == "manual" or (gid == FAV_GROUP and self.s["chan_sort"] == "site")

    def _apply_list_modes(self):
        """После заполнения списка: перетаскивание и выбор нескольких — только где порядок свой."""
        drag = self._manual_drag_allowed()
        lst = self.chan_list
        lst.setDragDropMode(QAbstractItemView.InternalMove if drag else QAbstractItemView.NoDragDrop)
        lst.setDefaultDropAction(Qt.MoveAction)
        lst.setSelectionMode(QAbstractItemView.ExtendedSelection if self._can_move()
                             else QAbstractItemView.SingleSelection)
        self._update_sort_hint()
        if drag:
            lst.setToolTip(tr("Перетащите каналы мышью или выделите несколько (Ctrl, Shift) и нажмите "
                              "Alt+↑ / Alt+↓ / Alt+Home / Alt+End"))
        else:
            lst.setToolTip("")

    def _selection_changed(self):
        self.chan_list.viewport().update()               # отметка ✓ зависит от числа выбранных
        self._update_sort_hint()

    def _update_sort_hint(self):
        h = getattr(self, "sort_hint", None)
        if h is None:
            return
        n = len(self.chan_list.selectedItems()) if self._can_move() else 0
        manual = self._can_move() and (self.s["chan_sort"] == "manual" or n > 1)
        if not manual:
            h.hide()
            return
        text = tr("Выбрано каналов: {n} — Alt+↑ / Alt+↓ — выше / ниже, Alt+Home / Alt+End — в начало / "
                  "в конец, Esc — снять выбор", n=n) if n > 1 else \
            tr("Свой порядок: Ctrl + щелчок — выбрать несколько каналов, Shift + щелчок — подряд; "
               "потом Alt+↑ / Alt+↓ или перетащите мышью")
        h.setText(text)
        h.show()

    def _collapse_selection(self):
        cur = self.chan_list.currentItem()
        self.chan_list.clearSelection()
        if cur is not None:
            cur.setSelected(True)

    def _selected_uids(self) -> list[str]:
        items = self.chan_list.selectedItems() or ([self.chan_list.currentItem()]
                                                   if self.chan_list.currentItem() else [])
        return [it.data(Qt.UserRole) for it in items if it is not None]

    def _save_channel_order(self, shown: list[str]):
        gid = self.group_box.currentData()
        if gid == FAV_GROUP and self.s["chan_sort"] in ("site", "manual"):
            self.s["favorites"] = sorting.merge_order(self.s["favorites"], shown)
            return
        scope = self._order_scope(gid)
        orders = dict(self.s["chan_order"])
        orders.pop(scope, None)
        orders[scope] = sorting.merge_order(self.s["chan_order"].get(scope, []), shown)
        while len(orders) > sorting.SCOPES_LIMIT:
            orders.pop(next(iter(orders)))
        self.s["chan_order"] = orders

    def move_selected_channels(self, where: str):
        """Выбранные каналы — выше / ниже / в начало / в конец. Если порядок был не свой —
        он становится своим (с тем, что на экране, за основу)."""
        if not self._can_move():
            self.statusBar().showMessage(tr("Здесь порядок не меняется (поиск или «Недавние»)"), 4000)
            return
        sel = self._selected_uids()
        if not sel:
            return
        shown = [c.uid for c in self.visible_channels]
        gid = self.group_box.currentData()
        if self.s["chan_sort"] != "manual" and not (gid == FAV_GROUP and self.s["chan_sort"] == "site"):
            self.s.data["chan_sort"] = "manual"
            self._update_sort_tooltip()
            self.statusBar().showMessage(tr("Порядок каналов: {mode}",
                                            mode=sorting.label(sorting.CHANNEL_SORTS, "manual")), 4000)
        new = sorting.move(shown, sel, where)
        self._save_channel_order(new)
        cur = self.chan_list.currentItem().data(Qt.UserRole) if self.chan_list.currentItem() else sel[0]
        bar = self.chan_list.verticalScrollBar().value()
        self._fill_channels()
        self.chan_list.verticalScrollBar().setValue(bar)
        want = set(sel)
        for i in range(self.chan_list.count()):
            it = self.chan_list.item(i)
            if it.data(Qt.UserRole) == cur:
                self.chan_list.setCurrentItem(it, QItemSelectionModel.NoUpdate)
        for i in range(self.chan_list.count()):
            it = self.chan_list.item(i)
            it.setSelected(it.data(Qt.UserRole) in want)
        it = self.channel_items.get(cur)
        if it is not None:
            self.chan_list.scrollToItem(it, QAbstractItemView.EnsureVisible)

    def _channels_dragged(self, *_):
        """Каналы перетащили мышью: запомнить новый порядок."""
        if not self._manual_drag_allowed():
            return
        shown = [self.chan_list.item(i).data(Qt.UserRole) for i in range(self.chan_list.count())]
        self._save_channel_order(shown)
        by_uid = {c.uid: c for c in self.channels}
        self.visible_channels = [by_uid[u] for u in shown if u in by_uid]
        self.chan_list.viewport().update()                # номера строк
        if getattr(self, "_fs", False):
            self._fill_strip()

    def channel_click_is_selection(self) -> bool:
        """Щелчок с Ctrl или Shift — выбор нескольких каналов, а не включение канала."""
        mods = QApplication.keyboardModifiers()
        return bool(mods & (Qt.ControlModifier | Qt.ShiftModifier)) and \
            self.chan_list.selectionMode() == QAbstractItemView.ExtendedSelection

    # --- категории
    def edit_categories(self):
        dlg = CategoriesDialog(self)
        if dlg.exec():
            order, hidden = dlg.result_order()
            self.s.data["cat_order"] = order
            self.s.data["cat_hidden"] = hidden
            if dlg.new_mode:
                self.s.data["cat_sort"] = dlg.new_mode
            self.s.save()
            self._update_sort_tooltip()
            self._fill_groups()


class CategoriesDialog(QDialog):
    """Свой порядок категорий (любую, в том числе «★ Избранное», — в любое место) и скрытие:
    галочка снята — категории нет среди категорий (её каналы — во «Все» и в поиске)."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.new_mode = None                 # порядок меняли: "manual"; «Как в плейлисте»: "site"
        self.setWindowTitle(tr("Категории"))
        self.resize(460, 560)
        from .ui_extepg import _style
        self.setStyleSheet(_style())                     # цвета списка — из темы окна
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 14, 16, 12)
        v.setSpacing(8)
        info = QLabel(tr("Перетащите категории мышью или выделите и нажмите кнопки справа. Снимите галочку, "
                         "чтобы скрыть категорию: её каналы останутся во «Все» и в поиске."))
        info.setWordWrap(True)
        v.addWidget(info)
        h = QHBoxLayout()
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.setDefaultDropAction(Qt.MoveAction)
        self.list.model().rowsMoved.connect(self._moved)
        h.addWidget(self.list, 1)
        col = QVBoxLayout()
        for where, text, _keys in MOVE_LABELS:
            b = QPushButton(tr(text))
            b.clicked.connect(lambda _=False, w=where: self.move(w))
            col.addWidget(b)
        col.addStretch(1)
        h.addLayout(col)
        v.addLayout(h, 1)
        row = QHBoxLayout()
        reset = QPushButton(tr("Как в плейлисте"))
        reset.clicked.connect(self.reset)
        ok = QPushButton(tr("Готово"))
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        cancel = QPushButton(tr("Отмена"))
        cancel.clicked.connect(self.reject)
        row.addWidget(reset)
        row.addStretch(1)
        row.addWidget(ok)
        row.addWidget(cancel)
        v.addLayout(row)
        hidden = set(win.s["cat_hidden"])
        self._fill(win.ordered_groups(), hidden)

    def _fill(self, groups, hidden):
        self.list.clear()
        for gid, title, n in groups:
            it = QListWidgetItem(f"{title}   ({n})")
            it.setData(Qt.UserRole, gid)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked if gid in hidden else Qt.Checked)
            self.list.addItem(it)

    def _ids(self) -> list[str]:
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]

    def _moved(self, *_):
        self.new_mode = "manual"

    def move(self, where: str):
        sel = [it.data(Qt.UserRole) for it in self.list.selectedItems()]
        if not sel:
            return
        hidden = {self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                  if self.list.item(i).checkState() != Qt.Checked}
        by_id = {g[0]: g for g in self.win.ordered_groups()}
        new = sorting.move(self._ids(), sel, where)
        self._fill([by_id[g] for g in new if g in by_id], hidden)
        for i in range(self.list.count()):
            it = self.list.item(i)
            it.setSelected(it.data(Qt.UserRole) in set(sel))
        self.new_mode = "manual"

    def reset(self):
        """Порядок «как в плейлисте» («★ Избранное» — первым)."""
        hidden = {self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                  if self.list.item(i).checkState() != Qt.Checked}
        self._fill(self.win.ordered_groups(mode="site"), hidden)
        self.new_mode = "site"

    def result_order(self) -> tuple[list[str], list[str]]:
        ids = self._ids()
        hidden = [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())
                  if self.list.item(i).checkState() != Qt.Checked]
        # скрытые, которых сейчас нет (другой плейлист), не забываются
        keep = [g for g in self.win.s["cat_hidden"] if g not in set(ids)]
        order = ids + [g for g in self.win.s["cat_order"] if g not in set(ids)]
        return order[:2000], (hidden + keep)[:2000]


