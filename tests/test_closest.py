"""Searches that miss: initials, words without weight, a letter that is wrong, and one word too many."""
import pytest

from browser import made_up


def song(n, title, *singers, by="A. R. Rahman", **more):
    return {"i": f"s{n}", "f": f"{n}.flac", "t": title, "a": list(singers), "c": [by], "n": n, "d": 200, **more}


ALBUMS = [
    {"p": "Tamil/Roja (1992)", "t": "Roja", "y": "1992", "by": ["A. R. Rahman"], "s": [song(1, "Chinna Chinna Aasai", "Minmini"), song(2, "Kaadhal Rojave", "S. P. Balasubrahmanyam", "Sujatha")]},
    {"p": "Tamil/Sillunu Oru Kaadhal (2006)", "t": "Sillunu Oru Kaadhal", "y": "2006", "by": ["A. R. Rahman"], "s": [song(3, "Munbe Vaa", "Shreya Ghoshal", "Naresh Iyer")]},
    {"p": "Tamil/Naan (1985)", "t": "Naan", "y": "1985", "by": ["Ilaiyaraaja"], "s": [song(4, "Oru Naal", "S. P. Balasubrahmanyam", "S. Janaki", by="Ilaiyaraaja"), song(5, "Then Poove", "S. Janaki", by="Ilaiyaraaja")]},
    {"p": "Tamil/Songs of the Rain (1999)", "t": "Songs of the Rain", "y": "1999", "by": ["Deva"], "s": [song(6, "Mazhai", "Hariharan", by="Deva")]}]


@pytest.fixture
def page(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "lib", ALBUMS))
    p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}1")
    return p


def found(page, words):
    page.js(f"HD.setWords({words!r}); 1")
    return page.js("HD.view.map(r => r.s.t)"), page.js("(HD.view.parts || []).map(p => p[1])")


@pytest.mark.parametrize("words, titles", [("spb", ["Kaadhal Rojave", "Oru Naal"]), ("arr", ["Chinna Chinna Aasai", "Kaadhal Rojave", "Munbe Vaa"]), ("janaki spb 1985", ["Oru Naal"])])
def test_initials(page, words, titles):
    got, parts = found(page, words)
    assert sorted(got) == sorted(titles) and parts == []


def test_initials_elsewhere(page):
    assert page.js("HD.lookUp('spb').people.map(p => p.name)") == ["S. P. Balasubrahmanyam"]
    # they are not taken for the sound of a word
    assert page.js("HD.songs.filter(s => HD.lookUp('spp').songs.includes(s)).length") == 0


def test_words_without_weight(page):
    assert found(page, "songs from roja") == (["Chinna Chinna Aasai", "Kaadhal Rojave"], ["Nothing has all of these words. Without “songs from”"])
    # those with all of the words come first
    titles, parts = found(page, "the rain")
    assert titles == ["Mazhai"] and parts == []
    titles, parts = found(page, "spb songs")
    assert sorted(titles) == ["Kaadhal Rojave", "Oru Naal"] and parts == ["Nothing has all of these words. Without “songs”"]


def test_a_letter_that_is_wrong(page):
    assert found(page, "munbey vaa") == (["Munbe Vaa"], ["Nothing has all of these words. Spelled almost like this"])
    assert found(page, "munke vaa")[0] == ["Munbe Vaa"]
    assert found(page, "xunbe")[0] == []  # the first letter has to be right


def test_one_word_too_many(page):
    titles, parts = found(page, "minmini xqzzt")
    assert titles == ["Chinna Chinna Aasai"] and parts == ["Nothing has all of these words. With “minmini”, without “xqzzt”"]
    assert found(page, "xqzzt zzqx") == ([], [])


def test_ctrl_k(page):
    page.press("k", ctrl=True)
    page.set("#pal input", "munbey vaa")
    assert "Spelled almost like this" in page.text("#pal h3") and any("Munbe Vaa" in t for t in page.text("#pal .res button"))
    assert page.errors == []


def test_typing(page):
    """The songs follow each letter, and the lists of the filters when it rests."""
    page.js("window.drawn_ = []; { const was = HD.refresh; HD.refresh = (...k) => { drawn_.push(k.join()); was(...k) } } 1")
    page.set("#q", "roj")
    assert page.js("HD.view.length") == 2
    page.set("#q", "roja")
    page.wait("document.querySelector('.fr .num') && history.state.words === 'roja'")
    assert page.errors == []
