"""What Home suggests: films of this day, albums that were forgotten, albums never played."""
import json
from datetime import datetime

import pytest

from homes import NOW, ago, album, at_home, clock, ids  # noqa: F401


def heard(days, *songs):
    return {i: [ago(days)] for i in songs}


def films(page):
    return page.js("(d=>[d.date.getMonth()+1,d.date.getDate(),d.films.map(f=>[f.title,f.years])])(HD.onThisDay())")


def neglected(page):
    return page.js("HD.neglected().map(x=>[x.al.t,x.days])")


def test_on_this_day(at_home):
    page = at_home([album("Old", "1990"), album("New", "2021"), album("Played", "2001"), album("Guess", "2010"), album("Next", "2026")],
                   films=[("Old", "1990-12-24"), ("New", "2021-12-24"), ("Played", "2001-12-24"), ("Guess", "2010-12-24", 1), ("Next", "2027-12-24")],
                   heard=heard(3, *ids("Played", 1)))
    assert films(page) == [12, 24, [["Played", 25], ["New", 5], ["Old", 36]]]


def test_rated_films_come_first(at_home):
    page = at_home([album("Old", "1990"), album("New", "2021")], films=[("Old", "1990-12-24"), ("New", "2021-12-24")], rate={ids("Old", 2)[0]: 4})
    assert films(page)[2] == [["Old", 36], ["New", 5]]


@pytest.mark.parametrize("days, shown", [((22, 26), 26), ((21, 26), 26), ((22, 27), 22), ((17, 31), 31), ((16,), None)])
def test_nearest_day(at_home, days, shown):
    page = at_home([album(f"F{d}") for d in days], films=[(f"F{d}", f"2000-12-{d}") for d in days])
    month, day, found = films(page)
    assert ([day, len(found)] == [shown, 1]) if shown else found == []


def test_leap_day(at_home):
    page = at_home([album("Leap", "2004")], films=[("Leap", "2004-02-29")])
    for year, day in (2026, 28), (2028, 29):
        clock(page, datetime(year, 2, day, 6))
        assert films(page) == [2, day, [["Leap", year - 2004]]]


def test_day_near_new_year(at_home):
    page = at_home([album("Pongal", "2000")], films=[("Pongal", "2000-01-02")], now=datetime(2026, 12, 30, 6))
    assert films(page) == [1, 2, [["Pongal", 27]]]


def test_neglected(at_home):
    page = at_home([album("Sixty"), album("Recent"), album("Two songs"), album("Loved"), album("Rated"), album("Short", songs=3)],
                   heard={**heard(60, *ids("Sixty", 1, 2, 3)), **heard(59, *ids("Recent", 1)), **heard(300, *ids("Recent", 2, 3)),
                          **heard(99, *ids("Two songs", 1, 2)), **heard(100, *ids("Loved", 1)), **heard(70, *ids("Rated", 1)),
                          **heard(99, *ids("Short", 1, 2, 3))},
                   fav=ids("Loved", 2), rate={ids("Rated", 3)[0]: 4, ids("Two songs", 1)[0]: 3})
    assert neglected(page) == [["Loved", 100], ["Sixty", 60], ["Rated", 70]]


def test_oli_counts_as_playing(at_home):
    page = at_home([album("Sixty")], heard=heard(90, *ids("Sixty", 1, 2, 3)))
    assert len(neglected(page)) == 1
    page.js(f"HD.store.change('plays',()=>({{{json.dumps(ids('Sixty', 4)[0])}:[1,{ago(2)}]}}));1")
    assert neglected(page) == []


def test_two_pressings_are_one(at_home):
    both = [album("Roja", "1992"), album("Roja", "1992", songs=6, folder="Tamil/Roja again"), album("Roja", "2015", folder="Tamil/Other Roja")]
    again = [f"Tamil/Roja again#{n}" for n in (1, 2, 3)]
    page = at_home(both, heard={**heard(80, *again), **heard(90, *ids("Roja", 1))})
    assert page.js("HD.neglected().map(x=>x.al.p)") == ["Tamil/Roja again"]
    assert page.js("HD.neverPlayed().map(x=>x.al.p)") == ["Tamil/Other Roja"]
    page = at_home(both, heard={**heard(80, *again), **heard(1, *ids("Roja", 1))})
    assert neglected(page) == []


def test_never_played(at_home):
    page = at_home([album("New"), album("Played"), album("Same hand"), album("Other hand", by="Ilaiyaraaja"), album("Short", songs=3)],
                   heard=heard(3, *ids("Played", 1, 2)))
    assert page.js("Object.fromEntries(HD.neverPlayed().map(x=>[x.al.t,x.weight]))") == {"New": 3, "Same hand": 3, "Other hand": 1}


def test_times_of_a_song(at_home):
    song = ids("A", 1)[0]
    page = at_home([album("A")], heard={song: [ago(9), ago(5)]})
    page.js(f"HD.store.change('log',()=>[[{ago(5) + 300},{json.dumps(song)},200],[{ago(2)},{json.dumps(song)},200]]);"
            f"HD.store.change('plays',()=>({{{json.dumps(song)}:[2,{ago(2) + 200}]}}));1")
    assert page.js(f"HD.timesOf({json.dumps(song)})") == [ago(9), ago(5), ago(2)]
    assert page.js("HD.timesOf('unknown')") == []


def test_draw(at_home):
    page = at_home([album("A")])
    draw = lambda n, seed, items="[...Array(40).keys()]": page.js(f"HD.draw({items},{n},{json.dumps(seed)})")
    first = draw(6, "2026-12-24")
    assert len(set(first)) == 6 and draw(6, "2026-12-24") == first and draw(6, "2026-12-25") != first
    assert sorted(draw(6, "x", "[1,2,3,4]")) == [1, 2, 3, 4] and draw(6, "x", "[]") == []
    often = page.js("(()=>{let n=0;for(let i=0;i<400;i++)if(HD.draw([{weight:9,a:1},{weight:1}],1,'s'+i)[0].a)n++;return n})()")
    assert 330 < often < 390


def test_musicbee_stays_apart(at_home):
    page = at_home([album("A")], heard=heard(3, *ids("A", 1)))
    assert page.js("[HD.store.get('plays'),HD.store.get('log'),HD.stats(null).songs]") == [None, None, 0]


def test_details_line(at_home):
    page = at_home([album("A")], heard=heard(3, *ids("A", 1)))
    page.js("HD.about(HD.songs[0]);1")
    text = " ".join(page.text("#det"))
    assert "In MusicBee" in text and f"Last on {page.js(f'new Date({ago(3)}*1000).toLocaleDateString()')}" in text
    page.js("HD.about(HD.songs[1]);1")
    assert "In MusicBee" not in " ".join(page.text("#det"))


# ---- the Home tab

TABS = "[...document.querySelectorAll('#tabs .tab')].map(e=>e.textContent)"
OPEN = "document.querySelector('#tabs [aria-selected=true]').textContent"
ROWS = "[...document.querySelectorAll('#home h3')].map(e=>e.textContent)"


def tiles(page, row):
    return page.text(f"#home [data-r={row}] .al .t")


def many(*names, **more):
    return [album(n, **more) for n in names]


def test_home_comes_first(at_home):
    page = at_home([album("A")], home=True)
    assert page.js(TABS) == ["Home", "Library", "Albums", "Now playing", "Sound"] and page.js(OPEN) == "Home"


def mine(name="Mine"):
    return {"name": name, "cols": [{"w": 100, "p": [{"k": "songs", "h": 1}]}]}


def saved(page, layouts, cur=0, start="last"):
    """As left behind by the version before Home."""
    page.goto(page.blank)
    page.js(f"localStorage.clear();localStorage.setItem('hdplayer:ui',{json.dumps(json.dumps({'cur': cur, 'layouts': layouts}))});"
            f"localStorage.setItem('hdplayer:settings',{json.dumps(json.dumps({'start': start}))});1")
    page.reload()


def test_saved_layouts_stay(at_home):
    page = at_home([album("A")])
    saved(page, [mine(), mine("Library")])
    assert page.js(TABS) == ["Home", "Mine", "Library"] and page.js(OPEN) == "Mine"
    page.js("HD.ui.rename(1,'Mine');1")
    page.wait("JSON.parse(localStorage['hdplayer:ui']).layouts.length===3")
    kept = page.js("JSON.parse(localStorage['hdplayer:ui']).layouts.slice(1)")
    assert kept == [mine(), mine("Library")]
    page.js("HD.ui.remove(0);1")
    page.reload()
    assert page.js(TABS) == ["Mine", "Library"] and page.js(OPEN) == "Mine"


def test_layout_already_called_home(at_home):
    page = at_home([album("A")])
    saved(page, [mine("Home")])
    assert page.js(TABS) == ["Home (2)", "Home"] and page.js(OPEN) == "Home"


def test_open_on(at_home):
    page = at_home([album("A")])
    page.tab("Albums")
    page.reload()
    assert page.js(OPEN) == "Albums"
    page.set("#start", "home")
    page.reload()
    assert page.js(OPEN) == "Home"
    page.tab("Albums")
    page.js("HD.ui.remove(0);1")
    page.reload()
    assert page.js(OPEN) == "Albums"


def test_preview_leaves_layouts_alone(at_home):
    page = at_home([album("A")])
    saved(page, [mine()])
    page.goto(page.blank)
    before = json.dumps({"cur": 0, "layouts": [mine()]})
    page.js(f"localStorage.setItem('hdplayer:ui',{json.dumps(before)});1")
    preview = page.html.with_name("Player-preview.html")
    preview.write_text(page.html.read_text("utf-8"), "utf-8")
    page.html = preview
    page.reload()
    assert page.js(TABS) == ["Home", "Mine"]
    page.js("HD.ui.add('New');1")
    page.reload()
    assert page.js(TABS) == ["Home", "Mine", "New"]
    assert page.js("localStorage['hdplayer:ui']") == before


FILMS = [f"F{n:02}" for n in range(14)]


def test_rows(at_home):
    old = [f"Old {n}" for n in range(8)]
    page = at_home([*many(*FILMS), *many(*old), *many("New 1", "New 2")], home=True, films=[(f, f"20{f[1:]}-12-24") for f in FILMS],
                   heard={**heard(400, *[i for t in old for i in ids(t, 1, 2, 3)]), **heard(1, *[i for t in FILMS for i in ids(t, 1)])})
    assert page.js(ROWS) == ["On this day, 24 December", "Not played for a long time", "Never played"]
    assert tiles(page, "day") == FILMS[:5:-1]
    assert page.text("#home [data-r=day] .al .m")[0] == "2013, 13 years ago"
    page.click("#home [data-r=day] .all")
    assert tiles(page, "day") == FILMS[::-1]
    assert len(tiles(page, "old")) == 6 and page.text("#home [data-r=old] .al .m")[0] == "13 months"
    assert sorted(tiles(page, "new")) == ["New 1", "New 2"]


def test_nearest_day_has_its_own_date(at_home):
    page = at_home([album("F")], films=[("F", "2025-12-26")], heard=heard(1, *ids("F", 1)), home=True)
    assert page.js(ROWS) == ["On 26 December"] and page.text("#home .al .m") == ["2025, 1 year ago"]


def test_others(at_home):
    page = at_home(many(*[f"N{n}" for n in range(40)]), home=True)
    first = tiles(page, "new")
    page.click("#home [data-r=new] .others")
    second = tiles(page, "new")
    assert len(second) == 6 and not set(first) & set(second)
    page.reload()
    clock(page, NOW)
    page.js("HD.refresh('home');1")
    assert tiles(page, "new") == first


def test_draw_is_steady(at_home):
    page = at_home(many(*[f"N{n}" for n in range(40)]), home=True)
    first = tiles(page, "new")
    page.js(f"HD.store.change('plays',()=>({{{json.dumps(ids(first[0], 1)[0])}:[1,{ago(0)}]}}));1")
    assert set(first[1:]) <= set(tiles(page, "new")) and first[0] not in tiles(page, "new")


def test_tiles(at_home):
    page = at_home([album("Only")], home=True)
    page.tap("#home .al", button="right")
    assert "Play" in page.text("#menu button")[0]
    page.press("Escape")
    page.tap("#home .al", clicks=2)
    assert page.wait("HD.state.queue.length") == 4 and page.js(OPEN) == "Home"
    page.tap("#home .al")
    page.wait(f"{OPEN}==='Library'")
    assert page.js("HD.view.map(r=>r.s.t)") == ["Only 1", "Only 2", "Only 3", "Only 4"]


def test_tiles_by_key(at_home):
    page = at_home(many("A", "B"), home=True)
    first, second = tiles(page, "new")
    page.js("document.querySelector('#home .al').focus();1")
    page.press("ArrowRight")
    assert page.js("document.activeElement.querySelector('.t').textContent") == second
    page.press("Enter")
    page.wait(f"{OPEN}==='Library'")
    assert page.js("HD.view[0].s.al.t") == second


def test_continue(library, open_page):
    page = open_page(library, home=True)
    assert page.js("document.querySelector('#home [data-r=continue]').hidden")
    page.js("HD.play(HD.albums.find(a=>a.t==='Aasai').s,1);1")
    page.wait("!HD.audio.paused&&HD.audio.currentTime>.2")
    assert page.js("document.querySelector('#home [data-r=continue]').hidden")
    page.js("HD.toggle();1")
    page.wait("!document.querySelector('#home [data-r=continue]').hidden")
    page.reload()
    assert "Meenamma" in page.text("#home [data-r=continue]")[0] and " of 0:01" in page.text("#home [data-r=continue]")[0]
    page.click("#home [data-r=continue] .go")
    page.wait("!HD.audio.paused")


def test_midnight(at_home):
    page = at_home(many("F", "G"), films=[("F", "2020-12-24"), ("G", "2020-12-25")], home=True)
    assert page.js(ROWS)[0] == "On this day, 24 December"
    clock(page, datetime(2026, 12, 25, 0, 1))
    page.js("document.dispatchEvent(new Event('visibilitychange'));1")
    assert page.js(ROWS)[0] == "On this day, 25 December"


@pytest.mark.parametrize("width", [1400, 700])
def test_empty(at_home, width):
    page = at_home(many("A", "B"), home=True, width=width)
    assert page.js(ROWS) == ["Never played"] and page.errors == []
    assert page.js("document.querySelector('#home').scrollWidth<=document.querySelector('#home').clientWidth")


def test_only_short_albums(at_home):
    page = at_home([album("Single", songs=1)], home=True)
    assert page.js(ROWS) == [] and "Nothing to suggest yet" in page.text("#home")[0]
