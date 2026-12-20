"""Фоновые задачи, окна родительского пароля и настроек."""
from __future__ import annotations

import html
from typing import Any, Callable

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QSlider, QSpinBox,
    QWidget,
)

from . import APP_NAME, density as D
from .i18n import NAMES as LANG_NAMES, SUPPORTED, tr
from .storage import Settings
from .hls import BUFFER_CHOICES, DEFAULT_BUFFER, QUALITY_CHOICES, quality_label


# --------------------------------------------------------------------------- фон
class _Dispatcher(QObject):
    """Один долгоживущий объект в GUI-потоке: фоновые задачи сообщают через него результат.

    Раньше на каждую задачу создавался свой QObject; он мог удалиться в фоновом потоке (когда тот
    отпускал последнюю ссылку) одновременно с обработкой в GUI-потоке — Windows закрывала
    программу («Fatal Python error: Aborted»), чаще всего при поиске, когда задач много."""

    done = Signal(int, bool, object)

    def __init__(self):
        super().__init__()
        self.callbacks: dict[int, tuple] = {}
        self.done.connect(self._deliver, Qt.QueuedConnection)

    def _deliver(self, task_id: int, ok: bool, value) -> None:
        cbs = self.callbacks.pop(task_id, None)
        if not cbs:
            return
        cb = cbs[0] if ok else cbs[1]
        if cb:
            cb(value)


_dispatcher: _Dispatcher | None = None
_next_id = 0


class _Task(QRunnable):
    def __init__(self, fn, task_id: int, disp: _Dispatcher):
        super().__init__()
        self.fn, self.task_id, self.disp = fn, task_id, disp

    def run(self):
        try:
            res = self.fn()
        except Exception as e:  # noqa: BLE001
            from .m3u import PlaylistError
            if not isinstance(e, PlaylistError):
                from . import errlog
                errlog.exception("error", errlog.tr_("Ошибка фоновой задачи"))
            ok, res = False, e
        else:
            ok = True
        try:
            self.disp.done.emit(self.task_id, ok, res)
        except RuntimeError:          # программа закрывается — результат уже не нужен
            pass


def run_async(fn: Callable[[], Any], on_ok: Callable[[Any], None],
              on_fail: Callable[[Exception], None] | None = None) -> None:
    """Выполнить fn в пуле потоков, колбэки — в GUI-потоке (вызывать только из GUI-потока)."""
    global _dispatcher, _next_id
    if _dispatcher is None:
        _dispatcher = _Dispatcher()
    _next_id += 1
    _dispatcher.callbacks[_next_id] = (on_ok, on_fail)
    QThreadPool.globalInstance().start(_Task(fn, _next_id, _dispatcher))


def shutdown_async(timeout_ms: int = 3000) -> None:
    """При выходе: не начинать новые задачи и подождать идущие (не дольше timeout_ms)."""
    pool = QThreadPool.globalInstance()
    pool.clear()
    pool.waitForDone(timeout_ms)
    if _dispatcher is not None:
        _dispatcher.callbacks.clear()


def error_text(e: Exception) -> str:
    return str(e)[:300]


def esc(text: Any) -> str:
    """Экранировать текст с сервера перед вставкой в HTML-разметку QLabel."""
    return html.escape(str(text), quote=True)


def rich(text: Any) -> str:
    """Подсказка/текст, который Qt точно покажет как разметку, с экранированным содержимым."""
    return f"<qt>{esc(text)}</qt>"


def plain_label(text: str = "") -> QLabel:
    lb = QLabel(text)
    lb.setTextFormat(Qt.PlainText)
    lb.setWordWrap(True)
    return lb


def message(parent, title: str, text: str, icon=QMessageBox.Information) -> None:
    """QMessageBox без интерпретации HTML (текст может прийти с сервера)."""
    box = QMessageBox(icon, title, text, QMessageBox.Ok, parent)
    box.setTextFormat(Qt.PlainText)
    box.exec()


# --------------------------------------------------------------------------- вход
def ask_parental(settings: Settings, parent=None) -> bool:
    """True, если доступ разрешён. При первом использовании предлагает задать пароль."""
    from PySide6.QtWidgets import QInputDialog
    if not settings.has_parental():
        p1, ok = QInputDialog.getText(parent, tr("Родительский пароль"),
                                      tr("Задайте пароль для закрытых каналов:"), QLineEdit.Password)
        if not ok or not p1:
            return False
        p2, ok = QInputDialog.getText(parent, tr("Родительский пароль"), tr("Повторите пароль:"),
                                      QLineEdit.Password)
        if not ok or p1 != p2:
            QMessageBox.warning(parent, APP_NAME, tr("Пароли не совпадают"))
            return False
        if len(p1) < 4:
            QMessageBox.warning(parent, APP_NAME, tr("Пароль должен быть не короче 4 символов"))
            return False
        settings.set_parental(p1)
        return True
    left = settings.parental_lock_left()
    if left:
        QMessageBox.warning(parent, APP_NAME, tr("Слишком много неверных попыток. Подождите {n} с.", n=left))
        return False
    p, ok = QInputDialog.getText(parent, tr("Родительский пароль"), tr("Введите пароль:"), QLineEdit.Password)
    if ok and settings.check_parental(p):
        return True
    if ok:
        left = settings.parental_lock_left()
        QMessageBox.warning(parent, APP_NAME, tr("Неверный пароль") +
                            (tr(". Ввод заблокирован на {n} с.", n=left) if left else ""))
    return False


# --------------------------------------------------------------------------- настройки
class _WheelToScroll(QObject):
    """Перехватить колесо у элемента и отдать его области прокрутки."""

    def __init__(self, scroll, parent=None):
        super().__init__(parent)
        self.scroll = scroll

    def eventFilter(self, obj, e):
        from PySide6.QtCore import QEvent
        from PySide6.QtWidgets import QApplication
        if e.type() == QEvent.Wheel:
            if self.scroll is not None:
                QApplication.sendEvent(self.scroll.verticalScrollBar(), e)
            return True
        return False


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.setWindowTitle(tr("Настройки"))
        from .modern_settings import ToggleSwitch as Check
        self.startup = Check(tr("Открывать последний канал при запуске"))
        self.startup.setChecked(bool(settings["open_startup"]))
        # буфер сети: больше — устойчивее на плохом интернете, но канал включается дольше
        self.buffer = QComboBox()
        for ms in BUFFER_CHOICES:
            label = tr("{s} с", s=f"{ms / 1000:g}".replace(".", ","))
            self.buffer.addItem(label, ms)
            if ms == DEFAULT_BUFFER:
                self._default_buffer = label
        self.buffer.setCurrentIndex(max(0, self.buffer.findData(int(settings["buffer_ms"]))))
        self.buffer.setToolTip(tr("Больше буфер — меньше подтормаживаний на медленном интернете, "
                                  "но канал включается дольше. 0,5 с — для быстрого и стабильного "
                                  "соединения: на медленном возможны паузы") + "\n"
                                + tr("По умолчанию — {v}", v=self._default_buffer))
        # через сколько прятать панель управления и значки над видео (окно и полный экран)
        self.fs_hide = QComboBox()
        from .storage import FS_HIDE_CHOICES
        for ms in FS_HIDE_CHOICES:
            label = tr("{s} с", s=f"{ms / 1000:g}".replace(".", ","))
            self.fs_hide.addItem(label, ms)
        self.fs_hide.setCurrentIndex(max(0, self.fs_hide.findData(int(settings["fs_hide_ms"]))))
        self.fs_hide.setToolTip(tr("Через сколько секунд прячутся панель управления и значки над видео: в окне — "
                                   "когда курсор ушёл с видео, в полноэкранном режиме — когда мышь не двигается") + "\n"
                                 + tr("По умолчанию — {v}", v=tr("{s} с", s="3")))
        from .modern_settings import ToggleSwitch
        self.keep_bar = ToggleSwitch(tr("Не скрывать панель в оконном режиме"))
        self.keep_bar.setChecked(bool(settings["window_keep_bar"]))
        self.keep_bar.setToolTip(tr("В окне панель управления, «● LIVE» и название канала видны всегда; "
                                    "в полноэкранном режиме панель по-прежнему прячется"))
        from .player import HAVE_VLC
        self.normalize = ToggleSwitch(tr("Выравнивание громкости"))
        self.normalize.setChecked(bool(settings["normalize_volume"]))
        self.normalize.setToolTip(tr("Тихие и громкие каналы звучат примерно одинаково (фильтр VLC "
                                     "«нормализатор громкости»)") if HAVE_VLC else
                                  tr("Работает только с VLC"))
        self.normalize.setEnabled(HAVE_VLC)
        self.remember_vol = ToggleSwitch(tr("Громкость для каждого канала"))
        self.remember_vol.setChecked(bool(settings["remember_volume"]))
        self.remember_vol.setToolTip(tr("Программа запоминает громкость отдельно для каждого канала"))
        self.remember_ratio = ToggleSwitch(tr("Пропорции для каждого канала"))
        self.remember_ratio.setChecked(bool(settings["remember_ratio"]))
        self.remember_ratio.setToolTip(tr("Выбранные 16:9, 4:3, «Обрезать» или «Растянуть» запоминаются для "
                                          "канала и включаются сами"))
        self.mica = ToggleSwitch(tr("Фон Windows 11 (Mica)"))
        self.mica.setChecked(bool(settings["mica"]))
        self.mica.setToolTip(tr("Под окном видны размытые обои рабочего стола, как у приложений Windows 11"))
        self._orig_mica = bool(settings["mica"])
        self.mica.toggled.connect(self._mica_changed)
        from . import mica as _mica
        self.mica_level = QSlider(Qt.Horizontal)
        self.mica_level.setRange(0, _mica.LEVEL_MAX)
        self.mica_level.setSingleStep(5)
        self.mica_level.setPageStep(5)
        self.mica_level.setValue(int(settings["mica_level"]))
        self.mica_level_value = QLabel()
        self.mica_level_value.setMinimumWidth(60)
        self._orig_mica_level = int(settings["mica_level"])
        self.mica_level.valueChanged.connect(self._mica_level_changed)
        self._mica_level_changed(self.mica_level.value())
        self.high_contrast = ToggleSwitch(tr("Высокий контраст текста"))
        self.high_contrast.setChecked(bool(settings["text_high_contrast"]))
        self.high_contrast.setToolTip(tr("Основной текст — белый (в светлой теме чёрный), подписи и время — "
                                         "светлее и немного жирнее"))
        self._orig_contrast = bool(settings["text_high_contrast"])
        self.high_contrast.toggled.connect(self._contrast_changed)
        from .modern_settings import AccentPicker
        self.accent = AccentPicker(settings["accent"])
        self._orig_accent = settings["accent"]
        self.accent.changed.connect(self._accent_changed)
        # качество для HLS-потоков с несколькими вариантами
        self.quality = QComboBox()
        for h in QUALITY_CHOICES:
            self.quality.addItem(quality_label(h), h)
        self.quality.setCurrentIndex(max(0, self.quality.findData(int(settings["video_quality"]))))
        self.quality.setToolTip(tr("Для потоков HLS с несколькими вариантами качества"))
        self.language = QComboBox()
        from .i18n import system_language, system_languages
        self.language.addItem(tr("Как в системе") + f" ({LANG_NAMES[system_language()]})", "system")
        self.language.setItemData(0, tr("Языки системы: {list}", list=", ".join(dict.fromkeys(system_languages()))),
                                  Qt.ToolTipRole)
        for code in SUPPORTED:
            self.language.addItem(LANG_NAMES[code], code)
        self.language.setCurrentIndex(max(0, self.language.findData(settings["language"])))
        self.theme = QComboBox()
        for k, t in (("system", tr("Как в системе")), ("light", tr("Светлая")), ("dark", tr("Тёмная"))):
            self.theme.addItem(t, k)
        self._orig_theme = settings["theme"]
        self.theme.setCurrentIndex(max(0, self.theme.findData(settings["theme"])))
        self.theme.currentIndexChanged.connect(self._theme_changed)
        self.restore_group = Check(tr("Возвращаться к последней выбранной категории при запуске"))
        self.restore_group.setChecked(bool(settings["restore_group"]))
        self.refresh = QComboBox()
        for k, t in (("1h", tr("Раз в час")), ("3h", tr("Раз в 3 часа")), ("6h", tr("Раз в 6 часов")),
                     ("12h", tr("Раз в 12 часов")), ("1d", tr("Раз в день")), ("2d", tr("Раз в 2 дня")),
                     ("3d", tr("Раз в три дня")),
                     ("7d", tr("Раз в неделю"))):
            self.refresh.addItem(t, k)
        self.refresh.setCurrentIndex(max(0, self.refresh.findData(settings["playlist_refresh"])))

        # --- плотность списков: применяется сразу (предпросмотр), «Отмена» возвращает как было
        self._orig_density = (settings["epg_spacing"], settings["channel_spacing"])
        self.epg_preset = QComboBox()
        for key, title, sp in D.EPG_PRESETS:
            self.epg_preset.addItem(tr("{title} — строка {n} px", title=tr(title), n=D.epg_row(sp)), key)
        self.epg_preset.addItem(tr("Своё значение"), "custom")
        self.epg_slider = QSlider(Qt.Horizontal)
        self.epg_slider.setRange(D.SPACING_MIN, D.SPACING_MAX)
        self.epg_slider.setPageStep(4)
        self.epg_value = QLabel()
        self.epg_value.setMinimumWidth(130)
        self.chan_slider = QSlider(Qt.Horizontal)
        self.chan_slider.setRange(D.SPACING_MIN, D.SPACING_MAX)
        self.chan_slider.setPageStep(4)
        self.chan_value = QLabel()
        self.chan_value.setMinimumWidth(130)
        self.epg_slider.setValue(settings["epg_spacing"])
        self.chan_slider.setValue(settings["channel_spacing"])
        self.epg_preset.currentIndexChanged.connect(self._preset_chosen)
        self.epg_slider.valueChanged.connect(self._epg_changed)
        self.chan_slider.valueChanged.connect(self._chan_changed)
        self._epg_changed(self.epg_slider.value())
        self._chan_changed(self.chan_slider.value())
        # размер плиток (вид «Плитки» списка каналов) — тоже предпросмотр сразу
        self.tile_size = QComboBox()
        for k, t in ((0, tr("Мелкие")), (1, tr("Средние")), (2, tr("Крупные"))):
            self.tile_size.addItem(t, k)
        self.tile_size.setCurrentIndex(max(0, self.tile_size.findData(settings["tile_size"])))
        self._orig_tile = settings["tile_size"]
        self.tile_size.currentIndexChanged.connect(self._tile_changed)
        # --- прозрачность панелей над видео: тоже предпросмотр сразу
        from .storage import TRANSPARENCY_MAX
        self._orig_transp = (settings["bar_transparency"], settings["strip_transparency"])
        self.bar_slider, self.bar_value = QSlider(Qt.Horizontal), QLabel()
        self.strip_slider, self.strip_value = QSlider(Qt.Horizontal), QLabel()
        for sl_, val, key in ((self.bar_slider, self.bar_value, "bar_transparency"),
                              (self.strip_slider, self.strip_value, "strip_transparency")):
            sl_.setRange(0, TRANSPARENCY_MAX)
            sl_.setSingleStep(5)
            sl_.setPageStep(10)
            sl_.setValue(settings[key])
            val.setMinimumWidth(130)
            sl_.valueChanged.connect(lambda v, k=key, lb=val: self._transp_changed(k, lb, v))
            self._transp_changed(key, val, sl_.value())
        self.adult = Check(tr("Показывать каналы для взрослых (с паролем)"))
        self.adult.setChecked(bool(settings["show_adult"]))
        self.epg_primary = QComboBox()                    # главный EPG: встроенный / сторонний
        self.epg_primary.addItem(tr("Из плейлиста (url-tvg)"), "builtin")
        self.epg_primary.addItem(tr("Сторонний"), "ext")
        self.epg_primary.setCurrentIndex(max(0, self.epg_primary.findData(settings["epg_primary"])))
        self.epg_primary.setToolTip(tr("Чья программа передач основная. Где в главной нет передач, "
                                       "дыры заполняются другой."))
        self.epg_ru = Check(tr("Если встроенная программа не на русском, а сторонняя на русском — "
                               "брать стороннюю"))
        self.epg_ru.setChecked(bool(settings["epg_prefer_ru"]))
        self.days_back = QSpinBox()
        self.days_back.setRange(0, 14)
        self.days_back.setValue(int(settings["epg_days_back"]))
        self.days_fwd = QSpinBox()
        self.days_fwd.setRange(0, 14)
        self.days_fwd.setValue(int(settings["epg_days_forward"]))
        reset_pp = QPushButton(tr("Сбросить родительский пароль"))
        reset_pp.clicked.connect(self._reset_parental)

        def section(text):
            lb = QLabel(text)
            fnt = lb.font()
            fnt.setBold(True)
            fnt.setPointSizeF(fnt.pointSizeF() + 1)
            lb.setFont(fnt)
            lb.setContentsMargins(0, 8, 0, 2)
            return lb

        def pair(slider, label):
            w = QWidget()
            h = QHBoxLayout(w)
            h.setContentsMargins(0, 0, 0, 0)
            h.addWidget(slider, 1)
            h.addWidget(label)
            return w

        # --- источник плейлиста
        win = parent
        has_src = win is not None and hasattr(win, "api")
        src_text = tr("Плейлист M3U: {name}", name=win.api.title()) if has_src else "—"
        self.src_label = QLabel(src_text)
        self.src_label.setTextFormat(Qt.PlainText)
        self.src_label.setWordWrap(True)
        change_src = QPushButton(tr("Сменить"))
        change_src.setToolTip(tr("Вернуться к выбору: файл или прямая ссылка"))
        change_src.clicked.connect(self._change_source)
        change_src.setEnabled(hasattr(win, "change_source"))
        refresh_now = QPushButton(tr("Обновить"))
        refresh_now.setToolTip(tr("Обновить плейлист"))
        refresh_now.clicked.connect(self._refresh_now)
        refresh_now.setEnabled(hasattr(win, "refresh_playlist"))
        # сторонний EPG (дополняет программу из плейлиста)
        self.ext_btn = QPushButton(tr("Настроить…"))
        self.ext_btn.clicked.connect(self._ext_epg)
        self.ext_info = QLabel()
        ext = getattr(win, "ext_epg", None)
        self.ext_btn.setEnabled(ext is not None)
        # проигрыватель: авто (VLC, если есть) / только VLC / встроенный (Qt). Смена — после перезапуска
        from .player import backend_label
        self.backend = QComboBox()
        for k, t in (("auto", tr("Авто: VLC, если есть")), ("vlc", tr("VLC")), ("qt", tr("Встроенный плеер (Qt)"))):
            self.backend.addItem(t, k)
        self.backend.setCurrentIndex(max(0, self.backend.findData(settings["player_backend"])))
        self.backend.setToolTip(tr("Через что показывать видео. Смена — после перезапуска программы"))
        p = getattr(win, "player", None)
        self.backend_info = QLabel(tr("Сейчас: {b}", b=backend_label(p.backend_name)) if p is not None else "")
        self.backend_changed = False
        # встроенный VLC (загрузка и обновление — vlcupdate)
        self.check_upd = Check(tr("Проверять обновления при запуске"))
        self.check_upd.setChecked(bool(settings["check_updates"]))
        self.vlc_btn = QPushButton(tr("Проверить"))
        self.vlc_info = QLabel()
        self.vlc_info.setWordWrap(True)
        self._vlc_upd = getattr(win, "vlc_updater", None)
        if self._vlc_upd is not None:
            self.vlc_btn.clicked.connect(self._vlc_upd.check)
            self._vlc_upd.changed.connect(self._update_vlc)
        self._update_vlc()
        self._update_check()
        from . import modern_settings
        if has_src:
            caption, name = tr("Плейлист M3U"), win.api.title()
        else:
            caption, name = tr("Источник плейлиста"), "—"
        modern_settings.build(self, source_caption=caption, source_name=name, refresh_now=refresh_now,
                              change_src=change_src, reset_pp=reset_pp, tr=tr)
        self._guard_wheel()

    def showEvent(self, e):
        super().showEvent(e)
        from . import theme as T, winframe
        winframe.apply(self, "dialog", T.BORDER)           # системная тень и скругление (Windows 11)

    def done(self, r):
        from . import winframe
        winframe.forget(self)
        super().done(r)

    def _ext_epg(self):
        from .ui_extepg import ExtEpgDialog
        ExtEpgDialog(self.parent(), self).exec()
        self._update_check()

    def _update_check(self):
        win = self.parent()
        ext = getattr(win, "ext_epg", None)
        self.ext_info.setText("—" if ext is None else ext.summary())

    def _guard_wheel(self):
        """Колесо мыши над ползунками и выпадающими списками не меняет значение (его легко задеть,
        прокручивая окно) — вместо этого прокручивается само окно настроек."""
        targets = [self.epg_slider, self.chan_slider, self.bar_slider, self.strip_slider] + \
            self.findChildren(QComboBox)
        self._wheel_guard = _WheelToScroll(self._scroll, self)
        for w in targets:
            w.setFocusPolicy(Qt.StrongFocus)     # клавиатура и мышь — как раньше
            w.installEventFilter(self._wheel_guard)

    # --- плотность
    def _tile_changed(self, _i):
        v = self.tile_size.currentData()
        if v is not None and self.s["tile_size"] != v:
            self.s.data["tile_size"] = v
            self._live()

    def _live(self):
        apply = getattr(self.parent(), "apply_density", None)
        if apply:
            apply()

    def _preset_chosen(self, _i):
        key = self.epg_preset.currentData()
        sp = next((s for k, _, s in D.EPG_PRESETS if k == key), None)
        if sp is not None and sp != self.epg_slider.value():
            self.epg_slider.setValue(sp)

    def _epg_changed(self, v):
        self.epg_value.setText(tr("{v} px", v=v))
        self.epg_value.setToolTip(tr("{v} px · строка {n} px", v=v, n=D.epg_row(v)))
        i = self.epg_preset.findData(D.preset_of(v))
        self.epg_preset.blockSignals(True)
        self.epg_preset.setCurrentIndex(i)
        self.epg_preset.blockSignals(False)
        if self.s["epg_spacing"] != v:
            self.s.data["epg_spacing"] = v          # предпросмотр; на диск — по «ОК»
            self._live()

    def _chan_changed(self, v):
        self.chan_value.setText(tr("{v} px", v=v))
        self.chan_value.setToolTip(tr("{v} px · строка {n} px", v=v, n=D.channel_row(v)))
        if self.s["channel_spacing"] != v:
            self.s.data["channel_spacing"] = v
            self._live()

    def _transp_changed(self, key, label, v):
        v = int(round(v / 5) * 5)
        label.setText(tr("{v} %", v=v))
        label.setToolTip(tr("{v} % (непрозрачная)", v=v) if v == 0 else "")
        if self.s[key] != v:
            self.s.data[key] = v
            apply = getattr(self.parent(), "apply_overlay_opacity", None)
            if apply:
                apply()

    # --- тема: предпросмотр сразу, «Отмена» возвращает
    def _theme_changed(self, _i):
        self.s.data["theme"] = self.theme.currentData()
        apply_theme_now(self.s, self.parent())
        from . import theme as T, winframe
        if self.isVisible():
            winframe.apply(self, "dialog", T.BORDER)

    def _update_vlc(self):
        u = self._vlc_upd
        try:
            if u is None:
                from .player import VLC_SOURCE, VLC_VERSION
                self.vlc_info.setText(tr("Используется VLC из Windows {v}", v=VLC_VERSION)
                                      if VLC_SOURCE == "installed" else "—")
                self.vlc_btn.setEnabled(False)
                return
            self.vlc_info.setText(u.status_text())
            self.vlc_info.setToolTip(u.status_text())
            self.vlc_btn.setText(u.button_text())
            self.vlc_btn.setEnabled(u.can_check())
        except RuntimeError:                           # окно уже закрыто
            pass

    def done(self, r):
        if self._vlc_upd is not None:
            try:
                self._vlc_upd.changed.disconnect(self._update_vlc)
            except (RuntimeError, TypeError):
                pass
        super().done(r)

    def _accent_changed(self, name):
        self.s.data["accent"] = name                    # сразу видно везде
        apply_theme_now(self.s, self.parent())
        if self.styleSheet():                           # современное окно настроек — свои цвета
            from .modern_settings import style
            self.setStyleSheet(style())
        for w in self.findChildren(QWidget):
            w.update()

    def _mica_level_changed(self, v):
        v = int(round(v / 5) * 5)
        self.mica_level_value.setText(tr("{v} %", v=v))
        self.mica_level_value.setToolTip(tr("Сколько обоев просвечивает под окном"))
        if self.s["mica_level"] != v:
            self.s.data["mica_level"] = v
            apply_theme_now(self.s, self.parent())

    def _contrast_changed(self, on):
        self.s.data["text_high_contrast"] = bool(on)
        apply_theme_now(self.s, self.parent())
        if self.styleSheet():
            from .modern_settings import style
            self.setStyleSheet(style())

    def _mica_changed(self, on):
        self.s.data["mica"] = bool(on)                  # сразу видно в главном окне
        apply_theme_now(self.s, self.parent())

    def reject(self):
        if (bool(self.s["mica"]), self.s["accent"], self.s["mica_level"], bool(self.s["text_high_contrast"])) != \
                (self._orig_mica, self._orig_accent, self._orig_mica_level, self._orig_contrast):
            self.s.data["mica"] = self._orig_mica
            self.s.data["accent"] = self._orig_accent
            self.s.data["mica_level"] = self._orig_mica_level
            self.s.data["text_high_contrast"] = self._orig_contrast
            apply_theme_now(self.s, self.parent())
        if (self.s["epg_spacing"], self.s["channel_spacing"]) != self._orig_density \
                or self.s["tile_size"] != self._orig_tile:
            self.s.data["epg_spacing"], self.s.data["channel_spacing"] = self._orig_density
            self.s.data["tile_size"] = self._orig_tile
            self._live()
        if (self.s["bar_transparency"], self.s["strip_transparency"]) != self._orig_transp:
            self.s.data["bar_transparency"], self.s.data["strip_transparency"] = self._orig_transp
            apply = getattr(self.parent(), "apply_overlay_opacity", None)
            if apply:
                apply()
        if self.s["theme"] != self._orig_theme:
            self.s.data["theme"] = self._orig_theme
            apply_theme_now(self.s, self.parent())
        super().reject()

    def _change_source(self):
        """Закрыть настройки (без сохранения изменений) и открыть выбор источника."""
        win = self.parent()
        self.reject()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, win.change_source)

    def _refresh_now(self):
        self.s.data["playlist_refresh"] = self.refresh.currentData()
        self.parent().refresh_playlist()
        QMessageBox.information(self, APP_NAME, tr("Плейлист обновляется — список каналов сейчас загрузится заново"))

    def _reset_parental(self):
        if not self.s.has_parental():
            QMessageBox.information(self, APP_NAME, tr("Пароль не задан"))
            return
        if ask_parental(self.s, self):
            self.s.set_parental(None)
            QMessageBox.information(self, APP_NAME, tr("Родительский пароль сброшен"))

    def _save(self):
        self.language_changed = self.language.currentData() != self.s["language"]
        self.backend_changed = self.backend.currentData() != self.s["player_backend"]
        self.playback_changed = (self.buffer.currentData() != self.s["buffer_ms"]
                                 or self.quality.currentData() != self.s["video_quality"]
                                 or self.normalize.isChecked() != bool(self.s["normalize_volume"]))
        self.s.data.update(language=self.language.currentData(), buffer_ms=self.buffer.currentData(),
            video_quality=self.quality.currentData(), fs_hide_ms=self.fs_hide.currentData(),
            window_keep_bar=self.keep_bar.isChecked(), mica=self.mica.isChecked(),
            accent=self.accent.value(), tile_size=self.tile_size.currentData(),
            player_backend=self.backend.currentData(),
            mica_level=int(round(self.mica_level.value() / 5) * 5),
            text_high_contrast=self.high_contrast.isChecked(),
            normalize_volume=self.normalize.isChecked(), remember_volume=self.remember_vol.isChecked(),
            remember_ratio=self.remember_ratio.isChecked(),
            theme=self.theme.currentData(), restore_group=self.restore_group.isChecked(),
            playlist_refresh=self.refresh.currentData(),
            open_startup=self.startup.isChecked(),
            show_adult=self.adult.isChecked(),
            epg_days_back=self.days_back.value(), epg_days_forward=self.days_fwd.value(),
            epg_primary=self.epg_primary.currentData(), epg_prefer_ru=self.epg_ru.isChecked(),
            check_updates=self.check_upd.isChecked())
        self.s.save()
        self.accept()


def show_about(parent, backend: str = "") -> None:
    from .errlog_ui import AboutDialog
    AboutDialog(parent, backend).exec()


def apply_theme_now(settings: Settings, window=None) -> None:
    """Применить тему из настроек ко всему приложению и перерисовать главное окно."""
    from PySide6.QtWidgets import QApplication
    from . import theme
    app = QApplication.instance()
    if app is None:
        return
    from . import mica
    mica.backdrop().set_enabled(bool(settings["mica"]), settings["mica_level"])   # серый текст — под фон
    theme.apply_app_theme(app, settings["theme"], settings["accent"], bool(settings["text_high_contrast"]))
    if window is not None and hasattr(window, "apply_theme"):
        window.apply_theme()


def open_url(url: str):
    QDesktopServices.openUrl(QUrl(url))
