"""Слой поверх видео: панель управления (перемотка, кнопки, громкость…), значки LIVE и канала,
подсказка времени; раскладка кнопок под ширину панели."""
from __future__ import annotations

import datetime as dt

from PySide6.QtCore import QPoint, QSize, Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QAbstractItemView, QFrame, QHBoxLayout, QLabel, QListWidget,
                               QMenu, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

from . import theme as T
from .i18n import tr
from .panels import Choice, ElidedLabel
from .timeline import SeekSlider, fmt_delta, now_ts

from .ui_widgets import clear_round_mask, set_round_mask, FloatPanel, IconButton
from .ui_delegates import ChannelDelegate

SLOW_START_MS = 5000          # поток не начался за это время — подсказка «Медленное соединение…»


class ControlBarMixin:
    """Слой поверх видео: панель управления (перемотка, кнопки, громкость…), значки LIVE и канала, Часть ModernWindow."""

    def _native(self, w: QWidget) -> QWidget:
        """Отдельное окно-ребёнок поверх видео (иначе VLC/Qt-видео рисуется поверх виджетов)."""
        w.setAttribute(Qt.WA_NativeWindow, True)
        w.setAttribute(Qt.WA_StyledBackground, True)
        w.setParent(self.video)
        return w

    def _build_overlays(self):
        self.ov_live = self._native(QLabel("● LIVE"))
        self.ov_live.setObjectName("liveBadge")
        self.ov_live.setFont(T.font(8.5, QFont.Bold))
        self.ov_name = self._native(QLabel(""))
        self.ov_name.setObjectName("nameBadge")
        self.ov_name.setTextFormat(Qt.PlainText)
        self.ov_name.setFont(T.font(9, QFont.DemiBold))
        # качество потока (SD / HD / FHD / 4K) по размеру кадра — как в версии для webOS
        self.ov_q = self._native(QLabel(""))
        self.ov_q.setObjectName("qualityBadge")
        self.ov_q.setFont(T.font(8.5, QFont.Bold))
        self.ov_q.hide()
        # поток долго не начинается — «Медленное соединение…» по центру видео (чтобы было видно:
        # программа не зависла, ждёт сервер канала)
        self.ov_slow = self._native(QLabel())
        self.ov_slow.setObjectName("slowBadge")
        self.ov_slow.setAlignment(Qt.AlignCenter)
        self.ov_slow.setTextFormat(Qt.PlainText)
        self.ov_slow.setFont(T.font(10, QFont.DemiBold))
        self.ov_slow.hide()
        self._slow_timer = QTimer(self)
        self._slow_timer.setSingleShot(True)
        self._slow_timer.setInterval(SLOW_START_MS)
        self._slow_timer.timeout.connect(self._show_slow)

        # полноэкранные элементы
        self.ov_back = self._native(IconButton("back", tr("Выйти из полноэкранного режима (Esc)"), 20, "OV_TEXT", 44))
        self.ov_back.setObjectName("fsBack")
        self.ov_back.clicked.connect(self.exit_fullscreen)
        self.ov_info = self._native(QFrame())
        self.ov_info.setObjectName("fsInfo")
        ih = QHBoxLayout(self.ov_info)
        ih.setContentsMargins(10, 8, 16, 8)
        ih.setSpacing(12)
        self.fs_badge = QLabel()
        self.fs_badge.setFixedSize(40, 40)
        iv = QVBoxLayout()
        iv.setSpacing(2)
        self.fs_name = ElidedLabel()
        self.fs_name.setFont(T.font(12.5, QFont.Bold))
        self.fs_name.setMaximumWidth(560)
        self.fs_sub = ElidedLabel()
        self.fs_sub.setMaximumWidth(560)
        self.fs_sub.setFont(T.font(9))
        self.fs_sub.setObjectName("muted")
        iv.addWidget(self.fs_name)
        iv.addWidget(self.fs_sub)
        ih.addWidget(self.fs_badge)
        ih.addLayout(iv)
        self.ov_strip = FloatPanel(self, self.video, "fsStrip")     # отдельное прозрачное окно (см. FloatPanel)
        sv = QVBoxLayout(self.ov_strip)
        sv.setSizeConstraint(QVBoxLayout.SetNoConstraint)     # окно: размер — по месту над видео, не по содержимому
        sv.setContentsMargins(12, 8, 12, 10)
        sv.setSpacing(6)
        sl = QLabel(tr("← → — ПЕРЕКЛЮЧИТЬ КАНАЛ · ↑ ↓ — ГРОМКОСТЬ"))
        sl.setFont(T.font(8, QFont.Bold))
        sl.setObjectName("muted")
        self.strip_list = QListWidget()
        self.strip_list.setFlow(QListWidget.LeftToRight)
        self.strip_list.setWrapping(False)
        self.strip_list.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.strip_list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.strip_list.setFixedHeight(62)
        self.strip_list.setItemDelegate(ChannelDelegate(self, compact=True))
        self.strip_list.setMouseTracking(True)
        self.strip_list.itemClicked.connect(self._channel_activated)
        sv.addWidget(sl)
        sv.addWidget(self.strip_list)

        # панель управления
        self.bar = FloatPanel(self, self.video, "bar")
        self.bar.setVisible(True)
        bv = QVBoxLayout(self.bar)
        bv.setSizeConstraint(QVBoxLayout.SetNoConstraint)
        bv.setContentsMargins(16, 22, 16, 12)
        bv.setSpacing(8)
        row1 = QHBoxLayout()
        row1.setSpacing(12)
        self.pos_label = QLabel("--:--")
        self.pos_label.setFont(T.font(8.5, mono=True))
        self.pos_label.setObjectName("muted")
        self.seek = SeekSlider()
        self.seek.setObjectName("seekSlider")
        self.seek.setStyleSheet("")             # свой (классический) стиль ползунка — убрать, цвета из темы окна
        self.seek.seekRequested.connect(self.seek_to)
        self.seek.stepRequested.connect(self.seek_by)
        self.seek.hovering.connect(self._seek_preview)
        self.end_label = QLabel("--:--")
        self.end_label.setFont(T.font(8.5, mono=True))
        self.end_label.setObjectName("muted")
        row1.addWidget(self.pos_label)
        row1.addWidget(self.seek, 1)
        row1.addWidget(self.end_label)
        bv.addLayout(row1)
        self.bubble = QLabel("", self.bar)
        self.bubble.setFont(T.font(8, QFont.DemiBold, mono=True))
        self.bubble.setStyleSheet(f"background:{T.OV_CARD};color:{T.OV_TEXT};border:1px solid {T.OV_BORDER};"
                                  "border-radius:5px;padding:1px 5px;")
        self.bubble.hide()

        row2 = QHBoxLayout()
        row2.setSpacing(4)
        self._row2 = row2

        def sbtn(text, tip, sec):
            b = QPushButton(text)
            b.setObjectName("seekBtn")
            b.setFont(T.font(10, QFont.DemiBold))
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.setAutoRepeat(True)
            b.setAutoRepeatDelay(400)
            b.setAutoRepeatInterval(250)
            b.clicked.connect(lambda: self.seek_by(sec))
            return b

        def cbtn(icon, tip, step):                      # соседний канал (◀ / ▶ рядом с паузой)
            b = QToolButton()
            b.setObjectName("chanStepBtn")
            b.setFixedSize(36, 36)
            b.setIconSize(QSize(18, 18))
            b.setIcon(T.icon(icon, T.OV_TEXT, 18))
            b.setToolTip(tip)
            b.setCursor(Qt.PointingHandCursor)
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda: self.step_channel(step))
            return b

        self.prev_ch_btn = cbtn("prev", tr("Предыдущий канал (PgUp)"), -1)
        self.next_ch_btn = cbtn("next", tr("Следующий канал (PgDn)"), 1)
        self.seek_buttons = [sbtn("−10", tr("Назад 10 с (Shift+←)"), -10),
                             sbtn("+10", tr("Вперёд 10 с (Shift+→)"), 10)]
        back = [self.seek_buttons[0], self.prev_ch_btn]
        fwd = [self.next_ch_btn, self.seek_buttons[1]]
        self.play_btn = QToolButton()
        self.play_btn.setObjectName("playBtn")
        self.play_btn.setFixedSize(44, 44)
        self.play_btn.setIconSize(QSize(20, 20))
        self.play_btn.setIcon(T.icon("play", "#0d1110", 20))
        self.play_btn.setCursor(Qt.PointingHandCursor)
        self.play_btn.setFocusPolicy(Qt.NoFocus)
        self.play_btn.setToolTip(tr("Пауза/воспроизведение (Пробел)"))
        self.play_btn.clicked.connect(self.toggle_play)
        for b in back:
            row2.addWidget(b)
        row2.addSpacing(4)
        row2.addWidget(self.play_btn)
        row2.addSpacing(4)
        for b in fwd:
            row2.addWidget(b)
        row2.addSpacing(10)
        self.start_btn = QPushButton("⏮ " + tr("Сначала"))   # идущая передача — с начала (только с архивом)
        self.start_btn.setObjectName("startPill")
        self.start_btn.setFont(T.font(8.5, QFont.DemiBold))
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.setFocusPolicy(Qt.NoFocus)
        self.start_btn.setToolTip(tr("Смотреть текущую передачу с начала (из архива)"))
        self.start_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.start_btn.setProperty("available", False)
        self.start_btn.clicked.connect(self.start_over)
        self.start_btn.hide()
        row2.addWidget(self.start_btn)
        row2.addSpacing(4)
        self.live_btn = QPushButton(tr("● В ЭФИРЕ"))
        self.live_btn.setObjectName("livePill")
        self.live_btn.setFont(T.font(8.5, QFont.Bold))
        self.live_btn.setCursor(Qt.PointingHandCursor)
        self.live_btn.setFocusPolicy(Qt.NoFocus)
        self.live_btn.clicked.connect(self.go_live)
        self.live_btn.setMinimumWidth(104)
        self.live_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        row2.addWidget(self.live_btn)
        row2.addStretch(1)
        self.fs_next = ElidedLabel("")
        self.fs_next.setFont(T.font(9))
        self.fs_next.setObjectName("muted")
        row2.addWidget(self.fs_next, 1)
        self.prg_btn = QPushButton(tr("Программа"))
        self.prg_btn.setObjectName("prgBtn")
        self.prg_btn.setFocusPolicy(Qt.NoFocus)
        self.prg_btn.setCursor(Qt.PointingHandCursor)
        self.prg_btn.clicked.connect(self._toggle_fs_program)
        row2.addWidget(self.prg_btn)
        self.mute_btn = IconButton("volume", tr("Без звука (M)"), 18, "OV_TEXT", 32)
        self.mute_btn.clicked.connect(self.toggle_mute)
        row2.addWidget(self.mute_btn)
        from PySide6.QtWidgets import QSlider
        self.vol = QSlider(Qt.Horizontal)
        self.vol.setRange(0, 100)
        self.vol.setFixedWidth(90)
        self.vol.setObjectName("volSlider")
        self.vol.setFocusPolicy(Qt.NoFocus)
        self.vol.setValue(int(self.s["audio_volume"]))
        self.vol.valueChanged.connect(self._volume)
        row2.addWidget(self.vol)
        row2.addSpacing(6)
        self.ratio_box = Choice(self)            # пропорции (кнопка на панели и меню видео)
        for k, t in (("original", tr("Ориг.")), ("16:9", "16:9"), ("4:3", "4:3"), ("crop", tr("Обрезать")),
                     ("stretch", tr("Растянуть"))):
            self.ratio_box.addItem(t, k)
        self.ratio_box.setCurrentIndex(max(0, self.ratio_box.findData(self.s["video_ratio"])))
        self.ratio_box.currentIndexChanged.connect(self._ratio)
        self.ratio_btn = QPushButton(self.ratio_box.currentText())
        self.ratio_btn.setObjectName("ratioBtn")
        self.ratio_btn.setFont(T.font(8.5, QFont.DemiBold))
        self.ratio_btn.setFocusPolicy(Qt.NoFocus)
        self.ratio_btn.setToolTip(tr("Пропорции видео"))
        self.ratio_btn.setCursor(Qt.PointingHandCursor)
        self.ratio_btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.ratio_btn.setMinimumWidth(52)
        self.ratio_btn.clicked.connect(lambda: self.ratio_box.setCurrentIndex(
            (self.ratio_box.currentIndex() + 1) % self.ratio_box.count()))
        row2.addWidget(self.ratio_btn)
        self.audio_btn = QToolButton()
        self.audio_btn.setObjectName("audioBtn")
        self.audio_btn.setFont(T.font(8.5, QFont.DemiBold))
        self.audio_btn.setFocusPolicy(Qt.NoFocus)
        self.audio_btn.setCursor(Qt.PointingHandCursor)
        self.audio_btn.setPopupMode(QToolButton.InstantPopup)
        self.audio_btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.audio_btn.setMenu(self._make_audio_menu(self.audio_btn))
        row2.addWidget(self.audio_btn)
        # субтитры и качество — только когда в потоке есть из чего выбирать
        self.sub_btn = QToolButton()
        self.sub_btn.setObjectName("subBtn")
        self.sub_btn.setText("CC")
        self.sub_btn.setProperty("on", False)
        self.sub_btn.setProperty("available", False)
        self.quality_btn = QToolButton()
        self.quality_btn.setObjectName("qualityBtn")
        self.quality_btn.setProperty("available", False)
        self.speed_btn = QToolButton()                   # скорость — только в архиве
        self.speed_btn.setObjectName("speedBtn")
        self.speed_btn.setProperty("available", False)
        self.speed_btn.setText("1×")

        def speed_menu(parent):
            m = QMenu(parent)
            m.aboutToShow.connect(lambda: self._fill_speed_menu(m))
            return m

        for b, menu in ((self.speed_btn, speed_menu), (self.sub_btn, self._make_subtitle_menu),
                        (self.quality_btn, self._make_quality_menu)):
            b.setFont(T.font(8.5, QFont.DemiBold))
            b.setFocusPolicy(Qt.NoFocus)
            b.setCursor(Qt.PointingHandCursor)
            b.setPopupMode(QToolButton.InstantPopup)
            b.setToolButtonStyle(Qt.ToolButtonTextOnly)
            b.setMenu(menu(b))
            b.hide()
            row2.addWidget(b)
        self.pip_btn = IconButton("pip", tr("Картинка в картинке"), 18, "OV_TEXT", 32)
        self.pip_btn.clicked.connect(self.toggle_pip)
        row2.addWidget(self.pip_btn)
        self.fs_btn = IconButton("fullscreen", tr("Во весь экран (F)"), 18, "OV_TEXT", 32)
        self.fs_btn.clicked.connect(self.toggle_fullscreen)
        row2.addWidget(self.fs_btn)
        bv.addLayout(row2)
        self._set_bar_mode(False)
        self._update_mute_icon()
        for w in (self.ov_live, self.ov_name, self.ov_q, self.ov_back, self.ov_info):
            w.raise_()

    def _set_bar_mode(self, fs: bool):
        for w in (self.fs_next, self.prg_btn):
            w.setVisible(fs)
        # громкость, пропорции, PiP и «В ЭФИРЕ» — и в полноэкранном режиме (тот же набор, что в окне)
        for w in (self.vol, self.ratio_btn, self.pip_btn, self.mute_btn, self.live_btn):
            w.setVisible(True)
        self.audio_btn.setVisible(True)                  # дорожку можно сменить и в полноэкранном режиме
        for b in (self.speed_btn, self.sub_btn, self.quality_btn):
            b.setVisible(bool(b.property("available")))
        if not fs:
            QTimer.singleShot(0, self._layout_overlays)
        self.fs_btn.set_icon_name("fullscreen_exit" if fs else "fullscreen")
        self.fs_btn.setToolTip(tr("Выйти из полноэкранного режима (Esc)") if fs else tr("Во весь экран (F)"))
        for w in (self.ov_back, self.ov_info, self.ov_strip):
            w.setVisible(fs)
        has_ch = getattr(self, "current", None) is not None
        hidden = getattr(self, "_ov_hidden", False)
        self.ov_name.setVisible(not fs and has_ch and not hidden)   # значки канала — только когда канал выбран
        self.ov_live.setVisible(has_ch and not hidden)

    def _layout_overlays(self):
        W, H = self.video.width(), self.video.height()
        if W <= 0 or H <= 0:
            return
        m = 28 if self._fs else 12
        if self._fs:
            bh = 106
            self.bar.setGeometry(m, H - bh - m, W - 2 * m, bh)
            self._fit_bar(W - 2 * m)                     # тот же набор кнопок, что в окне
            sh = 98
            self.ov_strip.setGeometry(m, H - bh - m - 14 - sh, W - 2 * m, sh)
            self.ov_back.move(m, m + 2)
            self.ov_info.adjustSize()
            self.ov_info.move(m + 58, m)
            self.ov_live.adjustSize()
            self.ov_live.move(W - m - self.ov_live.width(), m + 6)
            self.ov_q.adjustSize()
            self.ov_q.move(self.ov_live.x() - 8 - self.ov_q.width(), m + 6)
        else:
            bh = 98
            self.bar.setGeometry(m, H - bh - m, W - 2 * m, bh)
            self._fit_bar(W - 2 * m)
            self.ov_live.adjustSize()
            self.ov_live.move(16, 16)
            self.ov_name.adjustSize()
            self.ov_name.move(16 + self.ov_live.width() + 8, 16)
            self.ov_q.adjustSize()
            x = (self.ov_name.x() + self.ov_name.width() if self.ov_name.isVisible()
                 else 16 + self.ov_live.width()) + 8
            self.ov_q.move(x, 16)
        if self.ov_slow.isVisible():
            self.ov_slow.adjustSize()
            self.ov_slow.move((W - self.ov_slow.width()) // 2, (H - self.ov_slow.height()) // 2 - (40 if self._fs else 30))
        for w, r in ((self.ov_info, 12), (self.ov_live, 6), (self.ov_name, 6), (self.ov_q, 6),
                     (self.ov_back, 22), (self.ov_slow, 12)):
            if w.width() and w.height():
                set_round_mask(w, r)
        if not self._fs:
            set_round_mask(self.video, 14)
        else:
            clear_round_mask(self.video)
        self.apply_overlay_opacity()
        self._sync_floats()
        for w in (self.ov_strip, self.bar):
            w.lift()

    def overlay_alpha(self) -> dict:
        """Непрозрачность фона панелей над видео (0–255) из «Настройки → Панели над видео»."""
        return {k: round(255 * (100 - self.s[k + "_transparency"]) / 100) for k in ("bar", "strip")}

    def apply_overlay_opacity(self):
        """Прозрачность фона панели управления и ленты каналов (кнопки и текст — непрозрачные)."""
        a = self.overlay_alpha()
        self.bar.set_alpha(a["bar"])
        if self.ov_strip.alpha != a["strip"]:
            self.ov_strip.set_alpha(a["strip"])
            self.strip_list.viewport().update()          # карточки каналов в ленте — с той же прозрачностью

    def _sync_floats(self):
        """Окно передвинуто / свёрнуто / показано — панели-окна следом."""
        for w in (getattr(self, "bar", None), getattr(self, "ov_strip", None)):
            if w is not None:
                w.sync()

    def _fit_bar(self, bw: int):
        """Узкая панель: прячем второстепенное по порядку, пока кнопки помещаются без сжатия.
        Субтитры и качество показываются, только когда в потоке есть из чего выбирать."""
        for b in (self.speed_btn, self.sub_btn, self.quality_btn, self.start_btn):
            b.setVisible(bool(b.property("available")))
        far = (self.prev_ch_btn, self.next_ch_btn)       # узкое окно: ◀ / ▶ канала (есть PgUp/PgDn)
        if self._fs:                                     # полный экран: громкость — важнее всего, прячем последней
            order = (self.quality_btn, self.sub_btn, self.speed_btn, self.pip_btn, self.ratio_btn) + far + \
                (self.start_btn,) + \
                ((self.audio_btn, self.live_btn) if self.archive_mode else (self.live_btn, self.audio_btn)) + \
                (self.vol,)
        elif self.archive_mode:                          # в архиве «В ЭФИР» — способ вернуться: прячем последней
            order = (self.vol, self.pip_btn, self.ratio_btn, self.quality_btn, self.sub_btn, self.speed_btn,
                     self.audio_btn) + far + (self.start_btn, self.live_btn)
        else:
            order = (self.vol, self.pip_btn, self.ratio_btn, self.live_btn, self.start_btn, self.speed_btn,
                     self.quality_btn, self.sub_btn, self.audio_btn) + far
        for w in (self.vol, self.pip_btn, self.ratio_btn, self.live_btn, self.audio_btn) + far:
            w.setVisible(True)
        for w in order:
            if self._bar_need() <= bw:
                break
            for x in (far if w in far else (w,)):      # ◀ / ▶ канала — только парой
                x.setVisible(False)

    def _bar_need(self) -> int:
        """Ширина, нужная второй строке панели при текущем наборе видимых кнопок."""
        row = self._row2
        m = self.bar.layout().contentsMargins()
        total, n = m.left() + m.right(), 0
        for i in range(row.count()):
            it = row.itemAt(i)
            w = it.widget()
            if w is not None:
                if w.isHidden():
                    continue
                total += max(w.minimumSizeHint().width(), w.minimumWidth())
                n += 1
            elif it.spacerItem() is not None:
                total += it.spacerItem().sizeHint().width()
        return total + max(0, n - 1) * row.spacing()

    def _seek_preview(self, ts: float):
        self.bubble.setText(self._clock(ts, True))
        self.bubble.setStyleSheet(f"background:{T.ACCENT};color:#06110b;border-radius:5px;padding:1px 5px;")
        self.bubble.adjustSize()
        self.bubble.show()
        self._place_bubble(ts)

    def _clock(self, ts: float, secs: bool) -> str:
        d = dt.datetime.fromtimestamp(int(ts))
        s = d.strftime("%H:%M:%S" if secs else "%H:%M")
        return s if d.date() == dt.date.today() else d.strftime("%d.%m ") + s

    def _place_bubble(self, ts: float | None = None):
        if not self.bubble.isVisible() or not self.seek.isVisible():
            return
        v = self.seek.value_from_ts(ts) if ts is not None else self.seek.value()
        frac = v / self.seek.RES
        x0 = self.seek.mapTo(self.bar, QPoint(0, 0)).x() + 7
        w = self.seek.width() - 14
        bx = int(x0 + w * frac - self.bubble.width() / 2)
        bx = max(4, min(self.bar.width() - self.bubble.width() - 4, bx))
        self.bubble.move(bx, 2)

    def _sync_live(self):
        arch = bool(self.archive_mode and self.archive_clock)
        if arch:
            behind = fmt_delta(self.current_position() - now_ts())
            self.ov_live.setText("⏪ " + tr("АРХИВ") + f" {behind}")
            self.live_btn.setText(tr("● В ЭФИР"))
            self.live_btn.setToolTip(tr("Вернуться к прямому эфиру"))
        else:
            self.ov_live.setText("● LIVE")
            self.live_btn.setText(tr("● В ЭФИРЕ"))
            self.live_btn.setToolTip(tr("Прямой эфир"))
        can = bool(self.current and self.current.have_archive)
        if self.start_btn.property("available") != can:
            self.start_btn.setProperty("available", can)
            self._relayout_bar()
        self._sync_quality()
        for w in (self.ov_live, self.live_btn):
            if w.property("archive") != arch:
                w.setProperty("archive", arch)
                w.style().unpolish(w)
                w.style().polish(w)

    # --- медленный старт потока
    def _slow_watch(self, state: str):
        """Поток подключается/буферизуется дольше SLOW_START_MS — показать подсказку; заиграл,
        остановлен, ошибка — убрать."""
        if state == "opening":                           # новый поток — отсчёт заново
            self._hide_slow()
            self._slow_timer.start()
        elif state == "buffering":
            if not self._slow_timer.isActive() and not self.ov_slow.isVisible():
                self._slow_timer.start()
        else:
            self._slow_timer.stop()
            self._hide_slow()

    def _show_slow(self):
        if self.player.state not in ("opening", "buffering") or self.current is None:
            return
        self.ov_slow.setText(tr("Медленное соединение с сервером канала…") + "\n"
                             + tr("Подождите или выберите другой канал"))
        self.ov_slow.show()
        self._layout_overlays()
        self.ov_slow.raise_()

    @staticmethod
    def quality_of(w: int, h: int) -> str:
        """Класс качества по размеру кадра (те же границы, что в версии для webOS)."""
        if not w or not h:
            return ""
        if h >= 2000 or w >= 3600:
            return "4K"
        if h >= 1000 or w >= 1800:
            return "FHD"
        if h >= 700 or w >= 1200:
            return "HD"
        return "SD"

    def _sync_quality(self):
        ch = getattr(self, "current", None)
        w, h = self.player.video_size() if ch is not None and self.player.state == "playing" else (0, 0)
        q = self.quality_of(w, h) if (w, h) != (0, 0) else \
            (self.ov_q.text() if ch is not None and self.player.state in ("buffering", "paused") else "")
        show = bool(q) and not getattr(self, "_ov_hidden", False)
        if q != self.ov_q.text() or self.ov_q.property("q") != q.lower():
            self.ov_q.setText(q)
            self.ov_q.setProperty("q", q.lower())
            self.ov_q.setToolTip(f"{w}×{h}" if w and h else "")
            self.ov_q.style().unpolish(self.ov_q)
            self.ov_q.style().polish(self.ov_q)
            self.ov_q.setVisible(show)
            self._layout_overlays()
        elif self.ov_q.isVisible() != show:
            self.ov_q.setVisible(show)

    def _hide_slow(self):
        if self.ov_slow.isVisible():
            self.ov_slow.hide()

    def _raise_overlays(self):
        """QStackedLayout поднимает видеоповерхность при смене виджета — возвращаем панели наверх."""
        for w in (self.ov_live, self.ov_name, self.ov_q, self.ov_back, self.ov_info, self.ov_slow):
            w.raise_()
        if self.right_panel.parent() is self.video:
            self.right_panel.raise_()

    def _update_mute_icon(self):
        if hasattr(self, "mute_btn"):
            self.mute_btn.set_icon_name("mute" if self.s["audio_mute"] else "volume")
