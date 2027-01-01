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


@pytest.mark.parametrize("skin", ["radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", "glass", "record", "cinema", "lamps", "board", "leaf", "cd"])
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


SIGNS = "[...document.querySelectorAll('.macts button')].map(b => b.getAttribute('aria-label'))"
MACT = "document.querySelector('.macts [aria-label^=\"%s\"]')"


def again(page):
    """Now playing is closed and opened, so that it is drawn anew."""
    page.js("document.querySelector('#msheet').close(); 1")
    page.finger("#now")


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
def test_the_buttons_of_now_playing_are_signs_in_one_row(sheet, size):
    """They were words, on two rows, and on the smallest phone and sideways some could not be seen."""
    sheet.js("HD.offline.can = () => true; 1")  # as with a server, so that the download is there too
    sheet.phone(*size)
    again(sheet)
    sheet.js(STEADY)
    assert sheet.js(SIGNS) == ["Lyrics", "Equaliser", "Spectrum", "Details", "Sleep timer", "Download album"]
    assert sheet.js("[...document.querySelectorAll('.macts button')].every(b => b.querySelector('svg') && !b.textContent)")
    boxes = sheet.js("[...document.querySelectorAll('.macts button')].map(b => (r => [r.left, r.top, r.right, r.bottom])(b.getBoundingClientRect()))")
    assert len({b[1] for b in boxes}) == 1 and all(r - x >= 40 and b - t >= 40 for x, t, r, b in boxes)
    assert all(a[2] <= b[0] for a, b in zip(boxes, boxes[1:])) and boxes[0][0] >= 0 and boxes[-1][2] <= size[0] and boxes[0][3] <= size[1]


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
def test_play_is_at_the_bottom_of_now_playing(sheet, size):
    """The thumb is there. Above it is the progress, and above that the signs."""
    sheet.phone(*size)
    sheet.js(STEADY)
    boxes = sheet.js("['.mmeta', '.mrate', '.macts', '.mprog', '.mctl'].map(s => (r => [r.top, r.bottom])(document.querySelector(s).getBoundingClientRect()))")
    assert all(a[1] <= b[0] + 1 for a, b in zip(boxes, boxes[1:])) and boxes[-1][1] <= size[1]
    assert sheet.js("[...document.querySelector('.mpage').children].map(e => e.className.split(' ').pop()).join()") == "mtop,mmeta,mrate,mnext,macts,mprog,mctl"  # also for the Tab key


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
def test_the_buttons_that_play_are_large(sheet, size):
    """They were 40 pixels wide and stood close together in the middle."""
    sheet.phone(*size)
    sheet.js(STEADY)
    boxes = sheet.js("[...document.querySelectorAll('.mctl button')].map(b => (r => [r.left, r.right, r.width, r.height])(b.getBoundingClientRect()))")
    assert len(boxes) == 5 and all(w >= 48 and h >= 48 for _, _, w, h in boxes) and boxes[2][2] > boxes[1][2] - 5
    assert all(a[1] <= b[0] for a, b in zip(boxes, boxes[1:]))
    left, right = sheet.js("(r => [r.left, r.right])(document.querySelector('.mprog').getBoundingClientRect())")
    assert boxes[-1][1] - boxes[0][0] >= min(right - left, 380) - 1
    assert boxes[0][0] - left == pytest.approx(right - boxes[-1][1], abs=2)  # in the middle, under the progress


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
@pytest.mark.parametrize("facts, says", [("q: '16-44.1', r: 970, z: 32256", ["FLAC \u00b7 16-bit / 44.1 kHz", "970 kbps \u00b7 31.5 MB"]),
                                         ("q: '24-176.4', r: 5992, z: 233574", ["FLAC \u00b7 24-bit / 176.4 kHz", "5,992 kbps \u00b7 228.1 MB"])])
def test_now_playing_tells_about_the_file(sheet, size, facts, says):
    """Between the two times, so that it takes no height. On a narrow screen it has two lines."""
    sheet.js(f"Object.assign(HD.state.queue[HD.state.pos], {{{facts}}}); 1")
    sheet.phone(*size)
    again(sheet)
    sheet.js(STEADY)
    assert sheet.text(".mtimes .mfile span") == says
    left, file, right, play = sheet.js("""['.mtimes > :first-child', '.mfile', '.mtimes > :last-child', '.mctl'].map(s => (r => [r.left, r.top, r.right, r.bottom])(document.querySelector(s).getBoundingClientRect()))""")
    assert left[2] <= file[0] and file[2] <= right[0] and file[3] <= play[1] + 1 and play[3] <= size[1]
    assert (file[0] + file[2]) / 2 == pytest.approx((left[0] + right[2]) / 2, abs=6)
    assert sheet.js("document.querySelector('.mfile').offsetHeight") <= 32
    assert sheet.js("[...document.querySelectorAll('.mfile span')].every(e => e.scrollWidth <= e.clientWidth + 1)")


def test_now_playing_without_facts_about_the_file(sheet):
    sheet.js("{ const s = HD.state.queue[HD.state.pos]; delete s.q; delete s.al.q; delete s.r; delete s.z; s.f = '' } 1")
    again(sheet)
    assert sheet.js("document.querySelector('.mfile')") is None and len(sheet.text(".mtimes > *")) == 2


def test_a_finger_held_on_a_sign_says_its_name(sheet):
    sheet.swipe(".macts button", 0, 0, index=2, hold=True)
    sheet.wait("document.querySelector('#tipname')?.textContent === 'Spectrum'", 3)
    assert sheet.js("document.querySelector('#tipname').getBoundingClientRect().bottom <= document.querySelectorAll('.macts button')[2].getBoundingClientRect().top")  # not under the finger
    sheet.lift()
    assert sheet.js("document.querySelector('#msheet').open") and sheet.js(PANE) == "songs"  # it only said its name
    sheet.wait("!document.querySelector('#tipname')", 4)
    sheet.finger(".macts button", 2)
    assert sheet.js("document.querySelector('#msheet').open") and sheet.js(TOOL) == "spectrum"


def test_the_sleep_timer_is_in_now_playing(sheet):
    timer = MACT % "Sleep timer"
    assert sheet.js(f"[{timer}.getAttribute('aria-pressed'), {timer}.textContent]") == ["false", ""]
    sheet.js(f"{timer}.click(); 1")
    sheet.choose("30 minutes")
    assert "30 minutes" in sheet.js("document.querySelector('#msg').textContent")
    assert sheet.js(f"[{timer}.getAttribute('aria-pressed'), {timer}.textContent, {timer}.getAttribute('aria-label')]") == ["true", "30", "Sleep timer: 30 min left"]
    # the minutes go on while the window is open
    sheet.js("{ const now = Date.now; Date.now = () => now() + 600000; for (const a of HD.players) a.dispatchEvent(new Event('timeupdate')) } 1")
    assert sheet.js(f"[{timer}.textContent, {timer}.getAttribute('aria-label')]") == ["20", "Sleep timer: 20 min left"]
    sheet.js("HD.sleep('end'); 1")
    again(sheet)
    assert sheet.js(f"[{timer}.getAttribute('aria-pressed'), {timer}.textContent, {timer}.getAttribute('aria-label')]") == ["true", "", "Sleep timer: after this song"]


def test_a_downloaded_album_has_a_check(sheet):
    sheet.js("window.asked = []; HD.offline.can = () => true; HD.offline.download = async (songs, name) => { asked.push(name); HD.offline.has = () => true }; 1")
    again(sheet)
    sheet.finger(".macts button", 5)
    sheet.wait(f"!!{MACT % 'Downloaded'}")
    assert sheet.js("asked") == ["Aayiram Nilave Vaa 0"] and sheet.js(f"{MACT % 'Downloaded'}.getAttribute('aria-pressed')") == "true"


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
def test_now_playing_fits(sheet, size):
    sheet.phone(*size)
    sheet.js(STEADY)
    assert sheet.js("document.querySelector('.mctl').getBoundingClientRect().bottom <= document.querySelector('#msheet').getBoundingClientRect().bottom")
    assert sheet.js("document.querySelector('.macts').getBoundingClientRect().bottom <= document.querySelector('#msheet').getBoundingClientRect().bottom")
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


@pytest.mark.parametrize("size", [(360, 732), (732, 360)])
def test_the_player_is_pulled_up_to_open_now_playing(phone, size):
    phone.phone(*size)
    play(phone, 5)
    phone.swipe("#now", 0, -30)
    assert not phone.js(OPEN)
    phone.swipe("#now", 0, -160)
    assert phone.js(OPEN) and phone.js(AT) == 5 and phone.js("document.querySelector('#msheet').getBoundingClientRect().top") == 0
    phone.swipe(COVER, 0, 260)
    assert not phone.js(OPEN)
    phone.swipe("#now", 0, 100)  # down is not up
    assert not phone.js(OPEN) and phone.errors == []


def test_a_swipe_with_nothing_playing(phone):
    phone.swipe("#now", -120, 0)
    assert phone.errors == [] and phone.js("HD.state.queue.length") == 0


# ---- a tool inside now playing: it takes the place of the big cover, and all below stays where it is
TOOL = "document.querySelector('.mpage > .pane')?.dataset.k ?? ''"
LIT = "[...document.querySelectorAll('.macts [aria-expanded=true]')].map(b => b.getAttribute('aria-label')).join()"
WORDS = "for (const s of HD.songs) s.ly = 1; window.LYRICS = Object.fromEntries(HD.songs.map(s => [s.i, Array.from({length: 60}, (_, i) => 'Line ' + i).join('\\n')])); 1"
TOOLS = [("lyrics", 0, "Lyrics"), ("eq", 1, "Equaliser"), ("spectrum", 2, "Spectrum")]
BOX = "(s => (r => [r.left, r.top, r.right, r.bottom])(document.querySelector(s).getBoundingClientRect()))"


def tool(page, k):
    page.finger(".mnext") if k == "queue" else page.finger(".macts button", ["lyrics", "eq", "spectrum"].index(k))
    page.js(STEADY)


@pytest.mark.parametrize("k, sign, name", TOOLS)
def test_a_sign_opens_its_tool_inside_now_playing(sheet, k, sign, name):
    """Now playing closed, and the song could not be paused beside the words."""
    sheet.finger(".macts button", sign)
    assert sheet.js(OPEN) and sheet.js(TOOL) == k and sheet.js(LIT) == name
    assert sheet.js(f"{SEEN}('.mpage > .pane .pb')") and not sheet.js(f"{SEEN}('.mtop')")
    sheet.finger(".macts button", sign)  # the lit sign puts the cover back
    assert sheet.js(OPEN) and sheet.js(TOOL) == "" and sheet.js(LIT) == "" and sheet.js(f"{SEEN}('.mtop')") and sheet.errors == []


def test_one_tool_at_a_time(sheet):
    for k in ("lyrics", "eq", "queue", "spectrum"):
        tool(sheet, k)
        assert sheet.js(TOOL) == k and sheet.js("document.querySelectorAll('.mpage > .pane').length") == 1


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
def test_a_tool_leaves_the_buttons_in_their_places(sheet, size):
    sheet.phone(*size)
    again(sheet)
    sheet.js(STEADY)
    where = f"['.macts', '.mprog', '.mctl'].map({BOX})"
    before = sheet.js(where)
    for k in ("lyrics", "eq", "spectrum", "queue"):
        tool(sheet, k)
        assert [x for b in sheet.js(where) for x in b] == pytest.approx([x for b in before for x in b], abs=1), k


@pytest.mark.parametrize("size", UPRIGHT + SIDEWAYS)
@pytest.mark.parametrize("k", ["lyrics", "eq", "spectrum", "queue"])
def test_a_tool_fits(sheet, size, k):
    """Nothing is cut off at a side or lies over something else, and there is room for the tool."""
    sheet.js(WORDS)
    sheet.phone(*size)
    again(sheet)
    tool(sheet, k)
    left, top, right, bottom = sheet.js(f"{BOX}('.mpage > .pane')")
    assert left >= 0 and right <= size[0] and top >= 0 and bottom - top >= 180 and right - left >= 260
    if size in UPRIGHT:
        assert sheet.js(f"{BOX}('.msmall')")[3] <= top and bottom <= sheet.js(f"{BOX}('.macts')")[1]
        if k != "queue" and size[1] > 600:
            assert bottom <= sheet.js(f"{BOX}('.mnext')")[1]
        elif k != "queue":  # there it stands in the heading
            assert sheet.js(f"{BOX}('.mnext')")[3] <= sheet.js(f"{BOX}('.msmall')")[1]
    else:
        assert right <= sheet.js(f"{BOX}('.macts')")[0] and bottom <= size[1]
    out = "[...document.querySelectorAll('.mpage > .pane > header *')].filter(e => e.checkVisibility() && e.offsetWidth && (r => r.right > %f + 1 || r.left < %f - 1)(e.getBoundingClientRect())).map(e => e.className || e.textContent)"
    assert sheet.js(out % (right, left)) == []
    assert sheet.js("(d => d.scrollWidth <= d.clientWidth + 1 && d.scrollHeight <= d.clientHeight + 1)(document.querySelector('#msheet'))")
    assert sheet.js(SMALL % ((30, 38) if size in UPRIGHT else (30, 32))) == [] and sheet.errors == []


def test_the_song_stands_small_over_a_tool(sheet):
    tool(sheet, "lyrics")
    song, singer = sheet.js("(s => [s.t, s.a[0]])(HD.state.queue[HD.state.pos].s ?? HD.state.queue[HD.state.pos])")
    said = sheet.js("document.querySelector('.msmall').textContent")
    assert song in said and singer in said and sheet.js(f"{SEEN}('.msmall .cov')")
    sheet.finger(".msmall .hrt")
    assert sheet.js("HD.store.get('fav', []).length") == 1 and sheet.js(TOOL) == "lyrics"
    sheet.finger(".msmall .mcov")  # the small cover brings the big one back
    assert sheet.js(TOOL) == "" and sheet.js(OPEN) and sheet.js(f"{SEEN}('.mtop')")


NEXT = "document.querySelector('.mnext').textContent"


def test_now_playing_says_what_comes_next(sheet):
    sheet.js("HD.play(HD.songs.slice(0, 5), 1); 1")
    names = sheet.js("HD.state.queue.map(e => (e.s ?? e).t)")
    assert sheet.js(NEXT).startswith(f"Next: {names[2]} · ") and sheet.js(f"{SEEN}('.mnext')")
    sheet.js("HD.step(1); 1")
    assert sheet.js(NEXT).startswith(f"Next: {names[3]} · ")
    sheet.js("HD.remove(3); 1")  # the queue changes while it is open
    assert sheet.js(NEXT).startswith(f"Next: {names[4]} · ")
    sheet.js("HD.step(1); 1")
    assert sheet.js(NEXT) == "Playing 4 of 4"  # nothing comes after it
    sheet.js("HD.setRepeat('all'); 1")
    assert sheet.js(NEXT).startswith(f"Next: {names[0]} · ")


def test_what_comes_next_opens_the_queue(sheet):
    sheet.js("HD.play(HD.songs, 40); 1")
    sheet.finger(".mnext")
    sheet.js(STEADY)
    assert sheet.js(OPEN) and sheet.js(TOOL) == "queue"
    assert sheet.js("(r => { const b = r.getBoundingClientRect(), p = document.querySelector('.mpage > .pane').getBoundingClientRect(); return b.top >= p.top && b.bottom <= p.bottom })(document.querySelector('.mpage .qi.now'))")  # at the song that plays
    row = sheet.js("[...document.querySelectorAll('.mpage .qi')].findIndex(r => r.at === 42)")
    sheet.finger(".mpage .qi", row, x=.4)
    assert sheet.js(AT) == 42 and sheet.js(OPEN) and sheet.js(TOOL) == "queue" and sheet.errors == []


def test_a_tool_keeps_its_place_while_the_song_goes_on(sheet):
    """Now playing is drawn anew with each song, and with play and pause."""
    tool(sheet, "queue")
    sheet.js("window.pane = document.querySelector('.mpage > .pane'); pane.querySelector('.vs').scrollTop = 700; 1")
    sheet.js("for (const a of HD.players) a.onpause?.(); for (const a of HD.players) a.onplay?.(); 1")
    sheet.js(STEADY)
    assert sheet.js("document.querySelector('.mpage > .pane') === pane && pane.querySelector('.vs').scrollTop") == 700
    assert sheet.js("[...document.querySelector('.mpage').children].filter(e => e.checkVisibility()).map(e => e.className.split(' ').pop()).join()") == "msmall,pane,macts,mprog,mctl"


@pytest.mark.parametrize("behind", ["songs", "queue"])
def test_a_tool_goes_back_to_its_place(sheet, behind):
    sheet.js("document.querySelector('#msheet').close(); 1")
    go(sheet, behind)
    grid = sheet.js("JSON.stringify(HD.ui.grid())")
    sheet.finger("#now")
    for k in ("queue", "lyrics", "queue"):
        tool(sheet, k)
    sheet.finger("#msheet .shut")
    sheet.js(STEADY)
    assert not sheet.js(OPEN) and sheet.js(PANE) == behind and sheet.js(f"document.querySelectorAll('#ws .{'qi' if behind == 'queue' else 'tr'}').length") > 3
    assert sheet.js("JSON.stringify(HD.ui.grid())") == grid and not sheet.js("HD.ui.shown('lyrics')")
    assert sheet.js("[...document.querySelectorAll('#mnav [aria-pressed=true]')].map(b => b.dataset.k).join()") == behind
    sheet.finger("#now")
    assert sheet.js(TOOL) == "" and sheet.js(f"{SEEN}('.mtop')") and sheet.errors == []  # with the cover again


def test_a_tool_stays_when_the_phone_is_turned(sheet):
    sheet.js("document.querySelector('#msheet').close(); 1")
    go(sheet, "queue")
    sheet.finger("#now")
    tool(sheet, "queue")
    for size in ((732, 360), (360, 732)):
        sheet.phone(*size)
        sheet.js(STEADY)
        assert sheet.js(TOOL) == "queue" and sheet.js("document.querySelectorAll('.mpage .qi').length") > 2
    sheet.send("Emulation.setTouchEmulationEnabled", enabled=False)
    sheet.size(1400, 850)  # as when a folded phone is opened: each panel has its own place
    sheet.js(STEADY)
    assert sheet.js(TOOL) == "" and sheet.js("document.querySelectorAll('#ws .pane[data-k=queue] .qi').length") > 3 and sheet.errors == []


def test_a_finger_on_a_tool_is_for_the_tool(sheet):
    sheet.js("HD.play(HD.songs, 5); 1")
    tool(sheet, "queue")
    sheet.swipe(".mpage > .pane", -170, 0)
    sheet.swipe(".mpage > .pane", 0, 260, y=.2)
    assert sheet.js(AT) == 5 and sheet.js(OPEN) and sheet.js(TOOL) == "queue"
    sheet.swipe(".msmall", -170, 0)  # the small song is still pushed and pulled
    assert sheet.js(AT) == 6 and sheet.js(OPEN)
    sheet.swipe(".msmall", 0, 260)
    assert not sheet.js(OPEN) and sheet.js(AT) == 6 and sheet.errors == []


def test_the_queue_is_put_in_order_inside_now_playing(sheet):
    tool(sheet, "queue")
    first = sheet.js("HD.state.queue.slice(0, 5).map(s => (s.s ?? s).i)")
    row = sheet.js("[...document.querySelectorAll('.mpage .qi')].findIndex(r => r.at === 1)")
    step = sheet.js("document.querySelector('.mpage .qi').offsetHeight")
    sheet.swipe(".mpage .qi .grip", 0, step * 2, index=row)
    assert sheet.js("HD.state.queue.slice(0, 5).map(s => (s.s ?? s).i)") != first and sheet.js(OPEN)


def test_the_back_of_the_phone_closes_the_tool_first(sheet):
    sheet.js("window.made = []; const C = CloseWatcher; window.CloseWatcher = class extends C { constructor() { super(); made.push(this) } }; 1")
    tool(sheet, "lyrics")
    tool(sheet, "eq")
    sheet.js("made.at(-1).requestClose(); 1")
    assert sheet.js(TOOL) == "" and sheet.js(OPEN) and sheet.js(f"{SEEN}('.mtop')")


def test_a_link_out_of_now_playing_closes_the_tool_too(sheet):
    tool(sheet, "lyrics")
    sheet.finger(".macts button", 3)  # Details
    sheet.js(STEADY)
    assert not sheet.js(OPEN) and sheet.js(PANE) == "details" and not sheet.js("HD.ui.shown('lyrics')")


def test_a_tool_in_a_narrow_window_with_a_mouse(sheet):
    sheet.js("document.querySelector('#msheet').close(); 1")
    sheet.send("Emulation.setTouchEmulationEnabled", enabled=False)
    sheet.size(480, 800)
    sheet.js("document.querySelector('#now').click(); 1")
    sheet.js("document.querySelector('.mnext').click(); 1")
    sheet.js(STEADY)
    left, top, right, bottom = sheet.js(f"{BOX}('.mpage > .pane')")
    assert sheet.js(TOOL) == "queue" and bottom - top >= 250 and left >= 0 and right <= 480 and sheet.js(f"{BOX}('.mctl')")[3] <= 800


# ---- the screen stays on while the words are read
LOCK = """window.locks = []; Object.defineProperty(navigator, 'wakeLock', {configurable: true, value: {request: async () => { const l = {released: false, release() { this.released = true }}; locks.push(l); return l }}});
    window.awake = () => locks.filter(l => !l.released).length; for (const s of HD.songs) s.ly = 1;
    window.LYRICS = Object.fromEntries(HD.songs.map(s => [s.i, 'One\\nTwo']));
    window.sounds = yes => { for (const a of HD.players) { Object.defineProperty(a, 'paused', {value: !yes, configurable: true}); a.onplay?.() } }; 1"""


def test_the_screen_stays_on_with_the_lyrics(phone):
    phone.js(LOCK)
    play(phone)
    phone.js("sounds(true); 1")
    phone.js(STEADY)
    assert phone.js("awake()") == 0  # the songs are in sight
    phone.js("HD.ui.show('lyrics'); 1")
    phone.wait("awake() === 1", 3)
    phone.finger("#now")  # Now playing lies over them
    phone.wait("awake() === 0", 3)
    phone.finger(".macts button")  # and they can be read in there
    phone.wait("awake() === 1", 3)
    phone.finger(".macts button")
    phone.wait("awake() === 0", 3)
    phone.js("document.querySelector('#msheet').close(); 1")
    phone.wait("awake() === 1", 3)
    phone.js("sounds(false); 1")
    phone.wait("awake() === 0", 3)
    phone.js("sounds(true); 1")
    phone.wait("awake() === 1", 3)
    phone.js("locks.at(-1).released = true; document.dispatchEvent(new Event('visibilitychange')); 1")  # the browser takes it back when Oli is not in front
    phone.wait("awake() === 1", 3)
    go(phone, "songs")
    phone.wait("awake() === 0", 3)
    phone.js("HD.sing(); 1")
    phone.wait("awake() === 1", 3)
    phone.js("document.querySelector('#sing').close(); 1")
    phone.wait("awake() === 0", 3)
    assert phone.errors == []


def test_the_screen_may_go_off_without_lyrics_and_on_a_pc(phone):
    phone.js(LOCK)
    phone.js("for (const s of HD.songs) delete s.ly; 1")
    play(phone)
    phone.js("sounds(true); HD.ui.show('lyrics'); 1")
    phone.js(STEADY)
    assert phone.js("locks.length") == 0
    phone.js("for (const s of HD.songs) s.ly = 1; 1")
    phone.send("Emulation.setTouchEmulationEnabled", enabled=False)
    phone.size(1400, 850)
    phone.js("HD.ui.show('lyrics'); sounds(true); 1")
    phone.js(STEADY)
    assert phone.js("locks.length") == 0


# ---- the width of the screen
def test_no_room_is_lost_to_scrollbars(phone):
    for k in ("songs", "albums", "queue", "lists"):
        play(phone)
        go(phone, k)
        assert phone.js("[...document.querySelectorAll('.pane *')].filter(e => /auto|scroll/.test(getComputedStyle(e).overflowY) && e.offsetWidth && e.offsetWidth - e.clientWidth > 2).map(e => e.className || e.id)") == [], k
        assert phone.js("document.documentElement.scrollWidth <= innerWidth")


def test_each_place_at_the_bottom_has_its_own_sign(phone):
    signs = phone.js("[...document.querySelectorAll('#mnav button')].map(b => [...b.querySelectorAll('path')].map(p => p.getAttribute('d')).join())")
    assert len(set(signs)) == 5
    menu = phone.js("(() => { document.querySelector('.tr .rowm').click(); return [...document.querySelectorAll('#menu svg')].map(s => [...s.querySelectorAll('path')].map(p => p.getAttribute('d')).join()) })()")
    assert signs[4] not in menu  # Playlists had the sign of "Add to a playlist"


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
