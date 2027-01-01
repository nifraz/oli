"""The mix of the day on Home: what is in it, why, and that it stays the same all day."""
import json

import pytest

from homes import NOW, ago, album, at_home, clock, ids, pretend  # noqa: F401

MIX = "HD.dailyMix().map(x => [x.s.i, x.why])"


@pytest.fixture
def page(at_home):  # noqa: F811
    albums = [album(f"Old {n}", "1995", 4, "Deva") for n in range(6)] + [album(f"Liked {n}", "2001", 4, "Deva") for n in range(5)] + \
        [album(f"New {n}", "2005", 4, "Deva") for n in range(5)] + [album(f"Strange {n}", "2005", 4, "Nobody") for n in range(3)]
    heard = {i: [ago(200)] for n in range(6) for i in ids(f"Old {n}", 1, 2, 3, 4)}
    fav = [i for n in range(5) for i in ids(f"Liked {n}", 1, 2)]
    return pretend(at_home(albums, heard=heard, fav=fav, rate={ids("Liked 0", 3)[0]: 5, ids("New 0", 1)[0]: 1}, home=True))


def test_what_is_in_it(page):
    mix = page.js(MIX)
    kinds = {"old": [i for i, _ in mix if "/Old" in i], "liked": [i for i, _ in mix if "/Liked" in i], "new": [i for i, _ in mix if "/New" in i]}
    assert len(mix) == 30 and len({i for i, _ in mix}) == 30
    assert len(kinds["old"]) >= 10 and len(kinds["liked"]) >= 8 and len(kinds["new"]) >= 8 and not any("Strange" in i for i, _ in mix)
    assert ids("New 0", 1)[0] not in kinds["new"]  # one star is enough to leave it out
    assert {w for i, w in mix if "/Old" in i} == {"Last heard in Jun 2026"} and {w for i, w in mix if "/New" in i} == {"New to you: Deva"}
    assert {w for i, w in mix if "/Liked" in i} <= {"You like it", "You gave it five stars"} and len({w for _, w in mix}) >= 3
    albums = [i.split("#")[0] for i, _ in mix]
    assert max(albums.count(a) for a in albums) == 2 and sum(a == b for a, b in zip(albums, albums[1:])) <= 1


def test_the_same_all_day_and_another_tomorrow(page):
    mix = page.js(MIX)
    page.js(f"HD.store.change('fav', l => [...l, {json.dumps(ids('Strange 0', 1)[0])}]); HD.store.change('plays', p => ({{...p, x: [1, 5]}}), {{}}); 1")
    clock(page, NOW.replace(hour=23))
    assert page.js(MIX) == mix and list(page.js("HD.store.get('daily')")) == ["2026-12-24"]
    clock(page, NOW.replace(day=25))
    assert page.js(MIX) != mix and list(page.js("HD.store.get('daily')")) == ["2026-12-25"]  # only today's is kept


def test_what_another_device_made_counts(page):
    """The mix is saved with the profile, so the one that is there already is taken."""
    made = [[i, "Made elsewhere"] for n in range(5) for i in ids(f"New {n}", 2, 3, 4)]
    page.js(f"HD.store.change('daily', () => ({{'2026-12-24': {json.dumps(made)}}})); 1")
    assert page.js(MIX) == made
    gone = [[f"gone{n}", "x"] for n in range(20)]
    page.js(f"HD.store.change('daily', () => ({{'2026-12-24': {json.dumps(gone)}}})); 1")
    assert len(page.js(MIX)) == 30  # from a library that is no more


def test_its_row_on_home(page):
    row = "#home [data-r=mix]"
    assert page.text(row + " h3") == ["Your mix for Thursday"] and page.js(f"document.querySelectorAll('{row} .al').length") >= 6
    mix = page.js(MIX)
    assert page.text(row + " .al .m")[:3] == [w for _, w in mix[:3]]
    page.click(row + " .go_mix")
    assert page.js("HD.state.queue.map(s => s.i)") == [i for i, _ in mix] and page.js("HD.reasons()") == [w for _, w in mix]
    page.click(row + " .al", 2)
    assert page.js("HD.state.queue.map(s => s.i)") == [i for i, _ in mix[2:]]
    page.click(row + " .others")
    page.wait("document.querySelector('#dlg').open")
    page.js("document.querySelector('#dlg input').value = 'Thursday'; document.querySelector('#dlg .row button').click(); 1")
    page.wait("HD.store.get('lists', []).length")
    assert page.js("HD.store.get('lists')[0].songs.length") == 30 and page.errors == []


def test_not_without_something_to_go_by(at_home):  # noqa: F811
    page = at_home([album(f"Film {n}") for n in range(10)], fav=ids("Film 1", 1, 2), home=True)
    assert page.js(MIX) == [] and page.js("document.querySelector('#home [data-r=mix]')") is None and page.js("HD.store.get('daily')") is None


def test_it_is_not_yours_enough_to_count(page):
    """A browser that has nothing but a mix is still an empty one."""
    page.js(MIX)
    page.js("for (const k of ['fav', 'plays', 'log', 'rate']) HD.store.change(k, () => k === 'fav' || k === 'log' ? [] : {}); 1")
    assert page.js("!!HD.store.get('daily') && HD.empty()")
