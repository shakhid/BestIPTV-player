"""Одна копия программы.

Первая копия держит файл-замок (QLockFile в папке настроек) и локальный сервер (QLocalServer —
именованный канал Windows). Вторая копия замок не получает: подключается к серверу, просит
показать окно и сразу завершается. Первая копия разворачивает свёрнутое окно и выводит его на
передний план.

Замок, а не только сервер: если две копии запущены одновременно, обе увидели бы «сервера нет».
Замок от упавшей копии (процесс умер) QLockFile определяет и забирает сам."""
from __future__ import annotations

import getpass
import hashlib
import sys

from PySide6.QtCore import QLockFile, QObject, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from . import APP_ID

MESSAGE = b"activate"
SHOWN = b"shown"          # ответ первой копии: окно показано — второй копии можно выходить
CLOSING = b"closing"      # первая копия закрывается (окна уже нет) — второй надо запуститься самой


def server_name() -> str:
    try:
        user = getpass.getuser()
    except Exception:
        user = "user"
    return f"{APP_ID}-" + hashlib.sha1(user.encode("utf-8", "replace")).hexdigest()[:12]


def _allow_foreground() -> None:
    """Windows не даёт чужому процессу выйти на передний план; вторая копия разрешает это первой."""
    if sys.platform.startswith("win"):
        try:
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(-1)        # ASFW_ANY
        except Exception:
            pass


def notify_running(name: str | None = None, timeout_ms: int = 3000) -> bool:
    """Попросить уже запущенную копию показать окно. True — она показала окно (этой копии — выйти).
    False — копии нет, она закрывается (окна уже нет) или не отвечает (зависла): запускаться самой.
    Раньше «подключились — значит показала»: если первая копия как раз закрывалась, её окно не
    появлялось, а вторая выходила — программа «не запускалась с первого раза»."""
    name = name or server_name()
    _allow_foreground()
    import time
    end = time.monotonic() + timeout_ms / 1000
    while time.monotonic() < end:                       # первая копия могла ещё не открыть сервер
        s = QLocalSocket()
        s.connectToServer(name)
        if s.waitForConnected(300):
            s.write(MESSAGE)
            s.flush()
            s.waitForBytesWritten(1000)
            reply = b""
            t_end = time.monotonic() + 1.5
            while time.monotonic() < t_end and SHOWN not in reply and CLOSING not in reply:
                if s.waitForReadyRead(100):
                    reply += bytes(s.readAll())
                elif s.state() != QLocalSocket.ConnectedState:
                    break
            s.disconnectFromServer()
            return SHOWN in reply
        time.sleep(0.1)
    return False


class SingleInstance(QObject):
    """Владелец замка и сервера в первой копии. activate — что сделать по просьбе второй."""

    def __init__(self, lock: QLockFile, name: str, activate):
        super().__init__()
        self.lock, self.name, self.activate = lock, name, activate
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)   # только этот пользователь
        QLocalServer.removeServer(name)                  # остаток от упавшей копии
        self.server.listen(name)
        self.server.newConnection.connect(self._incoming)

    def _incoming(self):
        while self.server.hasPendingConnections():
            s = self.server.nextPendingConnection()
            s.readyRead.connect(lambda s=s: self._read(s))
            s.disconnected.connect(s.deleteLater)
            if s.bytesAvailable():
                self._read(s)

    def _read(self, s):
        data = bytes(s.readAll())
        if MESSAGE in data:
            shown = self.alive()
            s.write(SHOWN if shown else CLOSING)
            s.flush()
            if shown:
                QTimer.singleShot(0, self.activate)

    def alive(self) -> bool:
        """Окно программы есть (не закрывается)."""
        if self.released:
            return False
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app is None or getattr(app, "_bi_closing", False):
            return False
        return any(w.isWindow() and w.isVisible() for w in QApplication.topLevelWidgets())

    released = False

    def release(self):
        """Отпустить замок (можно звать повторно). Зовётся, как только окно закрылось, — новая копия
        может запуститься, пока эта ещё останавливает поток VLC."""
        if self.released:
            return
        self.released = True
        self.server.close()
        self.lock.unlock()


def acquire(activate, lock_path: str | None = None, name: str | None = None) -> SingleInstance | None:
    """Первая копия — SingleInstance (держать до выхода). Уже запущена — None: окно той копии
    показано, эту копию нужно завершить."""
    from .storage import config_dir
    name = name or server_name()
    lock = QLockFile(lock_path or str(config_dir() / "instance.lock"))
    lock.setStaleLockTime(0)                            # замок живого процесса не «протухает» по времени
    if lock.tryLock(0):
        return SingleInstance(lock, name, activate)
    if lock.error() == QLockFile.LockFailedError:
        lock.removeStaleLockFile()                      # процесс-владелец умер — замок забираем
        if lock.tryLock(0):
            return SingleInstance(lock, name, activate)
    if notify_running(name):
        return None
    # копия закрывается — подождать, пока отпустит замок (обычно доли секунды)
    import time
    end = time.monotonic() + 5
    while time.monotonic() < end:
        if lock.tryLock(100):
            return SingleInstance(lock, name, activate)
    # копия держит замок, но не отвечает (зависла) — лучше открыть новую, чем не открыть ничего
    return SingleInstance(lock, name, activate)


def bring_to_front(app) -> None:
    """Показать окно программы: главное (или открытый диалог), развернуть из свёрнутого
    (в прежнее состояние: развёрнутое остаётся развёрнутым)."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    w = QApplication.activeModalWidget() or getattr(app, "_bi_window", None)
    if w is None or not w.isVisible():
        w = next((x for x in QApplication.topLevelWidgets()
                  if x.isVisible() and x.isWindow() and not (x.windowFlags() & Qt.Popup) == Qt.Popup), None)
    if w is None:
        return
    if sys.platform.startswith("win"):
        try:
            import ctypes
            u = ctypes.windll.user32
            hwnd = ctypes.c_void_p(int(w.winId()))
            if u.IsIconic(hwnd):
                u.ShowWindow(hwnd, 9)                  # SW_RESTORE — с анимацией и прежним размером
            u.SetForegroundWindow(hwnd)
        except Exception:
            pass
    if w.isMinimized():
        w.setWindowState((w.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
    w.show()
    w.raise_()
    w.activateWindow()
