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


# ---- the window

PAGE = "document.querySelector('#year .page')"
TEXT = PAGE + ".textContent"


def singers(**counts):
    """An album where each singer has so many songs, for a quiz with a known answer."""
    a = album("Mixed", "1999", songs=sum(counts.values()))
    names = [n for n, k in counts.items() for _ in range(k)]
    for s, name in zip(a["s"], names):
        s["a"] = [name]
    return a


FIVE = dict(Anu=30, Bala=12, Chitra=8, Devan=5, Ela=2)


@pytest.fixture
def quiz(at_home):
    """Singers with a clear first, one composer and one decade: only one question."""
    a = singers(**FIVE)
    return at_home([a], heard=heard((2026, 5, 1, 8), *[s["i"] for s in a["s"]]), lost={"2026": 223})


def show(page, words):
    """Go on until the page with these words."""
    page.js("document.querySelector('#year')?.open||HD.openYear(2026);1")
    for _ in range(12):
        if words in page.js(TEXT):
            return
        page.press("ArrowRight")
    raise AssertionError(f"No page says {words}")


def all_pages(page):
    texts = [page.js(TEXT)]
    while page.js("!document.querySelector('#year .onward').hidden"):
        page.press("ArrowRight")
        texts.append(page.js(TEXT))
    return texts


def test_pages(page):
    page.js("HD.openYear(2026);1")
    first = page.js(TEXT)
    assert "54 songs" in first and page.js("[document.querySelector('#year .prior').hidden,document.querySelector('#year h2').textContent]") == [True, "Your 2026"]
    page.press("ArrowRight")
    second = page.js(TEXT)
    assert second != first and page.js("document.querySelector('#year .prior').hidden") is False
    page.press("ArrowLeft")
    assert page.js(TEXT) == first
    page.press("ArrowLeft")
    assert page.js(TEXT) == first
    page.tap("#year .onward")
    assert page.js(TEXT) == second
    page.tap("#year .prior")
    assert page.js(TEXT) == first
    page.tap("#year .page h3")
    assert page.js(TEXT) == second
    texts = all_pages(page)
    page.press("ArrowRight")
    assert page.js(TEXT) == texts[-1] and len(set(texts)) == len(texts) and page.errors == []


def test_wheel(page):
    page.js("HD.openYear(2026);1")
    first = page.js(TEXT)
    turn = "((n,y)=>{for(let i=0;i<n;i++)" + PAGE + ".dispatchEvent(new WheelEvent('wheel',{deltaY:y,bubbles:true,cancelable:true}))})"
    page.js(turn + "(6,40)")
    assert page.text("#year .count") == [page.js("document.querySelector('#year .count').textContent").replace("1 of", "2 of")] and page.js(TEXT) != first
    assert page.text("#year .count")[0].startswith("2 of")
    page.js("new Promise(r=>setTimeout(r,400))")
    page.js(turn + "(3,-40)")
    assert page.js(TEXT) == first


def test_escape(at_home):
    page = at_home(LIBRARY, heard=PLAYED, home=True)
    page.js("document.querySelector('#home .year button').focus();1")
    page.press("Enter")
    assert page.js("document.querySelector('#year').open")
    page.js("HD.refresh('home');1")  # something was played meanwhile
    page.js("new Promise(r=>setTimeout(r,100))")
    page.press("Escape")
    page.wait("!document.querySelector('#year').open")
    page.wait("document.activeElement===document.querySelector('#home .year button')")


def test_quiz(quiz):
    page = quiz
    show(page, "Which singer")
    choices = page.text("#year .choice")
    assert sorted(choices) == ["Anu", *[n for n in sorted(FIVE) if n in choices and n != "Anu"]] and len(choices) == 4
    page.js("[...document.querySelectorAll('#year .choice')].find(b=>b.textContent==='Anu').click();1")
    assert "Right" in page.js(TEXT) and page.text("#year .choice") == []
    assert [x for x in page.text("#year .tally b")] == ["Anu", "Bala", "Chitra", "Devan", "Ela"] and page.text("#year .tally .num") == ["30", "12", "8", "5", "2"]
    page.press("ArrowLeft")
    page.press("ArrowRight")
    assert "Right" in page.js(TEXT) and page.text("#year .choice") == []
    assert "1 of 1" in all_pages(page)[-1]


def test_wrong_answers(page_of_three):
    page = page_of_three
    show(page, "Which composer")
    page.js("[...document.querySelectorAll('#year .choice')].find(b=>b.textContent==='First').click();1")
    show(page, "Which singer")
    page.js("[...document.querySelectorAll('#year .choice')].find(b=>b.textContent!=='Anu').click();1")
    assert "Anu" in page.js("document.querySelector('#year .said').textContent") and "Right" not in page.js("document.querySelector('#year .said').textContent")
    show(page, "Which decade")
    page.js("[...document.querySelectorAll('#year .choice')].find(b=>b.textContent==='1990s').click();1")
    assert "2 of 3" in all_pages(page)[-1]
    page.js("document.querySelector('#year').close();HD.openYear(2026);1")
    assert "0 of 3" in all_pages(page)[-1]


@pytest.fixture
def page_of_three(at_home):
    """Four composers, singers and decades, each with a clear first."""
    names = ["First", "Second", "Third", "Fourth"]
    albums = [album(f"Film {n}", str(1995 + 10 * n), songs=30 - 7 * n, by=name) for n, name in enumerate(names)]
    for a, singer in zip(albums, ["Anu", "Bala", "Chitra", "Devan"]):
        for s in a["s"]:
            s["a"] = [singer]
    return at_home(albums, heard=heard((2026, 5, 1, 8), *[s["i"] for a in albums for s in a["s"]]))


def test_quiz_ties(at_home):
    """The other one with as many songs is right too, so it isn't offered as wrong."""
    a = singers(Anu=15, Bala=15, Chitra=10, Devan=8, Ela=6)
    page = at_home([a], heard=heard((2026, 5, 1, 8), *[s["i"] for s in a["s"]]))
    show(page, "Which singer")
    assert sorted(page.text("#year .choice")) == ["Anu", "Chitra", "Devan", "Ela"]


def test_quiz_few(at_home):
    a = singers(Anu=30, Bala=20, Chitra=5)
    page = at_home([a], heard=heard((2026, 5, 1, 8), *[s["i"] for s in a["s"]]))
    show(page, "Anu")
    assert page.text("#year .choice") == [] and page.text("#year .tally b") == ["Anu", "Bala", "Chitra"]
    assert " of " not in all_pages(page)[-1]


def test_choices_stay(quiz):
    show(quiz, "Which singer")
    before = quiz.text("#year .choice")
    quiz.reload()
    clock(quiz, datetime(2026, 12, 25))
    show(quiz, "Which singer")
    assert quiz.text("#year .choice") == before


def test_words(quiz):
    quiz.js("HD.openYear(2026);1")
    texts = all_pages(quiz)
    assert not any(w in t for t in texts for w in ("plays", "times", "undefined", "NaN", "null"))
    assert "223 songs you played before Oli are not in this library" in texts[-1]
    quiz.js("INFO.lost={2026:1};HD.openYear(2026);1")
    assert "1 song you played before Oli is not in this library" in all_pages(quiz)[-1]
    quiz.js("INFO.lost={};HD.openYear(2026);1")
    assert "before Oli" not in all_pages(quiz)[-1]


def test_most_played_page(page):
    first = at(2026, 7, 1, 8)
    page.js(f"HD.store.change('log',()=>HD.songs.slice(0,20).flatMap((s,i)=>[...Array(i?2:3)].map((_,n)=>[{first}+i*1e4+n*1e6,s.i,200])));HD.openYear(2026);1")
    assert sum("3 times" in t for t in all_pages(page)) == 1


def test_answers_with_charts(page):
    page.js("HD.openYear(2026);1")
    texts = all_pages(page)
    assert any("1 June" in t and "29 songs" in t for t in texts) and any("Roja" in t and "10 of its 10 songs" in t for t in texts)
    page.js("document.querySelector('#year').close();1")
    show(page, "1 June")
    assert page.js("document.querySelectorAll('#year .hour').length") == 12
    assert page.js("[...document.querySelectorAll('#year td')].map(e=>e.textContent)") == ["January", "10 songs", "March", "15 songs", "June", "29 songs"]


def test_play_my_year(page):
    page.js("HD.audio.play=()=>Promise.resolve();document.querySelector('#shuf').click();1")
    assert page.js("HD.state.shuffle") == "songs"
    show(page, "Play my year")
    page.js("[...document.querySelectorAll('#year .page button')].find(b=>b.textContent==='Play my year').click();1")
    assert page.js("HD.state.queue.map(s=>s.i).join()===HD.year(2026).list.map(s=>s.i).join()")
    assert page.js("[HD.state.shuffle,HD.state.pos,document.querySelector('#year').open]") == ["", 0, False]


def test_another_year(at_home):
    page = at_home(LIBRARY, heard={**heard((2025, 5, 1, 8), *ids("Raja", *range(1, 31)), *ids("Kushi", *range(1, 21))), **heard((2026, 5, 1, 8), *ids("Roja", 1))})
    assert page.js("HD.store.change('log',()=>HD.songs.slice(0,55).map(s=>[%d,s.i,200]));HD.years()" % at(2026, 6, 1, 8)) == [2026, 2025]
    page.js("HD.openYear(2026);1")
    page.press("ArrowRight")
    page.set("#year .years", "2025")
    assert "50 songs" in page.js(TEXT) and page.text("#year h2") == ["Your 2025"] and page.text("#year .count")[0].startswith("1 of")


def test_card(at_home):
    page = at_home(LIBRARY, heard=PLAYED, home=True)
    card = "document.querySelector('#home .year')?.textContent??null"
    assert "Your 2026" in page.js(card) and "54 songs so far" in page.js(card)
    for now, words in [(datetime(2027, 1, 15), "54 songs"), (datetime(2027, 3, 1), "Look back at your 2026")]:
        clock(page, now)
        page.js("HD.refresh('home');1")
        page.wait(f"({card}).includes({words!r})")
        assert "so far" not in page.js(card)
    assert page.js("document.querySelector('#home .year h3')") is None
    page.click("#home .year button")
    assert page.js("document.querySelector('#year').open") and page.text("#year h2") == ["Your 2026"]


def test_card_does_not_work_out_the_year(at_home):
    """Home is painted at every start, and the whole year took a third of a second there."""
    page = at_home(LIBRARY, heard=PLAYED, home=True)
    page.js("window.asked=0;const real=HD.year;HD.year=y=>{asked++;return real(y)};HD.refresh('home');1")
    assert "54 songs so far" in page.text("#home .year")[0] and page.js("asked") == 0


def test_no_year_to_show(at_home):
    page = at_home(LIBRARY, heard=heard((2026, 5, 1, 8), *ids("Raja", *range(1, 30))), home=True)
    assert page.js("document.querySelector('#home .year')") is None


@pytest.mark.parametrize("less", [True, False])
def test_less_motion(page, less):
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce" if less else "no-preference"}])
    page.js("HD.openYear(2026);1")
    page.press("ArrowRight")
    assert page.js("getComputedStyle(document.querySelector('#year .page>*')).animationName") == ("none" if less else "turn")


def test_label_does_not_cover_the_bar(page):
    show(page, "Month by month")
    assert page.js("document.querySelector('#year .tip').getBoundingClientRect().bottom<=Math.min(...[...document.querySelectorAll('#year .hour i')].map(b=>b.getBoundingClientRect().top))")


def test_count_stays_in_place(page):
    page.js("HD.openYear(2026);1")
    left = "Math.round(document.querySelector('#year .count').getBoundingClientRect().left)"
    places = [page.js(left)]
    while page.js("!document.querySelector('#year .onward').hidden"):
        page.press("ArrowRight")
        places.append(page.js(left))
    assert max(places) - min(places) <= 1


def test_back_is_not_an_album_from_last_night(at_home):
    page = at_home(LIBRARY, heard=heard((2027, 2, 20, 21), *ids("Raja", *range(1, 30)), *ids("Kushi", *range(1, 21)), *ids("Roja", *range(1, 11))), now=datetime(2027, 2, 21, 9))
    assert page.js("HD.year(2027).songs") == 59 and page.js("HD.year(2027).back?.t??null") is None
    clock(page, datetime(2027, 4, 30))
    assert page.js("HD.year(2027).back.t") == "Raja"


def test_keys_work_after_a_click_on_next(page):
    page.js("HD.openYear(2026);1")
    page.tap("#year .onward")
    page.press("ArrowRight")
    assert page.text("#year .count")[0].startswith("3 of")
    page.tap("#year .prior")
    page.press("ArrowLeft")
    assert page.text("#year .count")[0].startswith("1 of")


def test_what_the_months_rest_on(page, at_home):
    note = "Of the time before Oli, only the last play of each song is known"
    page.js("HD.openYear(2026);1")
    assert sum(note in t for t in all_pages(page)) == 2
    other = at_home(LIBRARY)
    other.js(f"HD.store.change('log',()=>HD.songs.map(s=>[{at(2026, 6, 1, 8)},s.i,200]));HD.openYear(2026);1")
    assert not any(note in t for t in all_pages(other))
