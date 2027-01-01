"""What the Songs panel shows: search words, filters, folders and sort order."""
import json
import shutil

import pytest

from build_player import build
from browser import made_up


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def titles(page):
    return page.js("HD.view.map(r => r.s.t)")


def pick(page, kind, key, add=False):
    page.js(f"HD.setPick({json.dumps(kind)}, {json.dumps(key)}, {json.dumps(add)})")


def counts(page, kind):
    return [(c["name"], c["n"]) for c in page.js(f"HD.counts({json.dumps(kind)})")]


def rows(page, section=0):
    """(name, count) of one filter list on screen, without its All row."""
    return [tuple(x) for x in page.js(f"[...document.querySelectorAll('.sec')[{section}].querySelectorAll('.fr:not(.all)')]"
                                      ".map(r => [r.querySelector('.cut').textContent, r.querySelector('.num').textContent])")]


def choose_filter(page, kind, section=0):
    page.js(f"(() => {{ const s = document.querySelectorAll('.sec select')[{section}]; s.value = {json.dumps(kind)}; s.dispatchEvent(new Event('change')) }})()")


def click_row(page, name, section=0, ctrl=False):
    page.js(f"[...document.querySelectorAll('.sec')[{section}].querySelectorAll('.fr')].find(r => r.querySelector('.cut').textContent === {json.dumps(name)})"
            f".querySelector('.cut').dispatchEvent(new MouseEvent('click', {{bubbles: true, ctrlKey: {json.dumps(ctrl)}}}))")


def remove_list(page, name):
    page.click(".pane[data-k=filter] .more")
    assert "Remove a list" in page.menu()
    page.choose(name)


def test_filters_combine(page):
    pick(page, "c", "deva")
    assert titles(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    pick(page, "dec", "2000s")
    assert titles(page) == []
    pick(page, "c", "a r rahman", add=True)
    assert titles(page) == ["Snehithane", "Pachai Nirame", "Endrendrum Punnagai"]
    pick(page, "dec", None)
    assert len(titles(page)) == 6
    pick(page, "c", "deva", add=True)
    assert len(titles(page)) == 3
    pick(page, "c", "a r rahman")
    assert len(titles(page)) == 8


def test_filters_by_clicking(page):
    assert rows(page) == [("A. R. Rahman", "3"), ("Deva", "3")] and rows(page, 1) == [("2000s", "3"), ("1990s", "3")]
    click_row(page, "Deva")
    assert len(titles(page)) == 3 and rows(page) == [("A. R. Rahman", "3"), ("Deva", "3")] and rows(page, 1) == [("1990s", "3")]
    click_row(page, "A. R. Rahman", ctrl=True)
    assert len(titles(page)) == 6 and page.text(".fr.on .cut") == ["A. R. Rahman", "Deva", "All"]
    click_row(page, "All")
    assert len(titles(page)) == 8


def test_counts_ignore_own_filter(page):
    pick(page, "c", "deva")
    assert counts(page, "c") == [("A. R. Rahman", 3), ("Deva", 3)]
    assert counts(page, "dec") == [("1990s", 3)]


def test_every_filter(page):
    page.js("HD.setPick('c', 'deva')")
    got = {k: counts(page, k) for k in page.js("Object.keys(HD.FILTERS)")}
    assert list(got) == "c a l dir act dec y lang g q lab mood rate fav heard folder al".split()
    assert (got["y"], got["lang"], got["g"], got["q"]) == ([("1995", 3)], [("Tamil", 3)], [("Soundtrack", 3)], [("16-bit / 44.1 kHz", 3)])
    assert (got["lab"], got["rate"], got["al"], got["dir"], got["act"]) == ([("Pyramid", 3)], [("Not rated", 3)], [("Aasai", 3)], [], []) and got["mood"] == [("Not measured", 3)]


def test_language_of_other(tmp_path, open_page):
    album = lambda p: {"p": p, "t": p, "s": [{"i": p, "f": "1.flac", "t": "S"}]}
    page = open_page(made_up(tmp_path / "x", [album("Other/Hindi/1990s/A"), album("Tamil/1990s/B"), album("Other/C"), album("Loose")]))
    assert sorted(counts(page, "lang")) == [("C", 1), ("Hindi", 1), ("Loose", 1), ("Tamil", 1)]


def test_search_inside_filter(page):
    pick(page, "c", "deva")
    page.set("#q", "meena")
    assert titles(page) == ["Meenamma"]


SEARCHES = [
    ("a r rahman", 3), ("AR Rahman", 3), ("rahman sargam", ["Snehithane"]), ("rahman", 3), ("subrahman", ["Meenamma"]),
    ("chithra aasai", ["Meenamma"]), ("emile", ["Émile’s Tune"]), ("1995", 3), ("sargam deva", ["Snehithane"]), ("sargamm", ["Snehithane"]), ("qqqq", 0), ("  ", 8), ("...", 8)]


def test_search(page):
    for words, want in SEARCHES:
        page.set("#q", words)
        got = titles(page)
        assert (got if isinstance(want, list) else len(got)) == want, words
        if not got:
            page.wait("!document.querySelector('.pane:is([data-k=songs],[data-k=albums]) .none:not([hidden])').textContent.includes('Looking')")  # first it looks in the lyrics
            assert page.text(".pane[data-k=songs] .none:not([hidden]) p") == [f"Nothing matches “{words}”."]


def test_search_songs(page):
    page.set("#q", "aasai")
    page.js("HD.sortBy('t')")
    assert titles(page) == ["Meenamma", "Pulveli", "Shockadikkudhu"]


def test_search_brings_up_the_songs(page):
    page.tab("Now playing")
    page.set("#q", "aasai")
    assert page.js("HD.ui.shown('songs')") and page.text("#tabs [aria-selected=true]") == ["Library"]


def test_folder_tree(tmp_path, open_page):
    album = lambda p: {"p": p, "t": p, "s": [{"i": p, "f": "1.flac", "t": p}]}
    page = open_page(made_up(tmp_path / "x", [album(p) for p in ("T/1990s/A", "T/1990s x/B", "T/1990s/C", "")]))
    choose_filter(page, "folder")
    assert rows(page) == [("Top folder", "1"), ("T", "3")]
    page.click(".fr .tog")
    assert rows(page) == [("Top folder", "1"), ("T", "3"), ("1990s", "2"), ("1990s x", "1")]
    click_row(page, "1990s")
    assert titles(page) == ["T/1990s/A", "T/1990s/C"]
    page.click(".fr .tog")
    assert rows(page) == [("Top folder", "1"), ("T", "3")]
    click_row(page, "Top folder")
    assert titles(page) == [""]


def test_folders(page):
    choose_filter(page, "folder")
    assert rows(page) == [("Tamil", "8")]
    page.click(".fr .tog")
    assert [r[0] for r in rows(page)] == ["Tamil", "1990s", "2000s", "2010s"]
    click_row(page, "1990s")
    assert titles(page) == ["Pulveli", "Meenamma", "Shockadikkudhu"]


def test_only(page):
    page.js("HD.setWords('rahman')")
    page.tab("Now playing")
    page.js("HD.only('c', 'Deva')")
    assert page.text("#tabs [aria-selected=true]") == ["Library"] and len(titles(page)) == 3
    assert page.js("document.querySelector('#q').value") == "" and page.text(".fr.on .cut")[0] == "Deva"


def test_only_without_a_songs_panel_anywhere(page):
    page.js("HD.ui.remove(1); HD.ui.remove(0); HD.only('c', 'Deva')")
    assert page.js("HD.ui.shown('songs')") and len(titles(page)) == 3


def test_filter_lists(page):
    page.click(".pane[data-k=filter] .addfilter")
    page.js("[...document.querySelectorAll('#menu button')].find(b => b.textContent === 'Singer').click()")
    assert page.js("[...document.querySelectorAll('.sec select')].map(s => s.value)") == ["c", "dec", "a"]
    choose_filter(page, "y", 1)
    remove_list(page, "Composer")
    page.reload()
    assert page.js("[...document.querySelectorAll('.sec select')].map(s => s.value)") == ["y", "a"]
    remove_list(page, "Year")
    page.click(".pane[data-k=filter] .more")
    assert "Remove a list" not in page.menu()  # the last one stays


def test_removing_a_filter_list_frees_its_songs(page):
    click_row(page, "Deva")
    remove_list(page, "Composer")
    assert len(titles(page)) == 8


ROW = ".sec:first-of-type .fr"  # All, A. R. Rahman, Deva
PICKED = "Object.fromEntries(Object.entries(HD.query.pick).map(([k, v]) => [k, [...v]]))"
QUEUE = "HD.state.queue.map(s => s.t)"
DEVA = ["Pulveli", "Meenamma", "Shockadikkudhu"]


def test_a_double_click_filters_and_plays(page):
    page.tap(ROW, 2, clicks=2)
    assert page.js(PICKED) == {"c": ["deva"]} and page.js(QUEUE) == DEVA and page.js("HD.state.pos") == 0
    page.wait("!HD.audio.paused")
    page.js("new Promise(r => setTimeout(r, 600))")
    assert page.js(PICKED) == {"c": ["deva"]}  # nothing lets go of it afterwards
    page.tap(ROW, 1, clicks=2)
    assert page.js(PICKED) == {"c": ["a r rahman"]} and len(page.js(QUEUE)) == 3 and page.errors == []


def test_a_double_click_goes_by_the_other_filters(page):
    pick(page, "a", "hariharan")
    page.tap(ROW, 1, clicks=2)
    assert page.js(PICKED) == {"a": ["hariharan"], "c": ["a r rahman"]} and page.js(QUEUE) == titles(page) and 0 < len(titles(page)) < 3


def test_a_double_click_on_what_is_picked_keeps_it(page):
    click_row(page, "Deva")
    page.js("window.most = 0; const real = HD.refresh; HD.refresh = (...k) => { most = Math.max(most, HD.view.length); real(...k) }")
    page.tap(ROW, 2, clicks=2)
    assert page.js(PICKED) == {"c": ["deva"]} and page.js(QUEUE) == DEVA and page.js("most") <= 3  # the whole library did not flash by


def test_one_click_picks_at_once_and_lets_go_a_moment_later(page):
    page.tap(ROW, 2)
    assert page.js(PICKED) == {"c": ["deva"]}
    page.js("new Promise(r => setTimeout(r, 600))")
    page.tap(ROW, 2)
    page.wait("!HD.query.pick.c")
    assert len(titles(page)) == 8 and page.js(QUEUE) == []
    page.js("new Promise(r => setTimeout(r, 600))")
    page.tap(ROW, 2)
    page.tap(ROW, 1)  # quickly after each other, but not the same name
    assert page.js(PICKED) == {"c": ["a r rahman"]} and page.js(QUEUE) == []


def test_a_double_click_on_all_or_on_one_of_several(page):
    pick(page, "dec", "1990s")
    click_row(page, "Deva")
    page.tap(ROW, 0, clicks=2)
    assert page.js(PICKED) == {"dec": ["1990s"]} and page.js(QUEUE) == titles(page)
    pick(page, "dec", None)
    click_row(page, "Deva")
    click_row(page, "A. R. Rahman", ctrl=True)
    page.tap(ROW, 2, clicks=2)
    assert page.js(PICKED) == {"c": ["deva"]} and page.js(QUEUE) == DEVA


def test_a_double_click_on_one_that_was_left_out(page):
    page.js("HD.leaveOut('c', 'deva')")
    page.tap(ROW, 2, clicks=2)
    assert page.js("[Object.keys(HD.query.not).length, HD.view.length]") == [0, 3] and page.js(QUEUE) == DEVA


def test_a_double_click_with_shuffle_begins_anywhere(page):
    page.click("#shuf")
    assert page.js("HD.state.shuffle") == "songs"
    firsts = set()
    for r in (.1, .9):
        page.js(f"Math.random = () => {r}")
        page.tap(ROW, 2, clicks=2)
        firsts.add(page.js("HD.state.queue[HD.state.pos].t"))
        assert sorted(page.js(QUEUE)) == sorted(DEVA) and page.js("HD.state.shuffle") == "songs"
        page.js("new Promise(r => setTimeout(r, 600))")
    assert firsts == {"Pulveli", "Shockadikkudhu"}


def test_clear_a_filter(page):
    """The cross in the heading takes the filter off. It took the whole list away before."""
    seen = "[...document.querySelectorAll('.sec .clear_')].map(b => b.checkVisibility())"
    name = "(s => s.selectedOptions[0].textContent)(document.querySelector('.sec select'))"
    page.size(2200, 900)
    assert page.js(seen) == [False, False] and page.js(name) == "Composer"
    click_row(page, "Deva")
    assert page.js(seen) == [True, False] and page.js(name) == "Composer: Deva"
    click_row(page, "A. R. Rahman", ctrl=True)
    assert page.js(name) == "Composer: 2 picked"
    page.click(".sec .clear_")
    assert len(titles(page)) == 8 and page.js(seen) == [False, False] and page.js(name) == "Composer" and len(page.text(".sec select")) == 2
    page.js("HD.leaveOut('c', 'deva')")
    assert page.js(name) == "Composer: not Deva"
    page.size(1300, 900)
    page.js("HD.refresh('filter')")
    assert page.js(name) == "Not Deva"  # where there is no room for both
    page.tap(".sec select")
    assert page.js(name) == "Composer"  # in the open menu it is the name of the list
    page.press("Escape")
    page.js("document.activeElement.blur()")
    assert page.js(name) == "Not Deva"
    page.click(".sec .clear_")
    assert len(titles(page)) == 8
    page.set("#q", "90s")  # a word that is a filter goes too
    page.click(".sec .clear_", 1)
    assert len(titles(page)) == 8 and page.js("document.querySelector('#q').value") == ""


AT = "[document.activeElement.textContent, !!document.activeElement.closest('.fr')]"


def test_the_keyboard_in_a_list(page):
    page.js("[...document.querySelectorAll('.sec:first-of-type > div:first-child button')].filter(b => b.checkVisibility()).at(-1).focus()")
    page.press("Tab")
    assert page.js(AT) == ["All", True]
    volume = page.js("document.querySelector('#vol').value")
    page.press("ArrowDown")
    page.press("ArrowDown")
    assert page.js(AT) == ["Deva", True]
    page.press("ArrowDown")
    assert page.js(AT) == ["Deva", True] and page.js("document.querySelector('#vol').value") == volume
    page.press(" ")
    assert page.js(PICKED) == {"c": ["deva"]} and page.js(AT) == ["Deva", True] and page.js(QUEUE) == []
    page.press("Home")
    assert page.js(AT) == ["All", True]
    page.press("ArrowDown")
    page.press("Enter")
    assert page.js(PICKED) == {"c": ["a r rahman"]} and len(page.js(QUEUE)) == 3 and page.js(AT) == ["A. R. Rahman", True]
    page.press("Enter")
    assert page.js(PICKED) == {"c": ["a r rahman"]}  # it never takes the filter off
    page.press("Tab")  # one stop for the whole list
    assert not page.js("document.querySelector('.sec').contains(document.activeElement)")
    page.press("Tab", shift=True)
    assert page.js(AT) == ["A. R. Rahman", True]
    page.press("Tab", shift=True)
    assert page.js("!!document.activeElement.closest('.sec:first-of-type > div:first-child')") and page.errors == []


def test_the_keyboard_after_a_click(page):
    """The arrows go on from the name that was clicked, as in Songs, and Space still belongs to the player."""
    page.tap(ROW, 1)
    page.press(" ")
    assert page.js(PICKED) == {"c": ["a r rahman"]}
    page.press("ArrowDown")
    assert page.js(AT) == ["Deva", True]


def test_the_keyboard_in_the_folder_tree(page):
    choose_filter(page, "folder")
    page.js("[...document.querySelectorAll('.sec:first-of-type > div:first-child button')].filter(b => b.checkVisibility()).at(-1).focus()")
    page.press("Tab")
    page.press("ArrowDown")
    page.press("ArrowRight")
    assert [r[0] for r in rows(page)] == ["Tamil", "1990s", "2000s", "2010s"] and page.js(AT) == ["Tamil", True]
    page.press("ArrowDown")
    assert page.js(AT) == ["1990s", True]
    page.press("ArrowLeft")
    if page.js(AT) != ["Tamil", True]:
        page.press("ArrowLeft")
    assert page.js(AT) == ["Tamil", True]
    page.press("ArrowLeft")
    assert [r[0] for r in rows(page)] == ["Tamil"]


def test_down_from_the_search_of_a_list(page):
    page.click(".sec .find")
    page.set(".sec input", "dev")
    page.js("document.querySelector('.sec input').focus()")
    page.press("ArrowDown")
    assert page.js(AT) == ["Deva", True]


def test_pick_several(page):
    choose_filter(page, "a")
    names = [r[0] for r in rows(page)]
    assert len(names) > 4
    page.tap(ROW, 1)
    page.tap(ROW, 3, shift=True)
    assert page.text(".sec:first-of-type .fr.on .cut") == names[:3]
    page.tap(ROW, 2, shift=True)  # counted from the same name
    assert page.text(".sec:first-of-type .fr.on .cut") == names[:2]
    meta = "document.querySelectorAll('.sec .fr')[4].dispatchEvent(new MouseEvent('click', {bubbles: true, metaKey: true, detail: 1}))"
    page.js(meta)  # Cmd on a Mac
    assert page.text(".sec:first-of-type .fr.on .cut") == [names[0], names[1], names[3]]


def test_pick_several_from_the_menu(page):
    """The way for a finger, which has no Ctrl."""
    page.tap(ROW, 2, button="right")
    assert not [t for t in page.menu() if t.startswith(("Also", "Unpick"))]
    page.press("Escape")
    click_row(page, "A. R. Rahman")
    page.tap(ROW, 2, button="right")
    page.choose("Also Deva")
    assert page.js(PICKED) == {"c": ["a r rahman", "deva"]} and len(titles(page)) == 6
    page.tap(ROW, 1, button="right")
    page.choose("Unpick A. R. Rahman")
    assert page.js(PICKED) == {"c": ["deva"]}


def test_chips(page):
    click_row(page, "Deva")
    page.set("#q", "pul")
    assert page.text("#chips button") == ["Composer: Deva", "About Deva"]
    page.click("#chips button")
    assert titles(page) == ["Pulveli"] and page.text("#chips button") == []


def test_groups(page):
    got = dict(counts(page, "a"))
    assert got["K. S. Chithra"] == 2 and got["S. P. Balasubrahmanyam"] == 1
    assert counts(page, "l") == [("Vairamuthu", 3)] and counts(page, "y") == [("2000", 3), ("1995", 3)] and counts(page, "g") == [("Soundtrack", 6)]


def test_spellings_are_one_person(tmp_path, open_page):
    songs = [{"i": str(n), "f": f"{n}.flac", "t": f"S{n}", "a": [a]} for n, a in enumerate(["S.P. Bala", "S. P. Bala", "S. P. Bala", "!!!", "???"])]
    page = open_page(made_up(tmp_path / "x", [{"p": "A", "t": "A", "s": songs}]))
    assert sorted(counts(page, "a")) == [("!!!", 1), ("???", 1), ("S. P. Bala", 3)]
    page.js("HD.only('a', 'S.P. Bala')")
    assert len(titles(page)) == 3


def test_hidden_folders(page):
    page.set("#q", "hidden")
    assert titles(page) == []
    page.click("#hid")
    assert titles(page) == ["Hidden Song"]
    page.reload()
    assert "Hidden Song" in titles(page)
    page.click("#hid")
    assert "Hidden Song" not in titles(page)


def test_loose_song_in_the_top_folder(own_library, open_page):
    root = own_library.parent
    shutil.copy(root / "Tamil/1990s/Aasai (1995)/01 - s.flac", root / "loose.flac")
    (root / "bare.m4a").write_bytes(b"alac")
    build(root, progress=lambda *_: None)
    page = open_page(own_library)
    choose_filter(page, "folder")
    click_row(page, "Top folder")
    assert sorted(titles(page)) == ["Pulveli", "bare"] and page.errors == []
    page.js("HD.play(HD.songs.filter(s => s.f === 'loose.flac'), 0); HD.addToList('L', HD.songs.filter(s => s.f === 'bare.m4a'))")
    page.wait("HD.audio.currentTime > 0")
    assert page.js("HD.m3u8('L')").split("\n")[2] == str(root.resolve() / "bare.m4a")


def test_sorts(tmp_path, open_page):
    albums = [{"p": p, "t": t, "y": y, "m": m, "s": [{"i": p, "f": "1.flac", "t": t, "d": d, "m": m}]} for p, t, y, m, d in
              (("a", "Beta", "1990", 5, 9), ("b", "alpha", "", 9, 1), ("c", "Gamma 10", "2001", 1, 5), ("d", "Gamma 9", "1985", 2, 7))]
    page = open_page(made_up(tmp_path / "x", albums))
    got = {}
    for column in ("t", "y", "d", "ad"):
        for _ in range(2):
            page.js(f"HD.sortBy('{column}')")
            got[column, page.js("HD.query.sort[1]")] = titles(page)
    assert got == {("t", 1): ["alpha", "Beta", "Gamma 9", "Gamma 10"], ("t", -1): ["Gamma 10", "Gamma 9", "Beta", "alpha"],
                   ("y", 1): ["Gamma 9", "Beta", "Gamma 10", "alpha"], ("y", -1): ["Gamma 10", "Beta", "Gamma 9", "alpha"],
                   ("d", 1): ["alpha", "Gamma 10", "Gamma 9", "Beta"], ("d", -1): ["Beta", "Gamma 9", "Gamma 10", "alpha"],
                   ("ad", -1): ["alpha", "Beta", "Gamma 9", "Gamma 10"], ("ad", 1): ["Gamma 10", "Gamma 9", "Beta", "alpha"]}


def test_album_order(page):
    first = titles(page)
    assert first == ['</script>\u2028<b>"x"', "Émile’s Tune", "Pulveli", "Meenamma", "Shockadikkudhu", "Snehithane", "Pachai Nirame", "Endrendrum Punnagai"]
    page.js("HD.sortBy('al')")
    assert titles(page) == first[5:] + first[2:5] + first[:2]


def big(tmp_path, open_page):
    """1,500 albums with 10 songs each."""
    albums = [{"p": f"T/{1980 + n % 40}/{n}", "t": f"Album {n * 7919 % 1500:04}", "y": str(1980 + n % 40), "s": [
        {"i": f"{n}-{k}", "f": f"{k}.flac", "t": f"Song {(n * 10 + k) * 7919 % 15000:05}", "a": [f"Singer {(n + k) % 300}", "S. Janaki"],
         "c": [f"Composer {n % 90}"], "d": 200 + k, "n": k + 1} for k in range(10)]} for n in range(1500)]
    return open_page(made_up(tmp_path / "x", albums))


def test_only_visible_rows_and_speed(tmp_path, open_page):
    page = big(tmp_path, open_page)
    assert page.js("HD.view.length") == 15000 and page.js("document.querySelectorAll('.pane[data-k=songs] .tr').length") < 80
    slowest = page.js("""(() => { const out = {}, time = (name, f) => { let best = 1e9; for (let n = 0; n < 5; n++) { const t = performance.now(); f(n);
            document.querySelector('.vs').getBoundingClientRect(); best = Math.min(best, performance.now() - t) } out[name] = Math.round(best) };
        for (const w of ['s', 'janaki', 'singer 199 song', 'zzz']) time('words ' + w, () => HD.setWords(w)); HD.setWords('');
        time('pick', n => HD.setPick('c', 'composer ' + (n + 5))); time('pick two', n => HD.setPick('a', 's janaki', true)); HD.setPick('c', null); HD.setPick('a', null);
        ['t', 'a', 'c'].forEach(k => { const t = performance.now(); HD.sortBy(k); out['sort ' + k] = Math.round(performance.now() - t) });
        return out })()""")
    print(slowest)
    assert all(ms < (250 if name.startswith("sort") else 100) for name, ms in slowest.items()), slowest
    page.js("HD.sortBy('t')")
    page.js("document.querySelector('.pane[data-k=songs] .vs').scrollTop = 1e9")
    page.wait("[...document.querySelectorAll('.pane[data-k=songs] .tr')].at(-1).textContent.includes(HD.view.at(-1).s.t)")
    assert page.js("document.querySelectorAll('.pane[data-k=songs] .tr').length") < 80


def test_empty_library(tmp_path, open_page):
    page = open_page(made_up(tmp_path / "x", []))
    assert titles(page) == [] and rows(page) == [] and page.errors == []


# ---- any of the picked ones, or all of them together

def test_duets(page):
    choose_filter(page, "a")
    both = "document.querySelector('.sec .both_')"
    assert page.js(f"{both}.hidden")
    pick(page, "a", "s p balasubrahmanyam")
    assert page.js(f"{both}.hidden")  # one alone has nobody to be together with
    pick(page, "a", "k s chithra", add=True)
    assert sorted(titles(page)) == ["Meenamma", "Émile’s Tune"] and not page.js(f"{both}.hidden")
    page.js(f"{both}.click()")
    assert titles(page) == ["Meenamma"] and page.js(f"{both}.getAttribute('aria-pressed')") == "true"
    assert page.js("document.querySelector('.sec option:checked').textContent").endswith("2 together")
    assert dict(counts(page, "a")) == {"S. P. Balasubrahmanyam": 1, "K. S. Chithra": 1}  # only who is in these songs too
    pick(page, "a", "k s chithra", add=True)
    assert page.js("HD.query.both") == {} and titles(page) == ["Meenamma"]
    pick(page, "a", "k s chithra", add=True)
    assert len(titles(page)) == 2  # it begins with any of them again


def test_duets_go_back_and_are_saved(page):
    choose_filter(page, "a")
    pick(page, "a", "s p balasubrahmanyam")
    pick(page, "a", "k s chithra", add=True)
    page.js("HD.setBoth('a', true)")
    search = {"name": "Duets", "view": "songs", "sort": "album", "q": "", "pick": {"a": ["s p balasubrahmanyam", "k s chithra"]}, "both": ["a", "nonsense"]}
    page.js("HD.setPick('a', null)")
    assert len(titles(page)) > 2
    page.js(f"HD.openSearch({json.dumps(search)})")
    assert titles(page) == ["Meenamma"] and page.js("HD.query.both") == {"a": True}
    page.js("HD.setPick('a', null)")
    page.js("history.back()")
    page.wait("HD.query.both.a")
    assert titles(page) == ["Meenamma"] and page.errors == []


def test_not_together_where_a_song_has_one(page):
    """A song has one year, so there is nothing to choose."""
    choose_filter(page, "y")
    pick(page, "y", "1995")
    pick(page, "y", "2000", add=True)
    assert page.js("document.querySelector('.sec .both_').hidden") and len(titles(page)) == 6


def test_the_names_of_the_song_that_plays_are_marked(page):
    choose_filter(page, "a")
    page.js("for (const a of HD.players) { a.play = () => Promise.resolve(); a.onerror = null } HD.play(HD.songs.filter(s => s.t === 'Meenamma'), 0)")
    marked = "[...document.querySelectorAll('.sec')][0].querySelectorAll('.fr.plays_').values().map(r => r.querySelector('.cut').textContent).toArray().sort()"
    assert page.js(marked) == ["K. S. Chithra", "S. P. Balasubrahmanyam"]
    page.js("HD.play(HD.songs.filter(s => s.t === 'Pulveli'), 0)")
    assert page.js(marked) == ["Unnikrishnan"]


def test_a_finger_can_pick_several(page):
    page.phone()
    page.js("HD.ui.show('filter')")
    choose_filter(page, "c")
    assert page.js("!document.querySelector('.also_')")
    pick(page, "c", "deva")
    label = "[...document.querySelectorAll('.sec')[0].querySelectorAll('.also_')].map(b => b.getAttribute('aria-label'))"
    assert page.js(label) == ["Also A. R. Rahman"]
    page.finger(".sec .also_")
    page.wait("HD.query.pick.c?.size === 2")
    page.wait(f"{label}.join() === 'Unpick A. R. Rahman,Unpick Deva'")
    page.finger(".sec .also_")
    page.wait("HD.query.pick.c?.size === 1")
    assert page.js(PICKED) == {"c": ["deva"]} and page.errors == []
