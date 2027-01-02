"""What an AI agent can look up, play and change (agent_tools.py), without a server and without a page."""
import json
import threading
import time
from datetime import datetime

import pytest

import agent_tools
import people
from agents import Trouble
from catalogue import Catalogue
from homes import album
from sung import Sung
from test_catalogue import write

NOW = datetime(2026, 12, 24, 18).timestamp()
DAY = 86400


def songs(title, year, by, names, **more):
    a = album(title, year, songs=len(names), by=by)
    for s, t in zip(a["s"], names):
        s.update(t=t, a=["S. P. Balasubrahmanyam"], g=["Soundtrack"], **more)
    return a


def films():
    roja = songs("Roja", "1992", "A. R. Rahman", ["Kaadhal Rojaave", "Chinna Chinna Aasai"])
    roja["s"][1].update(a=["Minmini"], l=["Vairamuthu"], ly=1, m=900)
    return [songs("Mouna Ragam", "1986", "Ilaiyaraaja", ["Nilaave Vaa", "Mandram Vandha"]), songs("Nayakan", "1987", "Ilaiyaraaja", ["Thenpandi Cheemayile"]),
            songs("Thalapathi", "1991", "Ilaiyaraaja", ["Rakkamma"]), roja, songs("Minnale", "2001", "Harris Jayaraj", ["Vaseegara"]),
            {**songs("Dil", "2020", "Anand", ["Dil Hai"]), "p": "Hindi/Dil"}]


LYRICS = {"Tamil/Roja#2": "[00:10.00]Sinna sinna aasai\n[00:14.50]Siragadikka aasai"}
INFO = {"films": {"1": {"t": "Roja", "y": 1992, "r": "1992-08-15", "d": ["Mani Ratnam"], "k": ["Arvind Swamy"], "p": ["Balachander"], "n": "A note."}}, "songs": {"Tamil/Roja#1": ["1"], "Tamil/Roja#2": ["1", 1]}}
NILAAVE, MANDRAM, THENPANDI, RAKKAMMA, ROJAAVE, AASAI, VASEEGARA, DIL = ("Tamil/Mouna Ragam#1", "Tamil/Mouna Ragam#2", "Tamil/Nayakan#1", "Tamil/Thalapathi#1", "Tamil/Roja#1", "Tamil/Roja#2",
                                                                      "Tamil/Minnale#1", "Dil")


def kept(title, *ids):
    return {"songs": [{"id": i, "t": title, "a": ["Somebody"]} for i in ids]}


class Setting:
    """A library, a profile with an agent, and its tools: box("find_songs", words=...)"""

    def __init__(self, folder, albums, info=None, lyrics=None, wait=.3):
        write(folder, albums, info)
        if lyrics:
            (folder / "lyrics.js").write_text("window.LYRICS=" + json.dumps(lyrics), "utf-8")
        self.time = [NOW]
        self.people, self.links = people.People(clock=lambda: self.time[0]), people.Links()
        self.who = self.people.who(self.people.add("Anna", "", "Phone")[0])
        self.agent = self.people.agent(self.people.add_agent(self.who, "Claude Code", "change")[0])
        self.tools = agent_tools.Toolbox(self.people, self.links, Catalogue(folder), Sung(folder / "lyrics.js"), now=lambda: self.time[0], wait=wait)

    def __call__(self, tool, /, **args):
        return self.tools.call(self.agent, tool, args)

    def keep(self, *records, who=None):
        """[kind, key, value] as a device saves them"""
        who = who or self.who
        rev = 0
        while True:
            said = self.people.sync(who, rev, [[k, key, v, self.time[0]] for k, key, v in records])
            rev = said["rev"]
            if said["done"] and not said["more"]:
                return

    def record(self, kind, key):
        return self.people.records(self.who.profile, kind)[kind].get(key)


@pytest.fixture
def box(tmp_path):
    dil = films()
    dil[-1]["s"][0]["i"] = DIL
    b = Setting(tmp_path, dil, INFO, LYRICS)
    yesterday, old = int(NOW - DAY), int(NOW - 400 * DAY)
    b.keep(["log", f"{yesterday}|{RAKKAMMA}", 200], ["log", f"{yesterday - 300}|{RAKKAMMA}", 100], ["log", f"{yesterday + 300}|{VASEEGARA}", 200], ["base", RAKKAMMA, [3, old]],
           ["base", NILAAVE, [2, old]], ["skips", MANDRAM, 4], ["rate", RAKKAMMA, 5], ["rate", VASEEGARA, 3], ["fav", VASEEGARA, 1],
           ["lists", "மழை", kept("Rain", RAKKAMMA, "gone#1")], ["lists", "Rain", kept("Rain", ROJAAVE)], ["rules", "New ones", {"when": []}], ["smart", "My search", {"view": "songs", "sort": "", "q": "x"}])
    return b


def titles(said):
    return [s["title"] for s in said["songs"]]


def trouble(f, tool, /, **more):
    with pytest.raises(Trouble) as e:
        f(tool, **more)
    return str(e.value)


# ---- finding

def test_by_person_and_years(box):
    assert titles(box("find_songs", person="Ilaiyaraaja", year_from=1980, year_to=1989)) == ["Nilaave Vaa", "Mandram Vandha", "Thenpandi Cheemayile"]
    assert box("find_songs", person="Ilaiyaraaja")["people"] == ["Ilaiyaraaja"]
    assert titles(box("find_songs", person="ilayaraja", year_to=1986)) == ["Nilaave Vaa", "Mandram Vandha"]  # by the sound
    assert box("find_songs", person="Nobody At All") == {"total": 0, "songs": [], "people": []}


def test_by_role(box):
    assert box("find_songs", person="A. R. Rahman", role="singer")["total"] == 0 and box("find_songs", person="A. R. Rahman", role="composer")["total"] == 2
    assert box("find_songs", person="mani ratnam", role="director")["total"] == box("find_songs", person="arvind")["total"] == 2
    assert titles(box("find_songs", person="Vairamuthu", role="lyricist")) == ["Chinna Chinna Aasai"]


def test_by_words(box):
    assert titles(box("find_songs", words="kadhal rojave")) == ["Kaadhal Rojaave"]
    assert titles(box("find_songs", words="ilaiyaraaja", year_from=1990)) == ["Rakkamma"]


def test_what_a_song_says(box):
    rakkamma, aasai, vaseegara = (box("find_songs", words=w)["songs"][0] for w in ("rakkamma", "chinna", "vaseegara"))
    assert rakkamma == {"id": RAKKAMMA, "title": "Rakkamma", "singers": ["S. P. Balasubrahmanyam"], "composers": ["Ilaiyaraaja"], "album": "Thalapathi", "year": 1991, "seconds": 200,
                        "plays": 5, "last_played": "2026-12-23", "skips": 0, "stars": 5}
    assert vaseegara["favourite"] is True and (aasai["plays"], aasai["last_played"]) == (0, None) and not {"stars", "favourite", "not_suggested"} & set(aasai)


def test_by_album_language_genre(box):
    assert box("find_songs", album="roja")["total"] == 2 and box("find_songs", album="Tamil/Roja")["total"] == 2
    assert titles(box("find_songs", language="hindi")) == ["Dil Hai"] and box("find_songs", genre="soundtrack")["total"] == 8 and box("find_songs", genre="Jazz")["total"] == 0


def test_by_what_one_did_with_it(box):
    assert titles(box("find_songs", min_stars=4)) == ["Rakkamma"] and titles(box("find_songs", favourite=True)) == ["Vaseegara"] and box("find_songs", favourite=False)["total"] == 7
    assert box("find_songs", played="never")["total"] == 5 and box("find_songs", played="ever")["total"] == 3
    assert titles(box("find_songs", not_played_for_days=300, played="ever")) == ["Nilaave Vaa"] and box("find_songs", not_played_for_days=300)["total"] == 6
    assert titles(box("find_songs", min_skips=4)) == ["Mandram Vandha"]


def test_orders(box):
    assert titles(box("find_songs", sort="most_played"))[:2] == ["Rakkamma", "Nilaave Vaa"]
    assert titles(box("find_songs", sort="last_played")) == ["Vaseegara", "Rakkamma", "Nilaave Vaa"]
    assert titles(box("find_songs", sort="longest_ago")) == ["Nilaave Vaa", "Rakkamma", "Vaseegara"]  # none that was never played
    assert titles(box("find_songs", sort="most_skipped")) == ["Mandram Vandha"]
    assert titles(box("find_songs", sort="newest"))[0] == "Chinna Chinna Aasai" and titles(box("find_songs", sort="year"))[-1] == "Dil Hai"
    assert len({tuple(titles(box("find_songs", sort="random"))) for _ in range(20)}) > 1


def test_pages(box):
    first, then = box("find_songs", limit=3), box("find_songs", limit=3, offset=3)
    assert first["total"] == then["total"] == 8 and len(first["songs"]) == 3 and not {s["id"] for s in first["songs"]} & {s["id"] for s in then["songs"]}
    assert box("find_songs", offset=99)["songs"] == [] and box("find_songs", limit=100)["total"] == 8


@pytest.mark.parametrize("args, about", [({"limit": 101}, "limit"), ({"limit": 0}, "limit"), ({"limit": "5"}, "limit"), ({"limit": True}, "limit"), ({"limit": 2.5}, "limit"), ({"sort": "x"}, "sort"),
                                         ({"words": "x" * 301}, "words"), ({"colour": "red"}, "colour"), ({"favourite": "yes"}, "favourite"), ({"min_stars": 6}, "min_stars"), ({"words": None}, "words")])
def test_what_is_wrong_is_named(box, args, about):
    assert f'"{about}"' in trouble(box, "find_songs", **args)


def test_joined_names_are_one_person(box):
    box.keep(["names", "harris jayaraj", {"to": "ilaiyaraaja", "n": "Harris Jayaraj", "t": "Ilaiyaraaja"}])
    assert box("find_songs", person="Ilaiyaraaja")["total"] == box("find_songs", person="Harris Jayaraj")["total"] == 5


def test_not_suggested(box):
    def marked():
        return {s["title"] for s in box("find_songs", limit=100)["songs"] if s.get("not_suggested")}
    assert marked() == set()
    box.keep(["mute", f"i|{DIL}", {"t": "Dil Hai"}])
    assert marked() == {"Dil Hai"}
    box.keep(["mute", "al|Tamil/Roja", {"t": "Roja"}])
    assert marked() == {"Dil Hai", "Kaadhal Rojaave", "Chinna Chinna Aasai"}
    box.keep(["mute", "p|ilaiyaraaja", {"t": "Ilaiyaraaja"}], ["mute", f"i|{DIL}", None])
    assert marked() == {"Kaadhal Rojaave", "Chinna Chinna Aasai", "Nilaave Vaa", "Mandram Vandha", "Thenpandi Cheemayile", "Rakkamma"}


def test_other_versions_are_not_suggested_either(tmp_path):
    cd, vinyl = songs("Roja", "1992", "A. R. Rahman", ["Rojaave (Remastered)"]), songs("Roja (Vinyl)", "1992", "A. R. Rahman", ["Rojaave"])
    b = Setting(tmp_path, [cd, vinyl])
    b.keep(["mute", "i|Tamil/Roja#1", {"t": "Rojaave"}])
    assert all(s["not_suggested"] for s in b("find_songs")["songs"])
    b.keep(["mute", "i|Tamil/Roja#1", None], ["mute", "al|Tamil/Roja", {"t": "Roja"}])
    assert all(s["not_suggested"] for s in b("find_songs")["songs"])


# ---- about one thing

def test_about_a_song(box):
    s = box("about", song=AASAI)
    assert s["title"] == "Chinna Chinna Aasai" and s["lyricists"] == ["Vairamuthu"] and s["language"] == "Tamil" and s["genres"] == ["Soundtrack"] and s["has_lyrics"] is True and "lyrics" not in s
    assert s["film"] == {"title": "Roja", "year": 1992, "released": "1992-08-15", "directors": ["Mani Ratnam"], "cast": ["Arvind Swamy"], "producers": ["Balachander"], "notes": "A note.", "unsure": True}
    assert "unsure" not in box("about", song=ROJAAVE)["film"] and "film" not in box("about", song=DIL)


def test_lyrics_only_when_asked(box):
    assert box("about", song=AASAI, lyrics=True)["lyrics"] == "Sinna sinna aasai\nSiragadikka aasai"
    assert box("about", song=ROJAAVE, lyrics=True)["lyrics"] is None


def test_about_an_album(box):
    a = box("about", album="roja")
    assert (a["title"], a["year"], a["by"], a["folder"], a["film"]["title"]) == ("Roja", 1992, ["A. R. Rahman"], "Tamil/Roja", "Roja") and titles(a) == ["Kaadhal Rojaave", "Chinna Chinna Aasai"]


def test_about_a_person(box):
    p = box("about", person="ilayaraja")
    assert p["name"] == "Ilaiyaraaja" and p["years"] == [1986, 1991] and p["songs_as"] == {"composer": 4}
    assert p["albums"] == [{"title": "Mouna Ragam", "year": 1986, "songs": 2}, {"title": "Nayakan", "year": 1987, "songs": 1}, {"title": "Thalapathi", "year": 1991, "songs": 1}]
    assert [s["title"] for s in p["most_played"]] == ["Rakkamma", "Nilaave Vaa"]


def test_about_needs_exactly_one(box):
    for args in ({}, {"song": AASAI, "album": "Roja"}, {"lyrics": True}):
        assert "exactly one" in trouble(box, "about", **args)
    assert "find_songs" in trouble(box, "about", song="invented")
    trouble(box, "about", album="Nothing Of This Name")
    trouble(box, "about", person="Nobody At All")


# ---- words that are sung

def test_lyrics_are_found(box):
    said = box("find_in_lyrics", words="sirakadika asai")
    assert said["total"] == 1 and said["songs"][0]["id"] == AASAI and said["songs"][0]["line"] == "Siragadikka aasai"
    assert "few more words" in trouble(box, "find_in_lyrics", words="va")
    assert '"words"' in trouble(box, "find_in_lyrics")


# ---- what was played

def test_listening(box):
    said = box("listening")
    assert (said["from"], said["to"], said["plays"], said["minutes"]) == ("2026-11-25", "2026-12-24", 3, 8)
    assert [(r["what"], r["id"], r["plays"], r["minutes"], r["last"]) for r in said["rows"]] == [("Rakkamma", RAKKAMMA, 2, 5, "2026-12-23"), ("Vaseegara", VASEEGARA, 1, 3, "2026-12-23")]
    assert [(r["what"], r["plays"]) for r in box("listening", by="album")["rows"]] == [("Thalapathi", 2), ("Minnale", 1)]
    assert {r["what"]: r["plays"] for r in box("listening", by="person")["rows"]} == {"S. P. Balasubrahmanyam": 3, "Ilaiyaraaja": 2, "Harris Jayaraj": 1}
    assert box("listening", to="2026-12-22", **{"from": "2026-12-01"})["plays"] == 0


def test_listening_by_day(box):
    """One minute before midnight and one after it, in the time of the server"""
    night = datetime(2026, 12, 10).timestamp()
    box.keep(["log", f"{int(night - 60)}|{DIL}", 60], ["log", f"{int(night + 60)}|{DIL}", 60])
    rows = box("listening", by="day", to="2026-12-10", **{"from": "2026-12-09"})["rows"]
    assert [(r["what"], r["plays"]) for r in rows] == [("2026-12-09", 1), ("2026-12-10", 1)]


def test_wrong_days(box):
    for day in ("yesterday", "2026-13-01", "24.12.2026", ""):
        assert '"from"' in trouble(box, "listening", **{"from": day})
    assert "before" in trouble(box, "listening", to="2026-12-01", **{"from": "2026-12-05"})


def test_plays_of_a_song_that_is_gone(box):
    box.keep(["log", f"{int(NOW - 100)}|gone#1", 60])
    assert [r for r in box("listening")["rows"] if r["id"] == "gone#1"][0]["what"] == "A song that is not in the library any more"


# ---- playlists

def test_playlists(box):
    assert sorted((p["name"], p["kind"], p.get("songs")) for p in box("playlists")["playlists"]) == [("My search", "fills_itself", None), ("New ones", "fills_itself", None), ("Rain", "own", 1), ("மழை", "own", 2)]


def test_the_songs_of_one(box):
    said = box("playlists", name="மழை")
    assert (said["name"], said["kind"], said["total"]) == ("மழை", "own", 2) and said["songs"][0]["title"] == "Rakkamma"
    assert said["songs"][1] == {"id": "gone#1", "title": "Rain", "singers": ["Somebody"], "gone": True}
    assert len(box("playlists", name="மழை", limit=1, offset=1)["songs"]) == 1


def test_a_playlist_in_other_capitals(box):
    assert box("playlists", name="RAIN")["name"] == "Rain"
    box.keep(["lists", "rain", kept("x", DIL)])
    assert box("playlists", name="rain")["songs"][0]["id"] == DIL and box("playlists", name="Rain")["songs"][0]["id"] == ROJAAVE
    assert "more than one" in trouble(box, "playlists", name="RAIN")
    assert "Rain" in trouble(box, "playlists", name="Snow")
    assert "fills itself" in trouble(box, "playlists", name="New ones")


def test_a_playlist_of_someone_else(box):
    ravi = box.people.who(box.people.add("Ravi")[0])
    box.people.share(ravi, "Party", kept("x", DIL)["songs"], False, [box.who.profile], False)
    box.people.share(ravi, "Secret", kept("x", DIL)["songs"], False, [], False)
    assert {p["name"]: p["kind"] for p in box("playlists")["playlists"]}["Party"] == "shared" and box("playlists", name="party")["songs"][0]["title"] == "Dil Hai"
    assert "Secret" not in json.dumps(box("playlists"))


def test_only_of_this_profile(box):
    ravi = box.people.who(box.people.add("Ravi")[0])
    box.keep(["lists", "Of Ravi", kept("x", DIL)], ["log", f"{int(NOW - 100)}|{DIL}", 60], ["rate", DIL, 5], who=ravi)
    assert "Of Ravi" not in json.dumps(box("playlists")) and box("listening")["plays"] == 3 and box("find_songs", min_stars=5)["total"] == 1


# ---- what plays now

def playing(song=RAKKAMMA, on=True, **more):
    return {"id": song, "t": "Title there", "a": "Singer there", "al": "", "on": on, "at": 10, "d": 200, "v": 70, "ids": [NILAAVE, RAKKAMMA, VASEEGARA, "gone#1"], "n": 1, **more}


def test_now_playing(box):
    assert box("now_playing") == {"devices": []}
    box.links.here(box.who, "Chrome on Linux", "tab1", playing(), 0)
    d, = box("now_playing")["devices"]
    assert (d["device"], d["tab"], d["playing"], d["volume"], d["seconds"]) == ("Chrome on Linux", "tab1", True, 70, 200) and 10 <= d["at"] < 12
    assert d["song"]["title"] == "Rakkamma" and [s["title"] for s in d["next"]] == ["Vaseegara"]
    box.links.here(box.who, "Chrome on Linux", "tab1", playing("gone#1", on=False), 0)
    d, = box("now_playing")["devices"]
    assert d["playing"] is False and d["at"] == 10 and d["song"] == {"id": "gone#1", "title": "Title there", "singers": ["Singer there"], "gone": True}


def test_a_page_that_says_nonsense(box):
    box.links.here(box.who, "Old", "tab1", {"id": 5, "ids": "x", "n": "y", "at": None}, 0)
    d, = box("now_playing")["devices"]
    assert d["playing"] is False and d["next"] == []


# ---- a library with nothing beside the songs

def test_nothing_there(tmp_path):
    empty = Setting(tmp_path, [album("Film", songs=2)])
    assert empty("find_songs")["total"] == 2 and empty("find_in_lyrics", words="munbe vaa en anbe") == {"total": 0, "songs": []}
    assert empty("listening")["plays"] == 0 and empty("listening")["rows"] == [] and empty("playlists") == {"total": 0, "playlists": []} and empty("now_playing") == {"devices": []}
    assert empty("about", album="Film")["songs"] and empty("about", song="Tamil/Film#1", lyrics=True)["lyrics"] is None


# ---- all of them

def test_what_each_level_sees(box):
    look = [t["name"] for t in box.tools.tools("look")]
    assert look == ["find_songs", "about", "find_in_lyrics", "listening", "playlists", "now_playing"]
    for t in box.tools.tools("look"):
        assert t["annotations"]["readOnlyHint"] is True and t["inputSchema"]["additionalProperties"] is False and len(t["description"]) > 40 and t["title"]


def test_speed(tmp_path):
    big = Setting(tmp_path, [album(f"Film {n}", str(1960 + n % 60), songs=10, by=f"Composer {n % 90}") for n in range(1400)])
    big.keep(*(["log", f"{int(NOW) - n * 100}|Tamil/Film {n % 1400}#1", 200] for n in range(4000)))
    big("find_songs")
    for args in ({}, {"words": "composer 7"}, {"person": "Composer 7", "played": "never"}, {"sort": "most_played"}):
        start = time.perf_counter()
        big("find_songs", **args)
        assert time.perf_counter() - start < .2, args


def test_records_that_make_no_sense(box):
    """The server keeps what devices send as it is, and the page leaves out what is wrong. So do the tools."""
    box.keep(["log", "nonsense", 5], ["log", f"5|{DIL}", "x"], ["base", DIL, "y"], ["base", AASAI, [1]], ["rate", DIL, "five"], ["skips", DIL, [1]], ["lists", "Bad", 5],
             ["lists", "Worse", {"songs": [5, {"id": 1}]}], ["mute", "zz", 1], ["names", "a", 5])
    assert box("find_songs", min_skips=4)["total"] == 1 and box("find_songs", min_stars=1)["total"] == 2 and box("find_songs", words="dil hai")["songs"][0]["plays"] == 0
    assert box("listening")["plays"] == 3 and {p["name"] for p in box("playlists")["playlists"]} >= {"Rain", "மழை"} and "Bad" not in json.dumps(box("playlists"))
    assert box("playlists", name="Worse")["songs"] == []


# ---- playing

class Device:
    """A page that is open: it hears what it is asked, and tells what it does then. With asleep=True it only was there."""

    def __init__(self, box, tab="tab1", label="Chrome on Linux", asleep=False, can=("resume", "add", "sync"), **state):
        self.box, self.tab, self.label, self.heard, self.can = box, tab, label, [], can
        self.unknown = ()  # songs that are not in the library that it has open
        self.state = playing(**state)
        if can:
            self.state["can"] = list(can)
        self.tell()
        if not asleep:
            threading.Thread(target=self.listen, daemon=True).start()

    def tell(self):
        self.box.links.here(self.box.who, self.label, self.tab, dict(self.state), 0)

    def listen(self):
        while not self.box.links.closed:
            for x in self.box.links.here(self.box.who, self.label, self.tab, None, 5)["do"]:
                self.heard.append(x)
                self.obey(x)
                if self.can:
                    self.state["done"] = [[x.get("no"), sum(i in self.unknown for i in x.get("ids", []))]]
                self.tell()

    def obey(self, x):
        s = self.state
        if x["do"] in ("pause", "resume", "toggle"):
            s["on"] = {"pause": False, "resume": True}.get(x["do"], not s["on"])
        elif x["do"] == "play":
            s.update(ids=x["ids"], n=x["n"], id=x["ids"][x["n"]], on=True, at=0)
        elif x["do"] == "add":
            at = s["n"] + 1 if x["next"] else len(s["ids"])
            s["ids"] = s["ids"][:at] + x["ids"] + s["ids"][at:]
        elif x["do"] == "next":
            s.update(n=s["n"] + 1, id=s["ids"][s["n"] + 1])
        elif x["do"] == "seek":
            s["at"] = x["t"]
        elif x["do"] == "volume":
            s["v"] = x["v"]


NOWHERE = "Oli is not playing anywhere. Open it, start any song once, and try again."


@pytest.fixture
def quick(box):
    box.tools.wait = 2
    yield box
    box.links.close()


def test_no_device(box):
    assert trouble(box, "control", action="pause") == trouble(box, "play_songs", ids=[DIL]) == NOWHERE


def test_control(quick):
    d = Device(quick)
    said = quick("control", action="pause")
    assert said["playing"] is False and said["device"] == "Chrome on Linux" and said["song"]["title"] == "Rakkamma"
    assert quick("control", action="resume")["playing"] is True and quick("control", action="resume")["playing"] is True
    assert quick("control", action="next")["song"]["title"] == "Vaseegara"
    assert 60 <= quick("control", action="seek", value=60)["at"] < 63 and quick("control", action="volume", value=30)["volume"] == 30
    assert [x["do"] for x in d.heard] == ["pause", "resume", "resume", "next", "seek", "volume"] and d.heard[0]["by"] == "Claude Code"


def test_control_needs_a_value(quick):
    d = Device(quick)
    for args in ({"action": "seek"}, {"action": "volume"}, {"action": "volume", "value": 101}, {"action": "seek", "value": -1}):
        assert '"value"' in trouble(quick, "control", **args)
    assert d.heard == []


def test_play_now_next_and_last(quick):
    d = Device(quick)
    said = quick("play_songs", ids=[DIL, AASAI, THENPANDI], start=1)
    assert said["playing"] is True and said["song"]["title"] == "Chinna Chinna Aasai" and said["queued"] == 1
    quick("play_songs", ids=[NILAAVE], when="next")
    assert quick("play_songs", ids=[MANDRAM], when="last")["queued"] == 3
    assert d.state["ids"] == [DIL, AASAI, NILAAVE, THENPANDI, MANDRAM]


def test_wrong_ids_play_nothing(quick):
    d = Device(quick)
    said = trouble(quick, "play_songs", ids=[DIL, *(f"invented {n}" for n in range(7))])
    assert said == "These IDs are not in the library: invented 0, invented 1, invented 2, invented 3, invented 4. Nothing was changed."
    assert '"start"' in trouble(quick, "play_songs", ids=[DIL], start=1)
    assert '"ids"' in trouble(quick, "play_songs", ids=[]) and '"ids"' in trouble(quick, "play_songs", ids=[DIL] * 301) and '"ids"' in trouble(quick, "play_songs", ids=[5])
    assert d.heard == []


def test_the_one_that_plays_is_taken(quick):
    here, there = Device(quick, "a", "Chrome on Linux"), Device(quick, "b", "Chrome on Android", on=False)
    quick("control", action="pause")
    assert [x["do"] for x in here.heard] == ["pause"] and there.heard == []
    said = trouble(quick, "control", action="resume")  # both are paused now
    assert said.startswith('More than one device is there. Choose one with "device": ') and "Chrome on Android (b)" in said and "Chrome on Linux (a)" in said
    assert quick("control", action="resume", device="b")["device"] == "Chrome on Android"
    assert quick("control", action="volume", value=5, device="chrome on linux")["volume"] == 5
    assert "Chrome on Linux (a)" in trouble(quick, "control", action="pause", device="Kitchen")


def test_a_device_that_sleeps(box):
    Device(box, asleep=True)
    for tool, args in (("control", {"action": "pause"}), ("play_songs", {"ids": [DIL]}), ("play_songs", {"ids": [DIL], "when": "last"})):
        assert trouble(box, tool, **args) == "Chrome on Linux did not answer. Its browser may be asleep. Nothing is known about what it plays now."


def test_something_else_that_it_says_is_no_answer(box):
    """A page tells on its own where it is. That does not mean that it has done what it was asked."""
    d = Device(box, asleep=True)
    stop = threading.Event()
    threading.Thread(target=lambda: [d.tell() for _ in iter(lambda: stop.wait(.02), True)], daemon=True).start()
    try:
        assert "did not answer" in trouble(box, "play_songs", ids=[DIL], when="next") and "did not answer" in trouble(box, "control", action="next")
    finally:
        stop.set()


def test_a_browser_that_will_not_play(box):
    d = Device(box, on=False)
    d.obey = lambda x: d.state.update(id=x["ids"][x["n"]], ids=x["ids"], n=x["n"])
    said = trouble(box, "play_songs", ids=[DIL])
    assert said == "Chrome on Linux has the songs, but it does not play them. Its browser may want a click on that page first, or can't play them."
    box.links.close()


def test_an_older_page(quick):
    d = Device(quick, can=None)
    for tool, args in (("control", {"action": "resume"}), ("play_songs", {"ids": [DIL], "when": "next"})):
        assert trouble(quick, tool, **args) == "Chrome on Linux has an older page open. Load Oli again there."
    assert quick("control", action="pause")["playing"] is False and quick("play_songs", ids=[DIL])["playing"] is True and [x["do"] for x in d.heard] == ["pause", "play"]


def test_look_may_not_play(box):
    assert not {"control", "play_songs"} & {t["name"] for t in box.tools.tools("look")} and {"control", "play_songs"} <= {t["name"] for t in box.tools.tools("play")}
    assert all(t["annotations"]["readOnlyHint"] is False for t in box.tools.tools("play") if t["name"] in ("control", "play_songs"))


def test_a_page_with_an_older_library(box):
    """It does not know the songs, and goes on with what it has."""
    d = Device(box)
    d.obey = lambda x: None
    assert trouble(box, "play_songs", ids=[DIL]) == "Chrome on Linux does not play these songs. It may have an older library open. Load Oli again there."
    box.links.close()


# ---- changing

def ids_of(box, name):
    return [s["id"] for s in box.record("lists", name)["songs"]]


def test_a_new_playlist(box):
    said = box("save_playlist", name="  Calm  evening ", how="new", ids=[DIL, AASAI])
    assert said["name"] == "Calm evening" and said["songs"] == 2 and said["said"] == "Made the playlist Calm evening with 2 songs"
    assert box.record("lists", "Calm evening") == {"songs": [{"id": DIL, "t": "Dil Hai", "a": ["S. P. Balasubrahmanyam"]}, {"id": AASAI, "t": "Chinna Chinna Aasai", "a": ["Minmini"]}]}
    assert titles(box("playlists", name="Calm evening")) == ["Dil Hai", "Chinna Chinna Aasai"]
    assert box("undo", change=said["change"]) == {"undone": 1, "left": 0, "said": "Taken back"} and box.record("lists", "Calm evening") is None


def test_a_name_that_is_taken(box):
    box.people.share(box.who, "Party", kept("x", DIL)["songs"], True, [], False)
    for name, wanted in (("Rain", "Rain (2)"), ("Rain", "Rain (3)"), ("Party", "Party (2)"), ("New ones", "New ones (2)")):
        assert box("save_playlist", name=name, how="new", ids=[DIL])["name"] == wanted
    assert ids_of(box, "Rain") == [ROJAAVE]


def test_wrong_names(box):
    for name in ("", "   ", "x" * 201):
        assert '"name"' in trouble(box, "save_playlist", name=name, how="new", ids=[DIL])


def test_add_and_remove(box):
    box.keep(["lists", "Rain", {**kept("Rain", ROJAAVE, DIL), "note": "stays"}])
    assert box("save_playlist", name="rain", how="add", ids=[AASAI, DIL])["said"] == "Added 2 songs to Rain"
    assert ids_of(box, "Rain") == [ROJAAVE, DIL, AASAI, DIL] and box.record("lists", "Rain")["note"] == "stays"
    said = box("save_playlist", name="Rain", how="remove", ids=[DIL])
    assert ids_of(box, "Rain") == [ROJAAVE, AASAI] and said["songs"] == 2 and said["said"] == "Took 2 songs out of Rain" and box.record("lists", "Rain")["note"] == "stays"
    assert trouble(box, "save_playlist", name="Rain", how="remove", ids=[ROJAAVE, DIL]) == f"These IDs are not in the playlist: {DIL}. Nothing was changed."


def test_order_needs_the_same_songs(box):
    box.keep(["lists", "Rain", kept("Rain", ROJAAVE, DIL, AASAI, DIL)])
    for ids in ([DIL, AASAI, ROJAAVE], [DIL, DIL, DIL, AASAI, ROJAAVE], [DIL, AASAI, ROJAAVE, VASEEGARA]):
        assert "the same songs" in trouble(box, "save_playlist", name="Rain", how="order", ids=ids)
    assert ids_of(box, "Rain") == [ROJAAVE, DIL, AASAI, DIL]
    box("save_playlist", name="Rain", how="order", ids=[DIL, DIL, AASAI, ROJAAVE])
    assert ids_of(box, "Rain") == [DIL, DIL, AASAI, ROJAAVE]


def test_wrong_ids_change_nothing(box):
    for args in ({"name": "New", "how": "new"}, {"name": "Rain", "how": "add"}):
        assert trouble(box, "save_playlist", ids=[DIL, "invented"], **args) == "These IDs are not in the library: invented. Nothing was changed."
    assert trouble(box, "rate_songs", ids=[DIL, "invented"], stars=5) == "These IDs are not in the library: invented. Nothing was changed."
    assert box.record("lists", "New") is None and ids_of(box, "Rain") == [ROJAAVE] and box.record("rate", DIL) is None and box.people.changes(box.who) == []


def test_playlists_that_an_agent_does_not_change(box):
    box.people.share(box.who, "Party", kept("x", DIL)["songs"], True, [], True)
    assert trouble(box, "save_playlist", name="Party", how="add", ids=[DIL]) == "That playlist is shared. Agents can only read it."
    assert trouble(box, "save_playlist", name="New ones", how="add", ids=[DIL]) == "That playlist fills itself. Agents can only read it."
    assert "Rain" in trouble(box, "save_playlist", name="Nothing", how="add", ids=[DIL])


def test_a_tamil_name(box):
    """Also with a song that is gone: it stays in its place."""
    assert box("save_playlist", name="மழை", how="add", ids=[DIL])["name"] == "மழை" and ids_of(box, "மழை") == [RAKKAMMA, "gone#1", DIL]
    box("save_playlist", name="மழை", how="order", ids=[DIL, "gone#1", RAKKAMMA])
    assert ids_of(box, "மழை") == [DIL, "gone#1", RAKKAMMA]


def test_rate(box):
    said = box("rate_songs", ids=[DIL, AASAI], stars=4, favourite=True)
    assert said["said"] == "Gave 4 stars to 2 songs, and made them favourites" and box.record("rate", DIL) == 4 and box.record("fav", AASAI) == 1
    assert box("rate_songs", ids=[DIL], stars=0)["said"] == "Took the stars off Dil Hai" and box.record("rate", DIL) is None and box.record("fav", DIL) == 1
    assert box("rate_songs", ids=[DIL], favourite=False)["said"] == "Dil Hai is no favourite any more" and box.record("fav", DIL) is None
    assert box("rate_songs", ids=[DIL], favourite=False) == {"change": None, "said": "It was so already. Nothing was changed."}
    assert '"stars"' in trouble(box, "rate_songs", ids=[DIL]) and '"ids"' in trouble(box, "rate_songs", ids=[DIL] * 101, stars=1) and '"stars"' in trouble(box, "rate_songs", ids=[DIL], stars=6)


def test_undo_says_what_stays(box):
    change = box("rate_songs", ids=[DIL, AASAI], stars=4)["change"]
    box.keep(["rate", DIL, 1])
    assert box("undo", change=change) == {"undone": 1, "left": 1, "said": "Taken back, but 1 was changed since and stays as it is"}
    assert "already" in trouble(box, "undo", change=change) and "not there" in trouble(box, "undo", change=999)


def test_pages_that_play_sync_at_once(box):
    Device(box, "new", asleep=True)
    Device(box, "old", can=None, asleep=True)
    box("rate_songs", ids=[DIL], stars=4)
    hears = lambda tab: box.links.here(box.who, "x", tab, None, .05)["do"]
    assert hears("new") == [{"do": "sync"}] and hears("old") == []


def test_play_may_not_change(box):
    changing = {"save_playlist", "rate_songs", "undo"}
    assert not changing & {t["name"] for t in box.tools.tools("play")} and len(box.tools.tools("change")) == 11
    assert all(t["annotations"]["destructiveHint"] for t in box.tools.tools("change") if t["name"] in changing)


OLDER = "Chrome on Linux does not play these songs. It may have an older library open. Load Oli again there."


@pytest.mark.parametrize("when", ["now", "next", "last"])
def test_songs_that_the_open_page_does_not_have(quick, when):
    """New songs are in the library, and the page was open before."""
    d = Device(quick)
    d.unknown = (DIL, AASAI)
    assert trouble(quick, "play_songs", ids=[DIL, AASAI], when=when) == OLDER
    said = quick("play_songs", ids=[THENPANDI, DIL, AASAI], when=when)
    assert said["note"] == "2 of these songs are not in the library that is open there. Load Oli again there to play them too."
    assert "note" not in quick("play_songs", ids=[THENPANDI], when=when)


def later(d, seconds, **state):
    def go():
        d.state.update(state)
        d.tell()
    threading.Timer(seconds, go).start()


def test_it_plays_when_there_is_sound(quick):
    """A browser says that it plays before the song has come."""
    d = Device(quick, on=False)
    obey = d.obey
    d.obey = lambda x: (obey(x), d.state.update(runs=False), later(d, .3, runs=True))
    for tool, args in (("play_songs", {"ids": [DIL]}), ("control", {"action": "next"})):
        d.state["ids"] = [DIL, AASAI, THENPANDI]
        said = quick(tool, **args)
        assert said["playing"] is True and "loading" not in said and d.state["runs"] is True


def test_a_song_that_does_not_come(box):
    d = Device(box, on=False)
    obey = d.obey
    d.obey = lambda x: (obey(x), d.state.update(runs=False))
    still = "Chrome on Linux has the songs and is still loading. Nothing plays yet."
    assert trouble(box, "play_songs", ids=[DIL]) == still and trouble(box, "control", action="resume") == still
    d.state["ids"] = [DIL, AASAI]
    said = box("control", action="next")
    assert said["playing"] is False and said["loading"] is True and box("now_playing")["devices"][0]["loading"] is True
    d.obey = lambda x: (obey(x), d.state.update(runs=False), later(d, .1, on=False))  # the drive is gone
    assert "does not play them" in trouble(box, "play_songs", ids=[DIL])
    box.links.close()


def test_orders_do_not_pile_up(box):
    """A phone that sleeps must not skip three songs when it wakes up."""
    Device(box, asleep=True)
    for _ in range(3):
        assert "did not answer" in trouble(box, "control", action="next")
    assert box.links.here(box.who, "x", "tab1", None, .05)["do"] == []


@pytest.mark.parametrize("name", ["ශ්\u200dරී ලංකා", "👨\u200d👩\u200d👧 music", "می\u200cخواهم"])
def test_names_with_joiners(box, name):
    """Invisible letters that Sinhala, Persian and some emoji need"""
    assert box("save_playlist", name=f" {name}\x07", how="new", ids=[DIL])["name"] == name
    assert box("save_playlist", name=name, how="add", ids=[AASAI])["songs"] == 2 and ids_of(box, name) == [DIL, AASAI]
    assert '"name"' in trouble(box, "save_playlist", name="\u200d", how="new", ids=[DIL])
