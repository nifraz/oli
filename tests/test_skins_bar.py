"""The player bar in every skin: other letters and gaps, and still nothing lies over anything."""
import pytest

from test_bar import AASAI, STYLES, WRONG, page, resize  # noqa: F401
from test_skins import OTHERS


@pytest.mark.parametrize("name", OTHERS)
def test_nothing_overlaps_in_the_bar(page, name):
    page.js(f"HD.skin('{name}'); const [a, b] = {AASAI}; a.t = 'A long title that goes on '.repeat(6); a.a = Array(9).fill('One Long Name'); b.t = 'Hi'; b.a = ['A']; b.c = []; b.al.y = ''; 1")
    for style in STYLES:
        page.js(f"HD.barStyle('{style}')")
        for wide in (1622, 1200, 940, 700, 400):
            resize(page, wide)
            places = []
            for i in range(2):
                page.js(f"HD.play({AASAI}, {i}); HD.audio.pause()")
                assert page.js(WRONG) == [], (style, wide)
                places.append(page.js("['pp', 'line', 't1', 'marks', 'end'].map(i => { const r = document.getElementById(i).getBoundingClientRect(); return [r.left, r.top, r.width] })"))
            assert places[0] == places[1], (style, wide)
            assert page.js("document.documentElement.scrollWidth <= innerWidth && document.querySelector('#bar').getBoundingClientRect().bottom <= innerHeight + .5"), (style, wide)
    assert page.errors == []
