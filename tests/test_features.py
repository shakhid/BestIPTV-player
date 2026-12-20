"""Аудиодорожки, возврат к последней категории, автообновление плейлиста, тема.
Запуск: python tests/test_features.py"""
import functools, os, shutil, subprocess, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http.server import HTTPServer, SimpleHTTPRequestHandler, ThreadingHTTPServer
import fake_source

# поток с двумя аудиодорожками (rus, eng) — если есть ffmpeg
MEDIA = tempfile.mkdtemp()
HAVE_MEDIA = bool(shutil.which("ffmpeg")) and subprocess.run(
    ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=160x90:rate=25",
     "-f", "lavfi", "-i", "sine=frequency=440", "-f", "lavfi", "-i", "sine=frequency=880", "-t", "40",
     "-map", "0:v", "-map", "1:a", "-map", "2:a", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-metadata:s:a:0", "language=rus", "-metadata:s:a:1", "language=eng",
     "-f", "mpegts", os.path.join(MEDIA, "two.ts")]).returncode == 0
media_srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(SimpleHTTPRequestHandler, directory=MEDIA))
SimpleHTTPRequestHandler.log_message = lambda *a: None
threading.Thread(target=media_srv.serve_forever, daemon=True).start()
if HAVE_MEDIA:
    fake_source.CHANNELS[101][2]["href"] = f"http://127.0.0.1:{media_srv.server_port}/two.ts"   # «Карусель»

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QWidget
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
from bestiptv import theme as T
from fake_source import FakeSource
from bestiptv.dialogs import SettingsDialog
from bestiptv.mainwindow import ALL_GROUP, MainWindow
from bestiptv.storage import Settings
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811
app.setStyle("Fusion")
T.apply_app_theme(app, "dark")

api = FakeSource()
calls = {"get_playlists": 0}
_gp = api.get_playlists
api.get_playlists = lambda: (calls.__setitem__("get_playlists", calls["get_playlists"] + 1), _gp())[1]


def pump(t=0.3):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


def wait_for(cond, t=10):
    end = time.time() + t
    while time.time() < end and not cond():
        pump(0.05)
    return cond()


def make(**kw):
    st = Settings()
    kw.setdefault("mica", False)                    # фон темы (а не размытые обои) — его и проверяем
    st.data.update(open_startup=False,
                   **kw)
    w = MainWindow(api, st)
    w.resize(1440, 900)
    w.show()
    assert wait_for(lambda: w.chan_list.count() >= 1)
    pump(0.3)
    return w, st


# --- 1. возврат к последней категории
st0 = Settings()
assert st0["restore_group"] is True and st0["playlist_refresh"] == "1d" and st0["theme"] == "system" \
    and st0["language"] == "system"
w, st = make(last_group="2", restore_group=True)
assert w.group_box.currentData() == "2", w.group_box.currentData()
w.close(); pump(0.2)
w, st = make(last_group="2", restore_group=False)
assert w.group_box.currentData() == ALL_GROUP, w.group_box.currentData()
print("restore group OK")

# --- 2. автообновление плейлиста: по интервалу, без остановки канала, категория сохраняется
w.group_box.setCurrentIndex(w.group_box.findData("1"))
w.play_channel(w.visible_channels[0])
playing_uid = w.current.uid
n0 = calls["get_playlists"]
st.data["last_refresh"] = int(time.time()) - 3600           # час назад, интервал — день
w._auto_refresh(); pump(0.5)
assert calls["get_playlists"] == n0, "рано обновлять"
for key, age in (("12h", 13 * 3600), ("1d", 25 * 3600), ("3d", 73 * 3600), ("7d", 8 * 86400)):
    st.data.update(playlist_refresh=key, last_refresh=int(time.time()) - age)
    n = calls["get_playlists"]
    w._auto_refresh()
    assert wait_for(lambda: calls["get_playlists"] == n + 1), key
    assert wait_for(lambda: int(time.time()) - st["last_refresh"] < 5), key
    pump(0.5)
    assert w.current is not None and w.current.uid == playing_uid
    assert w.group_box.currentData() == "1"
    st.data["last_refresh"] = int(time.time()) - st.refresh_interval() + 3600   # ещё не время
    n = calls["get_playlists"]
    w._auto_refresh(); pump(0.3)
    assert calls["get_playlists"] == n, key
assert Settings(st.path)["playlist_refresh"] == "7d"
print("auto refresh OK")

# --- 3. тема: предпросмотр в настройках, «Отмена» возвращает, «ОК» сохраняет
assert T.IS_DARK
st.data["theme"] = "dark"
d = SettingsDialog(st, w)
assert d.theme.findData("system") == 0 and d.refresh.count() == 8 and d.language.count() == 8
d.theme.setCurrentIndex(d.theme.findData("light"))
assert not T.IS_DARK
assert T.BG == T.LIGHT["BG"] and T.LIGHT["BG"] in w.styleSheet()
d.reject()
assert T.IS_DARK and st["theme"] == "dark"
assert T.DARK["BG"] in w.styleSheet()
d = SettingsDialog(st, w)
d.theme.setCurrentIndex(d.theme.findData("light"))
d.restore_group.setChecked(True)
d.refresh.setCurrentIndex(d.refresh.findData("12h"))
d.language.setCurrentIndex(d.language.findData("nl"))
d._save()
disk = Settings(st.path)
assert disk["theme"] == "light" and disk["restore_group"] is True and disk["playlist_refresh"] == "12h" \
    and disk["language"] == "nl" and d.language_changed and not T.IS_DARK
T.apply_app_theme(app, "dark")
w.apply_theme()
print("theme OK")

# --- 4. аудиодорожки
assert not w.audio_btn.isEnabled()                          # у потока без дорожек — недоступно
if HAVE_MEDIA:
    ch = next(c for c in w.channels if c.href.endswith("/two.ts"))
    w.play_channel(ch)
    assert wait_for(lambda: len(w.player.audio_tracks()) == 2, 15), w.player.audio_tracks()
    pump(0.5)
    tracks = w.player.audio_tracks()
    print("tracks:", tracks)
    assert w.audio_btn.isEnabled() and w.audio_btn.text().endswith("1/2"), w.audio_btn.text()
    # меню
    m = w.audio_btn.menu()
    m.aboutToShow.emit()
    acts = [a for a in m.actions() if a.isCheckable()]
    assert len(acts) == 2 and acts[0].isChecked() and not acts[1].isChecked()
    acts[1].trigger()
    assert wait_for(lambda: w.player.current_audio_track() == tracks[1][0])
    assert wait_for(lambda: w.audio_btn.text().endswith("2/2"))
    saved = Settings(st.path)["audio_tracks"][ch.uid]
    assert saved["id"] == tracks[1][0] and saved["name"] == tracks[1][1]
    # A — следующая дорожка по кругу
    w.cycle_audio_track()
    assert wait_for(lambda: w.player.current_audio_track() == tracks[0][0])
    w.choose_audio_track(tracks[1][0])
    # переключились на другой канал и вернулись — запомненная дорожка ставится сама
    w.play_channel(w.channels[0])
    pump(1.0)
    w.play_channel(ch)
    assert wait_for(lambda: w.player.current_audio_track() == tracks[1][0], 15)
    print("audio tracks OK")
else:
    print("audio tracks SKIPPED (нет ffmpeg)")

# --- меню аккаунта (современное оформление): шапка, значки, клавиши, клавиатура
from PySide6.QtCore import QEvent
from PySide6.QtGui import QKeyEvent
m = w.account_menu
m.popup_under(w.titlebar.avatar)
pump(0.2)
texts = [r.text_label.text() for r in m.rows]
assert texts[:3] == ["Обновить плейлист", "Сменить источник…", "Следующий плейлист"], texts
assert texts[-1] == "Закрыть" and "Выйти из аккаунта" not in texts
labels = [x.text() for x in m.findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel)]
assert "Мой IPTV" in labels and any("Плейлист M3U" in x for x in labels)   # шапка: плейлист и откуда он
assert {"F5", "Ctrl P", "Ctrl Q", "Ctrl [", "Ctrl ]", "Ctrl ,"} <= set(labels)  # клавиши — одной плашкой
fired = []
m.rows[2].action.triggered.connect(lambda *_: fired.append("next"))
for _ in range(3):
    QApplication.sendEvent(m, QKeyEvent(QEvent.KeyPress, Qt.Key_Down, Qt.NoModifier))
assert m.rows[2].hasFocus()
QApplication.sendEvent(m, QKeyEvent(QEvent.KeyPress, Qt.Key_Return, Qt.NoModifier))
pump(0.2)
assert fired == ["next"] and not m.isVisible()
# повторное открытие после «Скрыть каналы»: старые строки не остаются поверх новых
w.toggle_left_panel()
pump(0.2)
m.popup_under(w.titlebar.avatar)
vis = [r for r in m.card.findChildren(type(m.rows[0])) if r.isVisible()]
assert len(vis) == len(m.rows), (len(vis), len(m.rows))
left = [r.text_label.text() for r in vis if r.text_label.text().endswith("каналы")]
assert left == ["Показать каналы"], left
m.hide()
w.toggle_left_panel()
pump(0.2)
print("account menu OK")

# --- окно настроек: в современном оформлении — новый вид (карточки, тумблеры, «− N +»)
from PySide6.QtWidgets import QCheckBox, QPushButton, QToolButton
d = SettingsDialog(st, w)
from bestiptv.modern_settings import ToggleSwitch
assert d.windowFlags() & Qt.FramelessWindowHint
assert all(isinstance(c, ToggleSwitch) for c in (d.startup, d.restore_group, d.adult))
rows = [x for x in d.findChildren(QWidget) if x.objectName() == "setRow"]
assert len(rows) >= 11, len(rows)
before = d.restore_group.isChecked()
row = d.restore_group.parentWidget()
row.mousePressEvent(None)                                    # щелчок по строке переключает тумблер
assert d.restore_group.isChecked() != before
d.restore_group.setChecked(before)
v0 = d.days_back.value()
plus = [b for b in d.findChildren(QToolButton) if b.objectName() == "stepBtn" and b.text() == "+"][0]
plus.click()
assert d.days_back.value() == v0 + 1 and plus.parentWidget().value_label.text() == str(v0 + 1)
d.days_back.setValue(14)
assert not plus.isEnabled()                                  # верхняя граница
names = {b.objectName(): b for b in d.findChildren(QPushButton)}
assert {"ok", "cancel", "outline", "danger"} <= set(names)
names["cancel"].click()
assert d.result() == SettingsDialog.Rejected and Settings(st.path)["epg_days_back"] != 14
# колесо мыши над ползунком / списком не меняет значение, а прокручивает окно
from PySide6.QtCore import QPoint, QPointF
from PySide6.QtGui import QWheelEvent
d = SettingsDialog(st, w)
d.resize(d.width(), 380)
d.show()
pump(0.3)
sb = d._scroll.verticalScrollBar()
sb.setValue(0)
assert sb.maximum() > 0


def wheel(target, dy=-120):
    c = QPointF(target.width() / 2, target.height() / 2)
    ev = QWheelEvent(c, QPointF(target.mapToGlobal(c.toPoint())), QPoint(0, 0), QPoint(0, dy),
                     Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
    QApplication.sendEvent(target, ev)


v_slider, v_lang, v_theme = d.epg_slider.value(), d.language.currentIndex(), d.theme.currentIndex()
for t in (d.epg_slider, d.chan_slider, d.language, d.theme, d.refresh, d.buffer, d.quality):
    wheel(t)
pump(0.1)
assert d.epg_slider.value() == v_slider and d.language.currentIndex() == v_lang and d.theme.currentIndex() == v_theme
assert sb.value() > 0, sb.value()                                 # окно прокрутилось
d.reject()
print("settings wheel OK")
print("settings window OK")

# --- шрифт: Inter с хинтингом (чёткий в Windows), целые пиксели при любом масштабе, полный хинтинг
import struct
from bestiptv import theme as T_
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bestiptv", "assets", "fonts")
for name in ("Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold"):
    data = open(os.path.join(FONTS, name + ".ttf"), "rb").read()
    n = struct.unpack(">H", data[4:6])[0]
    tags = {data[12 + 16 * i:16 + 16 * i] for i in range(n)}
    assert b"fpgm" in tags and b"prep" in tags, name           # инструкции хинтинга есть
for scale in (1.0, 1.25, 1.5, 1.75, 2.0):
    T_._SCALE = scale
    for size in (7, 8, 8.5, 9, 9.5, 10, 10.5, 11.5, 12.5, 15):
        px = T_.snap_pt(size) * 96 / 72 * scale
        assert abs(px - round(px)) < 1e-6 and abs(px - size * 96 / 72 * scale) <= 0.5 + 1e-9, (scale, size, px)
T_._SCALE = 1.0
from PySide6.QtGui import QFont
assert T_.font(9.5).hintingPreference() == QFont.PreferFullHinting
print("fonts OK")

# --- значок программы: один, «тёмный, точка эфира»; выбора в настройках нет
assert not hasattr(SettingsDialog(st, w), "app_icon") and "app_icon" not in Settings().data
from bestiptv import app as A_  # noqa: F401
ICON = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bestiptv", "assets")
assert all(os.path.isfile(os.path.join(ICON, f)) for f in ("icon.ico", "icon.png", "icon.svg"))
assert not os.path.exists(os.path.join(ICON, "icons"))
from PySide6.QtGui import QImage
px = QImage(os.path.join(ICON, "icon.png")).pixelColor(128, 20)
assert px.name() == "#ffffff", px.name()                   # белый фон (иконка с плашкой LIVE)
from PIL import Image as _Img
assert {(16, 16), (32, 32), (48, 48), (256, 256)} <= _Img.open(os.path.join(ICON, "icon.ico")).info["sizes"]
print("app icon OK")

# хранилище: мусор в audio_tracks отбрасывается, лимит записей
st.data["audio_tracks"] = {"a": {"id": "x"}, "b": {"id": 3, "name": "T"}, "c": 5, "d": {"id": True}}
st.save()
assert Settings(st.path)["audio_tracks"] == {"b": {"id": 3, "name": "T"}}
for i in range(520):
    st.data["audio_tracks"][f"u{i}"] = {"id": 1, "name": "x"}
st.remember_audio_track("last", 2, "y")
assert len(st["audio_tracks"]) == 500 and list(st["audio_tracks"])[-1] == "last"
w.close()
pump(0.2)
print("FEATURES OK")
