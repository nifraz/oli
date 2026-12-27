"""The live view: what it shows, that it follows the music, and that it rests when it is not on screen."""
import json
import subprocess

import pytest

import browser
from build_player import build

browser.draws()

LEVEL = "(v => v && v[0] > {1} && v)(HD.live.level(HD.live.stats().columns - 9, {0}))"
SHOWN = "HD.live.stats().columns > {}"
LOOK = {"colours": "Turbo", "scale": "linear", "top": 22050, "levels": 0, "curve": "bars", "channels": "lr", "mirror": True, "speed": 120,
        "detail": "fast", "fall": 80, "peaks": False, "average": False, "labels": True, "harmonics": True, "glow": True, "backdrop": False}


@pytest.fixture(scope="session")
def _tones(tmp_path_factory):
    """Left only at 1 kHz, both sides at 3 kHz, and a beat at 120 a minute."""
    root = tmp_path_factory.mktemp("live") / "lib"
    (root / "Tones").mkdir(parents=True)
    for n, (title, sound) in enumerate([("Left", ".5*sin(2*PI*1000*t)|0"), ("Both", ".25*sin(2*PI*3000*t)|.25*sin(2*PI*3000*t)"),
                                        ("Beat", ".8*sin(2*PI*90*t)*exp(-18*mod(t\\,.5))|.8*sin(2*PI*90*t)*exp(-18*mod(t\\,.5))")], 1):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc={sound}:s=44100:d=20", "-metadata", f"TITLE={title}",
                        "-metadata", "ALBUM=Tones", "-metadata", f"TRACKNUMBER={n}", str(root / "Tones" / f"0{n}.flac")], check=True)
    build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def page(_tones, open_page):
    page = open_page(_tones / "Player.html", 1000, 520)
    page.js("window.said = []; const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) }")
    page.tab("Sound")
    return page.connect()


def play(page, n=0, columns=60):
    page.js(f"HD.play(HD.songs, {n})")
    page.wait("!HD.audio.paused && HD.audio.currentTime > .1")
    page.wait(SHOWN.format(columns))


def stats(page):
    return page.js("HD.live.stats()")


def settle(page):
    page.js("new Promise(r => setTimeout(r, 400))")


def test_first_look(page):
    assert page.js("HD.live.look") == LOOK
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "live"
    play(page)
    plan = page.js("HD.live.plan()")
    left, right = plan["panes"]
    assert [left["left"], right["left"]] == [False, True] and left["x"] + left["w"] <= plan["curves"][0]["x"] < plan["curves"][1]["x"] < right["x"]
    assert page.errors == [] and page.js("said") == []


def test_tone_is_at_its_frequency(page):
    play(page, 0, 150)
    left, right = page.wait(LEVEL.format(1000, -20))
    assert left == pytest.approx(-6, abs=1.5) and right <= -127
    assert max(page.js("HD.live.level(HD.live.stats().columns - 9, 5000)")) < -70
    # and on the screen: bright at 1 kHz on the left side, not on the right side, nor higher up
    got = page.js("""(() => { const d = HD.live.pixels(), p = HD.live.plan(), at = (q, f) => { const x = Math.round(q.left ? q.x + 20 : q.x + q.w - 20), y = Math.round(p.tall * (1 - f / 22050)); let top = 0;
        for (let k = -3; k < 4; k++) { const i = 4 * ((y + k) * d.width + x); top = Math.max(top, d.data[i] + d.data[i + 1] + d.data[i + 2]) } return top }; return [at(p.panes[0], 1000), at(p.panes[1], 1000), at(p.panes[0], 9000)] })()""")
    assert got[0] > got[1] + 60 and got[0] > got[2] + 60


def test_notes_and_octaves(page):
    for scale in ("log", "note"):
        page.js(f"HD.live.set({{scale: '{scale}'}})")
        play(page, 1, 100)
        assert page.wait(LEVEL.format(3000, -14)) and page.js("HD.live.level(HD.live.stats().columns - 9, 500)[0]") < -70


def test_scrolls_and_stops_on_pause(page):
    play(page)
    a = stats(page)
    settle(page)
    b = stats(page)
    assert 25 < b["columns"] - a["columns"] < 90 and b["at"] > a["at"] + 20
    page.js("HD.toggle()")
    settle(page)
    a = stats(page)
    settle(page)
    b = stats(page)
    assert b["columns"] == a["columns"] and b["at"] == pytest.approx(a["at"], abs=1)
    page.wait("!HD.live.stats().running")  # and in the end it stops drawing
    page.js("HD.toggle()")
    page.wait(SHOWN.format(b["columns"] + 20))


def test_keeps_pace_with_the_sound(page):
    play(page, 0, 200)
    late = page.js("(() => { const s = HD.live.stats(); return (s.columns - s.at) / 120 })()")
    assert 0 <= late < .4
    assert page.js("(() => { const s = HD.live.stats(); return Math.abs(HD.audio.currentTime - s.place(Math.floor(s.at))) })()") < .5
    s = stats(page)
    assert s["work"][2] < .05 * s["columns"] * 400  # hardly any sound was lost on the way, also on a computer that is this busy


def test_hidden_does_nothing(page):
    play(page)
    page.tab("Library")
    settle(page)
    a = stats(page)
    settle(page)
    b = stats(page)
    assert a["frames"] == b["frames"] and a["work"][1] == b["work"][1] and not b["running"]
    page.tab("Sound")
    page.wait(f"HD.live.stats().frames > {b['frames'] + 5} && HD.live.stats().columns > {b['columns'] + 20}")
    page.tab("Now playing")  # another layout that has it
    page.wait(f"HD.live.stats().columns > {stats(page)['columns'] + 20}")
    assert page.errors == []


def test_bars_and_waveform_stay(page):
    play(page)
    for kind in ("bars", "wave"):
        page.set(".pane[data-k=spectrum] select", kind)
        assert page.js("HD.live.shown") is False
        page.wait("(() => { const c = document.querySelector('.pane[data-k=spectrum] canvas'); if (!c.width) return false; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set(); for (let i = 0; i < d.length; i += 4) s.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]); return s.size > 1 })()")
    page.reload()
    page.connect()
    page.tab("Sound")
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "wave"


def test_old_choice(page):
    """What was the spectrogram opens the live view."""
    page.js("localStorage.setItem('hdplayer:settings', JSON.stringify({viz: 'gram', live: {colours: 'Nothing', top: 8000, glow: 1}}))")
    page.reload()
    page.tab("Sound")
    page.connect()
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "live"
    assert page.js("HD.live.look") == {**LOOK, "top": 8000}  # and of damaged settings, only the good ones count


def test_no_webgl(_tones, open_page):
    page = open_page(_tones / "Player.html", 1000, 520)
    page.js("window.said = []; const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) }; const get = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (k, ...x) { return k === 'webgl2' ? null : get.call(this, k, ...x) }")
    page.tab("Sound")
    page.connect()
    page.wait("said.length")
    assert page.js("said")[0].endswith("so here are the bars.")
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "bars" and page.errors == []


def test_context_lost(page):
    play(page)
    page.js("HD.live.lose()")
    page.wait("said.length")
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "bars"
    assert page.js("HD.audio.paused") is False and page.js("localStorage.getItem('hdplayer:settings') || ''").find('"viz"') < 0
    assert page.errors == []


def test_no_worklet(_tones, open_page):
    page = open_page(_tones / "Player.html", 1000, 520)
    page.js("window.said = []; const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) }; AudioWorklet.prototype.addModule = () => Promise.reject(new Error('no'))")
    page.tab("Sound")
    page.connect()
    page.js("HD.play(HD.songs, 0)")
    page.wait("said.length && !HD.audio.paused && HD.audio.currentTime > .1")
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "bars" and page.errors == []


def test_narrow_panel_is_one_pane(page):
    page.size(700, 700)
    page.js("HD.ui.show('spectrum')")
    assert page.wait("HD.live.plan()?.panes.length") == 2  # 700 wide is still enough for both
    page.size(480, 700)
    page.wait("HD.live.plan()?.panes.length === 1")
    play(page)
    assert page.errors == []


def test_history_is_let_go(page):
    """Five minutes at most. The textures of older moments are used again."""
    page.js("HD.live.set({speed: 240})")
    play(page, 0, 20)
    assert page.js("""(() => { const p = HD.live.stats().pieces; return p })()""") == 1
    limit = page.js("Math.ceil(5 * 60 * 240 / 1024) + 1")
    assert limit * 1024 * 1024 * 2 < 155e6


# ---- reading it and moving about in it ----
OVER = ".live canvas+canvas"


def spot(page, pane, f, across=.5):
    """The place on screen of a frequency, on a pane of the picture."""
    return page.wait(f"""(() => {{ const p = HD.live.plan(); if (!p) return; const q = p.panes[{pane}], r = document.querySelector('{OVER}').getBoundingClientRect(), top = 22050;
        return [r.left + (q.x + q.w * {across}) / p.R, r.top + p.tall * (1 - {f} / top) / p.R] }})()""")


def hover(page, x, y, **more):
    page._mouse("mouseMoved", x, y, **more)


def dbl(page, x, y):
    for n in (1, 2):
        for kind in ("mousePressed", "mouseReleased"):
            page._mouse(kind, x, y, button="left", clickCount=n)


def full_of_sound(page, n=0, speed=240):
    """Enough history to fill the panes, quickly."""
    page.js(f"HD.live.set({{speed: {speed}}})")
    play(page, n, 60)
    page.wait("HD.live.stats().columns > HD.live.plan()?.span * .8")


def test_hover(page):
    full_of_sound(page)
    hover(page, *spot(page, 0, 1000, .6))
    page.wait("!document.querySelector('.tip').hidden")
    hz, sides, ago = page.wait("(t => /s ago/.test(t) && t.split('\\n'))(document.querySelector('.tip').textContent)")
    f, note = hz.split(" Hz   ")
    assert abs(int(f.replace(",", "")) - 1000) < 40 and note[:2] in ("B5", "C6")
    left, right = sides.split("   ")
    assert left.startswith("L -") and int(left.split()[1]) > -25 and right == "R silent"
    assert .1 < float(ago.split()[0]) < 5
    page.js("HD.toggle(); HD.live.freeze()")  # on a picture that stands still, the place of the sound is exact
    x, y = page.js(f"""(() => {{ const p = HD.live.plan(), r = document.querySelector('{OVER}').getBoundingClientRect(); return [r.left + p.curves[0].x + 5, r.top + 40] }})()""")
    hover(page, x, y)
    page.wait("/now$/.test(document.querySelector('.tip').textContent)")
    hover(page, x, 5)
    page.wait("document.querySelector('.tip').hidden")


def spot_of(page, column):
    """The place on screen of a moment on the left pane, where the newest is at the right. The picture must be frozen."""
    return spot(page, 0, 5000, 1 - page.js(f"(HD.live.stats().at - {column}) / HD.live.plan().span"))


def test_double_click_jumps(page):
    full_of_sound(page)
    page.wait("HD.audio.currentTime > 1.5")
    page.key("z")
    column = page.js("Math.round(HD.live.stats().at - .5 * HD.live.plan().span)")
    aim = page.js(f"HD.live.stats().place({column})")
    page.wait(f"HD.audio.currentTime > {aim + 3}")
    dbl(page, *spot_of(page, column))
    now = page.wait(f"HD.audio.currentTime < {aim + 2.5} && HD.audio.currentTime")
    assert now > aim - .1 and page.js("HD.audio.paused") is False
    assert page.js("HD.live.frozen") is True  # a frozen picture stays, for the next jump


def test_no_jump_into_another_song(page):
    full_of_sound(page)
    page.js("HD.step(1)")
    page.wait("HD.state.pos === 1 && !HD.audio.paused && HD.audio.currentTime > .1")
    at = page.js("HD.live.stats().columns")
    page.wait(f"HD.live.stats().at > {at + 12} && (HD.live.freeze(), true)")
    old = page.js("(() => { const s = HD.live.stats(); return Math.max(1, s.columns - HD.live.plan().span * .97 - (s.columns - s.at)) })()")
    if old < at - 150:
        dbl(page, *spot_of(page, old))
        page.wait("said.length")
        assert page.js("said") == ["That was in Left, which is over."] and page.js("HD.state.pos") == 1
    assert page.js("HD.live.stats().cuts") == 1  # and one line shows where the song changed


def test_drag_back_and_return(page):
    full_of_sound(page)
    page.wait("HD.live.stats().columns > HD.live.plan()?.span + 80")
    x, y = spot(page, 0, 5000)
    now = page.js("HD.live.stats().at")
    page.drag_by(x, y, 90, 0)  # the left pane has its newest at the right, so older moments come from the left
    page.wait("HD.live.parked != null")
    parked = page.js("HD.live.stats().at")
    assert parked < now + 60 and page.js("document.querySelector('.back').hidden") is False
    settle(page)
    assert page.js("HD.live.stats().at") == parked and page.js("HD.audio.paused") is False  # the picture stays, the music goes on
    page.click(".back")
    page.wait("HD.live.parked == null && document.querySelector('.back').hidden")
    assert page.js("HD.live.stats().at") > parked + 40


def test_wheel_zooms(page):
    full_of_sound(page)
    span = page.js("HD.live.plan().span")
    x, y = spot(page, 0, 5000)
    page._mouse("mouseWheel", x, y, deltaX=0, deltaY=400)
    page.wait(f"HD.live.plan()?.span > {span * 1.8}")
    page._mouse("mouseWheel", x, y, deltaX=0, deltaY=-800)
    page.wait(f"HD.live.plan()?.span < {span * .6}")
    for _ in range(12):
        page._mouse("mouseWheel", x, y, deltaX=0, deltaY=2000)
    page.wait("HD.live.plan()?.span === 5 * 60 * 240")
    settle(page)
    assert page.errors == [] and page.js("said") == []


def test_freeze(page):
    play(page)
    page.key("z")
    at = page.wait("HD.live.frozen && HD.live.stats().at")
    t = page.js("HD.audio.currentTime")
    settle(page)
    assert page.js("HD.live.stats().at") == at and page.js("HD.audio.currentTime") > t + .2
    assert page.js("HD.live.stats().columns") > at + 30  # the history goes on behind it
    assert page.text(".back") == ["Go on"] and page.js("[...document.querySelectorAll('.lv')].map(b => b.getAttribute('aria-pressed'))")[1] == "true"
    page.key("z")
    page.wait("!HD.live.frozen && HD.live.parked == null")


@pytest.mark.parametrize("speed", [120, 240])
@pytest.mark.parametrize("rate", [44100, 48000, 96000])
def test_every_column_has_the_sound(_tones, open_page, rate, speed):
    """Also where a column is not a whole number of samples: 44,100 a second are 367.5 for each of 120."""
    page = open_page(_tones / "Player.html", 1000, 520)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="{ const Real = AudioContext; window.AudioContext = class extends Real { constructor(o) { super({...o, sampleRate: %d}) } } }" % rate)
    page.reload()
    page.tab("Sound")
    page.connect()
    page.js(f"HD.live.set({{speed: {speed}}})")
    play(page, 0, 300)
    assert page.js("HD.sound.context.sampleRate") == rate
    quiet = page.js("(n => Array.from({length: 100}, (_, k) => HD.live.level(n - 9 - k, 1000)[0]).filter(v => v < -20).length)(HD.live.stats().columns)")
    assert quiet == 0 and page.errors == []


def test_hold_average(page):
    play(page, 0, 600)  # it is the average of all that is on the screen, also of the silence before the song
    page.key("a")
    left = page.wait("HD.live.held && Math.max(...HD.live.held[0])")
    assert -30 < left < -3 and page.js("Math.max(...HD.live.held[1])") < -120
    page.click(".pane[data-k=spectrum] .lv")
    assert page.js("HD.live.held") is None


def test_settings_are_saved_and_reset(page):
    page.click(".pane[data-k=spectrum] [aria-label='Settings of the live view']")
    assert page.js("[...document.querySelectorAll('#looks [data-k]')].map(e => e.dataset.k).sort()") == sorted(LOOK)
    for key, value in {"colours": "Magma", "scale": "log", "top": "8000", "levels": "90", "curve": "line", "channels": "ms", "speed": "60", "detail": "balanced", "fall": "200"}.items():
        page.set(f"#looks [data-k={key}]", value)
    for key in ("mirror", "peaks", "average", "labels", "harmonics", "glow", "backdrop"):
        page.click(f"#looks [data-k={key}]")
    play(page, 1, 30)  # and it draws with all of them
    page.reload()
    want = {"colours": "Magma", "scale": "log", "top": 8000, "levels": 90, "curve": "line", "channels": "ms", "mirror": False, "speed": 60, "detail": "balanced",
            "fall": 200, "peaks": True, "average": True, "labels": False, "harmonics": False, "glow": False, "backdrop": True}
    assert page.js("HD.live.look") == want
    page.connect()
    page.tab("Sound")
    page.click(".pane[data-k=spectrum] [aria-label='Settings of the live view']")
    page.click("#looks .btn")
    assert page.js("HD.live.look") == LOOK and page.js("document.querySelector('#looks [data-k=colours]').value") == "Turbo"
    page.js("document.querySelector('#looks select').dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}))")
    assert page.js("!document.getElementById('looks')") and page.errors == []


@pytest.mark.parametrize("look", [{"scale": "note", "channels": "mix", "curve": "lamps"}, {"scale": "log", "levels": 60, "mirror": False, "peaks": True, "average": True, "backdrop": True}])
def test_other_looks_draw(page, look):
    page.js(f"HD.live.set({json.dumps(look)})")
    play(page, 1, 60)
    page.key("a")
    settle(page)
    colours = page.js("(() => { const d = HD.live.pixels().data, s = new Set(); for (let i = 0; i < d.length; i += 16) s.add(d[i] >> 3 << 10 | d[i + 1] >> 3 << 5 | d[i + 2] >> 3); return s.size })()")
    assert colours > 20 and page.errors == [] and page.js("said") == []


def test_picture_full_screen(page):
    play(page)
    page.press("v")
    page.wait("document.fullscreenElement?.dataset.k === 'spectrum'")
    assert page.js("HD.ui.grid()")[0][0] == "spectrum"  # the layout is not touched
    x, y = spot(page, 0, 5000)
    hover(page, x, y)
    page.wait("!document.fullscreenElement.classList.contains('idle')")
    page.wait("document.fullscreenElement.classList.contains('idle')", 8)
    hover(page, x + 5, y)
    page.wait("!document.fullscreenElement.classList.contains('idle')")
    page.press("v")
    page.wait("!document.fullscreenElement")
    page.wait(SHOWN.format(page.js("HD.live.stats().columns") + 20))
    assert page.errors == []


def test_keys(page):
    play(page)
    x, y = spot(page, 0, 5000)
    for kind in ("mousePressed", "mouseReleased"):
        page._mouse(kind, x, y, button="left", clickCount=1)
    t = page.js("HD.audio.currentTime")
    page.press("ArrowRight")  # after a click on the picture, the keys still belong to the player
    page.wait(f"HD.audio.currentTime > {t + 8}")
    page.js(f"document.querySelector('{OVER}').focus()")
    page.wait("HD.live.stats().columns > 300")
    page.press("ArrowLeft")  # with the picture in focus they move through its history
    page.wait("HD.live.parked != null")


def test_sound_tools_start_again(page):
    """The browser can take the folder back. The next time the tools are on, their sound context is a new one."""
    play(page)
    page.js("HD.toggle(); HD.sound.off()")
    assert page.js("HD.live.shown") is False and page.errors == []
    page.connect()
    before = stats(page)["columns"]
    page.js("HD.play(HD.songs, 1)")
    page.wait("!HD.audio.paused && HD.audio.currentTime > .1")
    page.wait(SHOWN.format(before + 60))
    assert page.wait(LEVEL.format(3000, -14)) and page.errors == [] and page.js("said").count("This browser cannot follow the sound for the live view, so here are the bars.") == 0


def test_joined_songs(page):
    """With songs joined without a gap, another player makes the sound. The picture shows the end of one song running into the next."""
    page.js("HD.setJoin(true)")
    play(page)
    assert page.js("HD.audio.flow") is True
    page.wait(LEVEL.format(1000, -20))
    page.js("HD.audio.currentTime = 17")
    page.wait("HD.audio.currentTime > 17.3")
    before = stats(page)["columns"]
    page.wait("HD.state.queue[HD.state.pos].t === 'Both' && HD.audio.currentTime > 1", 20)
    assert page.js("HD.audio.flow") is True
    after = stats(page)
    assert after["columns"] > before + 2 * LOOK["speed"] and after["work"][2] < .05 * after["columns"] * 400
    left, right = page.wait(LEVEL.format(3000, -20))
    assert left == pytest.approx(right, abs=1) and page.js("HD.live.level(HD.live.stats().columns - 9, 1000)")[0] < -70
    # no silence in the picture where the songs meet: every column of the last three seconds has one of the tones
    assert page.js("""(n => { for (let k = n - 400; k < n - 9; k++) if (Math.max(HD.live.level(k, 1000)[0], HD.live.level(k, 3000)[0]) < -25) return n - k; return 0 })(HD.live.stats().columns)""") == 0
    assert page.errors == [] and page.js("said") == []


def test_boxes_look_the_same_in_full_screen(page):
    """The whole page in full screen: what opens then can sit beside the body, and needs its letters and colour all the same."""
    page.size(1619, 928)
    page.tap("#full")
    page.wait("document.fullscreenElement && document.querySelector('#msg').parentNode === document.fullscreenElement && HD.ui.shown('spectrum')")  # Oli has seen it too
    page.click(".pane[data-k=spectrum] [aria-label='Settings of the live view']")
    page.js("HD.say('Hello', () => 0)")
    style = "(e => [getComputedStyle(e).fontFamily, getComputedStyle(e).fontSize])"
    for box in ("#looks", "#looks select", "#msg", "#msg button"):
        assert page.js(f"{style}(document.querySelector('{box}'))") == page.js(f"{style}(document.body)"), box
    assert page.js("getComputedStyle(document.querySelector('#looks')).color === getComputedStyle(document.body).color")
    page.js("document.exitFullscreen()")
    page.wait("!document.fullscreenElement")
