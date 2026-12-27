"""What the build adds beside the songs: equaliser presets, film details, more lyrics."""
import contextlib
import json
import sqlite3
import sys

import pytest

import build_player
import info
import scan
from build_player import build

quiet = {"progress": lambda *_: None}


def preset(root, **levels):
    """The file with presets, in the folder of the player."""
    file = root / "_Player/presets.json"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(json.dumps(levels), "utf-8")
    return file


def data(root):
    assert (root / "_Player/info.js").read_text("utf-8").startswith("window.INFO=JSON.parse('")
    return info.last(root / "_Player/info.js")


@pytest.mark.parametrize("text", ["It's", "a\\b", "\\'", 'say "x"', "</script>", "a\u2028b\u2029", "line\nline", "அலை"])
def test_text_handed_to_the_page(tmp_path, text):
    """Browsers read text for JSON.parse faster than a script. The build reads both forms back."""
    said, file = info.handed("X", {"t": text}), tmp_path / "x.js"
    file.write_text(said, "utf-8", newline="\n")
    assert info.last(file) == {"t": text}
    assert "<" not in said and "\u2028" not in said and said.count("\n") == 1
    file.write_text("window.X=" + json.dumps({"t": text}) + ";\n", "utf-8")
    assert info.last(file) == {"t": text}


def test_presets(tmp_path):
    fifteen, ten = [round(2 - n * .3, 1) for n in range(15)], [5.9, 4.8, 1.5, -1.8, -4.6, -1.1, 2.6, 5.5, 6.6, 7]
    file = preset(tmp_path, **{"KZ AS16 Pro": fifteen, "Rock": ten, "Words": [1] * 9 + ["loud"], "Seven": [1] * 7, "Too loud": [40, -40] * 5,
                               "Yes": [True] * 10, "Nothing": None, "Endless": [float("inf")] * 10})
    good, bad = info.presets(file)
    assert good == {"KZ AS16 Pro": fifteen, "Rock": ten, "Too loud": [15, -15] * 5}
    assert sorted(bad) == ["Endless", "Nothing", "Seven", "Words", "Yes"]
    for junk in ("", "[]", "{"):
        file.write_text(junk, "utf-8")
        assert info.presets(file) == ({}, ["presets.json"])


def test_presets_are_in_the_page_data(lib):
    file = preset(lib, Rock=[1] * 10, Bad=[1] * 3)
    done = build(lib, **quiet)
    assert data(lib)["presets"] == {"Rock": [1] * 10} and done["bad_presets"] == ["Bad"]
    preset(lib, Mine=[2] * 15)
    build(lib, **quiet)
    assert data(lib)["presets"] == {"Mine": [2] * 15}
    file.write_text("{", "utf-8")  # a slip of the pen: the page keeps what it had, and the file stays
    assert build(lib, **quiet)["bad_presets"] == ["presets.json"]
    assert data(lib)["presets"] == {"Mine": [2] * 15} and file.read_text("utf-8") == "{"


def test_presets_of_an_earlier_build_become_a_file(lib):
    """They were only in the page's data before, one line each here so that they can be changed by hand."""
    build(lib, **quiet)
    file = lib / "_Player/presets.json"
    assert not file.exists()
    (lib / "_Player/info.js").write_text('window.INFO={"v":1,"presets":{"Moondrop":[1,2,3,4,5,6,7,8,9,10],"KZ":[0.5,0,0,0,0,0,0,0,0,0]}};', "utf-8")
    build(lib, **quiet)
    both = {"Moondrop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "KZ": [.5] + [0] * 9}
    assert json.loads(file.read_text("utf-8")) == both == data(lib)["presets"] and len(file.read_text("utf-8").splitlines()) == 4


@pytest.mark.parametrize("junk", ["", "window.INFO={", "window.INFO=[];"])
def test_damaged_data_of_the_last_build(lib, junk):
    build(lib, **quiet)
    (lib / "_Player/info.js").write_text(junk, "utf-8")
    build(lib, **quiet)
    assert data(lib)["presets"] == {}


TABLES = """
CREATE TABLE person (id INTEGER PRIMARY KEY, display_name TEXT);
CREATE TABLE film (id INTEGER PRIMARY KEY, title TEXT, year INTEGER);
CREATE TABLE film_credit (film_id INTEGER, person_id INTEGER, role TEXT, ord INTEGER);
CREATE TABLE album (id INTEGER PRIMARY KEY, film_id INTEGER, title TEXT, year INTEGER, notes TEXT);
CREATE TABLE track (id INTEGER PRIMARY KEY, album_id INTEGER, title TEXT);
CREATE TABLE tagged_file (audio_md5 TEXT PRIMARY KEY, track_id INTEGER, album_id INTEGER, confidence REAL);
CREATE TABLE lyric (id INTEGER PRIMARY KEY, track_id INTEGER, script TEXT, body TEXT, confidence REAL);
"""


class Catalogue:
    """A small film catalogue about the sample library."""

    def __init__(self, root):
        self.root, self.file = root, root / "db/tamil-music.db"
        self.file.parent.mkdir()
        self.run(TABLES)
        self.ids = {}
        for album in info.last(self.root / "_Player/library.js")["albums"]:
            self.ids.update({s["t"]: s["i"] for s in album["s"]})
        people = ["Vasanth", "Ajith Kumar", "Suvaladakshmi", "Mani Ratnam", "R. Madhavan", *[f"Extra {n}" for n in range(12)], "Aalayam"]
        self.many("INSERT INTO person VALUES (?, ?)", list(enumerate(people, 1)))
        self.many("INSERT INTO film VALUES (?, ?, ?)", [(1, "Aasai", 1995), (2, "Alaipayuthey", 2000)])
        self.many("INSERT INTO film_credit VALUES (?, ?, ?, ?)", [(1, 1, "director", 0), (1, 3, "actor", 1), (1, 2, "actor", 0), (1, 18, "producer", 0),
                                                                  (2, 4, "director", 0), (2, 5, "actor", 0), *[(2, 6 + n, "actor", n + 1) for n in range(12)]])
        self.many("INSERT INTO album VALUES (?, ?, ?, ?, ?)", [(1, 1, "Aasai", 1995, "word " * 200), (2, 2, "Alai Payuthey", 2000, None), (3, None, "Songs", 1990, None)])
        self.many("INSERT INTO track VALUES (?, ?, ?)", [(1, 1, "Meenamma"), (2, 2, "Snehithane"), (3, 2, "Endrendrum Punnagai")])
        self.many("INSERT INTO tagged_file VALUES (?, ?, ?, ?)", [(self.ids[t] + "0" * 16, track, album, sure) for t, track, album, sure in [
            ("Pulveli", None, 1, .75), ("Meenamma", 1, 1, .95), ("Snehithane", 2, None, .9), ("Endrendrum Punnagai", 3, 2, .9), ("Pachai Nirame", None, 3, 1)]])

    def _text(self, name):
        return (self.root / f"_Player/{name}.js").read_text("utf-8")

    def data(self, name):
        return info.last(self.root / f"_Player/{name}.js")

    def run(self, sql):
        with contextlib.closing(sqlite3.connect(self.file)) as c:
            c.executescript(sql)

    def many(self, sql, rows):
        with contextlib.closing(sqlite3.connect(self.file)) as c, c:
            c.executemany(sql, rows)


@pytest.fixture
def catalogue(own_library):
    return Catalogue(own_library.parent)


def test_films(catalogue):
    c = catalogue
    done = build(c.root, **quiet)
    found = c.data("info")
    film = lambda title: found["films"][found["songs"][c.ids[title]][0]]
    aasai = film("Meenamma")
    assert (aasai["d"], aasai["k"], aasai["p"]) == (["Vasanth"], ["Ajith Kumar", "Suvaladakshmi"], ["Aalayam"])
    assert len(aasai["n"]) <= 601 and aasai["n"].endswith("word…")
    assert found["songs"][c.ids["Meenamma"]][1:] == [] and found["songs"][c.ids["Pulveli"]][1:] == [1]
    assert film("Snehithane")["d"] == ["Mani Ratnam"] and film("Snehithane")["k"] == ["R. Madhavan", *[f"Extra {n}" for n in range(9)]]
    assert c.ids["Pachai Nirame"] not in found["songs"]  # nothing is known about its album
    assert done["films"] == 4 and done["catalogue"] == ""


def test_release_dates(catalogue):
    c = catalogue
    c.run("ALTER TABLE film ADD COLUMN release_date TEXT")
    shown = lambda: {f["t"]: f.get("r") for f in info.films(c.file, set(c.ids.values()))["films"].values()}
    c.many("UPDATE film SET release_date = ? WHERE id = ?", [("1995-09-08", 1), ("2000", 2)])
    assert shown() == {"Aasai": "1995-09-08", "Alaipayuthey": None}
    c.many("UPDATE film SET release_date = ? WHERE id = ?", [("1994-09-08", 1), ("2000-02-31", 2)])  # not its year, and no such day
    assert shown() == {"Aasai": None, "Alaipayuthey": None}


@pytest.mark.parametrize("mode", ["DELETE", "WAL"])
def test_catalogue_is_only_read(catalogue, mode):
    catalogue.run(f"PRAGMA journal_mode={mode}")
    before = (catalogue.file.stat().st_size, catalogue.file.stat().st_mtime_ns, catalogue.file.read_bytes())
    build(catalogue.root, **quiet)
    assert (catalogue.file.stat().st_size, catalogue.file.stat().st_mtime_ns, catalogue.file.read_bytes()) == before
    assert [f.name for f in catalogue.file.parent.iterdir()] == ["tamil-music.db"]
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        with info.connect(catalogue.file) as c:
            c.execute("DELETE FROM film")


def test_catalogue_with_newer_data_in_its_log(catalogue):
    c = catalogue
    with contextlib.closing(sqlite3.connect(c.file)) as writer:
        writer.execute("PRAGMA journal_mode=WAL")
        writer.execute("UPDATE person SET display_name = 'Vasanth S. Sai' WHERE id = 1")
        writer.commit()
        assert info.films(c.file, set(c.ids.values()))["films"]["1"]["d"] == ["Vasanth S. Sai"]


def test_extra_lyrics(catalogue):
    c = catalogue
    c.many("INSERT INTO lyric VALUES (?, ?, ?, ?, ?)", [
        (1, 1, "latn", "too unsure", .89), (2, 3, "taml", "தமிழ்", .95), (3, 3, "latn", "latin", .95), (4, 3, "latn", "less sure", .91), (5, 2, "latn", "not over its own", 1)])
    done = build(c.root, **quiet)
    lyrics, songs = c.data("lyrics"), {s["t"]: s for a in c.data("library")["albums"] for s in a["s"]}
    assert lyrics[c.ids["Endrendrum Punnagai"]] == "latin" and songs["Endrendrum Punnagai"]["ly"] == 2
    assert lyrics[c.ids["Snehithane"]] == "First line\nSecond line" and songs["Snehithane"]["ly"] == 1
    assert c.ids["Meenamma"] not in lyrics and "ly" not in songs["Meenamma"] and done["extra_lyrics"] == 1
    c.run("DELETE FROM lyric; INSERT INTO lyric VALUES (6, 1, 'latn', 'ninety', .9)")
    build(c.root, **quiet)
    assert c.data("lyrics")[c.ids["Meenamma"]] == "ninety" and c.ids["Endrendrum Punnagai"] not in c.data("lyrics")


@pytest.mark.parametrize("language, script", [("Tamil", "taml"), ("ta", "taml"), ("TAM", "taml"), ("Hindi", "latn"), ("", "latn")])
def test_extra_lyrics_are_in_the_script_of_the_language_tag(catalogue, make_flac, language, script):
    """English letters if the tag is missing or says something else. The other script is better than nothing."""
    c, tag = catalogue, {"LANGUAGE": language} if language else {}
    both, tamil, latin = (scan.read_audio(make_flac(c.root / f"New/{n}.flac", 3000 + n, TITLE=f"New {n}", **tag))["id"] for n in range(3))
    c.many("INSERT INTO track VALUES (?, 3, 'New')", [(n,) for n in (91, 92, 93)])
    c.many("INSERT INTO tagged_file VALUES (?, ?, 3, 1)", [(both + "0" * 16, 91), (tamil + "0" * 16, 92), (latin + "0" * 16, 93)])
    c.many("INSERT INTO lyric VALUES (?, ?, ?, ?, ?)", [(1, 91, "latn", "latn", .95), (2, 91, "taml", "taml", .95), (3, 92, "taml", "only", .9), (4, 93, "latn", "only", .9)])
    for sure in (.95, .91, .99):  # the script counts more than how sure the catalogue is, as all of these are sure enough
        c.run(f"UPDATE lyric SET confidence = {sure} WHERE id = 2")
        build(c.root, **quiet)
        lyrics = c.data("lyrics")
        assert (lyrics[both], lyrics[tamil], lyrics[latin]) == (script, "only", "only")


@pytest.mark.parametrize("trouble", ["missing", "locked", "no table", "not a database"])
def test_catalogue_in_trouble(catalogue, trouble, capsys, monkeypatch):
    c = catalogue
    c.many("INSERT INTO lyric VALUES (?, ?, ?, ?, ?)", [(1, 1, "latn", "kept", 1)])
    build(c.root, **quiet)
    before, lock = (c.data("info"), c.data("lyrics")), None
    if trouble == "missing":
        c.file.unlink()
    elif trouble == "locked":
        lock = sqlite3.connect(c.file, isolation_level=None)
        lock.execute("BEGIN EXCLUSIVE")
    elif trouble == "no table":
        c.run("DROP TABLE film_credit")
    else:
        c.file.write_bytes(b"junk" * 2000)
    monkeypatch.setattr(sys, "argv", ["build_player.py", str(c.root)])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **_: None, raising=False)
    try:
        assert build_player.main() == 0
    finally:
        if lock:
            lock.close()
    assert (c.data("info"), c.data("lyrics")) == before
    assert "The film details are those of the last build" in capsys.readouterr().out


SECTIONS = """CREATE TABLE album_section (album_id INTEGER, film_id INTEGER, wiki_title TEXT, heading TEXT, heading_norm TEXT, level INTEGER, ord INTEGER, clean_text TEXT);"""


def test_stories(catalogue):
    c = catalogue
    c.run(SECTIONS)
    c.many("INSERT INTO album_section VALUES (?, NULL, ?, ?, '', ?, ?, ?)", [
        (1, "Aasai (film)", "Plot", 2, 2, "He </script> wins."), (1, "Aasai (film)", "(lead)", 1, 1, "Aasai ( ) is a film."), (1, "Aasai (film)", "Empty", 2, 3, " "), (2, None, "Plot", 2, 1, "")])
    build(c.root, **quiet)
    found = c.data("info")
    key = found["songs"][c.ids["Meenamma"]][0]
    assert found["films"][key]["w"] == 1 and "w" not in found["films"][found["songs"][c.ids["Snehithane"]][0]]
    assert c.data("story") == {key: ["Aasai (film)", [[1, "", "Aasai is a film."], [2, "Plot", "He </script> wins."]]]} and "</script" not in c._text("story")
    c.file.write_bytes(b"junk" * 2000)
    before = c._text("story")
    build(c.root, **quiet)
    assert c._text("story") == before  # a catalogue that can't be read takes nothing away


@pytest.mark.parametrize("notes, shown", [("https://en.wikipedia.org/wiki/Aasai", False), ("Phase 2 backfill 2026-08-19: added", False), ("Other\\ Phase 2 backfill: x", False),
                                          ("Single for Valentine's Day", True), ("Recreated in Phase 2 of the series", True)])
def test_working_notes_stay_out(catalogue, notes, shown):
    c = catalogue
    c.many("UPDATE album SET notes = ? WHERE id = ?", [(notes, 1)])
    build(c.root, **quiet)
    found = c.data("info")
    assert found["films"][found["songs"][c.ids["Meenamma"]][0]].get("n") == (notes if shown else None)


def test_no_catalogue_at_all(lib):
    done = build(lib, **quiet)
    assert "films" not in data(lib) and done["catalogue"] == ""


AWKWARD = "</script><b>bold</b> <img src=x onerror=alert(1)>"


@pytest.fixture
def film_page(catalogue, open_page):
    c = catalogue
    c.many("INSERT INTO lyric VALUES (?, ?, ?, ?, ?)", [(1, 3, "latn", "Endrendrum\npunnagai", 1)])
    c.many("UPDATE album SET notes = ? WHERE id = ?", [(AWKWARD, 2)])
    build(c.root, **quiet)
    return open_page(c.root / "Player.html")


def details(page, title):
    page.js(f"HD.about(HD.songs.find(s=>s.t==={title!r}));HD.ui.show('details')")
    page.wait(f"document.querySelector('#det h3')?.textContent==={title!r}")
    return page.text("#det")[0]


def shown(page):
    return page.js("HD.view.map(r=>r.s.t).sort()")


def test_details_shows_film(film_page):
    page, unsure = film_page, "The film details are a best guess: only the album name was matched."
    text = details(page, "Meenamma")
    assert all(x in text for x in ("Vasanth", "Ajith Kumar", "Suvaladakshmi", "Aalayam", "word word")) and unsure not in text
    text = details(page, "Pulveli")
    assert unsure in text and "Vasanth" in text
    page.js("[...document.querySelectorAll('#det .nm')].find(b=>b.textContent==='Ajith Kumar').click()")
    page.wait("!!HD.query.pick.act")
    assert shown(page) == ["Meenamma", "Pulveli"]
    assert "Film" not in details(page, "Pachai Nirame")


def test_film_filters_and_columns(film_page):
    page = film_page
    assert page.js("[...HD.FILTERS.dir.of(HD.songs.find(s=>s.t==='Snehithane'))]") == ["Mani Ratnam"]
    page.js("HD.only('dir','Mani Ratnam')")
    assert shown(page) == ["Endrendrum Punnagai", "Snehithane"]
    row = "HD.view.find(r=>r.s.t==='Snehithane')"
    assert page.js(f"HD.COLUMNS.dir.of({row})") == "Mani Ratnam" and page.js(f"HD.COLUMNS.act.of({row})").startswith("R. Madhavan, Extra 0")


def test_search_finds_cast(film_page):
    page = film_page
    for words, songs in (("madhavan", ["Endrendrum Punnagai", "Snehithane"]), ("ajith", ["Meenamma", "Pulveli"]), ("vasanth", ["Meenamma", "Pulveli"])):
        page.js(f"HD.setWords('{words}')")
        assert shown(page) == songs


def test_awkward_film_text(film_page):
    assert AWKWARD in details(film_page, "Snehithane")
    assert film_page.js("document.querySelectorAll('#det b,#det img[src=x]').length") == 0


def test_lyrics_from_the_catalogue(film_page):
    page = film_page
    for title, line in (("Endrendrum Punnagai", True), ("Snehithane", False)):
        page.js(f"HD.play([HD.songs.find(s=>s.t==='{title}')],0);HD.ui.show('lyrics')")
        page.wait(f"document.querySelector('#lyr').textContent.includes('{'punnagai' if line else 'First line'}')")
        assert ("From the catalogue" in page.text("#lyr")[0]) == line


def test_catalogue_with_empty_checksums(catalogue):
    c = catalogue
    c.run("CREATE TABLE t2 (audio_md5 TEXT, track_id INTEGER, album_id INTEGER, confidence REAL); INSERT INTO t2 SELECT * FROM tagged_file;"
          "INSERT INTO t2 VALUES (NULL, 1, 1, 1), ('', 1, 1, 1); DROP TABLE tagged_file; ALTER TABLE t2 RENAME TO tagged_file; INSERT INTO lyric VALUES (1, 1, 'latn', 'words', 1)")
    assert build(c.root, **quiet)["extra_lyrics"] == 1
