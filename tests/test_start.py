"""What Oli shows while it starts: a copy of how it looked, over the page that is not ready yet."""
import json

import pytest

COPY = "document.querySelector('#boot')"
# where things are and what they say, in the copy or on the page
PLACES = """(root=>{const out={},see=(k,e)=>{const r=e.getBoundingClientRect();if(r.width&&r.height)out[k]=[r.left,r.top,r.width,r.height].map(Math.round)};
  const all=(k,q)=>[...root.querySelectorAll(q)].forEach((e,i)=>see(k+' '+(e.dataset.k||i),e));
  all('panel','#ws .pane');all('heading','#ws .pane>header h2');all('column','#ws .col');all('tab','#tabs .tab');all('top','#top>*');all('bar','#bar');all('part','#bar>*');all('button','#btns>*,#end>*');all('cover','#now .cov');all('name','#now b');return out})"""
SAYS = "(root=>['#now b','#t0','#t1','#tabs [aria-selected=true]','#ws h2'].map(q=>[...root.querySelectorAll(q)].map(e=>e.textContent)))"
LOOKS = "[getComputedStyle(document.body).backgroundColor,...['--acc','--pane','--bg','--ff'].map(k=>getComputedStyle(document.body).getPropertyValue(k)),document.documentElement.dataset.shape]"


def hold(page, saved=None):
    """Open the page again, with the song list held back. `saved` stands in for what was remembered."""
    for _ in range(6):  # now and then the browser gives a page empty storage, see Page.goto
        if saved is not None:
            page._go(page.browser.blank.as_uri())
            page.js(f"localStorage.setItem('hdplayer:frame',{json.dumps(saved)})")
        page.js("localStorage.setItem('test-mark',1);window.__old=1;new Promise(r=>setTimeout(r,100))")
        page.send("Fetch.enable", patterns=[{"urlPattern": "*library.js"}])
        page.send("Page.navigate", url=page.html.as_uri())
        page.wait(f"!window.__old&&!!{COPY}")
        if page.js("(m=>{localStorage.removeItem('test-mark');return m})(localStorage.getItem('test-mark'))"):
            return page
        page.send("Fetch.disable")
        page._go(page.browser.blank.as_uri())
    raise RuntimeError("The page never got its storage")


def let_go(page):
    page.send("Fetch.disable")
    page.wait("document.readyState==='complete'&&!!window.HD?.ui")
    page.wait(f"!{COPY}")
    return page


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def play_one(page):
    page.js("HD.play(HD.albums.find(a=>a.t==='Aasai').s,1);1")
    page.wait("document.body.classList.contains('sounding')")
    page.js("HD.toggle();1")


def test_first_time(page):
    """Nothing is remembered yet: the sign of Oli, and nothing of the page that is not ready."""
    hold(page, "")
    assert page.js(f"{COPY}.className") == "sign" and page.js("!!document.querySelector('#boot svg')")
    assert page.js("getComputedStyle(document.querySelector('#top')).visibility") == "hidden"
    assert page.js("getComputedStyle(document.querySelector('#pp')).visibility") == "hidden"
    let_go(page)
    assert page.js("getComputedStyle(document.querySelector('#pp')).visibility") == "visible" and page.errors == []


@pytest.mark.parametrize("skin", ["oli", "silk", "glass", "nine", "text"])
@pytest.mark.parametrize("bar", ["two", "slim", "island"])
def test_nothing_moves(page, skin, bar):
    if bar != "two" and skin not in ("oli", "silk"):
        pytest.skip("two skins are enough for the other bars")
    page.js(f"HD.store.change('settings',s=>({{...s,skin:{json.dumps(skin)},theme:'dark',bar:{{style:{json.dumps(bar)}}}}}),{{}});1")
    page.reload()
    play_one(page)
    hold(page)
    copy, said, looks = page.js(f"{PLACES}({COPY})"), page.js(f"{SAYS}({COPY})"), page.js(LOOKS)
    let_go(page)
    assert len(copy) > 25 and copy == page.js(f"{PLACES}(document)")
    assert said[0] == ["Meenamma"] and said == page.js(f"{SAYS}(document)")
    assert looks == page.js(LOOKS) and page.errors == []


@pytest.mark.parametrize("skin", ["silk", "cassette"])
def test_the_line_of_the_song(page, skin):
    """It is drawn, up to where the song was left, and Oli goes on there."""
    page.js(f"HD.store.change('settings',s=>({{...s,skin:{json.dumps(skin)}}}),{{}});1")
    page.reload()
    play_one(page)
    page.js("HD.audio.currentTime=.7;new Promise(r=>setTimeout(r,400))")
    share = "Math.round(getComputedStyle(document.querySelector('%s #seek')).getPropertyValue('--p')*20)"
    hold(page)
    drawn = page.js(f"{COPY}.querySelector('img#wave').src")
    assert page.js(share % "#boot") == 14
    let_go(page)
    page.js("new Promise(r=>setTimeout(r,400))")
    assert page.js(share % "#bar") == 14 and len(drawn) > 500 and drawn == page.js("document.querySelector('canvas#wave').toDataURL()")


def test_the_place_is_there_at_once(page):
    """Before the file is open, too: it does not show 0:00 first."""
    play_one(page)
    page.js("HD.audio.currentTime=.7;new Promise(r=>setTimeout(r,400))")
    extra = page.send("Page.addScriptToEvaluateOnNewDocument", source="document.addEventListener('DOMContentLoaded',()=>{const a=HD.audio;window.first=[a.readyState,Math.round(document.querySelector('#seek').value/50)]})")
    page.reload()
    page.send("Page.removeScriptToEvaluateOnNewDocument", **extra)
    assert page.js("first") == [0, 14]


def test_folded_and_tabbed(page):
    page.js("HD.ui.fold('filter',true);HD.ui.tabbed('details',true);1")
    page.js("new Promise(r=>setTimeout(r,300))")
    hold(page)
    copy = page.js(f"{PLACES}({COPY})")
    assert page.js(f"{COPY}.querySelectorAll('.ptabs button').length") == 2 and page.js(f"!!{COPY}.querySelector('.rail')")
    let_go(page)
    assert copy == page.js(f"{PLACES}(document)")


def test_only_what_stays_the_same(page):
    """No songs, no numbers, nothing that plays, and nothing to click or to reach with a key."""
    play_one(page)
    page.js("HD.toggle();1")
    page.wait("document.body.classList.contains('sounding')")
    hold(page)
    assert page.js(f"{COPY}.querySelectorAll('#ws .pb :not(.bones),.bars').length") == 0 and page.js(f"[...{COPY}.querySelectorAll('#ws .pb')].every(e=>!e.textContent)")
    assert page.js("document.body.classList.contains('sounding')") is False
    assert page.js(f"{COPY}.querySelector('.in').inert") is True and page.js("document.elementFromPoint(700,400).closest('#boot')!=null")
    shape = page.js(f"{COPY}.querySelector('#pp').innerHTML")
    let_go(page)
    assert shape == page.js("document.querySelector('#pp').innerHTML")


def test_the_tab_it_opens_on(library, open_page):
    """It was left on another tab, but opens on Home."""
    page = open_page(library, home=True)
    page.js("new Promise(r=>setTimeout(r,900))")
    page.tab("Library")
    hold(page)
    copy, said = page.js(f"{PLACES}({COPY})"), page.js(f"{SAYS}({COPY})")
    assert said[3] == ["Home"] and said[4] == ["Home"]
    let_go(page)
    assert copy == page.js(f"{PLACES}(document)") and page.text("#tabs [aria-selected=true]") == ["Home"]


def test_the_tab_it_opens_on_has_changed(library, open_page):
    """What is remembered of a tab that is no longer like that is not shown."""
    page = open_page(library)
    page.js("new Promise(r=>setTimeout(r,900))")
    page.js("HD.store.change('settings',s=>({...s,start:'home'}),{});1")
    hold(page)
    assert page.js(f"{SAYS}({COPY})")[3:] == [["Home"], []]
    let_go(page)


def test_another_width(page):
    play_one(page)
    page.js("new Promise(r=>setTimeout(r,900))")
    kept = page.js("localStorage.getItem('hdplayer:frame')")
    page.size(1100, 800)
    hold(page, kept)
    assert page.js(f"getComputedStyle({COPY}.querySelector('#pp')).visibility") == "hidden" and page.js(f"{COPY}.querySelectorAll('.pane').length") > 2
    let_go(page)
    page.size(700, 800)
    hold(page, kept)
    assert page.js(f"{COPY}.className") == "sign"
    let_go(page)


@pytest.mark.parametrize("junk", ["{", "null", "[]", "7", '"x"', '{"at":1}', '{"v":1}'])
def test_damaged(page, junk):
    hold(page, junk)
    assert page.js(f"{COPY}.className") == "sign"
    let_go(page)
    assert page.errors == [] and page.js("document.querySelectorAll('.pane').length") > 2


def test_goes_when_the_start_fails(own_library, open_page):
    page = open_page(own_library)
    text = own_library.read_text("utf-8")
    own_library.write_text(text.replace("/* ---- start ---- */", "throw Error('made to fail');"), "utf-8")
    page.goto(own_library)
    page.wait(f"!{COPY}")
    assert any("made to fail" in e for e in page.errors)
    assert page.js("getComputedStyle(document.querySelector('#top')).visibility") == "visible"


def test_of_another_library(library, own_library, open_page):
    """Pages opened from the disk share what the browser keeps."""
    page = open_page(library)
    play_one(page)
    page.html = own_library
    hold(page)
    assert page.js(f"{COPY}.className") == "sign"
    let_go(page)


@pytest.mark.parametrize("less", [True, False])
def test_waiting(page, less):
    page.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce" if less else "no-preference"}])
    hold(page)
    line = f"getComputedStyle({COPY}.querySelector('[role=status]')).opacity"
    assert page.js(f"{COPY}.querySelector('[role=status]').textContent") == "Reading your songs…" and page.js(line) == "0"
    moving = page.js(f"{COPY}.getAnimations({{subtree:true}}).filter(a=>a.effect.getTiming().iterations===Infinity).length")
    assert (moving == 0) if less else (moving > 0)
    page.wait(f"{line}==='1'", 8)
    assert page.js("performance.now()") > 2900
    let_go(page)


def test_a_name_with_markup(library, open_page):
    page = open_page(library)
    page.js("HD.play(HD.songs.filter(s=>s.t.includes('</script>')),0);1")
    page.wait("document.querySelector('#now b')?.textContent.includes('</script>')")
    hold(page)
    assert page.js(f"{COPY}.querySelector('#now b').textContent").startswith("</script>")
    let_go(page)
    assert page.errors == []
