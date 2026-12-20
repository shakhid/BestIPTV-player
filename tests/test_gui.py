"""Смоук-тест GUI в offscreen-режиме на тестовом плейлисте."""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"): os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source

from PySide6.QtWidgets import QApplication
from fake_source import FakeSource
from bestiptv.storage import Settings
from bestiptv.modern import ModernWindow as MainWindow

from PySide6.QtCore import Qt as _Qt
QApplication.setAttribute(_Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
s = Settings()
api = FakeSource(s)
shots = sys.argv[1] if len(sys.argv) > 1 else None
win = MainWindow(api, s); win.show()

def wait_for(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()

assert wait_for(lambda: win.chan_list.count() > 0), win.left_status.text()
# взрослый канал скрыт по умолчанию
assert win.chan_list.count() == 3, win.chan_list.count()
assert win.group_box.count() == 3 + 2  # все, избранное, недавние, новости, детские
# переключение плейлиста
assert win.playlist_box.count() == 2 and win.playlist_box.isEnabled()
win.playlist_box.setCurrentIndex(1)
assert wait_for(lambda: [c.name for c in win.channels] == ["Резервный"]), [c.name for c in win.channels]
assert s["source"] == {"type": "m3u", "id": 102}
win.playlist_box.setCurrentIndex(0)
assert wait_for(lambda: win.chan_list.count() == 3)
win.play_channel(win.visible_channels[0])
def epg_rows():
    return win.epg_tree.topLevelItemCount() if hasattr(win, 'epg_tree') else win.prog_list.count()
assert wait_for(lambda: epg_rows() > 0)
s.toggle_in("favorites", win.visible_channels[1].uid)
win.group_box.setCurrentIndex(1); assert win.chan_list.count() == 1
win.group_box.setCurrentIndex(0)
win.search.setText("рос"); assert win.chan_list.count() == 1; win.search.clear()
win.reload()
assert wait_for(lambda: win.chan_list.count() > 0, 15)
win.resize(1280, 760)
for _ in range(30): app.processEvents(); time.sleep(0.02)
if shots: win.grab().save(f"{shots}/main.png")
print("GUI OK, backend:", win.player.backend_name, "channels:", win.chan_list.count(),
      "epg rows:", epg_rows())
win.close()
