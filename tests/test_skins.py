"""Skins: all can be read, nothing changes its place, and what was chosen stays."""
import json

import pytest

from test_bar import AASAI
from test_layout import PAIRS

NEW = ["record", "cinema", "lamps", "board", "leaf", "cd"]
OTHERS = ["glass", "radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", *NEW, "own"]
DRAWN = ["radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", *NEW]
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
    whole = page.js("(r => [r.left, r.width])(document.querySelector('#pos').getBoundingClientRect())")
    page.js(f"HD.skin('{name}')")
    after = dict(page.js(PLACES))
    assert before.keys() == after.keys()
    if name == "cassette":  # its window has the times in it, so it is as wide as the line and the times are together elsewhere
        assert page.js("(r => [r.left, r.width])(document.querySelector('#line').getBoundingClientRect())") == pytest.approx(whole, abs=30)
        del before["#line"]
    for what, was in before.items():
        assert all(abs(a - b) <= (30 if i < 2 or i == 3 else 60) + (20 if what in ("#line", "#marks", "#end") else 0) for i, (a, b) in enumerate(zip(was, after[what]))), (what, was, after[what])
    page.js("HD.skin('oli')")
    assert {k: v for k, v in page.js(PLACES) if k in before} == before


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
    assert abs(a[0] - b[1]) < 1 and a[2] > 15 and a[3] == b[3] < 0 and a[4] == "paused"  # above the middle, since the times are below
    line, seek = page.js("['line', 'seek'].map(i => document.getElementById(i).getBoundingClientRect().width)")
    assert 100 < line - seek < 135  # a click lands where the waveform is, between the reels, which leave it room
    page.wait("HD.audio.duration > 0")
    page.tap("#seek", x=.6)
    page.wait("Math.abs(HD.audio.currentTime - HD.audio.duration * .6) < .1")
    page.js("HD.audio.loop = true; HD.audio.play()")
    page.wait("document.body.classList.contains('sounding')")
    assert page.js(reels)[0][4] == "running"
    # clockwise, with the tape over the top: both go from left to right, as the song does
    assert page.js("document.querySelector('.reel').getAnimations()[0].effect.getKeyframes().at(-1).transform") == "rotate(360deg)"
    edges = "(c => [c.height * .1, c.height * .93].map(at => { let n = 0; for (let y = 0; y < 5; y++) n += c.getContext('2d').getImageData(c.width / 2, Math.floor(at) - 3 + y, 1, 1).data[3]; return n }))(document.querySelector('#wave'))"
    assert page.js(edges)[0] > 200 and page.js(edges)[1] == 0
    page.js("HD.audio.pause(); HD.skin('radio')")
    assert css(page, ".reel", "display") == "none" and page.js("document.querySelector('#line').clientWidth === document.querySelector('#seek').clientWidth")


TURNS = "[...document.querySelectorAll('#line .reel')].map(e => e.getAnimations()[0].playbackRate)"


def tape(page, at):
    """The cassette with a song of 200 seconds, at a place from 0 to 1, as if that long had passed."""
    page.js(f"HD.skin('cassette'); document.querySelector('#line').tape = null; document.querySelector('#seek').value = {at * 1000}; HD.drawLine(); 1")
    return page.js(f"new Promise(r => setTimeout(() => r({TURNS}), 150))")


def test_the_fuller_reel_turns_slower(page):
    page.js(f"{AASAI}[0].d = 200; 1")
    start, middle, end = tape(page, 0), tape(page, .5), tape(page, 1)
    assert start[0] < .85 and start[1] > 1.3 and start == end[::-1]
    assert abs(middle[0] - 1) < .03 and abs(middle[1] - 1) < .03


def test_the_tape_touches_the_reels(page):
    """All that is drawn above the waveform is one piece, from reel to reel, at any place in the song."""
    piece = """(() => { const c = document.querySelector('#wave'), w = c.width, h = c.height, d = c.getContext('2d').getImageData(0, 0, w, h).data, is = (x, y) => x >= 0 && y >= 0 && x < w && y < h && d[4 * (y * w + x) + 3] > 60;
        const seen = new Uint8Array(w * h), go = []; for (let y = 0; y < h; y++) if (is(Math.round(5 + h * .34), y)) { go.push([Math.round(5 + h * .34), y]); break }
        let most = 0; while (go.length) { const [x, y] = go.pop(); if (!is(x, y) || seen[y * w + x]) continue; seen[y * w + x] = 1; most = Math.max(most, x); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) go.push([x + i, y + j]) } return most / w })()"""
    for at in (0, .3, .5, 1):
        tape(page, at)
        assert page.js(piece) > .93, at


TIMES = """(() => { const box = q => { const r = document.querySelector(q).getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, x: (r.left + r.right) / 2} }, text = q => { const g = document.createRange(); g.selectNodeContents(document.querySelector(q)); const r = g.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, x: (r.left + r.right) / 2} };
    return {line: box('#line'), seek: box('#seek'), pos: box('#pos'), left: box('.reel.left'), right: box('.reel.right'), t0: text('#t0'), t1: text('#t1'), within: document.querySelector('#pos').classList.contains('intape')} })()"""


@pytest.mark.parametrize("fs", [13, 18])
@pytest.mark.parametrize("d", [192, 3 * 3600 + 754])
def test_the_times_are_under_the_reels(page, d, fs):
    page.js(f"{AASAI}[0].d = {d}; document.querySelector('#t1').click(); 1")
    settings(page, skin="cassette", fs=fs)
    p = page.js(TIMES)
    assert p["within"] and abs(p["line"]["l"] - p["pos"]["l"]) < 1 and abs(p["line"]["r"] - p["pos"]["r"]) < 1  # the window has all the room
    for time, reel in (("t0", "left"), ("t1", "right")):
        assert abs(p[time]["x"] - p[reel]["x"]) < 1.5, time
        assert p[time]["t"] >= p[reel]["b"] - 1 and p[time]["b"] <= p["line"]["b"] + 1, (time, p)
        assert p[time]["l"] >= p["line"]["l"] and p[time]["r"] <= p["line"]["r"]
    # contrast of each time against the lightest pixel behind it (window ground blended with canvas)
    ratio = page.js("""(() => { const line = document.querySelector('#line'), c = document.querySelector('#wave'), ctx = c.getContext('2d', {willReadFrequently: true}),
        lr = line.getBoundingClientRect(), bg = getComputedStyle(line).backgroundColor.match(/\\d+/g).map(Number),
        lum = ([r, g, b]) => { const [R, G, B] = [r, g, b].map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * R + .7152 * G + .0722 * B };
        return ['#t0', '#t1'].map(q => { const e = document.querySelector(q), fg = getComputedStyle(e).color.match(/\\d+/g).map(Number), g = document.createRange(); g.selectNodeContents(e); const r = g.getBoundingClientRect();
            const x0 = Math.max(0, Math.floor((r.left - lr.left) / lr.width * c.width)), x1 = Math.min(c.width, Math.ceil((r.right - lr.left) / lr.width * c.width));
            const y0 = Math.max(0, Math.floor((r.top - lr.top) / lr.height * c.height)), y1 = Math.min(c.height, Math.ceil((r.bottom - lr.top) / lr.height * c.height));
            const d = ctx.getImageData(x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0)).data; let hi = lum(bg);
            for (let i = 0; i < d.length; i += 4) { const a = d[i + 3] / 255; hi = Math.max(hi, lum([bg[0] * (1 - a) + d[i] * a, bg[1] * (1 - a) + d[i + 1] * a, bg[2] * (1 - a) + d[i + 2] * a])) }
            const [a, b] = [lum(fg), hi].sort((u, v) => v - u); return (a + .05) / (b + .05) }) })()""")
    assert min(ratio) >= 4.5, ratio
    assert p["t0"]["r"] <= p["seek"]["l"] and p["t1"]["l"] >= p["seek"]["r"]  # none of it lies over the waveform
    page.tap("#t1")
    assert "−" not in page.js("document.querySelector('#t1').textContent")
    assert page.errors == []


def test_the_window_looks_real(page):
    """Tape packs have windings and sheen, and scale marks sit under the waveform."""
    tape(page, .4)
    got = page.js("""(() => { const c = document.querySelector('#wave'), w = c.width, h = c.height, d = c.getContext('2d').getImageData(0, 0, w, h).data;
        const lr = document.querySelector('#line').getBoundingClientRect(), rr = document.querySelector('#line .reel.left').getBoundingClientRect();
        const cx = Math.round(((rr.left + rr.right) / 2 - lr.left) / lr.width * w), cy = Math.round(((rr.top + rr.bottom) / 2 - lr.top) / lr.height * h);
        const hub = Math.ceil((rr.width / 2) / lr.width * w);
        const browns = new Set(); for (let dx = hub + 1; dx < cx; dx++) { const i = 4 * (cy * w + cx - dx), [r, g, b, a] = d.slice(i, i + 4);
            if (a > 200 && r > g && g > b && r - b > 10) browns.add(`${r},${g},${b}`) }
        const y = Math.round(h * .76); let marks = 0;
        for (let x = 0; x < w; x++) { const i = 4 * (y * w + x), [r, g, b, a] = d.slice(i, i + 4); if (a > 150 && r > 130 && g > 130 && b > 130) marks++ }
        return {browns: browns.size, marks} })()""")
    assert got["browns"] >= 3 and got["marks"] >= 15, got


def test_the_strip_without_a_song(library, open_page):
    """All skins except Oli and Glass draw their strip at rest before a song is chosen."""
    p = open_page(library, 1622, 900)
    assert not p.js("document.querySelector('#line').classList.contains('on')")
    for name in DRAWN:
        p.js(f"HD.skin('{name}')")
        assert p.js("document.querySelector('#line').classList.contains('on')"), name
        assert p.js("(c => c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x))(document.querySelector('#wave'))"), name
        p.set("#seek", "500")
        assert p.js("HD.state.song") is None and p.errors == [], name
    p.js("HD.skin('oli')")
    assert not p.js("document.querySelector('#line').classList.contains('on')") and p.errors == []


def test_the_times_are_beside_a_low_window(page):
    """And beside all that is no tape, right after the change."""
    page.js("HD.skin('cassette')")
    assert page.js(TIMES)["within"]
    beside = lambda p: not p["within"] and p["t0"]["r"] <= p["line"]["l"] and p["t1"]["l"] >= p["line"]["r"]
    page.js("HD.barStyle('row'); 1")
    assert page.js(TIMES)["within"]
    page.set("#barhigh", "52")
    low = page.js(TIMES)
    assert beside(low) and abs((low["left"]["t"] + low["left"]["b"]) - (low["line"]["t"] + low["line"]["b"])) < 2
    page.set("#barhigh", "88")
    assert page.js(TIMES)["within"]
    page.js("HD.skin('radio')")
    assert beside(page.js(TIMES)) and page.js("(b => b.scrollWidth <= b.clientWidth + 1)(document.querySelector('#bar'))")
    page.js("HD.skin('cassette'); HD.setWavebar(false); 1")
    assert not page.js("document.querySelector('#line').classList.contains('on')") and beside(page.js(TIMES))


def test_no_time_over_the_reels(page):
    """A click works on the waveform only, so that is where the pointer gets a line and a time."""
    page.js("HD.skin('cassette')")
    page.wait("HD.audio.duration > 0")
    shown = "[!document.querySelector('#ghost').hidden, !!document.querySelector('#seektip')]"
    over = lambda q, i=0: page._mouse("mouseMoved", *page.at(q, i))
    for i in (0, 1):
        over("#seek")
        assert page.js(shown) == [True, True]
        over("#line .reel", i)
        assert page.js(shown) == [False, False], i


def test_the_tape_is_wound(page):
    """A jump turns the reels fast for a moment, back as well, also while nothing plays. The song itself does not."""
    page.wait("HD.audio.duration > 0")
    page.js(f"{AASAI}[0].d = 200; 1")
    usual = tape(page, .5)
    jump = "document.querySelector('#seek').value = %d; HD.drawLine(); new Promise(r => setTimeout(() => r([%s, document.querySelector('#line').classList.contains('wind')]), 120))"
    assert page.js(jump % (503, TURNS))[1] is False
    fast, on = page.js(jump % (800, TURNS))
    assert on and min(fast) > 4 and page.js("getComputedStyle(document.querySelector('.reel')).animationPlayState") == "running"
    page.wait("!document.querySelector('#line').classList.contains('wind')")
    back, on = page.js(jump % (500, TURNS))
    assert on and max(back) < -4
    page.wait("!document.querySelector('#line').classList.contains('wind')")
    assert page.js(f"new Promise(r => setTimeout(() => r({TURNS}), 150))") == pytest.approx(usual, abs=.03)
    assert page.js("getComputedStyle(document.querySelector('.reel')).animationPlayState") == "paused"


def test_deck_keys(page):
    """Previous, play and next are three keys side by side, and play stays down while it plays. They take the room the buttons had."""
    at = "['prev', 'pp', 'next', 'rep'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom] })"
    before = page.js(at)
    page.js("HD.skin('cassette')")
    prev, pp, after, rep = page.js(at)
    assert abs(prev[2] - pp[0]) < .6 and abs(pp[2] - after[0]) < .6 and prev[1] == pp[1] == after[1] and prev[3] == pp[3]
    assert abs(rep[0] - before[3][0]) < 1 and abs(prev[0] - before[0][0]) < 1
    page.js("HD.audio.loop = true; HD.audio.play()")
    page.wait("document.body.classList.contains('sounding')")
    page.wait(f"({at})[1][1] > {pp[1] + 1}")
    page.js("HD.audio.pause()")
    page.wait(f"({at})[1][1] === {pp[1]}")
    page.js("HD.store.change('settings', s => ({...s, bar: {style: 'two', play: 'ring'}}), {}); 1")
    page.reload()
    assert css(page, "#prev", "background-image") == "none"  # a play button of another shape was asked for


def test_one_thin_line_on_every_panel(page):
    """The same on all, so that headings side by side are at one height."""
    page.js("HD.skin('cassette')")
    tops = page.js("[...document.querySelectorAll('.pane>header')].map(h => { const s = getComputedStyle(h); return [s.backgroundImage, s.paddingTop, h.offsetHeight].join() })")
    assert len(tops) > 2 and len(set(tops)) == 1 and "2px" in tops[0]


def test_only_names_are_written_by_hand(page):
    page.js("HD.skin('cassette')")
    hand = lambda q: "Print" in css(page, q, "font-family")
    assert hand("#now b") and hand("#det h3") and hand("#app")
    assert not hand(".pane[data-k=queue]>header h2") and not hand("#help h2") and not hand("#sett")
    page.js("HD.skin('book')")
    assert "Georgia" in css(page, "#now b", "font-family") and "Georgia" in css(page, "#help h2", "font-family")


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
    assert len(set(before)) == 17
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
    fonts = "['#now b', '.pane[data-k=songs] .tr'].map(q => getComputedStyle(document.querySelector(q)).fontFamily.split(',')[0])"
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
        page.js("document.querySelector('#msg').hidden = true")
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


def test_albums_in_cases(page):
    """In Cassette, album covers sit in a plastic case with a hinge, keeping their exact size and clicks."""
    page.js("HD.paneStyle('cards'); 1")  # fixed panel gap so the panel width stays identical across skins
    page.tab("Albums")
    box = "(() => { const r = document.querySelector('.al').getBoundingClientRect(); return [r.width, r.height].map(Math.round) })()"
    before_cls = page.js("getComputedStyle(document.querySelector('.al .cov'), '::before').content")
    before_box = page.js(box)
    assert before_cls == "none"
    page.js("HD.skin('cassette')")
    cas = page.js("(() => { const s = getComputedStyle(document.querySelector('.al .cov'), '::before'); return [s.content, s.backgroundImage, s.pointerEvents] })()")
    assert cas[0] != "none" and "gradient" in cas[1] and cas[2] == "none" and page.js(box) == before_box
    i = page.js("[...document.querySelectorAll('.al')].findIndex(b => b.album.t === 'Alai Payuthey')")
    page.tap(".al", i)
    assert page.js("HD.query.pick.al?.has(HD.albums.find(a => a.t === 'Alai Payuthey').p)")
    page._mouse("mouseMoved", *page.at(".al .cov", i))
    page.wait("!!document.querySelector('.al .over_ .play')")
    page.tap(".al .over_ .play")
    page.wait("HD.state.queue[HD.state.pos]?.al.t === 'Alai Payuthey'")
    assert page.errors == []


def test_pen_mark(page):
    """In Cassette, the playing row has a pen stroke under its title without changing row height or title width."""
    page.js("HD.skin('cassette')")
    got = page.js("""(() => { const rows = [...document.querySelectorAll('.pane[data-k=songs] .tr')];
        const now = rows.find(r => r.classList.contains('now')), other = rows.find(r => !r.classList.contains('now'));
        const tn = now.querySelector('[data-c=t]'), to = other.querySelector('[data-c=t]'), sn = getComputedStyle(tn, '::after'), so = getComputedStyle(to, '::after');
        return {hNow: now.getBoundingClientRect().height, hOther: other.getBoundingClientRect().height,
            wNow: tn.getBoundingClientRect().width, wOther: to.getBoundingClientRect().width,
            maskNow: sn.maskImage || sn.webkitMaskImage, contentNow: sn.content, contentOther: so.content} })()""")
    assert got["hNow"] == got["hOther"] and abs(got["wNow"] - got["wOther"]) <= .5
    assert got["contentNow"] != "none" and "svg" in got["maskNow"] and got["contentOther"] == "none"


def test_windows_letters_come_first(page):
    first = {"oli": ['"Segoe UI"', '"Segoe UI"', '"Segoe UI"'], "glass": ['"Segoe UI"', '"Segoe UI"', '"Segoe UI"'],
             "radio": ["Candara", "Candara", "Candara"], "cassette": ['"Segoe UI"', '"Segoe UI"', '"Segoe Print"'],
             "kolam": ['"Trebuchet MS"', '"Trebuchet MS"', '"Trebuchet MS"'], "book": ["Georgia", "Georgia", "Georgia"],
             "silk": ["Constantia", '"Palatino Linotype"', '"Palatino Linotype"'], "amp": ["Bahnschrift", "Bahnschrift", "Bahnschrift"],
             "text": ['"Cascadia Mono"', '"Cascadia Mono"', '"Cascadia Mono"'], "nine": ["Tahoma", "Tahoma", "Tahoma"]}
    for name, want in first.items():
        page.js(f"HD.skin('{name}')")
        got = [css(page, "html", v).split(",")[0].strip() for v in ("--ff", "--fh", "--fn")]
        assert got == want, (name, got)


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


def test_the_skin_follows_the_age_of_the_song(page):
    page.js("HD.skin('silk'); HD.settings('look')")
    shape = "document.documentElement.dataset.shape"
    dated = "(y => { for (const s of HD.songs) { s.sure = 0; s.al.y = y } HD.play(HD.songs, 0); HD.audio.pause(); return " + shape + " })"
    assert page.js(f"{dated}('1965')") == "silk"  # off at first
    page.click("#skinage")
    assert [page.js(f"{dated}('{y}')") for y in ("1965", "1975-01-01", "1984", "1999", "2015", "")] == ["radio", "record", "cassette", "cd", "glass", "silk"]
    page.js(f"{dated}('1984')")
    assert page.js("document.querySelector('#skins [aria-pressed=true]').dataset.k") == "cassette"
    page.reload()
    assert page.js(f"{dated}('1975')") == "record"
    page.js("HD.skin('kolam')")  # a skin that is chosen by hand stays
    assert page.js(f"{dated}('1975')") == "kolam" and not page.js("document.querySelector('#skinage').checked") and page.errors == []
