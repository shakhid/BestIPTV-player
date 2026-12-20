"""Где взять libVLC и встроенный VLC.

Порядок: 1) VLC, установленный в Windows (путь только из HKLM — туда пишет установщик VLC с правами
администратора); 2) встроенный VLC — копия в установке программы (папка «vlc» рядом с BestIPTV.exe)
или скачанная программой с официального сайта videolan.org в %LOCALAPPDATA%\\BestIPTV\\vlc (берётся
более новая из двух); 3) нет VLC — Qt Multimedia.

Встроенный VLC скачивается и обновляется сам: раз в неделю программа смотрит последнюю версию VLC 3
(тот же адрес, по которому проверяет обновления сам VLC) и скачивает архив vlc-<версия>-win64.zip.
Проверка: SHA-256 с официального сервера (только по HTTPS) и подпись VideoLAN у libvlc.dll и
libvlccore.dll; если контрольную сумму получить не удалось — подпись VideoLAN у каждой библиотеки.
Распаковывается только нужное для воспроизведения. Новая версия включается при следующем запуске
программы; старая папка удаляется."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

FALLBACK_VERSION = "3.0.23"
STATUS_URL = "https://update.videolan.org/vlc/status-win-x64"
ZIP_URLS = ("https://get.videolan.org/vlc/{v}/win64/vlc-{v}-win64.zip",          # ближайшее зеркало
            "https://download.videolan.org/pub/videolan/vlc/{v}/win64/vlc-{v}-win64.zip")
SHA_URLS = ("https://download.videolan.org/pub/videolan/vlc/{v}/win64/vlc-{v}-win64.zip.sha256",
            "https://get.videolan.org/vlc/{v}/win64/vlc-{v}-win64.zip.sha256")
ALLOW_HTTP = False                  # для проверок с локальным сервером
CHECK_EVERY = 7 * 86400
MAX_ZIP = 200 * 1024 * 1024
VERSION_RE = re.compile(r"^3\.0\.\d{1,3}$")          # только libVLC 3 — с ним работает python-vlc

# что из архива не нужно для воспроизведения
SKIP_DIRS = ("sdk/", "skins/", "lua/", "locale/", "hrtfs/", "msi/",
             "plugins/gui/", "plugins/visualization/", "plugins/video_splitter/", "plugins/control/",
             "plugins/services_discovery/", "plugins/lua/", "plugins/stream_out/", "plugins/keystore/")
SKIP_FILES = ("axvlc.dll", "npvlc.dll")


def vkey(v: str) -> tuple:
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return (0,)


def root() -> Path:
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or Path.home())
        return base / "BestIPTV" / "vlc"
    from .storage import config_dir
    return config_dir() / "vlc"


def _has_dll(folder: Path | str) -> bool:
    return os.path.isabs(str(folder)) and os.path.isfile(os.path.join(folder, "libvlc.dll")) \
        and os.path.isdir(os.path.join(folder, "plugins"))


def installed_dir() -> str | None:
    """Папка установленного VLC (только HKLM)."""
    if not sys.platform.startswith("win"):
        return None
    import winreg
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\VideoLAN\VLC", 0,
                                winreg.KEY_READ | view) as k:
                folder, _ = winreg.QueryValueEx(k, "InstallDir")
        except OSError:
            continue
        if isinstance(folder, str) and _has_dll(folder):
            return folder
    return None


def bundled() -> tuple[str, str] | None:
    """(версия, папка) VLC из установки программы: <папка программы>\\vlc."""
    if not getattr(sys, "frozen", False):
        return None
    exe = Path(sys.executable).resolve().parent
    d = next((x for x in (exe / "vlc", Path(getattr(sys, "_MEIPASS", exe)) / "vlc") if _has_dll(x)), None)
    if d is None:
        return None
    try:
        v = (d / "VERSION").read_text("ascii").strip()
    except OSError:
        v = ""
    return (v if VERSION_RE.match(v) else "3.0"), str(d)


def downloaded() -> tuple[str, str] | None:
    """(версия, папка) скачанного встроенного VLC — только проверенная и распакованная до конца."""
    r = root()
    try:
        info = json.loads((r / "current.json").read_text("utf-8"))
        v = str(info.get("version", ""))
    except (OSError, ValueError, AttributeError):
        return None
    d = r / v
    if not VERSION_RE.match(v) or not _has_dll(d):
        return None
    return v, str(d)


def builtin() -> tuple[str, str] | None:
    """Встроенный VLC: более новый из «в установке» и «скачанный»."""
    have = [x for x in (bundled(), downloaded()) if x]
    # более новая; при равной версии — та, где собран кэш модулей (быстрее запускается)
    return max(have, key=lambda x: (vkey(x[0]), cache_ok(x[1]))) if have else None


def candidates() -> list[tuple[str, str]]:
    """[(источник, папка)] по порядку: installed, builtin."""
    out = []
    d = installed_dir()
    if d:
        out.append(("installed", d))
    b = builtin()
    if b:
        out.append(("builtin", b[1]))
    return out


# ----------------------------------------------------------------------------- загрузка

def _get(url: str, timeout: float = 20):
    from . import __version__
    req = urllib.request.Request(url, headers={"User-Agent": f"BestIPTV/{__version__}"})
    return urllib.request.urlopen(req, timeout=timeout)


def latest_version() -> str:
    """Последняя версия VLC 3 для Windows x64 (по файлу, которым обновляется сам VLC)."""
    try:
        with _get(STATUS_URL, 10) as r:
            first = r.read(4096).decode("ascii", "replace").splitlines()[0].strip()
        if VERSION_RE.match(first):
            return first
    except Exception:
        pass
    return FALLBACK_VERSION


def _expected_sha(version: str) -> str | None:
    """SHA-256 архива с официального сервера — только по HTTPS (без перехода на http). Нет — None."""
    for url in SHA_URLS:
        try:
            with _get(url.format(v=version), 20) as r:
                if not r.geturl().startswith("https://") and not ALLOW_HTTP:
                    continue
                text = r.read(4096).decode("ascii", "replace")
        except Exception:
            continue
        m = re.search(r"\b([0-9a-fA-F]{64})\b", text)
        if m:
            return m.group(1).lower()
    return None


def signer(path: str) -> str | None:
    """Кем подписан файл (Authenticode, WinVerifyTrust): имя издателя или None — подписи нет или
    она недействительна. Не Windows — «-» (проверять нечем)."""
    if not sys.platform.startswith("win"):
        return "-"
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD), ("Data3", wintypes.WORD),
                    ("Data4", ctypes.c_ubyte * 8)]

    class FILE_INFO(ctypes.Structure):
        _fields_ = [("cbStruct", wintypes.DWORD), ("pcwszFilePath", wintypes.LPCWSTR),
                    ("hFile", wintypes.HANDLE), ("pgKnownSubject", ctypes.POINTER(GUID))]

    class TRUST_DATA(ctypes.Structure):
        _fields_ = [("cbStruct", wintypes.DWORD), ("pPolicyCallbackData", ctypes.c_void_p),
                    ("pSIPClientData", ctypes.c_void_p), ("dwUIChoice", wintypes.DWORD),
                    ("fdwRevocationChecks", wintypes.DWORD), ("dwUnionChoice", wintypes.DWORD),
                    ("pFile", ctypes.POINTER(FILE_INFO)), ("dwStateAction", wintypes.DWORD),
                    ("hWVTStateData", wintypes.HANDLE), ("pwszURLReference", wintypes.LPCWSTR),
                    ("dwProvFlags", wintypes.DWORD), ("dwUIContext", wintypes.DWORD),
                    ("pSignatureSettings", ctypes.c_void_p)]

    class FILETIME(ctypes.Structure):
        _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]

    class PROV_CERT(ctypes.Structure):
        _fields_ = [("cbStruct", wintypes.DWORD), ("pCert", ctypes.c_void_p)]

    class PROV_SGNR(ctypes.Structure):
        _fields_ = [("cbStruct", wintypes.DWORD), ("sftVerifyAsOf", FILETIME),
                    ("csCertChain", wintypes.DWORD), ("pasCertChain", ctypes.POINTER(PROV_CERT))]

    action = GUID(0x00AAC56B, 0xCD44, 0x11D0, (ctypes.c_ubyte * 8)(0x8C, 0xC2, 0x00, 0xC0, 0x4F, 0xC2, 0x95, 0xEE))
    fi = FILE_INFO(ctypes.sizeof(FILE_INFO), path, None, None)
    td = TRUST_DATA()
    td.cbStruct = ctypes.sizeof(TRUST_DATA)
    td.dwUIChoice = 2                 # WTD_UI_NONE
    td.dwUnionChoice = 1              # WTD_CHOICE_FILE
    td.pFile = ctypes.pointer(fi)
    td.dwStateAction = 1              # WTD_STATEACTION_VERIFY (состояние — чтобы прочитать издателя)
    td.dwProvFlags = 0x1000           # WTD_CACHE_ONLY_URL_RETRIEVAL
    try:
        wt = ctypes.windll.wintrust
        wt.WinVerifyTrust.argtypes = [wintypes.HANDLE, ctypes.POINTER(GUID), ctypes.c_void_p]
        wt.WinVerifyTrust.restype = ctypes.c_long
        wt.WTHelperProvDataFromStateData.argtypes = [wintypes.HANDLE]
        wt.WTHelperProvDataFromStateData.restype = ctypes.c_void_p
        wt.WTHelperGetProvSignerFromChain.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.BOOL,
                                                      wintypes.DWORD]
        wt.WTHelperGetProvSignerFromChain.restype = ctypes.POINTER(PROV_SGNR)
        cr = ctypes.windll.crypt32
        cr.CertGetNameStringW.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                                          wintypes.LPWSTR, wintypes.DWORD]
        cr.CertGetNameStringW.restype = wintypes.DWORD
    except Exception:
        return None
    name = None
    try:
        if wt.WinVerifyTrust(None, ctypes.byref(action), ctypes.byref(td)) == 0:
            prov = wt.WTHelperProvDataFromStateData(td.hWVTStateData)
            sg = wt.WTHelperGetProvSignerFromChain(prov, 0, False, 0) if prov else None
            if sg and sg.contents.csCertChain and sg.contents.pasCertChain:
                cert = sg.contents.pasCertChain[0].pCert
                buf = ctypes.create_unicode_buffer(256)
                if cert and cr.CertGetNameStringW(cert, 4, 0, None, buf, 256) > 1:  # SIMPLE_DISPLAY
                    name = buf.value
    except Exception:
        name = None
    finally:
        td.dwStateAction = 2          # WTD_STATEACTION_CLOSE
        try:
            wt.WinVerifyTrust(None, ctypes.byref(action), ctypes.byref(td))
        except Exception:
            pass
    return name


def signed_by_videolan(path: str) -> bool:
    who = signer(path)
    return who == "-" or (who is not None and "videolan" in who.lower())


def _member_target(name: str) -> str | None:
    """Путь внутри архива «vlc-3.0.x/…» → относительный путь для распаковки или None (не нужен)."""
    parts = name.replace("\\", "/").split("/", 1)
    if len(parts) < 2 or not parts[1] or parts[1].endswith("/"):
        return None
    rel = parts[1]
    if rel.startswith("/") or ".." in rel.split("/") or ":" in rel:
        return None
    low = rel.lower()
    if low == CACHE_GEN:
        return rel                                  # нужен один раз — собрать кэш модулей, потом удаляется
    if low.startswith(SKIP_DIRS) or low.endswith(".exe") or low in SKIP_FILES:
        return None
    return rel


MARKER = "bestiptv-vlc.txt"          # «эту папку создала Best IPTV» — только такую можно заменить/удалить
CACHE_GEN = "vlc-cache-gen.exe"
CACHE_OK = "plugins-cache.ok"        # кэш модулей VLC собран для этой папки
CACHE_TRIED = "plugins-cache.tried"  # собрать не удалось (нет vlc-cache-gen и т. п.) — не скачивать заново


def cache_ok(folder: str | Path) -> bool:
    """Кэш модулей (plugins.dat) собран после распаковки. Без него libVLC при каждом запуске
    открывает все ~250 модулей (каждый ещё проверяет антивирус) — запуск программы на секунды дольше."""
    f = Path(folder)
    return not sys.platform.startswith("win") or (f / CACHE_OK).is_file() or (f / CACHE_TRIED).is_file()


def build_plugin_cache(folder: Path) -> bool:
    """plugins.dat из архива не подходит: при распаковке у файлов другое время изменения, а VLC
    сверяет его — и кэш не используется. Собрать заново официальной vlc-cache-gen.exe (подпись
    VideoLAN проверяется), затем её удалить."""
    exe = folder / CACHE_GEN
    ok = False
    try:
        if sys.platform.startswith("win") and exe.is_file() and signed_by_videolan(str(exe)):
            import subprocess
            r = subprocess.run([str(exe), str(folder / "plugins")], cwd=str(folder), timeout=180,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=0x08000000)              # CREATE_NO_WINDOW
            ok = r.returncode == 0 and (folder / "plugins" / "plugins.dat").is_file()
    except Exception:
        ok = False
    try:
        exe.unlink()
    except OSError:
        pass
    if sys.platform.startswith("win"):
        (folder / (CACHE_OK if ok else CACHE_TRIED)).write_text("ok\n" if ok else "failed\n", "ascii")
    return ok


def download(version: str, progress=None, cancelled=lambda: False, sizes=None, target: str | None = None) -> str:
    """Скачать, проверить и распаковать VLC <version>; вернуть папку. Бросает исключение при ошибке.
    target — своя папка (установщик: <папка программы>\vlc); иначе — папка пользователя (root())."""
    if not VERSION_RE.match(version):
        raise ValueError("bad version")
    if target is None:
        r = root()
        r.mkdir(parents=True, exist_ok=True)
        dest, work, tmp_dir = r / version, r / (version + ".part"), r
    else:
        dest = Path(target)
        work = dest.with_name(dest.name + ".part")
        tmp_dir = Path(tempfile.gettempdir())
    want = _expected_sha(version)
    tmp = Path(tempfile.mkstemp(prefix="vlc-", suffix=".zip", dir=tmp_dir)[1])
    try:
        last_err: Exception | None = None
        for tpl in ZIP_URLS:
            try:
                h = hashlib.sha256()
                got = 0
                with _get(tpl.format(v=version), 30) as resp, open(tmp, "wb") as f:
                    total = int(resp.headers.get("Content-Length") or 0)
                    if total > MAX_ZIP:
                        raise ValueError("too big")
                    while True:
                        if cancelled():
                            raise InterruptedError("cancelled")
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        got += len(chunk)
                        if got > MAX_ZIP:
                            raise ValueError("too big")
                        h.update(chunk)
                        f.write(chunk)
                        if progress and total:
                            progress(min(99, got * 100 // total))
                        if sizes:
                            sizes(got, total)
                if want is not None and h.hexdigest() != want:
                    raise ValueError("sha256 mismatch")
                last_err = None
                break
            except InterruptedError:
                raise
            except Exception as e:
                last_err = e
        if last_err is not None:
            raise last_err
        shutil.rmtree(work, ignore_errors=True)
        with zipfile.ZipFile(tmp) as z:
            for info in z.infolist():
                if cancelled():
                    raise InterruptedError("cancelled")
                rel = _member_target(info.filename)
                if rel is None:
                    continue
                out = work / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as src, open(out, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
        # подпись VideoLAN: у libvlc/libvlccore — всегда; если контрольной суммы получить не удалось —
        # у каждой библиотеки (подмена любого файла по дороге не пройдёт)
        if want is None:
            check = sorted(str(p.relative_to(work)) for p in work.rglob("*.dll"))
        else:
            check = ["libvlc.dll", "libvlccore.dll"]
        for rel in check:
            f = work / rel
            if cancelled():
                shutil.rmtree(work, ignore_errors=True)
                raise InterruptedError("cancelled")
            if not f.is_file() or not signed_by_videolan(str(f)):
                shutil.rmtree(work, ignore_errors=True)
                raise ValueError("signature check failed: " + rel)
        build_plugin_cache(work)                     # быстрый запуск libVLC (см. cache_ok)
        (work / "VERSION").write_text(version, "ascii")
        (work / MARKER).write_text("VLC for Best IPTV (downloaded from videolan.org)\n", "ascii")
        shutil.rmtree(dest, ignore_errors=True)
        os.replace(work, dest)
        if target is None:
            (r / "current.json").write_text(json.dumps({"version": version, "time": int(time.time())}), "utf-8")
        if progress:
            progress(100)
        return str(dest)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass


def install_into(target: str, progress=None, cancelled=lambda: False, sizes=None) -> str:
    """Установщик: VLC в <папку программы>\vlc. Возвращает версию («уже есть» — без загрузки).
    Папка — только «vlc» рядом с BestIPTV.exe; чужую папку с таким именем не трогает."""
    t = Path(target)
    if not t.is_absolute() or t.name.lower() != "vlc":
        raise ValueError("bad target")
    if getattr(sys, "frozen", False) and t.parent.resolve() != Path(sys.executable).resolve().parent:
        raise ValueError("bad target")
    if t.exists() and not (t / MARKER).is_file():
        raise ValueError("foreign folder: " + str(t))
    latest = latest_version()
    try:
        have = (t / "VERSION").read_text("ascii").strip()
    except OSError:
        have = ""
    if VERSION_RE.match(have) and _has_dll(t) and vkey(have) >= vkey(latest) and cache_ok(t):
        if progress:
            progress(100)
        return have
    download(latest, progress, cancelled, sizes, target=str(t))
    return latest


def cleanup(keep: set[str]) -> None:
    """Удалить старые версии и недокачанное (кроме папок из keep — например, загруженной сейчас)."""
    r = root()
    try:
        items = list(r.iterdir())
    except OSError:
        return
    cur = downloaded()
    keep = set(keep) | ({cur[0]} if cur else set())
    for p in items:
        if p.name in keep or p.name == "current.json":
            continue
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.suffix == ".zip":
            try:
                p.unlink()
            except OSError:
                pass
