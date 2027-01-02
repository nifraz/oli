"""The menus of the right mouse button."""
import pytest

ROW = ".pane[data-k=songs] .tr"
AASAI = "HD.albums.find(a => a.t === 'Aasai')"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey')"
FOCUS = "(document.activeElement.getAttribute('aria-label') || document.activeElement.textContent)"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js(f"HD.only('al', {AASAI}.p); HD.audio.muted = true")
    return p


def queue(page):
    return page.js("HD.state.queue.map(s => s.t)")


def titles(page):
    return page.js("HD.view.map(r => r.s.t)")


def filter_row(page, name):
    return page.js(f"[...document.querySelectorAll('.pane[data-k=filter] .fr')].findIndex(r => r.querySelector('button').textContent === '{name}')")


def test_song_menu_is_short(page):
    page.tap(ROW, 0, button="right")
    assert page.text("#menu .strip span") == ["Play", "Play next", "Queue"]
    assert page.text("#menu > button > .cut") == ["Add to a playlist", "Start a mix", "Journey from here…", "Hand over to a DJ…", "Don’t suggest this song", "Go to", "File and folder", "Change this menu…"]
    assert page.js("document.querySelector('#menu').offsetHeight") < 400


def test_stars_and_heart_leave_the_menu_open(page):
    page.tap(ROW, 0)
    page.tap(ROW, 1, shift=True)
    page.tap(ROW, 1, button="right")
    rated = "HD.view.map(r => HD.store.get('rate', {})[r.s.i] || 0)"
    page.tap("#menu .starsr button", 3)
    assert page.js(rated) == [4, 4, 0] and page.text("#menu .starsr button")[:5] == ["★", "★", "★", "★", "☆"]
    page.choose("Add to favourites")
    assert len(page.js("HD.store.get('fav')")) == 2 and page.js("document.querySelector('#menu .hrt').getAttribute('aria-pressed')") == "true"
    page.tap("#menu .starsr button", 3)  # the star it has
    assert page.js(rated) == [0, 0, 0]
    page.tap("#menu .starsr button", 1)
    page.choose("Clear rating")
    assert page.js(rated) == [0, 0, 0] and page.js("!!document.querySelector('#menu')")


def test_keys(page):
    page.tap(ROW, 0, button="right")
    seen = [page.js(FOCUS)]
    for key in ("ArrowRight", "ArrowRight", "ArrowDown", "ArrowDown", "ArrowRight"):
        page.press(key)
        seen.append(page.js(FOCUS))
    assert seen[:3] == ["Play", "Play next", "Add to the queue"] and seen[4:] == ["Add to a playlist", "New playlist…"]
    page.press("ArrowLeft")
    assert page.js(FOCUS) == "Add to a playlist" and page.js("document.querySelector('#submenu')") is None
    page.press("ArrowUp")
    page.press("ArrowUp")
    page.press("ArrowUp")
    assert page.js(FOCUS) == "Change this menu…"
    page.press("Escape")
    assert page.js("document.querySelector('#menu')") is None


def test_submenu_opens_under_the_pointer(page):
    page.tap(ROW, 0, button="right")
    n = page.text("#menu button").index("Go to")
    page._mouse("mouseMoved", *page.at("#menu button", n))
    page.wait("!!document.querySelector('#submenu')")
    assert page.text("#submenu button") == ["Album: Aasai", "Composer: Deva", "Singer: Unnikrishnan"]
    page._mouse("mouseMoved", *page.at("#submenu button", 1))
    page.js("new Promise(r => setTimeout(r, 400))")
    page.tap("#submenu button", 1)
    assert page.js("[...HD.query.pick.c]") == ["deva"] and page.js("document.querySelector('#menu, #submenu')") is None


@pytest.mark.parametrize("width,height", [(1400, 850), (520, 640), (360, 560)])
def test_menus_stay_in_the_window(library, open_page, width, height):
    page = open_page(library, width, height)
    inside = "[...document.querySelectorAll('.pop')].every(e => { const r = e.getBoundingClientRect(); return r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight })"
    last = page.js(f"[...document.querySelectorAll('{ROW}')].findLastIndex(r => r.getBoundingClientRect().bottom < innerHeight - 200)")
    page.js("new Promise(r => setTimeout(r, 300))")  # the browser drops clicks before it has drawn a new page
    page.tap(ROW, last, button="right", x=.9)
    assert page.js(inside)
    assert "File and folder" in page.text("#menu button"), page.text("#menu button")
    page.click("#menu button", page.text("#menu button").index("File and folder"))
    assert page.js("document.querySelectorAll('.pop').length") == 2 and page.js(inside)


def test_what_is_in_the_menu_can_be_chosen(page):
    page.js("HD.settings('menus')")
    for part in ("mix", "dj", "file"):
        page.click(f"#menuticks input[data-k={part}]")
    page.reload()
    page.tap(ROW, 0, button="right")
    got = page.menu()
    assert not {"Start a mix", "Hand over to a DJ…", "Open folder"} & set(got) and {"Journey from here…", "Go to", "Play next"} <= set(got)
    page.choose("Change this menu…")
    assert page.text("#sett") == ["Menus"] and not page.js("document.querySelector('#menuticks input[data-k=mix]').checked")
    page.click("#menuticks input[data-k=mix]")
    page.tap(ROW, 0, button="right")
    assert "Start a mix" in page.menu()


def test_right_click_on_a_name(page):
    page.js(f"HD.play({ALAI}.s, 0); HD.audio.pause(); HD.only('al', {AASAI}.p)")
    page.tap(ROW, 0)
    page.js("[...document.querySelectorAll('#det .nm')].find(b => b.textContent === 'Deva')"
            ".dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: 200}))")
    assert page.text("#menu .mh") == ["Deva · 3 songs"]
    page.choose("Add to the queue")
    assert queue(page)[3:] == ["Pulveli", "Meenamma", "Shockadikkudhu"]


def test_leave_out(page):
    page.js("HD.setPick('al', null)")
    page.tap(".pane[data-k=filter] .fr", filter_row(page, "Deva"), button="right")
    page.choose("Leave out Deva")
    assert "Pulveli" not in titles(page) and len(titles(page)) == 5 and page.text("#chips button") == ["Composer: not Deva"]
    assert page.js("document.querySelector('.fr.out button').textContent") == "Deva"
    page.tap(".pane[data-k=filter] .fr", filter_row(page, "Deva"), button="right")
    page.choose("Bring back Deva")
    assert len(titles(page)) == 8 and page.text("#chips button") == []
    page.js("HD.leaveOut('c', 'deva')")
    page.click("#chips button")
    assert len(titles(page)) == 8 and page.errors == []


def test_left_out_in_a_saved_search(page):
    page.js("HD.setPick('al', null); HD.leaveOut('c', 'deva'); HD.leaveOut('a', 'hariharan')")
    left = titles(page)
    assert len(left) == 4
    page.click("#savesearch")
    page.wait("document.querySelector('#dlg').open")
    page.js("document.querySelector('#dlg input').value = 'Others'; document.querySelector('#dlg .go').click()")
    page.wait("HD.store.get('smart', []).length === 1")
    page.js("HD.setSource({kind: 'library'})")
    page.reload()
    page.js("HD.importData(HD.exportData(), 'replace'); HD.openSearch(HD.store.get('smart')[0])")
    assert titles(page) == left and sorted(page.text("#chips button")) == ["Composer: not Deva", "Singer: not Hariharan"]


def test_playlist_that_fills_itself_from_a_filter(page):
    page.js("HD.setPick('al', null)")
    page.tap(".pane[data-k=filter] .fr", filter_row(page, "Deva"), button="right")
    page.choose("Playlist that fills itself…")
    assert page.js("document.querySelector('#rule').open") and page.js("[...document.querySelectorAll('#rule input')].some(i => i.value === 'Deva')")


def test_on_the_song_that_plays(page):
    page.js(f"HD.play({ALAI}.s, 1); HD.audio.pause()")
    page.wait("HD.audio.duration > 0")
    page.tap("#now", button="right", x=.05)
    assert {"Start over", "Bookmark this moment", "Show it in the list", "5 stars"} <= set(page.menu())
    page.choose("Show it in the list")
    page.wait("[...document.querySelectorAll('.ring')].some(r => r.song.t === 'Pachai Nirame')")
    assert "Pachai Nirame" in titles(page)


def test_on_the_progress_bar(page):
    page.js(f"HD.play({ALAI}.s, 1); HD.audio.pause()")
    page.wait("HD.audio.duration > 0")
    page.tap("#line", button="right", x=.5)
    items = page.menu()
    assert items[0].startswith("Play from 0:00") and items[1].startswith("Bookmark 0:00")
    page.choose(items[1])
    [[at, note]] = page.js("Object.values(HD.store.get('marks'))[0]")
    assert .4 < at < .6 and note == ""


def test_on_the_buttons_and_the_volume(page):
    page.tap("#pp", button="right")
    page.choose("Shuffle: albums")
    page.tap("#pp", button="right")
    page.choose("Repeat: this song")
    assert page.js("[HD.state.shuffle, HD.state.repeat]") == ["albums", "one"]
    page.tap("#pp", button="right")
    assert {"✓Shuffle: albums", "✓Repeat: this song"} <= set(page.menu())
    page.choose("Stop after this song")
    page.tap("#pp", button="right")
    assert "✓Stop after this song" in page.menu()
    page.choose("✓Stop after this song")
    page.tap("#volb", button="right")
    page.choose("50%")
    assert page.js("+document.querySelector('#vol').value") == 50
    page.tap("#volb", button="right")
    page.choose("By song")
    assert page.js("document.querySelector('#level').selectedOptions[0].textContent") == "By song"


def test_buttons_of_the_player_bar(page):
    page.tap("#bl", button="right")
    page.choose("✓Spectrum")
    page.tap("#bl", button="right")
    page.choose("✓Lyrics")
    page.reload()
    shown = "[...document.querySelectorAll('#end button')].filter(b => b.offsetWidth).map(b => b.id)"
    assert not {"bf", "bl"} & set(page.js(shown)) and {"be", "bd", "bq"} <= set(page.js(shown))
    page.press("l")  # its key still works
    assert page.js("HD.ui.shown('lyrics')")


def test_line_between_empty_groups_goes(page):
    page.js("HD.settings('bar')")
    for button in ("be", "bf"):
        page.click(f"#barticks input[data-k={button}]")
    assert page.js("getComputedStyle(document.querySelector('#end .split')).display") == "none"


def test_show_the_song_that_plays(page):
    page.js("HD.setPick('al', null)")
    page.js("HD.play([HD.songs.find(s => s.t === 'Snehithane')], 0); HD.audio.pause(); HD.setPick('c', 'deva')")
    page.press("j")
    page.wait("[...document.querySelectorAll('.pane[data-k=songs] .tr.now')].length === 1")
    assert "Snehithane" in titles(page) and page.errors == []
    page.click(".pane[data-k=songs] .spot")
    assert page.errors == []
