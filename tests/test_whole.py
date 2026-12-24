"""What is made of a whole song: the waveform in the progress bar, the figures in Details, and the picture."""
import json
import shutil
import subprocess

import pytest

import browser
from build_player import build

browser.draws()

LAYOUT = [{"name": "W", "cols": [{"w": 60, "p": [{"k": "spectrum", "h": 100}]}, {"w": 40, "p": [{"k": "details", "h": 100}]}]}]
BEAT = ".5*sin(2*PI*90*t)*exp(-18*mod(t\\,60/93))"
PLAN = {  # title: (sound, rate, seconds, format)
    "1 Tone": (".1*sin(2*PI*997*t)|.1*sin(2*PI*997*t)", 48000, 30, "s16"),
    "2 Beat": (f"{BEAT}|{BEAT}", 44100, 40, "s16"),
    "3 Loud then left": ("if(lt(t\\,10)\\,.02\\,.6)*sin(2*PI*3000*t)|if(lt(t\\,10)\\,.02*sin(2*PI*3000*t)\\,0)", 44100, 20, "s16"),
    "4 High": (".5*sin(2*PI*1000*t)|.5*sin(2*PI*1000*t)", 96000, 12, "s32"),
    "5 Mono": (".5*sin(2*PI*1000*t)", 44100, 12, "s16"),
    "6 Clips": ("1.4*sin(2*PI*300*t)|1.4*sin(2*PI*300*t)", 44100, 12, "s16"),
    "7 Silent": ("0|0", 44100, 12, "s16"),
}


@pytest.fixture(scope="session")
def _songs(tmp_path_factory):
    root = tmp_path_factory.mktemp("whole") / "lib"
    (root / "Tones").mkdir(parents=True)
    for n, (title, (sound, rate, seconds, form)) in enumerate(PLAN.items(), 1):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc={sound}:s={rate}:d={seconds}", "-sample_fmt", form, "-metadata", f"TITLE={title}",
                        "-metadata", "ALBUM=Tones", "-metadata", f"TRACKNUMBER={n}", str(root / "Tones" / f"0{n}.flac")], check=True)
    build(root, progress=lambda *_: None)
    return root


def ready(page, viz="bars"):
    page.js(f"HD.store.put('ui', {{...HD.store.get('ui', {{}}), cur: 0, layouts: {json.dumps(LAYOUT)}}}); HD.store.change('settings', s => ({{...s, viz: '{viz}', skip: false}}), {{}})")
    return again(page)


def again(page):
    page.reload()
    page.js("HD.whole.after = .2; window.said = []; const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) }")
    page.js("HD.setRepeat('one')")  # these songs are short, and a busy computer may need longer than one lasts
    return page.connect()


@pytest.fixture
def page(_songs, open_page):
    return ready(open_page(_songs / "Player.html", 1100, 600))


def play(page, n):
    page.js(f"HD.play(HD.songs, {n - 1})")
    page.wait("!HD.audio.paused && HD.audio.currentTime > .1")


def figures(page, n, seconds=40):
    return page.wait(f"(k => k && ('tp' in k || k.why) && {{...k, wave: k.wave && [...k.wave]}})(HD.whole.known.get(HD.songs[{n - 1}].i))", seconds)


def details(page):
    return page.js("Object.fromEntries([...document.querySelectorAll('#det dt')].map(e => [e.textContent, e.nextSibling.textContent]))")


ON = "document.getElementById('line').classList.contains('on')"


def test_measures(page):
    play(page, 1)
    k = figures(page, 1)
    assert k["i"] == pytest.approx(-20, abs=.1) and k["tp"] == pytest.approx(-20, abs=.1) and k["lra"] < .2 and k["overs"] == 0
    assert len(k["wave"]) == 2000 and all(abs(v - 26) <= 1 for v in k["wave"][0::2][5:-5]) and all(abs(v - 18) <= 1 for v in k["wave"][1::2][5:-5])
    d = details(page)
    assert d["Loudness"] == "−20.0 LUFS, range 0.0 LU" and d["True peak"] == "−20.0 dB" and "Tempo" not in d
    assert page.errors == []


def test_tempo(page):
    play(page, 2)
    assert figures(page, 2)["bpm"] == pytest.approx(93, abs=1)
    assert details(page)["Tempo"] == "About 93 beats a minute"


def test_tempo_from_the_tag(page):
    """The file's own tempo is shown as it is, before the song is measured and after, also when it can't be."""
    page.js("HD.songs[1].b = 150; HD.about(HD.songs[1])")
    d = details(page)
    assert d["Tempo"] == "150 beats a minute" and "Loudness" not in d
    play(page, 2)
    assert figures(page, 2)["bpm"] == pytest.approx(93, abs=1)
    d = details(page)
    assert d["Tempo"] == "150 beats a minute" and "LUFS" in d["Loudness"]
    page.js("HD.whole.learn(HD.songs[1], {why: 'too big.'})")
    assert details(page)["Tempo"] == "150 beats a minute" and details(page)["Loudness"] == "Not measured: too big."
    assert page.errors == []


def test_against_ffmpeg(page, _songs):
    """The loudness of a sound that changes, next to what ffmpeg measures."""
    play(page, 3)
    k = figures(page, 3)
    said = subprocess.run(["ffmpeg", "-nostats", "-i", str(_songs / "Tones/03.flac"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    end = said[said.rindex("Summary"):].split()
    number = lambda word: float(end[end.index(word) + 1])
    assert k["i"] == pytest.approx(number("I:"), abs=.11) and k["tp"] == pytest.approx(number("Peak:"), abs=.2)
    first, last = k["wave"][0::2][:480], k["wave"][0::2][520:]
    assert max(first) < 8 and min(last[:-5]) > 140  # quiet first, then loud


def test_mono_and_96(page):
    play(page, 5)
    k = figures(page, 5)
    assert k["tp"] == pytest.approx(-6, abs=.1) and abs(k["wave"][500] - 128) < 3
    play(page, 4)
    k = figures(page, 4)
    assert k["i"] == pytest.approx(-6, abs=.1) and k["tp"] == pytest.approx(-6, abs=.1)
    assert page.errors == []


def test_clipping_and_silence(page):
    play(page, 6)
    k = figures(page, 6)
    assert k["overs"] > 0 and k["tp"] > -.2 and "above −1 dB in" in details(page)["True peak"]
    play(page, 7)
    figures(page, 7)
    d = details(page)
    assert d["Loudness"] == "Silent" and "True peak" not in d and "Tempo" not in d and page.errors == []


def test_saved_by_audio(page):
    """After a reload the waveform is there at once, and the file isn't decoded again."""
    play(page, 1)
    figures(page, 1)
    page.wait(ON, 40)
    page.js("new Promise(r => setTimeout(r, 300))")
    again(page)
    play(page, 1)
    page.wait(ON, 40)
    page.js("new Promise(r => setTimeout(r, 1500))")
    assert page.js("HD.whole.count") == 0 and details(page)["Loudness"].startswith("−20.0")


def test_waveform_bar(page):
    """The waveform is only behind the slider: click, drag, keys and wheel work as before, and the bar keeps its size."""
    size = page.js("(r => [r.width, r.height])(document.getElementById('seek').getBoundingClientRect())")
    play(page, 1)
    assert page.js(ON) is False  # the plain bar until then
    page.wait(ON, 40)
    assert page.js("(r => [r.width, r.height])(document.getElementById('seek').getBoundingClientRect())") == size
    page.js("HD.toggle()")
    for x in (.25, .5, .75):
        page.tap("#seek", x=x)
        page.wait(f"Math.abs(HD.audio.currentTime - {30 * x}) < .4")
    x, y = page.at("#seek", x=.2)
    page.drag_by(x, y, size[0] * .6, 0)
    page.wait("Math.abs(HD.audio.currentTime - 24) < .5")
    page._mouse("mouseWheel", x, y, deltaX=0, deltaY=100)
    page.wait("Math.abs(HD.audio.currentTime - 19) < .5")
    page.press("ArrowLeft")
    page.wait("Math.abs(HD.audio.currentTime - 9) < .5")
    # the played part has the accent colour, the rest has not
    page.wait("""(() => { const c = document.getElementById('wave'), g = c.getContext('2d'), at = f => { const s = new Set(), d = g.getImageData(Math.round(c.width * f), c.height >> 1, 9, 1).data; for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 200) s.add([d[i], d[i + 1], d[i + 2]].join()); return [...s] };
        const a = at(.1), b = at(.8); return a.length && b.length && !a.some(c => b.includes(c)) })()""")


def test_bar_can_be_turned_off(page):
    play(page, 1)
    page.wait(ON, 40)
    page.js("document.getElementById('wavebar').click()")
    assert page.js(ON) is False and page.js("HD.store.get('settings').wavebar") is False
    again(page)
    play(page, 1)
    figures(page, 1)
    assert page.js(ON) is False and page.js("document.getElementById('wavebar').checked") is False
    page.js("document.getElementById('wavebar').click()")
    page.wait(ON, 40)


def test_song_changes_while_measuring(page):
    play(page, 2)
    page.wait("HD.whole.job && HD.whole.job.done > 0")
    play(page, 1)
    assert page.js("HD.whole.job?.s.t") != "2 Beat"
    assert figures(page, 1)["i"] == pytest.approx(-20, abs=.1)
    page.js("new Promise(r => setTimeout(r, 300))")
    assert page.js("(k => !!k && 'tp' in k)(HD.whole.known.get(HD.songs[1].i))") is False  # the first one was given up
    assert page.js(ON) and page.errors == []
    page.js("HD.about(HD.songs[1])")
    assert "Loudness" not in details(page)
    play(page, 2)
    assert figures(page, 2)["bpm"] == pytest.approx(93, abs=1)  # and it is measured the next time


@pytest.fixture
def odd(_songs, tmp_path, open_page):
    """A library with one song that a test may change."""
    def start(change):
        shutil.copytree(_songs / "Tones", tmp_path / "lib/Tones")
        change(tmp_path / "lib/Tones")
        build(tmp_path / "lib", progress=lambda *_: None)
        return ready(open_page(tmp_path / "lib/Player.html", 1100, 600))
    return start


def test_too_long(odd):
    def long(folder):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=8000:duration=730", "-metadata", "TITLE=1 Long", "-metadata", "ALBUM=Tones",
                        "-metadata", "TRACKNUMBER=1", str(folder / "01.flac")], check=True)
    page = odd(long)
    play(page, 1)
    assert "longer than 12 minutes" in figures(page, 1)["why"]
    assert details(page)["Loudness"] == "Not measured: longer than 12 minutes." and page.js(ON) is False
    page.set(".pane[data-k=spectrum] select", "whole")
    page.wait("/longer than 12 minutes/.test(HD.whole.stats().note)")
    assert page.js("HD.whole.count") == 0 and page.errors == []


def test_damaged(odd):
    def cut(folder):
        f = folder / "01.flac"
        data = f.read_bytes()
        f.write_bytes(data[:len(data) // 3] + bytes(4000) + data[len(data) // 2:])
    page = odd(cut)
    page.js("HD.setRepeat(''); HD.play(HD.songs, 0)")
    page.wait("HD.whole.known.get(HD.songs[0].i) || HD.state.pos > 0", 30)  # either is fine, as long as the page goes on
    play(page, 2)
    assert figures(page, 2)["bpm"] > 0 and page.errors == []


def test_older_figures_are_measured_again(page):
    """Figures saved by an older way of measuring are not used."""
    play(page, 2)
    good = figures(page, 2)["bpm"]
    page.js("new Promise(r => setTimeout(r, 300))")
    page.js("""new Promise((done, no) => { const q = indexedDB.open('hdsongs', 1); q.onsuccess = () => { const t = q.result.transaction('figures', 'readwrite'), o = t.objectStore('figures'), id = HD.songs[1].i, g = o.get(id);
        g.onsuccess = () => o.put({...g.result, v: g.result.v - 1, bpm: 62}, id); t.oncomplete = () => { q.result.close(); done(1) }; t.onabort = () => no(t.error) } })""")
    again(page)
    play(page, 2)
    assert figures(page, 2)["bpm"] == pytest.approx(good, abs=.1) and page.js("HD.whole.count") == 1


def test_storage_full(page):
    """Without room in the browser it all works, until the page is closed."""
    page.js("IDBObjectStore.prototype.put = function () { throw new DOMException('full', 'QuotaExceededError') }")
    play(page, 1)
    figures(page, 1)
    page.wait(ON, 40)
    page.js("new Promise(r => setTimeout(r, 300))")
    assert page.errors == [] and page.js("said") == []


# ---- the picture ----
def test_whole_song_picture(page):
    page.set(".pane[data-k=spectrum] select", "whole")
    assert page.js("HD.whole.stats().note") == "Play a song to see all of it here."
    play(page, 3)
    page.wait("/^Listening/.test(HD.whole.stats().note)")
    page.wait("HD.whole.stats().cols", 40)
    got = page.js("""(() => { const c = document.querySelectorAll('.live')[1].querySelector('canvas'), p = HD.whole.stats().plan; HD.live.set({labels: true}); const o = new OffscreenCanvas(c.width, c.height), g = o.getContext('2d'); g.drawImage(c, 0, 0);
        const at = (k, u, f) => { const q = p.panes[k], y = Math.round(q.y + q.h * (1 - f / 22050)); let top = 0; const d = g.getImageData(Math.round(q.x + q.w * u), y - 3, 1, 7).data; for (let i = 0; i < d.length; i += 4) top = Math.max(top, d[i] + d[i + 1] + d[i + 2]); return top };
        return [at(0, .75, 3000), at(1, .75, 3000), at(0, .75, 9000), at(1, .25, 3000)] })()""")
    assert got[0] > got[1] + 60 and got[0] > got[2] + 60 and got[3] > got[1] + 60  # left all the way, right only in the first half
    x, y = page.js("(() => { const q = HD.whole.stats().plan.panes[0], r = document.querySelectorAll('.live')[1].getBoundingClientRect(); return [r.left + q.x + q.w * .75, r.top + q.y + q.h * (1 - 3000 / 22050)] })()")
    page._mouse("mouseMoved", x, y)
    text = page.wait("(t => t.includes('Hz') && t)(document.querySelectorAll('.tip')[1].textContent)")
    hz, sides, when = text.split("\n")
    assert abs(int(hz.split(" ")[0].replace(",", "")) - 3000) < 60 and sides.startswith("L -") and when == "0:15"
    assert page.errors == []


def test_jump_in_it(page):
    page.set(".pane[data-k=spectrum] select", "whole")
    play(page, 1)
    page.wait("HD.whole.stats().cols", 40)
    page.js("HD.toggle()")
    x, y = page.js("(() => { const q = HD.whole.stats().plan.panes[1], r = document.querySelectorAll('.live')[1].getBoundingClientRect(); return [r.left + q.x + q.w * .6, r.top + q.y + 20] })()")
    for n in (1, 2):
        for kind in ("mousePressed", "mouseReleased"):
            page._mouse(kind, x, y, button="left", clickCount=n)
    page.wait("Math.abs(HD.audio.currentTime - 18) < .3")


def test_picture_follows_the_settings(page):
    page.set(".pane[data-k=spectrum] select", "whole")
    play(page, 1)
    page.wait("HD.whole.stats().mode === 'lr'", 40)
    page.js("HD.live.set({scale: 'log', colours: 'Magma', levels: 90})")
    assert page.js("HD.whole.stats().plan.axis.scale") == "log" and page.js("HD.whole.count") == 1
    page.js("HD.live.set({channels: 'mix'})")  # this needs another listen
    page.wait("HD.whole.stats().mode === 'mix'", 40)
    assert page.js("HD.whole.stats().plan.panes.length") == 1 and page.errors == []
    again(page)
    play(page, 1)
    page.wait("HD.whole.stats().mode === 'mix'")
    assert page.js("HD.whole.count") == 0  # it was kept


def test_kept_for_50_songs(page):
    page.js("""new Promise(done => { const q = indexedDB.open('hdsongs', 1); q.onupgradeneeded = () => { q.result.createObjectStore('figures'); q.result.createObjectStore('pictures').createIndex('at', 'at') };
        q.onsuccess = () => { const t = q.result.transaction('pictures', 'readwrite'), o = t.objectStore('pictures'); for (let i = 0; i < 55; i++) o.put({v: 1, at: i, i: 'x' + i}, 'x' + i); t.oncomplete = () => { q.result.close(); done() } } })""")
    play(page, 1)
    figures(page, 1)
    keys = page.wait("""new Promise(done => { const q = indexedDB.open('hdsongs', 1); q.onsuccess = () => { const r = q.result.transaction('pictures').objectStore('pictures').getAllKeys(); r.onsuccess = () => { q.result.close(); done(r.result.length === 50 && r.result) } } })""")
    assert page.js("HD.songs[0].i") in keys and "x54" in keys and "x0" not in keys


def test_hidden_or_changed_song(page):
    page.set(".pane[data-k=spectrum] select", "whole")
    play(page, 1)
    page.wait("HD.whole.stats().cols", 40)
    play(page, 7)
    page.wait("!HD.whole.stats().cols")  # never the picture of another song
    page.wait("HD.whole.stats().cols", 40)
    page.set(".pane[data-k=spectrum] select", "bars")
    assert page.js("HD.whole.wanted") is False and page.errors == []


def test_joined_songs(page):
    """The bar and the figures are the same when songs are joined without a gap, and the bar follows and moves that player too."""
    page.js("HD.setJoin(true)")
    play(page, 1)
    assert page.js("HD.audio.flow") is True
    assert figures(page, 1)["i"] == pytest.approx(-20, abs=.1)
    page.wait(ON, 40)
    page.tap("#seek", x=.5)
    page.wait("Math.abs(HD.audio.currentTime - 15) < 1 && !HD.audio.paused")
    page.js("HD.setRepeat(''); HD.audio.currentTime = 28")
    page.wait("HD.state.queue[HD.state.pos].t === '2 Beat' && HD.audio.currentTime > .2", 20)
    page.js("HD.setRepeat('one')")  # or it could be over before it is measured
    assert page.js("HD.audio.flow") is True
    assert figures(page, 2)["bpm"] == pytest.approx(93, abs=1)
    page.wait(ON, 40)
    assert page.errors == [] and page.js("said") == []
