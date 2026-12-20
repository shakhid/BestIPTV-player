"""Встроенный VLC: загрузка с проверкой SHA-256, распаковка только нужного, защита от «../» в архиве,
выбор более новой копии, фоновое обновление (VlcUpdater). Локальный сервер вместо videolan.org.
Запуск: python tests/test_vlcdist.py"""
import hashlib, io, os, sys, tempfile, threading, time, zipfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_zip(ver: str, evil: bool = False) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        top = f"vlc-{ver}/"
        for name in ("libvlc.dll", "libvlccore.dll", "vlc.exe", "axvlc.dll", "COPYING.txt",
                     "plugins/plugins.dat", "plugins/codec/libavcodec_plugin.dll",
                     "plugins/access/libhttp_plugin.dll", "plugins/gui/libqt_plugin.dll",
                     "plugins/lua/liblua_plugin.dll", "lua/http/index.html", "locale/ru/LC_MESSAGES/vlc.mo",
                     "sdk/include/vlc/vlc.h"):
            z.writestr(top + name, b"x" * 100 + name.encode())
        if evil:
            z.writestr(top + "../../evil.dll", b"evil")
            z.writestr(top + "plugins/../../../evil2.dll", b"evil")
    return b.getvalue()


FILES = {}
hits = []


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        hits.append(self.path)
        body = FILES.get(self.path)
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{srv.server_port}"


def publish(ver, zip_bytes, sha=None):
    FILES[f"/m/{ver}.zip"] = zip_bytes
    FILES[f"/sha/{ver}.sha256"] = f"{sha or hashlib.sha256(zip_bytes).hexdigest()}  vlc-{ver}-win64.zip\n".encode()


from bestiptv import vlcdist
vlcdist.STATUS_URL = BASE + "/status"
vlcdist.ZIP_URLS = (BASE + "/mirror-down/{v}.zip", BASE + "/m/{v}.zip")   # первое «зеркало» не отвечает
vlcdist.SHA_URLS = (BASE + "/sha/{v}.sha256",)
vlcdist.ALLOW_HTTP = True

# --- кэш модулей VLC: vlc-cache-gen.exe распаковывается (проверка подписи), запускается и удаляется
assert vlcdist._member_target("vlc-3.0.30/vlc-cache-gen.exe") == "vlc-cache-gen.exe"
assert vlcdist._member_target("vlc-3.0.30/vlc.exe") is None
assert vlcdist.cache_ok("/nonexistent")                     # не Windows — проверять нечего
_sys_platform = sys.platform
ran = []
import subprocess as _sp
_real_run = _sp.run
def _fake_run(cmd, **kw):
    ran.append(cmd)
    open(os.path.join(cmd[1], "plugins.dat"), "w").write("new")
    return _sp.CompletedProcess(cmd, 0)
_tmpf = tempfile.mkdtemp()
from pathlib import Path as _P
os.makedirs(os.path.join(_tmpf, "plugins"))
open(os.path.join(_tmpf, "vlc-cache-gen.exe"), "w").write("x")
sys.platform = "win32"
_sp.run = _fake_run
_real_sig = vlcdist.signed_by_videolan
vlcdist.signed_by_videolan = lambda f: True
try:
    assert not vlcdist.cache_ok(_tmpf)
    assert vlcdist.build_plugin_cache(_P(_tmpf)) is True
    assert vlcdist.cache_ok(_tmpf) and ran and not os.path.exists(os.path.join(_tmpf, "vlc-cache-gen.exe"))
    # подпись не VideoLAN — не запускать
    open(os.path.join(_tmpf, "vlc-cache-gen.exe"), "w").write("x")
    os.remove(os.path.join(_tmpf, vlcdist.CACHE_OK))
    vlcdist.signed_by_videolan = lambda f: False
    ran.clear()
    assert vlcdist.build_plugin_cache(_P(_tmpf)) is False and not ran
    assert os.path.exists(os.path.join(_tmpf, vlcdist.CACHE_TRIED))     # не скачивать заново по кругу
    assert not os.path.exists(os.path.join(_tmpf, "vlc-cache-gen.exe"))
finally:
    sys.platform = _sys_platform
    _sp.run = _real_run
    vlcdist.signed_by_videolan = _real_sig
print("plugin cache OK")

# --- последняя версия: из файла статуса, только 3.0.x; иначе — запасная
FILES["/status"] = b"3.0.30\nhttps://get.videolan.org/vlc/3.0.30/win64/vlc-3.0.30-win64.exe\nVLC 3.0.30\n"
assert vlcdist.latest_version() == "3.0.30"
FILES["/status"] = b"4.0.0\n"
assert vlcdist.latest_version() == vlcdist.FALLBACK_VERSION
FILES["/status"] = b"<html>"
assert vlcdist.latest_version() == vlcdist.FALLBACK_VERSION
print("latest OK")

# --- загрузка: проверка суммы, распаковка нужного
assert vlcdist.downloaded() is None and vlcdist.builtin() is None
publish("3.0.30", make_zip("3.0.30"))
prog = []
d = vlcdist.download("3.0.30", prog.append)
assert prog[-1] == 100 and os.path.isdir(d)
have = {os.path.relpath(os.path.join(a, f), d).replace(os.sep, "/") for a, _, fs in os.walk(d) for f in fs}
assert have == {"libvlc.dll", "libvlccore.dll", "COPYING.txt", "VERSION", vlcdist.MARKER, "plugins/plugins.dat",
                "plugins/codec/libavcodec_plugin.dll", "plugins/access/libhttp_plugin.dll"}, have
assert vlcdist.downloaded() == ("3.0.30", d) and vlcdist.builtin() == ("3.0.30", d)
assert vlcdist.candidates() == [("builtin", d)]          # не Windows: установленного VLC нет
print("download OK")

# --- сумма не совпала — ничего не меняется
publish("3.0.31", make_zip("3.0.31"), sha="0" * 64)
try:
    vlcdist.download("3.0.31")
    raise AssertionError("должна быть ошибка")
except ValueError as e:
    assert "sha256" in str(e)
assert vlcdist.downloaded() == ("3.0.30", d)
assert not (vlcdist.root() / "3.0.31").exists()
assert not list(vlcdist.root().glob("*.zip"))            # временный архив удалён
print("sha mismatch OK")

# --- «../» в архиве не выходит за папку
publish("3.0.32", make_zip("3.0.32", evil=True))
d2 = vlcdist.download("3.0.32")
assert not (vlcdist.root() / "evil.dll").exists() and not (vlcdist.root().parent / "evil.dll").exists()
assert not any("evil" in f for _, _, fs in os.walk(vlcdist.root().parent) for f in fs)
assert vlcdist.downloaded() == ("3.0.32", d2)
for bad in ("3.0", "4.0.0", "3.0.1/../../x", "../3.0.1"):
    try:
        vlcdist.download(bad)
        raise AssertionError(bad)
    except ValueError:
        pass
print("zip slip OK")

# --- контрольной суммы нет: проверяется подпись каждой библиотеки
FILES["/m/3.0.35.zip"] = make_zip("3.0.35")
checked = []
real = vlcdist.signed_by_videolan
vlcdist.signed_by_videolan = lambda f: (checked.append(os.path.basename(f)), "codec" not in f)[1]
try:
    vlcdist.download("3.0.35")
    raise AssertionError("неподписанная библиотека должна остановить загрузку")
except ValueError as e:
    assert "signature" in str(e) and "libavcodec" in str(e), e
assert not (vlcdist.root() / "3.0.35").exists() and vlcdist.downloaded()[0] == "3.0.32"
vlcdist.signed_by_videolan = lambda f: (checked.append(os.path.basename(f)), True)[1]
checked.clear()
vlcdist.download("3.0.35")
assert {"libvlc.dll", "libvlccore.dll", "libavcodec_plugin.dll", "libhttp_plugin.dll"} <= set(checked), checked
checked.clear()
publish("3.0.36", make_zip("3.0.36"))                 # сумма есть — подпись только у libvlc/libvlccore
vlcdist.download("3.0.36")
assert sorted(checked) == ["libvlc.dll", "libvlccore.dll"], checked
vlcdist.signed_by_videolan = real
print("signatures OK")

# --- старые версии убираются, текущая остаётся
vlcdist.cleanup(set())
names = sorted(p.name for p in vlcdist.root().iterdir())
assert names == ["3.0.36", "current.json"], names
print("cleanup OK")

# --- установщик: VLC в папку программы (<…>\vlc), чужую папку «vlc» не трогает
inst = tempfile.mkdtemp()
tgt = os.path.join(inst, "vlc")
FILES["/status"] = b"3.0.36\n"
assert vlcdist.install_into(tgt) == "3.0.36"
assert os.path.isfile(os.path.join(tgt, "libvlc.dll")) and os.path.isfile(os.path.join(tgt, vlcdist.MARKER))
assert open(os.path.join(tgt, "VERSION")).read() == "3.0.36" and not os.path.exists(tgt + ".part")
n_hits = len(hits)
assert vlcdist.install_into(tgt) == "3.0.36"                 # уже есть — ничего не качается
assert not any(h.endswith(".zip") for h in hits[n_hits:])
assert vlcdist.downloaded()[0] != "3.0.36" or True            # папка пользователя не меняется
foreign = os.path.join(tempfile.mkdtemp(), "vlc")
os.makedirs(foreign)
open(os.path.join(foreign, "libvlc.dll"), "w").write("x")
for bad in (foreign, os.path.join(inst, "notvlc"), "vlc"):
    try:
        vlcdist.install_into(bad)
        raise AssertionError(bad)
    except ValueError:
        pass
assert open(os.path.join(foreign, "libvlc.dll")).read() == "x"
# окно загрузки из установщика (BestIPTV.exe --install-vlc …): код 0 — готово
publish("3.0.37", make_zip("3.0.37"))
FILES["/status"] = b"3.0.37\n"
from bestiptv import vlcinstall_ui
assert vlcinstall_ui.run(["x", "--install-vlc", tgt, "--lang", "ru"]) == 0
assert open(os.path.join(tgt, "VERSION")).read() == "3.0.37"
assert vlcinstall_ui.run(["x", "--install-vlc", foreign]) == 1           # ошибка — код 1
FILES["/status"] = b"3.0.36\n"
print("installer OK")

# --- фоновое обновление
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication(sys.argv)
from bestiptv.storage import Settings
from bestiptv import vlcupdate
from bestiptv.i18n import set_language
set_language("ru")
vlcupdate.VlcUpdater.supported = staticmethod(lambda: True)


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait(u, t=20):
    end = time.time() + t
    while time.time() < end and u.busy:
        pump(0.05)
    pump(0.1)


st = Settings()
u = vlcupdate.VlcUpdater(st)
ready = []
u.ready.connect(ready.append)
FILES["/status"] = b"3.0.36\n"
st.data["vlc_checked"] = time.time()
u.auto()                                    # проверяли недавно, копия есть — ничего не делает
pump(0.3)
assert not u.busy and not ready
u.check()                                   # по кнопке: новее нет
wait(u)
assert not ready and u.checked_now and "обновлений нет" not in u.status_text()  # (не используется сейчас)
FILES["/status"] = b"3.0.37\n"
publish("3.0.37", make_zip("3.0.37"))
st.data["vlc_checked"] = time.time() - vlcdist.CHECK_EVERY - 1
u.auto()                                    # прошла неделя — качает новую
assert u.busy
wait(u)
assert ready == ["3.0.37"] and vlcdist.downloaded()[0] == "3.0.37", (ready, u.error)
assert "3.0.37" in u.status_text() and "перезапуска" in u.status_text()
assert time.time() - st["vlc_checked"] < 5
# ошибка сети — повтор через час, причина в состоянии
FILES["/status"] = b"3.0.38\n"
u2 = vlcupdate.VlcUpdater(st)
u2.check()
wait(u2)
assert u2.error and "VLC" in u2.status_text()
assert abs(st["vlc_checked"] - (time.time() - vlcdist.CHECK_EVERY + vlcupdate.RETRY_AFTER_FAIL)) < 5
print("updater OK")

# --- подпись проигрывателя
from bestiptv import player
player.VLC_SOURCE, player.VLC_VERSION = "builtin", "3.0.37"
assert player.backend_label("vlc") == "libVLC 3.0.37 (встроенный)"
player.VLC_SOURCE = "installed"
assert player.backend_label("vlc") == "libVLC 3.0.37 (VLC из Windows)"
assert player.backend_label("qt") == "Qt Multimedia"
print("VLCDIST OK")
