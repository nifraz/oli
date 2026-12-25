"""The drive that drops out, and folders that are new."""
import shutil

import pytest

from build_player import build
from test_tools import make

GONE = """window.gone=true;const D=FileSystemDirectoryHandle.prototype,F=FileSystemFileHandle.prototype,d_=D.getDirectoryHandle,f_=F.getFile;
D.getDirectoryHandle=function(...a){return gone?Promise.reject(new DOMException('gone','NotFoundError')):d_.apply(this,a)};F.getFile=function(...a){return gone?Promise.reject(new DOMException('gone','NotFoundError')):f_.apply(this,a)};1"""


@pytest.fixture(scope="module")
def _six(tmp_path_factory):
    root = tmp_path_factory.mktemp("six") / "lib"
    for n in range(1, 7):
        make(root, f"{n} song", (300 + 40 * n, 12))
    build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def page(_six, tmp_path, open_page):
    root = shutil.copytree(_six, tmp_path / "lib")
    p = open_page(root / "Player.html")
    p.js("HD.keepAfter=100;HD.lookEvery=200;window.said=[];HD.say=t=>said.push(t);1")
    return p.connect()


def test_this_song_and_the_next_three(page):
    page.js("HD.play(HD.songs, 1)")
    page.wait("HD.kept.length === 4")
    assert page.js("HD.kept.map(i => HD.byId.get(i).t[0]).join('')") == "2345"
    page.js("HD.step(1)")
    page.wait("HD.kept.length === 4 && !HD.kept.includes(HD.songs[1].i)")
    assert page.js("HD.kept.map(i => HD.byId.get(i).t[0]).sort().join('')") == "3456"


def test_goes_on_from_memory(page):
    page.js("HD.play(HD.songs, 0)")
    page.wait("HD.kept.length === 4 && HD.audio.currentTime > .2")
    page.js(GONE)
    page.js("HD.audio.currentTime = 5; HD.audio.onerror(); 1")  # as when the file can't be read any more
    page.wait("!HD.audio.paused && HD.audio.currentTime > 5.1")
    page.js("HD.step(1)")
    page.wait("HD.state.pos === 1 && !HD.audio.paused && HD.audio.currentTime > .2")
    assert page.js("document.querySelector('#away')") is None


def test_waits_and_goes_on(page):
    page.js("HD.keepAfter = 1e6; HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .2")
    page.js(GONE)
    page.js("HD.audio.currentTime = 4; 1")
    page.wait("HD.audio.currentTime >= 4")
    page.js("HD.audio.onerror(); 1")
    page.wait("!!document.querySelector('#away')")
    assert page.text("#away span")[0].startswith("The drive is gone. Oli goes on at 0:04 of “1 song”")
    page.js("new Promise(r => setTimeout(r, 700))")
    assert page.js("HD.state.pos") == 0 and page.js("HD.audio.paused")  # and did not run through the queue
    page.js("gone = false; 1")
    page.wait("!document.querySelector('#away') && !HD.audio.paused && HD.audio.currentTime > 4")
    assert "The drive is back." in page.js("said")


def test_stop_waiting(page):
    page.js("HD.keepAfter = 1e6; HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .2")
    page.js(GONE + ";HD.audio.onerror(); 1")
    page.wait("!!document.querySelector('#away')")
    page.click("#away .btn")
    page.js("gone = false; new Promise(r => setTimeout(r, 500))")
    assert page.js("HD.audio.paused") and page.js("document.querySelector('#away')") is None and page.errors == []


def test_one_bad_song_is_passed_over(page):
    page.js("HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > .2")
    page.js("HD.keepAfter = 1e6; HD.play(HD.songs, 5); 1")
    page.js("HD.setRepeat('all'); 1")
    page.wait("HD.audio.currentTime > .2")
    page.js("HD.audio.onerror(); 1")
    page.wait("HD.state.pos !== 5")
    assert page.js("document.querySelector('#away')") is None


def test_new_folders(page):
    root = page.html.parent
    assert page.js("HD.lookForNew()") == []
    shutil.copytree(root / "Songs", root / "Tamil/Fresh (2026)/CD1")
    (root / "_Incoming/x").mkdir(parents=True)
    shutil.copy(root / "Songs/1 song.flac", root / "_Incoming/x")
    (root / "Empty").mkdir()
    found = page.js("HD.lookForNew()")
    assert found == [{"p": "Tamil", "n": 6}]
    page.js("HD.lookForNew().then(HD.tellNew)")
    assert page.text("#newmusic span")[0].startswith("1 new folder with 6 songs: Tamil. Double-click “Update Oli”")
    page.js("[...document.querySelectorAll('#newmusic .btn')].at(-1).click()")
    page.js("HD.lookForNew().then(HD.tellNew)")
    assert page.js("document.querySelector('#newmusic')") is None and page.errors == []
