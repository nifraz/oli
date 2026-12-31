"""Names that are one person, joined in the check-up without a change to the files."""
import json

import pytest

from homes import at_home  # noqa: F401

NAMES = ["K. S. Chithra"] * 6 + ["Chitra", "S. Janaki", "S. Janaki", "S. Janaki", "Vani Jairam", "Vani Jairam", "Vani Jayaram", "Jiiva", "Jiiva", "Jiiva", "Siva", "Shankar"] + ["Mano"] * 3
PAIRS = "HD.sameNames().map(([p, q]) => p.name + ' > ' + q.name)"
PEOPLE = "[...document.querySelectorAll('#names .ln')].map(l => l.querySelector('b').textContent)"


@pytest.fixture
def page(at_home):
    songs = [{"i": f"s{n}", "f": f"{n}.flac", "t": f"Song {n}", "a": [name], "c": ["Deva"], "n": n, "d": 200} for n, name in enumerate(NAMES)]
    return at_home([{"p": "Tamil/Film (1990)", "t": "Film", "y": "1990", "by": ["Deva"], "s": songs}])


def button(page, name, words):
    page.js(f"[...document.querySelectorAll('#names .ln')].find(l => l.querySelector('b').textContent === {json.dumps(name)}).querySelectorAll('button').forEach(b => b.textContent === {json.dumps(words)} && b.click())")


def test_suggestions(page):
    """Two spellings and a name without its initials. Siva and Jiiva only sound the same here, and Mano is just somebody else."""
    assert sorted(page.js(PAIRS)) == ["Chitra > K. S. Chithra", "Vani Jayaram > Vani Jairam"]


def test_join_and_take_apart(page):
    page.js("HD.checkUp(); [...document.querySelectorAll('#check .ln')].find(l => l.textContent.includes('two ways')).querySelector('button').click()")
    assert sorted(page.js(PEOPLE)) == ["Chitra", "Vani Jayaram"]
    button(page, "Chitra", "Same")
    page.js("HD.setPick('a', 'k s chithra'); 1")
    assert page.js("HD.view.length") == 7 and page.js(PAIRS) == ["Vani Jayaram > Vani Jairam"]
    assert page.js("HD.songs.find(s => s.i === 's6').a[0]") == "Chitra"  # the song says what its file says
    assert "Joined by you" in page.text("#names h3")
    button(page, "Chitra", "Take apart")
    assert page.js("HD.view.length") == 6 and page.errors == []


def test_not_the_same_stays(page):
    page.js("HD.openNames()")
    button(page, "Vani Jayaram", "Not the same")
    assert page.js(PAIRS) == ["Chitra > K. S. Chithra"]
    page.reload()
    assert page.js(PAIRS) == ["Chitra > K. S. Chithra"]


def test_a_filter_that_is_on_goes_along(page):
    page.js("HD.setPick('a', 'Chitra'.toLowerCase()); 1")
    assert page.js("HD.view.length") == 1
    page.js("HD.openNames()")
    button(page, "Chitra", "Same")
    assert page.js("HD.view.length") == 7


def test_the_words_find_both(page):
    page.js("HD.openNames()")
    button(page, "Vani Jayaram", "Same")
    page.js("document.querySelector('#names').close(); 1")
    page.set("#q", "jairam")
    page.wait("HD.view.length === 3")


def test_export_has_them(page):
    page.js("HD.openNames()")
    button(page, "Chitra", "Same")
    data = page.js("HD.exportData()")
    assert data["names"] == {"chitra": {"to": "k s chithra", "n": "Chitra", "t": "K. S. Chithra"}}
    page.js("HD.store.put('names', {}); 1")
    page.js(f"HD.importData({json.dumps(data)}, 'merge')")
    assert page.js("HD.store.get('names').chitra.to") == "k s chithra"
    assert "damaged" in page.js(f"HD.importData({json.dumps({**data, 'names': {'x': 5}})}, 'merge')")
