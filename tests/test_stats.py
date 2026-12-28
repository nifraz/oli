"""The record of what was played, and the Statistics panel."""
import json
import time

import pytest

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"
PANEL = ".pane[data-k=stats]"


@pytest.fixture
def page(library, open_page):
    return open_page(library)


def songs(page):
    return page.js("Object.fromEntries(HD.songs.map(s=>[s.t,s.i]))")


def keep(page, log, plays=None):
    page.js(f"HD.store.change('log',()=>{json.dumps(log)});HD.store.change('plays',()=>({json.dumps(plays or {})}));1")


def test_log(page):
    page.js(f"HD.enough=()=>.3;HD.play({AASAI},0)")
    page.wait("HD.store.get('log',[]).length===2")
    page.js("HD.toggle()")
    log, now = page.js("HD.store.get('log')"), time.time()
    ids = songs(page)
    assert [e[1] for e in log] == [ids["Pulveli"], ids["Meenamma"]]
    assert all(now - 20 < e[0] <= now and isinstance(e[0], int) for e in log) and log[0][2] == 1


def test_log_follows_the_song(page):
    page.js(f"HD.enough=()=>.2;HD.audio.loop=true;HD.play({AASAI},0)")
    page.wait("HD.audio.currentTime>.1")
    page.js("window.t=0;let last=HD.audio.currentTime;HD.audio.addEventListener('timeupdate',()=>{const d=HD.audio.currentTime-last;last=HD.audio.currentTime;if(d>0)t+=d})")
    page.wait("t>2.2")
    page.js("HD.toggle()")
    page.wait("HD.audio.paused")
    page.js("new Promise(r=>setTimeout(r,100))")
    (entry,), heard = page.js("HD.store.get('log')"), page.js("t")
    assert abs(entry[2] - heard) <= 1
    page.js("HD.toggle()")
    page.wait("t>4.5")
    page.reload()  # pagehide
    (after,) = page.js("HD.store.get('log')")
    assert after[:2] == entry[:2] and after[2] >= 4


def test_skipped_songs_are_not_in_the_log(page):
    page.js(f"HD.enough=()=>5;HD.play({AASAI},0)")
    page.wait("HD.audio.currentTime>.05")
    page.js("HD.step(1);HD.toggle()")
    assert page.js("HD.store.get('log',[])") == []


def test_the_log_has_no_limit(page):
    ids = songs(page)
    page.js(f"HD.store.change('log',()=>Array.from({{length:20000}},(_,n)=>[n+1,'{ids['Meenamma']}',5]));HD.enough=()=>.3;HD.play([{AASAI}[0]],0)")
    page.wait(f"HD.store.get('plays',{{}})['{ids['Pulveli']}']")
    page.wait("HD.audio.ended")
    log = page.js("(l=>[l.length,l[0][0],l.at(-1)[1]])(HD.store.get('log'))")
    assert log == [20001, 1, ids["Pulveli"]] and page.js("Object.values(HD.store.get('plays'))[0][0]") == 1


def local(page, days, hour):
    """A time some days ago, at an hour of the clock on the wall."""
    return page.js(f"(()=>{{const d=new Date();d.setDate(d.getDate()-{days});d.setHours({hour},10,0,0);return Math.floor(d/1000)}})()")


def test_stats(page):
    ids = songs(page)
    log = [[local(page, 300, 7), ids["Snehithane"], 100], [local(page, 20, 21), ids["Pulveli"], 200], [local(page, 20, 21), ids["Snehithane"], 50],
           [local(page, 3, 21), ids["Pulveli"], 240], [local(page, 2, 0), ids["Meenamma"], 60], [local(page, 2, 5), "gone", 30]]
    keep(page, sorted(log))
    stats = lambda days: page.js(f"(s=>({{...s,top:Object.fromEntries(Object.entries(s.top).map(([k,l])=>[k,l.map(x=>[x.name,x.n])]))}}))(HD.stats({days}))")
    week = stats(7)
    assert (week["seconds"], week["plays"], week["songs"]) == (330, 3, 3)
    assert week["top"] == {"s": [["Pulveli", 1], ["Meenamma", 1]], "al": [["Aasai", 2]], "c": [["Deva", 2]],
                           "a": [["Unnikrishnan", 1], ["K. S. Chithra", 1], ["S. P. Balasubrahmanyam", 1]]}
    assert {n: x for n, x in enumerate(week["hours"]) if x} == {0: 60, 5: 30, 21: 240} and len(week["hours"]) == 24
    month = stats(30)
    assert (month["seconds"], month["plays"], month["songs"]) == (580, 5, 4) and month["top"]["s"][0] == ["Pulveli", 2] and month["top"]["al"] == [["Aasai", 3], ["Alai Payuthey", 1]]
    assert (stats(365)["seconds"], stats(365)["plays"]) == (680, 6) == (stats("null")["seconds"], stats("null")["plays"])


def test_old_plays(page):
    ids, start = songs(page), local(page, 1, 12)
    keep(page, [[start, ids["Pulveli"], 200]], {ids["Pulveli"]: [1, start], ids["Snehithane"]: [9, start - 9000000]})
    assert page.js("HD.stats(null).top.s.map(x=>[x.name,x.n])") == [["Snehithane", 9], ["Pulveli", 1]] and page.js("HD.stats(null).plays") == 10
    assert page.js("HD.stats(7).top.s.map(x=>x.name)") == ["Pulveli"]
    page.js("HD.ui.show('stats')")
    page.set(f"{PANEL} select", "all")
    day = page.js(f"new Date({start}*1000).toLocaleDateString('en-GB',{{day:'numeric',month:'long',year:'numeric'}})")
    assert f"Times and hours are recorded since {day}. Earlier plays count only in these lists." in page.text(PANEL)[0]


def test_empty(page):
    page.js("HD.ui.show('stats')")
    assert page.text(f"{PANEL} .none p") == ["Your listening shows up here as you play songs."]
    keep(page, [[local(page, 100, 12), songs(page)["Pulveli"], 200]])
    page.set(f"{PANEL} select", "7")
    assert page.text("#stats > p") == ["Nothing was played in this time."]


def test_panel(page):
    ids = songs(page)
    keep(page, [[local(page, 1, 21), ids["Pulveli"], 3700], [local(page, 1, 9), ids["Meenamma"], 60]])
    page.js("HD.ui.show('stats')")
    text = page.text(PANEL)[0]
    assert "1 h 3 min" in text and "Unnikrishnan" in text
    assert page.js(f"document.querySelectorAll('{PANEL} .hour').length") == 24
    tall = page.js(f"[...document.querySelectorAll('{PANEL} .hour i')].map(b=>b.getBoundingClientRect().height)")
    assert tall[21] == max(tall) and 0 < tall[9] < 6 and tall[3] == 0
    page.js(f"document.querySelectorAll('{PANEL} .hour')[21].dispatchEvent(new PointerEvent('pointerenter'))")
    assert page.text(f"{PANEL} .hours .tip") == [page.js("(h=>h(21)+' to '+h(22)+': ')(n=>new Date(2020,0,1,n).toLocaleTimeString([],{hour:'numeric'}))") + "1 h 2 min"]
    assert page.js(f"document.querySelectorAll('{PANEL} table tr').length") == 3  # a heading, and the hours with anything in them
    page.js(f"[...document.querySelectorAll('{PANEL} .top button')].find(b=>b.textContent==='Unnikrishnan').click()")
    assert page.js("HD.view.map(r=>r.s.t)") == ["Pulveli"]
    page.reload()
    assert page.js(f"document.querySelector('{PANEL} select').value") == "30"


def test_redrawing_keeps_the_place(page):
    page.size(1000, 500)
    keep(page, [[local(page, 1, 21), songs(page)["Pulveli"], 3700]])
    page.js("HD.ui.show('stats')")
    page.js("document.querySelector('#stats details').open = true; document.querySelector('#stats').scrollTop = 60")
    page.js("HD.store.change('plays', p => ({...p}))")
    assert page.js("[document.querySelector('#stats details').open, document.querySelector('#stats').scrollTop]") == [True, 60]


def test_space_opens_the_table(page):
    keep(page, [[local(page, 1, 21), songs(page)["Pulveli"], 3700]])
    page.js("HD.ui.show('stats'); window.toggled = 0; HD.toggle = () => toggled++; document.querySelector('#stats summary').focus()")
    page.press(" ")
    assert page.js("[toggled, document.querySelector('#stats details').open]") == [0, True]
