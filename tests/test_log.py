"""What was played: a database of its own, with room for a lifetime."""
import json

import pytest

LOG = "HD.store.get('log')"
READY = "HD.logs.ready.then(() => 1)"


@pytest.fixture
def page(library, open_page):
    page = open_page(library)
    page.js(READY)
    return page


def stored(page):
    """What the database holds, and not what the page has in mind."""
    return page.js("""new Promise((done, no) => { const q = indexedDB.open('olilog', 1); q.onerror = no; q.onsuccess = () => {
        const o = q.result.transaction('log').objectStore('log'), k = o.getAllKeys(), v = o.getAll();
        v.onsuccess = () => { q.result.close(); done(k.result.map((e, i) => [...e, v.result[i]])) } } })""")


def test_it_is_kept(page):
    assert page.js(LOG) is None
    page.js("HD.store.change('log', () => [[100, 'a', 60], [200, 'b', 9]]); 1")
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    page.js("HD.store.change('log', l => [...l.slice(1), [300, 'a', 7]]); 1")
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    assert stored(page) == [["", 200, "b", 9], ["", 300, "a", 7]]
    page.reload()
    page.js(READY)
    assert page.js(LOG) == [[200, "b", 9], [300, "a", 7]] and page.js("localStorage.getItem('hdplayer:log')") is None
    assert page.errors == []


def test_that_of_an_earlier_oli_comes_along(page):
    page.js("HD.store.change('log', () => [[150, 'x', 5]]); 1")
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    page.js("""localStorage.setItem('hdplayer:log', '[[100,"a",60],[200,"b",9],["junk"],null]')""")
    page.reload()
    page.js(READY)
    page.wait("!localStorage.getItem('hdplayer:log')")
    assert page.js(LOG) == [[100, "a", 60], [150, "x", 5], [200, "b", 9]] == [e[1:] for e in stored(page)]


def test_a_change_before_it_is_read(page):
    """A play that counts while the database opens must not take the place of all the others."""
    page.js("HD.store.change('log', () => [[100, 'a', 60], [200, 'b', 9]]); 1")
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    page.js("HD.logs.load(); HD.store.change('log', l => [...l, [300, 'c', 1]], []); 1")
    page.js(READY)
    assert page.js(LOG) == [[100, "a", 60], [200, "b", 9], [300, "c", 1]]
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    assert len(stored(page)) == 3


def test_a_page_that_closes_too_soon(page):
    """The database did not get it, and what was on its way is in the other storage."""
    page.js("HD.store.change('log', () => [[100, 'a', 60], [150, 'z', 1]]); 1")
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    page.js("""localStorage.setItem('hdplayer:logtail', '[[200,"b",9],[100,"a",70],[150,"z",null]]')""")
    page.reload()
    page.js(READY)
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    assert page.js(LOG) == [[100, "a", 70], [200, "b", 9]] == [e[1:] for e in stored(page)]


def test_two_tabs(page, library, open_page):
    other = open_page(library)
    other.js(READY)
    page.js("HD.store.change('log', l => [...l, [100, 'a', 60]], []); 1")
    other.wait(f"{LOG}?.length === 1")
    other.js("HD.store.change('log', l => [...l, [200, 'b', 9]], []); 1")
    page.wait(f"{LOG}.length === 2")
    # at the same moment: neither undoes the other
    for p, n in ((page, 300), (other, 400)):
        p.js(f"HD.store.change('log', l => [...l, [{n}, 'c', 1]], []); 1")
    for p in (page, other):
        p.wait(f"{LOG}.length === 4")
    assert len(stored(page)) == 4


def test_without_a_database(page):
    """Then it is where it once was, and the oldest go."""
    page.js("indexedDB.open = () => { throw Error('no') }; HD.logs.db = null; HD.logs.load(); 1")
    page.js(READY)
    page.js("HD.store.change('log', () => Array.from({length: 20005}, (_, n) => [n, 'a', 1])); 1")
    assert page.js(f"[{LOG}.length, {LOG}[0][0], JSON.parse(localStorage.getItem('hdplayer:log')).length]") == [20000, 5, 20000]


def test_a_hundred_thousand_plays(page):
    page.js("HD.store.change('log', () => Array.from({length: 100000}, (_, n) => [1e9 + n * 300, HD.songs[n % HD.songs.length].i, 200])); 1")
    page.wait("new Promise(r => { const q = indexedDB.open('olilog', 1); q.onsuccess = () => { const c = q.result.transaction('log').objectStore('log').count(); c.onsuccess = () => { q.result.close(); r(c.result === 100000) } } })")
    ms = page.js("(() => { const t = performance.now(); HD.store.change('log', l => [...l, [2e9, 'a', 1]]); return performance.now() - t })()")
    assert ms < 60  # with each song that is played
    page.reload()
    page.js(READY)
    assert page.js(f"{LOG}.length") == 100001


@pytest.mark.parametrize("mine,theirs,want", [
    # (plays, log), (plays, log), plays: what each device heard by itself adds up
    (([3, 300], [100, 200, 300]), ([5, 900], [500, 600, 700, 800, 900]), [8, 900]),
    (([3, 300], [100, 200, 300]), ([3, 300], [100, 200, 300]), [3, 300]),  # the same ones
    (([4, 300], [200, 300]), ([5, 400], [200, 300, 400]), [5, 400]),  # two from before there was a log, in both
    (([4, 300], []), ([7, 400], []), [7, 400]),
    (None, ([2, 200], [100, 200]), [2, 200])])
def test_plays_of_two_devices(page, mine, theirs, want):
    data = {"app": "hd-player", "v": 2}
    if mine:
        page.js(f"HD.store.change('plays', () => ({{a: {json.dumps(mine[0])}}})); HD.store.change('log', () => {json.dumps([[t, 'a', 9] for t in mine[1]])}); 1")
    data.update(plays={"a": theirs[0]}, log=[[t, "a", 9] for t in theirs[1]])
    assert page.js(f"HD.importData({json.dumps(data)}, 'merge')").startswith("Imported")
    assert page.js("HD.store.get('plays').a") == want
