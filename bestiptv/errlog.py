"""Журнал ошибок: %APPDATA%\\BestIPTV\\error.log.

Что записывается:
- необработанные исключения (в том числе в фоновых потоках) — с полным стеком;
- аварийное завершение (вылет внутри Qt/VLC/Python) — стек всех потоков от faulthandler;
- «отказ работы»: программа закрылась не сама (снята в Диспетчере задач, зависла, выключение
  питания) — это видно при следующем запуске по оставшейся метке сеанса;
- ошибки воспроизведения и неудачное переподключение — коротко, одной записью;
- критические сообщения Qt.

Каждая запись начинается строкой «=== 2026-10-25 11:08:03 | вид | заголовок», дальше — подробности.
Текст без заголовка (дамп faulthandler при вылете, записи старых версий) разбирается как
отдельная запись. Файл ограничен 1 МБ (старая часть — в error.log.1)."""
from __future__ import annotations

import datetime as dt
import faulthandler
import os
import sys
import threading
import traceback
from dataclasses import dataclass, field
from pathlib import Path

LOG_LIMIT = 1024 * 1024
HEADER = "=== "
KINDS = ("crash", "error", "freeze", "playback", "qt", "info")

_log = None
_path: Path | None = None
_lock = threading.Lock()


def log_path() -> Path:
    from .storage import config_dir
    return config_dir() / "error.log"


def _marker() -> Path:
    from .storage import config_dir
    return config_dir() / "running.lock"


def install(session: bool = True) -> None:
    """Включить журнал: перехват исключений, дамп при вылете, проверка прошлого сеанса."""
    global _log, _path
    _path = log_path()
    try:
        if _path.exists() and _path.stat().st_size > LOG_LIMIT:
            _path.replace(_path.with_name("error.log.1"))
        _log = open(_path, "a", encoding="utf-8", buffering=1)
    except OSError:
        _log = None
        return
    if getattr(sys, "frozen", False) or sys.stderr is None:
        sys.stderr = _log                      # в exe нет консоли: всё, что печатается в stderr — в журнал
        if sys.stdout is None:
            sys.stdout = _log
    faulthandler.enable(_log, all_threads=True)
    sys.excepthook = lambda tp, val, tb: exception("error", tr_("Необработанная ошибка"), (tp, val, tb))
    threading.excepthook = lambda a: exception(
        "error", tr_("Ошибка в фоновом потоке «{name}»", name=getattr(a.thread, "name", "?")),
        (a.exc_type, a.exc_value, a.exc_traceback))
    if session:
        _check_previous_session()


def begin_session() -> None:
    """Отметить начало сеанса (и записать, если прошлый завершился аварийно). Вызывать, когда
    ясно, что эта копия программы — единственная."""
    _check_previous_session()


def tr_(text: str, **kw) -> str:
    try:
        from .i18n import tr
        return tr(text, **kw)
    except Exception:
        return text.format(**kw) if kw else text


def _check_previous_session() -> None:
    m = _marker()
    try:
        if m.exists():
            started = m.read_text("utf-8").strip()
            crashed = _tail_has_crash()
            write("crash" if crashed else "freeze",
                  tr_("Программа аварийно закрылась") if crashed else
                  tr_("Прошлый запуск завершился не штатно"),
                  tr_("Запуск: {when}", when=started) + "\n" + (
                      tr_("Подробности — в предыдущей записи «Сбой программы».") if crashed else
                      tr_("Программа не закрылась сама: зависла и была снята, компьютер выключился "
                          "или процесс завершили принудительно.")))
        from . import __version__
        m.write_text(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} · {__version__}", "utf-8")
    except OSError:
        pass


def _tail_has_crash() -> bool:
    """Последний сеанс оставил дамп faulthandler (без заголовка записи)?"""
    try:
        text = log_path().read_text("utf-8", errors="replace")[-200_000:]
    except OSError:
        return False
    last = text.rfind("\n" + HEADER)
    tail = text[last + 1:] if last >= 0 else text
    after_header = tail.split("\n", 1)[1] if tail.startswith(HEADER) and "\n" in tail else tail
    return "Fatal Python error" in after_header or "Windows fatal exception" in after_header


HANG_SECONDS = 8
_hang = None


def watch_hangs(app) -> None:
    """Сторож зависаний: главный поток раз в секунду отмечается; если отметки нет дольше
    HANG_SECONDS, в журнал записывается стек всех потоков — видно, где именно программа встала
    (окно Windows «Программа не отвечает» сам журнал не пополняет). Одна запись на зависание."""
    global _hang
    if _hang is not None:
        return
    import time
    from PySide6.QtCore import QTimer
    beat = [time.monotonic()]
    timer = QTimer(app)
    timer.setInterval(1000)
    timer.timeout.connect(lambda: beat.__setitem__(0, time.monotonic()))
    timer.start()

    def watch():
        reported = False
        while True:
            time.sleep(2)
            idle = time.monotonic() - beat[0]
            if idle < HANG_SECONDS:
                reported = False
                continue
            if reported:
                continue
            reported = True
            write("freeze", tr_("Программа не отвечает {s} с", s=int(idle)),
                  tr_("Состояние всех потоков программы в момент зависания:"))
            with _lock:
                try:
                    if _log is not None:
                        faulthandler.dump_traceback(_log, all_threads=True)
                        _log.flush()
                except (OSError, ValueError):
                    pass

    _hang = (timer, threading.Thread(target=watch, name="hang-watch", daemon=True))
    _hang[1].start()


def session_ended() -> None:
    """Штатный выход — метку сеанса убрать."""
    try:
        _marker().unlink()
    except OSError:
        pass


def write(kind: str, title: str, details: str = "") -> None:
    """Добавить запись в журнал (из любого потока)."""
    if kind not in KINDS:
        kind = "error"
    line = f"{HEADER}{dt.datetime.now():%Y-%m-%d %H:%M:%S} | {kind} | {' '.join(title.split())}\n"
    body = details.rstrip() + "\n" if details.strip() else ""
    with _lock:
        if _log is not None:
            try:
                _log.write(line + body)
                _log.flush()
                return
            except (OSError, ValueError):
                pass
        try:
            with open(log_path(), "a", encoding="utf-8") as f:
                f.write(line + body)
        except OSError:
            pass


def exception(kind: str, title: str, exc_info=None) -> None:
    exc_info = exc_info or sys.exc_info()
    details = "".join(traceback.format_exception(*exc_info)) if exc_info and exc_info[0] else ""
    if exc_info and exc_info[1] is not None:
        title = f"{title}: {type(exc_info[1]).__name__}: {str(exc_info[1])[:200]}"
    write(kind, title, details)


def qt_message(mode, context, message: str) -> None:
    """Обработчик сообщений Qt: в журнал — только критические и фатальные."""
    from PySide6.QtCore import QtMsgType
    if mode in (QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        write("qt", message[:300], f"{getattr(context, 'file', '') or ''}:{getattr(context, 'line', 0)}")
    elif os.environ.get("BESTIPTV_QT_DEBUG"):
        sys.__stderr__ and sys.__stderr__.write(message + "\n")


# --------------------------------------------------------------------------- чтение
@dataclass
class Entry:
    when: str            # «2026-10-25 11:08:03» или «» (старые записи)
    kind: str            # crash | error | freeze | playback | qt | info
    title: str
    details: str = ""
    raw: list[str] = field(default_factory=list)


def _classify(lines: list[str]) -> Entry:
    text = "\n".join(lines).strip("\n")
    crash = "Fatal Python error" in text or "Windows fatal exception" in text
    first = next((ln.strip() for ln in lines if ln.strip()), "")
    if crash:
        reason = next((ln.strip() for ln in lines if "Fatal Python error" in ln or "Windows fatal" in ln), first)
        return Entry("", "crash", tr_("Сбой программы") + f" — {reason}", text)
    last = next((ln.strip() for ln in reversed(lines) if ln.strip() and not ln.startswith(" ")), first)
    return Entry("", "error", last[:200] or first[:200], text)


_CHAIN = ("During handling of the above exception", "The above exception was the direct cause")


def _split_loose(lines: list[str]) -> list[list[str]]:
    """Текст без заголовков → отдельные ошибки: каждая «Traceback…» (кроме связанных цепочкой
    «During handling…») и каждый «Fatal Python error» начинают новую."""
    out: list[list[str]] = []
    cur: list[str] = []
    prev = ""
    for ln in lines:
        starts = (ln.startswith("Traceback (most recent call last)") and not prev.startswith(_CHAIN)) \
            or "Fatal Python error" in ln or "Windows fatal exception" in ln
        if starts and any(x.strip() for x in cur):
            out.append(cur)
            cur = []
        cur.append(ln)
        if ln.strip():
            prev = ln.strip()
    if any(x.strip() for x in cur):
        out.append(cur)
    return out


def read_entries(limit: int = 500) -> list[Entry]:
    """Записи журнала (error.log.1 + error.log), новые — первыми."""
    text = ""
    p = log_path()
    for f in (p.with_name("error.log.1"), p):
        try:
            t = f.read_text("utf-8", errors="replace")
        except OSError:
            continue
        text += t if t.endswith("\n") or not t else t + "\n"
    entries: list[Entry] = []
    cur: Entry | None = None           # запись с заголовком
    loose: list[str] = []              # текст без заголовка (дамп при вылете, старые версии)
    last_when = ""

    def close_loose():
        nonlocal loose
        for chunk in _split_loose(loose):
            e = _classify(chunk)
            e.when = last_when
            entries.append(e)
        loose = []

    for ln in text.split("\n"):
        if ln.startswith(HEADER):
            if cur is not None:
                entries.append(cur)
            close_loose()
            parts = ln[len(HEADER):].split(" | ", 2)
            cur = Entry(parts[0].strip(), parts[1].strip(), parts[2].strip()) if len(parts) == 3 \
                else Entry("", "error", ln[len(HEADER):].strip())
            last_when = cur.when or last_when
            continue
        if cur is not None and ("Fatal Python error" in ln or "Windows fatal exception" in ln):
            entries.append(cur)            # дамп при вылете — отдельная запись, а не продолжение этой
            cur = None
        if cur is not None:
            cur.details += ln + "\n"
        else:
            loose.append(ln)
    if cur is not None:
        entries.append(cur)
    close_loose()
    for e in entries:
        e.details = e.details.strip("\n")
    entries.reverse()
    return entries[:limit]


def clear() -> None:
    p = log_path()
    with _lock:
        for f in (p, p.with_name("error.log.1")):
            try:
                if f == p and _log is not None:
                    _log.seek(0)
                    _log.truncate()
                else:
                    f.unlink()
            except (OSError, ValueError):
                try:
                    f.write_text("", "utf-8")
                except OSError:
                    pass
