"""Mixes, the endless queue, the sleep timer, the mini player, full screen, and choosing the keys."""
import json

import pytest

from browser import made_up

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
NOW = "HD.state.queue[HD.state.pos]?.t"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said=[];const say=HD.say;HD.say=(...t)=>{said.push(t[0]);say(...t)}")
    return p


def album(name, top, year, *songs):
    return {"p": f"{top}/{year[:3]}0s/{name}", "t": name, "y": year, "s": [
        {"i": f"{name}{n:03}", "f": f"{n}.flac", "t": f"{name} {n}", "d": 200, **s} for n, s in enumerate(songs)]}


@pytest.fixture
def crowd(tmp_path, open_page):
    """Songs with a known likeness to "First 0". Nothing sounds, as there are no files."""
    janaki = [{"a": ["S. Janaki"], "c": ["Ilaiyaraaja"]}] * 40
    return open_page(made_up(tmp_path, [
        album("First", "Tamil", "1985", *janaki),
        album("Same singer", "Tamil", "1999", *[{"a": ["S.Janaki"], "c": ["Deva"]}] * 20),
        album("Unrelated", "Tamil", "2015", *[{"a": ["Anirudh"], "c": ["Anirudh"]}] * 30),
        album("Another language", "Hindi", "1985", *[{"a": ["Lata"], "c": ["Ilaiyaraaja"]}] * 30),
        album("Left out", "Tamil", "1985", {**janaki[0], "d": 60}, {**janaki[0], "t": "Love Theme"}, {**janaki[0], "t": "Sad BGM"},
              {**janaki[0], "t": "Song (Karaoke)"}, {**janaki[0], "t": "Dialogue 2"}, {**janaki[0], "t": "First 1"})]))


FIRST = "HD.songs.find(s=>s.t==='First 0')"


def test_mix(crowd):
    page = crowd
    page.js(f"HD.startMix({FIRST})")
    queue = page.js("HD.state.queue.map(s=>s.t)")
    assert len(queue) == 31 == len(set(queue)) and queue[0] == "First 0" and page.js("HD.state.pos") == 0
    assert not {"Left out 0", "Love Theme", "Sad BGM", "Song (Karaoke)", "Dialogue 2"} & set(page.js(f"HD.like({FIRST},300).map(s=>s.t)"))


def test_mix_prefers_what_is_shared(crowd):
    page = crowd
    page.js("Math.random=()=>.5;HD.setPick('c',null)")
    likes = lambda n: [t.rstrip("0123456789 ") for t in page.js(f"HD.like({FIRST},{n}).map(s=>s.t)")]
    assert set(likes(13)) == {"First"}  # the best 39 are the 39 others from the album
    assert set(likes(19)) == {"First", "Same singer"}
    page.js("HD.rate(HD.songs.filter(s=>s.al.t==='Unrelated'),5)")
    assert page.js(f"HD.likeness({FIRST},HD.songs.find(s=>s.t==='Unrelated 0'))") == 3.5
    assert page.js(f"HD.likeness({FIRST},HD.songs.find(s=>s.t==='Same singer 0'))") == 4
    assert page.js(f"HD.likeness({FIRST},HD.songs.find(s=>s.t==='Another language 0'))") == 2
    assert page.js(f"HD.likeness({FIRST},HD.songs.find(s=>s.t==='First 5'))") == 9


def test_mix_goes_on_with_the_song_that_plays(page):
    page.js(f"HD.enough=()=>1e9;HD.songs.forEach(s=>s.d=200);HD.audio.loop=true;HD.play({AASAI},1)")
    page.wait("HD.audio.currentTime>.2")
    page.js("window.loads=0;HD.on('song',()=>loads++);HD.startMix(HD.state.queue[1])")
    assert page.js("[loads,HD.state.pos,HD.state.queue[0].t,HD.audio.paused]") == [0, 0, "Meenamma", False]
    assert page.js("HD.state.queue.length") == 8


def test_mix_from_the_menu(crowd):
    page = crowd
    page.tap(".pane[data-k=songs] .tr", 0, button="right")
    page.js("[...document.querySelectorAll('#menu button')].find(b=>b.textContent==='Start a mix').click()")
    assert page.js("HD.state.queue.length") == 31


def test_endless(page):
    page.js("HD.songs.forEach(s=>s.d=200);window.want=1")
    page.js("HD.endless(true);HD.setRepeat('all');HD.play([HD.songs[0]],0)")
    assert page.js("HD.state.queue.length") == 1  # Repeat comes first
    page.js("HD.setRepeat('');HD.play([HD.songs[0]],0)")
    page.wait("HD.state.queue.length>1")
    queue = page.js("HD.state.queue.map(s=>s.i)")
    assert len(queue) == 8 == len(set(queue))  # all there is
    page.js("HD.endless(false);HD.play([HD.songs[0]],0);new Promise(r=>setTimeout(r,600))")
    assert page.js("HD.state.queue.length") == 1


def test_endless_adds_ten(crowd):
    page = crowd
    page.js("HD.endless(true);HD.play(HD.songs.slice(0,5),0)")
    assert page.js("HD.state.queue.length") == 5  # four are left
    page.js("HD.step(1)")
    page.wait("HD.state.queue.length===15")
    page.reload()
    assert page.js("document.querySelector('.endless').getAttribute('aria-pressed')") == "true"


def test_endless_after_clearing_the_queue(page):
    page.js(f"HD.songs.forEach(s=>s.d=200);HD.endless(true);HD.play({AASAI},0);HD.clearQueue()")
    page.wait("HD.state.pos===1&&!HD.audio.paused")  # goes on, though nothing was left


def test_sleep(page):
    page.js(f"HD.audio.loop=true;HD.play({AASAI},0)")
    page.wait("HD.audio.currentTime>.1")
    page.js("window.stops=0;HD.on('state',()=>stops+=HD.audio.paused);HD.sleep(.01)")
    assert page.js("document.querySelector('#sleep').getAttribute('aria-pressed')") == "true"
    page.wait("HD.audio.paused")
    assert page.js("document.querySelector('#sleep').getAttribute('aria-pressed')") == "false"
    page.js("HD.toggle()")
    page.wait("!HD.audio.paused")
    page.js("new Promise(r=>setTimeout(r,900))")
    assert not page.js("HD.audio.paused")  # once is enough


def test_sleep_off(page):
    page.js(f"HD.audio.loop=true;HD.play({AASAI},0);HD.sleep(.01);HD.sleep(null)")
    page.js("new Promise(r=>setTimeout(r,1200))")
    assert not page.js("HD.audio.paused")


@pytest.mark.parametrize("change", ["1", "HD.setRepeat('one')", "document.querySelector('#fade').value=1,document.querySelector('#fade').oninput()"])
def test_sleep_after_this_song(page, change):
    page.js(f"{change};HD.sleep('end');window.heard=[];HD.on('played',s=>heard.push(s.t));HD.play({AASAI},0)")
    page.wait("heard.length===1&&HD.audio.paused")
    page.js("new Promise(r=>setTimeout(r,700))")
    assert page.js("[HD.audio.paused,heard.length]") == [True, 1]
    page.js("HD.toggle()")
    page.wait("heard.length===2")  # and then it is as before


def test_sleep_menu(page):
    page.click("#sleep")
    assert page.text("#menu button") == ["✓Off", "15 minutes", "30 minutes", "60 minutes", "After this song", "After this album", "After 3 songs"]
    page.js("document.querySelectorAll('#menu button')[2].click()")
    assert page.js("said.at(-1)") == "The music stops in 30 minutes." and "30 min" in page.js("document.querySelector('#sleep').tip")


def test_mini(page):
    page.js(f"HD.audio.loop=true;HD.play({AASAI},0)")
    page.wait("HD.audio.currentTime>.1")
    page.tap("#mini")
    page.wait("!!documentPictureInPicture.window?.document.querySelector('b')")
    page.js("window.w=documentPictureInPicture.window.document;1")
    assert page.js("w.querySelector('b').textContent") == "Pulveli" and page.js("w.querySelectorAll('.cov,.hrt,.prev,.pp,.next,input[type=range]').length") == 6
    page.js("w.querySelector('.next').dispatchEvent(new PointerEvent('pointerover',{bubbles:true,pointerType:'mouse'}))")
    page.wait("w.querySelector('#tipname span')?.textContent==='Next'")  # in its own window, and in Oli's look
    page.js("w.querySelector('.hrt').click()")
    assert page.js("HD.store.get('fav').length") == 1 and page.js("w.querySelector('.hrt').getAttribute('aria-pressed')") == "true"
    page.js("w.querySelector('.next').click()")
    page.wait("w.querySelector('b').textContent==='Meenamma'&&!HD.audio.paused")
    page.js("w.querySelector('.pp').click()")
    page.wait("HD.audio.paused")
    page.js("w.body.dispatchEvent(new KeyboardEvent('keydown',{key:' ',bubbles:true,cancelable:true}))")
    page.wait("!HD.audio.paused")
    page.js("documentPictureInPicture.window.close()")
    page.wait("!documentPictureInPicture.window")
    assert not page.js("HD.audio.paused")
    page.js("HD.step(1)")  # nothing is left behind that still wants to paint


def test_no_mini(library, open_page):
    page = open_page(library)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="delete window.documentPictureInPicture")
    page.reload()
    assert page.js("document.querySelector('#mini').hidden") and page.js("typeof HD.mini") == "function"


def layout(page):
    return page.js("[[...document.querySelectorAll('#tabs [aria-selected=true]')].map(b=>b.textContent)[0]??null,HD.ui.grid().flat()]")


def test_full_screen_is_the_same_view(page):
    page.tab("Albums")
    was = layout(page)
    page.js("window.kept = document.querySelector('.pane[data-k=songs]')")
    page.tap("#full")
    page.wait("!!document.fullscreenElement")
    assert layout(page) == was and page.js("kept.isConnected") is True  # not even drawn again
    page.wait("document.querySelector('#full').getAttribute('aria-pressed') === 'true'")
    assert page.js("document.querySelector('#full').tip") == "Leave full screen"
    page.tap("#full")
    page.wait("!document.fullscreenElement && document.querySelector('#full').getAttribute('aria-pressed') === 'false'")
    assert layout(page) == was and page.js("kept.isConnected") is True and page.errors == []


def test_what_is_changed_in_full_screen_stays(page):
    page.tap("#full")
    page.wait("!!document.fullscreenElement")
    page.tab("Albums")
    page.js("HD.ui.hide('details');HD.setPick('c', 'deva')")
    changed = layout(page)
    page.js("document.exitFullscreen()")
    page.wait("!document.fullscreenElement")
    assert changed[0] == "Albums" and "details" not in changed[1] and layout(page) == changed
    page.wait("HD.exportData().ui?.cur === 2")
    page.reload()
    assert layout(page) == changed


def test_the_button_knows_the_full_screen_of_the_browser(page):
    """F11 does not tell the page, but its size does."""
    window = page.send("Browser.getWindowForTarget")["windowId"]
    page.send("Browser.setWindowBounds", windowId=window, bounds={"windowState": "fullscreen"})
    page.wait("matchMedia('(display-mode:fullscreen)').matches")
    page.wait("document.querySelector('#full').getAttribute('aria-pressed') === 'true'")
    page.tap("#full")
    assert page.js("said.at(-1)") == "Press F11 to leave full screen."
    page.send("Browser.setWindowBounds", windowId=window, bounds={"windowState": "normal"})
    page.wait("document.querySelector('#full').getAttribute('aria-pressed') === 'false'")


def keys(page):
    return page.js("[...document.querySelectorAll('#keys .key')].map(b=>[b.dataset.a,b.textContent])")


def choose(page, action, key):
    page.js(f"document.querySelector('#keys .key[data-a={action}]').click()")
    page.key(key, "#keys")


def test_shortcuts(page):
    page.js("document.querySelector('#keysb').click()")
    page.wait("document.querySelector('#keys').open")
    assert dict(keys(page))["next"] == "N" and dict(keys(page))["play"] == "Space"
    choose(page, "next", "x")
    assert dict(keys(page))["next"] == "X" and page.js("HD.store.get('settings').keys") == {"next": "x"}
    page.js("document.querySelector('#keys').close();window.steps=0;const step=HD.step;HD.step=k=>steps+=k")
    page.key("n"), page.key("x")
    assert page.js("steps") == 1
    page.reload()
    page.js("window.steps=0;HD.step=k=>steps+=k")
    page.key("n"), page.key("x")
    assert page.js("steps") == 1
    page.key("?")
    assert "X" in page.text("#help kbd")


def test_a_key_moves_to_its_new_action(page):
    page.js("document.querySelector('#keysb').click()")
    choose(page, "next", "F")
    assert dict(keys(page))["next"] == "F" and dict(keys(page))["favourite"] == "–"
    assert page.js("said.at(-1)") == "F was for Favourite, which has no key now."
    page.js("document.querySelector('#keys').close();window.steps=0;const step=HD.step;HD.step=k=>steps+=k")
    page.key("f")
    assert page.js("[steps,HD.store.get('fav',[]).length]") == [1, 0]
    page.js("document.querySelector('#keysb').click();document.querySelector('#keys .reset').click()")
    assert dict(keys(page))["next"] == "N" and dict(keys(page))["favourite"] == "F"


def test_keys_that_cannot_be_chosen(page):
    page.js("document.querySelector('#keysb').click()")
    for key in ("Tab", "Enter", "Shift", "Control"):
        choose(page, "next", key)
    assert dict(keys(page))["next"] == "Press a key…"  # still waiting
    page.key("Escape", "#keys")
    assert dict(keys(page))["next"] == "N" and page.js("document.querySelector('#keys').open") and "keys" not in page.js("HD.store.get('settings',{})")


def test_similar_songs_are_looked_for_after_the_song_starts(crowd):
    page = crowd
    page.js("HD.endless(true); window.order = []; const find = HD.like; HD.like = (...x) => { order.push('find'); return find(...x) }; const play = Audio.prototype.play;"
            "HTMLMediaElement.prototype.play = function () { order.push('play'); return new Promise(() => {}) }; HD.play(HD.songs.slice(0, 2), 0)")
    page.wait("order.includes('find')")
    assert page.js("order.indexOf('play')") == 0
