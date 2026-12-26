"""The mini player wears the skin of the page."""
import pytest

from test_mini import CLIPPED, W, opened, page, sized  # noqa: F401


@pytest.mark.parametrize("name", ["oli", "glass", "radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", "own"])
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


def test_things(page):  # noqa: F811
    """Each skin object keeps its proportions at any width, clips long/Tamil titles, handles missing fields, and updates on step."""
    shapes = page.js("HD.thing.shapes()")
    assert "cassette" in shapes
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
        # step from 0 to 1 shrinks left pack and grows right pack
        packs = page.js(f"""(() => {{ const host = document.createElement('div'); host.style.cssText = 'position:fixed;left:0;top:0;width:320px;z-index:99'; document.body.append(host);
            const th = HD.thing(host, {shape!r}), s = HD.songs[0], size = q => th.box.querySelector(q).getBoundingClientRect().width;
            th.draw({{s, p: 0, d: 200, on: false}}); const a = [size('.th-pack-l'), size('.th-pack-r')];
            th.step({{s, p: 1, d: 200, on: false}}); const b = [size('.th-pack-l'), size('.th-pack-r')];
            host.remove(); return [a, b] }})()""")
        assert packs[1][0] < packs[0][0] and packs[1][1] > packs[0][1], (shape, packs)
    assert page.errors == []
