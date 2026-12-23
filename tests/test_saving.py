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
