"""Поиск: каналы и передачи всех каналов («Где сегодня футбол?»), управление с клавиатуры."""
from __future__ import annotations

import datetime as dt
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QListWidgetItem)

from . import density as D
from .models import Program
from .dialogs import esc, run_async
from .i18n import day_title, tr
from .mainwindow import local


IDX_PARALLEL = 3         # одновременных запросов программы при поиске по передачам
IDX_TTL = 3 * 3600       # сек, сколько программа канала годится для поиска


class ProgramSearchMixin:
    """Поиск: каналы и передачи всех каналов («Где сегодня футбол?»), управление с клавиатуры. Часть ModernWindow."""

    def _search_key(self, obj, e) -> bool:
        """Поиск с клавиатуры: ↓ — к результатам, Enter — включить первый найденный, Esc — очистить;
        ↑ в начале списка — обратно в поле поиска, ↓ в конце каналов — к найденным передачам."""
        k = e.key()
        lists = [w for w in (self.chan_list, self.hits) if w.isVisible() and w.count()]
        if obj is self.search:
            if k == Qt.Key_Down and lists:
                lists[0].setFocus(Qt.TabFocusReason)
                lists[0].setCurrentRow(0)
                return True
            if k in (Qt.Key_Return, Qt.Key_Enter) and self.search.text().strip() and lists:
                first = lists[0].item(0)
                (self._channel_activated if lists[0] is self.chan_list else self._hit_activated)(first)
                return True
            if k == Qt.Key_Escape and self.search.text():
                self.search.clear()
                return True
            return False
        if not self.search.text().strip():
            return False
        row = obj.currentRow()
        if k == Qt.Key_Up and row <= 0:
            if obj is self.hits and self.chan_list in lists:
                self.chan_list.setFocus(Qt.TabFocusReason)
                self.chan_list.setCurrentRow(self.chan_list.count() - 1)
            else:
                self.search.setFocus(Qt.TabFocusReason)
            return True
        if k == Qt.Key_Down and obj is self.chan_list and row >= obj.count() - 1 and self.hits in lists:
            self.hits.setFocus(Qt.TabFocusReason)
            self.hits.setCurrentRow(0)
            return True
        if k == Qt.Key_Escape:
            self.search.clear()
            self.search.setFocus(Qt.TabFocusReason)
            return True
        return False

    def search_query(self) -> str:
        return self.search.text().strip()

    @staticmethod
    def _norm(s: str) -> str:
        return s.lower().replace("ё", "е")

    def when_text(self, p: Program) -> str:
        """«сейчас, до 22:45» / «Сегодня, 21:00» / «Завтра, 09:30» / «Вт, 27 октября, 18:00»."""
        now = time.time()
        if p.start_ts <= now < p.stop_ts:
            return tr("сейчас, до {time}", time=f"{local(p.stop):%H:%M}")
        d = local(p.start).date()
        delta = (d - dt.date.today()).days
        day = {0: tr("Сегодня"), 1: tr("Завтра"), -1: tr("Вчера")}.get(delta) or day_title(d)
        return f"{day}, {local(p.start):%H:%M}"

    def _search_changed(self, *_):
        self._hits_timer.start()

    def _search_programs(self):
        """Передачи всех каналов плейлиста, в названии которых есть искомое (от 3 букв)."""
        q = self._norm(self.search.text().strip())
        if len(q) < 3:
            self._idx_queue.clear()
            self._idx_pending.clear()
            self.hits.clear()
            self.hits.hide()
            self.hits_head.hide()
            self._chan_list_room(compact=False)
            return
        self._idx_start()
        hits = self._find_hits(q)
        cur = self.hits.currentItem().data(Qt.UserRole) if self.hits.currentItem() else None
        self.hits.setUpdatesEnabled(False)
        self.hits.clear()
        for uid, prog in hits:
            it = QListWidgetItem()
            it.setData(Qt.UserRole, (uid, prog))
            ch = self._by_uid.get(uid)
            tip = f"<b>{esc(prog.title)}</b><br><small>{esc(ch.name if ch else '')} · " \
                  f"{local(prog.start):%d.%m %H:%M}–{local(prog.stop):%H:%M}</small>"
            if prog.desc:
                tip += f"<br>{esc(prog.desc[:300])}"
            it.setToolTip(f"<qt>{tip}</qt>")
            self.hits.addItem(it)
            if cur and cur[0] == uid and cur[1].start_ts == prog.start_ts:
                self.hits.setCurrentItem(it)
        self.hits.setUpdatesEnabled(True)
        loading = self._idx_total and self._idx_done < self._idx_total
        if hits:
            text = tr("Передачи: {n}", n=len(hits))
        elif loading:
            text = tr("Передачи")
        else:
            text = tr("Передачи не найдены")
        if loading:
            text += "  ·  " + tr("ищу в программе {done}/{total}…", done=self._idx_done, total=self._idx_total)
        self.hits_head.setText(text)
        self.hits_head.show()
        self.hits.setVisible(bool(hits))
        # каналов нашлось мало — список передач получает остальное место
        self._chan_list_room(compact=bool(hits) and self.chan_list.count() <= 3)
        self.chan_list.setVisible(self.chan_list.count() > 0 or not hits)

    def _chan_list_room(self, compact: bool):
        """Высота списка каналов: обычно — всё свободное место панели; при найденных передачах и
        2–3 найденных каналах — ровно по строкам, остальное — списку передач."""
        if compact:
            n = max(1, self.chan_list.count())
            self._left_lv.setStretchFactor(self.chan_list, 0)
            self.chan_list.setMaximumHeight(n * D.channel_row(self.s["channel_spacing"]) + 6)
        else:
            self._left_lv.setStretchFactor(self.chan_list, 1)
            self.chan_list.setMaximumHeight(16777215)
        self.chan_list.show()

    def _find_hits(self, q: str, limit: int = 300) -> list:
        now = time.time()
        fwd = int(self.s["epg_days_forward"])
        back = int(self.s["epg_days_back"])
        order = {c.uid: i for i, c in enumerate(self.channels)}
        seen, out = set(), []
        for c in self.channels:
            if not c.epg_id or not self._allowed(c):
                continue
            entry = self.epg_cache.get(c.epg_id)
            if not entry:
                continue
            days = getattr(c, "archive_days", 0) or back
            earliest = now - min(back, days) * 86400
            for p in entry[1]:
                if p.start_ts > now + (fwd + 1) * 86400:
                    continue
                if p.stop_ts <= now and (not c.have_archive or p.start_ts < earliest):
                    continue                         # прошла, архива нет — смотреть нечего
                if q not in self._norm(p.title):
                    continue
                key = (c.uid, p.start_ts)
                if key in seen:
                    continue
                seen.add(key)
                out.append((c.uid, p))

        def rank(h):
            uid, p = h
            if p.start_ts <= now < p.stop_ts:
                return (0, order.get(uid, 0), 0)
            if p.start_ts > now:
                return (1, p.start_ts, order.get(uid, 0))
            return (2, -p.start_ts, order.get(uid, 0))
        out.sort(key=rank)
        return out[:limit]

    def _idx_start(self):
        """Загрузить в фоне программу всех каналов, у которых её ещё нет (или она устарела)."""
        now = time.time()
        want = []
        for c in self.channels:
            if not c.epg_id or not self._allowed(c) or c.epg_id in want:
                continue
            entry = self.epg_cache.get(c.epg_id)
            if entry and now - entry[0] < IDX_TTL:
                continue
            if now - self._idx_failed.get(c.epg_id, 0) < 300:
                continue
            want.append(c.epg_id)
        if not want and not self._idx_running:
            self._idx_total = self._idx_done = 0
            return
        if not self._idx_running and not self._idx_queue:
            self._idx_total, self._idx_done = len(want), 0
        for eid in want:
            if eid not in self._idx_pending:
                self._idx_pending.add(eid)
                self._idx_queue.append(eid)
        self._idx_pump()

    def _idx_pump(self):
        fwd, back = int(self.s["epg_days_forward"]), int(self.s["epg_days_back"])
        api = self.api
        while self._idx_running < IDX_PARALLEL and self._idx_queue:
            eid = self._idx_queue.pop(0)
            self._idx_running += 1

            def done(progs, eid=eid):
                self._idx_running -= 1
                self._idx_pending.discard(eid)
                if api is self.api:
                    self.epg_cache[eid] = (time.time(), progs or [])
                    self._idx_done += 1
                    self._hits_timer.start()
                self._idx_pump()

            def fail(_e, eid=eid):
                self._idx_running -= 1
                self._idx_pending.discard(eid)
                self._idx_failed[eid] = time.time()
                self._idx_done += 1
                self._hits_timer.start()
                self._idx_pump()

            run_async(lambda eid=eid: self.epg_fetch(eid, fwd, back), done, fail)

    def _hit_activated(self, item: QListWidgetItem):
        data = item.data(Qt.UserRole)
        if not data:
            return
        uid, p = data
        ch = self._by_uid.get(uid)
        if ch is None:
            return
        now = time.time()
        if p.start_ts <= now < p.stop_ts:                         # идёт сейчас — прямой эфир
            if not self.current or self.current.uid != ch.uid or self.archive_mode \
                    or self.player.state in ("idle", "error", "ended"):
                self.play_channel(ch)
        elif p.stop_ts <= now:                                    # уже прошла — из архива
            self.play_channel(ch, archive_start=p.start_ts, program=p)
        else:                                                     # впереди — канал и передача в программе
            self._focus_prog = (ch.uid, p)
            if not self.current or self.current.uid != ch.uid or self.archive_mode \
                    or self.player.state in ("idle", "error", "ended"):
                self.play_channel(ch)
            else:
                self._apply_focus_prog()
            self.statusBar().showMessage(tr("«{title}» — {when}", title=p.title, when=self.when_text(p)), 6000)

    def _apply_focus_prog(self):
        fp = getattr(self, "_focus_prog", None)
        if not fp or self.current is None:
            return
        uid, p = fp
        if uid != self.current.uid:
            self._focus_prog = None
            return
        if not self._epg_progs:
            return                                                # программа ещё грузится
        self._focus_prog = None
        self._render_days(local(p.start).date())
        for i in range(self.prog_list.count()):
            it = self.prog_list.item(i)
            q = it.data(Qt.UserRole)
            if isinstance(q, Program) and q.start_ts == p.start_ts:
                self.prog_list.setCurrentItem(it)
                self.prog_list.scrollToItem(it, QAbstractItemView.PositionAtCenter)
                self.show_prog_card(q)
                break
