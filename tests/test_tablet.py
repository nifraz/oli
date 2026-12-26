"""Oli on a tablet: a finger, and room for the songs and one panel beside them. What is saved about the panels stays as it is."""
import json

import pytest

from browser import made_up
from test_phone import PANE, PICKS, SEEN, SMALL, STEADY, albums, back, play

UPRIGHT, SIDEWAYS = (820, 1180), (1180, 820)
SIZES = [UPRIGHT, SIDEWAYS, (744, 1133), (1366, 1024)]
TABS = "[...document.querySelectorAll('.side_ .ptabs button')].map(b => b.textContent + (b.getAttribute('aria-pressed') === 'true' ? '*' : '')).join()"
SAVED = "JSON.stringify(HD.store.get('ui'))"


@pytest.fixture
def tablet(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "lib", albums()))
    p.phone(*UPRIGHT)
    p.reload()
    p.js("for (const a of HD.players) { a.play = () => Promise.resolve(); a.onerror = null } 1")
    return p


def beside(page, name):
    page.finger(".side_ .ptabs button", page.js(f"[...document.querySelectorAll('.side_ .ptabs button')].findIndex(b => b.textContent === '{name}')"))


# ---- the songs and one panel
@pytest.mark.parametrize("size", SIZES)
def test_the_songs_and_one_panel(tablet, size):
    tablet.phone(*size)
    play(tablet)
    assert tablet.js(PANE) == "songs,queue" and tablet.js(TABS) == "Playing*,Details,Lyrics"
    songs, side = tablet.js("['.pane[data-k=songs]', '.side_'].map(s => document.querySelector(s).offsetWidth)")
    assert songs > side >= 250 and tablet.js("document.documentElement.scrollWidth <= innerWidth")


def test_the_panel_beside_the_songs_can_be_another(tablet):
    play(tablet)
    before = tablet.js(SAVED)
    for name, key in (("Lyrics", "lyrics"), ("Details", "details"), ("Playing", "queue")):
        beside(tablet, name)
        assert tablet.js(PANE) == f"songs,{key}" and f"{name}*" in tablet.js(TABS)
    assert tablet.js(SAVED) == before


@pytest.mark.parametrize("button, key", [("#bl", "lyrics"), ("#bd", "details")])
def test_the_buttons_on_the_player_choose_it_too(tablet, button, key):
    tablet.phone(*SIDEWAYS)
    play(tablet)
    tablet.js(f"document.querySelector('{button}').click(); 1")
    assert tablet.js(PANE) == f"songs,{key}" and tablet.js(f"document.querySelector('{button}').getAttribute('aria-pressed')") == "true"
    tablet.js(f"document.querySelector('{button}').click(); 1")  # once more puts it away, for more songs
    assert tablet.js(PANE) == "songs"
    tablet.js(f"document.querySelector('{button}').click(); 1")
    assert tablet.js(PANE) == f"songs,{key}"


def test_the_button_for_the_middle_column_puts_the_side_away(tablet):
    before = tablet.js(SAVED)
    tablet.finger("#sides")
    assert tablet.js(PANE) == "songs" and tablet.js("document.querySelector('#sides').getAttribute('aria-pressed')") == "true"
    tablet.finger("#sides")
    assert tablet.js(PANE) == "songs,queue" and tablet.js(SAVED) == before


def test_a_panel_from_elsewhere_comes_beside_the_songs(tablet):
    before = tablet.js("HD.ui.grid()")
    tablet.js("HD.ui.show('stats'); 1")
    assert tablet.js(PANE) == "songs,stats" and tablet.js(TABS) == "Playing,Details,Lyrics,Statistics*"
    assert tablet.js("HD.ui.grid()") == before


@pytest.mark.parametrize("tab, main, tabs", [("Home", "home", ""), ("Albums", "albums,songs", "Details*,Playing,Lyrics"), ("Now playing", "lyrics,spectrum", "Details*,Playing")])
def test_the_other_tabs(tablet, tab, main, tabs):
    before = tablet.js("HD.ui.grid()")
    tablet.tab(tab)
    assert tablet.js(PANE).startswith(main) and tablet.js(TABS) == tabs
    assert tablet.js("document.querySelectorAll('.col').length") <= 2 and tablet.js("document.documentElement.scrollWidth <= innerWidth")
    tablet.tab("Library")
    assert tablet.js("HD.ui.grid()") == before


def test_with_a_mouse_and_room_all_the_panels_are_back(tablet):
    beside(tablet, "Lyrics")
    tablet.send("Emulation.setTouchEmulationEnabled", enabled=False)
    tablet.size(1400, 850)
    tablet.wait(f"{SEEN}('.hd')")
    assert tablet.js(PANE) == "filter,songs,queue,details" and tablet.js("document.querySelectorAll('.side_').length") == 0


def test_a_layout_of_your_own_stays(tablet):
    mine = {"cur": 0, "homed": True, "layouts": [{"name": "Mine", "cols": [{"w": 30, "p": [{"k": "queue", "h": 1, "f": True}, {"k": "eq", "h": 1}]}, {"w": 70, "p": [{"k": "albums", "h": 1}]}]}],
            "sort": ["al", 1], "cols": [["t", 1]], "facets": ["c"]}
    tablet.js(f"HD.store.put('ui', {json.dumps(mine)}); 1")
    tablet.reload()
    assert tablet.js(PANE) == "albums,queue" and tablet.js(TABS) == "Playing*,Equaliser,Details,Lyrics"
    beside(tablet, "Equaliser")
    assert tablet.js(PANE) == "albums,eq"
    kept = tablet.js("HD.store.get('ui').layouts")
    assert kept == mine["layouts"]


# ---- the filter over them
@pytest.mark.parametrize("size", [UPRIGHT, SIDEWAYS])
def test_the_filter_opens_on_top(tablet, size):
    tablet.phone(*size)
    before = tablet.js("['.pane[data-k=songs]', '.side_'].map(s => document.querySelector(s).offsetWidth)")
    tablet.finger(".tools .filter_")
    assert tablet.js(PANE) == "songs,queue,filter"
    assert tablet.js("['.pane[data-k=songs]', '.side_'].map(s => document.querySelector(s).offsetWidth)") == before
    a, b = tablet.at(".pane[data-k=filter] .fr", 2)
    assert tablet.js(f"document.elementFromPoint({a}, {b}).closest('.pane').dataset.k") == "filter"
    assert tablet.js("Math.min(...[...document.querySelectorAll('.fr')].map(e => e.offsetHeight))") >= 40
    tablet.finger(".fr", 1)
    tablet.wait(f"{PICKS} !== ''")
    assert tablet.text(".pane .shows_") == [f"Show {tablet.js('HD.view.length')} songs"]  # it stays open, for more than one
    tablet.finger(".pane .shows_")
    assert tablet.js(PANE) == "songs,queue" and tablet.js(PICKS) != ""


@pytest.mark.parametrize("way", ["beside it", "back", "escape", "button"])
def test_the_filter_goes_again(tablet, way):
    tablet.finger(".tools .filter_")
    assert "filter" in tablet.js(PANE)
    if way == "beside it":
        tablet.finger("#ws", 0, .9, .8)
        assert tablet.js("!HD.state.queue.length")  # the tap plays nothing
    elif way == "back":
        tablet.js("delete window.CloseWatcher; HD.ui.hide('filter'); HD.only('a', 'K. S. Chithra'); 1")
        tablet.finger(".tools .filter_")
        back(tablet)
        assert tablet.js(PICKS) == "a:k s chithra"  # nothing else went back
    elif way == "escape":
        tablet.press("Escape")
    else:
        tablet.finger(".pane[data-k=filter] .shut")
    tablet.js(STEADY)
    assert tablet.js(PANE) == "songs,queue"


def test_the_filter_from_a_tab_without_songs(tablet):
    tablet.tab("Home")
    tablet.js("HD.ui.show('filter'); 1")
    assert tablet.js(PANE) == "home,filter"
    tablet.finger(".pane .shows_")
    assert tablet.js(PANE) == "songs,queue"  # where the songs are


# ---- rows for a finger
@pytest.mark.parametrize("view", ["album", "table", "two"])
@pytest.mark.parametrize("size", [UPRIGHT, SIDEWAYS])
def test_each_song_has_two_lines(tablet, size, view):
    tablet.js(f"HD.store.change('settings', s => ({{...s, panels: {{sview: '{view}'}}}}), {{}}); 1")
    tablet.phone(*size)
    tablet.reload()
    title, singers, row = tablet.js("""(() => { const r = document.querySelector('.tr'), box = e => { const b = e.getBoundingClientRect(); return [b.top, b.bottom, b.width] };
        return [box(r.querySelector('.t')), box(r.querySelector('.who_')), box(r)] })()""")
    assert singers[0] >= title[1] - 1 and title[2] >= 260 and row[1] - row[0] >= 52
    assert not tablet.js(f"{SEEN}('.hd')")


def test_the_button_of_a_song_is_in_its_row(tablet):
    assert tablet.js("""[...document.querySelectorAll('.tr')].slice(0, 6).every(r => { const a = r.getBoundingClientRect(), b = r.querySelector('.rowm').getBoundingClientRect();
        return b.width >= 40 && b.height >= 40 && Math.abs((a.top + a.bottom) - (b.top + b.bottom)) < 3 && b.right <= a.right })""")
    tablet.finger(".tr .rowm", 1)
    assert "Add to a playlist" in tablet.menu()


def test_the_songs_menu_sorts(tablet):
    tablet.finger(".pane[data-k=songs] .more")
    assert {"Sort by", "Add these songs"} <= set(tablet.menu())
    tablet.choose("Title")
    assert tablet.js("HD.query.sort") == ["t", 1]


def test_an_album_shows_its_songs(tablet):
    tablet.tab("Albums")
    tablet.finger(".al", 1)
    assert tablet.js(PICKS).startswith("al:") and tablet.js(PANE).startswith("albums,songs")
    assert tablet.js("document.querySelector('.al').offsetWidth") >= 110


@pytest.mark.parametrize("size", [UPRIGHT, SIDEWAYS])
def test_headings_have_room_for_their_buttons(tablet, size):
    tablet.phone(*size)
    play(tablet)
    for name in ("Playing", "Details", "Lyrics"):
        beside(tablet, name)
        assert tablet.js("""[...document.querySelectorAll('.pane > header')].flatMap(h => { const all = [...h.querySelectorAll('button, h2, select, .info')].filter(e => e.offsetWidth && e.textContent + e.tagName !== 'SPAN').map(e => [e, e.getBoundingClientRect()]), box = h.getBoundingClientRect();
            return all.filter(([e, a], i) => a.right > box.right + 1 || a.left < box.left - 1 || a.bottom > box.bottom + 1 || all.some(([o, b], j) => j > i && !e.contains(o) && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1)).map(([e]) => e.className || e.textContent) })""") == [], name


@pytest.mark.parametrize("size", SIZES)
def test_the_top_has_room_for_the_tabs(tablet, size):
    tablet.phone(*size)
    assert tablet.js("(t => t.scrollWidth <= t.clientWidth + 1)(document.querySelector('#tabs'))")
    assert tablet.js("Math.min(...[...document.querySelectorAll('#tabs .tab')].map(b => b.offsetHeight))") >= 40


@pytest.mark.parametrize("size", [UPRIGHT, SIDEWAYS])
def test_nothing_is_too_small_for_a_finger(tablet, size):
    tablet.phone(*size)
    play(tablet)
    for tab in ("Home", "Library", "Albums"):
        tablet.tab(tab)
        tablet.js(STEADY)
        assert tablet.js(SMALL % (28, 34)) == [], tab
    assert tablet.errors == []


def test_queue_and_playlists_have_rows_for_a_finger(tablet):
    play(tablet)
    assert tablet.js("Math.min(...[...document.querySelectorAll('.qi')].map(e => e.offsetHeight))") >= 48
    tablet.js("HD.ui.show('lists'); 1")
    assert tablet.js("Math.min(...[...document.querySelectorAll('.li')].map(e => e.offsetHeight))") >= 44


@pytest.mark.parametrize("size", SIZES)
def test_nothing_in_the_player_lies_over_another_thing(tablet, size):
    page = tablet
    page.phone(*size)
    page.js("HD.rate([HD.songs[0]], 4); HD.play(HD.songs, 0); 1")
    page.wait("!!document.querySelector('#bar .st button')")
    over = page.js("""(() => { const l = [...document.querySelectorAll('#bar button, #bar input')].filter(e => e.checkVisibility({opacityProperty: true, visibilityProperty: true}))
        .map(e => [e.id || e.className || e.textContent, e.getBoundingClientRect()]).filter(([, r]) => r.width && r.height), out = [];
      l.forEach(([a, p], i) => l.slice(i + 1).forEach(([b, q]) => { if (Math.min(p.right, q.right) - Math.max(p.left, q.left) > 2 && Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top) > 2) out.push(a + ' / ' + b) }));
      return out })()""")
    assert over == []
