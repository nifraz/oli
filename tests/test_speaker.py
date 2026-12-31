"""Another speaker than the one of the computer, and an equaliser for each. The speakers are made up."""
import pytest

FAKE = """
window.here = [{kind: 'audiooutput', deviceId: 'default', label: 'Default - Speakers'}, {kind: 'audiooutput', deviceId: 'sp', label: 'Speakers'}, {kind: 'audiooutput', deviceId: 'hp', label: 'Headphones'}];
window.named = localStorage.named === '1'; window.sinks = []; window.asked = 0;
const md = {listeners: [], enumerateDevices: async () => here.map(d => ({...d, label: named ? d.label : ''})), getUserMedia: async () => { asked++; named = true; localStorage.named = '1'; return {getTracks: () => [{stop() { window.stopped = true }}]} }, addEventListener: (_, f) => md.listeners.push(f)};
Object.defineProperty(navigator, 'mediaDevices', {value: md, configurable: true});
window.plugged = l => { here = l; return Promise.all(md.listeners.map(f => f())) };
HTMLMediaElement.prototype.setSinkId = async function (id) { if (id && !here.some(d => d.deviceId === id)) throw Object.assign(Error('gone'), {name: 'NotFoundError'}); this.sink = id; sinks.push(id) };
AudioContext.prototype.setSinkId = async function (id) { this.sink = id };
"""


@pytest.fixture
def page(own_library, open_page):
    p = open_page(own_library)
    p.send("Page.addScriptToEvaluateOnNewDocument", source=FAKE)
    p.reload()
    p.wait("!document.querySelector('#sinkln').hidden")
    return p


def name_them(page):
    page.js("document.querySelector('#sinkask').click(); new Promise(r => setTimeout(r, 50))")


def test_names_come_only_after_leave(page):
    assert page.js("document.querySelector('#sink').hidden") and page.js("asked") == 0
    name_them(page)
    assert page.js("[asked, stopped]") == [1, True]
    assert page.text("#sink option") == ["The one of the computer", "Speakers", "Headphones"]


def test_choose_and_stay(page):
    name_them(page)
    page.js("HD.speaker('hp')")
    assert page.js("HD.players.map(a => a.sink)") == ["hp", "hp"]
    page.reload()
    page.wait("HD.players.every(a => a.sink === 'hp')")
    assert page.js("document.querySelector('#sink').value") == "hp"
    page.js("HD.speaker('')")
    assert page.js("HD.players.map(a => a.sink)") == ["", ""] and page.js("HD.store.get('sink', null)") is None


def test_unplugged_and_back(page):
    name_them(page)
    page.js("HD.speaker('hp')")
    page.js("window.all = here; plugged(all.filter(d => d.deviceId !== 'hp'))")
    assert page.js("HD.audio.sink") == "" and "Headphones is not here" in page.js("document.querySelector('#sinkinfo').textContent")
    page.js("plugged(all)")
    assert page.js("HD.audio.sink") == "hp"


def test_an_equaliser_for_each(page):
    name_them(page)
    page.js("document.querySelector('#sinkeach').click(); HD.setEq({on: true, name: 'Flat', bands: HD.eq.bands.map(() => 0)}); 1")
    page.js("HD.speaker('hp')")
    page.js("HD.setEq({bands: HD.eq.bands.map(() => 3), name: 'Mine', own: true}); 1")
    page.js("HD.speaker('sp')")
    assert page.js("HD.eq.bands[0]") == 0
    page.js("HD.speaker('hp')")
    assert page.js("HD.eq.bands[0]") == 3 and page.errors == []


def test_the_computer_changes_its_own(page):
    """Headphones are plugged in and the computer goes over to them: their equaliser comes along."""
    name_them(page)
    page.js("document.querySelector('#sinkeach').click(); HD.setEq({bands: HD.eq.bands.map(() => 1)}); 1")
    to = "plugged([{{kind: 'audiooutput', deviceId: 'default', label: 'Default - {}'}}, ...here.slice(1)])"
    page.js(to.format("Headphones"))
    page.js("HD.setEq({bands: HD.eq.bands.map(() => 5)}); 1")
    page.js(to.format("Speakers"))
    assert page.js("HD.eq.bands[0]") == 1
    page.js(to.format("Headphones"))
    assert page.js("HD.eq.bands[0]") == 5


def test_one_equaliser_for_all_at_first(page):
    name_them(page)
    page.js("HD.setEq({bands: HD.eq.bands.map(() => 2)}); 1")
    page.js("HD.speaker('hp')")
    assert page.js("HD.eq.bands[0]") == 2
