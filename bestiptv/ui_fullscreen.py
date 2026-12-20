"""Полный экран, «картинка в картинке», автоскрытие панелей, клавиши плеера
(стрелки, пробел), системная рамка окна."""
from __future__ import annotations

import time

from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import (QColor, QCursor, QGuiApplication)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QListWidgetItem, QWidget)

from . import theme as T, winframe
from .i18n import tr
from .panels import RIGHT

from .ui_widgets import rounded_region


class FullscreenMixin:
    """Полный экран, «картинка в картинке», автоскрытие панелей, клавиши плеера Часть ModernWindow."""

    def _panels_frozen(self) -> bool:
        return self._fs or self._pip

    def _chrome(self, visible: bool):
        """Показать/скрыть всё, кроме видео (заголовок, рейка, панели, карточки, строка статуса)."""
        if not visible:
            self._hide_panels_temporarily()
        for w in (self.rail, self.left_panel, self.right_panel, self.cards_w, self.titlebar):
            w.setVisible(visible)
        self.statusBar().setVisible(visible)
        self._center_layout.setContentsMargins(*((20, 16, 20, 16) if visible else (0, 0, 0, 0)))
        if visible:
            self._restore_panels_after()

    def toggle_fullscreen(self):
        if self._pip:
            self.toggle_pip()
            return
        if self._fs:
            self.exit_fullscreen()
            return
        self._was_max = self.isMaximized()
        self._chrome(False)
        self._fs = True
        self._set_fs_background(True)
        self._set_bar_mode(True)
        self._show_overlays(True)
        self._fill_strip()
        self._sync_live()
        self.showFullScreen()
        self._idle = time.monotonic()
        QTimer.singleShot(50, self._layout_overlays)

    def exit_fullscreen(self):
        if not self._fs:
            return
        self._restore_prog_panel()
        self._fs = False
        self._set_fs_background(False)
        self._chrome(True)
        self._set_bar_mode(False)
        self._show_overlays(True)
        self._sync_live()
        self.showMaximized() if getattr(self, "_was_max", False) else self.showNormal()
        QTimer.singleShot(50, self._layout_overlays)
        QTimer.singleShot(60, self._native_frame)       # Qt вернул стиль окна после полного экрана

    def _set_fs_background(self, on: bool):
        """Полный экран: фон окна чёрный (а не цвет темы) — при дробном масштабе Windows (125–150 %)
        видео может не дотянуть пиксель до края, и там не будет светлой полоски. Рамку DWM убрать."""
        for w in (self.centralWidget(), getattr(self, "center_w", None)):
            if w is not None:
                w.setProperty("fs", on)
                w.style().unpolish(w)
                w.style().polish(w)
        pal = self.palette()
        pal.setColor(self.backgroundRole(), QColor("#000000") if on else QColor(T.BG))
        self.setPalette(pal)
        if on:
            winframe.fullscreen_frame(self)
            QTimer.singleShot(100, lambda: winframe.fullscreen_frame(self) if self._fs else None)

    def toggle_pip(self):
        """«Картинка в картинке»: маленькое окно поверх остальных, только видео."""
        if self._fs:
            self.exit_fullscreen()
        if not self._pip:
            self._normal_geom = self.saveGeometry()
            self._chrome(False)
            self._pip = True
            self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
            self.setMinimumSize(320, 180)
            self.showNormal()
            scr = self.screen().availableGeometry()
            g = QRect(*self.s["pip_geom"]) if self.s["pip_geom"] else QRect()
            on_screen = any(sc.availableGeometry().intersects(g) for sc in QGuiApplication.screens()) \
                if g.isValid() else False
            if on_screen and g.width() >= 320 and g.height() >= 180:
                self.setGeometry(g)                       # там, куда перетащили в прошлый раз
            else:
                self.setGeometry(scr.right() - 520, scr.bottom() - 330, 500, 300)
            self._show_overlays(True)                  # автоскрытие — сбросить
            self.bar.hide()
            self.ov_name.hide()
        else:
            self._remember_pip()
            self._pip = False
            self.setWindowFlag(Qt.WindowStaysOnTopHint, False)
            self.setMinimumSize(900, 580)
            self._chrome(True)
            self._show_overlays(True)
            self.show()
            if self._normal_geom:
                self.restoreGeometry(self._normal_geom)
        QTimer.singleShot(50, self._layout_overlays)
        QTimer.singleShot(60, self._native_frame)       # setWindowFlag пересоздаёт стиль окна

    def _remember_pip(self):
        g = self.geometry()
        self.s["pip_geom"] = [g.x(), g.y(), g.width(), g.height()]

    def _video_dragged(self):
        """«Картинка в картинке»: окно перетаскивается мышью за видео (системное перемещение —
        с привязкой к краям экрана, как у обычных окон)."""
        if not self._pip:
            return
        h = self.windowHandle()
        if h is not None and h.startSystemMove():
            return
        self._manual_drag = (QCursor.pos(), self.pos())    # где системное перемещение недоступно
        if getattr(self, "_drag_timer", None) is None:
            self._drag_timer = QTimer(self)
            self._drag_timer.setInterval(15)
            self._drag_timer.timeout.connect(self._manual_drag_step)
        self._drag_timer.start()

    def _manual_drag_step(self):
        from PySide6.QtWidgets import QApplication
        if not (QApplication.mouseButtons() & Qt.LeftButton) or not self._pip:
            self._drag_timer.stop()
            return
        c0, p0 = self._manual_drag
        self.move(p0 + (QCursor.pos() - c0))

    def _fill_strip(self):
        self.strip_list.clear()
        cur_item = None
        for c in self.visible_channels:
            it = QListWidgetItem()
            it.setData(Qt.UserRole, c.uid)
            it.setIcon(self._icon(c))
            it.setSizeHint(QSize(250, 54))
            self.strip_list.addItem(it)
            if self.current and c.uid == self.current.uid:
                cur_item = it
        if cur_item is not None:
            self.strip_list.scrollToItem(cur_item, QAbstractItemView.PositionAtCenter)

    def _toggle_fs_program(self):
        rp = self.right_panel
        if rp.parent() is self.video:
            self._restore_prog_panel()
            return
        self._fs_prog_limits = (rp.minimumWidth(), rp.maximumWidth())
        rp.setParent(self.video)
        rp.setMinimumWidth(0)
        rp.setMaximumWidth(16777215)
        rp.setAttribute(Qt.WA_NativeWindow, True)
        W, H = self.video.width(), self.video.height()
        rp.setGeometry(W - 360, 96, 330, H - 96 - 260)
        rp.setMask(rounded_region(rp.width(), rp.height(), 12))
        rp.show()
        rp.raise_()
        self._highlight_epg(self.archive_program if self.archive_mode else None)
        cur, _ = self._now_and_next()
        if cur is not None:
            self._highlight_epg(cur)

    def _restore_prog_panel(self):
        rp = self.right_panel
        if rp.parent() is self.video:
            rp.clearMask()
            rp.setAttribute(Qt.WA_NativeWindow, False)
            lo, hi = getattr(self, "_fs_prog_limits", (260, 520))
            rp.setMinimumWidth(lo)
            rp.setMaximumWidth(hi)
            self.split.insertWidget(RIGHT, rp)
            self.split.setCollapsible(RIGHT, True)
            self.split.setStretchFactor(RIGHT, 0)
            rp.setVisible(not self._fs)

    def _show_overlays(self, on: bool):
        """Показать / спрятать панель управления и значки над видео (автоскрытие)."""
        self._ov_hidden = not on
        has_ch = self.current is not None
        ws = [self.bar] + ([self.ov_live] if has_ch else []) + \
            ([self.ov_q] if has_ch and self.ov_q.text() else [])
        if self._fs:
            ws += [self.ov_back, self.ov_info, self.ov_strip]
            if self.right_panel.parent() is self.video:
                ws.append(self.right_panel)
        elif has_ch and not self._pip:
            ws.append(self.ov_name)
        for w in ws:
            w.setVisible(on)
        if on:
            self._layout_overlays()

    def _poke_overlays(self):
        """Клавиша управления плеером: панель показать и спрятать снова через заданное время."""
        now = time.monotonic()
        self._idle = self._poked = now
        if self._ov_hidden and not self._pip:
            self._show_overlays(True)

    def _overlays_held(self, pos) -> bool:
        """Панель сейчас прятать нельзя: не идёт воспроизведение, открыто меню (аудио, качество…),
        тянут ползунок или курсор на самой панели / ленте каналов."""
        if self.current is None or self.player.state != "playing":
            return True
        if QApplication.activePopupWidget() is not None:
            return True
        if self.seek.isSliderDown() or self.vol.isSliderDown():
            return True
        for w in (self.bar, self.ov_strip):
            if QWidget.isVisible(w) and QWidget.geometry(w).contains(pos):
                return True
        return False

    def _cursor_over_video(self, pos) -> bool:
        if self.isMinimized() or not self.isVisible():
            return False
        tl = self.video.mapToGlobal(QPoint(0, 0))
        return QRect(tl, self.video.size()).contains(pos)

    def _mouse_poll(self):
        """Автоскрытие (Настройки → «Скрывать панель через»; «Не скрывать панель в окне» — только для окна).
        Полный экран: прячется, когда мышь не двигается дольше заданного; движение — показать.
        Окно: пока курсор над видео — видна всегда; ушёл с видео — прячется через заданное время."""
        pos = QCursor.pos()
        moved = pos != self._last_mouse
        self._last_mouse = pos
        if self._pip:
            return
        now = time.monotonic()
        limit = self.s["fs_hide_ms"] / 1000
        if moved:
            self._idle = now
        held = self._overlays_held(pos)
        if self._fs:
            if moved or held:
                if self._ov_hidden:
                    self._show_overlays(True)
            elif not self._ov_hidden and now - self._idle > limit:
                self._show_overlays(False)
            return
        if held or self.s["window_keep_bar"] or self._cursor_over_video(pos):
            self._away_since = None
            if self._ov_hidden:
                self._show_overlays(True)
            return
        if self._away_since is None:
            self._away_since = now
        if not self._ov_hidden and now - max(self._away_since, self._poked) > limit:
            self._show_overlays(False)

    def _native_frame(self):
        """Windows: системные стили окна (сворачивание щелчком по панели задач, анимации,
        тень, привязка к краям экрана) при своём заголовке. В полном экране — не трогаем."""
        if not getattr(self, "_fs", False) and self.isVisible():
            winframe.apply(self, "main", T.BORDER)

    def _arrow_channel(self, d: int):
        """← / → — предыдущий / следующий канал (и в окне, и в полноэкранном режиме)."""
        self.step_channel(d)
        self._poke_overlays()

    def _arrow_vertical(self, d: int):
        """↑ / ↓ — громкость ±5 %."""
        self.change_volume(-5 * d)
        self._poke_overlays()

    def _player_space(self, obj, e) -> bool:
        """Пробел — пауза / продолжить, где бы ни был фокус в окне (кнопка, список, пустое поле
        поиска) — в окне так же, как в полноэкранном режиме. Только при наборе в поиске — пробел."""
        if e.key() != Qt.Key_Space or e.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return False
        if not self._mine(obj):
            return False                                  # меню аккаунта, диалоги — свои правила
        if obj is self.search and self.search.text():
            return False                                  # набирают текст поиска
        if not e.isAutoRepeat():
            self.toggle_play()
            self._poke_overlays()
        return True

    def _player_backspace(self, obj, e) -> bool:
        """Backspace — предыдущий канал (кроме поля поиска: там он стирает текст)."""
        if e.key() != Qt.Key_Backspace or e.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.ShiftModifier):
            return False
        if not self._mine(obj) or obj is self.search:
            return False
        if e.isAutoRepeat():
            return True                                   # зажатая клавиша — один раз
        self.previous_channel()
        self._poke_overlays()
        return True

    def _mine(self, obj) -> bool:
        """Виджет этого окна — в том числе панелей над видео (они отдельные окна, см. FloatPanel)."""
        return isinstance(obj, QWidget) and obj.window() in (self, getattr(self, "bar", None),
                                                             getattr(self, "ov_strip", None))

    def _player_arrow(self, obj, e) -> bool:
        """Стрелки без модификаторов — управление плеером, где бы ни был фокус в окне:
        ← / → — канал, ↑ / ↓ — громкость. Исключение — идёт поиск (в поле есть текст): там ← / →
        двигают курсор, а ↑ / ↓ — переход между полем и найденным (см. _search_key)."""
        k = e.key()
        if k not in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down) or \
                e.modifiers() & (Qt.ShiftModifier | Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return False
        if not self._mine(obj) or e.isAutoRepeat() and k in (Qt.Key_Left, Qt.Key_Right):
            return False                                  # другое окно; зажатая ←/→ не листает каналы очередью
        if obj is self.chan_list and self.s["channel_view"] == "tiles" and not self._fs:
            return False                                  # фокус в плитках: стрелки ходят по сетке
        searching = bool(self.search.text().strip())
        if searching and obj is self.search:
            return False
        if searching and obj in (self.chan_list, self.hits) and k in (Qt.Key_Up, Qt.Key_Down):
            return False
        if k in (Qt.Key_Left, Qt.Key_Right):
            self._arrow_channel(-1 if k == Qt.Key_Left else 1)
        else:
            self._arrow_vertical(-1 if k == Qt.Key_Up else 1)
        return True

    def change_volume(self, delta: int):
        v = max(0, min(100, self.vol.value() + delta))
        self.vol.setValue(v)
        if self.s["audio_mute"] and delta > 0:
            self.toggle_mute()
        self.statusBar().showMessage(tr("Громкость: {v} %", v=v), 1500)
