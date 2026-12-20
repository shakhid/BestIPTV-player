"""Языки интерфейса: русский (исходные строки), английский, французский, немецкий, нидерландский,
испанский, украинский.

Строки в коде пишутся по-русски и оборачиваются в tr(); переводы — в translations.py,
ключ — русская строка. Чего нет в таблице, показывается по-русски (и ловится тестом)."""
from __future__ import annotations

from .translations import PLURALS, TABLE

SUPPORTED = ("ru", "en", "fr", "de", "nl", "es", "uk")
NAMES = {"ru": "Русский", "en": "English", "fr": "Français", "de": "Deutsch", "nl": "Nederlands",
         "es": "Español", "uk": "Українська"}
FALLBACK = "en"           # язык системы не из списка

_lang = "ru"


def _windows_ui_languages() -> list[str]:
    """Windows: язык интерфейса пользователя (GetUserDefaultUILanguage — тот, на котором сейчас
    показывается Windows), затем языки из «Предпочитаемых языков» по порядку."""
    import sys
    if not sys.platform.startswith("win"):
        return []
    out: list[str] = []
    try:
        import ctypes
        k = ctypes.windll.kernel32
        buf = ctypes.create_unicode_buffer(85)
        if k.LCIDToLocaleName(k.GetUserDefaultUILanguage(), buf, 85, 0):
            out.append(buf.value)
        num, size = ctypes.c_ulong(0), ctypes.c_ulong(0)
        if k.GetUserPreferredUILanguages(0x8, ctypes.byref(num), None, ctypes.byref(size)) and size.value:
            lst = ctypes.create_unicode_buffer(size.value)
            if k.GetUserPreferredUILanguages(0x8, ctypes.byref(num), lst, ctypes.byref(size)):
                out += [x for x in ctypes.wstring_at(ctypes.addressof(lst), size.value).split("\0") if x]
    except Exception:
        pass
    return out


def system_languages() -> list[str]:
    """Откуда берётся «Как в системе»: язык интерфейса Windows, предпочитаемые языки, затем то,
    что сообщает Qt (на других системах — только Qt)."""
    from PySide6.QtCore import QLocale
    return _windows_ui_languages() + list(QLocale.system().uiLanguages() or [QLocale.system().name()])


def system_language() -> str:
    for name in system_languages():
        code = name.replace("_", "-").split("-")[0].lower()
        if code in SUPPORTED:
            return code
    return FALLBACK


def resolve(setting: str) -> str:
    """Значение настройки language → код языка (system → язык Windows, если он поддерживается)."""
    return setting if setting in SUPPORTED else system_language()


def set_language(code: str) -> None:
    global _lang
    _lang = code if code in SUPPORTED else FALLBACK


def current() -> str:
    return _lang


def tr(text: str, **kw) -> str:
    if _lang != "ru":
        text = TABLE.get(text, {}).get(_lang, text)
    return text.format(**kw) if kw else text


def ntr(n: int, key: str) -> str:
    """«3 канала» на текущем языке. key — ключ в PLURALS (русские формы one/few/many)."""
    forms = PLURALS[key][_lang]
    if _lang in ("ru", "uk"):
        n10, n100 = n % 10, n % 100
        if n10 == 1 and n100 != 11:
            form = forms[0]
        elif 2 <= n10 <= 4 and not 12 <= n100 <= 14:
            form = forms[1]
        else:
            form = forms[2]
    elif _lang == "fr":
        form = forms[0] if n in (0, 1) else forms[1]
    else:
        form = forms[0] if n == 1 else forms[1]
    return f"{n} {form}"


def qt_locale():
    from PySide6.QtCore import QLocale
    return QLocale({"ru": QLocale.Russian, "en": QLocale.English, "fr": QLocale.French,
                    "de": QLocale.German, "nl": QLocale.Dutch, "es": QLocale.Spanish,
                    "uk": QLocale.Ukrainian}[_lang])


def weekday_short(d) -> str:
    """«ПН», «MON», «LUN»… для кнопок дней."""
    from PySide6.QtCore import QLocale
    name = qt_locale().dayName(d.isoweekday(), QLocale.ShortFormat)
    return name.rstrip(".").upper()[:3]


def day_title(d) -> str:
    """Заголовок дня в программе: «Пн, 5 января», «Mon 5 January», «Mo., 5. Januar»…"""
    from PySide6.QtCore import QDate
    fmt = {"ru": "ddd, d MMMM", "en": "ddd d MMMM", "fr": "ddd d MMMM", "de": "ddd, d. MMMM",
           "nl": "ddd d MMMM", "es": "ddd, d MMMM", "uk": "ddd, d MMMM"}[_lang]
    s = qt_locale().toString(QDate(d.year, d.month, d.day), fmt)
    return s[:1].upper() + s[1:]


def install_qt_translator(app) -> None:
    """Стандартные кнопки и диалоги Qt (Да/Нет, Отмена, контекстное меню полей) на том же языке."""
    from PySide6.QtCore import QLibraryInfo, QLocale, QTranslator
    old = getattr(app, "_bi_translator", None)
    if old is not None:
        app.removeTranslator(old)
    t = QTranslator(app)
    if t.load(f"qtbase_{_lang}", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
        app.installTranslator(t)
        app._bi_translator = t
    QLocale.setDefault(qt_locale())
