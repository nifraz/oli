import subprocess

import pytest

from build_player import build

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey').s"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


@pytest.fixture(params=["plain", "tools", "joined"])
def longer(lib, open_page, request):
    for n, seconds in enumerate((4, 4, 1), 1):
        f = lib / "Tamil/1990s/Aasai (1995)" / f"{n:02} - s.flac"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={200 + n * 50}:duration={seconds}",
                        "-metadata", "ALBUM=Aasai", "-metadata", f"TITLE=L{n}", "-metadata", f"TRACKNUMBER={n}", str(f)], check=True)
    build(lib, progress=lambda *_: None)
    page = open_page(lib / "Player.html")
    if request.param != "plain":
        page.connect()
    if request.param == "joined":  # the page reads and lines up the songs itself
        page.js("HD.setJoin(true)")
    return page


def volume(page):
    return page.js("HD.audio.volume")


def test_level(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    assert volume(page) == pytest.approx(.708, abs=.01)
    page.set("#level", "rt")
    assert volume(page) == pytest.approx(.501, abs=.01)
    page.js("HD.step(1); HD.step(1)")
    assert volume(page) == 1
    page.js("HD.step(-1); HD.step(-1)")
    page.set("#level", "")
    assert volume(page) == 1
    page.reload()
    assert page.js("document.querySelector('#level').value") == "" and volume(page) == 1


def test_crossfade(longer):
    page = longer
    assert page.js("[fade.min, fade.max, fade.value].join()") == "0,12,0"
    page.set("#fade", 1)
    page.set("#level", "")
    page.js("""window.max = 0; window.low = 9; const players = HD.players;
        setInterval(() => { const on = players.filter(a => !a.paused && a.currentTime > 0); max = Math.max(max, on.length);
            if (on.length === 2) low = Math.min(low, ...on.map(a => a.volume)) }, 20)""")
    page.js(f"HD.play({AASAI}, 0)")
    page.wait("HD.audio.currentTime > .1")
    page.js("HD.audio.currentTime = 2.5")
    page.wait("HD.state.pos === 1 && HD.audio.currentTime > 1.3")
    assert page.js("max") == 2 and page.js("low") < .6
    assert volume(page) == 1 and page.js("HD.players.filter(a => !a.paused).length") == 1


@pytest.mark.parametrize("setup,start", [("", 1), ("HD.setRepeat('one');", 0)])
def test_no_crossfade(longer, setup, start):
    """Not into a song shorter than twice the fade, and not when one song repeats."""
    page = longer
    page.set("#fade", 1)
    page.js(f"""window.max = 0; setInterval(() => max = Math.max(max, HD.players.filter(a => !a.paused && a.currentTime > 0).length), 20);
        window.heard = 0; HD.on('song', () => heard++); {setup} HD.play({AASAI}, {start})""")
    page.wait("HD.audio.currentTime > .1")
    page.js("HD.audio.currentTime = 2.7")
    page.wait("heard === 2 && HD.audio.currentTime > .1")
    assert page.js("max") == 1


def test_skipping_during_a_crossfade(longer):
    page = longer
    page.set("#fade", 1)
    page.js(f"HD.play({AASAI}, 0)")
    page.wait("HD.audio.currentTime > .1")
    page.js("HD.audio.currentTime = 2.9")
    page.wait("HD.state.pos === 1")
    page.js(f"HD.play({ALAI}, 0)")
    page.wait("HD.audio.currentTime > .1")
    assert page.js("HD.players.filter(a => !a.paused).length") == 1
    page.js("HD.toggle()")
    assert page.js("HD.players.filter(a => !a.paused).length") == 0


def test_media_keys(page):
    page.js(f"HD.play({AASAI}, 1); HD.audio.pause()")
    assert page.js("[navigator.mediaSession.metadata.title, navigator.mediaSession.metadata.album]") == ["Meenamma", "Aasai"]


def test_sleep_after_this_song_with_crossfade(longer):
    page = longer
    page.set("#fade", 1)
    page.js(f"HD.sleep('end');window.heard=[];HD.on('song',s=>heard.push([s.t,HD.players.filter(a=>!a.paused).length]));HD.play({AASAI},0)")
    page.wait("HD.audio.currentTime > .1")
    page.js("HD.audio.currentTime = 2.5")
    page.wait("HD.state.pos === 1")
    page.js("new Promise(r => setTimeout(r, 600))")
    assert page.js("heard") == [["L1", 0], ["L2", 0]] and page.js("HD.players.every(a => a.paused)")
