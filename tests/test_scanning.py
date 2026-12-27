"""While the hosted Oli reads a music folder: how far it is, stopping it, and what is kept of a scan that ended early."""
import base64
import json

import pytest

from test_first import BUTTONS, STATUS, first  # noqa: F401
from test_hosted import web  # noqa: F401

# window.give is how many more files the drive hands out. The others wait until there is more
SLOW = """(() => { if (window.give !== undefined) return; window.give = Infinity; window.taken = [];
    const own = FileSystemFileHandle.prototype.getFile;
    FileSystemFileHandle.prototype.getFile = async function () { while (give <= 0) await new Promise(r => setTimeout(r, 10)); give--; taken.push(this.name); return own.call(this) };
    const cut = Blob.prototype.slice; window.read = new Set(); Blob.prototype.slice = function (...a) { if (this.name) read.add(this.name); return cut.apply(this, a) } })(); 1"""
MAKE = """(async (name, albums, each, song, cover) => { const bytes = t => Uint8Array.from(atob(t), c => c.charCodeAt(0)), root = await navigator.storage.getDirectory(), top = await root.getDirectoryHandle(name, {create: true});
    const put = async (d, n, b) => { const w = await (await d.getFileHandle(n, {create: true})).createWritable(); await w.write(b); await w.close() };
    for (let a = 0; a < albums; a++) { const d = await top.getDirectoryHandle('Album ' + a, {create: true}); await Promise.all(Array.from({length: each}, (_, n) => put(d, `${a}-${n}.flac`, bytes(song)))); if (cover) await put(d, 'cover.png', bytes(cover)) }
    window.folders = {...window.folders, [name]: top}; window.showDirectoryPicker = async () => folders[name]; return 1 })(%s)"""
PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
CARD = "document.querySelector('.cscan')"
TITLE = f"{CARD}.querySelector('b').textContent"
COUNT = f"{CARD}.querySelector('.cfoot span').textContent"
KEPT = """new Promise((done, no) => { const q = indexedDB.open('hdscan', 1); q.onupgradeneeded = () => q.result.createObjectStore('files'); q.onerror = () => no(q.error);
    q.onsuccess = () => { const c = q.result.transaction('files').objectStore('files').count(); c.onsuccess = () => { q.result.close(); done(c.result) } } })"""


@pytest.fixture
def slow(first, make_flac, tmp_path):  # noqa: F811
    """slow(give, albums, each) chooses a folder on a drive that stops after that many files."""
    song = base64.b64encode(make_flac(tmp_path / "a.flac", seconds=.1, TITLE="One").read_bytes()).decode()

    def start(give, albums=1, each=20, cover=False, name="Music"):
        first.js(SLOW)
        first.js(MAKE % ", ".join(map(json.dumps, [name, albums, each, song, PNG if cover else ""])))
        first.js(f"give = {give}; 1")
        first.js("[...document.querySelectorAll('.connect .btn')].find(b => b.textContent.startsWith('Choose')).click(); 1")
        return first
    return start


def button(page, text):
    page.js(f"[...document.querySelectorAll('.connect button')].find(b => b.textContent === {json.dumps(text)}).click(); 1")


def test_how_far_it_is(slow):
    page = slow(8)
    page.wait(f"{CARD}?.checkVisibility() && {COUNT} === '8 of 20 songs'")
    assert page.js(TITLE) == "Reading the songs in \u201cMusic\u201d" and page.js(STATUS) == ""
    # nothing else to press that would begin a second scan
    assert page.js(BUTTONS.replace('.connect button', '.cmain button')) == ["Stop"]
    bar = "document.querySelector('.cscan [role=progressbar]')"
    assert page.js(f"['aria-valuenow', 'aria-valuemax', 'aria-valuetext'].map(k => {bar}.getAttribute(k))") == ["8", "20", "8 of 20 songs"]
    page.js("new Promise(r => setTimeout(r, 300))")
    assert page.js(f"{bar}.firstChild.offsetWidth / {bar}.offsetWidth") == pytest.approx(.4, abs=.02)
    page.js("give = Infinity; 1")
    page.wait("HD.songs?.length === 20 && !document.querySelector('.connect')")
    assert page.errors == []


def test_the_covers_are_counted_too(slow):
    page = slow(7, albums=3, each=2, cover=True)
    page.wait(f"{CARD}?.checkVisibility() && {COUNT} === '1 of 3 covers'")
    assert page.js(TITLE) == "Reading the covers in \u201cMusic\u201d"
    page.js("give = Infinity; 1")
    page.wait("HD.songs?.length === 6")


def test_stop_and_go_on(slow):
    page = slow(12)
    page.wait(f"{COUNT} === '12 of 20 songs'")
    button(page, "Stop")
    assert not page.js(f"{CARD}.checkVisibility()") and page.js(BUTTONS)[0] == "Choose your music folder"
    assert page.js(STATUS).startswith("Stopped.") and not page.js("document.querySelector('#cstatus').classList.contains('bad_')")
    page.js("give = Infinity; 1")
    page.wait(f"{KEPT}.then(n => n >= 12)")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert not page.js("HD.songs?.length") and page.js(STATUS).startswith("Stopped.")  # the end of the old scan says nothing more
    kept = page.js(KEPT)
    page.js("read.clear(); 1")
    button(page, "Choose your music folder")
    page.wait("HD.songs?.length === 20")
    assert page.js("[...read].filter(n => n.endsWith('.flac')).length") == 20 - kept and page.errors == []


def test_what_was_read_is_kept_before_the_end(slow):
    page = slow(230, each=240)
    page.wait(f"{COUNT} === '230 of 240 songs'")
    assert page.js(KEPT) >= 200  # so a tab that is closed now has not lost them


def test_back_to_the_library_ends_the_scan(slow):
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    page.js("HD.play(HD.songs, 0); document.querySelector('#srcpick').click(); 1")
    slow(5, name="Other")
    page.wait(f"give <= 0 && {CARD}.checkVisibility() && / of 20 songs$/.test({COUNT})")  # not always 5: the song that plays takes files too
    button(page, "Back to library")
    page.js("give = Infinity; new Promise(r => setTimeout(r, 500))")
    assert page.js("[HD.songs.length, HD.source.label, !!document.querySelector('.pane')]") == [2, "Music", True] and page.errors == []


def test_a_tab_ends_it_too(slow):
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    page.js("document.querySelector('#srcpick').click(); 1")
    slow(5, name="Other")
    page.wait(f"{COUNT} === '5 of 20 songs'")
    page.js("document.querySelector('#srcpick').click(); 1")  # the same screen again leaves it alone
    assert page.js(COUNT) == "5 of 20 songs" and page.js(f"{CARD}.checkVisibility()")
    page.click("#tabs .tab")
    page.js("give = Infinity; new Promise(r => setTimeout(r, 500))")
    assert page.js("[HD.songs.length, HD.source.label]") == [2, "Music"]


def test_a_phone_that_is_turned_leaves_it(slow):
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    page.js("document.querySelector('#srcpick').click(); 1")
    slow(5, name="Other")
    page.wait(f"{COUNT} === '5 of 20 songs'")
    page.size(500, 800)
    page.js("give = Infinity; 1")
    page.wait("HD.songs?.length === 20")
    assert page.js("HD.source.label") == "Other"


def test_only_the_last_folder_opens(slow):
    page = slow(5)
    page.wait(f"{COUNT} === '5 of 20 songs'")
    slow(0, each=3, name="Other")
    page.js("give = Infinity; 1")
    page.wait("HD.songs?.length === 3")
    page.js("new Promise(r => setTimeout(r, 500))")
    assert page.js("[HD.songs.length, HD.source.label]") == [3, "Other"] and page.errors == []


def test_an_error_looks_like_one(slow):
    page = slow(5)
    page.wait(f"{COUNT} === '5 of 20 songs'")
    page.js("FileSystemFileHandle.prototype.getFile = async () => { throw new DOMException('gone', 'NotFoundError') }; give = Infinity; 1")
    page.wait(f"{STATUS}.includes('drive')")
    assert page.js("document.querySelector('#cstatus').classList.contains('bad_')") and not page.js(f"{CARD}.checkVisibility()")
    assert page.js(BUTTONS)[0] == "Choose your music folder"


def test_the_time_that_is_left(slow):
    page = slow(1, each=40)
    left = f"{CARD}.querySelector('.cfoot span:last-child').textContent"
    page.wait(f"{COUNT} === '1 of 40 songs'")
    assert page.js(left) == ""  # nothing to go by yet
    page.js("window.drip = setInterval(() => give++, 200); 1")
    assert page.wait(left) in ("A few seconds left", "About 10 s left")
    page.js("clearInterval(drip); give = Infinity; 1")
    page.wait("HD.songs?.length === 40")


@pytest.mark.parametrize("size", [(360, 732), (320, 568)])
def test_under_a_finger(slow, first, size):  # noqa: F811
    first.phone(*size)
    slow(5, name="Music with a name that is rather long for a small screen")
    first.wait(f"{COUNT} === '5 of 20 songs'")
    assert first.js(f"{CARD}.querySelector('.btn').offsetHeight") >= 44
    assert first.js("document.documentElement.scrollWidth <= innerWidth && document.querySelector('.connect').scrollWidth <= innerWidth")


# ---- the folders and servers of before

ROWS = "[...document.querySelectorAll('.crecent li')].filter(e => e.checkVisibility()).map(e => e.querySelector('b').textContent)"


def test_recent_folders(slow):
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    page.js("document.querySelector('#srcpick').click(); 1")
    page.wait("!!document.querySelector('.connect .btn.go')?.textContent.startsWith('Open')")
    assert page.js(ROWS) == []  # the only one has the large button
    slow("Infinity", each=3, name="Other")
    page.wait("HD.songs?.length === 3")
    page.reload()
    page.wait("HD.songs?.length === 3")  # by itself
    page.js("document.querySelector('#srcpick').click(); 1")
    page.wait(f"{ROWS}.length")
    assert page.js(ROWS) == ["Music"] and page.text(".crecent li .m") == ["2 songs, opened today"]
    page.js("document.querySelector('.crecent .ropen').click(); 1")
    page.wait("HD.songs?.length === 2 && HD.source.label === 'Music'")
    page.js("document.querySelector('#srcpick').click(); 1")
    page.wait(f"{ROWS}.join() === 'Other'")
    page.js("document.querySelector('.crecent li > .ic').click(); 1")
    page.wait(f"{ROWS}.length === 0")
    assert page.js("document.activeElement.textContent") == "Open \u201cMusic\u201d again"  # and not lost with the row
    page.reload()
    page.wait("HD.songs?.length === 2")
    page.js("document.querySelector('#srcpick').click(); 1")
    page.wait("!!document.querySelector('.connect .btn.go')?.textContent.startsWith('Open')")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert page.js(ROWS) == [] and page.errors == []


def test_the_handle_of_a_folder_is_saved_once(slow):
    """Chrome 159 for Linux ended when a page closed while the handles were written, so that happens only for a folder that is new."""
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    page.js("document.querySelector('#srcpick').click(); 1")
    slow("Infinity", each=3, name="Other")
    page.wait("HD.songs?.length === 3")
    page.send("Page.addScriptToEvaluateOnNewDocument", source="""window.touched = []; for (const k of ['get', 'put', 'delete']) { const own = IDBObjectStore.prototype[k];
        IDBObjectStore.prototype[k] = function (...a) { const at = String(k === 'put' ? a[1] : a[0]); if (this.name === 'k' && at.startsWith('dir:')) touched.push(k); return own.apply(this, a) } }""")
    page.js("new Promise(r => setTimeout(r, 300))")
    page.reload()
    page.wait("HD.songs?.length === 3")  # by itself
    page.js("document.querySelector('#srcpick').click(); 1")
    page.wait(f"{ROWS}.join() === 'Music'")
    assert set(page.js("touched")) == {"get"}  # the folder of last time, for the start and for its button
    page.js("touched.length = 0; document.querySelector('.crecent .ropen').click(); 1")
    page.wait("HD.songs?.length === 2")
    page.js("new Promise(r => setTimeout(r, 300))")
    assert page.js("touched") == ["get"]
    # the same folder from the browser's own window is known too
    page.js("document.querySelector('#srcpick').click(); 1")
    slow("Infinity", each=3, name="Other")
    page.wait("HD.songs?.length === 3")
    page.js("document.querySelector('#srcpick').click(); new Promise(r => setTimeout(r, 300))")
    assert page.js(ROWS) == ["Music"] and set(page.js("touched")) == {"get"}
    page.js("touched.length = 0; 1")
    page.js("document.querySelector('.crecent li > .ic').click(); new Promise(r => setTimeout(r, 300))")
    assert set(page.js("touched")) <= {"get", "delete"} and page.js("touched.filter(k => k === 'delete').length") == 1 and page.errors == []


def test_recent_servers(slow):
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    page.js("""window.asked = []; const own = fetch; window.fetch = async (u, o) => { if (!String(u).startsWith('http://music.test')) return own(u, o); asked.push([String(u), o?.headers?.Authorization]);
        return String(u).includes('library.js') ? new Response('window.LIBRARY={"v":1,"built":"x","albums":[]}') : new Response('', {status: 404}) }; 1""")
    # the screen comes before the browser has saved the server, and has it all the same
    page.js("""const open_ = IDBFactory.prototype.open; IDBFactory.prototype.open = function (...a) { const q = open_.apply(this, a); if (a[0] !== 'hdplayer') return q; IDBFactory.prototype.open = open_;
        const late = {get result() { return q.result }, get error() { return q.error }}; q.onsuccess = () => setTimeout(() => late.onsuccess(), 400); return late }; 1""")
    page.js("HD.connectServer('http://music.test:80/a/', 'key').then(() => { document.querySelector('#srcpick').click(); return 1 })")
    page.wait(f"{ROWS}.length")
    assert page.js(ROWS) == ["music.test:80/a"] and page.text(".crecent li .m") == ["Server, 0 songs, opened today"]
    assert "key" not in page.js("document.querySelector('.crecent').outerHTML")
    page.js("asked.length = 0; document.querySelector('.crecent .ropen').click(); 1")
    page.wait("asked.length > 1")
    assert page.js("asked.every(([, k]) => k === 'Bearer key')")


def test_a_scan_has_the_place_of_the_recent_ones(slow):
    page = slow("Infinity", each=2)
    page.wait("HD.songs?.length === 2")
    slow_again = "document.querySelector('#srcpick').click(); 1"
    page.js(slow_again)
    slow("Infinity", each=3, name="Other")
    page.wait("HD.songs?.length === 3")
    page.js(slow_again)
    page.wait(f"{ROWS}.join() === 'Music'")
    slow(5, name="Third")
    page.wait(f"{COUNT} === '5 of 20 songs'")
    assert page.js(ROWS) == []
    button(page, "Stop")
    assert page.js(ROWS) == ["Music"]
