"""Плотность списков: высота строки = минимальная высота содержимого + «расстояние между строками».

Всё в логических пикселях Qt: при масштабе Windows 125 % строка «Обычно» (32) занимает 40 физических.
Одно управляемое значение на список — никаких отступов поверх отступов.
"""
from __future__ import annotations

SPACING_MIN, SPACING_MAX = 0, 24

# Программа (EPG). Содержимое строки — 24 px: одна строка текста + место под прогресс текущей передачи.
EPG_CONTENT = 24
EPG_PRESETS = (("compact", "Компактно", 2),       # строка 26 px  (≈32 физ. при 125 %)
               ("normal", "Обычно", 8),           # строка 32 px  (≈40 физ.) — по умолчанию
               ("spacious", "Просторно", 24))     # строка 48 px  (≈60 физ.) — как было до 1.1.2
EPG_DEFAULT = 8

# Каналы (современное оформление). Содержимое — 48 px: логотип 40 px, две строки текста, прогресс.
CHANNEL_CONTENT = 48
CHANNEL_DEFAULT = 16                              # строка 64 px — как было


def clamp(v) -> int:
    try:
        v = int(v)
    except (TypeError, ValueError):
        return EPG_DEFAULT
    return max(SPACING_MIN, min(SPACING_MAX, v))


def epg_row(spacing) -> int:
    return EPG_CONTENT + clamp(spacing)


def channel_row(spacing) -> int:
    return CHANNEL_CONTENT + clamp(spacing)


def preset_of(spacing) -> str:
    """Ключ пресета для значения ползунка или "custom"."""
    v = clamp(spacing)
    return next((k for k, _, s in EPG_PRESETS if s == v), "custom")
