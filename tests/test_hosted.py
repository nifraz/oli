"""Oli in the browser from serve.py, from a folder that was never built, and without a connection."""
import json
import socket
import subprocess
import sys
import threading
import time

import pytest

import build_player
import build_web
import serve
from test_tags import MP4, m4a

SAID = "window.said = []; { const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) } }"
PLAYS = "!HD.audio.paused && HD.audio.currentTime > .1"


@pytest.fixture(scope="module")
def web(tmp_path_factory):
    out = tmp_path_factory.mktemp("web")
    build_web.build_web(out)
    return out


@pytest.fixture(scope="module")
def music(tmp_path_factory):
    """Five songs of 130 seconds, one of them with a Tamil name, one ALAC and one AAC."""
    root = tmp_path_factory.mktemp("hosted") / "music"
    (root / "Aasai").mkdir(parents=True)
    names = [("01.flac", "\u0b95\u0bbe\u0ba4\u0bb2\u0bcd", []), ("02.flac", "Two", []), ("03.flac", "Three", []), ("04.m4a", "Four", ["-c:a", "alac"]),
             ("05.m4a", "Five", ["-c:a", "aac"])]
    jobs = [subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={300 + 50 * n}:duration=130:sample_rate=44100",
                              "-metadata", f"TITLE={title}", "-metadata", "ALBUM=Aasai", "-metadata", "COMPOSER=Deva", "-metadata", "ARTIST=Singer",
                              "-metadata", f"TRACK={n}", "-metadata", f"LYRICS=Words of {title}", *args, str(root / "Aasai" / file)]) for n, (file, title, args) in enumerate(names, 1)]
    assert [j.wait() for j in jobs] == [0] * 5
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=teal:s=64x64", "-frames:v", "1", str(root / "Aasai/cover.jpg")], check=True)
    build_player.build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def server(music, web, tmp_path, monkeypatch):
    """server(token) starts serve.py and gives its address."""
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    running = []

    def start(token="", root=music):
        srv = serve.make_server(root, port=0, web_dir=web, token=token, cache_dir=tmp_path / "cache", cache_mb=200)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}/"
    yield start
    for srv in running:
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def page(server, open_page):
    page = open_page(server())
    page.wait("HD.songs?.length === 5")
    page.js(SAID)
    return page


def song(page, title):
    page.js(f"HD.play(HD.songs, HD.songs.findIndex(s => s.t === {json.dumps(title)}))")


def test_plays_and_seeks(page):
    song(page, "Two")
    page.wait(PLAYS)
    page.js("HD.audio.currentTime = 100")
    page.wait("HD.audio.currentTime > 100.2")
    assert page.js("[HD.sound.on, said]") == [True, []] and page.errors == []


def test_joined_songs(page):
    """Without a gap, Oli reads the FLAC file in parts, which is no blob that can have an address."""
    page.js("HD.setJoin(true)")
    song(page, "Two")
    page.wait(PLAYS)
    assert page.js("HD.audio.flow") is True
    page.js("HD.audio.currentTime = 128")
    page.wait("HD.state.pos === 2 && HD.audio.currentTime > .1", 10)
    assert page.js("[HD.audio.flow, said]") == [True, []] and page.errors == []


@pytest.mark.parametrize("title,changed", [("Four", True), ("Five", False)])
def test_m4a(page, title, changed):
    """Chrome plays AAC, but the server has to change ALAC for it."""
    song(page, title)
    page.wait(PLAYS)
    assert page.js("HD.audio.src.includes('/stream/')") is changed
    assert page.js("[HD.state.pos, said]") == [3 if changed else 4, []]


def test_seek_while_the_server_makes_the_song(page):
    page.js("HD.store.change('settings', s => ({...s, quality: 'opus-96'}), {})")
    page.reload()
    page.wait("HD.songs?.length === 5")
    song(page, "Two")
    page.wait(PLAYS)
    page.wait("document.querySelector('#t1').textContent.endsWith('2:10') || document.querySelector('#t1').textContent.startsWith('\u22122:')")
    page.set("#seek", 800)
    page.wait("HD.audio.currentTime > 104 && !HD.audio.paused")
    assert page.js("HD.state.pos") == 1 and page.errors == []


def test_tamil_names_are_found_in_english_letters(page):
    page.js("HD.query.words = 'kaadhal'; HD.ui.show('songs')")
    assert page.js("HD.songs.filter(s => s.x_.includes('kaadhal') || s.x_.includes('kadhal')).length") == 1


@pytest.mark.parametrize("ask", ["?token=tok", ""])
def test_token(server, open_page, ask):
    """From a link with the token, and on the next visit without it."""
    base = server("tok")
    page = open_page(base + "?token=tok")
    page.wait("HD.songs?.length === 5")
    page.goto(base + ask)
    page.wait("HD.songs?.length === 5")
    song(page, "Two")
    page.wait(PLAYS)


def test_the_first_visit_opens_once(page):
    """Only pages of files are given empty storage that isn't theirs, so an address is not opened a second time."""
    assert page.js("[performance.getEntriesByType('navigation')[0].type, localStorage.getItem('hdplayer:here')]") == ["navigate", None]


def test_a_link_with_an_old_token(server, open_page):
    base = server("tok")
    page = open_page(base + "?token=tok")
    page.wait("HD.songs?.length === 5")
    page.goto(base + "?token=old")
    page.wait("HD.songs?.length === 5")


def test_without_the_token(server, open_page):
    page = open_page(server("tok"))
    page.wait("!!document.querySelector('.connect h1')")
    assert page.js("!!HD.songs?.length") is False


def test_another_library(page, server, make_flac, tmp_path):
    song(page, "Two")
    page.wait(PLAYS)
    page.js("HD.about(HD.songs[1])")
    make_flac(tmp_path / "other/B/1.flac", TITLE="Other", ALBUM="B")
    build_player.build(tmp_path / "other", progress=lambda *_: None)
    page.js(f"HD.connectServer({json.dumps(server(root=tmp_path / 'other'))})")
    page.wait("HD.songs.length === 1")
    assert page.js("[HD.songs[0].t, HD.audio.paused]") == ["Other", True] and page.errors == []


@pytest.mark.parametrize("kind", ["opus-160", "orig"])
def test_offline(page, kind):
    page.js(f"HD.store.change('settings', s => ({{...s, offlineFmt: '{kind}'}}), {{}}); HD.offline.download(HD.albums[0].s, 'Aasai')")
    page.wait("said.some(t => t.startsWith('Downloaded 5 songs'))", 40)
    assert page.js("said.at(-1)") == "Downloaded 5 songs for offline playback."
    page.js("HD.connectOffline()")
    page.wait("HD.source.kind === 'offline' && HD.songs.length === 5")
    song(page, "Four")
    page.wait(PLAYS)
    assert page.js("(async () => (await HD.source.coverUrl(HD.albums[0])).startsWith('blob:'))()") is True
    assert page.js("(async () => Object.values(await HD.source.loadLyrics()).sort())()")[0] == "Words of Five"


def test_the_server_is_off(music, web, tmp_path, open_page):
    """Away from home: Oli still opens, and offers what was downloaded instead of a library that can't play."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([sys.executable, serve.__file__, str(music), "--host", "127.0.0.1", "--port", str(port), "--web-dir", str(web),
                               "--cache-dir", str(tmp_path / "cache")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(200):
            with socket.socket() as s:
                if not s.connect_ex(("127.0.0.1", port)):
                    break
            time.sleep(.05)
        page = open_page(f"http://127.0.0.1:{port}/")
        page.wait("HD.songs?.length === 5 && !!navigator.serviceWorker.controller")
        page.reload()  # now the service worker has the song list too
        page.wait("HD.songs?.length === 5")
        page.js(SAID + "; HD.offline.download(HD.albums[0].s.slice(0, 2), 'Aasai')")
        page.wait("said.some(t => t.startsWith('Downloaded 2 songs'))", 30)
    finally:
        server.kill()
        server.wait()
    page.reload()
    offer = "[...document.querySelectorAll('.connect button')].find(b => b.textContent === 'Open offline library')"
    page.wait(f"!!{offer}")
    page.js(f"{offer}.click()")
    page.wait("HD.songs?.length === 2")
    song(page, "Two")
    page.wait(PLAYS)


GUESS = "HD.game(); document.querySelector('#game .go').click()"


@pytest.mark.parametrize("picked", [False, True])
def test_guess_the_song(page, picked):
    """Also with files that were picked, which have no address of their own."""
    if picked:
        page.js("""(async () => { const files = []; for (const p of ['Aasai/01.flac', 'Aasai/02.flac', 'Aasai/03.flac', 'Aasai/05.m4a', '_Player/library.js']) {
            const f = new File([await (await fetch(p)).blob()], p.split('/').pop()); Object.defineProperty(f, 'webkitRelativePath', {value: 'Music/' + p}); files.push(f) }
            await HD.connectFiles(files) })()""")
        assert page.js("HD.source.kind") == "files"
    page.js(GUESS)
    page.wait("document.querySelector('#game .go').textContent === 'Listen\u2026'")


@pytest.fixture
def phone(page):
    page.send("Emulation.setTouchEmulationEnabled", enabled=True)
    page.size(390, 844)
    song(page, "Two")
    page.wait(PLAYS)
    return page


def test_the_sheet_on_a_phone(phone):
    page = phone
    page.js("document.querySelector('#now b').click()")
    page.wait("document.querySelector('#msheet').open")
    page.wait("document.querySelector('.mtimes span').textContent !== '0:00'")
    assert page.js("Math.abs(document.querySelector('.mprog input').value - HD.audio.currentTime / HD.audio.duration * 1000) < 20")
    page.set(".mprog input", 500)
    page.wait("HD.audio.currentTime > 65")
    page.click(".mctl [aria-label^=Shuffle]")
    assert page.js("document.querySelector('.mctl [aria-label^=Shuffle]').getAttribute('aria-pressed')") == "true"


def test_the_cover_opens_one_thing(phone):
    page = phone
    page.js("document.querySelector('#now .cov').click()")
    page.wait("!!document.querySelector('dialog[open]')")
    assert page.js("document.querySelectorAll('dialog[open]').length") == 1


BUILD = """(async files => { const map = new Map(); for (const [path, b64] of Object.entries(files)) map.set(path, new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], path.split('/').pop()));
    const { library, lyrics } = await HD.scanFileMap(map); return [library.albums, lyrics] })"""


def test_a_folder_that_was_never_built(server, open_page, make_flac, tmp_path):
    """The page reads the same from the files as build_player.py does."""
    import base64

    from mutagen.flac import FLAC, Picture
    root = tmp_path / "fresh"
    flac = make_flac(root / "A/01.flac", TITLE="Hidden", ARTIST="X;Y", ALBUM="Big", DATE="1995", BPM="99", LYRICS="la")
    tags = FLAC(flac)
    picture = Picture()
    picture.data, picture.mime = bytes(400_000), "image/jpeg"
    tags.add_picture(picture)
    tags.save()
    data = flac.read_bytes()  # the picture before the tags
    blocks, at = [], 4
    while True:
        size = int.from_bytes(data[at + 1:at + 4], "big")
        blocks.append((data[at] & 127, data[at + 1:at + 4 + size]))
        last, at = data[at] & 128, at + 4 + size
        if last:
            break
    blocks.sort(key=lambda b: (b[0] != 0, b[0] != 6))
    flac.write_bytes(b"fLaC" + b"".join(bytes([kind | 128 * (n == len(blocks) - 1)]) + body for n, (kind, body) in enumerate(blocks)) + data[at:])
    m4a(root / "A/02.m4a", "-c:a", "alac", rate=48000, **{**MP4, "album": "Big"})
    (root / "B").mkdir()
    m4a(root / "B/01.m4a", "-c:a", "aac", **MP4)
    (root / "B/02 - Bad.m4a").write_bytes(b"nope")
    build_player.build(root, progress=lambda *_: None)
    page = open_page(server())
    files = {p.relative_to(root).as_posix(): base64.b64encode(p.read_bytes()).decode() for p in sorted(root.glob("?/*"))}
    albums, lyrics = page.js(f"{BUILD}({json.dumps(files)})")
    built = json.dumps((root / "_Player/library.js").read_text("utf-8"))
    want = page.js(f"(() => {{ const w = {{}}; new Function('window', {built})(w); return w.LIBRARY.albums }})()")
    for album in (*albums, *want):
        album.pop("m", None)
        for s in album["s"]:
            s.pop("m", None)
    assert albums == want
    assert sorted(s["t"] for a in albums for s in a["s"]) == ["Bad", "Hidden", "Ponni", "Ponni"]
    assert sorted(lyrics.values()) == ["la", "la", "la"]
