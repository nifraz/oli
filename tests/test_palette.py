"""Ctrl+K: find or do anything by typing."""
import pytest

OPEN = "document.querySelector('#pal').open"
ROWS = "#pal .res button"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("HD.audio.muted = true")
    return p


def write(page, text):
    if not page.js(OPEN):
        page.press("k", ctrl=True)
    page.set("#pal input", text)


def found(page):
    return page.js(f"[...document.querySelectorAll('{ROWS} .cut')].map(e => e.textContent.split(' · ')[0])")


def queue(page):
    return page.js("HD.state.queue.map(s => s.t)")


def test_open_and_close(page):
    page.press("k", ctrl=True)
    assert page.js(OPEN) and page.js("document.activeElement.closest('#pal') !== null") and "Play or pause" in found(page)
    page.press("n")
    assert page.js("document.querySelector('#pal input').value") == "n"  # the keys of the player rest
    page.press("k", ctrl=True)
    assert not page.js(OPEN)
    page.tap("#ck")
    assert page.js(OPEN)
    page.press("Escape")
    assert not page.js(OPEN) and page.errors == []


def test_play_a_song(page):
    write(page, "meena")
    assert found(page)[0] == "Meenamma" and page.text("#pal h3")[0] == "Best match"
    page.press("Enter")
    page.wait("HD.audio.currentTime > 0")
    assert queue(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("HD.state.pos") == 1 and not page.js(OPEN)


def test_play_next_with_shift(page):
    page.js("HD.play(HD.albums.find(a => a.t === 'Alai Payuthey').s, 0); HD.audio.pause()")
    write(page, "pulv")
    page.press("Enter", shift=True)
    assert queue(page)[:2] == ["Snehithane", "Pulveli"]


def test_people_albums_and_accents(page):
    write(page, "rahman")
    assert page.js("[...document.querySelectorAll('#pal h3')].map(h => h.textContent)") == ["Best match", "Songs", "Albums", "In the lists"]
    n = 0
    assert found(page).count("A. R. Rahman") == 1 and found(page)[0] == "A. R. Rahman"
    page.tap(ROWS, n)
    assert page.text("#person h2") == ["A. R. Rahman"]
    page.press("Escape")
    write(page, "rahman")
    page.tap(ROWS, n, shift=True)
    assert page.js("[...HD.query.pick.c]") == ["a r rahman"]
    write(page, "emile")
    assert found(page)[0] == "Émile’s Tune"
    write(page, "alai payu")
    n = found(page).index("Alai Payuthey")
    page.tap(ROWS, n)
    assert page.js("HD.view.length") == 3


def test_words_begin_words(page):
    write(page, "eenamma")
    assert found(page) == ["Show every song with “eenamma”"]


def test_do_something(page):
    write(page, "corners")
    assert found(page)[0] == "Settings: look"
    page.press("Enter")
    assert page.text("#sett") == ["Look"] and page.js("!document.querySelector('#set').hidden")
    write(page, "tab albums")
    page.press("Enter")
    assert page.text("#tabs [aria-selected=true]") == ["Albums"]
    write(page, "sleep 30")
    assert found(page)[0] == "Stop in 30 minutes"


def test_every_command_works(page):
    page.js("HD.play(HD.songs, 2); HD.audio.pause(); window.open = () => {}; HD.save = () => {}; Element.prototype.requestFullscreen = async () => {}")
    n = page.js("HD.lookUp('').acts.length")
    assert n == 12
    names = page.js("(() => { const all = new Map(); for (const c of 'abcdefghijklmnopqrstuvwxyz') for (const d of HD.lookUp(c).acts) all.set(d[1], 1); return [...all.keys()] })()")
    assert len(names) > 25
    for name in names:
        if name in ("Mini player", "Export your data"):
            continue
        page.js(f"(() => {{ const d = HD.lookUp({name!r}).acts.find(d => d[1] === {name!r}); d?.[3]() }})()")
        page.js("for (const d of document.querySelectorAll('dialog[open]')) d.close(); document.querySelector('#set').hidden = true; document.querySelector('#menu')?.remove(); HD.audio.pause()")
        assert page.errors == [], name


def test_show_in_the_lists(page):
    write(page, "chithra")
    page.press("ArrowUp")
    page.press("Enter")
    assert page.js("document.querySelector('#q').value") == "chithra" and page.js("HD.view.length") == 2


def test_arrows(page):
    write(page, "a")
    at = f"[...document.querySelectorAll('{ROWS}')].findIndex(b => b.getAttribute('aria-selected') === 'true')"
    assert page.js(at) == 0
    page.press("ArrowDown")
    page.press("ArrowDown")
    assert page.js(at) == 2 and page.js(f"document.querySelectorAll('{ROWS}[aria-selected=true]').length") == 1


def test_chip_in_the_search_field(page):
    seen = "document.querySelector('#ck').offsetWidth > 0"
    assert page.js(seen)
    page.set("#q", "a")
    assert not page.js(seen)
    page.set("#q", "")
    page.size(700, 700)
    assert not page.js(seen)


def test_not_over_another_window(page):
    page.press("?")
    page.press("k", ctrl=True)
    assert not page.js(OPEN)


def test_without_a_library(tmp_path, open_page):
    from build_player import page_text
    (tmp_path / "Player.html").write_text(page_text(), "utf-8")
    page = open_page(tmp_path / "Player.html")
    page.press("k", ctrl=True)
    assert not page.js(OPEN) and page.errors == []
