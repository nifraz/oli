"""Queues that are set aside and come back where they were."""
import pytest

from homes import album, at_home, pretend  # noqa: F401

FILMS = [album(t, y, songs=5) for t, y in (("Alai", "2000"), ("Bairavi", "2001"), ("Citizen", "2002"))]


def prepare(page):
    pretend(page)
    page.js("""for(const a of HD.players){let t=0,on=false;Object.defineProperties(a,{currentTime:{get:()=>t,set:v=>{t=v}},duration:{get:()=>200},readyState:{get:()=>4},paused:{get:()=>!on},
            src:{get:()=>a.u||'',set:()=>{t=0;a.dispatchEvent(new Event('loadedmetadata'))}}});
        a.play=()=>{on=true;a.onplay();return Promise.resolve()};a.pause=()=>{if(on){on=false;a.onpause()}}}window.at=t=>{HD.audio.currentTime=t;HD.audio.ontimeupdate()};
        window.film=(t,i=0)=>HD.play(HD.songs.filter(s=>s.al.t===t),i);1""")
    return page


@pytest.fixture
def page(at_home):
    return prepare(at_home(FILMS))


NOW = "[HD.state.queue[HD.state.pos].t,Math.round(HD.audio.currentTime),HD.state.queue.length]"
SETASIDE = "HD.queues().map(q=>[q.title,q.song.t,Math.round(q.t),q.ids.length])"


def test_comes_back(page):
    page.js("film('Alai',2);at(75);film('Bairavi');1")
    assert page.js(SETASIDE) == [["Alai", "Alai 3", 75, 5]]
    page.js("at(40);HD.swapQueue(0);1")
    assert page.js(NOW) == ["Alai 3", 75, 5] and page.js("HD.audio.paused") is False
    assert page.js(SETASIDE) == [["Bairavi", "Bairavi 1", 40, 5]]


def test_not_worth_keeping(page):
    page.js("film('Alai');at(5);film('Bairavi');HD.play([HD.songs[0]],0);at(90);film('Citizen');1")
    assert page.js(SETASIDE) == []
    page.js("at(100);film('Citizen',3);1")
    assert page.js(SETASIDE) == []  # the same list, from another song


def test_ten_and_the_kept_ones(page):
    page.js("film('Alai',1);HD.keepQueue('Morning');1")
    for n in range(12):
        page.js(f"HD.play(HD.songs.slice({n % 9},{n % 9 + 3 + n % 2}),1);1")
    got = page.js("HD.queues().map(q=>[q.name||'',q.ids[0]])")
    assert len(got) == 11 and got[0][0] == "Morning" and all(not name for name, _ in got[1:])


def test_a_kept_queue_moves_on(page):
    page.js("film('Alai',1);HD.keepQueue('Morning');HD.step(1);at(20);film('Bairavi',1);HD.swapQueue(0);at(60);HD.swapQueue(0);1")
    assert page.js("HD.queues().filter(q=>q.name).map(q=>[q.name,q.song.t,Math.round(q.t)])") == [["Morning", "Alai 3", 60]]


def test_dj_and_order_come_back(page):
    page.js("HD.setShuffle('songs');film('Alai',1);HD.step(1);1")
    order = page.js("HD.state.queue.map(s=>s.t)")
    page.js("HD.dj('chain',HD.songs[7]);HD.step(1);1")
    why = page.js("HD.reasons()")
    page.js("HD.swapQueue(0);1")
    assert page.js("HD.state.queue.map(s=>s.t)") == order and page.js("[HD.state.shuffle,HD.djOn()]") == ["songs", None]
    page.js("HD.swapQueue(0);1")
    assert page.js("HD.djOn()") == "chain" and page.js("HD.reasons()") == why


def test_long_queue_is_cut(at_home):
    page = prepare(at_home([album("Big", songs=900), album("Small", songs=2)]))
    page.js("film('Big',600);at(50);film('Small');1")
    assert page.js("HD.queues().map(q=>[q.ids.length,q.pos,q.song.t])") == [[350, 50, "Big 601"]]
    page.js("HD.swapQueue(0);1")
    assert page.js(NOW) == ["Big 601", 50, 350]


def test_after_a_reload_and_a_change(page):
    page.js("film('Alai',2);at(75);film('Bairavi');1")
    page.reload()
    prepare(page)
    assert page.js(SETASIDE) == [["Alai", "Alai 3", 75, 5]]
    page.js("HD.store.change('queues',l=>l.map(q=>({...q,ids:q.ids.map((x,i)=>i===2?'gone':x)})));HD.swapQueue(0);1")
    assert page.js(NOW)[0] == "Alai 4" and page.errors == []


def test_damaged(page):
    page.js("HD.store.put('queues',[{},7,null,{ids:['x'],pos:9}]);1")
    assert page.js("HD.queues().length") == 0
    page.js("film('Alai',2);film('Bairavi');1")
    assert page.js("HD.queues().length") == 1


def test_window(page):
    page.js("film('Alai',2);at(75);film('Bairavi',1);HD.ui.show('queue');1")
    page.click(".pane[data-k=queue] .queues")
    assert page.text("#queues .q b") == ["Bairavi", "Alai"]
    assert "5 songs, at Alai 3, 1:15" in page.text("#queues .q")[1]
    page.click("#queues .keep", 1)
    page.js("document.querySelector('#dlg input').value='Evening';document.querySelector('#dlg .go').click()")
    page.wait("[...document.querySelectorAll('#queues .q b')].some(b=>b.textContent==='Evening')")
    page.click("#queues .q", 1)
    assert page.js(NOW) == ["Alai 3", 75, 5] and page.js("document.querySelector('#queues').open") is False
    page.click(".pane[data-k=queue] .queues")
    assert page.text("#queues .q b") == ["Evening", "Bairavi"]
    page.click("#queues .rm")
    assert page.js("HD.queues().length") == 0
    page.js("document.querySelector('#msg button').click()")
    assert page.js("HD.queues().length") == 1
