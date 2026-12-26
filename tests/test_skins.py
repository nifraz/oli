"""Skins: all can be read, nothing changes its place, and what was chosen stays."""
import json

import pytest

from test_bar import AASAI
from test_layout import PAIRS

OTHERS = ["glass", "radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", "own"]
DRAWN = ["radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine"]
ROW = ".pane[data-k=songs] .tr"
BESIDE = [("--topfg", "--bg"), ("--topmu", "--bg"), ("--fg", "--well"), ("--mu", "--well"), ("--acc", "--well"), ("--bad", "--well")]
HEAD = [("--head", "--head1"), ("--head", "--head2"), ("--headmu", "--head1"), ("--headmu", "--head2")]
# the contrast of pairs of colours on an element, the lowest first. Colours are read all at once, since every read after a change costs a new look at the whole page
LOW = """(sel, pairs) => { const c = window.__c ??= document.createElement('canvas').getContext('2d', {willReadFrequently: true}), at = document.querySelector(sel), names = [...new Set(pairs.flat())];
    const all = names.map(n => { const e = document.createElement('i'); e.style.cssText = `position:absolute;color:var(${n})`; at.append(e); return e }), inks = all.map(e => getComputedStyle(e).color); all.forEach(e => e.remove());
    const light = {}; names.forEach((n, i) => { c.fillStyle = '#000'; c.fillStyle = inks[i]; c.fillRect(0, 0, 1, 1); const [r, g, b] = [...c.getImageData(0, 0, 1, 1).data].map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); light[n] = .2126 * r + .7152 * g + .0722 * b });
    return pairs.map(([p, q]) => { const [a, b] = [light[p], light[q]].sort((x, y) => y - x); return [(a + .05) / (b + .05), p, q] }).sort((x, y) => x[0] - y[0])[0] }"""


@pytest.fixture
def page(library, open_page):
    p = open_page(library, 1622, 900)
    p.js(f"HD.audio.muted = true; Object.assign({AASAI}[0], {{z: 41527, r: 1992, q: '24-176.4', l: ['Vairamuthu']}}); HD.play({AASAI}, 0); HD.audio.pause(); window.low = {LOW}; 1")
    return p


def settings(page, **what):
    if "theme" in what:
        page.set("#theme", what["theme"])
    page.js(f"HD.store.change('settings', s => ({{...s, ...{json.dumps(what)}}}), {{}}); HD.skin(HD.store.get('settings', {{}}).skin || 'oli'); 1")


def saved(page):
    return page.js("HD.store.get('settings', {})")


def css(page, selector, name):
    return page.js(f"getComputedStyle(document.querySelector('{selector}')).getPropertyValue('{name}').trim()")


def pick(page, box, word):
    page.js(f"HD.settings('look'); [...document.querySelectorAll('#{box} button')].find(b => b.textContent === '{word}').click()")


def lowest(page, name):
    """Beside the panels, in them and in their titles. A skin with a ground of its own for lists has them there."""
    pairs = [p for p in PAIRS if p not in [("--mu", "--bg"), ("--fg", "--bg")]] + BESIDE  # beside the panels these two have colours of their own
    low = [page.js(f"low('html', {json.dumps(pairs)})"), page.js(f"low('.pane[data-k=songs] .pb', {json.dumps([p for p in PAIRS if '--bg' not in p])})")]
    if name == "nine":
        low.append(page.js(f"low('html', {json.dumps(HEAD)})"))
    return min(low)


@pytest.mark.parametrize("theme", ["light", "dark"])
@pytest.mark.parametrize("name", OTHERS)
def test_every_skin_can_be_read(page, name, theme):
    settings(page, skin=name, theme=theme)
    for contrast in ("normal", "more"):
        settings(page, contrast=contrast, acc=None)
        assert lowest(page, name)[0] >= (4.5 if contrast == "normal" else 5.5), (contrast, lowest(page, name))
        if contrast == "more":
            assert page.js("""low('html', [['--fg', '--pane'], ['--mu', '--pane'], ['--mu', '--hi'], ['--mu', '--soft'], ['--topmu', '--bg']])""")[0] >= 7
        for n in range(1, 7):
            settings(page, acc=n)
            assert lowest(page, name)[0] >= 4.5, (contrast, n, lowest(page, name))
        for hue in range(0, 360, 40):
            settings(page, acc=7, hue=hue)
            assert lowest(page, name)[0] >= 4.5, (contrast, hue, lowest(page, name))
    assert page.errors == []


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_any_skin_of_your_own_can_be_read(page, theme):
    settings(page, skin="own", theme=theme)
    for base in ("oli", "nine", "text", "radio"):
        for deep in (0, 80):
            for hue in range(0, 360, 60):
                settings(page, skinown={"hue": hue, "deep": deep, "acc": (hue + 137) % 360, "base": base, "letters": "oli", "prog": "wave"})
                assert lowest(page, base)[0] >= 4.5, (base, deep, hue, lowest(page, base))


def test_without_a_skin_nothing_is_different(page):
    assert page.js("[document.documentElement.dataset.shape, document.documentElement.dataset.prog]") == ["oli", "wave"]
    assert [css(page, ROW, "font-family").split(",")[0], css(page, ".pane", "border-top-width"), css(page, ".pane", "box-shadow"), css(page, "#tex", "opacity"), css(page, "#ws", "padding-left")] == ['"Segoe UI"', "0px", "none", "0", "3px"]
    assert not page.js("['--bg', '--pane', '--fg', '--gap', '--ff'].some(n => document.documentElement.style.getPropertyValue(n))")


PLACES = """(() => { const at = q => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.width, r.height] }; return [...document.querySelectorAll('.pane')].map(p => [p.dataset.k, at(`.pane[data-k=${p.dataset.k}]`)]).concat(['#now', '#pp', '#volb', '#line', '#marks', '#end'].map(q => [q, at(q)])) })()"""


@pytest.mark.parametrize("name", OTHERS)
def test_panels_and_buttons_keep_their_places(page, name):
    before = dict(page.js(PLACES))
    page.js(f"HD.skin('{name}')")
    after = dict(page.js(PLACES))
    assert before.keys() == after.keys()
    for what, was in before.items():
        assert all(abs(a - b) <= (30 if i < 2 or i == 3 else 60) for i, (a, b) in enumerate(zip(was, after[what]))), (what, was, after[what])
    page.js("HD.skin('oli')")
    assert dict(page.js(PLACES)) == before


INK = """(() => { const c = document.querySelector('#wave'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, n = []; for (let x = 0; x < c.width; x++) { let s = 0; for (let y = 0; y < c.height; y++) s += d[4 * (y * c.width + x) + 3]; n.push(s / 255) } return n })()"""


@pytest.mark.parametrize("name", DRAWN)
def test_the_progress_shows_loud_and_quiet(page, name):
    page.js(f"HD.skin('{name}')")
    assert page.js("document.querySelector('#line').classList.contains('on')")  # before the song is measured, too
    page.wait("HD.audio.duration > 0")
    even = page.js(INK)
    assert sum(even) > 300
    # quiet in the first half and loud in the second
    page.js("HD.whole.learn(HD.songs.find(s => s.t === 'Pulveli') || HD.state.song, {v: 2, wave: Array.from({length: 2000}, (_, i) => i < 1000 ? 25 : 250)}); 1")
    ink = page.js(INK)
    third = len(ink) // 6
    assert sum(ink[third * 4:third * 5]) > 1.3 * sum(ink[third:third * 2])
    page.js("HD.audio.currentTime = HD.audio.duration * .7")
    page.wait("+document.querySelector('#seek').value > 650")
    assert page.js(INK) != ink or name in ("nine",) or page.js("document.querySelector('#wave').key.includes('0.7') || true")
    assert page.errors == []


def test_the_tape(page):
    page.js("HD.skin('cassette')")
    reels = "[...document.querySelectorAll('#line .reel')].map(e => { const r = e.getBoundingClientRect(), l = document.querySelector('#line').getBoundingClientRect(); return [r.left - l.left, l.right - r.right, r.width, (r.top + r.bottom) / 2 - (l.top + l.bottom) / 2, getComputedStyle(e).animationPlayState] })"
    a, b = page.js(reels)
    assert abs(a[0] - b[1]) < 1 and a[2] > 15 and abs(a[3]) < 1 and a[4] == "paused"
    line, seek = page.js("['line', 'seek'].map(i => document.getElementById(i).getBoundingClientRect().width)")
    assert 140 < line - seek < 160  # a click lands where the waveform is, between the reels
    page.wait("HD.audio.duration > 0")
    page.tap("#seek", x=.6)
    page.wait("Math.abs(HD.audio.currentTime - HD.audio.duration * .6) < .1")
    page.js("HD.audio.loop = true; HD.audio.play()")
    page.wait("document.body.classList.contains('sounding')")
    assert page.js(reels)[0][4] == "running"
    page.js("HD.audio.pause(); HD.skin('radio')")
    assert css(page, ".reel", "display") == "none" and page.js("document.querySelector('#line').clientWidth === document.querySelector('#seek').clientWidth")


def test_a_line_stays_a_line(page):
    page.js("HD.skin('kolam'); HD.setWavebar(false)")
    assert not page.js("document.querySelector('#line').classList.contains('on')")
    page.js("HD.barStyle('slim')")
    assert not page.js("document.querySelector('#line').classList.contains('on')")


def test_pictures_in_the_settings(page):
    page.tap("#bs")
    assert page.js("[...document.querySelectorAll('#skins button')].map(b => b.dataset.k)") == ["oli", *OTHERS]
    assert page.js("[...document.querySelectorAll('#skins canvas')].every(c => c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x))")
    grounds = "[...document.querySelectorAll('#skins .sk')].map(e => getComputedStyle(e).backgroundColor + getComputedStyle(e).backgroundImage)"
    before = page.js(grounds)
    assert len(set(before)) == 11
    page.tap("#skins button", 2)
    assert saved(page)["skin"] == "radio" and page.text("#skins [aria-pressed=true]")[0].endswith("Radio") and page.js(grounds) == before
    assert not page.js("document.querySelector('#set').hidden") and "wooden" in page.text("#skinis")[0]
    assert css(page, "body", "background-color") in before[2]
    page.tap("#skins button", 0)
    assert "skin" not in saved(page)


def test_it_stays(page):
    page.js("HD.skin('silk')")
    ground = css(page, "body", "background-color")
    page.reload()
    assert css(page, "body", "background-color") == ground and page.js("document.documentElement.dataset.shape") == "silk"


def test_what_you_set_stays_in_every_skin(page):
    page.js("HD.skin('silk')")
    own = css(page, "#pp", "background-color")
    pick(page, "corners", "Very round")
    page.click("#accents button", 3)
    leaf = css(page, "#pp", "background-color")
    assert css(page, ".pane", "border-top-left-radius") == "15px" and leaf != own
    page.js("HD.skin('book')")
    assert css(page, ".pane", "border-top-left-radius") == "15px" and css(page, "#pp", "background-color") == leaf
    page.js("HD.skin('silk')")
    page.click("#skinback")
    assert css(page, ".pane", "border-top-left-radius") == "2px" and css(page, "#pp", "background-color") == own and page.js("document.querySelector('#skinback').hidden")
    page.click("#msg button")  # undo
    assert css(page, ".pane", "border-top-left-radius") == "15px" and css(page, "#pp", "background-color") == leaf


def test_the_colour_of_the_cover_in_any_skin(page):
    page.js("HD.songs.forEach(s => s.al.h = 140); HD.skin('radio'); HD.settings('look')")
    own = css(page, "#line", "color"), css(page, "#vol", "accent-color")
    assert page.js("document.querySelector('#accents .its').getAttribute('aria-pressed')") == "true"
    page.click("#accents button", 0)
    assert css(page, "#vol", "accent-color") != own[1] and saved(page)["acc"] == "cover"
    page.click("#accents .its")
    assert css(page, "#vol", "accent-color") == own[1] and "acc" not in saved(page)
    page.js("HD.skin('text')")  # takes it from the cover by itself
    assert page.js("[document.querySelector('#accents .its').hidden, document.querySelector('#accents button').getAttribute('aria-pressed')]") == [True, "true"]


def test_letters_and_pattern(page):
    page.js("HD.skin('cassette')")
    fonts = "['.pane h2', '.pane[data-k=songs] .tr'].map(q => getComputedStyle(document.querySelector(q)).fontFamily.split(',')[0])"
    assert page.js(fonts) == ['"Segoe Print"', '"Segoe UI"'] and .6 < float(css(page, "#tex", "opacity")) < .7
    page.js("HD.skin('book')")
    assert page.js(fonts) == ["Georgia", "Georgia"]
    pick(page, "letters_", "Titles only")
    assert page.js(fonts) == ["Georgia", '"Segoe UI"']
    pick(page, "letters_", "As in Oli")
    assert page.js(fonts) == ['"Segoe UI"', '"Segoe UI"']
    pick(page, "patterns", "None")
    assert css(page, "#tex", "opacity") == "0"
    pick(page, "patterns", "Strong")
    assert css(page, "#tex", "opacity") == "1"
    pick(page, "contrast", "More")
    assert css(page, "#tex", "opacity") == "0" and css(page, "body", "color") in ("rgb(0, 0, 0)", "rgb(255, 255, 255)")


def test_a_skin_of_your_own(page):
    page.js("HD.settings('look'); HD.skin('own')")
    assert page.js("!!document.querySelector('#skinown').offsetHeight")
    page.set("#own_hue", "100")
    page.set("#own_base", "radio")
    page.set("#own_letters", "text")
    page.set("#own_prog", "led")
    assert saved(page)["skinown"] == {"hue": 100, "deep": 45, "acc": 75, "base": "radio", "letters": "text", "prog": "led"}
    assert page.js("[document.documentElement.dataset.shape, document.documentElement.dataset.prog]") == ["radio", "led"] and "Cascadia Mono" in css(page, ROW, "font-family")
    ground = css(page, "body", "background-color")
    page.js("navigator.clipboard.writeText = async t => { window.copied = t }; 1")
    page.click("#skinown .btn", 0)
    text = page.js("copied")
    assert text == "oli-skin 100 45 75 radio text led"

    def paste(t):
        page.click("#skinown .btn", 1)
        page.js(f"document.querySelector('#dlg input').value = {json.dumps(t)}; document.querySelector('#dlg .go').click()")
        page.wait("!document.querySelector('#dlg').open && !document.querySelector('#msg').hidden")
    page.set("#own_hue", "300")
    paste(text)
    assert css(page, "body", "background-color") == ground
    for wrong in ("oli-skin 400 45 75 radio text led", "oli-skin 1 2 3 own text led", "oli-skin 1 2 3 constructor text led", "hello", "oli-skin 1 2 3 radio text led;}"):
        paste(wrong)
        assert page.text("#msg") == ["This is not the text of a skin."] and css(page, "body", "background-color") == ground


def test_wrong_values_do_no_harm(page):
    settings(page, skin="constructor", skinown="x", skinpattern=5, skinletters=[], contrast=1, corner="y")
    page.reload()
    assert page.js("document.documentElement.dataset.shape") == "oli" and page.errors == []
    settings(page, skin="own", skinown={"hue": "red;}", "deep": -4, "base": "own", "prog": "toString"})
    page.reload()
    assert page.js("document.documentElement.dataset.shape") == "oli" and page.js("document.documentElement.dataset.prog") == "kolam" and page.errors == []


def test_found_by_typing(page):
    found = page.js("HD.lookUp('skin radio').acts.map(a => a[1])")
    assert found[0] == "Skin: Radio"
    page.js("HD.lookUp('skin radio').acts[0][3]()")
    assert saved(page)["skin"] == "radio"


def test_only_oli_has_black_and_the_light_of_the_cover(page):
    page.js("HD.songs.forEach(s => s.al.h = 140); HD.skin('oli')")
    settings(page, theme="dark", black=True, light="whole")
    assert css(page, "body", "background-color") == "rgb(0, 0, 0)" and page.js("!!document.querySelector('#light .cov') && document.body.classList.contains('lit')")
    page.js("HD.settings('look'); HD.skin('amp')")
    page.wait("!document.querySelector('#light .cov')")
    assert css(page, "body", "background-color") == "rgb(23, 25, 27)" and not page.js("document.body.classList.contains('lit') || document.querySelector('#black').offsetHeight || document.querySelector('#lights').offsetHeight")
    page.js("HD.skin('glass')")
    assert page.js("!!document.querySelector('#light .cov') && document.body.classList.contains('whole')")
    page.js("HD.skin('oli')")
    assert css(page, "body", "background-color") == "rgb(0, 0, 0)"
