"""Words in the search box that are a filter: "80s", "unplayed", "hindi", "5 stars"."""
import pytest

from browser import made_up

CHIPS = "#chips button"


def album(folder, title, year, by, *songs):
    return {"p": folder, "t": title, "y": year, "by": [by],
            "s": [{"i": f"{folder}#{n}", "f": f"{n}.flac", "t": t, "a": ["Janaki"], "c": [by], "n": n, "d": 200} for n, t in enumerate(songs, 1)]}


ALBUMS = [album("Tamil/Rain", "Rain", "1985", "Ilaiyaraaja", "One", "Two", "Three"),
          album("Tamil/Snow", "Snow", "1992", "Ilaiyaraaja", "Four"),
          album("Tamil/Wind", "Wind", "2021", "Anirudh", "Five"),
          album("Other/Hindi/Sun", "Sun", "1988", "Rahman", "Six"),
          album("Tamil/Jeans", "Jeans - Hindi", "1998", "Rahman", "Seven"),
          album("Tamil/Moon", "Moon", "1999", "Deva", "Calm Sea")]


@pytest.fixture
def page(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "lib", ALBUMS))
    p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}1")
    p.js("HD.store.change('plays', () => ({'Tamil/Rain#1': [3, 1700000000]}), {}); HD.store.change('fav', () => ['Tamil/Rain#2', 'Tamil/Snow#1'], []);"
         "HD.store.change('rate', () => ({'Tamil/Rain#2': 5, 'Tamil/Rain#3': 4}), {}); 1")
    return p


def titles(page):
    return sorted(page.js("HD.view.map(r => r.s.t)"))


def search(page, words):
    page.set("#q", words)
    return titles(page)


@pytest.mark.parametrize("words, want, chips", [
    ("ilaiyaraaja 80s", ["One", "Three", "Two"], ["1980s"]),
    ("80's ilaiyaraaja", ["One", "Three", "Two"], ["1980s"]),
    ("1980s", ["One", "Six", "Three", "Two"], ["1980s"]),
    ("80s 90s ilaiyaraaja", ["Four", "One", "Three", "Two"], ["1980s", "1990s"]),
    ("20s", ["Five"], ["2020s"]),
    ("ilaiyaraaja 80s unplayed", ["Three", "Two"], ["1980s", "Never played"]),
    ("Never Played ilaiyaraaja", ["Four", "Three", "Two"], ["Never played"]),
    ("played", ["One"], ["Played"]),
    ("favourites", ["Four", "Two"], ["Favourites"]),
    ("favorite 90s", ["Four"], ["Favourites", "1990s"]),
    ("5 stars", ["Two"], ["★★★★★"]),
    ("janaki 4 star", ["Three"], ["★★★★"]),
    ("tamil 80s", ["One", "Three", "Two"], ["Tamil", "1980s"]),
    ("ilayaraja 80s", ["One", "Three", "Two"], ["1980s"]),  # a name that only sounds like it
])
def test_a_word_that_is_a_filter(page, words, want, chips):
    assert search(page, words) == want
    assert page.text(CHIPS) == chips and page.errors == []


@pytest.mark.parametrize("words", ["40s", "1985", "french", "rain", "star", "calm"])
def test_other_words_stay_words(page, words):
    """No song is from the forties, none is French, and nothing was measured, so there is no filter to offer."""
    search(page, words)
    assert page.text(CHIPS) == []


def test_a_chip_takes_its_word_along(page):
    search(page, "ilaiyaraaja 80s never played")
    page.click(CHIPS, 1)
    assert page.js("document.querySelector('#q').value") == "ilaiyaraaja 80s" and titles(page) == ["One", "Three", "Two"]
    page.click(CHIPS)
    assert page.js("document.querySelector('#q').value") == "ilaiyaraaja" and len(titles(page)) == 4 and page.text(CHIPS) == []


def test_a_title_comes_first(page):
    """An album has "Hindi" in its name. It is found, and the language is one click away."""
    assert search(page, "rahman hindi") == ["Seven"]
    assert page.text(CHIPS) == ["Language: Hindi"]
    page.click(CHIPS)
    assert titles(page) == ["Six"] and page.js("document.querySelector('#q').value") == "rahman"
    assert page.text(CHIPS) == ["Language: Hindi"]
    page.click(CHIPS)
    assert titles(page) == ["Seven", "Six"] and page.text(CHIPS) == []


def test_a_title_that_does_not_fit_the_rest(page):
    """No song of the eighties has "Hindi" in its name, so it can only be the language."""
    assert search(page, "hindi 80s") == ["Six"]
    assert page.text(CHIPS) == ["Hindi", "1980s"]


def test_with_the_filter_panel(page):
    """What was typed is marked there too, and a click there goes on from it."""
    row = "[...document.querySelectorAll('.sec')[1].querySelectorAll('.fr')].find(r => r.querySelector('.cut').textContent === '{}')"
    search(page, "ilaiyaraaja 80s")
    page.js("new Promise(r => setTimeout(r, 250))")  # the filters wait until the typing rests
    assert page.js(f"{row.format('1980s')}.classList.contains('on')") and not page.js(f"{row.format('All')}.classList.contains('on')")
    page.js(f"{row.format('1990s')}.querySelector('.cut').click()")
    assert titles(page) == ["Four"] and page.js("document.querySelector('#q').value") == "ilaiyaraaja" and page.text(CHIPS) == ["Decade: 1990s"]
    search(page, "ilaiyaraaja 80s")
    assert len(titles(page)) == 4  # both decades, as when two are picked
    page.js("HD.query.pick = {}; HD.setWords('80s'); HD.setPick('dec', '1980s')")
    assert len(titles(page)) == 8 and page.js("document.querySelector('#q').value") == ""  # a second click on it lets go


def test_kept_with_a_saved_search(page):
    search(page, "ilaiyaraaja 80s unplayed")
    page.js("HD.store.change('smart', l => [...l, {name: 'Old', view: 'songs', sort: '0', q: HD.query.words}], []); HD.setWords(''); 1")
    page.reload()
    page.js("HD.openSearch(HD.store.get('smart').find(l => l.name === 'Old'))")
    assert titles(page) == ["Three", "Two"] and page.text(CHIPS) == ["1980s", "Never played"]


def test_what_is_played_stays_until_the_next_search(page):
    search(page, "ilaiyaraaja unplayed")
    page.js("HD.store.change('plays', p => ({...p, 'Tamil/Rain#2': [1, 1700000001]}), {}); 1")
    assert titles(page) == ["Four", "Three", "Two"]
    assert search(page, "ilaiyaraaja unplayed 80s") == ["Three"]


def test_a_new_favourite_shows_up(page):
    search(page, "favourites")
    page.js("HD.love([HD.songs.find(s => s.t === 'Five')], true)")
    assert titles(page) == ["Five", "Four", "Two"]


def test_in_a_playlist(page):
    page.js("HD.addToList('Mine', HD.songs.filter(s => ['One', 'Four', 'Six'].includes(s.t))); HD.setSource({kind: 'list', name: 'Mine'})")
    assert search(page, "80s") == ["One", "Six"]


def test_calm_and_lively_once_measured(open_page, tmp_path):
    songs = [album("Tamil/A", "Film", "1990", "Deva", *(f"Song {n}" for n in range(1, 10)))]
    page = open_page(made_up(tmp_path / "lib", songs))
    page.js("HD.store.change('mood', () => Object.fromEntries(HD.songs.map((s, i) => [s.i, [1000 + i * 10, 500]])), {}); 1")
    assert search(page, "deva calm") == ["Song 1", "Song 2", "Song 3"] and page.text(CHIPS) == ["Calm"]
    assert search(page, "lively") == ["Song 7", "Song 8", "Song 9"]


def test_in_the_palette(page):
    songs = "HD.lookUp({!r}).songs.map(s => s.t).sort()".format
    assert page.js(songs("ilaiyaraaja 80s unplayed")) == ["Three", "Two"]
    assert page.js(songs("favourites")) == ["Four", "Two"]
    assert page.js(songs("rahman hindi")) == ["Seven"]
    assert page.js("HD.lookUp('ilaiyaraaja 80s').albums.map(a => a.t)") == ["Rain"]
    page.press("k", ctrl=True)
    page.set("#pal input", "ilaiyaraaja 80s unplayed")
    assert page.text("#pal .res h3")[0] == "Songs: 1980s, Never played"
    page.press("ArrowUp")
    page.press("Enter")
    assert titles(page) == ["Three", "Two"] and page.text(CHIPS) == ["1980s", "Never played"] and page.errors == []


def test_the_new_filters(page):
    counts = "HD.counts({!r}).map(c => [c.name, c.n])".format
    assert page.js(counts("fav")) == [["Favourites", 2], ["Not a favourite", 6]] and page.js(counts("heard")) == [["Played", 1], ["Never played", 7]]
    page.js("HD.leaveOut('heard', 'Played')")
    assert len(titles(page)) == 7 and page.text(CHIPS) == ["Not: Played"]
    page.js("HD.setSource({kind: 'library'}); HD.setPick('fav', 'Favourites')")
    assert page.text(CHIPS) == ["Favourites"]
