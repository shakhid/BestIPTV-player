"""Порядок каналов и категорий: 9 сортировок каналов, 6 категорий, ручной порядок (несколько
каналов вверх/вниз/в начало/в конец, перетаскивание), «Избранное» в любом месте среди категорий,
скрытые категории; всё запоминается. Запуск: python tests/test_sorting.py"""
import os, sys, tempfile, threading, time
from types import SimpleNamespace
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bestiptv import sorting as S


# --- 1. чистые функции
def ch(name, uid, num=0, arch=False):
    return SimpleNamespace(name=name, uid=uid, number=num, have_archive=arch)


chs = [ch("Россия 1", "r1", 3), ch("ТНТ", "tnt", 1, True), ch("Ёлка", "e"), ch("Первый", "p", 2),
       ch("Канал 10", "k10"), ch("Канал 2", "k2")]
names = lambda xs: [c.uid for c in xs]                                   # noqa: E731
assert names(S.sort_channels(chs, "site")) == ["r1", "tnt", "e", "p", "k10", "k2"]
assert names(S.sort_channels(chs, "az")) == ["e", "k2", "k10", "p", "r1", "tnt"]   # Ё как Е, 2 раньше 10
assert names(S.sort_channels(chs, "za")) == ["tnt", "r1", "p", "k10", "k2", "e"]
assert names(S.sort_channels(chs, "manual", order=["p", "zzz", "tnt"])) == ["p", "tnt", "r1", "e", "k10", "k2"]
assert names(S.sort_channels(chs, "recent", history=["k2", "p"]))[:2] == ["k2", "p"]
assert names(S.sort_channels(chs, "often", counts={"e": 5, "tnt": 2}))[:3] == ["e", "tnt", "r1"]
assert names(S.sort_channels(chs, "fav", favorites=["k10"]))[0] == "k10"
assert names(S.sort_channels(chs, "archive"))[0] == "tnt"
assert names(S.sort_channels(chs, "number")) == ["tnt", "p", "r1", "e", "k10", "k2"]  # нет номера — место
seq = list("abcdef")
assert S.move(seq, {"c", "e"}, "up") == list("acbedf")
assert S.move(seq, {"a", "b"}, "up") == seq                              # выше некуда
assert S.move(seq, {"b", "d"}, "down") == list("acbedf")
assert S.move(seq, {"f"}, "down") == seq
assert S.move(seq, {"d", "b"}, "top") == list("bdacef")
assert S.move(seq, {"a", "c"}, "bottom") == list("bdefac")
assert S.merge_order(["x", "a", "b", "y"], ["b", "a"]) == ["b", "a", "x", "y"]
gs = [("__fav__", "★", 2), ("1", "Новости", 5), ("2", "Детские", 9), ("3", "Авто", 1)]
assert [g[0] for g in S.sort_categories(gs, "site", pinned=("__fav__",))] == ["__fav__", "1", "2", "3"]
assert [g[0] for g in S.sort_categories(gs, "az", pinned=("__fav__",))] == ["__fav__", "3", "2", "1"]
assert [g[0] for g in S.sort_categories(gs, "za", pinned=("__fav__",))] == ["__fav__", "1", "2", "3"]
assert [g[0] for g in S.sort_categories(gs, "count", pinned=("__fav__",))] == ["__fav__", "2", "1", "3"]
assert [g[0] for g in S.sort_categories(gs, "recent", recent={"3": 5, "2": 9}, pinned=("__fav__",))] \
    == ["__fav__", "2", "3", "1"]
assert [g[0] for g in S.sort_categories(gs, "manual", order=["2", "__fav__"], pinned=("__fav__",))] \
    == ["2", "__fav__", "1", "3"]                                        # «Избранное» — где угодно
assert [g[0] for g in S.sort_categories(gs, "manual", order=["2", "1"], pinned=("__fav__",))] \
    == ["__fav__", "2", "1", "3"]                                        # его не двигали — первым
d = {"chan_sort": "bogus", "cat_sort": "count", "chan_order": {"1": ["a", 5]}, "cat_order": "x",
     "cat_hidden": ["1"], "watch_counts": {"a": 2, "b": True, "c": -1}, "cat_recent": {"1": 1.5, "2": "x"}}
S.clean_settings(d)
assert d["chan_sort"] == "site" and d["cat_sort"] == "count" and d["chan_order"] == {"1": ["a"]}
assert d["cat_order"] == [] and d["watch_counts"] == {"a": 2} and d["cat_recent"] == {"1": 1.5}
print("sorting functions OK")

# --- 2. окно
import fake_source
fake_source.CHANNELS[101] = fake_source.CHANNELS[101] + [
    {"id": 30 + i, "name": n, "group_id": 1, "epg_id": 0, "href": fake_source.TEST, "pict": "", "adult": False}
    for i, n in enumerate(["Аврора", "Звезда", "Мир"])]
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
from fake_source import FakeSource
from bestiptv.mainwindow import ALL_GROUP, FAV_GROUP, HISTORY_GROUP
from bestiptv.modern import ModernWindow
from bestiptv.storage import Settings


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.005)


def wait(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


api = FakeSource()
st = Settings()
st.data.update(open_startup=False, mica=False,
               restore_group=False)
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
assert wait(lambda: len(w.channels) >= 6)


def shown():
    return [w.chan_list.item(i).text().split(". ", 1)[-1].replace("★ ", "").replace("🔒 ", "")
            for i in range(w.chan_list.count())]


def select(gid):
    w.group_box.setCurrentIndex(w.group_box.findData(gid))
    pump(0.1)


select("1")                                                       # «Новости»
assert shown() == ["Первый", "Россия 24", "Аврора", "Звезда", "Мир"], shown()
w.set_channel_sort("az")
assert shown() == ["Аврора", "Звезда", "Мир", "Первый", "Россия 24"], shown()
w.set_channel_sort("za")
assert shown()[0] == "Россия 24"
assert w.chan_list.dragDropMode() == w.chan_list.dragDropMode().NoDragDrop
# ручной порядок: выбрать «Мир» и «Аврора» → в начало (порядок становится «свой» с экрана за основу)
w.set_channel_sort("site")
for i in range(w.chan_list.count()):
    it = w.chan_list.item(i)
    it.setSelected(it.text().endswith(("Мир", "Аврора")))
w.move_selected_channels("top")
assert st["chan_sort"] == "manual"
assert shown() == ["Аврора", "Мир", "Первый", "Россия 24", "Звезда"], shown()
assert sorted(x.text().split(". ")[-1] for x in w.chan_list.selectedItems()) == ["Аврора", "Мир"]
assert w.sort_hint.isVisible() and "2" in w.sort_hint.text()            # «Выбрано каналов: 2 …»
if len(sys.argv) > 1:
    w.grab().save(sys.argv[1])
w.move_selected_channels("down")
assert shown() == ["Первый", "Аврора", "Мир", "Россия 24", "Звезда"], shown()
w.move_selected_channels("bottom")
assert shown() == ["Первый", "Россия 24", "Звезда", "Аврора", "Мир"], shown()
w.move_selected_channels("up")
assert shown() == ["Первый", "Россия 24", "Аврора", "Мир", "Звезда"], shown()
assert w.chan_list.dragDropMode() == w.chan_list.dragDropMode().InternalMove      # мышью — тоже
# «перетащили мышью»: модель переставила строки — порядок сохраняется
w.chan_list.model().moveRow(w.chan_list.rootIndex(), 4, w.chan_list.rootIndex(), 0)
pump(0.1)
assert shown()[0] == "Звезда" and st["chan_order"]["1"][0].endswith(":31"), st["chan_order"]
w._fill_channels()
assert shown() == ["Звезда", "Первый", "Россия 24", "Аврора", "Мир"], shown()
# в другой категории свой ручной порядок не мешает
select("2")
assert shown() == ["Карусель"]
select(ALL_GROUP)
assert shown()[0] == "Первый"
# поиск и «Недавние» — порядок не меняется
w.search.setText("р")
pump(0.1)
assert not w._can_move()
w.search.setText("")
print("channel sorting OK")

# остальные сортировки в окне
w.play_channel(next(c for c in w.channels if c.name == "Мир"))
w.play_channel(next(c for c in w.channels if c.name == "Мир"))   # тот же канал (перемотка) — не новый просмотр
w.play_channel(next(c for c in w.channels if c.name == "Звезда"))
w.play_channel(next(c for c in w.channels if c.name == "Мир"))
pump(0.2)
uid = {c.name: c.uid for c in w.channels}
assert st["watch_counts"][uid["Мир"]] == 2 and st["watch_counts"][uid["Звезда"]] == 1
select("1")
w.set_channel_sort("often")
assert shown()[:2] == ["Мир", "Звезда"], shown()
w.set_channel_sort("recent")
assert shown()[:2] == ["Мир", "Звезда"], shown()
st.data["favorites"] = [uid["Россия 24"]]
w.set_channel_sort("fav")
assert shown()[0] == "Россия 24"
w.set_channel_sort("number")
assert shown() == ["Первый", "Россия 24", "Аврора", "Звезда", "Мир"], shown()
w.set_channel_sort("archive")
assert len(shown()) == 5
print("other channel sorts OK")

# --- категории: «Избранное» среди категорий, свой порядок, скрытие
def chips():
    return [g for g, b in w._chip_btns.items()]


w.set_category_sort("site")
assert chips() == [ALL_GROUP, FAV_GROUP, "1", "2"], chips()
w.set_category_sort("za")
assert chips() == [ALL_GROUP, FAV_GROUP, "1", "2"]                # Новости, Детские (Я→А)
w.set_category_sort("az")
assert chips() == [ALL_GROUP, FAV_GROUP, "2", "1"]
w.set_category_sort("count")
assert chips() == [ALL_GROUP, FAV_GROUP, "1", "2"]
from bestiptv.ui_sorting import CategoriesDialog
dlg = CategoriesDialog(w)
ids = dlg._ids()
assert ids[0] == FAV_GROUP
for i in range(dlg.list.count()):
    dlg.list.item(i).setSelected(dlg.list.item(i).data(Qt.UserRole) == FAV_GROUP)
dlg.move("bottom")                                                 # «Избранное» — в конец
for i in range(dlg.list.count()):
    if dlg.list.item(i).data(Qt.UserRole) == "2":
        dlg.list.item(i).setCheckState(Qt.Unchecked)                # «Детские» — скрыть
order, hidden = dlg.result_order()
assert order[-1] == FAV_GROUP and hidden == ["2"] and dlg.new_mode == "manual"
dlg.accept()
st.data["cat_order"], st.data["cat_hidden"], st.data["cat_sort"] = order, hidden, "manual"
w._fill_groups()
assert chips() == [ALL_GROUP, "1", FAV_GROUP], chips()
assert w.group_box.findData("2") < 0                              # скрытой нет среди категорий
select(ALL_GROUP)
assert "Карусель" in shown()                                       # …а её каналы — во «Все»
w.set_category_sort("recent")
st.data["cat_recent"] = {"1": 10.0}
w._fill_groups()
assert chips()[:2] == [ALL_GROUP, FAV_GROUP]
from PySide6.QtWidgets import QMenu
m = QMenu()
w.fill_sort_menu(m)
assert sum(1 for a in m.actions() if a.isCheckable()) == 9 + 6
d2 = CategoriesDialog(w)
d2.reset()
assert d2.new_mode == "site" and d2._ids()[0] == FAV_GROUP
d2.reject()
from bestiptv.m3u import parse as parse_m3u
pl = parse_m3u('#EXTM3U\n#EXTINF:-1 tvg-chno="7",A\nhttp://x/a\n#EXTINF:-1,B\nhttp://x/b\n', "m3u-1")
assert [c.number for c in pl.channels] == [7, 0]
w.close()
pump(0.2)

# всё запомнилось
st2 = Settings()
assert st2["chan_sort"] == "archive" and st2["cat_sort"] == "recent" and st2["cat_hidden"] == ["2"]
assert st2["cat_order"][-1] == FAV_GROUP and st2["chan_order"]["1"][0].endswith(":31")
print("categories OK")
print("SORTING OK")
