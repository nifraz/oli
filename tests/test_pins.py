"""Pinned to Home: playlists, searches, albums and people, in rows among the others."""
import json

import pytest

from homes import ago, album, at_home, ids, pretend  # noqa: F401

ROWS = "[...document.querySelectorAll('#home section')].filter(s => !s.hidden && s.dataset.r !== 'continue').map(s => s.dataset.r)"
TILES = "[...document.querySelectorAll(`#home [data-r='${%s}'] .al`)].map(b => b.al.t)"


def row(page, key, what=""):
    return page.js(f"[...document.querySelectorAll({json.dumps(f'#home [data-r={json.dumps(key)}] {what}')})].map(e => e.textContent)")


@pytest.fixture
def page(at_home):  # noqa: F811
    albums = [album(f"Film {n}", str(1990 + n), 4, "Deva" if n % 2 else "Raja") for n in range(8)]
    albums[3]["s"] = [{**s, "t": f"Thendral {s['n']}"} for s in albums[3]["s"]]
    albums[2]["s"] = [{**s, "t": f"Malare {s['n']}"} for s in albums[2]["s"]]
    page = pretend(at_home(albums, heard={i: [ago(5)] for i in ids("Film 1", 1, 2, 3)}, home=True))
    songs = ids("Film 2", 1, 2) + ids("Film 5", 3) + ids("Film 2", 4)
    page.js(f"HD.addToList('Evening', {json.dumps(songs)}.map(i => HD.byId.get(i))); 1")
    return page


def drawn(page):
    page.js("new Promise(r => setTimeout(r, 80))")


def test_a_playlist(page):
    page.js("HD.pin('list:Evening')")
    drawn(page)
    rows = page.js(ROWS)
    assert rows[:2] == ["start", "pin:list:Evening"]
    assert page.js(TILES % "'pin:list:Evening'") == ["Film 2", "Film 5"]  # a cover for each album
    page.click('#home [data-r="pin:list:Evening"] .al', 1)
    assert page.js("[HD.state.pos, HD.state.queue.map(s => s.i)]") == [2, ids("Film 2", 1, 2) + ids("Film 5", 3) + ids("Film 2", 4)]
    page.click('#home [data-r="pin:list:Evening"] header .all')
    assert page.js("HD.state.pos") == 0
    page.click('#home [data-r="pin:list:Evening"] h3 button')
    assert page.js("HD.query.source") == {"kind": "list", "name": "Evening"}


def test_each_kind(page):
    page.js("HD.store.change('rules', () => [{name: 'Raja only', all: true, when: [{f: 'c', op: 'is', v: 'Raja'}], limit: 0, order: 'album'}], []); 1")
    page.js("HD.store.change('smart', () => [{name: 'Nineties', view: 'songs', sort: '0', q: 'thendral'}, {name: 'By Deva', view: 'songs', sort: '0', q: '', pick: {c: ['deva']}}], []); 1")
    for p in ["rule:Raja only", "smart:Never played", "search:Nineties", "search:By Deva", "who:deva", "al:Tamil/Film 6", "al:Tamil/Film 3"]:
        page.js(f"HD.pin({json.dumps(p)})")
    drawn(page)
    tiles = lambda k: page.js(TILES % json.dumps(k))  # noqa: E731
    assert tiles("pin:rule:Raja only") == ["Film 0", "Film 2", "Film 4", "Film 6"]
    assert "Film 1" in tiles("pin:smart:Never played")  # its fourth song
    assert tiles("pin:search:Nineties") == ["Film 3"] and tiles("pin:search:By Deva") == ["Film 1", "Film 3", "Film 5", "Film 7"]
    assert tiles("pin:who:deva") == ["Film 3", "Film 5", "Film 7", "Film 1"]  # those never played first
    assert tiles("pinned") == ["Film 6", "Film 3"] and row(page, "pinned", "h3") == ["Pinned albums"] and row(page, "pin:who:deva", "h3") == ["Deva"]


def test_a_search_leaves_the_list_alone(page):
    page.js("HD.store.change('smart', () => [{name: 'Three', view: 'songs', sort: '0', q: 'thendral'}], []); HD.pin('search:Three')")
    page.js("HD.setWords('malare')")
    shown = page.js("HD.view.map(r => r.s.i)")
    assert len(shown) == 4
    assert page.js("HD.searchSongs(HD.store.get('smart')[0]).map(s => s.i)") == ids("Film 3", 1, 2, 3, 4)
    assert page.js("HD.view.map(r => r.s.i)") == shown and page.js("HD.query.words") == "malare"
    assert page.js("HD.counts('c').map(o => [o.name, o.n])") == [["Raja", 4]]


def test_names_and_deleting(page):
    page.js("HD.pin('list:Evening')")
    page.js("window.ask = HD.ask; HD.ask = async () => 'Night'; 1")
    page.tab("Library")
    page.js("HD.ui.show('lists')")
    drawn(page)
    at = page.js("[...document.querySelectorAll('.li')].findIndex(r => r.o?.name === 'Evening')")
    page.tap(".li", at, button="right")
    assert "Take it off Home" in page.menu()
    page.choose("Rename…")
    page.wait("HD.store.get('lists')[0].name === 'Night'")
    drawn(page)
    pins = "[HD.store.get('settings').panels?.hpins, HD.store.get('settings').panels?.hrows?.[1]]"
    assert page.js(pins) == [["list:Night"], "pin:list:Night"]
    at = page.js("[...document.querySelectorAll('.li')].findIndex(r => r.o?.name === 'Night')")
    page.tap(".li", at, button="right")
    page.choose("Delete")
    assert page.js(pins) == [None, None]
    page.click("#msg button")
    assert page.js(pins) == [["list:Night"], "pin:list:Night"] and page.js("HD.store.get('lists').length") == 1


def test_order_hiding_and_taking_off(page):
    page.js("HD.pin('list:Evening'); HD.pin('al:Tamil/Film 3')")
    page.js("document.querySelector('#home').closest('.pane') && HD.ui.show('home')")
    page.js("HD.lookUp('look of home').acts.find(a => a[1] === 'Look of Home')[3]()")
    names = "[...document.querySelectorAll('#pane_hrows > div')].map(r => r.querySelector('label').textContent)"
    assert page.js(names)[:3] == ["Start something", "Pinned albums", "Evening"]
    page.js("document.querySelector(`#pane_hrows [data-at='pin:list:Eveningup']`).click()")
    drawn(page)
    assert page.js(ROWS)[:3] == ["start", "pin:list:Evening", "pinned"]
    page.js("document.querySelector(`#pane_hrows input[data-k='pinned']`).click()")
    drawn(page)
    assert "pinned" not in page.js(ROWS)
    page.reload()
    drawn(page)
    assert page.js("HD.store.get('settings').panels.hoff") == ["pinned"]
    page.js("HD.lookUp('look of home').acts.find(a => a[1] === 'Look of Home')[3]()")
    page.js("document.querySelector(`#pane_hrows [data-at='pinnedx']`).click()")
    assert page.js("HD.store.get('settings').panels.hpins") == ["list:Evening"]
    assert page.js("document.querySelector(`#pane_hrows [data-at='startx']`)") is None  # Oli's own rows can only be hidden
    page.js("[...document.querySelectorAll('#plook button')].find(b => b.textContent.startsWith('Back to how')).click()")
    drawn(page)
    assert not [r for r in page.js(ROWS) if r.startswith("pin")]


def test_what_is_not_here_and_what_is_wrong(page):
    page.js("HD.store.change('settings', s => ({...s, panels: {hpins: ['list:Gone', 'list:Evening', 7, 'x:y', 'al:Nowhere'], hrows: ['week', 'pin:list:Evening', 'nonsense']}}), {}); 1")
    page.reload()
    drawn(page)
    assert [r for r in page.js(ROWS) if r.startswith("pin")] == ["pin:list:Evening"] and page.errors == []
    page.js("HD.pin('smart:Favourites')")
    assert page.js("HD.store.get('settings').panels.hpins") == ["list:Gone", "list:Evening", "al:Nowhere", "smart:Favourites"]  # kept for when it is back
    drawn(page)
    assert row(page, "pin:smart:Favourites", "p") == ["There are no songs in it now."]


def test_room_for_twelve(page):
    page.js("for (let n = 0; n < 14; n++) HD.addToList('L' + n, [HD.songs[0]]); for (let n = 0; n < 13; n++) HD.pin('list:L' + n)")
    assert page.js("HD.store.get('settings').panels.hpins.length") == 12 and page.js("said.at(-1)").startswith("Home has room for 12")
    page.js("HD.pin('list:L3', false)")
    for n in range(4):
        page.js(f"HD.pin('al:Tamil/Film {n}')")  # albums share one row
    assert page.js("HD.store.get('settings').panels.hpins.length") == 15


def test_a_pin_is_no_suggestion(page):
    page.js("HD.pin('who:deva'); HD.mute('p', 'deva')")
    drawn(page)
    assert len(page.js(TILES % "'pin:who:deva'")) == 4


def test_on_a_phone(page):
    page.phone()
    page.js("HD.pin('list:Evening'); HD.pin('al:Tamil/Film 3')")
    page.reload()
    drawn(page)
    assert page.js(ROWS)[:3] == ["start", "pinned", "pin:list:Evening"]
    assert page.js("document.querySelector('#home').scrollWidth <= document.querySelector('#home').clientWidth")
