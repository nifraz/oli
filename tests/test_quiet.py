"""Listening without counting: what plays leaves no trace, and it ends with the page."""
import pytest

KEPT = "JSON.stringify(['plays', 'log', 'skips', 'brainzwait'].map(k => HD.store.get(k)))"
MARK = "!!document.querySelector('#bar > .quiet_')"


@pytest.fixture
def page(library, open_page):
    page = open_page(library)
    page.js("HD.enough = () => .3; HD.logs.ready.then(() => 1)")
    return page


def beyond(page, seconds=.6):
    """Somewhat later in the song."""
    page.wait(f"HD.audio.currentTime > {seconds}")


def test_nothing_is_counted(page):
    page.js("HD.store.put('brainz', {token: 't', user: 'x', refused: true}); 1")
    before = page.js(KEPT)
    page.js("HD.setQuiet(true)")
    assert page.js(MARK) and page.js("document.querySelector('#quiet').checked")
    page.js("HD.audio.loop = true; HD.play(HD.songs, 0)")
    beyond(page)
    page.js("HD.step(1)")
    beyond(page, .15)
    page.js("HD.enough = () => 99; HD.step(1)")
    page.wait("HD.audio.currentTime > 0")
    assert page.js(KEPT) == before


def test_without_it_the_same_is_counted(page):
    page.js("HD.audio.loop = true; HD.play(HD.songs, 0)")
    page.wait("HD.store.get('log')?.length === 1 && Object.keys(HD.store.get('plays')).length === 1")
    assert not page.js(MARK)


def test_a_song_that_began_under_it_never_counts(page):
    page.js("HD.enough = () => .5; HD.setQuiet(true); HD.audio.loop = true; HD.play(HD.songs, 0)")
    beyond(page, .1)
    page.click("#bar > .quiet_")
    assert not page.js(MARK) and page.js("HD.quiet") is False
    beyond(page, .8)
    assert page.js("HD.store.get('log')") is None
    page.js("HD.play(HD.songs, 1)")
    page.wait("HD.store.get('log')?.length === 1")
    assert page.js("HD.store.get('log')[0][1] === HD.songs[1].i")


def test_one_that_counted_stays(page):
    page.js("HD.audio.loop = true; HD.play(HD.songs, 0)")
    page.wait("HD.store.get('log')?.length === 1")
    page.js("HD.setQuiet(true); HD.step(1)")
    beyond(page, .5)
    assert page.js("HD.store.get('log').length") == 1


def test_hearts_still_work_and_it_ends_with_the_page(page):
    page.js("HD.setQuiet(true); HD.favourite(HD.songs[0]); 1")
    assert page.js("HD.store.get('fav').length") == 1
    page.reload()
    assert page.js("HD.quiet") is False and not page.js(MARK) and not page.js("document.querySelector('#quiet').checked")


def test_by_typing(page):
    assert "Listen without counting" in page.js("HD.lookUp('guest').acts.map(a => a[1])")
    page.js("HD.setQuiet(true)")
    assert "Count what plays again" in page.js("HD.lookUp('counting plays').acts.concat(HD.lookUp('count what').acts).map(a => a[1])")


def test_on_a_phone(page):
    page.phone()
    page.reload()
    page.js("HD.setQuiet(true); HD.audio.loop = true; HD.play(HD.songs, 0)")
    page.js("document.querySelector('#now').click()")
    page.wait("document.querySelector('#msheet').open")
    assert page.text("#msheet .quiet_") == ["Not counted"]
    page.click("#msheet .quiet_")
    assert page.text("#msheet .quiet_") == [] and not page.js(MARK) and page.js("document.querySelector('#msheet').open")


@pytest.mark.parametrize("place", ["bottom", "top"])
def test_the_mark_covers_nothing_that_is_pressed(page, place):
    page.js("HD.setQuiet(true); HD.play(HD.songs, 0)")
    for style in ["two", "row", "centre", "wide", "slim", "island"]:
        page.js(f"HD.barStyle('{style}'); HD.store.change('settings', s => ({{...s, bar: {{...s.bar, place: '{place}'}}}}), {{}}); HD.relook(); new Promise(r => setTimeout(r, 60))")
        on = page.js("""(() => { const box = e => e.getBoundingClientRect(), q = box(document.querySelector('#bar > .quiet_')), b = box(document.querySelector('#bar'));
            return [q.left >= b.left && q.top >= b.top && q.bottom <= b.bottom, [...document.querySelectorAll('#bar button, #bar input')].filter(e => !e.matches('.quiet_') && e.offsetWidth).filter(e => { const r = box(e);
                return r.left < q.right && r.right > q.left && r.top < q.bottom && r.bottom > q.top }).map(e => e.id || e.className)] })()""")
        assert on == [True, []], style
