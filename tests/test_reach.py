"""Oli by the keyboard, for a screen reader, and in a window that is enlarged until it is very low."""
import pytest


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def stops(page, first, n=12):
    """What the Tab key comes to, as the panel and the kind of thing."""
    page.js(f"document.querySelector({first!r}).focus(); 1")
    out = []
    for _ in range(n):
        page.press("Tab")
        out.append(page.js("(e => [e.closest('.pane')?.dataset.k || e.closest('[id]')?.id || '', e.className])(document.activeElement)"))
    return out


def test_the_songs_are_one_stop(page):
    page.tab("Library")
    seen = stops(page, ".pane[data-k=songs] .columns", 14)
    inside = [c for k, c in seen if k == "songs"]
    assert sum(c.startswith("vs") for c in inside) == 1 and not any("hrt" in c or "rowm" in c for c in inside)
    page.js("document.querySelector('.pane[data-k=songs] .vs').focus(); 1")
    page.press("ArrowDown")
    page.press("ArrowDown")
    at = page.js("(s => { const r = document.getElementById(s.getAttribute('aria-activedescendant')); return [r.getAttribute('role'), r.getAttribute('aria-selected'), r.at] })(document.querySelector('.pane[data-k=songs] .vs'))")
    assert at == ["row", "true", 1] and page.errors == []


def to_the_albums(page):
    """from the size of the covers past the buttons of the heading"""
    page.js("document.querySelector('.pane[data-k=albums] input[type=range]').focus(); 1")
    for _ in range(5):
        page.press("Tab")
        if page.js("document.activeElement.classList.contains('al')"):
            return page.js("document.activeElement.at")


def test_the_albums_are_one_stop(page):
    page.tab("Albums")
    assert to_the_albums(page) == 0
    page.press("ArrowRight")
    assert page.js("document.activeElement.at") == 1
    page.press("Tab")
    assert not page.js("document.activeElement.classList.contains('al')")
    assert to_the_albums(page) == 1 and page.errors == []  # where it was


def test_the_roles(page):
    page.tab("Library")
    assert page.js("[...document.querySelectorAll('[role=tablist] > *')].every(e => e.getAttribute('role') === 'tab')")
    assert page.js("document.querySelectorAll('h1').length") == 1
    grid = "document.querySelector('.pane[data-k=songs] .vs')"
    assert page.js(f"[{grid}.getAttribute('role'), +{grid}.getAttribute('aria-rowcount'), {grid}.firstChild.getAttribute('role')]") == ["grid", 8, "rowgroup"]
    assert page.js("[...document.querySelectorAll('.tr')].every(r => r.getAttribute('role') === 'row' && [...r.children].every(c => c.matches('.cov') || c.getAttribute('role') === 'gridcell'))")


@pytest.mark.parametrize("size, least", [((683, 384), 200), ((342, 256), 90)])
def test_a_low_window_keeps_room_for_the_songs(page, size, least):
    """A laptop at 200% and at 400%: one line at the top, a slim player bar, and the songs between them."""
    page.tab("Library")
    page.js("HD.play(HD.songs, 0); 1")
    page.size(*size)
    page.wait(f"document.querySelector('.pane[data-k=songs] .vs')?.clientHeight >= {least}")
    assert page.js("document.querySelector('#top').offsetHeight") <= 50 and page.js("document.querySelector('#bar').offsetHeight") <= 60
    assert page.js("document.documentElement.scrollWidth <= innerWidth")
    page.size(1400, 850)
    page.wait("document.querySelector('#bar').offsetHeight > 80")
    assert page.errors == []


def test_a_narrow_panel_of_albums(page):
    page.tab("Albums")
    page.size(330, 700)
    page.js("HD.ui.show('albums'); 1")
    page.wait("document.querySelector('.pane[data-k=albums]').clientWidth < 340")
    assert not page.js("document.querySelector('.pane[data-k=albums] input[type=range]').checkVisibility()")
    assert page.js("(e => e.scrollWidth <= e.clientWidth)(document.querySelector('.pane[data-k=albums] .info'))")
    page.click(".pane[data-k=albums] .more")
    assert "Cover size" in page.menu() and page.errors == []
