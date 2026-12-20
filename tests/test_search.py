"""Поиск по программе всех каналов («Где сегодня футбол?»), значок источника, непрозрачные
меню источника и окно настроек. Запуск: python tests/test_search.py"""
import datetime as dt, os, sys, tempfile, threading, time
from urllib.parse import parse_qs, urlparse

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import fake_source

NOW = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
_epg = fake_source.epg


def epg(epg_id, fwd, back):
    out = _epg(epg_id, fwd, back)
    for p in out:
        start = p["start"]
        h = round((start - NOW).total_seconds() / 3600)
        if epg_id == 12 and h == 0:
            p["title"] = "Футбол. Прямая трансляция"
        elif epg_id == 13 and h == 3:
            p["title"] = "ФУТБОЛ: обзор тура"
        elif epg_id == 11 and h == -5:
            p["title"] = "Футбол. Повтор матча"
        elif epg_id == 11 and h == 2:
            p["title"] = "Ёлки"
        elif epg_id == 11 and h == 24 * 6:
            p["title"] = "Футбол через неделю"       # дальше, чем «Программа вперёд» — не ищется
    return out


CALLS = []
fake_source.epg = lambda *a: (CALLS.append("get_epg2"), epg(*a))[1]

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from bestiptv import theme as T, winframe
from fake_source import FakeSource
from bestiptv.modern import ModernWindow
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
st.data.update(open_startup=False,
               epg_days_forward=2, epg_days_back=3)
w = ModernWindow(api, st)
w.resize(1400, 860)
w.show()
assert wait_for(lambda: w.chan_list.count() >= 3)
if hasattr(w.player, "_poll"):
    w.player._poll.stop()
played = []
w.player.play = lambda url: (played.append(url), w.player._set_state("playing"))

# --- значок аккаунта: круг с градиентом и первой буквой аккаунта (как в Google/Discord)
av = w.titlebar.avatar
assert av.text() == "" and not av.icon().isNull()
img = av.icon().pixmap(30, 30).toImage()
assert img.pixelColor(0, 0).alpha() == 0                                                   # углы прозрачны
edge = img.pixelColor(4, 15)
assert edge.alpha() > 200 and edge.saturation() > 80                                       # цветной круг
white = sum(1 for x in range(8, 22) for y in range(8, 22) if img.pixelColor(x, y).lightness() > 235)
assert white > 15, white                                                                  # белая буква
assert T.avatar_letter("demo@example.com") == "D" and T.avatar_letter("  8-ka TV") == "8"
a1, a2 = T.initials_avatar("demo@example.com", 30), T.initials_avatar("demo@example.com", 30)
assert a1.pixmap(30, 30).toImage() == a2.pixmap(30, 30).toImage()                         # цвет постоянный
assert T.initials_avatar("", 30).pixmap(30, 30).toImage().pixelColor(15, 9).lightness() > 200   # без имени — силуэт
print("avatar OK")

# --- короткий запрос — только каналы
w.search.setText("фу")
pump(0.5)
assert not w.hits.isVisible() and not w.hits_head.isVisible()

# --- «футбол»: программа всех каналов грузится в фоне, результаты — сразу по мере загрузки
n_epg = CALLS.count("get_epg2")
w.search.setText("футбол")
assert wait_for(lambda: w.hits.count() == 3, 10), w.hits.count()
assert CALLS.count("get_epg2") - n_epg <= 3                       # по одному запросу на канал с программой
titles = [w.hits.item(i).data(Qt.UserRole)[1].title for i in range(3)]
assert titles == ["Футбол. Прямая трансляция", "ФУТБОЛ: обзор тура", "Футбол. Повтор матча"], titles
assert w.hits.isVisible() and "3" in w.hits_head.text()
by_uid = {c.uid: c for c in w.channels}
uids = [w.hits.item(i).data(Qt.UserRole)[0] for i in range(3)]
assert [by_uid[u].epg_id for u in uids] == [12, 13, 11]
assert w.when_text(w.hits.item(0).data(Qt.UserRole)[1]).startswith("сейчас, до")
assert w.when_text(w.hits.item(1).data(Qt.UserRole)[1]).split(",")[0] in ("Сегодня", "Завтра")
# канал, где футбол идёт сейчас, есть и в списке каналов (поиск по текущей передаче)
assert any(w.chan_list.item(i).data(Qt.UserRole) == uids[0] for i in range(w.chan_list.count()))
# повторный поиск — без новых запросов
n = CALLS.count("get_epg2")
w.search.setText("футбо")
pump(0.6)
w.search.setText("футбол")
pump(0.6)
assert CALLS.count("get_epg2") == n and w.hits.count() == 3
# ё = е
w.search.setText("елки")
assert wait_for(lambda: w.hits.count() == 1)
w.search.setText("футбол")
assert wait_for(lambda: w.hits.count() == 3)
print("search OK")

# --- переходы: эфир, архив, будущая передача
w.hits.itemClicked.emit(w.hits.item(0))
assert w.current.uid == uids[0] and not w.archive_mode and played[-1] == by_uid[uids[0]].href
w.hits.itemClicked.emit(w.hits.item(2))
past = w.hits.item(2).data(Qt.UserRole)[1]
assert w.current.uid == uids[2] and w.archive_mode
assert parse_qs(urlparse(played[-1]).query)["utc"] == [str(past.start_ts)], played[-1]
w.hits.itemClicked.emit(w.hits.item(1))
fut = w.hits.item(1).data(Qt.UserRole)[1]
assert w.current.uid == uids[1] and not w.archive_mode
assert wait_for(lambda: w.prog_list.currentItem() is not None and
                w.prog_list.currentItem().data(Qt.UserRole).start_ts == fut.start_ts, 5)
assert "ФУТБОЛ" in w.statusBar().currentMessage()
# без архива прошедшие передачи не показываются
for c in w.channels:
    c.have_archive = False
w.search.setText("футбо")
assert wait_for(lambda: w.hits.count() == 2)
w.search.clear()
pump(0.5)
assert not w.hits.isVisible() and w.chan_list.isVisible()
print("navigation OK")

# --- после поиска список каналов снова занимает всю панель (не «уезжает» вниз)
def full_height():
    pump(0.4)
    top = w.chan_list.mapTo(w.left_panel, w.chan_list.rect().topLeft()).y()
    return w.chan_list.height() > w.left_panel.height() * 0.6 and top < 200, (w.chan_list.height(), top)


h0 = full_height()
assert h0[0], h0
for q in ("футбол", "фу", "", "zzzz", "", "футбол", "Карус", ""):
    w.search.setText(q)
    pump(0.5)
    if not q:
        assert full_height()[0], (q, full_height())
w.search.setText("zzzz")
pump(0.6)
assert full_height()[0] and "не найдены" in w.hits_head.text()       # нет передач — каналы как обычно
w.search.clear()
print("layout after search OK")

# --- поиск канала — по всем каналам, даже если выбрана категория
kids = next(c for c in w.channels if c.group_id == 2)
news = next(c for c in w.channels if c.group_id == 1)
w.group_box.setCurrentIndex(w.group_box.findData(str(kids.group_id)))
pump(0.2)
assert [w.chan_list.item(i).data(Qt.UserRole) for i in range(w.chan_list.count())] == [kids.uid]
w.search.setText(news.name[:4])
pump(0.4)
found = [w.chan_list.item(i).data(Qt.UserRole) for i in range(w.chan_list.count())]
assert news.uid in found, found
w.search.clear()
pump(0.3)
assert [w.chan_list.item(i).data(Qt.UserRole) for i in range(w.chan_list.count())] == [kids.uid]
print("search all channels OK")

# --- категории: до 8 — все видны, «Ещё» нет; больше 8 — первые 8, остальные в «Ещё»
from PySide6.QtWidgets import QPushButton
from bestiptv.mainwindow import ALL_GROUP


def chips_for(n):
    w.group_box.blockSignals(True)
    w.group_box.clear()
    w.group_box.addItem("Все", ALL_GROUP)
    for i in range(n):
        w.group_box.addItem(f"Кат {i}", f"g{i}")
    w.group_box.blockSignals(False)
    w._rebuild_chips()
    pump(0.1)
    texts = [b.text() for b in w.chips_w.findChildren(QPushButton) if b.parent() is w.chips_w and not b.isHidden()]
    more = next((b for b in w.chips_w.findChildren(QPushButton) if b.text() == "Ещё"), None)
    return texts, more


for n in (6, 8):
    texts, more = chips_for(n)
    assert more is None and len(texts) == n + 1, (n, texts)
texts, more = chips_for(9)
assert more is not None and len(texts) == 1 + 8 + 1 and len(more.menu().actions()) == 1, texts
texts, more = chips_for(12)
assert len(more.menu().actions()) == 4
w.reload()
assert wait_for(lambda: w.chan_list.count() >= 1)
print("chips OK")

# --- меню аккаунта и настройки: непрозрачные, без своей тени (тень — системная)
m = w.account_menu
m.popup_under(av)
pump(0.2)
assert not m.testAttribute(Qt.WA_TranslucentBackground)
assert not (m.windowFlags() & Qt.NoDropShadowWindowHint)
assert m.layout().contentsMargins().left() == 0 and m.card.graphicsEffect() is None
m.hide()
from bestiptv.dialogs import SettingsDialog
d = SettingsDialog(st, w)
d.show()
pump(0.2)
assert not d.testAttribute(Qt.WA_TranslucentBackground) and d.layout().contentsMargins().top() == 0
from PySide6.QtWidgets import QFrame
assert all(f.graphicsEffect() is None for f in d.findChildren(QFrame))
img = d.grab().toImage()
assert img.pixelColor(1, 1).alpha() == 255                         # угол закрашен — окно непрозрачное
assert winframe.apply(d) is (sys.platform == "win32")
d.reject()
# буфер: 0,5 с есть, по умолчанию 1 с
d = SettingsDialog(st, w)
assert d.buffer.itemData(0) == 500 and d.buffer.currentData() == 1000 and "1 " in d.buffer.currentText()
d.reject()
w.close()
pump(0.2)
print("SEARCH OK")

# --- нагрузка: быстро печатаем и стираем, пока программа грузится в фоне (раньше мог быть вылет)
import gc, random
w2 = ModernWindow(api, st)
w2.resize(1400, 860)
w2.show()
assert wait_for(lambda: w2.chan_list.count() >= 1)
w2.epg_cache.clear()
random.seed(1)
for i in range(300):
    t = w2.search.text()
    if t and random.random() < 0.45:
        w2.search.setText(t[:-1])                      # стираем
    elif random.random() < 0.1:
        w2.search.clear()
    else:
        w2.search.setText(t + random.choice("футбол ёлки Россия"))
    if i % 7 == 0:
        w2.epg_cache.clear()
        w2._idx_failed.clear()
    app.processEvents()
    if i % 25 == 0:
        gc.collect()
        pump(0.05)
w2.search.clear()
pump(1.5)
gc.collect()
assert w2.chan_list.isVisible() and not w2.hits.isVisible()
w2.close()
pump(0.3)
print("search stress OK")
