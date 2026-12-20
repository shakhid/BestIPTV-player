"""Список каналов при смене категории: прокрутка — к первому каналу; логотипы грузятся только для
видимых строк, картинка разбирается и уменьшается в фоне; окно не подвисает.
800 каналов, у каждого — свой логотип 600×600 (PNG) с локального сервера.
Запуск: python tests/test_channel_list.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer
import fake_source

from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)

img = QImage(600, 600, QImage.Format_RGB32)
img.fill(QColor("#2a6fdb"))
ba = QByteArray()
buf = QBuffer(ba)
buf.open(QIODevice.WriteOnly)
img.save(buf, "PNG")
PNG = bytes(ba)
hits: list[str] = []


class Logo(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        hits.append(self.path)
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(PNG)))
        self.send_header("Cache-Control", "max-age=86400")
        self.end_headers()
        self.wfile.write(PNG)


logo = ThreadingHTTPServer(("127.0.0.1", 0), Logo)
logo.daemon_threads = True
threading.Thread(target=logo.serve_forever, daemon=True).start()

from bestiptv.models import Channel
from fake_source import FakeSource
from bestiptv.modern import ModernWindow
from bestiptv.storage import Settings


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


api = FakeSource()
st = Settings()
st.data.update(open_startup=False)
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
pump(1.5)
pl = w.channels[0].playlist_id if w.channels else None
w.api.get_epg = lambda eid, a, b: []
w.channels = [Channel(id=i, name=f"Канал {i}", href=f"http://127.0.0.1:1/{i}.ts", group_id=str(i % 4),
                      epg_id=0, pict=f"http://127.0.0.1:{logo.server_port}/logo{i}.png", playlist_id=pl)
              for i in range(800)]
w._fill_groups()
pump(0.3)


def go(gid):
    w.group_box.setCurrentIndex(w.group_box.findData(gid))


def wait_icons(t=10):
    end = time.time() + t
    while time.time() < end and w.icon_wait:
        pump(0.05)


go("__all__")
pump(0.3)
wait_icons()
visible_rows = w.chan_list.viewport().height() // w.chan_list.sizeHintForRow(0) + 2
n = len(set(hits))
assert 0 < n <= visible_rows + 2, (n, visible_rows)              # только видимые, а не все 800
any_icon = next(iter(v for v in w.icons.values() if not v.isNull()))
pm = any_icon.pixmap(any_icon.availableSizes()[0]) if any_icon.availableSizes() else None
assert pm is not None and max(pm.width(), pm.height()) <= ModernWindow.ICON_PX       # хранится уменьшенным
assert not w.chan_list.item(0).icon().isNull()
print("lazy icons OK", n, "of 800")

# --- прокрутка: вниз в одной категории → другая категория открывается с начала
sb = w.chan_list.verticalScrollBar()
sb.setValue(sb.maximum() // 2)
pump(0.2)
assert sb.value() > 0
go("1")
pump(0.2)
assert sb.value() == 0 and w.chan_list.item(0).data(256) == w.visible_channels[0].uid
sb.setValue(sb.maximum())
pump(0.1)
pos = sb.value()
w._fill_channels()                                    # та же категория (обновили плейлист) — место сохраняется
pump(0.1)
assert sb.value() == pos > 0
go("2")
pump(0.1)
assert sb.value() == 0
print("scroll to top OK")

# --- переключение категорий с загрузкой логотипов: окно не подвисает
gaps = []
last = [time.monotonic()]
from PySide6.QtCore import QTimer
hb = QTimer()
hb.setInterval(5)
hb.timeout.connect(lambda: (gaps.append(time.monotonic() - last[0]), last.__setitem__(0, time.monotonic())))
hb.start()
for g in ("3", "0", "1", "__all__", "2", "3"):
    go(g)
    sb.setValue(sb.maximum() // 3)                    # и прокрутка — новые видимые строки
    pump(0.25)
wait_icons()
hb.stop()
assert max(gaps) < 0.25, max(gaps)
assert len(set(hits)) < 400, len(set(hits))           # загружено лишь то, что показывалось
print("no freeze OK", f"max gap {max(gaps) * 1000:.0f} ms, logos {len(set(hits))}")
w.close()
pump(0.2)
print("CHANNEL LIST OK")
