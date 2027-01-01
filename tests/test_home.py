"""What Home suggests: films of this day, albums that were forgotten, albums never played."""
import json
from datetime import datetime

import pytest

from browser import made_up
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


def test_earlier_plays_stay_apart(at_home):
    page = at_home([album("A")], heard=heard(3, *ids("A", 1)))
    assert page.js("[HD.store.get('plays'),HD.store.get('log'),HD.stats(null).songs]") == [None, None, 0]


def test_details_line(at_home):
    page = at_home([album("A")], heard=heard(3, *ids("A", 1)))
    page.js("HD.about(HD.songs[0]);1")
    text = " ".join(page.text("#det"))
    day = page.js(f"new Date({ago(3)}*1000).toLocaleDateString('en-GB', {{day: 'numeric', month: 'long', year: 'numeric'}})")
    assert f"before Oli on {day}" in text
    page.js("HD.about(HD.songs[1]);1")
    assert "before Oli" not in " ".join(page.text("#det"))


# ---- the Home tab

TABS = "[...document.querySelectorAll('#tabs .tab')].map(e=>e.textContent)"
OPEN = "document.querySelector('#tabs [aria-selected=true]').textContent"
ROWS = "[...document.querySelectorAll('#home h3')].filter(e=>!e.closest('[data-r=mix],[data-r=start],[data-r=continue],[data-r=back]')).map(e=>e.textContent)"  # the albums that are suggested. "Start something" is always there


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
    assert page.text("#home h3")[:4] == ["Jump back in", "Start something", "Your mix for Thursday", "On this day, 24 December"]
    assert tiles(page, "day") == FILMS[:5:-1]  # two rows of four, beside the parts on the left
    assert page.text("#home [data-r=day] .al .m")[0] == "2013, 13 years ago"
    page.click("#home [data-r=day] .all")
    assert tiles(page, "day") == FILMS[::-1]
    assert len(tiles(page, "old")) == 8 and page.text("#home [data-r=old] .al .m")[0] == "13 months"
    assert sorted(tiles(page, "new")) == ["New 1", "New 2"]


def test_nearest_day_has_its_own_date(at_home):
    page = at_home([album("F")], films=[("F", "2025-12-26")], heard=heard(1, *ids("F", 1)), home=True)
    assert page.js(ROWS) == ["On 26 December"] and page.text("#home [data-r=day] .al .m") == ["2025, 1 year ago"]


def test_others(at_home):
    page = at_home(many(*[f"N{n}" for n in range(40)]), home=True)
    first = tiles(page, "new")
    page.click("#home [data-r=new] .others")
    second = tiles(page, "new")
    assert len(first) == len(second) == 9 and not set(first) & set(second)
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
    assert "Play" in page.menu()[0]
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
    page.js("HD.toggle();new Promise(r=>setTimeout(r,200))")
    assert page.js("document.querySelector('#home [data-r=continue]').hidden")  # not on each pause: it would move the covers
    page.reload()
    assert "Meenamma" in page.text("#home [data-r=continue]")[0] and " of 0:01" in page.text("#home [data-r=continue]")[0]
    page.click("#home [data-r=continue] .go")
    page.wait("!HD.audio.paused")


def test_midnight(at_home):
    page = at_home(many("F", "G"), films=[("F", "2020-12-24"), ("G", "2020-12-25")], home=True)
    assert page.js(ROWS)[0] == "On this day, 24 December, and around it"
    clock(page, datetime(2026, 12, 25, 0, 1))
    page.js("document.dispatchEvent(new Event('visibilitychange'));1")
    assert page.js(ROWS)[0] == "On this day, 25 December, and around it"


@pytest.mark.parametrize("width", [1400, 700])
def test_empty(at_home, width):
    page = at_home(many("A", "B"), home=True, width=width)
    assert page.js(ROWS) == ["Never played"] and page.errors == []
    assert page.js("document.querySelector('#home').scrollWidth<=document.querySelector('#home').clientWidth")


def test_only_short_albums(at_home):
    page = at_home([album("Single", songs=1)], home=True)
    assert page.js(ROWS) == [] and "Nothing to suggest yet" in page.text("#home")[0]


def test_continue_never_shows_while_a_song_starts(library, open_page):
    page = open_page(library, home=True)
    page.js("window.seen=0;new MutationObserver(()=>{if(!document.querySelector('#home [data-r=continue]').hidden)seen++}).observe(document.querySelector('#home'),{subtree:true,childList:true,attributes:true});"
            "HD.play(HD.albums.find(a=>a.t==='Aasai').s,0);1")
    page.wait("!HD.audio.paused&&HD.audio.currentTime>.2")
    page.js("HD.step(1);1")
    page.wait("!HD.audio.paused&&HD.audio.currentTime>.2")
    assert page.js("seen") == 0


@pytest.mark.parametrize("other", [("Kuruvi", "2021"), ("Kuruvee", "1987"), ("Kuruvee", "2021")])
def test_pressings_with_another_year_or_spelling(at_home, other):
    """The film says that they are one, when most songs of both are surely from it."""
    title, year = other
    albums = [album("Kuruvi", "1987", songs=6), album(title, year, folder="Tamil/Second")]
    page = at_home(albums, films=[(["Kuruvi", "Tamil/Second"], "1987-05-01")], home=True)
    assert page.js("HD.neverPlayed().map(x=>x.al.t)") == ["Kuruvi"]
    page.js(f"HD.store.change('plays',()=>({{'Tamil/Second#1':[1,{ago(0)}]}}));1")
    assert page.js("HD.neverPlayed().length") == 0


def test_neglected_shows_the_pressing_that_was_played(at_home):
    page = at_home([album("Kuruvi", "1987", songs=6), album("Kuruvi", "1987", folder="Tamil/Second")],
                   heard=heard(100, *[f"Tamil/Second#{n}" for n in (1, 2, 3)]), home=True)
    assert page.js("HD.neglected().map(x=>x.al.p)") == ["Tamil/Second"]


def test_day_names_the_film_and_not_the_album(at_home):
    page = at_home([album("Two Films, One Album")], films=[(["Deepavali", "Two Films, One Album"], "2007-12-24")], home=True)
    assert tiles(page, "day") == ["Deepavali"]
    assert "Two Films, One Album" in page.js("document.querySelector('#home [data-r=day] .t').hint")


def test_focus_stays_when_the_rows_change(at_home):
    page = at_home(many(*[f"N{n}" for n in range(20)]), home=True)
    page.js("document.querySelectorAll('#home .al')[2].focus();1")
    title = "document.activeElement.querySelector?.('.t')?.textContent"
    third, first = page.js(title), tiles(page, "new")[0]
    page.js("HD.store.change('fav',()=>['x']);1")
    assert page.js(title) == third
    page.js(f"HD.store.change('plays',()=>({{{json.dumps(ids(third, 1)[0])}:[1,{ago(0)}]}}));1")  # it is no suggestion any more
    assert page.js("document.activeElement===document.querySelectorAll('#home .al')[2]") and page.js(title) != third
    page.js("document.querySelector('#home .others').focus();HD.store.change('fav',()=>[]);1")
    assert page.js("document.activeElement.classList.contains('others')") and first


def test_slow_double_click(at_home):
    """The second click comes when the first one has already opened the songs. It must not play the row that is there now."""
    page = at_home([album("Only", songs=30)], home=True, width=700)
    x, y = page.at("#home .al")
    for n in (1, 2):
        for kind in ("mousePressed", "mouseReleased"):
            page._mouse(kind, x, y, button="left", clickCount=n)
        if n == 1:
            page.wait("HD.ui.shown('songs')")
    page.wait("HD.state.queue.length")
    assert page.js("[HD.state.queue.length,HD.state.pos]") == [30, 0]


def test_damaged_tab_number(at_home):
    page = at_home([album("A")])
    saved(page, [mine()], cur=7)
    assert page.js(OPEN) == "Mine"


def test_as_many_covers_as_fit(at_home):
    for width, n in (1900, 12), (1000, 6), (700, 6):
        page = at_home(many(*[f"N{n}" for n in range(40)]), home=True, width=width)
        assert len(tiles(page, "new")) >= n
        tops = page.js("[...new Set([...document.querySelectorAll('#home [data-r=new] .al')].map(e => Math.round(e.getBoundingClientRect().top)))].length")
        assert tops == 1 or width < 1000


def test_new_albums(at_home):
    albums = many(*[f"N{n}" for n in range(20)])
    for a in albums:
        a["m"] = ago(400)
    albums[3]["m"], albums[7]["m"] = ago(12), ago(2)
    page = at_home(albums, home=True)
    assert tiles(page, "added") == ["N7", "N3"] and "New since 12 December 2026" in page.js(ROWS)


# ---- first of all: what was played last, and everything
HEADS = "[...document.querySelectorAll('#home h3')].filter(e=>e.checkVisibility()).map(e=>e.textContent)"


def test_jump_back_in(at_home):
    page = at_home(many("Today", "Week", "Month", "Long ago", "Never"), home=True,
                   heard={**heard(6, *ids("Week", 1, 2)), **heard(0, *ids("Today", 3)), **heard(40, *ids("Month", 1)), **heard(90, *ids("Long ago", 1))})
    assert page.js(HEADS)[:2] == ["Jump back in", "Start something"]
    assert tiles(page, "continue") == ["Today", "Week", "Month"]  # the last first, and what is older has a row of its own
    page.tap("#home [data-r=continue] .al", 1, clicks=2)
    assert page.wait("HD.state.queue.length") == 4 and page.js("HD.state.queue[0].al.t") == "Week"


def test_jump_back_in_stays_while_a_song_plays(at_home):
    page = at_home(many("A", "B"), heard=heard(3, *ids("A", 1)), home=True)
    page.js(f"HD.store.change('plays',()=>({{{json.dumps(ids('B', 1)[0])}:[1,{ago(0)}]}}));1")
    assert tiles(page, "continue") == ["A"]  # or the covers would move under the mouse
    page.tab("Library")
    page.tab("Home")
    assert tiles(page, "continue") == ["B", "A"]


def test_jump_back_in_has_one_row(at_home):
    names = [f"N{n:02}" for n in range(30)]
    page = at_home(many(*names), heard={i: [ago(n)] for n, t in enumerate(names) for i in ids(t, 1)}, home=True)
    assert tiles(page, "continue") == names[:len(tiles(page, "continue"))] and len(tiles(page, "continue")) == 4
    assert page.js("new Set([...document.querySelectorAll('#home [data-r=continue] .al')].map(e=>e.offsetTop)).size") == 1
    page.phone(390, 844)
    page.reload()
    page.tab("Home") if page.js("!document.querySelector('#home')") else None
    clock(page, NOW)
    page.js("HD.refresh('home');1")
    assert page.js("new Set([...document.querySelectorAll('#home [data-r=continue] .al')].map(e=>e.offsetTop)).size") == 1
    assert page.js("(e=>e.getBoundingClientRect().bottom<document.querySelector('#bar').getBoundingClientRect().top)([...document.querySelectorAll('#home button')].find(b=>b.textContent==='Shuffle everything'))")
    assert page.js("document.documentElement.scrollWidth<=innerWidth")


def test_shuffle_everything(at_home):
    page = at_home(many("A", "B", "C"), home=True)
    assert page.text("#home [data-r=start] .btn")[0] == "Shuffle everything"
    page.click("#home [data-r=start] .btn")
    assert page.wait("HD.state.queue.length") == 12 and page.js("document.querySelector('#shuf').getAttribute('aria-pressed')") == "true"


def test_who_is_new_is_asked_last(open_page, tmp_path):
    page = open_page(made_up(tmp_path / "lib", many("A", "B")), home=True)
    assert page.js(HEADS) == ["Start something", "Never played", "Were you here before?"]


# ---- in two columns
def places(page):
    """Each part that is there: [its key, its left edge, its top, its width]."""
    return {k: v for k, *v in page.js("""[...document.querySelectorAll('#home section')].filter(e => e.checkVisibility()).map(e => { const r = e.getBoundingClientRect(); return [e.dataset.r, r.left, r.top, r.width] })""")}


def played(page, *days, seconds=1800):
    """A log with so many minutes on the days before today."""
    page.js("HD.store.change('log', () => " + json.dumps(sorted([ago(d), i, seconds] for d, i in days)) + ");HD.refresh('home');1")


def test_two_columns(at_home):
    page = at_home([*many("F1", "F2"), *many(*[f"N{n}" for n in range(30)])], home=True, films=[("F1", "2001-12-24")], heard=heard(1, *ids("F2", 1)))
    played(page, (1, ids("F2", 1)[0]), (3, ids("F2", 2)[0]))
    at = places(page)
    assert list(at) == ["continue", "start", "day", "week", "new"]  # as the Tab key goes: down the left column, then the right one
    assert at["continue"][0] == at["start"][0] == at["new"][0] < at["day"][0] == at["week"][0]
    assert at["continue"][1] == at["day"][1] < at["start"][1] == at["week"][1] < at["new"][1]
    assert at["new"][2] > at["continue"][2] + at["day"][2] and len(tiles(page, "new")) >= 8
    assert page.js("document.querySelector('#home').scrollWidth <= document.querySelector('#home').clientWidth")
    # a long name stays above its own cover, as in one column
    page.js("document.querySelector('#home .al .t').textContent = 'A very long name of an album that goes on and on'")
    assert page.js("(() => { const e = document.querySelector('#home .al'), t = e.querySelector('.t'); return [t.offsetWidth <= e.offsetWidth, getComputedStyle(e).display] })()") == [True, "block"]
    # narrow, it is one column again, and nothing is left of the places
    page.size(800, 850)
    page.wait("!document.querySelector('#home.halves')")
    at = places(page)
    assert len({x for x, _, _ in at.values()}) == 1 and [y for _, y, _ in at.values()] == sorted(y for _, y, _ in at.values())


def test_two_columns_keep_the_order_that_was_chosen(at_home):
    page = at_home([*many("F1", "F2"), *many(*[f"N{n}" for n in range(30)])], home=True, films=[("F1", "2001-12-24")])
    page.js("HD.store.change('settings', s => ({...s, panels: {hrows: ['new', 'week', 'day', 'start', 'added', 'old', 'year']}}), {}); 1")
    page.reload()
    clock(page, NOW)
    page.js("HD.refresh('home');1")
    at = places(page)
    assert list(at) == ["new", "day", "start"]  # the row of covers above, and the two short parts beside each other below
    assert at["new"][1] < at["day"][1] == at["start"][1] and at["day"][0] < at["start"][0]


def test_your_week(at_home):
    page = at_home(many("A", "B"), home=True, films=[])
    assert "week" not in places(page)  # nothing was played, so there is nothing to say
    a = ids("A", 1)[0]
    played(page, (0, a), (2, a), (2, ids("A", 2)[0]), (6, a), (9, a))
    days = page.js("HD.week().map(d => d[1])")
    assert days == [1800, 0, 0, 0, 3600, 0, 1800]  # the ninth day before is not of this week
    assert page.text("#home .week > .m") == ["2 h 0 min, the most on Tuesday"]
    assert page.text("#home .wplot .m") == ["Fri", "Sat", "Sun", "Mon", "Tue", "Wed", "Today"]
    high = page.js("[...document.querySelectorAll('#home .wplot i')].map(e => e.offsetHeight)")
    assert high[4] > 80 and abs(high[0] - high[4] / 2) <= 2 and high[1] == 0
    page.js("HD.store.change('log', l => [...l, [" + str(ago(0) + 60) + ", 'x', 5400]]);1")
    page.wait("HD.week().at(-1)[1] === 7200 && document.querySelector('#home .week > .m').textContent.endsWith('the most today')")
    page.click("#home .week")
    page.wait("HD.ui.shown('stats')")


def test_jump_back_in_has_each_film_once(at_home):
    """Two pressings of one film are one cover: the one that was played last."""
    page = at_home([album("Roja", "1992"), album("Roja", "1992", songs=6, folder="Tamil/Roja again"), album("Aasai", "1995")], home=True,
                   heard={**heard(1, "Tamil/Roja again#1"), **heard(2, *ids("Aasai", 1)), **heard(3, *ids("Roja", 1))})
    assert page.js("[...document.querySelectorAll('#home [data-r=continue] .al')].map(b => b.album.p)") == ["Tamil/Roja again", "Tamil/Aasai"]


def test_the_days_around(at_home):
    """One film on this day leaves room for those of the same week, the nearest first."""
    page = at_home(many("Today", "Before", "After", "Far", "Young"), home=True,
                   films=[("Today", "2000-12-24"), ("Before", "1999-12-22"), ("After", "1998-12-25"), ("Far", "1990-12-04"), ("Young", "2026-12-23")])
    assert page.js("HD.nearThisDay().map(x => [x.n, x.title, x.years])") == [[1, "After", 28], [-1, "Young", 0], [-2, "Before", 27]]
    assert page.js("[...document.querySelectorAll('#home [data-r=day] .al')].map(b => b.album.t)") == ["Today", "After", "Young", "Before"]


def test_new_year(at_home):
    page = at_home(many("A", "B"), films=[("A", "2000-12-31"), ("B", "2001-01-02")], now=datetime(2026, 12, 31, 9), home=True)
    assert page.js("HD.nearThisDay().map(x => [x.n, x.title, x.years])") == [[2, "B", 26]]
