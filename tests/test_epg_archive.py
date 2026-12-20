"""Сторонний EPG: из нескольких источников канал берёт тот, где архив длиннее (поровну — что выше);
счётчики «программа взята для каналов» по источникам. Запуск: python tests/test_epg_archive.py"""
import datetime as dt
import os, sys, tempfile
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"]
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from types import SimpleNamespace

from bestiptv.extepg import ExternalEpg, key_of, new_source
from bestiptv.storage import Settings

now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
tmp = tempfile.mkdtemp()


def xml(path, chans):
    """chans: [(id, name, часов назад)] — передачи по часу от «сейчас − N ч» до «сейчас + 6 ч»."""
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<tv>']
    for cid, name, _ in chans:
        out.append(f'<channel id="{cid}"><display-name>{name}</display-name></channel>')
    for cid, name, back in chans:
        for h in range(-back, 6):
            a, b = now + dt.timedelta(hours=h), now + dt.timedelta(hours=h + 1)
            out.append(f'<programme start="{a:%Y%m%d%H%M%S} +0000" stop="{b:%Y%m%d%H%M%S} +0000" '
                       f'channel="{cid}"><title>{path[-5]} {name}</title></programme>')
    out.append("</tv>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    return path


a = xml(os.path.join(tmp, "a.xml"), [("1", "Первый", 6), ("2", "Второй", 24), ("3", "Третий", 10)])
b = xml(os.path.join(tmp, "b.xml"), [("1", "Первый", 24), ("2", "Второй", 24), ("3", "Третий", 10, ), ("4", "Четвёртый", 3)])
st = Settings()
sa, sb = new_source("file", a), new_source("file", b)
st["ext_epg"] = [sa, sb]
ext = ExternalEpg(st)
chs = [SimpleNamespace(name=n, epg_id=e) for n, e in
       (("Первый", 101), ("Второй", 102), ("Третий", 0), ("Четвёртый", 0), ("Пятый", 0))]
ext.assign(chs)
ext.load(back=2, fwd=2)
m = {k: v[0] for k, v in ext.match.items()}
assert m[key_of("Первый")] == sb["id"], m                 # в «b» архив длиннее (24 ч против 6 ч)
assert m[key_of("Второй")] == sa["id"]                    # поровну — источник выше
assert m[key_of("Третий")] == sa["id"]
assert m[key_of("Четвёртый")] == sb["id"]                 # есть только в «b»
assert ext.status[sa["id"]]["matched"] == 3 and ext.status[sb["id"]]["matched"] == 4
progs = ext.get(101, 2, 2)
assert progs and progs[0].title.startswith("b ") and all(p.ext for p in progs)
# счётчики: «Третий», «Четвёртый» — без EPG в плейлисте (взяты сразу); «Первый»/«Второй» — только когда
# сторонняя программа действительно показана вместо программы плейлиста
t = ext.taken()
assert t == {sa["id"]: 1, sb["id"]: 1}, t
ext.used.add(101)
ext.used.add(102)
t = ext.taken()
assert t == {sa["id"]: 2, sb["id"]: 2}, t
# ручное сопоставление — только из своего источника, даже если в другом архив длиннее
st["ext_epg_map"] = {key_of("Первый"): f"{sa['id']}|1"}
ext.load(back=2, fwd=2)
assert ext.match[key_of("Первый")][:1] == (sa["id"],) and ext.match[key_of("Первый")][2] == "manual"
print("EPG ARCHIVE OK")
