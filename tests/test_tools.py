"""The equaliser, the spectrum, and skipping silence."""
import subprocess

import pytest
from PIL import Image

from build_player import build
from test_info import preset
from test_layout import wheel

quiet = {"progress": lambda *_: None}
PEAK = """(async () => { let top = 0; const a = HD.sound.analyser, d = new Float32Array(a.fftSize);
    for (let n = 0; n < 8; n++) { await new Promise(r => setTimeout(r, 60)); a.getFloatTimeDomainData(d); top = Math.max(top, ...d.map(Math.abs)) } return top })()"""
FLAT = "Array(15).fill(0)"
EQ = ".pane[data-k=eq]"


def make(root, name, *parts, **tags):
    """A song from parts: a number is that many seconds of silence, a pair is (frequency, seconds)."""
    path = root / "Songs" / f"{name}.flac"
    path.parent.mkdir(parents=True, exist_ok=True)
    inputs = [x for p in parts for x in ("-f", "lavfi", "-i", f"sine=frequency={p[0]}:duration={p[1]}:sample_rate=44100" if isinstance(p, tuple)
                                         else f"anullsrc=r=44100:cl=mono:d={p}")]
    meta = [x for k, v in {"ALBUM": "Songs", "TITLE": name, "TRACKNUMBER": name[0], **tags}.items() for x in ("-metadata", f"{k}={v}")]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", f"concat=n={len(parts)}:v=0:a=1", *meta, str(path)], check=True)
    return path


@pytest.fixture
def songs(tmp_path, open_page):
    """songs({name: parts}) builds a library and opens it with the sound tools on."""
    def start(plan, connect=True):
        for name, parts in plan.items():
            make(tmp_path / "lib", name, *parts)
        build(tmp_path / "lib", **quiet)
        page = open_page(tmp_path / "lib/Player.html")
        return page.connect() if connect else page
    return start


@pytest.fixture
def tone(songs):
    page = songs({"1 tone": [(1200, 30)]})
    page.js("HD.setEq({on: true, bands: Array(15).fill(0)}); HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .2")
    return page


def test_band_changes_the_sound(tone):
    page = tone
    before = page.js(PEAK)
    page.js(f"HD.setEq({{bands: {FLAT}.with(8, -6)}})")
    page.js("new Promise(r => setTimeout(r, 300))")
    lower = page.js(PEAK)
    assert before / lower == pytest.approx(1.995, rel=.12)  # 6 dB, give or take 1
    page.js("HD.setEq({on: false})")
    page.js("new Promise(r => setTimeout(r, 300))")
    assert page.js(PEAK) == pytest.approx(before, rel=.08)  # a little less, see test_off_is_as_loud_as_on


# the most that the filters boost together, as the browser itself works it out, in dB
REAL = """(() => { const f = Float32Array.from({length: 2000}, (_, i) => 15 * (21000 / 15) ** (i / 1999)), all = new Float32Array(2000).fill(1);
    for (const b of [...HD.sound.phones, ...HD.sound.bands]) { const m = new Float32Array(2000); b.getFrequencyResponse(f, m, new Float32Array(2000)); m.forEach((x, i) => all[i] *= x) }
    return Math.max(0, 20 * Math.log10(Math.max(...all))) })()"""
DOWN = "0 - 20 * Math.log10(HD.sound.pre.gain.value)"
HIGHS = [("Array(15).fill(6)", 6), (f"{FLAT}.with(2, 6).with(5, -9)", 5.5), ("Array(18).fill(0).fill(12, 0, 6)", 12), ("Array(10).fill(-6)", 0),
         ("[2, 1.9, 1.7, 1.2, .3, -.8, -2.1, -2.9, -2.9, -1.9, -.9, .3, 1.2, 1.7, 1.8]", 2)]


@pytest.mark.parametrize("bands,slider", HIGHS)
def test_boost_is_made_up_for(tone, bands, slider):
    """By as much as all bands boost together. Neighbours add up, so that is more than the highest slider says."""
    page = tone
    page.js(f"HD.setEq({{bands: {bands}}}); new Promise(r => setTimeout(r, 500))")
    real = page.js(REAL)
    assert real >= slider - .3 and page.js(DOWN) == pytest.approx(real, abs=.1)
    page.js("HD.setEq({phones: {on: true, name: 'x', filters: [{k: 'LS', f: 105, g: -6, q: .7}, {k: 'PK', f: 3000, g: 4, q: 8}]}}); new Promise(r => setTimeout(r, 500))")
    assert page.js("HD.sound.phones.length") == 2 and page.js(DOWN) == pytest.approx(page.js(REAL), abs=.1)


def test_off_is_as_loud_as_on(songs, tmp_path):
    """Or whatever is louder would seem to be better. It lasts until the next song, since nobody compares any more by then."""
    (tmp_path / "lib/Songs").mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=c=pink:r=44100:a=.3:d=40:seed=7", "-metadata", "TITLE=1 noise", "-metadata", "ALBUM=Songs",
                    "-metadata", "TRACKNUMBER=1", str(tmp_path / "lib/Songs/1 noise.flac")], check=True)
    page = songs({"2 b": [(300, 5)]})
    loud = """(async () => { let sum = 0; const x = new Float32Array(8192); await new Promise(r => setTimeout(r, 400));
        for (let i = 0; i < 12; i++) { await new Promise(r => setTimeout(r, 190)); HD.sound.analyser.getFloatTimeDomainData(x); sum += x.reduce((n, v) => n + v * v, 0) / x.length } return 10 * Math.log10(sum / 12) })()"""
    page.js("HD.ui.show('eq'); HD.setEq({on: true, name: 'Custom', bands: [8, 7, 5, 3, 0, -2, -4, -2, 0, 3], phones: {on: true, name: 'x', filters: [{k: 'PK', f: 3000, g: 5, q: 1}]}}); HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .3")
    on = page.js(loud)
    page.js(f"document.querySelector('{EQ} header .btn').click()")
    assert page.js("[HD.eq.on, HD.sound.phones.length]") == [False, 0]  # the filters for headphones are off as well
    assert page.js(loud) == pytest.approx(on, abs=1) and page.js(DOWN) > 3
    assert page.text(f"{EQ} #eq > .m.s") == ["As loud as with it until the next song, so that you compare only the sound."]
    page.js("HD.step(1)")
    page.wait("Math.abs(HD.sound.pre.gain.value - 1) < .01")
    assert page.text(f"{EQ} #eq > .m.s")[0].strip() == "" and page.errors == []


def test_fifteen_bands(tone):
    """Presets for headphones are made for these, and would sound different with others."""
    want = [32, 50, 80, 125, 200, 300, 500, 750, 1200, 1900, 3000, 4600, 7000, 11000, 18000]
    assert tone.js("HD.sound.bands.map(b => b.frequency.value)") == want
    tone.js("HD.ui.show('eq')")
    names = tone.js(f"[...document.querySelectorAll('{EQ} #bands label')].map(l => l.lastElementChild.textContent)")
    assert names == ["32", "50", "80", "125", "200", "300", "500", "750", "1.2k", "1.9k", "3k", "4.6k", "7k", "11k", "18k"]


def test_ten_bands(tone):
    page = tone
    page.js("HD.setEq({bands: Array(10).fill(0).with(5, -6)})")
    assert page.js("HD.sound.bands.map(b => b.frequency.value)") == [32, 64, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
    page.wait("Math.abs(HD.sound.bands[5].gain.value + 6) < .1")


@pytest.mark.parametrize("eq", ["null", "7", "{on: 1, bands: 'x'}", "{on: true, name: 'x', bands: [1, 2]}", "{on: true, bands: [NaN]}"])
def test_damaged_setting(songs, eq):
    page = songs({"1 a": [(300, 1)]}, connect=False)
    page.js(f"localStorage.setItem('hdplayer:eq', JSON.stringify({eq}))")
    page.reload()
    assert page.js("[HD.eq.bands.length, HD.eq.on]") == [18, False] and page.errors == []


@pytest.fixture
def presets(tmp_path, songs):
    preset(tmp_path / "lib", **{"Rock": [5, 4, 1, -1, -4, -1, 2, 5, 6, 7], "Moondrop Chu II": [1.5] * 15,
                                "KZ AS16 Pro": [2, 1.9, 1.7, 1.2, .3, -.8, -2.1, -2.9, -2.9, -1.9, -.9, .3, 1.2, 1.7, 1.8]})
    page = songs({"1 a": [(300, 20)]})
    page.js("HD.ui.show('eq')")
    return page


def test_preset_choice(presets):
    page = presets
    groups = page.js(f"[...document.querySelectorAll('{EQ} optgroup')].map(g => [g.label, [...g.children].map(o => o.textContent)])")
    assert groups[0] == ["Your headphones", ["KZ AS16 Pro", "Moondrop Chu II"]] and [g[0] for g in groups] == ["Your headphones", "Age of the recording", "Genres", "Tone & space", "More"]
    assert "Rock" in groups[4][1] and "Bass boost" in groups[4][1]  # yours, and those that come with Oli
    page.set(f"{EQ} select", "KZ AS16 Pro")
    assert page.js("[HD.eq.on, HD.eq.name, HD.eq.bands[6]]") == [True, "KZ AS16 Pro", -2.1]
    assert page.js(f"document.querySelectorAll('{EQ} input[type=range]').length") == 15
    page.set(f"{EQ} select", "Rock")
    assert page.js(f"document.querySelectorAll('{EQ} input[type=range]').length") == 10
    page.js(f"(() => {{ const r = document.querySelectorAll('{EQ} input[type=range]')[0]; r.value = -3; r.dispatchEvent(new Event('input', {{bubbles: true}})) }})()")
    assert page.js("[HD.eq.name, HD.eq.bands[0], HD.eq.bands.length]") == ["Rock", -3, 10]
    page.reload()
    assert page.js("[HD.eq.name, HD.eq.bands[0], HD.eq.on]") == ["Rock", -3, True]


CHOSEN = f"document.querySelector('{EQ} select').selectedOptions[0].textContent"
BUTTONS = f"[...document.querySelectorAll('{EQ} #eq > .row .btn')].filter(b => b.checkVisibility()).map(b => b.textContent)"


def bands_of(page, n):
    page.click(f"{EQ} .more")
    page.choose(f"{n} bands")


def slide(page, i, to):
    page.js(f"(() => {{ const r = document.querySelectorAll('{EQ} #bands input')[{i}]; r.value = {to}; r.dispatchEvent(new Event('input', {{bubbles: true}})) }})()")


def test_a_changed_preset_keeps_its_name(presets):
    page = presets
    page.set(f"{EQ} select", "KZ AS16 Pro")
    assert "Undo" not in page.js(BUTTONS)
    slide(page, 0, 5)
    assert page.js(CHOSEN) == "KZ AS16 Pro, changed" and "Undo" in page.js(BUTTONS) and "Save" not in page.js(BUTTONS)  # this one is not yours
    assert page.js("document.querySelector('#be').tip") == "Equaliser (E): on, KZ AS16 Pro, changed"
    slide(page, 0, 2)
    assert page.js(CHOSEN) == "KZ AS16 Pro" and "Undo" not in page.js(BUTTONS)  # it is as it was
    slide(page, 0, 5)
    bands_of(page, 10)
    page.reload()
    page.js("HD.ui.show('eq')")
    page.wait(f"!!document.querySelector('{EQ} #bands input')")
    assert page.js(CHOSEN) == "KZ AS16 Pro, changed" and page.js("HD.eq.bands.length") == 10
    page.click(f"{EQ} .undo")
    assert page.js(CHOSEN) == "KZ AS16 Pro" and page.js("[HD.eq.bands.length, HD.eq.bands[0]]") == [15, 2] and "Undo" not in page.js(BUTTONS)
    slide(page, 0, 5)
    page.set(f"{EQ} select", "KZ AS16 Pro")  # choosing it again brings it back too
    assert page.js("HD.eq.bands[0]") == 2 and page.js(CHOSEN) == "KZ AS16 Pro"
    page.set(f"{EQ} select", "Flat")
    slide(page, 0, 5)
    assert page.js("HD.eq.name") == page.js(CHOSEN) == "Custom" and page.errors == []


def test_what_is_seldom_used_is_in_the_menu(presets):
    """The row has the preset, and what can be done with a change to it."""
    page = presets
    page.js("HD.store.put('presets', [{name: 'Evening', bands: Array(10).fill(1)}]); HD.refresh('eq')")
    page.set(f"{EQ} select", "Rock")
    assert page.js(BUTTONS) == ["Save as…"] and page.js(f"document.querySelectorAll('{EQ} #eq > .row select').length") == 1
    page.click(f"{EQ} .more")
    assert page.menu()[:5] == ["Bands", "10 bands", "15 bands", "18 bands", "Import a preset…"] and not [t for t in page.menu() if t.startswith("Delete")]
    assert page.js("[...document.querySelectorAll('#menu button')][0].sub().map(i => i.on)") == [True, False, False]
    page.press("Escape")
    page.set(f"{EQ} select", "own:Evening")
    page.click(f"{EQ} .more")
    assert "Delete Evening" in page.menu()
    page.press("Escape")
    # the file is asked for by the menu, and read as before
    page.js(f"window.asked = 0; document.querySelector('{EQ} #eq > .row input').click = () => asked++; 1")
    page.click(f"{EQ} .more")
    page.choose("Import a preset…")
    assert page.js("asked") == 1 and page.errors == []


# the points of the curve, as [x, dB]. A slider says where on the screen its values are
CURVE = f"""(() => {{ const r = document.querySelector('{EQ} #bands input').getBoundingClientRect(), s = document.querySelector('{EQ} #bands svg'), o = s.getBoundingClientRect(), dB = (r.height - 14) / 30;
    return s.querySelector('.curve_').getAttribute('d').match(/-?[\\d.]+/g).map(Number).reduce((all, v, i, a) => i % 2 ? [...all, [a[i - 1] + o.left, (r.top + r.height / 2 - o.top - v) / dB]] : all, []) }})()"""
MIDDLES = f"[...document.querySelectorAll('{EQ} #bands input')].map(i => {{ const r = i.getBoundingClientRect(); return r.left + r.width / 2 }})"
AT_BANDS = """(() => { const f = Float32Array.from(HD.sound.bands, b => b.frequency.value), all = new Float32Array(f.length).fill(1);
    for (const b of [...HD.sound.phones, ...HD.sound.bands]) { const m = new Float32Array(f.length); b.getFrequencyResponse(f, m, new Float32Array(f.length)); m.forEach((x, i) => all[i] *= x) }
    return [...all].map(x => 20 * Math.log10(x)) })()"""


def drawn(page):
    """What the curve says at each slider, in dB."""
    curve, out = page.js(CURVE), []
    for x in page.js(MIDDLES):
        (x0, a), (x1, b) = next((p, q) for p, q in zip(curve, curve[1:]) if p[0] <= x <= q[0])
        out.append(a + (b - a) * (x - x0) / (x1 - x0 or 1))
    return out


def test_the_curve_is_what_is_heard(presets):
    """All filters together, those for headphones too. The sliders alone do not say it, as neighbours add up."""
    page = presets
    page.js("HD.setEq({phones: {on: true, name: 'x', filters: [{k: 'LS', f: 105, g: 5, q: .7}, {k: 'PK', f: 3000, g: -6, q: 1.4}]}})")
    page.set(f"{EQ} select", "KZ AS16 Pro")
    heard = "new Promise(r => setTimeout(r, 400))"
    page.js(heard)
    before = drawn(page)
    assert before == pytest.approx(page.js(AT_BANDS), abs=.3) and max(before) > 5
    slide(page, 6, 9)
    page.js(heard)
    assert drawn(page) == pytest.approx(page.js(AT_BANDS), abs=.3) and drawn(page)[6] > before[6] + 8
    page.size(1000, 700)  # it is drawn anew for another size
    page.js(heard)
    assert drawn(page) == pytest.approx(page.js(AT_BANDS), abs=.3)
    page.set(f"{EQ} select", "Flat")
    page.js("HD.setEq({phones: {on: false, name: '', filters: []}}); HD.refresh('eq')")
    assert drawn(page) == pytest.approx([0] * 15, abs=.05) and page.errors == []


def test_a_curve_of_twice_the_most_stays_in_its_place(presets):
    page = presets
    page.js("HD.setEq({on: true, bands: Array(18).fill(15)}); HD.refresh('eq')")
    assert all(-15.01 <= dB <= 15.01 for _, dB in page.js(CURVE))


def test_a_slider_is_filled_from_zero(presets, tmp_path):
    """So that a boost and a cut look different."""
    page = presets
    page.js("HD.setEq({on: true, name: 'Custom', bands: [12, -12, 0, 0, 0, 0, 0, 0, 0, 0]}); HD.refresh('eq'); new Promise(r => setTimeout(r, 300))")
    page.shot(tmp_path / "x.png")
    seen = Image.open(tmp_path / "x.png").convert("RGB")
    wide = seen.width / page.js("innerWidth")

    def colour(i, share):
        x, y = page.at(f"{EQ} #bands input", i, .5, share)
        return seen.getpixel((round(x * wide), round(y * wide)))
    full, empty = colour(0, .12), colour(0, .75)  # the thumb, and the part below 0
    assert max(abs(a - b) for a, b in zip(full, empty)) > 60
    for got, want in ((colour(0, .3), full), (colour(1, .3), empty), (colour(0, .85), empty), (colour(1, .7), full)):
        assert got == pytest.approx(want, abs=3)


def test_save_a_changed_preset(presets):
    page = presets
    page.js("HD.store.put('presets', [{name: 'Evening', bands: Array(10).fill(1)}]); HD.refresh('eq')")
    page.set(f"{EQ} select", "own:Evening")
    slide(page, 3, 4)
    assert page.js(CHOSEN) == "Evening, changed" and {"Save", "Undo", "Save as…"} <= set(page.js(BUTTONS))
    page.click(f"{EQ} .keep")
    assert page.js("HD.store.get('presets')") == [{"name": "Evening", "bands": [1, 1, 1, 4, 1, 1, 1, 1, 1, 1]}] and page.js(CHOSEN) == "Evening" and "Save" not in page.js(BUTTONS)
    page.click("#msg button")
    assert page.js("HD.store.get('presets')[0].bands[3]") == 1 and page.js(CHOSEN) == "Evening, changed" and page.errors == []


def test_own_preset(presets):
    page = presets
    page.set(f"{EQ} select", "Rock")
    page.js(f"HD.ask = async () => 'Evening'; document.querySelector('{EQ} .save').click()")
    page.wait("HD.store.get('presets')?.length")
    page.set(f"{EQ} select", "KZ AS16 Pro")
    page.reload()
    page.js("HD.ui.show('eq')")
    page.wait(f"[...document.querySelectorAll('{EQ} option')].some(o => o.value === 'own:Evening')")  # the sound tools come on by themselves
    page.set(f"{EQ} select", "own:Evening")
    assert page.js("[HD.eq.name, HD.eq.bands[9]]") == ["Evening", 7]
    assert page.js("HD.exportData().presets") == [{"name": "Evening", "bands": [5, 4, 1, -1, -4, -1, 2, 5, 6, 7]}]
    page.click(f"{EQ} .more")
    page.choose("Delete Evening")
    assert page.js("HD.store.get('presets')") == [] and page.js("HD.eq.name") == "Custom" and page.js("HD.eq.bands[9]") == 7
    page.click("#msg button")
    assert len(page.js("HD.store.get('presets')")) == 1


def test_panel_before_the_tools_are_on(songs):
    page = songs({"1 a": [(300, 1)]}, connect=False)
    page.tab("Sound")
    assert page.js("HD.ui.grid()") == [["spectrum", "eq"], ["queue", "details"]]
    assert page.js(f"document.querySelector('{EQ} .none .btn').textContent") == "Turn on the sound tools"
    page.drop(page.html.parent)
    page.wait(f"document.querySelectorAll('{EQ} input[type=range]').length === 18")


def lead(page, name):
    return page.js(f"(async () => {{ let d = HD.sound.handle; d = await d.getDirectoryHandle('Songs'); return HD.sound.lead(await (await d.getFileHandle('{name}.flac')).getFile()) }})()")


def test_lead(songs, tmp_path):
    (tmp_path / "lib/Songs").mkdir(parents=True)
    (tmp_path / "lib/Songs/broken.flac").write_bytes(b"fLaC but not really")
    page = songs({"1 two": [2, (440, 2)], "2 long": [15, (440, 1)], "3 none": [(440, 2)]})
    assert lead(page, "1 two") == pytest.approx(2, abs=.1)
    assert lead(page, "2 long") == 10
    assert lead(page, "3 none") < .02
    assert lead(page, "broken") == 0


def starts(page):
    """Where each song was first heard."""
    page.js("""window.first = []; setInterval(() => { const a = HD.audio, n = HD.state.pos; if (!a.paused && a.currentTime > .02 && first[n] === undefined) first[n] = a.currentTime }, 10)""")


def test_skips_silence_between_songs(songs):
    page = songs({"1 a": [(440, 2)], "2 b": [3, (440, 3)], "3 c": [(440, 1)]})
    starts(page)
    page.js("HD.play(HD.songs, 0)")
    page.wait("HD.state.pos === 1 && first[1]")
    assert page.js("first[1]") == pytest.approx(2.9, abs=.15)


def test_a_clicked_song_jumps_ahead(songs):
    page = songs({"1 a": [8, (440, 10)]})
    page.js("HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > 7.8", 6)
    page.js("HD.audio.currentTime = 1")  # going back into it by hand is allowed
    page.js("new Promise(r => setTimeout(r, 500))")
    assert page.js("HD.audio.currentTime") < 3


def end_of(page, back):
    """Plays the first song from "back" seconds before its end. Gives when the next one starts, in seconds of the first."""
    page.js(f"window.left = null; window.lastly = 0; setInterval(() => {{ if (HD.state.pos === 0) lastly = HD.audio.currentTime; else left ??= lastly }}, 10); HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .1")
    page.js(f"HD.audio.currentTime = HD.audio.duration - {back}")
    page.wait("left !== null", 20)
    return page.js("left")


def test_moves_on_when_the_end_is_silent(songs):
    page = songs({"1 a": [(440, 6), 5], "2 b": [(440, 3)]})
    page.js("HD.songs[0].rt = HD.songs[0].ra = -12")  # levelling must not make a song count as silent, or not
    assert end_of(page, 6) == pytest.approx(7.5, abs=.5)


@pytest.mark.parametrize("change", ["HD.setSkip(false)", "document.querySelector('#fade').value = 1; document.querySelector('#fade').oninput()"])
def test_end_is_left_alone(songs, change):
    page = songs({"1 a": [(440, 4), 4], "2 b": [(440, 3)]})
    page.js(change)
    assert end_of(page, 5) > 6.7


def test_a_pause_in_the_middle_is_not_skipped(songs):
    page = songs({"1 a": [(440, 1), 3, (440, 17)], "2 b": [(440, 1)]})
    page.js("HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > 4.2")
    assert page.js("HD.state.pos") == 0


def test_end_skip_counts_as_a_listen(songs):
    page = songs({"1 a": [(440, 5), 3], "2 b": [(440, 1)]})
    page.js("window.done = []; HD.on('played', s => done.push(s.t)); HD.setRepeat('one'); window.began = 0; HD.on('song', () => began++); HD.play(HD.songs, 0)")
    page.wait("began === 2", 12)
    assert page.js("[done, HD.state.pos]") == [["1 a"], 0]
    page.wait("HD.audio.currentTime > .2")


DRAWN = """(() => { const c = document.querySelector(".pane[data-k=spectrum] canvas"); if (!c.width) return 0; const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set();
    for (let i = 0; i < d.length; i += 4) s.add(d[i] << 16 | d[i + 1] << 8 | d[i + 2]); return s.size })()"""


def test_spectrum(tone):
    page = tone
    page.tab("Sound")
    for kind in ("bars", "wave"):
        page.set(".pane[data-k=spectrum] select", kind)
        page.wait(f"{DRAWN} > 1")
        assert page.js("HD.audio.paused") is False
    page.js("""window.frames_ = 0; const real = window.requestAnimationFrame; window.requestAnimationFrame = f => { frames_++; return real(f) }""")
    page.wait("frames_ > 2")
    page.tab("Library")
    page.js("new Promise(r => setTimeout(r, 100)).then(() => { frames_ = 0 })")
    page.js("new Promise(r => setTimeout(r, 400))")
    assert page.js("frames_") == 0
    page.reload()
    page.tab("Sound")
    assert page.js("document.querySelector('.pane[data-k=spectrum] select').value") == "wave" and page.errors == []


def test_sleep_after_this_song_with_a_silent_end(songs):
    page = songs({"1 a": [(440, 6), 5], "2 b": [(440, 3)]})
    page.js("HD.sleep('end');HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .1")
    page.js("HD.audio.currentTime = HD.audio.duration - 6")
    page.wait("HD.state.pos === 1", 20)
    page.js("new Promise(r => setTimeout(r, 600))")
    assert page.js("HD.players.every(a => a.paused)")


def test_imported_equaliser_is_used_at_once(songs):
    page = songs({"1 a": [(440, 2)]})
    page.js("const d = HD.exportData(); d.eq = {on: true, name: 'Custom', bands: [1,2,3,4,5,6,7,8,9,10]}; HD.importData(d, 'replace')")
    assert page.js("[HD.eq.on, HD.eq.bands.length, HD.sound.bands.length, HD.sound.bands[9].gain.value > 0]") == [True, 10, 10, True]


def test_preset_with_the_wrong_number_of_bands(songs):
    page = songs({"1 a": [(440, 2)]})
    assert page.js("(d => { d.presets = [{name: 'Odd', bands: [1, 2, 3]}]; return HD.importData(d, 'merge') })(HD.exportData())") == "This file is damaged, so nothing was imported."
    page.js("HD.setEq({on: true, bands: [1, 2, 3]})")
    assert page.js("[HD.eq.bands.length, HD.sound.bands.length]") == [18, 18]


def test_other_number_of_bands(tone):
    """The curve stays, at the frequencies of the new bands. A flat one stays flat."""
    page = tone
    page.js("HD.ui.show('eq'); HD.setEq({on: true, name: 'Custom', own: false, bands: Array.from({length: 15}, (_, i) => i - 7)})")
    bands_of(page, 10)
    bands = page.js("HD.eq.bands")
    assert len(bands) == 10 and bands == sorted(bands) and bands[0] == -7 and bands[-1] == pytest.approx(6.7, abs=.2)
    assert page.js("[HD.eq.on, HD.eq.name]") == [True, "Custom"]
    page.js("HD.setEq({name: 'Flat', own: false, bands: Array(10).fill(0)})")
    bands_of(page, 18)
    assert page.js("[HD.eq.name, HD.eq.bands.length, Math.max(...HD.eq.bands)]") == ["Flat", 18, 0]


def test_wheel_moves_a_band(tone):
    """A notch is half a decibel, anywhere in the column of the band."""
    page = tone
    page.size(1400, 1000)  # with room for the names under the bands, in the letters of any system
    page.js("HD.ui.show('eq')")
    page.wait("document.querySelectorAll('#bands input').length === 15")
    for selector, dy in [("#bands input", -100), ("#bands input", -100), ("#bands label .m", 100)]:
        wheel(page, selector, dy)
    assert page.js("HD.store.get('eq').bands.slice(0, 2)") == [.5, 0] and page.text("#bands .num")[0] == "0.5" and page.js("HD.store.get('eq').name") == "Custom"


# ---- by the age of the recording

AGED = f"{EQ} .aged_"


def year(page, y):
    page.js(f"HD.songs[0].al.y = '{y}'; HD.play(HD.songs, 0)")


def test_presets_by_age(presets):
    page = presets
    page.set(f"{EQ} select", "Eighties")
    assert page.js("[HD.eq.on, HD.eq.name, HD.eq.bands.length]") == [True, "Eighties", 10]
    groups = page.js(f"[...document.querySelectorAll('{EQ} optgroup')].map(g => [g.label, [...g.children].map(o => o.textContent)])")
    assert ["Age of the recording", ["Fifties to seventies", "Eighties", "Nineties"]] in groups and sum("Nineties" in g[1] for g in groups) == 1


def test_by_the_year_of_the_song(presets):
    page = presets
    gains = "HD.eqAge()"
    assert page.js(gains) == [None, [0] * 10]  # off at first
    year(page, 1965)
    page.click(AGED + " input")
    assert page.js("HD.eq.on") and page.js("HD.store.get('settings').eqage") is True
    name, old = page.js(gains)
    assert name == "Fifties to seventies" and old[2] > 2 and old[6] < -2 and "1965" in page.text(AGED)[0]
    year(page, 1995)
    assert page.js(gains)[0] == "Nineties"
    year(page, 2012)
    assert page.js(gains) == [None, [0] * 10] and "as it is" in page.text(AGED)[0]
    year(page, 1985)
    page.set(f"{EQ} select", "Rock")  # beside any other preset
    assert page.js(gains)[0] == "Eighties"
    page.set(f"{EQ} select", "Nineties")  # but not on top of one of these
    assert page.js(gains) == [None, [0] * 10]
    page.set(f"{EQ} select", "Flat")
    page.click(AGED + " input")
    assert page.js(gains) == [None, [0] * 10] and "eqage" not in page.js("HD.store.get('settings')") and page.errors == []


def test_the_year_is_heard(presets):
    """A tone at 4 kHz is softer in a song of the sixties, and the boost elsewhere is counted so that nothing distorts."""
    page = presets
    year(page, 1965)
    page.click(AGED + " input")
    f = [125, 4000]
    filters = page.js(f"(() => {{ const f = Float32Array.from({f}), m = new Float32Array(2), p = new Float32Array(2), all = [0, 0]; for (const b of HD.ageFilters()) {{ b.getFrequencyResponse(f, m, p); all[0] += 20 * Math.log10(m[0]); all[1] += 20 * Math.log10(m[1]) }} return all }})()")
    assert filters[0] > 2 and filters[1] < -2
    assert "Turned down" in " ".join(page.text(f"{EQ} .m"))
