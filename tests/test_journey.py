"""Journeys from one song to another, and the DJs that run the queue."""
import json

import pytest

from homes import ago, album, at_home, ids, pretend  # noqa: F401

COMPOSERS = ["Rahman", "Deva", "Raja", "Vidya"]
SINGERS = ["Anu", "Bala", "Chitra", "Devan", "Ela"]


def era(year):
    """An album of a year: 6 songs, one composer, singers and lyricists that come back in other years."""
    n = year - 1980
    a = album(f"Film {year}", str(year), songs=6, by=COMPOSERS[n % 4])
    for i, s in enumerate(a["s"]):
        s["a"], s["l"] = [SINGERS[(n + i) % 5]], [f"Poet {(n + i) % 3}"]
    return a


ERAS = [era(y) for y in range(1980, 2021)]
FIND = "(HD.byId.get({!r}))"


def song(year, n=1):
    return FIND.format(ids(f"Film {year}", n)[0])


@pytest.fixture
def page(at_home):
    return pretend(at_home(ERAS))


def journey(page, a, b, *more):
    return page.js(f"HD.journey({a},{b},{','.join(map(json.dumps, more)) or 20}).map(x=>[x.s.t,+x.s.al.y,x.why])")


# ---- the way from one song to another

def test_goes_from_one_to_the_other(page):
    way = journey(page, song(1985), song(2015), 20)
    years = [y for _, y, _ in way]
    assert len(way) == 20 and way[0][:2] == ["Film 1985 1", 1985] and way[-1][:2] == ["Film 2015 1", 2015]
    assert years == sorted(years) and len({t for t, _, _ in way}) == 20
    middle = years[9]
    assert 1994 <= middle <= 2006


def test_goes_back_in_time(page):
    years = [y for _, y, _ in journey(page, song(2015), song(1985), 10)]
    assert len(years) == 10 and years == sorted(years, reverse=True)


def test_steps_say_what_is_true(page):
    for a, b, why in page.js(f"(w=>w.slice(1).map((x,i)=>[w[i].s,x.s].map(s=>({{a:s.a,c:s.c,l:s.l,y:+s.al.y}})).concat(x.why)))(HD.journey({song(1985)},{song(2015)},20))"):
        what, _, name = why.partition(": ")
        if what == "Same singer":
            assert name in a["a"] and name in b["a"]
        elif what == "Same composer":
            assert name in a["c"] and name in b["c"]
        elif what == "Same lyricist":
            assert name in a["l"] and name in b["l"]
        else:
            assert why == f"On to {b['y']}" and a["y"] != b["y"]


def test_another_way(page):
    ways = [[t for t, _, _ in journey(page, song(1985), song(2015), 20, seed)] for seed in ("1", "1", "2")]
    assert ways[0] == ways[1] and ways[0] != ways[2]


def test_leaves_out_what_is_no_song(at_home):
    a = album("Film", "2000", songs=8)
    a["s"][1]["t"], a["s"][2]["d"], a["s"][3]["t"] = "Love Theme", 60, "Film 1"
    a["s"][5]["t"] = "Film 6 (Instrumental)"
    page = at_home([a, album("Aside", "2000", folder="_Duplicates/Aside"), album("Hindi", "2000", folder="Other/Hindi/X"),
                    album("Film (Original Score)", "2000")])
    way = page.js(f"HD.journey({FIND.format('Tamil/Film#1')},{FIND.format('Tamil/Film#8')},20).map(x=>x.s.i)")
    assert way[0] == "Tamil/Film#1" and way[-1] == "Tamil/Film#8" and set(way) == {f"Tamil/Film#{n}" for n in (1, 5, 7, 8)}


def test_without_a_year(at_home):
    a, b = album("Old", "1990", songs=6), album("None", "", songs=6)
    page = at_home([a, b])
    way = page.js(f"HD.journey({FIND.format('Tamil/None#1')},{FIND.format('Tamil/Old#1')},6).map(x=>x.s.t)")
    assert way[0] == "None 1" and way[-1] == "Old 1" and len(way) == 6


# ---- its window

def test_window(page):
    page.js(f"HD.openJourney({song(1990)});1")
    assert "Film 1990 1" in page.text("#journey .from")[0] and page.text("#journey .step") == []
    page.js("document.querySelector('#journey .to').focus()")
    page.set("#journey .to", "film 2010 3")
    assert page.text("#journey .found button b")[0] == "Film 2010 3"
    page.click("#journey .found button")
    assert len(page.text("#journey .step")) == 20 and "Film 2010 3" in page.text("#journey .step")[-1]
    first = page.text("#journey .step")
    page.click("#journey .other")
    assert page.text("#journey .step") != first
    page.set("#journey .many", "10")
    steps = page.text("#journey .step b")
    assert len(steps) == 10
    page.click("#journey .keep")
    assert page.js("HD.store.get('lists')[0].songs.map(s=>s.t)") == steps and page.js("HD.store.get('lists')[0].name") == "Film 1990 1 to Film 2010 3"
    page.click("#journey .go")
    assert page.js("HD.state.queue.map(s=>s.t)") == steps and page.js("[HD.state.pos,document.querySelector('#journey').open]") == [0, False]


def test_window_without_a_start(page):
    page.js("HD.openJourney();1")
    page.set("#journey .from input", "film 1984")
    page.click("#journey .found button")
    page.set("#journey .to", "zzz")
    assert page.text("#journey .found") == ["No song has these words."]
    page.set("#journey .to", "film 1999")
    page.click("#journey .found button")
    assert len(page.text("#journey .step")) == 20 and page.errors == []


def test_song_menu(page):
    page.tap(".pane[data-k=songs] .tr", button="right")
    assert {"Journey from here…", "Hand over to a DJ…"} <= set(page.text("#menu button"))
    page.js("[...document.querySelectorAll('#menu button')].find(b=>b.textContent==='Journey from here…').click()")
    assert page.js("document.querySelector('#journey').open")


# ---- the DJs

QUEUE = "HD.state.queue.map((s,i)=>[s.t,+s.al.y,s.c[0],s.a[0],HD.reasons()[i],s.l[0]])"


def play_through(page, steps):
    """As if so many songs played to the end."""
    page.js(f"for(let n=0;n<{steps};n++)HD.step(1,true);1")


@pytest.fixture
def dj(page):
    def start(name, at=None, steps=12):
        page.js(f"HD.dj({name!r},{at or song(2000)});1")
        play_through(page, steps)
        return page.js(QUEUE)
    return start


def test_all_five(page):
    assert page.js("Object.values(HD.DJS).map(d=>d.name)") == ["The Biographer", "The Matchmaker", "The Time Traveller", "The Archaeologist", "The Chain"]
    for key in page.js("Object.keys(HD.DJS)"):
        page.js(f"HD.dj({key!r},{song(2000)});1")
        play_through(page, 60)
        titles = page.js("HD.state.queue.map(s=>s.t)")
        assert len(titles) > 60 and page.errors == [], key
        assert all(len(set(titles[i:i + 60])) == len(titles[i:i + 60]) for i in range(len(titles))), key


def test_biographer(dj):
    songs = dj("biographer")[1:]
    first = [s for s in songs if s[2] == "Rahman"]
    assert first == songs[:len(first)] and [s[1] for s in first] == sorted(s[1] for s in first) and first[0][1] == 1980
    assert first[0][4] == "Rahman, 1980"


def test_matchmaker(dj):
    songs = dj("matchmaker")
    for before, now in zip(songs, songs[1:]):
        assert now[3] == before[3] and now[2] != before[2]
        assert now[4] == f"{now[3]} again, now with {now[2]}"


def test_time_traveller(dj, page):
    songs = dj("traveller", steps=25)
    years = [s[1] for s in songs]
    assert years[:21] == list(range(2000, 2021)) and years[21:24] == [1980, 1981, 1982]
    assert songs[1][4] == "On to 2001" and songs[21][4] == "Back to 1980"


def test_archaeologist(at_home):
    page = pretend(at_home(ERAS, heard={i: [ago(5)] for y in range(1980, 2021, 4) for i in ids(f"Film {y}", 1, 2, 3)}))
    page.js(f"HD.dj('archaeologist',{song(2000)});1")
    play_through(page, 12)
    songs = page.js("HD.state.queue.map((s,i)=>[s.c[0],HD.timesOf(s.i).length,HD.reasons()[i]])")[1:]
    assert all(n == 0 and why == f"Never played, by {c}" for c, n, why in songs)
    assert sum(c == "Rahman" for c, _, _ in songs) > len(songs) / 2


def test_chain(dj):
    songs = dj("chain", steps=20)
    kinds = [s[4].split(": ")[0] for s in songs[1:]]
    assert all(a != b for a, b in zip(kinds, kinds[1:])) and set(kinds) <= {"Same singer", "Same composer", "Same lyricist", "Same year"}
    place = {"Same singer": 3, "Same composer": 2, "Same lyricist": 5, "Same year": 1}
    for before, now in zip(songs, songs[1:]):
        what, _, name = now[4].partition(": ")
        assert str(now[place[what]]) == name == str(before[place[what]])


def test_shown_in_the_queue_and_sent_home(page):
    page.js(f"HD.dj('matchmaker',{song(2000)});1")
    page.wait("!document.querySelector('.pane[data-k=queue] .dj').hidden")
    assert "The Matchmaker" in page.text(".pane[data-k=queue] .dj")[0]
    why = page.js("HD.reasons()[1]")
    assert why in page.text(".pane[data-k=queue] .qi")[1]
    n = page.js("HD.state.queue.length")
    page.click(".pane[data-k=queue] .dj button")
    assert page.js("HD.djOn()") is None and page.js("HD.state.queue.length") == n and page.js("document.querySelector('.pane[data-k=queue] .dj')?.hidden??true")


def test_another_list_sends_it_home(page):
    page.js(f"HD.dj('chain',{song(2000)});HD.play(HD.songs.slice(0,3),0);1")
    assert page.js("HD.djOn()") is None and page.js("HD.state.queue.length") == 3


def test_starts_from_the_song_that_plays(page):
    page.js(f"HD.play([{song(1990)},{song(1991)}],0);HD.setShuffle('songs');HD.setRepeat('all');1")
    page.js("HD.dj('traveller');1")
    assert page.js("[HD.state.queue[0].t,HD.state.queue[1].al.y,HD.state.shuffle,HD.state.repeat]") == ["Film 1990 1", "1991", "", ""]


def test_three_skips(page):
    page.js(f"HD.dj('biographer',{song(2000)});1")
    page.js("for(let n=0;n<3;n++)HD.step(1);1")
    assert "Rahman" not in page.js(QUEUE + ".slice(HD.state.pos+1).map(x=>x[2])") and "something else" in page.js("said.at(-1)")
    page.js(f"HD.dj('biographer',{song(2000)});1")
    page.js("HD.step(1);HD.step(1);HD.step(1,true);HD.step(1);1")
    assert page.js("HD.state.queue.at(-1).c[0]") == "Rahman"


def test_reload(page):
    page.js(f"HD.dj('matchmaker',{song(2000)});1")
    want = page.js("HD.reasons()")
    page.wait("JSON.parse(localStorage['hdplayer:queue']||'{}').ids?.length>1")
    page.reload()
    assert page.js("HD.djOn()") == "matchmaker" and page.js("HD.reasons()") == want
    pretend(page)
    play_through(page, 8)
    assert page.js("HD.state.queue.length") > 10


def test_nothing_left(at_home):
    page = pretend(at_home([album("Small", songs=3)]))
    page.js("HD.dj('biographer',HD.songs[0]);1")
    play_through(page, 5)
    assert page.js("HD.djOn()") is None and page.js("HD.state.queue.length") == 3 and any("no more songs" in x for x in page.js("said"))


def test_home_row(at_home):
    page = pretend(at_home(ERAS, fav=ids("Film 1995", 2), home=True))
    assert page.text("#home [data-r=start] button") == ["Shuffle everything", "Journey", "Pick a DJ", "Surprise me", "Guess the song", "Calm or lively"]
    page.click("#home [data-r=start] button", 2)
    assert [t for t in page.text("#djs .pick b")] == page.js("Object.values(HD.DJS).map(d=>d.name)")
    page.click("#djs .pick", 2)
    assert page.js("HD.djOn()") == "traveller" and not page.js("document.querySelector('#djs').open")
    page.js("HD.play([HD.songs[0]],0);1")
    page.click("#home [data-r=start] button", 3)
    assert page.js("HD.djOn()") and page.js("HD.state.queue[0].t") == "Film 1995 2"


def test_quick_enough(at_home):
    """On as many songs as a big library has."""
    albums = [a for n in range(60) for a in ({**era(y), "p": f"Tamil/{n}/{y}", "t": f"Film {y}.{n}"} for y in range(1980, 2021))]
    for n, a in enumerate(albums):
        a["s"] = [{**s, "i": f"{a['p']}#{s['n']}", "t": f"Song {n} {s['n']}"} for s in a["s"]]
    page = pretend(at_home(albums))
    page.js("HD.journey(HD.songs[0],HD.songs.at(-1),20);1")  # what it works out once
    best = "((f,l=[])=>{for(let i=0;i<4;i++){const t=performance.now();f(i);l.push(performance.now()-t)}return Math.min(...l)})"
    assert page.js(best + "(i=>HD.journey(HD.songs[i],HD.songs.at(-1),20,''+i))") < 300
    page.js("HD.dj('chain',HD.songs[0]);1")
    assert page.js(best + "(()=>{for(let n=0;n<5;n++)HD.step(1,true)})") < 100
