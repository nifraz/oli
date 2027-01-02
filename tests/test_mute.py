"""What Oli should not suggest: a song, an album or a person. It goes from all that Oli chooses, and from nothing else."""
import json

import pytest

from homes import ago, album, at_home, ids, pretend  # noqa: F401
from test_profiles import FACES, _web, enter, make, shared, synced  # noqa: F401

MIX = "HD.dailyMix().map(x => x.s.i)"
TILES = "[...document.querySelectorAll('#home [data-r=%s] .al')].map(b => b.al.p)"


@pytest.fixture
def page(at_home):  # noqa: F811
    albums = [album(f"Old {n}", "1995", 4, "Deva") for n in range(6)] + [album(f"Liked {n}", "1996", 4, "Raja") for n in range(5)] + \
        [album(f"New {n}", "1997", 4, "Deva") for n in range(5)]
    heard = {i: [ago(200)] for n in range(6) for i in ids(f"Old {n}", 1, 2, 3, 4)}
    fav = [i for n in range(5) for i in ids(f"Liked {n}", 1, 2)]
    return pretend(at_home(albums, heard=heard, fav=fav, films=[("Old 0", "1995-12-24"), ("Old 1", "1995-12-24")], home=True))


def offered(page):
    """Every song that is offered somewhere, by chance or not, many times over."""
    return set(page.js("""(() => { const out = new Set(), add = l => l.forEach(s => s && out.add(s.i)), first = HD.byId.get('Tamil/Liked 4#4');
        add(HD.dailyMix().map(x => x.s)); for (const l of [HD.neglected(), HD.neverPlayed(), HD.onThisDay().films, HD.nearThisDay()]) for (const x of l) add(x.al.s);
        for (let n = 0; n < 8; n++) { add(HD.like(first, 30, [])); add(HD.journey(first, HD.byId.get('Tamil/Old 5#4'), 20, String(n)).slice(1, -1).map(x => x.s)) }
        for (const k in HD.DJS) { HD.dj(k, first); add(HD.state.queue.slice(1)) } return [...out] })()"""))


def test_a_song(page):
    before = page.js(MIX)
    song = next(i for i in before if "Old" in i)
    assert song in offered(page)
    page.js(f"HD.mute('i', '{song}')")
    assert page.js(MIX) == [i for i in before if i != song]  # the rest of today's mix stays as it was
    assert page.js(f"HD.like(HD.byId.get('Tamil/Liked 2#2'), 99, []).some(s => s.i === '{song}')") is False
    page.js(f"HD.mute('i', '{song}', false); HD.mute('i', '{song}')")
    page.click("#msg button")
    assert page.js(MIX) == before and page.js("HD.store.get('mute')") == {}


def test_an_album(page):
    page.js("HD.mute('al', 'Tamil/Old 0')")
    assert not any("Old 0" in i for i in offered(page))
    page.wait("!!document.querySelector('#home [data-r=day]')")
    assert "Tamil/Old 0" not in page.js(TILES % "day") and "Tamil/Old 1" in page.js(TILES % "day")


def test_a_person(page):
    page.js("HD.mute('p', HD.fold('Deva'))")
    left = offered(page)
    assert left and all("Liked" in i for i in left)
    page.wait("[...document.querySelectorAll('#home [data-r=new] .al, #home [data-r=old] .al, #home [data-r=mix] .al')].every(b => b.al.t.startsWith('Liked'))")


def test_what_you_choose_yourself_always_works(page):
    page.js("HD.setWords('old 2')")
    found = page.js("HD.view.length")
    page.js("HD.setWords(''); HD.mute('p', HD.fold('Deva')); HD.setWords('old 2')")
    assert page.js("HD.view.length") == found > 0
    page.js("HD.setWords(''); HD.only('c', 'Deva')")
    assert page.js("HD.view.length") == 44
    assert page.js("HD.rule({name: 'x', all: true, when: [{f: 'c', op: 'is', v: 'Deva'}]}).length") == 44
    page.js("HD.startMix(HD.byId.get('Tamil/Old 2#1'))")
    queue = page.js("HD.state.queue.map(s => s.i)")
    assert queue[0] == "Tamil/Old 2#1" and len(queue) > 1 and all("Liked" in i for i in queue[1:])
    page.js("HD.shuffleAll()")
    assert page.js("HD.state.queue.length") == 64  # no suggestion, but all there is


def test_duets_versions_and_names_that_were_joined(at_home):  # noqa: F811
    albums = [album("Roja", "1992", 4, "Rahman"), album("Roja", "1992", 4, "Rahman", folder="Tamil/Roja vinyl"), album("Else", "1993", 5, "Deva"), album("More", "1994", 5, "Devaa")]
    albums[2]["s"][0]["a"] = ["Singer", "Chithra"]
    page = pretend(at_home(albums))
    ok = "HD.DJS && HD.songs.filter(s => !HD.like(HD.byId.get('{0}'), 99, []).includes(s) && s.i !== '{0}').map(s => s.i)"
    gone = lambda: page.js(ok.format("Tamil/Else#5"))  # noqa: E731
    page.js("HD.mute('i', 'Tamil/Roja#1')")
    assert {"Tamil/Roja#1", "Tamil/Roja vinyl#1"} <= set(gone())
    page.js("HD.mute('i', 'Tamil/Roja vinyl#1', false)")  # its other version brings both back
    assert page.js("HD.store.get('mute')") == {}
    page.js("HD.mute('al', 'Tamil/Roja vinyl')")
    assert {i for i in gone() if "Roja" in i} == {f"Tamil/Roja{x}#{n}" for x in ("", " vinyl") for n in range(1, 5)}
    page.js("HD.store.change('mute', () => ({}), {}); HD.mute('p', HD.fold('Chithra'))")
    assert "Tamil/Else#1" in page.js(ok.format("Tamil/More#5"))
    page.js("HD.store.change('mute', () => ({}), {}); HD.mute('p', HD.fold('Devaa')); HD.store.change('names', () => ({devaa: {to: 'deva', n: 'Devaa', t: 'Deva'}}), {})")
    assert {f"Tamil/Else#{n}" for n in range(1, 5)} <= set(page.js(ok.format("Tamil/Roja#1")))


def test_menus_and_the_list_in_settings(page):
    page.tab("Library")
    page.js("HD.store.change('settings', s => ({...s, panels: {sview: 'table'}}), {}); 1")
    page.tap(".tr", 0, button="right")
    page.choose("Don’t suggest this song")
    page.tap(".tr", 0, button="right")
    assert "Suggest it again" in page.menu()
    page.key("Escape")
    page.js("HD.mute('al', 'Tamil/Old 3'); HD.mute('p', HD.fold('Raja')); HD.settings('library')")
    assert page.text("#muteinfo") == ["3 things that you don’t want to be offered"]
    page.click("#muteb")
    assert page.text("#muted h3") == ["People", "Albums", "Songs"] and page.text("#muted .ln b")[:2] == ["Raja", "Old 3"]
    page.click("#muted .ln .btn", 0)
    assert page.text("#muted h3") == ["Albums", "Songs"] and page.js("Object.keys(HD.store.get('mute')).length") == 2
    page.js("document.querySelector('#muted').close(); HD.store.change('settings', s => ({...s, menuoff: ['mute']}), {})")
    page.tap(".tr", 1, button="right")
    assert not any("uggest" in t for t in page.menu())


def test_skips_count_on_home(page):
    """An album that is skipped comes up less, and never goes."""
    fair = page.js("Object.fromEntries([...HD.neglected(), ...HD.neverPlayed()].map(x => [x.al.t, x.weight]))")
    page.js(f"HD.store.change('skips', () => Object.fromEntries({json.dumps(ids('Old 1', 1, 2, 3, 4) + ids('New 1', 1, 2, 3, 4))}.map(i => [i, 3])), {{}}); 1")
    now = page.js("Object.fromEntries([...HD.neglected(), ...HD.neverPlayed()].map(x => [x.al.t, x.weight]))")
    assert now == {**fair, "Old 1": fair["Old 1"] / 4, "New 1": fair["New 1"] / 4}


def test_skips_count_in_the_mix(page):
    often = [i for n in range(6) for i in ids(f"Old {n}", 1, 2)]  # of each album two come at most
    count = f"""(() => {{ let n = 0; for (let d = 1; d < 29; d++) {{ HD.now = () => new Date(2027, 1, d, 12); HD.store.put('daily', {{}}); n += HD.dailyMix().filter(x => {json.dumps(often)}.includes(x.s.i)).length }} return n }})()"""
    fair = page.js(count)
    page.js(f"HD.store.change('skips', () => Object.fromEntries({json.dumps(often)}.map(i => [i, 9])), {{}}); 1")
    assert 0 < page.js(count) < fair * .7


def test_export_and_damage(page):
    page.js("HD.mute('p', HD.fold('Deva'))")
    data = page.js("JSON.stringify(HD.exportData())")
    page.js("HD.store.change('mute', () => ({}), {}); 1")
    assert page.js(f"HD.importData({data}, 'merge')").startswith("Imported") and list(page.js("HD.store.get('mute')")) == ["p|deva"]
    assert "damaged" in page.js("HD.importData({app: 'hd-player', v: 2, mute: {x: 1}}, 'merge')")


def test_on_all_devices(shared):  # noqa: F811
    """It goes along with the profile, and a server that doesn't know it still gets the rest."""
    shared()
    one, two = shared.device(), shared.device()
    make(one, "Asha")
    two.reload()
    two.wait(f"{FACES}.includes('Asha')")
    enter(two, "Asha")
    one.js("HD.mute('i', HD.songs[0].i)")
    synced(one)
    synced(two)
    assert two.js("Object.keys(HD.store.get('mute'))") == ["i|" + two.js("HD.songs[0].i")]
    two.js("HD.mute('i', HD.songs[0].i, false)")
    synced(two)
    synced(one)
    assert one.js("HD.store.get('mute')") == {}
    one.js("HD.source.kinds = null; HD.mute('i', HD.songs[1].i); HD.favourite(HD.songs[2]); 1")
    synced(one)
    synced(two)
    assert two.js("[HD.store.get('fav').length, HD.store.get('mute') ?? {}]") == [1, {}]
