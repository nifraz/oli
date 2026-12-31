"""One cover for all versions of an album, and one line for all versions of a song."""
import pytest

from homes import album, at_home  # noqa: F401

COVERS = "[...document.querySelectorAll('.pane[data-k=albums] .al')].map(b => b.album.p)"
MARKS = "[...document.querySelectorAll('.pane[data-k=albums] .vers_')].map(b => b.textContent)"


def same(folder, songs, quality="16-44.1"):
    a = album("Roja", "1992", songs=songs, folder=folder)
    return {**a, "q": quality}


@pytest.fixture
def page(at_home):
    other = {**album("Roja", "1992", songs=3, folder="Tamil/Roja (Disc 2)"), "q": "16-44.1"}
    for n, s in enumerate(other["s"]):
        s["t"] = ["Dawn", "Harvest", "Lullaby"][n]
    p = at_home([same("Tamil/Roja A", 5), same("Tamil/Roja B", 5, "24-96"), same("Tamil/Roja C", 2), other, album("Aasai", "1995")])
    p.tab("Albums")
    return p


def test_one_cover(page):
    """The one with most songs, then the one with most detail. A second disc has other songs, so it is no version."""
    assert sorted(page.js(COVERS)) == ["Tamil/Aasai", "Tamil/Roja (Disc 2)", "Tamil/Roja B"]
    assert page.js(MARKS) == ["3 versions"]
    page.js("HD.query && 1; document.querySelector('.vers_').closest('.al').dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, clientX: 200, clientY: 200})); 1")
    assert any("Versions of this album" in t for t in page.text("#menu button"))


def test_all_covers(page):
    page.js("HD.store.change('settings', s => ({...s, panels: {style: 'snug', aone: false}}), {}); 1")
    page.reload()
    page.tab("Albums")
    assert len(page.js(COVERS)) == 5 and page.js(MARKS) == []


def test_the_one_that_was_picked(page):
    page.js("HD.only('al', 'Tamil/Roja C'); 1")
    page.tab("Albums")
    assert sorted(page.js(COVERS)) == ["Tamil/Aasai", "Tamil/Roja (Disc 2)", "Tamil/Roja C"]


def test_one_line_for_a_song(at_home):
    page = at_home([same("Tamil/Roja A", 3), same("Tamil/Roja B", 3, "24-96"), album("Aasai", "1995", songs=2)])
    assert page.js("HD.view.length") == 8  # as ever, until it is chosen
    page.js("HD.store.change('settings', s => ({...s, panels: {style: 'snug', sone: true}}), {}); 1")
    page.reload()
    assert page.js("HD.view.length") == 5
    assert page.js("HD.view.filter(r => r.s.al.t === 'Roja').every(r => r.s.al.p === 'Tamil/Roja B')") and page.errors == []
