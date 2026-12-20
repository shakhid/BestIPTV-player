"""Смена устройства вывода звука в системе (колонки ↔ наушники) подхватывается без перезапуска:
Qt Multimedia — setDevice, VLC — выбор того же устройства в его аудиовыходе, иначе поток
переоткрывается с того же места. Устройства Windows имитируются.
Запуск: python tests/test_audio_output.py"""
import os, sys, tempfile, threading, time
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_AUDIO_BACKEND", "pulseaudio")
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_source

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
QApplication.setAttribute(Qt.AA_DontCreateNativeWidgetSiblings)
app = QApplication(sys.argv)
import bestiptv.player as P


def pump(t=0.2):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.01)


class Dev:
    """Как QAudioDevice: id (endpoint id Windows), название."""

    def __init__(self, id_, name):
        self._id, self._name = id_.encode(), name

    def id(self):
        return self._id

    def description(self):
        return self._name

    def isNull(self):
        return not self._id


SPEAKERS = Dev("{0.0.0.00000000}.{aaaa-speakers}", "Динамики (Realtek High Definition Audio)")
HEADPHONES = Dev("{0.0.0.00000000}.{bbbb-headphones}", "Наушники (WH-1000XM4)")
HDMI = Dev("{0.0.0.00000000}.{cccc-hdmi}", "LG TV (HDMI)")
system_default = [SPEAKERS]
P.Player._default_output = staticmethod(lambda: system_default[0])


class QtAudio:
    def __init__(self):
        self.calls = []

    def setDevice(self, d):
        self.calls.append(("device", d.description()))

    def setVolume(self, v):
        self.calls.append(("volume", round(v, 2)))

    def setMuted(self, m):
        self.calls.append(("muted", m))


# ------------------------------------------------------------------ 1. Qt Multimedia
was_vlc = P.HAVE_VLC
P.HAVE_VLC = False
p = P.Player(None)
assert p._out_id == bytes(SPEAKERS.id()) and p._out_timer.isActive()
p._audio = QtAudio()
p.set_volume(35)
p.set_mute(True)
p._audio.calls.clear()
names = []
p.outputChanged.connect(names.append)
p._check_output()
assert p._audio.calls == [] and names == []                    # устройство не менялось — ничего
system_default[0] = HEADPHONES                                  # Windows: наушники по умолчанию
p._check_output()
assert p._audio.calls == [("device", HEADPHONES.description()), ("volume", 0.35), ("muted", True)], p._audio.calls
assert names == [HEADPHONES.description()]
p._check_output()                                               # повторная проверка — без лишних переключений
assert len(p._audio.calls) == 3
system_default[0] = SPEAKERS
p._check_output()
assert p._audio.calls[-3][1] == SPEAKERS.description() and names[-1] == SPEAKERS.description()
# проверка по таймеру (если Windows не прислала сигнал) — через OUTPUT_POLL_MS
system_default[0] = HDMI
deadline = time.time() + 4
while time.time() < deadline and names[-1] != HDMI.description():
    pump(0.1)
assert names[-1] == HDMI.description(), names
system_default[0] = Dev("", "")                                 # устройств нет (всё отключено) — не трогаем
n = len(p._audio.calls)
p._check_output()
assert len(p._audio.calls) == n
p.release()
assert not p._out_timer.isActive()
print("qt backend OK")

# ------------------------------------------------------------------ 2. VLC
if was_vlc:
    import vlc
    P.HAVE_VLC = True
    system_default[0] = SPEAKERS

    class Mp:
        """Подмена libVLC-плеера: аудиовыход mmdevice (WASAPI) со списком конечных точек."""

        def __init__(self, devices):
            self.devices, self.calls, self.state = devices, [], vlc.State.Playing

        def get_state(self):
            return self.state

        def audio_output_device_set(self, module, dev):
            self.calls.append(("set", dev))

        def audio_set_volume(self, v):
            self.calls.append(("volume", v))

        def audio_set_mute(self, m):
            self.calls.append(("mute", m))

        def __getattr__(self, name):            # остальное (get_time, stop…) — не важно для теста
            return lambda *a, **k: 0

    wasapi = [("{0.0.0.00000000}.{aaaa-speakers}", SPEAKERS.description()),
              ("{0.0.0.00000000}.{bbbb-headphones}", HEADPHONES.description())]
    p = P.Player(None)
    p._poll.stop()
    p._mp = Mp(wasapi)
    p._vlc_devices = lambda: list(p._mp.devices)
    p._state = "playing"
    p.set_volume(60)
    p._mp.calls.clear()
    restarts, names = [], []
    p.restartNeeded.connect(lambda: restarts.append(1))
    p.outputChanged.connect(names.append)
    # переключили на наушники — то же устройство по id конечной точки, на лету
    system_default[0] = HEADPHONES
    p._check_output()
    assert p._mp.calls == [("set", wasapi[1][0]), ("volume", 60), ("mute", False)], p._mp.calls
    assert names == [HEADPHONES.description()] and not restarts
    # id у VLC в другом виде, но название совпадает — по названию
    p._mp.devices = [("hw-1", SPEAKERS.description()), ("hw-2", HEADPHONES.description())]
    system_default[0] = SPEAKERS
    p._check_output()
    assert p._mp.calls[-3] == ("set", "hw-1") and not restarts
    # устройства нет в списке VLC (например, новое Bluetooth) — переоткрыть поток
    system_default[0] = HDMI
    p._check_output()
    assert restarts == [1] and names[-1] == HDMI.description()
    # ничего не играет — запоминаем и переключаем, когда воспроизведение начнётся
    p._mp.devices = wasapi
    p._state = "idle"
    system_default[0] = HEADPHONES
    p._mp.calls.clear()
    p._check_output()
    assert p._mp.calls == [] and p._vlc_want_dev is HEADPHONES
    p._mp.state = vlc.State.Playing
    p._poll_vlc()
    assert p._mp.calls[0] == ("set", wasapi[1][0]) and p._vlc_want_dev is None
    p._released = True
    print("vlc backend OK")
P.HAVE_VLC = was_vlc

# ------------------------------------------------------------------ 3. главное окно: переоткрытие с того же места
from fake_source import FakeSource
from bestiptv.mainwindow import MainWindow
from bestiptv.storage import Settings
from bestiptv.modern import ModernWindow as MainWindow  # noqa: F811
api = FakeSource()
st = Settings()
st.data.update(open_startup=False)
system_default[0] = SPEAKERS
w = MainWindow(api, st)
w.resize(1300, 850)
w.show()
end = time.time() + 10
while time.time() < end and w.chan_list.count() < 3:
    pump(0.05)
if hasattr(w.player, "_poll"):
    w.player._poll.stop()               # состояние плеера задаёт тест (поток в тесте недоступен)
played = []
_play = w.player.play
w.player.play = lambda url: (played.append(url), _play(url))
ch = w.visible_channels[0]
start = int(time.time()) - 3600
w.play_channel(ch, archive_start=start)
pump(0.3)
w.player._state = "playing"
w.archive_clock.tick(42, True, 42_000)                         # прошло 42 с архива
pos = int(w.archive_clock.position())
w.player.restartNeeded.emit()
pump(0.2)
assert w.archive_mode and f"utc={pos}" in played[-1], (pos, played[-1])
w.play_channel(ch)                                              # прямой эфир
w.player._state = "playing"
w.player.restartNeeded.emit()
pump(0.2)
assert not w.archive_mode and played[-1] == ch.href
w.player.outputChanged.emit("Наушники (WH-1000XM4)")
assert "Наушники" in w.statusBar().currentMessage()
w.player._state = "idle"                                         # остановлено — не запускаем сами
n = len(played)
w.player.restartNeeded.emit()
pump(0.2)
assert len(played) == n
w.close()
pump(0.2)
print("AUDIO OUTPUT OK")
