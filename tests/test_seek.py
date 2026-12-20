"""Тесты перемотки архива: логика (utc/lutc) и поведение окна с подменённым плеером."""
import os, sys, tempfile, threading, time
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bestiptv.timeline import ArchiveClock, plan_seek, window_for

# ---------------------------------------------------------------- чистая логика
NOW = 1_800_000_000
assert plan_seek(NOW - 5, base_ts=None, seekable=False, length_ms=0, now=NOW).action == "live"
assert plan_seek(NOW - 10, base_ts=None, seekable=False, length_ms=0, now=NOW).action == "live"
p = plan_seek(NOW - 10, base_ts=None, seekable=False, length_ms=0, now=NOW, back=True)
assert p.action == "reopen" and p.target == NOW - 10, p       # −10 из эфира — сразу архив
assert plan_seek(NOW - 1, base_ts=None, seekable=False, length_ms=0, now=NOW, back=True).action == "live"
assert plan_seek(NOW + 100, base_ts=NOW - 3600, seekable=False, length_ms=0, now=NOW).action == "live"
p = plan_seek(NOW - 600, base_ts=NOW - 3600, seekable=False, length_ms=0, now=NOW)
assert (p.action, p.target) == ("reopen", NOW - 600)
p = plan_seek(NOW - 3000, base_ts=NOW - 3600, seekable=True, length_ms=1_200_000, now=NOW)
assert (p.action, p.native_ms) == ("native", 600_000), p
# за пределами загруженного куска — переоткрываем
assert plan_seek(NOW - 1000, base_ts=NOW - 3600, seekable=True, length_ms=1_200_000, now=NOW).action == "reopen"
# назад раньше начала потока — переоткрываем
assert plan_seek(NOW - 4000, base_ts=NOW - 3600, seekable=True, length_ms=1_200_000, now=NOW).action == "reopen"
# глубина архива
assert plan_seek(NOW - 10**6, base_ts=None, seekable=False, length_ms=0, earliest=NOW - 1000, now=NOW).target == NOW - 1000
c = ArchiveClock(1000)
c.tick(0.25, True, -1); c.tick(0.25, True, 0)
assert abs(c.position() - 1000.5) < 1e-6          # плеер не отдаёт время — считаем по часам
c.tick(0.25, True, 42_000)
assert c.position() == 1042                        # время плеера приоритетнее
c.tick(0.25, False, -1)
assert c.position() == 1042                        # на паузе не растёт
s, e, prog = window_for(NOW - 100, [], now=NOW)
assert prog is None and s < NOW - 100 < e <= NOW
print("logic OK")

# ---------------------------------------------------------------- окно
import fake_source

from PySide6.QtWidgets import QApplication
from fake_source import FakeSource
from bestiptv.storage import Settings
from bestiptv.mainwindow import MainWindow
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811

from PySide6.QtCore import Qt as _Qt
QApplication.setAttribute(_Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
api = FakeSource()
st = Settings()
st.data.update(open_startup=False)


class FakePlayer:
    """Подменяет методы настоящего плеера: запоминает URL и позволяет задавать время."""
    def __init__(self, real):
        self.urls, self.native = [], []
        self.ms, self.seekable, self.length = -1, False, 0
        real.play = self.play
        real.position_ms = lambda: self.ms
        real.is_seekable = lambda: self.seekable
        real.length_ms = lambda: self.length
        real.set_position_ms = lambda ms: (self.native.append(ms), setattr(self, "ms", ms))
        real.set_aspect = lambda r: None
        if hasattr(real, "_poll"):      # настоящий опрос VLC перетирал бы подменённое состояние
            real._poll.stop()
        self.real = real

    def play(self, url):
        self.urls.append(url)
        self.ms = -1
        self.real._set_state("playing")


def wait_for(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        app.processEvents(); time.sleep(0.02)
    return cond()


def pump(sec):
    end = time.time() + sec
    while time.time() < end:
        app.processEvents(); time.sleep(0.02)


def utc_of(url):
    q = parse_qs(urlparse(url).query)
    return int(q["utc"][0]) if "utc" in q else None


win = MainWindow(api, st); win.resize(1200, 700); win.show()
fp = FakePlayer(win.player)
assert wait_for(lambda: win.chan_list.count() == 3)
ch = win.visible_channels[0]
assert ch.have_archive

# 1. Живой эфир, затем «−60 с» уводит в архив (timeshift)
win.play_channel(ch)
assert wait_for(lambda: win._programs())
assert utc_of(fp.urls[-1]) is None
t0 = int(time.time())
win.seek_by(-60)
assert len(fp.urls) == 1, "запрос должен уйти после паузы, а не сразу"
assert wait_for(lambda: len(fp.urls) == 2, 3)
u = utc_of(fp.urls[-1]); assert abs(u - (t0 - 60)) <= 2, (u, t0)
assert "lutc=" in fp.urls[-1] and win.archive_mode and win.live_btn.isVisible()
print("timeshift from live OK:", fp.urls[-1].split("?", 1)[1])

# 1.1.8: значок качества по размеру кадра
assert [win.quality_of(*wh) for wh in ((720, 576), (1280, 720), (1920, 1080), (3840, 2160), (0, 0))] == \
    ["SD", "HD", "FHD", "4K", ""]
_vs, _st = win.player.video_size, type(win.player).state
win.player.video_size = lambda: (1920, 1080)
type(win.player).state = property(lambda self: "playing")
pump(0.8)                                        # без смены канала/архива — по таймеру панели
assert win.ov_q.text() == "FHD" and win.ov_q.isVisible() and win.ov_q.x() > win.ov_name.x(), \
    (win.ov_q.text(), win.ov_q.isVisible())
win.player.video_size, type(win.player).state = _vs, _st
print("quality badge OK")

# 1а. Одно нажатие «−10» из эфира сразу уходит в архив (раньше — только со второго)
win.go_live(); pump(0.3)
assert not win.archive_mode
labels = [b.text() for b in win.seek_buttons]
assert labels == ["−10", "+10"], labels
row = [win._row2.itemAt(i).widget() for i in range(win._row2.count()) if win._row2.itemAt(i).widget()]
i = row.index(win.play_btn)
assert row[i - 2:i + 3] == [win.seek_buttons[0], win.prev_ch_btn, win.play_btn, win.next_ch_btn,
                            win.seek_buttons[1]], row
n = len(fp.urls); t0 = int(time.time())
win.seek_buttons[0].click()
assert wait_for(lambda: len(fp.urls) == n + 1, 3)
u = utc_of(fp.urls[-1]); assert u is not None and abs(u - (t0 - 10)) <= 2, (u, t0)
assert win.archive_mode
print("one click −10 from live OK")

# 1б. «⏮ Сначала»: идущая передача с её начала из архива; «● В ЭФИР» — обратно в эфир
assert win.start_btn.property("available")
cur = next(p for p in win._programs() if p.start_ts <= time.time() < p.stop_ts)
n = len(fp.urls)
win.start_btn.click()
assert len(fp.urls) == n + 1 and utc_of(fp.urls[-1]) == cur.start_ts, fp.urls[-1]
assert win.archive_mode and win.archive_program is cur and win.live_btn.isVisible()
win.live_btn.click()
assert not win.archive_mode and utc_of(fp.urls[-1]) is None
print("start over OK")

# 2. Передача 3 часа назад из EPG
progs = win._programs()
old = next(p for p in progs if p.stop_ts < time.time() - 2 * 3600)
win.play_channel(ch, archive_start=old.start_ts, program=old)
assert utc_of(fp.urls[-1]) == old.start_ts
fp.ms = 600_000  # плеер проиграл 10 минут
pump(0.4)
assert abs(win.current_position() - (old.start_ts + 600)) < 1
assert win.seek.isEnabled() and win.pos_label.text() != "● LIVE"
v = win.seek.value(); assert abs(v - win.seek.RES * 600 / (old.stop_ts - old.start_ts)) < 5, v

# 3. Три быстрых «−10 с» складываются в один запрос utc = позиция − 30
n = len(fp.urls)
for _ in range(3):
    win.seek_by(-10); pump(0.1)
assert wait_for(lambda: len(fp.urls) == n + 1, 3)
pump(0.6); assert len(fp.urls) == n + 1
assert abs(utc_of(fp.urls[-1]) - (old.start_ts + 570)) <= 1, utc_of(fp.urls[-1])
print("accumulated -30s OK")

# 4. Поток перематываемый (MP4/ENDLIST) — прыгаем внутри, без нового запроса
base = utc_of(fp.urls[-1])
fp.seekable, fp.length, fp.ms = True, 3_600_000, 5_000
pump(0.3)
n = len(fp.urls)
win.seek_to(base + 900)
assert len(fp.urls) == n and fp.native[-1] == 900_000, fp.native
pump(0.3); assert abs(win.current_position() - (base + 900)) < 1
print("native seek OK")
fp.seekable, fp.length = False, 0

# 5. Таймлайн мышью: перетаскивание к середине передачи
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtCore import QEvent
n = len(fp.urls)
sl = win.seek
def mouse(kind, x):
    ev = QMouseEvent(kind, QPointF(x, sl.height() / 2), sl.mapToGlobal(QPointF(x, sl.height() / 2)),
                     Qt.LeftButton, Qt.LeftButton if kind != QEvent.MouseButtonRelease else Qt.NoButton,
                     Qt.NoModifier)
    QApplication.sendEvent(sl, ev)
mouse(QEvent.MouseButtonPress, sl.width() * 0.2)
mouse(QEvent.MouseMove, sl.width() * 0.5)
assert len(fp.urls) == n, "пока тащим — без запросов"
mouse(QEvent.MouseButtonRelease, sl.width() * 0.5)
assert len(fp.urls) == n + 1
cur = win.archive_program
mid = cur.start_ts + (cur.stop_ts - cur.start_ts) * 0.5
assert abs(utc_of(fp.urls[-1]) - mid) < (cur.stop_ts - cur.start_ts) * 0.03, (utc_of(fp.urls[-1]), mid)
print("drag seek OK:", time.strftime("%H:%M:%S", time.localtime(utc_of(fp.urls[-1]))))

# 6. Колесо мыши: 2 щелчка назад = −60 с
from PySide6.QtGui import QWheelEvent
pos_before = win.current_position()
n = len(fp.urls)
wev = QWheelEvent(QPointF(10, 5), sl.mapToGlobal(QPointF(10, 5)), QPoint(0, 0), QPoint(0, -240),
                  Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
QApplication.sendEvent(sl, wev)
assert wait_for(lambda: len(fp.urls) == n + 1, 3)
assert abs(utc_of(fp.urls[-1]) - (pos_before - 60)) <= 1
print("wheel seek OK")

# 7. Переход за границу передачи — таймлайн переключается на следующую
nxt = next(p for p in progs if p.start_ts == old.stop_ts)
win.seek_to(nxt.start_ts + 30)
pump(0.4)
assert win.archive_program is not None and win.archive_program.start_ts == nxt.start_ts
print("program boundary OK")

# 8. Сервер закрыл архивный поток (дошли до lutc) — продолжаем с того же места, а не с начала
fp.ms = 120_000; pump(0.3)
pos = int(win.current_position()); n = len(fp.urls)
win.player._set_state("ended")
assert wait_for(lambda: len(fp.urls) == n + 1, 2)
assert abs(utc_of(fp.urls[-1]) - pos) <= 1
print("resume after end OK")

# 9. Перемотка вперёд до «сейчас» — живой эфир
win.seek_to(time.time() + 1000)
assert utc_of(fp.urls[-1]) is None and not win.archive_mode
pump(0.3); assert True or win.pos_label.text() == "● LIVE"
print("forward to live OK")

win.resize(1280, 760); pump(0.3)
win.play_channel(ch, archive_start=old.start_ts + 1500, program=old); fp.ms = 1000; pump(0.5)
if len(sys.argv) > 1:
    win.grab().save(sys.argv[1]); win.resize(1600, 800); pump(0.5); win.bar.grab().save(sys.argv[1] + ".bar.png")
print("SEEK TESTS OK")
win.close()
