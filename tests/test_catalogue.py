"""The library as the server reads it for agents (catalogue.py). Words find the same songs there as in the page."""
import json
import os
import time

import pytest

from browser import made_up
from catalogue import Catalogue, joined_names, person_key
from homes import album

FILMS = {"films": {"1": {"t": "Roja", "y": 1992, "d": ["Mani Ratnam"], "k": ["Arvind Swamy", "Madhoo"]}}, "songs": {"Tamil/Roja#1": ["1"], "Tamil/Roja#2": ["1", 1]}}


def many():
    rahman = album("Roja", "1992", songs=2, by="A. R. Rahman")
    rahman["s"][0].update(t="Kaadhal Rojaave", a=["S. P. Balasubrahmanyam", "K. S. Chithra"], l=["Vairamuthu"], g=["Soundtrack"], ly=1)
    old = album("Mouna Ragam", "1986", songs=2, by="Ilaiyaraaja")
    old["s"][0].update(t="நிலாவே வா", a=["S.P. Balasubrahmanyam"])
    return [rahman, old, album("Kadhal", "2004", songs=1, by="Joshua Sridhar"), album("Dil", "1990", songs=1, by="Anand", folder="Other/Hindi/Dil"),
            album("Loose", "", songs=1, by="Nobody", folder="_Duplicates/Loose")]


def write(folder, albums, info=None):
    (folder / "library.js").write_text("window.LIBRARY=" + json.dumps({"v": 1, "built": "x", "albums": albums}), "utf-8")
    if info is not None:
        (folder / "info.js").write_text("window.INFO=" + json.dumps(info), "utf-8")


@pytest.fixture
def made(tmp_path):
    html = made_up(tmp_path / "lib", many())
    write(html.parent / "_Player", many(), FILMS)
    return html


@pytest.fixture
def cat(made):
    return Catalogue(made.parent / "_Player")


def test_songs_have_their_album(cat):
    s = cat.by_id()["Tamil/Roja#1"]
    assert (s.title, s.album.title, s.album.year, s.language) == ("Kaadhal Rojaave", "Roja", 1992, "Tamil")
    assert (s.singers, s.composers, s.lyricists, s.genres) == (["S. P. Balasubrahmanyam", "K. S. Chithra"], ["A. R. Rahman"], ["Vairamuthu"], ["Soundtrack"])
    assert s.seconds == 200 and s.has_lyrics and not cat.by_id()["Tamil/Roja#2"].has_lyrics
    assert s in s.album.songs and [a.title for a in cat.albums()] == ["Roja", "Mouna Ragam", "Kadhal", "Dil"]


def test_films(cat):
    one, two, other = (cat.by_id()[i] for i in ("Tamil/Roja#1", "Tamil/Roja#2", "Tamil/Kadhal#1"))
    assert one.film["d"] == ["Mani Ratnam"] and one.film_sure and two.film and not two.film_sure
    assert other.film is None and one.album.film is one.film


def test_the_language_is_the_first_folder(cat):
    assert cat.by_id()["Other/Hindi/Dil#1"].language == "Hindi"


def test_hidden_folders_are_known_and_not_offered(cat):
    assert "_Duplicates/Loose#1" in cat.by_id() and all(not s.album.path.startswith("_") for s in cat.songs())
    assert cat.by_id()["_Duplicates/Loose#1"].album.year is None


def test_a_new_library_is_seen(cat, made):
    assert len(cat.songs()) == 6
    write(made.parent / "_Player", [album("Gentleman")])
    assert {s.album.title for s in cat.songs()} == {"Gentleman"} and "Tamil/Roja#1" not in cat.by_id()


def test_a_library_that_can_not_be_read_stays_as_it_was(cat, made):
    cat.songs()
    (made.parent / "_Player/library.js").write_text("window.LIBRARY={", "utf-8")
    assert len(cat.songs()) == 6
    os.remove(made.parent / "_Player/library.js")
    assert len(cat.songs()) == 6


def test_no_library_yet(tmp_path):
    empty = Catalogue(tmp_path)
    assert empty.songs() == [] and empty.by_id() == {} and empty.albums() == [] and empty.people({}) == {} and empty.search("x") == []


def test_joined_names():
    assert joined_names({"a": {"to": "b"}, "b": {"to": "c"}, "x|y": {"no": 1}}) == {"a": "c", "b": "c"}
    assert set(joined_names({"a": {"to": "b"}, "b": {"to": "a"}})) <= {"a", "b"}  # a circle ends
    assert person_key("S. P. Bala", {}) == person_key("S.P. Bala", {}) == "s p bala" and person_key("S.P. Bala", {"s p bala": "spb"}) == "spb"


def test_people(cat):
    people = cat.people({})
    spb = people["s p balasubrahmanyam"]  # written in two ways
    assert sorted(s.id for s in spb.sung) == ["Tamil/Mouna Ragam#1", "Tamil/Roja#1"] and spb.composed == []
    assert [s.id for s in people["a r rahman"].composed] == ["Tamil/Roja#1", "Tamil/Roja#2"] and people["a r rahman"].name == "A. R. Rahman"
    assert people["vairamuthu"].written and len(people["mani ratnam"].directed) == 2 and len(people["madhoo"].acted) == 2
    one = cat.people({"anand": "ilaiyaraaja"})
    assert "anand" not in one and len(one["ilaiyaraaja"].composed) == 3 and one["ilaiyaraaja"].name == "Ilaiyaraaja"


WORDS = ["kadhal", "kaadhal rojave", "காதல்", "நிலாவே", "spb", "s p b", "sp", "rahman", "a r rahman", "ar rahman", "1992 roja", "mani ratnam", "arvind", "ilayaraja", "ROJA!", "nothing like it", "duplicates", "ojaav", "imbe"]


def test_finds_what_the_page_finds(made, cat, open_page):
    """The exact ones, and those that sound the same. The near misses of the page (HD.closest) are left out."""
    page = open_page(made)
    page.wait("HD.songs?.length === 6")
    for words in WORDS:
        page.js(f"HD.setWords({json.dumps(words)}); 1")
        page.wait(f"HD.query.words === {json.dumps(words)}")
        want = page.js("HD.view.map(r => r.s).filter(s => s && s.near_ !== s.hit_).map(s => s.i)")
        assert sorted(s.id for s in cat.search(words)) == sorted(want), words
    assert cat.search("") == [] and cat.search(" -! ") == []
    assert cat.search("kadhal")[0].album.title == "Kadhal"  # spelled so, before those that only sound like it


def test_speed(tmp_path):
    write(tmp_path, [album(f"Film {n}", str(1960 + n % 60), songs=10, by=f"Composer {n % 90}") for n in range(1400)])
    big = Catalogue(tmp_path)
    assert len(big.songs()) == 14_000
    big.search("film")
    start = time.perf_counter()
    assert big.search("kadhal") == [] and len(big.search("film 7")) >= 10
    assert time.perf_counter() - start < .4
