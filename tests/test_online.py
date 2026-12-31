"""Tests for Oli's online capabilities: 18-band EQ presets, static PWA build, and serve.py companion proxy."""
import contextlib
import errno
import gzip
import http.client
import io
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from PIL import Image

import build_player
import build_web
import eq_presets
import info
import serve


def test_parse_feq_and_dedup(tmp_path):
    (tmp_path / "Car Stereo.feq").write_text("\n".join(["20", "-20"] + ["1.5"] * 16), "utf-8")
    (tmp_path / "car_stereo.feq").write_text("\n".join(["20", "-20"] + ["1.5"] * 16), "utf-8")
    (tmp_path / "Flat.feq").write_text("\n".join(["0"] * 18), "utf-8")
    (tmp_path / "EQ Paty.feq").write_text("\n".join(["3"] * 18), "utf-8")
    (tmp_path / "broken.feq").write_text("1\n2\n3\n", "utf-8")

    presets, cats = eq_presets.load_directory(tmp_path)
    assert "Car Stereo" in presets and "car_stereo" not in presets
    assert presets["Car Stereo"][:3] == [15, -15, 1.5]
    assert "Flat" not in presets
    assert "Party" in presets and cats["Party"] == "Genres"
    assert "broken" not in presets


def test_info_accepts_18_band_presets(tmp_path):
    file = tmp_path / "presets.json"
    file.write_text(json.dumps({"18B": [1] * 18, "Bad17": [1] * 17}), "utf-8")
    good, bad = info.presets(file)
    assert good == {"18B": [1] * 18} and bad == ["Bad17"]


def test_bundled_eq_presets_pack():
    pack = Path(__file__).resolve().parent.parent / "presets" / "eq-presets.json"
    data = json.loads(pack.read_text("utf-8"))
    assert len(data["bands"]) == 18
    assert len(data["presets"]) >= 90
    assert all(len(v) == 18 and all(-15 <= x <= 15 for x in v) for v in data["presets"].values())


def test_build_web_bundle(tmp_path):
    out = tmp_path / "dist"
    res = build_web.build_web(out)
    assert res["presets"] >= 90 and res["icons"] is True
    html = (out / "index.html").read_text("utf-8")
    assert 'rel="manifest"' in html
    assert '<script src="_Player/library.js">' not in html
    for rel in ("manifest.webmanifest", "sw.js", "presets-pack.json", "_headers", ".nojekyll",
                "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png"):
        assert (out / rel).exists(), f"missing {rel}"
    manifest = json.loads((out / "manifest.webmanifest").read_text("utf-8"))
    assert manifest["display"] == "standalone"
    assert manifest["theme_color"] == manifest["background_color"] == "#090e12"  # Android paints the bar below an installed app with it
    # the menu of the icon on the taskbar, which reaches the window that is open
    assert manifest["launch_handler"]["client_mode"][0] == "focus-existing"
    assert [(s["name"], s["url"]) for s in manifest["shortcuts"]] == [("Previous", "./?do=prev"), ("Play or pause", "./?do=play"), ("Next", "./?do=next"),
                                                                     ("Shuffle everything", "./?do=shuffle"), ("Search", "./?do=search")]
    for icon in (s["icons"][0] for s in manifest["shortcuts"]):
        with Image.open(out / icon["src"]) as im:
            assert f"{im.width}x{im.height}" == icon["sizes"] and im.getbbox()


@pytest.fixture
def running_server(make_flac, tmp_path):
    music = tmp_path / "music"
    make_flac(music / "Album" / "01 - Tone.flac", freq=440, seconds=2, ALBUM="Test Album", TITLE="Tone", ARTIST="Singer")
    # Also create an ALAC .m4a file to verify ALAC transcoding
    alac = music / "Album" / "02 - Alac.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=520:duration=2:sample_rate=44100",
                    "-c:a", "alac", str(alac)], check=True)
    build_player.build(music, progress=lambda *_: None)
    web = tmp_path / "web"
    build_web.build_web(web)
    os.environ["OLI_SERVE_QUIET"] = "1"
    srv = serve.make_server(music, host="127.0.0.1", port=0, web_dir=web, token="secret123",
                            cache_dir=tmp_path / "cache", cache_mb=50)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{port}", music
    finally:
        srv.shutdown()
        srv.server_close()


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    return urllib.request.urlopen(req, timeout=15)


def test_serve_auth_cors_and_range(running_server):
    base, music = running_server
    # Public app shell loads without token
    with _get(f"{base}/") as r:
        assert r.status == 200 and b"Oli" in r.read()

    # Protected routes reject missing token
    with pytest.raises(urllib.error.HTTPError) as err:
        _get(f"{base}/api/meta")
    assert err.value.code == 401

    # Bearer token works and exposes CORS headers
    with _get(f"{base}/api/meta", {"Authorization": "Bearer secret123", "Origin": "https://oli.example"}) as r:
        assert r.status == 200
        assert r.headers["Access-Control-Allow-Origin"] == "https://oli.example"
        meta = json.loads(r.read())
        assert meta["transcode"] is True and "opus" in meta["formats"]

    # Range request returns 206 Partial Content with exact bytes
    raw = (music / "Album" / "01 - Tone.flac").read_bytes()
    with _get(f"{base}/Album/01%20-%20Tone.flac?token=secret123", {"Range": "bytes=0-127"}) as r:
        assert r.status == 206
        assert r.headers["Content-Range"] == f"bytes 0-127/{len(raw)}"
        assert r.read() == raw[:128]

    # Traversal attempt is blocked
    with pytest.raises(urllib.error.HTTPError) as err:
        _get(f"{base}/../web/index.html?token=secret123")
    assert err.value.code == 404


def test_serve_transcode_opus_and_alac_with_cache(running_server):
    base, _ = running_server
    # 1. Opus transcoding streams valid OggS bytes and caches them
    opus_url = f"{base}/stream/Album/01%20-%20Tone.flac?format=opus&bitrate=96&token=secret123"
    with _get(opus_url) as r:
        data1 = r.read()
        assert r.status == 200 and r.headers["Content-Type"] == "audio/ogg"
        assert data1.startswith(b"OggS") and len(data1) > 500

    # 2. Second request hits cache and supports Range (206)
    with _get(opus_url, {"Range": "bytes=0-63"}) as r:
        assert r.status == 206 and r.read() == data1[:64]

    # 3. ALAC .m4a -> FLAC transcoding outputs valid fLaC bytes
    alac_url = f"{base}/stream/Album/02%20-%20Alac.m4a?format=flac&token=secret123"
    with _get(alac_url) as r:
        flac_data = r.read()
        assert r.status == 200 and r.headers["Content-Type"] == "audio/flac"
        assert flac_data.startswith(b"fLaC") and len(flac_data) > 1000


def _status(url, headers=None):
    try:
        with _get(url, headers) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def test_nothing_outside_the_public_folders(running_server, tmp_path):
    """Before the token is asked for, only the app itself. With it, only what the player needs."""
    base, music = running_server
    port = int(base.rpartition(":")[2])
    (tmp_path / "secret.txt").write_text("secret")
    for file in ("notes.txt", ".hidden.flac", ".git/x.flac", "_Player/heard.json", "db/tamil-music.db", "Album/cover.jpg"):
        (music / file).parent.mkdir(parents=True, exist_ok=True)
        (music / file).write_bytes(b"x")

    def raw(path):  # as it is, where urllib would tidy it up
        with socket.create_connection(("127.0.0.1", port), 10) as s:
            s.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n".encode())
            return int(s.makefile("rb").readline().split()[1])
    assert raw("/icons/icon-192.png") == 200
    for path in ("/icons/../../secret.txt", "/icons/%2e%2e/%2e%2e/secret.txt", "/icons/..%2f..%2fsecret.txt", "/icons//etc/passwd"):
        assert raw(path) in (401, 404), path
        assert raw(f"{path}?token=secret123") == 404, path
    for path, want in {"_Player/library.js": 200, "_Player/lyrics.js": 200, "Album/cover.jpg": 200, "Album/01%20-%20Tone.flac": 200, "_Player/cache.json": 404,
                       "_Player/heard.json": 404, "_player/cache.json": 404, "Player.html": 404, "notes.txt": 404, ".hidden.flac": 404, ".git/x.flac": 404,
                       "db/tamil-music.db": 404}.items():
        assert _status(f"{base}/{path}?token=secret123") == want, path


@pytest.fixture
def slow(tmp_path, monkeypatch):
    """slow(script) starts a server with a stand-in for ffmpeg. Gives the address of a song, the list of runs and the cache."""
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    running = []

    def start(script, cache_mb=50, jobs=0):
        (tmp_path / "music").mkdir()
        (tmp_path / "music/a.flac").write_bytes(b"x")
        program = tmp_path / "ffmpeg.py"
        program.write_text(f"#!{sys.executable}\nimport sys, time\nopen({str(tmp_path / 'runs')!r}, 'a').write('x')\nout = sys.stdout.buffer\n{script}\n")
        program.chmod(0o755)
        srv = serve.make_server(tmp_path / "music", port=0, cache_dir=tmp_path / "cache", cache_mb=cache_mb, ffmpeg_bin=str(program), jobs=jobs)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}/stream/a.flac?format=opus", tmp_path / "runs", tmp_path / "cache"
    yield start
    for srv in running:
        srv.shutdown()
        srv.server_close()


needs_script = pytest.mark.skipif(sys.platform == "win32", reason="Windows can't run a script as a program")
BIG = "for n in range(300):\n    out.write(bytes([n % 256]) * 100_000)"


@needs_script
def test_a_slow_listener_keeps_nobody_waiting(slow):
    """An <audio> element stops reading when it has enough. Whoever wants the same song meanwhile gets all of it."""
    url, runs, _ = slow(BIG)
    first = _get(url)
    assert first.read(10) == bytes(10)
    start = time.time()
    with _get(url) as r:
        data = r.read()
    assert len(data) == 30_000_000 and time.time() - start < 8
    assert 10 + len(first.read()) == 30_000_000 and runs.read_text() == "x"
    first.close()


@needs_script
def test_only_so_many_songs_are_made_at_once(slow, tmp_path):
    """Several people start different songs. All of them get theirs, one after the other."""
    url, runs, _ = slow(f"""
import os
os.mkdir({str(tmp_path / 'busy')!r})  # there may be only one
out.write(b'a' * 1000); out.flush(); time.sleep(.2)
os.rmdir({str(tmp_path / 'busy')!r})""", jobs=1)
    for name in "bcd":
        (tmp_path / f"music/{name}.flac").write_bytes(b"x")
    got = []
    jobs = [threading.Thread(target=lambda u=url.replace("a.flac", f"{name}.flac"): got.append(_raw(u)[2])) for name in "abcd"]
    [j.start() for j in jobs]
    [j.join() for j in jobs]
    assert got == [b"a" * 1000] * 4 and runs.read_text() == "xxxx"


@needs_script
def test_who_leaves_the_line_keeps_no_place(slow, tmp_path):
    url, runs, cache = slow("while True:\n    out.write(b'a' * 100_000); out.flush(); time.sleep(.01)", jobs=1)
    (tmp_path / "music/b.flac").write_bytes(b"x")
    first = _get(url)
    first.read(10)
    port = int(url.split(":")[2].split("/")[0])
    with socket.create_connection(("127.0.0.1", port)) as s:  # wants another song, and goes
        s.sendall(b"GET /stream/b.flac?format=opus HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        time.sleep(.3)
    assert runs.read_text() == "x"  # it had to wait
    first.close()
    _until(lambda: not list(cache.iterdir()), 10)  # nothing goes on for nobody


@needs_script
def test_the_whole_song(slow):
    url, runs, cache = slow("out.write(b'a' * 1000); out.flush(); time.sleep(.5); out.write(b'b' * 1000)")
    with _get(url + "&whole=1", {"Range": "bytes=1500-"}) as r:
        assert (r.status, r.headers["Content-Range"], r.read()) == (206, "bytes 1500-1999/2000", b"b" * 500)
    _until(lambda: [f.stat().st_size for f in cache.iterdir()] == [2000])
    with _get(url) as r:
        assert (r.headers["Content-Length"], runs.read_text()) == ("2000", "x")


@needs_script
def test_a_listener_who_leaves(slow):
    """Nobody listens any more, so ffmpeg stops, and half a song is not kept."""
    url, runs, cache = slow("while True:\n    out.write(b'a' * 100_000); out.flush(); time.sleep(.01)")
    first, second = _get(url), _get(url)
    first.read(10)
    first.close()
    assert len(second.read(3_000_000)) == 3_000_000  # the other one still gets it
    second.close()
    _until(lambda: not list(cache.iterdir()))
    assert runs.read_text() == "x"


@needs_script
@pytest.mark.parametrize("script,want", [("sys.exit(1)", 500), ("sys.stderr.write('No such codec' * 20_000); sys.exit(1)", 500), ("", 500)])
def test_ffmpeg_fails(slow, script, want):
    url, _, cache = slow(script)
    assert [_status(url), _status(url)] == [want, want]
    _until(lambda: not list(cache.iterdir()))


@needs_script
def test_ffmpeg_fails_in_the_middle(slow):
    """The browser must see that a part is missing, or it would keep half a song."""
    url, _, cache = slow("out.write(b'a' * 100_000); out.flush(); time.sleep(.3); sys.exit(1)")
    with pytest.raises(http.client.IncompleteRead), _get(url) as r:
        r.read()
    assert _status(url + "&whole=1") == 500
    _until(lambda: not list(cache.iterdir()))


@needs_script
def test_without_a_cache(slow):
    url, runs, cache = slow("out.write(b'a' * 1000)", cache_mb=0)
    for _ in range(2):
        with _get(url) as r:
            assert r.read() == b"a" * 1000
    assert runs.read_text() == "xx" and not cache.exists()


def _until(check, seconds=5):
    end = time.time() + seconds
    while not check():
        assert time.time() < end
        time.sleep(.02)


def test_service_worker_never_keeps_a_token(tmp_path):
    source = build_web._sw_source("1")
    asks, keeps = source.index("url.searchParams.has('token')"), source.index("c.put(req")
    assert asks < keeps and r"/\/_Player\/[^/]+\.js$/" in source


@pytest.mark.skipif(sys.platform == "win32", reason="a bash script")
def test_lan_server_builds_the_page_again_when_it_is_older(tmp_path):
    here = Path(__file__).resolve().parent.parent
    shutil.copytree(here, tmp_path / "oli", ignore=shutil.ignore_patterns(".git", "dist", "tests", "__pycache__", ".pytest_cache"))
    oli = tmp_path / "oli"
    (oli / "serve.py").write_text("")
    (tmp_path / "music").mkdir()

    def run():
        done = subprocess.run([oli / "lan-server.sh", tmp_path / "music"], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return "Building Oli" in done.stdout
    assert [run(), run()] == [True, False]
    later = time.time() + 5
    os.utime(oli / "page/2-play.js", (later, later))
    assert run() is True


def test_both_start_scripts_start_the_same_server():
    here = Path(__file__).resolve().parent.parent
    raw = (here / "lan-server.cmd").read_bytes()
    assert raw.isascii() and raw.count(b"\n") == raw.count(b"\r\n")  # else cmd.exe can miss a label
    options = [set(re.findall(r" (--(?:host [\d.]+|rescan \d+|[a-z-]+))", (here / name).read_text("utf-8").split("serve.py", 1)[1]))
               for name in ("lan-server.sh", "lan-server.cmd")]
    assert options[0] - {"--cache-dir"} == options[1] and {"--profiles", "--host 0.0.0.0", "--port", "--web-dir"} <= options[1]


@pytest.mark.skipif(sys.platform != "win32", reason="a batch file")
def test_the_start_script_of_windows(tmp_path):
    here, oli, music = Path(__file__).resolve().parent.parent, tmp_path / "oli (a) & b", tmp_path / "music (x) & y"
    shutil.copytree(here, oli, ignore=shutil.ignore_patterns(".git", "dist", "tests", "__pycache__", ".pytest_cache"))
    (oli / "serve.py").write_text("import sys; print('SERVE', sys.argv[1:])")
    music.mkdir()

    def run(folder):
        return subprocess.run(f'"{oli / "lan-server.cmd"}" "{folder}" 8091', shell=True, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=100)
    for folder in (music, f"{music}\\"):
        done = run(folder)
        assert done.returncode == 0 and "music (x) & y" in done.stdout and "'--port', '8091'" in done.stdout, done.stdout + done.stderr
    assert (oli / "dist/index.html").is_file()
    done = run(tmp_path / "nothing")
    assert done.returncode == 1 and "There is no folder" in done.stdout and "SERVE" not in done.stdout


@pytest.fixture
def installed(running_server, open_page, library):
    """Oli from the server, as an installed app. launch(url) is what the browser does when a shortcut is chosen."""
    base, _ = running_server
    page = open_page(library)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="""Object.defineProperty(window, 'launchQueue', {value: {setConsumer(f) {
        window.launch = to => f({targetURL: new URL(to, location.href).href}); if (location.search.includes('do=')) launch(location.href) }}})""")

    def go(query=""):
        page.js("window.__old = 1")
        page.send("Page.navigate", url=f"{base}/{query}")
        page.wait("!window.__old && document.readyState === 'complete' && !document.querySelector('#boot') && !!window.launch")
        return page
    go.base = base
    return go


SONG = "document.querySelector('#now b')?.textContent"
SOUNDS = "document.body.classList.contains('sounding')"


def test_the_taskbar_menu_controls_the_open_window(installed):
    page = installed(f"?server={installed.base}&token=secret123")
    page.wait("window.HD?.songs?.length === 2")
    page.js("HD.setRepeat('all'); HD.play(HD.songs, 0)")
    page.wait(SOUNDS)
    first = page.js(SONG)
    page.js("launch('./?do=play')")
    page.wait("!" + SOUNDS)
    page.js("launch('./?do=next')")
    page.wait(f"{SONG} !== {json.dumps(first)}")
    page.js("launch('./?do=prev')")
    page.wait(f"{SONG} === {json.dumps(first)}")
    # opening Oli again, or a wish it does not know, changes nothing
    page.js("launch('./'); launch('./?do=constructor'); launch('./?do=nothing')")
    assert page.js(SONG) == first and not page.js(SOUNDS)
    page.js("launch('./?do=play')")
    page.wait(SOUNDS)
    assert page.errors == []


def test_the_taskbar_menu_waits_for_the_library(installed):
    page = installed("?do=play")
    page.wait("document.body.classList.contains('connecting')")
    assert page.js("location.search") == ""  # so that loading the page again does not ask again
    page.js(f"HD.connectServer({json.dumps(installed.base)}, 'secret123')")
    page.wait(SOUNDS)
    assert page.errors == []


def test_a_reload_does_not_repeat_the_taskbar_menu(installed):
    """Browsers hand the last launch to a page that is loaded again. Here that takes long, as on a busy computer."""
    page = installed(f"?server={installed.base}&token=secret123")
    page.wait("window.HD?.songs?.length === 2")
    page.send("Page.addScriptToEvaluateOnNewDocument", source="""{ const from = performance.now(); while (performance.now() - from < 3200); }
        document.addEventListener('DOMContentLoaded', () => launch('./?do=play'))""")
    page.js("window.__old = 1")
    page.send("Page.reload")
    page.wait("!window.__old && window.HD?.songs?.length === 2")
    page.js("new Promise(r => setTimeout(r, 600))")
    assert not page.js(SOUNDS)
    page.js("new Promise(r => setTimeout(r, 2000))")
    page.js("HD.play(HD.songs, 0)")
    page.wait(SOUNDS)
    page.js("launch('./?do=play')")
    page.wait("!" + SOUNDS)


@pytest.mark.parametrize("server", [True, False])
def test_a_link_with_a_server_or_token_still_opens_it(installed, server):
    page = installed()
    page.wait("document.body.classList.contains('connecting')")
    page.js(f"launch('./?{f'server={installed.base}&' if server else ''}token=secret123')")
    page.wait("window.HD?.songs?.length === 2")


def _raw(url, **headers):
    """What is sent, without unpacking."""
    host, _, path = url.removeprefix("http://").partition("/")
    c = http.client.HTTPConnection(host, timeout=10)
    c.request("GET", "/" + path, headers=headers)
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, {k.lower(): v for k, v in r.getheaders()}, data


def test_text_goes_packed(running_server):
    """The lyrics of a big library are 16 MB, and a sixth of that when packed."""
    base, music = running_server
    file, url = music / "_Player/lyrics.js", f"{base}/_Player/lyrics.js?token=secret123"
    text = "window.LYRICS=" + json.dumps({"x": "\u0b95\u0bbe\u0ba4\u0bb2\u0bcd " * 5000}, ensure_ascii=False) + ";"
    file.write_text(text, "utf-8")
    status, head, data = _raw(url, **{"Accept-Encoding": "gzip, deflate, br"})
    assert (status, head["content-encoding"], head["content-length"]) == (200, "gzip", str(len(data)))
    assert gzip.decompress(data).decode("utf-8") == text and len(data) < len(text) / 6 and "Accept-Encoding" in head["vary"]
    assert _raw(url, **{"Accept-Encoding": "gzip", "If-None-Match": head["etag"]})[0] == 304
    for plain in ({}, {"Accept-Encoding": "br"}, {"Accept-Encoding": "gzip;q=0"}):
        _, h, data = _raw(url, **plain)
        assert "content-encoding" not in h and data.decode("utf-8") == text
    status, h, data = _raw(url, **{"Accept-Encoding": "gzip", "Range": "bytes=0-5"})
    assert (status, data, "content-encoding" in h) == (206, b"window", False)
    file.write_text(text.replace("x", "y"), "utf-8")
    os.utime(file, (1, 1))
    assert b'"y"' in gzip.decompress(_raw(url, **{"Accept-Encoding": "gzip"})[2])[:30]
    assert "content-encoding" not in _raw(f"{base}/Album/01%20-%20Tone.flac?token=secret123", **{"Accept-Encoding": "gzip"})[1]


def test_parts_of_a_song_that_has_changed(running_server):
    """A browser that has the first part of a song must not add the rest of another one to it."""
    base, music = running_server
    url = f"{base}/Album/01%20-%20Tone.flac?token=secret123"
    status, head, data = _raw(url)
    assert head["etag"].startswith('"')  # with a weak one, browsers keep no parts
    assert _raw(url, **{"Range": "bytes=10-19", "If-Range": head["etag"]})[::2] == (206, data[10:20])
    os.utime(music / "Album/01 - Tone.flac", (1, 1))
    assert _raw(url, **{"Range": "bytes=10-19", "If-Range": head["etag"]})[::2] == (200, data)


def test_covers_are_kept_until_the_next_build(running_server):
    base, music = running_server
    (music / "Album/cover.jpg").write_bytes(b"x")
    assert "immutable" in _raw(f"{base}/Album/cover.jpg?token=secret123&v=2026")[1]["cache-control"]
    assert _raw(f"{base}/Album/cover.jpg?token=secret123")[1]["cache-control"] == "no-cache"
    assert _raw(f"{base}/Album/01%20-%20Tone.flac?token=secret123&v=2026")[1]["cache-control"] == "no-cache"


@needs_script
def test_asked_again_at_once(slow, monkeypatch):
    """Whoever asks while the finished song is on its way into the cache gets that one, and not another conversion."""
    replace = os.replace
    monkeypatch.setattr(serve.os, "replace", lambda a, b: (time.sleep(.1), replace(a, b)))
    url, runs, _ = slow("out.write(b'a' * 5000)")
    for _ in range(3):
        assert len(_raw(url)[2]) == 5000
    assert runs.read_text() == "x"


@needs_script
@pytest.mark.parametrize("busy", [3, 99])
def test_a_scanner_holds_the_new_file(slow, monkeypatch, capfd, busy):
    """Windows doesn't move a file that another program reads. Oli tries for half a second, and then does without."""
    replace, tried = os.replace, []

    def move(a, b):
        tried.append(a)
        if len(tried) <= busy:
            raise PermissionError("in use")
        replace(a, b)
    monkeypatch.setattr(serve.os, "replace", move)
    url, runs, cache = slow("out.write(b'a' * 5000)")
    assert len(_raw(url)[2]) == 5000
    _until(lambda: len(tried) == min(busy + 1, 10))
    _until(lambda: [f.suffix for f in cache.iterdir()] == ([".ogg"] if busy == 3 else []))
    assert ("Could not keep" in capfd.readouterr().err) is (busy == 99)
    assert len(_raw(url)[2]) == 5000 and runs.read_text() == ("x" if busy == 3 else "xx")


# ---- other websites, when no token is asked for
@pytest.fixture
def open_server(tmp_path, monkeypatch):
    """open_server(**options) starts one without a token. The library is made up, and building() counts the scans."""
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    scans, running = [], []
    monkeypatch.setattr(build_player, "build", lambda *a, **k: scans.append(1) or {"songs": 0, "albums": 0})
    (tmp_path / "m/_Player").mkdir(parents=True)
    (tmp_path / "m/_Player/library.js").write_text("window.LIBRARY={}", "utf-8")

    def start(**options):
        srv = serve.make_server(tmp_path / "m", port=0, cache_dir=tmp_path / "c", **options)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        start.server = srv
        return srv.server_address[1], scans
    yield start
    for srv in running:
        srv.shutdown()
        srv.server_close()


def _owner(server):
    """The key of a device whose user typed the code."""
    return server.people.own(None, server.people.code)[0]


def _ask(port, method, path, origin=None, host=None, key=None, agent=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request(method, path, headers={**({"Origin": origin} if origin else {}), **({"Host": host} if host else {}), **({"X-Oli-Key": key} if key else {}), **({"User-Agent": agent} if agent else {})})
    r = c.getresponse()
    r.read()
    c.close()
    return r.status, r.headers["Access-Control-Allow-Origin"], r


@pytest.mark.parametrize("origin", ["https://evil.example", "null", "http://127.0.0.1.evil.example"])
def test_other_websites_cannot_read_the_library_or_start_a_scan(open_server, origin):
    port, scans = open_server()
    assert _ask(port, "GET", "/_Player/library.js", origin)[1] is None
    assert _ask(port, "POST", "/api/scan", origin)[:2] == (403, None) and scans == []


def test_the_library_is_no_script_for_other_websites(open_server):
    """A page may load a script from anywhere, without asking. This says that it may not be this one."""
    port, _ = open_server()
    assert _ask(port, "GET", "/_Player/library.js")[2].headers["Cross-Origin-Resource-Policy"] == "same-origin"


@pytest.mark.parametrize("origin", ["https://nifraz.github.io", "http://192.168.1.5:8080", "http://localhost:3000"])
def test_oli_itself_can_ask_without_a_token(open_server, origin):
    port, scans = open_server()
    host = "192.168.1.5:8080"
    assert _ask(port, "GET", "/_Player/library.js", origin, host)[:2] == (200, origin)
    key = _owner(open_server.server)
    assert _ask(port, "POST", "/api/scan", origin, host, key)[:2] == (202, origin) and scans == [1]
    assert _ask(port, "POST", "/api/scan", key=key)[0] in (200, 202)  # not from a browser


@pytest.mark.parametrize("options", [{"cors_origin": "*"}, {"cors_origin": "https://my.example"}])
def test_other_addresses_can_be_let_in(open_server, options):
    port, _ = open_server(**options)
    assert _ask(port, "GET", "/_Player/library.js", "https://my.example")[1] == "https://my.example"
    key = _owner(open_server.server)
    assert _ask(port, "POST", "/api/scan", "https://my.example", key=key)[0] == 202
    if options["cors_origin"] != "*":
        assert _ask(port, "POST", "/api/scan", "https://evil.example", key=key)[0] == 403


def test_a_foreign_name_for_this_computer_gets_nothing(open_server):
    """A website can point its own name at this computer. The browser then takes the server for a part of that website."""
    port, scans = open_server()
    for host in ("evil.example", "evil.example:8080", "127.0.0.1.evil.example", "evil-ts.net"):
        assert _ask(port, "GET", "/_Player/library.js", host=host)[0] == 403, host
        assert _ask(port, "POST", "/api/scan", f"http://{host}", host)[0] == 403, host
    assert scans == []
    for host in ("127.0.0.1:8080", "[::1]:8080", "192.168.1.5", "localhost:8080", "my-pc:8080", "My-PC.local", "my-pc.tail1234.ts.net", "nas.lan"):
        assert _ask(port, "GET", "/_Player/library.js", host=host)[0] == 200, host


@pytest.mark.parametrize("options", [{"token": "abc"}, {"cors_origin": "*"}, {"cors_origin": "https://music.example"}])
def test_ones_own_name_can_be_used(open_server, options):
    port, _ = open_server(**options)
    assert _ask(port, "GET", "/_Player/library.js?token=abc", host="music.example")[0] == 200


@pytest.mark.parametrize("token", ["", "abc"])
def test_its_own_page_can_scan_whatever_else_is_let_in(open_server, token):
    port, _ = open_server(cors_origin="https://my.example", token=token)
    for host in ("127.0.0.1:8080", "192.168.1.5:8080"):
        assert _ask(port, "POST", "/api/scan?token=abc", f"http://{host}", host, _owner(open_server.server))[0] in (200, 202), host


def test_one_address_let_in_is_not_every_name(open_server):
    port, scans = open_server(cors_origin="https://my.example")
    assert _ask(port, "GET", "/_Player/library.js", host="evil.example")[0] == 403
    assert _ask(port, "POST", "/api/scan", "http://evil.example", "evil.example")[0] == 403 and scans == []


@pytest.mark.parametrize("path", ["/_Player/library.js", "/long.flac"])
def test_a_browser_that_hangs_up_is_no_error(open_server, tmp_path, monkeypatch, path):
    """Browsers drop connections all the time: at a reload, at a jump in a song. Between two requests, or in the middle of an answer."""
    port, _ = open_server()
    (tmp_path / "m/long.flac").write_bytes(bytes(30_000_000))  # more than fits in the buffers of the connection
    errors, ended = [], threading.Event()
    close = serve.ThreadingHTTPServer.shutdown_request
    monkeypatch.setattr(serve.ThreadingHTTPServer, "handle_error", lambda *_: errors.append(sys.exc_info()[1]))
    monkeypatch.setattr(serve.ThreadingHTTPServer, "shutdown_request", lambda self, request: (close(self, request), ended.set()))
    with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
        s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n".encode())
        assert s.recv(65536).startswith(b"HTTP/1.1 200")
        time.sleep(0.2)  # the server now waits for the next request, or for room to send more
        s.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("hh" if sys.platform == "win32" else "ii", 1, 0))  # reset, not a goodbye
    assert ended.wait(10) and errors == []
    assert _ask(port, "GET", "/_Player/library.js")[0] == 200


@pytest.fixture
def terminal(tmp_path):
    """terminal(*options, **environment) runs serve.py as people do. Gives its port, and a function that stops it and gives what it printed."""
    songs = [{"p": "Tamil/Alai (2003)", "t": "Alai", "y": "2003", "s": [{"f": "01 - One.flac", "t": "One"}, {"f": "02 - Two.flac", "t": "இரண்டு"}]},
             {"p": "Loose", "s": [{"f": "x\x1b[2J.flac"}]}]
    (tmp_path / "m/_Player/covers").mkdir(parents=True)
    (tmp_path / "m/_Player/library.js").write_text(info.handed("LIBRARY", {"v": 1, "albums": songs}), "utf-8")
    (tmp_path / "m/_Player/covers/0.webp").write_bytes(b"x")
    for album in songs[:1]:
        (tmp_path / "m" / album["p"]).mkdir(parents=True)
        for song in album["s"]:
            (tmp_path / "m" / album["p"] / song["f"]).write_bytes(bytes(1000))
    running = []

    def start(*options, **environment):
        env = {k: v for k, v in os.environ.items() if k not in ("OLI_SERVE_QUIET", "OLI_TOKEN")}
        out = (tmp_path / "printed").open("w+b")
        run = subprocess.Popen([sys.executable, serve.__file__, str(tmp_path / "m"), "--port", "0", "--cache-dir", str(tmp_path / "c"),
                                "--web-dir", str(tmp_path / "none"), "--data-dir", str(tmp_path / "data"), *options],
                               stdout=out, stderr=subprocess.STDOUT, env={**env, "PYTHONIOENCODING": "utf-8", **environment})
        running.append((run, out))

        def printed():
            return (tmp_path / "printed").read_bytes().decode(environment.get("PYTHONIOENCODING", "utf-8"))
        _until(lambda: "Ctrl+C" in printed())
        port = int(printed().split("http://127.0.0.1:")[1].split("/")[0])

        def stop():
            time.sleep(0.2)
            run.kill()
            run.wait()
            return printed()
        return port, stop
    yield start
    for run, out in running:
        run.kill()
        run.wait()
        out.close()


ONE, TWO = "/Tamil/Alai%20(2003)/01%20-%20One.flac", "/Tamil/Alai%20(2003)/02%20-%20Two.flac"


def _events(printed):
    """What the server said after its first lines, without the date and the time that each begins with."""
    lines = [line for line in printed.split("Ctrl+C to stop")[1].splitlines() if line.strip()]
    assert all(re.match(r"  \d{4}-\d\d-\d\d \d\d:\d\d  ", line) for line in lines), lines
    return [line.split(None, 2)[2] for line in lines]


def test_the_terminal_says_what_happens(terminal, tmp_path):
    port, stop = terminal()
    for path in ("/api/meta", "/_Player/library.js", "/_Player/covers/0.webp", ONE, TWO, ONE, ONE, "/stream" + TWO + "?format=orig", "/api/meta", "/gone.flac", "/gone.flac"):
        _ask(port, "GET", path)
    _ask(port, "HEAD", "/_Player/library.js")
    printed = stop()
    assert "Oli " + build_player.VERSION in printed and f"{tmp_path / 'm'}  (3 songs, 2 albums)" in printed
    assert [" ".join(e.split()) for e in _events(printed)] == [
        "127.0.0.1 connected", "127.0.0.1 One, Alai (2003)", "127.0.0.1 இரண்டு, Alai (2003)", "127.0.0.1 Not found: /gone.flac"]
    assert "\x1b" not in printed and "HTTP/1.1" not in printed


@pytest.mark.parametrize("agent,device", [
    ("Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36", "Chrome on Android"),
    ("Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/27.0 Chrome/125.0.0.0 Mobile Safari/537.36", "Samsung Internet on Android"),
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1", "Safari on iPhone"),
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/140.0 Mobile/15E148 Safari/604.1", "Chrome on iPhone"),
    ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36 Edg/140.0.0.0", "Edge on Windows"),
    ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Safari/605.1.15", "Safari on Mac"),
    ("Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0", "Firefox on Linux"),
    ("curl/8.5.0", ""), ("\x1b[2JChrome", "Chrome"), ("", ""), (None, "")])
def test_which_device_it_is(agent, device):
    assert serve.device(agent) == device


def test_the_terminal_says_which_device_connects(terminal):
    port, stop = terminal()
    for agent in ("Mozilla/5.0 (Linux; Android 10; K) Chrome/140.0.0.0 Mobile Safari/537.36", "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0") * 2:
        _ask(port, "GET", "/api/meta", agent=agent)
    assert [" ".join(e.split()) for e in _events(stop())] == ["127.0.0.1 connected: Chrome on Android", "127.0.0.1 connected: Firefox on Linux"]


def test_many_wrong_addresses_are_one_line(tmp_path, monkeypatch, capsys):
    """The first is told at once, and what follows soon after it together."""
    monkeypatch.delenv("OLI_SERVE_QUIET", raising=False)
    said = serve.Terminal(tmp_path)
    said.HOLD = .3
    for path in ("a", "b", "b", "c", "d", "e", "a"):
        said.answered("10.0.0.2", "GET", "/" + path, 404, "Not found")
    said.answered("10.0.0.3", "GET", "/b", 404, "Not found")
    lines = lambda: [line.split(None, 3)[2:] for line in printed.splitlines()]  # noqa: E731
    printed = capsys.readouterr().out
    assert lines() == [["10.0.0.2", "Not found: /a"], ["10.0.0.3", "Not found: /b"]]
    def more():
        nonlocal printed
        printed += capsys.readouterr().out
        return len(lines()) > 2
    _until(more)
    assert lines()[2:] == [["10.0.0.2", "Not found: /b, /c, /d and 1 more"]]
    said.answered("10.0.0.2", "GET", "/f", 404, "Not found")  # the next one is told at once again
    said.answered("10.0.0.2", "GET", "/g", 404, "Not found")
    said.close()  # and what waits is not lost when the server stops
    more()
    assert lines()[3:] == [["10.0.0.2", "Not found: /f"], ["10.0.0.2", "Not found: /g"]]


def _broken(open_server, monkeypatch, capfd, error):
    """What is printed when the server meets this error while it waits for a request."""
    monkeypatch.delenv("OLI_SERVE_QUIET", raising=False)
    port, _ = open_server()

    def fails(self):
        raise error
    monkeypatch.setattr(open_server.server.RequestHandlerClass, "handle_one_request", fails)
    for _ in range(2):
        with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
            with contextlib.suppress(ConnectionError):
                s.recv(1)
    time.sleep(.2)
    out, err = capfd.readouterr()
    return [" ".join(line.split()[2:]) for line in out.splitlines()], err


@pytest.mark.parametrize("name", ["EHOSTUNREACH", "ENETUNREACH", "ETIMEDOUT"])
def test_a_device_that_leaves_the_network_is_no_failure(open_server, monkeypatch, capfd, name):
    """A phone goes out of the house while a connection is open. It was a page of Python on the terminal."""
    out, err = _broken(open_server, monkeypatch, capfd, OSError(getattr(errno, name), "No route to host"))
    assert out == ["127.0.0.1 out of reach: No route to host"] and err == ""


def test_a_failure_of_the_server_is_told_in_full(open_server, monkeypatch, capfd):
    out, err = _broken(open_server, monkeypatch, capfd, RuntimeError("a mistake"))
    assert out == ["127.0.0.1 Something went wrong: RuntimeError: a mistake"] * 2 and err.count("Traceback") == 2


def test_a_drive_that_fails_is_one_line(open_server, monkeypatch, capfd):
    out, err = _broken(open_server, monkeypatch, capfd, OSError(errno.EIO, "Input/output error", "/music/a.flac"))
    assert out == ["127.0.0.1 Something went wrong: [Errno 5] Input/output error: '/music/a.flac'"] and err == ""


def test_a_terminal_without_the_letters_of_a_song(terminal):
    port, stop = terminal(PYTHONIOENCODING="cp1252")
    assert _ask(port, "GET", TWO)[0] == 200
    assert "??????, Alai (2003)" in stop()


def test_nobody_else_writes_to_the_terminal(terminal):
    """A path can hold signs that would clear the screen, and a token would be read by whoever sees the log."""
    port, stop = terminal("--token", "abc", "--verbose")
    _ask(port, "GET", "/%1b[2Jgone?token=abc")
    _ask(port, "GET", "/api/meta?token=wrong")
    printed = stop()
    assert "\x1b" not in printed and "token=abc" not in printed and "token=wrong" not in printed
    assert "Not found: /?[2Jgone" in printed and "Invalid or missing token: /api/meta" in printed
    assert '"GET /api/meta?token=... HTTP/1.1" 401' in printed


def test_the_terminal_says_why_a_name_is_refused(terminal):
    port, stop = terminal()
    _ask(port, "GET", "/api/meta", host="music.example")
    assert "--token or --cors-origin" in _events(stop())[0]


def test_the_terminal_tells_of_a_scan(open_server, monkeypatch, capsys):
    monkeypatch.delenv("OLI_SERVE_QUIET")
    port, _ = open_server()
    key = _owner(open_server.server)

    def scan():
        _until(lambda: _ask(port, "POST", "/api/scan", key=key)[0] == 202)
    scan()
    said = []
    _until(lambda: said.append(capsys.readouterr().out) or "0 songs, 0 albums" in "".join(said))

    def broken(*_, **__):
        raise OSError("disk gone")
    monkeypatch.setattr(build_player, "build", broken)
    scan()
    _until(lambda: said.append(capsys.readouterr().out) or "disk gone" in "".join(said))


def test_how_many():
    assert [serve.many(n, "album") for n in (0, 1, 1234)] == ["0 albums", "1 album", "1,234 albums"]


def test_colours_only_in_a_terminal(monkeypatch):
    class Screen(io.StringIO):
        def isatty(self):
            return True
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.setattr(serve, "_windows_colours", lambda: True)
    assert serve.has_colours(Screen()) and not serve.has_colours(io.StringIO())
    monkeypatch.setenv("NO_COLOR", "1")
    assert not serve.has_colours(Screen())


# ---- a server for several people
def _post(port, path, said=None, key=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("POST", path, body=json.dumps(said or {}), headers={"Content-Type": "application/json", **({"X-Oli-Key": key} if key else {}), **(headers or {})})
    r = c.getresponse()
    out = r.status, json.loads(r.read())
    c.close()
    return out


def _json(port, path, key=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("GET", path, headers={"X-Oli-Key": key} if key else {})
    r = c.getresponse()
    out = r.status, json.loads(r.read())
    c.close()
    return out


def test_only_the_owner_starts_a_scan(open_server):
    port, scans = open_server()
    assert _ask(port, "POST", "/api/scan")[0] == 403 and scans == []
    assert _post(port, "/api/people/own", {"code": "WRONG"})[0] == 401
    status, said = _post(port, "/api/people/own", {"code": open_server.server.people.code.lower(), "device": "Desk"})
    assert status == 200 and said["me"] is None
    assert _ask(port, "POST", "/api/scan", key=said["key"])[0] == 202 and scans == [1]
    assert _json(port, "/api/meta")[1]["owner"] is False and _json(port, "/api/meta", said["key"])[1]["owner"] is True


def test_the_plays_from_before_oli_are_the_owners(open_server, tmp_path):
    """Else everyone's Home and year would count what one of them played."""
    port, _ = open_server()
    file = tmp_path / "m/_Player/info.js"
    file.write_text(info.handed("INFO", {"v": 1, "presets": {"Mine": [1] * 10}, "heard": {"song": [1700000000]}, "lost": {"2024": 3}}), "utf-8")
    for path in ("/_Player/info.js", "/_Player//info.js", "/./_Player/info.js", "/_Player/info.js?v=1"):
        status, headers, body = _raw(f"http://127.0.0.1:{port}{path}")
        if status == 200:
            assert b"heard" not in body and b"1700000000" not in body and b"Mine" in body
            assert headers["cross-origin-resource-policy"] == "same-origin"
    status, headers, body = _raw(f"http://127.0.0.1:{port}/_Player/info.js", Range="bytes=0-9999")
    assert b"heard" not in body
    packed = _raw(f"http://127.0.0.1:{port}/_Player/info.js", **{"Accept-Encoding": "gzip"})
    assert b"heard" not in gzip.decompress(packed[2])
    assert _raw(f"http://127.0.0.1:{port}/_Player/info.js", **{"If-None-Match": packed[1]["etag"]})[0] == 304
    assert _ask(port, "HEAD", "/_Player/info.js")[0] == 200
    assert _ask(port, "GET", "/api/heard")[0] == 403
    assert _json(port, "/api/heard", _owner(open_server.server)) == (200, {"heard": {"song": [1700000000]}, "lost": {"2024": 3}})
    file.write_text(info.handed("INFO", {"v": 1, "presets": {}}), "utf-8")
    assert _raw(f"http://127.0.0.1:{port}/_Player/info.js")[2] == file.read_bytes()


def test_profiles_are_off_unless_asked_for(open_server):
    port, _ = open_server()
    meta = _json(port, "/api/meta")[1]
    assert meta["profiles"] is False and meta["me"] is None
    assert _json(port, "/api/people")[0] == 404 and _post(port, "/api/people/add", {"name": "Anna"})[0] == 404


def test_a_profile_over_the_network(open_server):
    port, _ = open_server(profiles=True)
    status, anna = _post(port, "/api/people/add", {"name": "Anna", "pin": "1234", "device": "Phone"})
    assert status == 200 and _json(port, "/api/people")[1]["people"] == [anna["me"]]
    assert _json(port, "/api/meta", anna["key"])[1]["me"]["name"] == "Anna"
    assert _post(port, "/api/people/enter", {"id": anna["me"]["id"], "pin": "4321"})[0] == 401
    desk = _post(port, "/api/people/enter", {"id": anna["me"]["id"], "pin": "1234", "device": "Desk"})[1]["key"]
    assert _post(port, "/api/people/sync", {"since": 0, "changes": [["fav", "\u0b95", 1, 5]]}, anna["key"])[1]["done"]
    assert _post(port, "/api/people/sync", {"since": 0, "changes": []}, desk)[1]["changes"] == [["fav", "\u0b95", 1, 5]]
    assert [d["label"] for d in _post(port, "/api/people/me", {}, desk)[1]["devices"]] == ["Desk", "Phone"]
    assert _post(port, "/api/people/me", {"name": "Annie"}, desk)[1]["me"]["name"] == "Annie"
    assert _post(port, "/api/people/leave", {}, desk)[0] == 200
    assert _post(port, "/api/people/sync", {"since": 0, "changes": []}, desk)[0] == 403
    assert _post(port, "/api/people/sync", {"since": 0, "changes": []})[0] == 403
    assert _post(port, "/api/people/nonsense", {}, anna["key"])[0] == 404


def test_a_key_in_an_address_opens_nothing(open_server):
    """It would be in the history of the browser and in the log of a proxy."""
    port, _ = open_server(profiles=True)
    key = _post(port, "/api/people/add", {"name": "Anna"})[1]["key"]
    assert _post(port, f"/api/people/me?key={key}&X-Oli-Key={key}")[0] == 403


def test_other_websites_do_not_reach_the_profiles(open_server):
    port, _ = open_server(profiles=True)
    assert _post(port, "/api/people/add", {"name": "Evil"}, headers={"Origin": "https://evil.example"})[0] == 403
    assert _ask(port, "GET", "/api/people", "https://evil.example")[1] is None
    assert _json(port, "/api/people")[1]["people"] == []


def test_with_a_token_the_profiles_need_it_too(open_server):
    port, _ = open_server(profiles=True, token="abc")
    assert _post(port, "/api/people/add", {"name": "Anna"})[0] == 401
    assert _json(port, "/api/people")[0] == 401
    assert _post(port, "/api/people/add?token=abc", {"name": "Anna"})[0] == 200


@pytest.mark.parametrize("body,length,want", [(b"{", None, 400), (b"[]", None, 400), (b"[" * 9000, None, 400), (b"{}", "x", 400), (b"{}", "-5", 400), (b"", "999999999", 413)])
def test_what_nobody_can_read(open_server, body, length, want):
    port, _ = open_server(profiles=True)
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.putrequest("POST", "/api/people/add")
    c.putheader("Content-Length", length or str(len(body)))
    c.endheaders(body)
    assert c.getresponse().status == want
    c.close()


def test_a_page_can_ask_from_another_address(open_server):
    port, _ = open_server(profiles=True)
    assert "X-Oli-Key" in _ask(port, "OPTIONS", "/api/people/add", "https://nifraz.github.io")[2].headers["Access-Control-Allow-Headers"]


def test_the_library_is_the_same_until_a_song_changes(open_server, tmp_path):
    port, _ = open_server()
    file, ids_ = tmp_path / "m/_Player/library.js", []
    for built, title in (("2026-01-01T10:00:00", "One"), ("2026-01-02T10:00:00", "One"), ("2026-01-03T10:00:00", "Two and more")):
        file.write_text(info.handed("LIBRARY", {"v": 1, "built": built, "albums": [{"t": title}]}), "utf-8")
        os.utime(file, ns=(len(ids_) * 10**9, len(ids_) * 10**9))
        ids_.append(_json(port, "/api/meta")[1]["library"])
    assert ids_[0] == ids_[1] != ids_[2]


def test_it_looks_for_new_songs_by_itself(make_flac, tmp_path, monkeypatch):
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    music = tmp_path / "music"
    make_flac(music / "A/1.flac", TITLE="One")
    build_player.build(music, progress=lambda *_: None)
    built, build = [], build_player.build
    monkeypatch.setattr(build_player, "build", lambda *a, **k: built.append(1) or build(*a, **k))
    srv = serve.make_server(music, port=0, cache_dir=tmp_path / "c", rescan=.005)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        before = _json(srv.server_address[1], "/api/meta")[1]["library"]
        time.sleep(1)
        assert built == []  # nothing is new
        make_flac(tmp_path / "2.flac", TITLE="Two", freq=600).rename(music / "A/2.flac")  # whole at once
        _until(lambda: _json(srv.server_address[1], "/api/meta")[1]["library"] != before, 15)
        count = len(built)
        time.sleep(1)
        assert len(built) == count
    finally:
        srv.shutdown()
        srv.server_close()


def test_profiles_from_the_command_line(terminal, tmp_path):
    port, stop = terminal("--profiles", "--data-dir", str(tmp_path / "data"))
    key = _post(port, "/api/people/add", {"name": "Anna"})[1]["key"]
    _ask(port, "GET", ONE)
    printed = stop()
    assert "Profiles  on" in printed and "Alai (2003)" not in printed.split("Ctrl+C to stop")[1]  # who listens to what is their own affair
    code = printed.split("Owner     ")[1].split()[0]
    port, stop = terminal("--profiles", "--data-dir", str(tmp_path / "data"), "--show-songs")
    assert _json(port, "/api/meta", key)[1]["me"]["name"] == "Anna"
    assert _post(port, "/api/people/own", {"code": code}, key)[0] == 401  # a new one at each start
    _ask(port, "GET", ONE)
    assert "One, Alai (2003)" in stop()
