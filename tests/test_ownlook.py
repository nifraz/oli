"""The look belongs to who listens, and is in the copies."""
import json

import pytest

from test_copy import FAKE
from test_profiles import _web, enter, loaded, make, shared, wait  # noqa: F401

LOOK = "HD.exportData().look"
SHAPE = "document.documentElement.dataset.shape"
ASKS = "document.querySelector('#dlg').open && document.querySelector('#dlg h2').textContent === 'This copy also has a look. Use it here?'"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def dress(page):
    """A look with something of each kind."""
    page.js("""HD.skin('radio'); HD.barStyle('slim'); HD.paneStyle('glass'); HD.setSimple(false);
        HD.store.change('settings', s => ({...s, keys: {next: 'j'}, volume: .4, wiki: true, quality: 'opus-96'}), {}); HD.ui.add('Mine'); 1""")
    page.js("new Promise(r => setTimeout(r, 250))")


def answer(page, button):
    page.js(f"[...document.querySelectorAll('#dlg button')].find(b => b.textContent === {json.dumps(button)}).click()")


def bring(page, data):
    page.js(f"void HD.importFile(new File([{json.dumps(json.dumps(data))}], 'x.json'))")
    page.wait("document.querySelector('#dlg').open")


def test_what_a_copy_has(page):
    dress(page)
    look = page.js(LOOK)
    assert look["skin"] == "radio" and look["bar"]["style"] == "slim" and look["panels"]["style"] == "glass" and look["keys"] == {"next": "j"}
    assert not {"volume", "wiki", "quality"} & set(look)


def test_it_comes_to_another_browser(page, library, open_page):
    dress(page)
    data = page.js("HD.exportData()")
    data["look"]["wiki"] = data["look"]["lrclib"] = True  # nobody may turn these on for somebody else
    page.js("localStorage.clear(); 1")
    other = open_page(library)
    other.js("localStorage.clear(); localStorage.setItem('hdplayer:settings', '{\"start\": \"last\", \"volume\": 0.7}'); 1")
    other.reload()
    bring(other, data)
    answer(other, "Add")  # nothing was chosen here, so it is taken without a question
    other.wait(f"{SHAPE} === 'radio'")
    assert other.js("[...document.querySelectorAll('#tabs .tab')].map(t => t.textContent)")[-1] == "Mine"
    assert other.js("HD.KEYS.next") == "j" and other.js("document.querySelector('#bar').className").count("thin")
    now = other.js("HD.store.get('settings')")
    assert now["volume"] == .7 and "wiki" not in now and "lrclib" not in now
    other.reload()
    assert other.js(SHAPE) == "radio" and other.errors == []


@pytest.mark.parametrize("button, shape", [("Use it", "glass"), ("Keep mine", "radio")])
def test_one_is_asked(page, button, shape):
    dress(page)
    data = {**page.js("HD.exportData()"), "look": {"skin": "glass"}, "fav": ["x"]}
    bring(page, data)
    answer(page, "Replace")
    page.wait(ASKS)
    answer(page, button)
    page.wait("HD.store.get('fav')?.[0] === 'x'")
    assert page.js(SHAPE) == shape and page.js("HD.KEYS.next") == ("j" if shape == "radio" else page.js("HD.KEYS.next"))
    page.click("#msg button")
    page.wait("!HD.store.get('fav').length")
    assert page.js(SHAPE) == "radio" and page.js("HD.KEYS.next") == "j" and page.js(LOOK)["bar"]["style"] == "slim"


def test_cancel_changes_nothing(page):
    dress(page)
    bring(page, {**page.js("HD.exportData()"), "look": {"skin": "glass"}, "fav": ["x"]})
    answer(page, "Add")
    page.wait(ASKS)
    answer(page, "Cancel")
    page.js("new Promise(r => setTimeout(r, 100))")
    assert page.js("HD.store.get('fav')") is None and page.js(SHAPE) == "radio"


def test_the_same_look_and_an_old_file(page):
    dress(page)
    data = page.js("HD.exportData()")
    bring(page, {**data, "fav": ["x"]})
    answer(page, "Add")
    page.wait("HD.store.get('fav')?.[0] === 'x'")  # no second question
    del data["look"]
    data["ui"]["layouts"] = data["ui"]["layouts"][:2]
    bring(page, {**data, "fav": ["y"]})
    answer(page, "Replace")
    page.wait("HD.store.get('fav')[0] === 'y'")
    assert page.js("document.querySelectorAll('#tabs .tab').length") == 2 and page.js(SHAPE) == "radio"


def test_what_is_wrong_in_it(page):
    bad = {"skin": "nonsense", "fs": 400, "row": "x", "hue": -3, "keys": 5, "menuoff": {}, "theme": "pink", "acc": 99, "panels": [], "bar": "x", "mini": [1], "black": "yes", "corner": "toString", "other": 1, "letters": "latin"}
    assert page.js(f"HD.importData({json.dumps({'app': 'hd-player', 'v': 2, 'look': bad})}, 'merge', true)").startswith("Imported")
    assert page.js(LOOK) == {"letters": "latin"} and page.js(SHAPE) == "oli"
    for look in ("x", [1], None, 7):
        assert page.js(f"HD.importData({json.dumps({'app': 'hd-player', 'v': 2, 'look': look})}, 'replace')").startswith("Imported")
    page.reload()
    assert page.errors == []


def test_the_automatic_copy_has_it(page):
    page.js(FAKE)
    page.js("HD.auto.choose()")
    page.js("one.writes = 0; HD.skin('cassette'); 1")
    page.wait("one.writes === 1")
    assert page.js("JSON.parse(one.text).look.skin") == "cassette"
    assert page.js("HD.store.get('changedAt')") is None  # a look alone is no reason to ask for an export


def test_each_profile_has_its_own(shared):  # noqa: F811
    shared()
    page = shared.device()
    page.js("HD.skin('silk'); HD.store.change('settings', s => ({...s, volume: .5}), {}); 1")
    make(page, "Asha")
    assert page.js(SHAPE) == "silk" and page.js("HD.store.get('look')") is None  # as the device looks, until she changes something
    page.js("HD.skin('radio'); HD.barStyle('slim'); HD.pin('smart:Favourites'); HD.ui.add('Hers'); 1")
    page.js("new Promise(r => setTimeout(r, 250))")
    tabs = "[...document.querySelectorAll('#tabs .tab')].map(t => t.textContent)"
    device = page.js("JSON.parse(localStorage['hdplayer:settings'])")
    assert device["skin"] == "silk" and "bar" not in device and device["volume"] == .5
    page.js("HD.store.change('settings', s => ({...s, volume: .3}), {}); HD.openWho()")
    make(page, "Ravi")
    assert page.js(SHAPE) == "silk" and "Hers" not in page.js(tabs) and page.js("HD.store.get('settings').volume") == .3  # the volume is the device's
    page.js("HD.skin('lamps'); 1")
    page.js("HD.openWho(); 1")
    enter(page, "Asha")
    assert page.js(SHAPE) == "radio" and page.js(tabs)[-1] == "Hers" and page.js("HD.store.get('settings').panels.hpins") == ["smart:Favourites"]
    page.js("HD.openWho(); 1")
    wait(page, "#who[open] .foot .btn")
    loaded(page, lambda: page.js("[...document.querySelectorAll('#who .foot .btn')].find(b => b.textContent === 'Go on without a profile').click()"))
    assert page.js(SHAPE) == "silk" and "Hers" not in page.js(tabs) and page.errors == []


def test_the_look_changes_with_the_library(shared):  # noqa: F811
    """Going from a server to a folder leaves the profile without opening the page anew."""
    shared()
    page = shared.device()
    page.js("HD.skin('silk'); 1")
    make(page, "Asha")
    page.js("HD.skin('radio'); HD.ui.add('Hers'); 1")
    page.js("new Promise(r => setTimeout(r, 250))")
    page.js("""(async () => { const f = new File([await (await fetch('Aasai/01.flac')).blob()], '01.flac');
        Object.defineProperty(f, 'webkitRelativePath', {value: 'Mine/Album/01.flac'}); await HD.connectFiles([f]) })()""")
    page.wait("HD.source.kind !== 'http' && HD.songs.length === 1")
    assert page.js(SHAPE) == "silk" and page.js("HD.store.get('settings').skin") == "silk"
    assert "Hers" not in page.js("[...document.querySelectorAll('#tabs .tab')].map(t => t.textContent)") and page.errors == []


def test_the_live_picture_follows(page):
    page.js("HD.ui.show('spectrum')")
    page.wait("!!document.querySelector('select.which')")
    assert page.js("HD.importData({app: 'hd-player', v: 2, look: {viz: 'bars', visual: 'kolam', letterStrip: false, start: 'last', simple: true}}, 'merge', true)").startswith("Imported")
    visual = page.js("[...document.querySelector('select.which').options].map(o => o.value)")
    assert page.js("[...document.querySelectorAll('select')].find(s => [...s.options].some(o => o.value === 'bars')).value") == "bars"
    assert page.js("document.querySelector('select.which').value") == ("kolam" if "kolam" in visual else "all")
    assert page.js("['letters', 'simple'].map(i => document.querySelector('#' + i).checked).concat(document.querySelector('#start').value)") == [False, True, "last"]
