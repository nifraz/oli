"""Layouts: moving, resizing and saving panels, menus, narrow windows, look."""
import json

import pytest


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def grid(page):
    return page.js("HD.ui.grid()")


def at(page, selector, x=.5, y=.5):
    return page.js(f"(() => {{ const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect();"
                   f"return [r.left + r.width * {x}, r.top + r.height * {y}] }})()")


def mouse(page, kind, spot, **more):
    page.send("Input.dispatchMouseEvent", type=kind, x=spot[0], y=spot[1], button="left", clickCount=1, **more)


def drag(page, start, end):
    mouse(page, "mousePressed", start)
    for part in (.3, .7, 1):
        mouse(page, "mouseMoved", [a + (b - a) * part for a, b in zip(start, end)], buttons=1)
    mouse(page, "mouseReleased", end)


def choose(page, text):
    page.js(f"[...document.querySelectorAll('#menu button')].find(b => b.textContent.endsWith({json.dumps(text)})).click()")


def test_standard_layouts(page):
    assert grid(page) == [["filter"], ["songs"], ["queue", "details"]]
    assert page.text("#tabs [role=tab]")[-4:] == ["Library", "Albums", "Now playing", "Sound"] and page.errors == []
    page.tab("Albums")
    assert grid(page) == [["filter"], ["albums", "songs"], ["details", "queue"]]


@pytest.mark.parametrize("side,want", [
    ("down", [["filter", "details"], ["songs"], ["queue"]]), ("up", [["details", "filter"], ["songs"], ["queue"]]),
    ("left", [["details"], ["filter"], ["songs"], ["queue"]]), ("right", [["filter"], ["details"], ["songs"], ["queue"]])])
def test_place(page, side, want):
    page.js(f"HD.ui.place('details', 'filter', '{side}')")
    assert grid(page) == want
    assert page.js("[...document.querySelectorAll('.pane')].map(p => p.dataset.k)") == [k for c in want for k in c]


def test_menu_moves(page):
    def move(text):
        page.click(".pane[data-k=details] > header .more")
        choose(page, text)
        return grid(page)
    assert move("Move up") == [["filter"], ["songs"], ["details", "queue"]]
    assert move("Move left") == [["filter"], ["songs", "details"], ["queue"]]
    assert move("Move right") == [["filter"], ["songs"], ["queue", "details"]]
    assert move("Move right") == [["filter"], ["songs"], ["queue"], ["details"]]
    assert move("Move left") == [["filter"], ["songs"], ["details"], ["queue"]]
    assert move("Hide") == [["filter"], ["songs"], ["queue"]]
    page.js("HD.ui.hide('filter'); HD.ui.hide('queue'); HD.ui.hide('songs')")
    assert grid(page) == [["songs"]] and page.text("#msg") == ["The last panel has to stay."]
    page.click("#panels")
    choose(page, "Filter")
    assert sorted(k for c in grid(page) for k in c) == ["filter", "songs"]


def test_menu_keys(page):
    page.js("document.querySelector('.pane[data-k=details] > header .more').focus()")
    page.click(".pane[data-k=details] > header .more")
    page.key("ArrowDown")
    assert page.js("document.activeElement.textContent") == "Move right"
    page.key("Escape")
    assert page.js("[!!document.querySelector('#menu'), document.activeElement.className.includes('more')]") == [False, True]


def test_drag_header(page):
    drag(page, at(page, ".pane[data-k=details] > header h2"), at(page, ".pane[data-k=filter]", .5, .8))
    assert grid(page) == [["filter", "details"], ["songs"], ["queue"]]
    assert page.js("document.querySelector('#drop')") is None
    drag(page, at(page, ".pane[data-k=details] > header h2"), at(page, ".pane[data-k=songs]", .95, .5))
    assert grid(page) == [["filter"], ["songs"], ["details"], ["queue"]]


def test_menu_puts_panels_together(page):
    """Dragging can stack two panels, so the menu has to do it too."""
    page.js("HD.ui.hide('queue')")
    page.click(".pane[data-k=details] > header .more")
    choose(page, "Put below Songs")
    assert grid(page) == [["filter"], ["songs", "details"]]


def test_drag_dropped_nowhere(page):
    before = grid(page)
    drag(page, at(page, ".pane[data-k=details] > header h2"), at(page, "#bar"))
    assert grid(page) == before and page.js("document.querySelector('#drop')") is None


def width(page, key):
    return page.js(f"document.querySelector('.pane[data-k={key}]').offsetWidth")


def test_resize(page):
    before = width(page, "filter")
    x, y = at(page, ".sx")
    drag(page, [x, y], [x + 80, y])
    assert abs(width(page, "filter") - before - 80) <= 2
    page.js("document.querySelector('.sx').focus()")
    page.key("ArrowLeft", ".sx")
    assert abs(width(page, "filter") - before - 60) <= 2
    page.wait("JSON.parse(localStorage.getItem('hdplayer:ui') || 'null')?.layouts")
    page.reload()
    assert abs(width(page, "filter") - before - 60) <= 2


def tab_at(page, name):
    return page.text("#tabs [role=tab]").index(name)


def test_saved(page):
    page.js("HD.ui.place('details', 'filter', 'down'); HD.ui.add('Mine'); HD.ui.hide('queue')")
    page.js(f"HD.ui.rename({tab_at(page, 'Albums')}, 'Covers')")
    want = grid(page)
    page.reload()
    assert page.text("#tabs [role=tab]")[-5:] == ["Library", "Covers", "Now playing", "Sound", "Mine"]
    assert grid(page) == want == [["filter", "details"], ["songs"]]
    assert page.text("#tabs [aria-selected=true]") == ["Mine"]
    page.tab("Library")
    assert grid(page) == [["filter", "details"], ["songs"], ["queue"]]
    first = tab_at(page, "Library")
    page.js(f"HD.ui.remove({first})")
    assert "Library" not in page.text("#tabs [role=tab]")
    page.click("#msg button")
    assert tab_at(page, "Library") == first and grid(page) == [["filter", "details"], ["songs"], ["queue"]]
    page.js(f"HD.ui.reset({first})")
    assert grid(page) == [["filter"], ["songs"], ["queue", "details"]] and "Mine" in page.text("#tabs [role=tab]")
    page.js("HD.ui.remove(0); HD.ui.reset()")
    assert grid(page) == [["filter"], ["songs"], ["queue", "details"]] and len(page.text("#tabs [role=tab]")) >= 3


def test_only_layout_cannot_be_deleted(page):
    page.js("for (let n = 0; n < 9; n++) HD.ui.remove(0)")
    assert len(page.text("#tabs [role=tab]")) == 1 and page.text("#msg") == ["One layout has to stay."] and grid(page)


GOOD = {"name": "L", "cols": [{"w": 1, "p": [{"k": "songs", "h": 1}]}]}


def with_col(**change):
    return {"cur": 0, "layouts": [{"name": "L", "cols": [{**GOOD["cols"][0], **change}]}]}


@pytest.mark.parametrize("ui", [
    "x", {"layouts": []}, with_col(p=[{"k": "nonsense", "h": 1}]), with_col(p=[{"k": "songs", "h": 1}, {"k": "songs", "h": 1}]),
    with_col(w=-1), with_col(w=None), with_col(p=[]), {"layouts": [{"name": "L", "cols": []}]}, {"layouts": [None]}, [1]])
def test_damaged_layout(page, ui):
    page.js(f"localStorage.setItem('hdplayer:fav', '[\"a\"]'); localStorage.setItem('hdplayer:ui', {json.dumps(json.dumps(ui))})")
    page.reload()
    assert grid(page) == [["filter"], ["songs"], ["queue", "details"]] and page.errors == []
    assert page.js("HD.store.get('fav')") == ["a"]


def test_good_layout_with_damaged_extras(page):
    ui = {"cur": 7, "layouts": [GOOD], "facets": ["zz"], "cols": [["nope", 2]], "sort": 5, "tile": "big"}
    page.js(f"localStorage.setItem('hdplayer:ui', {json.dumps(json.dumps(ui))})")
    page.reload()
    assert grid(page) == [["songs"]] and page.errors == []


def test_narrow(page):
    page.size(700, 800)
    page.wait("document.querySelectorAll('.pane').length === 1")
    assert page.js("document.querySelector('.pane').dataset.k") == "songs"
    assert page.text("#one button") == ["Filter", "Songs", "Playing", "Details"]
    page.click("#one button", 2)
    assert page.js("[...document.querySelectorAll('.pane')].map(p => p.dataset.k)") == ["queue"]
    for w in (700, 420):
        page.size(w, 800)
        assert page.js("document.documentElement.scrollWidth <= innerWidth") is True
    page.size(1400, 850)
    page.wait("document.querySelectorAll('.pane').length === 4")
    assert grid(page) == [["filter"], ["songs"], ["queue", "details"]]


def test_rows_draws_only_what_is_on_screen(page):
    page.js("""document.body.insertAdjacentHTML('beforeend', '<div id="x" style="position:fixed;inset:0 0 auto 0;height:300px;display:flex;flex-direction:column"></div>');
        window.L = HD.rows(document.getElementById('x'), () => 20, (n, i) => { const e = document.createElement('p'); e.textContent = n; return e });
        L.set(Array.from({length: 20000}, (_, i) => 'r' + i))""")
    assert page.js("document.querySelectorAll('#x p').length") < 40
    page.js("L.show(19999)")
    page.wait("[...document.querySelectorAll('#x p')].at(-1).textContent === 'r19999'")
    assert page.js("document.querySelectorAll('#x p').length") < 40


# ---- keys, bar and look ----

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"


def test_keys(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.loop = true")
    page.wait("HD.audio.currentTime > 0")
    page.key(" ")
    assert page.js("HD.audio.paused") is True
    page.key("n")
    assert page.js("HD.state.pos") == 1
    page.key("P")
    assert page.js("HD.state.pos") == 0
    page.key("f")
    assert len(page.js("HD.store.get('fav')")) == 1
    page.key("ArrowDown")
    assert page.js("document.querySelector('#vol').value") == "95"
    page.key("ArrowUp")
    assert page.js("document.querySelector('#vol').value") == "100"
    page.wait("HD.audio.readyState >= 1")
    page.key("ArrowRight")
    assert page.js("HD.audio.currentTime") > .5
    page.key("ArrowLeft")
    assert page.js("HD.audio.currentTime") == 0
    page.key("l")
    assert page.js("HD.ui.shown('lyrics')") is True
    page.key("l")
    page.key("q")
    assert page.js("[HD.ui.shown('lyrics'), HD.ui.shown('queue')]") == [False, False]
    page.key("Q")
    assert page.js("HD.ui.shown('queue')") is True
    page.key("/")
    assert page.js("document.activeElement.id") == "q"


def test_keys_leave_typing_alone(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); document.querySelector('#q').focus()")
    for key in (" ", "n", "f", "l", "q", "ArrowDown"):
        page.key(key, "#q")
    assert page.js("[HD.state.pos, HD.store.get('fav', []).length, HD.audio.paused, HD.ui.shown('queue')]") == [0, 0, True, True]
    page.key(" ", "#bq")
    assert page.js("HD.audio.paused") is True


def test_song_keys_do_not_change_the_volume(page):
    page.tap(".pane[data-k=songs] .tr", 0)
    page.press("ArrowDown")
    assert page.js("document.querySelector('#vol').value") == "100"
    page.js("document.activeElement.blur()")
    page.press("ArrowDown")
    assert page.js("document.querySelector('#vol').value") == "95"


def test_space_after_clicking_a_button(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.loop = true")
    page.wait("HD.audio.currentTime > 0")
    page.tap("#tabs [role=tab]", 1)
    page.press(" ")
    assert page.js("HD.audio.paused") is True
    page.tap("#next")
    page.tap(".pane[data-k=songs] .tr", 0)
    page.press(" ")
    assert page.js("HD.state.pos") == 1 and page.js("HD.audio.paused") is False


PAIRS = [("--fg", "--pane"), ("--fg", "--hi"), ("--fg", "--soft"), ("--fg", "--bg"), ("--mu", "--pane"), ("--mu", "--hi"), ("--mu", "--bg"), ("--mu", "--soft"),
         ("--acc", "--pane"), ("--acc", "--hi"), ("--acc", "--soft"), ("--acc", "--bg"), ("--on", "--acc"), ("--bad", "--pane"), ("--bad", "--soft")]


def contrast(page):
    """The lowest contrast of all pairs, measured on what the browser draws."""
    return page.js(f"""(() => {{ const c = document.createElement('canvas').getContext('2d', {{willReadFrequently: true}}), e = document.body.appendChild(document.createElement('i'));
        const light = v => {{ e.style.color = `var(${{v}})`; c.fillStyle = '#000'; c.fillStyle = getComputedStyle(e).color; c.fillRect(0, 0, 1, 1);
            const [r, g, b] = [...c.getImageData(0, 0, 1, 1).data].map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b }};
        const all = {json.dumps(PAIRS)}.map(([p, q]) => {{ const [a, b] = [light(p), light(q)].sort((x, y) => y - x); return [(a + .05) / (b + .05), p, q] }});
        e.remove(); return all.sort((x, y) => x[0] - y[0])[0] }})()""")


def test_every_colour_can_be_read(page):
    accents = page.js("document.querySelectorAll('#accents button').length")
    assert accents == 8
    page.js("HD.settings('look')")
    for theme in ("light", "dark"):
        page.set("#theme", theme)
        for n in range(accents):
            page.click("#accents button", n)
            low = contrast(page)
            assert low[0] >= 4.5, (theme, n, low)
        page.click("#accents button", 0)
        for hue in range(1, 361, 30):  # the light of any cover
            page.js(f"HD.songs[0].al.h = {hue}; HD.play([HD.songs[0]], 0)")
            low = contrast(page)
            assert low[0] >= 4.5, (theme, hue, low)
        page.click("#accents button", 7)  # one's own colour
        for black in (0, 1):
            page.click("#black button", black)
            for hue in range(0, 360, 60):
                page.set("#hue", str(hue))
                low = contrast(page)
                assert low[0] >= 4.5, (theme, "own", black, hue, low)
        page.click("#black button", 0)


ACC = "getComputedStyle(document.querySelector('#pp')).backgroundColor"


def test_the_cover_gives_the_page_its_light(page):
    own = page.js(ACC)
    page.js(f"HD.play({AASAI}, 0)")  # a teal cover
    lit = page.js(ACC)
    assert lit != own and page.js("document.body.classList.contains('lit')")
    page.js("HD.play(HD.albums.find(a => a.t === 'Alai Payuthey').s, 0)")  # no cover, no light
    assert page.js(ACC) == own and not page.js("document.body.classList.contains('lit')")
    page.click("#accents button", 5)
    fixed = page.js(ACC)
    page.js(f"HD.play({AASAI}, 0)")
    assert page.js(ACC) == fixed != own


def test_bars_move_with_the_sound(page):
    bars = "getComputedStyle(document.querySelector('.pane[data-k=songs] .tr.now .bars i'))"
    page.js(f"HD.play({AASAI}, 0); HD.audio.loop = true; HD.refresh()")
    page.wait("HD.audio.currentTime > 0")
    assert page.js(f"[{bars}.animationName, {bars}.animationPlayState]") == ["bars", "running"]
    page.js("HD.toggle()")
    assert page.js(f"{bars}.animationPlayState") == "paused"
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    assert page.js(f"{bars}.animationName") == "none"


def test_mark(page):
    assert page.js("document.querySelectorAll('#app svg').length") == 1
    icon = page.js("document.querySelector('link[rel=icon]').href")
    assert icon.startswith("data:image/svg+xml")
    assert page.js(f"new Promise(d => {{ const i = new Image(); i.onload = () => d(true); i.onerror = () => d(false); i.src = {json.dumps(icon)} }})")


def test_look(page):
    page.click("#accents button", 4)
    page.set("#theme", "light")
    page.set("#rowh", 40)
    page.set("#fsz", 16)
    look = """[getComputedStyle(document.querySelector('#pp')).backgroundColor, document.documentElement.dataset.theme,
        document.querySelector('.pane[data-k=songs] .tr').offsetHeight, getComputedStyle(document.body).fontSize,
        document.querySelectorAll('#accents button')[4].getAttribute('aria-pressed'), document.querySelector('#rowh').value]"""
    now = page.js(look)
    assert now[1:] == ["light", 40, "16px", "true", "40"]
    page.reload()
    assert page.js(look) == now


def test_reset_brings_back_the_columns(page):
    page.js("HD.sortBy('t'); HD.sortBy('y')")
    page.click("#reset")
    assert page.js("HD.query.sort") == ["al", 1] and page.text(".hd .by") == ["Album ▴"]


@pytest.mark.parametrize("width", [420, 700, 830, 1000, 1400])
def test_everything_fits(page, width):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.size(width, 800)
    page.js("new Promise(r => setTimeout(r, 100))")
    assert page.js("""[...document.querySelectorAll('#top > :not([hidden]), #bar button, #seek, #one button')].filter(e => { const r = e.getBoundingClientRect();
        return r.width && e.checkVisibility() && (r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1) }).map(e => e.id || e.textContent)""") == []
    assert page.js("document.querySelector('#seek').offsetWidth") >= 120


def test_queue_key_in_a_narrow_window(page):
    page.size(700, 800)
    page.wait("document.querySelectorAll('.pane').length === 1")
    page.key("q")
    assert page.js("document.querySelector('.pane').dataset.k") == "queue"
    page.key("q")
    assert page.js("document.querySelector('.pane').dataset.k") == "songs"
    page.size(1400, 850)
    page.wait("document.querySelectorAll('.pane').length === 4")


def test_two_tabs(library, open_page):
    one, two = open_page(library), open_page(library)
    one.js("HD.favourite(HD.songs[0]); HD.rate([HD.songs[0]], 2)")
    two.wait("HD.store.get('fav', []).length === 1 && HD.store.get('rate')")  # a busy computer needs a moment to show it to the other tab
    two.js("HD.favourite(HD.songs[1]); HD.rate([HD.songs[1]], 3)")
    for page in (one, two):
        page.wait("document.querySelectorAll('.pane[data-k=songs] .hrt[aria-pressed=true]').length === 2 && document.querySelectorAll('.pane[data-k=songs] .y').length === 5")
        assert len(page.js("HD.store.get('fav')")) == 2 == len(page.js("HD.store.get('rate')"))


def test_the_app_is_called_oli(page):
    assert page.js("document.title") == "Oli" and page.js("document.querySelector('#top > #app').textContent") == "Oli"
    page.js("HD.play([HD.songs[0]], 0)")
    page.wait("document.title === HD.songs[0].t + ' – Oli'")
    page.size(400, 800)  # the name shares the first line with the layouts
    top = "document.querySelector('%s').getBoundingClientRect()"
    assert page.js(f"{top % '#tabs'}.top < {top % '#app'}.bottom && {top % '#q'}.top >= {top % '#app'}.bottom")
    assert page.js("document.documentElement.scrollWidth <= innerWidth")


def opened(page):
    return page.js("[...document.querySelectorAll('dialog[open]')].map(d => d.id)")


def test_about(page):
    page.click("#app")
    assert opened(page) == ["about"]
    text = page.js("document.querySelector('#about').innerText")
    assert "Nifraz Navahz" in text and "Version 2" in text and page.errors == []
    assert page.js("[...document.querySelectorAll('#about a')].map(a => [a.textContent, a.href, a.target, a.rel])") == [
        ["github.com/nifraz/oli", "https://github.com/nifraz/oli", "_blank", "noopener noreferrer"], ["nifraz@live.com", "mailto:nifraz@live.com", "", ""]]
    songs, albums = page.js("[HD.songs.length, HD.albums.length]")
    figures = page.js("[...document.querySelectorAll('#about .figures div')].map(d => [d.children[1].textContent, d.children[0].textContent])")
    assert figures[:2] == [["Songs", str(songs)], ["Albums", str(albums)]] and [f[0] for f in figures[2:]] == ["Hours", "Updated"]
    assert all(f[1] for f in figures)
    page.js("document.querySelector('#about .tohelp').click()")
    assert opened(page) == ["help"]
    page.click("#help .toabout")
    page.js("document.querySelector('#about .tokeys').click()")
    assert opened(page) == ["keys"]


@pytest.mark.parametrize("width,height", [(1366, 700), (360, 640)])
def test_about_fits(page, width, height):
    """Nothing is cut off or scrolls sideways, and the figures keep to the lines."""
    page.size(width, height)
    page.click("#app")
    assert page.js("(d => [d.scrollWidth <= d.clientWidth, d.getBoundingClientRect().left >= 0])(document.querySelector('#about'))") == [True, True]
    assert page.js("[...document.querySelectorAll('#about .figures *, #about dd')].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)") == []
    if width > 1000:
        assert page.js("(d => d.scrollHeight <= d.clientHeight)(document.querySelector('#about'))")


def test_help(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.key("?")
    assert opened(page) == ["help"] and page.js("document.querySelector('#help').scrollTop") == 0
    page.key("n")  # the player's keys rest while a window is open
    assert page.js("HD.state.pos") == 0
    page.js("document.querySelector('#help .toabout').click()")
    assert opened(page) == ["about"]
    page.js("document.querySelector('#about .shut').click()")
    assert opened(page) == []
    page.click("#bh")
    assert opened(page) == ["help"]
    page.js("document.querySelector('#help').click()")  # beside the window
    assert opened(page) == []


def test_help_names_every_key(page):
    keys = page.js("[...document.querySelectorAll('#help kbd')].map(k => k.textContent)")
    assert {"Space", "N", "P", "F", "L", "Q", "/", "?", "←", "→", "↑", "↓", "Enter", "Delete"} <= set(keys)


def test_help_fits_a_narrow_window(page):
    page.size(360, 640)
    page.click("#bh")
    assert page.js("(r => r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight)(document.querySelector('#help').getBoundingClientRect())")
    assert page.js("document.querySelector('#help').scrollWidth <= document.querySelector('#help').clientWidth")
    assert page.js("document.documentElement.scrollWidth <= innerWidth")


def wheel(page, selector, dy, **more):
    x, y = page.at(selector)
    page.send("Input.dispatchMouseEvent", type="mouseWheel", x=x, y=y, deltaX=0, deltaY=dy, **more)
    page.js("new Promise(done => setTimeout(done, 80))")


@pytest.fixture
def long_song(page):
    """A paused song of 200 seconds, as far as the page can tell: the sample files are too short to wind."""
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.wait("HD.audio.readyState >= 1")
    page.js("""(() => { let now = 100; Object.defineProperties(HD.audio, {duration: {value: 200},
        currentTime: {get: () => now, set: t => { now = t; HD.audio.dispatchEvent(new Event('timeupdate')) }}}) })()""")
    return page


def test_wheel_winds_the_song(long_song):
    page = long_song
    wheel(page, "#seek", -100)
    assert page.js("HD.audio.currentTime") == 105 and page.js("+document.querySelector('#seek').value") == 525
    wheel(page, "#seek", 100)
    wheel(page, "#seek", 100)
    assert page.js("HD.audio.currentTime") == 95
    page.js("HD.audio.currentTime = 2")
    wheel(page, "#seek", 100)
    assert page.js("[HD.audio.currentTime, HD.state.pos, HD.audio.paused]") == [0, 0, True]


def test_wheel_changes_the_volume(page):
    volume = "+document.querySelector('#vol').value"
    wheel(page, "#vol", 100)
    wheel(page, "#vol", 100)
    assert page.js(volume) == 90 and page.js("HD.store.get('settings').volume") == 90
    wheel(page, "#volb", -100)  # the speaker beside it does the same
    assert page.js(volume) == 95
    wheel(page, "#vol", -300)
    assert page.js(volume) == 100


def test_wheel_from_a_touchpad(page):
    """Many small movements add up to a step, they are not a step each."""
    for _ in range(10):
        wheel(page, "#vol", 20)
    assert page.js("+document.querySelector('#vol').value") == 90


def test_wheel_leaves_the_rest_alone(page):
    seek = "+document.querySelector('#seek').value"
    wheel(page, "#seek", -100)  # nothing is playing
    assert page.js(seek) == 0
    assert page.js("""(() => { const e = new WheelEvent('wheel', {deltaY: 100, ctrlKey: true, bubbles: true, cancelable: true});
        document.querySelector('#vol').dispatchEvent(e); return [e.defaultPrevented, +document.querySelector('#vol').value] })()""") == [False, 100]  # Ctrl+wheel zooms


def test_unknown_filter_in_the_saved_layout(page):
    """From a newer version, or a file made by hand. The page must start, with everything else as it was."""
    page.js("HD.play(HD.songs, 1); HD.toggle()")
    both = {"name": "L", "cols": [{"w": 1, "p": [{"k": "filter", "h": 1}, {"k": "songs", "h": 1}]}]}
    page.js(f"new Promise(r => setTimeout(() => {{ localStorage.setItem('hdplayer:ui', {json.dumps(json.dumps({'cur': 0, 'layouts': [both], 'facets': ['zz', 'c']}))}); r() }}, 400))")
    page.reload()
    assert page.errors == [] and page.js("[HD.view.length, HD.state.queue.length]") == [8, 8]
    assert page.js("[...document.querySelectorAll('.pane[data-k=filter] select')].map(s => s.value)") == ["c"]


@pytest.fixture
def long_lists(tmp_path, open_page):
    from browser import made_up
    page = open_page(made_up(tmp_path, [{"p": "x", "t": "x", "y": "2000", "s": [{"i": f"s{n}", "f": f"{n}.flac", "t": f"Song {n}", "a": [], "d": 200} for n in range(3000)]}]))
    page.js("HD.addToQueue(HD.songs)")
    page.js("document.querySelector('.pane[data-k=songs] .vs').scrollTop = 50000; document.querySelector('.pane[data-k=queue] .vs').scrollTop = 30000; new Promise(r => setTimeout(r, 100))")
    return page


PLACES = "['songs', 'queue'].map(k => document.querySelector(`.pane[data-k=${k}] .vs`).scrollTop)"


@pytest.mark.parametrize("change", ["HD.ui.hide('details')", "for (const t of ['Now playing', 'Library']) [...document.querySelectorAll('#tabs .tab')].find(b => b.textContent === t).click()", "HD.ui.place('details', 'filter', 'down')", "HD.ui.show('lyrics')"])
def test_lists_stay_where_they_were(long_lists, change):
    page = long_lists
    page.js(change)
    songs, queue = page.js(PLACES)
    assert songs == 50000 and abs(queue - 30000) < 5
    assert page.js("document.querySelector('.pane[data-k=songs] .tr').at") > 1000


def test_a_new_search_still_starts_at_the_top(long_lists):
    page = long_lists
    page.tab("Now playing")
    page.js("HD.setWords('song 1')")
    assert page.js("document.querySelector('.pane[data-k=songs] .vs').scrollTop") == 0


def test_full_screen_does_not_offer_to_change_another_layout(page):
    page.js("document.querySelector('#panels').click()")
    assert "Delete this layout" in page.text("#menu button")
    page.key("Escape")
    page.tap("#full")
    page.wait("HD.ui.shown('lyrics')")
    page.js("document.querySelector('#panels').click()")
    assert not {"Rename this layout…", "Reset this layout", "Delete this layout"} & set(page.text("#menu button"))
