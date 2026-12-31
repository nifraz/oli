"""Calm or lively: measuring, the filter, the map and mixes."""
import subprocess

import pytest

from browser import made_up
from build_player import build


@pytest.fixture(scope="module")
def beats(tmp_path_factory):
    """Three songs of 110 seconds: a still tone, a slow pulse, and fast bright clicks."""
    root = tmp_path_factory.mktemp("mood") / "lib"
    (root / "Tamil/Beats (1990)").mkdir(parents=True)
    sound = {"1 still": "0.3*sin(2*PI*220*t)", "2 slow": "0.4*sin(2*PI*220*t)*exp(-3*mod(t,1))", "3 fast": "0.4*(random(0)-0.5)*exp(-30*mod(t,0.125))+0.1*sin(2*PI*3000*t)"}
    for name, what in sound.items():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"aevalsrc='{what}|{what}':d=110:s=44100", "-sample_fmt", "s16", "-metadata", f"TITLE={name}", "-metadata", "ALBUM=Beats",
                        "-metadata", f"TRACKNUMBER={name[0]}", str(root / f"Tamil/Beats (1990)/{name}.flac")], check=True)
    build(root, progress=lambda *_: None)
    return root / "Player.html"


def test_measuring(beats, open_page):
    page = open_page(beats).connect()
    page.js("HD.moodScan.start()")
    m = page.js("Object.fromEntries(Object.entries(HD.store.get('mood')).map(([i, v]) => [HD.byId.get(i).t[0], v]))")
    assert set(m) == {"1", "2", "3"} and m["1"][0] < m["2"][0] < m["3"][0] and m["3"][1] > 3 * m["1"][1]
    assert abs(m["1"][1] - 220) < 15  # the place of its only tone
    assert page.js("HD.moodScan.failed") == 0 and "All done" in page.text(".moodbox .txt")[0] and page.errors == []


def test_stop_and_go_on(beats, open_page):
    page = open_page(beats).connect()
    page.js("HD.moodScan.start(1)")
    assert page.js("Object.keys(HD.store.get('mood')).length") == 1 and "1 of 3 songs measured" in page.text(".moodbox .txt")[0]
    page.js("HD.moodScan.start(); HD.moodScan.stop(); 1")
    assert not page.js("HD.moodScan.on") and page.js("Object.keys(HD.store.get('mood')).length") == 1
    page.js("HD.moodScan.start()")
    assert page.js("Object.keys(HD.store.get('mood')).length") == 3


@pytest.fixture
def measured(open_page, tmp_path):
    """90 songs, of which 60 are measured. The higher the number, the livelier."""
    albums = [{"p": f"Tamil/A{n} (1990)", "t": f"Film {n}", "y": "1990", "by": ["Deva"],
               "s": [{"i": f"s{n * 10 + k}", "f": f"{k}.flac", "t": f"Song {n * 10 + k}", "a": [f"Singer {k}"], "c": ["Deva"], "n": k, "d": 200} for k in range(10)]} for n in range(9)]
    p = open_page(made_up(tmp_path / "lib", albums))
    p.js("""for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}window.said=[];HD.say=t=>said.push(t);
        HD.store.change('mood', () => Object.fromEntries(Array.from({length: 60}, (_, i) => ['s' + i, [1000 + i * 10, 500 + i * 37 % 60]])));1""")
    return p


def test_filter(measured):
    page = measured
    count = "HD.view.length"
    page.js("HD.setPick('mood', 'Calm'); 1")
    assert page.js(count) == 20 and page.js("HD.view.every(r => +r.s.i.slice(1) < 20)")
    page.js("HD.setPick('mood', 'Calm'); HD.setPick('mood', 'Not measured'); 1")
    assert page.js(count) == 30


def test_mix_of_near_songs(measured):
    measured.js("HD.moodMix(HD.byId.get('s30')); 1")
    q = measured.js("HD.state.queue.map(s => +s.i.slice(1))")
    assert len(q) == 31 and q[0] == 30 and max(q) < 60 and sum(abs(n - 30) for n in q[1:]) / 30 < 15


def test_shuffle_a_mood(measured):
    measured.js("HD.playMood('Lively'); 1")
    assert measured.js("HD.state.queue.every(s => +s.i.slice(1) >= 40)") and measured.js("HD.state.queue.length") == 20


def test_likeness(measured):
    a, b = measured.js("[HD.likeness(HD.byId.get('s2'), HD.byId.get('s13')), HD.likeness(HD.byId.get('s2'), HD.byId.get('s53'))]")
    assert a > b + 2


def test_map(measured):
    page = measured
    page.js("HD.openMood(); 1")
    page.wait("document.querySelector('#mood canvas').width > 300")
    assert page.js("document.querySelector('#mood .tip').hidden")
    w, h = page.js("(c => [c.clientWidth, c.clientHeight])(document.querySelector('#mood canvas'))")
    x, y = page.at("#mood canvas", 0, 0, 0)
    page._mouse("mouseMoved", x + 8, y + h - 8)  # s0 has the lowest of both
    page.js("new Promise(requestAnimationFrame)")
    assert page.text("#mood .tip") == ["Song 0 · Film 0"] and not page.js("document.querySelector('#mood .tip').hidden")
    page._mouse("mousePressed", x + 8, y + h - 8, button="left", clickCount=1)
    page._mouse("mouseReleased", x + 8, y + h - 8, button="left", clickCount=1)
    assert page.js("HD.state.queue[0].i") == "s0" and page.errors == []


def test_nothing_measured_yet(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "lib", [{"p": "Tamil/A (1990)", "t": "A", "s": [{"i": "s1", "f": "1.flac", "t": "One", "a": ["B"], "c": ["C"], "n": 1, "d": 200}]}]))
    p.js("HD.openMood(); 1")
    assert p.js("document.querySelector('#mood .have').hidden") and p.text("#mood .btn")[0] == "Start"
    assert "Calm or lively" not in p.js("document.querySelector('.pane[data-k=filter]')?.textContent || ''")


# ---- where the sound ends ----

@pytest.fixture(scope="module")
def cut(tmp_path_factory):
    """The same noise three times: as it is, through an MP3 of 128 kbps, and getting softer towards the top by itself."""
    root = tmp_path_factory.mktemp("cut") / "lib"
    folder = root / "Tamil/Noise (1990)"
    folder.mkdir(parents=True)

    def make(source, name, *more):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *source, *more, "-ac", "2", "-ar", "44100", "-sample_fmt", "s16", "-metadata", f"TITLE={name}", "-metadata", "ALBUM=Noise", str(folder / f"{name}.flac")], check=True)
    noise = ["-f", "lavfi", "-i", "anoisesrc=d=70:c=pink:a=0.4:r=44100:seed=5"]
    make(noise, "1 whole")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *noise, "-ac", "2", "-b:a", "128k", str(root / "a.mp3")], check=True)
    make(["-i", str(root / "a.mp3")], "2 cut")
    (root / "a.mp3").unlink()
    make(noise, "3 soft", "-af", "lowpass=f=3000")
    build(root, progress=lambda *_: None)
    return root / "Player.html"


def test_sound_cut_off_early(cut, open_page):
    page = open_page(cut).connect()
    line = "[...document.querySelectorAll('#check .ln')].find(l => l.textContent.includes('Sound cut off early'))"
    page.js("HD.checkUp(); 1")
    assert "Not measured yet" in page.js(f"{line}.textContent") and page.js(f"{line}.querySelector('button').textContent") == "Measure"
    page.js("HD.moodScan.start()")
    ends = page.js("Object.fromEntries(Object.entries(HD.store.get('tops')).map(([i, v]) => [HD.byId.get(i).t[0], v]))")
    assert ends["1"] == ends["3"] == 0 and 150 <= ends["2"] <= 170
    page.js("HD.checkUp(); 1")
    page.js(f"{line}.querySelector('button').click(); 1")
    assert page.js("HD.view.map(r => r.s.t)") == ["2 cut"]
    page.js("HD.ui.show('details'); HD.show ? 1 : 1")
    assert page.errors == []
