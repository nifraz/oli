"""Practising: a part that comes again and again, its speed, by lines of lyrics, and the parts that are saved."""
import json

import pytest

from homes import at_home  # noqa: F401
from test_join import album  # noqa: F401
from test_lyrics import page as words, play  # noqa: F401

BTN = "#drill .btn"
PART = "(() => { const t = [...document.querySelectorAll('#drill .dtime')].map(e => e.hidden ? null : e.querySelector('b').textContent); return t })()"


def button(page, text):
    page.js(f"[...document.querySelectorAll('{BTN}')].find(b => b.textContent.startsWith({json.dumps(text)})).click(); 1")


def at(page, t):
    page.js(f"HD.audio.currentTime = {t}; HD.audio.ontimeupdate(); 1")


@pytest.fixture
def page(words):  # noqa: F811
    play(words, 3)
    words.js("HD.practise(); 1")
    return words


def test_open_and_close(words):  # noqa: F811
    p = words
    p.key("r")
    assert p.js("said.at(-1)") == "Play a song first." and p.js("document.querySelector('#drill').hidden")
    play(p, 3)
    p.key("r")
    assert p.js("!document.querySelector('#drill').hidden") and p.js("document.activeElement.textContent") == "Start here"
    p.key("r")
    assert p.js("document.querySelector('#drill').hidden") and p.js("document.activeElement.id") == "pp" and p.errors == []


def test_a_part_comes_again(page):
    at(page, 20)
    button(page, "Start here")
    at(page, 15)
    page.key("]")  # before the start
    assert page.js(PART) == ["0:20.0", None] and page.js("said.at(-1)").startswith("The end comes after the start")
    at(page, 25)
    page.key("]")
    assert page.js(PART) == ["0:20.0", "0:25.0"] and page.js("HD.audio.currentTime") == 20
    at(page, 25.1)
    assert page.js("HD.audio.currentTime") == 20
    at(page, 60)  # who jumps far behind it can listen there
    assert page.js("HD.audio.currentTime") == 60
    page.click("#drill [aria-label='Repeat the part']")
    at(page, 25.1)
    assert page.js("HD.audio.currentTime") == 25.1 and page.errors == []


def test_the_song_does_not_go_on_while_a_part_repeats(page):
    page.js("HD.play(HD.songs, 2); window.went = []; HD.on('song', s => went.push(s.t)); 1")
    at(page, 190)
    page.key("[")
    at(page, 199.95)
    page.key("]")
    assert page.js(PART) == ["3:10.0", "3:19.8"]  # a little before the end, so that the song does not end
    page.js("HD.audio.currentTime = 200; HD.audio.onended(); 1")
    assert page.js("[HD.audio.currentTime, went]") == [190, []]


def test_ends_move_and_keep_their_distance(page):
    at(page, 20)
    page.key("[")
    at(page, 25)
    page.key("]")
    page.click("#drill .dend.b")
    for _ in range(3):
        page.key("ArrowRight", "#drill .dend.b")
    assert page.js(PART)[1] == "0:25.3"
    page.js("document.querySelectorAll('#drill .dtime button')[0].click(); 1")
    assert page.js(PART)[0] == "0:19.8"
    for _ in range(9):
        page.js("document.querySelector('#drill .dend.a').dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight', shiftKey: true, bubbles: true})); 1")
    assert page.js(PART) == ["0:24.8", "0:25.3"]
    slider = page.js("(e => [e.getAttribute('role'), e.getAttribute('aria-valuetext'), +e.getAttribute('aria-valuemax')])(document.querySelector('#drill .dend.a'))")
    assert slider == ["slider", "0:24.8", 200]
    # the mouse, over the line of the whole song
    page.drag_by(*page.at("#drill .dend.b"), 200, 0)
    wide = page.js("document.querySelector('.dtrack').clientWidth")
    assert abs(page.js("+document.querySelector('#drill .dend.b').getAttribute('aria-valuenow')") - (25.3 + 200 / wide * 200)) < 1.5


def test_lines_of_the_lyrics(page):
    at(page, 21)
    button(page, "This line")
    assert page.js(PART) == ["0:20.5", "0:30.5"]
    button(page, "And the next")
    assert page.js(PART) == ["0:20.5", "0:40.5"]
    play(page, 2)  # lyrics without times
    assert page.js("document.querySelector('#drill .btn').hidden") is not True and page.js(PART) == [None, None]
    assert page.js("[...document.querySelectorAll('#drill .btn')].find(b => b.textContent === 'This line').offsetParent") is None


def test_speed(page):
    for _ in range(12):
        page.js("document.querySelector('#drill [aria-label=Slower]').click(); 1")
    rates = "HD.players.map(a => [a.playbackRate, a.defaultPlaybackRate, a.preservesPitch])"
    assert page.js(rates) == [[.5, .5, True]] * 2 and page.text("#drill .dsaid") == ["50%"] and page.js("document.querySelector('#drill [aria-label=Slower]').disabled")
    page.key("n")  # the next song has the same speed, and no part
    assert page.js(rates) == [[.5, .5, True]] * 2
    page.js("document.querySelector('#drill .dsaid').click(); 1")
    assert page.js(rates)[0][0] == 1
    for _ in range(7):
        page.js("document.querySelector('#drill [aria-label=Faster]').click(); 1")
    assert page.js(rates)[0][0] == 1.25
    page.key("r")
    assert page.js(rates) == [[1, 1, True]] * 2


def test_save_and_take_back(page):
    at(page, 20.4)
    page.key("[")
    at(page, 31)
    page.key("]")
    page.js("document.querySelector('#drill [aria-label=Slower]').click(); 1")
    button(page, "Parts")
    page.choose("Save this part…")
    page.wait("document.querySelector('#dlg').open")
    assert page.js("document.querySelector('#dlg input').value") == "Line 2"
    page.js("document.querySelector('#dlg input').value = 'The high one'; document.querySelector('#dlg .row button').click(); 1")
    key = page.js("HD.songs[2].i")
    page.wait("HD.store.get('drills')")
    assert page.js("HD.store.get('drills')") == {key: [[20.4, 31, "The high one", 95]]} and "Parts (1)" in page.text(BTN)
    page.js("HD.practise(false); HD.practise(); 1")
    assert page.js(PART) == [None, None]
    button(page, "Parts")
    page.choose("The high one, 95%")
    assert page.js(PART) == ["0:20.4", "0:31.0"] and page.js("[HD.audio.currentTime, HD.audio.playbackRate]") == [20.4, .95]
    data = page.js("HD.exportData()")
    assert data["drills"] == {key: [[20.4, 31, "The high one", 95]]}
    more = {**data, "drills": {key: [[20.4, 31, "Other name", 50], [50, 60, "", 100]]}}
    assert "Imported" in page.js(f"HD.importData({json.dumps(more)}, 'merge')")
    assert page.js("HD.store.get('drills')") == {key: [[20.4, 31, "The high one", 95], [50, 60, "", 100]]}
    for wrong in ([[5, 2, "", 100]], [[1, 2, "", 500]], [[1, 2, 3, 100]], "x"):
        assert "damaged" in page.js(f"HD.importData({json.dumps({**data, 'drills': {key: wrong}})}, 'merge')"), wrong


def test_it_goes_into_the_window_that_is_open(page):
    page.js("HD.sing(); 1")
    page.wait("!!document.querySelector('#sing #drill')")
    page.js("HD.sing(); 1")
    page.wait("document.querySelector('#drill').nextElementSibling?.id === 'bar'")
    assert page.errors == []


def test_real_sound_without_gaps_is_slowed_down_too(album):  # noqa: F811
    """The player that joins songs without a gap has no speed, so the ordinary one takes over while you practise."""
    page = album()
    assert page.js("!!HD.audio.flow")
    page.js("HD.practise(); 1")
    page.wait("!HD.audio.flow && !HD.audio.paused && HD.audio.currentTime > .2", 20)
    page.js("""HD.audio.currentTime = 1; window.wait = ms => new Promise(r => setTimeout(r, ms));
        (async () => { await wait(300); dispatchEvent(new KeyboardEvent('keydown', {key: '['})); await wait(900); dispatchEvent(new KeyboardEvent('keydown', {key: ']'})); for (let i = 0; i < 10; i++) document.querySelector('#drill [aria-label=Slower]').click(); })()""")
    span = page.js("[...document.querySelectorAll('#drill .dend')].map(e => +e.getAttribute('aria-valuenow'))")
    seen = page.js("(async () => { const o = []; for (let i = 0; i < 90; i++) { o.push(HD.audio.currentTime); await wait(40) } return o })()")
    assert min(seen) >= span[0] - .05 and max(seen) <= span[1] + .12, (span, min(seen), max(seen))
    back = [i for i in range(1, len(seen)) if seen[i] < seen[i - 1] - .2]
    assert back and page.js("[HD.audio.playbackRate, HD.reasons().length]") == [.5, 3]
    page.js("HD.practise(false); HD.step(1); 1")
    page.wait("HD.audio.flow && HD.audio.currentTime > .2", 20)  # and back again
    assert page.errors == []


@pytest.mark.parametrize("width, height", [(390, 780), (360, 640), (780, 390), (667, 375)])
def test_on_a_phone(page, width, height):
    """The strip and the buttons of the player are all in sight, above the bar and in the sheet of the song that plays."""
    page.phone(width, height)
    at(page, 20)
    page.key("[")
    at(page, 31)
    page.key("]")
    out = "[...document.querySelectorAll('#drill button, #drill .dend, {} .mpp')].filter(e => e.offsetParent).map(e => e.getBoundingClientRect()).filter(r => r.left < 0 || r.right > innerWidth || r.top < 0 || r.bottom > innerHeight + 1).length"
    assert page.js(out.format("#none")) == 0 and page.js("document.documentElement.scrollWidth") == width
    page.js("document.querySelector('#now').click(); 1")
    page.wait("!!document.querySelector('#msheet[open] #drill')")
    page.wait(out.format("#msheet") + " === 0", 3)
    assert page.js("document.querySelector('#msheet').scrollWidth") == width and page.errors == []
