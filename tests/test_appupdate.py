"""Проверка обновлений (appupdate): разбор ответа GitHub, сравнение версий, уведомление «Обновить?»."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from bestiptv import appupdate as U  # noqa: E402

assert U.newer("1.2.1", "1.2.0") and U.newer("v1.10.0", "1.9.9") and not U.newer("1.2.0", "1.2.0")
assert not U.newer("", "1.2.0") and not U.newer("1.1.9", "1.2.0")
rel = {"tag_name": "v1.3.0", "html_url": "https://github.com/shakhid/BestIPTV-player/releases/tag/v1.3.0",
       "assets": [{"name": "BestIPTV-webOS-1.6.0.ipk", "browser_download_url": "https://github.com/x/y.ipk"},
                  {"name": "BestIPTV-Setup-1.3.0.exe", "size": 52428800,
                   "browser_download_url": "https://github.com/shakhid/BestIPTV-player/releases/download/v1.3.0/BestIPTV-Setup-1.3.0.exe"}]}
info = U.parse_release(rel)
assert info and info["version"] == "1.3.0" and info["url"].endswith("Setup-1.3.0.exe") and info["size"] == 52428800, info
assert U.parse_release({**rel, "draft": True}) is None
assert U.parse_release({"tag_name": "v2", "assets": [{"name": "BestIPTV-Setup-2.exe",
                                                       "browser_download_url": "https://evil.example/x.exe"}]}) is None
assert U.LATEST_API == "https://api.github.com/repos/shakhid/BestIPTV-player/releases/latest"
print("parse OK")

import tempfile  # noqa: E402
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(__file__))
from PySide6.QtWidgets import QApplication, QPushButton  # noqa: E402
app = QApplication.instance() or QApplication(sys.argv)
from fake_source import FakeSource  # noqa: E402
from bestiptv.storage import Settings  # noqa: E402
from bestiptv.modern import ModernWindow  # noqa: E402
st = Settings()
w = ModernWindow(FakeSource(), st)
w.resize(1100, 700); w.show(); app.processEvents()
w.app_updater.info = info
w._update_offer(info)
app.processEvents()
assert "1.3.0" in w.toast.title.text(), w.toast.title.text()
texts = [b.text() for b in w.toast.findChildren(QPushButton)]
assert any(t in ("Обновить", "Update") for t in texts), texts
w._update_progress(40)
w._update_failed("нет сети")
assert w.toast.kind == "error"
w.app_updater.skip()
assert st["update_skipped"] == "1.3.0"
print("APPUPDATE OK")
