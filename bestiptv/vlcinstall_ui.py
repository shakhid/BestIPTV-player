"""Загрузка встроенного VLC из установщика: BestIPTV.exe --install-vlc "<папка программы>\\vlc" [--lang ru].
Небольшое окно с прогрессом поверх установщика; проверка загрузки — та же, что в программе
(vlcdist: контрольная сумма и подпись VideoLAN). Код выхода: 0 — готово (или уже есть),
1 — не удалось, 2 — отменено. Настройки пользователя не трогаются."""
from __future__ import annotations

import sys
import threading

EXIT_OK, EXIT_FAIL, EXIT_CANCEL = 0, 1, 2


def run(argv: list[str]) -> int:
    from PySide6.QtCore import QObject, Qt, QTimer, Signal
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import (QApplication, QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton,
                                   QVBoxLayout)

    from . import APP_NAME, i18n, theme as T, vlcdist
    from .i18n import tr

    try:
        target = argv[argv.index("--install-vlc") + 1]
    except (ValueError, IndexError):
        return EXIT_FAIL
    lang = argv[argv.index("--lang") + 1] if "--lang" in argv and argv.index("--lang") + 1 < len(argv) else ""
    app = QApplication.instance() or QApplication(sys.argv[:1])
    i18n.set_language(lang if lang in ("ru", "en", "fr", "de", "nl") else i18n.resolve("system"))
    app.setStyle("Fusion")
    T.load_fonts()
    app.setFont(T.font(9.5))
    T.apply_app_theme(app, "system")

    class Bridge(QObject):
        progress = Signal(int)
        done = Signal(object, object)

    br = Bridge()
    state = {"cancel": False, "got": 0, "total": 0, "code": EXIT_FAIL, "version": ""}

    dlg = QDialog()
    dlg.setWindowTitle(f"{APP_NAME} — VLC")
    dlg.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.WindowTitleHint | Qt.CustomizeWindowHint)
    dlg.setFixedWidth(420)
    dlg.setStyleSheet(f"""
QDialog {{ background: {T.PANEL}; }}
QLabel#t1 {{ color: {T.TEXT}; }}
QLabel#t2 {{ color: {T.MUTED}; }}
QProgressBar {{ background: {T.TRACK}; border: none; border-radius: 3px; }}
QProgressBar::chunk {{ background: {T.ACCENT}; border-radius: 3px; }}
QPushButton {{ background: transparent; color: {T.MUTED}; border: 1px solid {T.BORDER}; border-radius: 8px;
               padding: 6px 14px; }}
QPushButton:hover {{ color: {T.TEXT}; }}
""")
    lay = QVBoxLayout(dlg)
    lay.setContentsMargins(20, 18, 20, 16)
    lay.setSpacing(8)
    t1 = QLabel(tr("Загрузка встроенного VLC"))
    t1.setObjectName("t1")
    t1.setFont(T.font(10.5, QFont.DemiBold))
    t2 = QLabel(tr("Проверка версии…"))
    t2.setObjectName("t2")
    t2.setFont(T.font(9))
    bar = QProgressBar()
    bar.setRange(0, 100)
    bar.setTextVisible(False)
    bar.setFixedHeight(6)
    row = QHBoxLayout()
    note = QLabel(tr("С официального сайта videolan.org"))
    note.setObjectName("t2")
    note.setFont(T.font(8.5))
    cancel = QPushButton(tr("Отмена"))
    row.addWidget(note, 1)
    row.addWidget(cancel)
    lay.addWidget(t1)
    lay.addWidget(t2)
    lay.addSpacing(4)
    lay.addWidget(bar)
    lay.addSpacing(6)
    lay.addLayout(row)

    def on_cancel():
        state["cancel"] = True
        state["code"] = EXIT_CANCEL
        cancel.setEnabled(False)
        t2.setText(tr("Отмена…"))

    cancel.clicked.connect(on_cancel)

    def on_progress(p: int):
        bar.setValue(p)
        mb = lambda b: f"{b / 1048576:.0f}"            # noqa: E731
        parts = [f"VLC {state['version']}" if state["version"] else "VLC"]
        if state["total"]:
            parts.append(tr("{got} из {total} МБ", got=mb(state["got"]), total=mb(state["total"])))
        parts.append(f"{p} %")
        t2.setText(" · ".join(parts))

    def on_done(version, err):
        if err is None:
            state["code"] = EXIT_OK
        elif not state["cancel"]:
            state["code"] = EXIT_FAIL
            sys.stderr and sys.stderr.write(f"VLC: {err}\n")
        dlg.done(0)

    br.progress.connect(on_progress)
    br.done.connect(on_done)

    def sizes(got, total):
        state["got"], state["total"] = got, total

    def work():
        try:
            state["version"] = vlcdist.latest_version()
            v = vlcdist.install_into(target, br.progress.emit, lambda: state["cancel"], sizes)
            br.done.emit(v, None)
        except Exception as e:                         # noqa: BLE001
            br.done.emit(None, e)

    QTimer.singleShot(0, lambda: threading.Thread(target=work, daemon=True, name="vlc-install").start())
    dlg.exec()
    return state["code"]
