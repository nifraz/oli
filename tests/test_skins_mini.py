"""The mini player wears the skin of the page."""
import pytest

from test_mini import CLIPPED, W, opened, page, sized  # noqa: F401


@pytest.mark.parametrize("name", ["oli", "glass", "radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", "record", "cinema", "lamps", "board", "leaf", "cd", "own"])
def test_mini_player_in_a_skin(page, name):  # noqa: F811
    mini = opened(page)
    page.js("HD.whole.learn(HD.songs.find(s => s.t === 'Pulveli'), {v: 2, wave: Array.from({length: 2000}, (_, i) => 60 + i % 190)}); 1")
    page.js(f"HD.skin('{name}')")
    same = "[document.documentElement, w.documentElement].map(e => { const s = getComputedStyle(e); return [s.fontFamily, e.dataset.shape, e.dataset.prog, s.getPropertyValue('--rad'), s.color].join() })"
    assert len(set(page.js(same))) == 1
    for size in ((320, 52), (380, 150), (320, 560), (320, 130), (320, 204)):
        sized(page, mini, *size)
        assert page.js(CLIPPED) == [], size
        is_thing = page.js("w.body.classList.contains('thing')")
        if is_thing:
            assert page.js("!!w.querySelector('.th svg') && w.querySelectorAll('.tray button').length >= 4"), size
            # Tab reaches the buttons over the lower part of the object
            assert page.js("[...w.querySelectorAll('.tray button, .tray input')].every(e => e.tabIndex >= 0 && !e.disabled)"), size
        elif size[1] > 110:
            assert page.js("(() => { const c = w.querySelector('.prog canvas'); return w.querySelector('.prog').classList.contains('on') && c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x) })()"), size
    if name == "cassette":
        sized(page, mini, 380, 150)
        assert page.js("[...w.querySelectorAll('.reel')].map(e => [e.offsetWidth > 4, w.defaultView.getComputedStyle(e).animationPlayState])") == [[True, "running"]] * 2
        sized(page, mini, 320, 204)
        assert page.js("w.body.classList.contains('thing') && w.querySelector('.th').classList.contains('on')")
        # odd sizes fall back cleanly without clipping
        for odd in ((240, 130), (900, 900)):
            sized(page, mini, *odd)
            assert not page.js("w.body.classList.contains('thing')") and page.js(CLIPPED) == [], odd
    assert page.errors == [] and mini.errors == []


# numbers that have to grow from the beginning of a song to its end
MOVES = {
    "cassette": "b => [-b.querySelector('.th-pack-l').getBoundingClientRect().width, b.querySelector('.th-pack-r').getBoundingClientRect().width]",
    "radio": "b => [parseFloat(b.querySelector('.th-needle').style.transform.slice(11)), b.querySelectorAll('.th-bar.lit').length]",
    "record": "b => [parseFloat(b.querySelector('.th-arm').style.transform.slice(7))]",
    "cinema": "b => [b.querySelectorAll('.th-frame.lit').length]",
    "lamps": "b => [b.querySelectorAll('.th-lamp.lit').length]",
    "board": "b => [+b.querySelector('.th-paintin').getAttribute('width')]",
    "leaf": "b => [b.querySelectorAll('.th-bar.lit').length]",
    "cd": "b => [parseFloat(b.querySelector('.th-laser').style.transform.slice(11)), +b.querySelector('.th-read').getAttribute('stroke-width')]"}


def test_things(page):  # noqa: F811
    """Each skin object keeps its proportions at any width, clips long/Tamil titles, handles missing fields, and updates on step."""
    shapes = page.js("HD.thing.shapes()")
    assert set(shapes) == set(MOVES)
    for shape in shapes:
        # proportions at 200, 320 and 900 px width
        ratios = page.js(f"""(() => {{ const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;z-index:99'; document.body.append(host);
            const th = HD.thing(host, {shape!r}), s = HD.songs[0], out = [];
            th.draw({{s, p: .4, d: 200, on: false}});
            for (const w of [200, 320, 900]) {{ host.style.width = w + 'px'; const r = th.box.getBoundingClientRect(); out.push(r.width / r.height) }}
            host.remove(); return out }})()""")
        assert max(ratios) - min(ratios) < .03, (shape, ratios)
        # 80-letter title and Tamil title stay inside the box
        fit = page.js(f"""(() => {{ const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:320px;z-index:99'; document.body.append(host);
            const th = HD.thing(host, {shape!r}), ok = [];
            for (const title of ['A'.repeat(80), 'பச்சை நிறமே பச்சை நிறமே இச்சையை ஊட்டும் பச்சை நிறமே '.repeat(3)]) {{
                th.draw({{s: {{...HD.songs[0], t: title}}, p: .3, d: 200, on: false}});
                const br = th.box.getBoundingClientRect();
                ok.push([...th.box.querySelectorAll('.th-txt')].every(e => {{ const r = e.getBoundingClientRect();
                    return r.left >= br.left - 1 && r.right <= br.right + 1 && r.top >= br.top - 1 && r.bottom <= br.bottom + 1 }}))
            }}
            host.remove(); return ok }})()""")
        assert fit == [True, True], (shape, fit)
        # missing year, missing singer, and no song at all: no "undefined", no error
        clean = page.js(f"""(() => {{ const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:320px;z-index:99'; document.body.append(host);
            const th = HD.thing(host, {shape!r}), texts = [];
            for (const s of [{{i: 'x', t: 'Plain', a: [], c: [], al: {{t: 'NoYear', y: '', s: []}}}}, null]) {{
                th.draw({{s, p: 0, d: 0, on: false}}); texts.push(th.box.textContent)
            }}
            host.remove(); return texts }})()""")
        assert all("undefined" not in t.lower() and "nan" not in t.lower() for t in clean), (shape, clean)
        # what a step moves, each in its own way
        was, now = page.js(f"""(() => {{ const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:320px;z-index:99'; document.body.append(host);
            const th = HD.thing(host, {shape!r}), s = HD.songs[0], move = b => ({MOVES[shape]})(b);
            th.draw({{s, p: 0, d: 200, on: false}}); const a = move(th.box); th.step({{s, p: 1, d: 200, on: false}}); const b = move(th.box); host.remove(); return [a, b] }})()""")
        assert all(q > p for p, q in zip(was, now)), (shape, was, now)
    assert page.errors == []


def test_the_needle_is_on_the_record(page):  # noqa: F811
    """On the first groove at the start, near the label at the end, and beside the record when nothing plays."""
    far = page.js("""(() => { const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:320px;z-index:99'; document.body.append(host);
        const th = HD.thing(host, 'record'), s = HD.songs[0], out = [];
        for (const [s_, p] of [[s, 0], [s, .5], [s, 1], [null, 0]]) { th.draw({s: s_, p, d: 200, on: false}); const arm = th.box.querySelector('.th-arm'); arm.style.transition = 'none';
            const a = parseFloat(arm.style.transform.slice(7)) * Math.PI / 180; out.push(Math.hypot(236 + 120 * Math.cos(a) - 104, 36 + 120 * Math.sin(a) - 96)) }
        host.remove(); return out })()""")
    assert far[:3] == pytest.approx([76, 56, 36], abs=.5) and far[3] > 86  # the record is 82 wide


def test_louder_is_higher_on_an_object(page):  # noqa: F811
    page.js("HD.whole.learn(HD.songs[0], {v: 2, wave: Array.from({length: 2000}, (_, i) => i < 1000 ? 25 : 250)}); 1")
    for shape in ("radio", "cinema", "leaf"):
        high = page.js(f"""(() => {{ const host = document.createElement('div'); document.body.append(host); const th = HD.thing(host, {shape!r}); th.draw({{s: HD.songs[0], p: .5, d: 200, on: false}});
            const out = [...th.box.querySelectorAll('.th-bar')].map(e => +e.getAttribute('height')); host.remove(); return out }})()""")
        assert high[-2] > 2 * high[1] > 0, shape


STAGE = "document.querySelector('#stage')"


def test_in_large(page):  # noqa: F811
    page.js("HD.skin('radio'); HD.stage(); 1")
    page.wait(f"{STAGE}.open && !!{STAGE}.querySelector('.th-radio')")
    title = page.js("document.querySelector('#stage b').textContent")
    assert title and page.text("#stage .after_")[0].startswith("Next: ")
    # everything is on the screen, at every size
    for size in ((1400, 850), (1920, 1080), (800, 600), (390, 844), (900, 420)):
        page.size(*size)
        assert page.js("""(() => [...document.querySelectorAll('#stage .th, #stage p, #stage .tools_ button')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 }))()"""), size
        assert page.js("(e => Math.abs(e.offsetWidth / e.offsetHeight - 320 / 204) < .02 && e.offsetWidth > 150)(document.querySelector('#stage .th'))"), size
    page.size(1400, 850)
    # the keys work, and another skin has another object. One without shows the cover
    page.key("n", "#stage")
    page.wait(f"document.querySelector('#stage b').textContent !== {title!r}")
    page.js("HD.skin('leaf'); 1")
    assert page.js(f"!!{STAGE}.querySelector('.th-leaf')")
    page.js("HD.skin('silk'); 1")
    assert page.js(f"!{STAGE}.querySelector('.th') && !!{STAGE}.querySelector('.cover_ > .cov')")
    # one that was chosen stays, whatever the skin is
    page.set("#stage select", "lamps")
    assert page.js(f"!!{STAGE}.querySelector('.th-lamps')")
    page.js("HD.stage(); 1")
    page.wait(f"!{STAGE}.open && !{STAGE}.querySelector('.th')")
    page.reload()
    page.js("HD.stage(); 1")
    assert page.js(f"!!{STAGE}.querySelector('.th-lamps')") and "Nothing" not in page.text("#stage b")[0] or page.js("!HD.state.song")
    page.js("HD.stage(); HD.skin('oli'); 1")
    assert page.errors == []


def test_no_movement_when_it_is_not_wanted(page):  # noqa: F811
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    for shape in ("record", "lamps", "cassette"):
        page.js(f"HD.skin({shape!r}); {STAGE}.open || HD.stage(); 1")
        assert page.js(f"{STAGE}.querySelector('.th').getAnimations({{subtree: true}}).length") == 0, shape


def test_a_long_tamil_title_on_an_object(page):  # noqa: F811
    """Two lines at most, with smaller letters rather than a broken word."""
    title = "கண்டுகொண்டேன் கண்டுகொண்டேன்"
    for shape, broken in (("board", False), ("record", True)):  # there is little room beside a record
        got = page.js(f"""(() => {{ const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:640px;z-index:99'; document.body.append(host);
            const s = {{...HD.songs[0], t: {title!r}}}, th = HD.thing(host, {shape!r}); th.draw({{s, p: 0, d: 200, on: false}}); const e = th.box.querySelector('[data-k=t]'), r = document.createRange(), n = e.firstChild, lines = new Set();
            for (const word of [[0, 13], [14, n.length]]) {{ r.setStart(n, word[0]); r.setEnd(n, word[1]); lines.add([...new Set([...r.getClientRects()].map(q => Math.round(q.top)))].join()) }}
            const all = [e.scrollHeight < e.clientHeight * 1.25, e.scrollWidth <= e.clientWidth + 1, [...lines].some(l => l.includes(',')), e.clientHeight < 2.8 * parseFloat(getComputedStyle(e).fontSize)]; host.remove(); return all }})()""")
        assert got[1:] == [True, broken, True] and (broken or got[0]), (shape, got)
