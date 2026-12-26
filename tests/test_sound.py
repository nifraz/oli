"""The sound tools: songs opened through the folder, and what happens when that goes wrong."""
import pytest

from build_player import build

WRONG = "That is not the music folder. Choose the one that holds Player.html."
PEAK = """(() => { const a = HD.sound.analyser, d = new Float32Array(a.fftSize); a.getFloatTimeDomainData(d); return Math.max(...d.map(Math.abs)) })()"""


@pytest.fixture
def tones(make_flac, tmp_path):
    """Six songs of 12 seconds."""
    root = tmp_path / "lib"
    for n in range(1, 7):
        make_flac(root / "Tones" / f"0{n}.flac", freq=200 * n, seconds=12, ALBUM="Tones", TITLE=f"T{n}", TRACKNUMBER=n)
    build(root, progress=lambda *_: None)
    return root / "Player.html"


@pytest.fixture
def page(tones, open_page):
    page = open_page(tones)
    page.js("window.said = []; const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) }")
    return page


def ticking(page):
    page.wait("!HD.audio.paused && HD.audio.currentTime > .1")


def test_connect_while_playing(page):
    page.js("HD.play(HD.songs, 1)")
    ticking(page)
    page.js("HD.audio.currentTime = 5")
    page.wait("HD.audio.currentTime > 5.2")
    page.js("window.before = [performance.now(), HD.audio.currentTime]")
    page.connect()
    page.wait("!HD.audio.paused && HD.audio.src.startsWith('blob:') && HD.audio.currentTime > 5.2")
    lost = page.js("(performance.now() - before[0]) / 1000 - (HD.audio.currentTime - before[1])")
    assert -.05 <= lost <= 3 and page.js("HD.audio.currentTime >= before[1] - .05")
    page.wait(f"{PEAK} > .01")
    assert page.js("[HD.state.pos, HD.state.queue.length, HD.players.length]") == [1, 6, 2] and page.errors == []


def test_place_is_kept_when_connecting_while_paused(page):
    page.js("HD.play(HD.songs, 0)")
    ticking(page)
    page.js("HD.toggle(); HD.audio.currentTime = 7")
    page.connect()
    page.wait("HD.audio.readyState >= 1 && Math.abs(HD.audio.currentTime - 7) < .1")
    assert page.js("HD.audio.paused") is True


def test_wrong_folder(page, tmp_path):
    (tmp_path / "other").mkdir()
    page.js("HD.play(HD.songs, 0)")
    ticking(page)
    page.drop(tmp_path / "other")
    page.wait("said.length")
    assert page.js("said") == [WRONG] and page.js("[HD.sound.on, HD.audio.paused]") == [False, False]


def test_dropping_a_file_does_nothing(page, tones):
    page.drop(tones.parent / "Tones/01.flac")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert page.js("[HD.sound.on, HD.songs.length]") == [False, 6] and page.errors == []


def stand_in(page, answer):
    """The remembered folder, with a chosen answer to the browser's question."""
    page.js("""new Promise(done => { const q = indexedDB.open('hdplayer', 1); q.onsuccess = () => {
        const g = q.result.transaction('k').objectStore('k').get('folder'); g.onsuccess = () => { window.real = g.result; done() } } })""")
    assert page.js("real.kind") == "directory"
    page.js(f"""window.asked = 0; HD.sound.handle = {{kind: 'directory', getDirectoryHandle: n => real.getDirectoryHandle(n),
        getFileHandle: n => real.getFileHandle(n), queryPermission: async () => 'prompt', requestPermission: async o => {{ asked++; return '{answer}' }}}}""")


@pytest.fixture
def returned(page):
    """The page opened again after a browser restart: the folder is remembered, the permission isn't."""
    page.connect()
    page.send("Page.addScriptToEvaluateOnNewDocument", source="FileSystemHandle.prototype.queryPermission = async () => 'prompt'")
    page.reload()
    page.wait("!!HD.sound.handle")
    page.js("window.said = []; const say = HD.say; HD.say = (t, ...x) => { said.push(t); say(t, ...x) }")
    assert page.js("HD.sound.on") is False
    return page


def test_remembered_and_granted(returned):
    page = returned
    stand_in(page, "granted")
    page.js("HD.play(HD.songs, 2)")
    page.wait("HD.sound.on && HD.audio.src.startsWith('blob:')")
    ticking(page)
    assert page.js("[asked, HD.state.pos]") == [1, 2]


def test_remembered_and_denied(returned):
    page = returned
    stand_in(page, "denied")
    page.js("HD.play(HD.songs, 2)")
    ticking(page)
    assert page.js("said") == ["Playing without the sound tools, because the browser may not read the folder."]
    page.js("HD.play(HD.songs, 0)")
    ticking(page)
    assert page.js("[asked, HD.sound.on, HD.audio.src.startsWith('file:')]") == [1, False, True]


def test_without_a_press(returned):
    page = returned
    stand_in(page, "granted")
    page.js("Object.defineProperty(navigator, 'userActivation', {value: {isActive: false}}); HD.play(HD.songs, 0)")
    ticking(page)
    assert page.js("[asked, HD.sound.on]") == [0, False]


def test_permission_that_lasts(page):
    """Chrome can allow a folder on every visit. Then nobody has to press anything."""
    page.connect()
    page.reload()
    page.wait("HD.sound.on")


SLOW = """(() => { const real = FileSystemFileHandle.prototype.getFile;
    FileSystemFileHandle.prototype.getFile = async function () { const f = await real.call(this); await new Promise(r => setTimeout(r, 200)); return f } })()"""


def test_fast_clicks(page):
    page.connect()
    page.js(SLOW)
    page.js("""window.on = new Set(); setInterval(() => HD.players.forEach(a => { if (!a.paused && a.currentTime > 0) on.add(a.u) }), 10);
        HD.play(HD.songs, 0); setTimeout(() => HD.play(HD.songs, 1), 20); setTimeout(() => HD.play(HD.songs, 2), 40)""")
    page.wait("on.size")
    page.js("new Promise(r => setTimeout(r, 600))")
    assert page.js("[[...on].map(u => u.split('/').pop()), HD.state.pos]") == [["03.flac"], 2]


def test_pause_while_a_song_opens(page):
    page.connect()
    page.js(SLOW)
    page.js("HD.play(HD.songs, 0)")
    assert page.js("document.querySelector('#pp').tip") == "Pause"
    page.js("HD.toggle(); new Promise(r => setTimeout(r, 500))")
    assert page.js("HD.audio.paused") is True and page.js("document.querySelector('#pp').tip") == "Play"
    page.js("HD.toggle()")
    ticking(page)


def test_folder_goes_away(page, tones):
    page.connect()
    (tones.parent / "Tones").rename(tones.parent / "Unplugged")
    page.js("HD.play(HD.songs, 0)")
    page.wait("said.at(-1) === 'Three songs in a row would not play. Is the drive connected?'")
    assert page.js("[HD.state.queue.length, HD.audio.paused]") == [6, True] and page.errors == []
    (tones.parent / "Unplugged").rename(tones.parent / "Tones")
    page.click("#pp")
    ticking(page)


def test_blobs_are_freed(page):
    page.js("""window.blobs = new Set(); const make = URL.createObjectURL, free = URL.revokeObjectURL;
        URL.createObjectURL = b => { const u = make.call(URL, b); blobs.add(u); return u }; URL.revokeObjectURL = u => { blobs.delete(u); free.call(URL, u) }""")
    page.connect()
    for n in (0, 1, 2, 3, 4, 5, 0, 1, 2, 3):
        page.js(f"HD.play(HD.songs, {n})")
        ticking(page)
    assert 1 <= page.js("blobs.size") <= 2


def test_level_with_tools(page):
    page.connect()
    page.js("HD.songs[0].ra = -6; HD.play(HD.songs, 0)")
    ticking(page)
    page.set("#vol", 50)
    assert page.js("HD.audio.volume") == pytest.approx(.501, abs=.01)
    page.wait("Math.abs(HD.sound.master.gain.value - .25) < .005")
    page.click("#volb")
    page.wait("HD.sound.master.gain.value < .001")
    page.click("#volb")
    page.wait("Math.abs(HD.sound.master.gain.value - .25) < .005")


def test_turning_on_from_settings(page):
    page.js("window.showDirectoryPicker = async () => { throw new DOMException('closed', 'AbortError') }; document.querySelector('#tools').click()")
    page.js("new Promise(r => setTimeout(r, 100))")
    assert page.js("said") == []
    page.js("window.showDirectoryPicker = undefined; document.querySelector('#tools').click()")
    page.wait("said.length")
    assert page.js("said") == ["The sound tools need Chrome or Edge."]
    page.connect()
    assert page.text("#tools") == ["On"]


def test_place_is_kept_when_closed_while_opening(page):
    page.connect()
    page.js("HD.play(HD.songs, 0)")
    ticking(page)
    page.js("HD.audio.currentTime = 6")
    page.wait("HD.audio.currentTime > 6.1")
    page.reload()
    page.js("dispatchEvent(new Event('pagehide'))")
    assert page.js("HD.store.get('place').t") > 5.9


def test_place_is_kept_when_closed_just_before_the_jump(page):
    """The browser knows the length of the song, and is about to tell the player, which then goes to the place."""
    page.connect()
    page.js("HD.play(HD.songs, 0)")
    ticking(page)
    page.js("HD.audio.currentTime = 6")
    page.wait("HD.audio.currentTime > 6.1")
    page.send("Page.addScriptToEvaluateOnNewDocument", source="""const add = EventTarget.prototype.addEventListener; EventTarget.prototype.addEventListener = function(type, f, o) {
        return add.call(this, type, type !== 'loadedmetadata' ? f : function(e) { if (!window.saved && window.HD) { const at = this.currentTime; dispatchEvent(new Event('pagehide')); window.saved = [at, HD.store.get('place').t] } return f.call(this, e) }, o) }""")
    page.reload()
    at, saved = page.wait("window.saved")
    assert at == 0 and saved > 5.9
    page.wait("HD.audio.currentTime > 5.9")


def forget(page, answer="granted"):
    """The browser takes the permission back while the page is open."""
    page.js(f"""window.asked = 0; window.taken = true; const real = HD.sound.handle, no = () => {{ throw new DOMException('no', 'NotAllowedError') }};
        HD.sound.handle = {{kind: 'directory', getDirectoryHandle: async n => taken ? no() : real.getDirectoryHandle(n), getFileHandle: async n => taken ? no() : real.getFileHandle(n),
            queryPermission: async () => 'prompt', requestPermission: async () => {{ asked++; taken = '{answer}' !== 'granted'; return '{answer}' }}}}""")


def test_permission_taken_back(page):
    page.connect()
    page.js("HD.play(HD.songs, 0)")
    ticking(page)
    forget(page)
    page.js("Object.defineProperty(navigator, 'userActivation', {configurable: true, value: {isActive: false}}); HD.step(1)")
    page.wait("!HD.sound.on")
    ticking(page)
    assert page.js("[HD.state.pos, asked, HD.audio.src.startsWith('file:'), document.querySelector('#tools').disabled]") == [1, 0, True, False]
    assert page.js("said.at(-1)") == "The browser no longer lets the page read your folder, so the sound tools are off until you press Play again."
    page.js("delete navigator.userActivation; HD.toggle()")
    page.tap("#pp")
    page.wait("HD.sound.on && HD.audio.src.startsWith('blob:')")
    ticking(page)
    assert page.js("asked") == 1 and all("DataCloneError" in e for e in page.errors)  # only the stand-in can't be stored


def test_remembered_folder_is_gone(returned):
    page = returned
    page.js("""window.picks = 0; window.showDirectoryPicker = async () => { picks++; throw new DOMException('', 'AbortError') };
        const gone = async () => { throw new DOMException('gone', 'NotFoundError') };
        HD.sound.handle = {kind: 'directory', getDirectoryHandle: gone, requestPermission: async () => 'granted', queryPermission: async () => 'granted'}""")
    page.js("HD.play(HD.songs, 0)")
    page.wait("said.length")
    assert page.js("said") == ["Playing without the sound tools, because the music folder is not where it was. Choose it again in Settings."]
    page.js("HD.play(HD.songs, 1)")
    ticking(page)
    assert page.js("said.length") == 1  # it says so once
    page.click("#tools")
    page.wait("picks === 1")
