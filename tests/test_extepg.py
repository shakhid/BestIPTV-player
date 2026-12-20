"""Сторонний EPG (XMLTV) дополняет программу плейлиста: для каналов без программы в плейлисте.
Программа плейлиста — главная; сторонняя — когда у канала нет EPG, программа пуста или ошибка.
Сопоставление по названию (без HD и т.п.) и вручную; большой файл — в фоне.
Запуск: python tests/test_extepg.py"""
import datetime as dt
import gzip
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

# каналы аккаунта: «Матч! Футбол 2 HD» и «Спорт Без EPG» — без EPG на сервере
fake_source.CHANNELS[101] = fake_source.CHANNELS[101] + [
    {"id": 20, "name": "Матч! Футбол 2 HD", "group_id": 1, "epg_id": 0, "href": fake_source.TEST, "pict": "",
     "adult": False},
    {"id": 21, "name": "Спорт Без EPG", "group_id": 1, "epg_id": 0, "href": fake_source.TEST, "pict": "",
     "adult": False}]

now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)


def xmltv(channels, per_channel=24, extra=""):
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<tv>']
    for cid, name in channels:
        out.append(f'<channel id="{cid}"><display-name>{name}</display-name></channel>')
    for cid, name in channels:
        for h in range(-per_channel // 2, per_channel // 2):
            a, b = now + dt.timedelta(hours=h), now + dt.timedelta(hours=h + 1)
            out.append(f'<programme start="{a:%Y%m%d%H%M%S} +0000" stop="{b:%Y%m%d%H%M%S} +0000" channel="{cid}">'
                       f'<title>XML {name} {a:%H}</title><desc>{extra}</desc></programme>')
    out.append("</tv>")
    return "\n".join(out).encode("utf-8")


SMALL = gzip.compress(xmltv([("perviy", "Первый канал"), ("karusel", "Карусель"), ("match2", "Матч! Футбол 2"),
                             ("other", "Другой спорт")]))
BIG = xmltv([(f"c{i}", f"Канал номер {i}") for i in range(2500)] + [("karusel", "Карусель")], per_channel=40,
            extra="Описание " * 20)
requests = []


class X(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        requests.append(self.path)
        body = SMALL if self.path.startswith("/small") else BIG if self.path.startswith("/big") else None
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


xs = ThreadingHTTPServer(("127.0.0.1", 0), X)
xs.daemon_threads = True
threading.Thread(target=xs.serve_forever, daemon=True).start()
XURL = f"http://127.0.0.1:{xs.server_port}"

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
from fake_source import FakeSource
from bestiptv.extepg import EXT_BASE, key_of, new_source
from bestiptv.modern import ModernWindow
from bestiptv.storage import Settings


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait(cond, t=20):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


api = FakeSource()
st = Settings()
st.data.update(open_startup=False)
src = new_source("url", XURL + "/small.xml.gz")
st["ext_epg"] = [src]
real_get = api.get_epg
api.get_epg = lambda eid, f, b: [] if eid == 13 else real_get(eid, f, b)      # «Карусель»: сервер пусто
w = ModernWindow(api, st)
w.resize(1300, 850)
w.show()
assert wait(lambda: len(w.channels) >= 6)
ext = w.ext_epg
assert wait(lambda: ext.loaded_at > 0 and not ext.busy)
by = {c.name: c for c in w.channels}
assert by["Первый"].epg_id == 11 and by["Карусель"].epg_id == 13
assert by["Матч! Футбол 2 HD"].epg_id >= EXT_BASE and by["Спорт Без EPG"].epg_id >= EXT_BASE   # свой номер
st_ = ext.status[src["id"]]
assert st_["ok"] and st_["channels"] == 4 and st_["matched"] == 2, st_                 # Карусель, Матч («Первый канал» ≠ «Первый»)
assert ext.match[key_of("Матч! Футбол 2 HD")][2] == "auto"                             # «HD» не мешает


def titles(ch):
    return [p.title for p in w.epg_fetch(ch.epg_id, 1, 1)]


# 1. есть программа плейлиста — она и показывается (сторонняя не подменяет)
t = titles(by["Первый"])
assert t and all(x.startswith("Передача 11") for x in t) and 11 not in ext.used
# 2. сервер вернул пусто — сторонняя
t = titles(by["Карусель"])
assert t and all(x.startswith("XML Карусель") for x in t) and 13 in ext.used
# 3. у канала нет EPG на сервере — сторонняя (на сервер такой номер не уходит)
sent = []
api.get_epg = lambda eid, f, b: sent.append(eid) or ([] if eid == 13 else real_get(eid, f, b))
t = titles(by["Матч! Футбол 2 HD"])
assert t and t[0].startswith("XML Матч! Футбол 2") and not sent
# 4. нигде нет — пусто
assert titles(by["Спорт Без EPG"]) == []
# 5. сервер ответил ошибкой — сторонняя (если есть)


def boom(eid, f, b):
    raise OSError("сервер недоступен")


api.get_epg = boom
assert titles(by["Карусель"])[0].startswith("XML")
try:
    w.epg_fetch(by["Первый"].epg_id, 1, 1)                 # «Первый канал» в XMLTV есть, но совпадения нет
    ok_first = True
except OSError:
    ok_first = False
assert ok_first is False                                    # нет стороннего — ошибка сервера как раньше
api.get_epg = lambda eid, f, b: [] if eid == 13 else real_get(eid, f, b)
print("priority OK")

# 5б. у плейлиста программа устарела (только прошедшие дни, сейчас ничего) — сторонняя.
# Окно «1 день» и окно панели «Программа» (6 назад) дают одинаковый результат.
from bestiptv.models import Program as _P
_old = [_P(title=f"Старая {i}", desc="", start=now - dt.timedelta(days=3, hours=-i),
           stop=now - dt.timedelta(days=3, hours=-i - 1)) for i in range(5)]
api.get_epg = lambda eid, f, b: (_old if b >= 3 else []) if eid == 13 else real_get(eid, f, b)
# дыры заполняются сторонним, прошедшие передачи плейлиста остаются (архив)
def now_title(progs):
    t = time.time()
    return next((p.title for p in progs if p.start_ts <= t < p.stop_ts), None)


assert now_title(w.epg_fetch(13, 1, 1)).startswith("XML Карусель")
full = w.epg_fetch(13, 2, 6)
assert now_title(full).startswith("XML Карусель") and full[0].title == "Старая 0"
assert [p.title for p in full if not p.ext] == [p.title for p in _old]        # все старые на месте
assert all(p.ext for p in full if p.title.startswith("XML")) and not any(p.ext for p in _old)
# в плейлисте программа кончается сегодня ночью (как TLC до 03:30) — дальше сторонний, без наложений
# (архив у обоих с «сейчас − 12 ч» — поровну, главная остаётся программа плейлиста)
_night = [_P(title=f"Ночь {i}", desc="", start=now - dt.timedelta(hours=12 - i), stop=now - dt.timedelta(hours=11 - i))
          for i in range(9)]                                                   # до «сейчас − 3 ч»
api.get_epg = lambda eid, f, b: _night if eid == 13 else real_get(eid, f, b)
m = w.epg_fetch(13, 1, 1)
assert [p.title for p in m if not p.ext] == [f"Ночь {i}" for i in range(9)] and now_title(m).startswith("XML Карусель")
assert all(a.stop_ts <= b.start_ts for a, b in zip(m, m[1:])), "передачи наложились"
assert 13 in ext.used
# у стороннего EPG архив длиннее (12 ч против 6 ч) — канал берёт сторонний, программа плейлиста — в дыры
_short = [_P(title=f"Коротко {i}", desc="", start=now - dt.timedelta(hours=6 - i), stop=now - dt.timedelta(hours=5 - i))
          for i in range(6)] + [_P(title="Далеко", desc="", start=now + dt.timedelta(days=3),
                                    stop=now + dt.timedelta(days=3, hours=1))]
api.get_epg = lambda eid, f, b: _short if eid == 13 else real_get(eid, f, b)
m = w.epg_fetch(13, 1, 1)
assert [p.title for p in m if not p.ext] == ["Далеко"], [p.title for p in m if not p.ext]
assert m[0].ext and m[0].start_ts == int((now - dt.timedelta(hours=12)).timestamp()) and 13 in ext.used
# у плейлиста архив длиннее или поровну — остаётся программа плейлиста (Первый: 1 день назад против 12 ч)
assert all(not p.ext for p in w.epg_fetch(11, 1, 1))
from bestiptv.extepg import longer_archive
_tie = [_P(title="t", desc="", start=now - dt.timedelta(hours=12, minutes=-30), stop=now)]
assert not longer_archive(_night, _tie, 1) and not longer_archive(_tie, _night, 1)   # полчаса — поровну
print("longest archive OK")
from bestiptv.extepg import fill_gaps
a = [_P("A", "", now, now + dt.timedelta(hours=1))]
b = [_P("B", "", now + dt.timedelta(minutes=30), now + dt.timedelta(hours=2)),
     _P("C", "", now + dt.timedelta(hours=1), now + dt.timedelta(hours=2))]
assert [p.title for p in fill_gaps(a, b)] == ["A", "C"]                       # «B» налезает на «A» — не берём
api.get_epg = lambda eid, f, b: _old if eid == 12 else real_get(eid, f, b)
assert w.epg_fetch(12, 2, 6)[0].title == "Старая 0"                         # стороннего нет — как раньше
api.get_epg = lambda eid, f, b: [] if eid == 13 else real_get(eid, f, b)

# 6. панель «Программа»: подпись источника
w.play_channel(by["Карусель"])
assert wait(lambda: w.prog_list.count() > 0)
assert "сторонний EPG" in w.epg_title.text(), w.epg_title.text()
w.play_channel(by["Первый"])
assert wait(lambda: w.prog_list.count() > 0 and "сторонний" not in w.epg_title.text())
print("panel label OK")

# 6б. автообновление плейлиста заменило записи каналов, пока грузилась программа — панель не зависает
# на «Загрузка программы…» (раньше ответ отбрасывался: self.current был уже другим объектом)
import copy
_slow = api.get_epg
api.get_epg = lambda eid, f, b: (time.sleep(0.6), _slow(eid, f, b))[1]
w.epg_cache.clear()
w.play_channel(by["Первый"])
pump(0.1)
w.current = copy.copy(w.current)                    # как после тихого обновления списка каналов
assert wait(lambda: w.prog_list.count() > 0, 5), w.epg_desc.text()
api.get_epg = _slow
# ответ, запрошенный до загрузки стороннего EPG, не запоминается на 10 минут как «Нет программы»
api.get_epg = lambda eid, f, b: (time.sleep(0.5), _night if eid == 13 else real_get(eid, f, b))[1]
w._now_cache.pop(13, None)
w.epg_cache.pop(13, None)
w._queue_now(13)
pump(0.1)
w._ext_gen += 1                                     # пока запрос шёл, сторонний EPG загрузился
assert wait(lambda: 13 not in w._now_pending, 5)
assert 13 in w._now_cache                           # на сейчас передача есть (из стороннего) — запомнено
saved_ext = ext.get
ext.get = lambda *a: None                           # стороннего нет: «сейчас» пусто
w._now_cache.pop(13, None)
w._queue_now(13)
pump(0.1)
w._ext_gen += 1
assert wait(lambda: 13 not in w._now_pending, 5)
assert 13 not in w._now_cache                       # не запомнено — строка спросит снова
ext.get = saved_ext
api.get_epg = lambda eid, f, b: [] if eid == 13 else real_get(eid, f, b)
print("stale/stuck OK")

# 7. вручную: «Спорт Без EPG» → «Другой спорт»; «Карусель» — не использовать
st["ext_epg_map"] = {key_of("Спорт Без EPG"): f"{src['id']}|other", key_of("Карусель"): "-"}
w.ext_epg_reload()
assert wait(lambda: not ext.busy and ext.loaded_key == ext.load_key())
assert titles(by["Спорт Без EPG"])[0].startswith("XML Другой спорт")
assert ext.match[key_of("Спорт Без EPG")][2] == "manual"
assert titles(by["Карусель"]) == []
assert Settings(st.path)["ext_epg_map"][key_of("Спорт Без EPG")] == f"{src['id']}|other"   # сохранено
print("manual mapping OK")

# 8. окна: источники и сопоставление
from bestiptv.ui_extepg import ExtEpgDialog, ExtEpgMapDialog
d = ExtEpgDialog(w)
assert d.list.count() == 1 and "совпало с вашими" in d.list.item(0).text(), d.list.item(0).text()
md = ExtEpgMapDialog(w)
rows = {md.table.item(r, 0).text(): (md.table.item(r, 1).text(), md.table.item(r, 2).text())
        for r in range(md.table.rowCount())}
assert "Первый" not in rows                                  # у него программа в плейлисте есть
assert rows["Спорт Без EPG"] == ("Другой спорт", "вручную"), rows
assert rows["Матч! Футбол 2 HD"] == ("Матч! Футбол 2", "авто"), rows
md.only_missing.setChecked(False)
assert md.table.rowCount() >= 6
md.close()
# галочка: выключить источник, не удаляя — программа из него не берётся; включить — снова берётся
d.list.item(0).setCheckState(Qt.Unchecked)
assert st["ext_epg"] and st["ext_epg"][0].get("off") and Settings(st.path)["ext_epg"][0].get("off")
assert wait(lambda: not ext.busy) and not ext.enabled() and d.list.count() == 1
pump(0.3)
assert titles(by["Матч! Футбол 2 HD"]) == [] and "выключен" in d.list.item(0).text()
d.list.item(0).setCheckState(Qt.Checked)
assert "off" not in st["ext_epg"][0]
assert wait(lambda: not ext.busy and ext.loaded_key == ext.load_key() and ext.loaded_at > 0)
assert titles(by["Матч! Футбол 2 HD"])
d.close()
from bestiptv.dialogs import SettingsDialog
sd = SettingsDialog(st, w)
assert sd.ext_btn.isEnabled() and "источников: 1" in sd.ext_info.text(), sd.ext_info.text()
sd.reject()
print("dialogs OK")

# 9. большой файл (≈2500 каналов, 100 тыс. передач): загрузка в фоне, окно отвечает
st["ext_epg_map"] = {}
big = new_source("url", XURL + "/big.xml")
st["ext_epg"] = [big, src]                                    # первый источник — большой
gaps, last = [], [time.monotonic()]
hb = QTimer()
hb.setInterval(10)
hb.timeout.connect(lambda: (gaps.append(time.monotonic() - last[0]), last.__setitem__(0, time.monotonic())))
hb.start()
t0 = time.monotonic()
w.ext_epg_reload()
assert wait(lambda: not ext.busy and ext.loaded_key == ext.load_key(), 60)
hb.stop()
assert ext.status[big["id"]]["channels"] == 2501 and ext.status[big["id"]]["ok"]
assert ext.match[key_of("Карусель")][0] == big["id"]           # нашёлся в первом источнике
assert ext.match[key_of("Матч! Футбол 2 HD")][0] == src["id"]  # во втором
print("big file OK", f"{time.monotonic() - t0:.1f} s, max gap {max(gaps) * 1000:.0f} ms, {len(BIG) // 1024} KB")
assert max(gaps) < 0.3, max(gaps)                # разбор отдаёт GIL окну

# 10. кэш: повторная загрузка без «обновить» — без скачивания; «Обновить сейчас» — скачивает
n = len(requests)
ext.loaded_key = ()
w.ext_epg_reload()
assert wait(lambda: not ext.busy and ext.loaded_key == ext.load_key())
assert len(requests) == n
w.ext_epg_reload(force=True)
assert wait(lambda: not ext.busy and len(requests) > n)
# 11. источник недоступен — ошибка в состоянии, остальные работают
bad = new_source("url", XURL + "/missing.xml")
st["ext_epg"] = [bad, src]
w.ext_epg_reload()
assert wait(lambda: not ext.busy and ext.loaded_key == ext.load_key())
assert "404" in ext.status[bad["id"]]["error"] and ext.status[src["id"]]["ok"]
assert titles(by["Матч! Футбол 2 HD"])
# 12. все источники убраны — сторонний EPG не используется
st["ext_epg"] = []
w.ext_epg_reload()
pump(0.3)
assert titles(by["Матч! Футбол 2 HD"]) == [] and not ext.match
print("cache/errors OK")
w.close()
pump(0.2)

# 13. быстрый разбор = обычный (те же каналы, передачи, сопоставление), на маленьком и большом файле
from bestiptv import xmltv as X
for blob in (SMALL, BIG):
    wanted = [X.Wanted(1, "", ("Карусель",)), X.Wanted(2, "", ("Матч! Футбол 2 HD",)),
              X.Wanted(3, "", ("Канал номер 7 FHD",)), X.Wanted(4, "match2", ())]
    r = []
    for f in (X.parse_fast, X.parse):
        cat, m = {}, {}
        out = f(blob, wanted, 2, 2, catalog=cat, matched=m, desc_limit=100)
        r.append((cat, m, {k: [(p.title, p.desc, p.start, p.stop) for p in v] for k, v in out.items()}))
    assert r[0] == r[1], "fast != slow"
# сущности, CDATA, одинарные кавычки, пояс без минут — как у обычного разбора
odd = ("""<?xml version="1.0" encoding="UTF-8"?><tv><channel id='a&amp;b'><display-name>A &amp; B</display-name></channel>"""
       f"""<programme start="{now:%Y%m%d%H%M%S} +0100" stop="{now + dt.timedelta(hours=1):%Y%m%d%H%M%S} +0100" """
       """channel="a&amp;b"><title><![CDATA[Кино & ТВ]]></title><desc>A &lt;b&gt; &quot;c&quot;</desc></programme></tv>""").encode()
outs = []
for f in (X.parse_fast, X.parse):
    cat = {}
    out = f(odd, [X.Wanted(1, "", ("A & B",))], 2, 2, catalog=cat)
    outs.append([(p.title, p.desc, p.start) for p in out.get(1, [])])
assert outs[0] and outs[0][0][0] == "Кино & ТВ" and outs[0][0][1] == 'A <b> "c"', outs
assert outs[0][0][2] == outs[1][0][2]
# не UTF-8 — быстрый отказывается, обычный разбирает
cp = '<?xml version="1.0" encoding="windows-1251"?><tv></tv>'.encode()
try:
    X.parse_fast(cp, [], 1, 1)
    raise AssertionError("should refuse")
except ValueError:
    pass
print("fast parser OK")

# 14. перезапуск: результат разбора берётся из снимка — без скачивания и без разбора файла
st["ext_epg"] = [src]
st["ext_epg_map"] = {}
w2 = ModernWindow(api, st)
w2.show()
assert wait(lambda: len(w2.channels) >= 6)
assert wait(lambda: w2.ext_epg.loaded_at > 0 and not w2.ext_epg.busy and w2.ext_epg.loaded_key == w2.ext_epg.load_key())
w2.close()
pump(0.3)
n_req = len(requests)
calls = []
_pf, _ps = X.parse_fast, X.parse
X.parse_fast = lambda *a, **k: calls.append(1) or _pf(*a, **k)
X.parse = lambda *a, **k: calls.append(1) or _ps(*a, **k)
t0 = time.monotonic()
w3 = ModernWindow(api, st)
w3.show()
assert wait(lambda: len(w3.channels) >= 6)
assert wait(lambda: w3.ext_epg.loaded_at > 0 and not w3.ext_epg.busy)
pump(0.5)
by3 = {c.name: c for c in w3.channels}
t3 = [p.title for p in w3.epg_fetch(by3["Матч! Футбол 2 HD"].epg_id, 1, 1)]
assert t3 and t3[0].startswith("XML Матч! Футбол 2"), t3
assert not calls and len(requests) == n_req, (calls, len(requests) - n_req)   # без разбора и скачивания
print("snapshot OK", f"{time.monotonic() - t0:.2f} s")
w3.close()
pump(0.2)
# «Открывать последний канал»: канал включается до загрузки стороннего EPG, у плейлиста программа
# устарела — когда сторонний загрузится, панель «Программа» должна показать его, а не «Нет программы»
api.get_epg = lambda eid, f, b: _old if eid == 13 else real_get(eid, f, b)
st.data.update(open_startup=True, last_channel=by["Карусель"].uid, ext_epg_map={})
st.save()
_snap = Settings.__mro__  # noqa
import bestiptv.extepg as _E
_orig_snap = _E.ExternalEpg.load_snapshot
_E.ExternalEpg.load_snapshot = lambda self: (time.sleep(1.0), _orig_snap(self))[1]   # снимок — позже канала
w3 = ModernWindow(api, st)
w3.show()
assert wait(lambda: w3.current is not None and w3.current.name == "Карусель")
assert wait(lambda: w3.ext_epg.loaded_at > 0 and not w3.ext_epg.busy)
assert wait(lambda: w3.prog_list.count() > 0 and "сторонний EPG" in w3.epg_title.text()), w3.epg_title.text()
c3 = next(c for c in w3.channels if c.name == "Карусель")
cur, _ = w3.now_program(c3)
assert cur is not None and cur.title.startswith("XML Карусель"), cur
_E.ExternalEpg.load_snapshot = _orig_snap
api.get_epg = lambda eid, f, b: [] if eid == 13 else real_get(eid, f, b)
st.data.update(open_startup=False)
print("startup last channel OK")
# каналы изменились — снимок сразу, а разбор заново в фоне
w3.ext_epg.loaded_key = ()
w3.ext_epg_reload()
assert wait(lambda: not w3.ext_epg.busy and w3.ext_epg.loaded_key == w3.ext_epg.load_key())
assert calls
X.parse_fast, X.parse = _pf, _ps
w3.close()
pump(0.2)
print("EXT EPG OK")

# 1.1.8: русская программа вместо немецкой (TLC), украинская — не русская
import datetime as _d118  # noqa: E402
from bestiptv.extepg import prefer_russian, russian_share  # noqa: E402
from bestiptv.models import Program as _P  # noqa: E402
_t0 = _d118.datetime(2026, 12, 20, tzinfo=_d118.timezone.utc)
def _mk(titles):
    return [_P(t, "", _t0 + _d118.timedelta(hours=i), _t0 + _d118.timedelta(hours=i + 1)) for i, t in enumerate(titles)]
_de = _mk(["Life of Baylen", "Ich ticke anders", "Die Restauratoren", "Extrem-Bau"])
_ru = _mk(["Реставраторы", "Жизнь Бейлена", "Экстремальное строительство", "Новости"])
_uk = _mk(["Фестивалі планет", "Їжа світу", "Реставратори", "Шлях"])
assert russian_share(_ru) == 1.0 and russian_share(_de) == 0.0 and russian_share(_uk) < 0.5
assert prefer_russian(_ru, _de) and not prefer_russian(_de, _ru) and not prefer_russian(_uk, _de)
assert not prefer_russian(_ru, _ru) and not prefer_russian([], _de)
# как у TLC: старые дни встроенной программы на русском, а сейчас — на немецком; в русской
# сторонней часть названий латиницей
_tlc = _mk(["Реставраторы"] * 30 + ["Ich ticke anders", "Life of Baylen", "Die Restauratoren"] * 30)
_ext = _mk(["Реставраторы 3", "Life of Baylen", "Экстремальное строительство", "Дом мечты"] * 20)
assert prefer_russian(_ext, _tlc), (russian_share(_tlc), russian_share(_ext))
print("prefer russian OK")
