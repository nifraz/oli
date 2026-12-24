"""The settings window, and what it does to the look."""
import pytest

ROW = ".pane[data-k=songs] .tr"
AASAI = "HD.albums.find(a => a.t === 'Aasai')"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey')"
SHOWN = "!document.querySelector('#set').hidden"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("HD.audio.muted = true")
    return p


def css(page, selector, name):
    return page.js(f"getComputedStyle(document.querySelector('{selector}')).getPropertyValue('{name}').trim()")


def pick(page, box, word):
    page.js(f"[...document.querySelectorAll('#{box} button')].find(b => b.textContent === '{word}').click()")


def pressed(page, box):
    return page.text(f"#{box} [aria-pressed=true]")


def test_open_and_close(page):
    page.tap("#bs")
    assert page.js(SHOWN) and page.text("#sett") == ["Look"]
    page.tap("#bs")
    assert not page.js(SHOWN)
    page.tap("#bs")
    page.press("Escape")
    assert not page.js(SHOWN)
    page.tap("#bs")
    page.tap("#accents button", 2)
    assert page.js(SHOWN)
    page.tap(ROW, 1, x=.1)
    assert not page.js(SHOWN)


def test_sections(page):
    page.tap("#bs")
    names = page.text("#set nav button")
    assert names == ["Look", "Player bar", "Menus", "Library", "Sound", "Your data"]
    for i, name in enumerate(names):
        page.tap("#set nav button", i)
        assert page.text("#sett") == [name] and page.js("[...document.querySelectorAll('#set section')].filter(s => s.offsetHeight).length") == 1
    page.tap("#set .shut")
    page.tap("#bs")
    assert page.text("#sett") == ["Your data"]  # where it was


@pytest.mark.parametrize("width,height", [(1615, 929), (900, 500), (480, 700), (340, 520)])
def test_fits(library, open_page, width, height):
    page = open_page(library, width, height)
    for part in ("look", "bar", "menus", "library", "sound", "data"):
        page.js(f"HD.settings('{part}')")
        assert page.js("""(() => { const s = document.querySelector('#set'), r = s.getBoundingClientRect(), p = s.querySelector('.pg');
            return r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && p.scrollWidth <= p.clientWidth })()"""), part


def test_everything_has_a_name(page):
    for part in ("look", "bar", "menus", "library", "sound", "data"):
        page.js(f"HD.settings('{part}')")
        assert page.js("""[...document.querySelectorAll('#set :is(input, select, button)')].filter(e => e.offsetWidth && !(e.getAttribute('aria-label')
            || e.textContent.trim() && e.tagName === 'BUTTON' || e.labels?.length || e.getAttribute('aria-labelledby'))).map(e => e.outerHTML)""") == [], part


def test_black(page):
    page.js("HD.store.change('settings', s => ({...s, theme: 'dark'}), {})")
    page.reload()
    assert css(page, "body", "background-color") != "rgb(0, 0, 0)"
    pick(page, "black", "Black")
    assert css(page, "body", "background-color") == "rgb(0, 0, 0)"
    page.reload()
    assert css(page, "body", "background-color") == "rgb(0, 0, 0)" and pressed(page, "black") == ["Black"]
    page.set("#theme", "light")
    assert css(page, "body", "background-color") == "rgb(221, 228, 232)"


def test_corners(page):
    assert css(page, ".pane", "border-top-left-radius") == "8px"
    pick(page, "corners", "Square")
    page.reload()
    assert css(page, ".pane", "border-top-left-radius") == "1px" and pressed(page, "corners") == ["Square"]
    pick(page, "corners", "Round")
    assert css(page, ".pane", "border-top-left-radius") == "8px" and "corner" not in page.js("HD.store.get('settings')")


def test_density(page):
    assert pressed(page, "density") == ["Normal"]
    pick(page, "density", "Roomy")
    assert page.js(f"document.querySelector('{ROW}').offsetHeight") == 38 and css(page, ":root", "--fs") == "14px"
    page.reload()
    assert pressed(page, "density") == ["Roomy"] and page.js("[+document.querySelector('#rowh').value, +document.querySelector('#fsz').value]") == [38, 14]
    page.js("HD.settings('look')")
    page.set("#rowh", "33")
    assert pressed(page, "density") == []


def test_own_colour(page):
    page.js("HD.settings('look')")
    assert page.js("document.querySelector('#hueline').offsetHeight") == 0
    page.tap("#accents .own")
    assert page.js("document.querySelector('#hueline').offsetHeight") > 0
    page.set("#hue", "30")
    one = css(page, "#pp", "background-color")
    page.set("#hue", "250")
    assert css(page, "#pp", "background-color") != one
    page.reload()
    assert css(page, "#pp", "background-color") != one and page.js("document.querySelector('#accents .own').getAttribute('aria-pressed')") == "true"


def test_light_of_the_cover(page):
    classes = "['lit', 'whole'].filter(c => document.body.classList.contains(c))"
    assert page.js(classes) == [] and pressed(page, "lights") == ["Soft"]
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    assert page.js(classes) == ["lit"] and page.js("document.querySelector('#light').children.length") == 0
    pick(page, "lights", "Whole page")
    assert page.js(classes) == ["lit", "whole"] and page.js("document.querySelectorAll('#light .cov').length") == 1
    page.js(f"HD.play({ALAI}.s, 0); HD.audio.pause()")
    page.wait("document.querySelectorAll('#light .cov').length === 1")  # after a moment only the new one
    page.reload()
    assert "whole" in page.js(classes)
    pick(page, "lights", "Off")
    page.wait("document.querySelectorAll('#light .cov').length === 0")
    assert page.js(classes) == [] and page.errors == []


def test_the_light_is_behind_everything(page):
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    pick(page, "lights", "Whole page")
    assert page.js("""[[.5, .5], [.02, .02], [.5, .98]].every(([x, y]) => !document.elementsFromPoint(innerWidth * x, innerHeight * y).some(e => e.closest('#light')))""")
    page.tap(ROW, 1)
    assert page.js("HD.selected().length") == 1


def test_height_of_the_waveform(page):
    before = page.js("document.querySelector('#line').offsetHeight")
    page.js("HD.settings('bar')")
    page.set("#waveh", "30")
    assert page.js("document.querySelector('#line').offsetHeight") == 30 < before
    page.reload()
    assert page.js("[document.querySelector('#line').offsetHeight, +document.querySelector('#waveh').value]") == [30, 30]


def test_wrong_values_do_no_harm(page):
    page.js("HD.store.change('settings', s => ({...s, menuoff: 5, baroff: 'be', light: 'x', corner: 'y', black: 1, acc: 99, hue: null}), {})")
    page.reload()
    assert page.errors == []
    page.tap(ROW, 0, button="right")
    assert "Go to" in page.menu() and page.js("document.querySelector('#be').offsetWidth") > 0
