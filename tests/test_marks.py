"""Bookmarks in songs, and notes about them."""
import json

import pytest

from homes import album, at_home, ids  # noqa: F401
from test_queues import prepare

SONG = "Tamil/Alai#1"
SAVED = f"HD.store.get('marks',{{}})['{SONG}']"


@pytest.fixture
def page(at_home):
    p = prepare(at_home([album("Alai", songs=5), album("Bairavi", songs=5)]))
    # the details go to this song with the next picture that the browser draws. Later that would take them from the song a test asks for
    p.js("film('Alai');new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
    return p


def typed(page, text):
    page.wait("document.querySelector('#dlg').open")
    page.js(f"document.querySelector('#dlg input').value={json.dumps(text)};document.querySelector('#dlg .go').click()")
    page.wait("!document.querySelector('#dlg').open")


def test_key_and_note(page):
    page.js("at(83.4);1")
    page.key("t")
    assert page.js(SAVED) == [[83.4, ""]] and page.js("said.at(-1)") == "Bookmarked at 1:23." and page.text("#msg button") == ["Add a note"]
    page.click("#msg button")
    typed(page, "The flute comes in")
    page.wait(f"{SAVED}[0][1]")
    assert page.js(SAVED) == [[83.4, "The flute comes in"]]


def test_ticks_on_the_bar(page):
    page.js("HD.mark(HD.songs[0],150,'late');HD.mark(HD.songs[0],50,'early');HD.mark(HD.songs[1],10);1")
    assert page.js("[...document.querySelectorAll('#ticks button')].map(b=>[b.tip,parseFloat(b.style.left)])") == [["0:50 early", 25], ["2:30 late", 75]]
    page.click("#ticks button", 1)
    assert page.js("HD.audio.currentTime") == 150
    page.js("HD.step(1);1")
    assert len(page.text("#ticks button")) == 1


def test_details(page):
    page.js("HD.mark(HD.songs[0],50,'early');HD.mark(HD.songs[0],150);HD.ui.show('details');HD.about(HD.songs[0]);1")
    assert page.text("#det .mk .go_") == ["0:50", "2:30"] and "early" in page.text("#det .mk")[0]
    page.click("#det .mk .ed", 1)
    typed(page, "the end")
    page.wait(f"{SAVED}[1][1]")
    page.click("#det .mk .rm")
    assert page.js(SAVED) == [[150, "the end"]]
    page.click("#msg button")
    assert page.js(SAVED) == [[50, "early"], [150, "the end"]]
    page.click("#det .note_")
    typed(page, "Sung at the wedding")
    page.wait("document.querySelector('#det').textContent.includes('Sung at the wedding')")
    assert page.js(SAVED)[0] == [None, "Sung at the wedding"] and len(page.text("#ticks button")) == 2


def test_from_another_song(page):
    page.js("HD.mark(HD.songs[7],50);HD.ui.show('details');HD.about(HD.songs[7]);1")
    page.click("#det .mk .go_")
    assert page.js("[HD.state.queue[HD.state.pos].t,HD.audio.currentTime]") == ["Bairavi 3", 50]


def test_smart_list(page):
    page.js("HD.setSource({kind:'smart',name:'With bookmarks or notes'});1")
    assert "Press T" in page.text(".pane[data-k=songs] .none")[0]
    page.js("HD.mark(HD.songs[3],50);HD.mark(HD.songs[1],50);1")
    assert page.js("HD.view.map(r=>r.s.t)") == ["Alai 2", "Alai 4"]


def test_menu(page):
    page.js("at(12);1")
    page.tap(".pane[data-k=songs] .tr", button="right")
    page.choose("Bookmark this moment")
    assert page.js(SAVED) == [[12, ""]]
    page.tap(".pane[data-k=songs] .tr", 2, button="right")
    assert "Bookmark this moment" not in page.menu()


def test_twice_at_one_place(page):
    page.js("at(12);1")
    page.key("t")
    page.js("at(12.6);1")
    page.key("t")
    assert len(page.js(SAVED)) == 1


def test_export_and_import(page):
    page.js("HD.mark(HD.songs[0],50,'mine');1")
    data = page.js("HD.exportData()")
    assert data["marks"] == {SONG: [[50, "mine"]]}
    more = {**data, "marks": {SONG: [[50, "theirs"], [70, "new"]], "x": [[None, "n"]]}}
    page.js(f"HD.importData({json.dumps(more)},'merge');1")
    assert page.js("HD.store.get('marks')") == {SONG: [[50, "mine"], [70, "new"]], "x": [[None, "n"]]}
    assert "damaged" in page.js(f"HD.importData({json.dumps({**data, 'marks': {'a': [[1]]}})},'merge')")
