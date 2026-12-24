"""The recap of a year: its figures, its pages and the quiz."""
from datetime import datetime

import pytest

from homes import album, at_home, clock, ids  # noqa: F401


def at(*when):
    return int(datetime(*when).timestamp())


def heard(when, *songs):
    return {i: [at(*when)] for i in songs}


LIBRARY = [album("Roja", "1992", songs=10, by="Rahman"), album("Kushi", "2000", songs=20), album("Raja", "1985", songs=30, by="Ilaiyaraaja")]
PLAYED = {**heard((2026, 1, 10, 21), *ids("Roja", *range(1, 11))), **heard((2026, 3, 5, 8), *ids("Kushi", *range(1, 16))),
          **heard((2026, 6, 1, 10), *ids("Raja", *range(1, 30)))}


@pytest.fixture
def page(at_home):
    return at_home(LIBRARY, heard=PLAYED, lost={"2026": 3, "2025": 9})


def test_figures(page):
    y = page.js("(y=>({...y,deepest:[y.deepest.al.t,y.deepest.n,y.deepest.of],busiest:[y.busiest.date.getMonth()+1,y.busiest.date.getDate(),y.busiest.n],"
                "back:y.back.t,list:y.list.map(s=>s.t)}))(HD.year(2026))")
    names = lambda k: [[x["name"], x["n"]] for x in y[k]]
    assert (y["songs"], y["albums"], y["seconds"], y["lost"], y["most"]) == (54, 3, 54 * 200, 3, None)
    assert names("composers") == [["Ilaiyaraaja", 29], ["Deva", 15], ["Rahman", 10]] and names("singers") == [["Singer", 54]]
    assert names("decades") == [["1980s", 29], ["2000s", 15], ["1990s", 10]]
    assert y["deepest"] == ["Roja", 10, 10] and y["busiest"] == [6, 1, 29] and y["back"] == "Kushi"
    assert y["months"] == [10, 0, 15, 0, 0, 29, 0, 0, 0, 0, 0, 0]
    assert {n: x for n, x in enumerate(y["hours"]) if x} == {21: 10, 8: 15, 10: 29}
    assert len(y["list"]) == 54 and y["list"][0].startswith("Roja") and y["list"][-1].startswith("Raja")


def test_song_in_both(page):
    song = ids("Roja", 1)[0]
    page.js(f"HD.store.change('log',()=>[[{at(2026, 1, 12, 9)},{song!r},200]]);1")
    y = page.js("(y=>[y.songs,y.months[0],y.hours[9]])(HD.year(2026))")
    assert y == [54, 10, 1]


def test_years(at_home):
    page = at_home(LIBRARY, heard={**heard((2025, 5, 1, 8), *ids("Raja", *range(1, 31)), *ids("Kushi", *range(1, 21))),
                                   **heard((2026, 5, 1, 8), *ids("Roja", *range(1, 11)))})
    assert page.js("HD.years()") == [2025]
    page.js(f"HD.store.change('log',()=>HD.songs.slice(0,49).map(s=>[{at(2026, 6, 1, 8)},s.i,200]));1")
    assert page.js("HD.year(2026).songs") == 49 and page.js("HD.years()") == [2025]
    page.js(f"HD.store.change('log',()=>HD.songs.map(s=>[{at(2026, 6, 1, 8)},s.i,200]));1")
    assert page.js("HD.years()") == [2026, 2025]


def test_new_year(at_home):
    page = at_home(LIBRARY, heard={**heard((2025, 12, 31, 23, 59), ids("Roja", 1)[0]), **heard((2026, 1, 1, 0, 1), ids("Roja", 2)[0])})
    assert page.js("[2025,2026].map(y=>HD.year(y).list.map(s=>s.t))") == [["Roja 1"], ["Roja 2"]]


def test_most_played_needs_oli(page):
    first = at(2026, 7, 1, 8)
    log = lambda songs: page.js(f"HD.store.change('log',()=>HD.songs.slice(0,{songs}).flatMap((s,i)=>[...Array(i?2:3)].map((_,n)=>[{first}+i*1e4+n*1e6,s.i,200])));1")
    log(19)
    assert page.js("HD.year(2026).most") is None
    log(20)
    assert page.js("(m=>[m.length,m[0].n,m[0].song===HD.songs[0],m[1].n])(HD.year(2026).most)") == [20, 3, True, 2]


def test_back_is_not_an_album_played_since(page):
    page.js(f"HD.store.change('log',()=>[[{at(2026, 6, 9, 8)},{ids('Kushi', 1)[0]!r},200]]);1")
    assert page.js("HD.year(2026).back.t") == "Roja"


def test_nothing_played(at_home):
    page = at_home(LIBRARY)
    assert page.js("HD.years()") == []
    assert page.js("(y=>[y.songs,y.deepest,y.back,y.busiest,y.list])(HD.year(2026))") == [0, None, None, None, []]
