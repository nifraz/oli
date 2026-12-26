import json
import time

import pytest


ITEM = "#list .it"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def test_plays_are_counted(page):
    page.js("HD.play(HD.songs.filter(s => s.t === 'Pulveli'), 0)")
    song = page.js("HD.songs.find(s => s.t === 'Pulveli').i")
    count, when = page.wait(f"HD.store.get('plays', {{}})[{json.dumps(song)}]")
    assert count == 1 and abs(when - time.time()) < 60


def test_storage_full(page):
    page.js("""window.said = []; const say = HD.say; HD.say = (...t) => { said.push(t[0]); say(...t) };
        Storage.prototype.setItem = () => { throw new DOMException('full', 'QuotaExceededError') };
        HD.favourite(HD.songs[0]); HD.favourite(HD.songs[1]); HD.play(HD.songs, 0)""")
    page.wait("HD.audio.currentTime > 0")
    assert page.js("said") == ["Your changes are not being saved: this browser has no room for them."]
    assert len(page.js("HD.store.get('fav', [])")) == 2 and page.errors == []


# Now and then Chrome gives a page of a file empty storage, and forgets what that page saves. This does it to the first %d pages.
# The name of a window stays when its page is opened again, so it counts them
EMPTY = """{const n = +window.name; window.name = n + 1; if (n < %d) {const m = new Map(); Object.defineProperty(window, 'localStorage', {value: {
    get length() {return m.size}, key: i => [...m.keys()][i] ?? null, getItem: k => m.get(k) ?? null, setItem: (k, v) => {m.set(k, String(v))},
    removeItem: k => {m.delete(k)}, clear: () => m.clear()}})}}"""
OPEN = "!window.__old && !!window.HD?.songs?.length && document.readyState === 'complete' && !document.querySelector('#boot')"


def again(page, times):
    script = page.send("Page.addScriptToEvaluateOnNewDocument", source=EMPTY % times)
    page.js("window.name = ''; window.__old = 1; new Promise(r => setTimeout(r, 100))")
    page.send("Page.reload")
    page.wait(OPEN)
    page.send("Page.removeScriptToEvaluateOnNewDocument", **script)


def test_a_page_with_empty_storage_opens_again(page):
    page.js("HD.favourite(HD.songs[0])")
    again(page, 2)
    assert page.js("[window.name, HD.store.get('fav').length, document.querySelector('#msg').hidden]") == ["3", 1, True]
    page.js("HD.favourite(HD.songs[1])")
    page.reload()
    assert page.js("HD.store.get('fav').length") == 2 and page.errors == []
    assert page.js("history.state?.again") is None


def test_storage_that_stays_empty(page):
    """Not for ever: Oli opens, and says that nothing will be kept."""
    again(page, 99)
    assert page.js("window.name") == "6"
    assert page.text("#msg") == ["This browser does not give Oli what it saved, and what you change now will be lost.Open again"]
    page.js("window.name = ''; window.__old = 1; document.querySelector('#msg button').click()")
    page.wait(OPEN)
    assert page.js("window.name") == "" and page.errors == []


def test_the_very_first_time(page):
    """Empty as it should be. Oli looks once more, and that is all."""
    page.js("localStorage.clear(); HD.store.put = () => {}; Storage.prototype.setItem = () => {}")
    again(page, 0)
    assert page.js("[window.name, document.querySelector('#msg').hidden, HD.store.get('fav')]") == ["2", True, None]
    page.js("HD.favourite(HD.songs[0])")
    again(page, 0)
    assert page.js("[window.name, HD.store.get('fav').length]") == ["1", 1] and page.errors == []
