"""Порядок каналов и категорий: сортировки, ручной порядок, перемещение выбранных.

Без Qt — чистые функции (их проверяет tests/test_sorting.py); окно берёт отсюда списки
и подписи, а выбранный порядок хранит в настройках:
- chan_sort / cat_sort — выбранная сортировка (ключи из CHANNEL_SORTS / CATEGORY_SORTS);
- chan_order — ручной порядок каналов: {категория: [uid, …]} («Избранное» — сам список favorites);
- cat_order — ручной порядок категорий (в том числе «Избранное»), cat_hidden — скрытые категории;
- watch_counts — сколько раз включали канал, cat_recent — когда открывали категорию."""
from __future__ import annotations

from .i18n import tr

# (ключ, подпись) — подписи переводятся при показе: tr(label)
CHANNEL_SORTS = (
    ("site", "Как в плейлисте"),
    ("az", "По названию: А → Я"),
    ("za", "По названию: Я → А"),
    ("manual", "Свой порядок (вручную)"),
    ("recent", "Недавно смотрели — сверху"),
    ("often", "Часто смотрите — сверху"),
    ("fav", "Избранные — сверху"),
    ("archive", "С архивом — сверху"),
    ("number", "По номеру канала из плейлиста"),
)
CATEGORY_SORTS = (
    ("site", "Как в плейлисте"),
    ("az", "По названию: А → Я"),
    ("za", "По названию: Я → А"),
    ("manual", "Свой порядок (вручную)"),
    ("count", "По числу каналов"),
    ("recent", "Недавно открытые — сначала"),
)
CHANNEL_SORT_KEYS = tuple(k for k, _ in CHANNEL_SORTS)
CATEGORY_SORT_KEYS = tuple(k for k, _ in CATEGORY_SORTS)
MOVES = ("up", "down", "top", "bottom")
ORDER_LIMIT = 5000              # uid в ручном порядке одной категории — не больше
SCOPES_LIMIT = 300              # категорий с ручным порядком — не больше
WATCH_LIMIT = 3000              # каналов в счётчике просмотров — не больше


def _name_key(name: str) -> tuple:
    """Сравнение названий без регистра; «Ё» как «Е»; цифры — как числа (2 раньше 10)."""
    import re
    s = (name or "").strip().casefold().replace("ё", "е")
    return tuple((0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.findall(r"\d+|\D+", s))


def channel_number(c, site_pos: int) -> int:
    """Номер канала из плейлиста (tvg-chno / номер в источнике); нет — место в плейлисте."""
    n = getattr(c, "number", 0) or 0
    return n if n > 0 else site_pos + 1


def manual_order(items: list, order: list, key=lambda c: c.uid) -> list:
    """Ручной порядок: сначала те, что есть в order (в его порядке), остальные — после, как были."""
    pos = {u: i for i, u in enumerate(order)}
    known = sorted((c for c in items if key(c) in pos), key=lambda c: pos[key(c)])
    return known + [c for c in items if key(c) not in pos]


def sort_channels(channels: list, mode: str, *, order: list | None = None, favorites=(), history=(),
                  counts: dict | None = None) -> list:
    """Каналы категории (в порядке плейлиста) → в выбранном порядке. Сортировка устойчивая:
    при равенстве остаётся порядок плейлиста."""
    chs = list(channels)
    site = {id(c): i for i, c in enumerate(chs)}
    if mode == "az":
        return sorted(chs, key=lambda c: _name_key(c.name))
    if mode == "za":
        return sorted(chs, key=lambda c: _name_key(c.name), reverse=True)
    if mode == "manual":
        return manual_order(chs, order or [])
    if mode == "recent":
        pos = {u: i for i, u in enumerate(history)}
        return sorted(chs, key=lambda c: pos.get(c.uid, len(pos)))
    if mode == "often":
        counts = counts or {}
        return sorted(chs, key=lambda c: -int(counts.get(c.uid, 0)))
    if mode == "fav":
        favs = set(favorites)
        return sorted(chs, key=lambda c: c.uid not in favs)
    if mode == "archive":
        return sorted(chs, key=lambda c: not getattr(c, "have_archive", False))
    if mode == "number":
        return sorted(chs, key=lambda c: channel_number(c, site[id(c)]))
    return chs


def sort_categories(groups: list[tuple[str, str, int]], mode: str, *, order: list | None = None,
                    recent: dict | None = None, pinned: tuple = ()) -> list[tuple[str, str, int]]:
    """groups — [(id, название, число каналов)] в порядке плейлиста. pinned — id, которые при
    автоматических сортировках стоят первыми («Избранное»); в ручном порядке они где угодно."""
    gs = list(groups)
    if mode == "manual":
        # «Избранное», которого ещё нет в своём порядке (его не двигали), — первым
        order = list(order or [])
        order = [p for p in pinned if p not in order] + order
        return manual_order(gs, order, key=lambda g: g[0])
    head = [g for p in pinned for g in gs if g[0] == p]
    rest = [g for g in gs if g[0] not in pinned]
    if mode == "az":
        rest.sort(key=lambda g: _name_key(g[1]))
    elif mode == "za":
        rest.sort(key=lambda g: _name_key(g[1]), reverse=True)
    elif mode == "count":
        rest.sort(key=lambda g: -g[2])
    elif mode == "recent":
        recent = recent or {}
        rest.sort(key=lambda g: -float(recent.get(g[0], 0)))
    return head + rest


def move(seq: list, selected, where: str) -> list:
    """Переместить выбранные элементы (сохраняя их взаимный порядок): up/down — на одну позицию,
    top/bottom — в начало/конец. Возвращает новый список."""
    sel = set(selected)
    items = list(seq)
    if not sel or where not in MOVES:
        return items
    if where == "top":
        return [x for x in items if x in sel] + [x for x in items if x not in sel]
    if where == "bottom":
        return [x for x in items if x not in sel] + [x for x in items if x in sel]
    if where == "up":
        for i in range(1, len(items)):
            if items[i] in sel and items[i - 1] not in sel:
                items[i - 1], items[i] = items[i], items[i - 1]
        return items
    for i in range(len(items) - 2, -1, -1):           # down
        if items[i] in sel and items[i + 1] not in sel:
            items[i], items[i + 1] = items[i + 1], items[i]
    return items


def merge_order(saved: list, shown: list) -> list:
    """Сохранить новый порядок видимых (shown), не теряя из saved тех, кого сейчас не видно
    (другой плейлист, поиск): невидимые остаются после видимых."""
    vis = set(shown)
    return (list(shown) + [u for u in saved if u not in vis])[:ORDER_LIMIT]


def clean_settings(data: dict) -> None:
    """Проверка значений из файла настроек (Settings.load)."""
    if data.get("chan_sort") not in CHANNEL_SORT_KEYS:
        data["chan_sort"] = "site"
    if data.get("cat_sort") not in CATEGORY_SORT_KEYS:
        data["cat_sort"] = "site"
    co = data.get("chan_order")
    data["chan_order"] = {
        k: [u for u in v if isinstance(u, str) and len(u) < 300][:ORDER_LIMIT]
        for k, v in list(co.items())[-SCOPES_LIMIT:]
        if isinstance(k, str) and len(k) < 300 and isinstance(v, list)} if isinstance(co, dict) else {}
    for k in ("cat_order", "cat_hidden"):
        v = data.get(k)
        data[k] = [x for x in v if isinstance(x, str) and len(x) < 300][:2000] if isinstance(v, list) else []
    wc = data.get("watch_counts")
    data["watch_counts"] = {
        k: v for k, v in list(wc.items())[-WATCH_LIMIT:]
        if isinstance(k, str) and len(k) < 300 and isinstance(v, int) and not isinstance(v, bool) and v > 0
    } if isinstance(wc, dict) else {}
    cr = data.get("cat_recent")
    data["cat_recent"] = {
        k: v for k, v in list(cr.items())[-2000:]
        if isinstance(k, str) and len(k) < 300 and isinstance(v, (int, float)) and not isinstance(v, bool)
    } if isinstance(cr, dict) else {}


def count_watch(data: dict, uid: str) -> None:
    """Канал включили: +1 к счётчику (для «Часто смотрите»)."""
    wc = data.setdefault("watch_counts", {})
    n = int(wc.pop(uid, 0)) + 1
    wc[uid] = n                                       # последний включённый — в конце (вытесняются старые)
    while len(wc) > WATCH_LIMIT:
        wc.pop(next(iter(wc)))


def label(sorts, key: str) -> str:
    return tr(dict(sorts).get(key, sorts[0][1]))
