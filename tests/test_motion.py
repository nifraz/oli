"""What comes in softly, and the grey places for what is still to come. Nothing moves when the computer asks for less motion."""
import json
import urllib.parse

import pytest

from test_bar import AASAI
from test_start import COPY, hold, let_go, play_one

MOVING = "document.getAnimations().filter(a => a.constructor === Animation && a.effect.target && a.playState === 'running')"
# what fades is read in the same breath as what was done: a fade is short, and a busy computer slow
FADES = f"{MOVING}.map(a => a.effect.target.closest('.pane')?.dataset.k)"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def less(page, yes=True):
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce" if yes else "no-preference"}])


def rest(page):
    page.wait(f"{MOVING}.length === 0")


def test_places_for_what_comes(page):
    """A box for each cover and a bar for each text, where they will be, and no word of them."""
    play_one(page)
    page.js("new Promise(r=>setTimeout(r,1700))")
    covers = page.js("""[...document.querySelectorAll('.pane[data-k=queue] .cov')].map(e => { const p = e.closest('.pb').getBoundingClientRect(), r = e.getBoundingClientRect(); return [r.left - p.left + 3, r.top - p.top + 3].map(Math.round) })""")
    names = page.js("HD.songs.map(s => s.t)")
    hold(page)
    masks = page.js(f"Object.fromEntries([...{COPY}.querySelectorAll('.bones')].map(e => [e.closest('.pane').dataset.k, e.style.maskImage]))")
    assert {"songs", "queue", "details", "filter"} <= set(masks)
    for text in map(urllib.parse.unquote, masks.values()):
        assert "stroke-width='8'" in text and not any(len(n) > 4 and n in text for n in names)
    assert covers and all(f"M{x} {y}h" in urllib.parse.unquote(masks["queue"]) for x, y in covers)
    assert page.js(f"{COPY}.querySelector('#ws').textContent.length") < 200  # the headings and nothing else
    let_go(page)
    assert page.js("document.querySelectorAll('.bones').length") == 0 and page.errors == []


def test_places_are_only_where_something_shows(page):
    """Rows below the end of their list and what is not to be seen have no place."""
    page.js("new Promise(r=>setTimeout(r,1700))")
    hold(page)
    text = urllib.parse.unquote(page.js(f"{COPY}.querySelector('.pane[data-k=songs] .bones').style.maskImage"))
    high = page.js(f"{COPY}.querySelector('.pane[data-k=songs] .pb').offsetHeight")
    let_go(page)
    ys = [float(p.split("h")[0].split(" ")[1]) for p in text.split("d='")[1].split("'")[0].split("M")[1:]]
    assert ys and min(ys) > 0 and max(ys) < high + 4


@pytest.mark.parametrize("calm", [True, False])
def test_another_tab_fades_in(page, calm):
    less(page, calm)
    rest(page)
    seen = page.js(f"[...document.querySelectorAll('#tabs .tab')].find(b => b.textContent === 'Now playing').click(); {FADES}")
    assert seen == [] if calm else {"lyrics", "spectrum"} <= set(seen)
    rest(page)
    assert page.js("[...document.querySelectorAll('.pane')].every(e => getComputedStyle(e).opacity === '1')") and page.errors == []


def test_what_stays_does_not_fade(page):
    """A new panel comes in softly. Those that only make room for it do not blink."""
    rest(page)
    assert set(page.js(f"HD.ui.show('eq'); {FADES}")) == {"eq"}
    rest(page)
    assert set(page.js(f"HD.ui.big('songs'); {FADES}")) == {"songs"}


def test_the_next_song(page):
    page.js(f"HD.audio.muted = true; HD.play({AASAI}, 0); HD.audio.pause(); 1")
    rest(page)
    inside = f"{MOVING}.filter(a => a.effect.target.closest('#now')).map(a => a.effect.target.classList.contains('cov'))"
    assert page.js(f"HD.play({AASAI}, 1); HD.audio.pause(); Promise.resolve().then(() => {inside})") == [False]  # the same album: its cover stays
    rest(page)
    assert sorted(page.js(f"HD.play(HD.albums.find(a => a.t !== 'Aasai').s, 0); HD.audio.pause(); Promise.resolve().then(() => {inside})")) == [False, True]


def test_covers_wait_for_their_sheet(page):
    """Boxes until it is there, also when it never comes: the library here has no second sheet."""
    seen = page.js("""LIBRARY.built += '1'; HD.albums[0].v = 1; HD.albums[1].v = 65; window.two = [0, 1].map(i => HD.cover(HD.albums[i], 50, document.body));
        two.map(e => [e.classList.contains('waits'), getComputedStyle(e).backgroundImage])""")
    assert seen == [[True, "none"]] * 2
    page.wait("two.every(e => !e.classList.contains('waits'))")
    page.js("window.third = HD.cover(HD.albums[0], 50, document.body); 1")
    assert page.js("third.classList.contains('waits')") is False and page.errors == []


@pytest.mark.parametrize("calm", [True, False])
def test_lines_while_the_lyrics_are_read(page, calm):
    less(page, calm)
    page.js("""const own = Object.getOwnPropertyDescriptor(HTMLScriptElement.prototype, 'src');
        Object.defineProperty(HTMLScriptElement.prototype, 'src', {...own, set(v) { window.come = () => own.set.call(this, v) }}); 1""")  # the file takes long
    seen = page.js("HD.audio.muted = true; HD.play(HD.songs.filter(s => s.ly), 0); HD.audio.pause(); HD.ui.show('lyrics'); (e => [e.textContent, getComputedStyle(e).opacity])(document.querySelector('#lyr .soon'))")
    assert seen == ["Loading lyrics…", "0"]  # a short wait shows nothing
    page.wait("getComputedStyle(document.querySelector('.soon')).opacity === '1'")
    moving = page.js("document.querySelector('.soon').getAnimations({subtree: true}).filter(a => a.effect.getTiming().iterations === Infinity).length")
    assert moving == (0 if calm else 1)
    page.js("come(); 1")
    page.wait("!document.querySelector('.soon') && document.querySelector('#lyr').textContent.length > 10")
    assert page.errors == []


def test_a_message_goes_softly(page):
    page.js("HD.say('Hello'); 1")
    page.wait("getComputedStyle(document.querySelector('#msg')).opacity === '1'")
    page.js("document.querySelector('#msg').hidden = true; 1")
    page.wait("getComputedStyle(document.querySelector('#msg')).display === 'none'")
    page.js("HD.say('Again'); 1")
    assert page.text("#msg") == ["Again"] and page.js("getComputedStyle(document.querySelector('#msg')).display") != "none"
