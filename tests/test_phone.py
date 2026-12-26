"""Oli on a phone: a small screen under a finger, upright or sideways. A narrow window with a mouse stays as it was."""
import json

import pytest

from browser import made_up

PANE = "[...document.querySelectorAll('.pane')].map(e => e.dataset.k).join()"
SEEN = "(s => { const e = document.querySelector(s); return !!e && e.checkVisibility() && e.offsetWidth > 0 })"
HIGH = "(s => document.querySelector(s).offsetHeight)"
PICKS = "Object.entries(HD.query.pick).map(([k, x]) => k + ':' + [...x].join()).join()"
STEADY = "new Promise(r => setTimeout(r, 120))"
# buttons in sight that are smaller than that. Not names in a line of text, the letters, which are one long strip, and names in a row that can be tapped anywhere
SMALL = """[...document.querySelectorAll('button, select, input:not([type=range],[type=checkbox]), summary, [role=button]')].filter(e => e.checkVisibility({visibilityProperty: true, opacityProperty: true}) && !e.closest('.abc, .mmeta, dd, h4, #chips, #now .in_') && !e.matches('.li > .cut, .fr > .cut, #now .nm'))
    .map(e => [e, e.getBoundingClientRect()]).filter(([e, r]) => r.width && r.bottom > 0 && r.top < innerHeight && r.right > 0 && r.left < innerWidth && (r.width < %d || r.height < %d))
    .map(([e, r]) => (e.id || e.className || e.textContent.slice(0, 20)) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))"""
UPRIGHT, SIDEWAYS = [(320, 568), (360, 732), (430, 860)], [(640, 360), (732, 360), (844, 390), (915, 412)]


def albums(many=60):
    """Long names, one singer in most songs, and enough albums for the strip of letters."""
    out = []
    for n in range(many):
        name = f"{chr(65 + n % 26)}ayiram Nilave Vaa {n}"
        out.append({"p": f"Tamil/{name}", "t": name, "y": str(1980 + n % 30), "by": ["Ilaiyaraaja"], "h": 25,
                    "s": [{"i": f"{n}#{k}", "f": f"{k}.flac", "t": f"Malargal Kettaen Vanam {k}", "a": ["S. P. Balasubrahmanyam", "K. S. Chithra"][:1 + k % 2],
                           "c": ["Ilaiyaraaja"], "n": k, "d": 200 + k} for k in range(1, 5)]})
    return out


@pytest.fixture
def phone(open_page, tmp_path):
    """240 made-up songs, on a phone from the start. The songs seem to play."""
    p = open_page(made_up(tmp_path / "lib", albums()))
    p.phone()
    p.reload()
    p.js("for (const a of HD.players) { a.play = () => Promise.resolve(); a.onerror = null } 1")
    return p


def play(page, n=0):
    page.js(f"HD.play(HD.songs, {n}); 1")
    page.js(STEADY)


def go(page, k):
    page.finger(f"#mnav [data-k={k}]")


def back(page):
    page.js("new Promise(r => { addEventListener('popstate', () => setTimeout(r, 60), {once: true}); history.back() })")


# ---- the row at the top
@pytest.mark.parametrize("size", UPRIGHT)
def test_one_row_at_the_top(phone, size):
    phone.phone(*size)
    phone.js("HD.only('a', 'S. P. Balasubrahmanyam'); 1")  # with a filter there is a search to save
    assert phone.js(f"{HIGH}('#top')") <= 60
    assert phone.js("document.querySelector('#q').offsetWidth") >= size[0] * .5
    assert phone.js(f"['#savesearch', '#sides', '#panels', '#bh'].filter({SEEN})") == []
    assert phone.js(f"['#app', '#q', '#bs', '#topmore'].filter({SEEN}).length") == 4


def test_the_menu_at_the_top(phone):
    grid = phone.js("HD.ui.grid()")
    phone.finger("#topmore")
    items = phone.menu()
    assert {"Filter", "Details", "Lyrics", "Equaliser", "Spectrum", "Help"} <= set(items)
    assert not {"Songs", "Albums", "Home", "Playlists", "Playing"} & set(items)  # these are at the bottom
    assert not any(i.startswith("Save this search") for i in items)
    phone.choose("Filter")
    assert phone.js(PANE) == "filter" and phone.js("HD.ui.grid()") == grid


def test_a_search_is_saved_from_the_menu(phone):
    phone.js("HD.setWords('malargal'); 1")
    phone.finger("#topmore")
    phone.choose("Save this search…")
    phone.wait("document.querySelector('#dlg').open")
    phone.set("#dlg input", "Flowers")
    phone.click("#dlg .go")
    phone.wait("HD.store.get('smart', []).some(l => l.name === 'Flowers')")


def test_panels_in_a_narrow_window_opens_and_does_not_remove(phone):
    """It used to take a panel out of the layout, since all of them were ticked."""
    phone.send("Emulation.setTouchEmulationEnabled", enabled=False)
    phone.size(700, 800)
    phone.wait(f"{SEEN}('#panels')")
    grid = phone.js("HD.ui.grid()")
    phone.click("#panels")
    phone.choose("✓Songs" if "✓Songs" in phone.menu() else "Songs")
    assert phone.js("HD.ui.grid()") == grid and phone.js(PANE) == "songs"
    phone.js(STEADY)
    phone.click("#panels")
    phone.choose("Filter")
    assert phone.js("HD.ui.grid()") == grid and phone.js(PANE) == "filter"


# ---- songs
@pytest.mark.parametrize("size", UPRIGHT)
@pytest.mark.parametrize("view", ["album", "table", "two"])
def test_each_song_has_two_lines(phone, size, view):
    phone.js(f"HD.store.change('settings', s => ({{...s, panels: {{sview: '{view}'}}}}), {{}}); 1")
    phone.phone(*size)
    phone.reload()
    title, singers = phone.js("""(() => { const r = document.querySelector('.tr'), box = s => { const b = r.querySelector(s).getBoundingClientRect(); return [b.top, b.bottom, b.width] };
        return [box('.t'), box('.who_')] })()""")
    assert singers[0] >= title[1] - 1 and title[2] >= size[0] * (.45 if view == "album" else .35)
    assert phone.js("document.querySelector('.tr').offsetHeight") >= 48
    assert phone.text(".tr .who_")[0].startswith("S. P. Balasubrahmanyam")
    assert phone.js(f"['.hd', '.tr .st', '.tr .hrt'].filter({SEEN})") == []
    assert phone.js("[...document.querySelectorAll('.tr > *')].filter(e => e.offsetWidth).every(e => { const a = e.getBoundingClientRect(), b = e.parentNode.getBoundingClientRect(); return a.top >= b.top - 1 && a.bottom <= b.bottom + 1 && a.right <= b.right + 1 })")


def test_a_song_outside_its_album_says_which(phone):
    phone.js("HD.setWords('malargal'); 1")
    assert "ayiram Nilave Vaa" in phone.text(".tr .who_")[0]
    phone.js("HD.setWords(''); 1")
    assert "ayiram" not in phone.text(".tr .who_")[0]  # it stands under its album


def test_long_singers_leave_room_for_the_album(phone):
    phone.js("HD.setWords('malargal'); 1")
    assert phone.text(".tr .who_")[0].startswith("S. P. Balasubrahmanyam, K. S. Chithra")
    assert phone.js("Math.min(...[...document.querySelector('.tr .who_').children].map(e => e.offsetWidth))") >= 60


def test_a_tap_anywhere_on_a_song_plays_it(phone):
    for x in (.02, .2, .4, .6, .75):
        phone.js("HD.play(HD.songs, 9); 1")
        phone.finger(".tr", 1, x)
        assert phone.js("HD.state.queue[HD.state.pos].i") == "0#2", x
    assert phone.js("HD.store.get('rate', {})") == {}


def test_rating_and_heart_are_seen_in_the_row(phone):
    phone.finger(".tr .rowm", 1)
    phone.js("document.querySelectorAll('#menu .starsr button')[3].click(); document.querySelector('#menu .hrt').click(); 1")
    assert phone.js("HD.store.get('rate')") == {"0#2": 4} and phone.js("HD.store.get('fav')") == ["0#2"]
    phone.js(STEADY)
    seen = "document.querySelectorAll('.tr')[%d].querySelector('.has_').textContent"
    assert phone.js(seen % 1) == "4★♥" and phone.js(seen % 0) == ""


def test_the_songs_menu_sorts_and_adds(phone):
    phone.finger(".pane .more")
    items = phone.menu()
    assert {"Sort by", "Title", "Time", "Add these songs", "Show the song that plays"} <= set(items) and "Hide" not in items
    phone.choose("Title")
    assert phone.js("HD.query.sort") == ["t", 1]


def test_the_songs_heading(phone):
    assert phone.js(f"['.tools .play', '.tools .shuffle', '.tools .filter_'].filter({SEEN}).length") == 3
    others = "['.tools .add', '.tools .spot', '.tools .columns']"
    assert phone.js(f"{others}.filter(s => document.querySelector(s)).length") == 3 and phone.js(f"{others}.filter({SEEN})") == []
    phone.finger(".tools .filter_")
    assert phone.js(PANE) == "filter"
    phone.finger(".fr", 1)
    phone.wait(f"{PICKS} !== ''")
    n = phone.js("HD.view.length")
    assert phone.text(".pane .shows_") == [f"Show {n} songs"]
    phone.finger(".pane .shows_")
    assert phone.js(PANE) == "songs" and phone.js("document.querySelector('.tools .filter_').getAttribute('aria-pressed')") == "true"


def test_the_filters_stay_on_one_line(phone):
    phone.js("HD.only('a', 'S. P. Balasubrahmanyam'); HD.setPick('c', [...HD.counts('c')][0].key, true); 1")
    assert phone.js("document.querySelectorAll('#chips .chip').length") >= 4
    assert phone.js(f"{HIGH}('#chips')") <= 44 and phone.js("(e => e.scrollWidth > e.clientWidth)(document.querySelector('#chips'))")
    assert phone.js("document.documentElement.scrollWidth <= innerWidth")


def test_the_strip_of_letters_still_works(phone):
    phone.finger(".abc span", 13)
    assert phone.js("document.querySelector('.abc .on').textContent") == "M"


# ---- albums
def test_the_heading_of_the_albums_is_one_line(phone):
    go(phone, "albums")
    assert phone.js("document.querySelector('.pane .tools .info').offsetHeight") <= 24
    assert phone.js("(e => e.scrollWidth <= e.clientWidth)(document.querySelector('.pane > header'))")


def test_an_album_opens_its_songs(phone):
    go(phone, "albums")
    phone.finger(".al", 1)
    assert phone.js(PANE) == "songs" and phone.js("HD.view.length") == 4
    back(phone)
    assert phone.js(PANE) == "albums" and phone.js(PICKS) == ""


# ---- back
def test_back_goes_through_the_panels(phone):
    for k in ("songs", "queue", "lists", "albums"):
        go(phone, k)
    seen = [phone.js(PANE)]
    for _ in range(3):
        back(phone)
        seen.append(phone.js(PANE))
    assert seen == ["albums", "lists", "queue", "songs"]
    phone.js("new Promise(r => { addEventListener('popstate', () => setTimeout(r, 60), {once: true}); history.forward() })")
    assert phone.js(PANE) == "queue"


@pytest.mark.parametrize("button, box", [("#bs", "#set"), ("#topmore", "#menu")])
def test_the_back_of_the_phone_closes_what_lies_over_the_page(phone, button, box):
    """Chrome asks a CloseWatcher before it goes back."""
    phone.js("window.made = []; const C = CloseWatcher; window.CloseWatcher = class extends C { constructor() { super(); made.push(this) } }; 1")
    go(phone, "albums")
    steps = phone.js("history.length")
    phone.finger(button)
    assert phone.js(f"{SEEN}('{box}')") and phone.js("made.length") == 1
    phone.js("made[0].requestClose(); 1")
    assert not phone.js(f"{SEEN}('{box}')")
    assert phone.js(PANE) == "albums" and phone.js("history.length") == steps
    phone.finger(button)  # and once more
    assert phone.js(f"{SEEN}('{box}')") and phone.js("made.length") == 2


def test_back_closes_settings_first_without_a_close_watcher(phone):
    phone.js("delete window.CloseWatcher; 1")
    go(phone, "songs")
    go(phone, "albums")
    phone.finger("#bs")
    back(phone)
    phone.js(STEADY)
    assert not phone.js(f"{SEEN}('#set')") and phone.js(PANE) == "albums"
    back(phone)
    assert phone.js(PANE) == "songs"


# ---- the player
@pytest.mark.parametrize("size", UPRIGHT)
def test_the_player_is_one_row(phone, size):
    phone.phone(*size)
    play(phone)
    assert phone.js(f"{HIGH}('#bar')") <= 72
    assert phone.js(f"['#pp', '#next', '#now b', '#now .cov'].filter({SEEN}).length") == 4
    assert phone.js(f"['#shuf', '#rep', '#prev', '#marks', '#end', '#volu', '#t0', '#t1', '#barmore'].filter({SEEN})") == []
    assert phone.js("document.querySelector('#now b').offsetWidth") >= size[0] * .4
    assert phone.js("['pp', 'next'].every(i => { const r = document.getElementById(i).getBoundingClientRect(); return r.width >= 40 && r.height >= 40 })")


def test_a_tap_on_the_song_opens_now_playing(phone):
    """The names under the title used to take the tap, and showed the songs of the singer instead."""
    play(phone)
    for y in (.1, .3, .5, .7, .9):
        for x in (.05, .3, .6, .95):
            phone.finger("#now", 0, x, y)
            assert phone.js("document.querySelector('#msheet').open") and phone.js(PICKS) == "", (x, y)
            phone.js("document.querySelector('#msheet').close(); 1")


def test_the_song_in_the_bar_opens_with_a_key(phone):
    assert phone.js("document.querySelector('#now').getAttribute('role')") is None  # nothing plays
    play(phone)
    assert phone.js("[document.querySelector('#now').getAttribute('role'), document.querySelector('#now').tabIndex]") == ["button", 0]
    phone.js("document.querySelector('#now').focus(); 1")
    phone.press("Enter")
    assert phone.js("document.querySelector('#msheet').open")


def test_the_line_on_the_bar_shows_and_does_not_seek(phone):
    play(phone)
    phone.js("window.moved = 0; document.querySelector('#seek').addEventListener('input', () => moved++); 1")
    phone.finger("#bar", 0, .7, .02)
    assert phone.js("moved") == 0 and phone.js("document.querySelector('#line').offsetWidth") == 360


def test_settings_say_what_counts_on_a_phone(phone):
    phone.js("HD.settings('bar'); 1")
    assert phone.js(f"{SEEN}('#barphone')") and "one row" in phone.text("#barphone")[0]
    phone.send("Emulation.setTouchEmulationEnabled", enabled=False)
    phone.size(1400, 850)
    phone.wait(f"!{SEEN}('#barphone')")


@pytest.mark.parametrize("size", [(360, 732), (732, 360)])
def test_the_player_can_be_at_the_top(phone, size):
    phone.js("HD.store.change('settings', s => ({...s, bar: {style: 'two', place: 'top'}}), {}); 1")
    phone.phone(*size)
    phone.reload()
    phone.js("for (const a of HD.players) { a.play = () => Promise.resolve(); a.onerror = null } 1")
    play(phone)
    go(phone, "songs")
    top, bar, songs = phone.js("['#top', '#bar', '#ws'].map(s => document.querySelector(s).getBoundingClientRect().top)")
    assert bar < top < songs and phone.js(f"{HIGH}('#ws')") > size[1] * .6
    phone.finger("#now")
    assert phone.js("document.querySelector('#msheet').open")


def test_a_wide_window_has_the_whole_player_again(phone):
    play(phone)
    phone.send("Emulation.setTouchEmulationEnabled", enabled=False)
    phone.size(1400, 850)
    phone.wait(f"{SEEN}('#shuf') && {SEEN}('#seek')")
    assert phone.js("document.querySelectorAll('#now .nm').length") >= 3 and phone.js("document.querySelector('#now').getAttribute('role')") is None
    assert phone.js(f"{SEEN}('.hd')") and phone.js(f"{SEEN}('#topmore')") is False


# ---- now playing
@pytest.fixture
def sheet(phone):
    play(phone)
    phone.js("HD.whole.learn(HD.state.queue[HD.state.pos], {v: 2, wave: Array.from({length: 2000}, (_, i) => 60 + i % 190)}); 1")
    phone.finger("#now")
    return phone


INK = """(c => { const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) n += d[i] > 0; return n })(document.querySelector('.mprog canvas'))"""


def test_now_playing_has_the_waveform(sheet):
    sheet.wait(f"{INK} > 500")
    assert sheet.js("document.querySelector('.mprog .prog').offsetHeight") >= 48
    sheet.js("HD.setWavebar(false); 1")
    assert not sheet.js(f"{SEEN}('.mprog canvas')") and sheet.js(f"{SEEN}('.mprog input')")


@pytest.mark.parametrize("skin", ["radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", "glass"])
def test_now_playing_and_the_bar_in_every_skin(sheet, skin):
    sheet.js(f"HD.skin('{skin}'); 1")
    sheet.wait(f"{INK} > 100")
    sheet.js("document.querySelector('#msheet').close(); 1")
    assert sheet.js(f"{HIGH}('#bar')") <= 84 and sheet.js(f"{HIGH}('#top')") <= 64
    assert sheet.js("document.documentElement.scrollWidth <= innerWidth") and sheet.js(f"{SEEN}('#pp') && {SEEN}('#next')")
    sheet.finger("#now")
    assert sheet.js("document.querySelector('#msheet').open") and sheet.errors == []


@pytest.mark.parametrize("index, pick", [(0, "a:"), (2, "al:"), (3, "c:")])  # two singers, the album and the composer
def test_the_names_are_in_now_playing(sheet, index, pick):
    sheet.finger(".mmeta .nm", index)
    assert not sheet.js("document.querySelector('#msheet').open")
    assert sheet.js(PANE) == "songs" and sheet.js(PICKS).startswith(pick)


def test_now_playing_has_the_menu_of_the_song(sheet):
    sheet.finger("#msheet .songmore")
    assert "Add to a playlist" in sheet.menu()
    x, y = sheet.at("#menu button", 0)
    assert sheet.js(f"!!document.elementFromPoint({x}, {y}).closest('#menu')")  # over the sheet, and not behind it
    sheet.js("[...document.querySelectorAll('#menu button')].find(b => b.textContent.startsWith('Go to')).click(); 1")
    x, y = sheet.at("#submenu button", 0)
    assert sheet.js(f"!!document.elementFromPoint({x}, {y}).closest('#submenu')")
    sheet.js("document.querySelector('#submenu button').click(); 1")
    assert not sheet.js("document.querySelector('#msheet').open") and sheet.js(PANE) == "songs"


def test_the_sleep_timer_is_in_now_playing(sheet):
    sheet.js("[...document.querySelectorAll('.macts button')].find(b => b.textContent.startsWith('Sleep')).click(); 1")
    sheet.choose("30 minutes")
    assert "30 minutes" in sheet.js("document.querySelector('#msg').textContent")


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
def test_now_playing_fits(sheet, size):
    sheet.phone(*size)
    sheet.js(STEADY)
    assert sheet.js("document.querySelector('.mctl').getBoundingClientRect().bottom <= document.querySelector('#msheet').getBoundingClientRect().bottom")
    if size != (320, 568):  # there the last buttons need scrolling
        assert sheet.js("document.querySelector('.macts').getBoundingClientRect().top + 30 <= document.querySelector('#msheet').getBoundingClientRect().bottom")
    assert sheet.js("""(() => { const d = document.querySelector('#msheet'), b = d.getBoundingClientRect(); return d.scrollWidth <= d.clientWidth + 1 && b.left >= -1 && b.right <= innerWidth + 1 && b.top >= -1 && b.bottom <= innerHeight + 1 })()""")


# ---- sideways
@pytest.mark.parametrize("size", SIDEWAYS)
def test_sideways(phone, size):
    play(phone)
    go(phone, "songs")
    phone.phone(*size)
    phone.js(STEADY)
    assert phone.js(PANE) == "songs" and phone.js("document.querySelector('.pane .vs').clientHeight") >= size[1] * .5
    assert phone.js(f"['#mnav', '#q', '#pp', '#next', '#now b'].filter({SEEN}).length") == 5 and phone.js(f"['#tabs', '#one'].filter({SEEN})") == []
    assert phone.js("""[...document.querySelectorAll('#top > *, #mnav button, #bar button, .pane')].filter(e => { const r = e.getBoundingClientRect();
        return r.width && e.checkVisibility() && (r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1 || r.top < -1) }).map(e => e.id || e.textContent.slice(0, 20))""") == []
    go(phone, "queue")
    assert phone.js(PANE) == "queue"
    phone.finger("#now")
    assert phone.js("document.querySelector('#msheet').open")


def test_upright_again(phone):
    play(phone)
    phone.phone(732, 360)
    phone.phone(360, 732)
    phone.js(STEADY)
    assert phone.js("(a => a[0] > a[1])([document.querySelector('#mnav').getBoundingClientRect().top, document.querySelector('#bar').getBoundingClientRect().top])")
    assert phone.js("document.querySelector('.pane').offsetHeight") > 400 and phone.errors == []


def test_most_of_the_screen_is_for_the_songs(phone):
    play(phone)
    phone.js("HD.only('a', 'S. P. Balasubrahmanyam'); 1")
    assert phone.js("document.querySelector('.pane .vs').clientHeight / innerHeight") > .6


def test_nothing_goes_wrong_on_the_way(phone):
    play(phone)
    for k in ("home", "songs", "albums", "queue", "lists"):
        go(phone, k)
        assert phone.js(f"document.querySelector('#mnav [data-k={k}]').getAttribute('aria-pressed')") == "true"
        assert phone.js("document.documentElement.scrollWidth <= innerWidth")
    assert phone.errors == [] and json.loads(phone.js("JSON.stringify(HD.query.sort)")) == ["al", 1]


# ---- fingers on the song that plays
AT = "HD.state.pos"
COVER = "#msheet .mtop .cov"
OPEN = "document.querySelector('#msheet').open"


@pytest.mark.parametrize("size", UPRIGHT)
def test_now_playing_fills_the_phone(sheet, size):
    sheet.phone(*size)
    sheet.js(STEADY)
    w, h, cover = sheet.js("(r => [r.width, r.height, document.querySelector('#msheet .mtop .cov').offsetWidth])(document.querySelector('#msheet').getBoundingClientRect())")
    assert (w, h) == size and cover >= min(size[0] * .7, size[1] * .3)


def test_a_swipe_over_the_cover_changes_the_song(sheet):
    sheet.js("HD.play(HD.songs, 5); 1")
    sheet.swipe(COVER, -170, 0)
    assert sheet.js(AT) == 6 and sheet.js(OPEN)
    sheet.js("HD.players.forEach(a => Object.defineProperty(a, 'currentTime', {value: 60, writable: true, configurable: true})); 1")
    sheet.swipe(COVER, 170, 0)  # the song before, also in the middle of this one
    assert sheet.js(AT) == 5 and sheet.js(OPEN) and sheet.errors == []


@pytest.mark.parametrize("dx, dy", [(-30, 0), (0, 40), (-40, 60), (0, -150)])
def test_a_small_or_slanted_swipe_does_not_change_the_song(sheet, dx, dy):
    sheet.js("HD.play(HD.songs, 5); 1")
    sheet.swipe(COVER, dx, dy)
    assert sheet.js(AT) == 5
    assert sheet.js("document.querySelector('#msheet .mtop .cov').getBoundingClientRect().left") == pytest.approx(sheet.js("innerWidth - document.querySelector('#msheet .mtop .cov').getBoundingClientRect().right"), abs=2)


def test_the_cover_goes_with_the_finger(sheet):
    here = sheet.js(f"document.querySelector('{COVER}').getBoundingClientRect().left")
    sheet.swipe(COVER, -60, 0, hold=True)
    assert sheet.js(f"document.querySelector('{COVER}').getBoundingClientRect().left") < here - 30
    sheet.lift()


@pytest.mark.parametrize("where", [COVER, "#msheet > header h2"])
def test_now_playing_is_pulled_down_to_close(sheet, where):
    at = sheet.js(AT)
    sheet.swipe(where, 0, 260)
    assert not sheet.js(OPEN) and sheet.js(AT) == at
    sheet.finger("#now")  # and it is in its place the next time
    sheet.js(STEADY)
    assert sheet.js(OPEN) and sheet.js("document.querySelector('#msheet').getBoundingClientRect().top") == 0


def test_a_little_pull_leaves_now_playing_open(sheet):
    sheet.swipe(COVER, 0, 50)
    assert sheet.js(OPEN) and sheet.js("document.querySelector('#msheet').getBoundingClientRect().top") == 0


def test_a_swipe_over_the_names_opens_nothing(sheet):
    sheet.swipe(".mmeta .nm", -150, 0)
    assert sheet.js(OPEN) and sheet.js(PICKS) == "" and sheet.js(AT) == 1


def test_the_line_of_the_song_is_still_dragged(sheet):
    at = sheet.js(AT)
    sheet.swipe(".mprog input", 100, 0, x=.2)
    assert sheet.js(AT) == at and sheet.js(OPEN) and sheet.js("+document.querySelector('.mprog input').value") > 300


def test_a_swipe_over_the_player_changes_the_song(phone):
    phone.js("HD.play(HD.songs, 5); 1")
    phone.js(STEADY)
    phone.swipe("#now", -120, 0)
    assert phone.js(AT) == 6 and not phone.js(OPEN)
    phone.swipe("#now", 120, 0)
    assert phone.js(AT) == 5 and not phone.js(OPEN)
    phone.swipe("#now", -20, 0)
    assert phone.js(AT) == 5
    phone.js("if (document.querySelector('#msheet').open) document.querySelector('#msheet').close(); 1")
    phone.finger("#now")
    assert phone.js(OPEN)


def test_a_swipe_with_nothing_playing(phone):
    phone.swipe("#now", -120, 0)
    assert phone.errors == [] and phone.js("HD.state.queue.length") == 0


# ---- lists for a finger
ORDER = "HD.state.queue.slice(0, 6).map(s => s.i).join()"


def test_the_queue_is_put_in_order_by_its_handles(phone):
    play(phone)
    go(phone, "queue")
    assert phone.js("[...document.querySelectorAll('.qi .grip')].slice(0, 5).every(b => b.offsetWidth >= 40 && b.offsetHeight >= 40)")
    high = phone.js(f"{HIGH}('.qi')")
    assert high >= 52
    phone.swipe(".qi .grip", 0, 2.3 * high, index=1)
    assert phone.js(ORDER) == "0#1,0#3,0#4,0#2,1#1,1#2"
    phone.swipe(".qi .grip", 0, -3.2 * high, index=3)
    assert phone.js(ORDER) == "0#2,0#1,0#3,0#4,1#1,1#2" and phone.errors == []


def test_the_queue_is_still_scrolled_beside_the_handles(phone):
    play(phone)
    go(phone, "queue")
    before = phone.js(ORDER)
    phone.swipe(".qi", 0, -200, index=5, x=.4)
    assert phone.js("document.querySelector('.pane[data-k=queue] .vs').scrollTop") > 100 and phone.js(ORDER) == before


def test_a_tap_in_the_queue_plays(phone):
    play(phone)
    go(phone, "queue")
    phone.finger(".qi", 4, .4)
    assert phone.js(AT) == 4


def test_a_mouse_needs_no_handles(phone):
    phone.send("Emulation.setTouchEmulationEnabled", enabled=False)
    phone.size(1400, 850)
    play(phone)
    phone.wait(f"{SEEN}('.qi')")
    assert not phone.js(f"{SEEN}('.qi .grip')")


def test_playlists_have_rows_for_a_finger(phone):
    phone.js("HD.addToList('Sunday', HD.songs.slice(0, 3)); 1")
    go(phone, "lists")
    assert phone.js("Math.min(...[...document.querySelectorAll('.li')].map(e => e.offsetHeight))") >= 48


def test_a_playlist_has_a_button_for_its_menu(phone):
    """Holding a finger on it opens the menu in Chrome, but not on an iPhone."""
    phone.js("HD.addToList('Sunday', HD.songs.slice(0, 3)); 1")
    go(phone, "lists")
    at = phone.js("[...document.querySelectorAll('.li')].findIndex(e => e.textContent.startsWith('Sunday'))")
    row = phone.js(f"(e => [e.offsetWidth, e.offsetHeight])([...document.querySelectorAll('.li')][{at}].querySelector('.rowm'))")
    assert min(row) >= 40
    a, b = phone.js(f"(r => [r.left + 20, r.top + 20])([...document.querySelectorAll('.li')][{at}].querySelector('.rowm').getBoundingClientRect())")
    phone.send("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": a, "y": b}])
    phone.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
    phone.js(STEADY)
    assert {"Open", "Rename…", "Delete"} <= set(phone.menu()) and phone.js(PANE) == "lists" and phone.js("HD.query.source.kind") == "library"


@pytest.mark.parametrize("panel", ["songs", "albums", "queue", "lists", "home", "details", "filter"])
def test_nothing_is_too_small_for_a_finger(phone, panel):
    play(phone)
    phone.js(f"HD.ui.show('{panel}'); 1")
    phone.js(STEADY)
    assert phone.js(SMALL % (38, 38)) == []


def test_now_playing_has_buttons_for_a_finger(sheet):
    assert sheet.js(SMALL % (30, 38)) == []
