"""Программа передач справа: дни, список, карточка передачи, запуск из архива."""
from __future__ import annotations

import datetime as dt
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QFrame, QHBoxLayout, QLabel,
                               QListWidgetItem, QPushButton, QVBoxLayout)

from . import APP_NAME, theme as T
from .models import Channel, Program
from .dialogs import esc, message
from .i18n import day_title, tr, weekday_short
from .mainwindow import local
from .panels import ElidedLabel

from .ui_widgets import drop_widget, IconButton


class ProgramPanelMixin:
    """Программа передач справа: дни, список, карточка передачи, запуск из архива. Часть ModernWindow."""

    def _epg_begin(self, ch: Channel):
        self.epg_title.setText(ch.name)
        self.epg_desc.clear()
        self.hide_prog_card()                        # карточка была о передаче другого канала
        self.prog_list.clear()
        self._epg_progs = []
        self._epg_for = None
        self._day = None
        self._clear_days()

    def _programs(self):
        """Программа текущего канала: из кэша, а если кэш уже сброшен (обновление настроек,
        стороннего EPG) — то, что показано в панели «Программа» для этого же канала. Иначе карточка
        «Сейчас» писала «Нет программы», хотя в списке справа текущая передача видна."""
        progs = super()._programs()
        if not progs and self.current is not None and getattr(self, "_epg_for", None) == self.current.uid:
            return list(self._epg_progs)
        return progs

    def _epg_message(self, text: str):
        self.epg_desc.setText(text)

    def _clear_days(self):
        while self.days_l.count():
            it = self.days_l.takeAt(0)
            if it.widget():
                drop_widget(it.widget())

    def _show_epg(self, ch: Channel, progs: list[Program]):
        self._epg_progs = progs
        self._epg_for = ch.uid                       # чья программа сейчас в панели
        self.epg_desc.clear()
        ext = getattr(self, "ext_epg", None)
        external = bool(progs) and ext is not None and ch.epg_id in ext.used
        self.epg_title.setText(ch.name + (" · " + tr("сторонний EPG") if external else ""))
        self.epg_title.setToolTip(tr("Программа из стороннего EPG (в плейлисте на это время её нет)")
                                  if external else "")
        if not progs:
            self.prog_list.clear()
            self._clear_days()
            self.epg_desc.setText(tr("Нет программы"))
            self._update_now()
            return
        if self.archive_mode and self.archive_clock:
            from .timeline import window_for
            if self.archive_program is None:
                _, _, self.archive_program = window_for(self.archive_clock.position(), progs)
            day = local(self.archive_program.start).date() if self.archive_program else None
        else:
            day = None
        self._render_days(day or self._day or dt.date.today())
        self._update_now()
        self._apply_focus_prog()                         # переход из поиска к будущей передаче

    def _render_days(self, day: dt.date):
        days = sorted({local(p.start).date() for p in self._epg_progs})
        if day not in days and days:
            day = min(days, key=lambda d: abs((d - dt.date.today()).days))
        # не больше 7 дней, вокруг выбранного
        if len(days) > 7:
            i = days.index(day)
            lo = max(0, min(i - 3, len(days) - 7))
            days = days[lo:lo + 7]
        self._day = day
        self._clear_days()
        grp = QButtonGroup(self.days_w)
        for d in days:
            b = QPushButton()
            b.setObjectName("day")
            b.setCheckable(True)
            b.setChecked(d == day)
            b.setFixedHeight(48)
            b.setMinimumWidth(26)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            lay = QVBoxLayout(b)
            lay.setContentsMargins(0, 5, 0, 5)
            lay.setSpacing(0)
            on = d == day
            col = T.ON_ACCENT if on else T.MUTED
            col2 = T.ON_ACCENT if on else T.TEXT
            l1 = QLabel(weekday_short(d))
            l1.setFont(T.font(7, QFont.Bold))
            l1.setStyleSheet(f"color:{col}")
            l2 = QLabel(str(d.day))
            l2.setFont(T.font(11.5, QFont.Bold))
            l2.setStyleSheet(f"color:{col2}")
            for lb in (l1, l2):
                lb.setAlignment(Qt.AlignCenter)
                lb.setAttribute(Qt.WA_TransparentForMouseEvents)
                lay.addWidget(lb)
            b.clicked.connect(lambda _=False, dd=d: self._render_days(dd))
            grp.addButton(b)
            self.days_l.addWidget(b, 1)
        self._fill_prog_list()

    def _fill_prog_list(self, scroll_to: Program | None = None):
        self.prog_list.clear()
        target = None
        now = time.time()
        for p in self._epg_progs:
            if local(p.start).date() != self._day:
                continue
            it = QListWidgetItem()
            it.setData(Qt.UserRole, p)
            tip = f"<b>{esc(p.title)}</b><br><small>{local(p.start):%d.%m %H:%M}–{local(p.stop):%H:%M}</small>"
            if p.desc:
                tip += f"<br>{esc(p.desc[:400])}"
            it.setToolTip(f"<qt>{tip}</qt>")
            self.prog_list.addItem(it)
            if scroll_to is not None and p.start_ts == scroll_to.start_ts:
                target = it
            elif scroll_to is None and (self.is_playing_program(p) or (target is None and p.start_ts <= now < p.stop_ts)):
                target = it
        if target is not None:
            self.prog_list.scrollToItem(target, QAbstractItemView.PositionAtCenter)

    def _highlight_epg(self, prog: Program | None):
        if prog is None or not self._epg_progs:
            self.prog_list.viewport().update()
            return
        d = local(prog.start).date()
        if d != self._day:
            self._render_days(d)
        else:
            self.prog_list.viewport().update()
        for i in range(self.prog_list.count()):
            p = self.prog_list.item(i).data(Qt.UserRole)
            if p.start_ts == prog.start_ts:
                self.prog_list.scrollToItem(self.prog_list.item(i), QAbstractItemView.PositionAtCenter)
                break

    def is_playing_program(self, p: Program) -> bool:
        if self.archive_mode:
            ap = self.archive_program
            return ap is not None and ap.start_ts == p.start_ts
        return p.start_ts <= time.time() < p.stop_ts

    def program_fraction(self, p: Program) -> float:
        pos = self.current_position()
        return max(0.0, min(1.0, (pos - p.start_ts) / max(1, p.stop_ts - p.start_ts)))

    def _prog_clicked(self, item: QListWidgetItem):
        """Один щелчок: прошедшая — сразу из архива, идущая — эфир (как раньше); карточка с описанием
        открывается заодно. Будущая — только карточка."""
        p = item.data(Qt.UserRole)
        if isinstance(p, Program):
            now = time.time()
            past = p.stop_ts <= now
            if p.start_ts <= now and (not past or (self.current and self.current.have_archive)):
                self._epg_activated_prog(p)          # без архива — только карточка «Архива нет»
            self.show_prog_card(p)

    def _prog_play(self, item: QListWidgetItem):
        p = item.data(Qt.UserRole)
        if isinstance(p, Program):
            self._epg_activated_prog(p)

    def _prog_card(self) -> QFrame:
        f = QFrame()
        f.setObjectName("progCard")
        v = QVBoxLayout(f)
        v.setContentsMargins(14, 10, 10, 12)
        v.setSpacing(5)
        top = QHBoxLayout()
        top.setSpacing(6)
        self.pc_cap = ElidedLabel()
        self.pc_cap.setFont(T.font(8, QFont.Bold))
        close = IconButton("close", tr("Закрыть"), 14, "MUTED", 24)
        close.clicked.connect(self.hide_prog_card)
        top.addWidget(self.pc_cap, 1)
        top.addWidget(close)
        v.addLayout(top)
        self.pc_title = QLabel()
        self.pc_title.setTextFormat(Qt.PlainText)
        self.pc_title.setWordWrap(True)
        self.pc_title.setFont(T.font(11, QFont.Bold))
        v.addWidget(self.pc_title)
        self.pc_desc = QLabel()
        self.pc_desc.setObjectName("muted")
        self.pc_desc.setTextFormat(Qt.PlainText)
        self.pc_desc.setWordWrap(True)
        self.pc_desc.setFont(T.font(9))
        self.pc_desc.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        v.addWidget(self.pc_desc)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.pc_start = QPushButton(tr("С начала"))      # у идущей сейчас — с начала через архив
        self.pc_start.setObjectName("pcStart")
        self.pc_start.setCursor(Qt.PointingHandCursor)
        self.pc_start.setFocusPolicy(Qt.NoFocus)
        self.pc_start.setFont(T.font(9, QFont.DemiBold))
        self.pc_start.clicked.connect(lambda: self._pc_action(True))
        self.pc_when = QLabel()
        self.pc_when.setObjectName("muted")
        self.pc_when.setFont(T.font(9))
        btns.addWidget(self.pc_start)
        btns.addWidget(self.pc_when, 1)
        v.addLayout(btns)
        self._pc_prog: Program | None = None
        f.hide()
        self.prog_card = f
        return f

    def show_prog_card(self, p: Program):
        self._pc_prog = p
        ch = self.current
        now = time.time()
        live = p.start_ts <= now < p.stop_ts
        past = p.stop_ts <= now
        archive = bool(ch and ch.have_archive)
        mins = max(1, int((p.stop_ts - p.start_ts) // 60))
        d = local(p.start).date()
        delta = (d - dt.date.today()).days
        day = {0: tr("Сегодня"), 1: tr("Завтра"), -1: tr("Вчера")}.get(delta) or day_title(d)
        state = tr("В ЭФИРЕ") if live else (tr("АРХИВ") if past and archive else "")
        cap = f"{day} · {local(p.start):%H:%M}–{local(p.stop):%H:%M} · " + tr("{n} МИН", n=mins)
        self.pc_cap.setText((state + " · " if state else "") + cap.upper())
        self.pc_cap.setStyleSheet(f"color:{T.RED if live else T.MUTED}")
        self.pc_title.setText(p.title)
        desc = (p.desc or "").strip()
        if len(desc) > 420:
            desc = desc[:420].rsplit(" ", 1)[0] + "…"
        self.pc_desc.setText(desc or tr("Описания нет"))
        self.pc_desc.setToolTip(p.desc if p.desc and len(p.desc) > 420 else "")
        self.pc_start.setVisible(live and archive)
        self.pc_when.setText("")
        if past and not archive:
            self.pc_when.setText(tr("Архива нет"))
        elif not past and not live:
            self.pc_when.setText(tr("Начнётся через {time}", time=self._until(p.start_ts - now)))
        # щелчок по самой карточке — смотреть (прошедшую — из архива, идущую — эфир)
        playable = live or (past and archive)
        self.prog_card.setCursor(Qt.PointingHandCursor if playable else Qt.ArrowCursor)
        self.prog_card.setToolTip(tr("Щёлкните, чтобы смотреть") if playable else "")
        self.prog_card.show()

    @staticmethod
    def _until(sec: float) -> str:
        m = max(1, int(sec // 60))
        h, m = divmod(m, 60)
        d, h = divmod(h, 24)
        if d:
            return tr("{d} дн. {h} ч", d=d, h=h)
        return tr("{h} ч {m} мин", h=h, m=m) if h else tr("{m} мин", m=m)

    def hide_prog_card(self):
        self._pc_prog = None
        self.prog_card.hide()
        self.prog_list.clearSelection()

    def _pc_action(self, from_start: bool):
        p = self._pc_prog
        if p is None or self.current is None:
            return
        now = time.time()
        if p.start_ts <= now < p.stop_ts and not from_start:
            if self.archive_mode or self.player.state in ("idle", "error", "ended"):
                self.go_live()
        elif (p.stop_ts <= now or from_start) and self.current.have_archive:
            self.play_channel(self.current, archive_start=p.start_ts, program=p)

    def _epg_activated_prog(self, p: Program):
        if not self.current:
            return
        st = p.state()
        if st == "previous":
            if not self.current.have_archive:
                message(self, APP_NAME, tr("У этого плейлиста нет архива"))
                return
            self.play_channel(self.current, archive_start=p.start_ts, program=p)
        elif st == "current":
            self.go_live()
