"""What Home suggests: films of this day, albums that were forgotten, albums never played."""
import json
from datetime import datetime

import pytest

from homes import ago, album, at_home, clock, ids  # noqa: F401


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
