"""Отрисовка строк списков: канал (карточка), передача в программе, найденная передача."""
from __future__ import annotations

from typing import TYPE_CHECKING

import time

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import (QColor, QFont, QFontMetrics, QPainter)
from PySide6.QtWidgets import (QStyle, QStyledItemDelegate, QStyleOptionViewItem)

from . import density as D, mica, theme as T
from .models import Program
from .i18n import tr
from .mainwindow import local

from .ui_widgets import draw_marked

if TYPE_CHECKING:
    from .modern import ModernWindow


EXT_TAG_BG, EXT_TAG_FG = "#f5c518", "#3a2c00"     # жёлтая метка «EPG»: передача из стороннего EPG


def ext_tag(p: QPainter, x: float, baseline: float, fm: QFontMetrics) -> float:
    """Нарисовать маленькую жёлтую метку «EPG» на базовой линии строки; вернуть занятую ширину."""
    f = T.font(6.5, QFont.Bold)
    tfm = QFontMetrics(f)
    w = tfm.horizontalAdvance("EPG") + 8
    h = tfm.height() + 1
    r = QRectF(x, baseline - fm.ascent() + (fm.height() - h) / 2, w, h)
    p.save()
    T.rounded_rect_brush(p, r, 3, EXT_TAG_BG)
    p.setFont(f)
    p.setPen(QColor(EXT_TAG_FG))
    p.drawText(r, Qt.AlignCenter, "EPG")
    p.restore()
    return w + 5


class ChannelDelegate(QStyledItemDelegate):
    """Карточка канала: логотип/бейдж, номер, название, текущая передача, прогресс.

    Высота строки — одна настройка «Плотность списка каналов» (density.channel_row); всё
    содержимое центрируется по вертикали, поэтому при любой высоте ничего не налезает."""

    def __init__(self, win: "ModernWindow", compact: bool = False):
        super().__init__(win)
        self.win, self.compact = win, compact

    def tiles(self) -> bool:
        return not self.compact and self.win.s["channel_view"] == "tiles"

    def sizeHint(self, option, index):
        if self.compact:
            return QSize(240, 52)
        if self.tiles():
            return self.win.tile_grid()
        return QSize(200, D.channel_row(self.win.s["channel_spacing"]))

    def helpEvent(self, event, view, option, index):
        """Плитки: подсказка — название канала и что идёт сейчас."""
        if self.tiles() and event.type() == event.Type.ToolTip:
            ch = self.win._by_uid.get(index.data(Qt.UserRole))
            if ch is not None:
                from PySide6.QtWidgets import QToolTip
                import datetime as _dt
                cur, _ = self.win.now_program(ch)
                text = ch.name
                if cur:
                    hm = lambda ts: _dt.datetime.fromtimestamp(ts).strftime("%H:%M")
                    text += f"\n{hm(cur.start_ts)}–{hm(cur.stop_ts)}  {cur.title}"
                QToolTip.showText(event.globalPos(), text, view)
                return True
        return super().helpEvent(event, view, option, index)

    def _picked(self, option) -> bool:
        """Канал выбран для перемещения: в списке можно выбрать несколько (свой порядок) и выбрано
        больше одного — или выбран не тот, что играет (Ctrl + щелчок)."""
        if self.compact or not option.state & QStyle.State_Selected:
            return False
        lst = getattr(self.win, "chan_list", None)
        from PySide6.QtWidgets import QAbstractItemView
        if lst is None or lst.selectionMode() != QAbstractItemView.ExtendedSelection:
            return False
        return len(lst.selectedIndexes()) > 1

    def paint(self, p: QPainter, option: QStyleOptionViewItem, index):
        uid = index.data(Qt.UserRole)
        ch = self.win._by_uid.get(uid)
        if ch is None:
            return
        if self.tiles():
            self._paint_tile(p, option, index, ch, uid)
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect).adjusted(4, 2, -4, -2)
        playing = self.win.current is not None and self.win.current.uid == uid
        hover = bool(option.state & QStyle.State_MouseOver)
        ov = self.compact                                  # лента поверх видео — всегда тёмная
        def bg(c):                                         # лента: прозрачность — из настроек
            if not ov:
                return c
            q = QColor(c)
            q.setAlpha(self.win.ov_strip.alpha)
            return q
        picked = self._picked(option)
        if picked:                                         # выбран для перемещения (Ctrl/Shift + щелчок)
            fill = QColor(T.ACCENT)
            fill.setAlpha(70)
            T.rounded_rect_brush(p, r, 10, fill, T.ACCENT, 2.0)
        elif playing:
            T.rounded_rect_brush(p, r, 10, bg(T.OV_ITEM_PLAYING) if ov else T.PLAYING_BG, T.ACCENT_LINE, 1.2)
        elif hover or option.state & QStyle.State_Selected:
            T.rounded_rect_brush(p, r, 10, bg(T.OV_CARD) if ov else mica.surface("CARD"))
        elif ov:
            T.rounded_rect_brush(p, r, 10, bg(T.OV_ITEM))
        bs = min(36 if self.compact else 40, r.height() - 4)
        badge = QRectF(r.left() + 8, r.center().y() - bs / 2, bs, bs)
        ic = index.data(Qt.DecorationRole)
        if ch.pict and (ic is None or (hasattr(ic, "isNull") and ic.isNull())):
            self.win.request_icon(ch)                     # логотип — только для видимых строк
        self.win.paint_badge(p, badge, ch, ic, overlay=ov)
        if picked:                                         # ✓ на логотипе
            c = QRectF(badge.left() - 4, badge.top() - 4, 17, 17)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(T.ACCENT))
            p.drawEllipse(c)
            from PySide6.QtGui import QPen
            p.setPen(QPen(QColor("#ffffff"), 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPolyline([QPointF(c.left() + 4.5, c.center().y()), QPointF(c.center().x() - 1, c.bottom() - 5),
                            QPointF(c.right() - 4, c.top() + 5)])
            p.setBrush(Qt.NoBrush)
        x = badge.right() + 10
        tw = r.right() - x - 10
        cur, frac = self.win.now_program(ch)
        f_name = T.font(9.5 if self.compact else 10, QFont.DemiBold)
        f_sub = T.font(8.5 if self.compact else 9, QFont.Normal if self.compact else QFont.Medium)
        fm_n, fm_s = QFontMetrics(f_name), QFontMetrics(f_sub)
        bar_h, gap = 2.5, 3
        show_bar = bool(cur) and not self.compact
        block = fm_n.height() + 1 + fm_s.height() + ((gap + bar_h) if show_bar else 0)
        top = r.center().y() - block / 2                   # всё содержимое — по центру строки
        base_n = top + fm_n.ascent()
        base_s = top + fm_n.height() + 1 + fm_s.ascent()
        if self.compact:
            p.setFont(f_name)
            p.setPen(QColor(T.OV_TEXT))
            p.drawText(QPointF(x, base_n), fm_n.elidedText(ch.name, Qt.ElideRight, int(tw)))
            p.setFont(f_sub)
            p.setPen(QColor(T.OV_MUTED))
            sx = x + (ext_tag(p, x, base_s, fm_s) if cur and cur.ext else 0)
            p.drawText(QPointF(sx, base_s), fm_s.elidedText(cur.title if cur else "", Qt.ElideRight, int(tw - sx + x)))
            p.restore()
            return
        num = f"{index.row() + 1:02d}"
        f_num = T.font(8.5, mono=True)
        nw = QFontMetrics(f_num).horizontalAdvance(num) + 6
        p.setFont(f_num)
        p.setPen(QColor(T.DIM))
        p.drawText(QPointF(x, base_n), num)                # номер на одной базовой линии с названием
        mark = ("★ " if uid in self.win.fav_set else "") + ("🔒 " if ch.adult or uid in self.win.priv_set else "")
        q = self.win.search_query()
        p.setFont(f_name)
        p.setPen(QColor(T.TEXT))
        draw_marked(p, QPointF(x + nw, base_n), mark + ch.name, q, fm_n, tw - nw, T.ACCENT_TEXT)
        p.setFont(f_sub)
        p.setPen(QColor(T.MUTED if not playing else T.SUB_PLAYING))
        # программы нет совсем, или загружена, но сейчас ничего (вместо заглушек «EPG not found»)
        sub = cur.title if cur else (tr("Нет программы") if not ch.epg_id
                                     or self.win._progs_for(ch.epg_id) is not None else "")
        tag_w = ext_tag(p, x, base_s, fm_s) if cur and cur.ext else 0    # программа из стороннего EPG
        draw_marked(p, QPointF(x + tag_w, base_s), sub, q if cur else "", fm_s, tw - tag_w, T.ACCENT_TEXT)
        if show_bar:
            bar = QRectF(x, top + fm_n.height() + 1 + fm_s.height() + gap, tw, bar_h)
            T.rounded_rect_brush(p, bar, 1.2, T.TRACK)
            T.rounded_rect_brush(p, QRectF(bar.left(), bar.top(), bar.width() * frac, bar.height()), 1.2,
                                 T.ACCENT if playing else T.TRACK_FILL)
        p.restore()


    def _paint_tile(self, p: QPainter, option, index, ch, uid):
        """Плитка: крупный логотип, название, что идёт (средние и крупные), полоска прогресса."""
        size = TILE_SIZES[self.win.s["tile_size"]]
        logo = size[1]
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect).adjusted(4, 4, -4, -4)
        playing = self.win.current is not None and self.win.current.uid == uid
        hover = bool(option.state & QStyle.State_MouseOver)
        selected = bool(option.state & QStyle.State_Selected)
        if playing:
            T.rounded_rect_brush(p, r, 12, T.PLAYING_BG, T.ACCENT, 1.6)
        else:
            T.rounded_rect_brush(p, r, 12, mica.surface("CARD_HOVER" if hover or selected else "CARD"),
                                 T.ACCENT_LINE if selected else None, 1.2 if selected else 0)
        lr = QRectF(r.center().x() - logo / 2, r.top() + 10, logo, logo)
        ic = index.data(Qt.DecorationRole)
        if ch.pict and (ic is None or (hasattr(ic, "isNull") and ic.isNull())):
            self.win.request_icon(ch)                     # логотип — только для видимых плиток
        self.win.paint_badge(p, lr, ch, ic, font_pt=max(8.0, logo / 6.5))
        x, tw = r.left() + 8, r.width() - 16
        f_name = T.font(9 if logo < 60 else 9.5, QFont.DemiBold)
        fm_n = QFontMetrics(f_name)
        y = lr.bottom() + 8
        mark = ("★ " if uid in self.win.fav_set else "") + ("🔒 " if ch.adult or uid in self.win.priv_set else "")
        p.setFont(f_name)
        p.setPen(QColor(T.ACCENT_TEXT if playing else T.TEXT))
        p.drawText(QRectF(x, y, tw, fm_n.height()), Qt.AlignHCenter | Qt.AlignVCenter,
                   fm_n.elidedText(mark + ch.name, Qt.ElideRight, int(tw)))
        y += fm_n.height()
        cur, frac = self.win.now_program(ch)
        if size[2]:                                       # средние и крупные: что идёт сейчас
            f_sub = T.font(8.5, QFont.Medium)
            fm_s = QFontMetrics(f_sub)
            p.setFont(f_sub)
            p.setPen(QColor(T.SUB_PLAYING if playing else T.MUTED))
            sub = cur.title if cur else ""
            p.drawText(QRectF(x, y + 1, tw, fm_s.height()), Qt.AlignHCenter | Qt.AlignVCenter,
                       fm_s.elidedText(sub, Qt.ElideRight, int(tw)))
        if cur and cur.ext:                               # программа из стороннего EPG — метка в углу
            ext_tag(p, r.right() - 34, r.top() + 6 + fm_n.ascent(), fm_n)
        if cur:
            bar = QRectF(r.left() + 12, r.bottom() - 8, r.width() - 24, 2.5)
            T.rounded_rect_brush(p, bar, 1.2, T.TRACK)
            T.rounded_rect_brush(p, QRectF(bar.left(), bar.top(), bar.width() * frac, bar.height()), 1.2,
                                 T.ACCENT if playing else T.TRACK_FILL)
        p.restore()


# плитки: (ширина, логотип, показывать передачу)
TILE_SIZES = {0: (112, 52, False), 1: (148, 72, True), 2: (188, 100, True)}


def tile_height(size: int) -> int:
    w, logo, sub = TILE_SIZES[size]
    name_h = QFontMetrics(T.font(9 if logo < 60 else 9.5, QFont.DemiBold)).height()
    sub_h = QFontMetrics(T.font(8.5)).height() + 1 if sub else 0
    return int(4 + 10 + logo + 8 + name_h + sub_h + 14 + 4)


class ProgramDelegate(QStyledItemDelegate):
    """Строка телепрограммы: время, название, значок (архив / идёт в эфире), прогресс у текущей.

    Высота строки — только из настройки «Плотность списка программы» (density.epg_row).
    Время и название рисуются на одной базовой линии; блок «текст (+ прогресс)» и значок
    центрируются по вертикали, так что прогресс не налезает ни на текст, ни на соседнюю строку."""

    def __init__(self, win: "ModernWindow"):
        super().__init__(win)
        self.win = win

    def sizeHint(self, option, index):
        return QSize(200, D.epg_row(self.win.s["epg_spacing"]))

    def paint(self, p: QPainter, option, index):
        prog: Program = index.data(Qt.UserRole)
        if not isinstance(prog, Program):
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        # подсветка почти на всю высоту строки (1 px воздуха), строки идут вплотную — без «мёртвых» зон
        r = QRectF(option.rect).adjusted(2, 1, -2, -1)
        st = prog.state()
        ch = self.win.current
        playing = self.win.is_playing_program(prog)
        hover = bool(option.state & QStyle.State_MouseOver)
        radius = min(10.0, r.height() / 2.6)
        if playing:
            T.rounded_rect_brush(p, r, radius, T.PROG_PLAYING_BG)
        elif hover or option.state & QStyle.State_Selected:
            T.rounded_rect_brush(p, r, radius, mica.surface("CARD"))
        f_time = T.font(9, QFont.DemiBold if playing else T.SUB_WEIGHT, mono=True)
        f_title = T.font(9.5, QFont.DemiBold if playing else T.SUB_WEIGHT)
        fm = QFontMetrics(f_title)
        compact = r.height() < 30
        bar_h, gap = (2.0, 2.0) if compact else (3.0, 4.0)
        block = fm.height() + ((gap + bar_h) if playing else 0)
        top = r.center().y() - block / 2
        baseline = top + fm.ascent()                      # общая базовая линия времени и названия
        p.setFont(f_time)
        p.setPen(QColor(T.ACCENT_TEXT if playing else (T.MUTED if st == "previous" else T.TEXT)))
        p.drawText(QPointF(r.left() + 10, baseline), f"{local(prog.start):%H:%M}")
        tx = r.left() + 64
        tw = r.width() - 64 - 36
        tag_w = ext_tag(p, tx, baseline, fm) if prog.ext else 0     # передача из стороннего EPG
        p.setFont(f_title)
        p.setPen(QColor(T.TEXT if st != "previous" or playing else T.PREV_TEXT))
        p.drawText(QPointF(tx + tag_w, baseline), fm.elidedText(prog.title, Qt.ElideRight, int(tw - tag_w)))
        if playing:
            frac = self.win.program_fraction(prog)
            bar = QRectF(tx, top + fm.height() + gap, tw, bar_h)
            T.rounded_rect_brush(p, bar, bar_h / 2, T.TRACK)
            T.rounded_rect_brush(p, QRectF(bar.left(), bar.top(), bar.width() * frac, bar_h), bar_h / 2, T.ACCENT)
        isz = 16 if compact else 18
        ic = QRectF(r.right() - 28, top + fm.height() / 2 - isz / 2, isz, isz)   # по центру строки текста
        if st == "previous" and ch is not None and ch.have_archive and not playing:
            T.paint_icon(p, "replay", ic, T.MUTED)
        elif st == "current" and not playing:
            T.paint_icon(p, "dot", ic, T.RED)       # идёт сейчас в эфире (смотрим архив)
        p.restore()


class HitDelegate(QStyledItemDelegate):
    """Найденная передача: значок канала, название, «канал · когда», метка «В ЭФИРЕ» / «АРХИВ»."""

    ROW = 54

    def __init__(self, win: "ModernWindow"):
        super().__init__(win)
        self.win = win

    def sizeHint(self, option, index):
        return QSize(200, self.ROW)

    def paint(self, p: QPainter, option, index):
        data = index.data(Qt.UserRole)
        if not data:
            return
        uid, prog = data
        ch = self.win._by_uid.get(uid) if getattr(self.win, "_by_uid", None) else None
        if ch is None or not isinstance(prog, Program):
            return
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect).adjusted(2, 2, -6, -2)
        if option.state & (QStyle.State_MouseOver | QStyle.State_Selected):
            T.rounded_rect_brush(p, r, 10, mica.surface("CARD"))
        badge = QRectF(r.left() + 6, r.center().y() - 17, 34, 34)
        ic = self.win.icons.get(ch.pict) if ch.pict else None
        if ch.pict and ic is None:
            self.win._icon(ch)                       # загрузится — перерисуем по таймеру окна
        self.win.paint_badge(p, badge, ch, ic)
        now = time.time()
        live = prog.start_ts <= now < prog.stop_ts
        past = prog.stop_ts <= now
        tag = tr("В ЭФИРЕ") if live else (tr("АРХИВ") if past else "")
        f_tag = T.font(7.5, QFont.Bold)
        tag_w = QFontMetrics(f_tag).horizontalAdvance(tag) + 14 if tag else 0
        tx = badge.right() + 10
        tw = r.right() - tx - (tag_w + 8 if tag else 4)
        f1 = T.font(9.5, QFont.DemiBold)
        f2 = T.font(8.5, T.SUB_WEIGHT)
        fm1, fm2 = QFontMetrics(f1), QFontMetrics(f2)
        top = r.center().y() - (fm1.height() + fm2.height() + 2) / 2
        p.setFont(f1)
        p.setPen(QColor(T.TEXT if not past else T.PREV_TEXT))
        draw_marked(p, QPointF(tx, top + fm1.ascent()), prog.title, self.win.search_query(), fm1, tw, T.ACCENT_TEXT)
        p.setFont(f2)
        p.setPen(QColor(T.MUTED))
        sub = f"{ch.name} · {self.win.when_text(prog)}"
        p.drawText(QPointF(tx, top + fm1.height() + 2 + fm2.ascent()),
                   fm2.elidedText(sub, Qt.ElideRight, int(r.right() - tx - 4)))
        if tag:
            pill = QRectF(r.right() - tag_w - 4, top + 1, tag_w, fm1.height() - 2)
            T.rounded_rect_brush(p, pill, pill.height() / 2, T.RED if live else T.CARD_HOVER)
            p.setFont(f_tag)
            p.setPen(QColor("#ffffff" if live else T.MUTED))
            p.drawText(pill, Qt.AlignCenter, tag)
        p.restore()
