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
        places.append(look(page, "['#now .st', '#now .hrt', '#pp', '#seek', '#volb'].map(q => box(q).l)"))
    assert places[0] == places[1] == places[2]


@pytest.mark.parametrize("width", [1920, 1619, 1400, 1100])
def test_player_bar_has_two_centred_rows(page, width):
    page.size(width, 900)
    play(page, "Aaha")
    b = look(page, "Object.fromEntries(['#pp', '#seek', '#t0', '#t1', '#volb', '#vol', '#sleep', '#now .cov', '#now .hrt', '#shuf'].map(q => [q, box(q)]))")
    assert abs(b["#pp"]["x"] - width / 2) <= 1 and abs((b["#t0"]["l"] + b["#t1"]["r"]) / 2 - width / 2) <= 1
    assert b["#seek"]["t"] >= b["#pp"]["b"] - 1 and abs(b["#t0"]["y"] - b["#seek"]["y"]) <= 1
    assert b["#volb"]["l"] - b["#t1"]["r"] <= 28 and b["#t0"]["l"] - b["#now .hrt"]["r"] <= 28  # no empty stretch on either side
    assert b["#sleep"]["l"] - b["#vol"]["r"] <= 10 and b["#vol"]["w"] >= 60


def test_nothing_moves_when_the_first_song_starts(page):
    before = look(page, "['#pp', '#seek', '#volb', '#ws'].map(q => [box(q).l, box(q).t, box(q).h])")
    assert page.js("document.querySelector('#now').innerText.trim()") == "Pick a song to start."
    play(page, "Hi")
    assert look(page, "['#pp', '#seek', '#volb', '#ws'].map(q => [box(q).l, box(q).t, box(q).h])") == before


def test_buttons_have_one_size(page):
    play(page, "Hi")
    page.js("HD.ui.show('lists'); HD.ui.show('albums')")
    got = look(page, """({bar: seen('#bar .ic').map(e => [e.id || e.className, box(e).w, box(e).h]), top: seen('#top button:not(.tab):not(#app)').map(e => [e.id || e.className, box(e).h]),
        heads: seen('.pane>header .ic').map(e => [e.className, box(e).w, box(e).h, box(e).y - box(e.closest('header')).y])})""")
    assert len(got["bar"]) >= 11 and {tuple(x[1:]) for x in got["bar"]} == {(32, 32)}
    assert {x[1] for x in got["top"]} == {32}
    assert len(got["heads"]) >= 12 and {tuple(x[1:3]) for x in got["heads"]} == {(28, 28)} and max(abs(x[3]) for x in got["heads"]) <= 1


def test_actions_are_icons_with_a_name(page):
    page.js("HD.ui.show('lists'); HD.play(HD.songs, 0)")
    got = look(page, "seen('.pane>header button, #bar button:not(.nm):not(.st button)').map(e => [e.className, !!e.querySelector('svg path, svg circle'), e.textContent.trim(), e.getAttribute('aria-label') || '', e.title])")
    assert {"addfilter", "columns", "endless", "clear", "rules", "new", "more"} <= {c for x in got for c in x[0].split()}
    for name, icon, text, label, title in got:
        assert icon and text in ("", "1") and len(label) > 3 and title, name


def test_icons_are_one_set(page):
    page.js("HD.play(HD.songs, 0)")
    got = page.js("[...document.querySelectorAll('button svg')].filter(s => s.getClientRects().length).map(s => [s.closest('button').title, getComputedStyle(s).fill, getComputedStyle(s).strokeLinecap, s.querySelector('path')?.getBBox().width > 1])")
    assert len(got) > 20
    for title, fill, cap, drawn in got:
        assert fill == "none" and cap == "round" and drawn, title
    page.js("HD.favourite(HD.songs[0])")
    assert page.js("getComputedStyle(document.querySelector('#now .hrt svg')).fill") != "none"


FACTS = """Object.assign(HD.songs[0], {l: ['Panchu Arunachalam'], g: ['Soundtrack'], sure: true, ra: -4.7, rt: -2.8, m: 1.78e9,
    film: {t: 'Another name', y: 1979, d: ['G. N. Rangarajan'], k: ['Kamal Haasan', 'Sridevi'], p: ['Meena Panchu Arunachalam']}}); HD.songs[0].al.o = 'Saregama'; HD.about(HD.songs[0])"""


def test_details_fill_a_wide_panel(page):
    page.size(1619, 928)
    page.js(FACTS)
    page.wait("document.querySelectorAll('#det dd').length > 10")
    got = look(page, """({pane: box('#det'), cover: box('#det .big'), title: box('#det h3'), ends: Math.max(...seen('#det dd').map(e => box(e).b)), left: new Set(seen('#det dt').map(e => Math.round(box(e).l))).size,
        folder: [...document.querySelectorAll('#det dt')].find(e => e.textContent === 'Folder').nextSibling.getBoundingClientRect().width, over: document.querySelector('#det').scrollWidth > document.querySelector('#det').clientWidth})""")
    assert got["cover"]["w"] >= 150 and got["title"]["l"] > got["cover"]["r"] and got["left"] == 2
    assert got["ends"] <= got["pane"]["b"] and got["folder"] > got["pane"]["w"] * .6 and not got["over"]


def test_details_in_a_narrow_panel(page):
    page.size(1000, 928)
    page.js(FACTS)
    page.wait("document.querySelectorAll('#det dd').length > 10")
    got = look(page, "[document.querySelector('#det').clientWidth, new Set(seen('#det dt').map(e => Math.round(box(e).l))).size, document.querySelector('#det').scrollWidth > document.querySelector('#det').clientWidth]")
    assert got[0] < 380 and got[1:] == [1, False]


def test_stars_stay_in_their_column(page):
    page.size(980, 760)
    page.wait("document.querySelectorAll('.pane[data-k=songs] .tr .st').length > 2")
    got = look(page, "seen('.pane[data-k=songs] .tr').map(r => box(r.querySelector('.hrt')).l - box(r.querySelector('.st')).r)")
    assert min(got) >= 0


def test_settings_line_up(page):
    page.click("#bs")
    got = look(page, "[seen('#set input[type=checkbox]').map(e => [box(e).w, box(e).h, box(e).l]), seen('#set input[type=range], #bar input[type=range]').map(e => [box(e).h, getComputedStyle(e).appearance, e.style.getPropertyValue('--p') !== ''])]")
    assert len(got[0]) >= 3 and len({tuple(x) for x in got[0]}) == 1
    assert len(got[1]) == 5 and {tuple(x) for x in got[1]} == {(26, "none", True)}
