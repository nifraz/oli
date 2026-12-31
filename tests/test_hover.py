"""What comes up under the pointer: buttons, the card of a song, tips and the time on the progress bar."""
import json
import re

import pytest

ROW = ".pane[data-k=songs] .tr"
QUEUE = ".pane[data-k=queue] .qi"
AASAI = "HD.albums.find(a => a.t === 'Aasai')"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey')"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.table()
    p.js(f"HD.only('al', {AASAI}.p); HD.audio.muted = true")
    return p


def over(page, selector, index=0, x=.5, y=.5):
    page._mouse("mouseMoved", *page.at(selector, index, x, y))
    page.js("new Promise(requestAnimationFrame)")


def queue(page):
    return page.js("HD.state.queue.map(s => s.t)")


def test_buttons_only_on_the_row_under_the_pointer(page):
    assert page.js("document.querySelectorAll('.pl, .acts').length") == 0
    over(page, ROW, 1)
    over(page, ROW, 2)
    assert page.js(f"[...document.querySelectorAll('{ROW}')].map(r => r.querySelectorAll('.pl, .acts button').length)") == [0, 0, 3]
    over(page, "#tabs")
    assert page.js("document.querySelectorAll('.pl, .acts').length") == 0


def test_nothing_moves_for_the_buttons(page):
    where = f"JSON.stringify([...document.querySelectorAll('{ROW} > *')].map(e => {{ const r = e.getBoundingClientRect(); return [r.x, r.y, r.width, r.height] }}))"
    before = page.js(where)
    over(page, ROW, 1)
    assert page.js("document.querySelectorAll('.acts button').length") == 2 and page.js(where) == before


def test_play_and_pause_on_the_cover(page):
    over(page, ROW, 1)
    assert page.js("document.querySelector('.pl').getAttribute('aria-label')") == "Play Meenamma"
    page.tap(f"{ROW} .pl")
    page.wait("HD.audio.currentTime > 0 && !HD.audio.paused")
    assert queue(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("HD.state.pos") == 1
    page.js("HD.audio.loop = true")
    page.wait("document.querySelector('.pl')?.getAttribute('aria-label') === 'Pause'")
    page.tap(f"{ROW} .pl")
    page.wait("HD.audio.paused")


def test_play_next_and_more(page):
    page.js(f"HD.play({ALAI}.s, 0); HD.audio.pause()")
    over(page, ROW, 2)
    page.tap(f"{ROW} .acts button")
    assert queue(page)[1] == "Shockadikkudhu"
    page.tap(f"{ROW} .acts button", 1)
    assert "Add to the queue" in page.menu() and page.js("HD.selected().map(r => r.s.t)") == ["Shockadikkudhu"]
    page.press("Escape")
    assert page.js("document.querySelector('#menu')") is None and page.errors == []


def test_more_keeps_a_selection(page):
    page.tap(ROW, 0)
    page.tap(ROW, 2, shift=True)
    over(page, ROW, 1)
    page.tap(f"{ROW} .acts button", 1)
    assert page.text("#menu .mh") == ["3 songs"]


@pytest.mark.parametrize("hidden,cell,buttons", [("al", "d", 3), ("d", "t", 2)])
def test_buttons_without_the_album_or_time_column(page, hidden, cell, buttons):
    page.click(".pane[data-k=songs] .columns")
    page.choose({"al": "✓Album", "d": "✓Time"}[hidden])
    over(page, ROW, 1)
    assert page.js(f"document.querySelectorAll('{ROW} [data-c={cell}] .acts button').length") == buttons


def test_queue_row(page):
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    over(page, QUEUE, 2)
    page.tap(f"{QUEUE} .pl")
    page.wait("HD.state.pos === 2 && HD.audio.currentTime > 0")


def test_card(page):
    page.js("HD.rate([HD.songs.find(s => s.t === 'Meenamma')], 4)")
    over(page, f"{ROW} .cov", 1)
    assert page.js("!document.querySelector('#card')")
    page.wait("!!document.querySelector('#card')")
    assert page.text("#card b") == ["Meenamma"] and page.text("#card dd")[0] == "Deva" and "★★★★" in page.text("#card dd")
    assert page.js("(() => { const r = document.querySelector('#card').getBoundingClientRect(); return r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight })()")
    page.js("document.querySelector('#card img')?.decode()")
    over(page, ROW, 1, x=.4)
    assert page.js("!document.querySelector('#card')") and page.errors == []


def test_card_goes_for_a_menu_and_a_key(page):
    for leave in (lambda: page.tap(f"{ROW} .cov", 1, button="right"), lambda: page.press("ArrowDown")):
        over(page, "#tabs")
        over(page, f"{ROW} .cov", 1)
        page.wait("!!document.querySelector('#card')")
        leave()
        assert page.js("!document.querySelector('#card')")
        page.press("Escape")


def test_card_under_the_lowest_row_stays_in_the_window(library, open_page):
    page = open_page(library, height=420)
    page.table()
    n = page.js(f"[...document.querySelectorAll('{ROW}')].findLastIndex(r => r.getBoundingClientRect().bottom < innerHeight - 100)")
    over(page, f"{ROW} .cov", n)
    page.wait("!!document.querySelector('#card')")
    assert page.js("(() => { const r = document.querySelector('#card').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight })()")


def test_album_cover(page):
    page.tab("Albums")
    page.js("HD.setPick('al', null)")
    i = page.js("[...document.querySelectorAll('.al')].findIndex(b => b.album.t === 'Alai Payuthey')")
    over(page, ".al .cov", i)
    assert page.js("[...document.querySelectorAll('.over_ > *')].map(b => b.getAttribute('aria-label'))") == ["Play: Alai Payuthey", "Add: Alai Payuthey"]
    page.tap(".over_ .play")
    page.wait("HD.audio.currentTime > 0")
    assert queue(page) == ["Snehithane", "Pachai Nirame", "Endrendrum Punnagai"] and page.js("HD.query.pick.al") is None
    page.tap(".over_ .plus")
    page.choose("Add to the queue")
    assert len(queue(page)) == 6
    over(page, "#tabs")
    assert page.js("document.querySelector('.over_')") is None


def test_tip_with_the_key(page):
    over(page, "#bq")
    page.wait("!!document.querySelector('#tipname')")
    assert page.text("#tipname span") == ["Playing"] and page.text("#tipname kbd") == ["Q"]
    over(page, "#tabs", x=.95)
    assert page.js("document.querySelector('#tipname')") is None


def test_tip_follows_a_changed_key(page):
    page.js("HD.store.change('settings', s => ({...s, keys: {queue: 'w'}}), {})")
    page.reload()
    over(page, "#bq")
    page.wait("!!document.querySelector('#tipname')")
    assert page.text("#tipname kbd") == ["W"]


def test_progress_bar(page):
    over(page, "#line")
    assert page.js("[document.querySelector('#ghost').hidden, document.querySelector('#seektip') && 1]") == [True, None]  # nothing plays
    page.js(f"HD.play({ALAI}.s, 1); HD.audio.pause()")
    page.wait("HD.audio.duration > 0")
    over(page, "#line", x=.8)
    assert page.text("#seektip b") == ["0:00"] and not page.js("document.querySelector('#ghost').hidden")
    page.wait("document.querySelector('#seektip .cut')?.textContent")  # the lyrics come while the pointer rests
    assert page.text("#seektip .cut")[0].startswith("Line ")
    over(page, "#tabs")
    assert page.js("[document.querySelector('#ghost').hidden, document.querySelector('#seektip') && 1]") == [True, None] and page.errors == []


def test_the_shown_time_is_where_a_click_goes(page):
    page.js(f"HD.play({ALAI}.s, 0); HD.audio.pause()")
    page.wait("HD.audio.duration > 0")
    page.js("Object.defineProperty(HD.audio, 'duration', {value: 300, configurable: true}); window.went = null;"
            "Object.defineProperty(HD.audio, 'currentTime', {get: () => 0, set: t => { window.went = t }, configurable: true}); 1")
    for x in (.1, .5, .9):
        over(page, "#seek", x=x)
        minutes, seconds = map(int, page.text("#seektip b")[0].split(":"))
        page.tap("#seek", x=x)
        assert abs(page.js("went") - minutes * 60 - seconds) < 2, x


def test_no_card_and_no_buttons_by_touch(page):
    page.js(f"for (const t of ['pointerover', 'pointermove']) document.querySelectorAll('{ROW} .cov')[1].dispatchEvent(new PointerEvent(t, {{bubbles: true, pointerType: 'touch'}}))")
    page.js("new Promise(r => setTimeout(r, 600))")
    assert page.js("document.querySelector('#card, .pl, .acts')") is None


def test_less_motion(page):
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
    assert page.js(f"getComputedStyle(document.querySelector('{ROW}')).transitionDuration") == "0s"
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "no-preference"}])
    assert page.js(f"getComputedStyle(document.querySelector('{ROW}')).transitionDuration").startswith("0.12s")


CUT = f"[...document.querySelectorAll('{ROW} [data-c=t]')]"


def test_nothing_is_left_to_the_browser(page):
    """No title anywhere: the browser's own hover comes late and looks different."""
    from build_player import page_text
    text = page_text()
    assert " title=" not in text and set(re.findall(r"([\w.]+)\.title ?=(?!=)", text)) <= {"document", "doc"}
    none = "document.querySelectorAll('[title]').length"
    page.js(f"HD.play({ALAI}.s, 0); HD.audio.pause()")
    for tab in ("Home", "Library", "Albums", "Now playing", "Sound"):
        page.tab(tab)
        assert page.js(none) == 0, tab
    for panel in ("stats", "meters", "lists"):
        page.js(f"HD.ui.show('{panel}')")
        assert page.js(none) == 0, panel
    page.js("HD.settings('look')")
    page.tap("#bs")
    page.js(f"HD.openPerson('deva')")
    assert page.js(none) == 0 and page.errors == []


def test_a_cut_name_goes_on_in_place(page):
    page.js(f"HD.songs.find(s => s.t === 'Meenamma').t = 'Meenamma {'and so on ' * 30}'; HD.refresh('songs')")
    page.wait(f"{CUT}.some(e => e.scrollWidth > e.clientWidth)")
    i = page.js(f"{CUT}.findIndex(e => e.scrollWidth > e.clientWidth)")
    over(page, f"{ROW} [data-c=t]", i, x=.2)
    page.wait("!!document.querySelector('#tipname')")
    assert page.text("#tipname span")[0].startswith("Meenamma and so on")
    page.js("Promise.all(document.querySelector('#tipname').getAnimations().map(a => a.finished)).then(() => 1)")
    left, top = page.js(f"""(() => {{const a = document.querySelector('#tipname span').getBoundingClientRect(), c = {CUT}[{i}], r = c.getBoundingClientRect(), t = document.createRange();
        t.selectNodeContents(c); const b = t.getBoundingClientRect(); return [a.left - b.left, a.top - b.top]}})()""")
    assert abs(left) < 1.5 and abs(top) < 2.5
    over(page, f"{ROW} [data-c=t]", 0 if i else 1, x=.2)  # this one can be read
    page.js("new Promise(r => setTimeout(r, 600))")
    assert page.js("document.querySelector('#tipname')") is None


def test_a_name_in_a_cut_line_shows_the_line(page):
    page.js(f"HD.songs.find(s => s.t === 'Meenamma').a = Array.from({{length: 9}}, (_, i) => 'Singer number ' + i); HD.play({AASAI}.s, 1); HD.audio.pause()")
    page.wait("document.querySelectorAll('#now .nm').length > 8")
    over(page, "#now .one .nm")
    page.wait("document.querySelector('#tipname span')?.textContent.endsWith('Singer number 8')")
    page.js("HD.about(HD.songs.find(s => s.t === 'Meenamma'))")
    over(page, "#det .part .nm")  # not cut off here, so its card comes at once and no tip
    page.wait("document.querySelector('#aboutcard b')?.textContent === 'Singer number 0'")
    assert page.js("document.querySelector('#tipname')") is None


def test_what_a_click_does_comes_later(page):
    over(page, ".pane[data-k=songs] .hd button", 1)
    page.js("new Promise(r => setTimeout(r, 450))")
    assert page.js("document.querySelector('#tipname')") is None
    page.wait("document.querySelector('#tipname')?.textContent === 'Click to sort, drag to move, right-click for more'")
    over(page, ".pane[data-k=songs] header .more")  # a button in the title of a panel does not tell how to move the panel
    page.js("new Promise(r => setTimeout(r, 1200))")
    assert page.text("#tipname") == ["Songs panel: look, move or hide"]


@pytest.mark.parametrize("heading,below", [(".pane[data-k=songs] > header", ".pane[data-k=songs] .hd"), (".pane[data-k=filter] .sec > :first-child", ".pane[data-k=filter] .fr")])
def test_what_a_heading_says_covers_nothing_below_it(page, heading, below):
    """The controls of a panel are right there, and the pointer is on its way to them."""
    page.size(1400, 850)
    x, y = page.js(f"""(() => {{ const h = document.querySelector('{heading}'), b = h.getBoundingClientRect();
        for (let x = b.left + 2; x < b.right; x += 3) if (document.elementFromPoint(x, b.top + b.height / 2) === h) return [x, b.top + b.height / 2] }})()""")
    page._mouse("mouseMoved", x, y)
    page.wait("document.querySelector('#tipname')?.textContent.startsWith('Drag to move this panel')")
    tip, top, controls = page.js(f"[document.querySelector('#tipname').getBoundingClientRect().bottom, document.querySelector('{heading}').getBoundingClientRect().top, document.querySelector('{below}').getBoundingClientRect().top]")
    assert tip <= top < controls and page.errors == []


def test_a_click_ends_it(page):
    over(page, "#shuf")
    page.wait("!!document.querySelector('#tipname')")
    page.tap("#shuf")
    page._mouse("mouseMoved", *page.at("#shuf", 0, .3, .3))
    page.js("new Promise(r => setTimeout(r, 500))")
    assert page.js("document.querySelector('#tipname')") is None


def test_card_of_an_album(page):
    page.tab("Albums")
    page.js("HD.setPick('al', null)")
    i = page.js("[...document.querySelectorAll('.al')].findIndex(b => b.album.t === 'Alai Payuthey')")
    over(page, ".al .cov", i, y=.2)
    page.wait("!!document.querySelector('#card')")
    assert page.text("#card b") == ["Alai Payuthey"] and "3 songs" in page.text("#card .t")[0] and page.text("#card li") == ["Snehithane", "Pachai Nirame", "Endrendrum Punnagai"]
    page.wait("document.querySelector('#card p')?.textContent === 'Click for its songs, double-click to play'")
    over(page, ".over_ .play")
    assert page.js("document.querySelector('#card')") is None
    page.wait("document.querySelector('#tipname')?.textContent === 'Play'")
    assert page.errors == []


def test_with_the_tab_key(page):
    def tab():
        for kind in ("keyDown", "keyUp"):
            page.send("Input.dispatchKeyEvent", type=kind, key="Tab", code="Tab", windowsVirtualKeyCode=9)
    page.js("document.querySelector('#shuf').focus()")
    page.js("new Promise(r => setTimeout(r, 500))")
    assert page.js("document.querySelector('#tipname')") is None  # not when the page moves the focus itself
    tab()
    page.wait("document.querySelector('#tipname span')?.textContent === 'Previous'")
    page.press("Escape")
    assert page.js("document.querySelector('#tipname')") is None
