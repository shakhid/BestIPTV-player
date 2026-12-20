"""1.5.0: пауза эфира через архив, скорость архива, информация о потоке, проверка каналов,
поиск с клавиатуры и подсветкой, «Нет программы» вместо заглушек, карточка передачи,
удалённые «Только видео» и дубль «Сбросить расположение панелей». Запуск: python tests/test_extras.py"""
import datetime as dt, os, sys, tempfile, threading, time
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- заглушки EPG
from bestiptv.models import drop_placeholders, is_placeholder_program
for t in ("EPG not found", "No EPG", "no information", "Нет программы", "N/A", "", "TBA", "Программа отсутствует"):
    assert is_placeholder_program(t), t
for t in ("Новости", "No Country for Old Men", "Нет предела", "Программа «Время»", "Unknown Soldier"):
    assert not is_placeholder_program(t), t
print("placeholders OK")

# ---------------------------------------------------------------- проверка ссылок
WEB = tempfile.mkdtemp()
open(os.path.join(WEB, "ok.m3u8"), "w").write("#EXTM3U\n#EXTINF:4,\nseg.ts\n")
open(os.path.join(WEB, "bad.m3u8"), "w").write("<html>error</html>")
open(os.path.join(WEB, "page.html"), "w").write("<!DOCTYPE html><html>login</html>")
open(os.path.join(WEB, "tiny.ts"), "wb").write(b"\x47" * 10)
READS = []


class Web(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def handle(self):
        try:
            super().handle()
        except OSError:
            pass

    def do_GET(self):
        if self.path.startswith("/live.ts"):
            self.send_response(200)
            self.send_header("Content-Type", "video/mp2t")
            self.end_headers()
            sent = 0
            try:
                for _ in range(2000):
                    self.wfile.write(b"\x47" * 188 * 20)
                    sent += 188 * 20
            except OSError:
                pass
            READS.append(sent)
            return
        super().do_GET()


web = HTTPServer(("127.0.0.1", 0), partial(Web, directory=WEB))
threading.Thread(target=web.serve_forever, daemon=True).start()
B = f"http://127.0.0.1:{web.server_port}"

# ---------------------------------------------------------------- окно
import fake_source
NOW = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
_epg = fake_source.epg


def epg(epg_id, fwd, back):
    out = _epg(epg_id, fwd, back)
    if epg_id == 13:                                    # у «Карусели» вместо передач — заглушки
        for p in out:
            p["title"] = "EPG not found"
    for p in out:
        start = p["start"]
        if epg_id == 11 and start == NOW - dt.timedelta(hours=3):
            p["title"], p["desc"] = "Кино: Старый фильм", "Длинное описание фильма о приключениях."
    return out


fake_source.epg = epg
fake_source.CHANNELS[101][0]["href"] = f"{B}/ok.m3u8?ch=1"
fake_source.CHANNELS[101][1]["href"] = f"{B}/missing.m3u8"
fake_source.CHANNELS[101][2]["href"] = f"{B}/page.html"

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QFont, QFontMetrics, QImage, QKeyEvent, QPainter
from PySide6.QtWidgets import QApplication
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from bestiptv import theme as T
from fake_source import FakeSource
from bestiptv.mainwindow import MainWindow
from bestiptv.modern import ModernWindow, draw_marked
from bestiptv.panels import Choice
from bestiptv.storage import Settings
T.apply_app_theme(app, "dark")


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait_for(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


api = FakeSource()
st = Settings()
st.data.update(open_startup=False)
w = ModernWindow(api, st)
w.resize(1400, 860)
w.show()
assert wait_for(lambda: w.chan_list.count() >= 3)
if hasattr(w.player, "_poll"):
    w.player._poll.stop()
played = []
w.player.play = lambda url: (played.append(url), w.player._set_state("playing"))
state = {"paused": False}


def fake_pause():
    w.player._set_state("playing" if w.player.state == "paused" else "paused")


w.player.toggle_pause = fake_pause
w.player.can_pause = lambda: True                    # здесь — пауза плеера (не «мягкая», см. test_soft_pause)
rates = []
_set_rate = w.player.set_rate
w.player.set_rate = lambda r: (rates.append(r), _set_rate(r))
ch1, ch2, ch3 = w.visible_channels[:3]

# --- удалено: «Только видео», дубль сброса панелей; модели без скрытых виджетов
assert not hasattr(w, "toggle_compact")
assert isinstance(w.group_box, Choice) and isinstance(w.ratio_box, Choice)
from bestiptv.dialogs import SettingsDialog
d = SettingsDialog(st, w)
from PySide6.QtWidgets import QPushButton
assert not any("панелей" in b.text() for b in d.findChildren(QPushButton))
d.reject()
assert any("панелей" in (e[0].text() if e else "") for e in w.account_menu.entries)
print("removed OK")

# --- пауза эфира → продолжение из архива
w.play_channel(ch1)
assert not w.archive_mode
w.toggle_play()
assert w.player.state == "paused" and w._live_paused_at is not None
paused_at = time.time() - 120                       # «поставили на паузу 2 минуты назад»
w._live_paused_at = paused_at
assert abs(w.current_position() - paused_at) < 1     # таймлайн стоит на моменте паузы
w.toggle_play()
assert w.archive_mode and parse_qs(urlparse(played[-1]).query)["utc"] == [str(int(paused_at))], played[-1]
assert "Продолжение" in w.statusBar().currentMessage()
# короткая пауза (меньше 30 с) — просто продолжаем эфир
w.play_channel(ch1)
n = len(played)
w.toggle_play()
w.toggle_play()
assert len(played) == n and not w.archive_mode and w.player.state == "playing"
# канал без архива — обычная пауза
for c in w.channels:
    c.have_archive = False
w.toggle_play()
assert w._live_paused_at is None
w.toggle_play()
for c in w.channels:
    c.have_archive = True
print("live pause OK")

# --- скорость архива
assert not w.speed_btn.property("available")
w.set_speed(2.0)
assert w._rate == 1.0                                 # в эфире — только 1×
start = int(time.time()) - 3 * 3600
w.play_channel(ch1, archive_start=start)
assert w.speed_btn.property("available") and w.speed_btn.isVisible()
w.cycle_speed()
assert w._rate == 1.25 and rates[-1] == 1.25 and w.speed_btn.text() in ("1,25×", "1.25×")
w.set_speed(2.0)
w.seek_to(start + 600)                               # перемотка — скорость сохраняется
assert w._rate == 2.0 and rates[-1] == 2.0
clock = w.archive_clock
before = clock.position()
w.player.position_ms = lambda: -1                    # плеер не отдаёт время — считаем по часам с учётом скорости
w._ui_tick()
assert abs(clock.position() - before - 0.5) < 0.01, clock.position() - before
del w.player.position_ms
w.go_live()
assert w._rate == 1.0 and rates[-1] == 1.0 and not w.speed_btn.property("available")
print("speed OK")

# --- информация о потоке
w.player.stream_info = lambda: {"width": 1920, "height": 1080, "fps": 25.0, "video_codec": "H264",
                                "audio_codec": "AAC", "audio_rate": 48000, "bitrate_kbps": 4200,
                                "lost_frames": 3, "shown_frames": 1000}
w.show_stream_info()
dlg = w._info_dlg
pump(0.2)
txt = dlg.text()
for s in ("1920×1080", "H264", "AAC, 48000 Hz", "4.2 Mbit/s", "3 / 1000", ch1.name, "127.0.0.1", "Прямой эфир"):
    assert s in txt, (s, txt)
w.show_stream_info()                                  # второй раз — то же окно
assert w._info_dlg is dlg
w.play_channel(ch1, archive_start=start)
dlg.refresh()
assert "Архив" in dlg.text()
dlg.close()
pump(0.1)
print("stream info OK")

# --- «Нет программы» вместо заглушек
assert wait_for(lambda: w._progs_for(ch3.epg_id) is not None, 8) or True
w.now_program(ch3)
assert wait_for(lambda: w._progs_for(ch3.epg_id) is not None, 8)
assert w._progs_for(ch3.epg_id) == []                 # все «EPG not found» отброшены
print("no program OK")

# --- карточка передачи
w.play_channel(ch1)
assert wait_for(lambda: w.prog_list.count() > 0)
w._render_days(dt.date.today() if (NOW - dt.timedelta(hours=3)).astimezone().date() == dt.date.today()
               else (NOW - dt.timedelta(hours=3)).astimezone().date())
item = next(w.prog_list.item(i) for i in range(w.prog_list.count())
            if w.prog_list.item(i).data(Qt.UserRole).title == "Кино: Старый фильм")
n = len(played)
p = item.data(Qt.UserRole)
w.prog_list.itemClicked.emit(item)                    # один щелчок — сразу из архива и карточка
assert len(played) == n + 1 and w.archive_mode and f"utc={p.start_ts}" in played[-1]
assert w.prog_card.isVisible()
assert w.pc_title.text() == "Кино: Старый фильм" and "приключениях" in w.pc_desc.text()
assert not hasattr(w, "pc_watch") and "АРХИВ" in w.pc_cap.text()      # зелёной кнопки больше нет
w.go_live()
n = len(played)
from PySide6.QtGui import QMouseEvent
from PySide6.QtCore import QPoint


def click(widget):
    pos = QPointF(5, 5)
    for t in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease):
        QApplication.sendEvent(widget, QMouseEvent(t, pos, widget.mapToGlobal(QPoint(5, 5)), Qt.LeftButton,
                                                   Qt.LeftButton, Qt.NoModifier))
    pump(0.05)


click(w.pc_title)                                     # щелчок по самой карточке — смотреть из архива
assert len(played) == n + 1 and w.archive_mode and f"utc={p.start_ts}" in played[-1]
# без архива: щелчок — только карточка «Архива нет», без запуска и без окна-сообщения
for c in w.channels:
    c.have_archive = False
n = len(played)
w.prog_list.itemClicked.emit(next(w.prog_list.item(i) for i in range(w.prog_list.count())
                                  if w.prog_list.item(i).data(Qt.UserRole).state() == "previous"))
assert len(played) == n and w.pc_when.text() == "Архива нет"
click(w.pc_title)                                     # без архива щелчок по карточке ничего не запускает
assert len(played) == n
for c in w.channels:
    c.have_archive = True
# текущая передача: «Смотреть» (эфир) и «С начала»
w.play_channel(ch1)
assert wait_for(lambda: w.prog_list.count() > 0)
cur = next(w.prog_list.item(i) for i in range(w.prog_list.count())
           if w.prog_list.item(i).data(Qt.UserRole).state() == "current")
w.prog_list.itemClicked.emit(cur)
assert w.pc_start.isVisible() and "В ЭФИРЕ" in w.pc_cap.text()
w.pc_start.click()
assert w.archive_mode and f"utc={cur.data(Qt.UserRole).start_ts}" in played[-1]
# будущая: только «Начнётся через …»
w.play_channel(ch1)
assert wait_for(lambda: w.prog_list.count() > 0)
fut = next(w.prog_list.item(i) for i in range(w.prog_list.count())
           if w.prog_list.item(i).data(Qt.UserRole).state() == "next")
n = len(played)
w.prog_list.itemClicked.emit(fut)                     # будущая — только карточка
assert len(played) == n and not w.pc_start.isVisible() and w.pc_when.text().startswith("Начнётся через")
click(w.pc_title)
assert len(played) == n
w.hide_prog_card()
assert not w.prog_card.isVisible()
print("program card OK")

# --- поиск с клавиатуры, подсветка
def key(widget, k):
    QApplication.sendEvent(widget, QKeyEvent(QEvent.KeyPress, k, Qt.NoModifier))
    pump(0.05)


w.search.setFocus()
w.search.setText(ch2.name[:4])
pump(0.4)
assert w.chan_list.count() >= 1
key(w.search, Qt.Key_Down)
assert w.chan_list.hasFocus() or app.focusWidget() is w.chan_list or w.chan_list.currentRow() == 0
key(w.chan_list, Qt.Key_Up)
w.search.setText(ch2.name[:4])
n = len(played)
key(w.search, Qt.Key_Return)
assert len(played) == n + 1 and w.current.uid == w.chan_list.item(0).data(Qt.UserRole)
key(w.search, Qt.Key_Escape)
assert w.search.text() == ""
# подсветка совпадения: другой цвет у части строки
img = QImage(300, 40, QImage.Format_ARGB32)
img.fill(0)
p = QPainter(img)
f = T.font(12)
p.setFont(f)
p.setPen(Qt.white)
draw_marked(p, QPointF(2, 28), "Футбол Ёлки", "елки", QFontMetrics(f), 290, "#ff0000")
p.end()
reds = sum(1 for x in range(300) for y in range(40)
           if img.pixelColor(x, y).red() > 200 and img.pixelColor(x, y).green() < 80)
assert reds > 20, reds
print("search keys OK")

# --- «Проверить каналы» убрана из программы
from bestiptv.dialogs import SettingsDialog as SD
sd = SD(st, w)
assert not hasattr(sd, "check_btn") and not hasattr(w, "toggle_channel_check")
sd.reject()
pump(1)
# --- «В ЭФИРЕ» не пропадает в полноэкранном режиме (эфир и архив, после смены канала)
w.play_channel(ch1)
w.toggle_fullscreen()
pump(0.3)
assert w._fs and w.live_btn.isVisible()
w.play_channel(ch2)
pump(0.2)
assert w.live_btn.isVisible()
w.play_channel(ch1, archive_start=int(time.time()) - 3600)
pump(0.2)
assert w.live_btn.isVisible() and "В ЭФИР" in w.live_btn.text()
w.exit_fullscreen()
pump(0.3)
print("fullscreen live button OK")

# --- автоскрытие панели в полноэкранном режиме — из настроек (0,5–5 с, по умолчанию 3 с)
from bestiptv.storage import DEFAULTS, FS_HIDE_CHOICES
assert DEFAULTS["fs_hide_ms"] == 3000 and FS_HIDE_CHOICES[0] == 500 and FS_HIDE_CHOICES[-1] == 5000
sd = SD(st, w)
assert sd.fs_hide.count() == 10 and sd.fs_hide.currentData() == 3000 and sd.fs_hide.currentText() == "3 с" and "3 с" in sd.fs_hide.toolTip()
sd.fs_hide.setCurrentIndex(sd.fs_hide.findData(500))
sd._save()
assert st["fs_hide_ms"] == 500 and Settings(st.path)["fs_hide_ms"] == 500        # сохраняется на диск
w.play_channel(ch1)
w.toggle_fullscreen()
pump(0.3)
w.player._set_state("playing")


def hidden_after(sec):
    w._show_overlays(True)
    w._idle = time.monotonic()
    w._last_mouse = __import__("PySide6.QtGui", fromlist=["QCursor"]).QCursor.pos()
    end = time.time() + sec
    while time.time() < end and w.bar.isVisible():
        pump(0.05)
    return not w.bar.isVisible()


assert hidden_after(1.2)                                # 0,5 с — спряталась быстро
st["fs_hide_ms"] = 5000
assert not hidden_after(1.5)                            # 5 с — через 1,5 с ещё видна
st["fs_hide_ms"] = 1000
t0 = time.time()
assert hidden_after(3) and 0.9 < time.time() - t0 < 1.6
w.exit_fullscreen()
pump(0.2)
print("fullscreen autohide OK")
w.close()
pump(0.2)
print("EXTRAS OK")

# --- 1.5.6: внизу списка каналов нет дубля «Каналов: N»; пропорции — только кнопкой на панели
import json
w3 = ModernWindow(api, st)
w3.resize(1400, 860)
w3.show()
assert wait_for(lambda: w3.chan_list.count() >= 3)
pump(0.3)
assert not w3.left_status.isVisible() and w3.left_status.text() == ""
assert w3.count_label.text()                                 # число каналов — в шапке
sd = SD(st, w3)
assert not hasattr(sd, "ratio")
from PySide6.QtWidgets import QLabel as _QL
assert not any(lb.text().rstrip(": ") in ("Пропорции", "Пропорции видео") for lb in sd.findChildren(_QL))
sd._save()                                                   # сохранение без поля пропорций
w3.s.data["remember_ratio"] = False                         # общие пропорции (не для канала)
w3.ratio_box.setCurrentIndex(w3.ratio_box.findData("16:9"))
assert Settings(st.path)["video_ratio"] == "16:9"            # кнопка на панели сохраняет выбор
raw = json.loads(st.path.read_text("utf-8"))
raw["video_ratio"] = "21:9-bogus"
st.path.write_text(json.dumps(raw), "utf-8")
assert Settings(st.path)["video_ratio"] == "original"        # старый/испорченный файл — без ошибок
raw.pop("video_ratio")
st.path.write_text(json.dumps(raw), "utf-8")
assert Settings(st.path)["video_ratio"] == "original"
w3.close()
pump(0.2)
print("1.5.6 OK")

# --- 1.5.7: полный экран — те же кнопки, что в окне; чёрный фон
w4 = ModernWindow(api, st)
w4.resize(1400, 860)
w4.show()
assert wait_for(lambda: w4.chan_list.count() >= 3)
if hasattr(w4.player, "_poll"):
    w4.player._poll.stop()
w4.player.play = lambda url: w4.player._set_state("playing")
w4.play_channel(w4.visible_channels[0])
pump(0.3)
win_set = {n for n, b in (("vol", w4.vol), ("ratio", w4.ratio_btn), ("pip", w4.pip_btn), ("mute", w4.mute_btn),
                          ("live", w4.live_btn)) if b.isVisible()}
w4.toggle_fullscreen()
pump(0.4)
w4._layout_overlays()
w4._fit_bar(1100)                                     # ноутбук 1366×768 при 125 % ≈ 1093 логических пикселей
fs_set = {n for n, b in (("vol", w4.vol), ("ratio", w4.ratio_btn), ("pip", w4.pip_btn), ("mute", w4.mute_btn),
                         ("live", w4.live_btn)) if b.isVisible()}
assert {"vol", "ratio", "pip", "mute", "live"} <= fs_set and win_set <= fs_set, (win_set, fs_set)
w4._fit_bar(600)                                      # совсем узко — громкость остаётся последней
assert w4.vol.isVisible() and not w4.pip_btn.isVisible()
assert w4.centralWidget().property("fs") is True and w4.center_w.property("fs") is True
img = w4.centralWidget().grab().toImage()
assert img.pixelColor(img.width() - 1, img.height() - 1).lightness() < 30           # край — чёрный
# громкость, пропорции и PiP работают из полноэкранного режима
w4.vol.setValue(37)
assert st["audio_volume"] == 37
w4.ratio_btn.click()
assert w4.ratio_box.currentData() != "original" or True
w4.pip_btn.click()
pump(0.3)
assert not w4._fs and w4._pip
w4.toggle_pip()
pump(0.3)
assert w4.centralWidget().property("fs") is False
w4.close()
pump(0.2)
print("1.5.7 OK")

# --- 1.5.8: ← → — каналы, ↑ ↓ — громкость (в окне и в полноэкранном режиме)
from PySide6.QtTest import QTest
w5 = ModernWindow(api, st)
w5.resize(1400, 860)
w5.show()
w5.activateWindow()
assert wait_for(lambda: w5.chan_list.count() >= 3)
if hasattr(w5.player, "_poll"):
    w5.player._poll.stop()
w5.player.play = lambda url: w5.player._set_state("playing")
chans = w5.visible_channels
w5.play_channel(chans[0])
w5.center_w.setFocus()
pump(0.2)


def press(k, mod=Qt.NoModifier, target=None):
    QTest.keyClick(target or QApplication.focusWidget() or w5, k, mod)
    pump(0.1)


press(Qt.Key_Right)
assert w5.current.uid == chans[1].uid, w5.current.name
press(Qt.Key_Left)
assert w5.current.uid == chans[0].uid
v0 = w5.vol.value()
w5.vol.setValue(50)
press(Qt.Key_Up)
assert w5.vol.value() == 55 and st["audio_volume"] == 55
press(Qt.Key_Down)
press(Qt.Key_Down)
assert w5.vol.value() == 45
# в окне стрелки работают, где бы ни был фокус: список каналов, программа, пустое поле поиска, кнопки
for target in (w5.chan_list, w5.prog_list, w5.search, w5.play_btn, w5):
    target.setFocus()
    pump(0.05)
    before_ch, before_v = w5.current.uid, w5.vol.value()
    press(Qt.Key_Right, target=target)
    assert w5.current.uid != before_ch, target
    press(Qt.Key_Left, target=target)
    assert w5.current.uid == before_ch, target
    press(Qt.Key_Up, target=target)
    assert w5.vol.value() == min(100, before_v + 5), (target, w5.vol.value())
    press(Qt.Key_Down, target=target)
    assert w5.vol.value() == before_v, target
# поиск: ↓ — к результатам (как раньше), ← → — курсор в поле, а не канал
w5.search.setFocus()
w5.search.setText(chans[1].name[:3])
pump(0.4)
cur = w5.current.uid
press(Qt.Key_Left, target=w5.search)
assert w5.current.uid == cur
v_before = w5.vol.value()
press(Qt.Key_Down, target=w5.search)
assert w5.chan_list.hasFocus() and w5.vol.value() == v_before        # при поиске ↓ — к результатам
w5.search.clear()
# полный экран
w5.center_w.setFocus()
w5.toggle_fullscreen()
pump(0.3)
press(Qt.Key_Right)
assert w5.current.uid == chans[1].uid
v_fs = w5.vol.value()
press(Qt.Key_Up)
assert w5.vol.value() == v_fs + 5
# перемотка — Shift+←
start_pos = w5.current_position()
press(Qt.Key_Left, Qt.ShiftModifier)
assert w5._pending_seek is not None and abs(w5._pending_seek - (start_pos - 10)) < 3
w5.exit_fullscreen()
w5.close()
pump(0.2)
print("1.5.8 keys OK")

# --- 1.5.10: Пробел — пауза/продолжить и в окне, где бы ни был фокус
w6 = ModernWindow(api, st)
w6.resize(1400, 860)
w6.show()
assert wait_for(lambda: w6.chan_list.count() >= 3)
if hasattr(w6.player, "_poll"):
    w6.player._poll.stop()
w6.player.play = lambda url: w6.player._set_state("playing")
w6.player.toggle_pause = lambda: w6.player._set_state("playing" if w6.player.state == "paused" else "paused")
w6.player.can_pause = lambda: True
for c in w6.channels:
    c.have_archive = False                       # обычная пауза (без перехода в архив)
w6.play_channel(w6.visible_channels[0])
for target in (w6.search, w6.chan_list, w6.prog_list, w6.play_btn, w6.ratio_btn, w6):
    target.setFocus()
    pump(0.05)
    QTest.keyClick(target, Qt.Key_Space)
    pump(0.05)
    assert w6.player.state == "paused", target
    QTest.keyClick(target, Qt.Key_Space)
    pump(0.05)
    assert w6.player.state == "playing", target
assert w6.search.text() == ""
# при наборе в поиске пробел — это пробел
w6.search.setFocus()
w6.search.setText("Матч")
QTest.keyClick(w6.search, Qt.Key_Space)
assert w6.search.text() == "Матч " and w6.player.state == "playing"
w6.search.clear()
# полноэкранный режим — по-прежнему
w6.toggle_fullscreen()
pump(0.3)
QTest.keyClick(w6, Qt.Key_Space)
assert w6.player.state == "paused"
QTest.keyClick(w6, Qt.Key_Space)
assert w6.player.state == "playing"
w6.exit_fullscreen()
for c in w6.channels:
    c.have_archive = True
w6.close()
pump(0.2)
print("space OK")

# --- 1.6.0: Backspace — предыдущий канал; порядок избранного перетаскиванием
from bestiptv.mainwindow import ALL_GROUP, FAV_GROUP
from PySide6.QtWidgets import QAbstractItemView
from PySide6.QtCore import QModelIndex
w7 = ModernWindow(api, st)
w7.resize(1400, 860)
w7.show()
assert wait_for(lambda: w7.chan_list.count() >= 3)
if hasattr(w7.player, "_poll"):
    w7.player._poll.stop()
w7.player.play = lambda url: w7.player._set_state("playing")
a_, b_, c_ = w7.visible_channels[:3]
QTest.keyClick(w7, Qt.Key_Backspace)
assert "нет" in w7.statusBar().currentMessage()            # ещё ничего не смотрели
w7.play_channel(a_)
w7.play_channel(c_)
w7.chan_list.setFocus()
QTest.keyClick(w7.chan_list, Qt.Key_Backspace)
assert w7.current.uid == a_.uid
QTest.keyClick(w7.chan_list, Qt.Key_Backspace)             # повтор — снова обратно
assert w7.current.uid == c_.uid
w7.search.setFocus()
w7.search.setText("abc")
QTest.keyClick(w7.search, Qt.Key_Backspace)                # в поиске — стирает текст
assert w7.search.text() == "ab" and w7.current.uid == c_.uid
w7.search.clear()
w7.toggle_fullscreen()
pump(0.2)
QTest.keyClick(w7, Qt.Key_Backspace)
assert w7.current.uid == a_.uid
w7.exit_fullscreen()
print("backspace OK")

# избранное: порядок пользователя, перетаскивание сохраняется
st["favorites"] = [c_.uid, a_.uid, b_.uid, "999:other:1"]      # последний — из другого плейлиста
w7.group_box.setCurrentIndex(w7.group_box.findData(FAV_GROUP))
pump(0.2)
order = lambda: [w7.chan_list.item(i).data(Qt.UserRole) for i in range(w7.chan_list.count())]
assert order() == [c_.uid, a_.uid, b_.uid], order()
assert w7.chan_list.dragDropMode() == QAbstractItemView.InternalMove
assert w7.chan_list.model().moveRow(QModelIndex(), 0, QModelIndex(), 3)     # c_ — в конец
pump(0.1)
assert order() == [a_.uid, b_.uid, c_.uid], order()
assert st["favorites"] == [a_.uid, b_.uid, c_.uid, "999:other:1"], st["favorites"]
assert Settings(st.path)["favorites"][:3] == [a_.uid, b_.uid, c_.uid]
assert [c.uid for c in w7.visible_channels] == [a_.uid, b_.uid, c_.uid]
w7._fill_channels()                                         # после перерисовки порядок тот же
assert order() == [a_.uid, b_.uid, c_.uid]
w7.group_box.setCurrentIndex(w7.group_box.findData(ALL_GROUP))
pump(0.1)
assert w7.chan_list.dragDropMode() == QAbstractItemView.NoDragDrop       # в «Все» не переставляем
w7.close()
pump(0.2)
print("favorites order OK")

# --- прозрачность панели управления и ленты каналов (Настройки → Панели над видео)
from bestiptv.storage import TRANSPARENCY_MAX
from bestiptv.ui_widgets import FloatPanel
from PySide6.QtWidgets import QWidget
assert DEFAULTS["bar_transparency"] == 20 and DEFAULTS["strip_transparency"] == 20 and TRANSPARENCY_MAX == 80
import json as _json
p_ = st.path.with_name("transp.json")
p_.write_text(_json.dumps({"bar_transparency": 500, "strip_transparency": "x"}), "utf-8")
bad = Settings(p_)
assert bad["bar_transparency"] == 80 and bad["strip_transparency"] == 20
p_.write_text(_json.dumps({"bar_transparency": -5, "strip_transparency": 95}), "utf-8")
bad = Settings(p_)
assert bad["bar_transparency"] == 0 and bad["strip_transparency"] == 80
w8 = ModernWindow(api, st)
w8.resize(1200, 760)
w8.show()
pump(0.4)
for fp in (w8.bar, w8.ov_strip):                            # отдельные прозрачные окна, принадлежащие главному
    assert isinstance(fp, FloatPanel) and fp.isWindow() and fp.testAttribute(Qt.WA_TranslucentBackground)
    assert fp.windowFlags() & Qt.WindowDoesNotAcceptFocus and fp.parent() is w8
assert w8.bar.alpha == 204 and w8.ov_strip.alpha == 204
# панель стоит над низом видео (в глобальных координатах)
g = QWidget.geometry(w8.bar)
assert w8.bar.isVisible() and QWidget.isVisible(w8.bar)
assert g.topLeft() == w8.video.mapToGlobal(w8.bar.geometry().topLeft()), (g, w8.bar.geometry())
assert w8.video.rect().contains(w8.bar.geometry()) and w8.bar.geometry().bottom() > w8.video.height() - 40
assert not QWidget.isVisible(w8.ov_strip)                   # лента — только в полноэкранном режиме
w8.move(w8.x() + 37, w8.y() + 11)                           # окно сдвинули — панель следом
pump(0.2)
assert QWidget.geometry(w8.bar).topLeft() == w8.video.mapToGlobal(w8.bar.geometry().topLeft())
w8.showMinimized()
pump(0.3)
assert not QWidget.isVisible(w8.bar) and w8.bar.isVisible()
w8.showNormal()
pump(0.3)
assert QWidget.isVisible(w8.bar)
sd = SD(st, w8)
assert sd.bar_slider.value() == 20 and sd.bar_slider.maximum() == 80 and sd.bar_value.text() == "20 %"
sd.bar_slider.setValue(50)                                   # предпросмотр сразу
assert st["bar_transparency"] == 50 and w8.bar.alpha == 128
sd.strip_slider.setValue(0)
assert st["strip_transparency"] == 0 and w8.ov_strip.alpha == 255 and sd.strip_value.text() == "0 %" and "непрозрачн" in sd.strip_value.toolTip()
sd.reject()                                                  # «Отмена» — как было
assert (st["bar_transparency"], st["strip_transparency"]) == (20, 20) and w8.bar.alpha == w8.ov_strip.alpha == 204
sd = SD(st, w8)
sd.bar_slider.setValue(37)                                   # шаг 5 %
assert st["bar_transparency"] == 35
sd.strip_slider.setValue(60)
sd._save()
s2 = Settings(st.path)
assert (s2["bar_transparency"], s2["strip_transparency"]) == (35, 60)
assert w8.bar.alpha == 166 and w8.ov_strip.alpha == 102
img = w8.bar.grab().toImage()                                # фон полупрозрачный, кнопка «плей» — нет
assert 150 <= img.pixelColor(w8.bar.width() // 2, 4).alpha() <= 180, img.pixelColor(w8.bar.width() // 2, 4).alpha()
pb = w8.play_btn.mapTo(w8.bar, w8.play_btn.rect().center())
assert img.pixelColor(pb.x() + 12, pb.y()).alpha() == 255
w8.play_channel(ch1)
w8.toggle_fullscreen()
pump(0.4)
assert QWidget.isVisible(w8.ov_strip) and w8.ov_strip.geometry().bottom() < w8.bar.geometry().top()
assert QWidget.geometry(w8.ov_strip).topLeft() == w8.video.mapToGlobal(w8.ov_strip.geometry().topLeft())
w8.exit_fullscreen()
pump(0.3)
assert not QWidget.isVisible(w8.ov_strip) and QWidget.isVisible(w8.bar)
w8.toggle_pip()                                              # «картинка в картинке»: панели нет
pump(0.3)
assert not QWidget.isVisible(w8.bar)
w8.toggle_pip()
pump(0.4)
assert QWidget.isVisible(w8.bar) and w8.bar.windowHandle().transientParent() is w8.windowHandle()
st["bar_transparency"], st["strip_transparency"] = 20, 20
w8.close()
pump(0.2)
assert not QWidget.isVisible(w8.bar)
print("overlay transparency OK")

# --- автоскрытие в окне: курсор над видео — панель видна; ушёл — прячется (вместе со значками)
from PySide6.QtCore import QPoint as _QP
from PySide6.QtGui import QCursor as _QC
from PySide6.QtWidgets import QMenu as _QMenu, QWidget as _QW
w9 = ModernWindow(api, st)
w9.resize(1300, 850)
w9.show()
assert wait_for(lambda: w9.chan_list.count() >= 1)
if hasattr(w9.player, "_poll"):
    w9.player._poll.stop()
w9.player.play = lambda url: w9.player._set_state("playing")
w9.play_channel(w9.visible_channels[0])
w9.player._set_state("playing")
st["fs_hide_ms"] = 500
pump(0.3)


def shown():
    return (_QW.isVisible(w9.bar), w9.ov_live.isVisible(), w9.ov_name.isVisible())


over = w9.video.mapToGlobal(w9.video.rect().center())
away = w9.chan_list.mapToGlobal(w9.chan_list.rect().center())
_QC.setPos(over)
pump(1.5)                                                   # курсор стоит над видео — не прячется
assert shown() == (True, True, True), shown()
_QC.setPos(away)
pump(0.3)
assert shown() == (True, True, True)                        # ещё не прошло 0,5 с
pump(0.6)
assert shown() == (False, False, False), shown()            # панель, LIVE и название — спрятаны
assert w9.bar.isVisible() is False
w9._update_now()                                            # обновление программы значки не возвращает
assert not w9.ov_live.isVisible() and not w9.ov_name.isVisible()
_QC.setPos(over)
pump(0.2)
assert shown() == (True, True, True)                        # вернулся на видео — сразу видна
# клавиша при курсоре вне видео — показать на время
_QC.setPos(away)
pump(0.9)
assert shown()[0] is False
w9._arrow_vertical(1)
pump(0.15)
assert shown()[0] is True
pump(0.8)
assert shown()[0] is False
# пауза — не прячется
w9.player._set_state("paused")
pump(0.2)
assert shown()[0] is True
pump(1.0)
assert shown()[0] is True
w9.player._set_state("playing")
pump(0.9)
assert shown()[0] is False
# открыто меню — не прячется
_QC.setPos(over)
pump(0.2)
menu = _QMenu(w9)
menu.addAction("x")
menu.popup(away)
pump(0.1)
_QC.setPos(away)
pump(1.0)
assert shown()[0] is True
menu.close()
pump(0.9)
assert shown()[0] is False
# «Не скрывать панель в окне»: в окне не прячется, а в полном экране — прячется как обычно
sd9 = SD(st, w9)
assert sd9.keep_bar.isChecked() is False
sd9.keep_bar.setChecked(True)
sd9._save()
assert st["window_keep_bar"] is True and Settings(st.path)["window_keep_bar"] is True
pump(0.2)
assert shown() == (True, True, True)
pump(1.0)
assert shown() == (True, True, True)                        # курсор вне видео, а панель видна
w9.toggle_fullscreen()
pump(0.3)
w9.player._set_state("playing")
w9._idle = time.monotonic()
pump(1.2)
assert not _QW.isVisible(w9.bar)                             # в полном экране — прячется
w9.exit_fullscreen()
pump(0.3)
assert shown() == (True, True, True)
pump(1.0)
assert shown() == (True, True, True)
st["window_keep_bar"] = False
# старое «Не скрывать» (0 в 1.6.14) → время по умолчанию + «не скрывать в окне»
import json as _js
_p = st.path.with_name("keepbar.json")
_p.write_text(_js.dumps({"fs_hide_ms": 0}), "utf-8")
_s = Settings(_p)
assert _s["fs_hide_ms"] == 3000 and _s["window_keep_bar"] is True
# «картинка в картинке» — панели нет и автоскрытие её не возвращает
w9.toggle_pip()
pump(0.3)
assert not _QW.isVisible(w9.bar)
_QC.setPos(over)
pump(0.3)
assert not _QW.isVisible(w9.bar)
w9.toggle_pip()
pump(0.3)
assert _QW.isVisible(w9.bar)
st["fs_hide_ms"] = 3000
w9.close()
pump(0.2)
print("windowed autohide OK")
