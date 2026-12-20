"""Главное окно (логика): плейлисты, группы, каналы, плеер, телепрограмма, архив."""
from __future__ import annotations

import datetime as dt
import time

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QIcon, QKeySequence, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkDiskCache, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import QApplication, QListWidgetItem, QMainWindow, QMenu, QWidget

from . import APP_NAME, errlog, hls, i18n
from .models import Channel, Program
from .extepg import fill_gaps, longer_archive, prefer_russian
from .dialogs import SettingsDialog, ask_parental, error_text, esc, run_async, show_about
from .panels import LEFT, RIGHT
from .local import LocalProvider
from .player import backend_label
from .storage import Settings, config_dir
from .i18n import tr
from .timeline import (LIVE_MARGIN, ArchiveClock, fmt_clock, fmt_delta, now_ts, plan_seek, window_for)

ALL_GROUP = "__all__"
FAV_GROUP = "__fav__"
HISTORY_GROUP = "__history__"
HISTORY_LIMIT = 30
CHAN_PREFS_LIMIT = 2000          # каналов с запомненной громкостью/пропорциями


def local(t: dt.datetime) -> dt.datetime:
    return t.astimezone()


# =========================================================================== окно
class MainWindow(QMainWindow):
    """Логика главного окна: источник, плейлисты, каналы, программа, архив и перемотка, звук,
    дорожки. Вид (виджеты, меню, программа по дням, полный экран) — в ModernWindow (modern.py)."""

    RECONNECT_DELAYS = (2, 4, 8)          # паузы перед повторными попытками, с (3 попытки)
    STALL_SECONDS = 15                    # поток «играет», но кадр не двигается столько секунд — обрыв
    OPEN_TIMEOUT = 30                     # подключение/буферизация дольше — тоже обрыв

    def __init__(self, api: LocalProvider, settings: Settings, resume: dict | None = None):
        super().__init__()
        self.api, self.s = api, settings
        # окно пересоздано (смена языка): что вернуть — канал, позицию архива, категорию
        self._resume = resume or None
        self._loaded_once = False                 # первая загрузка (при запуске) берёт плейлист из кэша
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 760)
        self.playlists = []
        self.groups: dict[str, str] = {}   # id -> title (порядок как в плейлисте)
        self.channels: list[Channel] = []
        self.channel_items: dict[str, QListWidgetItem] = {}
        self.visible_channels: list[Channel] = []
        self.current: Channel | None = None
        self.unlocked = False          # родительский пароль введён в этой сессии
        self.archive_mode = False
        self.archive_clock: ArchiveClock | None = None
        self.archive_program: Program | None = None
        self._pending_seek: float | None = None
        self.epg_cache: dict[int, tuple[float, list[Program]]] = (resume or {}).get("epg_cache") or {}
        from .extepg import ExternalEpg
        self.ext_epg = ExternalEpg(settings)       # сторонний EPG: дополняет программу из плейлиста
        self._ext_gen = 0                          # растёт при каждой загрузке стороннего EPG
        if resume:
            self.unlocked = bool(resume.get("unlocked"))
        # переподключение при обрыве
        self._reconnect_left = len(self.RECONNECT_DELAYS)
        self._reconnecting = False
        self._reconnect_timer = QTimer(self)
        self._reconnect_timer.setSingleShot(True)
        self._reconnect_timer.timeout.connect(self._do_reconnect)
        self._last_pos, self._last_move = -1, time.monotonic()
        # качество HLS
        self._stream_token = 0
        self._variants: list = []                  # варианты качества текущего потока (hls.Variant)
        self._variant_cache: dict[str, tuple[float, list]] = {}
        self._variant_label = ""                   # выбранный вариант (для подписи)
        self._subs_uid: str | None = None          # канал, для которого применили запомненные субтитры
        self._live_paused_at: float | None = None  # эфир поставили на паузу в этот момент (unix)
        self._rate = 1.0                           # скорость архива
        self.icons: dict[str, QIcon] = {}
        self.icon_wait: dict[str, list[str]] = {}

        self.net = QNetworkAccessManager(self)
        cache = QNetworkDiskCache(self)
        cache.setCacheDirectory(str(config_dir() / "icons"))
        self.net.setCache(cache)

        self._build_ui()
        self._init_timers()
        self._panels_restored = False
        self._panels_saved_state = None
        self.split.panelsChanged.connect(self._save_panels)
        self._build_menu()
        self._audio_uid: str | None = None         # канал, для которого уже применили запомненную дорожку
        for w in (self.player.container, self.player.surface, self.player.placeholder):
            w.setContextMenuPolicy(Qt.CustomContextMenu)
            w.customContextMenuRequested.connect(lambda pos, w=w: self._video_menu(w.mapToGlobal(pos)))
        self.player.tracksChanged.connect(self._tracks_changed)
        self.player.outputChanged.connect(
            lambda name: self.statusBar().showMessage(tr("Звук переключён на: {name}", name=name), 4000))
        self.player.restartNeeded.connect(self._restart_for_output)
        self.player.error.connect(self._log_player_error)
        self._tracks_changed()
        self.player.set_volume(self.s["audio_volume"])
        self.player.set_normalize(self.s["normalize_volume"])
        self.player.set_mute(self.s["audio_mute"])
        self.player.buffer_ms = int(self.s["buffer_ms"])
        self._watchdog = QTimer(self)              # обрыв без ошибки: кадр перестал двигаться
        self._watchdog.setInterval(1000)
        self._watchdog.timeout.connect(self._watch_stream)
        self._watchdog.start()

        self.clock = QTimer(self)
        self.clock.setInterval(30_000)
        self.clock.timeout.connect(self._tick)
        self.clock.start()
        self.refresh_timer = QTimer(self)          # автообновление плейлиста (проверка раз в 5 минут)
        self.refresh_timer.setInterval(5 * 60_000)
        self.refresh_timer.timeout.connect(self._auto_refresh)
        self.refresh_timer.timeout.connect(lambda: self.ext_epg_reload() if self.ext_epg.needs_load() else None)
        self.refresh_timer.start()

        from .vlcupdate import VlcUpdater
        self.vlc_updater = VlcUpdater(self.s, self)        # встроенный VLC: загрузка и обновление в фоне
        from .ui_toast import Toast
        self.toast = Toast(self)                           # уведомление в углу окна
        self.vlc_updater.changed.connect(self._vlc_progress)
        self.vlc_updater.ready.connect(self._vlc_ready)
        self.vlc_updater.failed.connect(self._vlc_failed)
        self.vlc_updater.offer.connect(self._vlc_offer)
        QTimer.singleShot(15_000, self.vlc_updater.auto)
        from .appupdate import AppUpdater
        self.app_updater = AppUpdater(self.s, self)        # новая версия программы на GitHub
        self.app_updater.available.connect(self._update_offer)
        self.app_updater.progress.connect(self._update_progress)
        self.app_updater.downloaded.connect(self._update_ready)
        self.app_updater.failed.connect(self._update_failed)
        QTimer.singleShot(8_000, self.app_updater.check)

        if self.s["window_geometry"]:
            try:
                self.restoreGeometry(bytes.fromhex(self.s["window_geometry"]))
            except Exception:
                pass
        QTimer.singleShot(0, self.reload)

    # ------------------------------------------------------------------ перемотка с клавиатуры
    def _install_seek_keys(self, widget: QWidget):
        """Перемотка с клавиатуры: Shift+←/→ — 10 с, Ctrl+←/→ — 1 мин (← / → без Shift — каналы)."""
        widget.setFocusPolicy(Qt.StrongFocus)
        self.player.container.setFocusPolicy(Qt.ClickFocus)
        self.player.surface.setFocusPolicy(Qt.ClickFocus)
        for seq, sec in (("Shift+Left", -10), ("Shift+Right", 10), ("Ctrl+Left", -60), ("Ctrl+Right", 60)):
            a = QAction(widget)
            a.setShortcut(QKeySequence(seq))
            a.setShortcutContext(Qt.WindowShortcut)
            a.triggered.connect(lambda _=False, d=sec: self.seek_by(d))
            widget.addAction(a)

    def _init_timers(self):
        self._seek_timer = QTimer(self)        # копит нажатия кнопок/колеса в один запрос
        self._seek_timer.setSingleShot(True)
        self._seek_timer.setInterval(450)
        self._seek_timer.timeout.connect(self._apply_pending_seek)
        self._ui_timer = QTimer(self)
        self._ui_timer.setInterval(250)
        self._ui_timer.timeout.connect(self._ui_tick)
        self._ui_timer.start()

    def about(self):
        show_about(self, backend_label(self.player.backend_name))

    # ------------------------------------------------------------------ боковые панели
    def _panels_key(self) -> str:
        return "panels_modern"

    def _panels_frozen(self) -> bool:
        """Полный экран / «картинка в картинке»: панели временно скрыты, ширины не сохраняем."""
        return self.isFullScreen() or not self.left_panel.isVisibleTo(self) and \
            not self.right_panel.isVisibleTo(self)

    def showEvent(self, e):
        super().showEvent(e)
        if not self._panels_restored:
            self._panels_restored = True
            QTimer.singleShot(0, lambda: self.split.restore(self.s[self._panels_key()]))

    def _save_panels(self):
        if self._panels_restored and not self._panels_frozen():
            self.s[self._panels_key()] = self.split.save()

    def _hide_panels_temporarily(self):
        """Перед полным экраном и т.п.: запомнить ширины, чтобы вернуть их как были."""
        if self._panels_saved_state is None:
            self._panels_saved_state = self.split.sizes()

    def _restore_panels_after(self):
        """Вернуть ширины после полного экрана и т.п. Окно возвращается к обычному размеру
        не мгновенно, поэтому ширины применяются ещё и при каждом изменении размера окна
        в течение полутора секунд."""
        sizes, self._panels_saved_state = self._panels_saved_state, None
        if sizes:
            self._panel_target = (sizes[LEFT], sizes[RIGHT], time.monotonic() + 1.5)
            for ms in (0, 120, 350):
                QTimer.singleShot(ms, self._apply_panel_target)

    def _apply_panel_target(self):
        t = getattr(self, "_panel_target", None)
        if not t:
            return
        if time.monotonic() > t[2]:
            self._panel_target = None
            return
        if not self._panels_frozen():
            self.split._apply(t[0], t[1])

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if getattr(self, "_panel_target", None):
            QTimer.singleShot(0, self._apply_panel_target)

    def toggle_left_panel(self):
        if not self._panels_frozen():
            self.split.toggle(LEFT)

    def toggle_right_panel(self):
        if not self._panels_frozen():
            self.split.toggle(RIGHT)

    def reset_panels(self):
        self.split.reset_all()
        self.s[self._panels_key()] = self.split.save()

    def _update_panel_actions(self):
        self.act_left.setText((tr("Показать каналы") if self.split.is_collapsed(LEFT) else tr("Скрыть каналы"))
                              + "\tCtrl+[")
        self.act_right.setText((tr("Показать программу") if self.split.is_collapsed(RIGHT) else tr("Скрыть программу"))
                               + "\tCtrl+]")

    # ------------------------------------------------------------------ клавиши
    def _register_shortcuts(self):
        # Ctrl+[ / Ctrl+] — и в русской раскладке (там на этих клавишах «Х» и «Ъ»)
        for seqs, fn in ((("Ctrl+[", "Ctrl+Х"), self.toggle_left_panel),
                         (("Ctrl+]", "Ctrl+Ъ"), self.toggle_right_panel)):
            a = QAction(self)
            a.setShortcuts([QKeySequence(x) for x in seqs])
            a.setShortcutContext(Qt.WindowShortcut)
            a.triggered.connect(fn)
            self.addAction(a)
        # Пробел — пауза/продолжить — обрабатывает окно само (ModernWindow._player_key), где бы ни был фокус
        for seq, fn in (("F", self.toggle_fullscreen),
                        ("Escape", self.exit_fullscreen), ("M", self.toggle_mute),
                        ("PgUp", lambda: self.step_channel(-1)), ("PgDown", lambda: self.step_channel(1)),
                        ("Ctrl+Up", lambda: self.vol.setValue(self.vol.value() + 5)),
                        ("Ctrl+Down", lambda: self.vol.setValue(self.vol.value() - 5)),
                        ("Ctrl+F", lambda: (self.search.setFocus(), self.search.selectAll())),
                        ("Ctrl+D", self.toggle_favorite_current), ("A", self.cycle_audio_track), ("C", self.cycle_subtitles),
                        ("I", self.show_stream_info),
                        ("Alt+Left", lambda: self.seek_by(-30)), ("Alt+Right", lambda: self.seek_by(30)),
                        ("Alt+Shift+Left", lambda: self.seek_by(-300)),
                        ("Alt+Shift+Right", lambda: self.seek_by(300))):
            a = QAction(self)
            a.setShortcut(QKeySequence(seq))
            a.setShortcutContext(Qt.WindowShortcut)
            a.triggered.connect(fn)
            self.addAction(a)

    def _update_account_label(self):
        self.acc_label.setText(tr("Плейлист: {name}", name=self.api.title()))

    # ------------------------------------------------------------------ данные
    def _api_fail(self, e: Exception, retry=None):
        self.left_status.setText(f"<span style='color:#c0392b'>{esc(error_text(e))}</span>")
        if not self.channels:
            self.no_pl_box.setVisible(True)            # плейлист не открылся — предложить другой источник

    def _auto_refresh(self):
        """Плейлист заново, если с прошлой загрузки прошёл выбранный интервал
        (сон компьютера тоже учитывается: сравнивается реальное время)."""
        if time.time() - int(self.s["last_refresh"]) >= self.s.refresh_interval():
            self.reload(silent=True)

    def reload(self, silent: bool = False):
        """Загрузить плейлист и каналы. silent — фоновое автообновление: текущий канал
        продолжает играть, выбранная категория и поиск сохраняются."""
        self._silent_reload = silent
        # при запуске — сохранённая копия (если свежая), дальше (F5, автообновление) — скачать заново
        self.api.request_refresh(self._loaded_once)
        self._loaded_once = True
        if not silent:
            self.left_status.setText(tr("Загрузка плейлистов…"))

        api = self.api

        def job():
            return api.get_playlists(), api.get_groups()

        def ok(res):
            if api is not self.api:
                return                                   # пока грузилось, сменили источник
            pls, groups = res
            self.s["last_refresh"] = int(time.time())
            self.playlists = pls
            self.groups = {str(g.id): g.title for g in groups}
            self.playlist_box.blockSignals(True)
            self.playlist_box.clear()
            for p in pls:
                self.playlist_box.addItem(p.name)
            self.playlist_box.blockSignals(False)
            self.playlist_box.setEnabled(bool(pls))
            self.no_pl_box.setVisible(not pls)
            self._update_account_label()
            if not pls:
                self.channels = []
                self._fill_groups()
                return
            last = str(self.s["source"].get("id"))
            idx = next((i for i, p in enumerate(pls) if str(p.id) == last), 0)
            self.playlist_box.setCurrentIndex(idx)
            self._playlist_changed()

        def fail(e):
            if api is not self.api:
                return
            if silent:
                return                               # фоновое обновление не удалось — попробуем позже
            self._api_fail(e, self.reload)

        run_async(job, ok, fail)

    def current_playlist(self):
        i = self.playlist_box.currentIndex()
        return self.playlists[i] if 0 <= i < len(self.playlists) else None

    def _playlist_changed(self, *_):
        pl = self.current_playlist()
        if not pl:
            return
        self.s["source"] = {"type": "m3u", "id": pl.id}
        if not getattr(self, "_silent_reload", False):
            self.left_status.setText(tr("Загрузка каналов «{name}»…", name=esc(pl.name)))
        self._pl_request = getattr(self, "_pl_request", 0) + 1
        req = self._pl_request

        def ok(chs):
            if req != self._pl_request or self.current_playlist() is not pl:
                return  # пока грузилось, выбрали другой плейлист
            self.channels = chs
            self.ext_epg.assign(chs)                 # сторонний EPG: номера каналов без EPG
            if self.ext_epg.needs_load():
                QTimer.singleShot(0, self.ext_epg_reload)
            self._silent_reload = False
            self.no_pl_box.setVisible(False)
            self.left_status.setText("")             # число каналов — в шапке списка (без дубля внизу)
            self._local_loaded(pl)
            if self.current is not None:             # после обновления — актуальная запись канала
                self.current = next((c for c in chs if c.uid == self.current.uid), self.current)
            self._fill_groups()
            if self._resume and self.current is None:
                self._apply_resume(chs)
            elif self.s["open_startup"] and self.current is None and self.s["last_channel"]:
                ch = next((c for c in chs if c.uid == self.s["last_channel"]), None)
                if ch and not self._is_locked(ch):
                    self.play_channel(ch)

        api = self.api
        force = api.take_refresh()
        run_async(lambda: api.get_channels(pl, force=force), ok,
                  lambda e: None if api is not self.api else self._api_fail(e, self._playlist_changed))

    def _is_locked(self, ch: Channel) -> bool:
        return (ch.adult or ch.uid in self.s["private"]) and not self.unlocked

    def _allowed(self, ch: Channel) -> bool:
        return not ch.adult or self.s["show_adult"]

    def _fill_groups(self):
        prev = self.group_box.currentData() or (self._resume or {}).get("group") \
            or (self.s["last_group"] if self.s["restore_group"] else None)
        present: dict[str, str] = {}
        for c in self.channels:
            if self._allowed(c):
                gid = str(c.group_id)
                present.setdefault(gid, self.groups.get(gid) or getattr(c, "group_title", "")
                                   or tr("Группа {id}", id=gid))
        self.group_box.blockSignals(True)
        self.group_box.clear()
        self.group_box.addItem(tr("Все каналы"), ALL_GROUP)
        for gid, title, _n in self.ordered_groups(present):
            if gid in self.hidden_groups() and gid != FAV_GROUP:
                continue                        # скрытая категория: её каналы — во «Все» и в поиске
            self.group_box.addItem(title, gid)
        self.group_box.addItem(tr("🕘 Недавние"), HISTORY_GROUP)
        i = self.group_box.findData(prev)
        self.group_box.setCurrentIndex(i if i >= 0 else 0)
        self.group_box.blockSignals(False)
        self._fill_channels()

    # ------------------------------------------------------------------ порядок категорий и каналов
    def hidden_groups(self) -> set[str]:
        return set(self.s["cat_hidden"])

    def ordered_groups(self, present: dict[str, str] | None = None,
                       mode: str | None = None) -> list[tuple[str, str, int]]:
        """Категории (и «★ Избранное») в выбранном порядке: [(id, название, число каналов)].
        present — {id: название} категорий с каналами (None — посчитать); mode — другая сортировка."""
        from .sorting import sort_categories
        counts: dict[str, int] = {}
        titles: dict[str, str] = {}
        for c in self.channels:
            if self._allowed(c):
                gid = str(c.group_id)
                counts[gid] = counts.get(gid, 0) + 1
                titles.setdefault(gid, self.groups.get(gid) or getattr(c, "group_title", "")
                                  or tr("Группа {id}", id=gid))
        if present is not None:
            titles = {g: present[g] for g in present}
        site = [g for g in self.groups if g in titles] + [g for g in titles if g not in self.groups]
        favs = set(self.s["favorites"])
        nfav = sum(1 for c in self.channels if c.uid in favs and self._allowed(c))
        groups = [(FAV_GROUP, tr("★ Избранное"), nfav)] + [(g, titles[g], counts.get(g, 0)) for g in site]
        return sort_categories(groups, mode or self.s["cat_sort"], order=self.s["cat_order"],
                               recent=self.s["cat_recent"], pinned=(FAV_GROUP,))

    def _order_scope(self, gid=None) -> str:
        """Ключ ручного порядка каналов: id категории; «Все» и поиск — ALL_GROUP."""
        gid = self.group_box.currentData() if gid is None else gid
        if self.search.text().strip() or gid in (None, HISTORY_GROUP):
            return ALL_GROUP
        return str(gid)

    def _sort_channels(self, res: list[Channel], gid) -> list[Channel]:
        from .sorting import sort_channels
        mode = self.s["chan_sort"]
        if gid == HISTORY_GROUP:
            return res                          # «Недавние» — всегда по времени просмотра
        if gid == FAV_GROUP and mode in ("site", "manual"):
            return res                          # «Избранное» — в порядке, который задал пользователь
        order = self.s["chan_order"].get(self._order_scope(gid), []) if mode == "manual" else None
        return sort_channels(res, mode, order=order, favorites=self.s["favorites"],
                             history=self.s["history"], counts=self.s["watch_counts"])

    def _note_group_opened(self, gid) -> None:
        """Для сортировки «Недавно открытые»: когда открывали категорию."""
        if not gid or gid in (ALL_GROUP, HISTORY_GROUP) or gid == getattr(self, "_opened_gid", None):
            return
        self._opened_gid = gid
        rec = {k: v for k, v in self.s["cat_recent"].items() if k != gid}
        rec[gid] = time.time()
        self.s.data["cat_recent"] = dict(list(rec.items())[-2000:])

    def _matches(self, c: Channel, q: str) -> bool:
        return q in c.name.lower()

    def _filtered_channels(self) -> list[Channel]:
        gid = self.group_box.currentData()
        if gid and gid != HISTORY_GROUP:
            self.s.data["last_group"] = gid
        self._note_group_opened(gid)
        q = self.search.text().strip().lower()
        favs = set(self.s["favorites"])
        if q:
            gid = ALL_GROUP                    # поиск — всегда по всем каналам, а не по выбранной категории
        if gid == HISTORY_GROUP:
            order = {u: i for i, u in enumerate(self.s["history"])}
            pool = sorted((c for c in self.channels if c.uid in order), key=lambda c: order[c.uid])
        elif gid == FAV_GROUP:                 # избранное — в порядке, который задал пользователь
            order = {u: i for i, u in enumerate(self.s["favorites"])}
            pool = sorted((c for c in self.channels if c.uid in order), key=lambda c: order[c.uid])
        else:
            pool = self.channels
        res = []
        for c in pool:
            if not self._allowed(c):
                continue
            if gid == FAV_GROUP and c.uid not in favs:
                continue
            if gid not in (ALL_GROUP, FAV_GROUP, HISTORY_GROUP, None) and str(c.group_id) != gid:
                continue
            if q and not self._matches(c, q):
                continue
            res.append(c)
        return self._sort_channels(res, gid)

    def _fill_channels(self, *_):
        favs = set(self.s["favorites"])
        res = self._filtered_channels()
        self.visible_channels = res
        self.chan_list.clear()
        self.channel_items = {}
        privs = set(self.s["private"])
        for n, c in enumerate(res, 1):
            mark = ("★ " if c.uid in favs else "") + ("🔒 " if (c.adult or c.uid in privs) else "")
            it = QListWidgetItem(f"{n}. {mark}{c.name}")
            it.setData(Qt.UserRole, c.uid)
            it.setIcon(self._icon(c))
            if self.current and c.uid == self.current.uid:
                f = it.font()
                f.setBold(True)
                it.setFont(f)
            self.chan_list.addItem(it)
            self.channel_items[c.uid] = it

    # ------------------------------------------------------------------ иконки
    ICON_PX = 144              # логотип хранится уменьшенным: самый большой — 100 px на крупной плитке

    def _icon(self, c: Channel) -> QIcon:
        """Логотип канала, если уже загружен; иначе пустой значок. Загрузка — только для видимых
        строк (request_icon из отрисовки списка), а не для всей категории сразу."""
        return self.icons.get(c.pict, QIcon()) if c.pict else QIcon()

    def request_icon(self, c: Channel) -> None:
        """Загрузить логотип канала (если ещё нет). Скачивание — асинхронно (QNetworkAccessManager
        с дисковым кэшем), разбор картинки и уменьшение — в фоновом потоке; в главном потоке —
        только готовая маленькая картинка."""
        url = c.pict
        if not url or url in self.icons:
            return
        waiting = self.icon_wait.setdefault(url, [])
        if c.uid in waiting:
            return
        waiting.append(c.uid)
        if len(waiting) == 1:
            req = QNetworkRequest(QUrl(url))
            req.setAttribute(QNetworkRequest.CacheLoadControlAttribute, QNetworkRequest.PreferCache)
            reply = self.net.get(req)
            reply.finished.connect(lambda r=reply, u=url: self._icon_done(r, u))

    @classmethod
    def _decode_icon(cls, data: bytes):
        """В фоновом потоке: байты → QImage, уменьшенная до ICON_PX (QImage можно вне главного потока)."""
        from PySide6.QtGui import QImage
        img = QImage.fromData(data)
        if img.isNull():
            return None
        if img.width() > cls.ICON_PX or img.height() > cls.ICON_PX:
            img = img.scaled(cls.ICON_PX, cls.ICON_PX, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return img

    def _icon_done(self, reply: QNetworkReply, url: str):
        data = bytes(reply.readAll()) if reply.error() == QNetworkReply.NoError else b""
        reply.deleteLater()
        if not data:
            self._icon_ready(url, QIcon())
            return
        run_async(lambda: self._decode_icon(data),
                  lambda img, u=url: self._icon_ready(u, QIcon(QPixmap.fromImage(img)) if img is not None else QIcon()),
                  lambda _e, u=url: self._icon_ready(u, QIcon()))

    def _icon_ready(self, url: str, icon: QIcon):
        self.icons[url] = icon
        uids = self.icon_wait.pop(url, [])
        for uid in uids:
            it = self.channel_items.get(uid)
            if it is not None:
                it.setIcon(icon)
        self._icons_arrived(uids, icon)

    def _icons_arrived(self, uids: list, icon: QIcon) -> None:
        """Для окна: логотип загружен (лента каналов полноэкранного режима и т.п.)."""

    # ------------------------------------------------------------------ каналы
    def _channel_by_uid(self, uid):
        return next((c for c in self.channels if c.uid == uid), None)

    def _channel_activated(self, item: QListWidgetItem):
        ch = self._channel_by_uid(item.data(Qt.UserRole))
        if ch and (not self.current or ch.uid != self.current.uid or self.archive_mode
                   or self.player.state in ("idle", "error", "ended")):
            self.play_channel(ch)

    def play_channel(self, ch: Channel, archive_start: int | None = None, program: Program | None = None):
        if self._is_locked(ch):
            if not ask_parental(self.s, self):
                return
            self.unlocked = True
        days = getattr(ch, "archive_days", 0)
        if archive_start is not None and days:
            earliest = int(time.time()) - days * 86400 + 60
            if archive_start < earliest:              # глубже архива провайдера — с самого раннего доступного
                self.statusBar().showMessage(tr("Архив этого канала — только за последние {n} дн.", n=days), 5000)
                archive_start = earliest
                program = None
        prev_uid = self.current.uid if self.current else None
        if prev_uid and prev_uid != ch.uid:
            self._prev_uid = prev_uid                   # для Backspace — «предыдущий канал»
        self.current = ch
        self.archive_mode = archive_start is not None
        self._pending_seek = None
        if self.archive_mode:
            archive_start = int(archive_start)
            self.archive_clock = ArchiveClock(archive_start)
            if program is None or not (program.start_ts <= archive_start < program.stop_ts):
                _, _, program = window_for(archive_start, self._programs())
        else:
            self.archive_clock = None
        url = ch.archive_url(archive_start) if self.archive_mode else ch.href
        self._live_paused_at = None
        if hasattr(self, "_slow_watch"):
            self._slow_watch("opening")                  # новый поток — подсказка «медленно» с нуля
        self._pause_point = None
        if not self.archive_mode:
            self._rate = 1.0
        if not self._reconnecting:                    # выбор пользователя — попытки переподключения заново
            self._reconnect_timer.stop()
            self._reconnect_left = len(self.RECONNECT_DELAYS)
        self._audio_uid = None
        self._subs_uid = None
        self._start_stream(url)
        self.player.set_rate(self._rate)              # архив: скорость сохраняется при перемотке
        self._update_speed_button()
        self._apply_channel_prefs(ch)
        self.player.set_aspect(self.ratio_box.currentData())
        self.s.data["history"] = ([ch.uid] + [u for u in self.s["history"] if u != ch.uid])[:HISTORY_LIMIT]
        if prev_uid != ch.uid:                         # перемотка/переподключение — не новый просмотр
            from .sorting import count_watch
            count_watch(self.s.data, ch.uid)
        self.s["last_channel"] = ch.uid
        self.setWindowTitle(f"{ch.name} — {APP_NAME}")
        for uid in (prev_uid, ch.uid):
            it = self.channel_items.get(uid) if uid else None
            if it:
                f = it.font()
                f.setBold(uid == ch.uid)
                it.setFont(f)
        if ch.uid in self.channel_items:
            self.chan_list.setCurrentItem(self.channel_items[ch.uid])
        self.archive_program = program
        if prev_uid != ch.uid:
            self.load_epg(ch)
        else:
            self._update_now()
            self._highlight_epg(program)

    def step_channel(self, d: int):
        lst = self.visible_channels
        if not lst:
            return
        if self.current and self.current in lst:
            i = (lst.index(self.current) + d) % len(lst)
        else:
            i = 0
        self.play_channel(lst[i])

    def previous_channel(self):
        """Backspace: вернуться на канал, который смотрели до текущего (повтор — снова обратно)."""
        uid = getattr(self, "_prev_uid", None)
        ch = self._channel_by_uid(uid) if uid else None
        if ch is None:
            self.statusBar().showMessage(tr("Предыдущего канала нет"), 2500)
            return
        self.play_channel(ch)
        if self.current is ch:
            self.statusBar().showMessage(tr("Предыдущий канал: {name}", name=ch.name), 2500)

    def go_live(self):
        if self.current:
            self.play_channel(self.current)

    def start_over(self):
        """«⏮ Сначала»: передача, что сейчас на экране (в эфире или в архиве), — с её начала из архива."""
        ch = self.current
        if not ch:
            return
        if not ch.have_archive:
            self.statusBar().showMessage(tr("Перемотка недоступна: у этого плейлиста нет архива"), 4000)
            return
        p = self.archive_program if self.archive_mode else None
        if p is None:
            _, _, p = window_for(self.current_position(), self._programs())
        if p is None:
            self.statusBar().showMessage(tr("Нет программы передач — начало передачи неизвестно"), 4000)
            return
        self.play_channel(ch, archive_start=p.start_ts, program=p)
        self.statusBar().showMessage(tr("С начала: {title}", title=p.title), 3000)

    def _channel_menu(self, pos):
        it = self.chan_list.itemAt(pos)
        if not it:
            return
        ch = self._channel_by_uid(it.data(Qt.UserRole))
        if not ch:
            return
        m = QMenu(self)
        fav = ch.uid in self.s["favorites"]
        priv = ch.uid in self.s["private"]
        m.addAction(tr("Смотреть"), lambda: self.play_channel(ch))
        m.addAction(tr("Убрать из избранного") if fav else tr("В избранное"),
                    lambda: (self.s.toggle_in("favorites", ch.uid), self._fill_channels()))
        if not ch.adult:
            m.addAction(tr("Снять родительский пароль") if priv else tr("Закрыть родительским паролем"),
                        lambda: self._toggle_private(ch))
        if ch.href:
            m.addAction(tr("Копировать ссылку на поток"),
                        lambda: QApplication.clipboard().setText(ch.href))
        if hasattr(self, "move_selected_channels"):
            from .ui_sorting import MOVE_LABELS
            m.addSeparator()
            if not it.isSelected():
                self.chan_list.setCurrentItem(it)
            mv = m.addMenu(tr("Переместить выбранные"))
            can = self._can_move()
            for where, text, keys in MOVE_LABELS:
                a = mv.addAction(tr(text), lambda w=where: self.move_selected_channels(w))
                a.setShortcut(QKeySequence(keys))
                a.setEnabled(can)
            self.fill_sort_menu(m.addMenu(tr("Порядок каналов и категорий")))
        if self.ext_epg.enabled():
            from .ui_extepg import pick_channel
            from .extepg import key_of
            m.addSeparator()
            m.addAction(tr("Программа из стороннего EPG…"),
                        lambda: pick_channel(self, self, key_of(ch.name), ch.name))
        m.exec(self.chan_list.mapToGlobal(pos))

    def _toggle_private(self, ch: Channel):
        if ch.uid in self.s["private"] and not ask_parental(self.s, self):
            return
        if ch.uid not in self.s["private"] and not self.s.has_parental() and not ask_parental(self.s, self):
            return
        self.s.toggle_in("private", ch.uid)
        self._fill_channels()

    def toggle_favorite_current(self):
        if self.current:
            on = self.s.toggle_in("favorites", self.current.uid)
            self.statusBar().showMessage((tr("Добавлено в избранное: ") if on else tr("Удалено из избранного: "))
                                         + self.current.name, 3000)
            self._fill_channels()

    # ------------------------------------------------------------------ EPG
    def load_epg(self, ch: Channel):
        self._epg_begin(ch)
        if not ch.epg_id:
            self._epg_message(tr("Нет телепрограммы для этого канала"))
            self._update_now()
            return
        cached = self.epg_cache.get(ch.epg_id)
        if cached and time.time() - cached[0] < 600:
            self._show_epg(ch, cached[1])
            return
        self._epg_message(tr("Загрузка программы…"))
        fwd, back = int(self.s["epg_days_forward"]), int(self.s["epg_days_back"])

        gen = self._ext_gen

        def ok(progs):
            if gen != self._ext_gen:
                return       # запрошено до загрузки стороннего EPG — уже запрошено заново (_ext_epg_applied)
            self.epg_cache[ch.epg_id] = (time.time(), progs)
            # сравнение по uid: автообновление плейлиста заменяет записи каналов новыми — панель
            # не должна навсегда остаться на «Загрузка программы…»
            if self.current is not None and self.current.uid == ch.uid:
                self._show_epg(self.current, progs)

        run_async(lambda: self.epg_fetch(ch.epg_id, fwd, back), ok,
                  lambda e: self._epg_message(error_text(e)))

    def epg_fetch(self, epg_id: int, fwd: int, back: int) -> list[Program]:
        """Программа канала (вызывается в фоновом потоке). Главная — из плейлиста (его XMLTV); если там пусто,
        одни заглушки или ошибка — запасной сторонний EPG (Настройки → «Сторонний EPG»)."""
        ext = self.ext_epg
        if ext.is_synthetic(epg_id):                   # канал без EPG в плейлисте
            progs = ext.get(epg_id, fwd, back)
            if progs is not None:
                ext.used.add(epg_id)
            return progs or []
        try:
            progs = self.api.get_epg(epg_id, fwd, back)
        except Exception:
            alt = ext.get(epg_id, fwd, back) if ext.enabled() else None
            if alt:
                ext.used.add(epg_id)
                return alt
            raise
        alt = ext.get(epg_id, fwd, back) if ext.enabled() else None
        if alt and progs and (self.s["epg_primary"] == "ext" or longer_archive(alt, progs, back)
                              or (self.s["epg_prefer_ru"] and prefer_russian(alt, progs))):
            # главный EPG — сторонний, у стороннего архив длиннее (передачи дальше в прошлое) или
            # встроенная программа не на русском, а сторонняя на русском — канал берёт сторонний,
            # дыры заполняются программой плейлиста
            ext.used.add(epg_id)
            return fill_gaps(alt, progs)
        if alt and not self._covers_now(progs):
            # у плейлиста пусто или программа оборвалась (например, кончается сегодня в 03:30, а
            # сейчас ничего не идёт): если в стороннем EPG на сейчас передача есть — дыры заполняются
            # им, а прошедшие передачи плейлиста остаются (по ним работает архив)
            if not progs or self._covers_now(alt):
                ext.used.add(epg_id)
                return fill_gaps(progs, alt)
        ext.used.discard(epg_id)
        return progs

    @staticmethod
    def _covers_now(progs) -> bool:
        now = time.time()
        return any(p.start_ts <= now < p.stop_ts for p in progs or ())

    def ext_epg_reload(self, force: bool = False):
        """Загрузить сторонний EPG заново (в фоне); по окончании — обновить программу на экране."""
        ext = self.ext_epg
        if ext.busy:
            self._ext_epg_again = True
            return
        if not ext.enabled():
            ext.clear()
            self._ext_epg_applied()
            return
        ext.busy = True
        # источник добавлен или снова включён: каналам без EPG в плейлисте — их номера (без перезагрузки плейлиста)
        ext.assign(self.channels)
        fwd, back = int(self.s["epg_days_forward"]), int(self.s["epg_days_back"])
        if not ext.loaded_at and not force and not getattr(self, "_ext_snapshot_tried", False):
            # запуск: сначала сохранённый результат (секунда), разбор файла — только если нужен
            self._ext_snapshot_tried = True

            def snap_done(*_):
                ext.busy = False
                self._ext_epg_applied()
                if ext.needs_load():
                    self.ext_epg_reload()

            run_async(ext.load_snapshot, snap_done, snap_done)
            return

        def done(*_):
            ext.busy = False
            if getattr(self, "_ext_epg_again", False):
                self._ext_epg_again = False
                self.ext_epg_reload(force)
                return
            self._ext_epg_applied()

        run_async(lambda: ext.load(force=force, back=back + 1, fwd=fwd + 1), done, done)

    def epg_rules_changed(self):
        """Сменили «Главный EPG» / выбор по языку: вся программа — заново по новым правилам."""
        self._ext_gen += 1
        for cache in (self.epg_cache, getattr(self, "_now_cache", {})):
            cache.clear()
        self.ext_epg.used.clear()
        if self.current is not None and self.current.epg_id:
            self.load_epg(self.current)
        self.chan_list.viewport().update()

    def _ext_epg_applied(self):
        """Сторонний EPG загружен (или отключён): пустую программу каналов — запросить заново."""
        ext = self.ext_epg
        self._ext_gen += 1           # ответы, запрошенные раньше, в кэш не попадут (там нет стороннего EPG)
        for cache in (self.epg_cache, getattr(self, "_now_cache", {})):
            # пусто, устарело (на сейчас ничего — например, запрошено до загрузки стороннего EPG
            # при «Открывать последний канал») или уже было из стороннего — запросить заново
            for eid in [e for e, v in cache.items()
                        if not self._covers_now(v[1]) or ext.is_synthetic(e) or e in ext.used]:
                cache.pop(eid, None)
        ext.used.clear()
        if self.current is not None and self.current.epg_id:
            self.load_epg(self.current)
        self.chan_list.viewport().update()

    def _programs(self) -> list[Program]:
        if not self.current or not self.current.epg_id:
            return []
        c = self.epg_cache.get(self.current.epg_id)
        return c[1] if c else []

    # ------------------------------------------------------------------ перемотка
    def _can_seek(self) -> bool:
        return bool(self.current and self.current.have_archive)

    def current_position(self) -> float:
        """Абсолютное время кадра на экране (unix)."""
        if self.archive_mode and self.archive_clock:
            return self.archive_clock.position()
        if self._live_paused_at is not None and self.player.state == "paused":
            return float(self._live_paused_at)          # эфир на паузе — кадр в момент паузы
        return float(now_ts())

    def seek_by(self, delta: int):
        """Шаг назад/вперёд. Несколько быстрых нажатий складываются в один запрос."""
        if not self.current:
            return
        if not self._can_seek():
            self.statusBar().showMessage(tr("Перемотка недоступна: у этого плейлиста нет архива"), 4000)
            return
        base = self._pending_seek if self._pending_seek is not None else self.current_position()
        target = min(base + delta, now_ts())
        self._pending_seek = target
        self._seek_preview(target)
        self._seek_timer.start()

    def _apply_pending_seek(self):
        if self._pending_seek is not None:
            t, self._pending_seek = self._pending_seek, None
            self.seek_to(t, back=t < self.current_position())

    def seek_to(self, target: float, back: bool = False):
        """Перейти к абсолютному моменту target (unix): в эфир, внутри потока или переоткрыть с utc."""
        ch = self.current
        if not ch:
            return
        if not self._can_seek():
            self.statusBar().showMessage(tr("Перемотка недоступна: у этого плейлиста нет архива"), 4000)
            return
        self._seek_timer.stop()
        self._pending_seek = None
        base = self.archive_clock.base_ts if (self.archive_mode and self.archive_clock) else None
        plan = plan_seek(target, base_ts=base, seekable=self.player.is_seekable(),
                         length_ms=self.player.length_ms(), back=back)
        if plan.action == "live":
            if self.archive_mode:
                self.go_live()
            self.statusBar().showMessage(tr("Прямой эфир"), 2500)
            return
        _, _, prog = window_for(plan.target, self._programs())
        if plan.action == "native":
            self.player.set_position_ms(plan.native_ms)
            self.archive_clock.tick(0, False, plan.native_ms or 1)
            self.archive_program = prog
        else:
            self.play_channel(ch, archive_start=plan.target, program=prog)
        self.statusBar().showMessage(
            tr("Архив с {time}  ({delta} от эфира)", time=f"{dt.datetime.fromtimestamp(plan.target):%d.%m %H:%M:%S}",
               delta=fmt_delta(plan.target - now_ts())), 3000)
        self._ui_tick()

    @staticmethod
    def _stamp(ts: float) -> str:
        d = dt.datetime.fromtimestamp(int(ts))
        return fmt_clock(ts) if d.date() == dt.date.today() else d.strftime("%d.%m %H:%M:%S")

    def _ui_tick(self):
        """4 раза в секунду: позиция архива, окно таймлайна, подписи."""
        ch = self.current
        active = ch is not None and self.player.state not in ("idle",)
        can = active and self._can_seek()
        self.seek.setEnabled(bool(can))
        for b in self.seek_buttons:
            b.setEnabled(bool(can))
        if not active:
            self.pos_label.setText("--:--:--")
            self.end_label.setText("--:--:--")
            self.seek.show_position(self.seek.win_start)
            return
        now = now_ts()
        if self.archive_mode and self.archive_clock:
            self.archive_clock.tick(0.25 * self._rate, self.player.state == "playing", self.player.position_ms())
            pos = min(self.archive_clock.position(), now)
            p = self.archive_program
            if p is None or not (p.start_ts <= pos < p.stop_ts):
                start, stop, p = window_for(pos, self._programs(), now)
                if p is not self.archive_program:
                    self.archive_program = p
                    self._update_now()
                    self._highlight_epg(p)
            else:
                start, stop = p.start_ts, p.stop_ts
            right = self._stamp(stop)
            behind = fmt_delta(pos - now)
            self.end_label.setToolTip(tr("Отставание от эфира: {delta}", delta=behind))
        else:
            pos = now
            start, stop, _ = window_for(now, self._programs(), now)
            if stop <= now:
                stop = now
            right = fmt_clock(stop)
            self.end_label.setToolTip("")
        self.seek.set_window(start, stop, now)
        self.seek.show_position(pos)
        if self._pending_seek is None and not self.seek.dragging:
            self.pos_label.setStyleSheet("")
            self.pos_label.setText(self._stamp(pos) if self.archive_mode else "● LIVE")
        self.end_label.setText(right)

    def _tick(self):
        self._update_now()

    # ------------------------------------------------------------------ аудиодорожки
    def _make_audio_menu(self, parent) -> QMenu:
        m = QMenu(parent)
        m.aboutToShow.connect(lambda: self._fill_audio_menu(m))
        return m

    def _fill_audio_menu(self, m: QMenu):
        m.clear()
        tracks = self.player.audio_tracks()
        cur = self.player.current_audio_track()
        if not tracks:
            a = m.addAction(tr("Нет аудиодорожек"))
            a.setEnabled(False)
            return
        for tid, name in tracks:
            a = m.addAction(name)
            a.setCheckable(True)
            a.setChecked(tid == cur)
            a.triggered.connect(lambda _=False, t=tid: self.choose_audio_track(t))

    def _video_menu(self, gpos):
        """Правый щелчок по видео: аудиодорожка, пропорции, полный экран."""
        m = QMenu(self)
        am = m.addMenu(tr("Аудиодорожка"))
        self._fill_audio_menu(am)
        sm = m.addMenu(tr("Субтитры"))
        self._fill_subtitle_menu(sm)
        spm = m.addMenu(tr("Скорость"))
        self._fill_speed_menu(spm)
        qm = m.addMenu(tr("Качество видео"))
        self._fill_quality_menu(qm)
        rm = m.addMenu(tr("Пропорции видео"))
        for i in range(self.ratio_box.count()):
            a = rm.addAction(self.ratio_box.itemText(i))
            a.setCheckable(True)
            a.setChecked(i == self.ratio_box.currentIndex())
            a.triggered.connect(lambda _=False, i=i: self.ratio_box.setCurrentIndex(i))
        m.addSeparator()
        m.addAction(tr("Информация о потоке (I)"), self.show_stream_info)
        m.addAction(tr("Во весь экран (F)"), self.toggle_fullscreen)
        m.exec(gpos)

    def _restart_for_output(self):
        """Звук не удалось перевести на новое устройство на лету — переоткрыть поток с того же места."""
        if self.current is None or self.player.state in ("idle", "error", "ended"):
            return
        self._resume_stream()

    def _user_paused(self) -> bool:
        """Пользователь поставил поток на паузу и ещё не продолжил."""
        return self.current is not None and getattr(self, "_pause_point", None) is not None \
            and (self.player.state in ("paused", "error", "ended") or self.player.soft_paused)

    def _hold_pause(self):
        """Оставить паузу «мягкой» (кадр на экране, поток остановлен): место паузы помнят
        _pause_point / _live_paused_at, «Продолжить» откроет поток с него."""
        if not self._user_paused():
            return
        self._reconnect_timer.stop()
        if not self.player.soft_paused:
            self.player.soft_pause()

    def _resume_stream(self):
        """Переоткрыть текущий поток с того же места: архив — с той же секунды, эфир — эфир.
        На паузе поток не включается (смена звукового устройства, настроек) — пауза остаётся."""
        if self.current is None:
            return
        if self._user_paused():
            self._hold_pause()
            return
        if self.archive_mode and self.archive_clock:
            self.play_channel(self.current, archive_start=int(self.archive_clock.position()),
                              program=self.archive_program)
        else:
            self.play_channel(self.current)

    # ------------------------------------------------------------------ журнал ошибок
    def _stream_details(self) -> str:
        from urllib.parse import urlsplit
        ch = self.current
        if ch is None:
            return ""
        mode = tr("Архив, {time}", time=f"{dt.datetime.fromtimestamp(self.archive_clock.position()):%d.%m %H:%M:%S}") \
            if self.archive_mode and self.archive_clock else tr("Прямой эфир")
        try:
            host = urlsplit(ch.href).hostname or "—"
        except ValueError:
            host = "—"
        out = f"{tr('Канал')}: {ch.name}\n{tr('Режим')}: {mode}\n{tr('Сервер')}: {host}\n" \
              f"{tr('Проигрыватель')}: {backend_label(self.player.backend_name)}"
        if self.archive_mode and self.archive_clock:
            # для разбора «чёрного экрана» в архиве: откуда программа и что успел показать проигрыватель
            src = tr("сторонний EPG") if ch.epg_id in self.ext_epg.used or self.ext_epg.is_synthetic(ch.epg_id) \
                else tr("плейлист")
            out += f"\n{tr('Программа передач')}: {src}\n" \
                   f"utc={int(self.archive_clock.base_ts)} ({fmt_delta(self.archive_clock.base_ts - now_ts())})"
            try:
                info = self.player.stream_info()
            except Exception:   # noqa: BLE001
                info = {}
            if info:
                out += "\n" + ", ".join(f"{k}={info[k]}" for k in ("width", "height", "decoded_frames",
                                                                    "shown_frames", "read_bytes") if k in info)
        return out

    def _log_player_error(self, msg: str):
        """Ошибка воспроизведения — в журнал (одна и та же по каналу — не чаще раза в минуту)."""
        key = (self.current.uid if self.current else "", msg)
        now = time.monotonic()
        if getattr(self, "_last_play_err", (None, 0))[0] == key and now - self._last_play_err[1] < 60:
            return
        self._last_play_err = (key, now)
        name = self.current.name if self.current else "—"
        errlog.write("playback", f"{name}: {msg}", self._stream_details())

    # ------------------------------------------------------------------ переподключение
    def _schedule_reconnect(self) -> bool:
        """Поток оборвался — попробовать снова через паузу. True — обрыв обработан здесь."""
        if self.current is None:
            return False
        if self._reconnect_timer.isActive():
            return True
        n = len(self.RECONNECT_DELAYS)
        if self._reconnect_left <= 0:
            errlog.write("playback", tr("Не удалось переподключиться: {name}", name=self.current.name),
                         self._stream_details())
            self.statusBar().showMessage(tr("Не удалось переподключиться — проверьте интернет или выберите "
                                            "канал ещё раз"), 0)
            return True
        attempt = n - self._reconnect_left + 1
        delay = self.RECONNECT_DELAYS[attempt - 1]
        self._reconnect_left -= 1
        self.statusBar().showMessage(tr("Связь с потоком потеряна — переподключение ({i}/{n}) через {s} с…",
                                        i=attempt, n=n, s=delay), 0)
        self._reconnect_timer.start(int(delay * 1000))
        return True

    def _do_reconnect(self):
        if self.current is None or getattr(self, "_closing", False):
            return
        n = len(self.RECONNECT_DELAYS)
        self._reconnecting = True
        try:
            self._resume_stream()
        finally:
            self._reconnecting = False
        self.statusBar().showMessage(tr("Переподключение ({i}/{n})…", i=n - self._reconnect_left, n=n), 0)

    def _watch_stream(self):
        """Раз в секунду: поток «играет», а кадр стоит (или подключение висит) — считаем обрывом."""
        st = self.player.state
        now = time.monotonic()
        if self.current is None or st not in ("opening", "buffering", "playing") \
                or self._reconnect_timer.isActive():
            self._last_move = now
            return
        pos = self.player.position_ms()
        # позиция недоступна (≤ 0) — проверить зависание нельзя, считаем, что поток идёт
        if st == "playing" and (pos <= 0 or pos != self._last_pos):
            self._last_pos, self._last_move = pos, now
            if self._reconnect_left < len(self.RECONNECT_DELAYS) \
                    and now - getattr(self, "_playing_since", now) > 20:
                self._reconnect_left = len(self.RECONNECT_DELAYS)      # стабильно играет — попытки заново
            return
        limit = self.STALL_SECONDS if st == "playing" else self.OPEN_TIMEOUT
        if now - self._last_move > limit:
            self._last_move = now
            if self._schedule_reconnect():
                self.player.stop()

    # ------------------------------------------------------------------ запуск потока / качество HLS
    @staticmethod
    def _maybe_hls(url: str) -> bool:
        from urllib.parse import urlsplit
        try:
            path = urlsplit(url).path.lower()
        except ValueError:
            return False
        # проверяем только плейлисты HLS: лишнее подключение к обычному TS-потоку провайдер
        # может посчитать вторым просмотром
        return ".m3u8" in path

    def _start_stream(self, url: str):
        """Включить поток. Для HLS с несколькими вариантами качества — выбранный вариант."""
        self._stream_token += 1
        token = self._stream_token
        self._variants = []
        self._variant_label = ""
        self._last_pos, self._last_move = -1, time.monotonic()
        q = int(self.s["video_quality"])
        cached = self._variant_cache.get(url)
        if cached and time.time() - cached[0] < 600:
            self._use_variants(url, cached[1], token, play=True)
            return
        hls_like = self._maybe_hls(url)
        if hls_like and q:
            # «не выше 720p»: сначала узнаём варианты, чтобы не открывать поток дважды
            self.player.stop()
            self.player._set_state("opening")
        else:
            self.player.play(url)
        self._update_quality_button()
        if not hls_like:
            return
        live = not self.archive_mode

        def ok(variants, url=url, token=token):
            if live:
                self._variant_cache[url] = (time.time(), variants)
            self._use_variants(url, variants, token, play=bool(q))

        run_async(lambda: hls.probe(url), ok,
                  lambda _e, url=url, token=token: self._use_variants(url, [], token, play=bool(q)))

    def _use_variants(self, url: str, variants: list, token: int, play: bool):
        if token != self._stream_token:
            return                                       # уже включили другой канал
        self._variants = variants
        v = hls.pick(variants, int(self.s["video_quality"]))
        self._variant_label = v.label if v else ""
        if play:
            self.player.play(v.url if v else url)
            self._last_move = time.monotonic()
        self._update_quality_button()

    def quality_choices(self) -> list[int]:
        return hls.available_heights(self._variants) if self._variants else []

    def choose_quality(self, h: int):
        h = int(h)
        if int(self.s["video_quality"]) == h:
            return
        self.s["video_quality"] = h
        self.statusBar().showMessage(tr("Качество видео: {q}", q=hls.quality_label(h)), 3000)
        if self.current is not None and self.player.state != "idle":
            self._resume_stream()
        else:
            self._update_quality_button()

    def _fill_quality_menu(self, m: QMenu):
        m.clear()
        choices = self.quality_choices()
        if not choices:
            a = m.addAction(tr("Один вариант качества"))
            a.setEnabled(False)
            return
        cur = int(self.s["video_quality"])
        if cur not in choices:
            choices = sorted(set(choices) | {cur}, key=lambda h: (h != 0, -h))
        for h in choices:
            a = m.addAction(hls.quality_label(h))
            a.setCheckable(True)
            a.setChecked(h == cur)
            a.triggered.connect(lambda _=False, h=h: self.choose_quality(h))

    def _make_quality_menu(self, parent) -> QMenu:
        m = QMenu(parent)
        m.aboutToShow.connect(lambda: self._fill_quality_menu(m))
        return m

    def _update_quality_button(self):
        b = getattr(self, "quality_btn", None)
        if b is None:
            return
        b.setText(hls.quality_label(int(self.s["video_quality"])))
        b.setProperty("available", bool(self._variants))
        tip = tr("Качество видео")
        if self._variant_label:
            tip += f": {self._variant_label}"
        b.setToolTip(tip)
        self._relayout_bar()

    def _relayout_bar(self):
        relayout = getattr(self, "_layout_overlays", None)
        if relayout:
            relayout()

    # ------------------------------------------------------------------ субтитры
    def _make_subtitle_menu(self, parent) -> QMenu:
        m = QMenu(parent)
        m.aboutToShow.connect(lambda: self._fill_subtitle_menu(m))
        return m

    def _fill_subtitle_menu(self, m: QMenu):
        m.clear()
        tracks = self.player.subtitle_tracks()
        if not tracks:
            a = m.addAction(tr("Нет субтитров"))
            a.setEnabled(False)
            return
        cur = self.player.current_subtitle_track()
        for tid, name in [(-1, tr("Выключены"))] + tracks:
            a = m.addAction(name)
            a.setCheckable(True)
            a.setChecked(tid == cur)
            a.triggered.connect(lambda _=False, t=tid: self.choose_subtitle_track(t))

    def choose_subtitle_track(self, tid: int):
        names = dict(self.player.subtitle_tracks())
        names[-1] = tr("Выключены")
        if tid in names and self.player.set_subtitle_track(tid):
            if self.current is not None:
                self._subs_uid = self.current.uid
                self.s.remember_subtitle_track(self.current.uid, tid, "" if tid < 0 else names[tid])
            self.statusBar().showMessage(tr("Субтитры: {name}", name=names[tid]), 3000)

    def cycle_subtitles(self):
        tracks = self.player.subtitle_tracks()
        if not tracks:
            self.statusBar().showMessage(tr("Нет субтитров"), 3000)
            return
        ids = [-1] + [t for t, _ in tracks]
        cur = self.player.current_subtitle_track()
        i = (ids.index(cur) + 1) % len(ids) if cur in ids else 0
        self.choose_subtitle_track(ids[i])

    def _apply_saved_subtitles(self) -> bool:
        """Запомненные для канала субтитры — один раз за запуск канала, когда дорожки появились.
        True — дорожку переключили (придёт ещё один tracksChanged)."""
        ch = self.current
        tracks = self.player.subtitle_tracks()
        if ch is None or not tracks or self._subs_uid == ch.uid:
            return False
        self._subs_uid = ch.uid
        want = self.s["subtitle_tracks"].get(ch.uid)
        if not want:
            return False
        if want["id"] < 0:
            tid = -1
        else:
            tid = next((t for t, n in tracks if t == want["id"] and n == want["name"]), None)
            if tid is None:
                tid = next((t for t, n in tracks if n == want["name"]), None)
            if tid is None:
                tid = next((t for t, _ in tracks if t == want["id"]), None)
        if tid is not None and tid != self.player.current_subtitle_track():
            return self.player.set_subtitle_track(tid)
        return False

    def _update_subtitle_button(self):
        b = getattr(self, "sub_btn", None)
        if b is None:
            return
        tracks = self.player.subtitle_tracks()
        cur = self.player.current_subtitle_track()
        b.setProperty("available", bool(tracks))
        on = cur >= 0
        if b.property("on") != on:
            b.setProperty("on", on)
            b.style().unpolish(b)
            b.style().polish(b)
        name = dict(tracks).get(cur, "")
        b.setToolTip(tr("Субтитры (C)") + (f": {name}" if name else (": " + tr("выключены") if tracks else "")))
        self._relayout_bar()

    # ------------------------------------------------------------------ смена языка без перезапуска
    def resume_state(self) -> dict:
        """Что перенести в пересозданное окно: канал, место архива, категорию, кэш программы."""
        st = {"unlocked": self.unlocked, "epg_cache": self.epg_cache, "group": self.group_box.currentData()}
        if self.current is not None and self.player.state not in ("idle", "error", "ended"):
            st["channel"] = self.current.uid
            if self.archive_mode and self.archive_clock:
                st["archive"] = int(self.archive_clock.position())
        return st

    def _apply_resume(self, chs):
        r, self._resume = self._resume, None
        uid = r.get("channel")
        ch = next((c for c in chs if c.uid == uid), None) if uid else None
        if ch is not None and not self._is_locked(ch):
            self.play_channel(ch, archive_start=r.get("archive"))

    def rebuild_for_language(self):
        """Применить новый язык сразу: окно создаётся заново (все подписи — на новом языке),
        канал и место воспроизведения сохраняются."""
        app = QApplication.instance()
        i18n.set_language(i18n.resolve(self.s["language"]))
        i18n.install_qt_translator(app)
        if getattr(self, "_fs", False):
            self.exit_fullscreen()
        if getattr(self, "_pip", False):
            self.toggle_pip()
        state = self.resume_state()
        maximized = self.isMaximized()
        self._save_panels()
        self.s["window_geometry"] = bytes(self.saveGeometry()).hex()
        self._reconnect_timer.stop()
        self.player.stop()
        win = type(self)(self.api, self.s, resume=state)
        app._bi_window = win
        if maximized:
            win.showMaximized()
        else:
            win.show()
        self.close()
        win.statusBar().showMessage(tr("Язык интерфейса изменён"), 3000)
        return win

    def choose_audio_track(self, tid: int):
        names = dict(self.player.audio_tracks())
        if tid in names and self.player.set_audio_track(tid):
            if self.current is not None:
                self._audio_uid = self.current.uid
                self.s.remember_audio_track(self.current.uid, tid, names[tid])
            self.statusBar().showMessage(tr("Аудиодорожка: {name}", name=names[tid]), 3000)

    def cycle_audio_track(self):
        tracks = self.player.audio_tracks()
        if len(tracks) < 2:
            self.statusBar().showMessage(tr("У канала одна аудиодорожка") if tracks else tr("Нет аудиодорожек"), 3000)
            return
        ids = [t for t, _ in tracks]
        cur = self.player.current_audio_track()
        i = (ids.index(cur) + 1) % len(ids) if cur in ids else 0
        self.choose_audio_track(ids[i])

    def _tracks_changed(self):
        tracks = self.player.audio_tracks()
        ch = self.current
        if ch is not None and tracks and self._audio_uid != ch.uid:
            # запомненная для канала дорожка: ставим один раз за запуск канала, как только она
            # появилась в потоке (дорожки могут появляться не сразу)
            want = self.s["audio_tracks"].get(ch.uid)
            if not want:
                self._audio_uid = ch.uid
            else:
                tid = next((t for t, n in tracks if t == want["id"] and n == want["name"]), None)
                if tid is None:
                    tid = next((t for t, n in tracks if n == want["name"]), None)
                if tid is None and len(tracks) > 1:
                    tid = next((t for t, _ in tracks if t == want["id"]), None)
                if tid is not None:
                    self._audio_uid = ch.uid
                    if tid != self.player.current_audio_track():
                        self.player.set_audio_track(tid)
                        return                       # придёт ещё один tracksChanged
        self._update_audio_button(tracks, self.player.current_audio_track())
        if self._apply_saved_subtitles():
            return
        self._update_subtitle_button()

    def _update_audio_button(self, tracks, cur):
        n = len(tracks)
        ids = [t for t, _ in tracks]
        text = tr("Аудио")
        if n > 1 and cur in ids:
            text += f" {ids.index(cur) + 1}/{n}"
        self.audio_btn.setText(text)
        self.audio_btn.setEnabled(n > 1)
        if n > 1:
            name = dict(tracks).get(cur, "")
            self.audio_btn.setToolTip(tr("Аудиодорожка (A)") + (f": {name}" if name else ""))
        else:
            self.audio_btn.setToolTip(tr("У канала одна аудиодорожка") if n else tr("Нет аудиодорожек"))

    # ------------------------------------------------------------------ плеер
    def _player_state(self, s: str):
        if s in ("opening", "buffering", "playing"):
            self._last_move = time.monotonic()
        if s == "playing":
            self._playing_since = time.monotonic()
        if s in ("error", "ended") and self._user_paused():
            # поток оборвался, пока стоял на паузе (сервер закрыл соединение) — пауза остаётся,
            # продолжение — с места паузы (эфир — через архив), а не переподключение к эфиру
            QTimer.singleShot(0, self._hold_pause)
            return
        if s == "error" or (s == "ended" and not self.archive_mode):
            if self._schedule_reconnect():
                return
        if s == "ended" and self.archive_mode and self.archive_clock and self.current:
            # сервер закрыл архивный поток (дошли до lutc) — продолжаем с этого места
            pos = self.archive_clock.position()
            if pos < now_ts() - LIVE_MARGIN:
                QTimer.singleShot(0, lambda p=pos: self.play_channel(self.current, archive_start=int(p),
                                                                     program=self.archive_program))
            else:
                QTimer.singleShot(0, self.go_live)
            return
        if s == "playing" and self._reconnect_left < len(self.RECONNECT_DELAYS):
            self.statusBar().showMessage(tr("Связь восстановлена"), 3000)
            self.player.set_aspect(self.ratio_box.currentData())
            return
        msg = {"opening": tr("Подключение…"), "buffering": tr("Буферизация…"),
               "error": tr("Ошибка воспроизведения"), "ended": tr("Поток завершён")}.get(s)
        if msg:
            self.statusBar().showMessage(msg, 0 if s in ("opening", "buffering") else 6000)
        elif s == "playing":
            self.statusBar().clearMessage()
            self.player.set_aspect(self.ratio_box.currentData())

    def toggle_play(self):
        if self._reconnect_timer.isActive():
            self._reconnect_timer.stop()
        if self.player.state in ("idle", "error", "ended"):
            if self.current and getattr(self, "_pause_point", None) is not None:
                self._resume_soft()                      # поток оборвался на паузе — с места паузы
            elif self.current:
                self.play_channel(self.current)
            return
        if self.player.state == "paused" and self.player.soft_paused:
            self._resume_soft()                          # «мягкая» пауза — поток запускается заново
            return
        if self.player.state == "paused" and self._live_paused_at is not None:
            # пауза прямого эфира: продолжаем с того места, где остановились (через архив)
            paused_at, self._live_paused_at = self._live_paused_at, None
            if self._resume_live_from(paused_at):
                return
        elif self.player.state != "paused" and not self.archive_mode and self.current is not None \
                and self._can_seek():
            self._live_paused_at = time.time()          # запомнить момент паузы эфира
        if self.player.state != "paused":
            self._pause_point = (self.archive_mode, self.current_position() if self.archive_mode else None,
                                 self.archive_program)
            if not self.player.can_pause():
                self.player.soft_pause()                 # VLC не умеет ставить этот поток на паузу
                return
            self.player.toggle_pause()
            QTimer.singleShot(700, self._check_paused)   # VLC мог промолчать — проверим
            return
        self._pause_point = None                         # продолжили — проверять паузу незачем
        self.player.toggle_pause()

    def _check_paused(self):
        """Паузу просили, а поток всё играет (VLC не поставил его на паузу) — «мягкая» пауза."""
        if self.player.state == "playing" and getattr(self, "_pause_point", None) is not None \
                and not self.player.soft_paused and self.player.backend_name == "vlc":
            self.player.soft_pause()

    def _resume_live_from(self, paused_at: float) -> bool:
        """Продолжить эфир с момента паузы через архив (если пауза длиннее LIVE_MARGIN)."""
        if self.current is not None and self._can_seek() and time.time() - paused_at > LIVE_MARGIN:
            self.play_channel(self.current, archive_start=int(paused_at))
            self.statusBar().showMessage(
                tr("Продолжение с {time} — отставание от эфира {delta}",
                   time=f"{dt.datetime.fromtimestamp(paused_at):%H:%M:%S}",
                   delta=fmt_delta(paused_at - now_ts()).lstrip("-")), 5000)
            return True
        return False

    def _resume_soft(self):
        """Продолжить после «мягкой» паузы: архив — с той же секунды; эфир — с момента паузы
        через архив (если он есть и пауза длиннее 30 с), иначе — прямой эфир."""
        ch = self.current
        point, self._pause_point = getattr(self, "_pause_point", None), None
        if ch is None:
            return
        if point and point[0] and point[1]:
            self.play_channel(ch, archive_start=int(point[1]), program=point[2])
            return
        paused_at, self._live_paused_at = self._live_paused_at, None
        if paused_at is not None and self._resume_live_from(paused_at):
            return
        self.play_channel(ch)

    def show_stream_info(self):
        from .streaminfo import StreamInfoDialog
        dlg = getattr(self, "_info_dlg", None)
        try:
            if dlg is not None and dlg.isVisible():
                dlg.raise_()
                dlg.activateWindow()
                return
        except RuntimeError:                           # окно уже удалено
            pass
        self._info_dlg = StreamInfoDialog(self)
        self._info_dlg.show()

    # ------------------------------------------------------------------ скорость (архив)
    SPEEDS = (1.0, 1.25, 1.5, 2.0)

    @staticmethod
    def speed_label(r: float) -> str:
        s = f"{r:g}"
        if i18n.current() != "en":
            s = s.replace(".", ",")
        return s + "×"

    def set_speed(self, r: float):
        if not self.archive_mode:
            r = 1.0                                     # в эфире быстрее нельзя — впереди ничего нет
        self._rate = float(r)
        self.player.set_rate(self._rate)
        self._update_speed_button()
        if self.archive_mode:
            self.statusBar().showMessage(tr("Скорость: {speed}", speed=self.speed_label(self._rate)), 2500)

    def cycle_speed(self):
        if not self.archive_mode:
            self.statusBar().showMessage(tr("Скорость меняется только в архиве"), 3000)
            return
        i = self.SPEEDS.index(self._rate) if self._rate in self.SPEEDS else 0
        self.set_speed(self.SPEEDS[(i + 1) % len(self.SPEEDS)])

    def _fill_speed_menu(self, m: QMenu):
        m.clear()
        for r in self.SPEEDS:
            a = m.addAction(self.speed_label(r))
            a.setCheckable(True)
            a.setChecked(r == self._rate)
            a.setEnabled(self.archive_mode or r == 1.0)
            a.triggered.connect(lambda _=False, r=r: self.set_speed(r))

    def _update_speed_button(self):
        b = getattr(self, "speed_btn", None)
        if b is None:
            return
        b.setText(self.speed_label(self._rate))
        b.setProperty("available", bool(self.archive_mode))
        b.setToolTip(tr("Скорость воспроизведения архива"))
        self._relayout_bar()

    def stop(self):
        self._reconnect_timer.stop()
        self.player.stop()

    def _volume(self, v):
        self.player.set_volume(v)
        self.s.data["audio_volume"] = v
        if self.s["remember_volume"] and self.current is not None and not getattr(self, "_applying_prefs", False):
            self._set_pref(self.current.uid, "vol", int(v))      # громкость этого канала
        self._save_soon()
        if v > 0 and self.s["audio_mute"]:
            self.toggle_mute()

    # --- уведомления о встроенном VLC и перезапуск
    def _vlc_progress(self):
        u = self.vlc_updater
        if u.busy and u.target:
            parts = [f"VLC {u.target}", u.sizes_text(), f"{u.percent} %"]
            self.toast.progress(tr("Загрузка встроенного VLC"), " · ".join(p for p in parts if p), u.percent)

    def _vlc_ready(self, version: str):
        from .player import VLC_SOURCE, VLC_VERSION
        if VLC_SOURCE == "builtin" and version == VLC_VERSION:
            title, text = (tr("VLC будет запускаться быстрее"),
                           tr("Кэш модулей VLC собран. Включится после перезапуска программы."))
        elif VLC_SOURCE == "builtin":
            title, text = (tr("Новая версия VLC {v} загружена", v=version),
                           tr("Она включится после перезапуска программы. Канал включится снова."))
        else:
            title, text = (tr("VLC {v} готов", v=version),
                           tr("Перезапустите программу, чтобы видео шло через VLC. Канал включится снова."))
        self.toast.done(title, text, ((tr("Перезапустить"), self.restart_app, True),
                                      (tr("Позже"), self.toast.dismiss, False)))

    def _vlc_offer(self):
        """VLC не установлен и не скачан — предложить (с VLC 4K-каналы идут плавно)."""
        def later():
            self.s["vlc_offer_declined"] = int(time.time())
            self.toast.dismiss()
        self.toast.done(tr("Скачать встроенный VLC?"),
                        tr("С VLC 4K-каналы и тяжёлые потоки идут плавно, без подвисаний. "
                           "≈40 МБ с videolan.org."),
                        ((tr("Скачать"), self.vlc_updater.check_manual, True), (tr("Не сейчас"), later, False)))
        self.toast.icon.setText("↓")

    def _vlc_failed(self, reason: str):
        if self.toast.kind == "progress" or self.vlc_updater.manual:
            self.toast.error(tr("Не удалось загрузить VLC"),
                             tr("Причина: {r}. Пока видео идёт как раньше; повтор через час.", r=reason),
                             ((tr("Повторить"), self.vlc_updater.check_manual, False),))

    def show_backend_toast(self):
        names = {"auto": tr("Авто: VLC, если есть"), "vlc": tr("VLC"), "qt": tr("Встроенный плеер (Qt)")}
        self.toast.done(tr("Проигрыватель сменится после перезапуска"),
                        tr("Сейчас: {now}. Будет: {new}.", now=backend_label(self.player.backend_name),
                           new=names.get(self.s["player_backend"], "")),
                        ((tr("Перезапустить"), self.restart_app, True), (tr("Позже"), self.toast.dismiss, False)))
        if self.s["player_backend"] != "qt":
            self.vlc_updater.auto()                    # «VLC» / «Авто» — встроенный VLC скачается, если нужен

    # --- обновление программы (appupdate): «Обновить?» → скачать установщик → запустить
    def _update_offer(self, info: dict):
        def later():
            self.app_updater.skip()
            self.toast.dismiss()
        mb = f" (≈{round(info['size'] / 1048576)} МБ)" if info.get("size") else ""
        self.toast.done(tr("Доступна новая версия {v}", v=info["version"]),
                        tr("Обновить? Установщик скачается с GitHub{mb}, программа закроется и обновится.",
                           mb=mb),
                        ((tr("Обновить"), self.app_updater.download, True), (tr("Позже"), later, False)))
        self.toast.icon.setText("↑")

    def _update_progress(self, pct: int):
        v = (self.app_updater.info or {}).get("version", "")
        self.toast.progress(tr("Загрузка обновления {v}", v=v), f"{pct} %", pct)

    def _update_ready(self, path: str):
        if self.app_updater.run_installer(path):
            self.s.save()
            self.close()
            QApplication.instance().quit()
        else:
            self._update_failed(tr("не удалось запустить установщик"))

    def _update_failed(self, reason: str):
        from .dialogs import open_url
        from .appupdate import RELEASES_PAGE
        self.toast.error(tr("Не удалось скачать обновление"),
                         tr("Причина: {r}. Установщик можно скачать вручную со страницы релиза.", r=reason),
                         ((tr("Повторить"), self.app_updater.download, False),
                          (tr("Открыть страницу"), lambda: open_url(RELEASES_PAGE), False)))

    def restart_app(self):
        """Закрыть программу и сразу открыть снова — тот же канал (и место в архиве)."""
        st = self.resume_state()
        self.s.data["restart_resume"] = {k: st[k] for k in ("channel", "group", "archive")
                                         if st.get(k) is not None}
        self.s.save()
        app = QApplication.instance()
        app._bi_restart = True
        self.close()
        app.quit()

    # --- громкость и пропорции для каждого канала (settings.chan_prefs: uid → {"vol", "ratio"})
    def _set_pref(self, uid: str, key: str, value) -> None:
        prefs = self.s["chan_prefs"]
        p = dict(prefs.pop(uid, {}))                  # в конец — самые свежие (старые вытесняются)
        if value is None:
            p.pop(key, None)
        else:
            p[key] = value
        if p:
            prefs[uid] = p
        while len(prefs) > CHAN_PREFS_LIMIT:
            prefs.pop(next(iter(prefs)))

    def _apply_channel_prefs(self, ch: Channel) -> None:
        """Включили канал: его громкость и пропорции (если запомнены), иначе — общие."""
        p = self.s["chan_prefs"].get(ch.uid, {})
        ratio = p.get("ratio") if self.s["remember_ratio"] else None
        ratio = ratio or self.s["video_ratio"]
        i = self.ratio_box.findData(ratio)
        if i >= 0 and i != self.ratio_box.currentIndex():
            self.ratio_box.blockSignals(True)
            self.ratio_box.setCurrentIndex(i)
            self.ratio_box.blockSignals(False)
            self._ratio_shown()
        vol = p.get("vol") if self.s["remember_volume"] else None
        if isinstance(vol, int) and vol != self.vol.value():
            self._applying_prefs = True
            try:
                self.vol.setValue(vol)
            finally:
                self._applying_prefs = False

    def _ratio_shown(self):
        """Подпись кнопки пропорций (в современном окне)."""

    def _save_soon(self):
        t = getattr(self, "_save_timer", None)
        if t is None:
            t = self._save_timer = QTimer(self)
            t.setSingleShot(True)
            t.setInterval(800)
            t.timeout.connect(self.s.save)
        t.start()

    def toggle_mute(self):
        m = not self.s["audio_mute"]
        self.s["audio_mute"] = m
        self.player.set_mute(m)
        self._update_mute_icon()

    def _ratio(self, *_):
        r = self.ratio_box.currentData()
        if self.s["remember_ratio"] and self.current is not None:
            # для этого канала; совпадает с обычными — запоминать нечего
            self._set_pref(self.current.uid, "ratio", None if r == self.s["video_ratio"] else r)
            self.s.save()
        else:
            self.s["video_ratio"] = r
        self.player.set_aspect(r)

    # ------------------------------------------------------------------ аккаунт
    def open_settings(self):
        dlg = SettingsDialog(self.s, self)
        if dlg.exec():
            self.player.buffer_ms = int(self.s["buffer_ms"])
            self.player.set_normalize(self.s["normalize_volume"])
            if getattr(dlg, "backend_changed", False):     # проигрыватель — после перезапуска
                QTimer.singleShot(400, lambda: getattr(QApplication.instance(), "_bi_window", self)
                                  .show_backend_toast())
            if getattr(dlg, "language_changed", False):
                # язык меняется сразу: окно пересоздаётся с теми же каналом и местом воспроизведения
                QTimer.singleShot(0, self.rebuild_for_language)
                return
            if getattr(dlg, "playback_changed", False):
                self._update_quality_button()
                self._resume_stream()                  # новый буфер/качество — с того же места
            if self.current is not None:                 # пропорции/громкость канала (настройки могли смениться)
                self._apply_channel_prefs(self.current)
                self.player.set_aspect(self.ratio_box.currentData())
            self.epg_rules_changed()                     # главный EPG / русская программа могли смениться
            self._fill_groups()

    def _local_loaded(self, pl):
        """Плейлист M3U загружен: запомнить число каналов/архив, предупредить о старой копии."""
        meta = self.api.loaded_meta.get(pl.id)
        src = self.api.source(pl.id)
        if meta and src and (src.get("channels"), src.get("archive")) != (meta["channels"], meta["archive"]):
            self.s["m3u_sources"] = [dict(x, **meta) if x["id"] == pl.id else x for x in self.s["m3u_sources"]]
            i = self.playlist_box.currentIndex()
            self.playlist_box.setItemText(i, src["name"])
        if self.api.warning:
            self.statusBar().showMessage(self.api.warning, 12000)
        self._update_account_label()

    def refresh_playlist(self):
        """«Обновить плейлист»: скачать заново (для ссылки) / перечитать файл."""
        self._loaded_once = True
        self.reload()

    def change_source(self):
        """Вернуться к окну выбора источника (Файл / Прямая ссылка)."""
        from .sources import SourceDialog
        self.player.stop()
        self.hide()
        dlg = SourceDialog(self.s)
        if dlg.exec() and dlg.provider is not None:
            self._set_provider(dlg.provider)
            self.show()
            self.reload()
        else:
            self.show()                                # передумали — всё как было
            if self.current is not None:
                self.play_channel(self.current)

    def _set_provider(self, provider):
        self.api = provider
        self.current = None
        self.archive_mode = False
        self.archive_clock = None
        self.archive_program = None
        self.channels, self.playlists, self.visible_channels = [], [], []
        self.channel_items = {}
        self.epg_cache.clear()
        self._loaded_once = False
        self.playlist_box.blockSignals(True)
        self.playlist_box.clear()
        self.playlist_box.blockSignals(False)
        self.chan_list.clear()
        self._epg_begin_empty()
        self.setWindowTitle(APP_NAME)
        self._update_account_label()
        self._update_now()

    def closeEvent(self, e):
        self._closing = True
        self._stream_token += 1                        # ответы о качестве после закрытия — не нужны
        self._reconnect_timer.stop()
        self._watchdog.stop()
        self._seek_timer.stop()                        # отложенная перемотка — не после закрытия плеера
        self._ui_timer.stop()
        self.vlc_updater.cancel()
        self._save_panels()
        self.s["window_geometry"] = bytes(self.saveGeometry()).hex()
        self.player.release()
        super().closeEvent(e)
