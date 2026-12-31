"""One window for Help, the keys and About: its search, "Show me", choosing keys, and how things are."""
import re

import pytest

import build_player

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
FIND = "#help nav input"


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said=[];const say=HD.say;HD.say=(...t)=>{said.push(t[0]);say(...t)}")
    return p


def opened(page):
    return page.js("[...document.querySelectorAll('dialog[open]')].map(d => d.id)")


def go(page, name):
    page.js(f"[...document.querySelectorAll('#help nav button')].find(b => b.textContent === '{name}').click()")


def title(page):
    return page.js("document.querySelector('#helpt').textContent")


# ---- help

def test_help(page):
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.key("?")
    assert opened(page) == ["help"] and title(page) == "Find" and page.js("document.activeElement.matches('#help nav input')")
    page.key("n")  # the player's keys rest while a window is open
    assert page.js("HD.state.pos") == 0
    go(page, "About Oli")
    assert title(page) == "About Oli"
    page.js("document.querySelector('#help .shut').click()")
    assert opened(page) == []
    page.click("#bh")
    assert opened(page) == ["help"] and title(page) == "Find"
    page.js("document.querySelector('#help').click()")  # beside the window
    assert opened(page) == [] and page.errors == []


def test_search(page):
    page.key("?")
    page.set(FIND, "queue")
    names = page.js("[...document.querySelectorAll('.point b')].map(b => b.firstChild.textContent)")
    assert names[0] == "A queue you left" and "Music without an end" in names and title(page) == "Found"
    assert page.js("[...document.querySelectorAll('.kline')].map(k => k.firstChild.textContent)") == ["Queue", "Remove from playlist or queue"]
    page.set(FIND, "Bookmark")  # a word that is not in its text
    assert page.js("document.querySelector('.point b').firstChild.textContent") == "Mark a moment"
    page.set(FIND, "n")
    assert page.text(".kline") == ["NextN"]
    page.set(FIND, "w")
    assert page.text("#help .page") == ["The key W does nothing yet."]
    page.set(FIND, "zzz")
    assert "Nothing about" in page.text("#help .page")[0]
    page.set(FIND, "")
    assert title(page) == "Find" and page.errors == []


def test_help_names_the_keys_that_work(page):
    """No key of an action is written into the text."""
    page.js("HD.store.change('settings', s => ({...s, keys: {spot: 'x', mark: ''}}), {})")
    page.key("?")
    assert page.js("[...document.querySelectorAll('.point')].at(-1).querySelector('kbd').textContent") == "X"
    go(page, "Play")
    assert "(no key)" in page.text(".point kbd")
    said = page.js("""(() => { const all = []; for (const b of document.querySelectorAll('#help nav [data-t]')) { b.click(); for (const p of document.querySelectorAll('.point p')) {
        const c = p.cloneNode(true); for (const k of c.querySelectorAll('kbd')) k.remove(); all.push(c.textContent) } } return all })()""")
    assert len(said) > 40
    assert [t for t in said if re.search(r"(?<![\w’'.])(?!A |I )[A-Z](?= (shows|marks|opens|stops|keeps|for)\b)|\{|\}|[<>]|press [A-Z]\b", t)] == []


def test_show_me_everything(page):
    """Each point that has a place shows it, and "Back to Help" leaves the tabs and panels as they were."""
    page.js(f"HD.play({AASAI}, 0); HD.audio.pause()")
    page.key("?")
    was, seen = page.js("HD.ui.grid()"), 0
    for topic in page.text("#help nav [data-t]"):
        go(page, topic)
        for i in range(page.js("document.querySelectorAll('.point').length")):
            name = page.js(f"(p => p.querySelector('.btn')?.textContent === 'Show me' ? p.querySelector('b').textContent : null)(document.querySelectorAll('.point')[{i}])")
            if not name:
                continue
            page.js(f"document.querySelectorAll('.point')[{i}].querySelector('.btn').click()")
            page.wait("document.querySelector('#ring')?.offsetWidth > 10")
            r = page.js("""(() => { const r = document.querySelector('#ring').getBoundingClientRect(), c = document.querySelector('#came').getBoundingClientRect();
                return {inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight,
                    covered: r.height < innerHeight / 2 && r.bottom > c.top && r.top < c.bottom && r.right > c.left && r.left < c.right} })()""")
            assert r == {"inside": True, "covered": False} and opened(page) == [], name
            page.click("#came .go")
            assert opened(page) == ["help"] and title(page) == topic and page.js("HD.ui.grid()") == was, name
            assert page.js("!document.querySelector('#ring, #came')")
            seen += 1
    assert seen > 35 and page.errors == []


def test_show_me_ends(page):
    show = "document.querySelector('.point .btn').click()"
    page.key("?")
    page.js(show)
    page.wait("!!document.querySelector('#ring')")
    page.tap(".pane[data-k=songs] .tr")  # whoever tries it sees it without the ring
    assert page.js("!document.querySelector('#ring') && !!document.querySelector('#came')")
    page.press("Escape")
    assert page.js("!document.querySelector('#came')")
    page.key("?")
    page.js(show)
    page.click("#came .shut")
    page.js("new Promise(r => setTimeout(r, 100))")
    assert page.js("!document.querySelector('#ring, #came')") and opened(page) == []


def test_a_hidden_button_is_shown_in_the_settings(page):
    page.js("HD.store.change('settings', s => ({...s, baroff: ['sleep']}), {})")
    page.reload()
    page.key("?")
    page.set(FIND, "sleep timer")
    page.click(".point .btn")
    page.wait("!!document.querySelector('#ring')")
    assert page.js("!document.querySelector('#set').hidden && document.querySelector('#barticks').offsetWidth > 0")


def test_help_from_ctrl_k(page):
    page.press("k", ctrl=True)
    page.set("#pal input", "backup")
    assert "Help" in page.text("#pal h3")
    page.js("[...document.querySelectorAll('#pal .res button')].find(b => b.textContent.startsWith('What you save')).click()")
    assert opened(page) == ["help"] and title(page) == "Music and data" and page.text(".point.at b") == ["What you save"]


@pytest.mark.parametrize("name", ["Find", "Keys", "About Oli"])
def test_fits_a_narrow_window(page, name):
    page.size(360, 640)
    page.click("#bh")
    go(page, name)
    assert page.js("(r => r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight)(document.querySelector('#help').getBoundingClientRect())")
    assert page.js("['#help', '#help .page'].every(s => (e => e.scrollWidth <= e.clientWidth)(document.querySelector(s)))")
    assert page.js("document.documentElement.scrollWidth <= innerWidth")


# ---- keys

def keys(page):
    return dict(page.js("[...document.querySelectorAll('#help .key')].map(b=>[b.dataset.a,b.textContent])"))


def choose(page, action, key):
    page.js(f"document.querySelector('#help .key[data-a={action}]').click()")
    page.key(key, "#help")


def count_steps(page):
    page.js("document.querySelector('#help').close();window.steps=0;HD.step=k=>steps+=k")


def test_all_keys_are_there(page):
    page.click("#keysb")
    assert title(page) == "Keys"
    names = page.js("[...document.querySelectorAll('.kline')].map(k => k.firstChild.textContent)")
    assert {"Full-screen picture", "Freeze the live view", "Hold the average in the live view", "Find or do anything", "Select all"} <= set(names)
    assert set(keys(page)) == set(page.js("Object.keys(HD.KEYS)")) and "More" not in page.text(".kgroups h3")
    shown = set(page.text("#help .key") + page.text("#help kbd"))
    assert {"Space", "N", "P", "F", "L", "Q", "/", "?", "←", "→", "↑", "↓", "Enter", "Delete", "Ctrl+K"} <= shown


def test_shortcuts(page):
    page.click("#keysb")
    assert keys(page)["next"] == "N" and keys(page)["play"] == "Space"
    choose(page, "next", "x")
    assert keys(page)["next"] == "X" and page.js("HD.store.get('settings').keys") == {"next": "x"}
    count_steps(page)
    page.key("n"), page.key("x")
    assert page.js("steps") == 1
    page.reload()
    count_steps(page)
    page.key("n"), page.key("x")
    assert page.js("steps") == 1
    page.click("#keysb")
    page.click(".kline[data-k=next] .undo")
    assert keys(page)["next"] == "N" and "keys" not in page.js("HD.store.get('settings')") and page.js("!document.querySelector('.undo')")


def test_a_key_in_use_is_asked_for(page):
    page.click("#keysb")
    choose(page, "next", "F")
    assert page.text(".askk span") == ["F is for “Favourite”."] and "keys" not in page.js("HD.store.get('settings',{})")
    page.js("document.querySelectorAll('.askk button')[1].click()")
    assert keys(page)["next"] == "N" and keys(page)["favourite"] == "F" and page.js("document.activeElement.dataset.a") == "next"
    choose(page, "next", "F")
    assert page.js("document.activeElement.textContent") == "Use it here"
    page.js("document.activeElement.click()")
    assert keys(page)["next"] == "F" and keys(page)["favourite"] == "None"
    page.click(".kline[data-k=favourite] .undo")  # its first key is in use now, so this asks too
    assert page.text(".askk span") == ["F is for “Next”."]
    count_steps(page)
    page.key("f")
    assert page.js("[steps,HD.store.get('fav',[]).length]") == [1, 0]
    page.click("#keysb")
    page.click("#help .reset")
    assert keys(page)["next"] == "N" and keys(page)["favourite"] == "F"


def test_no_key(page):
    page.click("#keysb")
    choose(page, "next", "Backspace")
    assert keys(page)["next"] == "None" and page.js("HD.store.get('settings').keys") == {"next": ""}
    count_steps(page)
    page.key("n"), page.key("Backspace")
    assert page.js("steps") == 0


def test_keys_that_cannot_be_chosen(page):
    page.click("#keysb")
    for key in ("Tab", "Enter", "Shift", "Control"):
        choose(page, "next", key)
    assert keys(page)["next"] == "Press a key…"  # still waiting
    page.js("document.querySelector('.key.wait').focus()")
    page.press("Escape")
    assert keys(page)["next"] == "N" and opened(page) == ["help"] and "keys" not in page.js("HD.store.get('settings',{})")


def test_picture_of_the_keyboard(page):
    page.js("HD.store.change('settings', s => ({...s, keys: {next: 'ö', prev: 'w'}}), {})")
    page.click("#keysb")
    used = "[...document.querySelectorAll('.board .use')].map(b => b.dataset.b)"
    assert set(page.js("Object.values(HD.KEYS)")) | set("012345") == set(page.js(used))  # also a key the picture doesn't have
    page.js("document.querySelector('.board [data-b=w]').dispatchEvent(new PointerEvent('pointerenter'))")
    assert page.text(".board p") == ["W: Previous"]
    page.click(".board [data-b=a]")
    assert page.js("(l => { const r = l.getBoundingClientRect(), b = document.querySelector('#help .page').getBoundingClientRect(); return [l.dataset.k, r.top >= b.top && r.bottom <= b.bottom] })"
                   "(document.querySelector('.kline.at'))") == ["hold", True]


# ---- about

def test_about(page):
    page.click("#app")
    assert opened(page) == ["help"] and title(page) == "About Oli"
    assert page.text(".points dt") == ["Version", "Song list", "Sound tools", "Your data", "Your music", "Author", "Source code", "License"]
    links = page.js("[...document.querySelectorAll('#help .page a')].map(a => [new URL(a.href).protocol, a.target, a.rel])")
    assert links == [["mailto:", "", ""], ["https:", "_blank", "noopener noreferrer"], ["https:", "_blank", "noopener noreferrer"]]
    assert "Nifraz Navahz" in page.text(".points dd")[5] and page.text(".points dd span")[0] == build_player.VERSION
    assert "Version" not in page.text("#help .page .row")[0] and "© 2026" in page.text("#help .page .row")[0]
    figures = page.js("[...document.querySelectorAll('.figures > *')].map(d => [d.children[1].textContent, d.children[0].textContent])")
    songs, albums = page.js("[HD.songs.length, HD.albums.length]")
    assert figures[:2] == [["Songs", str(songs)], ["Albums", str(albums)]] and figures[2][0] == "Hours" and figures[3] == ["Years", "1995–2000"]


def test_figures_lead_somewhere(page):
    page.js("HD.setWords('meena')")
    page.click("#app")
    page.click(".figures button", 0)
    assert opened(page) == [] and page.js("HD.view.length === HD.songs.length")
    page.click("#app")
    page.click(".figures button", 1)
    page.wait("!!document.querySelector('.pane[data-k=albums]')?.offsetWidth")
    assert page.errors == []


def test_how_things_are(page):
    page.click("#app")
    lamps = "[...document.querySelectorAll('.lamp')].map(l => !l.classList.contains('no'))"
    assert page.js(lamps) == [True, False, False] and page.text(".points .btn") == ["Look for a new version", "Turn on", "Keep a copy"]
    page.click(".points .btn", 2)
    assert opened(page) == [] and page.js("!document.querySelector('#set [data-s=data]:not(nav *)').hidden")
    page.js("HD.auto.handle = {name: 'oli.json'}; HD.auto.able = true")
    page.click("#app")
    assert page.js(lamps) == [True, False, True] and "Copied by itself" in page.text(".points dd")[3]


def test_copied_details_are_not_private(page):
    page.js("window.copied = []; navigator.clipboard.writeText = async t => { copied.push(t) }")
    page.js(f"HD.auto.handle = {{name: 'secret name.json'}}; HD.auto.able = true; HD.play({AASAI}, 0); HD.audio.pause()")
    page.click("#app")
    page.js("[...document.querySelectorAll('#help .row .btn')].at(-1).click()")
    page.wait("copied.length === 1")
    text = page.js("copied[0]")
    assert f"Oli {build_player.VERSION}" in text and "Chrome" in text and not re.search(r"@|secret|Pulveli|file:|[A-Z]:\\|Users", text)


def test_the_words_light_the_sign(page):
    page.click("#app")
    assert page.js("[...document.querySelectorAll('.two button')].map(b => [...b.children].map(c => c.textContent))") == [["ஒலி", "oli", "sound"], ["ஒளி", "oḷi", "light"]]
    assert page.js("[...document.querySelector('.two button').children].every((c, i, l) => !i || c.getBoundingClientRect().top >= l[i - 1].getBoundingClientRect().bottom - 1)")  # three rows
    dim = "[...document.querySelectorAll('.badge g')].filter(g => g.classList.contains('dim')).map(g => g.classList[0])"
    for i, other in enumerate(("sun", "waves")):
        page.js(f"document.querySelectorAll('.two button')[{i}].dispatchEvent(new PointerEvent('pointerenter'))")
        assert page.js(dim) == [other]
        page.js(f"document.querySelectorAll('.two button')[{i}].dispatchEvent(new PointerEvent('pointerleave'))")
    assert page.js(dim) == []


@pytest.mark.parametrize("width,height", [(1366, 700), (360, 640)])
def test_about_fits(page, width, height):
    page.size(width, height)
    page.click("#app")
    assert page.js("[...document.querySelectorAll('.figures *, .points dd')].filter(e => e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline').map(e => e.textContent)") == []
    if width > 1000:
        assert page.js("(d => d.scrollHeight <= d.clientHeight)(document.querySelector('#help .page'))")
