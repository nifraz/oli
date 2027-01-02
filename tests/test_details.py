"""The Details panel: facts beside the cover, groups on few lines, and the songs and albums below them."""
import json

import pytest

from browser import made_up
from test_layout import wheel
from test_look import look

PLACES = [{"name": "One", "cols": [{"w": 60, "p": [{"k": "songs", "h": 1}]}, {"w": 40, "p": [{"k": "queue", "h": 50}, {"k": "details", "h": 50}]}]}]


@pytest.fixture
def page(tmp_path, open_page):
    """Gokulam with 9 songs, and 12 more albums by its composer. Two copies of one of them."""
    song = lambda p, n, c="Sirpy": {"i": f"{p}{n}", "f": f"0{n} - Song {n}.flac", "t": f"{p} song {n}", "a": ["Unni Menon", "P. Susheela"], "c": [c], "g": ["Soundtrack"], "d": 200 + n, "n": n, "m": 1.75e9, "ra": -6.53, "rt": -5.7}
    album = lambda p, y, k, folder=None, c="Sirpy": {"p": folder or f"Tamil/1990s/{p} ({y}) - ACD", "t": p, "y": y, "q": "16-44.1", "o": "Lahari Audio", "s": [song(folder or p, n, c) for n in range(1, k + 1)]}
    p = open_page(made_up(tmp_path / "x", [album("Gokulam", "1993", 9), album("Alone", "1999", 1, c="Deva"), album("Film 1", "1991", 6, "copy"), *(album(f"Film {n}", str(1990 + n), 3) for n in range(1, 13))]))
    p.js(f"""HD.store.put('ui', {{...HD.store.get('ui', {{}}), homed: true, cur: 0, layouts: {json.dumps(PLACES)}}}); HD.ui.reload();
        for (const s of HD.albums.find(a => a.t === 'Gokulam').s) {{ s.sure = true; s.film = {{t: 'Gokulam', y: 1993, d: ['Vikraman'], k: ['Arjun', 'Bhanupriya'], p: ['R. B. Choudary']}} }}""")
    return p


def about(page, album="Gokulam", n=0):
    page.js(f"HD.about(HD.albums.find(a => a.t === {json.dumps(album)}).s[{n}])")


def facts(page):
    """name -> text, for every fact on the panel."""
    return page.js("Object.fromEntries([...document.querySelectorAll('#det dd .part')].map(e => [e.dataset.n, e.textContent]))")


def lines(page, where):
    return page.js(f"[...document.querySelectorAll('#det {where} dt')].map(e => [e.textContent, e.nextSibling.textContent])")


def titles(page):
    return page.text("#detsongs .sg .cut")


def test_people_are_beside_the_cover(page):
    page.size(1400, 928)
    about(page)
    assert [x[0] for x in lines(page, ".who")][:3] == ["Singers", "Music", "Director"]
    got = look(page, "({cover: box('#det .big'), who: box('#det .who'), facts: box('#det .facts'), head: box('#det .head')})")
    assert got["who"]["l"] > got["cover"]["r"] and got["who"]["b"] <= got["cover"]["b"] + 3
    assert got["cover"]["b"] - got["head"]["b"] < 22  # less than a line is left empty
    assert abs(got["facts"]["l"] - got["cover"]["l"]) <= 1 and 0 < got["facts"]["t"] - got["cover"]["b"] <= 16


def test_groups_share_a_line(page):
    about(page)
    assert lines(page, "")[3:] == [
        ["Cast", "Arjun, Bhanupriya"], ["Film", "Soundtrack · produced by R. B. Choudary · Lahari Audio"], ["Sound", "16-bit / 44.1 kHz · 3:21"], ["Volume", "−6.5 dB album · −5.7 dB song"],
        ["Played", "Never · added " + page.js("new Date(1.75e12).toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric'})")], ["File", "01 - Song 1.flacTamil/1990s/Gokulam (1993) - ACD"]]
    got = facts(page)
    assert (got["Genre"], got["Label"], got["Producer"], got["Length"], got["Folder"]) == ("Soundtrack", "Lahari Audio", "R. B. Choudary", "3:21", "Tamil/1990s/Gokulam (1993) - ACD")
    about(page, "Alone")
    assert ["Genre", "Soundtrack · Lahari Audio"] in lines(page, "")


def test_many_singers_leave_no_hole(page):
    page.size(1400, 928)
    page.js("HD.albums.find(a => a.t === 'Gokulam').s[0].a = Array.from({length: 14}, (_, i) => 'A Long Singer Name ' + i)")
    about(page)
    got = look(page, "({cover: box('#det .big'), head: box('#det .head'), facts: box('#det .facts')})")
    assert got["head"]["b"] <= got["cover"]["b"] + 3 and got["facts"]["t"] - got["cover"]["b"] <= 16
    assert lines(page, ".facts")[0][0] == "Singers"


def test_songs_of_the_album(page):
    page.size(1400, 1400)
    about(page, n=2)
    assert titles(page) == [f"Gokulam song {n}" for n in range(1, 10)] and page.text("#detsongs .sg.on .cut") == ["Gokulam song 3"]
    page.js("[...document.querySelectorAll('#detsongs .sg')][4].click()")
    assert page.text("#det h3") == ["Gokulam song 5"] and page.text("#detsongs .sg.on .cut") == ["Gokulam song 5"]
    page.tap("#detsongs .sg", 6, clicks=2)
    assert page.js("[HD.state.queue.length, HD.state.pos]") == [9, 6]
    about(page, "Alone")
    assert titles(page) == []


ROWS = "[...document.querySelectorAll('#detsongs .sg')].map(b => Math.round(b.getBoundingClientRect().top))"
PLAYS = "[HD.state.queue.length, HD.state.pos]"


def press(page, x, y, count=1):
    for kind in ("mousePressed", "mouseReleased"):
        page._mouse(kind, x, y, button="left", clickCount=count)


@pytest.fixture
def uneven(page):
    """Every second song has many singers, so its facts are much taller."""
    page.size(1400, 928)
    page.js("HD.albums.find(a => a.t === 'Gokulam').s.forEach((s, i) => { if (i % 2) s.a = Array.from({length: 24}, (_, k) => 'A Long Singer ' + k) })")
    about(page)
    return page


def test_rows_never_move(uneven):
    page, rows = uneven, uneven.js(ROWS)
    page.js("window.kept_ = [...document.querySelectorAll('#detsongs .sg')]; 1")
    for n in (1, 2, 3, 0):
        press(page, *page.at("#detsongs .sg", n))
        assert page.text("#det h3") == [f"Gokulam song {n + 1}"] == page.text("#detsongs .sg.on .cut")
        assert page.js(ROWS) == rows and page.js("kept_.every(b => b.isConnected)")
        page.js("new Promise(r => setTimeout(r, 750))")  # or it would be a slow double click at that place
    assert page.js(PLAYS) == [0, -1]


@pytest.mark.parametrize("count", [2, 1])
def test_double_click_plays(uneven, count):
    """Also when it was too slow for the system, which then counts two single clicks."""
    spot = uneven.at("#detsongs .sg", 1)
    press(uneven, *spot)
    press(uneven, *spot, count)
    assert uneven.js(PLAYS) == [9, 1]


def test_clicks_on_two_songs_play_nothing(uneven):
    for n in (0, 1, 2):
        press(uneven, *uneven.at("#detsongs .sg", n))
    assert uneven.js(PLAYS) == [0, -1] and uneven.text("#det h3") == ["Gokulam song 3"]


def test_play_button_and_keys(page):
    """The number of the row under the pointer is a button. A double click on it does not stop what the first click started."""
    page.size(1400, 928)
    about(page)
    x, y = page.at("#detsongs .sg", 2, .05)
    page._mouse("mouseMoved", x, y)
    assert page.js("document.querySelectorAll('#detsongs .pl').length") == 1
    page.js("window.stops = 0; const old = HD.toggle; HD.toggle = () => { stops++; old() }; 1")
    press(page, x, y)
    press(page, x, y, 2)
    assert page.js(PLAYS) == [9, 2] and page.js("stops") == 0
    page.js("document.querySelectorAll('#detsongs .sg')[1].focus()")
    page.press("Enter")
    assert page.js(PLAYS) == [9, 1]
    cursor = "getComputedStyle(document.querySelector('{}')).cursor"
    assert page.js(cursor.format("#detsongs .sg")) == page.js(cursor.format(".tr")) == "default"


def test_long_albums_scroll_in_place(page):
    page.size(1400, 928)
    about(page)
    box = "document.querySelector('.sgl')"
    seen_ = f"(b => {{ const r = {box}.getBoundingClientRect(), q = b.getBoundingClientRect(); return q.top >= r.top - 1 && q.bottom <= r.bottom + 1 }})(document.querySelector('#detsongs .sg.on'))"
    high = page.js(f"{box}.clientHeight")
    assert len(titles(page)) == 9 and page.js(f"{box}.scrollHeight") > high and page.js(seen_)
    about(page, n=8)
    assert page.js(seen_) and page.js(f"{box}.clientHeight") == high
    # a row that is seen is not scrolled
    y = page.js(f"{box}.scrollTop")
    assert y > 0
    about(page, n=7)
    assert page.js(f"{box}.scrollTop") == y
    page.size(1400, 1700)
    page.wait(f"{box}.scrollHeight === {box}.clientHeight")
    # a low panel has no room for two parts
    page.size(1400, 420)
    page.wait("document.querySelector('#det').lastChild.id === 'detsongs'")
    assert len(titles(page)) == 9 and page.errors == []
    page.size(1400, 928)
    page.wait("document.querySelector('#det').nextSibling?.id === 'detsongs'")


def test_picked_song_stays(page):
    """While others play. What is played by hand is shown again."""
    shown, back = "document.querySelector('#det h3').textContent", "document.querySelector('.backto').checkVisibility()"
    frames = "new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
    page.js("HD.driveGone = () => new Promise(() => {}); HD.play(HD.albums.find(a => a.t === 'Gokulam').s, 0)")  # these songs have no files
    page.js(frames)
    assert page.js(shown) == "Gokulam song 1" and not page.js(back)
    page.js("HD.step(1)")
    page.js(frames)
    assert page.js(shown) == "Gokulam song 2"
    about(page, "Alone")
    assert page.js(back)
    page.js("HD.step(1)")
    page.js(frames)
    assert page.js(shown) == "Alone song 1"
    page.click(".backto")
    assert page.js(shown) == "Gokulam song 3" and not page.js(back)
    about(page, "Alone")
    page.js("HD.play(HD.albums.find(a => a.t === 'Gokulam').s, 5)")
    page.js(frames)
    assert page.js(shown) == "Gokulam song 6" and not page.js(back)


def test_more_by_the_composer(page):
    page.size(1400, 1400)
    about(page)
    assert page.text("#det .by h4") == ["More by Sirpy"]
    names = page.text("#det .by .t")
    assert 3 <= len(names) <= 12 and len(set(names)) == len(names) and "Gokulam" not in names and "Alone" not in names
    about(page, n=1)
    assert page.text("#det .by .t") == names  # the same ones for the whole album
    assert look(page, "box('#det .by').b <= box('#det').b && new Set(seen('#det .by .al').map(e => box(e).t)).size === 1")
    page.click("#det .by .al")
    assert page.js("new Set(HD.view.map(r => r.s.al.t)).size") == 1 and page.js("HD.view[0].s.al.t") == names[0]
    page.size(1400, 928)
    about(page)
    assert page.text("#det .by h4") == []


@pytest.mark.parametrize("width,height", [(1400, 928), (900, 700), (1919, 1080), (420, 800)])
def test_nothing_sticks_out(page, width, height):
    page.size(width, height)
    page.js("HD.ui.show('details')")
    about(page)
    assert page.js("(d => d.scrollWidth <= d.clientWidth)(document.querySelector('#det'))") and page.errors == []


def test_details_button(page):
    page.size(1619, 928)
    on = "[HD.ui.shown('details'), document.querySelector('#bd').getAttribute('aria-pressed')]"
    assert page.js(on) == [True, "true"] and page.js("document.querySelector('#bd').tip") == "Details (I)"
    page.click("#bd")
    assert page.js(on) == [False, "false"]
    page.key("i")
    assert page.js(on) == [True, "true"]
    assert look(page, "seen('#end>*').map(e => e.id)") == ["be", "l1", "bl", "bd", "bq", "l2", "full", "barmore"]


@pytest.mark.parametrize("width,most", [(1919, 140), (1619, 140), (1100, 110)])
def test_volume_bar_is_short(page, width, most):
    page.size(width, 928)
    got = look(page, "({vol: box('#vol').w, gap: box('#t0').l - box('#volu').r, line: box('#line').w})")
    assert 60 <= got["vol"] <= most and got["gap"] <= 28 and got["line"] > 3 * got["vol"]


def test_wheel_on_every_slider(page):
    page.size(1619, 928)
    for part, slider, notch in [("look", "#rowh", 1), ("look", "#fsz", 1), ("bar", "#barhigh", 4), ("sound", "#fade", 1)]:
        page.js(f"HD.settings('{part}'); for (const d of document.querySelectorAll('#set details')) d.open = true")
        page.js(f"(e => {{ e.value = +e.min + {3 * notch}; e.dispatchEvent(new Event('input', {{bubbles: true}})); e.scrollIntoView({{block: 'center'}}) }})(document.querySelector('{slider}')); new Promise(r => setTimeout(r, 300))")
        start = page.js(f"+document.querySelector('{slider}').value")
        wheel(page, slider, -100)
        assert page.js(f"+document.querySelector('{slider}').value") == start + notch, slider
        wheel(page, slider, 100)
        wheel(page, slider, 100)
        assert page.js(f"+document.querySelector('{slider}').value") == start - notch, slider
    assert page.js("HD.store.get('settings').fade") == 2 and page.text("#fadetext") == ["2 seconds"]
    page.click("#bs")
    page.js("HD.ui.show('albums')")
    size = "+document.querySelector('.pane[data-k=albums] input[type=range]').value"
    start = page.js(size)
    wheel(page, ".pane[data-k=albums] input[type=range]", 100)
    assert page.js(size) == start - 10


def test_scrolling_past_a_slider_does_not_move_it(page):
    page.js("HD.settings('sound')")
    got = page.js("""(() => { const f = document.querySelector('#fade'), go = (e, y) => { const w = new WheelEvent('wheel', {deltaY: y, bubbles: true, cancelable: true}); e.dispatchEvent(w); return w.defaultPrevented };
        return [go(document.querySelector('#set .pg'), 100), go(f, -100), f.value] })()""")
    assert got == [False, False, "0"]


def test_skipping_draws_once(page):
    about(page)
    page.js("window.drawn = 0; new MutationObserver(l => drawn += l.some(m => [...m.addedNodes].some(e => e.classList?.contains('w')))).observe(document.querySelector('#det'), {childList: true}); HD.play(HD.songs, 0)")
    page.js("new Promise(r => setTimeout(r, 300))")
    page.js("drawn = 0; for (let n = 0; n < 5; n++) HD.step(1, true)")
    page.wait("document.querySelector('#det h3').textContent === HD.songs[5].t")
    assert page.js("drawn") == 1


def test_sides(page):
    """HD.sides splits where the two sides differ least in length, and returns 0 when sides don't apply."""
    assert page.js("HD.sides([238,359,276,356,222,366,99,345,307,293].map(d => ({d})))") == 5
    assert page.js("HD.sides([100,100,100,100].map(d => ({d})))") == 2
    assert page.js("HD.sides([100,100,100,100,100].map(d => ({d})))") == 2  # tie goes to earlier split
    assert page.js("HD.sides([{d: 200}])") == 0
    assert page.js("HD.sides([{d: 200}, {d: 200}, {d: 200}])") == 0
    assert page.js("HD.sides([{d: 200}, {d: 0}, {d: 200}, {d: 200}])") == 0
    assert page.js("HD.sides([{d: 200, k: 1}, {d: 200, k: 1}, {d: 200, k: 2}, {d: 200, k: 2}])") == 0


def test_songs_on_two_sides(page):
    """In Cassette with >= 2 columns, album songs appear as Side A and Side B reading downwards."""
    page.size(1400, 1400)
    page.js("HD.skin('cassette')")
    about(page, n=2)
    got = page.js("""(() => { const sides = [...document.querySelectorAll('#detsongs .side')];
        return sides.map(c => ({head: c.querySelector('.sideh').textContent, hint: c.querySelector('.sideh').hint,
            songs: [...c.querySelectorAll('.sg .cut')].map(e => e.textContent)})) })()""")
    assert len(got) == 2
    assert got[0]["head"].startswith("ASide A") and got[1]["head"].startswith("BSide B")
    assert got[0]["hint"] == got[1]["hint"] == "Split where half the time is over."
    # order down Side A then down Side B
    assert got[0]["songs"] + got[1]["songs"] == [f"Gokulam song {n}" for n in range(1, 10)]
    assert len(got[0]["songs"]) in (4, 5) and len(got[1]["songs"]) in (4, 5)
    # click shows a song, double-click plays it
    page.js("document.querySelectorAll('#detsongs .side')[1].querySelector('.sg').click()")
    first_b = got[1]["songs"][0]
    assert page.text("#det h3") == [first_b]
    page.tap("#detsongs .side:nth-child(2) .sg", 1, clicks=2)
    assert page.js("HD.state.queue[HD.state.pos].t") == got[1]["songs"][1]
    # in another skin, no sides
    page.size(1400, 1400)
    page.js("HD.skin('oli')")
    assert page.js("document.querySelectorAll('#detsongs .side').length") == 0 and page.errors == []


def test_note_button_takes_no_line(page):
    about(page)
    assert look(page, "Math.abs(box('#det .note_').y - box('#det .hrt').y) <= 1 && box('#det .note_').l >= box('#det .hrt').r")
    assert page.js("document.querySelectorAll('#det .mks').length") == 0
