"""What makes things easier to find: the best match, suggestions under the search box, settings by their words, and panels that have nothing to show yet."""
import pytest

from homes import ago, album, at_home, ids  # noqa: F401

AASAI = "HD.albums.find(a => a.t === 'Aasai')"
HINTS = "[...document.querySelectorAll('#hints .cut')].map(e => e.textContent.split(' · ')[0])"
QUEUE = "HD.state.queue.map(s => s.t)"
FOUND = "[...document.querySelectorAll('#set .pg section:not([hidden]) :is(.ln,label.c)')].filter(e => e.checkVisibility()).map(e => (e.querySelector('span') || e).textContent)"


@pytest.fixture
def page(library, open_page):
    p = open_page(library, 1440, 900)
    p.js("HD.audio.muted = true; for (const a of HD.players) a.play = () => Promise.resolve(); 1")
    return p


def write(page, text):
    page.press("k", ctrl=True)
    page.set("#pal input", text)


def search(page, text):
    page.js("document.querySelector('#q').focus()")
    page.js(f"(() => {{ const q = document.querySelector('#q'); q.value = {text!r}; q.dispatchEvent(new Event('input', {{bubbles: true}})) }})()")


# ---- the best match
@pytest.mark.parametrize("words, kind, name", [("deva", "person", "Deva"), ("aasai", "album", "Aasai"), ("meena", "song", "Meenamma"), ("rahman", "person", "A. R. Rahman"), ("alai payu", "album", "Alai Payuthey")])
def test_best_match(page, words, kind, name):
    assert page.js(f"(t => [t.kind, t.x.name || t.x.t])(HD.lookUp({words!r}).top)") == [kind, name]


@pytest.mark.parametrize("words", ["d", "eenamma", "zzqq", ""])
def test_no_best_match(page, words):
    assert page.js(f"HD.lookUp({words!r}).top ?? null") is None


def test_best_match_plays_at_once(page):
    write(page, "aasai")
    assert page.text("#pal .top_ .play_") == ["Play"] and page.text("#pal h3").count("Albums") == 0  # it is not there twice
    page.tap("#pal .play_")
    assert page.js(QUEUE) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and not page.js("document.querySelector('#pal').open")
    write(page, "rahman")
    page.press("Enter", ctrl=True)
    assert page.js("HD.state.queue.length > 0 && HD.state.queue.every(s => s.c.includes('A. R. Rahman'))")
    write(page, "rahman")
    page.press("Enter")
    assert page.text("#person h2") == ["A. R. Rahman"] and page.errors == []


def test_a_song_on_top_plays_with_its_album(page):
    write(page, "meenamma")
    top = "document.querySelector('#pal .top_')"
    assert page.js(f"{top}.querySelector('.cut').textContent").startswith("Meenamma") and page.js(f"!{top}.querySelector('.play_')")
    page.press("Enter")
    assert page.js("HD.state.queue[HD.state.pos].t") == "Meenamma"


# ---- under the search box
def test_suggestions_while_typing(page):
    search(page, "deva")
    page.wait("!!document.querySelector('#hints')")
    assert page.js(HINTS)[0] == "Deva" and page.js(HINTS)[-1] == "Find or do anything"
    assert page.js("HD.view.length") == 3  # the list is filtered as before
    page.press("Enter")
    assert page.js("!document.querySelector('#hints')") and page.js("HD.view.length") == 3 and page.js("document.querySelector('#q').value") == "deva"


def test_suggestions_with_the_keyboard(page):
    search(page, "aasai")
    page.wait("!!document.querySelector('#hints')")
    page.press("ArrowDown")
    assert page.js("document.activeElement.classList.contains('top_')")
    page.press("ArrowUp")
    assert page.js("document.activeElement.id") == "q"
    page.press("ArrowDown")
    page.press("Enter", ctrl=True)
    assert page.js(QUEUE) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("!document.querySelector('#hints')")
    search(page, "meena")
    page.wait("!!document.querySelector('#hints')")
    page.press("Escape")
    assert page.js("!document.querySelector('#hints')") and page.js("document.querySelector('#q').value") == "meena" and page.errors == []


def test_suggestions_go_when_something_else_is_clicked(page):
    search(page, "meena")
    page.wait("!!document.querySelector('#hints')")
    page.tap(".pane[data-k=songs] .tr")
    assert page.js("!document.querySelector('#hints')")
    page.js("HD.setWords('deva'); new Promise(r => setTimeout(r, 250))")
    assert page.js("!document.querySelector('#hints')")  # only for what is typed


def test_suggestions_on_a_phone(page):
    page.phone(390, 844)
    page.reload()
    search(page, "deva")
    page.wait("!!document.querySelector('#hints')")
    left, right, low = page.js("(r => [r.left, r.right, r.bottom])(document.querySelector('#hints').getBoundingClientRect())")
    assert left >= 0 and right <= 390 and low <= 844 and page.js("[...document.querySelectorAll('#hints button')].every(b => b.offsetHeight >= 44)")


# ---- settings
def test_find_a_setting(page):
    page.js("HD.settings('data')")
    page.set("#setfind", "corners")
    assert page.js(FOUND) == ["Corners"] and page.text(".inpart_") == ["Look"] and page.text("#sett") == ["Settings with “corners”"]
    page.set("#setfind", "backup")  # a word that is not on the page
    assert page.js(FOUND)[0].startswith("Your data")
    page.set("#setfind", "zzqq")
    assert page.js(FOUND) == [] and len(page.text(".nofind")) == 1
    page.set("#setfind", "")
    assert page.text("#sett") == ["Your data"] and page.js("!document.querySelector('.unfound, .inpart_, .nofind') && ![...document.querySelectorAll('#set details')].some(d => d.open)")
    page.set("#setfind", "corners")
    page.click("#set nav button")
    assert page.js("document.querySelector('#setfind').value") == "" and page.text("#sett") == ["Look"] and page.errors == []


def test_escape_empties_the_field_first(page):
    page.js("HD.settings('look'); document.querySelector('#setfind').focus()")
    page.set("#setfind", "cover")
    page.press("Escape")
    assert page.js("document.querySelector('#setfind').value === '' && !document.querySelector('#set').hidden")
    page.press("Escape")
    assert page.js("document.querySelector('#set').hidden")


def test_folded_settings_open_when_they_are_pointed_at(page):
    page.js("HD.settings('look')")
    assert not page.js("document.querySelector('#corners').checkVisibility()")
    page.js("document.querySelector('#set .more_ summary').click()")
    assert page.js("document.querySelector('#corners').checkVisibility()")


def test_words_about_a_setting_have_room(page):
    for part in ("library", "sound", "data", "app"):
        page.js(f"HD.settings('{part}')")
        narrow = page.js("[...document.querySelectorAll('#set .ln>span .m')].filter(e => e.checkVisibility() && e.parentElement.offsetWidth < 200).map(e => e.textContent)")
        assert narrow == [], part
    assert page.js("(s => s.scrollWidth <= s.clientWidth)(document.querySelector('#set .pg'))")


# ---- menus
def test_arrow_of_a_submenu(page):
    page.tap(".pane[data-k=songs] .tr", button="right")
    wide, pad, edge = page.js("(e => { const s = getComputedStyle(e); return [e.getBoundingClientRect().width, s.paddingLeft, s.borderLeftWidth] })([...document.querySelectorAll('#menu button')].find(b => b.sub).lastChild)")
    assert wide <= 18 and pad == edge == "0px"  # it looked like an empty box


# ---- home
def test_home_has_the_week_beside_the_start(at_home):
    page = at_home([album("A", "1990"), *[album(f"N{n}", "2001") for n in range(12)]], home=True, films=[])
    page.size(1400, 900)
    a = ids("A", 1)[0]
    page.js(f"HD.store.change('log', () => [[{ago(0)}, {a!r}, 1800], [{ago(2)}, {a!r}, 900]], []); HD.refresh('home'); 1")
    page.wait("!!document.querySelector('#home.halves [data-r=week]')")
    jump, start, week = page.js("['continue', 'start', 'week'].map(k => (r => [r.left, r.top])(document.querySelector(`#home [data-r=${k}]`).getBoundingClientRect()))")
    assert jump[0] < start[0] == week[0] and abs(jump[1] - start[1]) < 2 and start[1] < week[1]  # covers at the left, and both beside them
    page.js("document.querySelector('#home [data-r=continue]').hidden = true; HD.store.change('log', l => l.map(x => [x[0], 'gone', x[2]]), []); HD.refresh('home'); 1")
    start, week = page.js("['start', 'week'].map(k => (r => [r.left, r.top])(document.querySelector(`#home [data-r=${k}]`).getBoundingClientRect()))")
    assert start[0] < week[0] and abs(start[1] - week[1]) < 2  # without them the two stand side by side


def test_home_says_its_name_once(library, open_page):
    page = open_page(library, 1440, 900, home=True)
    assert page.js("document.querySelector('.pane[data-k=home] h2').getBoundingClientRect().width") <= 1  # still there for a screen reader
    page.tap(".pane[data-k=home]>header .more")
    assert "Look of this panel…" in page.menu()


# ---- playlists on a phone
def test_own_playlists_first_on_a_phone(page):
    heads = "[...document.querySelectorAll('.pane[data-k=lists] .lh')].map(e => e.textContent)"
    page.js(f"HD.addToList('Rain', {AASAI}.s); HD.ui.show('lists')")
    assert page.js(heads)[0] == "Smart lists"
    page.phone(390, 844)
    page.reload()
    page.js("HD.ui.show('lists')")
    page.wait(f"{heads}[0] === 'Playlists' && {heads}.includes('Smart lists')")


# ---- panels that wait for the sound tools, and songs without lyrics
def test_sound_tools_are_asked_for_once(page):
    seen = "[...document.querySelectorAll('.pane .none .go')].filter(e => e.checkVisibility()).length"
    for tab in ("Now playing", "Sound"):
        page.tab(tab)
        assert page.js(seen) == 1, tab
    assert page.js("document.querySelector('.pane[data-k=spectrum]').offsetWidth") <= 342  # the queue has the room
    page.tab("Now playing")
    assert page.js("document.querySelector('.pane[data-k=spectrum]').offsetHeight") <= 110
    assert page.js("(q => q.offsetHeight / document.querySelector('#ws').offsetHeight)(document.querySelector('.pane[data-k=lyrics]'))") > .75


def test_panels_have_their_room_with_the_sound_tools(page):
    page.tab("Sound")
    wide = "document.querySelector('.pane[data-k=spectrum]').offsetWidth"
    before = page.js(wide)
    page.connect()
    page.wait(f"{wide} > {before} + 200 && !document.querySelector('.asks_, .waits_')")
    page.tab("Now playing")
    assert page.js("document.querySelector('.pane[data-k=spectrum]').offsetHeight") > 200 and page.errors == []


def test_songs_like_it_where_lyrics_are_missing(at_home):
    page = at_home([album("A", "1990"), album("B", "1991"), album("C", "1992")], films=[])
    page.js(f"for (const a of HD.players) a.play = () => Promise.resolve(); HD.play(HD.songs, 0); HD.ui.show('lyrics'); 1")
    page.wait("!!document.querySelector('#lyr .alike_ button')")
    names = page.text("#lyr .alike_ b")
    now = page.js("HD.state.queue[HD.state.pos].t")
    assert 1 <= len(names) <= 5 and now not in names
    page.click("#lyr .alike_ button")
    assert page.js("HD.state.queue[HD.state.pos + 1].t") == names[0] and page.errors == []
