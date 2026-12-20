"""Тестовый источник плейлиста без сети: тот же интерфейс, что у LocalProvider (плейлисты, каналы,
программа). Данные — в PLAYLISTS / GROUPS / CHANNELS и функции epg(); тест может их поменять
до создания окна (например, латинские названия для проверки переводов)."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bestiptv.local import LocalProvider  # noqa: E402
from bestiptv.m3u import M3UChannel  # noqa: E402
from bestiptv.models import Playlist, Program  # noqa: E402

PLAYLISTS = [{"id": 101, "name": "Мой IPTV", "have_archive": True}, {"id": 102, "name": "Резерв", "have_archive": False}]
GROUPS = [{"id": 1, "name": "news", "title": "Новости"}, {"id": 2, "name": "kids", "title": "Детские"},
          {"id": 3, "name": "adult", "title": "Для взрослых"}]
TEST = "https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8"
CHANNELS = {
    101: [{"id": i, "name": n, "group_id": g, "epg_id": e, "href": f"{TEST}?ch={i}", "pict": "", "adult": a}
          for i, (n, g, e, a) in enumerate([("Первый", 1, 11, False), ("Россия 24", 1, 12, False),
                                            ("Карусель", 2, 13, False), ("Ночной", 3, 0, True)], 1)],
    102: [{"id": 9, "name": "Резервный", "group_id": 1, "epg_id": 0, "href": TEST, "pict": "", "adult": False}],
}


def epg(epg_id, fwd, back):
    """Передачи по часу: от «сейчас − back дней» до «сейчас + fwd дней»."""
    now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    t = now - dt.timedelta(days=back)
    out = []
    while t < now + dt.timedelta(days=fwd):
        e = t + dt.timedelta(minutes=60)
        out.append({"title": f"Передача {epg_id}-{t:%H}", "desc": "Описание передачи", "start": t, "stop": e})
        t = e
    return out


class FakeSource(LocalProvider):
    """Источник с данными из этого модуля (вместо файла или ссылки M3U)."""

    def __init__(self, settings=None):
        super().__init__(settings)
        self.current_id = PLAYLISTS[0]["id"]

    # --- источники
    def sources(self):
        return [{"id": p["id"], "name": p["name"], "kind": "url", "location": f"http://example.invalid/{p['id']}.m3u",
                 "archive": p.get("have_archive", False)} for p in PLAYLISTS]

    def source(self, sid):
        return next((x for x in self.sources() if x["id"] == sid), None)

    def title(self):
        src = self.current_source()
        return src["name"] if src else "M3U"

    # --- данные
    def get_playlists(self):
        return [Playlist(id=p["id"], name=p["name"], have_archive=p.get("have_archive", False)) for p in PLAYLISTS]

    def get_groups(self):
        return []

    def get_channels(self, pl, force=None):
        if force is None:
            self.take_refresh()
        titles = {g["id"]: g["title"] for g in GROUPS}
        self.current_id = pl.id
        out = []
        for d in CHANNELS.get(pl.id, []):
            out.append(M3UChannel(id=d["id"], name=d["name"], href=d["href"], group_id=d["group_id"],
                                  epg_id=d["epg_id"], pict=d.get("pict", ""), adult=d.get("adult", False),
                                  playlist_id=pl.id, have_archive=pl.have_archive,
                                  group_title=titles.get(d["group_id"], ""),
                                  catchup="shift" if pl.have_archive else ""))
        self.loaded_meta[pl.id] = {"channels": len(out), "archive": pl.have_archive}
        return out

    def get_epg(self, epg_id, fwd, back):
        if not epg_id:
            return []
        return [Program(title=p["title"], desc=p["desc"], start=p["start"], stop=p["stop"])
                for p in epg(epg_id, fwd, back)]
