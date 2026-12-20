"""Окно «Информация о потоке»: разрешение, кодеки, битрейт, вариант HLS, буфер — обновляется
раз в секунду. Помогает понять, почему поток тормозит или выглядит хуже обычного.

Раздел «Сеть и показ»: задержка и скорость до сервера потока, запас скорости над битрейтом
(nettest), остановки видео, сколько кадров в секунду реально показывается — и вывод: что не
успевает — интернет, сервер или компьютер."""
from __future__ import annotations

import datetime as dt
import time
from urllib.parse import urlsplit

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (QDialog, QFormLayout, QFrame, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout)

from . import hls, theme as T
from .i18n import tr

NET_ROWS = ("latency", "speed", "headroom", "stalls", "frames", "verdict")


def kbps_text(kb: float) -> str:
    return f"{kb / 1000:.1f} Mbit/s" if kb >= 1000 else f"{kb:.0f} kbit/s"


class StreamInfoDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(tr("Информация о потоке"))
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setMinimumWidth(560)
        v = QVBoxLayout(self)
        v.setSizeConstraint(QVBoxLayout.SetMinimumSize)     # вывод в несколько строк — окно растёт, не сжимает строки
        v.setContentsMargins(20, 18, 20, 16)
        v.setSpacing(12)
        self.form = QFormLayout()
        self.form.setHorizontalSpacing(18)
        self.form.setVerticalSpacing(7)
        self.rows: dict[str, QLabel] = {}
        for key, caption in (("channel", tr("Канал")), ("mode", tr("Режим")), ("server", tr("Сервер")),
                             ("size", tr("Разрешение")), ("fps", tr("Кадров в секунду")),
                             ("vcodec", tr("Видео")), ("acodec", tr("Звук")), ("bitrate", tr("Битрейт")),
                             ("quality", tr("Качество HLS")), ("buffer", tr("Буфер сети")),
                             ("lost", tr("Потеряно кадров")), ("backend", tr("Проигрыватель"))):
            cap = QLabel(caption)
            cap.setObjectName("muted")
            val = QLabel("—")
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            val.setFont(T.font(9.5, QFont.DemiBold))
            self.form.addRow(cap, val)
            self.rows[key] = val
        v.addLayout(self.form)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("muted")
        v.addWidget(line)
        title = QLabel(tr("Сеть и показ"))
        title.setFont(T.font(10, QFont.Bold))
        v.addWidget(title)
        self.net_form = QFormLayout()
        self.net_form.setHorizontalSpacing(18)
        self.net_form.setVerticalSpacing(7)
        for key, caption in (("latency", tr("Задержка до сервера")), ("speed", tr("Скорость загрузки")),
                             ("headroom", tr("Запас скорости")), ("stalls", tr("Остановки видео")),
                             ("frames", tr("Показ кадров"))):
            cap = QLabel(caption)
            cap.setObjectName("muted")
            val = QLabel("—")
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            val.setFont(T.font(9.5, QFont.DemiBold))
            self.net_form.addRow(cap, val)
            self.rows[key] = val
        v.addLayout(self.net_form)
        self.verdict_cap = QLabel(tr("Вывод"))
        self.verdict_cap.setObjectName("muted")
        v.addWidget(self.verdict_cap)
        verdict = QLabel("—")                  # во всю ширину, в несколько строк
        verdict.setTextInteractionFlags(Qt.TextSelectableByMouse)
        verdict.setFont(T.font(9.5, QFont.DemiBold))
        verdict.setWordWrap(True)
        verdict.setFixedWidth(520)
        v.addWidget(verdict)
        self.rows["verdict"] = verdict
        self.net = None                  # результат nettest.measure для текущего потока
        self.net_url = ""
        self.net_busy = False
        self._frames_hist: list[tuple[float, int, int]] = []    # (время, показано, потеряно)
        h = QHBoxLayout()
        self.net_btn = QPushButton(tr("Проверить сеть"))
        self.net_btn.setToolTip(tr("Измерить задержку и скорость до сервера потока (до 10 с). "
                                   "Непрерывный поток (не HLS) открывается вторым подключением — "
                                   "у провайдеров с ограничением подключений просмотр может на миг прерваться"))
        self.net_btn.clicked.connect(self.run_net_test)
        h.addWidget(self.net_btn)
        h.addStretch(1)
        copy = QPushButton(tr("Копировать"))
        copy.clicked.connect(self.copy)
        close = QPushButton(tr("Закрыть"))
        close.clicked.connect(self.close)
        close.setDefault(True)
        h.addWidget(copy)
        h.addWidget(close)
        v.addLayout(h)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()
        url = getattr(self.win.player, "url", "")
        if url and ".m3u8" in url.lower():
            QTimer.singleShot(300, self.run_net_test)     # HLS — проверить сразу (обычные запросы)

    # ------------------------------------------------------------------ проверка сети
    def run_net_test(self):
        from .dialogs import run_async
        from .nettest import measure
        url = getattr(self.win.player, "url", "")
        if not url or self.net_busy:
            return
        self.net_busy = True
        self.net_btn.setEnabled(False)
        self.net_btn.setText(tr("Проверяю…"))

        def done(res, url=url):
            self.net, self.net_url = res, url
            finish()

        def finish(*_):
            self.net_busy = False
            try:
                self.net_btn.setEnabled(True)
                self.net_btn.setText(tr("Проверить сеть"))
                self.refresh()
            except RuntimeError:                       # окно закрыли во время проверки
                pass

        run_async(lambda: measure(url), done, finish)

    def _frame_rates(self, info: dict) -> tuple[float | None, float | None]:
        """Показано и потеряно кадров в секунду за последние ~3 с."""
        now = time.monotonic()
        shown, lost = info.get("shown_frames"), info.get("lost_frames", 0)
        if shown is None:
            return None, None
        h = self._frames_hist
        if h and shown < h[-1][1]:
            h.clear()                                  # новый поток — счётчики сначала
        h.append((now, shown, lost or 0))
        while len(h) > 2 and now - h[0][0] > 3.5:
            h.pop(0)
        if len(h) < 2 or now - h[0][0] < 1.5:
            return None, None
        dt_ = now - h[0][0]
        return (h[-1][1] - h[0][1]) / dt_, (h[-1][2] - h[0][2]) / dt_

    def net_values(self, info: dict, playing: bool) -> dict[str, str]:
        p = self.win.player
        out = {k: "—" for k in NET_ROWS}
        problems: list[str] = []
        net = self.net if self.net is not None and self.net_url == getattr(p, "url", "") else None
        if self.net_busy:
            out["latency"] = out["speed"] = tr("проверяю…")
        elif net is not None:
            if net.latency_ms is not None:
                out["latency"] = f"{net.latency_ms:.0f} ms" + (f" · {net.host}" if net.host else "")
                if net.latency_ms > 300:
                    problems.append(tr("большая задержка до сервера ({ms} ms) — сервер далеко или сеть перегружена",
                                       ms=f"{net.latency_ms:.0f}"))
            if net.error and net.speed_kbps is None:
                out["speed"] = tr("не удалось проверить: {err}", err=net.error)
            elif net.speed_kbps is not None:
                out["speed"] = kbps_text(net.speed_kbps)
                if net.kind == "stream":
                    out["speed"] += " " + tr("(поток идёт со скоростью показа)")
            hr = net.headroom
            if hr is not None:
                out["headroom"] = f"×{hr:.1f} " + tr("(поток {kb})", kb=kbps_text(net.stream_kbps))
                if hr < 1.0:
                    problems.append(tr("интернет медленнее потока (скорость {sp} при потоке {kb}) — видео будет "
                                       "останавливаться; выберите качество ниже",
                                       sp=kbps_text(net.speed_kbps), kb=kbps_text(net.stream_kbps)))
                elif hr < 1.5:
                    problems.append(tr("скорости впритык (запас ×{hr}) — при малейшем падении скорости видео "
                                       "встаёт; помогут качество ниже или больший буфер сети", hr=f"{hr:.1f}"))
            elif net.max_gap_ms is not None:
                out["headroom"] = tr("не измерить для непрерывного потока; самый долгий перерыв в данных: {ms} ms",
                                     ms=f"{net.max_gap_ms:.0f}")
                if net.max_gap_ms > 1500:
                    problems.append(tr("данные от сервера приходят с перерывами (до {s} с) — проблема на стороне "
                                       "сервера или провайдера", s=f"{net.max_gap_ms / 1000:.1f}"))
        else:
            out["latency"] = out["speed"] = tr("нажмите «Проверить сеть»")
        n, secs = p.stall_stats() if hasattr(p, "stall_stats") else (0, 0.0)
        out["stalls"] = tr("нет") if not n else tr("{n} раз, всего {s} с", n=n, s=f"{secs:.0f}")
        shown_rate, lost_rate = self._frame_rates(info)
        fps = info.get("fps")
        if shown_rate is not None and playing:
            out["frames"] = f"{shown_rate:.0f}" + (f" / {fps:g}" if fps else "") + " " + tr("к/с")
            if lost_rate:
                out["frames"] += " · " + tr("теряется {n} к/с", n=f"{lost_rate:.0f}")
            if fps and shown_rate < fps * 0.8 and not n:
                problems.append(tr("компьютер не успевает показывать видео ({a} из {b} кадров в секунду) — "
                                   "декодирование или вывод слишком тяжёлые; поможет VLC или качество ниже",
                                   a=f"{shown_rate:.0f}", b=f"{fps:g}"))
            elif lost_rate and fps and lost_rate > fps * 0.1:
                problems.append(tr("компьютер теряет кадры ({n} в секунду) — не успевает декодировать",
                                   n=f"{lost_rate:.0f}"))
        if n and not problems and net is not None:
            problems.append(tr("сеть в порядке, но видео останавливалось — вероятно, перебои на сервере потока"))
        if problems:
            out["verdict"] = "\n".join("• " + x[:1].upper() + x[1:] for x in problems)
        elif net is not None or n == 0 and shown_rate is not None:
            out["verdict"] = tr("Проблем не видно")
        return out

    def values(self) -> dict[str, str]:
        w = self.win
        p = w.player
        ch = w.current
        info = p.stream_info()
        out = {k: "—" for k in self.rows if k not in NET_ROWS}
        if ch is None or p.state == "idle":
            out["mode"] = tr("Ничего не воспроизводится")
        else:
            out["channel"] = ch.name
            if w.archive_mode and w.archive_clock:
                pos = dt.datetime.fromtimestamp(w.archive_clock.position())
                out["mode"] = tr("Архив, {time}", time=f"{pos:%d.%m %H:%M:%S}") + \
                    (f" · {w.speed_label(w._rate)}" if w._rate != 1.0 else "")
            else:
                out["mode"] = tr("Прямой эфир")
            state = {"opening": tr("подключение"), "buffering": tr("буферизация"), "paused": tr("пауза"),
                     "error": tr("ошибка")}.get(p.state)
            if state:
                out["mode"] += f" ({state})"
            try:
                out["server"] = urlsplit(ch.href).hostname or "—"
            except ValueError:
                pass
        if info.get("width"):
            out["size"] = f"{info['width']}×{info['height']}"
        if info.get("fps"):
            out["fps"] = f"{info['fps']:g}"
        if info.get("video_codec"):
            out["vcodec"] = info["video_codec"]
        if info.get("audio_codec"):
            out["acodec"] = info["audio_codec"] + (f", {info['audio_rate']} Hz" if info.get("audio_rate") else "")
        if info.get("bitrate_kbps"):
            kb = info["bitrate_kbps"]
            out["bitrate"] = f"{kb / 1000:.1f} Mbit/s" if kb >= 1000 else f"{kb} kbit/s"
        q = int(w.s["video_quality"])
        if w._variants:
            out["quality"] = hls.quality_label(q) + (f" → {w._variant_label}" if w._variant_label else "") + \
                "  " + tr("(вариантов: {n})", n=len(w._variants))
        else:
            out["quality"] = tr("один вариант")
        out["buffer"] = w.speed_label(p.buffer_ms / 1000).rstrip("×") + " " + tr("с") \
            if p.backend_name == "vlc" else tr("не используется (Qt Multimedia)")
        if "lost_frames" in info:
            out["lost"] = f"{info['lost_frames']}" + (f" / {info['shown_frames']}" if info.get("shown_frames") else "")
        from .player import backend_label
        out["backend"] = backend_label(p.backend_name)
        out.update(self.net_values(info, ch is not None and p.state in ("playing", "buffering")))
        return out

    def refresh(self):
        for k, v in self.values().items():
            if self.rows[k].text() != v:
                self.rows[k].setText(v)
                if k == "verdict":
                    lb = self.rows[k]
                    lb.setMinimumHeight(lb.heightForWidth(lb.width()))

    def text(self) -> str:
        lines = []
        for form in (self.form, self.net_form):
            for i in range(form.rowCount()):
                cap = form.itemAt(i, QFormLayout.LabelRole).widget().text()
                val = form.itemAt(i, QFormLayout.FieldRole).widget().text()
                lines.append(f"{cap}: {val}")
        lines.append(f"{self.verdict_cap.text()}: {self.rows['verdict'].text()}")
        return "\n".join(lines)

    def copy(self):
        QGuiApplication.clipboard().setText(self.text())
