"""Источники M3U: разбор, архив (catchup), XMLTV, файл/ссылка с кэшем, окно выбора источника,
главное окно с плейлистом M3U, автовход. Запуск: python tests/test_m3u.py"""
import datetime as dt
import functools, gzip, os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bestiptv import local as L, m3u, xmltv
from bestiptv.m3u import PlaylistError, parse

# ------------------------------------------------------------------ 1. разбор M3U
NOW = int(time.time()) // 3600 * 3600
S, N = NOW - 7200, NOW                     # архив: с двух часов назад до «сейчас»
p = parse('\ufeff#EXTM3U url-tvg="http://127.0.0.1:1/a.xml.gz, http://127.0.0.1:1/b.xml" catchup="shift" catchup-days="5"\r\n'
          '#EXTINF:-1 tvg-id="one" tvg-name="Первый" tvg-logo="http://logo/1.png" group-title="Эфир, общие",Первый HD\r\n'
          'http://srv/1/index.m3u8?token=a\r\n'
          '#EXTINF:-1 tvg-id="two" group-title="Эфир" catchup="flussonic" catchup-days="3",Второй\n'
          'http://fl.tv/two/mpegts?token=b\n'
          '#EXTINF:-1 group-title="Эфир" catchup="flussonic-hls",Третий\n'
          'http://fl.tv/three/index.m3u8\n'
          '#EXTINF:0 catchup="default" catchup-source="http://arc/{utc}/{lutc}/{duration:60}/${(b)yyyy-MM-dd}.m3u8",Шаблон\n'
          'http://arc/live.m3u8\n'
          '#EXTINF:-1 catchup="append" catchup-source="?start=${start}&end=${end}",Добавка\n'
          'http://ap/live.ts\n'
          '#EXTINF:-1 catchup="xc",XC\n'
          'http://xc.host:8080/live/user/pass/123.ts\n'
          '#EXTINF:-1 catchup="none" tvg-rec="2",Rec\n'
          'http://rec/1.ts\n'
          '#EXTGRP:Кино\n#EXTINF:-1,Без атрибутов\nhttp://x/y.ts\n'
          '#EXTINF:-1,Вредный\nfile:///C:/Windows/win.ini\n'
          '#EXTINF:-1,Вредный 2\n\\\\evil\\share\\a.ts\n'
          '#EXTINF:-1 group-title="XXX 18+",Ночь\nhttp://n/n.ts\n'
          '#EXTINF:-1,Первый HD\nhttp://dup/1.ts\n'
          'http://plain.host/live/stream.m3u8\n', "m3u-test")
names = [c.name for c in p.channels]
assert names == ["Первый HD", "Второй", "Третий", "Шаблон", "Добавка", "XC", "Rec", "Без атрибутов", "Ночь",
                 "Первый HD", "stream"], names
assert p.epg_urls == ["http://127.0.0.1:1/a.xml.gz", "http://127.0.0.1:1/b.xml"]
assert p.groups == ["Эфир, общие", "Эфир", "Без группы", "Кино", "XXX 18+"], p.groups
c = {}
for x in p.channels:
    c.setdefault(x.name, x)
assert c["Первый HD"].tvg_id == "one" and c["Первый HD"].pict == "http://logo/1.png"
assert c["Первый HD"].catchup == "shift" and c["Первый HD"].archive_days == 5      # из заголовка
assert c["Первый HD"].archive_url(S, N) == f"http://srv/1/index.m3u8?token=a&utc={S}&lutc={N}"
assert c["Второй"].archive_url(S, N) == f"http://fl.tv/two/timeshift_abs-{S}.ts?token=b" and c["Второй"].archive_days == 3
assert c["Третий"].archive_url(S, N) == f"http://fl.tv/three/index-{S}-7200.m3u8"
day = dt.datetime.fromtimestamp(S, dt.timezone.utc).strftime("%Y-%m-%d")
assert c["Шаблон"].archive_url(S, N) == f"http://arc/{S}/{N}/120/{day}.m3u8"
assert c["Добавка"].archive_url(S, N) == f"http://ap/live.ts?start={S}&end={N}"
xt = dt.datetime.fromtimestamp(S, dt.timezone.utc).strftime("%Y-%m-%d:%H-%M")
assert c["XC"].archive_url(S, N) == f"http://xc.host:8080/timeshift/user/pass/120/{xt}/123.ts"
assert c["Rec"].catchup == "" and not c["Rec"].have_archive          # catchup="none" важнее tvg-rec
assert c["Без атрибутов"].group_id == "Кино" and c["Без атрибутов"].catchup == "shift"   # заголовок
assert c["Ночь"].adult and not c["Первый HD"].adult
assert len({x.uid for x in p.channels}) == len(p.channels)          # одинаковые названия — разные uid
assert p.have_archive
# uid устойчив к смене токена в ссылке (избранное не теряется после обновления)
p2 = parse('#EXTM3U\n#EXTINF:-1 tvg-id="one" group-title="Эфир, общие",Первый HD\nhttp://srv/1/index.m3u8?token=ZZZ\n', "m3u-test")
assert p2.channels[0].uid == c["Первый HD"].uid
# tvg-rec без catchup — архив в формате shift (?utc=&lutc=)
p3 = parse('#EXTM3U\n#EXTINF:-1 tvg-rec="3",A\nhttp://h/a.m3u8\n')
assert p3.channels[0].catchup == "shift" and p3.channels[0].archive_days == 3
# кодировки, плохие файлы
assert parse("#EXTM3U\n#EXTINF:-1,Канал\nhttp://h/a\n".encode("cp1251").decode("cp1251")).channels[0].name == "Канал"
assert m3u.decode("#EXTM3U\n#EXTINF:-1,Канал\n".encode("cp1251")).startswith("#EXTM3U\n#EXTINF:-1,Канал")
for bad, msg in (("", "пуст"), ("<html><body>404</body></html>", "не плейлист"), ("#EXTM3U\n", "нет каналов"),
                 ("#EXTM3U\n#EXTINF:-1,A\nfile:///etc/passwd\n", "поддерживаемыми")):
    try:
        parse(bad)
        raise AssertionError(bad)
    except PlaylistError as e:
        assert msg in str(e), (bad, e)
try:
    m3u.decode(b"\x00\x01\x02binary")
    raise AssertionError("binary")
except PlaylistError as e:
    assert "двоичный" in str(e)
print("parser OK")

# ------------------------------------------------------------------ 2. XMLTV
def xmltv_doc(day0: dt.datetime) -> bytes:
    rows = []
    for ch, start_h in (("one.tv", 0), ("Two-ID", 0)):
        for h in range(-30, 30):
            a = day0 + dt.timedelta(hours=h)
            b = a + dt.timedelta(hours=1)
            rows.append(f'<programme start="{a:%Y%m%d%H%M%S} +0000" stop="{b:%Y%m%d%H%M%S} +0000" channel="{ch}">'
                        f'<title>{ch} {a:%H}</title><desc>Описание</desc></programme>')
    # время с поясом +0300 — та же передача по UTC
    a = day0 + dt.timedelta(hours=3)
    rows.append(f'<programme start="{a:%Y%m%d%H%M%S} +0300" stop="{a + dt.timedelta(minutes=30):%Y%m%d%H%M%S} +0300" '
                f'channel="tz"><title>TZ</title></programme>')
    return ('<?xml version="1.0" encoding="UTF-8"?><tv>'
            '<channel id="one.tv"><display-name>Первый канал</display-name></channel>'
            '<channel id="Two-ID"><display-name>Второй</display-name></channel>'
            '<channel id="tz"><display-name>Часовой пояс HD</display-name></channel>'
            + "".join(rows) + "</tv>").encode("utf-8")


now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
doc = xmltv_doc(now)
want = [xmltv.Wanted(1, "ONE.TV", ("x",)), xmltv.Wanted(2, "", ("Второй",)), xmltv.Wanted(3, "", ("Часовой пояс",)),
        xmltv.Wanted(4, "nope", ("Нет такого",))]
for data in (doc, gzip.compress(doc)):
    r = xmltv.parse(data, want)
    assert len(r[1]) == 60 and len(r[2]) == 60 and 4 not in r, {k: len(v) for k, v in r.items()}
    assert r[1][0].start < r[1][1].start and r[1][0].desc == "Описание"
    assert r[3][0].start == now and r[3][0].title == "TZ"          # 03:00 +0300 = 00:00 UTC
try:
    xmltv.parse(b"<tv><programme", want)
    raise AssertionError("broken xml")
except ValueError:
    pass
print("xmltv OK")

# ------------------------------------------------------------------ 3. файл / ссылка, кэш, ошибки
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
WEB = tempfile.mkdtemp()
SimpleHTTPRequestHandler.log_message = lambda *a: None
web = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(SimpleHTTPRequestHandler, directory=WEB))
threading.Thread(target=web.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{web.server_port}"
open(os.path.join(WEB, "epg.xml.gz"), "wb").write(gzip.compress(doc))
PLAYLIST = (f'#EXTM3U url-tvg="{BASE}/epg.xml.gz"\n'
            '#EXTINF:-1 tvg-id="one.tv" group-title="Новости" catchup="shift" catchup-days="2",Первый\n'
            f'{BASE}/live/1.m3u8\n'
            '#EXTINF:-1 group-title="Новости",Второй\n'
            f'{BASE}/live/2.m3u8\n'
            '#EXTINF:-1 group-title="Кино" catchup="flussonic",Кино 1\n'
            f'{BASE}/kino/index.m3u8\n')
open(os.path.join(WEB, "list.m3u"), "w", encoding="utf-8").write(PLAYLIST)
open(os.path.join(WEB, "list.m3u.gz"), "wb").write(gzip.compress(PLAYLIST.encode()))
open(os.path.join(WEB, "page.html"), "w").write("<html>не плейлист</html>")

from bestiptv.storage import Settings
st = Settings()
assert st["source"] == {} and st["m3u_sources"] == []
for url, msg in ((f"{BASE}/missing.m3u", "404"), (f"{BASE}/page.html", "не плейлист"),
                 ("ftp://x/y.m3u", "http://"), ("http://no-such-host.invalid/x.m3u", "")):
    prov = L.LocalProvider(st)
    try:
        prov.load(L.new_source("url", url), force=True)
        raise AssertionError(url)
    except PlaylistError as e:
        assert msg in str(e), (url, str(e))
print("url errors OK")

src = L.new_source("url", f"{BASE}/list.m3u.gz")
prov = L.LocalProvider(st)
assert len(prov.load(src, force=True).channels) == 3                 # сжатый плейлист распаковывается
src = L.new_source("url", f"{BASE}/list.m3u")
assert src["name"].startswith("127.0.0.1") and src["id"].startswith("m3u-")
prov = L.LocalProvider(st)
parsed = prov.load(src, force=True)
assert len(parsed.channels) == 3 and (L.cache_dir() / f"{src['id']}.m3u").exists()
# сервер «упал» — открывается сохранённая копия с предупреждением
os.rename(os.path.join(WEB, "list.m3u"), os.path.join(WEB, "list.bak"))
parsed = prov.load(src, force=True)
assert len(parsed.channels) == 3 and "сохранённая копия" in prov.warning, prov.warning
# свежая копия без force — сеть не нужна, предупреждения нет
assert len(prov.load(src).channels) == 3 and not prov.warning
os.rename(os.path.join(WEB, "list.bak"), os.path.join(WEB, "list.m3u"))
# файл
fpath = os.path.join(WEB, "local.m3u")
open(fpath, "w", encoding="utf-8").write(PLAYLIST)
fsrc = L.new_source("file", fpath)
assert fsrc["name"] == "local" and len(L.LocalProvider(st).load(fsrc).channels) == 3
for bad, msg in ((os.path.join(WEB, "nope.m3u"), "не найден"),):
    try:
        L.LocalProvider(st).load(L.new_source("file", bad))
        raise AssertionError(bad)
    except PlaylistError as e:
        assert msg in str(e)
broken = os.path.join(WEB, "broken.m3u")
open(broken, "wb").write(b"\x00\xff\x00garbage")
try:
    L.LocalProvider(st).load(L.new_source("file", broken))
    raise AssertionError("broken")
except PlaylistError as e:
    assert "двоичный" in str(e)
# сохранённые источники: проверка при загрузке настроек
st.data["m3u_sources"] = [src, {"id": "m3u-x", "kind": "url", "location": "file:///etc/passwd"}, {"bad": 1}, fsrc]
st.data["source"] = {"type": "m3u", "id": src["id"], "junk": 1}
st.save()
st = Settings(st.path)
assert [x["id"] for x in st["m3u_sources"]] == [src["id"], fsrc["id"]] and st["source"] == {"type": "m3u", "id": src["id"]}
st.data["source"] = {"type": "m3u", "id": "m3u-unknown"}
st.save()
assert Settings(st.path)["source"] == {}
print("local provider OK")

# ------------------------------------------------------------------ 4. окно выбора источника
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from bestiptv import theme as T
app.setStyle("Fusion")
T.apply_app_theme(app, "dark")
from bestiptv.sources import SourceDialog, UrlDialog
from bestiptv import app as A
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait_for(cond, t=15):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


st = Settings()
st.data.update(source={}, m3u_sources=[])
d = SourceDialog(st)
d.show()
pump(0.2)
assert [b.text() for b in d.rows] == ["Файл", "Прямая ссылка"]
assert not d.recent.isVisible()                                     # недавних ещё нет
# «Файл»
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (fpath, ""))
d.choose_file()
assert wait_for(lambda: d.result() == SourceDialog.Accepted)
assert isinstance(d.provider, L.LocalProvider) and st["source"] == {"type": "m3u", "id": fsrc["id"]}
assert st["m3u_sources"][0]["channels"] == 3 and st["m3u_sources"][0]["archive"] is True
# битый файл: ошибка в окне, без падения
d = SourceDialog(st)
d.show()
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (broken, ""))
d.choose_file()
assert wait_for(lambda: "двоичный" in d.status.text()) and d.result() != SourceDialog.Accepted
assert all(b.isEnabled() for b in d.rows)
# «Прямая ссылка»: 404 — понятная ошибка; затем рабочая ссылка + EPG
u = UrlDialog(d.url_loader, d)
u.url.setText("не ссылка")
u._load()
assert "http://" in u.status.text()
u.url.setText(f"{BASE}/missing.m3u")
u._load()
assert wait_for(lambda: "404" in u.status.text()) and u.load_btn.isEnabled()
u.url.setText(f"{BASE}/list.m3u")
u.epg.setText(f"{BASE}/epg.xml.gz")
u._load()
assert wait_for(lambda: u.result_src is not None)
d._done_m3u(*u.result_src)
assert st["source"]["id"] == src["id"] and st["m3u_sources"][0]["epg"] == f"{BASE}/epg.xml.gz"
assert [x["kind"] for x in st["m3u_sources"]] == ["url", "file"]
# недавние: два плейлиста; удаление из списка
d = SourceDialog(st)
d.show()
pump(0.1)
keys = [d.recent.item(i).data(Qt.UserRole) for i in range(d.recent.count())]
assert keys == [src["id"], fsrc["id"]] and d.recent.currentItem().data(Qt.UserRole) == src["id"]
d._forget(fsrc["id"])
assert [x["id"] for x in st["m3u_sources"]] == [src["id"]] and d.recent.count() == 1
st["m3u_sources"] = [src, fsrc]
print("source dialog OK")

# ------------------------------------------------------------------ 5. автовход
st["source"] = {"type": "m3u", "id": src["id"]}
prov = A.choose_provider(st)
assert isinstance(prov, L.LocalProvider) and prov.current_id == src["id"]
print("auto open OK")

# ------------------------------------------------------------------ 6. главное окно с плейлистом M3U
st["source"] = {"type": "m3u", "id": src["id"]}
st.data.update(open_startup=False, restore_group=True, last_group=None)
prov = A.choose_provider(st)
w = MainWindow(prov, st)
played = []
_play = w.player.play
w.player.play = lambda url: (played.append(url), _play(url))
w.resize(1440, 900)
w.show()
assert wait_for(lambda: len(w.channels) == 3)
pump(0.3)
assert w.playlist_box.count() == 2 and w.playlist_box.currentIndex() == 0          # оба сохранённых плейлиста
assert w.group_box.findText("Новости") >= 0 and w.group_box.findText("Кино") >= 0
assert "Плейлист:" in w.acc_label.text()
w.account_menu.rebuild()
rows = [r.text_label.text() for r in w.account_menu.rows]
from PySide6.QtWidgets import QLabel
labels = " ".join(x.text() for x in w.account_menu.findChildren(QLabel))
assert "Выйти из аккаунта" not in rows and "Сменить устройство…" not in rows and "Сменить источник…" in rows
assert "Плейлист M3U" in labels and "Прямая ссылка" in labels, labels
ch = next(c for c in w.channels if c.name == "Первый")
w.play_channel(ch)
assert played[-1] == ch.href
# программа из XMLTV (url-tvg / ссылка EPG)
assert wait_for(lambda: len(w._programs()) > 10, 20), w._programs()
progs = w._programs()
past = next(pp for pp in progs if pp.stop_ts < time.time() - 3600)
# архив по передаче из программы — ссылка catchup (shift)
w.play_channel(ch, archive_start=past.start_ts, program=past)
assert w.archive_mode and f"utc={past.start_ts}&lutc=" in played[-1], played[-1]
# перемотка назад из прямого эфира — архивная ссылка
w.play_channel(ch)
w.seek_to(time.time() - 600)
assert w.archive_mode and "utc=" in played[-1]
# глубже catchup-days (2 дня) — с самого раннего доступного места
w.play_channel(ch, archive_start=int(time.time()) - 5 * 86400)
start = int(played[-1].split("utc=")[1].split("&")[0])
assert abs(start - (time.time() - 2 * 86400)) < 120, start
# канал без архива — перемотка недоступна
no_arch = next(c for c in w.channels if c.name == "Второй")
w.play_channel(no_arch)
n = len(played)
w.seek_by(-30)
pump(0.6)
assert len(played) == n and not w.archive_mode
# flussonic
kino = next(c for c in w.channels if c.name == "Кино 1")
w.play_channel(kino, archive_start=int(time.time()) - 3600)
assert "/kino/index-" in played[-1] and played[-1].endswith(".m3u8")
# переключение на второй сохранённый плейлист (файл)
w.playlist_box.setCurrentIndex(1)
assert wait_for(lambda: st["source"].get("id") == fsrc["id"] and len(w.channels) == 3)
w.playlist_box.setCurrentIndex(0)
assert wait_for(lambda: st["source"].get("id") == src["id"])
# обновить плейлист (F5): по ссылке скачивается заново; плейлист на сервере изменился
open(os.path.join(WEB, "list.m3u"), "a", encoding="utf-8").write(f'#EXTINF:-1 group-title="Кино",Кино 2\n{BASE}/kino2/index.m3u8\n')
w.refresh_playlist()
assert wait_for(lambda: len(w.channels) == 4)
# битая ссылка у сохранённого источника: ошибка в окне + кнопка «Сменить источник»
st["m3u_sources"] = [dict(src, location=f"{BASE}/gone.m3u")] + st["m3u_sources"][1:]
os.remove(L.cache_dir() / f"{src['id']}.m3u")
w._set_provider(L.LocalProvider(st))
w.reload()
assert wait_for(lambda: "404" in w.left_status.text())
assert w.no_pl_box.isVisible() and w.channels == []
# смена источника: окно выбора → другой сохранённый плейлист (файл)
def _pick(self):
    self.provider = L.LocalProvider(st)
    self.provider.current_id = fsrc["id"]
    st["source"] = {"type": "m3u", "id": fsrc["id"]}
    return SourceDialog.Accepted
SourceDialog.exec = _pick
w.change_source()
assert wait_for(lambda: len(w.channels) == 3)
w.close()
pump(0.2)
print("M3U OK")
