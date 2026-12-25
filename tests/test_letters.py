"""The strip of letters beside a long list: what it shows, where it goes, and when it stays away."""
import json

import pytest

from browser import made_up

SONGS, ALBUMS, FILTER = (f".pane[data-k={k}] " for k in ("songs", "albums", "filter"))
NAMES = ["Émile", "3", "'96", "Øre", "Ooty", "\u200bBala", "Zeni", "காதல்", "塔塔", *(f"Ka{x}{n}" for x in "dlnr" for n in range(20)), *(f"Ki{n}" for n in range(30)),
         *(f"{x}aru" for x in "ACDLMNPRSTV")]


def song(i, title, year, seconds, singer):
    return {"i": i, "f": f"{i}.flac", "t": title, "a": [singer], "c": ["Deva"], "d": seconds, "n": 1}


@pytest.fixture(scope="module")
def names(tmp_path_factory):
    return made_up(tmp_path_factory.mktemp("letters"), [
        {"p": f"Tamil/{n}", "t": name, "y": str(1960 + n % 60) if n % 10 else "", "by": ["Deva"], "s": [song(f"s{n}", f"T{n}", "", 30 + 5 * n, f"{name} {n}")]}
        for n, name in enumerate(NAMES)])


@pytest.fixture
def page(names, open_page):
    return open_page(names)


def strip(page, panel=SONGS):
    return "".join(page.text(f"{panel}.abc:not([hidden]) span:not(.no)"))


def on(page, panel=SONGS):
    return page.text(f"{panel}.abc .on")


def place(page, letter, panel=SONGS):
    return page.js(f"""(()=>{{const r=[...document.querySelectorAll({json.dumps(panel + '.abc span')})].find(e=>e.textContent==={json.dumps(letter)}).getBoundingClientRect();
        return [r.x+r.width/2,r.y+r.height/2]}})()""")


def click(page, letter, panel=SONGS):
    page.drag_by(*place(page, letter, panel), 0, 0)


def top(page):
    """The album of the first song on screen."""
    return page.js("""(()=>{const t=document.querySelector('.pane[data-k=songs] .vs').getBoundingClientRect().top;
        return [...document.querySelectorAll('.pane[data-k=songs] .tr')].find(e=>e.getBoundingClientRect().bottom>t+4).song.al.t})()""")


def test_letters_of_the_albums(page):
    assert strip(page) == "#ABCDEKLMNOPRSTVZஅ" and on(page) == ["#"]
    assert "Q" in page.text(SONGS + ".abc .no")
    click(page, "K")
    assert top(page) == "Kad0" and on(page) == ["K"]
    click(page, "Q")  # nothing begins with it: the nearest letter
    assert on(page) == ["R"]
    click(page, "அ")  # the list ends before it can be on top
    assert on(page) == ["அ"]
    page.js("document.querySelector('.pane[data-k=songs] .vs').scrollTop = 0")
    page.wait("document.querySelector('.pane[data-k=songs] .abc .on').textContent === '#'")


def test_the_marks_fit_the_order(page):
    for names in (sorted(NAMES), NAMES):
        marks = page.js(f"""(()=>{{const c=new Intl.Collator('en',{{sensitivity:'base',numeric:true}}).compare,l={json.dumps(names)}.sort(c);
            return [false,true].map(b=>HD.letterMarks([...(b?l.reverse():l),''],b).filter(m=>m.n).map(m=>[m.k,m.i,m.n]))}})()""")
        for way in marks:
            end = 0
            for _, start, count in way:
                assert start == end
                end += count
            assert end == len(NAMES) + 1 and way[-1][0] == "…"
        assert ["O", 2] in [[k, n] for k, _, n in marks[0]] and ["B", 1] in [[k, n] for k, _, n in marks[0]]


def test_the_other_way_round(page):
    page.js("HD.sortBy('al')")
    assert strip(page) == "அZVTSRPONMLKEDCBA#"
    click(page, "K")
    assert top(page).startswith("Ki") and on(page) == ["K"]


def test_parts_of_a_letter(page):
    x, y = place(page, "K")
    page._mouse("mouseMoved", x, y)
    page.wait("document.querySelectorAll('#parts button').length > 1")
    assert page.text("#parts .m")[0] == "K · 110 songs"
    assert page.text("#parts b") == ["Kad", "Kal", "Kan", "Kar", "Ki"] and page.text("#parts .num") == ["20", "20", "20", "20", "30"]
    page.tap("#parts button", 2)
    assert top(page) == "Kan0" and page.js("document.querySelector('#parts .on b').textContent") == "Kan"
    page._mouse("mouseMoved", x + 600, y)
    page.wait("!document.getElementById('parts')")


def test_dragging(page):
    (x, y), (_, to) = place(page, "A"), place(page, "K")
    page._mouse("mousePressed", x, y, button="left", clickCount=1)
    page._mouse("mouseMoved", x + 90, to, button="left", buttons=1)
    assert page.text("#letter b") == ["K"] and "110 songs" in page.text("#letter")[0] and top(page) == "Kad0"
    page._mouse("mouseReleased", x + 90, to, button="left", clickCount=1)
    assert not page.js("!!document.getElementById('letter')")


def test_keys(page):
    page.tap(SONGS + ".tr", 1)
    page.press("K", shift=True)
    assert top(page) == "Kad0" and page.js("HD.selected()[0].s.al.t") == "Kad0"
    page.press("K", shift=True)
    assert top(page) == "Kal0" and page.text("#letter b") == ["Kal"]
    page.press("Q", shift=True)
    assert top(page) == "Kal0"
    page.js("document.getElementById('q').focus()")
    page.press("K", shift=True)  # in the search box it is a letter
    assert page.js("document.getElementById('q').value") == "K"
    page.wait("!document.getElementById('letter')")


def test_without_a_strip_the_letter_does_what_it_did(page):
    page.js("HD.setWords('T12')")
    assert strip(page) == ""
    page.js("HD.ui.show('songs')")
    shown = page.js("HD.ui.shown('queue')")
    page.press("Q", shift=True)
    assert page.js("HD.ui.shown('queue')") != shown


def test_years_and_minutes(page):
    page.js("HD.sortBy('y')")
    assert page.text(SONGS + ".abc span") == ["60s", "70s", "80s", "90s", "00s", "10s", "…"]
    click(page, "90s")
    assert page.js("document.querySelector('.pane[data-k=songs] .abc .on').textContent") == "90s"
    page.js("HD.sortBy('d')")
    assert page.text(SONGS + ".abc span")[:3] == ["0", "1", "2"] and page.text(SONGS + ".abc span")[-1] == "10+"
    page.js("HD.sortBy('q')")
    assert strip(page) == ""


def test_headings_stand_over_their_columns(page):
    apart = """(()=>{const h=[...document.querySelectorAll('.pane[data-k=songs] .hd>*')],r=[...document.querySelector('.pane[data-k=songs] .tr').children];
        return Math.max(...h.map((e,i)=>Math.abs(e.getBoundingClientRect().x-r[i].getBoundingClientRect().x)))})()"""
    for column in ("al", "y", "q", "t"):
        page.js(f"HD.sortBy('{column}')")
        assert page.js(apart) < 1.5, column


def test_a_rating_does_not_break_the_marks(page):
    page.js("HD.songs.slice(0, 9).forEach((s, i) => HD.rate([s], 1 + i % 5));HD.sortBy('r')")
    before = page.text(SONGS + ".abc span")
    assert before == ["5★", "4★", "3★", "2★", "1★", "…"]
    page.js("HD.rate([HD.view[60].s], 3)")
    page.js("HD.refresh('songs')")
    assert page.text(SONGS + ".abc span") == before


def test_albums(page):
    page.tab("Albums")
    page.wait("!!document.querySelector('.pane[data-k=albums] .abc:not([hidden])')")
    click(page, "M", ALBUMS)
    assert on(page, ALBUMS) == ["M"]
    seen = page.js("""(()=>{const v=document.querySelector('.pane[data-k=albums] .vs').getBoundingClientRect();
        return [...document.querySelectorAll('.pane[data-k=albums] .al')].filter(e=>{const r=e.getBoundingClientRect();return r.top>v.top-3&&r.top<v.bottom}).map(e=>e.album.t)})()""")
    assert "Maru" in seen
    page.set(ALBUMS + "select", "Newest first")
    assert page.text(ALBUMS + ".abc span")[:2] == ["10s", "00s"]


def test_a_long_list_in_filter(page):
    page.set(FILTER + "select", "a")
    assert strip(page, FILTER) == ""  # most songs first
    page.click(FILTER + ".order")
    page.wait("!!document.querySelector('.pane[data-k=filter] .abc:not([hidden])')")
    click(page, "K", FILTER)
    assert page.js("""(()=>{const t=document.querySelector('.pane[data-k=filter] .vs').getBoundingClientRect().top;
        return [...document.querySelectorAll('.pane[data-k=filter] .fr')].find(e=>e.getBoundingClientRect().bottom>t+4).innerText})()""").startswith("Kad0")


def test_it_can_be_turned_off(page):
    page.js("HD.settings('library')")
    page.click("#letters")
    assert strip(page) == "" and page.js("HD.store.get('settings').letters") is False
    page.click("#letters")
    assert strip(page).startswith("#AB")
    assert page.errors == []
