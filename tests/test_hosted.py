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

    def start(token="", root=music, handler=lambda h: h):
        srv = serve.make_server(root, port=0, web_dir=web, token=token, cache_dir=tmp_path / "cache", cache_mb=200)
        srv.RequestHandlerClass = handler(srv.RequestHandlerClass)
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


STORED = """(async (store, key) => { const db = await new Promise(r => { const q = indexedDB.open('hdoffline'); q.onsuccess = () => r(q.result) });
    const v = await new Promise(r => { const o = db.transaction(store).objectStore(store), q = key ? o.get(key) : o.getAllKeys(); q.onsuccess = () => r(q.result) }); db.close(); return v })"""


def test_a_download_that_is_cut_short(page):
    """The page closes while the third song is on its way. The first two are there the next time, with their words."""
    page.js("""{ const get = window.fetch; let n = 0; window.fetch = (u, o) => /\\.(flac|m4a)/.test(u?.url || u) && ++n > 2 ? new Promise(() => {}) : get(u, o) }
        HD.store.change('settings', s => ({...s, offlineFmt: 'orig'}), {}); HD.offline.download(HD.albums[0].s, 'Aasai'); 1""")
    page.wait("HD.offline.count() === 2")
    words = page.js(f"(async () => {{ for (let n = 0; n < 100; n++) {{ if (await {STORED}('meta', 'lyrics')) return true; await new Promise(r => setTimeout(r, 50)) }} return false }})()")
    size = page.js("HD.offline.totalBytes()")
    page.reload()
    page.wait("HD.songs?.length === 5 && HD.offline.ready")
    assert page.js("[HD.offline.count(), HD.offline.totalBytes()]") == [2, size]
    assert words
    page.js("HD.connectOffline()")
    page.wait("HD.source.kind === 'offline' && HD.songs.length === 2")
    assert page.js("(async () => { const l = await HD.source.loadLyrics(); return HD.songs.map(s => l[s.i]).sort() })()") == ["Words of Two", "Words of \u0b95\u0bbe\u0ba4\u0bb2\u0bcd"]
    page.js(SAID + "; HD.connectServer(location.origin + '/')")
    page.wait("HD.source.kind === 'http' && HD.songs.length === 5")
    page.js("HD.offline.download(HD.albums[0].s, 'Aasai'); 1")
    page.wait("said.some(t => t.startsWith('Downloaded 3 songs'))", 30)  # only what was missing
    assert page.errors == []


def test_downloads_that_were_forgotten(page):
    """Oli once noted what it had only when the whole download was done. Songs from then are found again, and can be removed."""
    page.js("HD.store.change('settings', s => ({...s, offlineFmt: 'orig'}), {}); HD.offline.download(HD.albums[0].s.slice(0, 2), 'Aasai')")
    page.wait("said.some(t => t.startsWith('Downloaded 2 songs'))", 30)
    had = page.js("[HD.offline.ids().sort(), HD.offline.totalBytes()]")
    page.js("""new Promise(r => { const q = indexedDB.open('hdoffline'); q.onsuccess = () => { const t = q.result.transaction('meta', 'readwrite');
        t.objectStore('meta').delete('index'); t.oncomplete = () => { q.result.close(); r(1) } } })""")
    page.reload()
    page.wait("HD.songs?.length === 5 && HD.offline.ready")
    assert page.js("[HD.offline.ids().sort(), HD.offline.totalBytes()]") == had
    assert sorted(page.js(f"(async () => Object.keys(await {STORED}('meta', 'index')))()")) == had[0]
    page.js("HD.settings('data'); HD.offline.paint()")
    assert "Clear downloads" in page.text("#offbox button")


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
    page.wait("HD.songs?.length === 2 && HD.source.kind === 'offline'")  # by itself, although the computer has a network
    assert "gives no answer" in page.text("#srvaway span")[0]
    song(page, "Two")
    page.wait(PLAYS)
    # Oli says when it is back
    server = subprocess.Popen([sys.executable, serve.__file__, str(music), "--host", "127.0.0.1", "--port", str(port), "--web-dir", str(web),
                               "--cache-dir", str(tmp_path / "cache")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        page.wait("(HD.askServer?.(), document.querySelector('#srvaway span')?.textContent === 'The server is back.')")
        page.js("HD.audio.pause(); [...document.querySelectorAll('#srvaway button')].find(b => b.textContent === 'Open the library').click()")
        page.wait("window.HD?.songs?.length === 5 && HD.source.kind === 'http'")
    finally:
        server.kill()
        server.wait()
    # without downloads the first screen says what is wrong
    page.js("new Promise(r => { const q = indexedDB.deleteDatabase('hdoffline'); q.onsuccess = q.onerror = q.onblocked = r }); 1")
    page.reload()
    page.wait("document.querySelector('#cstatus')?.textContent.startsWith('No answer from the server of this page')")
    assert page.text("#cstatus button") == ["Try again"]


def test_a_server_that_says_nothing(web, tmp_path, open_page):
    """It takes the connection and never answers. The page then comes from the copy, after a moment."""
    import http.server
    import threading
    stuck = threading.Event()

    class Web(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if stuck.is_set():
                time.sleep(20)
            super().do_GET()

        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def log_message(self, *_):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a: Web(*a, directory=str(web)))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        page = open_page(f"http://127.0.0.1:{srv.server_address[1]}/")
        page.wait("!!navigator.serviceWorker.controller")
        page.reload()
        page.wait("caches.match('./index.html').then(r => !!r)")
        stuck.set()
        began = time.time()
        page.reload()
        page.wait("!!document.querySelector('.connect')")
        assert 2 < time.time() - began < 9
    finally:
        srv.shutdown()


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


def test_guess_a_song_that_is_converted(page):
    """Its length isn't known, and it starts a third in all the same."""
    page.js("const real = Audio; window.Audio = function (...a) { return window.guessed = new real(...a) }; HD.game(); window.Audio = real")
    for _ in range(300):
        if page.js("guessed.what.t") == "Four":
            break
        page.js("[...document.querySelectorAll('#game .row button')].find(b => b.textContent === 'Another one').click()")
    assert page.js("guessed.what.t") == "Four"
    page.js("document.querySelector('#game .go').click()")
    page.wait("document.querySelector('#game .go').textContent === 'Listen\u2026' && guessed.currentTime > 38.9")
    assert page.errors == []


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


def test_the_sign_of_the_equaliser_tells_that_it_is_on(phone):
    page, sign = phone, "document.querySelector('.macts [aria-label^=Equaliser]')"
    for on in (True, False):
        page.js(f"document.querySelector('#msheet').close(); HD.setEq({{on: {str(on).lower()}}}); document.querySelector('#now b').click()")
        page.wait("document.querySelector('#msheet').open")
        assert page.js(f"[{sign}.classList.contains('dot'), {sign}.getAttribute('aria-label').startsWith('Equaliser: on')]") == [on, on]


def test_the_equaliser_inside_now_playing(phone):
    """What is set there is heard and seen at once. Files are for the panel, which has more room."""
    page, sign = phone, "document.querySelector('.macts [aria-label^=Equaliser]')"
    page.js("HD.setEq({on: false}); document.querySelector('#now b').click()")
    page.wait("document.querySelector('#msheet').open")
    page.js(f"{sign}.click()")
    page.wait("document.querySelectorAll('.mpage #bands input').length >= 10")
    seen = "[...document.querySelectorAll('#eq .row .btn')].filter(b => b.checkVisibility()).map(b => b.textContent)"
    assert page.js(seen) == [] and page.js("[...document.querySelectorAll('.mpage #eq select')].filter(e => e.checkVisibility()).length") == 1
    page.js("document.querySelector('.mpage > .pane .tools .btn').click()")
    assert page.js(f"[HD.eq.on, {sign}.classList.contains('dot'), {sign}.getAttribute('aria-expanded')]") == [True, True, "true"]
    page.tap(".mpage > .pane .more")  # the number of bands is in the menu here as well
    page.choose("10 bands")
    assert page.js("[HD.eq.bands.length, document.querySelector('#msheet').open]") == [10, True]
    page.js("window.slider = document.querySelector('.mpage #bands input')")
    page.set(".mpage #bands input", 6)
    page.js("HD.toggle()")
    page.wait("document.querySelector('.mctl .mpp').getAttribute('aria-label') === 'Play'")
    assert page.js("[HD.eq.bands[0], slider.isConnected]") == [6, True]  # it is not drawn anew under the finger
    page.js("document.querySelector('#msheet').close(); HD.ui.show('eq')")
    page.wait("!!document.querySelector('#ws #eq')")
    assert page.js(seen)[:2] == ["Save as…", "Find…"] and page.errors == []


def test_the_download_is_seen_in_now_playing(phone):
    """Its progress used to be behind the window only."""
    page, sign = phone, "document.querySelector('.macts button:last-child')"
    page.js("""window.held = []; { const real = fetch; let n = 0; window.fetch = (u, ...a) => /fmt=|\\.(flac|m4a)/i.test(u) && n++ >= 2 ? new Promise(r => held.push(r)).then(() => real(u, ...a)) : real(u, ...a) }
        window.freed = () => { for (const r of held.splice(0)) r() }; HD.store.change('settings', s => ({...s, offlineFmt: 'orig'}), {}); document.querySelector('#now b').click()""")
    page.wait("document.querySelector('#msheet').open")
    n = page.js("HD.state.queue[HD.state.pos].al.s.length")
    assert page.js(f"{sign}.getAttribute('aria-label')") == "Download album"
    page.js(f"{sign}.click()")
    page.wait(f"{sign}.getAttribute('aria-label') === 'Downloading: 2 of {n}'")
    assert page.js(f"[{sign}.classList.contains('going'), +{sign}.style.getPropertyValue('--done')]") == [True, 200 / n]
    page.js(f"{sign}.click()")
    page.choose("Cancel the download")
    page.js("freed()")
    page.wait(f"{sign}.getAttribute('aria-label') === 'Download album' && !{sign}.classList.contains('going')")
    page.js(f"{sign}.click(); window.pump = setInterval(freed, 50)")
    page.wait(f"{sign}.getAttribute('aria-label') === 'Downloaded'", 30)
    assert page.js(f"[{sign}.getAttribute('aria-pressed'), {sign}.classList.contains('going')]") == ["true", False] and page.errors == []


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


# ---- over a slow line ----

@pytest.fixture(scope="module")
def heavy(tmp_path_factory):
    """Four songs of 90 seconds and 9 MB, which is as much as music has."""
    root = tmp_path_factory.mktemp("heavy") / "music"
    (root / "Dude").mkdir(parents=True)
    jobs = [subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anoisesrc=color=brown:duration=90:sample_rate=44100:seed={n}:amplitude=.5", "-ac", "2",
                              "-sample_fmt", "s16", "-metadata", f"TITLE=Song {n}", "-metadata", "ALBUM=Dude", "-metadata", f"TRACK={n}", str(root / f"Dude/0{n}.flac")]) for n in range(1, 5)]
    assert [j.wait() for j in jobs] == [0] * 4
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=800x800", "-frames:v", "1", str(root / "Dude/cover.jpg")], check=True)
    build_player.build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def line(heavy, server, open_page):
    """The page over a line of 3 MB a second, and what it asked for: [time, file, range]."""
    asked, lock, free = [], threading.Lock(), [0.]

    class Line:
        def __init__(self, out):
            self.out = out

        def write(self, data):
            for i in range(0, len(data), 16384):
                with lock:
                    free[0] = max(time.time(), free[0]) + len(data[i:i + 16384]) / 3e6
                    wait = free[0] - time.time()
                time.sleep(max(0, wait))
                self.out.write(data[i:i + 16384])
            return len(data)

        def __getattr__(self, name):
            return getattr(self.out, name)

    def slowed(handler):
        class Slowed(handler):
            def setup(self):
                super().setup()
                self.wfile = Line(self.wfile)

            def do_GET(self):
                if not self.path.startswith("/api/"):  # what is asked about a song is not the song
                    asked.append([time.time(), self.path.split("?")[0].rsplit("/", 1)[-1], self.headers.get("Range")])
                super().do_GET()
        return Slowed
    page = open_page(server(root=heavy, handler=slowed))
    page.wait("HD.songs?.length === 4")
    page.tab("Now playing")
    return page, asked


NEXT = "document.querySelector('#next').click()"


def test_the_song_that_plays_comes_first(line):
    page, asked = line
    del asked[:]
    page.js("HD.play(HD.songs, 0)")
    page.wait(PLAYS)
    begun = time.time()
    assert not [a for a in asked if a[1] == "02.flac"]
    assert sum(int(a[2].split("-")[1] or 0) for a in asked if a[1] == "01.flac") < 1e6  # besides the song itself, a little to find its silence
    page.wait("HD.audio.currentTime > 5.5")
    page.wait("HD.players.some(a => a !== HD.audio && a.readyState > 2)")  # and then the next one is ready
    assert min(a[0] for a in asked if a[1] == "02.flac") - begun > 4
    page.js(NEXT)
    page.wait("HD.state.pos === 1 && !HD.audio.paused && HD.audio.currentTime > 0", 1)
    assert [a[1] for a in asked].count("cover.jpg") == 1 and page.errors == []


def test_a_song_that_was_left_is_not_loaded_on(line):
    """Its loudness is measured from the whole file, and that ends with it."""
    page, asked = line
    page.js("HD.play(HD.songs, 0)")
    pieces = lambda: [a for a in asked if a[1] == "01.flac" and a[2] and a[2].endswith("-2097151")]  # noqa: E731
    end = time.time() + 20
    while not pieces() and time.time() < end:
        time.sleep(.02)
    assert pieces()
    page.js(NEXT)
    page.wait("HD.state.pos === 1 && " + PLAYS)
    left = time.time()
    time.sleep(2.5)
    assert not [a for a in asked if a[1] == "01.flac" and a[0] > left] and page.js("HD.players.filter(a => a.src.includes('01.flac')).length") == 0
    assert page.errors == []


def test_measured_in_pieces(line):
    """And it comes to the same."""
    page, asked = line
    page.js("HD.play(HD.songs, 2)")
    page.wait("HD.whole.of(HD.songs[2])?.tp !== undefined", 40)
    assert len([a for a in asked if a[1] == "03.flac" and a[2] and not a[2].endswith("-")]) >= 5
    whole = page.js("(async () => { const c = new OfflineAudioContext(1, 1, 44100), b = await c.decodeAudioData(await (await fetch('Dude/03.flac')).arrayBuffer());"
                    "let top = 0; for (const v of b.getChannelData(0)) top = Math.max(top, Math.abs(v)); return [b.duration, 20 * Math.log10(top)] })()")
    assert whole[0] == pytest.approx(90, abs=.1) and page.js("HD.whole.of(HD.songs[2]).tp") >= whole[1] - .1


# ---- a song without a length, and an address that isn't secure ----

def test_a_length_that_nobody_knows(page):
    """As in a library that was built before Oli could read .m4a files."""
    page.js("""window.seen = new Set(); new MutationObserver(() => seen.add(document.querySelector('#t1').textContent)).observe(document.querySelector('#t1'), {childList: true, characterData: true, subtree: true});
        HD.store.change('settings', s => ({...s, quality: 'opus-96'}), {}); HD.songs.find(s => s.t === 'Four').d = 0""")
    song(page, "Four")
    page.wait(PLAYS)
    page.set("#seek", 500)
    time.sleep(1)
    page.wait(PLAYS)
    assert not [t for t in page.js("[...seen]") if "N" in t] and page.errors == []


@pytest.fixture
def plain(server, open_page):
    page = open_page(server().replace("127.0.0.1", "oli.test"))
    page.wait("HD.songs?.length === 5")
    page.js(SAID)
    return page


def test_an_address_that_is_not_secure(plain):
    """As from another computer. What the browser keeps for https is not offered, and Oli says why."""
    page = plain
    assert page.js("isSecureContext") is False
    page.js("HD.ui.show('songs')")
    row = "[...document.querySelectorAll('.tr')].find(r => r.textContent.includes('Two')).dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: 200}))"
    page.js(row)
    assert "Play next" in " ".join(page.menu()) and "ownload" not in " ".join(page.menu())
    page.js("HD.offline.download(HD.songs.slice(0, 1))")
    assert page.js("said.splice(0)") == ["Downloads need a secure address (https). From this one, Oli can\u2019t open without its server."]
    page.js("HD.settings('data')")
    assert "secure address" in page.text("#offbox")[0]
    song(page, "Two")
    page.wait(PLAYS)
    page.tab("Sound")
    page.set(".pane[data-k=spectrum] select", "live")
    page.wait("said.length")
    assert page.js("said") == ["The live view needs a secure address (https), so here are the bars."] and page.errors == []


def test_downloads_are_offered_where_they_work(page):
    page.js("HD.ui.show('songs')")
    page.js("document.querySelector('.tr').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: 200}))")
    assert "Download for offline" in page.menu()
