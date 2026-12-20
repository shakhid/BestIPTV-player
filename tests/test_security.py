"""Тесты защитных мер: ссылки, настройки, родительский пароль, HTML."""
import json, os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bestiptv import models as A
from bestiptv.storage import Settings

# --- 1. ссылки из плейлиста -------------------------------------------------------
bad = ["file:///C:/Windows/win.ini", "smb://evil/share/a.ts", r"\\evil\share\a.ts", "--script=x.lua",
       "javascript:alert(1)", "http://a/b\r\nX: y", "ftp://a/b", "https://", "", "x" * 5000]
good = ["http://a.tv/live.m3u8?token=1", "https://a.tv/x.ts", "udp://@239.1.1.1:1234", "rtmp://a/b"]
assert not any(A.is_safe_url(u) for u in bad) and all(A.is_safe_url(u) for u in good)
from bestiptv.local import parse_bytes
pl = parse_bytes(b'#EXTM3U\n#EXTINF:-1 tvg-logo="file:///etc/passwd",x\nsmb://evil/a\n'
                 b'#EXTINF:-1 tvg-logo="rtmp://a/b",y\nhttp://a/b\n', "m3u-sec")
assert all(c.href != "smb://evil/a" for c in pl.channels)          # опасная ссылка не попадает в список
assert all(c.pict == "" for c in pl.channels)                      # иконки — только http(s)
print("url filter OK")

# --- 2. настройки: старые и мусорные значения отбрасываются ---------------------------
d = tempfile.mkdtemp(); p = __import__("pathlib").Path(d) / "settings.json"
p.write_text(json.dumps({"login": "u@x", "session": "OLD-TOKEN", "api_url": "http://evil",
                         "favorites": "notalist", "audio_volume": 999, "reminders": [1], "source": {"type": "x"}}), "utf-8")
s = Settings(p)
disk = json.loads(p.read_text("utf-8"))
assert "session" not in disk and "api_url" not in disk and "login" not in disk
assert "OLD-TOKEN" not in p.read_text("utf-8")
assert s["favorites"] == [] and s["audio_volume"] == 100 and "reminders" not in s.data and s["source"] == {}
if os.name == "posix":
    assert oct(os.stat(p).st_mode & 0o777) == "0o600"
print("storage OK")

# --- 3. родительский пароль: PBKDF2 + соль + блокировка + миграция ----------------
s.set_parental("1234")
h = s["parental_hash"]; assert h.startswith("pbkdf2_sha256$")
s.set_parental("1234"); assert s["parental_hash"] != h            # случайная соль
assert s.check_parental("1234")
for _ in range(3):
    assert not s.check_parental("0000")
assert s.parental_lock_left() > 0 and not s.check_parental("1234")  # даже верный — во время блокировки
s._locked_until = 0
assert s.check_parental("1234")
print("parental OK")

# --- 4. HTML из плейлиста и программы не интерпретируется ----------------------------------------
from PySide6.QtWidgets import QApplication
app = QApplication([])
from bestiptv.dialogs import esc, rich
evil = '<a href="http://phish">Нажмите</a><img src="file:///C:/x.png">'
assert "<a" not in esc(evil) and "&lt;a href=&quot;" in esc(evil)
assert rich(evil).startswith("<qt>") and "<img" not in rich(evil)
print("html escape OK")
print("SECURITY TESTS OK")
