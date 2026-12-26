"""Back and forward, the last searches, a cover in large, songs dragged to other panels, rows that glide, and small reactions."""
import pytest

from test_bar import AASAI

MOVING = "document.getAnimations().filter(a => a.constructor === Animation && a.effect.target)"
NOW = "[HD.query.words, HD.query.source.kind, Object.entries(HD.query.pick).map(([k, x]) => [k, ...x].join()).join(), document.querySelector('#tabs [aria-selected=true]').textContent]"


@pytest.fixture
def page(library, open_page):
    p = open_page(library, 1622, 900)
    p.js("HD.audio.muted = true; 1")
    return p


def less(page):
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])


def go(page, way):
    page.js(f"new Promise(r => {{ addEventListener('popstate', () => setTimeout(r, 30), {{once: true}}); history.{way}() }})")


# ---- back and forward
def test_back_and_forward(page):
    start = page.js(NOW)
    page.js("HD.only('al', HD.albums.find(a => a.t === 'Aasai').p); 1")
    album = page.js(NOW)
    page.tab("Now playing")
    page.js("HD.setWords('meena'); 1")
    words = page.js(NOW)
    assert album[2].startswith("al,") and words[0] == "meena"
    go(page, "back")
    assert page.js(NOW)[3] == "Now playing" and page.js(NOW)[0] == ""
    go(page, "back")
    assert page.js(NOW) == album and page.js("HD.view.every(r => r.s.al.t === 'Aasai')")
    go(page, "back")
    assert page.js(NOW) == start and page.js("HD.view.length === HD.songs.length")
    go(page, "forward")
    assert page.js(NOW) == album and page.errors == []


def test_typing_is_one_step(page):
    n = page.js("history.length")
    for t in ("m", "me", "mee", "meena"):
        page.set("#q", t)
        page.js("new Promise(r => setTimeout(r, 20))")
    assert page.js("history.length") == n + 1
    go(page, "back")
    assert page.js("[HD.query.words, document.querySelector('#q').value]") == ["", ""]


def test_a_click_that_changes_two_things_is_one_step(page):
    page.tab("Now playing")
    n = page.js("history.length")
    page.js("HD.setWords(''); 1")
    assert page.js("history.length") == n  # nothing is different
    page.js("HD.setSource({kind: 'smart', name: 'Favourites'}); 1")
    assert page.js("history.length") == n + 1 and page.js(NOW)[3] != "Now playing"
    go(page, "back")
    assert page.js(NOW)[1] == "library" and page.js(NOW)[3] == "Now playing"


def test_back_to_where_it_was_scrolled(library, open_page):
    page = open_page(library, 1100, 420)
    sc = "document.querySelector('.pane[data-k=songs] .vs')"
    page.js(f"{sc}.scrollTop = 90; new Promise(r => setTimeout(r, 60))")
    was = page.js(f"{sc}.scrollTop")
    page.js("HD.only('al', HD.albums.find(a => a.t === 'Aasai').p); new Promise(r => setTimeout(r, 60))")
    go(page, "back")
    assert was > 20 and page.js(f"{sc}.scrollTop") == was


def test_back_to_a_playlist_that_is_gone(page):
    page.js("HD.addToList('Mine', HD.songs.slice(0, 2)); HD.setSource({kind: 'list', name: 'Mine'}); 1")
    page.js("HD.setSource({kind: 'library'}); HD.store.put('lists', []); 1")
    go(page, "back")
    assert page.js(NOW)[1] == "library" and page.js("HD.view.length === HD.songs.length") and page.errors == []


def test_back_closes_a_window(page):
    page.js("HD.setWords('meena'); 1")
    page.js("new Promise(r => setTimeout(r, 30))")
    page.click("#app")
    go(page, "back")
    assert page.js("!document.querySelector('dialog[open]')") and page.js("HD.query.words") == ""


# ---- the last searches
def test_last_searches(page):
    page.js("document.querySelector('#q').focus(); 1")
    assert page.js("!document.querySelector('#recent')")  # there are none yet
    for t in ("mee", "meena", "aasai"):
        page.js("document.querySelector('#q').focus(); 1")
        page.set("#q", t)
    page.js("HD.only('al', HD.albums.find(a => a.t === 'Aasai').p); document.querySelector('#q').blur(); 1")
    page.js("new Promise(r => setTimeout(r, 30))")
    page.tap("#q")
    assert page.text("#recent button span:last-child") == ["aasai", "meena", "Aasai · 1995", "Forget these"]
    page.press("ArrowDown")
    page.press("ArrowDown")
    assert page.js("document.activeElement.textContent") == "meena"
    page.press("Enter")
    assert page.js("[HD.query.words, !!document.querySelector('#recent')]") == ["meena", False]
    page.set("#q", "")
    page.tap("#q")
    page.press("Escape")
    assert page.js("!document.querySelector('#recent')")
    page.js("document.querySelector('#q').blur(); 1")
    page.tap("#q")
    page.tap("#recent button.m")
    assert page.js("HD.store.get('recent')") == {} and page.errors == []


@pytest.mark.parametrize("junk", ["7", "null", '{"q":7,"al":[1,null]}', '["x"]'])
def test_damaged_searches(page, junk):
    page.js(f"localStorage.setItem('hdplayer:recent', '{junk}'); document.querySelector('#q').focus(); 1")
    assert page.js("!document.querySelector('#recent')") and page.errors == []
    page.set("#q", "meena")
    page.js("document.querySelector('#q').blur(); 1")
    assert page.js("HD.store.get('recent').q") == ["meena"]


def test_a_search_without_a_result_is_not_kept(page):
    page.js("document.querySelector('#q').focus(); 1")
    page.set("#q", "zzqqxx")
    assert page.js("HD.store.get('recent', null)") is None


# ---- a cover in large
@pytest.mark.parametrize("calm", [True, False])
def test_cover_in_large(page, calm):
    if calm:
        less(page)
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    page.wait("!!document.querySelector('#now .cov.opens')")
    for close in (lambda: page.press("Escape"), lambda: page.tap("#bigcover img")):
        page.tap("#now .cov")
        assert page.js("document.querySelector('#bigcover').open") and page.text("#bigcover b") == ["Aasai"]
        page.wait("document.querySelector('#bigcover img').naturalWidth > 0")
        page.wait(f"{MOVING}.length === 0")
        w, h, right, bottom = page.js("(r => [r.width, r.height, r.right, r.bottom])(document.querySelector('#bigcover img').getBoundingClientRect())")
        assert w == h > 500 and right < 1622 and bottom < 900
        close()
        page.wait("!document.querySelector('#bigcover').open")
        assert page.js(f"{MOVING}.length") == 0
    page.js("document.querySelector('#now .cov').focus(); 1")
    page.press("Enter")
    assert page.js("document.querySelector('#bigcover').open") and page.errors == []


def test_cover_of_details(page):
    page.js(f"HD.about({AASAI}[0]); 1")
    page.wait("!!document.querySelector('#det .big.opens')")
    page.tap("#det .big")
    assert page.js("document.querySelector('#bigcover').open")


# ---- songs dragged to other panels
def drag(page, source, i, target, k=0, y=.5):
    page.drag(source, i, target, k, y=y)
    page.js("new Promise(r => setTimeout(r, 40))")


def test_songs_to_playing(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    queue = "HD.state.queue.map(s => s.t)"
    before = page.js(queue)
    title = page.js("HD.view.find(r => r.s.al.t !== 'Aasai').s.t")
    n = page.js("[...document.querySelectorAll('.pane[data-k=songs] .tr')].findIndex(e => e.song.al.t !== 'Aasai')")
    drag(page, ".pane[data-k=songs] .tr", n, ".pane[data-k=queue] .qi", 1, y=.2)
    assert page.js(queue) == [before[0], title, *before[1:]]
    page.click("#msg button")
    assert page.js(queue) == before and page.js("HD.state.pos") == 0
    assert page.js("!document.querySelector('#held') && !document.body.classList.contains('moving') && !document.querySelector('.into, .over, .under')")
    # before the song that plays: it goes on
    drag(page, ".pane[data-k=songs] .tr", n, ".pane[data-k=queue] .qi", 0, y=.2)
    assert page.js("[HD.state.pos, HD.state.queue[HD.state.pos].t]") == [1, before[0]]
    drag(page, ".pane[data-k=songs] .tr", n, "#bq")
    assert page.js(queue)[-1] == title and page.errors == []


def test_several_songs_and_a_click(page):
    rows = ".pane[data-k=songs] .tr"
    page.tap(rows, 0)
    page.tap(rows, 2, shift=True)
    assert page.js("HD.selected().length") == 3
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    n = page.js("HD.state.queue.length")
    drag(page, rows, 1, "#bq")
    assert page.js("HD.state.queue.length") == n + 3 and page.js("HD.selected().length") == 3
    page.tap(rows, 1)
    assert page.js("HD.selected().length") == 1  # a click without a drag still picks the one


def test_an_album_to_a_playlist(page):
    page.js("HD.addToList('Mine', []); HD.ui.show('albums'); HD.ui.show('lists'); new Promise(r => setTimeout(r, 200))")
    at = page.js("[...document.querySelectorAll('.li')].findIndex(e => e.o?.name === 'Mine')")
    page.js(f"document.querySelectorAll('.li')[{at}].scrollIntoView({{block: 'center'}}); new Promise(r => setTimeout(r, 60))")
    tile = page.js("[...document.querySelectorAll('.pane[data-k=albums] .al')].findIndex(e => e.album.t === 'Aasai')")
    drag(page, ".pane[data-k=albums] .al", tile, ".li", at)
    assert page.js(f"HD.store.get('lists', [])[0].songs.length === {AASAI}.length") and page.js("Object.keys(HD.query.pick).length") == 0  # and that was no click
    page.click("#msg button")
    assert page.js("HD.store.get('lists', [])[0].songs.length") == 0
    page.tap(".pane[data-k=albums] .al", tile)
    assert page.js("Object.keys(HD.query.pick)") == ["al"] and page.errors == []


def test_let_go_elsewhere_does_nothing(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    before = page.js("HD.state.queue.length")
    drag(page, ".pane[data-k=songs] .tr", 0, "#top")
    x, y = page.at(".pane[data-k=songs] .tr", 0)
    page._mouse("mousePressed", x, y, button="left", clickCount=1)
    a, b = page.at(".pane[data-k=queue] .qi", 0)
    page._mouse("mouseMoved", a, b, button="left", buttons=1)
    assert page.text("#held")[0].endswith("to Playing")
    page.press("Escape")
    page._mouse("mouseReleased", a, b, button="left", clickCount=1)
    assert page.js("HD.state.queue.length") == before and page.js("!document.querySelector('#held')")


# ---- rows glide, and small reactions
def test_rows_glide(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    page.wait(f"{MOVING}.length === 0")
    rows = f"{MOVING}.filter(a => a.effect.target.matches('.qi')).length"
    page.js("HD.refresh('queue'); 1")
    assert page.js(rows) == 0  # nothing has another place
    assert page.js(f"HD.move(1, 2); {rows}") == 2
    page.wait(f"{MOVING}.length === 0")
    less(page)
    page.js("HD.move(1, 2); 1")
    assert page.js(rows) == 0


def test_hearts_and_stars(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause(); 1")
    page.wait(f"{MOVING}.length === 0")
    inside = f"{MOVING}.filter(a => a.effect.target.closest('#marks')).length"
    heart = "document.querySelector('#marks .hrt').click()"
    assert page.js(f"{heart}; {inside}") == 1
    page.wait(f"{MOVING}.length === 0")
    assert page.js(f"{heart}; {inside}") == 0  # only when it is switched on
    assert page.js(f"document.querySelectorAll('#marks .st button')[2].click(); {inside}") == 3 and page.errors == []


# ---- the sign in About
@pytest.mark.parametrize("calm", [True, False])
def test_the_sign_moves(page, calm):
    if calm:
        less(page)
    page.click("#app")
    parts = f"[...new Set({MOVING}.filter(a => a.effect.target.closest('.badge')).map(a => a.effect.target.closest('g').classList[0]))].sort()"
    for button, moved in ((".two button:nth-child(1)", ["waves"]), (".two button:nth-child(2)", ["sun"]), (".badge", ["sun", "waves"])):
        assert page.js(f"document.querySelector('{button}').click(); {parts}") == ([] if calm else moved), button
        page.wait(f"{MOVING}.length === 0")
    assert page.js("document.querySelectorAll('.badge .waves path').length") == 2 and page.errors == []
