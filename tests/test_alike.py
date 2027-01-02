"""Songs that sound the same, versions of one song, and songs by the words that are sung."""
import json

import pytest

from browser import made_up

ROWS = "#pal .res button"


def song(n, title, singer="S. Janaki", **more):
    return {"i": f"s{n}", "f": f"{n}.flac", "t": title, "a": [singer], "c": ["Ilaiyaraaja"], "n": n, "d": 200, **more}


ALBUMS = [
    {"p": "Tamil/Kadhal (2004) - ACD · Sony · 12 - 16-44.1", "t": "Kadhal", "y": "2004", "by": ["Joshua Sridhar"], "q": "16-44.1",
     "s": [song(1, "Kadhal", ly=1), song(2, "Unakkena Iruppen", ly=1), song(3, "Kiru Kiru")]},
    {"p": "Tamil/Kadhal (2004) - WEB · Sony - 24-48", "t": "Kaadhal", "y": "2004", "by": ["Joshua Sridhar"], "q": "24-48", "s": [song(4, "Kaadhal (Reprise)", d=90)]},
    {"p": "Tamil/Kaadhalan (1994) - UNK - 16-44.1", "t": "Kaadhalan", "y": "1994", "by": ["A. R. Rahman"], "s": [song(5, "Kaadhalikkum Pennin", "Udit Narayan"), song(6, "Raasaathi", ly=1)]}]
LYRICS = {"s1": "Munbe vaa\nEn anbe vaa\n[00:12.00] Oone vaa uyire vaa", "s2": "Nenjukkul peidhidum maamazhai", "s6": "நெஞ்சுக்குள் பெய்திடும்\nமாமழை"}


@pytest.fixture
def page(open_page, tmp_path):
    html = made_up(tmp_path / "lib", ALBUMS)
    (html.parent / "_Player/lyrics.js").write_text("window.LYRICS=" + json.dumps(LYRICS), "utf-8")
    p = open_page(html)
    p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}1")
    return p


def titles(page):
    return page.js("HD.view.map(r => r.s.t)")


def write(page, text):
    if not page.js("document.querySelector('#pal').open"):
        page.press("k", ctrl=True)
    page.set("#pal input", text)


def test_exact_first_then_the_same_sound(page):
    page.set("#q", "kadhal")
    assert titles(page)[:3] == ["Kadhal", "Unakkena Iruppen", "Kiru Kiru"] and set(titles(page)[3:]) == {"Kaadhal (Reprise)", "Kaadhalikkum Pennin", "Raasaathi"}
    rows = page.js("[...document.querySelectorAll('.pane[data-k=songs] .vl > *')].map(e => e.className.split(' ')[0] === 'tr' ? e.querySelector('[data-c=t]').textContent : '— ' + e.textContent)")
    assert rows[3] == "— Sounds the same" and len(rows) == 8 and rows[-1] == "— Look in the lyrics too"
    page.tap(".tr", 3)
    assert page.js("HD.selected()[0].s.t") == titles(page)[3]
    page.press("ArrowUp")
    assert page.js("HD.selected()[0].s.t") == "Kiru Kiru" and page.js("document.querySelectorAll('.tr.sel').length") == 1


def test_only_the_same_sound(page):
    page.set("#q", "rasathi")
    assert titles(page) == ["Raasaathi"] and page.text(".lh.alike")[0].startswith("Nothing is spelled like this")
    page.set("#q", "raasaathi")
    assert titles(page) == ["Raasaathi"] and page.text(".lh.alike") == ["Look in the lyrics too"]
    page.set("#q", "zzzz")
    assert titles(page) == []


@pytest.mark.parametrize("one, other", [("vinnaithandi", "vinnaithaandi"), ("ilayaraja", "ilaiyaraaja"), ("azhagu", "alagu"), ("peythidum", "peidhidum"), ("poove", "puve"), ("ennavale", "ennavalae"),
                                        ("chinna", "sinna"), ("bakthi", "bhakthi")])
def test_spellings(page, one, other):
    page.js(f"(() => {{ const s = HD.songs[2]; s.x_ = ' {other}'; delete s.z_ }})()")
    page.js(f"HD.setWords({json.dumps(one)})")
    assert page.js("HD.view.some(r => r.s === HD.songs[2])")


def test_palette_groups(page):
    write(page, "kaadhal")
    assert page.text("#pal h3")[:3] == ["Best match", "Songs", "Sounds the same"]
    write(page, "ilayaraja")
    assert "Ilaiyaraaja" in page.js(f"[...document.querySelectorAll('{ROWS} .cut')].map(e => e.textContent.split(' · ')[0])")


def test_versions_in_the_palette(page):
    write(page, "kadhal")
    page.press("ArrowDown")  # the album of that name comes first
    first = page.js(f"document.querySelectorAll('{ROWS}')[1].querySelector('.cut').textContent + document.querySelector('{ROWS} .many_').textContent")
    assert first.startswith("Kadhal") and first.endswith("+ 1 version")
    n = page.js(f"document.querySelectorAll('{ROWS}').length")
    page.press("ArrowRight")
    assert page.js(f"document.querySelectorAll('{ROWS}').length") == n + 1
    assert page.js(f"document.querySelectorAll('{ROWS}')[2].querySelector('.cut').textContent").startswith("Kaadhal (Reprise) · Download · Sony · 24-bit / 48 kHz · short")
    page.press("ArrowDown")
    page.press("Enter")
    assert page.js("HD.state.queue[HD.state.pos].t") == "Kaadhal (Reprise)"


def test_versions_in_details(page):
    page.js("HD.about(HD.byId.get('s1')); 1")
    assert page.js("[...document.querySelectorAll('.versions .sg')].map(b => [...b.children].map(e => e.textContent))") == [
        ["", "CD · Sony · 12", "16-bit / 44.1 kHz", "3:20"], ["", "Download · Sony · short", "24-bit / 48 kHz", "1:30"]]
    lefts = page.js("[...document.querySelectorAll('.versions .sg')].map(b => [...b.children].map(e => Math.round(e.getBoundingClientRect().left)))")
    assert lefts[0][:3] == lefts[1][:3]  # what differs stands in columns
    page.tap(".versions .sg", 1)
    assert page.text("#det h3") == ["Kaadhal (Reprise)"]
    page.js("HD.about(HD.byId.get('s3')); 1")
    assert page.text(".versions") == []


def test_another_version_goes_on_at_the_same_moment(page):
    """It takes the place of the song that plays, and the rest of the queue stays."""
    page.js("HD.driveGone = () => new Promise(() => {}); HD.play(HD.byId.get('s1').al.s, 0); HD.audio.at = 42; HD.about(HD.byId.get('s1')); 1")
    page.js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")  # the song that plays is shown a frame later
    page.js("document.querySelector('.versions').scrollIntoView(); new Promise(requestAnimationFrame)")
    page._mouse("mouseMoved", *page.at(".versions .sg", 1, .02))
    page.tap(".versions .pl")
    state = "[HD.state.queue.map(s => s.i), HD.state.pos, Math.round(HD.audio.at)]"
    assert page.js(state) == [["s4", "s2", "s3"], 0, 42]
    page.wait("document.querySelector('#det h3').textContent === 'Kaadhal (Reprise)'")
    # near its end the other one is over
    page.js("HD.audio.at = 88; HD.swap(HD.byId.get('s1')); HD.audio.at = 199; HD.swap(HD.byId.get('s4')); 1")
    assert page.js(state) == [["s4", "s2", "s3"], 0, 0]
    # when something else plays, the album of that version is played
    page.js("HD.play([HD.byId.get('s5')], 0); HD.about(HD.byId.get('s1')); 1")
    page.tap(".versions .sg", 1, clicks=2)
    assert page.js(state)[:2] == [["s4"], 0]


def test_words_that_are_sung(page):
    write(page, "munbe vaa en anbe vaa")
    page.wait("document.querySelector('#pal .res').textContent.includes('In the lyrics')")
    row = f"[...document.querySelectorAll('{ROWS}')].find(b => b.querySelector('.cut')?.textContent.startsWith('Munbe vaa'))"
    assert page.js(f"{row}.querySelector('.cut').textContent") == "Munbe vaa · Kadhal · Kadhal"
    page.js(f"{row}.click()")
    assert page.js("HD.state.queue[HD.state.pos].i") == "s1"
    assert page.js("HD.sungIn('uyire oone').songs.map(x => x.line)") == ["Oone vaa uyire vaa"]  # in any order, and without its time


def test_both_scripts(page):
    write(page, "nenjukul peythidum mamazhai")
    page.wait("document.querySelector('#pal .res').textContent.includes('In the lyrics')")
    assert sorted(page.js("HD.sungIn('nenjukul peythidum mamazhai').songs.map(x => x.s.i)")) == ["s2", "s6"]
    assert sorted(page.js("HD.sungIn('நெஞ்சுக்குள்').songs.map(x => x.s.i)")) == ["s2", "s6"]
    assert page.js("HD.sungIn('va').n") == 0 and page.errors == []


def parts(page):
    return page.text(".pane[data-k=songs] .lh.alike")


def test_a_line_in_the_search_box(page):
    page.set("#q", "மாமழை")  # as copied from the Lyrics panel
    assert "Looking in the lyrics" in page.text(".pane[data-k=songs] .none")[0]
    page.wait("HD.view.length === 2")
    assert sorted(titles(page)) == ["Raasaathi", "Unakkena Iruppen"] and parts(page) == ["In the lyrics"]
    row = "[...document.querySelectorAll('.tr [data-c=t]')].map(e => e.textContent)"
    assert sorted(page.js(row)) == ["Raasaathi · மாமழை", "Unakkena Iruppen · Nenjukkul peidhidum maamazhai"]
    assert page.text(".pane[data-k=songs] .info")[0].startswith("2 songs · 2 by the lyrics · ")
    page.tap(".tr", 1)
    assert page.js("HD.selected()[0].s.t") == titles(page)[1]
    page.set("#q", "unakkena")
    assert titles(page) == ["Unakkena Iruppen"] and page.js(row) == ["Unakkena Iruppen"]
    page.set("#q", "zzzzzz")
    assert "Nothing matches" in page.text(".pane[data-k=songs] .none")[0] and page.errors == []


def test_names_first_and_the_lyrics_when_asked(page):
    page.set("#q", "munbe vaa")
    page.wait("HD.view.length === 2")
    page.js("HD.byId.get('s3').x_ += ' munbe vaa'; HD.setWords('munbe  vaa'); 1")
    assert titles(page) == ["Kiru Kiru"] and parts(page) == ["Show 2 more songs with this in the lyrics"]
    page.click(".lh.alike button")
    assert titles(page)[0] == "Kiru Kiru" and sorted(titles(page)[1:]) == ["Kaadhal (Reprise)", "Kadhal"] and parts(page) == ["In the lyrics"]
    page.set("#q", "")
    page.set("#q", "munbe vaa")
    assert titles(page) == ["Kiru Kiru"]


def test_the_lyrics_are_read_when_asked(page):
    page.set("#q", "kadhal")
    assert parts(page) == ["Sounds the same", "Look in the lyrics too"] and page.js("!window.LYRICS")
    page.click(".lh.alike button")
    page.wait("!!window.LYRICS")
    assert page.errors == []


def test_names_in_tamil_letters(page):
    page.set("#q", "காதல்")
    assert "Kadhal" in titles(page)
    page.wait("HD.view.length > 0 && !!window.LYRICS")
    write(page, "காதலன்")
    assert any(t.startswith("Kaadhalan") for t in page.text(f"{ROWS} .cut"))
