"""Playlists that fill themselves from rules."""
import json

import pytest

ROW = ".pane[data-k=songs] .tr"
DAY = 86400


@pytest.fixture
def page(library, open_page):
    p = open_page(library)
    p.js("window.said=[];const say=HD.say;HD.say=(...t)=>{said.push(t[0]);say(...t)}")
    return p


def rule(page, *when, **more):
    made = {"name": "x", "all": True, "when": [dict(zip("f op v".split(), w)) for w in when], "limit": 0, "order": "album", **more}
    return page.js(f"HD.rule({json.dumps(made)}).map(s=>s.t)")


def played(page, **titles):
    """How often, and how many days ago."""
    page.js("HD.store.change('plays',()=>Object.fromEntries(Object.entries(%s).map(([t,[n,ago]])=>"
            "[HD.songs.find(s=>s.t===t).i,[n,Math.floor(Date.now()/1000)-ago*86400]])))" % json.dumps(titles))


def save(page, *rules):
    page.js("HD.store.change('rules',()=>%s)" % json.dumps([{"all": True, "limit": 0, "order": "album", **r} for r in rules]))


DEVA = ("c", "is", "Deva")


def test_rule(page):
    played(page, Pulveli=(1, 1), Meenamma=(1, 100))
    assert rule(page, DEVA, ("played", "notwithin", 90)) == ["Meenamma", "Shockadikkudhu"]
    assert rule(page, DEVA, ("played", "within", 90)) == ["Pulveli"]


def test_any(page):
    played(page, Pulveli=(1, 1), Meenamma=(1, 100), Snehithane=(3, 2))
    assert rule(page, DEVA, ("played", "within", 90), all=False) == ["Pulveli", "Meenamma", "Shockadikkudhu", "Snehithane"]
    assert rule(page, ("c", "is", "Deva"), ("c", "is", "A.R. Rahman"), all=False) == \
        ["Pulveli", "Meenamma", "Shockadikkudhu", "Snehithane", "Pachai Nirame", "Endrendrum Punnagai"]


def test_every_kind_of_condition(page):
    played(page, Pulveli=(3, 1), Meenamma=(1, 1))
    page.js("HD.rate([HD.songs.find(s=>s.t==='Pulveli')],4);HD.rate([HD.songs.find(s=>s.t==='Meenamma')],2);HD.favourite(HD.songs.find(s=>s.t==='Meenamma'))")
    for when, songs in ((("rate", "atleast", 3), ["Pulveli"]), (("plays", "atleast", 1), ["Pulveli", "Meenamma"]), (("plays", "atmost", 0), ["Shockadikkudhu"]),
                        (("rate", "atmost", 3), ["Meenamma", "Shockadikkudhu"]), (("fav", "is", True), ["Meenamma"]), (("fav", "is", False), ["Pulveli", "Shockadikkudhu"]),
                        (("length", "atmost", 1), ["Pulveli", "Meenamma", "Shockadikkudhu"]), (("length", "atleast", 1), []), (("a", "not", "Unnikrishnan"), ["Meenamma", "Shockadikkudhu"]),
                        (("added", "within", 30000), ["Pulveli", "Meenamma", "Shockadikkudhu"]), (("added", "notwithin", 30000), []),
                        (("dec", "is", "1990s"), ["Pulveli", "Meenamma", "Shockadikkudhu"]), (("folder", "is", "Tamil/2000s"), []), (("folder", "is", "Tamil"), ["Pulveli", "Meenamma", "Shockadikkudhu"])):
        assert rule(page, DEVA, when) == songs, when


def test_limit_and_order(page):
    played(page, Pulveli=(2, 1), Meenamma=(5, 100), Snehithane=(3, 2))
    assert rule(page, order="most", limit=2) == ["Meenamma", "Snehithane"]
    assert rule(page, DEVA, order="least") == ["Shockadikkudhu", "Meenamma", "Pulveli"]
    assert len(rule(page, order="random", limit=4)) == 4 == len(set(rule(page, order="random", limit=4)))
    assert rule(page, DEVA, order="?", limit="?") == ["Pulveli", "Meenamma", "Shockadikkudhu"]  # from a file made by hand


def test_unknown_field_matches_nothing(page):
    assert rule(page, ("newer", "is", "x")) == [] == rule(page, ("newer", "not", "x")) == rule(page, ("c", "newer", "Deva"))


def field(page, n, name, value):
    page.js(f"{{const e=document.querySelectorAll('#rule .when')[{n}].querySelector('.{name}');e.value={json.dumps(value)};e.dispatchEvent(new Event('input',{{bubbles:true}}));e.dispatchEvent(new Event('change',{{bubbles:true}}))}}")


def test_builder(page):
    page.js("HD.ui.show('lists')")
    page.click(".pane[data-k=lists] .rules")
    page.wait("document.querySelector('#rule').open")
    field(page, 0, "f", "c"), field(page, 0, "v", "Deva")
    assert page.text("#rule .hits") == ["3 songs match now"]
    page.click("#rule .more")
    field(page, 1, "f", "plays"), field(page, 1, "op", "atmost"), field(page, 1, "v", "0")
    page.set("#rule .name", "Unheard Deva")
    page.click("#rule .go")
    page.wait("!document.querySelector('#rule').open")
    assert page.js("HD.store.get('rules')") == [{"name": "Unheard Deva", "all": True, "limit": 0, "order": "album", "when": [
        {"f": "c", "op": "is", "v": "Deva"}, {"f": "plays", "op": "atmost", "v": 0}]}]
    assert page.js("HD.query.source") == {"kind": "rule", "name": "Unheard Deva"}
    assert page.text(f"{ROW} [data-c=t]") == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    played(page, Pulveli=(1, 0))
    assert len(page.text(f"{ROW} [data-c=t]")) == 3  # it stays as it is while it is open
    page.js("HD.setSource({kind:'library'});HD.setSource({kind:'rule',name:'Unheard Deva'})")
    assert page.text(f"{ROW} [data-c=t]") == ["Meenamma", "Shockadikkudhu"]


def menu(page, name, item):
    page.js(f"[...document.querySelectorAll('.pane[data-k=lists] .li')].find(r=>r.textContent.startsWith({json.dumps(name)})).dispatchEvent(new MouseEvent('contextmenu',{{bubbles:true,cancelable:true,clientX:50,clientY:200}}))")
    page.js(f"[...document.querySelectorAll('#menu button')].find(b=>b.textContent==={json.dumps(item)}).click()")


def test_edit_rename_delete(page):
    save(page, {"name": "One", "when": [{"f": "c", "op": "is", "v": "Deva"}]}, {"name": "Two", "when": []})
    page.js("HD.ui.show('lists');HD.setSource({kind:'rule',name:'One'})")
    menu(page, "One", "Edit rules…")
    page.wait("document.querySelector('#rule').open")
    assert page.js("[document.querySelector('#rule .name').value,document.querySelector('#rule .when .v').value]") == ["One", "Deva"]
    field(page, 0, "op", "not"), page.set("#rule .name", "Two")
    page.click("#rule .go")
    assert page.js("HD.store.get('rules').map(r=>[r.name,r.when.length&&r.when[0].op])") == [["Two (2)", "not"], ["Two", 0]]
    assert page.js("HD.query.source.name") == "Two (2)" and "Pulveli" not in page.text(f"{ROW} [data-c=t]")
    menu(page, "Two (2)", "Delete")
    assert page.js("[HD.store.get('rules').map(r=>r.name),HD.query.source.kind]") == [["Two"], "library"]
    page.click("#msg button")
    assert page.js("HD.store.get('rules').map(r=>r.name)") == ["Two (2)", "Two"]


def test_cancel_keeps_the_rules(page):
    save(page, {"name": "One", "when": [{"f": "c", "op": "is", "v": "Deva"}]})
    page.js("HD.ui.show('lists')")
    menu(page, "One", "Edit rules…")
    field(page, 0, "v", "")
    page.click("#rule .no")
    assert page.js("HD.store.get('rules')[0].when[0].v") == "Deva" and not page.js("document.querySelector('#rule').open")


def test_unfinished_conditions_are_left_out(page):
    page.js("HD.ui.show('lists')")
    page.click(".pane[data-k=lists] .rules")
    page.click("#rule .go")
    assert page.js("document.querySelector('#rule').open")  # it needs a name
    page.set("#rule .name", "Fifty at random")
    page.click("#rule .go")
    assert page.js("HD.store.get('rules')[0].when") == [] and page.js("HD.view.length") == 8


def test_rule_with_nothing_to_match(page):
    save(page, {"name": "Gone", "when": [{"f": "c", "op": "is", "v": "<b>M. S. Viswanathan</b>"}]}, {"name": "None", "when": [{"f": "plays", "op": "atleast", "v": 9}]})
    page.js("HD.setSource({kind:'rule',name:'Gone'})")
    assert page.text(".pane[data-k=songs] .none p") == ["<b>M. S. Viswanathan</b> is not in the library now, so no song matches."]
    page.js("HD.setSource({kind:'rule',name:'None'})")
    assert page.text(".pane[data-k=songs] .none p") == ["No song matches these rules now."]


def test_a_rule_works_like_other_lists(page):
    save(page, {"name": "Deva", "when": [{"f": "c", "op": "is", "v": "Deva"}]})
    page.js("HD.ui.show('lists')")
    menu(page, "Deva", "Play")
    assert page.js("HD.state.queue.map(s=>s.t)") == ["Pulveli", "Meenamma", "Shockadikkudhu"]
    page.js("HD.setSource({kind:'rule',name:'Deva'});HD.setWords('meena')")
    assert page.text(f"{ROW} [data-c=t]") == ["Meenamma"] and page.text("#chips .src")[0].startswith("Rules: Deva")


def test_folder_from_the_suggestions(page):
    page.js("HD.ui.show('lists')")
    page.click(".pane[data-k=lists] .rules")
    field(page, 0, "f", "folder")
    names = page.js("[...document.querySelectorAll('#rule .when datalist option')].map(o => o.value)")
    assert "Tamil/1990s" in names and "1990s" not in names
    field(page, 0, "v", "Tamil/1990s")
    assert page.text("#rule .hits") == ["3 songs match now"]


def test_conditions_the_form_cannot_show_are_kept(page):
    hidden = {"f": "dir", "op": "is", "v": "Vasanth"}
    save(page, {"name": "One", "when": [{"f": "c", "op": "is", "v": "Deva"}, hidden]})
    page.js("HD.ui.show('lists')")
    menu(page, "One", "Edit rules…")
    assert page.js("document.querySelectorAll('#rule .when').length") == 1 and page.text("#rule .kept") == ["Also kept, but not shown: Director."]
    page.click("#rule .go")
    assert hidden in page.js("HD.store.get('rules')[0].when")
