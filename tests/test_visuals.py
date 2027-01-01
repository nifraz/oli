"""The colours of the sound in the progress bar, and the visuals in the Spectrum panel."""
import json
import subprocess

import pytest

import browser
import test_whole
from build_player import build
from test_whole import ON, figures, play, ready

browser.draws()

BEAT = ".6*sin(2*PI*80*t)*exp(-14*mod(t\\,.5))+.12*sin(2*PI*700*t)+.05*sin(2*PI*5000*t)"
KINDS = ["Tunnel", "Kaleidoscope", "Nebula", "Ribbons", "Rain", "Starburst"]


@pytest.fixture(scope="session")
def _tones(tmp_path_factory):
    root = tmp_path_factory.mktemp("visuals") / "lib"
    (root / "Tones").mkdir(parents=True)
    three = "if(lt(t\\,5)\\,.4*sin(2*PI*100*t)\\,if(lt(t\\,10)\\,.4*sin(2*PI*1000*t)\\,.4*sin(2*PI*6000*t)))"
    for n, (title, sound, seconds) in enumerate((("1 Three", three, 15), ("2 Beat", BEAT, 40), ("3 Silent", "0", 40)), 1):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc={sound}|{sound}:s=44100:d={seconds}", "-metadata", f"TITLE={title}",
                        "-metadata", "ALBUM=Tones", "-metadata", f"TRACKNUMBER={n}", str(root / "Tones" / f"0{n}.flac")], check=True)
    build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def page(_tones, open_page):
    return ready(open_page(_tones / "Player.html", 1100, 600), "visuals")


# ---- colours

COLOURS = """(() => { const c = document.getElementById('wave'), g = c.getContext('2d'), at = f => { const d = g.getImageData(Math.round(c.width * f), c.height >> 1, 12, 1).data; let best = null;
    for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) best = [d[i], d[i + 1], d[i + 2]]; return best }; return [at(.15), at(.5), at(.85)] })()"""


def test_colours_of_the_bar(page):
    play(page, 1)
    page.wait(ON, 40)
    figures(page, 1)
    page.js("HD.audio.currentTime=14.5;1")
    page.wait(f"(l=>l[0]&&l[0][0]>l[0][1]*1.6)({COLOURS})")
    low, middle, high = page.js(COLOURS)
    assert low[0] > 1.5 * max(low[1:]) and middle[0] > middle[2] * 1.5 and middle[1] > middle[2] * 1.5 and high[2] > 1.4 * high[0]
    page.js("document.querySelector('#bartint input').click()")
    page.wait(f"(l=>l[0].join()===l[1].join())({COLOURS})")
    assert page.js("HD.store.get('settings').tinted") is False


def test_older_figures_get_colours(page):
    """Songs measured before there were colours are gone through once more."""
    play(page, 1)
    figures(page, 1)
    page.js("""new Promise(done => { const q = indexedDB.open('hdsongs', 1); q.onsuccess = () => { const o = q.result.transaction('figures', 'readwrite').objectStore('figures'), id = HD.songs[0].i;
        o.get(id).onsuccess = e => { const k = e.target.result; delete k.tint; o.put(k, id).onsuccess = () => done(1) } } })""")
    test_whole.again(page)
    play(page, 1)
    assert page.wait("HD.whole.known.get(HD.songs[0].i)?.tint?.length", 40) == 3000


# ---- visuals

# the brightest place, and a number that changes with the picture
LIGHT = """new Promise(done => requestAnimationFrame(() => { const c = document.querySelector('.vis canvas'), t = document.createElement('canvas'); t.width = 80; t.height = 45;
    const g = t.getContext('2d'); g.drawImage(c, 0, 0, 80, 45); const d = g.getImageData(0, 0, 80, 45).data; let top = 0, h = 0; for (let i = 0; i < d.length; i += 4) { const v = d[i] + d[i + 1] + d[i + 2]; top = Math.max(top, v / 3); h = (h * 31 + v) | 0 } done([top, h]) }))"""
CHOICE = ".pane[data-k=spectrum] .which"


@pytest.mark.parametrize("name", KINDS)
def test_each_draws_and_moves(page, name):
    play(page, 2)
    page.set(CHOICE, name.lower())
    page.wait(f"HD.visuals.stats().name==='{name}'&&HD.visuals.stats().frames>20", 40)
    page.wait(f"{LIGHT}.then(l => l[0] > 60)")
    assert len({page.js(LIGHT)[1] for _ in range(4)}) > 1 and page.errors == []


def test_silence_is_dark(page):
    play(page, 3)
    page.set(CHOICE, "starburst")
    page.wait("HD.visuals.stats().frames>60", 40)
    page.wait(f"{LIGHT}.then(l => l[0] < 5)")  # a last spark may still fade
    assert max(page.js(LIGHT)[0] for _ in range(20)) < 5


def test_stops_when_not_needed(page):
    play(page, 2)
    page.wait("HD.visuals.stats().frames>5", 40)
    page.js("HD.toggle();new Promise(r=>setTimeout(r,2500))")
    rest = "[HD.visuals.stats().frames,new Promise(r=>setTimeout(r,300))][1].then(()=>HD.visuals.stats().frames)"
    was = page.js("HD.visuals.stats().frames")
    assert page.js(rest) == was
    page.js("HD.toggle();1")
    page.wait(f"HD.visuals.stats().frames>{was}")
    page.js("HD.ui.show('queue');HD.ui.hide('spectrum');1")
    was = page.js("HD.visuals.stats().frames")
    assert page.js(rest) == was


def test_turns_and_choice(page):
    play(page, 2)
    page.wait(f"!!document.querySelector({json.dumps(CHOICE + ' option')})")
    assert page.text(CHOICE + " option") == ["All by turns", *KINDS]
    page.wait("HD.visuals.stats().frames>5", 40)
    first = page.js("HD.visuals.stats().name")
    page.click(".vis canvas")
    assert page.js("HD.visuals.stats().name") != first
    page.js("HD.visuals.every=.3;1")
    now = page.js("HD.visuals.stats().name")
    page.wait(f"HD.visuals.stats().name!=={json.dumps(now)}")
    page.set(CHOICE, "rain")
    test_whole.again(page)
    play(page, 2)
    page.wait("HD.visuals.stats().name==='Rain'")
    page.set(".pane[data-k=spectrum] select", "bars")
    assert page.js(f"document.querySelector('{CHOICE}').hidden") and page.js("HD.visuals.stats().shown") is False


def test_without_webgl(_tones, open_page):
    page = open_page(_tones / "Player.html", 1100, 600)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="const g=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(k,...x){return k==='webgl2'?null:g.call(this,k,...x)}")
    ready(page, "visuals")
    play(page, 2)
    page.wait("document.querySelector('.pane[data-k=spectrum] select').value==='bars'")
    assert any("visuals" in x for x in page.js("said")) and page.errors == []


def test_behind_the_words(page):
    """The picture goes behind the words while you sing along, and back to its panel afterwards."""
    play(page, 2)
    page.js("HD.sing(); document.querySelector('#sing [aria-label=\"Moving picture behind the words\"]').click()")
    page.wait("document.querySelector('#sing > .vis') && HD.visuals.stats().frames > 20", 40)
    page.wait(f"{LIGHT}.then(l => l[0] > 60)")
    page.js("HD.sing()")
    page.wait("document.querySelector('.pane[data-k=spectrum] .vis:not([hidden])') && !document.querySelector('#sing > .vis')")
    was = page.js("HD.visuals.stats().frames")
    page.wait(f"HD.visuals.stats().frames > {was + 5}", 20)  # it goes on in the panel
    page.set(".pane[data-k=spectrum] select", "bars")
    page.js("HD.sing()")  # the choice stays
    page.wait("document.querySelector('#sing > .vis:not([hidden])') && HD.visuals.stats().shown")
    page.js("HD.sing()")
    page.wait("!HD.visuals.stats().shown && document.querySelector('.pane[data-k=spectrum] .vis').hidden")
    assert page.errors == []
