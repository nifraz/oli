"""The song table without noise, the tools of the filter lists, and what an empty panel says."""
import json

import pytest

from browser import made_up
from test_filters import click_row, choose_filter, pick, rows, titles
from test_look import look

SONGS, FILTER = ".pane[data-k=songs]", ".pane[data-k=filter]"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


@pytest.fixture
def many(tmp_path, open_page):
    """60 composers in 3 decades. Composer 7 has the most songs."""
    albums = [{"p": f"T/{y}/{n}", "t": f"Album {n}", "y": str(y), "s": [{"i": f"{n}-{k}", "f": f"{k}.flac", "t": f"A rather long title number {n} {k}", "c": [f"Composer {n}"], "a": ["Mano"], "d": 200, "n": k}
              for k in range(1, 9 if n == 7 else 3)]} for n in range(1, 61) for y in [1980 + n % 3 * 10]]
    return open_page(made_up(tmp_path / "x", albums))


def message(page, panel):
    """The text and the buttons of an empty panel."""
    return page.js(f"(() => {{ const e = document.querySelector('.pane[data-k={panel}] .none:not([hidden])'); return e && [e.querySelector('p').textContent, [...e.querySelectorAll('button')].map(b => b.textContent)] }})()")


# ---- the song table ----

def test_only_set_stars_and_hearts_show(page):
    page.js("HD.rate([HD.view[1].s], 3); HD.favourite(HD.view[2].s)")
    seen = lambda n: page.js(f"""(() => {{ const r = document.querySelectorAll('{SONGS} .tr')[{n}], on = e => getComputedStyle(e).opacity > .3;
        return [[...r.querySelectorAll('.st button')].filter(on).length, on(r.querySelector('.hrt'))] }})()""")
    page.send("Input.dispatchMouseEvent", type="mouseMoved", x=5, y=5)
    assert [seen(n) for n in range(4)] == [[0, False], [3, False], [0, True], [0, False]]
    x, y = page.at(f"{SONGS} .tr", 3)
    page.send("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)
    page.wait(f"document.querySelectorAll('{SONGS} .tr')[3].matches(':hover')")
    assert seen(3) == [5, True] and seen(0) == [0, False]
    page.tap(f"{SONGS} .tr", 0)
    page.send("Input.dispatchMouseEvent", type="mouseMoved", x=5, y=5)
    page.wait(f"!document.querySelector('{SONGS} .tr:hover')")
    assert seen(0) == [5, True] and seen(3) == [0, False]


@pytest.mark.parametrize("width", [2200, 1619, 1300])
def test_short_columns_take_what_they_need(many, width):
    many.table()
    many.size(width, 900)
    got = look(many, f"Object.fromEntries(seen('{SONGS} .tr')[0].childNodes.values().map(d => [d.dataset.c, box(d).w]))")
    assert 30 <= got["y"] <= 60 and 40 <= got["d"] <= 60 and 55 <= got["r"] <= 85 and 24 <= got["h"] <= 36
    assert look(many, f"seen('{SONGS} .tr .st').every(e => e.scrollWidth <= e.clientWidth)")
    assert got["t"] > {2200: 260, 1619: 170, 1300: 115}[width]


def test_headings_fit_and_stand_over_their_column(page):
    page.size(1619, 928)
    got = look(page, f"seen('{SONGS} .hd button').map(b => [b.textContent, b.scrollWidth <= b.clientWidth, getComputedStyle(b).textAlign, !!b.querySelector('svg'), b.getAttribute('aria-label')])")
    assert all(x[1] for x in got), got
    assert {x[0]: x[2] for x in got}["Time"] == "right" and got[-1][3:] == [True, "Favourite"]
    assert abs(look(page, f"box('{SONGS} .hd .icon svg').x - box('{SONGS} .tr .hrt').x")) <= 1.5
    for key in ("y", "d", "r", "h"):
        page.js(f"HD.sortBy('{key}')")
        assert look(page, f"seen('{SONGS} .hd .by').every(b => b.scrollWidth <= b.clientWidth)"), key


def test_a_short_column_can_be_made_wider(page):
    page.table()
    page.size(1619, 928)
    width = lambda n: page.js(f"document.querySelectorAll('{SONGS} .hd > div')[{n}].getBoundingClientRect().width")
    before = [width(n) for n in range(8)]
    x, y = page.at(f"{SONGS} .hd > div > i", 3)  # between Composer and Year
    page.drag_by(x, y, -30, 0)
    after = [width(n) for n in range(8)]
    assert abs(after[3] - before[3] + 30) <= 2 and abs(after[4] - before[4] - 30) <= 2
    assert all(abs(after[n] - before[n]) <= 2 for n in (0, 1, 2, 5, 6, 7))
    page.reload()
    assert abs(width(4) - after[4]) <= 1


def test_buttons_without_songs_are_off(page):
    state = f"[...document.querySelectorAll('{SONGS} header .ic')].slice(0, 3).map(b => b.disabled)"
    assert page.js(state) == [False] * 3
    page.set("#q", "zzzz")
    assert page.js(state) == [True] * 3 and page.text(f"{SONGS} .info") == ["No songs"]


# ---- the filter lists ----

SECS = "seen('.sec').map(e => ({h: box(e).h, rows: e.querySelector('.vl').offsetHeight, view: e.querySelector('.vs').clientHeight}))"


def test_a_short_list_takes_only_its_own_height(many):
    composer, decade = look(many, SECS)
    assert decade["rows"] <= decade["view"] <= decade["rows"] + 8 and composer["view"] > 3 * decade["view"]
    pane = look(many, f"box('{FILTER} .pb').b - box(seen('.sec').at(-1)).b")
    assert 0 <= pane <= 10
    before = look(many, SECS)
    click_row(many, "Composer 7")  # one decade is left: the lists stay where they are
    assert [s["h"] for s in look(many, SECS)] == [s["h"] for s in before]


def test_the_line_between_lists_can_be_dragged(many):
    before = look(many, SECS)
    x, y = many.at(f"{FILTER} .pb > .sy")
    many.drag_by(x, y, 0, 60)
    after = look(many, SECS)
    assert abs(after[0]["h"] - before[0]["h"] - 60) <= 3 and abs(after[1]["h"] - before[1]["h"] + 60) <= 3
    many.wait("(HD.store.get('ui')?.tall?.c ?? 0) > 0")
    many.reload()
    assert abs(look(many, SECS)[0]["h"] - after[0]["h"]) <= 3
    x, y = many.at(f"{FILTER} .pb > .sy")
    many.drag_by(x, y, 0, -200)
    assert look(many, SECS)[1]["h"] <= before[1]["h"] + 1  # never more than it needs


def find(page, words, section=0):
    page.js(f"""(() => {{ const s = document.querySelectorAll('.sec')[{section}]; if (!s.querySelector('input').offsetWidth) s.querySelector('.find').click();
        const e = s.querySelector('input'); e.value = {json.dumps(words)}; e.dispatchEvent(new Event('input', {{bubbles: true}})) }})()""")


def test_search_in_a_list(many):
    find(many, "poser")
    assert rows(many) != [] and many.js("document.activeElement === document.querySelector('.sec input')")
    find(many, "composer 7")
    assert rows(many) == [("Composer 7", "8")] and len(rows(many, 1)) == 3
    many.key("Enter", ".sec input")
    assert many.text("#chips button:not(.who_)") == ["Composer: Composer 7"] and rows(many) == [("Composer 7", "8")]
    find(many, "nobody")
    assert rows(many) == [] and many.text(".sec .none:not([hidden])") == ["No composer matches."]
    many.key("Escape", ".sec input")
    assert many.js("document.querySelector('.sec input').offsetWidth") == 0 and len(rows(many)) > 10
    assert many.js("document.activeElement.classList.contains('find')")


def test_search_in_the_folder_list_finds_closed_folders(many):
    choose_filter(many, "folder")
    assert [r[0] for r in rows(many)] == ["T"]
    find(many, "1990")
    assert rows(many) == [("1990", "46")]


def test_order_of_a_list(many):
    assert rows(many)[0] == ("Composer 7", "8")
    assert many.js("[...document.querySelectorAll('.sec .order')].map(b => b.tip)") == ["Most songs first. Click for: A to Z", "Newest first. Click for: Most songs first"]
    many.click(".sec .order")
    assert [r[0] for r in rows(many)][:3] == ["Composer 1", "Composer 2", "Composer 3"]
    assert [r[0] for r in rows(many, 1)] == ["2000s", "1990s", "1980s"]
    many.click(".sec .order", 1)
    assert [r[0] for r in rows(many, 1)][0] == "1990s"
    many.wait("HD.store.get('ui')?.by?.dec")
    many.reload()
    assert rows(many)[0][0] == "Composer 1" and rows(many, 1)[0][0] == "1990s"
    choose_filter(many, "folder")
    assert many.js("document.querySelector('.sec').querySelectorAll('.order').length") == 0  # a tree has one order


def test_bars_show_the_share_of_a_row(many):
    bars = many.js("[...document.querySelectorAll('.sec')[0].querySelectorAll('.fr')].slice(0, 3).map(r => [r.style.getPropertyValue('--n'), getComputedStyle(r).backgroundSize])")
    assert [b[0] for b in bars] == ["", "1", "0.25"] and bars[2][1].startswith("25%")


def test_list_names_stand_over_their_rows(page):
    name, row = page.js("""(() => { const s = document.querySelector('.sec select'), c = getComputedStyle(s), r = document.querySelector('.fr .cut').getBoundingClientRect().left;
        return [s.getBoundingClientRect().left + parseFloat(c.borderLeftWidth) + parseFloat(c.paddingLeft) + 4, r] })()""")  # a select puts 4 px before its text
    assert abs(name - row) <= 1


def test_picked_values_stay_in_the_list(page):
    pick(page, "c", "deva")
    pick(page, "dec", "2000s")
    assert titles(page) == [] and rows(page) == [("Deva", "0"), ("A. R. Rahman", "3")]
    page.set("#q", "zzzz")
    page.js("new Promise(r => setTimeout(r, 250))")  # the filters wait until the typing rests
    assert rows(page) == [("Deva", "0")] and rows(page, 1) == [("2000s", "0")]
    click_row(page, "Deva")
    assert page.js("Object.keys(HD.query.pick)") == ["dec"]


# ---- empty panels ----

def test_nothing_matches(page):
    page.set("#q", "zzzz")
    assert message(page, "songs") == ["Nothing matches “zzzz”.", ["Clear the search"]]
    pick(page, "c", "deva")
    assert message(page, "songs") == ["Nothing matches “zzzz” with these filters.", ["Clear the search", "Clear the filters"]]
    page.click(f"{SONGS} .none button", 0)
    assert titles(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("document.querySelector('#q').value") == ""
    pick(page, "dec", "2000s")
    assert message(page, "songs") == ["No song here matches all of these filters.", ["Clear the filters"]]
    page.click(f"{SONGS} .none button")
    assert len(titles(page)) == 8 and message(page, "songs") is None
    page.js("HD.ui.show('albums')")
    page.set("#q", "zzzz")
    assert message(page, "albums") == ["Nothing matches “zzzz”.", ["Clear the search"]]


def test_empty_sources(page):
    page.js("HD.setSource({kind: 'smart', name: 'Favourites'})")
    assert message(page, "songs") == ["Press the heart on a song to keep it here.", ["Show all songs"]]
    page.click(f"{SONGS} .none button")
    assert len(titles(page)) == 8
    page.js("HD.addToList('Rain', []); HD.setSource({kind: 'list', name: 'Rain'})")
    assert message(page, "songs") == ["This playlist is empty. Right-click songs to add them.", ["Show all songs"]]
    page.js("HD.store.change('rules', () => [{name: 'None', when: [{f: 'plays', op: 'atleast', v: 9}]}]); HD.setSource({kind: 'rule', name: 'None'})")
    assert message(page, "songs") == ["No song matches these rules now.", ["Edit the rules", "Show all songs"]]
    page.click(f"{SONGS} .none button")
    page.wait("!!document.querySelector('#rule').open")


def test_nothing_plays(page):
    text, buttons = message(page, "queue")
    assert text.startswith("Nothing is playing.") and buttons == ["Shuffle all songs"]
    page.js("HD.audio.loop = true")
    page.click(".pane[data-k=queue] .none button")
    assert message(page, "queue") is None and page.js("HD.state.queue.length") == 8 and page.js("HD.state.shuffle")


def test_messages_are_in_the_middle(page):
    page.js("HD.ui.show('lyrics'); HD.ui.show('stats')")
    page.set("#q", "zzzz")
    for panel in ("songs", "details", "lyrics", "stats", "queue"):
        got = look(page, f"(() => {{ const b = box('.pane[data-k={panel}] .pb'), e = document.querySelector('.pane[data-k={panel}] .none'), t = box(e.querySelector('p')); return [t.x - b.x, box(e).h, b.h, !!e.querySelector('svg'), e.scrollWidth <= e.clientWidth] }})()")
        assert abs(got[0]) <= 8 and got[3] and got[4], (panel, got)
    assert look(page, f"(() => {{ const e = document.querySelector('{SONGS} .none'), b = box('{SONGS}'); const t = box(e.querySelector('p')).y; return t > b.t + b.h * .35 && t < b.t + b.h * .65 }})()")


def test_no_listening_in_this_time(page):
    page.js("HD.store.change('log', () => [[Date.now() / 1000 - 40 * 86400, HD.songs[0].i, 200]]); HD.ui.show('stats')")
    assert page.text("#stats > p") == ["Nothing was played in this time."] and page.text("#stats .dayof .q b") == [page.js("HD.songs[0].t")]
    page.click("#stats > .btn")
    assert page.text("#stats > p") == [] and page.js("document.querySelector('.pane[data-k=stats] select').value") == "all"


def test_first_playlist_from_the_list(page):
    page.js("HD.ui.show('lists')")
    page.js("[...document.querySelectorAll('.pane[data-k=lists] .li')].find(e => e.textContent === 'New playlist…').click()")
    page.wait("!!document.querySelector('#dlg').open")
    page.js("document.querySelector('#dlg input').value = 'Rain'; document.querySelector('#dlg .go').click()")
    page.wait("HD.store.get('lists', []).length === 1")
    assert "New playlist…" not in page.text(".pane[data-k=lists] .li")
