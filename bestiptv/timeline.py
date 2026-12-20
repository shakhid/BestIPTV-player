"""Перемотка архива: учёт позиции по utc и ползунок-таймлайн.

Как устроен архив сервиса
---------------------------
Архивная передача открывается по ссылке канала с параметрами
``?utc=<unix-время начала>&lutc=<unix-время сейчас>``. Сервер отдаёт поток,
начиная с момента ``utc``. Большинство таких потоков — HLS/TS без общей длины
(как «живой» эфир со сдвигом), поэтому обычный seek плеера в них не работает:
чтобы перейти к другому моменту, поток нужно переоткрыть с новым ``utc``.

Если же сервер отдал поток с известной длиной (MP4 или HLS с #EXT-X-ENDLIST)
и плеер сообщает, что он перематываемый, — прыгаем внутри него без переоткрытия.

Абсолютная позиция = utc, с которого открыт поток + время, которое проиграл плеер.
"""
from __future__ import annotations

import datetime as dt
import time
from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QSlider, QStyle, QStyleOptionSlider, QToolTip

LIVE_MARGIN = 30        # ближе к «сейчас», чем на столько секунд — считаем эфиром
BACK_MARGIN = 3         # шаг назад: эфиром считаем только последние N секунд
NATIVE_SAFETY = 3       # не прыгать нативно в последние N секунд загруженного потока
NO_EPG_WINDOW = 3600    # ширина таймлайна, если для канала нет программы


def now_ts() -> int:
    return int(time.time())


def fmt_clock(ts: float) -> str:
    return dt.datetime.fromtimestamp(int(ts)).strftime("%H:%M:%S")


def fmt_delta(sec: float) -> str:
    sec = int(round(sec))
    sign = "-" if sec < 0 else "+"
    sec = abs(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{sign}{h}:{m:02d}:{s:02d}" if h else f"{sign}{m}:{s:02d}"


class ArchiveClock:
    """Считает абсолютное время (unix) текущего кадра архива."""

    def __init__(self, base_ts: int):
        self.base_ts = int(base_ts)   # utc, с которым открыт поток
        self._player_ms = -1          # последнее валидное время от плеера
        self._wall = 0.0              # запасной счётчик, если плеер не отдаёт время

    def tick(self, dt_s: float, playing: bool, player_ms: int) -> None:
        if player_ms is not None and player_ms > 0:
            self._player_ms = player_ms
        elif playing:
            self._wall += dt_s

    def offset(self) -> float:
        return self._player_ms / 1000.0 if self._player_ms > 0 else self._wall

    def position(self) -> float:
        return self.base_ts + self.offset()


@dataclass
class SeekPlan:
    """Что сделать, чтобы попасть в момент target."""
    action: str          # "live" | "native" | "reopen"
    target: int          # абсолютное время (unix)
    native_ms: int = 0   # для "native": позиция внутри текущего потока


def plan_seek(target: float, *, base_ts: int | None, seekable: bool, length_ms: int,
              earliest: int | None = None, now: int | None = None, back: bool = False) -> SeekPlan:
    """Решает, как выполнить перемотку к target.

    base_ts   — utc текущего архивного потока (None, если сейчас эфир)
    seekable/length_ms — что сообщает плеер о текущем потоке
    earliest  — самое раннее доступное время архива (глубина архива)
    back      — шаг назад кнопкой/клавишей: из эфира −10 с должно сразу уйти в архив,
                а не «округлиться» обратно в эфир (раньше срабатывало только со 2-го нажатия)
    """
    now = now if now is not None else now_ts()
    t = int(target)
    if earliest is not None:
        t = max(t, int(earliest))
    if t >= now - (BACK_MARGIN if back else LIVE_MARGIN):
        return SeekPlan("live", now)
    if base_ts is not None and seekable and length_ms > 0:
        rel_ms = (t - base_ts) * 1000
        if 0 <= rel_ms <= length_ms - NATIVE_SAFETY * 1000:
            return SeekPlan("native", t, int(rel_ms))
    return SeekPlan("reopen", t)


def window_for(pos: float, programs: list, now: float | None = None):
    """Границы таймлайна (start, stop, program|None) для позиции pos."""
    now = now if now is not None else now_ts()
    for p in programs:
        if p.start_ts <= pos < p.stop_ts:
            return p.start_ts, p.stop_ts, p
    start = int(pos - NO_EPG_WINDOW / 2)
    stop = int(min(max(pos + NO_EPG_WINDOW / 2, start + 60), now))
    if stop - start < 60:
        start = stop - NO_EPG_WINDOW
    return start, stop, None


class SeekSlider(QSlider):
    """Таймлайн: клик — переход в точку, перетаскивание — с подсказкой времени,
    колесо мыши — шаги по 30 с (Shift — по 5 мин).

    Сигналы отдают абсолютное unix-время.
    """

    seekRequested = Signal(float)   # пользователь выбрал момент
    stepRequested = Signal(int)     # шаг колесом (секунды, со знаком)
    hovering = Signal(float)        # время под курсором при перетаскивании

    RES = 10000

    def __init__(self, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.setRange(0, self.RES)
        self.setMouseTracking(True)
        self.setToolTip("")
        self.win_start = 0.0
        self.win_stop = 1.0
        self.max_ts = None          # дальше этого времени (сейчас) перематывать нельзя
        self.dragging = False
        self.setStyleSheet(
            "QSlider::groove:horizontal{height:6px;background:#3a3a3a;border-radius:3px;}"
            "QSlider::sub-page:horizontal{background:#2d8cf0;border-radius:3px;}"
            "QSlider::handle:horizontal{width:14px;height:14px;margin:-5px 0;border-radius:7px;"
            "background:#fff;border:1px solid #2d8cf0;}"
            "QSlider::groove:horizontal:disabled{background:#2a2a2a;}"
            "QSlider::sub-page:horizontal:disabled{background:#555;}")
        # управление только мышью/кнопками: стрелки на самом ползунке двигали бы его без перемотки
        self.setFocusPolicy(Qt.NoFocus)

    # --- преобразования ---------------------------------------------------
    def set_window(self, start: float, stop: float, max_ts: float | None):
        self.win_start, self.win_stop = float(start), float(max(stop, start + 1))
        self.max_ts = max_ts

    def ts_from_value(self, v: int) -> float:
        ts = self.win_start + (self.win_stop - self.win_start) * v / self.RES
        if self.max_ts is not None:
            ts = min(ts, self.max_ts)
        return ts

    def value_from_ts(self, ts: float) -> int:
        f = (ts - self.win_start) / (self.win_stop - self.win_start)
        return int(max(0.0, min(1.0, f)) * self.RES)

    def show_position(self, ts: float):
        if not self.dragging:
            self.blockSignals(True)
            self.setValue(self.value_from_ts(ts))
            self.blockSignals(False)

    def _value_at_x(self, x: int) -> int:
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
        groove = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderGroove, self)
        span = max(1, groove.width() - handle.width())
        return QStyle.sliderValueFromPosition(self.minimum(), self.maximum(),
                                              int(x - groove.x() - handle.width() / 2), span)

    # --- мышь -------------------------------------------------------------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self.isEnabled():
            # клик по дорожке — сразу переходим в эту точку и начинаем перетаскивание
            v = self._value_at_x(int(e.position().x()))
            self.setValue(v)
            self.dragging = True
            self.setSliderDown(True)
            self._moved(v)
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.dragging:
            v = self._value_at_x(int(e.position().x()))
            self.setValue(v)
            self._moved(v)
            e.accept()
            return
        if self.isEnabled():
            ts = self.ts_from_value(self._value_at_x(int(e.position().x())))
            QToolTip.showText(e.globalPosition().toPoint(), fmt_clock(ts), self)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        if self.dragging and e.button() == Qt.LeftButton:
            self.setSliderDown(False)
            self._released()
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def wheelEvent(self, e):
        if not self.isEnabled():
            return
        notches = e.angleDelta().y() / 120 or e.angleDelta().x() / 120
        if notches:
            step = 300 if e.modifiers() & Qt.ShiftModifier else 30
            self.stepRequested.emit(int(round(notches * step)))
        e.accept()

    def _moved(self, v):
        ts = self.ts_from_value(v)
        self.hovering.emit(ts)
        pos = self.mapToGlobal(self.rect().topLeft())
        opt = QStyleOptionSlider()
        self.initStyleOption(opt)
        handle = self.style().subControlRect(QStyle.CC_Slider, opt, QStyle.SC_SliderHandle, self)
        pos.setX(pos.x() + handle.center().x() - 20)
        pos.setY(pos.y() - 34)
        QToolTip.showText(pos, fmt_clock(ts), self)

    def _released(self):
        if not self.dragging:
            return
        self.dragging = False
        QToolTip.hideText()
        self.seekRequested.emit(self.ts_from_value(self.value()))
