"""The page about one person, and the story of an album."""
import json

import pytest

from browser import made_up

DIALOG = "#person"


def song(n, title, singer, year_=None, **more):
    return {"i": f"s{n}", "f": f"{n}.flac", "t": title, "a": [singer] if isinstance(singer, str) else singer, "c": ["Ilaiyaraaja"], "n": n, "d": 200, **more}


ALBUMS = [
    {"p": "Tamil/Raja (1986) - ACD", "t": "Raja", "y": "1986", "by": ["Ilaiyaraaja"], "s": [song(1, "One", ["S. Janaki", "Mano"], l=["Vaali"]), song(2, "Two", "S. Janaki"), song(3, "Three", "Mano")]},
    {"p": "Tamil/Raja (1986) - WEB", "t": "Raja", "y": "1986", "by": ["Ilaiyaraaja"], "s": [song(4, "One", ["S. Janaki", "Mano"])]},
    {"p": "Tamil/Later (1990)", "t": "Later", "y": "1990", "by": ["Ilaiyaraaja"], "s": [song(5, "Five", "S. Janaki"), song(6, "Six", "Chorus")]},
    {"p": "Tamil/Other (1992)", "t": "Other", "y": "1992", "by": ["Deva"], "s": [song(7, "Seven", "Mano", c=["Deva"])]}]
FILM = {"v": 1, "songs": {"s1": [9, 1], "s5": [10, 1]}, "films": {"9": {"t": "Raja", "y": 1986, "d": ["P. Vasu"], "w": 1}, "10": {"t": "Later", "y": 1990, "d": ["P. Vasu"]}}}
STORY = {"9": ["Raja (1986 film)", [[1, "", "Raja is a <b>film</b>.\nIt ran long."], [2, "Plot", "He wins."], [3, "Music", "Songs."]]]}


@pytest.fixture
def page(open_page, tmp_path):
    html = made_up(tmp_path / "lib", ALBUMS)
    (html.parent / "_Player/info.js").write_text("window.INFO=" + json.dumps(FILM), "utf-8")
    (html.parent / "_Player/story.js").write_text("window.STORY=" + json.dumps(STORY), "utf-8")
    p = open_page(html)
    p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}window.said=[];const old_=HD.say;HD.say=(t,u)=>{said.push(t);old_(t,u)};1")
    return p


def open_(page, name):
    page.js(f"HD.openPerson(HD.fold({json.dumps(name)}).trim()); 1")


def tiles(page):
    return page.js("Object.fromEntries([...document.querySelectorAll('#person dl > div')].map(d => [d.children[0].textContent, d.children[1].textContent]))")


def test_a_composer(page):
    open_(page, "Ilaiyaraaja")
    assert page.text("#person h2") == ["Ilaiyaraaja"] and page.text("#person .page > p")[0] == "Composer of 6 songs"
    assert tiles(page) == {"Albums": "2", "Of music": "20 min", "Songs you played": "0", "Never played": "6"}
    assert page.js("[...document.querySelectorAll('#person .top')].map(t => [t.querySelector('h3').textContent, ...[...t.querySelectorAll('.cut')].map(e => e.textContent)])") == [
        ["Sung most by", "S. Janaki", "Mano"], ["Lyrics most by", "Vaali"]]
    assert page.js("[...document.querySelectorAll('#person .hour')].map(b => [b.getAttribute('aria-label'), b.disabled])") == [
        ["1986: 4 songs", False], ["1987: 0 songs", True], ["1988: 0 songs", True], ["1989: 0 songs", True], ["1990: 2 songs", False]]


def test_albums_you_know_least_come_first(page):
    names = "[...document.querySelectorAll('#person .al')].map(e => e.querySelector('.t').textContent)"
    open_(page, "Ilaiyaraaja")
    assert page.js(names) == ["Raja", "Later"]  # each film once, the bigger one first
    page.js("HD.store.change('plays', () => ({s2: [1, 1700000000]})); HD.openPerson('ilaiyaraaja'); 1")
    assert page.js(names) == ["Later", "Raja"] and tiles(page)["Songs you played"] == "1"


def test_one_year(page):
    open_(page, "Ilaiyaraaja")
    page.tap("#person .hour", 4)
    assert tiles(page)["Albums"] == "1" and page.js("document.activeElement.dataset.n") == "y4"
    page.js("[...document.querySelectorAll('#person .row .btn')].find(b => b.textContent === 'Play').click()")
    assert not page.js("document.querySelector('#person').open") and page.js("HD.state.queue.map(s => s.t)") == ["Five", "Six"]


def test_the_highest_year_has_its_label_over_it(page):
    """The chart is made before the window opens."""
    open_(page, "ilaiyaraaja")
    page.wait("""(() => {const t = document.querySelector('#person .tip').getBoundingClientRect(), b = document.querySelector('#person .hour').getBoundingClientRect();
        return t.width > 0 && Math.abs(t.x + t.width / 2 - b.x - b.width / 2) < 2})()""")


def test_from_one_person_to_another(page):
    open_(page, "Ilaiyaraaja")
    assert page.js("document.querySelector('#person .prior').hidden")
    page.js("[...document.querySelectorAll('#person .tally')].find(b => b.textContent.startsWith('Mano')).click()")
    assert page.text("#person h2") == ["Mano"] and page.text("#person .page > p")[0] == "Singer of 4 songs"
    page.click("#person .prior")
    assert page.text("#person h2") == ["Ilaiyaraaja"] and page.js("document.querySelector('#person .prior').hidden")


def test_a_director_and_nobody(page):
    open_(page, "P. Vasu")
    assert page.text("#person .page > p")[0].startswith("Director of")
    page.js("document.querySelector('#person').close()")
    open_(page, "Nobody")
    assert page.js("said.at(-1)") == "Nothing by this person is in the library now." and not page.js("document.querySelector('#person').open")


def test_beside_the_filter(page):
    page.js("HD.setOnly('c', 'deva')")
    page.click(".chip.who_")
    assert page.text("#person h2") == ["Deva"]
    page.js("[...document.querySelectorAll('#person .row .btn')].find(b => b.textContent === 'Show the songs').click()")
    assert page.js("HD.view.map(r => r.s.t)") == ["Seven"] and page.errors == []


def test_story(page):
    page.js("HD.about(HD.byId.get('s1')); 1")
    page.click("#det .story_")
    page.wait("!!document.querySelector('#story h3')")
    assert page.text("#story h2") == ["Raja"] and page.text("#story .page p") == ["Raja is a <b>film</b>.", "It ran long.", "He wins.", "Songs."]
    assert page.text("#story h3") == ["Plot"] and page.text("#story h4") == ["Music"]
    assert page.text("#story footer") == ["From the Wikipedia article “Raja (1986 film)”, CC BY-SA 4.0, as text only."]
    assert page.js("document.querySelector('#story footer a').href") == "https://en.wikipedia.org/wiki/Raja_(1986_film)"


def test_no_story(page):
    page.js("HD.about(HD.byId.get('s5')); 1")
    assert page.text("#det .story_") == []


def test_story_file_missing(page):
    (page.html.parent / "_Player/story.js").unlink()
    page.reload()
    page.js("HD.openStory(HD.byId.get('s1')); 1")
    page.wait("document.querySelector('#story .page').textContent.includes('missing')")
