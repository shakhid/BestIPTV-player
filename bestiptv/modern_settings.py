"""Окно «Настройки» в современном оформлении: свой заголовок окна, секции-карточки, строки со
значком на зелёной плашке, переключатели-тумблеры, выпадающие списки-«пилюли», «− N +».

Элементы управления (и вся логика: предпросмотр, «Отмена», сохранение) общие с классическим окном —
они создаются в SettingsDialog, здесь только вид и раскладка."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout,
                               QLabel, QPushButton, QScrollArea, QSizePolicy, QToolButton, QVBoxLayout,
                               QWidget)

from . import theme as T, winframe


def label_text(s: str) -> str:
    """«Язык:» / «Langue :» → «Язык» (в строках-карточках подпись без двоеточия)."""
    return s.rstrip().rstrip(":").rstrip()


class ToggleSwitch(QCheckBox):
    """Тумблер вместо галочки (API QCheckBox: isChecked/setChecked/toggled). Подпись хранится
    в text() (для доступности), но рисуется в строке слева, а не рядом с тумблером."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setAccessibleName(text)

    def sizeHint(self):
        return QSize(40, 22)

    def minimumSizeHint(self):
        return self.sizeHint()

    def hitButton(self, pos: QPoint) -> bool:
        return self.rect().contains(pos)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        on = self.isChecked()
        track = QColor(T.ACCENT if on else ("#3a413e" if T.IS_DARK else "#d5d9d7"))
        if not self.isEnabled():
            track.setAlpha(110)
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = r.height() - 6
        x = r.right() - 3 - d if on else r.left() + 3
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QRectF(x, r.top() + 3, d, d))
        if self.hasFocus():
            pen = p.pen()
            p.setPen(QColor(T.ACCENT_LINE))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(-0.5, -0.5, 0.5, 0.5), r.height() / 2, r.height() / 2)
            p.setPen(pen)
        p.end()


class AccentPicker(QWidget):
    """Кружки цветов акцента; последний — «Как в Windows» (цвет из Windows и значок окон).
    value() / setValue(name), сигнал changed(name)."""
    from PySide6.QtCore import Signal as _Signal
    changed = _Signal(str)
    D = 22
    GAP = 8

    def __init__(self, value: str = "green", parent=None):
        super().__init__(parent)
        from .i18n import tr
        self._value = value if value in T.ACCENT_CHOICES else "green"
        self._hover = -1
        self._names = {"green": tr("Зелёный"), "blue": tr("Синий"), "orange": tr("Оранжевый"),
                       "purple": tr("Фиолетовый"), "windows": tr("Как в Windows")}
        self.setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.setAccessibleName(tr("Цвет акцента"))

    def sizeHint(self):
        n = len(T.ACCENT_CHOICES)
        return QSize(n * self.D + (n - 1) * self.GAP + 4, self.D + 4)

    def minimumSizeHint(self):
        return self.sizeHint()

    def value(self) -> str:
        return self._value

    def setValue(self, name: str, emit: bool = False):
        if name in T.ACCENT_CHOICES and name != self._value:
            self._value = name
            self.update()
            if emit:
                self.changed.emit(name)

    def _rect(self, i: int) -> QRectF:
        return QRectF(2 + i * (self.D + self.GAP), 2, self.D, self.D)

    def _at(self, pos) -> int:
        for i in range(len(T.ACCENT_CHOICES)):
            if self._rect(i).adjusted(-3, -3, 3, 3).contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e):
        i = self._at(e.position())
        if i != self._hover:
            self._hover = i
            self.setToolTip(self._names[T.ACCENT_CHOICES[i]] if i >= 0 else "")
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def mousePressEvent(self, e):
        i = self._at(e.position())
        if i >= 0:
            self.setValue(T.ACCENT_CHOICES[i], emit=True)

    def keyPressEvent(self, e):
        i = T.ACCENT_CHOICES.index(self._value)
        if e.key() in (Qt.Key_Left, Qt.Key_Right):
            i = (i + (1 if e.key() == Qt.Key_Right else -1)) % len(T.ACCENT_CHOICES)
            self.setValue(T.ACCENT_CHOICES[i], emit=True)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for i, name in enumerate(T.ACCENT_CHOICES):
            r = self._rect(i)
            col = QColor(T.accent_preview(name))
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            inner = r.adjusted(3, 3, -3, -3) if name == self._value else r.adjusted(1, 1, -1, -1)
            p.drawEllipse(inner)
            if name == "windows":                        # значок окон Windows
                on = QColor(T.accent_tokens(name, T.IS_DARK)["ON_ACCENT"])
                c, q = inner.center(), inner.width() * 0.16
                for dx in (-1, 1):
                    for dy in (-1, 1):
                        p.fillRect(QRectF(c.x() + (dx - 1) * q * 0.55 + (0.6 if dx > 0 else -0.6),
                                          c.y() + (dy - 1) * q * 0.55 + (0.6 if dy > 0 else -0.6),
                                          q * 1.0, q * 1.0), on)
            if name == self._value or i == self._hover:
                pen = p.pen()
                from PySide6.QtGui import QPen
                ring = QColor(col if name == self._value else T.MUTED)
                p.setPen(QPen(ring, 1.6))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(r.adjusted(0.8, 0.8, -0.8, -0.8))
                p.setPen(pen)
        if self.hasFocus():
            from PySide6.QtGui import QPen
            i = T.ACCENT_CHOICES.index(self._value)
            p.setPen(QPen(QColor(T.ACCENT_LINE), 1, Qt.DotLine))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(self._rect(i).adjusted(-2, -2, 2, 2), 6, 6)
        p.end()


def stepper(spin) -> QWidget:
    """«[−] 3 [+]» для QSpinBox: число — отдельной подписью, сам QSpinBox скрыт и хранит значение
    и диапазон (поле ввода QSpinBox в таком виде сжимается до нуля)."""
    w = QFrame()
    w.setObjectName("stepper")
    h = QHBoxLayout(w)
    h.setContentsMargins(2, 1, 2, 1)
    h.setSpacing(0)
    spin.setParent(w)
    spin.hide()
    value = QLabel(str(spin.value()))
    value.setObjectName("stepValue")
    value.setAlignment(Qt.AlignCenter)
    value.setFixedWidth(22)
    value.setFont(T.font(9.5))
    spin.valueChanged.connect(lambda v: value.setText(str(v)))
    btns = []
    for sign, delta in (("−", -1), ("+", 1)):
        b = QToolButton()
        b.setObjectName("stepBtn")
        b.setText(sign)
        b.setFixedSize(22, 22)
        b.setCursor(Qt.PointingHandCursor)
        b.setAutoRepeat(True)
        b.clicked.connect(lambda _=False, d=delta: spin.setValue(spin.value() + d))
        btns.append(b)

    def sync(v):
        btns[0].setEnabled(v > spin.minimum())
        btns[1].setEnabled(v < spin.maximum())

    spin.valueChanged.connect(sync)
    sync(spin.value())
    h.addWidget(btns[0])
    h.addWidget(value)
    h.addWidget(btns[1])
    w.value_label = value
    return w


class Card(QFrame):
    """Группа компактных строк с разделителями: подпись слева, элемент управления справа."""

    def __init__(self):
        super().__init__()
        self.setObjectName("setCard")
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(0, 0, 0, 0)
        self.v.setSpacing(0)
        self._n = 0

    def _sep(self):
        ln = QFrame()
        ln.setObjectName("setSep")
        ln.setFixedHeight(1)
        self.v.addWidget(ln)

    def add(self, w: QWidget, sep: bool = True):
        if self._n and sep:
            self._sep()
        self.v.addWidget(w)
        self._n += 1

    def _line(self, text: str, tip: str = "") -> tuple[QWidget, QHBoxLayout, QLabel]:
        w = QWidget()
        w.setObjectName("setRow")
        w.setMinimumHeight(34)
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 3, 10, 3)
        h.setSpacing(10)
        lb = QLabel(label_text(text))
        lb.setObjectName("rowText")
        lb.setFont(T.font(9.5))
        if tip and tip != lb.text():
            lb.setToolTip(tip)
        return w, h, lb

    def row(self, text: str, control: QWidget | None = None, sep: bool = True, tip: str = "") -> QWidget:
        w, h, lb = self._line(text, tip)
        h.addWidget(lb, 1)
        if control is not None:
            h.addWidget(control, 0, Qt.AlignVCenter)
            if isinstance(control, QCheckBox):
                lb.setBuddy(control)
                w.mousePressEvent = lambda e, c=control: c.toggle()   # щелчок по всей строке
                w.setCursor(Qt.PointingHandCursor)
        self.add(w, sep)
        return w

    def slider(self, text: str, slider, value: QLabel, tip: str = "") -> QWidget:
        """Подпись · ползунок · значение («15 px», «65 %»)."""
        w, h, lb = self._line(text, tip)
        slider.setFixedWidth(130)
        slider.setCursor(Qt.PointingHandCursor)
        value.setObjectName("sliderValue")
        value.setFont(T.font(9))
        value.setMinimumWidth(52)
        value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        if tip:
            slider.setToolTip(tip)
        h.addWidget(lb, 1)
        h.addWidget(slider)
        h.addWidget(value)
        self.add(w)
        return w


class DragFrame(QFrame):
    """Пустое место окна без заголовка: потянуть — переместить окно."""

    def __init__(self, dlg):
        super().__init__()
        self._dlg = dlg

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton and self._dlg.windowHandle():
            self._dlg.windowHandle().startSystemMove()


def style() -> str:
    pill_arrow = T.icon_file("chevron", T.MUTED, 16)
    return f"""
#setFrame {{ background: {T.BG}; border: {"none" if winframe.IS_WINDOWS else f"1px solid {T.BORDER}"}; }}
#dlgTitle {{ color: {T.TEXT}; }}
#dlgClose {{ border: none; border-radius: 8px; background: transparent; }}
#dlgClose:hover {{ background: {T.CARD}; }}
#setScroll, #setBody {{ background: transparent; }}
#secTitle {{ color: {T.MUTED}; }}
#setCard {{ background: {T.MENU_BG}; border: 1px solid {T.BORDER}; border-radius: 10px; }}
#setSep {{ background: {T.BORDER}; border: none; }}
#setRow, #srcRow, #sliderRow, #btnRow {{ background: transparent; }}
#rowText {{ color: {T.TEXT}; }}
#srcCaption {{ color: {T.MUTED}; }}
#srcName {{ color: {T.TEXT}; }}
QComboBox#pill {{ background: {T.CARD}; border: 1px solid {T.BORDER}; border-radius: 8px;
    padding: 2px 24px 2px 10px; min-height: 20px; font-size: {T.snap_pt(9):.3f}pt; }}
QComboBox#pill:hover {{ border-color: {T.ACCENT_LINE}; }}
QComboBox#pill::drop-down {{ border: none; width: 22px; }}
QComboBox#pill::down-arrow {{ image: url("{pill_arrow}"); width: 12px; height: 12px; }}
QPushButton#outline {{ background: {T.CARD}; border: 1px solid {T.BORDER}; border-radius: 8px;
    padding: 4px 8px; font-size: {T.snap_pt(9):.3f}pt; }}
QPushButton#outline:hover {{ background: {T.CARD}; }}
QPushButton#danger {{ background: transparent; border: 1px solid {T.RED}; color: {T.DANGER}; border-radius: 8px;
    padding: 6px 12px; font-size: {T.snap_pt(9):.3f}pt; }}
QPushButton#danger:hover {{ background: {T.RED_DARK}; }}
QPushButton#cancel {{ background: {T.MENU_BG}; border: 1px solid {T.BORDER}; border-radius: 10px;
    padding: 0 18px; font-size: {T.snap_pt(10):.3f}pt; min-width: 54px; min-height: 34px; max-height: 34px; }}
QPushButton#cancel:hover {{ background: {T.CARD}; }}
QPushButton#ok {{ background: {T.ACCENT}; border: none; color: {T.ON_ACCENT}; border-radius: 10px;
    padding: 0 18px; font-size: {T.snap_pt(10.5):.3f}pt; font-weight: 600; min-width: 26px; min-height: 34px; max-height: 34px; }}
QPushButton#ok:hover {{ background: {T.ACCENT_HOVER}; }}
#stepBtn {{ background: transparent; border: none; border-radius: 6px; font-size: {T.snap_pt(10.5):.3f}pt; }}
#stepper {{ background: {T.CARD}; border: 1px solid {T.BORDER}; border-radius: 8px; }}
#stepBtn:hover {{ background: {T.CARD}; }}
#stepValue {{ color: {T.TEXT}; }}
#stepBtn:disabled {{ color: {T.DIM}; }}
#sliderLabel {{ color: {T.TEXT}; }}
#sliderValue {{ color: {T.TEXT}; }}
"""


def captioned(card, text: str, button: QPushButton, info: QLabel, tip: str = "") -> QWidget:
    """Строка «подпись + состояние мелким шрифтом под ней … кнопка»."""
    row = card.row(text, button, tip=tip)
    button.setObjectName("outline")
    button.setCursor(Qt.PointingHandCursor)
    info.setObjectName("srcCaption")
    info.setFont(T.font(8))
    lb = row.findChild(QLabel, "rowText")
    if lb is not None:
        col = QVBoxLayout()
        col.setSpacing(0)
        lay = row.layout()
        i = lay.indexOf(lb)
        lay.removeWidget(lb)
        col.addWidget(lb)
        col.addWidget(info)
        lay.insertLayout(i, col, 1)
    return row


def build(dlg, *, source_caption: str, source_name: str, refresh_now: QPushButton, change_src: QPushButton,
          reset_pp: QPushButton, tr) -> None:
    """Разложить элементы SettingsDialog: две колонки компактных карточек, внизу — сброс пароля
    и «Отмена» / «OK». Заголовка нет: окно перетаскивается за свободное место."""
    dlg.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
    dlg.setWindowTitle(tr("Настройки"))
    # окно непрозрачное; тень и скруглённые углы — системные (Windows 11, см. winframe)
    outer = QVBoxLayout(dlg)
    outer.setContentsMargins(0, 0, 0, 0)
    frame = DragFrame(dlg)
    frame.setObjectName("setFrame")
    outer.addWidget(frame)
    fv = QVBoxLayout(frame)
    fv.setContentsMargins(0, 4, 0, 10)
    fv.setSpacing(0)

    body = DragFrame(dlg)
    body.setObjectName("setBody")
    grid = QHBoxLayout(body)
    grid.setContentsMargins(10, 4, 10, 4)
    grid.setSpacing(14)
    cols = []
    for _ in range(2):
        v = QVBoxLayout()
        v.setSpacing(0)
        grid.addLayout(v, 1)
        cols.append(v)

    def section(col, text, first=False):
        lb = QLabel(text.upper())
        lb.setObjectName("secTitle")
        lb.setFont(T.font(8.5, QFont.Bold))
        lb.setContentsMargins(4, 0 if first else 10, 0, 4)
        col.addWidget(lb)

    for c in (dlg.refresh, dlg.language, dlg.theme, dlg.buffer, dlg.quality, dlg.fs_hide, dlg.tile_size):
        c.setObjectName("pill")
        c.setSizeAdjustPolicy(c.SizeAdjustPolicy.AdjustToContents)
        c.setCursor(Qt.PointingHandCursor)
    dlg.epg_preset.hide()                    # пресеты плотности — тем же ползунком «Отступ между строками»

    L, R = cols
    # --- источник плейлиста
    section(L, tr("Источник плейлиста"), first=True)
    card = Card()
    src = QWidget()
    src.setObjectName("srcRow")
    sh_ = QHBoxLayout(src)
    sh_.setContentsMargins(12, 6, 10, 6)
    sh_.setSpacing(6)
    tv = QVBoxLayout()
    tv.setSpacing(0)
    from .panels import ElidedLabel
    name = ElidedLabel(source_name or "—")
    name.setObjectName("srcName")
    name.setFont(T.font(10, QFont.Bold))
    name.setToolTip(source_name or "")
    name.setMinimumWidth(min(200, name.fontMetrics().horizontalAdvance(source_name or "—") + 6))
    cap = QLabel(source_caption)
    cap.setObjectName("srcCaption")
    cap.setFont(T.font(8))
    tv.addWidget(name)
    tv.addWidget(cap)
    sh_.addLayout(tv, 1)
    for b, icon in ((refresh_now, "refresh"), (change_src, None)):
        b.setObjectName("outline")
        b.setCursor(Qt.PointingHandCursor)
        if icon:
            b.setIcon(T.icon(icon, T.TEXT, 14))
            b.setIconSize(QSize(14, 14))
        sh_.addWidget(b, 0, Qt.AlignVCenter)
    card.add(src)
    card.row(tr("Обновлять плейлист:"), dlg.refresh)
    L.addWidget(card)

    # --- внешний вид
    section(L, tr("Внешний вид"))
    card = Card()
    card.row(tr("Язык:"), dlg.language)
    card.row(tr("Тема:"), dlg.theme)
    card.row(tr("Фон Windows 11 (Mica)"), dlg.mica, tip=dlg.mica.toolTip())
    card.slider(tr("Прозрачность фона Mica"), dlg.mica_level, dlg.mica_level_value,
                tip=tr("Сколько обоев просвечивает под окном: 0 % — сплошной фон"))
    card.row(tr("Высокий контраст текста"), dlg.high_contrast, tip=dlg.high_contrast.toolTip())
    card.row(tr("Цвет акцента"), dlg.accent, tip=tr("Цвет выделения, ползунков и кнопок"))
    card.slider(tr("Отступ между строками"), dlg.epg_slider, dlg.epg_value)
    card.slider(tr("Плотность каналов"), dlg.chan_slider, dlg.chan_value)
    card.row(tr("Размер плиток"), dlg.tile_size,
             tip=tr("Вид «Плитки» списка каналов: кнопка над списком"))
    L.addWidget(card)

    # --- панели над видео
    section(L, tr("Панели над видео"))
    card = Card()
    card.slider(tr("Прозрачность панели"), dlg.bar_slider, dlg.bar_value,
                tr("Нижняя панель с кнопками — в окне и в полноэкранном режиме"))
    card.slider(tr("Прозрачность ленты"), dlg.strip_slider, dlg.strip_value,
                tr("Лента каналов над панелью управления в полноэкранном режиме"))
    L.addWidget(card)
    L.addStretch(1)

    # --- воспроизведение
    section(R, tr("Воспроизведение"), first=True)
    card = Card()
    card.row(tr("Открывать последний канал"), dlg.startup, tip=dlg.startup.text())
    card.row(tr("Возвращаться к категории"), dlg.restore_group, tip=dlg.restore_group.text())
    card.row(tr("Качество видео (HLS):"), dlg.quality)
    card.row(tr("Буфер сети:"), dlg.buffer, tip=dlg.buffer.toolTip())
    card.row(tr("Выравнивание громкости"), dlg.normalize, tip=dlg.normalize.toolTip())
    card.row(tr("Громкость для каждого канала"), dlg.remember_vol, tip=dlg.remember_vol.toolTip())
    card.row(tr("Пропорции для каждого канала"), dlg.remember_ratio, tip=dlg.remember_ratio.toolTip())
    card.row(tr("Скрывать панель через"), dlg.fs_hide, tip=dlg.fs_hide.toolTip())
    card.row(tr("Не скрывать панель в окне"), dlg.keep_bar, tip=dlg.keep_bar.toolTip())
    captioned(card, tr("Проигрыватель"), dlg.backend, dlg.backend_info, dlg.backend.toolTip())
    dlg.backend.setObjectName("pill")
    captioned(card, tr("Встроенный VLC"), dlg.vlc_btn, dlg.vlc_info,
              tr("Если VLC не установлен в Windows, программа сама скачивает его с videolan.org и обновляет "
                 "раз в неделю; новая версия включается после перезапуска"))
    card.row(tr("Обновления программы"), dlg.check_upd,
             tip=tr("При запуске программа спрашивает GitHub, нет ли новой версии, и предлагает обновиться"))
    R.addWidget(card)

    # --- программа и доступ
    section(R, tr("Программа и доступ"))
    card = Card()
    card.row(tr("Каналы для взрослых (с паролем)"), dlg.adult, tip=dlg.adult.text())
    card.row(tr("Программа назад, дней:"), stepper(dlg.days_back))
    card.row(tr("Программа вперёд, дней:"), stepper(dlg.days_fwd))
    card.row(tr("Главный EPG:"), dlg.epg_primary, tip=dlg.epg_primary.toolTip())
    card.row(tr("Русская программа"), dlg.epg_ru, tip=dlg.epg_ru.text())
    captioned(card, tr("Сторонний EPG"), dlg.ext_btn, dlg.ext_info,
              tr("Запасная программа (XMLTV) для каналов, у которых нет программы в плейлисте"))
    R.addWidget(card)
    R.addStretch(1)

    scroll = QScrollArea()
    scroll.setObjectName("setScroll")
    scroll.setWidget(body)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    scroll.viewport().setAutoFillBackground(False)
    fv.addWidget(scroll, 1)
    dlg._scroll = scroll

    reset_pp.setObjectName("danger")
    reset_pp.setCursor(Qt.PointingHandCursor)
    rp = QHBoxLayout()
    rp.setContentsMargins(10, 10, 10, 0)
    rp.addWidget(reset_pp)
    fv.addLayout(rp)

    foot = QHBoxLayout()
    foot.setContentsMargins(10, 12, 10, 0)
    foot.setSpacing(8)
    foot.addStretch(1)
    cancel = QPushButton(tr("Отмена"))
    cancel.setObjectName("cancel")
    cancel.clicked.connect(dlg.reject)
    ok = QPushButton("OK")
    ok.setObjectName("ok")
    ok.setDefault(True)
    ok.clicked.connect(dlg._save)
    for b in (cancel, ok):
        b.setCursor(Qt.PointingHandCursor)
        foot.addWidget(b)
    fv.addLayout(foot)
    dlg.setStyleSheet(style())

    screen = (dlg.parent().screen() if dlg.parent() is not None else None) or dlg.screen()
    avail = screen.availableGeometry() if screen else None
    body.adjustSize()
    hint = body.sizeHint()
    want_w = max(810, hint.width() + 4)
    want_h = fv.contentsMargins().top() + fv.contentsMargins().bottom() + hint.height() \
        + rp.contentsMargins().top() + reset_pp.sizeHint().height() + foot.contentsMargins().top() + 34 + 4
    if avail is not None:
        want_w = min(want_w, int(avail.width() * 0.95))
        want_h = min(want_h, int(avail.height() * 0.92))
    dlg.resize(want_w, want_h)
