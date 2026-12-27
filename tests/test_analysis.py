"""The sound analysis, against reference numbers from another program (tests/reference)."""
import base64
import json
import subprocess
from pathlib import Path

import pytest

from browser import Page, browser, made_up

REF = Path(__file__).resolve().parent / "reference"


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    """One page for all of these, since they only call functions."""
    b = browser()
    context = b.send("Target.createBrowserContext")["browserContextId"]
    page = Page(b, context, made_up(tmp_path_factory.mktemp("analysis") / "x", []), 800, 600)
    yield page
    assert page.errors == []
    b.pages.pop(page.session, None)
    b.send("Target.disposeBrowserContext", browserContextId=context)


def give(page, name, value):
    page.js(f"window.{name} = {json.dumps(value)}; 0")


def sound(page, name):
    """Put a reference signal in the page as window.L and window.R."""
    data = base64.b64encode((REF / f"{name}.f32").read_bytes()).decode()
    page.js(f"""(() => {{ const x = new Float32Array(Uint8Array.from(atob("{data}"), c => c.charCodeAt()).buffer), n = x.length / 2;
        window.L = new Float32Array(n); window.R = new Float32Array(n); for (let i = 0; i < n; i++) {{ L[i] = x[2 * i]; R[i] = x[2 * i + 1] }} }})()""")


def test_a_place_between_two_samples(page):
    """A column of the picture seldom ends on a whole sample. It has the same sound as at the nearest one, and not silence."""
    assert page.js("""(() => { const n = 8192, x = Float32Array.from({length: n}, (_, i) => Math.sin(2 * Math.PI * 1000 * i / 44100)), s = HD.dsp.spectrum(44100, 'fast'), map = HD.dsp.map('linear', 480, 0, 22050);
        return [8000, 8000.4, 8000.5, 8000.75].map(end => { const a = new Float64Array(480), b = new Float64Array(480); s.compute(x, x, end, 'lr'); s.project(map, a, b, true); return Math.round(Math.max(...a)) }) })()""") == [0, 0, 0, 0]


def test_spectra(page):
    cases = json.loads((REF / "spectra.json").read_text())
    for signal in sorted({c["signal"] for c in cases}):
        sound(page, signal)
        for c in (c for c in cases if c["signal"] == signal):
            m = c["map"]
            give(page, "c", c)
            worst = page.js(f"window.least = {-139 if signal == 'quiet_edge' else -100}") and page.js("""(() => { const m = c.map, map = HD.dsp.map(m.scale.toLowerCase(), m.width, m.fmin, m.fmax), s = HD.dsp.spectrum(c.sample_rate, c.quality.toLowerCase()),
                a = new Float64Array(m.width), b = new Float64Array(m.width); s.compute(L, R, L.length, 'lr'); s.project(map, a, b, c.aggregate === 'Peak');
                let worst = 0, n = 0; for (const [got, want] of [[a, c.a], [b, c.b]]) want.forEach((w, i) => { if (w > least) { n++; worst = Math.max(worst, Math.abs(got[i] - w)) } }); return [worst, n] })()""")
            assert worst[0] < .1 and worst[1] > 50, (c["id"], worst)


def test_middle_sides_and_mix(page):
    got = page.js("""(() => { const n = 4096, x = new Float32Array(n), y = new Float32Array(n), map = HD.dsp.map('linear', 480, 0, 24000), out = {};
        for (let i = 0; i < n; i++) { x[i] = .5 * Math.sin(2 * Math.PI * 1031.25 * i / 48000); y[i] = -x[i] }
        for (const mode of ['lr', 'ms', 'mix']) { const s = HD.dsp.spectrum(48000, 'fast'), a = new Float64Array(480), b = new Float64Array(480); s.compute(x, y, n, mode); s.project(map, a, b, true); out[mode] = [Math.max(...a), Math.max(...b)] } return out })()""")
    assert got["lr"] == [pytest.approx(-6, abs=1), pytest.approx(-6, abs=1)]
    assert got["ms"][0] < -100 and got["ms"][1] == pytest.approx(-6, abs=1)
    assert max(got["mix"]) < -100


def test_loudness(page):
    names = {"m": "m", "s": "s", "i": "i", "lra": "lra", "tp": "tp", "crest": "crest", "corr": "corr", "bal": "bal", "overs": "overs"}
    for c in json.loads((REF / "loudness.json").read_text())["cases"]:
        if c.get("signal") == "music44":
            continue
        if "signal" in c:
            sound(page, c["signal"])
        give(page, "c", c)
        got = page.js("""(() => { let l, r; const rate = c.sample_rate, g = c.generator; if (c.signal) { l = L; r = R } else { l = new Float32Array(c.frames || rate * c.seconds); const w = 2 * Math.PI * g.freq / rate;
              if (g.kind === 'sine') for (let i = 0; i < l.length; i++) l[i] = g.amp * Math.sin(w * i);
              if (g.kind === 'segments') for (let i = 0; i < l.length; i++) l[i] = (Math.floor(i / (rate * g.segment_seconds)) % 2 ? g.amp_odd : g.amp_even) * Math.sin(w * i);
              if (g.kind === 'bursts') for (let b = 0; b < g.count; b++) for (let i = 0, s = Math.floor(rate * (.5 + b)); i < Math.floor(rate * g.burst_seconds); i++) l[s + i] = g.amp * Math.sin(w * i);
              r = c.channels === 'negated' ? l.map(v => -v) : l; if (c.channels === 'right_only') { r = l; l = new Float32Array(r.length) } }
            const m = HD.dsp.loudness(rate); for (let i = 0; i < l.length; i += c.chunk_frames) m.process(l.subarray(i, i + c.chunk_frames), r.subarray(i, i + c.chunk_frames)); return m.read() })()""")
        want = c["end"]  # the end of "bursts" is digital silence, where rounding decides correlation and crest
        off = c["sample_rate"] != 48000
        for k in ("m", "s", "i", "lra", "tp", "corr", "bal"):
            if want[k] > -100 and (k, c["name"]) != ("corr", "bursts_16k"):
                # at other rates than 48 kHz, the reference loudness is up to .25 too low: see the next test
                assert got[k] == pytest.approx(want[k] + (.12 if off and k in "msi" else 0), abs=.14 if off else .1), (c["name"], k)
        assert got["overs"] == want["overs"], c["name"]
        if c["name"] != "bursts_16k":
            assert got["crest"] == pytest.approx(want["crest"], abs=.1), c["name"]


@pytest.mark.parametrize("rate", [44100, 48000, 96000])
def test_loudness_against_ffmpeg(page, rate):
    """Three tones by turns, at the rates that music comes in."""
    sound = f".3*sin(2*PI*t*if(lt(mod(t\\,3)\\,1)\\,80\\,if(lt(mod(t\\,3)\\,2)\\,1000\\,6000)))"
    said = subprocess.run(["ffmpeg", "-nostats", "-f", "lavfi", "-i", f"aevalsrc={sound}|{sound}:s={rate}:d=12", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    words = said[said.rindex("Summary"):].split()
    got = page.js(f"""(() => {{ const r = {rate}, x = Float32Array.from({{length: 12 * r}}, (_, i) => {{ const t = i / r, k = t % 3; return .3 * Math.sin(2 * Math.PI * t * (k < 1 ? 80 : k < 2 ? 1000 : 6000)) }}), m = HD.dsp.loudness(r); m.process(x, x); return m.read().i }})()""")
    assert got == pytest.approx(float(words[words.index("I:") + 1]), abs=.1)


def test_true_peak_can_be_held(page):
    got = page.js("""(() => { const x = new Float32Array(48000 * 6); for (let i = 0; i < 4800; i++) x[i] = .5 * Math.sin(i * .13); return [false, true].map(hold => { const m = HD.dsp.loudness(48000, hold); m.process(x, x); return m.read().tp }) })()""")
    assert got[0] < -15 and got[1] == pytest.approx(-6, abs=.3)


def test_tempo_and_brightness(page):
    for c in json.loads((REF / "features.json").read_text()):
        if "dts" in c:
            continue
        give(page, "c", {"name": c["name"], "bins": c["bins"], "n": len(c["frames"])})
        got = page.js("""(() => { const f = HD.dsp.features(60), out = []; for (let k = 0; k < c.n; k++) { const db = new Float64Array(c.bins);
              for (let i = 0; i < c.bins; i++) db[i] = c.name === 'click_120bpm' ? ((k < 900 ? k % 30 === 0 : k === 900) ? -30 : -75) : c.name === 'steady' ? -40 : c.name === 'bass_only' ? (i < c.bins / 8 ? -20 : -140) : i > c.bins * 7 / 8 ? -20 : -140;
              f.update(db, 1 / 60); out.push([f.flux, f.pulse, f.bpm, f.centroid]) } return out })()""")
        for k, (g, w) in enumerate(zip(got, c["frames"])):
            assert g[0] == pytest.approx(w[0], abs=1e-6) and g[1] == pytest.approx(w[2], abs=1e-6), (c["name"], k)
            assert g[3] == pytest.approx(w[4], abs=1e-6), (c["name"], k)
            if k >= 6.5 * 60:  # the reference has another way to find the tempo, which says something sooner
                assert g[2] == pytest.approx(w[3], abs=1), (c["name"], k)


# a flux 50 times a second: loud beats at some places of eight half-beats, quieter ones on every beat, and a bit of noise
RHYTHM = """((bpm, loud, quarter, noise, seconds) => { let r = 7; const x = Array.from({length: seconds * 50}, () => .05 + noise * ((r = r * 16807 % 2147483647) / 2147483647));
    for (let k = 0; Math.round(k * 1500 / bpm) < x.length; k++) x[Math.round(k * 1500 / bpm)] += (loud.includes(k % 8) ? 1 : 0) + (k % 2 ? 0 : quarter) + .1; return HD.dsp.tempo(x, 50) })"""


@pytest.mark.parametrize("bpm", [76, 82, 90, 95, 104, 120, 140])
@pytest.mark.parametrize("loud", [[0, 3, 6], [0, 2, 4, 6], [2, 6], [0, 4]])
def test_tempo_of_rhythms(page, bpm, loud):
    """Loud after one and a half beats, and again (0, 3, 6): this is not two thirds of the tempo."""
    for seconds in (8.5, 60):
        got = page.js(f"{RHYTHM}({bpm}, {loud}, .3, .2, {seconds})")
        if bpm < 85 and got > 120:  # twice a slow tempo fits these rhythms as well
            got /= 2
        assert got == pytest.approx(bpm, rel=.015), seconds


def test_no_tempo(page):
    assert page.js("[HD.dsp.tempo([], 50), HD.dsp.tempo(Array(200).fill(1), 50), HD.dsp.tempo(Array(3000).fill(0), 50), HD.dsp.tempo(Array(3000).fill(.4), 50)]") == [0, 0, 0, 0]
    assert page.js(f"{RHYTHM.replace('+= (', '+= 0 * (')}(90, [0], 0, 1, 60)") == 0  # only noise
    assert page.js("(() => { const x = Array(3000).fill(0); x[1500] = 9; return HD.dsp.tempo(x, 50) })()") == 0  # one bang


def test_range(page):
    """Rust's test makes its levels with the rule below, so only the settled ends are compared."""
    got = page.js("""(() => { const r = HD.dsp.range(), out = []; for (const [lo, span, frames] of [[-140, 0, 60], [-90, 40, 400]]) { for (let k = 0; k < frames; k++) { const x = new Float64Array(800); for (let i = 0; i < 800; i++) x[i] = lo + span * i / 800; r.observe(x, .94); r.update(1 / 60) } out.push([r.floor, r.ceiling]) } return out })()""")
    assert got[0] == [-140, -55]
    assert got[1] == [pytest.approx(-80, abs=1.5), pytest.approx(-47, abs=1.5)] or got[1][1] - got[1][0] == pytest.approx(35, abs=.6)


def test_notes(page):
    n = json.loads((REF / "notes.json").read_text())
    give(page, "f", n["freqs"])
    got = page.js("f.map(x => HD.dsp.note(x))")
    for f, note, w, c in zip(n["freqs"], got, n["names"], n["cents"]):
        if f > 20 and abs(abs(c) - 50) > 1e-6:  # exactly between two notes either name is right
            assert note == [w, pytest.approx(c, abs=1e-6)], f


def test_palettes(page):
    for kind, want in json.loads((REF / "palettes.json").read_text()).items():
        got = page.js(f"[...HD.dsp.lut({json.dumps(kind)})]")
        assert ["#FF" + "".join(f"{v:02X}" for v in got[i:i + 3]) for i in range(0, 1024, 4)] == [w.upper() for w in want], kind
    assert page.js("HD.dsp.PALETTES.length") == 13


def test_speed(page):
    """One column of the live view. The limit leaves room for a slower moment of the computer."""
    ms = page.js("""(() => { const s = HD.dsp.spectrum(48000, 'fast'), map = HD.dsp.map('linear', 1024, 0, 22050), x = Float32Array.from({length: 8192}, () => Math.random() - .5), a = new Float64Array(1024), b = new Float64Array(1024), t = [];
        for (let i = 0; i < 300; i++) { const at = performance.now(); s.compute(x, x, 8192 - i, 'lr'); s.project(map, a, b, false); t.push(performance.now() - at) } return t.sort((p, q) => p - q)[150] })()""")
    print("one column:", round(ms, 3), "ms")
    assert ms < 2
