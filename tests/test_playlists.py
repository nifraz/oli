"""Playlists, the queue, lyrics, and everything saved in the browser."""
import json
import shutil
import time

import pytest

from build_player import build

ROW = ".pane[data-k=songs] .tr"
LIST = ".pane[data-k=lists] .li"
QUEUE = ".pane[data-k=queue] .qi"
AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey').s"
NOW = "HD.state.queue[HD.state.pos]?.t"
quiet = {"progress": lambda *_: None}


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said = []; const say = HD.say; HD.say = (...t) => { said.push(t[0]); say(...t) }; HD.ask = async (q, v) => window.answer ?? v")
    return p


def song(page, title):
    return page.js(f"HD.songs.find(s => s.t === {json.dumps(title)}).i")


def lists(page):
    return {x["name"]: [s["t"] for s in x["songs"]] for x in page.js("HD.store.get('lists', [])")}


def make(page, name, *titles):
    page.js(f"HD.addToList({json.dumps(name)}, {json.dumps(titles)}.map(t => HD.songs.find(s => s.t === t)))")


def show(page, name, kind="list"):
    page.js(f"HD.setSource({{kind: {json.dumps(kind)}, name: {json.dumps(name)}}})")


def cells(page, column="t"):
    return page.text(f"{ROW} [data-c={column}]")


def queue(page):
    return page.js("HD.state.queue.map(s => s.t)")


def choose(page, text):
    page.choose(text)


def names(page):
    return page.text(f"{LIST} .cut")


def open_list(page, name, button="left"):
    page.js("HD.ui.show('lists')")
    page.tap(LIST, names(page).index(name), button=button)


# ---- playlists ----

def test_playlist_from_menus(page):
    page.js("answer = 'Rain'; HD.only('al', HD.albums.find(a => a.t === 'Aasai').p)")
    page.tap(ROW, 0, button="right")
    choose(page, "New playlist…")
    page.wait("HD.store.get('lists', []).length === 1")
    page.click(".pane[data-k=songs] .add")
    choose(page, "Rain")
    assert lists(page) == {"Rain": ["Pulveli", "Pulveli", "Meenamma", "Shockadikkudhu"]}


def test_open_playlist(page):
    make(page, "Rain", "Snehithane", "Pulveli", "Meenamma")
    page.js("HD.setPick('c', 'deva')")
    open_list(page, "Rain")
    assert cells(page) == ["Snehithane", "Pulveli", "Meenamma"] and page.text("#chips button") == ["Playlist: Rain"]
    page.js("HD.setPick('c', 'deva')")
    assert cells(page) == ["Pulveli", "Meenamma"]
    page.set("#q", "meena")
    assert cells(page) == ["Meenamma"]
    page.click("#chips button")
    assert len(cells(page)) == 8 and page.js("document.querySelector('#q').value") == ""


def test_playlist_panel(page):
    make(page, "Rain", "Pulveli", "Snehithane", "Meenamma")
    page.js("HD.ui.show('lists')")
    assert names(page)[-1] == "Rain" and page.text(f"{LIST} .num")[-1] == "3"
    page.js("answer = 'Monsoon'")
    open_list(page, "Rain", button="right")
    choose(page, "Rename…")
    page.wait("HD.store.get('lists')[0].name === 'Monsoon'")
    assert names(page)[-1] == "Monsoon"
    open_list(page, "Monsoon")
    page.tap(LIST, len(names(page)) - 1, clicks=2)
    page.wait("HD.state.queue.length === 3 && HD.audio.currentTime > 0")
    open_list(page, "Monsoon", button="right")
    choose(page, "Delete")
    assert lists(page) == {} and "Monsoon" not in names(page) and len(cells(page)) == 8
    page.click("#msg button")
    assert lists(page) == {"Monsoon": ["Pulveli", "Snehithane", "Meenamma"]} and "Monsoon" in names(page)


def test_renaming_the_open_playlist(page):
    make(page, "Rain", "Pulveli")
    open_list(page, "Rain")
    page.js("answer = 'Monsoon'")
    open_list(page, "Rain", button="right")
    choose(page, "Rename…")
    page.wait("HD.store.get('lists')[0].name === 'Monsoon'")
    assert cells(page) == ["Pulveli"] and page.text("#chips button") == ["Playlist: Monsoon"]


def test_export_playlist(page):
    make(page, "Rain: 1", "Pulveli")
    page.js("window.saved = null; HD.save = (name, text) => saved = [name, text]")
    open_list(page, "Rain: 1", button="right")
    choose(page, "Export as .m3u8")
    assert page.js("saved")[0] == "Rain_ 1.m3u8" and page.js("saved")[1].startswith("#EXTM3U")


def test_playlist_names(page):
    make(page, "Rain", "Pulveli")
    page.js("HD.ui.show('lists'); answer = 'Rain'")
    page.click(".pane[data-k=lists] .new")
    page.wait("HD.store.get('lists', []).length === 2")
    assert list(lists(page)) == ["Rain", "Rain (2)"]
    page.js("answer = '   '")
    page.click(".pane[data-k=lists] .new")
    page.js("new Promise(r => setTimeout(r, 100))")
    assert len(lists(page)) == 2


def test_empty_playlist_says_what_to_do(page):
    page.js("HD.addToList('Rain', [])")
    show(page, "Rain")
    assert page.text(".pane[data-k=songs] .none p") == ["This playlist is empty. Right-click songs to add them."]


def test_same_song_twice(page):
    make(page, "Rain", "Pulveli", "Meenamma", "Pulveli")
    show(page, "Rain")
    page.tap(ROW, 2)
    assert page.js(f"document.querySelectorAll('{ROW}.sel').length") == 1
    page.press("Delete")
    assert lists(page) == {"Rain": ["Pulveli", "Meenamma"]} and cells(page) == ["Pulveli", "Meenamma"]
    page.click("#msg button")
    assert lists(page) == {"Rain": ["Pulveli", "Meenamma", "Pulveli"]}
    page.tap(ROW, 2)
    page.press("ArrowUp", alt=True)
    page.press("ArrowUp", alt=True)
    assert lists(page) == {"Rain": ["Pulveli", "Pulveli", "Meenamma"]}
    assert page.js(f"[...document.querySelectorAll('{ROW}')].map(r => r.classList.contains('sel'))") == [True, False, False]


def test_remove_from_the_menu(page):
    make(page, "Rain", "Pulveli", "Meenamma", "Snehithane")
    show(page, "Rain")
    page.tap(ROW, 0)
    page.tap(ROW, 2, ctrl=True)
    page.tap(ROW, 2, button="right")
    choose(page, "Remove from this playlist")
    assert lists(page) == {"Rain": ["Meenamma"]}


def test_moving_needs_own_order(page):
    make(page, "Rain", "Pulveli", "Meenamma", "Snehithane")
    show(page, "Rain")
    page.drag(ROW, 2, ROW, 0, y=.1)
    assert cells(page) == ["Snehithane", "Pulveli", "Meenamma"] == lists(page)["Rain"]
    page.drag(ROW, 0, ROW, 1, y=.9)
    assert lists(page)["Rain"] == ["Pulveli", "Snehithane", "Meenamma"]
    page.js("HD.sortBy('t')")
    page.tap(ROW, 1)
    page.press("ArrowUp", alt=True)
    page.drag(ROW, 2, ROW, 0, y=.1)
    assert lists(page)["Rain"] == ["Pulveli", "Snehithane", "Meenamma"]
    assert page.js("said.at(-1)") == "To move songs, go back to the playlist's own order: click the sorted column until its arrow is gone, and remove any filter or search."
    page.js("HD.sortBy('t'); HD.sortBy('t'); HD.setPick('c', 'deva')")
    page.tap(ROW, 1)
    page.press("ArrowUp", alt=True)
    assert lists(page)["Rain"] == ["Pulveli", "Snehithane", "Meenamma"]


def test_songs_of_the_library_cannot_be_dragged(page):
    page.drag(ROW, 2, ROW, 0, y=.1)
    page.tap(ROW, 2)
    page.press("Delete")
    assert len(cells(page)) == 8 and page.errors == []


def test_missing_song(own_library, open_page):
    page = open_page(own_library)
    make(page, "Rain", "Pulveli", "Meenamma")
    (own_library.parent / "Tamil/1990s/Aasai (1995)/02 - s.flac").unlink()
    build(own_library.parent, accept_removals=True, **quiet)
    page.reload()
    show(page, "Rain")
    assert cells(page) == ["Pulveli", "Meenamma"] and page.text(f"{ROW}.gone [data-c=t]") == ["Meenamma"]
    page.tap(ROW, 1)
    assert page.text("#det h3") == ["Meenamma"] and page.errors == []
    page.tap(ROW, 1, clicks=2)
    page.click(".pane[data-k=songs] .play")
    assert queue(page) == ["Pulveli"]
    page.tap(ROW, 1)
    page.press("Delete")
    assert lists(page) == {"Rain": ["Pulveli"]}


# ---- smart lists and saved searches ----

def test_smart_lists(page):
    now = int(time.time())
    ids = [song(page, t) for t in ("Pulveli", "Meenamma", "Snehithane")]
    page.js(f"HD.store.change('plays', () => ({{ {ids[0]!r}: [5, {now - 50}], {ids[1]!r}: [9, {now - 90}], {ids[2]!r}: [1, {now}] }}))")
    page.js("HD.favourite(HD.songs.find(s => s.t === 'Pachai Nirame')); HD.ui.show('lists')")
    assert names(page) == ["Favourites", "Recently added", "Recently played", "Most played", "Never played", "Often skipped", "With bookmarks or notes", "New playlist…"]
    want = {"Favourites": ["Pachai Nirame"], "Most played": ["Meenamma", "Pulveli", "Snehithane"], "Recently played": ["Snehithane", "Pulveli", "Meenamma"]}
    for name, titles in want.items():
        open_list(page, name)
        assert cells(page) == titles, name
    open_list(page, "Never played")
    assert len(cells(page)) == 5
    open_list(page, "Recently added")
    assert len(cells(page)) == 8


def test_favourites_list_follows_the_hearts(page):
    show(page, "Favourites", "smart")
    assert page.text(".pane[data-k=songs] .none p") == ["Press the heart on a song to keep it here."]
    page.js("HD.favourite(HD.songs[0])")
    assert len(cells(page)) == 1


def test_old_saved_search(page):
    page.js("HD.store.change('smart', () => [{name: 'Old', view: 'a', sort: '0', q: 'deva'}])")
    page.js("HD.setPick('dec', '2000s')")
    open_list(page, "Old")
    assert page.js("document.querySelector('#q').value") == "deva" and cells(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"]


def test_saved_search_with_filters(page):
    page.js("HD.setPick('c', 'deva'); HD.setPick('c', 'a r rahman', true); HD.setPick('dec', '1990s'); answer = 'My nineties'")
    page.set("#q", "a")
    page.click("#savesearch")
    page.wait("HD.store.get('smart', []).length === 1")
    assert page.js("HD.store.get('smart')") == [{"name": "My nineties", "view": "songs", "sort": "0", "q": "a",
                                                "pick": {"c": ["deva", "a r rahman"], "dec": ["1990s"]}}]
    page.js("HD.setSource({kind: 'library'})")
    page.reload()
    open_list(page, "My nineties")
    assert len(cells(page)) == 3 and sorted(page.text("#chips button:not(.who_)")) == ["Composer: A. R. Rahman", "Composer: Deva", "Decade: 1990s"]
    open_list(page, "My nineties", button="right")
    choose(page, "Delete")
    assert page.js("HD.store.get('smart', [])") == []
    page.click("#msg button")
    assert len(page.js("HD.store.get('smart', [])")) == 1


def test_filters_alone_can_be_saved(page):
    assert page.js("document.querySelector('#savesearch').hidden") is True
    page.js("HD.setPick('c', 'deva')")
    assert page.js("document.querySelector('#savesearch').hidden") is False


# ---- the queue ----

def test_queue_panel(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    assert page.text(f"{QUEUE} .t") == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.text(".pane[data-k=queue] h2") == ["Playing 1 of 3"]
    page.click(f"{QUEUE} .rm", 1)
    assert page.text(f"{QUEUE} .t") == ["Pulveli", "Shockadikkudhu"]
    page.wait("!document.getAnimations().some(a => a.constructor === Animation && a.effect.target?.closest('.vl'))")  # the row below glides up
    page.tap(QUEUE, 1, clicks=2)
    page.wait(f"{NOW} === 'Shockadikkudhu' && HD.audio.currentTime > 0")
    assert page.text(f"{QUEUE}.now .t") == ["Shockadikkudhu"]
    page.click(".pane[data-k=queue] .clear")
    assert queue(page) == ["Shockadikkudhu"]
    page.click("#msg button")
    assert queue(page) == ["Pulveli", "Shockadikkudhu"] and page.js(NOW) == "Shockadikkudhu"


def test_queue_button(page):
    page.click("#bq")
    assert not page.js("HD.ui.shown('queue')") and page.js("document.querySelector('#bq').getAttribute('aria-pressed')") == "false"
    page.click("#bq")
    assert page.js("HD.ui.shown('queue')")


def test_queue_keys_and_menu(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.tap(QUEUE, 1)
    page.press("ArrowDown", alt=True)
    assert queue(page) == ["Pulveli", "Shockadikkudhu", "Meenamma"]
    page.press("ArrowUp")
    page.press("Delete")
    assert queue(page) == ["Pulveli", "Meenamma"]
    page.tap(QUEUE, 1, button="right")
    choose(page, "Move up")
    assert queue(page) == ["Meenamma", "Pulveli"] and page.js("HD.state.pos") == 1
    page.press("Enter")
    page.wait("HD.audio.currentTime > 0")


def test_dragging_up_down_and_to_the_end(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.drag(QUEUE, 0, QUEUE, 2, y=.9)
    assert queue(page) == ["Meenamma", "Shockadikkudhu", "Pulveli"]
    page.drag(QUEUE, 2, QUEUE, 0, y=.1)
    assert queue(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    page.drag(QUEUE, 0, QUEUE, 2, y=.1)
    assert queue(page) == ["Meenamma", "Pulveli", "Shockadikkudhu"]


def test_removed_songs_are_stepped_over(own_library, open_page):
    page = open_page(own_library)
    page.js(f"window.LONG = [...{AASAI}, ...{ALAI}]; HD.play(LONG, 0); HD.audio.pause()")
    shutil.rmtree(own_library.parent / "Tamil/1990s")
    build(own_library.parent, accept_removals=True, **quiet)
    page.reload()
    assert page.text(f"{QUEUE}.gone .t") == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    page.js("window.said = []; const say = HD.say; HD.say = t => { said.push(t); say(t) }")
    page.click("#pp")
    page.wait("HD.audio.currentTime > 0")
    assert page.js(NOW) == "Snehithane" and page.js("said") == []


# ---- lyrics ----

def test_lyrics_loaded_late(page):
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause()")
    assert page.js("typeof window.LYRICS") == "undefined"
    page.click("#bl")
    page.wait("document.querySelector('#lyr').textContent.includes('Second line')")
    assert page.js("document.querySelector('#lyr').innerText.trim()") == "First line\nSecond line"
    page.js("HD.step(1)")
    assert page.text("#lyr .line") == [f"Line {n}" for n in range(6)]
    page.js("HD.audio.currentTime = .5")
    page.wait("document.querySelector('#lyr .line.on')?.textContent === 'Line 2'")
    page.js("HD.step(1)")
    assert page.text("#lyr .nowords p") == ["This song has no lyrics."]


def test_lyrics_file_missing(own_library, open_page):
    (own_library.parent / "_Player/lyrics.js").unlink()
    page = open_page(own_library)
    page.js(f"HD.play({ALAI}, 0); HD.audio.pause()")
    page.click("#bl")
    page.wait("document.querySelector('#lyr').textContent.includes('build_player.py')")


# ---- saved data ----

KEPT = "['fav', 'plays', 'lists', 'smart', 'rate', 'rules', 'presets', 'log', 'timed', 'marks'].map(k => HD.store.get(k))"
OLD = {"fav": ["zzz"], "plays": {"a": [3, 100]}, "lists": [{"name": "Rain", "songs": [{"id": "q", "t": "Gone", "a": []}]}],
       "smart": [{"name": "S", "view": "a", "sort": "0", "q": "deva"}]}
RULE = {"name": "R", "all": True, "when": [{"f": "c", "op": "is", "v": "Deva"}], "limit": 0, "order": "album"}


def test_copy_is_made_once(page):
    page.js("HD.favourite(HD.songs[0])")
    page.js("localStorage.removeItem('hdplayer:before2')")
    page.reload()
    first = page.js("HD.store.get('before2')")
    page.js("HD.favourite(HD.songs[1])")
    page.reload()
    assert len(first["fav"]) == 1 and page.js("HD.store.get('before2')") == first and len(page.js("HD.store.get('fav')")) == 2


def test_prototype_is_carried_over_once(library, open_page):
    page = open_page(library)
    state = {"cur": 0, "layouts": [{"name": "Mine", "cols": [{"w": 1, "p": [{"k": "songs", "h": 1}]}]}], "facets": ["a"], "cols": [["t", 9], ["pl", 3]], "sort": ["t", -1],
             "tile": 200, "look": {"acc": 3, "theme": "light", "row": 40, "fs": 15, "lvl": "ra", "vol": 80}, "eq": {"on": True, "name": "KZ", "b": [1] * 15}, "viz": "bars"}
    saved = {"hdproto:rate": {"a": 5, "b": 2}, "hdproto:plays": {"a": [2, 900], "c": [1, 5]}, "hdproto:state": state,
             "hdplayer:rate": {"b": 4}, "hdplayer:plays": {"a": [3, 100]}}
    page.js(f"localStorage.clear(); for (const [k, v] of Object.entries({json.dumps(saved)})) localStorage.setItem(k, JSON.stringify(v))")
    page.reload()
    for _ in range(2):
        assert page.js("HD.store.get('rate')") == {"a": 5, "b": 4}
        assert page.js("HD.store.get('plays')") == {"a": [5, 900], "c": [1, 5]}
        assert page.text("#tabs [role=tab]") == ["Home", "Mine"] and page.js("HD.ui.grid()") == [["songs"]] and page.js("HD.query.sort") == ["t", -1]
        assert page.js("HD.store.get('eq')") == {"on": True, "name": "KZ", "bands": [1] * 15}
        assert page.js("document.documentElement.dataset.theme") == "light" and page.js(f"document.querySelector('{ROW}').offsetHeight") == 40
        page.reload()
    assert page.js("HD.store.get('fromPrototype')") is True and page.errors == []


def fill(page):
    page.js(f"for (const [k, v] of Object.entries({json.dumps(OLD)})) HD.store.change(k, () => v); HD.rate([HD.songs[0]], 4);"
            f"HD.store.change('rules', () => [{json.dumps(RULE)}]); HD.store.change('presets', () => [{{name: 'P', bands: Array(10).fill(1)}}]);"
            "HD.store.change('log', () => [[100, 'a', 60]]); HD.store.change('timed', () => ({a: {n: 9, at: [null, 2.5]}}));"
            "HD.store.change('marks', () => ({a: [[null, 'Note'], [72, '']]})); HD.ui.rename(1, 'Films')")


def test_round_trip(page):
    fill(page)
    before, data = page.js(KEPT), page.js("JSON.stringify(HD.exportData())")
    assert json.loads(data)["app"] == "hd-player" and json.loads(data)["v"] == 2
    page.js("HD.store.change('log', () => []); localStorage.clear()")
    page.reload()
    assert page.js(KEPT) == [None] * 10 and "Films" not in page.text("#tabs [role=tab]")
    assert page.js(f"HD.importData({data}, 'replace')") == "Imported 1 favourite, 1 rating, 1 playlist, 1 saved search and plays for 1 song."
    assert page.js(KEPT) == before and page.text("#tabs [role=tab]")[1] == "Films"


def test_import_version_1(page):
    fill(page)
    data = {"app": "hd-player", "v": 1, "fav": ["new"], "plays": {}, "lists": [], "smart": []}
    page.js(f"HD.importData({json.dumps(data)}, 'replace')")
    assert page.js("[HD.store.get('fav'), HD.store.get('lists')]") == [["new"], []]
    assert len(page.js("HD.store.get('rate')")) == 1 and page.text("#tabs [role=tab]")[1] == "Films"


def test_merge(page):
    fill(page)
    first = page.js("HD.songs[0].i")
    data = {"app": "hd-player", "v": 2, "fav": ["new"], "plays": {"a": [2, 500], "c": [7, 7]}, "lists": [{"name": "Rain", "songs": [{"id": "r", "t": "Other", "a": []}]}],
            "smart": [], "rate": {first: 1, "x": 3}, "rules": [{**RULE, "limit": 5}, RULE], "presets": [{"name": "P", "bands": [3] * 10}],
            "log": [[100, "a", 60], [50, "b", 9]], "ui": None, "eq": {"on": False, "name": "Z", "bands": [0] * 10}}
    page.js(f"HD.importData({json.dumps(data)}, 'merge'); HD.importData({json.dumps(data)}, 'merge')")
    assert set(page.js("HD.store.get('fav')")) == {"zzz", "new"} and page.js("HD.store.get('plays')") == {"a": [3, 500], "b": [1, 50], "c": [7, 7]}
    assert lists(page) == {"Rain": ["Gone"], "Rain (2)": ["Other"]} and page.js("HD.store.get('rate')") == {first: 4, "x": 3}
    assert [r["name"] for r in page.js("HD.store.get('rules')")] == ["R", "R (2)"] and [r["name"] for r in page.js("HD.store.get('presets')")] == ["P", "P (2)"]
    assert page.js("HD.store.get('log')") == [[50, "b", 9], [100, "a", 60]] and page.js("HD.store.get('eq')") is None
    page.js("HD.importData(HD.exportData(), 'merge')")
    assert list(lists(page)) == ["Rain", "Rain (2)"] and page.text("#tabs [role=tab]")[1] == "Films"


@pytest.mark.parametrize("data,why", [
    ({"some": "file"}, "not a player export"), ([1, 2], "not a player export"), (None, "not a player export"), ({"v": 99}, "newer version"),
    ({"fav": "x"}, "damaged"), ({"plays": {"a": 3}}, "damaged"), ({"lists": [{"name": "X", "songs": [None]}]}, "damaged"), ({"rate": {"a": 9}}, "damaged"),
    ({"ui": {"layouts": []}}, "damaged"), ({"rules": [{"name": "R"}]}, "damaged"), ({"log": [["x", 1, 2]]}, "damaged"), ({"presets": [{"name": "P", "bands": ["x"]}]}, "damaged"),
    ({"smart": [{**OLD["smart"][0], "pick": {"c": "deva"}}]}, "damaged")])
def test_bad_import(page, data, why):
    fill(page)
    if why in ("damaged", "newer version"):
        data = {"app": "hd-player", "v": 2, **data}
    before = page.js(KEPT)
    assert why in page.js(f"HD.importData({json.dumps(data)}, 'replace')")
    assert page.js(KEPT) == before


def test_import_file_asks_and_can_be_undone(library, open_page):
    page = open_page(library)
    fill(page)
    before = page.js(KEPT)
    page.js("void HD.importFile(new File([JSON.stringify({app: 'hd-player', v: 1, fav: ['new']})], 'x.json'))")
    page.wait("document.querySelector('#dlg').open")
    page.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Replace').click()")
    page.wait("HD.store.get('fav')[0] === 'new'")
    page.click("#msg button")
    assert page.js(KEPT) == before and page.text("#tabs [role=tab]")[1] == "Films"


def test_real_dialog(library, open_page):
    page = open_page(library)
    page.js("HD.ui.show('lists')")
    page.click(".pane[data-k=lists] .new")
    page.js("(() => { document.querySelector('#dlg input').value = 'Typed'; document.querySelector('#dlg .go').click() })()")
    page.wait("HD.store.get('lists', []).length === 1")
    page.click(".pane[data-k=lists] .new")
    page.js("document.querySelector('#dlg').close('')")
    page.js("new Promise(r => setTimeout(r, 100))")
    assert list(lists(page)) == ["Typed"] and page.errors == []


@pytest.mark.parametrize("change,shown", [("HD.rate([HD.songs[0]], 3)", True), ("HD.ui.rename(0, 'X')", False), ("HD.store.change('eq', () => ({}))", False)])
def test_what_starts_the_export_reminder(page, change, shown):
    page.js(change)
    assert (page.js("HD.store.get('changedAt')") is not None) is shown


def test_no_room(library, open_page):
    page = open_page(library)
    page.js("localStorage.clear(); localStorage.setItem('hdplayer:fav', '[\"a\"]')")
    page.send("Page.addScriptToEvaluateOnNewDocument", source="Storage.prototype.setItem = () => { throw new DOMException('full', 'QuotaExceededError') }")
    page.reload()
    assert page.text("#msg") == ["There is no room in this browser for a copy of what the earlier player saved. Your data is still there."]
    page.js("HD.play(HD.songs, 0)")
    page.wait("HD.audio.currentTime > 0")
    assert page.js("HD.store.get('fav')") == ["a"] and page.errors == []


# ---- the queue after reopening ----

def test_resume(page):
    page.js(f"HD.setRepeat('all'); HD.play({ALAI}, 1)")
    page.wait("HD.audio.currentTime > 0")
    page.js("HD.audio.pause(); HD.audio.currentTime = .6; new Promise(r => setTimeout(r, 500))")
    page.reload()
    page.wait("HD.audio.readyState >= 1 && Math.abs(HD.audio.currentTime - .6) < .05")
    assert (queue(page), page.js("HD.state.pos"), page.js("HD.audio.paused")) == (["Snehithane", "Pachai Nirame", "Endrendrum Punnagai"], 1, True)
    assert page.js("HD.state.repeat") == "all" and page.text("#det h3") == ["Pachai Nirame"] and page.text(f"{QUEUE}.now .t") == ["Pachai Nirame"]
    page.click("#pp")
    page.wait("!HD.audio.paused")


def test_resume_keeps_shuffle_and_removed_songs(own_library, open_page):
    page = open_page(own_library)
    page.js("HD.setShuffle('songs'); HD.play(HD.songs, 0); HD.audio.pause()")
    before = queue(page)
    page.reload()
    assert queue(page) == before and page.js("HD.state.shuffle") == "songs"
    (own_library.parent / "Tamil/1990s/Aasai (1995)/02 - s.flac").unlink()
    build(own_library.parent, accept_removals=True, **quiet)
    page.reload()
    assert queue(page) == before and page.text(f"{QUEUE}.gone .t") == ["Meenamma"]
    page.js("HD.setShuffle('')")
    assert "Meenamma" in queue(page)


def test_songs_of_the_queue_do_not_go_into_the_list_of_songs(page):
    """They go to a playlist in Playlists, and songs go to Playing (test_ways.py)."""
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); HD.addToList('Rain', {ALAI})")
    show(page, "Rain")
    before = queue(page), cells(page)
    page.drag(QUEUE, 2, ROW, 0)
    assert (queue(page), cells(page)) == before


def test_removing_songs_while_they_are_on_screen(page):
    page.js(f"HD.play({AASAI}, 2); HD.audio.pause(); HD.remove(2); HD.remove(0); HD.remove(0)")
    assert page.text(QUEUE) == [] and page.text(".pane[data-k=queue] h2") == ["Playing"] and page.errors == []
