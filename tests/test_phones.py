"""Filters for headphones: files of AutoEq, the sums behind them, and what is heard."""
import math

import pytest
from test_tools import EQ, make, songs  # noqa: F401

AUTOEQ = """Preamp: -6.1 dB
Filter 1: ON LSC Fc 105 Hz Gain 6.0 dB Q 0.70
Filter 2: ON PK Fc 180 Hz Gain -2.8 dB Q 0.53
Filter 3: OFF PK Fc 400 Hz Gain 9.0 dB Q 1.00
Filter 4: ON HSC Fc 10000 Hz Gain -4.5 dB Q 0.70
Filter 5: ON PK Fc 99999 Hz Gain 1.0 dB Q 1.00
"""
FILTERS = [{"k": "LS", "f": 105, "g": 6, "q": .7}, {"k": "PK", "f": 180, "g": -2.8, "q": .53}, {"k": "HS", "f": 10000, "g": -4.5, "q": .7}]


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def at(page, filters, hz):
    return page.js(f"HD.peqAt({filters}, {hz})")


def test_reading_a_file(page):
    assert page.js(f"HD.readPeq({AUTOEQ!r})") == FILTERS
    # Equalizer APO writes shelves without a Q
    assert page.js("HD.readPeq('Filter: ON LS Fc 80 Hz Gain -3 dB\\r\\nFilter: ON PK Fc 80 Hz Gain 1 dB')") == [{"k": "LS", "f": 80, "g": -3, "q": .71}]
    assert page.js("HD.readPeq('20\\n-20\\n')") == []


def test_the_sums(page):
    """At its own frequency a peak has all of its gain and a shelf half of it. Far away they do nothing, or all."""
    peak, low, high = ([{"k": k, "f": 1000, "g": 8, "q": q}] for k, q in (("PK", 1), ("LS", .7), ("HS", 1.2)))
    assert at(page, peak, 1000) == pytest.approx(8, abs=.01) and at(page, peak, 20) == pytest.approx(0, abs=.05)
    assert [round(at(page, low, hz), 1) for hz in (10, 1000, 20000)] == [8, 4, 0]
    assert [round(at(page, high, hz), 1) for hz in (10, 1000, 20000)] == [0, 4, 8]
    # the same as the filter of the browser makes of a peak
    theirs = page.js("""(() => { const c = new OfflineAudioContext(1, 1, 48000), b = c.createBiquadFilter(); b.type = 'peaking'; b.frequency.value = 1000; b.gain.value = 8; b.Q.value = 1;
        const m = new Float32Array(3); b.getFrequencyResponse(new Float32Array([500, 1500, 4000]), m, new Float32Array(3)); return [...m].map(x => 20 * Math.log10(x)) })()""")
    assert [at(page, peak, hz) for hz in (500, 1500, 4000)] == pytest.approx(theirs, abs=.01)


@pytest.mark.parametrize("gain", [-12, 9])
def test_it_is_heard(songs, gain):  # noqa: F811
    page = songs({"1 tone": [(1200, 30)]})
    page.js(f"HD.setEq({{on: true, bands: Array(18).fill(0), phones: {{on: false, name: '', filters: [{{k: 'PK', f: 1200, g: {gain}, q: 1}}]}}}}); HD.play(HD.songs, 0); 1")
    page.wait("HD.audio.currentTime > .3")
    loud = """new Promise(r => setTimeout(() => { const x = new Float32Array(8192); HD.sound.analyser.getFloatTimeDomainData(x); r(20 * Math.log10(Math.sqrt(x.reduce((n, v) => n + v * v, 0) / x.length))) }, 400))"""
    before = page.js(loud)
    page.js("HD.setEq({phones: {...HD.eq.phones, on: true}}); 1")
    # a boost is taken back before the filter, so that nothing distorts: this tone then stays as loud as it was
    assert page.js(loud) - before == pytest.approx(min(gain, 0), abs=.3)
    assert page.js("HD.sound.phones.length") == 1
    page.js("HD.setEq({phones: {...HD.eq.phones, on: false}}); 1")
    assert page.js(loud) == pytest.approx(before, abs=.2) and page.errors == []


def test_the_panel(songs):  # noqa: F811
    page = songs({"1 a": [(440, 2)]})
    page.js("window.said = []; HD.say = (...t) => said.push(t); HD.ui.show('eq'); 1")
    assert page.js(f"document.querySelector('{EQ} .peqs').hidden")
    page.js(f"""(i => {{ const d = new DataTransfer(); d.items.add(new File([{AUTOEQ!r}], 'Sennheiser HD 600 ParametricEQ.txt')); i.files = d.files; i.dispatchEvent(new Event('change')) }})(document.querySelector('{EQ} .peq input[type=file]')); 1""")
    page.wait("HD.eq.phones.on")
    assert page.js("said.at(-1)[0]") == "Imported Sennheiser HD 600 with 3 filters." and page.js("HD.eq.phones.filters") == FILTERS
    assert page.js(f"document.querySelector('{EQ} .peq select').value") == "Sennheiser HD 600"
    page.click(f"{EQ} .peq .fold_")
    info = page.text(f"{EQ} #eq > .m.s")[0]
    assert info.startswith("Turned down ") and 4 < float(info.split()[2]) < 6.1  # the most that they boost together
    # a change makes it another one, that can be saved
    page.js(f"(i => {{ i.value = 3; i.dispatchEvent(new Event('change')) }})(document.querySelector('{EQ} .peqs input[aria-label=\"Filter 1, gain in dB\"]')); 1")
    assert page.js("HD.eq.phones.filters[0].g") == 3 and page.js("HD.store.get('phones')[0].filters[0].g") == 6
    page.click(f"{EQ} .peqs .more_")
    page.click(f"{EQ} .peqs button[aria-label='Remove filter 2']")
    assert page.js("HD.eq.phones.filters.map(f => f.k)") == ["LS", "HS", "PK"]
    # it is kept, and goes along in Export
    assert page.js("HD.exportData().phones[0].name") == "Sennheiser HD 600"
    page.reload()
    assert page.js("[HD.eq.phones.on, HD.eq.phones.filters.length]") == [True, 3]
    assert page.errors == []


def test_the_bands_become_filters_for_headphones(songs):  # noqa: F811
    """Then any preset works on top of them, where it replaced them before."""
    page = songs({"1 a": [(440, 2)]})
    kz = [2, 1.9, 1.7, 1.2, .3, -.8, -2.1, -2.9, -2.9, -1.9, -.9, .3, 1.2, 1.7, 1.8]
    page.js("HD.ui.show('eq'); 1")
    shown = f"document.querySelector('{EQ} .peq .bands_').checkVisibility()"
    assert page.js(shown) is False  # there is nothing to take
    page.js(f"HD.setEq({{on: true, name: 'KZ AS16 Pro', own: false, bands: {kz}}}); HD.refresh('eq'); 1")
    assert page.js(shown) and "KZ AS16 Pro" in page.text(f"{EQ} .peq > p")[0]
    sound = """(() => { const f = Float32Array.from({length: 60}, (_, i) => 20 * 900 ** (i / 59)), all = new Float32Array(60).fill(1);
        for (const b of [...HD.sound.phones, ...HD.sound.bands]) { const m = new Float32Array(60); b.getFrequencyResponse(f, m, new Float32Array(60)); m.forEach((x, i) => all[i] *= x) } return [...all].map(x => 20 * Math.log10(x)) })()"""
    page.js("new Promise(r => setTimeout(r, 500))")
    before = page.js(sound)
    page.click(f"{EQ} .peq .bands_")
    page.js("new Promise(r => setTimeout(r, 500))")
    assert page.js(sound) == pytest.approx(before, abs=.05)  # it sounds the same
    assert page.js("[HD.eq.on, HD.eq.name, Math.max(...HD.eq.bands), HD.eq.phones.on, HD.eq.phones.name, HD.eq.phones.filters.length]") == [True, "Flat", 0, True, "KZ AS16 Pro", 15]
    assert page.js("HD.store.get('phones').map(p => p.name)") == ["KZ AS16 Pro"] and page.js(shown) is False
    page.set(f"{EQ} select", "Bass boost")
    assert page.js("HD.eq.phones.filters.length") == 15
    page.js("HD.setEq({name: 'Flat', bands: Array(15).fill(0)}); 1")
    page.click("#msg button")
    assert page.js("[HD.eq.name, HD.eq.bands[0], HD.eq.phones.on, HD.store.get('phones').length]") == ["KZ AS16 Pro", 2, False, 0] and page.errors == []


def test_headphones_turn_the_equaliser_on(songs):  # noqa: F811
    """The button at the top is for all of it, so what is turned on below it must not stay silent."""
    page = songs({"1 a": [(440, 2)]})
    page.js(f"HD.store.put('phones', [{{name: 'HD 600', filters: {FILTERS}}}]); HD.setEq({{on: false}}); HD.ui.show('eq'); HD.refresh('eq'); 1")
    page.set(f"{EQ} .peq select", "HD 600")
    assert page.js("[HD.eq.on, HD.eq.phones.on, HD.sound.phones.length]") == [True, True, 3]
    page.click(f"{EQ} header .btn")
    assert page.js("[HD.eq.on, HD.eq.phones.on, HD.sound.phones.length]") == [False, True, 0]


def test_headphones_alone_go_on_after_the_update(page):
    """Before 3.4 the button was only for the bands. Whoever had them off and the headphones on still hears the same."""
    page.js(f"HD.store.put('eq', {{on: false, name: 'Custom', own: false, bands: Array(10).fill(3), phones: {{on: true, name: 'x', filters: {FILTERS}}}}}); 1")
    page.reload()
    assert page.js("[HD.eq.on, HD.eq.name, Math.max(...HD.eq.bands), HD.eq.phones.on]") == [True, "Flat", 0, True]
    assert page.js("HD.store.get('presets')") == [{"name": "Before the update", "bands": [3] * 10}]  # these had no name, and are not lost
    page.js("HD.setEq({on: false}); 1")
    page.reload()
    assert page.js("[HD.eq.on, HD.eq.phones.on]") == [False, True] and len(page.js("HD.store.get('presets')")) == 1 and page.errors == []


def test_the_filters_are_folded(songs):  # noqa: F811
    """A profile is chosen once, and its 10 or 15 rows are only for whoever changes them."""
    page = songs({"1 a": [(440, 2)]})
    page.js(f"HD.store.put('phones', [{{name: 'HD 600', filters: {FILTERS}}}]); HD.ui.show('eq'); HD.refresh('eq'); 1")
    fold, table = f"document.querySelector('{EQ} .peq .fold_')", f"document.querySelector('{EQ} .peqs').checkVisibility()"
    assert page.js(f"{fold}.checkVisibility()") is False  # there are none
    page.set(f"{EQ} .peq select", "HD 600")
    assert page.js(f"[{fold}.textContent, {fold}.getAttribute('aria-expanded'), {table}]") == ["3 filters", "false", False]
    page.click(f"{EQ} .peq .fold_")
    assert page.js(f"[{fold}.getAttribute('aria-expanded'), {table}]") == ["true", True]
    page.click(f"{EQ} .peqs .more_")
    assert page.js(f"[{fold}.textContent, {table}]") == ["4 filters", True]  # it stays open while they are changed
    page.click(f"{EQ} .peq .fold_")
    assert page.js(table) is False
    page.set(f"{EQ} .peq select", "")
    page.set(f"{EQ} .peq select", "new")
    assert page.js(f"[{fold}.textContent, {table}]") == ["1 filter", True] and page.errors == []  # these are there to be written


INDEX = """# Index
This is a list of all equalization profiles. Target is in parentheses if there are results with multiple targets
from the same source.

- [KZ AS16](./crinacle/711%20in-ear/KZ%20AS16) by crinacle on 711
- [KZ ZS10 Pro](./crinacle/711%20in-ear/KZ%20ZS10%20Pro) by crinacle on 711
- [KZ ZS10 Pro](./Super%20Review/in-ear/KZ%20ZS10%20Pro) by Super Review
- [Moondrop <b>Pro</b> (sample 1)](./x/in-ear/Moondrop%20%3Cb%3EPro%3C%2Fb%3E%20(sample%201)) by x
- [Sennheiser HD 600](./oratory1990/over-ear/Sennheiser%20HD%20600) by oratory1990
""" + "".join(f"- [Zen {i}](./x/in-ear/Zen%20{i}) by x\n" for i in range(90))
FOUND, NOTE = f"{EQ} .peq .found_ button", f"{EQ} .peq .find_ p"


@pytest.fixture
def finder(songs):  # noqa: F811
    """The panel with the place to find headphones open, and AutoEq made up. "asked" has the addresses that were asked for."""
    page = songs({"1 a": [(440, 2)]})
    page.js(f"""window.asked = []; window.down = false; window.fetch = async (url, how) => {{ asked.push([url, how.credentials, how.referrerPolicy]); if (down) throw new TypeError('Failed to fetch');
        return url.endsWith('/INDEX.md') ? new Response({INDEX!r}) : url.includes('KZ%20AS16/') ? new Response({AUTOEQ!r}) : new Response('404: Not Found', {{status: 404}}) }}; HD.ui.show('eq'); 1""")
    page.click(f"{EQ} .peq .finder_")
    return page


def look(page, words):
    page.set(f"{EQ} .peq .find_ input", words)
    page.wait(f"!document.querySelector('{NOTE}').textContent.startsWith('Loading')")
    return page.text(FOUND)


def test_find_headphones_by_name(finder):
    page = finder
    assert page.js("document.activeElement.getAttribute('aria-label')") == "Name of your headphones"
    assert page.js("asked") == [] and "GitHub" in page.text(NOTE)[0]  # nothing is asked for before anything is typed, and it says who sees what
    assert look(page, "kz as") == ["KZ AS16by crinacle on 711"]
    assert look(page, "pro zs10") == ["KZ ZS10 Proby crinacle on 711", "KZ ZS10 Proby Super Review"]
    assert look(page, "HD600") == look(page, "hd 600") == ["Sennheiser HD 600by oratory1990"]
    assert look(page, "sample") == ["Moondrop <b>Pro</b> (sample 1)by x"]
    assert len(look(page, "zen")) == 40 and "50 more" in page.text(NOTE)[0]
    assert look(page, "") == []
    # the list came once, and what was typed went nowhere
    assert page.js("asked") == [["https://raw.githubusercontent.com/jaakkopasanen/AutoEq/master/results/INDEX.md", "omit", "no-referrer"]] and page.errors == []


def test_headphones_that_nobody_measured(finder):
    """The one that is nearest, but not as if it were the same. A brand alone is not near."""
    page = finder
    assert look(page, "KZ AS16 Pro") == ["KZ AS16by crinacle on 711"]
    assert page.text(NOTE) == ["There is no “KZ AS16 Pro”. This is close, but another model can sound different."]
    assert look(page, "KZ Quux") == [] and page.text(NOTE) == ["AutoEq has no “KZ Quux”."]


def test_use_headphones_that_were_found(finder):
    page = finder
    page.js("window.said = []; HD.say = (...t) => said.push(t); HD.store.put('phones', [{name: 'KZ AS16', filters: [{k: 'PK', f: 100, g: 1, q: 1}]}]); 1")
    look(page, "kz as16")
    page.click(FOUND)
    page.wait("HD.eq.phones.on")
    assert page.js("asked.at(-1)[0]") == "https://raw.githubusercontent.com/jaakkopasanen/AutoEq/master/results/crinacle/711%20in-ear/KZ%20AS16/KZ%20AS16%20ParametricEQ.txt"
    assert page.js("[HD.eq.on, HD.eq.phones.name, HD.eq.phones.filters]") == [True, "KZ AS16 (2)", FILTERS]  # one that you have by this name stays
    assert page.js("HD.store.get('phones').map(p => p.name)") == ["KZ AS16", "KZ AS16 (2)"]
    assert page.js("said.at(-1)[0]") == "KZ AS16 (2) is on. It is from AutoEq, measured by crinacle." and page.js(f"document.querySelector('{EQ} .peq .find_').hidden")
    page.js("said.at(-1)[1](); 1")
    assert page.js("[HD.eq.on, HD.eq.phones.on, HD.store.get('phones').length]") == [False, False, 1]
    # the same one again is not there twice
    page.js("HD.store.put('phones', []); 1")
    for _ in range(2):
        page.click(f"{EQ} .peq .finder_")
        look(page, "kz as16")
        page.click(FOUND)
        page.wait("HD.eq.phones.on")
        page.js("HD.setEq({phones: {...HD.eq.phones, on: false}}); 1")
    assert page.js("HD.store.get('phones').map(p => p.name)") == ["KZ AS16"] and page.errors == []


def test_find_headphones_by_keyboard(finder):
    page = finder
    look(page, "zs10")
    page.press("ArrowDown")
    page.press("ArrowDown")
    assert page.js("document.activeElement.textContent") == "KZ ZS10 Proby Super Review"
    page.press("ArrowUp")
    page.press("ArrowUp")
    assert page.js("document.activeElement.tagName") == "INPUT"
    look(page, "as16")
    page.press("Enter")
    page.wait("HD.eq.phones.on")
    page.click(f"{EQ} .peq .finder_")
    page.press("Escape")
    assert page.js(f"[document.querySelector('{EQ} .peq .find_').hidden, document.activeElement.textContent]") == [True, "Find…"] and page.errors == []


def test_find_headphones_without_a_connection(finder):
    page = finder
    page.js("down = true; 1")
    assert look(page, "kz") == [] and page.text(NOTE) == ["AutoEq could not be reached. Check the connection, and type again."]
    page.js("down = false; 1")
    assert len(look(page, "kz ")) == 3  # it is tried again
    page.click(f"{EQ} .peq .found_ button:nth-child(2)")  # a file that is not there
    page.wait(f"document.querySelector('{NOTE}').textContent.startsWith('The filters of')")
    assert page.js("[HD.eq.phones.on, HD.store.get('phones', []).length]") == [False, 0] and page.errors == []


def test_a_file_of_filters_is_asked_for_in_the_menu(songs):  # noqa: F811
    page = songs({"1 a": [(440, 2)]})
    page.js(f"HD.ui.show('eq'); window.asked = 0; document.querySelector('{EQ} .peq input[type=file]').click = () => asked++; HD.store.put('phones', [{{name: 'HD 600', filters: {FILTERS}}}]); HD.refresh('eq'); 1")
    page.click(f"{EQ} .more")
    assert "Import a file of AutoEq…" in page.menu() and "Delete HD 600" not in page.menu()
    page.choose("Import a file of AutoEq…")
    page.set(f"{EQ} .peq select", "HD 600")
    page.click(f"{EQ} .more")
    page.choose("Delete HD 600")
    assert page.js("[asked, HD.store.get('phones').length, HD.eq.phones.on]") == [1, 0, False]
    page.click("#msg button")
    assert page.js("[HD.store.get('phones').length, HD.eq.phones.on]") == [1, True] and page.errors == []


def test_the_box_and_its_words_stand_apart(songs):  # noqa: F811
    page = songs({"1 a": [(440, 2)]})
    page.js("HD.ui.show('eq'); 1")
    gap, off = page.js(f"""(() => {{ const l = document.querySelector('{EQ} .peq .c'), i = l.querySelector('input').getBoundingClientRect(), t = l.querySelector('span').getBoundingClientRect();
        return [t.left - i.right, Math.abs((t.top + t.bottom) / 2 - (i.top + i.bottom) / 2)] }})()""")
    assert 6 <= gap <= 10 and off <= 1


def test_the_buttons_stay_on_the_line_of_their_list(songs):  # noqa: F811
    """The list gives way before a button goes to a line of its own."""
    page = songs({"1 a": [(440, 2)]})
    page.js(f"HD.store.put('phones', [{{name: 'KZ AS16 Pro', filters: {FILTERS}}}]); HD.setEq({{phones: {{on: true, name: 'KZ AS16 Pro', filters: {FILTERS}}}}}); HD.ui.show('eq'); HD.refresh('eq'); 1")
    lines = f"""(w => {{ const e = document.querySelector('{EQ} #eq'); e.style.flex = 'none'; e.style.width = w + 'px';
        return [...e.querySelectorAll('.row')].map(r => {{ const m = [...r.children].filter(c => c.offsetWidth).map(c => {{ const b = c.getBoundingClientRect(); return (b.top + b.bottom) / 2 }}); return Math.max(...m) - Math.min(...m) < 8 }}) }})"""
    assert page.js(f"{lines}(530)") == [True, True] and page.js(f"{lines}(900)") == [True, True]
    assert page.js(f"[...document.querySelectorAll('{EQ} .row select[aria-label=Preset], {EQ} .row select[aria-label=Headphones]')].map(s => s.offsetWidth)") == [230, 230]  # with room they are as wide as ever


def test_damaged_data_is_left_out(page):
    page.js("HD.store.put('eq', {on: true, name: 'Flat', bands: Array(10).fill(0), phones: {on: true, name: 'x', filters: [{k: 'PK', f: 1e9, g: 1, q: 1}]}}); 1")
    page.reload()
    assert page.js("HD.eq.phones") == {"on": False, "name": "", "filters": []}
    assert page.js("(d => { d.phones = [{name: 'x', filters: [{k: 'toString', f: 100, g: 1, q: 1}]}]; return HD.importData(d, 'merge') })(HD.exportData())") == "This file is damaged, so nothing was imported."
    assert math.isfinite(page.js("HD.peqAt([], 100)"))


def test_evened_out_twice(songs):  # noqa: F811
    """A preset for headphones in the bands, and filters for headphones below them: Oli says so and can make the bands flat."""
    page = songs({"1 a": [(440, 2)]})
    kz = [2, 1.9, 1.7, 1.2, .3, -.8, -2.1, -2.9, -2.9, -1.9, -.9, .3, 1.2, 1.7, 1.8]
    hz = [32, 50, 80, 125, 200, 300, 500, 750, 1200, 1900, 3000, 4600, 7000, 11000, 18000]
    filters = str([{"k": "PK", "f": f, "g": g, "q": 2.15} for f, g in zip(hz, kz)]).replace("'k'", "k").replace("'PK'", "'PK'")
    note, button = f"{EQ} .peq > p", f"document.querySelector('{EQ} .peq .bands_').checkVisibility()"
    page.js(f"HD.ui.show('eq'); HD.setEq({{on: true, name: 'My curve', own: true, bands: {kz}, phones: {{on: true, name: 'KZ', filters: {filters}}}}}); HD.refresh('eq'); 1")
    assert "done twice" in page.text(note)[0] and page.js(button)  # the same curve, whatever its name is
    assert "twice" in page.text(f"{EQ} #eq > .m.s")[0]
    page.click(f"{EQ} .peq .bands_")
    assert page.js("[HD.eq.name, Math.max(...HD.eq.bands), HD.eq.phones.on]") == ["Flat", 0, True] and page.text(note) == [""] and not page.js(button)
    page.click("#msg button")
    assert page.js("HD.eq.name") == "My curve" and page.js(button)
    # by its name too, and not for a preset of another kind, or while one of the two is off
    page.js(f"HD.setEq({{name: 'KZ AS16 Pro', own: false, bands: Array(15).fill(1).with(0, 3)}}); HD.refresh('eq'); 1")
    assert page.js(button)
    page.set(f"{EQ} select", "Bass boost")
    assert not page.js(button)
    page.js(f"HD.setEq({{name: 'KZ AS16 Pro', own: false, bands: {kz}, phones: {{...HD.eq.phones, on: false}}}}); HD.refresh('eq'); 1")
    assert not page.js(button) and page.errors == []
