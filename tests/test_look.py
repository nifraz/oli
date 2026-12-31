"""How the page looks: places that don't move, buttons of one size, one set of icons, and Details that fills its panel."""
import json

import pytest

BOX = """const box = q => { const e = typeof q === 'string' ? document.querySelector(q) : q, r = e.getBoundingClientRect();
    return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height, x: (r.left + r.right) / 2, y: (r.top + r.bottom) / 2} };
    const seen = q => [...document.querySelectorAll(q)].filter(e => e.offsetWidth && getComputedStyle(e).visibility !== 'hidden');"""


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def look(page, code):
    return page.js(f"(() => {{ {BOX} return {code} }})()")


def play(page, title, singers=("Mano",)):
    page.js(f"HD.songs[0].t = {json.dumps(title)}; HD.songs[0].a = {json.dumps(list(singers))}; HD.play(HD.songs, 0)")
    page.wait(f"document.querySelector('#now b')?.textContent === {json.dumps(title)}")


@pytest.mark.parametrize("width", [1920, 1619, 1400, 1100, 900])
def test_stars_and_buttons_stay_where_they_are(page, width):
    page.size(width, 900)
    places = []
    for title, singers in [("Hi", ["A"]), ("Aaha Vandhirichchu", ["Malaysia Vasudevan"]), ("A very long title that goes on " * 5, ["One Long Name"] * 9)]:
        play(page, title, singers)
        places.append(look(page, "['#marks .st', '#marks .hrt', '#pp', '#seek', '#volb'].map(q => box(q).l)"))
    assert places[0] == places[1] == places[2]


def parts(page, width):
    page.size(width, 900)
    play(page, "Aaha")
    return look(page, "Object.fromEntries(['#bar', '#now', '#pp', '#shuf', '#rep', '#line', '#seek', '#t0', '#t1', '#volb', '#vol', '#marks .st', '#marks .hrt', '#be', '#full'].map(q => [q, box(q)]))")


@pytest.mark.parametrize("width", [1920, 1619, 1400])
def test_player_bar_puts_two_things_on_top_of_two(page, width):
    b = parts(page, width)
    assert b["#volb"]["t"] >= b["#pp"]["b"] - 1 and b["#be"]["t"] >= b["#marks .hrt"]["b"] - 1
    assert b["#now"]["r"] < b["#shuf"]["l"] and b["#rep"]["r"] < b["#t0"]["l"] and b["#t1"]["r"] < b["#be"]["l"]
    assert b["#line"]["h"] == b["#seek"]["h"] == 70 and b["#bar"]["h"] == 88 and b["#line"]["w"] >= 300


def test_player_bar_in_one_row(page):
    page.js("HD.barStyle('row')")
    b = parts(page, 1920)
    row = ["#now", "#shuf", "#pp", "#rep", "#volb", "#vol", "#t0", "#line", "#t1", "#marks .st", "#marks .hrt", "#be", "#full"]
    assert all(b[p]["r"] <= b[q]["l"] + 1 for p, q in zip(row, row[1:]))
    assert max(b[q]["y"] for q in row) - min(b[q]["y"] for q in row) <= 2


@pytest.mark.parametrize("width", [930, 830])
def test_a_narrow_bar_has_two_rows(page, width):
    b = parts(page, width)
    assert b["#pp"]["t"] >= b["#now"]["b"] and abs(b["#line"]["y"] - b["#pp"]["y"]) <= 1 and b["#marks .hrt"]["b"] <= b["#pp"]["t"]
    assert b["#line"]["h"] == 44 and b["#line"]["w"] > 250


def test_album_year_and_composer_in_the_bar(page):
    page.js("Object.assign(HD.songs[0], {c: ['One', 'Two']}); HD.songs[0].al.y = '1995-02-03'")
    play(page, "Hi")
    lines = page.text("#now>div:not(.cov)>*")
    assert lines[0] == "Hi" and lines[2].endswith(" · 1995") and lines[3] == "Music: One, Two"
    height = look(page, "box('#bar').h")
    page.js("HD.songs[0].c = []; HD.songs[0].al.y = ''")
    play(page, "Without")
    assert len(page.text("#now>div:not(.cov)>*")) == 3 and "·" not in page.text("#now>div:not(.cov)>*")[2]
    assert look(page, "box('#bar').h") == height


@pytest.mark.parametrize("button,key,panel", [("#be", "e", "eq"), ("#bf", "s", "spectrum")])
def test_buttons_for_equaliser_and_spectrum(page, button, key, panel):
    on = f"[HD.ui.shown('{panel}'), document.querySelector('{button}').getAttribute('aria-pressed')]"
    assert page.js(on) == [False, "false"]
    page.click(button)
    assert page.js(on) == [True, "true"]
    page.key(key)
    assert page.js(on) == [False, "false"] and page.errors == []


def test_the_dot_says_that_the_equaliser_works(page):
    dot = "document.querySelector('#be').classList.contains('dot')"
    page.js("HD.setEq({on: true, name: 'Warm', bands: [2, 2.5, 2.5, 2, 1, 0, -1, -2, -2.5, -3]})")
    assert page.js(dot) is False  # without the sound tools it changes nothing
    page.connect()
    assert page.js(dot) and page.js("document.querySelector('#be').tip") == "Equaliser (E): on, Warm"
    page.js("HD.setEq({on: false})")
    assert page.js(dot) is False


def test_nothing_moves_when_the_first_song_starts(page):
    before = look(page, "['#pp', '#seek', '#volb', '#ws'].map(q => [box(q).l, box(q).t, box(q).h])")
    assert page.js("document.querySelector('#now').innerText.trim()") == "Pick a song to start."
    play(page, "Hi")
    assert look(page, "['#pp', '#seek', '#volb', '#ws'].map(q => [box(q).l, box(q).t, box(q).h])") == before


def test_buttons_have_one_size(page):
    page.size(1619, 900)  # in a narrower window the volume button below the others is a little flatter
    play(page, "Hi")
    page.js("HD.ui.show('lists'); HD.ui.show('albums')")
    got = look(page, """({bar: seen('#bar .ic').map(e => [e.id || e.className, box(e).w, box(e).h]), top: seen('#top button:not(.tab):not(#app):not(#ck)').map(e => [e.id || e.className, box(e).h]),
        heads: seen('.pane>header .ic').map(e => [e.className, box(e).w, box(e).h, box(e).y - box(e.closest('header')).y])})""")
    assert len(got["bar"]) >= 11 and {tuple(x[1:]) for x in got["bar"]} == {(32, 32)}
    assert {x[1] for x in got["top"]} == {32}
    assert len(got["heads"]) >= 12 and {tuple(x[1:3]) for x in got["heads"]} == {(27, 25)} and max(abs(x[3]) for x in got["heads"]) <= 1


def test_actions_are_icons_with_a_name(page):
    page.js("HD.ui.show('lists'); HD.play(HD.songs, 0)")
    got = look(page, "seen('.pane>header button, #bar button:not(.nm, .time):not(.st button)').map(e => [e.className, !!e.querySelector('svg path, svg circle'), e.textContent.trim(), e.getAttribute('aria-label') || '', e.tip])")
    assert {"grow", "columns", "endless", "clear", "rules", "new", "more"} <= {c for x in got for c in x[0].split()}
    for name, icon, text, label, title in got:
        assert icon and text in ("", "1") and len(label) > 3 and title, name


def test_icons_are_one_set(page):
    page.js("HD.play(HD.songs, 0)")
    got = page.js("[...document.querySelectorAll('button svg')].filter(s => s.getClientRects().length).map(s => [s.closest('button').tip, getComputedStyle(s).fill, getComputedStyle(s).strokeLinecap, s.querySelector('path')?.getBBox().width > 1])")
    assert len(got) > 20
    for title, fill, cap, drawn in got:
        assert fill == "none" and cap == "round" and drawn, title
    page.js("HD.favourite(HD.songs[0])")
    assert page.js("getComputedStyle(document.querySelector('#marks .hrt svg')).fill") != "none"


FACTS = """Object.assign(HD.songs[0], {l: ['Panchu Arunachalam'], g: ['Soundtrack'], sure: true, ra: -4.7, rt: -2.8, m: 1.78e9,
    film: {t: 'Another name', y: 1979, d: ['G. N. Rangarajan'], k: ['Kamal Haasan', 'Sridevi'], p: ['Meena Panchu Arunachalam']}}); HD.songs[0].al.o = 'Saregama'; HD.about(HD.songs[0])"""


def test_details_fill_a_wide_panel(page):
    page.size(1619, 1080)
    page.js(FACTS)
    page.wait("document.querySelectorAll('#det dd').length > 7")
    got = look(page, """({pane: box('#det'), cover: box('#det .big'), title: box('#det h3'), ends: Math.max(...seen('#det dd').map(e => box(e).b)), folder: box('#det .part[data-n=Folder]').w, facts: box('#det .facts').w,
        over: document.querySelector('#det').scrollWidth > document.querySelector('#det').clientWidth})""")
    assert got["cover"]["w"] >= 145 and got["title"]["l"] > got["cover"]["r"] and got["facts"] > got["pane"]["w"] * .9
    assert got["ends"] <= got["pane"]["b"] and got["folder"] > got["pane"]["w"] * .6 and not got["over"]
    # in a lower window the songs of the album keep their place, and the last facts are a short way down
    page.size(1619, 928)
    assert 0 < page.js("(d => d.scrollHeight - d.clientHeight)(document.querySelector('#det'))") < 60


def test_details_in_a_narrow_panel(page):
    page.size(1000, 928)
    page.js(FACTS)
    page.wait("document.querySelectorAll('#det dd').length > 7")
    got = look(page, "[document.querySelector('#det').clientWidth, new Set(seen('#det dt').map(e => Math.round(box(e).l))).size, document.querySelector('#det').scrollWidth > document.querySelector('#det').clientWidth]")
    assert got[0] < 380 and got[1:] == [1, False]


def test_stars_stay_in_their_column(page):
    page.size(980, 760)
    page.wait("document.querySelectorAll('.pane[data-k=songs] .tr .st').length > 2")
    got = look(page, "seen('.pane[data-k=songs] .tr').map(r => box(r.querySelector('.hrt')).l - box(r.querySelector('.st')).r)")
    assert min(got) >= 0


def test_settings_line_up(page):
    sliders = "seen('#set input[type=range], #vol').map(e => [box(e).h, getComputedStyle(e).appearance, e.style.getPropertyValue('--p') !== ''])"
    page.js("HD.settings('look')")
    got = look(page, sliders)
    assert len(got) == 3 and {tuple(x) for x in got} == {(26, "none", True)}
    for part, least in (("bar", 8), ("menus", 6), ("sound", 2)):
        page.js(f"HD.settings('{part}')")
        got = look(page, "seen('#set input[type=checkbox]').map(e => [box(e).w, box(e).h, box(e).l])")
        assert len(got) >= least and len({x[2] for x in got}) <= 3 and len({(round(x[0]), round(x[1])) for x in got}) == 1, part
