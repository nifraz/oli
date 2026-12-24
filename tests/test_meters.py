"""The Meters panel and the light behind the live view."""
import json
import subprocess

import pytest

import browser
from build_player import build

browser.draws()

LAYOUT = [{"name": "M", "cols": [{"w": 50, "p": [{"k": "spectrum", "h": 100}]}, {"w": 50, "p": [{"k": "meters", "h": 100}]}]},
          {"name": "None", "cols": [{"w": 100, "p": [{"k": "songs", "h": 100}]}]}]
SOUNDS = [("Same", ".0710*sin(2*PI*997*t)|.0710*sin(2*PI*997*t)"),
          ("Left", ".5*sin(2*PI*997*t)|0"), ("Against", ".25*sin(2*PI*997*t)|-.25*sin(2*PI*997*t)"),
          ("Beat", ".8*sin(2*PI*90*t)*exp(-18*mod(t\\,.5))|.8*sin(2*PI*90*t)*exp(-18*mod(t\\,.5))")]


@pytest.fixture(scope="session")
def _sounds(tmp_path_factory):
    root = tmp_path_factory.mktemp("meters") / "lib"
    (root / "Tones").mkdir(parents=True)
    for n, (title, sound) in enumerate(SOUNDS, 1):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc={sound}:s=48000:d=25", "-metadata", f"TITLE={title}",
                        "-metadata", "ALBUM=Tones", "-metadata", f"TRACKNUMBER={n}", str(root / "Tones" / f"0{n}.flac")], check=True)
    build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def page(_sounds, open_page):
    page = open_page(_sounds / "Player.html", 1100, 560)
    page.js(f"HD.store.put('ui', {{...HD.store.get('ui', {{}}), cur: 0, layouts: {json.dumps(LAYOUT)}}}); HD.store.change('settings', s => ({{...s, viz: 'bars'}}), {{}})")
    page.reload()
    return page.connect()


def play(page, n=0):
    page.js(f"HD.play(HD.songs, {n})")
    page.wait("!HD.audio.paused && HD.audio.currentTime > .1")


VALUE = "document.querySelector('#meters .{} .num').textContent"


def figure(page, kind):
    return float(page.js(VALUE.format(kind)).split()[0].replace("−", "-").replace("+", ""))


def test_meters_of_a_tone(page):
    """A sine of -23 dB at 997 Hz on both sides is -23 LUFS, by the standard."""
    play(page)
    page.wait("HD.audio.currentTime > 4")
    want = -22.97
    assert figure(page, "now") == pytest.approx(want, abs=.11) and figure(page, "short") == pytest.approx(want, abs=.11)
    assert figure(page, "peak") == pytest.approx(0, abs=.3)
    assert page.js(VALUE.format("bal")) == "Middle" and figure(page, "corr") == 1
    assert page.errors == []


def test_one_side_and_opposite_sides(page):
    play(page, 1)
    page.wait(VALUE.format("bal") + " === 'L 100%'")
    assert page.js(VALUE.format("corr")) in ("–", "0.00", "+0.00")
    play(page, 2)
    page.wait(VALUE.format("bal") + " === 'Middle'")
    page.wait(VALUE.format("corr") + " === '−1.00'")
    assert page.js("document.querySelector('#meters .corr i').classList.contains('bad')")


def test_no_change_from_volume(page):
    """The meters show the sound before the volume slider."""
    play(page)
    page.js("HD.audio && document.getElementById('vol').value; document.getElementById('vol').value = 30; document.getElementById('vol').oninput()")
    page.wait("HD.audio.currentTime > 4")
    assert figure(page, "short") == pytest.approx(-22.97, abs=.11)


def test_equaliser_counts(page):
    page.js("HD.setEq({on: true, bands: Array(10).fill(-6)})")
    play(page)
    page.wait("HD.audio.currentTime > 4")
    assert figure(page, "short") < -27


def light(page):
    """How much light the scope shows, in four parts: top left, top right, bottom left, bottom right."""
    return page.js("""new Promise(done => requestAnimationFrame(() => { const c = document.querySelector('.scope canvas'), o = new OffscreenCanvas(c.width, c.height), g = o.getContext('2d'); g.drawImage(c, 0, 0);
        const d = g.getImageData(0, 0, c.width, c.height).data, s = [0, 0, 0, 0]; for (let i = 0; i < d.length; i += 4) { const p = i / 4, x = p % c.width, y = Math.floor(p / c.width); s[(x > c.width / 2) + 2 * (y > c.height / 2)] += d[i] + d[i + 1] + d[i + 2] } done(s) }))""")


def test_scope_draws(page):
    play(page, 1)
    page.wait("HD.audio.currentTime > 1")
    got = [light(page) for _ in range(6)]
    tl, tr, bl, br = max(got, key=sum)
    assert tl > 5 * tr and br > 5 * bl  # a sound on the left leans to the left
    page.js("HD.toggle()")  # and its light goes out
    page.wait("document.querySelector('#meters .now .num').textContent === '–'")
    page.js("new Promise(r => setTimeout(r, 1500))")
    assert page.errors == []


def test_hidden_meters_rest(page):
    play(page)
    page.wait(VALUE.format("now") + " !== '–'")
    page.tab("None")
    page.js("window.f_ = 0; const real = requestAnimationFrame; window.requestAnimationFrame = f => { f_++; return real(f) }")
    page.js("new Promise(r => setTimeout(r, 400))")
    page.js("f_ = 0")
    a = page.js("HD.live.stats().work[0]")
    page.js("new Promise(r => setTimeout(r, 500))")
    assert page.js("[f_, HD.live.stats().work[0]]") == [0, a]


def test_needs_the_sound_tools(_sounds, open_page):
    page = open_page(_sounds / "Player.html", 1100, 560)
    page.js("HD.ui.show('meters')")
    assert page.js("document.getElementById('meters').offsetParent === null") and "Turn on the sound tools" in " ".join(page.text(".pane[data-k=meters] button"))
    page.connect()
    assert page.js("document.getElementById('meters').offsetParent !== null") and page.errors == []


# ---- the light behind the live view ----
def test_backdrop_off_at_first(page):
    page.set(".pane[data-k=spectrum] select", "live")
    play(page, 3)
    page.wait("HD.live.stats().columns > 60")
    assert page.js("HD.live.stats().back.slice(0, 3)") == [0, 0, 0]


def test_backdrop_moves_with_the_beat(page):
    page.set(".pane[data-k=spectrum] select", "live")
    page.js("HD.live.set({backdrop: true, colours: 'Magma'})")
    play(page, 3)
    page.wait("HD.live.stats().columns > 60 && HD.live.stats().back[2] > .5")
    page.wait("HD.live.stats().back[2] < .2")
    time, phase = page.js("HD.live.stats().back.slice(0, 2)")
    page.wait(f"HD.live.stats().back[0] > {time} && HD.live.stats().back[1] !== {phase}")
    assert page.errors == []


def test_less_motion(page):
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    page.set(".pane[data-k=spectrum] select", "live")
    page.js("HD.live.set({backdrop: true})")
    play(page, 3)
    page.wait("HD.live.stats().columns > 200")
    assert page.js("HD.live.stats().back.slice(0, 2)") == [0, 0]  # the light stands still
