import json

import pytest

ALBUM = "HD.albums.find(a => a.t === 'Aasai').s"
LONG = "HD.albums.find(a => a.t === 'Alai Payuthey').s"


@pytest.fixture(params=["plain", "tools", "joined"])
def page(library, open_page, request):
    """Everything here must also work with the sound tools on, where songs come from the folder instead of a link."""
    page = open_page(library)
    if request.param != "plain":
        page.connect()
    if request.param == "joined":  # the page reads and lines up the songs itself
        page.js("HD.setJoin(true)")
    return page


def state(page):
    return page.js("({titles: HD.state.queue.map(s => s.t), pos: HD.state.pos, paused: HD.audio.paused,"
                   "now: HD.state.queue[HD.state.pos]?.t, src: decodeURIComponent((HD.audio.u || '').split('/').pop())})")


def log_songs(page):
    page.js("window.heard = []; HD.on('song', s => heard.push(s.t)); window.done = []; HD.on('played', s => done.push(s.t))")


def playing(page, title):
    page.wait(f"HD.state.queue[HD.state.pos]?.t === {json.dumps(title)} && !HD.audio.paused && HD.audio.currentTime > 0")


def test_plays_through_and_stops(page):
    log_songs(page)
    page.js(f"HD.play({ALBUM}, 0)")
    page.wait("heard.length === 3 && HD.audio.ended")
    assert page.js("heard") == ["Pulveli", "Meenamma", "Shockadikkudhu"] == page.js("done")
    assert state(page)["pos"] == 2


def test_repeat(page):
    log_songs(page)
    page.js(f"HD.setRepeat('all'); HD.play({ALBUM}, 2)")
    page.wait("heard.length >= 2")
    assert page.js("heard.slice(0, 2)") == ["Shockadikkudhu", "Pulveli"]
    page.js(f"HD.setRepeat('one'); heard = []; HD.play({ALBUM}, 1)")
    page.wait("done.filter(t => t === 'Meenamma').length === 2")
    assert set(page.js("heard")) == {"Meenamma"}


def test_previous(page):
    page.js(f"HD.play({ALBUM}, 1)")
    playing(page, "Meenamma")
    page.js("HD.audio.pause(); HD.step(-1)")
    assert state(page)["now"] == "Pulveli"
    page.js("Object.defineProperty(HD.audio, 'currentTime', {get: () => 5, set(v) { window.sought = v }, configurable: true}); HD.step(1)")
    assert state(page)["now"] == "Meenamma"
    page.js("Object.defineProperty(HD.audio, 'currentTime', {get: () => 5, set(v) { window.sought = v }, configurable: true}); HD.step(-1)")
    assert state(page)["now"] == "Meenamma" and page.js("sought") == 0


def test_shuffle_songs(page):
    page.js("HD.setShuffle('songs'); HD.play(HD.songs, 3)")
    first = state(page)
    assert first["pos"] == 0 and sorted(first["titles"]) == sorted(page.js("HD.songs.map(s => s.t)"))
    assert first["now"] == page.js("HD.songs[3].t")
    page.js("HD.step(1); HD.step(1); HD.step(-1)")
    assert state(page)["now"] == first["titles"][1]
    now = state(page)["now"]
    page.js("HD.setShuffle('')")
    assert state(page)["titles"] == page.js("HD.songs.map(s => s.t)") and state(page)["now"] == now


def test_shuffle_really_shuffles(page):
    page.js("HD.setShuffle('songs')")
    orders = {tuple(page.js("(HD.play(HD.songs, 0), HD.state.queue.map(s => s.t))")) for _ in range(6)}
    assert len(orders) > 1


def test_shuffle_albums(page):
    page.js(f"HD.setShuffle('albums'); HD.play(HD.songs, HD.songs.indexOf({ALBUM}[1]))")
    s = state(page)
    assert s["now"] == "Meenamma" and s["titles"][:3] == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    at = s["titles"].index("Snehithane")
    assert s["titles"][at:at + 3] == ["Snehithane", "Pachai Nirame", "Endrendrum Punnagai"]


def test_queue_edits(page):
    page.js(f"HD.setRepeat('one'); HD.play({ALBUM}, 1)")  # the song lasts a second, and must not run out during this
    playing(page, "Meenamma")
    page.js(f"HD.audio.loop = true; HD.playNext([{LONG}[0], {LONG}[1]]); HD.addToQueue([{LONG}[2]])")
    s = state(page)
    assert s["titles"] == ["Pulveli", "Meenamma", "Snehithane", "Pachai Nirame", "Shockadikkudhu", "Endrendrum Punnagai"]
    page.js("HD.move(5, 0)")
    s = state(page)
    assert s["titles"][:3] == ["Endrendrum Punnagai", "Pulveli", "Meenamma"] and (s["pos"], s["now"]) == (2, "Meenamma")
    page.js("HD.remove(0); HD.remove(3)")
    s = state(page)
    assert s["titles"] == ["Pulveli", "Meenamma", "Snehithane", "Shockadikkudhu"] and s["pos"] == 1
    playing(page, "Meenamma")
    page.js("HD.move(1, 3)")
    assert (state(page)["pos"], state(page)["now"]) == (3, "Meenamma")
    playing(page, "Meenamma")


def test_queue_edits_while_shuffled_survive_unshuffle(page):
    page.js(f"HD.setShuffle('songs'); HD.play({ALBUM}, 0); HD.audio.pause(); HD.addToQueue([{LONG}[0]]); HD.playNext([{LONG}[1]])")
    assert state(page)["titles"][1] == "Pachai Nirame"
    page.js("HD.setShuffle('')")
    assert state(page)["titles"] == ["Pulveli", "Pachai Nirame", "Meenamma", "Shockadikkudhu", "Snehithane"]


def test_removing_the_current_song(page):
    page.js(f"HD.play({ALBUM}, 0)")
    playing(page, "Pulveli")
    page.js("HD.audio.pause(); HD.remove(0)")
    assert (state(page)["now"], state(page)["pos"]) == ("Meenamma", 0)
    page.js("HD.remove(0); HD.remove(0)")
    assert state(page)["titles"] == [] and page.text("#now") == ["Pick a song to start."]
    assert page.errors == []


def test_adding_to_an_empty_queue_does_not_start_sound(page):
    page.js(f"HD.addToQueue([{ALBUM}[0]])")
    assert (state(page)["now"], state(page)["paused"]) == ("Pulveli", True)
    page.click("#pp")
    playing(page, "Pulveli")


def test_drive_gone(own_library, open_page):
    page = open_page(own_library)
    (own_library.parent / "Tamil").rename(own_library.parent / "Unplugged")
    page.js("window.said = []; const say = HD.say; HD.say = t => { said.push(t); say(t) }; HD.setRepeat('all')")
    page.js("HD.play(HD.songs, 0)")
    page.wait("said.at(-1) === 'Three songs in a row would not play. Is the drive connected?'")
    page.js("new Promise(r => setTimeout(r, 1500))")
    assert len(page.js("said")) == 3 and len(state(page)["titles"]) == 8 and page.js("document.querySelector('#pp').title") == "Play"
    (own_library.parent / "Unplugged").rename(own_library.parent / "Tamil")
    page.click("#pp")
    page.wait("!HD.audio.paused && HD.audio.currentTime > 0")


def test_played_counts_listening_once(page):
    page.js("window.done = []; HD.on('played', s => done.push(s.t))")
    page.js(f"HD.play({ALBUM}, 0)")
    page.wait("done.length === 1")
    page.js("HD.audio.pause(); HD.audio.currentTime = 0; new Promise(r => setTimeout(r, 200))")
    page.js("HD.audio.currentTime = .95; new Promise(r => setTimeout(r, 200))")
    assert page.js("done") == ["Pulveli"]


def test_skipping_ahead_is_not_a_listen(page):
    page.js("window.done = []; HD.on('played', s => done.push(s.t))")
    page.js(f"HD.setRepeat('one'); HD.play({ALBUM}, 0)")
    page.wait("HD.audio.currentTime > 0")
    page.js("HD.audio.currentTime = .9; new Promise(r => setTimeout(r, 60))")
    assert page.js("done") == []


def test_long_songs_count_after_four_minutes(page):
    assert page.js("[HD.enough(200), HD.enough(1000)]") == [100, 240]


def loudness(page):
    """The song's own volume, times the one at the end of the sound tools."""
    page.js("new Promise(r => setTimeout(r, 250))")
    return page.js("HD.audio.muted ? 0 : HD.audio.volume * (HD.sound.on ? HD.sound.master.gain.value : 1)")


def test_seek_bar_and_volume(page):
    page.set("#level", "")
    page.js(f"HD.play({ALBUM}, 0)")
    page.wait("HD.audio.readyState >= 1")
    page.js("HD.audio.pause()")
    page.set("#seek", 500)
    assert abs(page.js("HD.audio.currentTime") - .5) < .02
    page.set("#vol", 50)
    assert loudness(page) == pytest.approx(.25, abs=.001)
    page.reload()
    assert page.js("document.querySelector('#vol').value") == "50"


def test_unsupported_format_is_not_blamed_on_the_drive(own_library, open_page):
    from build_player import build
    folder = own_library.parent / "Tamil/2020s/Tips"
    folder.mkdir(parents=True)
    for n in range(3):
        (folder / f"{n} - Song{n}.m4a").write_bytes(b"alac")
    build(own_library.parent, progress=lambda *_: None)
    page = open_page(own_library)
    page.js("window.said = []; const say = HD.say; HD.say = t => { said.push(t); say(t) }; HD.play(HD.albums.find(a => a.t === 'Tips').s, 0)")
    page.wait("said.length === 3")
    assert page.js("said") == ["Cannot play Song0. Skipping it.", "Cannot play Song1. Skipping it.",
                               "This browser cannot play these .m4a songs."]
