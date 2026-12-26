"""How the panels look: styles, headings, folding, tabs, enlarging, and what each panel shows."""
import json

import pytest


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def saved(page):
    """What is kept of the choices."""
    return page.js("HD.store.get('settings').panels || null")


def look(page, key):
    """Open the box for one panel, from its menu."""
    page.click(f".pane[data-k={key}] .more")
    page.choose("Look of this panel…")


def pick(page, key, text):
    page.js(f"[...document.querySelectorAll('#pane_{key} button')].find(b => b.textContent === {json.dumps(text)}).click()")


def tick(page, key):
    page.click(f"#plook [data-k={key}]")


def box(page, selector):
    return page.js(f"(() => {{ const r = document.querySelector({json.dumps(selector)}).getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(Math.round) }})()")


def pane(key):
    return f".pane[data-k={key}]"


def test_six_styles(page):
    page.js("HD.settings('panels')")
    assert page.text("#panestyles b") == ["Close", "Cards", "Lines", "Glass", "Outline", "Calm"] and saved(page) is None
    gaps, bodies = [], []
    for n in range(6):
        page.click("#panestyles button", n)
        assert page.js("[...document.querySelectorAll('#panestyles [aria-pressed=true]')].length") == 1
        gaps.append(box(page, "#ws>.sx")[2])
        bodies.append(page.js("[...document.body.classList].filter(c => /^[kh]-/.test(c)).join(' ')"))
        page.js("new Promise(r => setTimeout(r, 200))")
        assert page.js("document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight")
    assert gaps == [3, 6, 1, 6, 6, 16]
    assert bodies == ["k-card h-low", "k-card h-full", "k-flat h-low", "k-glass h-full", "k-outline h-full", "k-bare h-hover"]
    assert saved(page) == {"style": "calm"} and page.errors == []
    page.click("#panestyles button", 0)
    assert saved(page) is None  # as at first, so nothing is kept


def test_a_choice_goes_over_the_style(page):
    page.js("HD.settings('panels')")
    page.click("#panestyles button", 1)
    pick(page, "head", "Low")
    page.set("#pane_gap", "12")
    assert saved(page) == {"style": "cards", "head": "low", "gap": 12} and box(page, "#ws>.sx")[2] == 12
    page.reload()
    assert box(page, "#ws>.sx")[2] == 12 and page.js("document.body.classList.contains('h-low')")
    page.js("HD.settings('panels')")
    page.click("#panesame")
    assert saved(page) == {"style": "cards"} and page.js("document.querySelector('#panesame').hidden")
    page.click("#msg button")  # Undo
    assert saved(page) == {"style": "cards", "head": "low", "gap": 12}


@pytest.mark.parametrize("bad", [7, "x", [], {"style": "toString", "gap": -4, "srow": "9", "sview": "?", "scov": 1, "dparts": ["file", "file", "?", 3], "doff": "all"},
                                 {"gap": 1e9, "hrows": None, "hoff": [None], "lsize": None}])
def test_damaged_choices(page, bad):
    page.js(f"HD.store.change('settings', s => ({{...s, panels: {json.dumps(bad)}}}), {{}})")
    page.reload()
    assert page.errors == [] and box(page, "#ws>.sx")[2] == 3 and page.js("document.querySelectorAll('.pane .tr').length") > 0
    if isinstance(bad, dict) and "dparts" in bad:
        look(page, "details")
        assert page.text("#pane_dparts label")[0] == "File and folder" and len(page.text("#pane_dparts label")) == 8


def test_headings_that_come_when_needed(page):
    page.js("HD.paneStyle('calm')")
    shown = "getComputedStyle(document.querySelector('.pane[data-k=songs]>header')).opacity"
    page._mouse("mouseMoved", 5, 5)
    assert page.wait(shown + " === '0'")
    before = box(page, pane("songs") + " .hd")
    x, y = page.at(pane("songs"))[0], box(page, pane("songs"))[1] + 3
    page._mouse("mouseMoved", x, y)
    page.wait(shown + " === '1'")
    assert box(page, pane("songs") + " .hd") == before  # it comes over the list, and moves nothing
    page.tap(pane("songs") + " .more")
    assert page.js("!!document.querySelector('#menu')") and page.js(shown) == "1"
    page.press("Escape")
    page._mouse("mouseMoved", 5, 5)
    page.js("document.activeElement.blur()")
    page.wait(shown + " === '0'")


def test_buttons_when_pointing(page):
    page.js("HD.settings('panels')")
    pick(page, "btns", "When pointing")
    page.js("document.querySelector('#set').hidden = true")
    seen = "getComputedStyle(document.querySelector('.pane[data-k=songs]>header .more')).opacity"
    page._mouse("mouseMoved", 5, 5)
    page.wait(seen + " === '0'")
    page._mouse("mouseMoved", *page.at(pane("songs")))
    page.wait(seen + " === '1'")


def test_fold(page):
    high = box(page, pane("queue"))[3]
    page.click(pane("details") + " .more")
    page.choose("Fold")
    assert box(page, pane("details"))[3] < 40 and box(page, pane("queue"))[3] > high + 100
    assert page.js("HD.ui.shown('details')") is False
    page.reload()
    assert page.js("document.querySelector('.pane[data-k=details]').classList.contains('fold')")
    page.tap(pane("details") + " h2")  # a click on it is enough
    assert page.js("HD.ui.shown('details')") and box(page, pane("queue"))[3] == high
    page.tap(pane("queue") + " h2", clicks=2)
    assert page.js("document.querySelector('.pane[data-k=queue]').classList.contains('fold')")


def test_a_folded_column_is_a_strip(page):
    wide = box(page, pane("songs"))[2]
    page.js("HD.ui.fold('queue', true); HD.ui.fold('details', true)")
    assert box(page, "#ws>.col:last-child")[2] == 34 and box(page, pane("songs"))[2] > wide + 100
    assert page.js("document.querySelector('.rail .open_').getAttribute('aria-label')") == "Unfold Playing"
    assert page.js("[...document.querySelectorAll('#ws>.sx')].map(e => e.classList.contains('still'))") == [False, True]
    page.key("q")  # the key of a folded panel opens it again
    assert page.js("HD.ui.shown('queue')") and box(page, "#ws>.col:last-child")[2] > 200


def test_one_panel_stays_open(page):
    for key in ("filter", "queue", "details", "songs"):
        page.js(f"HD.ui.fold('{key}', true)")
    assert page.js("[...document.querySelectorAll('.pane:not(.fold)')].map(p => p.dataset.k)") == ["songs"]
    assert "stay open" in page.js("document.querySelector('#msg').textContent")


def test_enlarge_for_now(page):
    before = page.js("HD.ui.grid()")
    page.click(pane("details") + " .grow")
    assert page.js("[...document.querySelectorAll('.pane')].map(p => p.dataset.k)") == ["details"]
    page.press("Escape")
    assert page.js("document.querySelectorAll('.pane').length") == 4 and page.js("HD.ui.grid()") == before
    page.click(pane("songs") + " .grow")
    page.reload()  # only for now
    assert page.js("document.querySelectorAll('.pane').length") == 4
    page.click(pane("songs") + " .grow")
    page.key("i")  # a panel that is asked for comes
    assert page.js("HD.ui.shown('details')") and page.errors == []


def test_only_the_middle_column(page):
    page.key("o")
    assert page.js("[...document.querySelectorAll('.pane')].map(p => p.dataset.k)") == ["songs"] and page.js("document.querySelector('#sides').ariaPressed") == "true"
    page.reload()
    assert page.js("document.querySelectorAll('.pane').length") == 1
    page.click("#sides")
    assert page.js("document.querySelectorAll('.pane').length") == 4
    page.tab("Home")
    assert page.js("document.querySelector('#sides').disabled")


def test_tabs_at_a_side(page):
    page.js("HD.settings('panels')")
    pick(page, "sides", "Tabs in one place")
    assert page.text(".ptabs button") == ["Playing", "Details"] and not page.js("HD.ui.shown('details')")
    page.click(".ptabs button", 1)
    assert page.js("HD.ui.shown('details') && !HD.ui.shown('queue')") and page.js("document.activeElement.textContent") == "Details"
    page.reload()
    assert page.js("HD.ui.shown('details') && !HD.ui.shown('queue')")
    page.key("q")
    assert page.js("HD.ui.shown('queue') && !HD.ui.shown('details')")
    page.tab("Now playing")  # in every tab. The lyrics stand in the middle there, so they stay as they are
    page.js("HD.settings('panels')")
    pick(page, "sides", "Under each other")
    page.tab("Library")
    assert page.text(".ptabs button") == [] and page.js("document.querySelectorAll('.pane').length") == 4


def test_lock(page):
    page.click("#panels")
    page.choose("Lock the panels")
    grid, wide = page.js("HD.ui.grid()"), box(page, pane("filter"))[2]
    page.drag(pane("details") + ">header", 0, pane("songs"), 0, .1, .5)
    x, y = page.at("#ws>.sx")
    page.drag_by(x, y, 120, 0)
    page.tap(pane("details") + " h2", clicks=2)
    assert page.js("HD.ui.grid()") == grid and box(page, pane("filter"))[2] == wide and not page.js("!!document.querySelector('.fold')")
    page.click("#panels")
    page.choose("✓Lock the panels")
    page.drag_by(x, y, 120, 0)
    assert box(page, pane("filter"))[2] > wide + 100


def test_ready_made(page):
    tabs = page.text("#tabs [role=tab]")
    page.click("#tabs .ic")
    page.choose("Read along")
    assert page.text("#tabs [role=tab]") == [*tabs, "Read along"] and page.js("HD.ui.grid()") == [["lyrics"], ["queue", "details"]]
    page.click("#tabs .ic")
    page.choose("Read along")
    assert len(set(page.text("#tabs [role=tab]"))) == len(tabs) + 2  # a name of its own


def test_songs_by_album(page):
    first = page.js("[document.querySelector('.pane[data-k=songs] .vl>*').className, document.querySelectorAll('.ah').length]")
    assert first[0].startswith("ah") and first[1] > 1
    # the numbers of the rows and of the songs differ, and both have to fit
    page.tap(pane("songs") + " .tr", 2, clicks=2)
    assert page.js("HD.state.queue[HD.state.pos].t === document.querySelectorAll('.pane[data-k=songs] .tr')[2].querySelector('[data-c=t]').textContent")
    page.click(pane("songs") + " .hd button", 1)  # sorted by title, albums no longer stand together
    assert page.js("document.querySelectorAll('.ah').length") == 0 and "Album" in page.text(pane("songs") + " .hd button")
    look(page, "songs")
    pick(page, "sview", "Two lines")
    assert page.js("document.querySelectorAll('.pane[data-k=songs] .two_').length") > 1
    pick(page, "sline", "Lines")
    page.set("#pane_srow", "44")
    assert page.js("!!document.querySelector('.tr.ul')") and saved(page) == {"style": "snug", "sview": "two", "sline": "lines", "srow": 44}
    page.click("#plook .pg>.btn")
    assert saved(page) is None and page.errors == []


def test_keys_walk_over_album_headings(page):
    page.tap(pane("songs") + " .tr", 0)
    for _ in range(4):
        page.press("ArrowDown")
    assert page.js("document.querySelectorAll('.pane[data-k=songs] .tr.sel').length") == 1
    names = page.js("HD.view.map(r => r.s.t)")
    assert page.js("document.querySelector('.pane[data-k=songs] .tr.sel [data-c=t]').textContent") == names[4]


def test_filter_forms(page):
    assert page.js("getComputedStyle(document.querySelector('.pane[data-k=filter]>header')).display") == "none"
    look(page, "filter")
    pick(page, "fput", "Tabs")
    assert page.js("document.querySelectorAll('.pane[data-k=filter] .sec').length") == 1
    page.click(".sec .ptabs button", 1)
    assert page.js("document.querySelector('.sec .ptabs [aria-pressed=true]').textContent") == page.text(".sec .ptabs button")[1]
    look(page, "filter")
    pick(page, "fput", "Beside")
    a, b = (page.js(f"(() => {{ const r = document.querySelectorAll('.pane[data-k=filter] .sec')[{n}].getBoundingClientRect(); return [r.left, r.top] }})()") for n in (0, 1))
    assert a[1] == b[1] and b[0] > a[0]
    tick(page, "merge")
    tick(page, "fnum")
    assert page.js("getComputedStyle(document.querySelector('.pane[data-k=filter]>header')).display") == "flex" and page.errors == []


def test_queue_forms(page):
    page.js("HD.play(HD.songs.slice(0, 4), 0); HD.audio.pause()")
    assert "left" in page.text(pane("queue") + ">header")[0]
    look(page, "queue")
    heights = []
    for name in ("One line", "Two lines", "Large"):
        pick(page, "qform", name)
        heights.append(box(page, pane("queue") + " .qi")[3])
    assert heights == sorted(set(heights))
    tick(page, "qalbum")
    assert page.js("document.querySelector('.qi').textContent.includes(HD.songs[0].al.t)")
    tick(page, "qleft")
    assert "left" not in page.text(pane("queue") + ">header")[0]


def test_details_in_ones_own_order(page):
    page.js("HD.play([HD.songs[0]], 0); HD.audio.pause()")
    look(page, "details")
    page.click("#plook [data-k=played], #pane_dparts input[aria-label]", 0) if page.js("!!document.querySelector('#plook [data-k=played]')") else page.click("#pane_dparts input", 3)
    assert "Added" not in page.js("document.querySelector('#det').textContent")
    for name, mark in (("Above", "c-top"), ("Behind", "c-behind"), ("None", "c-none")):
        pick(page, "dcov", name)
        assert page.js(f"document.querySelector('#det').classList.contains('{mark}')")
        wide = page.js("(() => { const d = document.querySelector('#det'); return d.scrollWidth - d.clientWidth })()")
        assert wide <= 0, name
    assert page.js("!document.querySelector('#det .big')")
    assert page.errors == [] and saved(page)["doff"] == ["played"]


def test_home_in_ones_own_order(page):
    page.tab("Home")
    look(page, "home")
    page.click("#pane_hrows input", 0)
    assert saved(page) == {"style": "snug", "hoff": ["start"]} and "Start something" not in page.js("document.querySelector('#home').textContent")
    page.click("#plook .pg>.btn")
    assert "Start something" in page.js("document.querySelector('#home').textContent")


def test_the_box_closes(page):
    look(page, "songs")
    assert page.js("document.querySelector('#plook').getAttribute('role')") == "dialog"
    page.press("Escape")
    assert not page.js("!!document.querySelector('#plook')") and page.js("document.activeElement.classList.contains('more')")
    look(page, "songs")
    page.tab("Home")
    page.wait("!document.querySelector('#plook')")
    assert page.errors == []


def test_nothing_moves_when_the_song_changes(page):
    page.js("HD.play(HD.songs.slice(0, 5), 0); HD.audio.pause()")
    places = "[...document.querySelectorAll('.pane, .pane>header button, .pane[data-k=songs] .tr')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width].map(Math.round).join() }).join(' ')"
    for style in ("snug", "calm"):
        page.js(f"HD.paneStyle('{style}')")
        before = page.js(places)
        for _ in range(3):
            page.js("HD.next?.()")
            assert page.js(places) == before


# where the light of the accent colour is strongest, first behind a panel and then beside it. The third is where the words are
GROUND = [["glass", "color-mix(in srgb, var(--pane) 80%, color-mix(in srgb, var(--acc) 30%, var(--bg)))", "body"], ["glass", "color-mix(in srgb, var(--acc) 30%, var(--bg))", "#bar"], ["glass", "color-mix(in srgb, var(--acc) 30%, var(--bg))", "#top"],
          ["outline", "var(--bg)", "body"], ["calm", "var(--bg)", "body"]]


def low(page):
    """The lowest contrast of the text with what is behind it in every style, measured on what the browser draws."""
    return page.js(f"""(() => {{ const c = document.createElement('canvas').getContext('2d', {{willReadFrequently: true}}), e = document.createElement('i');
        const light = (v, at) => {{ document.querySelector(at).append(e); e.style.color = v; c.clearRect(0, 0, 1, 1); c.fillStyle = getComputedStyle(e).color; c.fillRect(0, 0, 1, 1);
            const [r, g, b] = [...c.getImageData(0, 0, 1, 1).data].map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b }};
        const all = {json.dumps(GROUND)}.flatMap(([k, ground, at]) => ['--fg', '--mu', '--acc'].map(t => {{ const [a, b] = [light(`var(${{t}})`, at), light(ground, 'body')].sort((x, y) => y - x); return [(a + .05) / (b + .05), k, at, t] }}));
        e.remove(); return all.sort((x, y) => x[0] - y[0])[0] }})()""")


def test_text_can_be_read_in_every_style(page):
    page.js("HD.paneStyle('glass'); HD.settings('look')")
    bad = []
    for theme in ("light", "dark"):
        page.set("#theme", theme)
        for n in range(page.js("document.querySelectorAll('#accents button').length")):
            page.click("#accents button", n)
            found = low(page)
            if found[0] < 4.5:
                bad.append((theme, n, found))
        page.click("#accents button", 0)
        for hue in range(1, 361, 30):
            page.js(f"HD.songs[0].al.h = {hue}; HD.play([HD.songs[0]], 0)")
            found = low(page)
            if found[0] < 4.5:
                bad.append((theme, hue, found))
    assert bad == []


@pytest.mark.parametrize("width", [500, 900, 1300])
def test_every_style_fits(library, open_page, width):
    page = open_page(library, width, 700)
    page.js("HD.play(HD.songs.slice(0, 4), 0); HD.audio.pause()")
    for style in ("snug", "cards", "flat", "glass", "outline", "calm"):
        page.js(f"HD.paneStyle('{style}')")
        assert page.js("document.documentElement.scrollWidth <= innerWidth"), style
        for x, y, w, h in page.js("[...document.querySelectorAll('.pane')].map(p => { const r = p.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom] })"):
            assert x >= 0 and w <= width + .5, style
    assert page.errors == []


def test_what_the_name_of_an_album_does(page):
    """Its heading among the songs: a click selects them, a double-click plays them, and the pointer brings a play button."""
    page.tap(".ah", 1)
    songs = page.js("document.querySelectorAll('.ah')[1].album.s.map(s => s.t)")
    assert page.js("HD.selected().map(r => r.s.t)") == songs
    page.tap(".ah", 1, clicks=2)
    assert page.js("HD.state.pos") == page.js("HD.view.findIndex(r => r.s === document.querySelectorAll('.ah')[1].album.s[0])")
    page.js("HD.audio.pause()")
    page._mouse("mouseMoved", *page.at(".ah", 0))
    page.wait("document.querySelector('.ah .rnd')")
    assert page.errors == []


def test_album_headings_keep_the_place(library, open_page):
    """Where a song is, is counted with the headings above it."""
    page = open_page(library, 1400, 420)
    page.js("HD.play([HD.view.at(-1).s], 0); HD.audio.pause(); HD.spot()")
    page.js("new Promise(r => setTimeout(r, 400))")
    assert page.js("""(() => { const r = document.querySelector('.pane[data-k=songs] .tr.now').getBoundingClientRect(), v = document.querySelector('.pane[data-k=songs] .vs').getBoundingClientRect();
        return r.top >= v.top - 1 && r.bottom <= v.bottom + 1 })()""")


def test_albums_as_spines(tmp_path, open_page):
    """Spines show album name, composer and year in one line, keep contrast >= 4.5, play on Enter/double-click, and work with the strip."""
    from browser import made_up
    names = [f"{chr(65 + i % 26)} Album {i:03}" for i in range(120)]
    names[0] = "A Very Long Film Album Title That Must Be Cut With Dots And Never Wrap To A Second Line"
    albums = [{"p": f"Tamil/1990s/{n} ({1990 + i % 30})", "t": n, "y": str(1990 + i % 30), "by": ["A. R. Rahman"],
               "s": [{"i": f"s{i}", "f": "1.flac", "t": f"Song {i}", "a": ["Hariharan"], "c": ["A. R. Rahman"], "d": 200, "n": 1}]} for i, n in enumerate(names)]
    page = open_page(made_up(tmp_path / "sp", albums), 1400, 700)
    page.tab("Albums")
    look(page, "albums")
    pick(page, "aword", "On a spine")
    page.press("Escape")
    assert saved(page)["aword"] == "spine"
    info = page.js("""(() => { const rows = [...document.querySelectorAll('.al.sp')];
        return rows.map(b => { const t = b.querySelector('.t'), r = t.getBoundingClientRect();
            return {text: t.textContent, w: r.width, oneLine: r.height <= Math.round(parseFloat(getComputedStyle(t).lineHeight) * 1.4),
                over: getComputedStyle(t).textOverflow, h: b.getBoundingClientRect().height, bg: getComputedStyle(b).backgroundColor, fg: getComputedStyle(b).color} }) })()""")
    assert len(info) > 10 and all(x["w"] > 40 and x["oneLine"] and x["over"] == "ellipsis" for x in info)
    # contrast of all eight spine pairs >= 4.5
    low_c = page.js("""(() => { const c = document.createElement('canvas').getContext('2d', {willReadFrequently: true}),
        lum = col => { c.clearRect(0, 0, 1, 1); c.fillStyle = col; c.fillRect(0, 0, 1, 1); const [r, g, b] = [...c.getImageData(0, 0, 1, 1).data].map(x => x / 255).map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b };
        const pairs = [['#8d2016','#fff4e0'],['#e7dcc0','#3a2412'],['#23262d','#f3d9a0'],['#236138','#f3f7e6'],['#1d3557','#f1f5f9'],['#d9a441','#241709'],['#5c2751','#f7edf5'],['#155e63','#eef9f9']];
        return Math.min(...pairs.map(([bg, fg]) => { const [a, b] = [lum(bg), lum(fg)].sort((x, y) => y - x); return (a + .05) / (b + .05) })) })()""")
    assert low_c >= 4.5, low_c
    # double-click plays
    page.tap(".al.sp", 2, clicks=2)
    assert page.js("HD.state.queue[HD.state.pos]?.al.t") == page.js("document.querySelectorAll('.al.sp')[2].album.t")
    # Enter plays the focused spine
    page.js("document.querySelectorAll('.al.sp')[4].focus()")
    page.press("Enter")
    assert page.js("HD.state.queue[HD.state.pos]?.al.t") == page.js("document.querySelectorAll('.al.sp')[4].album.t")
    # letter strip lands on the right row
    page.wait("document.querySelectorAll('.pane[data-k=albums] .abc span').length > 5")
    x, y = page.js("(() => { const r = [...document.querySelectorAll('.pane[data-k=albums] .abc span')].find(e => e.textContent === 'R').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] })()")
    page.drag_by(x, y, 0, 0)
    page.wait("""(() => { const t = document.querySelector('.pane[data-k=albums] .vs').getBoundingClientRect().top;
        const row = [...document.querySelectorAll('.pane[data-k=albums] .gr')].find(e => e.getBoundingClientRect().bottom > t + 4);
        return row && [...row.querySelectorAll('.al.sp')].some(b => b.album.t.startsWith('R ')) && document.querySelector('.pane[data-k=albums] .abc .on')?.textContent === 'R' })()""")
    # survives a reload
    page.reload()
    assert page.js("document.querySelectorAll('.al.sp').length") > 10 and page.errors == []


def test_a_skin_draws_the_panels_itself(page):
    """It has other text colours on the page behind, so a panel keeps its ground there, and the filter its heading."""
    bare, body = "document.querySelector('.pane[data-k=filter]').classList.contains('bare')", "[...document.body.classList].filter(c => c.startsWith('k-')).join()"
    page.js("HD.paneStyle('outline')")
    assert page.js(bare) and page.js(body) == "k-outline"
    page.js("HD.skin('silk')")
    assert not page.js(bare) and page.js(body) == "k-card" and box(page, "#ws>.sx")[2] == 6  # the space was chosen with the style
    page.js("HD.paneStyle('snug')")
    assert box(page, "#ws>.sx")[2] == 9  # nothing chosen, so the skin has its own
    page.js("HD.paneStyle('flat')")
    assert page.js(body) == "k-flat"
    page.js("HD.paneStyle('snug'); HD.skin('oli')")
    assert page.js(bare) and box(page, "#ws>.sx")[2] == 3 and page.errors == []
