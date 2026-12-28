"""Levelling of songs without tags, playlists from .m3u8 files, and the check-up of the library."""
import json
import math
import threading
import urllib.error
import urllib.request

import pytest

import build_web
import serve

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey').s"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said = []; const say = HD.say; HD.say = (...t) => { said.push(t[0]); window.undo = t[1]; say(...t) }; HD.audio.muted = true; 1")
    return p


# ---- levelling ----

def volume(page):
    return page.js("HD.audio.volume")


def bare(page, title):
    """An album without ReplayGain, and nothing measured."""
    page.js(f"for (const s of HD.albums.find(a => a.t === {title!r}).s) {{ delete s.ra; delete s.rt }} 1")


def test_a_measured_song_is_levelled(page):
    bare(page, "Alai Payuthey")
    page.js(f"HD.whole.learn({ALAI}[0], {{v: 2, i: -8, tp: -1}}); HD.play({ALAI}, 0); HD.audio.pause(); 1")
    assert volume(page) == pytest.approx(10 ** (-10 / 20), abs=.01)  # 10 dB down, to -18 LUFS
    page.js(f"HD.whole.learn({ALAI}[1], {{v: 2, i: -23, tp: -9}}); HD.play({ALAI}, 1); HD.audio.pause(); 1")
    assert volume(page) == 1  # never up
    page.js(f"HD.whole.learn({ALAI}[2], {{v: 2, i: -70, tp: -99}}); HD.play({ALAI}, 2); HD.audio.pause(); 1")
    assert volume(page) == 1  # silent
    page.set("#level", "")
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause(); 1")
    assert volume(page) == 1


def test_an_album_stays_together_once_all_is_measured(page):
    bare(page, "Alai Payuthey")
    page.js(f"for (const s of {ALAI}) s.d = 100; [-8, -12, -20].forEach((i, n) => HD.whole.learn({ALAI}[n], {{v: 2, i, tp: -1}})); 1")
    mean = 10 * math.log10(sum(10 ** (i / 10) for i in (-8, -12, -20)) / 3)
    for n in range(3):
        page.js(f"HD.play({ALAI}, {n}); HD.audio.pause(); 1")
        assert volume(page) == pytest.approx(10 ** ((-18 - mean) / 20), abs=.01)
    page.set("#level", "rt")
    page.js(f"HD.play({ALAI}, 1); HD.audio.pause(); 1")
    assert volume(page) == pytest.approx(10 ** (-6 / 20), abs=.01)


def test_no_jump_in_the_middle_of_a_song(page):
    bare(page, "Alai Payuthey")
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause(); window.now_ = performance.now.bind(performance); performance.now = () => now_() + 5000; HD.whole.learn({ALAI}[0], {{v: 2, i: -8, tp: -1}}); 1")
    assert volume(page) == 1
    page.js(f"HD.play({ALAI}, 1); HD.play({ALAI}, 0); HD.audio.pause(); 1")
    assert volume(page) == pytest.approx(10 ** (-10 / 20), abs=.01)


def test_the_tags_go_first(page):
    page.js(f"HD.whole.learn({AASAI}[0], {{v: 2, i: -30, tp: -9}}); HD.play({AASAI}, 0); HD.audio.pause(); 1")
    assert volume(page) == pytest.approx(.708, abs=.01)


@pytest.fixture
def server(own_library, tmp_path, monkeypatch):
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    web, running = tmp_path / "web", []
    build_web.build_web(web)

    def start(**options):
        srv = serve.make_server(own_library.parent, host="127.0.0.1", port=0, web_dir=web, cache_dir=tmp_path / "cache", loud_file=tmp_path / "loudness.json", **options)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}/"
    yield start
    for srv in running:
        srv.shutdown()
        srv.server_close()


def ask(url):
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read())


def test_the_server_measures_once(server, tmp_path, make_flac, own_library, monkeypatch):
    make_flac(own_library.parent / "Loud" / "One.flac", seconds=3)
    base, runs, run = server(), [], serve.subprocess.run
    monkeypatch.setattr(serve.subprocess, "run", lambda cmd, **k: ("-af" in cmd and runs.append(cmd), run(cmd, **k))[1])
    lufs = ask(base + "api/loudness/Loud/One.flac")["lufs"]
    assert -30 < lufs < -10  # a tone of ffmpeg is about -21 LUFS
    asked = [threading.Thread(target=ask, args=(base + "api/loudness/Loud/One.flac",)) for _ in range(4)]
    for t in asked:
        t.start()
    for t in asked:
        t.join()
    assert len(runs) == 1
    # kept for the next start, and measured again when the file is another one
    base = server()
    assert ask(base + "api/loudness/Loud/One.flac")["lufs"] == lufs and len(runs) == 1
    assert list(json.loads((tmp_path / "loudness.json").read_text("utf-8"))) == ["Loud/One.flac"]
    make_flac(own_library.parent / "Loud" / "One.flac", seconds=4)
    ask(base + "api/loudness/Loud/One.flac")
    assert len(runs) == 2
    # songs only, and only those of the music folder
    (own_library.parent / "Loud" / "notes.txt").write_text("x", "utf-8")
    for bad in ("Loud/notes.txt", "Loud/None.flac", "..%2F..%2Fetc/passwd", "Loud"):
        with pytest.raises(urllib.error.HTTPError) as e:
            ask(base + "api/loudness/" + bad)
        assert e.value.code == 404


def test_a_bad_file_and_a_broken_record(server, tmp_path, own_library):
    (tmp_path / "loudness.json").write_text("[1, 2", "utf-8")
    (own_library.parent / "Bad.flac").write_bytes(b"no music")
    assert ask(server() + "api/loudness/Bad.flac") == {"lufs": None}


def test_the_page_asks_the_server(server, open_page, monkeypatch):
    measured = []
    monkeypatch.setattr(serve.Loudness, "of", lambda self, name, path: (measured.append(name), -8.0)[1])
    page = open_page(server())
    page.wait("HD.songs?.length > 0")
    bare(page, "Alai Payuthey")
    page.set("#level", "rt")
    page.js(f"HD.audio.muted = true; HD.play({ALAI}, 0); HD.audio.pause(); 1")
    page.wait("Math.abs(HD.audio.volume - 10 ** (-10 / 20)) < .01")
    assert page.js(f"HD.play({ALAI}, 0); HD.audio.pause(); HD.audio.volume") == pytest.approx(10 ** (-10 / 20), abs=.01)
    assert len(measured) == len(set(measured)) >= 1
    # songs with tags are not asked for
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    assert not any("Aasai" in m for m in measured)


# ---- .m3u8 ----

def bring(page, name, text, encoding="utf-8"):
    data = list(text.encode(encoding))
    page.js(f"HD.importFile(new File([new Uint8Array({data})], {name!r}))")


def songs(page, name):
    return page.js(f"HD.store.get('lists', []).find(l => l.name === {json.dumps(name)})?.songs.map(s => s.t)")


def test_there_and_back(page):
    page.js(f"HD.addToList('Rain', [...{ALAI}, {AASAI}[1]]); window.text = HD.m3u8('Rain'); 1")
    text, had = page.js("text"), songs(page, "Rain")
    bring(page, "Rain.m3u8", text)
    assert songs(page, "Rain (2)") == had
    assert page.js("said.at(-1)") == "Made the playlist Rain (2) with 4 songs."
    page.js("undo(); 1")
    assert songs(page, "Rain (2)") is None and songs(page, "Rain") == had


def test_from_another_program(page):
    at = page.js(f"{AASAI}.map(s => s.al.p + '/' + s.f)")
    lines = ["\ufeff#EXTM3U", "#PLAYLIST:Evening", "D:\\Songs\\" + at[0].replace("/", "\\"), "", "../" + at[1].upper(),
             "#EXTINF:-1,Nobody - Not There", "/x/99 - Not There.mp3", "http://10.0.0.1:8080/" + urllib.request.quote(at[2]) + "?token=a"]
    bring(page, "list.m3u8", "\r\n".join(lines))
    assert songs(page, "Evening") == page.js(f"{AASAI}.map(s => s.t)")
    assert page.js("said.at(-1)") == "Made the playlist Evening with 3 songs. 1 song is not in your library: Nobody - Not There."


def test_by_title_and_singer(page):
    s = page.js(f"[{ALAI}[0].t, {ALAI}[0].a[0]]")
    bring(page, "old.m3u", f"#EXTM3U\n#EXTINF:1,{s[1]} - {s[0]}\nE:\\elsewhere\\track7.mp3\n#EXTINF:900,{s[1]} - {s[0]}\nE:\\elsewhere\\track8.mp3\n", "cp1252")
    assert songs(page, "old") == [s[0]]  # the second one is a quarter of an hour long


def test_the_same_file_name_in_two_albums(page):
    """Only the folder can say which of them is meant."""
    page.js(f"{AASAI}[0].f = '01.flac'; {ALAI}[0].f = '01.flac'; 1")
    bring(page, "a.m3u8", "01.flac\n")
    assert songs(page, "a") is None and page.js("said.at(-1)") == "None of these songs is in your library."
    bring(page, "b.m3u8", "/other/" + page.js(f"{ALAI}[0].al.p.split('/').at(-1)") + "/01.flac\n")
    assert songs(page, "b") == [page.js(f"{ALAI}[0].t")]


def test_nothing_in_the_file(page):
    bring(page, "a.m3u8", "#EXTM3U\n")
    assert page.js("said.at(-1)") == "There are no songs in this file." and page.js("HD.store.get('lists', []).length") == 0


def test_dropped_on_the_page(page):
    at = page.js(f"{AASAI}[0].al.p + '/' + {AASAI}[0].f")
    page.js(f"HD.openFiles([new File([{json.dumps(at)}], 'Dropped.m3u8')])")
    page.wait("HD.store.get('lists', []).some(l => l.name === 'Dropped')")
    assert page.js("!HD.state.song")  # it makes a playlist and plays nothing


# ---- the check-up ----

ROWS = "Object.fromEntries([...document.querySelectorAll('#check .checks .ln')].map(e => [e.querySelector('b').textContent, e.querySelector('.btn')?.textContent || '']))"


def test_check_up(page):
    page.js(f"""{ALAI}[0].t = {AASAI}[0].t; {ALAI}[0].a = [...{AASAI}[0].a]; {ALAI}[0].d = {AASAI}[0].d = 200; {ALAI}[1].t = {AASAI}[1].t; {ALAI}[1].a = [...{AASAI}[1].a]; {AASAI}[1].d = 200; {ALAI}[1].d = 260;
        delete {ALAI}[0].al.y; {AASAI}[2].c = []; HD.checkUp(); 1""")
    rows = page.js(ROWS)
    assert rows["There twice"] == "2 songs"  # the other two are not as long
    assert rows["Without a year"] == page.js("(n => n + (n > 1 ? ' albums' : ' album'))(HD.albums.filter(a => !a.y).length)")
    assert rows["Without a composer"] == page.js("(n => n + (n > 1 ? ' songs' : ' song'))(HD.songs.filter(s => !s.c?.length).length)")
    page.js("[...document.querySelectorAll('#check .checks .ln')].find(e => e.querySelector('b').textContent === 'There twice').querySelector('.btn').click()")
    page.wait("!document.querySelector('#check').open && HD.view.length === 2")
    assert page.js("HD.view.map(r => r.s.t)") == [page.js(f"{AASAI}[0].t")] * 2
    assert page.text(".chip.src") == ["Smart list: There twice"]
    # it goes back like any other list, and is none of those in the Playlists panel
    page.js("HD.setSource({kind: 'library'}); 1")
    assert not any("There twice" in t for t in page.text(".pane[data-k=lists] .li"))
    page.js("window.kept = []; HD.save = (...a) => kept.push(a); HD.checkUp(); document.querySelector('#checksave').click()")
    name, text = page.js("kept[0]")
    assert name == "oli-check-up.txt" and text.startswith("There twice (2)\n  ") and page.js(f"{ALAI}[0].f") in text
    assert page.errors == []


def test_all_is_well(page):
    page.js("for (const s of HD.songs) { s.c = s.a = ['A']; s.ra = s.rt = -1; s.al.y = 2000; s.al.c = 'cover.jpg' } HD.songs.forEach((s, i) => s.t = 'Song ' + i); HD.checkUp(); 1")
    assert set(page.js(ROWS).values()) == {""}


def test_only_the_owner_of_a_shared_server_is_asked(server, open_page):
    page = open_page(server(profiles=True))
    page.wait("HD.songs?.length > 0")
    assert page.js("document.querySelector('#checkln').hidden")
    page.js("HD.checkUp(); 1")
    assert not page.js("document.querySelector('#check').open")
