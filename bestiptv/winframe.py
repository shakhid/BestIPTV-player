"""Родная рамка Windows для окон без системного заголовка (меню аккаунта, окно настроек).

Окна непрозрачные, тень и скругление углов рисует сама Windows (DWM), как у системных окон
и меню Windows 11; в Windows 10 — системная тень и прямые углы.

- Диалог: окну без заголовка возвращаются стили WS_CAPTION | WS_THICKFRAME (без них DWM не
  рисует тень), а неклиентская область убирается обработкой WM_NCCALCSIZE — внешне окно
  остаётся без системного заголовка; WM_NCHITTEST → HTCLIENT (размер мышью не меняется).
- Меню (Qt.Popup): Qt и так создаёт его с системной тенью (класс окна с CS_DROPSHADOW),
  DWM добавляет скругление как у меню Windows 11.
- Главное окно: те же стили плюс WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX — без них Windows
  не сворачивает окно щелчком по значку на панели задач и не показывает анимацию сворачивания и
  разворачивания (анимации — только у окон с WS_CAPTION). Разворачивание из программы — через
  strip_caption(): с WS_CAPTION окно без рамки Qt развернуть не может. Развёрнутое окно ограничивается рабочей областью монитора (без «вылезания» рамки
  за края экрана и под панель задач).

На других системах функции ничего не делают."""
from __future__ import annotations

import sys

IS_WINDOWS = sys.platform.startswith("win")

WM_NCCALCSIZE = 0x0083
WM_NCHITTEST = 0x0084
HTCLIENT = 1
GWL_STYLE = -16
WS_CAPTION = 0x00C00000
WS_THICKFRAME = 0x00040000
WS_SYSMENU = 0x00080000
WS_MINIMIZEBOX = 0x00020000
WS_MAXIMIZEBOX = 0x00010000
MAIN_STYLES = WS_CAPTION | WS_THICKFRAME | WS_SYSMENU | WS_MINIMIZEBOX | WS_MAXIMIZEBOX
SWP_FLAGS = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020     # NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWCP_ROUND = 2
DWMWCP_ROUNDSMALL = 3

_hwnds: set[int] = set()
_main_hwnds: set[int] = set()
_filter = None


def _install_filter() -> None:
    global _filter
    if _filter is not None:
        return
    from ctypes import wintypes
    from PySide6.QtCore import QAbstractNativeEventFilter, QCoreApplication

    class _Filter(QAbstractNativeEventFilter):
        def nativeEventFilter(self, etype, message):
            try:
                if not _hwnds or bytes(etype) != b"windows_generic_MSG":
                    return False, 0
                msg = wintypes.MSG.from_address(int(message))
                if (msg.hWnd or 0) not in _hwnds:
                    return False, 0
                if msg.message == WM_NCCALCSIZE and msg.wParam:
                    if msg.hWnd in _main_hwnds:
                        _fit_maximized(msg.hWnd, msg.lParam)
                    return True, 0                      # клиентская область = всё окно
                if msg.message == WM_NCHITTEST:
                    return True, HTCLIENT
            except Exception:
                pass
            return False, 0

    _filter = _Filter()
    QCoreApplication.instance().installNativeEventFilter(_filter)


def _fit_maximized(hwnd: int, lparam: int) -> None:
    """Развёрнутое окно со стилем WS_THICKFRAME Windows делает больше экрана на ширину рамки —
    клиентскую область обрезаем по рабочей области монитора."""
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    if not user32.IsZoomed(ctypes.c_void_p(hwnd)):
        return

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT), ("rcWork", wintypes.RECT),
                    ("dwFlags", wintypes.DWORD)]

    user32.MonitorFromWindow.restype = ctypes.c_void_p
    mon = user32.MonitorFromWindow(ctypes.c_void_p(hwnd), 2)        # MONITOR_DEFAULTTONEAREST
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    if not mon or not user32.GetMonitorInfoW(ctypes.c_void_p(mon), ctypes.byref(mi)):
        return
    r = wintypes.RECT.from_address(lparam)                          # NCCALCSIZE_PARAMS.rgrc[0]
    w = mi.rcWork
    r.left, r.top = max(r.left, w.left), max(r.top, w.top)
    r.right, r.bottom = min(r.right, w.right), min(r.bottom, w.bottom)


def _colorref(color: str) -> int:
    c = color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return r | (g << 8) | (b << 16)


def _dwm_attr(hwnd: int, attr: int, value: int) -> bool:
    import ctypes
    v = ctypes.c_int(value)
    try:
        return ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), attr, ctypes.byref(v), 4) == 0
    except Exception:
        return False


def apply(widget, kind: str = "dialog", border: str | None = None) -> bool:
    """Системная тень и скругление для окна widget. kind: "dialog" | "popup" | "main".
    border — цвет тонкой рамки Windows 11 (#rrggbb), по умолчанию системный."""
    if not IS_WINDOWS:
        return False
    try:
        import ctypes
        hwnd = int(widget.winId())
        user32 = ctypes.windll.user32
        if kind in ("dialog", "main"):
            _install_filter()
            get = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
            put = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
            get.restype = ctypes.c_ssize_t
            get.argtypes = (ctypes.c_void_p, ctypes.c_int)
            put.restype = ctypes.c_ssize_t
            put.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t)
            style = get(hwnd, GWL_STYLE)
            want = style | (MAIN_STYLES if kind == "main" else WS_CAPTION | WS_THICKFRAME)
            _hwnds.add(hwnd)
            if kind == "main":
                _main_hwnds.add(hwnd)
            if want != style:
                put(hwnd, GWL_STYLE, want)
                user32.SetWindowPos(ctypes.c_void_p(hwnd), None, 0, 0, 0, 0, SWP_FLAGS)
            class MARGINS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_int), ("r", ctypes.c_int), ("t", ctypes.c_int), ("b", ctypes.c_int)]
            try:        # 1 px «стекла» по краю — DWM рисует тень окна без системной рамки
                ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(ctypes.c_void_p(hwnd),
                                                                   ctypes.byref(MARGINS(1, 1, 1, 1)))
            except Exception:
                pass
            _dwm_attr(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND)
        else:
            _dwm_attr(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUNDSMALL)
        if border:
            _dwm_attr(hwnd, DWMWA_BORDER_COLOR, _colorref(border))
        return True
    except Exception:
        return False


DWMWA_COLOR_NONE = 0xFFFFFFFE
DWMWCP_DONOTROUND = 1


def fullscreen_frame(widget) -> None:
    """Полный экран: никакой рамки DWM — ни тонкой линии Windows 11 (на ноутбуке с масштабом 125–150 %
    она выглядела белой полоской по краям), ни скругления углов, ни «стекла» по краю."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes
        hwnd = int(widget.winId())
        _dwm_attr(hwnd, DWMWA_BORDER_COLOR, DWMWA_COLOR_NONE)
        _dwm_attr(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_DONOTROUND)

        class MARGINS(ctypes.Structure):
            _fields_ = [("l", ctypes.c_int), ("r", ctypes.c_int), ("t", ctypes.c_int), ("b", ctypes.c_int)]
        ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(ctypes.c_void_p(hwnd), ctypes.byref(MARGINS(0, 0, 0, 0)))
    except Exception:
        pass


def strip_caption(widget) -> None:
    """Перед разворачиванием из Qt (showMaximized) снять WS_CAPTION | WS_THICKFRAME: с ними окно без
    системной рамки Qt не разворачивает. После — apply(widget, "main") возвращает стили."""
    if not IS_WINDOWS:
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        get = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
        put = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        get.restype = ctypes.c_ssize_t
        get.argtypes = (ctypes.c_void_p, ctypes.c_int)
        put.restype = ctypes.c_ssize_t
        put.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t)
        hwnd = int(widget.winId())
        style = get(hwnd, GWL_STYLE)
        want = style & ~(WS_CAPTION | WS_THICKFRAME)
        if want != style:
            put(hwnd, GWL_STYLE, want)
            user32.SetWindowPos(ctypes.c_void_p(hwnd), None, 0, 0, 0, 0, SWP_FLAGS)
    except Exception:
        pass


def forget(widget) -> None:
    """Окно закрыто/удалено — больше не перехватывать его сообщения."""
    try:
        h = int(widget.winId())
        _hwnds.discard(h)
        _main_hwnds.discard(h)
    except Exception:
        pass



def no_round(widget) -> None:
    """Windows 11: без скругления и рамки DWM (для панелей над видео — у них свой фон)."""
    if not IS_WINDOWS:
        return
    try:
        hwnd = int(widget.winId())
        _dwm_attr(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_DONOTROUND)
        _dwm_attr(hwnd, DWMWA_BORDER_COLOR, DWMWA_COLOR_NONE)
    except Exception:
        pass
