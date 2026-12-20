"""Одна копия программы: вторая копия просит первую показать окно и завершается; замок от
«упавшей» копии не мешает запуску. Запуск: python tests/test_single.py"""
import os, subprocess, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = tempfile.mkdtemp()
ENV = dict(os.environ, QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=CFG, APPDATA=CFG, PYTHONPATH=ROOT)
LOG = os.path.join(CFG, "events.txt")

FIRST = r'''
import sys, time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication([])
from bestiptv import single
w = QWidget(); w.setWindowTitle("first"); w.show(); w.showMinimized()
app._bi_window = w
def activated():
    single.bring_to_front(app)
    open(sys.argv[1], "a").write(f"activated minimized={w.isMinimized()}\n")
inst = single.acquire(activated)
open(sys.argv[1], "a").write("first:" + ("owner" if inst else "none") + "\n")
QTimer.singleShot(int(sys.argv[2]), app.quit)
app.exec()
inst and inst.release()
'''
SECOND = r'''
import sys
from PySide6.QtWidgets import QApplication
app = QApplication([])
from bestiptv import single
inst = single.acquire(lambda: None)
open(sys.argv[1], "a").write("second:" + ("owner" if inst else "exit") + "\n")
'''


def run(code, *args, wait=True):
    p = subprocess.Popen([sys.executable, "-c", code, LOG, *map(str, args)], env=ENV, cwd=ROOT,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if wait:
        p.wait(30)
    return p


def lines():
    try:
        return open(LOG).read().split()
    except OSError:
        return []


first = run(FIRST, 6000, wait=False)
end = time.time() + 15
while "first:owner" not in lines() and time.time() < end:
    time.sleep(0.1)
assert "first:owner" in lines(), lines()
t0 = time.time()
run(SECOND)
assert "second:exit" in lines() and time.time() - t0 < 10, lines()      # вторая копия завершилась
end = time.time() + 5
while not any(x.startswith("activated") for x in open(LOG).read().splitlines()) and time.time() < end:
    time.sleep(0.1)
log = open(LOG).read()
assert "activated minimized=False" in log, log                           # первая развернула окно
run(SECOND)
assert open(LOG).read().count("second:exit") == 2
first.wait(30)
print("second instance OK")

# первая копия закрылась — следующая становится владельцем
run(SECOND)
assert open(LOG).read().strip().endswith("second:owner"), open(LOG).read()
print("after exit OK")

# первая копия «упала» (убита) — замок не мешает
first = run(FIRST, 20000, wait=False)
end = time.time() + 15
while open(LOG).read().count("first:owner") < 2 and time.time() < end:
    time.sleep(0.1)
first.kill()
first.wait(10)
run(SECOND)
assert open(LOG).read().strip().endswith("second:owner"), open(LOG).read()
print("crashed copy OK")

# первая копия закрывается (окна уже нет, но процесс ещё останавливает поток и держит замок):
# раньше вторая «показывала» её окно и выходила — программа не открывалась с первого раза
CLOSING = r'''
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget
app = QApplication([])
from bestiptv import single
w = QWidget(); w.show()
app._bi_window = w
inst = single.acquire(lambda: open(sys.argv[1], "a").write("closing-activated\n"))
open(sys.argv[1], "a").write("closing:owner\n")
def closing():
    w.hide()
    app._bi_closing = True
    open(sys.argv[1], "a").write("closing:hidden\n")
QTimer.singleShot(1500, closing)
QTimer.singleShot(4000, inst.release)              # отпустил замок (как aboutToQuit, но позже)
QTimer.singleShot(6000, app.quit)
app.exec()
'''
open(LOG, "w").close()
first = run(CLOSING, wait=False)
end = time.time() + 15
while "closing:hidden" not in lines() and time.time() < end:
    time.sleep(0.1)
t0 = time.time()
run(SECOND)
log = open(LOG).read()
assert log.strip().endswith("second:owner") and "closing-activated" not in log, log
assert time.time() - t0 < 9
first.wait(30)
print("closing copy OK")

# копия сразу отпускает «одну копию», когда окно закрылось (aboutToQuit) — без ожидания
src = open(os.path.join(ROOT, "bestiptv", "app.py"), encoding="utf-8").read()
assert "app.aboutToQuit.connect(_quitting)" in src
print("SINGLE INSTANCE OK")
