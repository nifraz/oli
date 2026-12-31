"""Oli as an installed app: the title bar, the folder of last time, songs from the file manager, the menu of its icon, and new versions."""
import functools
import http.server
import json
import re
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from PIL import Image

import build_player
import build_web

HERE = Path(__file__).resolve().parent.parent
SOUNDS = "document.body.classList.contains('sounding')"
SONG = "document.querySelector('#now b')?.textContent"
CONNECTING = "document.body.classList.contains('connecting') && !!document.querySelector('#cstatus')"
INSTALLED = "{ const real = matchMedia; window.matchMedia = q => q.includes('display-mode: standalone') ? {matches: true, addEventListener() {}} : real(q) }"
BUTTON = "[...document.querySelectorAll('button')].find(b => b.checkVisibility() && b.textContent === {})"


def button(text):
    return BUTTON.format(json.dumps(text, ensure_ascii=False))


# ---- what the build makes

def test_one_version_everywhere(tmp_path):
    version = build_player.VERSION
    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    assert f'<meta name="version" content="{version}">' in build_player.page_text()
    assert re.search(r"^## (\S+)", (HERE / "CHANGELOG.md").read_text("utf-8"), re.M)[1] == version
    done = build_web.build_web(tmp_path / "a")
    said = json.loads((tmp_path / "a/version.json").read_text("utf-8"))
    assert said == {"version": version, "build": done["build"]}
    html = (tmp_path / "a/index.html").read_text("utf-8")
    assert f'<meta name="build" content="{done["build"]}">' in html
    assert build_web.build_web(tmp_path / "b")["build"] == done["build"]  # the same files are the same build
    for program in ("build_player.py", "build_web.py", "serve.py"):
        said = subprocess.run([sys.executable, HERE / program, "--version"], capture_output=True, text=True)
        assert said.stdout.strip() == f"Oli {version}", program


def test_the_license():
    text = (HERE / "LICENSE").read_text("utf-8")
    assert text.startswith("MIT License") and "Copyright (c) 2026 Nifraz Navahz" in text


def test_the_manifest_of_the_app(tmp_path):
    build_web.build_web(tmp_path)
    app = json.loads((tmp_path / "manifest.webmanifest").read_text("utf-8"))
    assert app["display"] == "standalone" and app["display_override"] == ["window-controls-overlay"]
    [files] = app["file_handlers"]
    assert files["action"].startswith("./") and files["accept"] == {"audio/flac": [".flac"], "audio/mp4": [".m4a"], "audio/mpeg": [".mp3"], "audio/aac": [".aac"],
                                                                          "audio/wav": [".wav"], "audio/ogg": [".ogg", ".oga", ".opus"]}
    assert [s["name"] for s in app["shortcuts"]] == ["Previous", "Play or pause", "Next", "Shuffle everything", "Search"]
    # a browser shows the pictures of one shape only if all of them have the same one, and within these limits
    shapes = {}
    for picture in app["screenshots"]:
        with Image.open(tmp_path / picture["src"]) as im:
            assert f"{im.width}x{im.height}" == picture["sizes"] and picture["type"] == f"image/{im.format.lower()}"
            assert 320 <= min(im.size) and max(im.size) <= 3840 and max(im.size) <= 2.3 * min(im.size)
            assert (im.width > im.height) == (picture["form_factor"] == "wide")
            shapes.setdefault(picture["form_factor"], set()).add(im.size)
        assert picture["label"]
    assert {k: len(v) for k, v in shapes.items()} == {"wide": 1, "narrow": 1}


def test_the_id_of_the_app(tmp_path):
    """Without one the browser takes the address, which is right for a server of one's own. The published Oli has it fixed, and the same as before."""
    build_web.build_web(tmp_path / "own")
    assert "id" not in json.loads((tmp_path / "own/manifest.webmanifest").read_text("utf-8"))
    build_web.build_web(tmp_path / "site", app_id="oli/")
    assert json.loads((tmp_path / "site/manifest.webmanifest").read_text("utf-8"))["id"] == "oli/"
    assert "--id oli/" in (HERE / ".github/workflows/pages.yml").read_text("utf-8")


# ---- the page, from a place like GitHub Pages: only the app, and a browser may keep it for ten minutes

@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("app") / "dist"
    build_web.build_web(out)
    return out


@pytest.fixture
def site(built, tmp_path):
    import shutil
    root = tmp_path / "site"
    shutil.copytree(built, root)

    class Pages(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json"}

        def end_headers(self):
            self.send_header("Cache-Control", "max-age=600")
            super().end_headers()

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Pages, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    site.root = root

    class Site(str):
        def publish(self, version, monkeypatch):
            """Another version of Oli goes online."""
            monkeypatch.setattr(build_player, "VERSION", version)
            return build_web.build_web(root)
    yield Site(f"http://127.0.0.1:{server.server_address[1]}/")
    server.shutdown()
    server.server_close()


@pytest.fixture
def songs(make_flac, tmp_path):
    """A folder of music that was never built, and two songs outside it, one of them with a cover in the file."""
    from mutagen.flac import FLAC, Picture
    root = tmp_path / "Music"
    for n, title in enumerate(("One", "Two", "Three"), 1):
        make_flac(root / f"Roja/{n:02}.flac", freq=300 + 50 * n, seconds=8, TITLE=title, ALBUM="Roja", ARTIST="Singer", TRACK=n)
    stray = make_flac(tmp_path / "Downloads/stray.flac", freq=700, seconds=8, TITLE="Stray", ALBUM="Elsewhere", ARTIST="Somebody", LYRICS="words of stray")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=teal:s=64x64", "-frames:v", "1", str(tmp_path / "c.png")], check=True)
    picture = Picture()
    picture.type, picture.mime, picture.data = 3, "image/png", (tmp_path / "c.png").read_bytes()
    tags = FLAC(stray)
    tags.add_picture(picture)
    tags.save()
    make_flac(tmp_path / "Downloads/second.flac", freq=800, seconds=8, TITLE="Second", ALBUM="Elsewhere", ARTIST="Somebody")
    (tmp_path / "Downloads/loud.wma").write_bytes(b"ID3")
    return root


@pytest.fixture
def app(site, open_page):
    """app(script) opens Oli there. The script runs before the page, at each start."""
    def start(before="", query=""):
        page = open_page(HERE / "tests/browser.py")
        page.send("Page.addScriptToEvaluateOnNewDocument", source="""window.said = []; addEventListener('DOMContentLoaded', () => { const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) } });
            Object.defineProperty(window, 'launchQueue', {value: {setConsumer(f) { window.launch = (to, files = []) => f({targetURL: new URL(to, location.href).href, files}); window.LAUNCH?.() }}});
            addEventListener('beforeinstallprompt', e => e.isTrusted && e.stopImmediatePropagation());""" + before)  # the browser's own offer comes when it likes
        page.home = True
        page.html = site + query
        page.reload()
        return page
    return start


def drop(page, *files):
    x, y = page.at("#ws")
    for kind in ("dragEnter", "dragOver", "drop"):
        page.send("Input.dispatchDragEvent", type=kind, x=x, y=y, data={"items": [], "files": [str(f) for f in files], "dragOperationsMask": 1})


def opened(page, songs):
    page.wait(CONNECTING)
    drop(page, songs)
    page.wait("HD.songs?.length === 3 && !document.body.classList.contains('connecting')")
    page.js("HD.sound.saved")
    return page


# ---- 1. the title bar

CONTROLS = {"windows": (0, 138), "linux": (0, 192), "mac": (78, 40)}  # what the buttons of the window take, at the left and at the right
OVERLAY = """{ const it = new EventTarget(); Object.assign(it, {visible: %s, sides: %s, getTitlebarAreaRect() { const [l, r] = this.sides; return this.visible ? new DOMRect(l, 0, innerWidth - l - r, 30) : new DOMRect() }});
    Object.defineProperty(navigator, 'windowControlsOverlay', {value: it}); addEventListener('resize', () => it.dispatchEvent(new Event('geometrychange'))) }"""
# every button and field in the strip of the title bar that a person sees, but not one that is under those of the window
UNDER = """(sel => { const [l, r] = navigator.windowControlsOverlay.sides; return [...document.querySelectorAll(sel)].flatMap(top => [...top.querySelectorAll('button,input,select,a')]).filter(b => b.checkVisibility({visibilityProperty: true})).filter(b => {
    const q = b.getBoundingClientRect(), box = b.closest('#tabs')?.getBoundingClientRect(), from = Math.max(q.left, box?.left ?? 0), to = Math.min(q.right, box?.right ?? innerWidth);
    return q.top < 30 && to - from > 0 && (from < l || to > innerWidth - r) }).map(b => b.id || b.textContent || b.ariaLabel) })"""


@pytest.fixture
def titled(app, songs):
    def start(controls="linux", visible=True, before=""):
        return opened(app(OVERLAY % (json.dumps(visible), json.dumps(CONTROLS[controls])) + before), songs)
    return start


@pytest.mark.parametrize("bar", ["bottom", "top"])
@pytest.mark.parametrize("controls", list(CONTROLS))
def test_the_top_row_goes_into_the_title_bar(titled, controls, bar):
    page = titled(controls)
    if bar == "top":
        page.js("HD.store.change('settings', s => ({...s, bar: {...s.bar, place: 'top'}}), {})")
        page.reload()
        page.wait("HD.songs?.length === 3")
        assert page.js("document.body.classList.contains('bartop')")
    for width in (1920, 1400, 1100, 900, 700, 520):
        page.size(width, 800)
        assert page.js("[document.body.classList.contains('titled'), document.querySelector('#top').getBoundingClientRect().top]") == [True, 0], width
        assert page.js(UNDER + "('#top')") == [], width
        # the whole of it can still be used
        assert page.js("""['app', 'q', 'bs'].every(i => { const r = document.getElementById(i).getBoundingClientRect(), e = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return e?.closest('#' + i) })"""), width
        # the window can be moved by it, and a button is still a button
        assert page.js("[document.querySelector('#top'), document.querySelector('#q'), document.querySelector('.tab')].map(e => getComputedStyle(e).getPropertyValue('app-region') || getComputedStyle(e).webkitAppRegion)") == ["drag", "no-drag", "no-drag"]
        free = page.js("""(() => { let most = 0, run = 0; for (let x = 0; x < innerWidth; x++) { const e = document.elementFromPoint(x, 8); run = e && (e.id === 'top' || e.id === 'tabs') ? run + 1 : 0; most = Math.max(most, run) } return most })()""")
        assert free >= 24, width
        # one row, or two in a narrow window, with room to write in the search
        size = page.js("['#top', '#q', '#tabs'].map(q => document.querySelector(q).getBoundingClientRect()).map((r, i) => i ? r.width : r.height)")
        assert size[0] <= (40 if width > 820 else 76) and size[1] >= 130 and size[2] >= 180, (width, size)
    assert page.errors == []


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_the_buttons_of_the_window_stand_on_the_colour_of_the_row(titled, theme, tmp_path):
    """The browser paints behind them with the theme colour of the page."""
    page = titled()
    page.js(f"HD.store.change('settings', s => ({{...s, theme: '{theme}'}}), {{}})")
    page.reload()
    page.wait("HD.songs?.length === 3")
    page.js("HD.albums[0].h = 40; HD.play(HD.songs, 0)")
    page.wait("document.body.classList.contains('lit')")
    page.js("new Promise(r => setTimeout(r, 600))")
    page.shot(tmp_path / "row.png")
    image = Image.open(tmp_path / "row.png").convert("RGB")
    want = [int(n) for n in re.findall(r"\d+", page.js("document.querySelector('meta[name=theme-color]').content"))[:3]]
    row = page.js("innerWidth") - 60  # beside the buttons there is nothing but the row
    for y in (1, 14, 27):
        assert max(abs(a - b) for a, b in zip(image.getpixel((row, y)), want)) <= 3, (y, image.getpixel((row, y)), want)


def test_the_title_bar_gives_a_row_to_the_music(titled):
    page = titled(visible=False)
    height = "document.querySelector('#ws').getBoundingClientRect().top"
    before = page.js(height)
    assert not page.js("document.body.classList.contains('titled')")
    page.js("navigator.windowControlsOverlay.visible = true; navigator.windowControlsOverlay.dispatchEvent(new Event('geometrychange'))")
    assert page.js(height) <= before - 8 and page.js(height) <= 36
    page.js("navigator.windowControlsOverlay.visible = false; navigator.windowControlsOverlay.dispatchEvent(new Event('geometrychange'))")
    assert page.js(height) == before


@pytest.mark.parametrize("controls", ["linux", "mac"])
def test_windows_over_the_page_leave_the_buttons_of_the_window_free(titled, controls):
    page = titled(controls)
    page.js("window.LYRICS = {}; HD.songs[0].ly = 1; LYRICS[HD.songs[0].i] = 'one\\ntwo'; HD.play(HD.songs, 0)")
    page.wait(SOUNDS)
    for width in (1400, 700):
        page.size(width, 620)
        for go in ("HD.sing()", "document.querySelector('#bh').click()", "HD.openQueues()", "HD.openJourney()"):
            page.js(go)
            page.wait("!!document.querySelector('dialog[open]')")
            assert page.js(UNDER + "('dialog[open]')") == [], (go, width)
            assert page.js("getComputedStyle(document.querySelector('dialog[open]')).webkitAppRegion") == "no-drag"
            page.js("document.querySelector('dialog[open]').close()")
        page.js("HD.settings('look')")
        assert page.js(UNDER + "('#set')") == []
        page.js("document.querySelector('#set').hidden = true")


def test_a_picture_on_the_whole_screen_does_not_move_the_window(titled):
    """The row is under it then, and still an area that moves the window. The browser would take the clicks on the buttons at the top for itself."""
    page = titled()
    page.tab("Sound")
    page.connect()
    page.js("HD.picture()")
    page.wait("document.fullscreenElement?.dataset.k === 'spectrum'")
    assert page.js("getComputedStyle(document.querySelector('#top')).webkitAppRegion") == "drag"
    assert page.js("getComputedStyle(document.fullscreenElement).webkitAppRegion") == "no-drag"
    seen = page.js("[...document.fullscreenElement.querySelectorAll('header button')].filter(b => b.checkVisibility()).map(b => b.ariaLabel)")
    assert len(seen) == 4 and "full screen" in seen[-1]  # and none that enlarges what is as large as can be


def test_the_tip_goes_when_it_was_followed(titled):
    page = titled(visible=False, before=INSTALLED)
    page.wait("said.some(t => t.includes('title bar'))")
    assert page.js("document.querySelector('#msg').checkVisibility()")
    page.js("navigator.windowControlsOverlay.visible = true; navigator.windowControlsOverlay.dispatchEvent(new Event('geometrychange'))")
    page.wait("!document.querySelector('#msg').checkVisibility()")  # it fades


def test_oli_tells_once_how_to_get_the_title_bar(titled):
    """The browser hides it only after a click on a small arrow, which nobody finds."""
    page = titled(visible=False, before=INSTALLED)
    page.wait("said.some(t => t.includes('title bar'))")
    page.reload()
    page.wait("HD.songs?.length === 3")
    page.js("new Promise(r => setTimeout(r, 2500))")
    assert not page.js("said.some(t => t.includes('title bar'))")
    page.js("HD.settings('app')")
    assert page.js("document.querySelector('#titleset').checkVisibility()")


# ---- 2. the folder of last time

def test_the_folder_opens_by_itself(app, songs):
    page = opened(app(), songs)
    page.js("HD.favourite(HD.songs[1])")
    page.reload()
    page.wait("HD.songs?.length === 3 && !document.body.classList.contains('connecting')")
    assert page.js("[HD.source.kind, HD.source.label, said.filter(t => t.startsWith('Opened')).length]") == ["folder", "Music", 0]
    page.js("HD.play(HD.songs, 0)")
    page.wait(SOUNDS)
    assert page.errors == []


def test_the_folder_waits_for_a_click_when_the_browser_asks_again(app, songs):
    page = opened(app(), songs)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="FileSystemHandle.prototype.queryPermission = async () => 'prompt'")
    page.reload()
    page.wait(f"{CONNECTING} && !!{button('Open “Music” again')}")
    assert not page.js("HD.songs?.length")
    page.js(f"{button('Open “Music” again')}.click()")
    page.wait("HD.songs?.length === 3")


def test_the_folder_is_not_there(app, songs):
    page = opened(app(), songs)
    songs.rename(songs.parent / "Moved")
    page.reload()
    page.wait(f"{CONNECTING} && document.querySelector('#cstatus').textContent.includes('Music')")
    page.wait("document.querySelector('#cstatus').textContent.includes('drive')")
    assert page.js(f"!!{button('Choose another folder')}") and page.errors == []


# ---- 3. what is saved stays

STORAGE = """window.asked = 0; window.stays = false; StorageManager.prototype.persisted = async () => stays; StorageManager.prototype.persist = async () => { asked++; return stays = window.WILL ?? true };"""


def test_the_browser_is_asked_to_keep_what_was_made(app, songs):
    page = opened(app(STORAGE), songs)
    assert page.js("asked") == 0  # a visitor who only looks is not bothered
    page.js("HD.favourite(HD.songs[0]); HD.favourite(HD.songs[1]); HD.rate([HD.songs[0]], 4)")
    page.wait("asked === 1")
    page.js("HD.settings('data')")
    page.wait("document.querySelector('#stays').textContent.startsWith('The browser keeps')")
    assert page.js("[asked, document.querySelector('#staysb').hidden]") == [1, True] and page.errors == []


def test_the_size_of_the_storage_is_said_once(app, songs):
    page = opened(app(), songs)
    page.js("HD.settings('data'); HD.offline.paint(); HD.offline.paint()")
    page.wait("document.querySelector('#offbox').textContent.includes('Browser storage')")
    page.js("new Promise(r => setTimeout(r, 300))")
    assert page.js("document.querySelector('#offbox').textContent.split('Browser storage').length") == 2


def test_the_browser_promises_nothing(app, songs):
    page = opened(app(STORAGE + "window.WILL = false;"), songs)
    page.js("HD.settings('data')")
    page.wait("document.querySelector('#stays').textContent.includes('may delete')")
    page.js("document.querySelector('#staysb').click()")
    page.wait("asked === 1 && said.some(t => t.includes('did not promise'))")
    page.js("WILL = true; document.querySelector('#staysb').click()")
    page.wait("document.querySelector('#stays').textContent.startsWith('The browser keeps')")


# ---- 4. songs from the file manager

HANDLES = """(async () => { window.handles = (await Promise.all(%s.map(async ([n, u]) => new File([Uint8Array.from(atob(u), c => c.charCodeAt(0))], n, {lastModified: 1e12})))).map(f => ({kind: 'file', name: f.name, getFile: async () => f})) })()"""


def handles(*files):
    import base64
    return HANDLES % json.dumps([[f.name, base64.b64encode(f.read_bytes()).decode()] for f in files])


def test_open_with_oli_plays_a_song_from_outside(app, songs):
    """It plays at once, and then the queue goes on where it was."""
    page = opened(app(), songs)
    outside = songs.parent / "Downloads"
    page.js("HD.play(HD.songs, 0)")
    page.wait(SOUNDS)
    page.js(handles(outside / "stray.flac", outside / "second.flac"))
    page.js("launch('./?do=open', handles)")
    page.wait(f"{SONG} === 'Stray' && {SOUNDS} && HD.audio.currentTime > .1")
    assert page.js("HD.state.queue.map(s => s.t)") == ["One", "Stray", "Second", "Two", "Three"]
    assert page.js("HD.songs.length") == 3  # it does not join the library
    page.wait("!!document.querySelector('#now .cov img')?.naturalWidth")  # the cover in the file
    page.js("HD.ui.show('lyrics')")
    page.wait("document.querySelector('#ws').textContent.includes('words of stray')")
    page.js("HD.step(1, false, true); HD.step(1, false, true)")
    page.wait(f"{SONG} === 'Two' && {SOUNDS}")
    assert page.errors == []


def test_a_song_of_the_library_is_that_song(app, songs):
    page = opened(app(), songs)
    page.js("HD.rate([HD.songs[2]], 5)")
    page.js(handles(songs / "Roja/03.flac"))
    page.js("launch('./?do=open', handles)")
    page.wait(f"{SONG} === 'Three' && {SOUNDS}")
    assert page.js("HD.state.queue[HD.state.pos] === HD.songs[2]")


def test_songs_can_be_dropped_on_the_page(app, songs):
    page = opened(app(), songs)
    outside = songs.parent / "Downloads"
    drop(page, outside / "stray.flac", outside / "second.flac", outside / "loud.wma")
    page.wait(f"{SONG} === 'Stray' && {SOUNDS}")
    page.wait("said.some(t => t.includes('1 WMA file'))")
    drop(page, outside / "loud.wma")
    page.wait("said.at(-1).includes('It plays FLAC, M4A, MP3, AAC, WAV, Ogg and Opus')")
    assert page.js(SONG) == "Stray" and page.errors == []


@pytest.mark.parametrize("tools", [False, True])
def test_songs_can_be_dropped_on_player_html(library, open_page, songs, tools):
    page = open_page(library)
    if tools:
        page.connect()
    page.js("HD.play(HD.albums.find(a => a.t === 'Aasai').s, 0)")
    page.wait(SOUNDS)
    drop(page, songs.parent / "Downloads/stray.flac")
    page.wait(f"{SONG} === 'Stray' && {SOUNDS} && HD.audio.currentTime > 0")
    page.js("HD.step(1)")
    page.wait(f"{SONG} !== 'Stray' && {SOUNDS}")  # and the queue goes on
    assert page.errors == []


def test_a_song_from_outside_that_the_browser_cannot_play_says_so(app, songs):
    page = opened(app(), songs)
    page.js("HD.play(HD.songs, 0)")
    page.wait(SOUNDS)
    alac = songs.parent / "Downloads/apple.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=440:d=3", "-c:a", "alac", "-metadata", "title=Apple", str(alac)], check=True)
    drop(page, alac)
    page.wait("said.some(t => t.startsWith('Cannot play Apple'))")
    page.wait(f"{SONG} !== 'Apple' && {SOUNDS}")
    assert page.errors == []


def test_a_song_opens_without_a_library(app, site, songs):
    """Oli was closed, and has no folder yet. The queue of last time is not lost over it."""
    page = opened(app(), songs)
    page.js("HD.play(HD.songs, 1)")
    page.wait(SOUNDS)
    page.js("HD.toggle(); new Promise(r => setTimeout(r, 500))")
    page.send("Page.addScriptToEvaluateOnNewDocument", source="FileSystemHandle.prototype.queryPermission = async () => 'prompt'; window.LAUNCH = async () => { await "
              + handles(songs.parent / "Downloads/stray.flac") + "; launch('./?do=open', handles) };")
    page.goto(site + "?do=open")
    page.wait(f"HD.songs?.length === 1 && {SONG} === 'Stray'")
    page.wait(SOUNDS)
    page.js("new Promise(r => setTimeout(r, 500))")
    page.js(f"{button('Open my library')}.click()")
    page.wait(f"!!{button('Open “Music” again')}")
    page.js(f"{button('Open “Music” again')}.click()")
    page.wait("HD.songs?.length === 3")
    assert page.js("HD.state.queue.map(s => s.t)") == ["One", "Two", "Three"] and page.js(SONG) == "Two" and page.errors == []


def test_a_song_waits_for_the_folder_that_opens_by_itself(app, site, songs):
    page = opened(app(), songs)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="window.LAUNCH = async () => { await " + handles(songs.parent / "Downloads/stray.flac") + "; launch('./?do=open', handles) };")
    page.goto(site + "?do=open")
    page.wait(f"HD.songs?.length === 3 && {SONG} === 'Stray'")


def test_the_menu_of_a_song_from_outside(app, songs):
    """No album and no folder of the library to go to."""
    page = opened(app(), songs)
    drop(page, songs.parent / "Downloads/stray.flac")
    page.wait(f"{SONG} === 'Stray'")
    page.tap("#now b", button="right")
    offers = page.menu()
    assert "Singer: Somebody" in offers and not [t for t in offers if t.startswith("Album:") or "folder" in t.lower()], offers


# ---- 5. installing it

ASK = """{ const e = new Event('beforeinstallprompt', {cancelable: true}); e.prompt = async () => { window.prompted = (window.prompted || 0) + 1 }; e.userChoice = Promise.resolve({outcome: %s}); dispatchEvent(e); window.stopped = e.defaultPrevented }"""


def test_a_button_that_installs_oli(app, songs):
    page = app()
    page.wait(CONNECTING)
    assert not page.js(f"!!{button('Install Oli')}")  # not where the browser can't, or when it is an app already
    page.js(ASK % "'dismissed'")
    page.wait(f"!!{button('Install Oli')}")
    page.js(f"{button('Install Oli')}.click()")
    page.wait(f"window.prompted === 1 && !{button('Install Oli')}")
    page.js(ASK % "'accepted'")  # the browser offers it again
    opened(page, songs)
    page.js("HD.settings('app')")
    page.wait(f"!!{button('Install Oli')}")
    assert "Install Oli" in page.js("HD.lookUp('install').acts.map(a => a[1])")
    page.js(f"{button('Install Oli')}.click()")
    page.wait("window.prompted === 2")
    page.js("dispatchEvent(new Event('appinstalled'))")
    assert not page.js(f"!!{button('Install Oli')}") and page.errors == []


# ---- 6. the menu of its icon

def test_shuffle_and_search_from_the_icon(app, songs):
    page = opened(app(), songs)
    page.js("launch('./?do=shuffle')")
    page.wait(f"HD.state.shuffle === 'songs' && HD.state.queue.length === 3 && {SOUNDS}")
    page.js("document.querySelector('#q').blur(); HD.settings('look'); launch('./?do=search')")
    assert page.js("[document.activeElement.id, document.querySelector('#set').hidden]") == ["q", True]


# ---- new versions

NOTICE = "document.querySelector('#fresh')?.textContent"


def test_a_new_version_says_so(app, site, songs, monkeypatch):
    """Oli stays open for days. When a new version is online it says so, and goes on with the same song in it."""
    page = opened(app(), songs)
    page.js("HD.play(HD.songs, 1)")
    page.wait(f"{SOUNDS} && HD.audio.currentTime > 1.5")
    page.js("HD.lookForVersion()")
    assert page.js(NOTICE) is None
    site.publish("3.9.1", monkeypatch)
    page.js("HD.lookForVersion()")
    page.wait(f"{NOTICE}?.startsWith('Oli 3.9.1 is ready')")
    assert page.js(SOUNDS)  # nothing happens by itself
    page.js("window.__old = 1")
    page.js(f"{button('Restart')}.click()")
    page.wait("!window.__old && window.HD?.version === '3.9.1' && HD.songs?.length === 3")
    page.wait(f"{SONG} === 'Two' && {SOUNDS} && HD.audio.currentTime > 1.2")
    page.js("HD.lookForVersion()")
    assert page.js(NOTICE) is None and page.errors == []


def test_later_is_later(app, site, monkeypatch):
    page = app()
    page.wait(CONNECTING)
    site.publish("3.9.1", monkeypatch)
    page.js("HD.lookForVersion()")
    page.wait(f"!!{NOTICE}")
    page.js(f"{button('Later')}.click()")
    page.js("HD.lookForVersion()")
    assert page.js(NOTICE) is None
    site.publish("3.9.2", monkeypatch)
    page.js("HD.lookForVersion()")
    page.wait(f"{NOTICE}?.includes('3.9.2')")


ROW = "[document.querySelector('#verlook').textContent, document.querySelector('#verinfo').textContent]"
READY = ["Restart", "A new version is ready. It opens where you are now"]
STRIP = "!!document.querySelector('#fresh')?.checkVisibility()"


def test_restart_stands_where_you_looked(app, site, monkeypatch):
    """The button in Settings that found the new version is the one that opens it. The notice above the player is for when Settings is closed."""
    page = app()
    page.wait(CONNECTING)
    site.publish("3.9.1", monkeypatch)
    page.js("HD.settings('app'); document.querySelector('#verlook').click()")
    page.wait(f"{ROW}[0] === 'Restart'")
    assert page.js(ROW) == READY and page.js(STRIP) is False
    page.js("HD.settings('look')")
    assert page.js(STRIP) is True
    page.js("HD.settings('app'); document.querySelector('#set').hidden = true")
    assert page.js(STRIP) is True
    page.js("window.__old = 1; HD.settings('app'); document.querySelector('#verlook').click()")
    page.wait("!window.__old && window.HD?.version === '3.9.1'")
    assert page.errors == []


def test_restart_stays_in_settings_after_later(app, site, monkeypatch):
    """Also when Oli found the new version by itself."""
    page = app()
    page.wait(CONNECTING)
    site.publish("3.9.1", monkeypatch)
    page.js("HD.lookForVersion()")
    page.wait(f"!!{NOTICE}")
    page.js(f"{button('Later')}.click(); HD.settings('app')")
    assert page.js(ROW) == READY and page.js(NOTICE) is None


# the row in About: its lamp (true is well, null is not there), the words, the button
ABOUT = """(d => { const l = d.querySelector('.lamp'); return [l && !l.classList.contains('no'), d.querySelector('span').textContent, d.querySelector('button').textContent] })(document.querySelector('.points dd'))"""


def test_about_offers_the_new_version(app, site, songs, monkeypatch):
    page = opened(app(), songs)
    now = build_player.VERSION
    page.click("#app")
    assert page.js(ABOUT) == [None, now, "Look for a new version"]
    page.js("window.__wall = document.querySelector('.hero')")
    site.publish("3.9.1", monkeypatch)
    page.click(".points .btn")
    page.wait(f"{ABOUT}[2] === 'Restart'")
    assert page.js(ABOUT) == [False, f"{now}, a new version is ready", "Restart"]
    assert page.js("__wall.isConnected") and page.js(STRIP) is False  # only the row changed, and the notice is not there twice
    assert page.js(ROW) == READY  # Settings knows it too
    page.js("document.querySelector('#help').close()")
    assert page.js(STRIP) is True
    page.click("#app")
    page.js("window.__old = 1")
    page.click(".points .btn")
    page.wait("!window.__old && window.HD?.version === '3.9.1'")
    assert page.errors == []


def test_about_says_when_there_is_no_connection(app, songs):
    page = opened(app(), songs)
    page.send("Network.enable")
    page.send("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
    page.click("#app")
    page.click(".points .btn")
    page.wait(f"{ABOUT}[1].includes('no connection')")
    assert page.js(ABOUT) == [None, f"{build_player.VERSION}, no connection to look with", "Look for a new version"]


def test_looking_from_the_palette_never_restarts(app, site, songs, monkeypatch):
    page = opened(app(), songs)
    site.publish("3.9.1", monkeypatch)
    page.js("HD.lookForVersion()")
    page.wait(f"!!{NOTICE}")
    page.js("window.__old = 1; HD.palette('Look for a new version')")
    page.js("document.querySelector('dialog[open] input').dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', bubbles: true}))")
    page.wait("!document.querySelector('#set').hidden")
    page.js("new Promise(r => setTimeout(r, 700))")
    assert page.js("window.__old") == 1 and page.js(ROW) == READY


LOOKED = "window.looked = 0; { const real = fetch; window.fetch = (u, ...a) => { if (String(u).includes('version.json')) looked++; return real(u, ...a) } }"


def test_it_looks_when_it_is_seen_again_but_not_all_the_time(app, site, monkeypatch):
    page = app(LOOKED)
    page.wait(CONNECTING + " && looked === 1")
    site.publish("3.9.1", monkeypatch)
    back = "document.dispatchEvent(new Event('visibilitychange'))"
    page.js(back + ";" + back)
    assert page.js("looked") == 1
    page.js("{ const real = Date.now; Date.now = () => real() + 3700e3 }" + back)
    page.wait(f"looked === 2 && {NOTICE}?.includes('3.9.1')")


def test_it_looks_by_itself_only_if_you_let_it(app, site, monkeypatch):
    page = app(LOOKED)
    page.wait(CONNECTING + " && looked === 1")
    assert page.js("document.querySelector('#verauto').checked")
    page.js("HD.settings('app'); document.querySelector('#verauto').click()")
    assert page.js(ROW) == ["Look for a new version", "It looks only when you ask"]
    page.reload()
    page.wait(CONNECTING)
    site.publish("3.9.1", monkeypatch)
    page.js("{ const real = Date.now; Date.now = () => real() + 3700e3 } document.dispatchEvent(new Event('visibilitychange')); new Promise(r => setTimeout(r, 3500))")
    assert page.js("[looked, document.querySelector('#verauto').checked]") == [0, False]
    assert page.js(ROW) == ["Look for a new version", "It looks only when you ask"]
    page.js("HD.settings('app'); document.querySelector('#verlook').click()")  # the button always looks
    page.wait(f"{ROW}[0] === 'Restart'")
    page.reload()
    page.wait(CONNECTING)
    site.publish("3.9.2", monkeypatch)
    page.js("document.querySelector('#verauto').click()")  # and it begins at once when it may again
    page.wait(f"looked === 1 && {ROW}[0] === 'Restart'")
    assert page.errors == []


def test_no_word_about_versions_without_a_connection(app, site):
    page = app()
    page.wait(CONNECTING)
    page.send("Network.enable")
    page.send("Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=-1, uploadThroughput=-1)
    page.js("HD.lookForVersion()")
    assert page.js(NOTICE) is None and page.errors == []
    page.js("HD.settings('app'); document.querySelector('#verlook').click()")
    page.wait("document.querySelector('#verinfo').textContent.includes('No connection')")


PUBLISHED = """window.asked = []; { const real = fetch; window.fetch = async (u, ...a) => { u = String(u); asked.push(u); if (u.startsWith('https://nifraz.github.io/oli/version.json')) return new Response(JSON.stringify({version: %s, build: 'x'})); return real(u, ...a) } }"""


_a, _b, _c = map(int, build_player.VERSION.split("."))
SOON = f"{_a}.{_b}.{_c + 10}"  # newer than this one, whichever this is


@pytest.mark.parametrize("online,says", [("3.0.0", "newest"), ("2.9.0", "newest"), (SOON, f"Oli {SOON} is out"), ("10.0.0", "Oli 10.0.0 is out")])
def test_player_html_looks_only_when_asked(library, open_page, monkeypatch, online, says):
    """The page in the music folder needs no internet, and does not go there by itself."""
    page = open_page(library)
    page.send("Page.addScriptToEvaluateOnNewDocument", source=PUBLISHED % json.dumps(online))
    page.reload()
    page.js("HD.settings('app'); new Promise(r => setTimeout(r, 300))")
    assert page.js("asked") == [] and page.text("#ver") == [f"Oli {build_player.VERSION}"]
    page.js("document.querySelector('#verlook').click()")
    page.wait(f"document.querySelector('#verinfo').textContent.includes({json.dumps(says)})")
    links = page.js("[...document.querySelectorAll('#verinfo a')].map(a => a.href)")
    assert links == (["https://github.com/nifraz/oli/releases"] if "out" in says else []) and page.errors == []
    page.js("document.querySelector('#set').hidden = true")
    page.click("#app")  # About says the same, and does not ask again
    count = page.js("asked.length")
    assert page.js(ABOUT)[:2] == ([False, f"{build_player.VERSION}, Oli {online} is out: get it from GitHub"] if links else [True, f"{build_player.VERSION}, the newest"])
    assert page.js("[...document.querySelectorAll('.points dd')][0].querySelectorAll('a').length") == len(links)
    page.js("asked.length = 0")
    page.click(".points .btn")
    page.wait(f"asked.length === 1 && !document.querySelector('.points .btn').disabled")
    assert count == 1


def test_the_app_section_shows_only_what_there_is(library, open_page):
    page = open_page(library)
    page.js("HD.settings('app')")
    assert page.js("[...document.querySelectorAll('[data-s=app] :is(.ln, label)')].filter(e => e.checkVisibility()).length") == 1
