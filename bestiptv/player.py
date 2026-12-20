"""Видеоплеер: libVLC (python-vlc) если установлен VLC, иначе Qt Multimedia."""
from __future__ import annotations

import sys
import threading

from PySide6.QtCore import QObject, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QPalette, QColor
from PySide6.QtWidgets import QFrame, QStackedLayout, QVBoxLayout, QWidget, QLabel

from . import APP_NAME, hls
from .models import is_safe_url
from .i18n import tr


def _vlc_track_name(name: str, n: int) -> str:
    """VLC подписывает дорожки на языке системы («Track 1 - [English]») — приводим «Track N»
    к языку программы, описание дорожки оставляем как есть."""
    import re
    m = re.match(r"^[^\d\[\]-]+?\s(\d+)(\s+-\s+.*)?$", name)
    if m:
        return tr("Дорожка {n}", n=m.group(1)) + (m.group(2) or "")
    return name or tr("Дорожка {n}", n=n)


def _qt_track_name(i: int, md) -> str:
    """Подпись дорожки Qt Multimedia: «Название [язык]» из метаданных потока."""
    from PySide6.QtCore import QLocale
    from PySide6.QtMultimedia import QMediaMetaData
    title = str(md.value(QMediaMetaData.Title) or "").strip()
    lang = md.value(QMediaMetaData.Language)
    lang_name = ""
    try:
        if lang is not None and lang != QLocale.AnyLanguage:
            native = QLocale(QLocale.Language(lang)).nativeLanguageName()
            lang_name = native[:1].upper() + native[1:]
    except Exception:
        lang_name = ""
    label = title or tr("Дорожка {n}", n=i + 1)
    return f"{label} - [{lang_name}]" if lang_name else label


VLC_ARGS = ("--no-xlib", "--network-caching=1000", "--quiet")
# выравнивание громкости: фильтр VLC «нормализатор громкости» (тихие и громкие каналы — ближе
# друг к другу); включается при создании libVLC — поэтому смена настройки создаёт новый экземпляр
NORM_ARGS = ("--audio-filter=normvol", "--norm-buff-size=20", "--norm-max-level=1.5")


def vlc_args(normalize: bool) -> tuple:
    return VLC_ARGS + (NORM_ARGS if normalize else ())
VLC_SOURCE = ""          # installed — VLC из Windows; builtin — встроенный; system — не Windows
VLC_VERSION = ""


def player_pref() -> str:
    """Настройка «Проигрыватель»: auto | vlc | qt (читается до создания окна — VLC грузится при
    импорте модуля). BESTIPTV_PLAYER — для проверок."""
    import os
    v = os.environ.get("BESTIPTV_PLAYER", "")
    if v not in ("auto", "vlc", "qt"):
        try:
            from .storage import Settings
            v = Settings()["player_backend"]
        except Exception:
            v = "auto"
    return v if v in ("auto", "vlc", "qt") else "auto"


PLAYER_PREF = "auto"


def _load_vlc():
    """libVLC: установленный VLC, затем встроенный (см. vlcdist). Путь к libvlc.dll всегда полный:
    иначе python-vlc ищет libvlc.dll по PATH и в текущей папке — подложенный туда файл загрузился бы."""
    import os
    global PLAYER_PREF
    PLAYER_PREF = player_pref()
    if PLAYER_PREF == "qt":
        return None, None, ""                     # «Встроенный плеер (Qt)» — без VLC
    if not sys.platform.startswith("win"):
        import vlc as mod  # type: ignore
        return mod, mod.Instance(*VLC_ARGS), "system"
    import ctypes
    from . import vlcdist
    for source, folder in vlcdist.candidates():
        dll = os.path.join(folder, "libvlc.dll")
        try:
            ctypes.CDLL(dll)                      # не грузится (битая папка, не та разрядность) — следующий
        except OSError:
            continue
        os.environ["PYTHON_VLC_LIB_PATH"] = dll
        os.environ["PYTHON_VLC_MODULE_PATH"] = os.path.join(folder, "plugins")
        import vlc as mod  # type: ignore
        return mod, mod.Instance(*VLC_ARGS), source
    return None, None, ""


vlc = None
_vlc_instance = None
import time as _time
_t0 = _time.monotonic()
try:
    vlc, _vlc_instance, VLC_SOURCE = _load_vlc()
    if _vlc_instance is None:
        vlc, VLC_SOURCE = None, ""
    else:
        VLC_VERSION = (vlc.libvlc_get_version() or b"").decode("utf-8", "replace").split(" ")[0]
except (Exception, SystemExit):  # VLC не загрузился (python-vlc зовёт sys.exit)
    vlc = None
    _vlc_instance = None
    VLC_SOURCE = ""
HAVE_VLC = _vlc_instance is not None
VLC_LOAD_SECONDS = _time.monotonic() - _t0      # сколько загружался libVLC (медленно — пишем в журнал)


def backend_label(backend_name: str) -> str:
    """«libVLC 3.0.23 (встроенный)» / «libVLC 3.0.21 (VLC из Windows)» / «Qt Multimedia»."""
    if backend_name != "vlc":
        return "Qt Multimedia"
    where = {"builtin": tr("встроенный"), "installed": tr("VLC из Windows")}.get(VLC_SOURCE, "")
    return "libVLC" + (f" {VLC_VERSION}" if VLC_VERSION else "") + (f" ({where})" if where else "")


class _DragSource:
    """Перетаскивание окна за видео («картинка в картинке»): нажали левую кнопку и сдвинули мышь
    дальше порога — сигнал dragged у поверхности видео (окно само начинает системное перемещение).
    Простой щелчок и двойной щелчок работают как раньше."""

    def _drag_target(self):
        return self

    def mousePressEvent(self, e):
        self._press = e.globalPosition().toPoint() if e.button() == Qt.LeftButton else None
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        p0 = getattr(self, "_press", None)
        if p0 is not None and e.buttons() & Qt.LeftButton:
            from PySide6.QtWidgets import QApplication
            if (e.globalPosition().toPoint() - p0).manhattanLength() >= QApplication.startDragDistance():
                self._press = None
                self._drag_target().dragged.emit()
                return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        self._press = None
        super().mouseReleaseEvent(e)


class VideoSurface(_DragSource, QFrame):
    doubleClicked = Signal()
    dragged = Signal()
    resized = Signal()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.resized.emit()

    def __init__(self, parent=None):
        super().__init__(parent)
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor(0, 0, 0))
        self.setPalette(pal)
        self.setAutoFillBackground(True)
        self.setAttribute(Qt.WA_NativeWindow, True)
        self.setMinimumSize(320, 180)

    def mouseDoubleClickEvent(self, e):
        self.doubleClicked.emit()


class _Canvas(_DragSource, QWidget):
    """Окно для одного плеера VLC внутри VideoSurface. У каждого запуска потока — своё: старый
    плеер останавливается в фоне (libVLC при остановке ждёт свои потоки — с тяжёлым 4K это
    секунды), а его окно сразу прячется, чтобы не перекрывать новое видео."""

    def __init__(self, surface: VideoSurface):
        super().__init__(surface)
        self._surface = surface
        pal = self.palette()
        pal.setColor(QPalette.Window, QColor(0, 0, 0))
        self.setPalette(pal)
        self.setAutoFillBackground(True)
        self.setAttribute(Qt.WA_NativeWindow, True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda pos: surface.customContextMenuRequested.emit(self.mapTo(surface, pos)))
        surface.layout().addWidget(self)

    def mouseDoubleClickEvent(self, e):
        self._surface.doubleClicked.emit()

    def _drag_target(self):
        return self._surface


class _StillFrame(_DragSource, QWidget):
    """Неподвижный кадр (снимок перед «мягкой» паузой) — по центру, с сохранением пропорций."""
    doubleClicked = Signal()
    dragged = Signal()

    def __init__(self):
        super().__init__()
        self._img = None
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)

    def set_image(self, img):
        self._img = img if img is not None and not img.isNull() else None
        self.update()

    def paintEvent(self, e):
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0))
        if self._img is not None:
            W, H = self.width(), self.height()
            k = min(W / self._img.width(), H / max(1, self._img.height()))
            w, h = self._img.width() * k, self._img.height() * k
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(QRectF((W - w) / 2, (H - h) / 2, w, h), self._img)

    def mouseDoubleClickEvent(self, e):
        self.doubleClicked.emit()


class _NullMp:
    """Плеера VLC сейчас нет (прежний ещё останавливается): любые вызовы ничего не делают.

    Пока прежний плеер останавливается в фоне, главный поток не обращается к libVLC вообще:
    при остановке окно видео VLC шлёт сообщения окну программы и ждёт ответа, а главный поток,
    ожидающий внутри libVLC, ответить бы не смог — обе стороны ждали бы друг друга."""

    def __getattr__(self, name):
        return lambda *a, **k: None

    def __bool__(self):
        return False


class _Retirer(QObject):
    """Остановка и освобождение старых плееров VLC в фоновых потоках."""
    done = Signal(object, int)                   # окно видео, номер остановки

    def __init__(self):
        super().__init__()
        self.threads: list[threading.Thread] = []

    def retire(self, mp, token: int, canvas) -> None:
        def work():
            try:
                mp.audio_set_mute(True)
                mp.stop()
                mp.release()
            except Exception:
                pass
            try:
                self.done.emit(canvas, token)
            except RuntimeError:                   # программа уже закрылась
                pass

        t = threading.Thread(target=work, name="vlc-stop", daemon=True)
        self.threads = [x for x in self.threads if x.is_alive()] + [t]
        t.start()

    def wait(self, timeout: float) -> bool:
        """Дождаться остановки (выход из программы). False — какой-то плеер так и не остановился."""
        import time
        end = time.monotonic() + timeout
        for t in self.threads:
            t.join(max(0.0, end - time.monotonic()))
        return not any(t.is_alive() for t in self.threads)


_retirer: _Retirer | None = None


def wait_stopped(timeout: float = 3.0) -> bool:
    """Все старые плееры VLC остановлены? (перед освобождением libVLC при выходе)"""
    return _retirer is None or _retirer.wait(timeout)


class SinkVideoWidget(_DragSource, QWidget):
    """Видео для Qt-бэкенда: кадры из QVideoSink рисуются самим виджетом.

    QVideoWidget в Qt 6 выводит видео отдельным окном поверх главного — элементы управления
    поверх видео (современное оформление) он перекрывал бы."""

    doubleClicked = Signal()
    dragged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        from PySide6.QtMultimedia import QVideoSink
        self.sink = QVideoSink(self)
        self.sink.videoFrameChanged.connect(self._frame)
        self._img = None
        self._ratio = "original"
        self._sub = ""                 # текст субтитров (Qt Multimedia сам их не рисует)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self.setMinimumSize(320, 180)

    BUSY_SHARE = 0.5               # перевод кадров 4K занимает не больше половины времени главного потока
    LIGHT_PIXELS = 2048 * 1152     # до этого размера (Full HD и меньше) — каждый кадр, без ограничений

    def _frame(self, frame):
        """Новый кадр. До Full HD — переводится в картинку сразу, каждый (как в 1.6.3). Больше
        (4K) — тоже сразу, но не чаще, чем позволяет BUSY_SHARE: если перевод занял 40 мс, кадры в следующие 40 мс пропускаются — для 4K на
        слабом компьютере частота кадров ниже, зато окно отвечает. Кадры не задерживаются у себя
        (кадр аппаратного декодера, удержанный программой, не возвращается декодеру — видео
        вставало): последний пропущенный показывается позже по кадру, который хранит сам QVideoSink.
        Перевод — только в главном потоке (кадр Direct3D в другом потоке переводить нельзя)."""
        import time
        if not frame.isValid():
            return
        self._frames_in = getattr(self, "_frames_in", 0) + 1
        size = frame.size()
        if size.width() * size.height() <= self.LIGHT_PIXELS:
            self._convert(frame, heavy=False)      # до Full HD — каждый кадр сразу, как всегда
            return
        wait = getattr(self, "_next_at", 0.0) - time.monotonic()
        if wait <= 0:
            self._convert(frame)
        elif not getattr(self, "_late", False):
            self._late = True                      # пропущенный кадр — показать, когда можно
            QTimer.singleShot(int(wait * 1000) + 1, self._catch_up)

    def _catch_up(self):
        import time
        self._late = False
        if getattr(self, "_next_at", 0.0) > time.monotonic() + 0.001:
            return                                 # тем временем уже показали свежий кадр
        f = self.sink.videoFrame()
        if f.isValid():
            self._convert(f)

    def _convert(self, frame, heavy: bool = True):
        import time
        t0 = time.monotonic()
        try:
            img = frame.toImage()
        except Exception:
            img = None
        if img is not None and not img.isNull():
            self._src_size = img.size()
            dpr = self.devicePixelRatioF()
            lw, lh = max(1, int(self.width() * dpr)), max(1, int(self.height() * dpr))
            if heavy and (img.width() > lw * 1.5 or img.height() > lh * 1.5):   # 4K в окне — уменьшить сразу
                img = img.scaled(lw, lh, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._img = img
            self._images = getattr(self, "_images", 0) + 1
            self.update()
        cost = time.monotonic() - t0
        self._last_cost = cost
        self._next_at = time.monotonic() + cost * (1 - self.BUSY_SHARE) / self.BUSY_SHARE

    def clear(self):
        self._next_at = 0.0
        self._img = None
        self._sub = ""
        self.update()

    def set_subtitle(self, text: str):
        text = (text or "").strip()
        if text != self._sub:
            self._sub = text
            self.update()

    def set_ratio(self, ratio: str):
        self._ratio = ratio
        self.update()

    def paintEvent(self, e):
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QPainter
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0))
        img = self._img
        if img is not None:
            W, H = self.width(), self.height()
            if self._ratio == "stretch":
                target = QRectF(0, 0, W, H)
            elif self._ratio == "crop":                  # обрезать: заполнить окно, лишнее — за краем
                k = max(W / img.width(), H / max(1, img.height()))
                target = QRectF((W - img.width() * k) / 2, (H - img.height() * k) / 2,
                                img.width() * k, img.height() * k)
            else:
                ar = {"16:9": 16 / 9, "4:3": 4 / 3}.get(self._ratio, img.width() / max(1, img.height()))
                w, h = W, W / ar
                if h > H:
                    h, w = H, H * ar
                target = QRectF((W - w) / 2, (H - h) / 2, w, h)
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            p.drawImage(target, img)
            if self._sub:
                self._paint_subtitle(p, target)
        p.end()

    def _paint_subtitle(self, p, target):
        """Субтитры внизу кадра: белый текст с чёрной обводкой, размер — от высоты кадра."""
        from PySide6.QtGui import QFont, QFontMetricsF, QPainterPath, QPen, QTextLayout
        f = QFont(self.font())
        f.setPixelSize(max(14, int(target.height() * 0.05)))
        f.setBold(True)
        fm_w = target.width() * 0.9
        lines = []
        for para in self._sub.splitlines():
            lay = QTextLayout(para, f)
            lay.beginLayout()
            while True:
                ln = lay.createLine()
                if not ln.isValid():
                    break
                ln.setLineWidth(fm_w)
                lines.append(para[ln.textStart():ln.textStart() + ln.textLength()].strip())
            lay.endLayout()
        fm = QFontMetricsF(f)
        lh = fm.lineSpacing()
        y = target.bottom() - target.height() * 0.06 - lh * len(lines) + fm.ascent()
        path = QPainterPath()
        for ln in lines:
            x = target.left() + (target.width() - fm.horizontalAdvance(ln)) / 2
            path.addText(x, y, f, ln)
            y += lh
        p.setRenderHint(p.RenderHint.Antialiasing, True)
        p.strokePath(path, QPen(QColor(0, 0, 0, 220), max(2.0, f.pixelSize() / 8)))
        p.fillPath(path, QColor(255, 255, 255))

    def mouseDoubleClickEvent(self, e):
        self.doubleClicked.emit()


class Player(QObject):
    """Общий интерфейс плеера. state: idle | opening | buffering | playing | paused | error | ended"""
    _snap_ready = Signal(object)

    stateChanged = Signal(str)
    error = Signal(str)
    tracksChanged = Signal()       # списки аудиодорожек/субтитров или выбранные дорожки изменились
    outputChanged = Signal(str)    # звук переведён на другое устройство (название)
    restartNeeded = Signal()       # перевести звук на лету не вышло — поток надо переоткрыть

    OUTPUT_POLL_MS = 1500          # запасная проверка устройства по умолчанию (если сигнал не пришёл)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.container = QWidget(parent)
        self._stack = QStackedLayout(self.container)
        self._stack.setContentsMargins(0, 0, 0, 0)
        self.placeholder = QLabel(APP_NAME)
        self.placeholder.setAlignment(Qt.AlignCenter)
        self.placeholder.setStyleSheet("background:#000;color:#555;font-size:28px;")
        self._stack.addWidget(self.placeholder)
        self.still = _StillFrame()                     # последний кадр на «мягкой» паузе (VLC)
        self._stack.addWidget(self.still)
        self.soft_paused = False
        self._snap_ready.connect(self._on_snap)
        self._state = "idle"
        self.url = ""                  # адрес текущего потока (для проверки сети)
        self.stalls, self.stall_seconds = 0, 0.0
        self._tracks_sig = None
        self._volume, self._muted = 80, False
        self.buffer_ms = 1000          # сетевой буфер (VLC :network-caching), задаёт окно из настроек
        self._vlc_want_dev = None      # устройство, на которое надо перевести VLC, когда появится аудиовыход
        self.backend_name = "vlc" if HAVE_VLC else "qt"
        if HAVE_VLC:
            self._init_vlc()
        else:
            self._init_qt()
        self.still.doubleClicked.connect(self.surface.doubleClicked)   # кадр паузы — как видео
        self.still.dragged.connect(self.surface.dragged)
        self._init_output_follow()

    @property
    def doubleClicked(self):
        return self.surface.doubleClicked

    @property
    def dragged(self):
        return self.surface.dragged

    # ------------------------------------------------------------ VLC
    STOP_WAIT_MS = 1500            # прежний поток не остановился за это время — новый плеер в своём libVLC
    # (обычно останавливается за доли секунды; дольше — подвисла сеть: новый канал не ждёт её)

    def _init_vlc(self):
        global _retirer
        if _retirer is None:
            _retirer = _Retirer()
        self.surface = VideoSurface()
        lay = QVBoxLayout(self.surface)
        lay.setContentsMargins(0, 0, 0, 0)
        self._stack.addWidget(self.surface)
        self._inst = _vlc_instance
        self._inst_norm = False
        self._mp = _NullMp()
        self._canvas = None
        self._aspect = "original"
        self._reaspect = QTimer(self)                 # «растянуть» / «обрезать» зависят от размера окна
        self._reaspect.setSingleShot(True)
        self._reaspect.setInterval(120)
        self._reaspect.timeout.connect(lambda: self.set_aspect(self._aspect)
                                       if self._aspect in ("stretch", "crop") else None)
        self.surface.resized.connect(self._reaspect.start)
        self._pending_url: str | None = None
        self._stop_token = 0
        self._stopping = 0                         # номер идущей остановки (0 — нет)
        _retirer.done.connect(self._retired)
        self._poll = QTimer(self)
        self._poll.setInterval(400)
        self._poll.timeout.connect(self._poll_vlc)
        self._poll.start()

    def _retire_vlc(self):
        """Текущий плеер — в фоновую остановку, его окно видео сразу прячется. Пока остановка
        идёт, к libVLC не обращаемся (см. _NullMp); новый поток включится по её окончании."""
        if not self._mp:
            return
        self._stop_token += 1
        self._stopping = self._stop_token
        mp, canvas = self._mp, self._canvas
        self._mp, self._canvas = _NullMp(), None
        if canvas is not None:
            canvas.hide()
        _retirer.retire(mp, self._stopping, canvas)
        token = self._stopping
        QTimer.singleShot(self.STOP_WAIT_MS, self, lambda: self._stop_too_long(token))

    def _retired(self, canvas, token: int):
        if canvas is not None:
            canvas.deleteLater()
        if token == self._stopping:
            self._stopping = 0
            if self._pending_url and not getattr(self, "_released", False):
                self._start_vlc()

    def _stop_too_long(self, token: int):
        """Прежний поток так и не остановился (завис внутри VLC): не ждём его — новый плеер
        создаётся в отдельном экземпляре libVLC, чтобы не делить с зависшим ничего общего."""
        if token != self._stopping or getattr(self, "_released", False):
            return
        self._stopping = 0
        try:
            from . import errlog
            errlog.write("playback", tr("Прежний поток не остановился за {s} с — включаю новый",
                                        s=f"{self.STOP_WAIT_MS / 1000:g}".replace(".", ",")))
        except Exception:
            pass
        try:
            self._inst = vlc.Instance(*vlc_args(self.normalize))
            self._inst_norm = self.normalize
        except Exception:
            pass
        if self._pending_url:
            self._start_vlc()

    def _start_vlc(self):
        """Включить отложенный поток: новый плеер VLC и своё окно для видео."""
        url, self._pending_url = self._pending_url, None
        if not url:
            return
        if getattr(self, "_inst_norm", False) != self.normalize:
            try:                                          # выравнивание громкости включили/выключили
                self._inst = vlc.Instance(*vlc_args(self.normalize))
                self._inst_norm = self.normalize
            except Exception:
                pass
        mp = self._inst.media_player_new()
        mp.video_set_mouse_input(False)
        mp.video_set_key_input(False)
        canvas = _Canvas(self.surface)
        canvas.setGeometry(self.surface.rect())
        canvas.show()
        wid = int(canvas.winId())
        if sys.platform.startswith("win"):
            mp.set_hwnd(wid)
        elif sys.platform == "darwin":
            mp.set_nsobject(wid)
        else:
            mp.set_xwindow(wid)
        media = self._inst.media_new(url)
        media.add_option(f":http-user-agent={hls.STREAM_USER_AGENT}")
        ms = max(300, min(60_000, int(self.buffer_ms)))
        media.add_option(f":network-caching={ms}")
        mp.set_media(media)
        mp.audio_set_volume(self._volume)
        mp.audio_set_mute(self._muted)
        self._mp, self._canvas = mp, canvas
        mp.play()
        if self.rate != 1.0:
            mp.set_rate(self.rate)
        if self._aspect != "original":
            self.set_aspect(self._aspect)

    normalize = False

    def set_normalize(self, on: bool) -> bool:
        """Выравнивание громкости (только VLC). Включается со следующего запуска потока; True — если
        поддерживается."""
        self.normalize = bool(on)
        return HAVE_VLC

    def _poll_vlc(self):
        if self.soft_paused:
            return                                 # «мягкая» пауза: поток останавливается сам
        if getattr(self, "_released", False) or not self._mp:
            return                                 # плеера нет (прежний останавливается)
        st = self._mp.get_state()
        m = {
            vlc.State.NothingSpecial: "idle", vlc.State.Opening: "opening",
            vlc.State.Buffering: "buffering", vlc.State.Playing: "playing",
            vlc.State.Paused: "paused", vlc.State.Stopped: "idle",
            vlc.State.Ended: "ended", vlc.State.Error: "error",
        }.get(st, "idle")
        if m == "buffering" and self._state == "playing":
            m = "playing"
        changed = m != self._state
        self._set_state(m)
        if m == "playing" and self._vlc_want_dev is not None:
            dev, self._vlc_want_dev = self._vlc_want_dev, None
            self._vlc_switch(dev)
        if m == "error" and changed:
            self.error.emit(tr("Не удалось воспроизвести поток"))
        if m in ("playing", "paused", "buffering"):
            self._check_tracks()

    # ------------------------------------------------------------ Qt Multimedia
    def _init_qt(self):
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

        self.surface = SinkVideoWidget()
        self._stack.addWidget(self.surface)
        self._audio = QAudioOutput(self)
        self._qp = QMediaPlayer(self)
        self._qp.setAudioOutput(self._audio)
        self._qp.setVideoSink(self.surface.sink)
        self.surface.sink.subtitleTextChanged.connect(self.surface.set_subtitle)
        self._qp.playbackStateChanged.connect(lambda *_: self._qt_state())
        self._qp.mediaStatusChanged.connect(lambda *_: self._qt_state())
        self._qp.errorOccurred.connect(lambda _e, msg: (self._set_state("error"), self.error.emit(msg)))
        self._qp.tracksChanged.connect(self._check_tracks)
        self._qp.activeTracksChanged.connect(self._check_tracks)

    def _qt_state(self):
        from PySide6.QtMultimedia import QMediaPlayer
        if self.soft_paused:
            return
        ps, ms = self._qp.playbackState(), self._qp.mediaStatus()
        if ms in (QMediaPlayer.LoadingMedia,):
            s = "opening"
        elif ms in (QMediaPlayer.BufferingMedia, QMediaPlayer.StalledMedia):
            s = "buffering"
        elif ms == QMediaPlayer.EndOfMedia:
            s = "ended"
        elif ms == QMediaPlayer.InvalidMedia:
            s = "error"
        elif ps == QMediaPlayer.PlayingState:
            s = "playing"
        elif ps == QMediaPlayer.PausedState:
            s = "paused"
        else:
            s = "idle"
        if s == "buffering" and self._state == "playing":
            QTimer.singleShot(3000, self._qt_stall_report)
        self._set_state(s)

    def _qt_stall_report(self):
        """Видео встало (поток «буферизуется» дольше 3 с после воспроизведения) — в журнал
        подробности для разбора: сколько кадров пришло и показано, тип кадров, время перевода."""
        if self._state != "buffering" or getattr(self, "_stall_logged", False):
            return
        self._stall_logged = True
        sw = self.surface
        try:
            f = sw.sink.videoFrame()
            ht = str(f.handleType()) if f.isValid() else "—"
            fmt = str(f.pixelFormat()) if f.isValid() else "—"
            details = (f"frames_in={getattr(sw, '_frames_in', 0)} images={getattr(sw, '_images', 0)} "
                       f"last_cost_ms={int(getattr(sw, '_last_cost', 0) * 1000)} "
                       f"status={self._qp.mediaStatus()} state={self._qp.playbackState()} "
                       f"frame={f.size().width()}x{f.size().height()} handle={ht} format={fmt} "
                       f"buffer={self._qp.bufferProgress():.2f} error={self._qp.errorString()!r}")
            from . import errlog
            errlog.write("playback", tr("Видео встало (Qt Multimedia)"), details)
        except Exception:
            pass

    # ------------------------------------------------------------ общее API
    def _set_state(self, s: str):
        if s != self._state:
            import time
            now = time.monotonic()
            if s == "buffering" and self._state == "playing":
                self.stalls += 1                   # видео встало посреди воспроизведения
                self._stall_since = now
            elif self._state == "buffering" and getattr(self, "_stall_since", None) is not None:
                self.stall_seconds += now - self._stall_since
                self._stall_since = None
            self._state = s
            self.stateChanged.emit(s)

    def stall_stats(self) -> tuple[int, float]:
        """Остановки видео с начала текущего потока: (сколько раз, сколько секунд всего)."""
        import time
        extra = time.monotonic() - self._stall_since if getattr(self, "_stall_since", None) is not None else 0.0
        return self.stalls, self.stall_seconds + extra

    @property
    def state(self) -> str:
        return self._state

    def play(self, url: str):
        if getattr(self, "_released", False):
            return
        if not is_safe_url(url):
            self.stop()
            self._set_state("error")
            self.error.emit(tr("Ссылка на поток отсутствует или небезопасна — воспроизведение запрещено"))
            return
        self._stack.setCurrentWidget(self.surface)
        self.soft_paused = False
        self.still.set_image(None)
        self.url = url
        self.stalls, self.stall_seconds, self._stall_since = 0, 0.0, None
        if HAVE_VLC:
            self._pending_url = url
            self._retire_vlc()                      # прежний поток останавливается в фоне
            if not self._stopping:
                self._start_vlc()                   # иначе — когда прежний остановится
        else:
            self._qp.setSource(QUrl(url))
            self._qp.play()
        self._set_state("opening")
        self._check_tracks()

    def stop(self):
        self.soft_paused = False
        self.still.set_image(None)
        if HAVE_VLC:
            self._pending_url = None
            self._retire_vlc()
        else:
            self._qp.stop()
            self.surface.clear()
        self._stack.setCurrentWidget(self.placeholder)
        self._set_state("idle")
        self._check_tracks()

    def can_pause(self) -> bool:
        """Можно ли поставить поток на паузу средствами плеера. VLC для многих прямых эфиров
        (HTTP-поток без перемотки) паузу не поддерживает — тогда окно ставит «мягкую» паузу."""
        if not HAVE_VLC:
            return True
        try:
            return bool(self._mp.can_pause())
        except Exception:
            return False

    def soft_pause(self) -> None:
        """«Мягкая» пауза: звук сразу выключается, снимок кадра (в фоне — libVLC пишет файл)
        показывается на экране, поток останавливается, состояние «paused». Продолжение — новым
        запуском потока (окно знает, с какого места)."""
        if self.soft_paused:
            return
        self.soft_paused = True
        self._set_state("paused")
        if not HAVE_VLC or self._canvas is None:
            try:
                img = self.surface.grab().toImage()
            except Exception:
                img = None
            self._snap_ready.emit(img)
            return
        mp = self._mp
        try:
            mp.audio_set_mute(True)
        except Exception:
            pass
        import os
        import tempfile
        import threading
        path = os.path.join(tempfile.gettempdir(), f"bestiptv-pause-{os.getpid()}.png")

        def snap():
            img = None
            try:
                if mp.video_take_snapshot(0, path, 0, 0) == 0:
                    from PySide6.QtGui import QImage
                    img = QImage(path)
            except Exception:
                img = None
            try:
                os.remove(path)
            except OSError:
                pass
            self._snap_ready.emit(img)
        threading.Thread(target=snap, daemon=True, name="pause-snapshot").start()

    def _on_snap(self, img):
        if not self.soft_paused:
            return                                         # тем временем включили поток
        self.still.set_image(img)
        if HAVE_VLC:
            self._pending_url = None
            self._retire_vlc()
        else:
            self._qp.stop()
        self._stack.setCurrentWidget(self.still)
        self._set_state("paused")

    def toggle_pause(self):
        if self.soft_paused:
            return                                         # продолжает окно (новым запуском потока)
        if HAVE_VLC:
            self._mp.pause()
        elif self._state == "paused":
            self._qp.play()
        else:
            self._qp.pause()

    def video_size(self) -> tuple[int, int]:
        """Размер декодированного кадра (0, 0 — неизвестен). Дёшево: без статистики потока."""
        if self._state == "idle" or getattr(self, "_released", False):
            return 0, 0
        try:
            if HAVE_VLC:
                w, h = self._mp.video_get_size(0) or (0, 0)
                return int(w or 0), int(h or 0)
            fmt = self.surface.sink.videoSize() if hasattr(self, "surface") else None
            return (fmt.width(), fmt.height()) if fmt is not None and fmt.isValid() else (0, 0)
        except Exception:   # noqa: BLE001
            return 0, 0

    def stream_info(self) -> dict:
        """Сведения о текущем потоке (что удалось узнать): width, height, fps, video_codec,
        audio_codec, audio_rate, bitrate_kbps, lost_frames, shown_frames."""
        info: dict = {}
        if self._state in ("idle",) or getattr(self, "_released", False):
            return info
        try:
            if HAVE_VLC:
                w, h = self._mp.video_get_size(0) or (0, 0)
                if w and h:
                    info["width"], info["height"] = int(w), int(h)
                fps = self._mp.get_fps()
                if fps and fps > 0:
                    info["fps"] = round(float(fps), 2)
                media = self._mp.get_media()
                if media is not None:
                    st = vlc.MediaStats()
                    if media.get_stats(st):
                        kbps = float(st.demux_bitrate or st.input_bitrate or 0) * 8000
                        if kbps > 0:
                            info["bitrate_kbps"] = int(round(kbps))
                        info["lost_frames"] = int(st.lost_pictures or 0)
                        info["shown_frames"] = int(st.displayed_pictures or 0)
                        info["decoded_frames"] = int(st.decoded_video or 0)
                        info["corrupted"] = int(st.demux_corrupted or 0)
                        info["discontinuity"] = int(st.demux_discontinuity or 0)
                        info["read_bytes"] = int(st.read_bytes or 0)
                    for t in media.tracks_get() or []:
                        desc = vlc.libvlc_media_get_codec_description(t.type, t.codec) or b""
                        desc = desc.decode("utf-8", "replace") if isinstance(desc, bytes) else str(desc)
                        if t.type == vlc.TrackType.video and "video_codec" not in info:
                            info["video_codec"] = desc
                        elif t.type == vlc.TrackType.audio and "audio_codec" not in info:
                            info["audio_codec"] = desc
                            try:
                                info["audio_rate"] = int(t.audio.contents.rate)
                            except Exception:
                                pass
            else:
                from PySide6.QtMultimedia import QMediaMetaData
                size = getattr(self.surface, "_src_size", None)      # исходный кадр, не уменьшенный
                if size is not None and getattr(self.surface, "_img", None) is not None:
                    info["width"], info["height"] = size.width(), size.height()
                md = self._qp.metaData()
                for key, name in ((QMediaMetaData.VideoCodec, "video_codec"),
                                  (QMediaMetaData.AudioCodec, "audio_codec")):
                    v = md.value(key)
                    if v is not None:
                        from PySide6.QtMultimedia import QMediaFormat
                        try:
                            v = (QMediaFormat.videoCodecDescription(v) if name == "video_codec"
                                 else QMediaFormat.audioCodecDescription(v))
                        except Exception:
                            v = str(v)
                        if v:
                            info[name] = v
                fps = md.value(QMediaMetaData.VideoFrameRate)
                if fps:
                    info["fps"] = round(float(fps), 2)
                info["shown_frames"] = int(getattr(self.surface, "_images", 0))
                info["buffer_progress"] = float(self._qp.bufferProgress())
                br = md.value(QMediaMetaData.VideoBitRate)
                if br:
                    info["bitrate_kbps"] = int(br) // 1000
        except Exception:
            pass
        return info

    def set_rate(self, rate: float) -> None:
        """Скорость воспроизведения (архив): 1.0 — обычная."""
        self._rate = float(rate)
        try:
            if HAVE_VLC:
                self._mp.set_rate(self._rate)
            else:
                self._qp.setPlaybackRate(self._rate)
        except Exception:
            pass

    @property
    def rate(self) -> float:
        return getattr(self, "_rate", 1.0)

    def set_volume(self, v: int):
        v = max(0, min(100, int(v)))
        self._volume = v
        if HAVE_VLC:
            self._mp.audio_set_volume(v)
        else:
            self._audio.setVolume(v / 100.0)

    def set_mute(self, m: bool):
        self._muted = bool(m)
        if HAVE_VLC:
            self._mp.audio_set_mute(bool(m))
        else:
            self._audio.setMuted(bool(m))

    def set_aspect(self, ratio: str):
        """original | stretch | crop | 16:9 | 4:3 (crop — заполнить окно, обрезав края)"""
        if HAVE_VLC:
            self._aspect = ratio
            w, h = max(1, self.surface.width()), max(1, self.surface.height())
            self._mp.video_set_crop_geometry(f"{w}:{h}" if ratio == "crop" else None)
            if ratio in ("original", "crop"):
                self._mp.video_set_aspect_ratio(None)
            elif ratio == "stretch":
                self._mp.video_set_aspect_ratio(f"{w}:{h}")
            else:
                self._mp.video_set_aspect_ratio(ratio)
        else:
            self.surface.set_ratio(ratio)

    # Позиция для архива (мс). Для live вернёт 0/-1.
    def position_ms(self) -> int:
        if getattr(self, "_released", False):
            return -1
        try:
            return int(self._mp.get_time()) if HAVE_VLC else int(self._qp.position())
        except Exception:
            return -1

    def length_ms(self) -> int:
        """Длина потока; 0 — неизвестна (живой HLS/TS, архив без #EXT-X-ENDLIST)."""
        if getattr(self, "_released", False):
            return 0
        try:
            v = int(self._mp.get_length()) if HAVE_VLC else int(self._qp.duration())
            return max(0, v)
        except Exception:
            return 0

    def is_seekable(self) -> bool:
        if getattr(self, "_released", False):
            return False
        try:
            return bool(self._mp.is_seekable()) if HAVE_VLC else bool(self._qp.isSeekable())
        except Exception:
            return False

    def set_position_ms(self, ms: int) -> None:
        """Перемотка внутри текущего потока (только если is_seekable())."""
        if getattr(self, "_released", False):
            return None
        ms = max(0, int(ms))
        if HAVE_VLC:
            self._mp.set_time(ms)
        else:
            self._qp.setPosition(ms)

    # ------------------------------------------------------------ аудиодорожки
    def audio_tracks(self) -> list[tuple[int, str]]:
        """Аудиодорожки текущего потока: [(id, подпись)]. Пусто — поток ещё не открыт или дорожек нет."""
        if self._state in ("idle", "error", "ended") or getattr(self, "_released", False):
            return []
        try:
            if HAVE_VLC:
                res = []
                for tid, name in self._mp.audio_get_track_description() or []:
                    if tid < 0:                     # «Отключить»
                        continue
                    if isinstance(name, bytes):
                        name = name.decode("utf-8", "replace")
                    res.append((int(tid), _vlc_track_name(str(name).strip(), len(res) + 1)))
                return res
            return [(i, _qt_track_name(i, md)) for i, md in enumerate(self._qp.audioTracks())]
        except Exception:
            return []

    def current_audio_track(self) -> int | None:
        try:
            if HAVE_VLC:
                t = int(self._mp.audio_get_track())
                return t if t >= 0 else None
            t = int(self._qp.activeAudioTrack())
            return t if t >= 0 else None
        except Exception:
            return None

    def set_audio_track(self, track_id: int) -> bool:
        if not any(t == track_id for t, _ in self.audio_tracks()):
            return False
        try:
            if HAVE_VLC:
                ok = self._mp.audio_set_track(int(track_id)) == 0
            else:
                self._qp.setActiveAudioTrack(int(track_id))
                ok = True
        except Exception:
            return False
        self._check_tracks(force=True)
        return ok

    # ------------------------------------------------------------ субтитры
    def subtitle_tracks(self) -> list[tuple[int, str]]:
        """Дорожки субтитров: [(id, подпись)] без пункта «выключено»."""
        if self._state in ("idle", "error", "ended") or getattr(self, "_released", False):
            return []
        try:
            if HAVE_VLC:
                res = []
                for tid, name in self._mp.video_get_spu_description() or []:
                    if tid < 0:
                        continue
                    if isinstance(name, bytes):
                        name = name.decode("utf-8", "replace")
                    res.append((int(tid), _vlc_track_name(str(name).strip(), len(res) + 1)))
                return res
            return [(i, _qt_track_name(i, md)) for i, md in enumerate(self._qp.subtitleTracks())]
        except Exception:
            return []

    def current_subtitle_track(self) -> int:
        """Выбранные субтитры; -1 — выключены."""
        try:
            t = int(self._mp.video_get_spu()) if HAVE_VLC else int(self._qp.activeSubtitleTrack())
            return t if t >= 0 else -1
        except Exception:
            return -1

    def set_subtitle_track(self, track_id: int) -> bool:
        """track_id -1 — выключить субтитры."""
        track_id = int(track_id)
        if track_id >= 0 and not any(t == track_id for t, _ in self.subtitle_tracks()):
            return False
        try:
            if HAVE_VLC:
                ok = self._mp.video_set_spu(track_id) == 0
            else:
                self._qp.setActiveSubtitleTrack(track_id)
                if track_id < 0:
                    self.surface.set_subtitle("")
                ok = True
        except Exception:
            return False
        self._check_tracks(force=True)
        return ok

    def _check_tracks(self, *_, force: bool = False):
        sig = (tuple(self.audio_tracks()), self.current_audio_track(),
               tuple(self.subtitle_tracks()), self.current_subtitle_track())
        if force or sig != self._tracks_sig:
            self._tracks_sig = sig
            self.tracksChanged.emit()

    # ------------------------------------------------------------ устройство вывода звука
    def _init_output_follow(self):
        """Следить за устройством вывода по умолчанию в Windows (колонки ↔ наушники, Bluetooth,
        HDMI): оба движка по умолчанию держат устройство, выбранное при запуске программы."""
        self._out_id = None
        try:
            from PySide6.QtMultimedia import QMediaDevices
            self._mdev = QMediaDevices(self)
            self._mdev.audioOutputsChanged.connect(self._check_output)
        except Exception:                          # нет мультимедиа-модуля — следить нечем
            self._mdev = None
            return
        self._out_id = self._device_key(self._default_output())
        self._out_timer = QTimer(self)
        self._out_timer.setInterval(self.OUTPUT_POLL_MS)
        self._out_timer.timeout.connect(self._check_output)
        self._out_timer.start()

    @staticmethod
    def _default_output():
        from PySide6.QtMultimedia import QMediaDevices
        return QMediaDevices.defaultAudioOutput()

    @staticmethod
    def _device_key(dev) -> bytes:
        return b"" if dev is None or dev.isNull() else bytes(dev.id())

    def _check_output(self, *_):
        if getattr(self, "_released", False) or self._mdev is None:
            return
        dev = self._default_output()
        key = self._device_key(dev)
        if not key or key == self._out_id:
            return
        self._out_id = key
        self.follow_output(dev)

    def follow_output(self, dev) -> None:
        """Перевести звук на устройство dev (QAudioDevice) без перезапуска программы."""
        name = dev.description()
        if HAVE_VLC:
            if self._state in ("idle", "error", "ended") or not self._mp:
                self._vlc_want_dev = dev           # аудиовыхода сейчас нет — переключим при следующем старте
                return
            self._vlc_switch(dev)
        else:
            self._audio.setDevice(dev)
            self._audio.setVolume(self._volume / 100.0)
            self._audio.setMuted(self._muted)
            self.outputChanged.emit(name)

    def _vlc_devices(self) -> list[tuple[str, str]]:
        """Устройства текущего аудиовыхода VLC: [(id, описание)]."""
        res = []
        try:
            head = self._mp.audio_output_device_enum()
        except Exception:
            return res
        node = head
        try:
            while node:
                d = node.contents
                dev = d.device.decode("utf-8", "replace") if isinstance(d.device, bytes) else str(d.device or "")
                desc = d.description.decode("utf-8", "replace") if isinstance(d.description, bytes) \
                    else str(d.description or "")
                res.append((dev, desc))
                node = d.next
        finally:
            if head:
                try:
                    vlc.libvlc_audio_output_device_list_release(head)
                except Exception:
                    pass
        return res

    def _vlc_switch(self, dev) -> None:
        """VLC: выбрать в его аудиовыходе то же устройство (по id конечной точки Windows, иначе по
        названию). Не нашлось — переоткрыть поток: новый аудиовыход откроется на новом устройстве."""
        want_id = bytes(dev.id()).decode("utf-8", "replace").lower()
        want_name = dev.description().strip().lower()
        target = None
        for vid, desc in self._vlc_devices():
            v = vid.lower()
            if v and want_id and (v == want_id or v in want_id or want_id in v):
                target = vid
                break
        if target is None:
            target = next((vid for vid, desc in self._vlc_devices()
                           if vid and desc.strip().lower() == want_name), None)
        if target is not None:
            try:
                self._mp.audio_output_device_set(None, target)
                self._mp.audio_set_volume(self._volume)
                self._mp.audio_set_mute(self._muted)
                self.outputChanged.emit(dev.description())
                return
            except Exception:
                pass
        self.restartNeeded.emit()
        self.outputChanged.emit(dev.description())

    def release(self):
        """Освободить плеер. Таймер опроса останавливаем первым: обращение к уже
        освобождённому плееру VLC приводит к зависанию/падению внутри libVLC."""
        if getattr(self, "_released", False):
            return
        self._released = True
        try:
            if getattr(self, "_out_timer", None) is not None:
                self._out_timer.stop()
            if HAVE_VLC:
                self._poll.stop()
            self.stop()
            if HAVE_VLC:
                self._mp.release()
        except Exception:
            pass
