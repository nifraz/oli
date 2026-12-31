"""The Songs, Albums and Details panels, ratings and favourites."""
import json
from urllib.parse import unquote

import pytest

from build_player import build
from browser import made_up

ROW = ".pane[data-k=songs] .tr"
AASAI = "HD.albums.find(a => a.t === 'Aasai')"
ALAI = "HD.albums.find(a => a.t === 'Alai Payuthey')"
NOW = "HD.state.queue[HD.state.pos]?.t"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def cells(page, column="t"):
    return page.text(f"{ROW} [data-c={column}]")


def selected(page):
    return page.js("HD.selected().map(r => r.s.t)")


def queue(page):
    return page.js("HD.state.queue.map(s => s.t)")


def album(page, title="Aasai"):
    page.js(f"HD.only('al', HD.albums.find(a => a.t === {json.dumps(title)}).p)")


def menu(page):
    return page.menu()


def choose(page, text):
    page.choose(text)


def playing(page, title):
    page.wait(f"{NOW} === {json.dumps(title)} && !HD.audio.paused && HD.audio.currentTime > 0")


def test_opens(page):
    assert cells(page)[:3] == ['</script>\u2028<b>"x"', "Émile’s Tune", "Pulveli"] and cells(page, "a")[0] == "<i>Nobody</i>"
    assert page.text(".pane[data-k=songs] .info") == ["8 songs · 0 min"] and page.errors == []


@pytest.mark.parametrize("minutes,says", [
    (59, "59 min"), (60, "1 h 0 min"), (23 * 60 + 59, "23 h 59 min"), (24 * 60, "1 d"), (27 * 60 + 5, "1 d 3 h"), (7 * 24 * 60, "1 w"),
    (7 * 24 * 60 + 90, "1 w 1 h"), (1007 * 60 + 55, "5 w 6 d 23 h"), (1000 * 7 * 24 * 60, "1,000 w")])
def test_how_long_a_library_is(page, minutes, says):
    """From a day on in weeks, days and hours, without those that are none."""
    page.js(f"HD.songs.forEach((s, i) => {{ s.d = i ? 0 : {minutes * 60} }}); HD.refresh()")
    page.wait(f"document.querySelector('.pane[data-k=songs] .info').textContent === {json.dumps('8 songs · ' + says, ensure_ascii=False)}", 5)


def test_double_click_plays_the_view(page):
    page.js("HD.setPick('c', 'deva')")
    page.tap(ROW, 1, clicks=2)
    playing(page, "Meenamma")
    assert queue(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("HD.state.pos") == 1
    assert page.text(f"{ROW}.now [data-c=t]") == ["Meenamma"]


def test_selection(page):
    page.tap(ROW, 1)
    assert selected(page) == ["Émile’s Tune"]
    page.tap(ROW, 3, shift=True)
    assert selected(page) == ["Émile’s Tune", "Pulveli", "Meenamma"]
    page.tap(ROW, 2, ctrl=True)
    assert selected(page) == ["Émile’s Tune", "Meenamma"] and page.js(f"document.querySelectorAll('{ROW}.sel').length") == 2
    page.tap(ROW, 2)
    page.press("ArrowDown")
    assert selected(page) == ["Meenamma"]
    page.press("ArrowUp", shift=True)
    assert selected(page) == ["Pulveli", "Meenamma"]
    page.press("End")
    assert selected(page) == ["Endrendrum Punnagai"]
    page.press("Home")
    page.press("Enter")
    assert page.js(NOW) == '</script>\u2028<b>"x"' and len(queue(page)) == 8
    page.press("a", ctrl=True)
    assert len(selected(page)) == 8


def test_arrows_scroll(tmp_path, open_page):
    songs = [{"i": str(n), "f": f"{n}.flac", "t": f"S{n:03}", "n": n} for n in range(300)]
    page = open_page(made_up(tmp_path / "x", [{"p": "A", "t": "A", "s": songs}]))
    page.tap(ROW, 0)
    for _ in range(4):
        page.press("PageDown")
    title = selected(page)[0]
    assert title > "S050" and page.js(f"""(() => {{ const r = [...document.querySelectorAll('{ROW}')].find(r => r.classList.contains('sel')).getBoundingClientRect(),
        b = document.querySelector('.pane[data-k=songs] .vs').getBoundingClientRect(); return r.top >= b.top - 1 && r.bottom <= b.bottom + 1 }})()""")


def test_selection_is_kept_while_searching(page):
    page.tap(ROW, 3)
    page.set("#q", "meena")
    assert selected(page) == ["Meenamma"]
    page.set("#q", "pulveli")
    assert selected(page) == []


def test_right_click(page):
    page.js("HD.setPick('c', 'deva')")
    page.tap(ROW, 0)
    page.tap(ROW, 2, shift=True)
    page.tap(ROW, 1, button="right")
    got = menu(page)
    assert got[0] == "Play 3 songs" and {"Play next", "Add to the queue", "Add to a playlist", "5 stars", "Clear rating",
                                         "Album: Aasai", "Composer: Deva", "Singer: Unnikrishnan"} <= set(got)
    page.key("Escape")
    page.tap(ROW, 1, button="right")
    choose(page, "Play next")
    assert queue(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    page.js("HD.setPick('c', null)")
    page.tap(ROW, 0, button="right")
    assert menu(page)[0] == "Play" and selected(page) == ['</script>\u2028<b>"x"']


def test_menu_from_the_keyboard(page):
    page.tap(ROW, 2)
    page.js("document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'ContextMenu', bubbles: true, cancelable: true}))")
    assert "Album: Aasai" in menu(page)
    page.key("Escape")
    assert page.js("document.activeElement.className") == "vs"


def test_song_menu_and_whole_list(page):
    page.js(f"HD.play({ALAI}.s, 0); HD.audio.pause()")
    album(page)
    page.tap(ROW, 0, button="right")
    choose(page, "Play next")
    assert queue(page)[1] == "Pulveli" and page.js("document.querySelector('#menu')") is None
    page.click(".pane[data-k=songs] .add")
    choose(page, "Add to the queue")
    assert queue(page)[-3:] == ["Pulveli", "Meenamma", "Shockadikkudhu"]


def test_play_and_shuffle_the_list(page):
    album(page)
    page.click(".pane[data-k=songs] .play")
    playing(page, "Pulveli")
    page.click("#pp")
    assert page.js("HD.audio.paused") is True and page.js("document.title").startswith("Pulveli")
    page.click(".pane[data-k=songs] .shuffle")
    assert sorted(queue(page)) == ["Meenamma", "Pulveli", "Shockadikkudhu"] and page.js("HD.state.shuffle") == "songs"
    page.click(".pane[data-k=songs] .play")
    assert queue(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("HD.state.shuffle") == ""


def test_play_button_with_nothing_playing(page):
    album(page)
    page.tap(ROW, 1)
    page.click("#pp")
    playing(page, "Meenamma")


HEAD = ".pane[data-k=songs] .hd > div"


def heads(page):
    return [x.strip(" ▴▾") for x in page.text(HEAD)]


def test_columns(page):
    page.table()
    assert heads(page) == ["Album", "Title", "Singers", "Composer", "Year", "Time", "Rating", "Favourite"]
    page.click(".pane[data-k=songs] .columns")
    choose(page, "Genre")
    page.click(".pane[data-k=songs] .columns")
    choose(page, "✓Composer")
    page.tap(f"{HEAD} > button", 1, button="right")
    choose(page, "Move left")
    page.drag(f"{HEAD} > button", 3, f"{HEAD} > button", 0, x=.1)
    assert heads(page) == ["Year", "Title", "Album", "Singers", "Time", "Rating", "Favourite", "Genre"]
    wide = page.js(f"document.querySelectorAll('{HEAD}')[1].offsetWidth")
    x, y = page.at(f"{HEAD} > i", 1)
    page.drag_by(x, y, 40, 0)
    assert abs(page.js(f"document.querySelectorAll('{HEAD}')[1].offsetWidth") - wide - 40) <= 3
    assert page.js(f"document.querySelector('{ROW}').children[1].offsetWidth === document.querySelectorAll('{HEAD}')[1].offsetWidth")
    page.click(f"{HEAD} > button", 1)
    page.reload()
    assert heads(page) == ["Year", "Title", "Album", "Singers", "Time", "Rating", "Favourite", "Genre"]
    assert abs(page.js(f"document.querySelectorAll('{HEAD}')[1].offsetWidth") - wide - 40) <= 3
    assert page.text(HEAD)[1] == "Title ▴" and cells(page)[1:3] == ["Émile’s Tune", "Endrendrum Punnagai"]


def test_last_column_stays(page):
    page.table()
    for name in ["Album", "Title", "Singers", "Composer", "Year", "Time", "Rating", "Favourite"]:
        page.click(".pane[data-k=songs] .columns")
        choose(page, "✓" + name)
    assert heads(page) == ["Favourite"]


def test_every_column_sorts(page):
    for key in page.js("Object.keys(HD.COLUMNS)"):
        for _ in range(2):
            page.js(f"HD.sortBy('{key}')")
            assert page.js("HD.view.length") == 8, key
    assert page.errors == []


def test_numbers_of_discs(page):
    album(page, "Alai Payuthey")
    page.click(".pane[data-k=songs] .columns")
    choose(page, "Number")
    assert cells(page, "n") == ["1", "2", "2.03"]


def test_rating(page):
    page.table()
    page.tap(ROW, 2)
    page.press("4")
    song = page.js("HD.songs.find(s => s.t === 'Pulveli').i")
    assert page.js("HD.store.get('rate')") == {song: 4} and page.js("HD.store.get('fav', [])") == []
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    count = "[...document.querySelectorAll('{0} .st')].map(s => s.querySelectorAll('.y').length)"
    assert page.js(count.format("#marks")) == [4] == page.js(count.format("#det")) and page.js(count.format(ROW))[2] == 4
    page.click("#marks .st button", 1)
    assert page.js("HD.store.get('rate')") == {song: 2} and page.js(count.format("#det")) == [2]
    page.click(f"{ROW}:nth-child(3) .st button", 1)
    assert page.js("HD.store.get('rate')") == {}
    page.reload()
    page.js("HD.rate(HD.songs.slice(0, 2), 5)")
    page.reload()
    assert len(page.js("HD.store.get('rate')")) == 2 and [c["n"] for c in page.js("HD.counts('rate')")] == [2, 6]


def test_albums_panel(page):
    page.tab("Albums")
    assert page.text(".al .t") == ["A #1; 100% (x)", "Aasai", "Alai Payuthey"] and page.text(".pane[data-k=albums] .info") == ["3 albums"]
    page.tap(".al", 1)
    assert cells(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"] and page.js("document.querySelectorAll('.al')[1].classList.contains('on')")
    page.tap(".al", 1)
    assert len(cells(page)) == 8
    page.js("new Promise(r => setTimeout(r, 600))")
    page.tap(".al", 2, clicks=2)
    playing(page, "Snehithane")
    assert len(queue(page)) == 3 and len(cells(page)) == 3


def test_album_size_and_order(page):
    page.tab("Albums")
    across = "new Set([...document.querySelectorAll('.al')].map(a => a.getBoundingClientRect().left)).size"
    page.set(".pane[data-k=albums] input[type=range]", 230)
    few = page.js(across)
    page.set(".pane[data-k=albums] input[type=range]", 90)
    assert page.js(across) >= few and page.js("document.querySelector('.al').offsetWidth") < 230
    small = page.js("document.querySelector('.al').offsetWidth")
    page.set(".pane[data-k=albums] select", "Newest first")
    assert page.text(".al .t") == ["Alai Payuthey", "Aasai", "A #1; 100% (x)"]
    page.reload()
    assert page.text(".al .t")[0] == "Alai Payuthey" and page.js("document.querySelector('.al').offsetWidth") == small


def test_album_menu_and_keys(page):
    page.tab("Albums")
    page.tap(".al", 1, button="right")
    assert menu(page)[0] == "Play 3 songs"
    choose(page, "Add to the queue")
    assert len(queue(page)) == 3
    page.js("document.querySelectorAll('.al')[0].focus()")
    page.press("ArrowRight")
    assert page.js("document.activeElement.querySelector('.t').textContent") == "Aasai"


def test_album_sorts(tmp_path, open_page):
    albums = [{"p": p, "t": t, "y": y, "m": m, "s": [{"i": p, "f": "1.flac", "t": "S"}]} for p, t, y, m in
              (("a", "Beta", "1990", 5), ("b", "alpha", "", 9), ("c", "Gamma 10", "2001", 1), ("d", "Gamma 9", "1985", 2))]
    page = open_page(made_up(tmp_path / "x", albums))
    page.tab("Albums")
    got = {}
    for name in page.text(".pane[data-k=albums] select option"):
        page.set(".pane[data-k=albums] select", name)
        got[name] = page.text(".al .t")
    assert got == {"A to Z": ["alpha", "Beta", "Gamma 9", "Gamma 10"], "Newest first": ["Gamma 10", "Beta", "Gamma 9", "alpha"],
                   "Oldest first": ["Gamma 9", "Beta", "Gamma 10", "alpha"], "Recently added": ["alpha", "Beta", "Gamma 9", "Gamma 10"]}


def test_many_albums_draw_few_tiles(tmp_path, open_page):
    albums = [{"p": f"{n}", "t": f"A{n:04}", "s": [{"i": str(n), "f": "1.flac", "t": "S"}]} for n in range(2000)]
    page = open_page(made_up(tmp_path / "x", albums))
    page.tab("Albums")
    page.js("document.querySelector('.pane[data-k=albums] .vs').scrollTop = 1e9")
    page.wait("[...document.querySelectorAll('.al .t')].at(-1).textContent === 'A1999'")
    assert page.js("document.querySelectorAll('.al').length") < 250


def test_details(page):
    page.tap(ROW, 3)
    assert page.text("#det h3") == ["Meenamma"]
    facts = page.js("Object.fromEntries([...document.querySelectorAll('#det dd .part')].map(e => [e.dataset.n, e.textContent]))")
    assert (facts["Singers"], facts["Music"], facts["Label"], facts["Played"]) == ("S. P. Balasubrahmanyam, K. S. Chithra", "Deva", "Pyramid", "Never")
    assert (facts["Quality"], facts["Length"]) == ("16-bit / 44.1 kHz", "0:01") and facts["Folder"] == "Tamil/1990s/Aasai (1995)"
    page.wait("document.querySelector('#det img')?.naturalWidth === 64")
    page.js(f"HD.play({ALAI}.s, 1); HD.audio.pause()")
    page.wait("document.querySelector('#det h3')?.textContent === 'Pachai Nirame'")  # it follows with the next picture that the browser draws
    page.js(f"HD.about({AASAI}.s[1]); [...document.querySelectorAll('#det .nm')].find(b => b.textContent === 'K. S. Chithra').click()")
    assert sorted(page.js("HD.view.map(r => r.s.t)")) == ["Meenamma", "Émile’s Tune"]


def test_covers(own_library, open_page):
    (own_library.parent / "Tamil/1990s/Aasai (1995)/cover.jpg").unlink()
    page = open_page(own_library)
    page.js(f"HD.about({AASAI}.s[1])")
    page.wait("!document.querySelector('#det img')")
    assert page.text("#det .cov") == ["A"]


def test_album_names_and_people_filter(page):
    page.js("HD.only('a', 'K. S. Chithra')")
    assert page.text(".pane[data-k=songs] .info") == ["2 songs · 0 min"] and cells(page) == ["Émile’s Tune", "Meenamma"]
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    page.js("[...document.querySelectorAll('#now .nm')].find(b => b.textContent === 'Unnikrishnan').click()")
    assert cells(page) == ["Pulveli"]
    page.js("[...document.querySelectorAll('#now .nm')].find(b => b.textContent === 'Aasai').click()")
    assert len(cells(page)) == 3
    page.js("[...document.querySelectorAll('#det .nm')].find(b => b.textContent === 'Deva').click()")
    assert page.text("#chips button") == ["Composer: Deva", "About Deva"]


def hearts(page, where):
    return page.js(f"[...document.querySelectorAll('{where} .hrt')].map(b => b.getAttribute('aria-pressed'))")


def test_favourite(page):
    album(page)
    page.click(f"{ROW} .hrt", 0)
    assert hearts(page, ROW) == ["true", "false", "false"]
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    assert hearts(page, "#marks") == ["true"] == hearts(page, "#det")
    page.click("#marks .hrt")
    assert hearts(page, ROW)[0] == "false" and page.js("HD.store.get('fav', [])") == []


def test_favourite_from_the_menu(page):
    page.tap(ROW, 2)
    page.tap(ROW, 3, shift=True)
    page.tap(ROW, 3, button="right")
    choose(page, "Add to favourites")
    assert len(page.js("HD.store.get('fav')")) == 2
    page.tap(ROW, 3, button="right")
    choose(page, "Remove from favourites")
    assert page.js("HD.store.get('fav')") == []


def test_favourite_survives_move(own_library, open_page):
    page = open_page(own_library)
    page.js("HD.favourite(HD.songs.find(s => s.t === 'Pulveli')); HD.rate([HD.songs.find(s => s.t === 'Pulveli')], 3)")
    old, new = own_library.parent / "Tamil/1990s/Aasai (1995)", own_library.parent / "Tamil/1990s/Aasai - Deva (1995)"
    old.rename(new)
    build(own_library.parent, progress=lambda *_: None)
    page.reload()
    album(page)
    assert hearts(page, ROW) == ["true", "false", "false"] and page.js(f"document.querySelectorAll('{ROW} .st .y').length") == 3


def test_broken_song(own_library, open_page):
    (own_library.parent / "Tamil/1990s/Aasai (1995)/02 - s.flac").write_bytes(b"nope")
    page = open_page(own_library)
    album(page)
    page.js("window.said = []; const say = HD.say; HD.say = t => { said.push(t); say(t) }")
    page.js(f"HD.play({AASAI}.s, 1)")
    playing(page, "Shockadikkudhu")
    assert page.js("said") == ["Cannot play Meenamma. Skipping it."] and page.text(f"{ROW}.bad [data-c=t]") == ["Meenamma"]


def test_missing_data(own_library, open_page):
    (own_library.parent / "_Player/library.js").unlink()
    page = open_page(own_library)
    assert "build_player.py" in page.text("#ws")[0] and page.errors == []


def test_clicking_the_song_that_just_finished(page):
    album(page)
    page.js(f"HD.play({AASAI}.s, 2)")
    page.wait("HD.audio.ended")
    page.tap(ROW, 2, clicks=2)
    page.wait("!HD.audio.ended && HD.audio.currentTime > 0")
    assert page.js(NOW) == "Shockadikkudhu"


def test_clicking_a_paused_song_resumes_and_keeps_the_queue(page):
    album(page)
    page.js(f"HD.play({AASAI}.s, 0); HD.addToQueue([{ALAI}.s[0]])")
    page.wait("HD.audio.currentTime > .2")
    page.js("HD.toggle()")
    at = page.js("HD.audio.currentTime")
    page.tap(ROW, 0, clicks=2)
    assert page.js("HD.audio.currentTime") >= at > 0 and len(queue(page)) == 4


def test_clicking_the_current_song_in_another_list(page):
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.loop = true; HD.addToList('Rain', [{ALAI}.s[0], {AASAI}.s[0], {ALAI}.s[1]]); HD.setSource({{kind: 'list', name: 'Rain'}})")
    page.wait("HD.audio.currentTime > 0")
    page.js("HD.toggle()")
    page.tap(ROW, 1, clicks=2)
    assert queue(page) == ["Snehithane", "Pulveli", "Pachai Nirame"] and page.js("HD.audio.paused") is False


def test_search_albums(page):
    page.tab("Albums")
    for words, want in [("a r rahman", ["Alai Payuthey"]), ("subrahman", ["Aasai"]), ("chithra", ["A #1; 100% (x)", "Aasai"]), ("sargam deva", ["Alai Payuthey"]), ("zzqq", [])]:
        page.set("#q", words)
        assert page.text(".al .t") == want, words
    page.wait("!document.querySelector('.pane:is([data-k=songs],[data-k=albums]) .none:not([hidden])').textContent.includes('Looking')")  # first it looks in the lyrics
    assert page.text(".pane[data-k=albums] .none:not([hidden]) p") == ["Nothing matches “zzqq”."]


def test_selection_belongs_to_one_list(page):
    page.tap(ROW, 0)
    page.js("HD.addToList('Rain', HD.songs.slice(0, 3)); HD.setSource({kind: 'list', name: 'Rain'})")
    assert selected(page) == []
    page.tap(ROW, 0)
    page.click("#hid")
    page.js("HD.setSource({kind: 'library'})")
    assert selected(page) == []


def test_clicking_a_half_hidden_row_does_not_scroll(tmp_path, open_page):
    """Otherwise the second click of a double-click lands on another song."""
    songs = [{"i": str(n), "f": f"{n}.flac", "t": f"S{n:03}", "n": n} for n in range(300)]
    page = open_page(made_up(tmp_path / "x", [{"p": "A", "t": "A", "s": songs}]))
    page.table()
    box = "document.querySelector('.pane[data-k=songs] .vs')"
    page.js(f"{box}.scrollTop = 100; new Promise(requestAnimationFrame)")
    x, y = page.js(f"(() => {{ const r = {box}.getBoundingClientRect(); return [r.left + 60, r.top + 3] }})()")
    for n in (1, 2):
        for kind in ("mousePressed", "mouseReleased"):
            page._mouse(kind, x, y, button="left", clickCount=n)
    assert page.js(f"{box}.scrollTop") == 100 and selected(page) == ["S003"] and page.js(NOW) == "S003"


def test_keyboard_keeps_its_place(page):
    page.js("document.querySelectorAll('.fr .cut')[1].focus()")
    page.press("Enter")
    assert page.js("[document.activeElement.textContent, HD.view.length]") == ["A. R. Rahman", 3]
    page.js(f"document.querySelectorAll('{HEAD} > button')[1].focus()")
    page.press("Enter")
    assert page.js("document.activeElement.textContent") == "Title ▴"


def opened(page):
    """What the page asked the browser to open and to copy."""
    return page.js("[window.asked, window.copied]")


@pytest.fixture
def asks(page):
    page.js("window.open = u => { window.asked = u }; navigator.clipboard.writeText = async t => { window.copied = t }")
    return page


def test_open_folder(asks, library):
    page = asks
    page.js("HD.setWords('emile')")
    page.tap(ROW, 0, button="right")
    choose(page, "Open folder")
    folder = library.parent / "Tamil/2010s/A #1; 100% (x)"  # the characters that go wrong in links
    assert folder.is_dir() and unquote(opened(page)[0]) == unquote(folder.as_uri()) + "/"
    page.tap(ROW, 0, button="right")
    choose(page, "Copy folder path")
    assert opened(page)[1] == str(folder)


def test_copy_file_paths(asks, library):
    page, aasai = asks, library.parent / "Tamil/1990s/Aasai (1995)"
    page.js("HD.setPick('c', 'deva')")
    page.tap(ROW, 1, button="right")
    choose(page, "Copy file path")
    assert opened(page)[1] == str(aasai / "02 - s.flac") and (aasai / "02 - s.flac").is_file()
    page.press("a", ctrl=True)
    page.tap(ROW, 1, button="right")
    choose(page, "Copy 3 file paths")
    assert opened(page)[1].split("\r\n") == [str(aasai / f"0{n} - s.flac") for n in (1, 2, 3)]


def test_open_folder_from_album_queue_and_filter(asks, library):
    page, aasai = asks, library.parent / "Tamil/1990s/Aasai (1995)"
    page.js(f"HD.play({AASAI}.s, 0); HD.audio.pause()")
    page.tap(".pane[data-k=queue] .qi", 0, button="right")
    choose(page, "Copy folder path")
    assert opened(page)[1] == str(aasai)
    page.js("HD.ui.show('albums')")
    page.js("[...document.querySelectorAll('.pane[data-k=albums] .al')].find(a => a.textContent.includes('Alai'))"
            ".dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 300, clientY: 200}))")
    choose(page, "Copy folder path")
    assert opened(page)[1] == str(library.parent / "Tamil/2000s/Alai Payuthey (2000)")
    page.click(".addfilter")
    choose(page, "Folder")
    page.js("[...document.querySelectorAll('.pane[data-k=filter] .fr')].find(r => r.textContent.startsWith('Tamil'))"
            ".dispatchEvent(new MouseEvent('contextmenu', {bubbles: true, cancelable: true, clientX: 100, clientY: 200}))")
    choose(page, "Open folder")
    assert opened(page)[0].rstrip("/") == (library.parent / "Tamil").as_uri()


def test_no_folder_for_songs_of_several(asks):
    page = asks
    page.tap(ROW, 0)
    page.press("a", ctrl=True)
    page.tap(ROW, 1, button="right")
    assert "Open folder" not in menu(page)


def test_changing_many_ratings_can_be_undone(page):
    page.js("HD.rate([HD.songs[0]], 5); HD.rate([HD.songs[1]], 2)")
    before = page.js("HD.store.get('rate')")
    page.tap(ROW, 0)
    page.press("a", ctrl=True)
    for key, said in (("0", "Took the rating off 8 songs."), ("3", "Rated 8 songs.")):
        page.press(key)
        assert page.js("HD.store.get('rate')") != before and page.text("#msg")[0].startswith(said)
        page.js("HD.favourite(HD.songs[3])")  # undoing the ratings leaves this alone
        page.click("#msg button")
        assert page.js("HD.store.get('rate')") == before
    page.js("document.querySelector('#msg').hidden = true; HD.rate([HD.songs[0]], 1)")
    assert page.js("document.querySelector('#msg').hidden")  # one song needs no message


def test_removing_many_favourites_can_be_undone(page):
    page.js("HD.favourite(HD.songs[0]); HD.favourite(HD.songs[2]); HD.setSource({kind: 'smart', name: 'Favourites'})")
    page.tap(ROW, 0)
    page.press("a", ctrl=True)
    page.tap(ROW, 0, button="right")
    choose(page, "Remove from favourites")
    assert page.js("HD.store.get('fav')") == [] and page.text("#msg")[0].startswith("Removed 2 songs from favourites.")
    page.js("HD.favourite(HD.songs[4])")
    page.click("#msg button")
    assert sorted(page.js("HD.store.get('fav')")) == sorted(page.js("[0, 2, 4].map(n => HD.songs[n].i)"))


def test_selection_does_not_move_to_other_songs(page):
    page.js("for (const n of [0, 1, 2]) HD.favourite(HD.songs[n]); HD.setSource({kind: 'smart', name: 'Favourites'})")
    page.tap(ROW, 1)
    chosen = page.js("HD.selected().map(r => r.s.t)")
    page.js("HD.favourite(HD.view[0].s)")
    assert page.js("HD.selected().map(r => r.s.t)") == chosen
    page.js("HD.addToList('Rain', HD.songs.slice(0, 3)); HD.setSource({kind: 'list', name: 'Rain'})")
    page.tap(ROW, 1)
    page.js("HD.store.change('lists', () => [])")
    assert page.js("[HD.query.source.kind, HD.selected().length]") == ["library", 0]


@pytest.mark.parametrize("width", [360, 480, 600, 900, 1100, 1400])
def test_long_title_leaves_room_in_the_player_bar(page, width):
    page.size(width, 800)
    page.js("HD.songs[0].t = 'A very long title that goes on '.repeat(6); HD.play(HD.songs, 0)")
    page.wait("!!document.querySelector('#now b')")
    found = page.js("""(() => { const box = q => document.querySelector(q).getBoundingClientRect(), apart = (a, b) => a.right <= b.left + 1 || b.right <= a.left + 1 || a.bottom <= b.top + 1 || b.bottom <= a.top + 1;
        const heart = box('#marks .hrt'), words = box('#now>div:not(.cov)'), marks = box('#marks');
        return [...['#btns', '#end'].map(q => apart(heart, box(q))), words.right <= marks.left + 1, words.width > 40, heart.width > 20] })()""")
    assert found == [True] * 5
