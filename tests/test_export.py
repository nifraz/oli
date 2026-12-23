import json
import time

import pytest


DAY = 86400


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said = []; const say = HD.say; HD.say = (...t) => { said.push(t[0]); say(...t) }; HD.ask = async (q, v) => window.answer ?? v")
    return p


def lists(page):
    return {x["name"]: [s["t"] for s in x["songs"]] for x in page.js("HD.store.get('lists', [])")}


def make(page, name, *titles):
    page.js(f"HD.addToList({json.dumps(name)}, {json.dumps(titles)}.map(t => HD.songs.find(s => s.t === t)))")


def menu(page, button, text, index=0):
    page.click(button, index)
    page.js(f"[...document.querySelectorAll('#menu button')].find(b => b.textContent === {json.dumps(text)}).click()")


def fill(page):
    page.js("HD.favourite(HD.songs[0]); HD.store.change('plays', () => ({a: [3, 100], b: [1, 900]}));"
            "HD.store.change('smart', () => [{name: 'S', view: 'songs', sort: '1', q: 'x'}])")
    make(page, "Rain", "Pulveli")


KEPT = "['fav', 'plays', 'lists', 'smart'].map(k => HD.store.get(k))"


def test_merge(page):
    fill(page)
    data = {"app": "hd-player", "v": 1, "fav": ["zzz"], "plays": {"a": [2, 500], "c": [7, 7]},
            "lists": [{"name": "Rain", "songs": [{"i": "q", "id": "q", "t": "Other", "a": []}]}], "smart": []}
    page.js(f"HD.importData({json.dumps(data)}, 'merge')")
    assert set(page.js("HD.store.get('fav')")) == {"zzz", page.js("HD.songs[0].i")}
    assert page.js("HD.store.get('plays')") == {"a": [3, 500], "b": [1, 900], "c": [7, 7]}
    assert lists(page) == {"Rain": ["Pulveli"], "Rain (2)": ["Other"]}
    page.js(f"HD.importData(HD.exportData(), 'merge')")
    assert list(lists(page)) == ["Rain", "Rain (2)"]


@pytest.mark.parametrize("data,why", [
    ({"some": "file"}, "not a player export"), ([1, 2], "not a player export"), (None, "not a player export"),
    ({"app": "hd-player", "v": 99}, "newer version"),
    ({"app": "hd-player", "v": 1, "fav": "x"}, "damaged"),
    ({"app": "hd-player", "v": 1, "plays": {"a": 3}}, "damaged"),
    ({"app": "hd-player", "v": 1, "lists": [{"name": "X", "songs": [None]}]}, "damaged")])
def test_bad_import(page, data, why):
    fill(page)
    before = page.js(KEPT)
    assert why in page.js(f"HD.importData({json.dumps(data)}, 'replace')")
    assert page.js(KEPT) == before


def test_import_that_is_not_json(page):
    fill(page)
    before = page.js(KEPT)
    page.js("HD.importFile(new File(['{oops'], 'x.json'))")
    assert "not a player export" in page.js("said.at(-1)") and page.js(KEPT) == before


def test_export_button_downloads(page):
    fill(page)
    page.js("window.saved = null; HD.save = (name, text) => saved = [name, text]")
    page.click("#export")
    name, text = page.js("saved")
    assert name == time.strftime("hd-player-%Y-%m-%d.json") and json.loads(text)["lists"][0]["name"] == "Rain"
    assert page.js("HD.store.get('changedAt')") is None


def test_m3u8(library, page):
    make(page, "Rain", "Meenamma", "</script>\u2028<b>\"x\"")
    text = page.js("HD.m3u8('Rain')")
    folder = str(library.parent.resolve())
    lines = text.split("\n")
    assert lines[:2] == ["#EXTM3U", "#EXTINF:1,S. P. Balasubrahmanyam, K. S. Chithra - Meenamma"]
    assert lines[2] == folder + "\\Tamil\\1990s\\Aasai (1995)\\02 - s.flac"
    assert lines[4] == folder + "\\Tamil\\2010s\\A #1; 100% (x)\\01 - s.flac" and len(lines) == 6 and lines[5] == ""


@pytest.mark.parametrize("changed,exported,shown", [(None, None, False), (5, None, False), (31, None, True), (1, 31, True), (1, 5, False),
                                                    (None, 90, False)])
def test_export_reminder(page, changed, exported, shown):
    now = time.time()
    for key, days in (("changedAt", changed), ("exportedAt", exported)):
        page.js(f"localStorage.{'removeItem' if days is None else 'setItem'}('hdplayer:{key}'"
                + ("" if days is None else f", '{int(now - days * DAY)}'") + ")")
    page.reload()
    assert page.js("!document.querySelector('#remind').hidden") is shown


def test_import_file_asks_and_can_be_undone(page, library, open_page):
    fill(page)
    other = open_page(library)
    before = other.js(KEPT)
    other.js("void HD.importFile(new File([JSON.stringify({app: 'hd-player', v: 1, fav: ['new']})], 'x.json'))")
    other.wait("document.querySelector('#dlg').open")
    other.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Replace').click()")
    other.wait("HD.store.get('fav')[0] === 'new'")
    other.click("#msg button")
    assert other.js(KEPT) == before
