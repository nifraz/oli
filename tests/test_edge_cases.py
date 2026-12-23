"""Faults found in review, each pinned by a test."""
import json
import shutil
import sys

import pytest

import build_player
import scan as scanner
from build_player import build
from scan import ScanStopped

quiet = {"progress": lambda *_: None}
AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey').s"
NOW = "HD.state.queue[HD.state.pos]?.t"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def mouse(page, selector, across=.5, index=0):
    x, y = page.js(f"(() => {{ const r = document.querySelectorAll({json.dumps(selector)})[{index}].getBoundingClientRect();"
                   f"return [r.left + r.width * {across}, r.top + r.height / 2] }})()")
    for kind in ("mousePressed", "mouseReleased"):
        page.send("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)


def press(page, key, code, text=""):
    page.send("Input.dispatchKeyEvent", type="keyDown", key=key, code=code, windowsVirtualKeyCode={" ": 32, "ArrowRight": 39}[key], text=text)
    page.send("Input.dispatchKeyEvent", type="keyUp", key=key, code=code)


def queue(page):
    return page.js("HD.state.queue.map(s => s.t)")


def test_keys_after_using_a_slider(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.loop = true")
    page.wait("HD.audio.currentTime > 0")
    mouse(page, "#seek", .3)
    press(page, " ", "Space", " ")
    assert page.js("HD.audio.paused") is True
    mouse(page, "#vol", .5)
    press(page, "ArrowRight", "ArrowRight")
    assert page.js("HD.audio.currentTime") > .9
    page.js("document.querySelector('#seek').focus(); HD.audio.currentTime = 0")
    press(page, "ArrowRight", "ArrowRight")
    assert page.js("HD.audio.currentTime") > .9


def test_held_keys_do_not_repeat(page):
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause(); for (const repeat of [false, true, true])"
            "document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'n', repeat, bubbles: true}))")
    assert page.js("HD.state.pos") == 1


def test_seek_bar_is_usable_at_any_width(page):
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause()")
    got = {}
    for width in (1400, 1160, 1100, 1061, 1060, 1000, 900, 830, 700, 420):
        page.size(width, 800)
        got[width] = page.js("[Math.round(document.querySelector('#seek').getBoundingClientRect().width), document.documentElement.scrollWidth <= innerWidth]")
    assert all(w >= 120 and fits for w, fits in got.values()), got


def test_removed_songs_are_stepped_over(own_library, open_page):
    page = open_page(own_library)
    page.js(f"window.LONG = [...{AASAI}, ...{ALAI}]; HD.play(LONG, 0); HD.audio.pause()")
    shutil.rmtree(own_library.parent / "Tamil/1990s")
    build(own_library.parent, accept_removals=True, **quiet)
    page.reload()
    page.js("window.said = []; const say = HD.say; HD.say = t => { said.push(t); say(t) }")
    page.click("#pp")
    page.wait("HD.audio.currentTime > 0")
    assert page.js(NOW) == "Snehithane" and page.js("said") == []


def test_only_removed_songs_left(own_library, open_page):
    page = open_page(own_library)
    page.js(f"HD.setRepeat('all'); HD.play({AASAI}, 0); HD.audio.pause()")
    shutil.rmtree(own_library.parent / "Tamil/1990s")
    build(own_library.parent, accept_removals=True, **quiet)
    page.reload()
    page.click("#pp")
    assert page.js("document.querySelector('#pp').title") == "Play" and page.errors == []


def test_shuffled_albums_start_at_the_first_song_each_round(page):
    starts = page.js(f"""(() => {{ const out = []; HD.setRepeat('all'); HD.setShuffle('albums');
        for (let n = 0; n < 15; n++) {{ HD.play([...{AASAI}, ...{ALAI}], 0); HD.audio.pause(); for (let k = HD.state.pos; k < 6; k++) HD.step(1); out.push(HD.state.queue[HD.state.pos].t) }}
        return [...new Set(out)] }})()""")
    assert set(starts) <= {"Pulveli", "Snehithane"}


def test_previous_gets_past_a_broken_song(own_library, open_page):
    (own_library.parent / "Tamil/1990s/Aasai (1995)/02 - s.flac").write_bytes(b"nope")
    page = open_page(own_library)
    page.js(f"HD.play({AASAI}, 2); HD.audio.loop = true")
    page.wait("HD.audio.currentTime > 0")
    page.click("#prev")
    page.wait(f"{NOW} === 'Pulveli' && HD.audio.currentTime > 0")


def test_pausing_while_a_broken_song_is_skipped(own_library, open_page):
    (own_library.parent / "Tamil/1990s/Aasai (1995)/02 - s.flac").write_bytes(b"nope")
    page = open_page(own_library)
    page.js(f"HD.play({AASAI}, 1)")
    page.wait("!document.querySelector('#msg').hidden")
    page.click("#pp")
    page.js("new Promise(r => setTimeout(r, 1200))")
    assert page.js(NOW) == "Meenamma" and page.js("document.querySelector('#pp').title") == "Play"


def test_seek_bar_let_go_where_it_started(page):
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause()")
    page.wait("HD.audio.readyState >= 1")
    page.js("""(() => { const s = document.querySelector('#seek'); s.value = 300; s.dispatchEvent(new Event('input'));
        s.value = 0; s.dispatchEvent(new Event('input')); s.dispatchEvent(new PointerEvent('pointerup', {bubbles: true})) })()""")
    page.js("new Promise(r => setTimeout(() => { HD.audio.currentTime = .5; setTimeout(r, 300) }, 50))")
    assert abs(int(page.js("document.querySelector('#seek').value")) - 500) < 30


def test_adding_the_same_export_again(page):
    page.js("HD.addToList('Rain', [HD.songs[0]])")
    data = json.dumps({"app": "hd-player", "v": 1, "lists": [{"name": "Rain", "songs": [{"id": "q", "t": "Other", "a": []}]}]})
    for _ in range(3):
        page.js(f"HD.importData({data}, 'merge')")
    assert [x["name"] for x in page.js("HD.store.get('lists')")] == ["Rain", "Rain (2)"]


def test_one_failed_save_does_not_stick(page):
    page.js("""(() => { const real = Storage.prototype.setItem; let fail = true;
        Storage.prototype.setItem = function (k, v) { if (fail && k.endsWith('fav')) { fail = false; throw new DOMException('full') } return real.call(this, k, v) };
        for (const n of [0, 1, 2]) HD.favourite(HD.songs[n]); HD.favourite(HD.songs[2]) })()""")
    assert page.js("JSON.parse(localStorage.getItem('hdplayer:fav'))") == page.js("[HD.songs[0].i, HD.songs[1].i]")
    page.js("localStorage.setItem('hdplayer:fav', '[]')")
    assert page.js("HD.store.get('fav')") == []


def test_playing_on_after_adding_to_a_finished_queue(page):
    page.js(f"HD.play([{AASAI}[0]], 0)")
    page.wait("HD.audio.ended")
    page.js(f"HD.addToQueue([{ALAI}[0]])")
    page.click("#pp")
    page.wait("HD.audio.currentTime > 0 && !HD.audio.ended")
    assert page.js(NOW) == "Snehithane"


def test_removing_the_last_song_while_it_plays(page):
    page.js(f"HD.play({AASAI}, 2); HD.audio.loop = true")
    page.wait("HD.audio.currentTime > 0")
    page.js("HD.remove(2)")
    assert page.js(NOW) == "Meenamma" and page.js("HD.audio.paused") is True


@pytest.mark.parametrize("damage", [lambda f: f.unlink(), lambda f: f.write_text("{")])
def test_safety_stop_works_without_the_cache(lib, damage):
    build(lib, **quiet)
    text = (lib / "_Player/library.js").read_text("utf-8").replace('"m":', '"m":1')  # dates that only the old data knows
    (lib / "_Player/library.js").write_text(text, "utf-8")
    damage(lib / "_Player/cache.json")
    (lib / "Tamil").rename(lib.parent / "away")
    with pytest.raises(ScanStopped):
        build(lib, **quiet)
    assert (lib / "_Player/library.js").read_text("utf-8") == text
    (lib.parent / "away").rename(lib / "Tamil")
    build(lib, **quiet)
    dates = lambda t: sorted(s["m"] for a in json.loads(t[t.index("=") + 1:].rstrip(";\n"))["albums"] for s in a["s"])
    assert dates((lib / "_Player/library.js").read_text("utf-8")) == dates(text)


@pytest.mark.parametrize("when", ["reading", "writing"])
def test_drive_lost_gives_a_message(lib, monkeypatch, capsys, when):
    def gone(*_, **__):
        raise OSError("device not ready")
    if when == "reading":
        calls, real = [], scanner.read_audio
        monkeypatch.setattr(scanner, "read_audio", lambda p: calls.append(p) or (gone() if len(calls) > 3 else real(p)))
        monkeypatch.setattr(scanner, "write", gone)
    else:
        monkeypatch.setattr(build_player, "write", gone)
    monkeypatch.setattr(sys, "argv", ["build_player.py", str(lib)])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **_: None, raising=False)
    assert build_player.main() == 2
    assert "Is the drive" in capsys.readouterr().out
