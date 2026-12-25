"""The calendar in Statistics."""
from datetime import datetime

import pytest

from browser import made_up

ALBUMS = [{"p": "Tamil/A (1990)", "t": "A", "y": "1990", "by": ["Deva"],
           "s": [{"i": f"s{k}", "f": f"{k}.flac", "t": f"Song {k}", "a": ["Mano"], "c": ["Deva"], "n": k, "d": 200} for k in range(8)]}]
CELL = ".cal [data-day='{}']"


def at(*when):
    return int(datetime(*when).timestamp())


@pytest.fixture
def page(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "lib", ALBUMS))
    p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}HD.now=()=>new Date(2026,5,30,12);1")
    log = [[at(2026, 3, 2, 9, 5), "s1", 200], [at(2026, 3, 2, 9, 1), "s2", 200], [at(2026, 3, 3, 8), "s3", 200], *[[at(2024, 12, 31, 9 + n), f"s{n % 8}", 200] for n in range(13)]]
    p.js(f"HD.store.change('log', () => {log!r}.sort((p, q) => p[0] - q[0])); HD.ui.show('stats'); 1")
    p.wait("!!document.querySelector('.diary')")
    return p


def test_days(page):
    assert page.text(".yr b") == ["2026", "2024"] and page.text(".diary header .m")[0] == "3 days with music"
    assert page.js("[...document.querySelectorAll('.cal button')].map(c => [c.dataset.day, c.dataset.s])") == [["2026-03-02", "1"], ["2026-03-03", "1"], ["2024-12-31", "4"]]
    assert page.js(f"document.querySelector(\"{CELL.format('2026-03-02')}\").getAttribute('aria-label')") == "2 March 2026: 2 songs"
    assert page.js(f"document.querySelector(\"{CELL.format('2026-03-02')}\").style.gridArea").startswith("1 /")  # a Monday
    assert page.js("document.querySelectorAll('.yr')[0].querySelectorAll('.cal > *').length") == 181  # up to today


def test_songs_of_a_day(page):
    assert page.text(".dayof h3") == ["Tuesday, 3 March 2026"]
    page.js(f"document.querySelector(\"{CELL.format('2026-03-02')}\").click()")
    assert page.text(".dayof h3") == ["Monday, 2 March 2026"] and page.text(".dayof .q b") == ["Song 2", "Song 1"] and page.text(".dayof .num") == ["09:01", "09:05"]
    page.click(".dayof .q", 1)
    assert page.js("HD.state.queue.map(s => s.t)") == ["Song 2", "Song 1"] and page.js("HD.state.pos") == 1


def test_keys(page):
    page.js(f"document.querySelector(\"{CELL.format('2026-03-03')}\").focus()")
    page.press("ArrowLeft")
    assert page.js("document.activeElement.dataset.day") == "2026-03-02" and page.text(".dayof h3") == ["Monday, 2 March 2026"]
    page.press("ArrowLeft")
    page.press("ArrowLeft")
    assert page.js("document.activeElement.dataset.day") == "2024-12-31"
    assert page.js("document.querySelectorAll('.cal [tabindex=\"0\"]').length") == 1 and page.errors == []
