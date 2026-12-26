"""Точка входа GUI."""
from __future__ import annotations

import sys
from importlib import resources


def choose_provider(settings):
    """Источник при запуске: последний открытый плейлист, иначе — окно выбора
    «Файл / Прямая ссылка». None — пользователь закрыл окно выбора."""
    from .local import LocalProvider
    from .sources import SourceDialog
    src = settings["source"]
    if src.get("type") == "m3u":
        prov = LocalProvider(settings)
        prov.current_id = src.get("id")
        return prov                       # загрузит главное окно; ошибку покажет там же
    dlg = SourceDialog(settings)
    return dlg.provider if dlg.exec() else None


def main() -> int:
    import time
    t_start = time.monotonic()
    if "--install-vlc" in sys.argv:                 # из установщика: только загрузка VLC
        from .vlcinstall_ui import run
        return run(sys.argv)
    from . import errlog
    errlog.install(session=False)         # журнал ошибок: исключения, вылеты, аварийные завершения
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import QApplication

    from PySide6.QtCore import QEvent, QObject, Qt

    from . import APP_ID, APP_NAME
    from .storage import Settings

    settings = Settings()
    from .extepg import drop_retired, seed_defaults, seed_extras
    seed_defaults(settings)               # EPG из установщика (галочка «рекомендуемые EPG»)
    drop_retired(settings)                # убранные из программы источники — удалить у старых установок, один раз
    seed_extras(settings)                 # дополнительные источники — один раз, выключенными
    # элементы поверх видео — отдельные «родные» окна; соседей при этом родными не делать
    QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
    # масштаб Windows 125 % / 150 % — без округления до целого (иначе окно и видео «промахиваются»
    # на пиксель-другой, особенно на ноутбуках); значение Qt 6 по умолчанию, задано явно
    from PySide6.QtGui import QGuiApplication
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    from PySide6.QtCore import qInstallMessageHandler
    qInstallMessageHandler(errlog.qt_message)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ID)
    # одна копия программы: если уже запущена — показать её окно и выйти
    from . import single
    instance = single.acquire(lambda: single.bring_to_front(app))
    if instance is None:
        return 0
    app._bi_instance = instance

    def _quitting():
        # окно закрыто — сразу отпустить «одну копию»: новый запуск откроет окно, даже пока эта
        # копия ещё останавливает поток (до нескольких секунд)
        app._bi_closing = True
        errlog.session_ended()
        instance.release()
    app.aboutToQuit.connect(_quitting)
    errlog.begin_session()

    def _startup_report():
        """Медленный запуск — в журнал: сколько всего и сколько из этого libVLC (для «почему долго»)."""
        try:
            from . import player
            total = time.monotonic() - t_start
            if total > 5 or player.VLC_LOAD_SECONDS > 2:
                from .i18n import tr
                errlog.write("playback", tr("Запуск программы занял {t} с", t=f"{total:.1f}"),
                             tr("libVLC загружался {s} с", s=f"{player.VLC_LOAD_SECONDS:.1f}")
                             + f" ({player.VLC_SOURCE or 'qt'} {player.VLC_VERSION})")
        except Exception:
            pass
    errlog.watch_hangs(app)               # зависание — стек всех потоков в журнал
    try:
        ic = QIcon(str(resources.files("bestiptv").joinpath("assets/icon.ico")))
        ic.addFile(str(resources.files("bestiptv").joinpath("assets/icon.png")))
        app.setWindowIcon(ic)
    except Exception:
        pass

    from . import i18n, theme
    i18n.set_language(i18n.resolve(settings["language"]))
    i18n.install_qt_translator(app)
    app.setStyle("Fusion")
    theme.load_fonts()
    app.setFont(theme.font(9.5))
    theme.apply_app_theme(app, settings["theme"], settings["accent"], bool(settings["text_high_contrast"]))

    class _Frames(QObject):
        """Системная рамка обычных окон (диалоги) — тёмная или светлая по теме."""

        def eventFilter(self, obj, e):
            if e.type() == QEvent.Show and getattr(obj, "isWindow", None) and obj.isWindow() \
                    and not (obj.windowFlags() & Qt.FramelessWindowHint):
                theme.dark_titlebar(obj)
            return False

    app._frames = _Frames(app)
    app.installEventFilter(app._frames)

    provider = choose_provider(settings)
    if provider is None:
        errlog.session_ended()
        instance.release()
        return 0
    from .modern import ModernWindow
    resume = dict(settings["restart_resume"])         # перезапуск из программы — тот же канал
    if resume:
        settings["restart_resume"] = {}
    win = ModernWindow(provider, settings, resume=resume or None)
    app._bi_window = win
    win.show()

    def system_scheme_changed(*_):
        """Тема «Как в системе»: Windows переключилась на светлую/тёмную — следуем сразу."""
        if settings["theme"] == "system":
            theme.apply_app_theme(app, "system")
            current = getattr(app, "_bi_window", None) or win      # окно могли пересоздать (смена языка)
            current.apply_theme()

    try:
        app.styleHints().colorSchemeChanged.connect(system_scheme_changed)
    except Exception:
        pass
    from PySide6.QtCore import QTimer
    QTimer.singleShot(0, _startup_report)          # окно уже показано
    code = app.exec()
    from .dialogs import shutdown_async
    shutdown_async()
    # штатный выход и «одна копия» — уже в _quitting (aboutToQuit); снова не звать: новая копия
    # могла уже запуститься, и её метку сеанса удалять нельзя
    instance.release()
    from .player import wait_stopped
    stopped = wait_stopped(3.0)
    if getattr(app, "_bi_restart", False):          # «Перезапустить» — новая копия программы
        _start_again()
    if not stopped:                       # поток VLC так и не остановился (завис 4K) — не ждём его
        import os
        sys.stdout and sys.stdout.flush()
        os._exit(code)
    return code


def _start_again() -> None:
    """Запустить программу заново тем же способом (BestIPTV.exe или python run_bestiptv.py)."""
    from PySide6.QtCore import QProcess
    if getattr(sys, "frozen", False):
        QProcess.startDetached(sys.executable, sys.argv[1:])
    else:
        QProcess.startDetached(sys.executable, sys.argv)


if __name__ == "__main__":
    sys.exit(main())
