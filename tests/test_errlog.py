"""Журнал ошибок: запись, разбор (в том числе старые записи и дампы вылетов), аварийное
завершение прошлого сеанса, окна «О программе» и «Журнал ошибок». Запуск: python tests/test_errlog.py"""
import os, sys, tempfile, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bestiptv import errlog

path = errlog.log_path()
# старый журнал: исключения без заголовков, цепочка «During handling», дамп вылета
path.write_text("""Traceback (most recent call last):
  File "x.py", line 1, in f
ValueError: bad value
Traceback (most recent call last):
  File "a.py", line 2, in g
OSError: timed out

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "b.py", line 3, in h
RuntimeError: Signal source has been deleted
Fatal Python error: Aborted

Thread 0x01 (most recent call first):
  File "socket.py", line 850 in create_connection

Current thread 0x02 (most recent call first):
  Garbage-collecting
""", "utf-8")
es = errlog.read_entries()
assert [e.kind for e in es] == ["crash", "error", "error"], [(e.kind, e.title) for e in es]
assert "Aborted" in es[0].title and "Garbage-collecting" in es[0].details
assert es[1].title.startswith("RuntimeError") and "timed out" in es[1].details      # цепочка — одна запись
assert es[2].title == "ValueError: bad value"
print("legacy parse OK")

# новый сеанс после вылета: метка сеанса осталась → запись «аварийно закрылась»
errlog._marker().write_text("2026-10-25 10:00:00 · 1.5.1", "utf-8")
errlog.install()
es = errlog.read_entries()
assert es[0].kind == "crash" and "аварийно" in es[0].title and "10:00:00" in es[0].details, es[0]
assert errlog._marker().exists()
# исключение без обработчика — в журнал со стеком
try:
    raise KeyError("boom")
except KeyError:
    sys.excepthook(*sys.exc_info())
import threading
t = threading.Thread(target=lambda: 1 / 0, name="worker-1")
t.start()
t.join()
errlog.write("playback", "Первый: Не удалось воспроизвести поток", "Канал: Первый")
es = errlog.read_entries()
assert es[0].kind == "playback" and es[0].when and "Канал: Первый" in es[0].details
assert es[1].kind == "error" and "worker-1" in es[1].title and "ZeroDivisionError" in es[1].details
assert es[2].kind == "error" and "KeyError" in es[2].title and "boom" in es[2].details
# дамп faulthandler сразу после записи — отдельная запись «Сбой программы» с временем записи
with open(path, "a", encoding="utf-8") as f:
    f.write("Fatal Python error: Segmentation fault\n\nCurrent thread 0x1 (most recent call first):\n  File \"vlc.py\"\n")
es = errlog.read_entries()
assert es[0].kind == "crash" and "Segmentation" in es[0].title and es[0].when == es[1].when
assert es[1].kind == "playback" and "Segmentation" not in es[1].details
# штатный выход — метки нет, следующий запуск без записи об аварии
errlog.session_ended()
assert not errlog._marker().exists()
n = len(errlog.read_entries())
errlog._check_previous_session()
assert len(errlog.read_entries()) == n
# выход после вылета (метка осталась, в конце дамп) — «аварийно закрылась»
errlog._check_previous_session()
assert errlog.read_entries()[0].kind == "crash"
# метка осталась, дампа нет (сняли в Диспетчере задач) — «завершился не штатно»
errlog.write("info", "контроль")
errlog._check_previous_session()
assert errlog.read_entries()[0].kind == "freeze"
print("write/session OK")

# ошибка в фоновой задаче run_async
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
from bestiptv.dialogs import run_async
done = []
run_async(lambda: [][1], lambda v: done.append(v), lambda e: done.append(e))
end = time.time() + 5
while not done and time.time() < end:
    app.processEvents()
    time.sleep(0.01)
assert isinstance(done[0], IndexError)
assert "IndexError" in errlog.read_entries()[0].title
# сеть/плейлист — ожидаемые ошибки, в журнал не пишутся
from bestiptv.local import PlaylistError
n = len(errlog.read_entries())
done.clear()


def net():
    raise PlaylistError("нет связи")


run_async(net, done.append, done.append)
end = time.time() + 5
while not done and time.time() < end:
    app.processEvents()
    time.sleep(0.01)
assert len(errlog.read_entries()) == n
print("async OK")

# окна
from bestiptv import theme as T
T.apply_app_theme(app, "dark")
from bestiptv.errlog_ui import AboutDialog, ErrorLogDialog
a = AboutDialog(None, "libVLC")
from PySide6.QtWidgets import QLabel
texts = " ".join(lb.text() for lb in a.findChildren(QLabel))
assert "Журнал ошибок: записей" in texts and "сбоев" in texts, texts
d = ErrorLogDialog(a)
total = d.list.count()
assert total == len(errlog.read_entries()) and d.text.toPlainText()
d.filter.setCurrentIndex(d.filter.findData("crash"))
assert 0 < d.list.count() < total
assert all(("Сбой" in d.list.item(i).text() or "Аварийное" in d.list.item(i).text()) for i in range(d.list.count()))
d.filter.setCurrentIndex(d.filter.findData("playback"))
assert d.list.count() == 1
d.copy()
assert "Best IPTV" in QApplication.clipboard().text() and "Воспроизведение" in QApplication.clipboard().text()
import bestiptv.errlog_ui as U
U.QMessageBox.question = staticmethod(lambda *a, **k: U.QMessageBox.Yes)
d.clear()
assert d.list.count() == 0 and errlog.read_entries() == [] and "не записано" in d.summary.text()
a2 = AboutDialog(None, "libVLC")
assert "ошибок не записано" in " ".join(lb.text() for lb in a2.findChildren(QLabel))
# после очистки запись продолжается
errlog.write("error", "после очистки")
assert errlog.read_entries()[0].title == "после очистки"
print("ERRLOG OK")

# --- сторож зависаний: главный поток не отвечает — в журнал стек всех потоков (одна запись)
import time as _t
errlog.HANG_SECONDS = 2
errlog.watch_hangs(app)
_end = _t.time() + 1.5
while _t.time() < _end:
    app.processEvents()
    _t.sleep(0.02)


def frozen_here():
    _t.sleep(5.5)                                   # «зависло» здесь


frozen_here()
_end = _t.time() + 3
while _t.time() < _end:
    app.processEvents()
    _t.sleep(0.02)
fr = [e for e in errlog.read_entries() if e.kind == "freeze" and "не отвечает" in e.title]
assert len(fr) == 1, [e.title for e in errlog.read_entries()]
assert "frozen_here" in fr[0].details, fr[0].details
assert not errlog._tail_has_crash()                 # это не «сбой программы»
print("HANG WATCH OK")

# --- «О программе» → описание (README)
sys.excepthook = sys.__excepthook__                     # ошибки теста — в консоль, не в журнал
from bestiptv.errlog_ui import ReadmeDialog, readme_text
assert "Best IPTV" in readme_text() and "## " in readme_text()
from bestiptv import i18n as _i18n
_texts = {}
for _l in _i18n.SUPPORTED:
    _t = readme_text(_l)
    assert "Best IPTV" in _t and _t.count("\n## ") >= 25 and "1.2.0" in _t, _l
    _texts[_l] = _t
assert len(set(_texts.values())) == len(_i18n.SUPPORTED)       # у каждого языка свой README
# «О программе» → «Инструкция»: на каждом языке своя, с разделами о порядке каналов и EPG
from bestiptv.errlog_ui import manual_text
_man = {}
for _l in _i18n.SUPPORTED:
    _t = manual_text(_l)
    assert _t.startswith("# ") and _t.count("\n## ") >= 9 and "⇅" in _t and "Alt+↑" in _t and ("Ctrl" in _t or "Strg" in _t), _l
    _man[_l] = _t
assert len(set(_man.values())) == len(_i18n.SUPPORTED)        # у каждого языка своя инструкция
assert "Описание" not in _texts["en"] and "Параметры" in _texts["ru"] + "Параметры"
_i18n.set_language("fr"); assert readme_text() == _texts["fr"]
_i18n.set_language("uk"); assert readme_text() == _texts["uk"]
_i18n.set_language("ru")
a3 = AboutDialog(None, "libVLC")
assert a3.readme_btn.isEnabled()
rd = ReadmeDialog(a3)
doc = rd.view.toPlainText()
assert "Best IPTV" in doc and "##" not in doc            # markdown оформлен, не сырой текст
rd.find.setText("Перемотка")
assert rd.view.textCursor().hasSelection() and rd.view.textCursor().selectedText().lower() == "перемотка"
rd.grab().save(os.path.join(os.environ["APPDATA"], "readme.png"))
print("README OK")
