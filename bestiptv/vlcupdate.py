"""Загрузка и обновление встроенного VLC в фоне (см. vlcdist): при запуске — раз в неделю, если
VLC не установлен в Windows; и по кнопке в настройках. Новая версия включается после перезапуска."""
from __future__ import annotations

import sys
import threading
import time

from PySide6.QtCore import QObject, Signal

from . import vlcdist
from .i18n import tr

RETRY_AFTER_FAIL = 3600       # не получилось — снова не раньше чем через час
OFFER_AGAIN = 30 * 86400      # «Не сейчас» — снова предложить через 30 дней


class VlcUpdater(QObject):
    changed = Signal()            # состояние поменялось (для окна настроек)
    ready = Signal(str)           # загружена новая версия (включится после перезапуска)
    failed = Signal(str)          # загрузка не удалась (понятная причина)
    offer = Signal()              # VLC ещё нет — предложить скачать (не качать без спроса)
    _progress = Signal(int)
    _done = Signal(object, object)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.busy = False
        self.percent = 0
        self.target = ""              # версия, которая качается
        self.pending = ""             # загружена, ждёт перезапуска
        self.error = ""
        self.checked_now = False      # проверяли в этом запуске — обновлений нет
        self.got, self.total = 0, 0   # скачано / всего, байт
        self.manual = False           # проверку запустили кнопкой (ошибку показать обязательно)
        self._cancel = False
        self._progress.connect(self._on_progress)
        self._done.connect(self._on_done)

    # ----------------------------------------------------------------- состояние
    @staticmethod
    def supported() -> bool:
        return sys.platform.startswith("win")

    @staticmethod
    def using() -> tuple[str, str]:
        from . import player
        return player.VLC_SOURCE, player.VLC_VERSION

    def status_text(self) -> str:
        src, ver = self.using()
        if self.busy:
            return tr("Загрузка VLC {v}: {p} %", v=self.target or "…", p=self.percent) if self.target \
                else tr("Проверка обновлений…")
        if self.s["player_backend"] == "qt":
            return tr("Не используется: выбран встроенный плеер")
        if self.pending:
            return tr("VLC {v} загружен — включится после перезапуска программы", v=self.pending)
        if src == "installed":
            return tr("Используется VLC из Windows {v}", v=ver)
        if self.error:
            return tr("Не удалось загрузить VLC: {e}", e=self.error)
        if src == "builtin":
            return tr("Встроенный VLC {v}", v=ver) + (" · " + tr("обновлений нет") if self.checked_now else "")
        if not self.supported():
            return tr("Только для Windows")
        b = vlcdist.builtin()
        if b:
            return tr("VLC {v} загружен — включится после перезапуска программы", v=b[0])
        return tr("Не загружен (≈40 МБ с videolan.org)")

    def button_text(self) -> str:
        src, _ = self.using()
        return tr("Проверить") if src == "builtin" or vlcdist.builtin() else tr("Скачать")

    def can_check(self) -> bool:
        return (self.supported() and not self.busy and self.using()[0] != "installed"
                and self.s["player_backend"] != "qt")

    def check_manual(self) -> None:
        self.manual = True
        self.check()

    def sizes_text(self) -> str:
        mb = lambda b: f"{b / 1048576:.0f}"            # noqa: E731
        if self.total:
            return tr("{got} из {total} МБ", got=mb(self.got), total=mb(self.total))
        return tr("{got} МБ", got=mb(self.got)) if self.got else ""

    @staticmethod
    def friendly(err: Exception) -> str:
        import urllib.error
        text = str(err)
        if isinstance(err, (urllib.error.URLError, TimeoutError, ConnectionError, OSError)) \
                and not isinstance(err, ValueError):
            return tr("нет связи с videolan.org")
        if "sha256" in text:
            return tr("файл повреждён при загрузке")
        if "signature" in text:
            return tr("подпись файла не прошла проверку")
        return text[:120] or err.__class__.__name__

    # ----------------------------------------------------------------- запуск
    def auto(self) -> None:
        """При запуске: убрать старые версии; если пора — проверить и скачать."""
        if not self.supported() or self.using()[0] == "installed" or self.s["player_backend"] == "qt":
            return
        src, ver = self.using()
        threading.Thread(target=vlcdist.cleanup, args=({ver} if src == "builtin" else set(),),
                         daemon=True, name="vlc-cleanup").start()
        last = float(self.s["vlc_checked"] or 0)
        if vlcdist.builtin() is None:
            # VLC ещё не скачан (в установщике галочку не отметили): «Авто» — предложить, не качать
            # без спроса; «VLC» выбран явно — скачать
            if self.s["player_backend"] == "vlc":
                self.check()
            elif time.time() - float(self.s["vlc_offer_declined"] or 0) >= OFFER_AGAIN:
                self.offer.emit()
            return
        if time.time() - last >= vlcdist.CHECK_EVERY or not vlcdist.cache_ok(vlcdist.builtin()[1]):
            # обновление уже скачанного — само; VLC без кэша модулей (скачан прежней версией, медленный
            # запуск) — скачать заново с кэшем сразу
            self.check()

    def check(self) -> None:
        if not self.can_check():
            return
        self.busy, self.percent, self.target, self.error = True, 0, "", ""
        self.got, self.total = 0, 0
        self._cancel = False
        self.changed.emit()
        threading.Thread(target=self._work, daemon=True, name="vlc-update").start()

    def cancel(self) -> None:
        self._cancel = True

    def _work(self):
        try:
            latest = vlcdist.latest_version()
            have = vlcdist.builtin()
            if have and vlcdist.vkey(have[0]) >= vlcdist.vkey(latest) and vlcdist.cache_ok(have[1]):
                self._done.emit(None, None)
                return
            self.target = latest
            self._progress.emit(0)
            vlcdist.download(latest, self._progress.emit, lambda: self._cancel, self._sizes)
            self._done.emit(latest, None)
        except Exception as e:                       # noqa: BLE001 — показываем причину в настройках
            self._done.emit(None, e)

    def _sizes(self, got: int, total: int):
        self.got, self.total = got, total             # (из потока — только числа; показ — по _progress)

    def _on_progress(self, p: int):
        self.percent = p
        self.changed.emit()

    def _on_done(self, version, err):
        self.busy = False
        now = time.time()
        if err is not None:
            self.error = self.friendly(err)
            self.s.data["vlc_checked"] = now - vlcdist.CHECK_EVERY + RETRY_AFTER_FAIL
            from . import errlog
            errlog.write("error", "VLC: " + tr("не удалось загрузить встроенный VLC"), self.error)
        else:
            self.s.data["vlc_checked"] = now
            if version:
                self.pending = version
                self.ready.emit(version)
            else:
                self.checked_now = True
        try:
            self.s.save()
        except Exception:
            pass
        self.changed.emit()
        if err is not None:
            self.failed.emit(self.error)
        self.manual = False
