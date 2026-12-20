"""«Современное» оформление (по умолчанию): тёмная тема, свой заголовок окна, карточки каналов,
панель управления поверх видео, программа по дням, полноэкранный режим с лентой каналов.

Вся логика (вход, плейлисты, архив, перемотка, программа…) — в MainWindow; здесь только вид.
"""
from __future__ import annotations

import datetime as dt
import time

from PySide6.QtCore import QEvent, QPoint, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QFont, QIcon, QKeySequence, QPainter, QPixmap)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QComboBox, QFrame,
                               QHBoxLayout, QLabel, QListView, QListWidget, QMenu, QPushButton, QVBoxLayout,
                               QWidget)

from . import APP_NAME, mica, theme as T, winframe
from .models import Channel, Program
from .dialogs import run_async
from .i18n import ntr, tr
from .mainwindow import ALL_GROUP, FAV_GROUP, HISTORY_GROUP, MainWindow, local
from .panels import LEFT, Choice, ElidedLabel, PanelSplitter
from .player import Player
from PySide6.QtWidgets import QMessageBox

# части окна — в модулях ui_*; имена ниже доступны и отсюда (bestiptv.modern.draw_marked и т. п.)
from .ui_widgets import (AccountMenu, FlowLayout, IconButton, MenuRow, StatusLabel, TitleBar,
                         draw_marked, drop_widget, hhmm, rounded_region)
from .ui_delegates import ChannelDelegate, HitDelegate, ProgramDelegate
from .ui_bar import ControlBarMixin
from .ui_program import ProgramPanelMixin
from .ui_search import ProgramSearchMixin
from .ui_fullscreen import FullscreenMixin
from .ui_sorting import SortingMixin

__all__ = ["ModernWindow", "AccountMenu", "FlowLayout", "IconButton", "MenuRow", "StatusLabel", "TitleBar",
           "draw_marked", "drop_widget", "hhmm", "rounded_region", "ChannelDelegate", "HitDelegate",
           "ProgramDelegate", "QMessageBox"]

NOW_TTL = 600            # сек, сколько живёт кэш «что идёт сейчас» для списка каналов
NOW_PARALLEL = 3         # одновременных запросов программы для списка каналов
MAX_CATEGORIES = 8       # категорий (кроме «Все») до 8 — все видны сразу; больше — первые 8, остальные в «Ещё»


# =========================================================================== мелкие виджеты
class MicaPainter:
    """Фон окна при включённом Mica: размытые обои под окном (активное окно); иначе — ничего
    (рисует обычный фон темы)."""

    def __init__(self, win):
        self.win = win
        self._pm = None
        self._key = None
        mica.backdrop().changed.connect(self._dropped)

    def _dropped(self):
        self._key = None
        self.win.update()

    def active(self) -> bool:
        w = self.win
        root = w.centralWidget()
        return (mica.enabled() and mica.backdrop().ready() and w.isActiveWindow()
                and not (root is not None and root.property("fs") in (True, "true")))

    def paint(self, e) -> bool:
        if not self.active():
            return False
        w = self.win
        dpr = w.devicePixelRatioF()
        g = w.mapToGlobal(QPoint(0, 0))
        key = (g.x(), g.y(), w.width(), w.height(), T.IS_DARK, dpr)
        if key != self._key or self._pm is None:
            from PySide6.QtCore import QRect
            self._pm = mica.backdrop().render(QRect(g, w.size()), dpr)
            self._key = key
        if self._pm is None:
            return False
        p = QPainter(w)
        p.setClipRect(e.rect())
        p.drawPixmap(0, 0, self._pm)
        p.end()
        return True




# =========================================================================== делегаты


# =========================================================================== окно
class ModernWindow(ControlBarMixin, ProgramPanelMixin, ProgramSearchMixin,
                   FullscreenMixin, SortingMixin, MainWindow):
    """Главное окно в «современном» оформлении."""

    # ------------------------------------------------------------------ сборка
    def _build_ui(self):
        self._fs = False
        self._pip = False
        self._normal_geom = None
        self._by_uid: dict[str, Channel] = {}
        self.fav_set: set[str] = set()
        self.priv_set: set[str] = set()
        self._now_cache: dict[int, tuple[float, list[Program]]] = {}
        self._now_pending: set[int] = set()
        self._now_queue: list[int] = []
        self._now_running = 0
        self._now_repaint = QTimer(self)                 # ответы «что идёт» — одна перерисовка на пачку
        self._now_repaint.setSingleShot(True)
        self._now_repaint.setInterval(80)
        self._now_repaint.timeout.connect(self._repaint_lists)
        self._list_key = None                            # (категория, есть ли поиск) показанного списка
        self._epg_progs: list[Program] = []
        self._day: dt.date | None = None
        self._resize_edge = None
        self._last_mouse = QPoint()
        self._idle = 0.0
        self._ov_hidden = False                          # панель и значки над видео спрятаны (автоскрытие)
        self._away_since: float | None = None            # окно: когда курсор ушёл с видео
        self._poked = 0.0                                # клавиша управления плеером — показать панель на время

        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setMinimumSize(900, 580)
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        self._mica = MicaPainter(self)
        mica.backdrop().text_bg_changed.connect(self._text_bg_changed)
        rv = QVBoxLayout(root)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)
        self.titlebar = TitleBar(self)
        self.search = self.titlebar.search
        self.search.textChanged.connect(self._fill_channels)
        self.search.textChanged.connect(self._search_changed)
        self._hits_timer = QTimer(self)                  # поиск по передачам — после паузы в наборе
        self._hits_timer.setSingleShot(True)
        self._hits_timer.setInterval(250)
        self._hits_timer.timeout.connect(self._search_programs)
        self._idx_queue: list[int] = []
        self._idx_pending: set[int] = set()
        self._idx_failed: dict[int, float] = {}
        self._idx_running = self._idx_total = self._idx_done = 0
        self._focus_prog = None
        rv.addWidget(self.titlebar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        rv.addLayout(body, 1)
        self._body = body

        # --- рейка слева
        self.rail = QFrame()
        self.rail.setObjectName("rail")
        self.rail.setFixedWidth(64)
        rl = QVBoxLayout(self.rail)
        rl.setContentsMargins(10, 12, 10, 12)
        rl.setSpacing(8)
        self.rail_group = QButtonGroup(self)
        self.rail_btns = {}
        for key, ic, tip in ((ALL_GROUP, "tv", tr("Каналы")), (FAV_GROUP, "star", tr("Избранное")),
                             (HISTORY_GROUP, "history", tr("Недавние"))):
            b = IconButton(ic, tip, 20, "MUTED", 44, active="ACCENT")
            b.setObjectName("railBtn")
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, k=key: self._rail_clicked(k))
            self.rail_group.addButton(b)
            self.rail_btns[key] = b
            rl.addWidget(b)
        rl.addStretch(1)
        body.addWidget(self.rail)

        # --- каналы
        left = QFrame()
        left.setObjectName("channelPanel")
        lv = QVBoxLayout(left)
        lv.setContentsMargins(12, 14, 8, 8)
        lv.setSpacing(10)
        head = QHBoxLayout()
        self.playlist_box = QComboBox()
        self.playlist_box.setObjectName("plBox")
        self.playlist_box.setFont(T.font(12.5, QFont.Bold))
        self.playlist_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.playlist_box.setMaximumWidth(200)
        self.playlist_box.currentIndexChanged.connect(self._playlist_changed)
        self.count_label = QLabel("")
        self.count_label.setObjectName("muted")
        self.count_label.setFont(T.font(8.5))
        head.addWidget(self.playlist_box)
        head.addStretch(1)
        head.addWidget(self.count_label)
        self.view_btn = IconButton("grid", "", 16, "MUTED", 26)   # «Список» ⇄ «Плитки»
        self.view_btn.clicked.connect(self.toggle_channel_view)
        head.addWidget(self.view_btn)
        lv.addLayout(head)
        self.group_box = Choice(self)            # категории (показываются чипами)
        self.group_box.currentIndexChanged.connect(self._fill_channels)
        self.group_box.currentIndexChanged.connect(self._sync_chips)
        self.chips_w = QWidget()
        self.chips = FlowLayout(self.chips_w, 6)
        lv.addWidget(self.chips_w)
        self.chan_list = QListWidget()
        self.chan_list.setItemDelegate(ChannelDelegate(self))
        self.chan_list.setMouseTracking(True)
        self.chan_list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.chan_list.setUniformItemSizes(True)
        self.chan_list.setSpacing(0)
        self.chan_list.itemActivated.connect(self._channel_activated)
        self.chan_list.itemClicked.connect(self._channel_activated)
        self.chan_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.chan_list.customContextMenuRequested.connect(self._channel_menu)
        self.chan_list.viewport().installEventFilter(self)  # ширина → число колонок плиток
        lv.addWidget(self.chan_list, 1)
        self._left_lv = lv
        self._init_sorting(head, self.view_btn)          # кнопка «Порядок», перемещение каналов
        self._tile_w = 0
        self.apply_channel_view()
        # найденные передачи (поиск от 3 букв): «Где сегодня футбол?»
        self.hits_head = QLabel()
        self.hits_head.setObjectName("hitsHead")
        self.hits_head.setFont(T.font(8.5, QFont.Bold))
        self.hits_head.hide()
        self.hits = QListWidget()
        self.hits.setObjectName("hits")
        self.hits.setItemDelegate(HitDelegate(self))
        self.hits.setMouseTracking(True)
        self.hits.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.hits.setUniformItemSizes(True)
        self.hits.itemClicked.connect(self._hit_activated)
        self.hits.itemActivated.connect(self._hit_activated)
        self.hits.hide()
        lv.addWidget(self.hits_head)
        lv.addWidget(self.hits, 2)
        self.left_status = StatusLabel()           # загрузка, ошибки, проверка каналов; пусто — скрыта
        self.left_status.setTextFormat(Qt.RichText)
        self.left_status.setWordWrap(True)
        self.left_status.setObjectName("muted")
        self.left_status.setFont(T.font(8.5))
        self.no_pl_box = QWidget()
        nb = QVBoxLayout(self.no_pl_box)
        nb.setContentsMargins(0, 0, 0, 0)
        for text, slot in ((tr("Сменить источник…"), self.change_source),
                           (tr("Обновить (F5)"), self.reload)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            nb.addWidget(b)
        self.no_pl_box.hide()
        lv.addWidget(self.left_status)
        lv.addWidget(self.no_pl_box)
        self.left_panel = left

        # --- центр: видео + карточки «сейчас/далее»
        center = QWidget()
        cv = QVBoxLayout(center)
        cv.setContentsMargins(20, 16, 20, 16)
        cv.setSpacing(16)
        self._center_layout = cv
        self.player = Player(center)
        self.player.doubleClicked.connect(self.toggle_fullscreen)
        self.player.dragged.connect(self._video_dragged)
        self.player.stateChanged.connect(self._player_state)
        self.player.error.connect(lambda m: self.statusBar().showMessage(m, 8000))
        self.video = self.player.container
        self.video.setObjectName("video")
        self.video.setMinimumHeight(260)
        self.video.installEventFilter(self)
        self.player.placeholder.setStyleSheet(f"background:{T.VIDEO_BG};color:{T.OV_DIM};font-size:26px;")
        self.player.placeholder.setFont(T.font(20, QFont.DemiBold))
        cv.addWidget(self.video, 1)
        self._build_overlays()
        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.card_now = self._info_card()
        self.card_next = self._info_card()
        cards.addWidget(self.card_now, 1)
        cards.addWidget(self.card_next, 1)
        self.cards_w = QWidget()
        self.cards_w.setLayout(cards)
        cv.addWidget(self.cards_w)
        self.center_w = center
        center.setObjectName("center")
        self.now_label = QLabel()          # совместимость с общей логикой (не показывается)
        self.now_label.hide()

        # --- программа
        right = QFrame()
        right.setObjectName("progPanel")
        pv = QVBoxLayout(right)
        pv.setContentsMargins(16, 14, 12, 10)
        pv.setSpacing(12)
        ph = QHBoxLayout()
        t = QLabel(tr("Программа"))
        t.setFont(T.font(12.5, QFont.Bold))
        self.epg_title = ElidedLabel("")
        self.epg_title.setObjectName("muted")
        self.epg_title.setFont(T.font(8.5))
        self.epg_title.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        ph.addWidget(t)
        ph.addWidget(self.epg_title, 1)
        pv.addLayout(ph)
        self.days_w = QWidget()
        self.days_l = QHBoxLayout(self.days_w)
        self.days_l.setContentsMargins(0, 0, 0, 0)
        self.days_l.setSpacing(6)
        pv.addWidget(self.days_w)
        self.prog_list = QListWidget()
        self.prog_list.setItemDelegate(ProgramDelegate(self))
        self.prog_list.setMouseTracking(True)
        self.prog_list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.prog_list.itemClicked.connect(self._prog_clicked)              # щелчок — смотреть + карточка
        self.prog_list.itemActivated.connect(self._prog_play)               # Enter — смотреть
        pv.addWidget(self.prog_list, 1)
        pv.addWidget(self._prog_card())
        self.epg_desc = QLabel("")
        self.epg_desc.setTextFormat(Qt.PlainText)
        self.epg_desc.setObjectName("muted")
        self.epg_desc.setWordWrap(True)
        self.epg_desc.setFont(T.font(8.5))
        pv.addWidget(self.epg_desc)
        self.right_panel = right

        # каналы | плеер | программа — ширины меняются мышью; рейка слева — вне сплиттера
        self.split = PanelSplitter(left, center, right, themed=True, line=T.BORDER, accent=T.ACCENT)
        body.addWidget(self.split, 1)

        self._install_seek_keys(center)
        self.statusBar().setSizeGripEnabled(False)
        self.statusBar().setFixedHeight(22)
        self._apply_local_styles()

        self._mouse_timer = QTimer(self)        # автоскрытие панелей в полноэкранном режиме
        self._mouse_timer.setInterval(100)            # точность автоскрытия ±0,1 с
        self._mouse_timer.timeout.connect(self._mouse_poll)
        self._mouse_timer.start()
        QApplication.instance().installEventFilter(self)

    def _apply_local_styles(self):
        mica.backdrop().set_enabled(bool(self.s["mica"]), self.s["mica_level"])
        m = mica.enabled()
        BG_ = "transparent" if m else T.BG
        PANEL, CARD, CARD_HOVER = mica.surface("PANEL"), mica.surface("CARD"), mica.surface("CARD_HOVER")
        RAIL = mica.surface("RAIL") if m else T.RAIL
        self.setStyleSheet(f"""
QWidget#root {{ background: {BG_}; }}
QStatusBar {{ background: {BG_}; }}
#titleBar {{ background: {BG_}; border-bottom: 1px solid {T.BORDER}; }}
#search {{ background: {CARD}; border: 1px solid {T.BORDER}; border-radius: 9px; padding: 6px 70px 6px 6px; }}
#kbd {{ color: {T.MUTED}; background: {BG_}; border: 1px solid {T.BORDER}; border-radius: 5px; padding: 1px 6px; }}
#avatar {{ background: transparent; border-radius: 15px; border: none; padding: 0; }}
#avatar:hover {{ background: transparent; border: 2px solid {T.ACCENT_LINE}; }}
#hitsHead {{ color: {T.MUTED}; padding: 4px 2px 0 2px; }}
QWidget#root[fs="true"], #center[fs="true"] {{ background: #000000; }}
QToolButton {{ border: none; border-radius: 8px; background: transparent; }}
QToolButton:hover {{ background: {CARD}; }}
#winClose:hover {{ background: #c42b1c; }}
#rail {{ background: {RAIL}; border-right: 1px solid {T.BORDER}; }}
#railBtn {{ border-radius: 12px; }}
#railBtn:checked {{ background: {T.ACCENT_DARK}; }}
#channelPanel {{ background: {PANEL}; }}
#progPanel {{ background: {PANEL}; }}
QSplitter {{ background: {PANEL}; }}
#plBox {{ background: transparent; border: none; padding: 2px 4px; }}
#plBox:hover {{ background: {CARD}; }}
#plBox::drop-down {{ border: none; width: 20px; }}
#plBox::down-arrow {{ image: url("{T.icon_file('chevron', T.MUTED, 16)}"); width: 14px; height: 14px; }}
#chip {{ background: transparent; border: 1px solid {T.BORDER}; border-radius: 11px; padding: 3px 12px;
         min-height: 16px; }}
#chip:hover {{ background: {CARD}; }}
#chip:checked {{ background: {T.ACCENT_DARK}; border-color: {T.ACCENT_LINE}; color: {T.ACCENT_TEXT}; }}
#infoCard {{ background: {PANEL}; border: 1px solid {T.BORDER}; border-radius: 12px; }}
#progCard {{ background: {CARD}; border: 1px solid {T.BORDER}; border-radius: 12px; }}
#pcStart {{ background: transparent; color: {T.TEXT}; border: 1px solid {T.BORDER}; border-radius: 9px;
    padding: 5px 12px; }}
#pcStart:hover {{ background: {CARD_HOVER}; }}
#day {{ background: {CARD}; border: none; border-radius: 10px; padding: 0; }}
#day:hover {{ background: {CARD_HOVER}; }}
#day:checked {{ background: {T.ACCENT}; }}

/* over video: always dark */
#bar {{ background: transparent; }}
#bar QLabel, #fsInfo QLabel, #fsStrip QLabel {{ color: {T.OV_TEXT}; }}
#bar QLabel#muted, #fsInfo QLabel#muted, #fsStrip QLabel#muted {{ color: {T.OV_MUTED}; }}
#bar QToolButton:hover, #fsBack:hover {{ background: {T.OV_HOVER}; }}
#volSlider::groove:horizontal {{ height: 4px; background: #2c3330; border-radius: 2px; }}
#volSlider::sub-page:horizontal {{ background: {T.ACCENT}; border-radius: 2px; }}
#volSlider::handle:horizontal {{ width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; background: #fff; }}
#seekSlider::groove:horizontal {{ height: 4px; background: #2c3330; border-radius: 2px; }}
#seekSlider::sub-page:horizontal {{ background: {T.ACCENT}; border-radius: 2px; }}
#seekSlider::handle:horizontal {{ width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;
    background: #fff; border: 3px solid {T.ACCENT}; }}
#seekSlider::groove:horizontal:disabled {{ background: #222826; }}
#seekSlider::sub-page:horizontal:disabled {{ background: #3a423e; }}
#seekBtn {{ background: transparent; border: none; color: {T.OV_TEXT}; padding: 4px 6px; border-radius: 8px; }}
#seekBtn:hover {{ background: {T.OV_HOVER}; }}
#seekBtn:disabled {{ color: {T.OV_DIM}; }}
#chanStepBtn {{ background: transparent; border: none; border-radius: 18px; }}
#chanStepBtn:hover {{ background: {T.OV_HOVER}; }}
#playBtn {{ background: #ffffff; border-radius: 22px; border: none; }}
#bar #playBtn:hover {{ background: #e3e6e4; }}
#livePill {{ background: transparent; border: 1px solid {T.RED}; color: {T.RED}; border-radius: 12px;
            padding: 4px 12px; font-weight: 700; }}
#livePill[archive="true"] {{ border-color: #3a3f3d; color: {T.OV_TEXT}; }}
#livePill[archive="true"]:hover {{ border-color: {T.RED}; color: {T.RED}; }}
#startPill {{ background: transparent; border: 1px solid #3a3f3d; color: {T.OV_TEXT}; border-radius: 12px;
             padding: 4px 12px; font-weight: 700; }}
#startPill:hover {{ border-color: {T.ACCENT}; color: {T.ACCENT}; }}
#ratioBtn, #audioBtn, #subBtn, #qualityBtn, #speedBtn {{ background: #1b2120; border: none; border-radius: 7px;
    padding: 3px 9px; color: {T.OV_TEXT}; }}
#bar #ratioBtn:hover, #bar #audioBtn:hover, #bar #subBtn:hover, #bar #qualityBtn:hover, #bar #speedBtn:hover {{ background: #252c2a; }}
#audioBtn:disabled {{ color: {T.OV_DIM}; background: transparent; }}
#subBtn {{ color: {T.OV_DIM}; }}
#subBtn[on="true"] {{ color: #06110b; background: {T.ACCENT}; }}
#bar #subBtn[on="true"]:hover {{ background: {T.ACCENT}; }}
#audioBtn::menu-indicator, #subBtn::menu-indicator, #qualityBtn::menu-indicator, #speedBtn::menu-indicator {{ image: none; width: 0; }}
#liveBadge {{ background: {T.RED}; color: white; border-radius: 6px; padding: 3px 9px; font-weight: 700; }}
#liveBadge[archive="true"] {{ background: #2a302e; color: {T.OV_TEXT}; }}
#qualityBadge {{ color: white; border-radius: 6px; padding: 3px 8px; font-weight: 700;
                 background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.45); }}
#qualityBadge[q="hd"] {{ background: rgba(47,125,246,0.40); border: 1px solid #2F7DF6; }}
#qualityBadge[q="fhd"] {{ background: #2F7DF6; border: 1px solid #2F7DF6; }}
#qualityBadge[q="4k"] {{ background: #E8A93C; border: 1px solid #F5C451; color: #1a1205; }}
#nameBadge {{ background: {T.OV_BADGE}; color: {T.OV_TEXT}; border-radius: 6px; padding: 3px 9px; font-weight: 600; }}
#slowBadge {{ background: {T.OV_BADGE}; color: {T.OV_TEXT}; border-radius: 12px; padding: 12px 20px; }}
#fsBack {{ background: {T.OV_BADGE}; border-radius: 22px; }}
#fsInfo {{ background: {T.OV_BG}; border-radius: 12px; }}
#fsStrip {{ background: transparent; }}
#fsStrip QListWidget, #fsStrip QListWidget > QWidget {{ background: transparent; border: none; }}
#prgBtn {{ background: transparent; border: 1px solid #3a413e; border-radius: 16px; padding: 5px 14px;
          font-weight: 600; color: {T.OV_TEXT}; }}
#prgBtn:hover {{ background: {T.OV_HOVER}; }}
""")

    def _info_card(self) -> QFrame:
        f = QFrame()
        f.setObjectName("infoCard")
        f.setMinimumHeight(96)
        v = QVBoxLayout(f)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(6)
        f.cap = ElidedLabel()
        f.cap.setFont(T.font(8, QFont.Bold))
        f.title = ElidedLabel()
        f.title.setFont(T.font(12.5, QFont.Bold))
        f.sub = ElidedLabel()
        f.sub.setObjectName("muted")
        f.sub.setFont(T.font(9))
        # жёлтая метка «EPG»: передача из стороннего EPG
        f.tag = QLabel("EPG")
        f.tag.setObjectName("extTag")
        f.tag.setFont(T.font(6.5, QFont.Bold))
        f.tag.setStyleSheet("QLabel#extTag { background:#f5c518; color:#3a2c00; border-radius:3px; "
                            "padding:0px 4px; }")
        f.tag.setToolTip(tr("Программа из стороннего EPG (в плейлисте на это время её нет)"))
        f.tag.hide()
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(f.cap, 1)
        row.addWidget(f.tag, 0, Qt.AlignVCenter)
        v.addLayout(row)
        v.addWidget(f.title)
        v.addWidget(f.sub)
        v.addStretch(1)
        return f

    # ------------------------------------------------------------------ события (клавиши, рамка окна)
    # панель поверх видео — ui_bar.py, программа — ui_program.py, поиск — ui_search.py,
    # проверка каналов — ui_check.py, полный экран и клавиши плеера — ui_fullscreen.py
    def eventFilter(self, obj, e):
        et = e.type()
        if hasattr(self, "chan_list") and obj is self.chan_list.viewport():
            if et == QEvent.Resize and self.s["channel_view"] == "tiles" and obj.width() != self._tile_w:
                self._tile_w = obj.width()               # шире/уже — другое число колонок
                g = self.tile_grid()
                if g != self.chan_list.gridSize():
                    self.chan_list.setGridSize(g)
                    QTimer.singleShot(0, self.chan_list.doItemsLayout)
            return False
        if et == QEvent.KeyPress and (self._player_space(obj, e) or self._player_arrow(obj, e)
                                      or self._player_backspace(obj, e)):
            return True
        if et == QEvent.KeyPress and obj in (self.search, self.chan_list, self.hits) and self._search_key(obj, e):
            return True
        if et == QEvent.MouseButtonPress and obj is getattr(self, "prog_card", None) \
                and e.button() == Qt.LeftButton:
            self._pc_action(False)                       # щелчок по карточке передачи — смотреть
            return True
        if obj is self.video and et in (QEvent.Resize, QEvent.Show):
            QTimer.singleShot(0, self._layout_overlays)
        elif et == QEvent.MouseMove and not self._fs and not self.isMaximized() and \
                isinstance(obj, QWidget) and obj.window() is self and not e.buttons():
            self._update_resize_cursor(e.globalPosition().toPoint())
        elif et == QEvent.MouseButtonPress and self._resize_edge is not None and \
                isinstance(obj, QWidget) and obj.window() is self and e.button() == Qt.LeftButton:
            if self.windowHandle():
                self.windowHandle().startSystemResize(self._resize_edge)
                return True
        elif et == QEvent.Leave and obj is self:
            self._set_resize_edge(None)
        return super().eventFilter(obj, e)

    # ------------------------------------------------------------------ рамка окна
    def _update_resize_cursor(self, gpos: QPoint):
        pos = self.mapFromGlobal(gpos)
        b = 6
        edges = Qt.Edges()
        if pos.x() <= b:
            edges |= Qt.LeftEdge
        elif pos.x() >= self.width() - b:
            edges |= Qt.RightEdge
        if pos.y() <= b:
            edges |= Qt.TopEdge
        elif pos.y() >= self.height() - b:
            edges |= Qt.BottomEdge
        self._set_resize_edge(edges if edges else None)

    def _set_resize_edge(self, edges):
        if edges == self._resize_edge:
            return
        if self._resize_edge is not None:
            QApplication.restoreOverrideCursor()
        self._resize_edge = edges
        if edges is not None:
            if edges in (Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge):
                c = Qt.SizeFDiagCursor
            elif edges in (Qt.RightEdge | Qt.TopEdge, Qt.LeftEdge | Qt.BottomEdge):
                c = Qt.SizeBDiagCursor
            elif edges in (Qt.LeftEdge, Qt.RightEdge):
                c = Qt.SizeHorCursor
            else:
                c = Qt.SizeVerCursor
            QApplication.setOverrideCursor(c)

    def toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, e):
        if e.type() == QEvent.WindowStateChange and hasattr(self, "titlebar"):
            self.titlebar.btn_max.set_icon_name("restore" if self.isMaximized() else "max")
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange:
            QTimer.singleShot(0, self._sync_floats)
        if e.type() == QEvent.ActivationChange and self.isActiveWindow() and self.s["accent"] == "windows":
            if T.set_accent("windows"):                  # цвет акцента в Windows сменили
                from .dialogs import apply_theme_now
                apply_theme_now(self.s, self)
        if e.type() == QEvent.ActivationChange and mica.enabled() and hasattr(self, "_mica"):
            if self.isActiveWindow():
                mica.backdrop().refresh()                # обои могли смениться
            self.update()

    def _text_bg_changed(self):
        """Обои (или прозрачность Mica) сменились — серый текст подстроен, перерисовать стили."""
        if getattr(self, "_restyling", False):
            return
        self._restyling = True
        try:
            from .dialogs import apply_theme_now
            apply_theme_now(self.s, self)
        finally:
            self._restyling = False

    def paintEvent(self, e):
        if not (hasattr(self, "_mica") and self._mica.paint(e)):
            super().paintEvent(e)

    def moveEvent(self, e):
        super().moveEvent(e)
        self._sync_floats()
        if mica.enabled():
            self.update()                     # фон Mica «стоит на месте» под окном

    def hideEvent(self, e):
        super().hideEvent(e)
        self._sync_floats()

    # ------------------------------------------------------------------ меню аккаунта
    def _build_menu(self):
        m = self.account_menu = AccountMenu(self)
        self.acc_label = QAction("", self)               # текст аккаунта (для совместимости; в меню — шапка)
        self.acc_label.setEnabled(False)

        def act(text, slot):
            a = QAction(text, self)
            a.triggered.connect(slot)
            return a

        m.add(act(tr("Обновить плейлист") + "\tF5", self.refresh_playlist), "refresh", ("F5",))
        m.add(act(tr("Сменить источник…"), self.change_source), "database")
        m.add(act(tr("Следующий плейлист") + "\tCtrl+P", self._next_playlist), "skip", ("Ctrl", "P"))
        m.separator()
        self.act_left = m.add(act(tr("Скрыть каналы") + "\tCtrl+[", self.toggle_left_panel), "panel_left",
                              ("Ctrl", "["))
        self.act_right = m.add(act(tr("Скрыть программу") + "\tCtrl+]", self.toggle_right_panel), "panel_right",
                               ("Ctrl", "]"))
        m.add(act(tr("Сбросить расположение панелей"), self.reset_panels), "grid")
        m.separator()
        m.add(act(tr("Настройки…") + "\tCtrl+,", self.open_settings), "gear", ("Ctrl", ","))
        m.add(act(tr("О программе"), self.about), "info")
        m.separator()
        m.add(act(tr("Закрыть") + "\tCtrl+Q", self.close), "power", ("Ctrl", "Q"))
        self.titlebar.avatar.clicked.connect(lambda: m.popup_under(self.titlebar.avatar))
        self._update_account_label()
        self._register_shortcuts()
        for seq, fn in (("F5", self.refresh_playlist), ("Ctrl+P", self._next_playlist), ("Ctrl+,", self.open_settings),
                        ("Ctrl+Q", self.close), ("F11", self.toggle_fullscreen),
                        ("Ctrl+K", lambda: (self.search.setFocus(), self.search.selectAll())),
                        ):
            a = QAction(self)
            a.setShortcut(QKeySequence(seq))
            a.setShortcutContext(Qt.WindowShortcut)
            a.triggered.connect(fn)
            self.addAction(a)

    def _next_playlist(self):
        n = self.playlist_box.count()
        if n:
            self.playlist_box.setCurrentIndex((self.playlist_box.currentIndex() + 1) % n)

    def _update_account_label(self):
        super()._update_account_label()
        name = self.api.title() or "?"
        self.titlebar.avatar.setIcon(T.initials_avatar(name if name != "?" else "", 30))  # буква источника (плейлиста)
        self.titlebar.avatar.setToolTip(name)

    def _set_provider(self, provider):
        self._idx_queue.clear()
        self._idx_pending.clear()
        self._idx_failed.clear()
        self._now_cache.clear()
        self._now_pending.clear()
        self._now_queue.clear()
        super()._set_provider(provider)
        self.chips.clear()
        self._chip_btns = {}
        self.count_label.setText("")

    def _epg_begin_empty(self):
        self.epg_title.setText("")
        self.epg_desc.clear()
        self.prog_list.clear()
        self._epg_progs = []
        self._day = None
        self._clear_days()

    # ------------------------------------------------------------------ каналы
    def _rail_clicked(self, key: str):
        if self.split.is_collapsed(LEFT) and not self._panels_frozen():
            self.split.set_collapsed(LEFT, False)      # «Показать каналы» кнопкой на рейке
        i = self.group_box.findData(key if key != ALL_GROUP else ALL_GROUP)
        if key == ALL_GROUP:
            cur = self.group_box.currentData()
            if cur not in (FAV_GROUP, HISTORY_GROUP):
                i = self.group_box.currentIndex()
        if i >= 0:
            self.group_box.setCurrentIndex(i)
        self._sync_chips()

    def _fill_groups(self):
        super()._fill_groups()
        n = sum(1 for c in self.channels if self._allowed(c))
        self.count_label.setText(ntr(n, "channel"))
        self._rebuild_chips()

    def _rebuild_chips(self):
        self.chips.clear()
        hidden = self.hidden_groups()
        groups = [(self.group_box.itemText(i), self.group_box.itemData(i)) for i in range(self.group_box.count())
                  if self.group_box.itemData(i) != HISTORY_GROUP and self.group_box.itemData(i) not in hidden]
        cur = self.group_box.currentData()
        limit = 1 + MAX_CATEGORIES                       # «Все» + категории
        shown, rest = (groups, []) if len(groups) <= limit else (groups[:limit], groups[limit:])
        if cur in [g for _, g in rest]:
            shown = shown[:-1] + [next(x for x in rest if x[1] == cur)]
            rest = [x for x in groups if x not in shown]
        self._chip_btns = {}
        for text, gid in shown:
            b = QPushButton(tr("Все") if gid == ALL_GROUP else text)
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setFont(T.font(9, QFont.Medium))
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _=False, g=gid: self.group_box.setCurrentIndex(self.group_box.findData(g)))
            self.chips.addWidget(b)
            self._chip_btns[gid] = b
        if rest:
            more = QPushButton(tr("Ещё"))
            more.setObjectName("chip")
            more.setFont(T.font(9, QFont.Medium))
            more.setCursor(Qt.PointingHandCursor)
            more.setFocusPolicy(Qt.NoFocus)
            menu = QMenu(more)
            for text, gid in rest:
                menu.addAction(text, lambda g=gid: (self.group_box.setCurrentIndex(self.group_box.findData(g)),
                                                    self._rebuild_chips()))
            more.setMenu(menu)
            self.chips.addWidget(more)
        self._sync_chips()

    def _sync_chips(self, *_):
        cur = self.group_box.currentData()
        for gid, b in getattr(self, "_chip_btns", {}).items():
            b.setChecked(gid == cur)
        key = cur if cur in (FAV_GROUP, HISTORY_GROUP) else ALL_GROUP
        if key in self.rail_btns:
            self.rail_btns[key].setChecked(True)
        if cur not in (FAV_GROUP, HISTORY_GROUP) and cur not in getattr(self, "_chip_btns", {}) and \
                self.group_box.count():
            QTimer.singleShot(0, self._rebuild_chips)

    def _fill_channels(self, *_):
        self._by_uid = {c.uid: c for c in self.channels}
        self.fav_set = set(self.s["favorites"])
        self.priv_set = set(self.s["private"])
        key = (self.group_box.currentData(), bool(self.search.text().strip()))
        if key != self._list_key:
            # другая категория: «что идёт» для прежней больше не нужно — сначала видимые каналы новой
            self._now_pending.difference_update(self._now_queue)
            self._now_queue.clear()
        super()._fill_channels()
        if key != self._list_key:
            self._list_key = key
            self.chan_list.scrollToTop()                 # новая категория — с первого канала
        # свой порядок (и «Избранное»): каналы переставляются мышью, можно выбрать несколько
        self._apply_list_modes()
        if self._fs:
            self._fill_strip()
        if hasattr(self, "_hits_timer") and len(self.search.text().strip()) >= 3:
            self._hits_timer.start()                     # плейлист обновился — пересчитать передачи

    def _channel_activated(self, item):
        if self.channel_click_is_selection():
            return                                       # Ctrl/Shift — выбор нескольких каналов
        super()._channel_activated(item)

    def _matches(self, c: Channel, q: str) -> bool:
        if q in c.name.lower():
            return True
        cur, _ = self.now_program(c, fetch=False)
        return bool(cur and q in cur.title.lower())

    def paint_badge(self, p: QPainter, rect: QRectF, ch: Channel, ic, overlay: bool = False,
                    font_pt: float | None = None):
        if isinstance(ic, QIcon) and not ic.isNull():
            T.rounded_rect_brush(p, rect, 10, "#1f2523" if overlay else T.LOGO_BG)
            pm = ic.pixmap(QSize(int(rect.width() - 6), int(rect.height() - 6)))
            if not pm.isNull():
                pr = QRectF(0, 0, pm.width() / pm.devicePixelRatio(), pm.height() / pm.devicePixelRatio())
                pr.moveCenter(rect.center())
                p.drawPixmap(pr.toRect(), pm)
                return
        T.rounded_rect_brush(p, rect, 10, T.badge_color(ch.name))
        p.save()
        p.setPen(QColor("#ffffff"))
        p.setFont(T.font(font_pt or (7.5 if rect.width() < 40 else 8), QFont.Bold))
        p.drawText(rect, Qt.AlignCenter, T.abbrev(ch.name))
        p.restore()

    # --- что идёт сейчас (для списка каналов) ---
    def _progs_for(self, epg_id: int) -> list[Program] | None:
        full = self.epg_cache.get(epg_id)
        if full and time.time() - full[0] < NOW_TTL:
            return full[1]
        light = self._now_cache.get(epg_id)
        if light and time.time() - light[0] < NOW_TTL:
            return light[1]
        return None

    def now_program(self, ch: Channel, fetch: bool = True):
        if not ch.epg_id:
            return None, 0.0
        progs = self._progs_for(ch.epg_id)
        if progs is None:
            if fetch:
                self._queue_now(ch.epg_id)
            return None, 0.0
        now = time.time()
        cur = next((p for p in progs if p.start_ts <= now < p.stop_ts), None)
        if not cur:
            return None, 0.0
        return cur, (now - cur.start_ts) / max(1, cur.stop_ts - cur.start_ts)

    def _repaint_lists(self):
        self.chan_list.viewport().update()
        self.strip_list.viewport().update()

    def _icons_arrived(self, uids: list, icon):
        """Логотип загружен: и в ленте каналов полноэкранного режима, и в значке канала."""
        want = set(uids)
        for i in range(self.strip_list.count()):
            it = self.strip_list.item(i)
            if it.data(Qt.UserRole) in want:
                it.setIcon(icon)
        if self.current is not None and self.current.uid in want:
            self._update_now()

    def _queue_now(self, epg_id: int):
        if epg_id in self._now_pending:
            return
        self._now_pending.add(epg_id)
        self._now_queue.append(epg_id)
        if len(self._now_queue) > 60:                 # прокрутили далеко — старые не нужны
            drop = self._now_queue.pop(0)
            self._now_pending.discard(drop)
        self._pump_now()

    def _pump_now(self):
        while self._now_running < NOW_PARALLEL and self._now_queue:
            eid = self._now_queue.pop()               # последние запрошенные — первыми (видимые)
            self._now_running += 1

            def done(progs, eid=eid, gen=self._ext_gen):
                self._now_running -= 1
                self._now_pending.discard(eid)
                if gen == self._ext_gen or self._covers_now(progs):
                    # запрошено до загрузки стороннего EPG и на сейчас пусто — не запоминать на 10 минут:
                    # строка спросит заново (уже со сторонним EPG)
                    self._now_cache[eid] = (time.time(), progs or [])
                if not self._now_repaint.isActive():
                    self._now_repaint.start()
                self._pump_now()

            def fail(_e, eid=eid):
                self._now_running -= 1
                self._now_cache[eid] = (time.time() - NOW_TTL + 60, [])   # повторим через минуту
                self._now_pending.discard(eid)
                self._pump_now()

            run_async(lambda eid=eid: self.epg_fetch(eid, 1, 1), done, fail)

    # ------------------------------------------------------------------ вид списка каналов
    def tile_grid(self) -> QSize:
        """Размер ячейки плитки: колонок столько, сколько влезает плиток выбранного размера, ширина
        делится поровну (без пустой полосы справа)."""
        from .ui_delegates import TILE_SIZES, tile_height
        w = TILE_SIZES[self.s["tile_size"]][0]
        vw = max(1, self.chan_list.viewport().width() - 24)   # IconMode переносит раньше края (запас под полосу прокрутки)
        cols = max(1, vw // w)
        return QSize(max(w, vw // cols) if vw >= w else w, tile_height(self.s["tile_size"]))

    def apply_channel_view(self):
        """Список ⇄ плитки (тот же список каналов, показан сеткой)."""
        lst = self.chan_list
        tiles = self.s["channel_view"] == "tiles"
        if tiles:
            lst.setViewMode(QListView.IconMode)
            lst.setFlow(QListView.LeftToRight)
            lst.setWrapping(True)
            lst.setResizeMode(QListView.Adjust)
            lst.setMovement(QListView.Static)
            lst.setGridSize(self.tile_grid())
            lst.setDragDropMode(QAbstractItemView.NoDragDrop)   # перетаскивание — в виде «Список»
        else:
            lst.setViewMode(QListView.ListMode)
            lst.setGridSize(QSize())
            lst.setFlow(QListView.TopToBottom)
            lst.setWrapping(False)
            lst.setMovement(QListView.Static)
            if hasattr(self, "sort_btn"):
                self._apply_list_modes()
        lst.setUniformItemSizes(True)
        lst.setSpacing(0)
        self._tile_w = lst.viewport().width()
        self.view_btn.set_icon_name("rows" if tiles else "grid")
        self.view_btn.setToolTip(tr("Список") if tiles else tr("Плитки"))
        lst.doItemsLayout()
        items = getattr(self, "channel_items", {})
        it = items.get(self.current.uid) if getattr(self, "current", None) else None
        if it is not None:
            lst.scrollToItem(it, QAbstractItemView.EnsureVisible)

    def toggle_channel_view(self):
        self.s.data["channel_view"] = "list" if self.s["channel_view"] == "tiles" else "tiles"
        self.s.save()
        self.apply_channel_view()

    # ------------------------------------------------------------------ плотность списков
    def apply_density(self):
        """Новая высота строк сразу: пересчитать раскладку списков и вернуть в поле зрения
        текущую передачу и текущий канал."""
        if self.s["channel_view"] == "tiles":
            self.chan_list.setGridSize(self.tile_grid())
        self.prog_list.doItemsLayout()
        self.chan_list.doItemsLayout()
        for i in range(self.prog_list.count()):
            p = self.prog_list.item(i).data(Qt.UserRole)
            if isinstance(p, Program) and self.is_playing_program(p):
                self.prog_list.scrollToItem(self.prog_list.item(i), QAbstractItemView.PositionAtCenter)
                break
        it = self.channel_items.get(self.current.uid) if self.current else None
        if it is not None:
            self.chan_list.scrollToItem(it, QAbstractItemView.EnsureVisible)

    # ------------------------------------------------------------------ тема
    def apply_theme(self):
        """Сменить светлую/тёмную тему на лету: стили, значки, панели — без перезапуска и без
        остановки видео."""
        self._apply_local_styles()
        self._native_frame()                             # цвет тонкой рамки Windows 11 — по теме
        if hasattr(self, "toast"):
            self.toast.restyle()
        for b in self.findChildren(IconButton):
            b.refresh_icon()
        self.titlebar.search_icon.setIcon(T.icon("search", T.MUTED, 16))
        self._update_account_label()                     # аватар (силуэт без имени — по теме)
        self.split.line, self.split.accent = T.BORDER, T.ACCENT
        for i in range(self.split.count()):
            self.split.handle(i).update()
        if self._epg_progs and self._day is not None:
            self._render_days(self._day)
        self._update_now()
        for w in self.findChildren(QWidget):
            w.update()

    # ------------------------------------------------------------------ «сейчас / далее»
    def _now_and_next(self):
        progs = self._programs()
        if self.archive_mode and self.archive_clock:
            cur = self.archive_program
        else:
            now = time.time()
            cur = next((p for p in progs if p.start_ts <= now < p.stop_ts), None)
        nxt = None
        if cur is not None:
            nxt = next((p for p in progs if p.start_ts >= cur.stop_ts), None)
        return cur, nxt

    @staticmethod
    def _first_line(text: str) -> str:
        return " ".join(text.split())[:200]

    def _update_now(self):
        ch = self.current
        cur, nxt = self._now_and_next() if ch else (None, None)
        arch = bool(self.archive_mode and self.archive_clock)
        if ch is None:
            for c in (self.card_now, self.card_next):
                c.cap.setText("")
                c.title.setText("")
                c.sub.setText("")
                c.tag.hide()
            self.card_now.title.setText(tr("Выберите канал"))
            self.ov_name.setText("")
            self.ov_live.hide()
            self.ov_name.hide()
            self.ov_q.hide()
            return
        if cur:
            mins = int((cur.stop_ts - cur.start_ts) // 60)
            label = tr("В АРХИВЕ") if arch else tr("СЕЙЧАС")
            self.card_now.cap.setText(f"{label} · {local(cur.start):%H:%M}–{local(cur.stop):%H:%M} · "
                                      + tr("{n} МИН", n=mins))
            self.card_now.cap.setStyleSheet(f"color:{T.MUTED if arch else T.ACCENT_TEXT}")
            self.card_now.title.setText(cur.title)
            self.card_now.sub.setText(self._first_line(cur.desc))
        else:
            self.card_now.cap.setText(tr("АРХИВ") if arch else tr("СЕЙЧАС"))
            self.card_now.cap.setStyleSheet(f"color:{T.MUTED if arch else T.ACCENT_TEXT}")
            self.card_now.title.setText(ch.name)
            known = ch.epg_id == 0 or self._progs_for(ch.epg_id) is not None
            self.card_now.sub.setText(tr("Нет программы") if known else "")
        self.card_now.tag.setVisible(bool(cur and cur.ext))
        self.card_next.tag.setVisible(bool(nxt and nxt.ext))
        if nxt:
            self.card_next.cap.setText(tr("ДАЛЕЕ") + f" · {local(nxt.start):%H:%M}")
            self.card_next.cap.setStyleSheet(f"color:{T.MUTED}")
            self.card_next.title.setText(nxt.title)
            self.card_next.sub.setText(self._first_line(nxt.desc))
            self.fs_next.setText(tr("Далее в {time} · {title}", time=f"{local(nxt.start):%H:%M}", title=nxt.title))
        else:
            self.card_next.cap.setText(tr("ДАЛЕЕ"))
            self.card_next.cap.setStyleSheet(f"color:{T.MUTED}")
            self.card_next.title.setText("—")
            self.card_next.sub.setText("")
            self.fs_next.setText("")
        self.ov_name.setText(ch.name)
        self.ov_name.setVisible(not self._fs and not self._ov_hidden)
        self.ov_live.setVisible(not self._ov_hidden)
        self._sync_live()
        self.fs_name.setText(ch.name)
        self.fs_sub.setText(" · ".join(x for x in (cur.title if cur else "", self._first_line(cur.desc)[:60] if cur else "")
                                       if x))
        pm = QPixmap(40, 40)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        ic = self._icon(ch)
        if ch.pict and ic.isNull():
            self.request_icon(ch)
        self.paint_badge(p, QRectF(0, 0, 40, 40), ch, ic, overlay=True)
        p.end()
        self.fs_badge.setPixmap(pm)
        self.setWindowTitle(f"{ch.name} — {APP_NAME}")
        self.prog_list.viewport().update()
        self.chan_list.viewport().update()
        QTimer.singleShot(0, self._layout_overlays)

    # ------------------------------------------------------------------ плеер

    def play_channel(self, ch: Channel, archive_start: int | None = None, program: Program | None = None):
        super().play_channel(ch, archive_start, program)
        self._raise_overlays()
        self._sync_live()
        self._update_now()
        self.strip_list.viewport().update()

    def _player_state(self, s: str):
        super()._player_state(s)
        self._slow_watch(s)
        self._raise_overlays()
        if s in ("opening", "playing"):
            # видеобэкенд может пересоздать своё окно при первом кадре — поднимем панели ещё раз
            for ms in (300, 1200):
                QTimer.singleShot(ms, self._raise_overlays)
        self.play_btn.setIcon(T.icon("pause" if s == "playing" else "play", "#0d1110", 20))

    def _ratio(self, *_):
        super()._ratio()
        self.ratio_btn.setText(self.ratio_box.currentText())

    def _ratio_shown(self):
        self.ratio_btn.setText(self.ratio_box.currentText())

    def _ui_tick(self):
        super()._ui_tick()
        self._ticks = getattr(self, "_ticks", 0) + 1
        if self._ticks % 2 == 0:
            self._sync_quality()             # значок SD/HD/FHD/4K: кадр нового канала появляется не сразу
        if self._ticks % 4 == 0:
            self.prog_list.viewport().update()
            if self.hits.isVisible():
                self.hits.viewport().update()
        if self.current is None or self.player.state == "idle":
            self.pos_label.setText("--:--")
            self.end_label.setText("--:--")
            self.bubble.hide()
            return
        self.pos_label.setText(self._clock(self.seek.win_start, False))
        self.end_label.setText(self._clock(self.seek.win_stop, False))
        if self._pending_seek is None and not self.seek.dragging:
            arch = bool(self.archive_mode and self.archive_clock)
            self.bubble.setText(self._clock(self.current_position(), arch))
            self.bubble.setStyleSheet(f"background:{T.OV_CARD};color:{T.OV_TEXT};border:1px solid {T.OV_BORDER};"
                                      "border-radius:5px;padding:1px 5px;")
            self.bubble.adjustSize()
            self.bubble.show()
            self._place_bubble(self.current_position())
            if arch:
                self._sync_live()

    # ------------------------------------------------------------------ окно
    def _panels_key(self) -> str:
        return "panels_modern"

    def keyPressEvent(self, e):
        self._poke_overlays()
        super().keyPressEvent(e)

    def showMaximized(self):
        if not getattr(self, "_fs", False):
            winframe.strip_caption(self)                 # иначе Qt не развернёт окно (см. winframe)
        super().showMaximized()
        QTimer.singleShot(0, self._native_frame)

    def showEvent(self, e):
        super().showEvent(e)
        QTimer.singleShot(0, self._native_frame)
        QTimer.singleShot(0, self._sync_floats)

    def closeEvent(self, e):
        winframe.forget(self)
        if self._resize_edge is not None:
            QApplication.restoreOverrideCursor()
        QApplication.instance().removeEventFilter(self)
        super().closeEvent(e)
