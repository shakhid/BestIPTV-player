"""default_epg.txt из установщика: ссылки добавляются в сторонний EPG один раз на установку."""
import os, sys, tempfile, time
from pathlib import Path
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bestiptv.storage import Settings
from bestiptv.extepg import seed_defaults

d = Path(tempfile.mkdtemp())
s = Settings()
assert seed_defaults(s, d) == 0                                   # файла нет — ничего
f = d / "default_epg.txt"
f.write_text("# комментарий\r\nhttp://epg.one/epg2.xml.gz\r\nhttps://iptvx.one/EPG\r\nftp://bad\r\n", "utf-8")
assert seed_defaults(s, d) == 2
assert [x["location"] for x in s["ext_epg"]] == ["http://epg.one/epg2.xml.gz", "https://iptvx.one/EPG"]
assert all(x["kind"] == "url" for x in s["ext_epg"])
assert seed_defaults(s, d) == 0                                   # повторный запуск — не дублирует
s["ext_epg"] = []                                                 # пользователь удалил — не возвращаем
assert seed_defaults(s, d) == 0 and s["ext_epg"] == []
time.sleep(0.01); f.write_text(f.read_text("utf-8"), "utf-8")     # новая установка с галочкой
os.utime(f, ns=(time.time_ns() + 10**9, time.time_ns() + 10**9))
s["ext_epg"] = [{"id": "x1", "kind": "url", "location": "https://iptvx.one/EPG/"}]
assert seed_defaults(s, d) == 1 and len(s["ext_epg"]) == 2        # уже имеющаяся ссылка не дублируется
s2 = Settings()                                                   # сохранилось и проходит проверку
assert len(s2["ext_epg"]) == 2 and s2["ext_epg_stamp"] > 0
# «off <ссылка>» — добавляется выключенной
from bestiptv.extepg import EXTRA_OFF, seed_extras
s3 = Settings(); s3["ext_epg"] = []; s3["ext_epg_stamp"] = 0
f.write_text("http://epg.one/epg2.xml.gz\r\noff http://epg.it999.ru/edem.xml.gz\r\n", "utf-8")
os.utime(f, ns=(time.time_ns() + 2 * 10**9, time.time_ns() + 2 * 10**9))
assert seed_defaults(s3, d) == 2
assert [bool(x.get("off")) for x in s3["ext_epg"]] == [False, True]
# дополнительные источники: старой установке — один раз, выключенными, в конец; удалённые не возвращаются
s4 = Settings(); s4["ext_epg"] = [{"id": "x1", "kind": "url", "location": "http://epg.one/epg2.xml.gz"}]
s4["ext_epg_offered"] = []
assert seed_extras(s4) == 2
assert [x["location"] for x in s4["ext_epg"]] == ["http://epg.one/epg2.xml.gz"] + list(EXTRA_OFF)
assert all(x.get("off") for x in s4["ext_epg"][1:]) and not s4["ext_epg"][0].get("off")
assert seed_extras(s4) == 0
s4["ext_epg"] = s4["ext_epg"][:1]
assert seed_extras(s4) == 0 and len(s4["ext_epg"]) == 1
s5 = Settings()
assert s5["ext_epg_offered"] == list(EXTRA_OFF)                    # сохранилось
# убранный источник (it999 ru2): удаляется у старой установки один раз; добавленный потом вручную остаётся
from bestiptv.extepg import RETIRED, drop_retired
old = {"id": "r2", "kind": "url", "location": RETIRED[0]}
s6 = Settings()
s6["ext_epg"] = [{"id": "x1", "kind": "url", "location": "http://epg.one/epg2.xml.gz"}, dict(old, off=True)]
s6["ext_epg_offered"] = [EXTRA_OFF[0], RETIRED[0], EXTRA_OFF[1]]
s6["ext_epg_map"] = {"a": "r2|1", "b": "x1|2", "c": ""}
assert drop_retired(s6) == 1 and [x["id"] for x in s6["ext_epg"]] == ["x1"]
assert s6["ext_epg_map"] == {"b": "x1|2", "c": ""}
assert seed_extras(s6) == 0                                       # остальные заново не предлагаются
s6["ext_epg"] = s6["ext_epg"] + [old]
assert drop_retired(s6) == 0 and len(s6["ext_epg"]) == 2
assert RETIRED[0] not in Settings()["ext_epg_offered"]            # сохранилось
print("test_epg_defaults OK")
