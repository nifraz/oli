"""The player bar: its styles, what fits, what is on it, and that every choice stays."""
import json

import pytest

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
STYLES = ["two", "row", "centre", "wide", "slim", "island"]
# parts that lie over each other, text that leaves its part, and what sticks out of the window
WRONG = """(() => { const $ = i => document.getElementById(i), found = [], seen = e => e.checkVisibility({visibilityProperty: true, opacityProperty: true}) && e.offsetWidth;
    const all = [...document.querySelectorAll('#now>div, #btns>button, #volb, #vol, #t0, #t1, .file>span, #marks .st, #marks .hrt, #end>*')].filter(seen), box = e => e.getBoundingClientRect(), name = e => e.id || e.className || e.tagName;
    /* the cassette has the times in the window of the line, beside where a click works */ if (!document.querySelector('.thin')) all.push($($('pos').classList.contains('intape') ? 'seek' : 'line'));
    all.forEach((p, i) => { const a = box(p); if (a.left < -1 || a.right > innerWidth + 1 || a.top < -1 || a.bottom > innerHeight + 1) found.push(name(p) + ' sticks out');
        all.forEach((q, j) => { const b = box(q), wide = p.closest('.file') ? p.scrollWidth : 0; if (j !== i && a.left < b.right - 1 && b.left < Math.max(a.right, a.left + wide) - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1 && !(p.closest('.file') && q.closest('.file'))) found.push(name(p) + ' over ' + name(q)) }) });
    const t = document.querySelector('#now>div:not(.cov)'); if (t.offsetHeight > $('bar').clientHeight) found.push('the lines are too high'); return found })()"""


@pytest.fixture
def page(library, open_page):
    p = open_page(library, 1622, 900)
    p.js(f"HD.audio.muted = true; Object.assign({AASAI}[0], {{z: 41527, r: 1992, q: '24-176.4', l: ['Vairamuthu']}}); HD.play({AASAI}, 0); HD.audio.pause()")
    return p


def resize(page, wide, high=900):
    page.size(wide, high)
    page.js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
    page.wait(f"innerWidth === {wide}")


def names(page):
    return page.text("#now>div:not(.cov)>*")


def bar(page):
    """What was chosen. v says that it was kept by 3.8 or later."""
    b = page.js("HD.store.get('settings', {}).bar")
    assert b is None or b.pop("v") == 2
    return b


def eight(page):
    """All the buttons that the bar had at the right before 3.8, and nothing under "More" but what does not fit."""
    for k in ("bf", "sleep", "mini"):
        tick(page, "barticks", k)
    pick(page, "rest", "Nowhere")


def shown(page):
    return page.js("[...document.querySelectorAll('#end>*')].filter(e => e.offsetWidth).map(e => e.id)")


def width(page, selector):
    return page.js(f"document.querySelector('{selector}').offsetWidth")


def pick(page, group, text):
    page.js(f"HD.settings('bar'); [...document.querySelectorAll('#bar_{group} button')].find(b => b.textContent === '{text}').click()")


def tick(page, group, key):
    page.js(f"HD.settings('bar'); document.querySelector('#{group} input[data-k={key}]').click()")


@pytest.mark.parametrize("style", STYLES)
def test_nothing_overlaps_and_nothing_moves(page, style):
    page.js(f"HD.barStyle('{style}'); const [a, b, c] = {AASAI}; a.t = 'A long title that goes on '.repeat(6); a.a = Array(9).fill('One Long Name'); b.t = 'Hi'; b.a = ['A']; b.c = []; b.al.y = ''")
    for wide in (1920, 1622, 1481, 1366, 1200, 1101, 1099, 1000, 941, 939, 830, 821, 819, 700, 560, 480, 360):
        resize(page, wide, 900)
        places = []
        for i in range(2):
            page.js(f"HD.play({AASAI}, {i}); HD.audio.pause()")
            assert page.js(WRONG) == [], wide
            places.append(page.js("['pp', 'line', 't1', 'marks', 'end'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [r.left, r.top, r.width] })"))
        assert places[0] == places[1], wide
    assert page.errors == []


@pytest.mark.parametrize("fs", [11, 17])
@pytest.mark.parametrize("style", STYLES)
def test_other_text_sizes(page, style, fs):
    page.js(f"HD.barStyle('{style}'); HD.settings('look')")
    page.set("#fsz", str(fs))
    page.js("document.querySelector('#set').hidden = true")
    for wide in (1622, 1200, 1000, 700, 400):
        resize(page, wide, 900)
        assert page.js(WRONG) == [], wide
    assert len(names(page)) >= 2 and page.errors == []


def test_more_room_than_before(page):
    """In one row there were 188 px for the names and 427 for the progress."""
    assert width(page, "#now>div:not(.cov)") >= 290 and width(page, "#line") >= 550 and page.js("document.querySelector('#bar').offsetHeight") == 88
    assert names(page) == ["Pulveli", "Unnikrishnan", "Aasai · 1995", "Music: Deva · Words: Vairamuthu"]


def test_the_file(page):
    assert page.text("#marks .file span") == ["FLAC · 24-bit / 176.4 kHz", "1,992 kbps · 40.6 MB"]
    pick(page, "aud", "Under the names")
    assert names(page)[4] == "FLAC · 24-bit / 176.4 kHz · 1,992 kbps · 40.6 MB" and width(page, "#marks .file") == 0
    page.js("HD.barStyle('island')")  # the fifth line keeps its room
    assert len(names(page)) == 5
    page.js("HD.barStyle('wide')")
    assert len(names(page)) == 5 and page.js(WRONG) == []
    pick(page, "aud", "Nowhere")
    assert len(names(page)) == 4
    pick(page, "aud", "Beside the stars")
    tick(page, "barfile", "rate")
    tick(page, "barfile", "format")
    assert page.text("#marks .file span") == ["24-bit / 176.4 kHz", "40.6 MB"]


def test_a_real_file(library, open_page):
    page = open_page(library, 1622, 900)
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    form, size = page.text("#marks .file span")
    assert form == "FLAC · 16-bit / 44.1 kHz" and size.split(" · ")[0].endswith(" kbps") and 20 < int(size.split()[0]) < 1000
    page.js("delete HD.songs[1].z; delete HD.songs[1].r; HD.songs[1].al.q = ''; HD.play(HD.songs, 1); HD.audio.pause()")
    assert page.text("#marks .file span") == ["FLAC"]  # a list from before there were sizes


def test_slim_has_all_names_in_one_line(page):
    page.js("HD.barStyle('slim')")
    assert names(page) == ["Pulveli", "Unnikrishnan · Aasai · 1995 · Music: Deva · Words: Vairamuthu"]
    assert page.js("document.querySelector('#bar').offsetHeight") == 52 and width(page, "#line") == 1622
    page.wait("HD.audio.duration > 0")
    page.tap("#seek", x=.6)
    page.wait("Math.abs(HD.audio.currentTime - HD.audio.duration * .6) < .1")


def test_names_are_buttons(page):
    page.js("[...document.querySelectorAll('#now .nm')].find(b => b.textContent === 'Vairamuthu').click()")
    assert page.js("Object.keys(HD.query.pick).filter(k => HD.query.pick[k]?.size)") == ["l"]


def test_which_names(page):
    tick(page, "barlines", "words")
    tick(page, "barlines", "singers")
    assert names(page) == ["Pulveli", "Aasai · 1995", "Music: Deva"]
    page.reload()
    page.wait("!!document.querySelector('#now b')")
    assert names(page) == ["Pulveli", "Aasai · 1995", "Music: Deva"] and bar(page) == {"style": "two", "lines": ["album", "composer"]}


def test_a_style_stays_and_goes_back(page):
    page.js("HD.settings('bar')")
    page.tap("#barstyles [data-k=centre]")
    page.reload()
    assert page.js("document.querySelector('#bar').className").startswith("a-centre") and bar(page) == {"style": "centre"}
    play = page.js("(() => { const r = document.querySelector('#pp').getBoundingClientRect(); return (r.left + r.right) / 2 })()")
    assert abs(play - 811) <= 1
    page.js("HD.settings('bar')")
    assert page.js("document.querySelector('#barsame').hidden")
    page.set("#barhigh", "120")
    pick(page, "play", "Ring")
    assert page.js("document.querySelector('#bar').offsetHeight") == 120 and not page.js("document.querySelector('#barsame').hidden")
    page.click("#barsame")
    assert bar(page) == {"style": "centre"}
    page.click("#msg button")  # Undo
    assert bar(page) == {"style": "centre", "high": 120, "play": "ring"}
    page.js("HD.barStyle('two')")
    assert bar(page) == {"style": "two", "play": "ring"}  # a style brings its height, but not the button


def test_height_moves_all_of_it(page):
    page.js("HD.settings('bar')")
    for high in (84, 104, 160):
        page.set("#barhigh", str(high))
        cover, line, all_ = page.js("['#now .cov', '#line', '#bar'].map(q => document.querySelector(q).offsetHeight)")
        assert all_ == high and cover == line == high - 18 and page.js(WRONG) == []


def test_room_for_the_song(page):
    page.js("HD.settings('bar')")
    before = width(page, "#line")
    page.set("#barsong", "500")
    assert width(page, "#now") == 500 and width(page, "#line") == before - 120
    page.js("HD.barStyle('centre')")
    assert page.js("document.querySelector('#barsong').offsetWidth") == 0  # there the song has the whole side


def test_five_buttons_and_the_others_under_more(page):
    assert shown(page) == ["be", "l1", "bl", "bd", "bq", "l2", "full", "barmore"]
    page.js("document.querySelector('#set').hidden = true")
    page.tap("#barmore")
    menu = page.menu()
    assert menu[0] == "Spectrum" and {"Sleep timer", "Mini player", "Bookmark this moment", "Sing along"} <= set(menu) and "Equaliser" not in menu
    page.choose("30 minutes")
    assert "sleep" in shown(page)  # a timer that runs is in sight
    page.js("HD.sleep(null)")
    assert "sleep" not in shown(page)
    tick(page, "barticks", "bm")
    assert "bm" in shown(page)
    pick(page, "rest", "Nowhere")
    assert "barmore" not in shown(page) and page.errors == []


def test_a_bar_that_was_changed_before_keeps_its_buttons(page):
    page.js("HD.store.change('settings', () => ({bar: {style: 'two', high: 120}}), {})")
    page.reload()
    assert shown(page) == ["be", "bf", "l1", "bl", "bd", "bq", "l2", "sleep", "mini", "full"]
    pick(page, "play", "Ring")
    page.reload()
    assert shown(page) == ["be", "bf", "l1", "bl", "bd", "bq", "l2", "sleep", "mini", "full"] and bar(page)["high"] == 120


def test_what_does_not_fit_is_in_more(page):
    eight(page)
    resize(page, 1200, 900)
    assert "sleep" not in shown(page) and "barmore" in shown(page)
    page.tap("#barmore")
    menu = page.menu()
    assert menu[0] == "Equaliser" and {"Sleep timer", "30 minutes"} <= set(menu)
    page.choose("Equaliser")
    assert page.js("HD.ui.shown('eq')")
    page.tap("#barmore")
    page.choose("30 minutes")
    assert page.js("document.querySelector('#sleep').getAttribute('aria-pressed')") == "true"
    resize(page, 1622, 900)
    assert "barmore" not in shown(page) and "sleep" in shown(page) and page.errors == []


def test_second_row_when_chosen(page):
    eight(page)
    resize(page, 1200, 900)
    pick(page, "narrow", "A second row")
    assert page.js("document.querySelector('#bar').offsetHeight") == 136 and "barmore" not in shown(page) and page.js(WRONG) == []


def test_order_of_the_buttons(page):
    eight(page)
    first = shown(page)
    assert first == ["be", "bf", "l1", "bl", "bd", "bq", "l2", "sleep", "mini", "full"]
    page.js("HD.settings('bar')")
    page.js("document.querySelector('#barticks [aria-label=\"Spectrum: up\"]').click()")
    assert shown(page)[:2] == ["bf", "be"]
    for _ in range(3):
        page.js("document.querySelector('#barticks [data-at=fullup]').click()")
    page.reload()
    assert shown(page) == ["bf", "be", "l1", "bl", "bd", "bq", "full", "l2", "sleep", "mini"]
    tick(page, "barticks", "bm")
    page.js("HD.audio.currentTime = .5")
    page.click("#bm")
    assert len(page.js("Object.values(HD.store.get('marks'))[0]")) == 1


def test_order_by_dragging(page):
    eight(page)
    page.js("""HD.settings('bar'); document.querySelector('#barticks').closest('details').open = true; const rows = [...document.querySelectorAll('#barticks>div')], data = new DataTransfer(), at = (e, type, y) => e.dispatchEvent(new DragEvent(type, {bubbles: true, cancelable: true, dataTransfer: data, clientY: y}));
        rows[4].scrollIntoView(); const r = rows[0].getBoundingClientRect(); at(rows[4], 'dragstart', 0); at(rows[0], 'dragover', r.top + 2); at(rows[0], 'drop', r.top + 2)""")
    assert shown(page)[:3] == ["bd", "be", "bf"] and page.errors == []


def test_the_keyboard_keeps_its_place_in_the_list(page):
    page.js("HD.settings('bar'); document.querySelector('#barticks').closest('details').open = true; const b = document.querySelector('#barticks [data-at=bldown]'); b.focus(); b.click()")
    assert page.js("document.activeElement.dataset.at") == "bldown"


def test_buttons_in_the_middle(page):
    tick(page, "barmid", "ten")
    tick(page, "barmid", "shuf")
    assert width(page, "#shuf") == 0 and width(page, "#ahead") == 32 and page.js(WRONG) == []
    page.js("const t = document.querySelector('#rep').onclick; HD.audio.currentTime = .9")
    page.click("#bback")
    page.wait("HD.audio.currentTime < .1")


def test_volume_that_opens(page):
    pick(page, "vol", "Opens")
    page.js("document.querySelector('#set').hidden = true")
    assert page.js("getComputedStyle(document.querySelector('#vol')).opacity") == "0" and page.js(WRONG) == []
    page._mouse("mouseMoved", *page.at("#volb"))
    page.wait("getComputedStyle(document.querySelector('#vol')).opacity === '1'")
    low, top = page.js("[document.querySelector('#vol').getBoundingClientRect().bottom, document.querySelector('#volb').getBoundingClientRect().top]")
    assert low <= top + 1
    # it stands upright over its button, in front of what is beside it, and louder is up
    assert page.js("""(() => { const r = document.querySelector('#vol').getBoundingClientRect(), b = document.querySelector('#volb').getBoundingClientRect();
        return [r.height > 3 * r.width, Math.abs(r.left + r.width / 2 - b.left - b.width / 2) < 2, [.1, .5, .9].every(y => [2, r.width - 2].every(x => document.elementFromPoint(r.left + x, r.top + r.height * y)?.id === 'vol'))] })()""") == [True, True, True]
    page.wait("!!document.querySelector('#tipname')")  # and the name of the button does not lie on it
    assert page.js("""(() => { const [r, n] = ['#vol', '#tipname'].map(q => document.querySelector(q).getBoundingClientRect()); return n.right <= r.left || n.top >= r.bottom })()""")
    page.tap("#vol", x=.5, y=.2)
    assert page.js("+document.querySelector('#vol').value") > 75
    page.tap("#vol", x=.5)
    assert 45 <= page.js("+document.querySelector('#vol').value") <= 55
    pick(page, "vol", "None")
    assert width(page, "#volu") == 0


def test_time_left(page):
    page.js("HD.songs[0].d = 200")
    page.wait("HD.audio.duration > 0")
    assert page.text("#t1") == ["0:01"]
    page.tap("#t1")
    assert page.text("#t1") == ["−0:01"] and bar(page) == {"style": "two", "right": "left"}
    page.tap("#t1")
    assert page.text("#t1") == ["0:01"] and bar(page) is None


def test_at_the_top(page):
    page.js("HD.settings('bar')")
    pick(page, "place", "Top")
    top, tabs, window = page.js("['#bar', '#top', '#set'].map(q => document.querySelector(q).getBoundingClientRect().top)")
    assert top == 0 and tabs == 88 and window >= 88 + 40
    page.js("HD.barStyle('slim')")
    r = page.js("(() => { const l = document.querySelector('#line').getBoundingClientRect(), b = document.querySelector('#bar').getBoundingClientRect(); return [l.bottom, b.bottom] })()")
    assert abs(r[0] - r[1]) <= 1


@pytest.mark.parametrize("height", [936, 700])
def test_settings_leave_the_bar_in_sight(page, height):
    resize(page, 1622, height)
    for style in STYLES:
        page.js(f"HD.barStyle('{style}'); HD.settings('bar')")
        assert page.js("document.querySelector('#set').getBoundingClientRect().bottom <= document.querySelector('#bar').getBoundingClientRect().top + 1"), style


def test_right_click(page):
    page.tap("#bar", button="right", x=.002)
    assert page.menu()[0] == "✓Two by two" or "✓Two by two" in page.menu()
    page.choose("Slim")
    assert bar(page) == {"style": "slim"}
    page.js("HD.barStyle('two')")
    page.tap(".file", button="right")
    page.choose("✓File size")
    assert page.text("#marks .file span")[1] == "1,992 kbps"
    page.tap("#marks .hrt", button="right")
    page.choose("Heart")
    assert width(page, "#marks .st") == 0
    page.tap("#now", button="right", x=.02)
    page.choose("✓Lyricist")
    assert names(page)[-1] == "Music: Deva"
    page.tap("#pp", button="right")
    page.choose("Back and forward 10 s")
    assert width(page, "#bback") == 32
    page.tap("#volb", button="right")
    page.choose("Player bar…")
    assert not page.js("document.querySelector('#set').hidden") and page.text("#sett") == ["Player bar"] and page.errors == []


def test_before_a_song_plays(library, open_page):
    page = open_page(library, 1622, 900)
    assert page.text("#now") == ["Pick a song to start."]
    page.tap("#now", button="right")
    assert "Player bar…" in page.menu()


def test_choices_from_before_there_were_styles(page):
    page.js("HD.store.change('settings', () => ({start: 'last', baroff: ['bf', 'sleep'], wavebar: false, waveh: 30}), {})")
    page.reload()
    assert not {"bf", "sleep"} & set(shown(page)) and page.js("[...document.querySelectorAll('#bar_prog [aria-pressed=true]')].map(b => b.textContent)") == ["Line"]
    page.js("HD.barStyle('two')")
    assert set(bar(page)) == {"style", "off", "rest"} and set(bar(page)["off"]) == {"bf", "sleep", "bm", "bsing"} and page.js("'baroff' in HD.store.get('settings')") is False


@pytest.mark.parametrize("value", [5, "x", [], {"style": "constructor"}, {"style": "slim", "high": "9", "song": 1e9, "off": "be", "tools": ["be", "be", "nope", "toString"], "lines": [1], "prog": None, "shuf": 0},
                                   {"style": "two", "arr": "wide", "prog": "edge", "high": 48}])
def test_wrong_values_do_no_harm(page, value):
    page.js(f"HD.store.change('settings', s => ({{...s, bar: {json.dumps(value)}}}), {{}})")
    page.reload()
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); HD.settings('bar')")
    assert page.errors == [] and page.js(WRONG) == [] and {"be", "bl", "full"} <= set(shown(page))


def test_styles_from_ctrl_k(page):
    page.press("k", ctrl=True)
    page.set("#pal input", "player bar island")
    page.press("Enter")
    assert bar(page) == {"style": "island"}
