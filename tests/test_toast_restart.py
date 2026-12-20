"""Уведомления о загрузке встроенного VLC (загрузка → готово / ошибка), перезапуск программы с тем же
каналом, выбор проигрывателя в настройках.
Запуск: python tests/test_toast_restart.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication, QPushButton
app = QApplication(sys.argv)

from bestiptv import player as P
from bestiptv.storage import Settings

# --- «Встроенный плеер (Qt)»: VLC не загружается вовсе
os.environ["BESTIPTV_PLAYER"] = "qt"
assert P._load_vlc() == (None, None, "") and P.PLAYER_PREF == "qt"
os.environ["BESTIPTV_PLAYER"] = "auto"
assert P.player_pref() == "auto"
del os.environ["BESTIPTV_PLAYER"]
st0 = Settings()
st0.data.update(player_backend="mpv", restart_resume={"channel": "x", "archive": 5, "evil": [1], "group": True})
st0.save()
s1 = Settings()
assert s1["player_backend"] == "auto" and s1["restart_resume"] == {"channel": "x", "archive": 5}
s1.data["restart_resume"] = {}
s1.save()
print("settings OK")

from fake_source import FakeSource
from bestiptv.modern import ModernWindow
from bestiptv.i18n import set_language
set_language("ru")


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


api = FakeSource()
st = Settings()
st.data.update(open_startup=False, mica=False)
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
pump(1.5)
t = w.toast
u = w.vlc_updater
assert not t.isVisible()

# --- загрузка: прогресс с размером
u.busy, u.target, u.percent, u.got, u.total = True, "3.0.24", 43, 18 * 1048576, 42 * 1048576
u.changed.emit()
pump(0.1)
assert t.isVisible() and t.kind == "progress" and t.bar.isVisible() and t.bar.value() == 43
assert "18 из 42 МБ" in t.text.text() and "43 %" in t.text.text() and "Загрузка" in t.title.text()
from PySide6.QtCore import QRect
g = QRect(w.mapFromGlobal(t.geometry().topLeft()), t.size())          # отдельное окно — в координатах экрана
assert g.right() <= w.width() and g.bottom() <= w.height() and g.left() > w.width() // 2   # справа внизу
assert t.isWindow() and t.windowFlags() & Qt.Tool
w.move(w.pos() + QPoint(40, 30))                                       # окно сдвинули — уведомление следом
pump(0.1)
assert QRect(w.mapFromGlobal(t.geometry().topLeft()), t.size()) == g
# не над видео
vid = w.player.widget.geometry() if hasattr(w.player, "widget") else None
# закрыли крестиком — прогресс больше не всплывает, а «готово» — всплывёт
t.close_btn.click()
u.percent = 60
u.changed.emit()
pump(0.05)
assert not t.isVisible()
u.busy = False
u.ready.emit("3.0.24")
pump(0.1)
assert t.isVisible() and t.kind == "done" and "VLC 3.0.24 готов" in t.title.text()
btns = [b.text() for b in t.findChildren(QPushButton) if b is not t.close_btn and b.isVisible()]
assert btns == ["Перезапустить", "Позже"], btns
later = next(b for b in t.findChildren(QPushButton) if b.text() == "Позже")
later.click()
assert not t.isVisible()
print("progress → done OK")

# --- ошибка: после прогресса — показывается с причиной и «Повторить»
u.busy, u.target = True, "3.0.24"
u.changed.emit()
u.busy = False
u.error = "нет связи с videolan.org"
u.failed.emit(u.error)
pump(0.1)
assert t.isVisible() and t.kind == "error" and "нет связи" in t.text.text()
assert [b.text() for b in t.findChildren(QPushButton) if b is not t.close_btn and b.isVisible()] == ["Повторить"]
t.clear()
u.failed.emit("x")                     # фоновая проверка без загрузки — молча
pump(0.05)
assert not t.isVisible()
import urllib.error
assert u.friendly(urllib.error.URLError("x")) == "нет связи с videolan.org"
assert u.friendly(ValueError("sha256 mismatch")) == "файл повреждён при загрузке"
assert u.friendly(ValueError("signature check failed: x")) == "подпись файла не прошла проверку"
print("error OK")

# --- VLC ещё нет («Авто»): не качать без спроса — предложить; «Не сейчас» — молчать 30 дней
from bestiptv import vlcdist, vlcupdate
real_builtin, real_sup = vlcdist.builtin, u.supported
vlcdist.builtin = lambda: None
u.supported = lambda: True
u.using = lambda: ("", "")
started = []
real_check = u.check
u.check = lambda: started.append(1)
st.data["vlc_offer_declined"] = 0
u.auto()
pump(0.1)
assert not started and t.isVisible() and "Скачать встроенный VLC" in t.title.text() and "4K" in t.text.text()
nb = next(b for b in t.findChildren(QPushButton) if b.text() == "Не сейчас")
nb.click()
assert not t.isVisible() and st["vlc_offer_declined"] > 0
t.clear()
u.auto()
pump(0.05)
assert not t.isVisible()                                   # недавно отказались — не предлагать
st.data["player_backend"] = "vlc"
u.auto()
assert started                                             # «VLC» выбран явно — качать сразу
st.data["player_backend"] = "auto"
st.data["vlc_offer_declined"] = 0
u.check = real_check
vlcdist.builtin, u.supported = real_builtin, real_sup
del u.using
print("offer OK")

# --- полный экран: не показывается, после — снова на месте
u.busy, u.target = True, "3.0.24"
u.changed.emit()
pump(0.1)
assert t.isVisible()
w.toggle_fullscreen()
pump(0.4)
assert not t.isVisible()
w.toggle_fullscreen()
pump(0.4)
assert t.isVisible() and w.mapFromGlobal(t.geometry().topLeft()).x() + t.width() <= w.width()
u.busy = False
t.clear()
print("fullscreen OK")

# --- перезапуск: канал запоминается, программа закрывается
ch = w.channels[1]
w.play_channel(ch)
pump(0.3)
w.player._set_state("playing")
quits = []
real_quit = app.quit
app.quit = lambda: quits.append(1)
w.restart_app()
app.quit = real_quit
assert quits and app._bi_restart is True
assert Settings()["restart_resume"].get("channel") == ch.uid
app._bi_restart = False
# новое окно с этим resume включает тот же канал
st2 = Settings()
r = dict(st2["restart_resume"])
w2 = ModernWindow(api, st2, resume=r)
w2.show()
pump(1.5)
assert w2.current is not None and w2.current.uid == ch.uid
print("restart OK")

# --- запуск заново: тот же exe / python со скриптом
from bestiptv import app as A
calls = []
import PySide6.QtCore as QC
real = QC.QProcess.startDetached
QC.QProcess.startDetached = staticmethod(lambda prog, args: calls.append((prog, list(args))) or True)
A._start_again()
QC.QProcess.startDetached = real
assert calls and calls[0][0] == sys.executable and calls[0][1] == sys.argv
print("start again OK")

# --- настройки: выбор проигрывателя → уведомление «сменится после перезапуска»
from bestiptv.dialogs import SettingsDialog
d = SettingsDialog(st2, w2)
assert d.backend.currentData() == "auto" and d.backend_info.text().startswith("Сейчас: ")
d.backend.setCurrentIndex(d.backend.findData("qt"))
d._save()
assert d.backend_changed and Settings()["player_backend"] == "qt"
app._bi_window = w2
w2.show_backend_toast()
pump(0.1)
assert w2.toast.isVisible() and "после перезапуска" in w2.toast.title.text() and "Встроенный плеер" in w2.toast.text.text()
assert not w2.vlc_updater.can_check()                # «Qt» — VLC не качается
w.close()
w2.close()
pump(0.2)
print("TOAST RESTART OK")
