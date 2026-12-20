"""Языки интерфейса: все строки переведены, плейсхолдеры совпадают, в окнах на каждом языке нет
русского текста (кроме данных с сервера). Запуск: python tests/test_i18n.py"""
import ast, glob, os, re, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from bestiptv import i18n
from bestiptv.translations import PLURALS, TABLE, _ROWS

CYR = re.compile("[А-Яа-яЁё]")
PH = re.compile(r"\{(\w*)\}")

# --- 1. все ключи tr("…") из кода есть в таблице, во всех языках, с теми же плейсхолдерами
keys = []
for path in glob.glob(os.path.join(ROOT, "bestiptv", "*.py")):
    if path.endswith(("translations.py", "cli.py")):
        continue
    for node in ast.walk(ast.parse(open(path, encoding="utf-8").read())):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr" and node.args \
                and isinstance(node.args[0], ast.Constant):
            keys.append((os.path.basename(path), node.args[0].value))
from bestiptv import density
keys += [("density.py", t) for _, t, _ in density.EPG_PRESETS]
missing = sorted({k for _, k in keys if k not in TABLE})
assert not missing, f"нет перевода: {missing}"
assert len(_ROWS) == len(TABLE), "дубликаты в таблице переводов"
for ru, tr_ in TABLE.items():
    assert set(tr_) == {"en", "fr", "de", "nl", "es", "uk"}, ru
    for lang, text in tr_.items():
        assert text.strip(), (ru, lang)
        assert lang == "uk" or not CYR.search(text), (ru, lang, text)
        assert sorted(PH.findall(text)) == sorted(PH.findall(ru)), (ru, lang, text)
unused = sorted(set(TABLE) - {k for _, k in keys})
print(f"keys: {len(set(k for _, k in keys))}, table: {len(TABLE)}, unused: {unused}")

# --- 2. tr/ntr/даты
i18n.set_language("ru")
assert i18n.ntr(1, "channel") == "1 канал" and i18n.ntr(3, "channel") == "3 канала" and i18n.ntr(11, "channel") == "11 каналов"
i18n.set_language("en")
assert i18n.ntr(1, "channel") == "1 channel" and i18n.ntr(3, "channel") == "3 channels"
assert i18n.tr("Каналы") == "Channels"
i18n.set_language("fr")
assert i18n.ntr(0, "channel") == "0 chaîne" and i18n.ntr(2, "channel") == "2 chaînes"
i18n.set_language("xx")
assert i18n.current() == "en"
for code in ("ru", "en", "fr", "de", "nl", "es", "uk"):
    assert set(PLURALS["channel"]) >= {code}
assert i18n.resolve("de") == "de" and i18n.resolve("system") in i18n.SUPPORTED

# --- 3. окна на каждом языке: никакого русского текста, кроме данных с сервера
import fake_source
# данные «с сервера» — латиницей, чтобы любой кириллический текст в окне был недопереводом
fake_source.PLAYLISTS[0]["name"] = "My IPTV"
fake_source.PLAYLISTS[1]["name"] = "Backup"
for g, t in zip(fake_source.GROUPS, ("News", "Kids", "Adult")):
    g["title"] = t
for c, n in zip(fake_source.CHANNELS[101], ("One", "News 24", "Cartoons", "Night")):
    c["name"] = n
_epg = fake_source.epg
fake_source.epg = lambda *a: [dict(p, title=f"Show {i}", desc="About") for i, p in enumerate(_epg(*a))]

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractButton, QApplication, QComboBox, QLabel, QLineEdit, QMenu,
                               QWidget)
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from fake_source import FakeSource
from bestiptv.dialogs import SettingsDialog
from bestiptv.mainwindow import MainWindow
from bestiptv.storage import Settings
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def texts(root: QWidget):
    out = []
    for w in [root] + root.findChildren(QWidget):
        out.append(w.toolTip())
        if isinstance(w, (QLabel, QAbstractButton)):
            out.append(w.text())
        if isinstance(w, QLineEdit):
            out.append(w.placeholderText())
        if isinstance(w, QComboBox):
            out += [w.itemText(i) for i in range(w.count())]
        if isinstance(w, QMenu):
            w.aboutToShow.emit()
        for a in w.actions():
            out += [a.text(), a.toolTip()]
            if a.menu():
                a.menu().aboutToShow.emit()
                out += [x.text() for x in a.menu().actions()]
    return [t for t in out if t]


api = FakeSource()
for code in ("en", "fr", "de", "nl", "es", "uk", "ru"):
    i18n.set_language(code)
    i18n.install_qt_translator(app)
    st = Settings()
    st.data.update(open_startup=False,
                   language=code)
    w = MainWindow(api, st)
    w.resize(1440, 900)
    w.show()
    end = time.time() + 10
    while time.time() < end and w.chan_list.count() < 3:
        pump(0.05)
    w.play_channel(w.visible_channels[0])
    pump(1.0)
    w._update_panel_actions()
    found = texts(w)
    d = SettingsDialog(st, w)
    found += texts(d)
    d.reject()
    bad = sorted({t for t in found if CYR.search(t)} - {"Русский", "Українська"})   # названия языков в списке языков
    if code == "ru":
        assert any("Настройки" in t for t in found)
    elif code == "uk":
        # украинский тоже кириллицей: недопереведённым считаем текст, совпадающий с русским ключом
        bad = sorted({t for t in found if t in TABLE and TABLE[t]["uk"] != t})
        assert not bad, (code, bad)
        assert any("Налаштування" in t for t in found) and "Настройки" not in found
    else:
        assert not bad, (code, bad)
        assert "Настройки" not in found
    print(code, "OK", len(found), "strings")
    w.close()
    pump(0.2)
print("I18N OK")
