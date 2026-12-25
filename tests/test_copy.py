"""The copy that makes itself, and two ways back."""
import pytest

FAKE = """window.said=[];window.back=null;HD.say=(t,u)=>{said.push(t);back=u};
window.file=(name,text='')=>{const f={name,text,state:'granted',asked:0,writes:0,async getFile(){return{text:async()=>f.text}},
    async createWritable(){if(f.state!=='granted')throw new DOMException('no','NotAllowedError');let t='';return{write:async x=>{t+=x},close:async()=>{f.text=t;f.writes++}}},
    async queryPermission(){return f.state},async requestPermission(){f.asked++;if(f.state==='prompt')f.state=f.answer||'granted';return f.state}};return f};
window.one=file('oli-data.json');window.showSaveFilePicker=async()=>one;window.showOpenFilePicker=async()=>[one];HD.auto.after=50;1"""


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js(FAKE)
    return p


def test_off_at_first(page):
    page.wait("!!document.querySelector('#auto .btn')")  # once the browser has opened its store
    assert page.text("#auto .btn") == ["Choose a file…", "Bring back a copy…"] and page.text("#auto p")[0].startswith("Off.")


def test_written_after_a_change(page):
    page.js("HD.auto.choose()")
    assert page.js("one.writes") == 1 and page.js("said.at(-1)") == "From now on Oli keeps a copy in oli-data.json."
    page.js("HD.favourite(HD.songs[0]); 1")
    page.wait("one.writes === 2")
    assert page.js("JSON.parse(one.text).fav.length") == 1 and page.js("JSON.parse(one.text).app") == "hd-player"
    assert page.text("#auto p")[0].startswith("Into oli-data.json, a minute after each change. Last written")


def test_a_full_copy_is_not_written_over(page):
    page.js("HD.store.change('plays', () => Object.fromEntries(Array.from({length: 40}, (_, i) => ['x' + i, [1, 1700000000]]))); HD.auto.choose()")
    page.js("HD.store.change('plays', () => ({})); 1")
    page.wait("HD.auto.odd")
    assert page.js("Object.keys(JSON.parse(one.text).plays).length") == 40 and page.text("#auto .btn")[:2] == ["Bring it back", "Write over it"]
    page.click("#auto .btn")
    page.wait("Object.keys(HD.store.get('plays')).length === 40")
    assert page.js("HD.auto.odd") is None


def test_permission_asked_once(page):
    page.js("HD.auto.choose()")
    page.js("one.state='prompt';HD.auto.able=false;one.asked=0;HD.favourite(HD.songs[0]); 1")
    page.js("HD.audio.loop=true;HD.play(HD.songs, 0)")
    page.wait("one.writes === 2")
    assert page.js("one.asked") == 1


def test_permission_refused(page):
    page.js("HD.auto.choose()")
    page.js("one.state='prompt';one.answer='denied';HD.auto.able=false;one.asked=0;HD.favourite(HD.songs[0]); 1")
    page.js("HD.audio.loop=true;HD.play(HD.songs, 0)")
    page.wait("one.asked === 1 && document.querySelector('#auto p').textContent.startsWith('Waiting')")
    page.js("HD.step(1)")
    page.js("new Promise(r => setTimeout(r, 150))")
    assert page.js("[one.asked, one.writes]") == [1, 1]


def test_bring_back_into_an_empty_browser(page):
    page.js("HD.favourite(HD.songs[0]); one.text = JSON.stringify(HD.exportData()); HD.favourite(HD.songs[0]); 1")
    page.js("HD.bringBack()")
    assert page.js("HD.store.get('fav').length") == 1 and page.js("said.some(t => t.startsWith('Imported'))") and page.js("HD.auto.handle === one")


def test_something_else(page):
    page.js("one.text = '{\"a\":1}'; HD.bringBack()")
    assert "not a copy" in page.js("said.at(-1)") and page.js("HD.auto.handle") is None


def test_turn_off(page):
    page.js("HD.auto.choose()")
    page.js("[...document.querySelectorAll('#auto .btn')].find(b => b.textContent === 'Turn off').click()")
    page.wait("document.querySelector('#auto p').textContent.startsWith('Off')")
    page.js("HD.favourite(HD.songs[0]); 1")
    page.js("new Promise(r => setTimeout(r, 150))")
    assert page.js("one.writes") == 1 and page.errors == []


def test_home_offers_it(library, open_page):
    page = open_page(library, home=True)
    page.js("HD.ui.use('Home')")
    assert page.text("#home [data-r=back] h2, #home [data-r=back] h3") == ["Were you here before?"]
    page.js("HD.favourite(HD.songs[0]); 1")
    page.wait("!document.querySelector('#home [data-r=back]')?.getClientRects().length")
