"""Проверка обновлений программы: при запуске спрашивает последний релиз на GitHub
(github.com/shakhid/BestIPTV-player). Есть версия новее — уведомление «Обновить?»; по кнопке
установщик BestIPTV-Setup-<версия>.exe скачивается во временную папку и запускается, программа
закрывается (установщик обновит её и предложит открыть снова)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request

from PySide6.QtCore import QObject, Signal

from . import __version__

REPO = "shakhid/BestIPTV-player"
LATEST_API = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
USER_AGENT = f"BestIPTV/{__version__}"
ASSET_RE = re.compile(r"^BestIPTV-Setup-(\d+(?:\.\d+)*)\.exe$", re.I)


def vkey(v: str) -> tuple:
    """«v1.2.10» → (1, 2, 10) для сравнения версий."""
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:4])


def newer(remote: str, local: str = __version__) -> bool:
    return bool(vkey(remote)) and vkey(remote) > vkey(local)


def _get(url: str, timeout: float = 20, accept: str = "application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept})
    return urllib.request.urlopen(req, timeout=timeout)


def parse_release(data: dict) -> dict | None:
    """Ответ GitHub → {"version", "url", "size", "page"} или None (нет установщика / черновик)."""
    if not isinstance(data, dict) or data.get("draft") or data.get("prerelease"):
        return None
    version = str(data.get("tag_name") or "").lstrip("vV")
    for a in data.get("assets") or []:
        m = ASSET_RE.match(str(a.get("name") or ""))
        url = str(a.get("browser_download_url") or "")
        if m and url.startswith("https://github.com/"):
            return {"version": m.group(1) or version, "url": url, "size": int(a.get("size") or 0),
                    "page": str(data.get("html_url") or RELEASES_PAGE)}
    return None


def latest() -> dict | None:
    with _get(LATEST_API) as r:
        return parse_release(json.loads(r.read(2_000_000).decode("utf-8")))


class AppUpdater(QObject):
    available = Signal(dict)        # есть версия новее: {"version", "url", "size", "page"}
    progress = Signal(int)          # загрузка установщика, %
    downloaded = Signal(str)        # путь к скачанному установщику
    failed = Signal(str)            # причина (загрузка не удалась)

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.info: dict | None = None
        self.busy = False

    @staticmethod
    def supported() -> bool:
        return sys.platform.startswith("win")

    def check(self) -> None:
        """В фоне: спросить GitHub. Ошибки сети молча пропускаются (проверим при следующем запуске)."""
        if not self.supported() or not self.s["check_updates"]:
            return

        def work():
            try:
                info = latest()
            except Exception:
                return
            if info and newer(info["version"]) and info["version"] != self.s["update_skipped"]:
                self.info = info
                self.available.emit(info)
        threading.Thread(target=work, daemon=True, name="app-update-check").start()

    def skip(self) -> None:
        """«Позже»: про эту версию больше не спрашивать (следующая — спросим)."""
        if self.info:
            self.s["update_skipped"] = self.info["version"]
            self.s.save()

    def download(self) -> None:
        if self.busy or not self.info:
            return
        self.busy = True
        info = self.info

        def work():
            path = os.path.join(tempfile.gettempdir(), f"BestIPTV-Setup-{info['version']}.exe")
            part = path + ".part"
            try:
                with _get(info["url"], timeout=60, accept="application/octet-stream") as r, open(part, "wb") as f:
                    total = int(r.headers.get("Content-Length") or info["size"] or 0)
                    got, last = 0, -1
                    while True:
                        chunk = r.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        pct = int(got * 100 / total) if total else 0
                        if pct != last:
                            last = pct
                            self.progress.emit(pct)
                if total and got != total:
                    raise OSError("файл скачан не полностью")
                with open(part, "rb") as f:
                    if f.read(2) != b"MZ":
                        raise OSError("это не установщик Windows")
                os.replace(part, path)
            except Exception as e:
                try:
                    os.remove(part)
                except OSError:
                    pass
                self.busy = False
                self.failed.emit(str(e)[:200])
                return
            self.busy = False
            self.downloaded.emit(path)
        threading.Thread(target=work, daemon=True, name="app-update-download").start()

    @staticmethod
    def run_installer(path: str) -> bool:
        try:
            subprocess.Popen([path], close_fds=True)
            return True
        except OSError:
            return False
