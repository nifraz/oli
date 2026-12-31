"""Playlists and albums that are kept on this device: what comes into them is downloaded, and what leaves them goes."""
import json

import pytest

from test_hosted import SAID, STORED, music, page, plain, server, web  # noqa: F401

FAST = "HD.offline.wait = 100; HD.store.change('settings', s => ({...s, offlineFmt: 'orig'}), {});"
HAVE = "HD.offline.ids().map(i => HD.byId.get(i)?.t || i).sort()"
KEEPS = f"(async () => JSON.stringify(await {STORED}('meta', 'kept') || []))()"


def rest(page):
    """Long enough for an update that should not come, or should change nothing."""
    page.js("new Promise(r => setTimeout(r, 600))")
    page.wait("!HD.offline.busy()")


def has(page, *titles):
    page.wait(f"JSON.stringify({HAVE}) === {json.dumps(json.dumps(sorted(titles), separators=(',', ':'), ensure_ascii=False))} && !HD.offline.busy()", 20)


def songs(*titles):
    return f"{json.dumps(titles)}.map(t => HD.songs.find(s => s.t === t))"


def make(page, name, *titles, keep=True):
    page.js(f"HD.addToList({json.dumps(name)}, {songs(*titles)})" + (f"; HD.offline.keep('list', {json.dumps(name)}); 1" if keep else ""))


def again(page):
    page.reload()
    page.wait("HD.songs?.length === 5 && HD.offline.ready")
    page.js(SAID + ";" + FAST + "HD.offline.soon(); 1")


@pytest.fixture
def kept(page):
    """"Drive" with Two and Three, kept here."""
    page.js(FAST)
    make(page, "Drive", "Two", "Three")
    has(page, "Two", "Three")
    return page


# ---- what comes and goes

def test_a_new_song_comes_and_one_that_left_goes(kept):
    kept.js("said.length = 0")
    make(kept, "Drive", "Five", keep=False)
    has(kept, "Two", "Three", "Five")
    kept.js("HD.removeFromList('Drive', [0])")
    has(kept, "Three", "Five")
    assert [t for t in kept.js("said") if "device" in t] == ["Updated on this device: 1 song added.", "Updated on this device: 1 song removed."] and kept.errors == []


def test_what_changed_while_oli_was_closed(kept):
    kept.js(f"HD.offline.wait = 1e8; HD.addToList('Drive', {songs('Five')}); HD.removeFromList('Drive', [0]); 1")
    again(kept)
    has(kept, "Three", "Five")


def test_songs_you_downloaded_stay(page):
    """Only what Oli fetched for a playlist goes with it."""
    page.js(FAST + f"HD.offline.download({songs('Two')}); 1")
    has(page, "Two")
    make(page, "Drive", "Two", "Three", "Five")
    has(page, "Two", "Three", "Five")
    page.js(f"HD.offline.download({songs('Three')}); 1")  # there already, and now it is wanted for itself
    rest(page)
    page.js("HD.removeFromList('Drive', [0, 1, 2])")
    has(page, "Two", "Three")


def test_a_song_in_two_of_them(kept):
    make(kept, "Rain", "Three", "Five")
    has(kept, "Two", "Three", "Five")
    kept.js("HD.removeFromList('Drive', [0, 1])")
    has(kept, "Three", "Five")


def test_the_song_that_plays_stays_until_it_is_over(kept):
    kept.js("HD.play(HD.songs, HD.songs.findIndex(s => s.t === 'Two'))")
    kept.js("HD.removeFromList('Drive', [0, 1])")
    has(kept, "Two")
    kept.js("HD.play(HD.songs, HD.songs.findIndex(s => s.t === 'Five')); HD.offline.soon(); 1")
    has(kept)


def test_removed_by_hand_it_does_not_come_back(kept):
    kept.js(f"HD.offline.remove({songs('Two')}).then(() => HD.offline.soon()); 1")
    has(kept, "Three")
    rest(kept)
    has(kept, "Three")
    kept.js(f"HD.offline.download({songs('Two')}); 1")
    has(kept, "Two", "Three")


# ---- nothing goes only because something is missing

def test_the_library_is_not_there(kept):
    """As when the drive of the server is not connected."""
    kept.js("HD.store.change('rules', () => [{name: 'Deva', all: true, when: [{f: 'c', op: 'is', v: 'Deva'}]}], []); HD.offline.keep('rule', 'Deva'); 1")
    all_five = kept.js("HD.songs.map(s => s.t)")
    has(kept, *all_five)
    kept.js("""(async () => { const w = {}; new Function('window', await (await fetch('_Player/library.js')).text())(w); const l = w.LIBRARY;
        l.albums[0].s = l.albums[0].s.slice(1, 2); HD.mountLibrary(l, {}); HD.offline.soon() })()""")
    kept.wait("HD.songs.length === 1")
    rest(kept)
    assert kept.js("HD.offline.count()") == 5


def test_playlists_that_the_browser_lost(kept):
    """The songs stay, and Settings says so and lets go of them."""
    kept.js("localStorage.removeItem(Object.keys(localStorage).find(k => k.endsWith('lists')))")
    again(kept)
    rest(kept)
    has(kept, "Two", "Three")
    kept.js("HD.settings('data')")
    assert "not among your playlists now" in kept.text("#offbox .kept_")[0]


def test_another_profile_or_server(kept):
    """What is kept for somebody else is neither changed nor lost."""
    kept.js("""new Promise(r => { const q = indexedDB.open('hdoffline'); q.onsuccess = () => { const t = q.result.transaction('meta', 'readwrite'), o = t.objectStore('meta'), g = o.get('kept');
        g.onsuccess = () => o.put(g.result.map(e => ({...e, who: 'another'})), 'kept'); t.oncomplete = () => { q.result.close(); r(1) } } })""")
    kept.js("HD.offline.wait = 1e8; HD.removeFromList('Drive', [0, 1]); 1")
    again(kept)
    rest(kept)
    has(kept, "Two", "Three")


# ---- names and rules

def test_a_new_name(kept):
    kept.js("HD.store.change('lists', ls => ls.map(l => ({...l, name: 'Road'})), [])")
    rest(kept)
    has(kept, "Two", "Three")
    make(kept, "Road", "Five", keep=False)
    has(kept, "Two", "Three", "Five")


def test_a_deleted_playlist_takes_its_songs_along(kept):
    kept.js("HD.store.change('lists', () => [], [])")
    has(kept)
    assert kept.js(KEEPS) == "[]"


def test_a_list_from_rules(page):
    page.js(FAST + f"HD.love({songs('Two')}, true); HD.store.change('rules', () => [{{name: 'Loved', all: true, when: [{{f: 'fav', op: 'is', v: true}}]}}], []); HD.offline.keep('rule', 'Loved'); 1")
    has(page, "Two")
    page.js(f"HD.love({songs('Five')}, true); HD.love({songs('Two')}, false)")
    has(page, "Five")


def test_a_few_songs_in_any_order_are_not_new_ones_each_time(page):
    page.js(FAST + "HD.store.change('rules', () => [{name: 'Some', all: true, when: [], order: 'random', limit: 2}], []); HD.offline.keep('rule', 'Some'); 1")
    page.wait("HD.offline.count() === 2 && !HD.offline.busy()", 20)
    had = page.js(HAVE)
    for _ in range(4):
        page.js("HD.offline.update()")
        assert page.js(HAVE) == had


def test_an_album(page):
    page.js(FAST + "HD.offline.keep('al', HD.albums[0].p); 1")
    page.wait("HD.offline.count() === 5 && !HD.offline.busy()", 20)
    page.js("HD.settings('data')")
    assert "Aasai" in page.text("#offbox .kept_")[0] and "5 of 5 songs" in page.text("#offbox .kept_")[0]


# ---- room and mobile data

def test_no_more_than_the_limit(kept):
    size = kept.js("HD.offline.totalBytes()")
    kept.js(f"HD.store.change('settings', s => ({{...s, offlineMax: {size * 1.2 / 1024 ** 3}}}), {{}}); said.length = 0")
    make(kept, "Drive", "Five", keep=False)
    rest(kept)
    has(kept, "Two", "Three")
    kept.js("HD.settings('data')")
    assert "2 of 3 songs" in kept.text("#offbox .kept_")[0] and "full" in " ".join(kept.text("#offbox"))
    kept.js("HD.store.change('settings', s => ({...s, offlineMax: 0}), {}); HD.offline.soon(); 1")  # no limit
    has(kept, "Two", "Three", "Five")


def test_mobile_data_waits(kept):
    kept.js("Object.defineProperty(navigator, 'connection', {configurable: true, value: {type: 'cellular'}})")
    make(kept, "Drive", "Five", keep=False)
    rest(kept)
    has(kept, "Two", "Three")
    kept.js("HD.removeFromList('Drive', [0])")  # this needs no network
    has(kept, "Three")
    kept.js("HD.settings('data')")
    assert "Wi-Fi" in " ".join(kept.text("#offbox"))
    kept.js("[...document.querySelectorAll('#offbox button')].find(b => b.textContent === 'Update now').click()")
    has(kept, "Three", "Five")


def test_asks_before_a_big_update_when_the_browser_does_not_tell(kept):
    kept.js("Object.defineProperty(navigator, 'connection', {configurable: true, value: undefined}); HD.offline.askFrom = 1; HD.offline.mobile = () => true")
    make(kept, "Drive", "Five", keep=False)
    kept.wait("!!document.querySelector('#dlask')")
    assert "1 new song" in kept.text("#dlask")[0]
    has(kept, "Two", "Three")
    kept.js("[...document.querySelectorAll('#dlask button')].find(b => b.textContent === 'Download').click()")
    has(kept, "Two", "Three", "Five")


# ---- where it is

def drive(page):
    page.js("HD.ui.show('lists')")
    page.wait("[...document.querySelectorAll('.li')].some(r => r.textContent.includes('Drive'))")
    page.js("[...document.querySelectorAll('.li')].find(r => r.textContent.includes('Drive')).dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 200, clientY: 200}))")


def test_from_the_menu_of_a_playlist(page):
    page.js(FAST)
    make(page, "Drive", "Two", keep=False)
    drive(page)
    page.choose("Keep on this device")
    has(page, "Two")
    page.wait("!!document.querySelector('.li .keeps')")
    drive(page)
    assert "Keep on this device" not in page.menu()
    page.choose("Stop keeping it on this device\u2026")
    page.wait("document.querySelector('#dlg').open")
    page.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Remove the songs').click()")
    has(page)
    page.wait("!document.querySelector('.li .keeps')")
    assert page.js(KEEPS) == "[]" and page.errors == []


def test_stop_and_leave_the_songs(kept):
    kept.js("HD.settings('data'); [...document.querySelectorAll('#offbox .kept_ button')].at(-1).click()")
    kept.wait("document.querySelector('#dlg').open")
    kept.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Leave the songs').click()")
    kept.wait("!document.querySelector('#offbox .kept_')")
    kept.js("HD.removeFromList('Drive', [0, 1])")
    rest(kept)
    has(kept, "Two", "Three")


def test_clear_downloads_ends_it(kept):
    kept.js("HD.offline.clearAll()")
    rest(kept)
    has(kept)
    assert kept.js(KEEPS) == "[]"


def test_in_the_menu_of_a_whole_album(page):
    page.js(FAST + "HD.ui.show('albums')")
    items = page.js("HD.offline.items(HD.albums[0].s).map(i => i.t)")
    assert "Keep on this device" in items and "Keep on this device" not in page.js("HD.offline.items(HD.albums[0].s.slice(0, 2)).map(i => i.t)")


def test_not_offered_without_a_secure_address(plain):
    make(plain, "Drive", "Two", keep=False)
    drive(plain)
    assert "Keep on this device" not in plain.menu()
