"""The equaliser, the spectrum, and skipping silence."""
import subprocess

import pytest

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
    assert page.js(PEAK) == pytest.approx(before, rel=.03)


def test_boost_is_made_up_for(tone):
    page = tone
    page.js(f"HD.setEq({{bands: {FLAT}.with(2, 6).with(5, -9)}})")
    page.wait("Math.abs(HD.sound.pre.gain.value - .501) < .01")
    page.js("HD.setEq({on: false})")
    page.wait("Math.abs(HD.sound.pre.gain.value - 1) < .01")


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
    assert page.js("[HD.eq.bands.length, HD.eq.on]") == [15, False] and page.errors == []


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
    assert groups[0] == ["Your headphones", ["KZ AS16 Pro", "Moondrop Chu II"]] and [g[0] for g in groups] == ["Your headphones", "More", "Genres (18-band)", "Tone & space (18-band)"]
    assert "Rock" in groups[1][1] and "Bass boost" in groups[1][1]  # yours, and those that come with Oli
    page.set(f"{EQ} select", "KZ AS16 Pro")
    assert page.js("[HD.eq.on, HD.eq.name, HD.eq.bands[6]]") == [True, "KZ AS16 Pro", -2.1]
    assert page.js(f"document.querySelectorAll('{EQ} input[type=range]').length") == 15
    page.set(f"{EQ} select", "Rock")
    assert page.js(f"document.querySelectorAll('{EQ} input[type=range]').length") == 10
    page.js(f"(() => {{ const r = document.querySelectorAll('{EQ} input[type=range]')[0]; r.value = -3; r.dispatchEvent(new Event('input', {{bubbles: true}})) }})()")
    assert page.js("[HD.eq.name, HD.eq.bands[0], HD.eq.bands.length]") == ["Custom", -3, 10]
    assert page.js(f"document.querySelector('{EQ} select').value") == "Custom"
    page.reload()
    assert page.js("[HD.eq.name, HD.eq.bands[0], HD.eq.on]") == ["Custom", -3, True]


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
    page.click(f"{EQ} .del")
    assert page.js("HD.store.get('presets')") == [] and page.js("HD.eq.name") == "Custom" and page.js("HD.eq.bands[9]") == 7
    page.click("#msg button")
    assert len(page.js("HD.store.get('presets')")) == 1


def test_panel_before_the_tools_are_on(songs):
    page = songs({"1 a": [(300, 1)]}, connect=False)
    page.tab("Sound")
    assert page.js("HD.ui.grid()") == [["spectrum", "eq"], ["queue", "details"]]
    assert page.js(f"document.querySelector('{EQ} .none .btn').textContent") == "Turn on the sound tools"
    page.drop(page.html.parent)
    page.wait(f"document.querySelectorAll('{EQ} input[type=range]').length === 15")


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
    assert page.js("[HD.eq.bands.length, HD.sound.bands.length]") == [15, 15]


def test_other_number_of_bands(tone):
    """The curve stays, at the frequencies of the new bands. A flat one stays flat."""
    page = tone
    page.js("HD.ui.show('eq'); HD.setEq({on: true, name: 'Custom', own: false, bands: Array.from({length: 15}, (_, i) => i - 7)})")
    page.set(f"{EQ} .eq-bands", "10")
    bands = page.js("HD.eq.bands")
    assert len(bands) == 10 and bands == sorted(bands) and bands[0] == -7 and bands[-1] == pytest.approx(6.7, abs=.2)
    assert page.js("[HD.eq.on, HD.eq.name]") == [True, "Custom"]
    page.js("HD.setEq({name: 'Flat', own: false, bands: Array(10).fill(0)})")
    page.set(f"{EQ} .eq-bands", "18")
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
