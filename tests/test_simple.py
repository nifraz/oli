"""Fewer buttons, and larger ones on a large screen."""
import pytest

SHOWN = "[...document.querySelectorAll('#end .ic')].filter(b => b.offsetWidth).map(b => b.id)"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def test_simple_and_back(page):
    page.js("HD.barStyle('wide'); 1")
    before = page.js(SHOWN)
    page.js("HD.setSimple(true); 1")
    assert page.js(SHOWN) == ["bl", "bq"] and page.js("getComputedStyle(document.querySelector('#bq'), '::after').content") == '"Playing"'
    assert not page.js("document.querySelector('.pane[data-k=songs] .grow').offsetWidth")
    page.reload()
    assert page.js(SHOWN) == ["bl", "bq"]
    page.js("HD.setSimple(false); 1")
    assert page.js(SHOWN) == before and page.js("HD.store.get('settings').bar.style") == "wide" and page.errors == []


def test_simple_from_ctrl_k(page):
    page.press("k", ctrl=True)
    page.set("#pal input", "simple")
    page.press("Enter")
    assert page.js("document.body.classList.contains('simple')")


def test_a_large_screen(library, open_page):
    page = open_page(library, width=2560)
    assert page.text("#larger button") == ["Larger", "No"]
    small = page.js("[getComputedStyle(document.body).fontSize, document.querySelector('.tr').offsetHeight]")
    page.js("document.querySelector('#larger button').click(); 1")
    large = page.js("[getComputedStyle(document.body).fontSize, document.querySelector('.tr').offsetHeight]")
    assert float(large[0][:-2]) > float(small[0][:-2]) and large[1] > small[1]
    page.js("document.querySelector('#msg button').click(); 1")
    assert page.js("[getComputedStyle(document.body).fontSize, document.querySelector('.tr').offsetHeight]") == small
    page.reload()
    assert page.text("#larger button") == []  # asked once


def test_others_are_not_asked(page):
    assert page.text("#larger button") == []
