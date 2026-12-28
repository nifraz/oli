"""The first screen of the hosted Oli: one button for the music folder, a server below it, and why nothing plays when nothing can."""
import contextlib
import functools
import http.server
import json
import threading

import pytest

from browser import made_up
from test_hosted import web  # noqa: F401
from test_phone import SEEN, albums

BUTTONS = "[...document.querySelectorAll('.connect button')].filter(b => b.checkVisibility()).map(b => b.textContent)"
STATUS = "document.querySelector('#cstatus').textContent"
# folders that seem to come from the computer: {path: bytes}
PICK = """(files => { window.showDirectoryPicker = async () => { const root = await navigator.storage.getDirectory(); for await (const n of root.keys()) await root.removeEntry(n, {recursive: true});
    const top = await root.getDirectoryHandle('Music', {create: true}); for (const [p, b64] of Object.entries(files)) { const parts = p.split('/'), name = parts.pop(); let d = top; for (const x of parts) d = await d.getDirectoryHandle(x, {create: true});
      const w = await (await d.getFileHandle(name, {create: true})).createWritable(); await w.write(Uint8Array.from(atob(b64), c => c.charCodeAt(0))); await w.close() } return top } })(%s); 1"""


@pytest.fixture
def first(web, open_page):  # noqa: F811
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=web))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    page = open_page(f"http://127.0.0.1:{srv.server_address[1]}/")
    page.wait("!!document.querySelector('.connect h1')")
    yield page
    srv.shutdown()
    srv.server_close()


def folder(page, *files, song=None):
    import base64
    data = base64.b64encode(song.read_bytes() if song else b"no song").decode()
    page.js(PICK % json.dumps({f: data for f in files}))
    page.js("[...document.querySelectorAll('.connect .btn')].find(b => b.textContent.startsWith('Choose')).click(); 1")


def test_one_button_for_the_music(first):
    assert first.text(".connect .btn.go") == ["Choose your music folder"] and first.js(BUTTONS)[0] == "Choose your music folder"
    assert not first.js(f"{SEEN}('.connect form')")
    top, server = first.js("['.connect .btn.go', '.connect details summary'].map(s => document.querySelector(s).getBoundingClientRect().top)")
    assert top < server and "server" in first.text(".connect details summary")[0]


def test_the_server_is_below(first):
    first.click(".connect details summary")
    assert first.js(f"{SEEN}('.connect form input[type=url]')") and "Connect" in first.js(BUTTONS)
    first.set(".connect form input[type=url]", "http://127.0.0.1:1")
    first.js("document.querySelector('.connect form').requestSubmit(); 1")
    first.wait(f"!/^(|Connecting…)$/.test({STATUS})")
    assert first.js(f"{SEEN}('.connect form')")


def test_songs_that_play(first, make_flac, tmp_path):
    song = make_flac(tmp_path / "a.flac", TITLE="One")
    folder(first, "Album/1.flac", "Album/2.wma", "Album/3.WMA", "Album/list.txt", song=song)
    first.wait("HD.songs?.length === 1")
    assert first.js("document.querySelector('#msg').textContent").startswith("Opened Music (1 song). 2 WMA files were left out: Oli plays FLAC, M4A, MP3, AAC, WAV, Ogg and Opus.")


@pytest.mark.parametrize("files, why", [
    (["1.wma", "a/2.wma", "a/b/3.WMA", "x.jpg"], "Oli can\u2019t play the songs in \u201cMusic\u201d. It plays FLAC, M4A, MP3, AAC, WAV, Ogg and Opus, and this folder has 3 WMA files."),
    (["1.wma", "2.aiff", "3.aiff", "4.ape"], "Oli can\u2019t play the songs in \u201cMusic\u201d. It plays FLAC, M4A, MP3, AAC, WAV, Ogg and Opus, and this folder has 2 AIFF, 1 APE and 1 WMA files."),
    (["notes.txt"], "There are no songs in \u201cMusic\u201d. Choose the folder that has your music. Oli plays FLAC, M4A, MP3, AAC, WAV, Ogg and Opus."),
    ([], "There are no songs in \u201cMusic\u201d. Choose the folder that has your music. Oli plays FLAC, M4A, MP3, AAC, WAV, Ogg and Opus.")])
def test_why_nothing_can_be_played(first, files, why):
    folder(first, *files)
    first.wait(f"{STATUS} && !/…$/.test({STATUS})")
    assert first.js(STATUS) == why and first.js("document.body.classList.contains('connecting')")
    assert first.js(BUTTONS)[0] == "Choose your music folder" and first.errors == []  # to try another one
    assert first.js("document.querySelector('#cstatus').getAttribute('role')") == "status"


def test_the_same_from_the_file_window(first):
    first.js("""(() => { const fs = ['Music/1.wma', 'Music/2.wma'].map(p => { const f = new File(['x'], p.split('/').pop()); Object.defineProperty(f, 'webkitRelativePath', {value: p}); return f });
        const i = document.querySelector('#dirfile'); Object.defineProperty(i, 'files', {value: fs, configurable: true}); i.onchange(); return 1 })()""")
    first.wait(f"/2 WMA/.test({STATUS})")
    assert first.js("document.body.classList.contains('connecting')")


def test_a_folder_without_songs_leaves_the_library(first, make_flac, tmp_path):
    folder(first, "Album/1.flac", song=make_flac(tmp_path / "a.flac", TITLE="One"))
    first.wait("HD.songs?.length === 1")
    first.js("document.querySelector('#srcpick').click(); 1")
    folder(first, "1.wma")
    first.wait(f"/1 WMA file/.test({STATUS})")
    first.js("[...document.querySelectorAll('.connect button')].find(b => b.textContent === 'Back to library').click(); 1")
    assert first.js("HD.songs.length") == 1 and first.js("!!document.querySelector('.pane')")


def test_the_folder_of_last_time_comes_first(first, make_flac, tmp_path):
    folder(first, "Album/1.flac", song=make_flac(tmp_path / "a.flac", TITLE="One"))
    first.wait("HD.songs?.length === 1")
    # the browser asks again. When it does not, the folder opens by itself: test_app.py
    first.send("Page.addScriptToEvaluateOnNewDocument", source="FileSystemHandle.prototype.queryPermission = async () => 'prompt'")
    first.reload()
    first.wait("document.querySelector('.connect .btn.go')?.textContent.startsWith('Open')")
    assert first.text(".connect .btn.go") == ["Open \u201cMusic\u201d again"] and "Choose another folder" in first.js(BUTTONS)
    first.click(".connect .btn.go")
    first.wait("HD.songs?.length === 1")


@pytest.fixture
def silent():
    """A server that takes every call and says nothing, as one seems to be that is in another network. `silent.speak()` lets it answer."""
    answer, song = threading.Event(), {"i": "s1", "f": "1.flac", "t": "At home", "a": [], "d": 60}
    library = "window.LIB=" + json.dumps({"v": 1, "built": "1", "albums": [{"p": "A", "t": "A", "s": [song]}]})

    class Silent(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            answer.wait(60)
            body = library.encode() if self.path.endswith("library.js") else b"{}"
            with contextlib.suppress(OSError):  # the page no longer wants it
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        def log_message(self, *args):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Silent)
    srv.daemon_threads, srv.block_on_close, srv.speak = True, False, answer.set
    srv.address = f"http://127.0.0.1:{srv.server_address[1]}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    answer.set()
    srv.shutdown()
    srv.server_close()


def away(page, server):
    """Oli starts, and the server of last time says nothing."""
    page.js(f"HD.store.put('source', {{kind: 'http', base: '{server.address}', token: ''}}); 1")
    page.reload()
    page.wait("!!document.querySelector('.connect h1')", 5)


def test_a_silent_server_keeps_nobody_waiting(first, silent, make_flac, tmp_path):
    """Away from home: the first screen is there, says what Oli waits for, and what is opened on it stays."""
    away(first, silent)
    assert silent.address in first.js(STATUS) and first.js("document.querySelector('#srcset').hidden") is False
    assert first.js("document.querySelector('#bar').hidden") is True
    folder(first, "A/1.flac", song=make_flac(tmp_path / "1.flac", TITLE="Here"))
    first.wait("HD.songs?.length === 1")
    silent.speak()
    first.js("new Promise(r => setTimeout(r, 700))")
    assert first.js("[HD.source.kind, HD.songs[0].t]") == ["folder", "Here"] and first.errors == []


def test_a_server_that_answers_late_still_opens(first, silent):
    away(first, silent)
    silent.speak()
    first.wait("HD.songs?.length === 1 && !document.querySelector('.connect')")
    assert first.js("[HD.source.kind, HD.songs[0].t, document.querySelector('#bar').hidden]") == ["http", "At home", False] and first.errors == []


def test_oli_gives_up_on_a_silent_server(first, silent):
    first.js("HD.patience = 300; document.querySelector('.connect details').open = true; 1")
    first.set(".connect form input[type=url]", silent.address)
    first.js("document.querySelector('.connect form').requestSubmit(); 1")
    first.wait(f"{STATUS}.startsWith('No answer from {silent.address}')", 5)
    assert first.js("document.querySelector('.connect form button').disabled") is False


@pytest.mark.parametrize("size", [(360, 732), (320, 568), (820, 1180)])
def test_the_first_screen_under_a_finger(first, size):
    first.phone(*size)
    first.reload()
    first.wait("!!document.querySelector('.connect h1')")
    w, h, low = first.js("(r => [r.width, r.height, r.bottom])(document.querySelector('.connect .btn.go').getBoundingClientRect())")
    assert h >= 48 and w >= 200 and low < size[1] and first.js("document.documentElement.scrollWidth <= innerWidth")


# ---- a window with little room, and a mouse
HEAD = "[...document.querySelectorAll('.pane[data-k=songs] .hd > div')].map(e => e.textContent.replace(/ [▴▾]/, ''))"
WIDTH = "(k => document.querySelector(`.pane[data-k=songs] .tr [data-c=${k}]`)?.offsetWidth ?? 0)"


@pytest.fixture
def pc(open_page, tmp_path):
    return open_page(made_up(tmp_path / "lib", albums()), width=1440, height=900)


def test_wide_windows_show_every_column(pc):
    assert pc.js(HEAD) == ["#", "Title", "Singers", "Composer", "Time", "Rating", "Favourite"]


@pytest.mark.parametrize("width", [840, 900, 1024, 1180])
def test_the_title_comes_first(pc, width):
    before = pc.js("JSON.stringify(HD.store.get('ui')?.cols ?? null)")
    pc.size(width, 700)
    pc.js("new Promise(r => setTimeout(r, 120))")
    title, singers = pc.js(f"['t', 'a'].map({WIDTH})")
    assert title >= (190 if width > 1000 else 150) and title >= singers >= 60
    assert {"Title", "Singers", "Time", "Favourite"} <= set(pc.js(HEAD)) and "Composer" not in pc.js(HEAD) or width == 1180
    assert pc.js("document.querySelectorAll('.pane[data-k=songs] .tr:not(:empty)')[0].children.length") == len(pc.js(HEAD)) + 1  # and its button
    pc.size(1440, 900)
    pc.js("new Promise(r => setTimeout(r, 120))")
    assert pc.js(HEAD) == ["#", "Title", "Singers", "Composer", "Time", "Rating", "Favourite"]
    assert pc.js("JSON.stringify(HD.store.get('ui')?.cols ?? null)") == before


def test_the_table_gives_up_the_lesser_columns(pc):
    pc.js("HD.store.change('settings', s => ({...s, panels: {sview: 'table'}}), {}); 1")
    pc.reload()
    assert pc.js(HEAD) == ["Album", "Title", "Singers", "Composer", "Year", "Time", "Rating", "Favourite"]
    pc.size(1024, 700)
    pc.js("new Promise(r => setTimeout(r, 120))")
    assert pc.js(HEAD) == ["Album", "Title", "Singers", "Time", "Favourite"] and pc.js(f"{WIDTH}('t')") >= 150


def test_a_column_without_room_says_so(pc):
    pc.size(1024, 700)
    pc.js("new Promise(r => setTimeout(r, 120))")
    pc.click(".pane[data-k=songs] .columns")
    assert "\u2713Composer (no room now)" in pc.menu() and "\u2713Title" in pc.menu()
    pc.choose("Lyricist")
    assert "wider" in pc.js("document.querySelector('#msg').textContent") and pc.js("HD.store.get('ui')?.cols.length ?? 9") == 9


def test_a_title_made_narrow_by_hand_stays(pc):
    a, b = pc.at(".pane[data-k=songs] .hd > div:nth-child(2) > i", 0)
    pc.drag_by(a, b, -120, 0)
    title = pc.js(f"{WIDTH}('t')")
    pc.size(1430, 900)
    pc.js("new Promise(r => setTimeout(r, 120))")
    assert title < 170 and pc.js(f"{WIDTH}('t')") == pytest.approx(title, abs=4) and "Composer" in pc.js(HEAD)


@pytest.mark.parametrize("width", [1440, 1024])
def test_buttons_are_big_enough_for_a_mouse(pc, width):
    pc.js("HD.play(HD.songs, 1); 1")
    pc.size(width, 800)
    small = """[...document.querySelectorAll('button, select, input:not([type=range],[type=checkbox]), summary, #t1')].filter(e => e.checkVisibility({visibilityProperty: true, opacityProperty: true}) && !e.closest('.abc, .hd') && !e.matches('.nm, .fr > .cut, .li > .cut, .sg'))
        .map(e => [e, e.getBoundingClientRect(), !!e.closest('.st')]).filter(([e, r, star]) => r.width && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && (r.width < (star ? 14 : 24) || r.height < 24))
        .map(([e, r]) => (e.id || e.className || e.textContent.slice(0, 20)) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))"""
    for tab in ("Home", "Library", "Albums", "Now playing"):
        pc.tab(tab)
        pc.js("new Promise(r => setTimeout(r, 120))")
        assert pc.js(small) == [], tab
