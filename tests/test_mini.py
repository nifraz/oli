"""The mini player: its three shapes, what stays while a song plays, the next songs, and its way back to Oli."""
import pytest

from browser import Page

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
W = "documentPictureInPicture.window"
CLIPPED = """[...w.body.querySelectorAll('button, .t, .prog, .times')].filter(e => { const r = e.getBoundingClientRect();
    return r.width && (r.left < -1 || r.top < -1 || r.right > w.defaultView.innerWidth + 1 || r.bottom > w.defaultView.innerHeight + 1) }).map(e => e.className)"""


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said=[];const say=HD.say;HD.say=(...t)=>{said.push(t[0]);say(...t)}")
    p.js(f"HD.audio.loop=true;HD.play({AASAI},0)")
    p.wait("HD.audio.currentTime>.1")
    return p


def opened(page):
    """Open it, and give the page of the small window, for real sizes and real clicks."""
    had = {t["targetId"] for t in page.browser.send("Target.getTargets")["targetInfos"]}
    page.js("(i => i.checked || i.click())(document.querySelector('#barticks input[data-k=mini]')); 1")  # at first it is under "More"
    page.tap("#mini")
    page.wait(f"!!{W}?.document.querySelector('.pic')")
    page.js(f"window.w={W}.document;1")
    new = [t for t in page.browser.send("Target.getTargets")["targetInfos"] if t["targetId"] not in had and t["type"] == "page"]
    mini = object.__new__(Page)
    mini.browser, mini.errors = page.browser, []
    mini.session = page.browser.send("Target.attachToTarget", targetId=new[0]["targetId"], flatten=True)["sessionId"]
    page.browser.pages[mini.session] = mini
    mini.send("Runtime.enable")
    return mini


def test_from_more(page):
    page.tap("#barmore")
    page.tap("#menu button", page.js("[...document.querySelectorAll('#menu button')].findIndex(b => b.textContent.startsWith('Mini player'))"))
    page.wait(f"!!{W}?.document.querySelector('.pic')")


def sized(page, mini, width, height):
    mini.size(width, height)
    page.wait(f"w.defaultView.innerWidth==={width}&&w.defaultView.innerHeight==={height}")
    page.js("new Promise(r=>setTimeout(r,120))")


def test_it_plays(page):
    opened(page)
    assert page.js("w.querySelector('b').textContent") == "Pulveli" and page.js("w.querySelectorAll('.pic,.hrt,.prev,.pp,.next,.size,input[type=range]').length") == 7
    page.js("w.querySelector('.next').dispatchEvent(new PointerEvent('pointerover',{bubbles:true,pointerType:'mouse'}))")
    page.wait("w.querySelector('#tipname span')?.textContent==='Next'")  # in its own window, and in Oli's look
    page.js("w.querySelector('.hrt').click()")
    assert page.js("HD.store.get('fav').length") == 1 and page.js("w.querySelector('.hrt').getAttribute('aria-pressed')") == "true"
    page.js("w.querySelector('.next').click()")
    page.wait("w.querySelector('b').textContent==='Meenamma'&&!HD.audio.paused")
    page.js("w.body.dispatchEvent(new KeyboardEvent('keydown',{key:' ',bubbles:true,cancelable:true}))")
    page.wait("HD.audio.paused")
    page.js("w.querySelector('.pp').click()")
    page.wait("!HD.audio.paused")
    page.js(f"{W}.close()")
    page.wait(f"!{W}")
    assert not page.js("HD.audio.paused")
    page.js("HD.step(1)")  # nothing is left behind that still wants to paint
    assert page.errors == []


def test_pausing_keeps_the_buttons(page):
    opened(page)
    page.js("window.b=w.querySelector('.pp');b.focus();window.p=w.querySelector('.pic img');b.click()")
    page.wait("HD.audio.paused&&b.getAttribute('aria-label')==='Play'")
    assert page.js("b.isConnected&&w.activeElement===b&&w.querySelector('.pic img')===p")
    page.js("w.querySelector('.next').focus();w.querySelector('.next').click()")
    page.wait("w.querySelector('b').textContent==='Meenamma'")
    assert page.js("w.activeElement.className") == "ic next"  # also when another song is drawn


@pytest.mark.parametrize("width,height,shape", [(320, 52, "slim"), (240, 52, "slim"), (300, 109, "slim"), (300, 110, "card"), (380, 150, "card"),
                                                (900, 200, "card"), (300, 300, "tall"), (240, 250, "tall"), (320, 560, "tall")])
def test_shape_follows_the_size(page, width, height, shape):
    """Nothing is cut off at any size."""
    mini = opened(page)
    sized(page, mini, width, height)
    assert page.js("['slim','card','tall'].filter(k=>w.body.classList.contains(k))") == [shape]
    assert page.js(CLIPPED) == [] and mini.errors == page.errors == []
    assert page.js("w.documentElement.scrollHeight<=w.defaultView.innerHeight&&w.querySelector('.t').offsetWidth>40")


def test_button_for_the_next_shape(page):
    mini = opened(page)
    for label, shape in (("Big cover", "tall"), ("Slim bar", "slim"), ("Card", "card")):
        assert page.js("w.querySelector('.size').getAttribute('aria-label')") == label
        mini.tap(".size")
        page.wait(f"w.body.classList.contains('{shape}')")
    assert page.js("said.filter(t=>/size/.test(t))") == []


def test_its_size_is_kept(page):
    mini = opened(page)
    sized(page, mini, 320, 52)
    page.wait("HD.store.get('settings').mini?.join()==='320,52'")
    page.reload()
    page.js("const ask=documentPictureInPicture.requestWindow;documentPictureInPicture.requestWindow=o=>{window.asked=o;return Promise.reject()};HD.mini()")
    page.wait("window.asked?.width===320&&asked.height===52")


def test_next_songs(page):
    page.js("HD.play([...HD.songs],0)")
    mini = opened(page)
    sized(page, mini, 320, 560)
    names = "[...w.querySelectorAll('.nx .cut')].map(e=>e.firstChild.textContent)"
    queue = page.js("HD.state.queue.map(s=>s.t)")
    assert page.js(names) == queue[1:4]
    page.js("HD.remove(1)")
    assert page.js(names) == queue[2:5]
    page.js("w.querySelectorAll('.nx button')[1].click()")
    page.wait("HD.state.pos===2")
    assert page.js("w.querySelector('b').textContent") == queue[3]
    page.js("HD.setRepeat('');HD.play(HD.state.queue,HD.state.queue.length-1)")
    page.wait("w.querySelector('.nx').hidden")
    page.js("HD.setRepeat('all')")
    assert len(page.js(names)) == 3
    sized(page, mini, 300, 300)
    assert page.js(names) == []


def test_the_cover_leads_to_the_song(page):
    page.tab("Albums")
    page.js("HD.setWords('nothing like it')")
    mini = opened(page)
    mini.tap(".pic")
    page.wait("HD.view.some(r=>r.s?.t==='Pulveli')&&!!document.querySelector('.pane[data-k=songs]')")
    assert page.errors == []


def test_wheel_is_the_volume(page):
    page.js("document.querySelector('#vol').value=50;document.querySelector('#vol').oninput()")
    mini = opened(page)
    x, y = mini.at(".t")
    mini._mouse("mouseWheel", x, y, deltaX=0, deltaY=-100)
    page.wait("document.querySelector('#vol').value==='55'&&w.querySelector('.loud')?.textContent==='Volume 55%'")
    page.wait("!w.querySelector('.loud')")
    x, y = mini.at(".prog input")
    mini._mouse("mouseWheel", x, y, deltaX=0, deltaY=-100)  # over the line it winds the song
    page.js("new Promise(r=>setTimeout(r,200))")
    assert page.js("document.querySelector('#vol').value") == "55"


def test_waveform_and_light(page):
    opened(page)
    on = "w.querySelector('.prog').classList.contains('on')"
    assert page.js(on) is False  # the plain line until there is a waveform
    page.js("HD.whole.learn(HD.songs.find(s=>s.t==='Pulveli'),{wave:Float32Array.from({length:600},(_,i)=>1+i%7),tp:0})")
    assert page.js(on) and page.js("(c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(v=>v>0))(w.querySelector('.prog canvas'))")
    glow = "getComputedStyle(w.querySelector('.glow')).display"
    assert page.js(glow) == "block"
    page.js("[...document.querySelectorAll('#lights button')].find(b=>b.textContent==='Off').click()")
    assert page.js(glow) == "none"


def test_without_a_song(library, open_page):
    page = open_page(library)
    opened(page)
    assert page.js("w.querySelector('b').textContent") == "Nothing is playing" and page.js("w.querySelector('.pic').disabled") and page.errors == []


def test_no_mini(library, open_page):
    page = open_page(library)
    page.send("Page.addScriptToEvaluateOnNewDocument", source="delete window.documentPictureInPicture")
    page.reload()
    assert page.js("document.querySelector('#mini').hidden") and page.js("typeof HD.mini") == "function"
