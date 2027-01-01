"""Profiles in the page, at a real server: who listens, the same data on two devices, and what the owner can do."""
import json
import shutil
import threading

import pytest

import build_web
from build_player import build
import people
import serve

STORE = "HD.store.get('{0}')"
FACES = "[...document.querySelectorAll('#who .faces button > span:not(.face)')].map(e => e.textContent)"
SAID = "(document.querySelector('#who .whosay')?.textContent || '')"


@pytest.fixture(scope="session")
def _web(tmp_path_factory):
    web = tmp_path_factory.mktemp("web")
    build_web.build_web(web)
    return web


@pytest.fixture
def shared(own_library, _web, open_page, tmp_path, monkeypatch):
    """shared() starts the server, also once more at the same port. shared.device() is a browser of its own."""
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    running, names = [], iter("one two three".split())

    def start(port=0, **options):
        options = {"profiles": True, "people_file": tmp_path / "people.db", **options}
        srv = serve.make_server(own_library.parent, host="127.0.0.1", port=port, web_dir=_web, cache_dir=tmp_path / "cache", **options)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        start.server, start.port = srv, srv.server_address[1]
        return srv

    def stop():
        running[-1].shutdown()
        running.pop().server_close()

    def device():
        """Each has a host name of its own, and with it storage of its own."""
        page = open_page(f"http://{next(names)}.localhost:{start.port}/")
        page.wait("HD.songs?.length > 0")
        page.js("HD.sync.after = 50; HD.logs.ready.then(() => 1)")
        return page
    start.stop, start.device = stop, device
    yield start
    for srv in running:
        srv.shutdown()
        srv.server_close()


def wait(page, *selectors):
    """All of these are there. (An element itself comes out as an empty dict, which is no answer.)"""
    page.wait(" && ".join(f"!!document.querySelector({s!r})" for s in selectors))


def loaded(page, act):
    """Does something after which the page opens anew."""
    page.js("window.__was = 1; new Promise(r => setTimeout(r, 120))")
    act()
    page.wait("!window.__was && document.readyState === 'complete' && !document.querySelector('#boot') && HD.songs?.length > 0")
    page.js("HD.sync.after = 50; HD.logs.ready.then(() => 1)")
    page.wait("HD.sync.begun && HD.sync.begun.then(() => 1)")


def make(page, name, pin="", take=None):
    """A new profile, as people do it."""
    wait(page, "#who[open] .new_")
    page.click("#who .new_")
    page.js(f"(([n, p]) => {{ n.value = {json.dumps(name)}; p.value = {json.dumps(pin)} }})(document.querySelectorAll('#who form input:not([type=checkbox])'))")
    if take is not None:
        page.js(f"document.querySelector('#who form [type=checkbox]').checked = {json.dumps(take)}")
    loaded(page, lambda: page.click("#who form .go"))


def enter(page, name, pin=""):
    wait(page, "#who[open] .new_")
    i = page.js(FACES).index(name)
    if not pin:
        return loaded(page, lambda: page.click("#who .faces button", i))
    page.click("#who .faces button", i)
    page.js(f"document.querySelector('#who form input').value = {json.dumps(pin)}")
    loaded(page, lambda: page.click("#who form .go"))


def synced(page):
    assert page.js("HD.sync.now()") is True, page.js("[HD.sync.state, HD.sync.why]")


def ids(page):
    return page.js("HD.songs.map(s => s.i)")


def test_who_is_listening(shared):
    shared()
    page = shared.device()
    page.wait("document.querySelector('#who').open")
    page.wait(f"{FACES}.length === 1")
    assert page.js(FACES) == ["New profile"]
    make(page, "Asha", "2468")
    assert page.js("document.querySelector('#who').open") is False and page.js("document.querySelector('#whotop').tip") == "Asha listens"
    song = ids(page)[0]
    page.js(f"HD.favourite(HD.byId.get('{song}')); 1")
    assert page.js(f"[localStorage['hdplayer:fav'], {STORE.format('fav')}]") == [None, [song]]
    synced(page)
    assert page.js("HD.sync.state") == "on"
    # the key is in a header only: no address that was asked for has it
    key = page.js("Object.values(HD.store.get('who'))[0].key")
    assert len(key) > 20 and not any(key in u for u in page.js("performance.getEntriesByType('resource').map(r => r.name)"))
    # and nobody else sees the heart
    other = shared.device()
    make(other, "Ravi")
    assert other.js(STORE.format("fav")) is None
    page.reload()
    page.wait("HD.songs?.length > 0")
    assert page.js(STORE.format("fav")) == [song] and page.js("document.querySelector('#who').open") is False
    assert page.errors == other.errors == []


def test_just_listen(shared):
    shared()
    page = shared.device()
    wait(page, "#who .foot button")
    page.click("#who .foot button")
    page.reload()
    page.wait("HD.songs?.length > 0")
    assert page.js("new Promise(r => setTimeout(() => r(document.querySelector('#who').open), 400))") is False
    page.js("HD.favourite(HD.songs[0]); 1")
    assert page.js("localStorage['hdplayer:fav']") and page.js("document.querySelector('#whotop').tip") == "Who is listening?"


def test_a_server_without_profiles(shared):
    shared(profiles=False)
    page = shared.device()
    assert page.js("new Promise(r => setTimeout(() => r(document.querySelector('#who').open), 400))") is False
    assert page.js("[document.querySelector('#whotop').hidden, document.querySelector('#whoset').hidden]") == [True, True]


def test_a_wrong_pin(shared):
    shared()
    page = shared.device()
    make(page, "Asha", "2468")
    other = shared.device()
    other.wait(f"{FACES}.length === 2")
    other.click("#who .faces button", 0)
    other.js("document.querySelector('#who form input').value = '1111'")
    other.click("#who form .go")
    other.wait(SAID)
    assert "PIN" in other.js(SAID) and other.js("HD.store.get('who')") is None
    other.js("document.querySelector('#who form input').value = '2468'")
    loaded(other, lambda: other.click("#who form .go"))
    assert other.js("Object.values(HD.store.get('who'))[0].name") == "Asha"


def test_take_along(shared):
    """What the browser had before there was a profile."""
    shared()
    page = shared.device()
    wait(page, "#who .foot button")
    page.click("#who .foot button")
    a, b = ids(page)[:2]
    page.js(f"""HD.store.change('fav', () => ['{a}']); HD.store.change('plays', () => ({{'{a}': [5, 900], '{b}': [1, 50]}}));
        HD.store.change('log', () => [[800, '{a}', 60], [900, '{a}', 60]]); HD.addToList('Rain', [HD.songs[1]]); 1""")
    page.wait("!localStorage.getItem('hdplayer:logtail')")
    page.js("HD.openWho(); 1")
    make(page, "Asha", take=True)
    page.wait(f"{STORE.format('lists')}?.length")
    page.wait("HD.store.get('taken')")
    synced(page)
    # a second device has all of it
    other = shared.device()
    enter(other, "Asha")
    for p in (page, other):
        assert p.js(STORE.format("fav")) == [a] and p.js(STORE.format("log")) == [[800, a, 60], [900, a, 60]]
        assert p.js(STORE.format("plays")) == {a: [5, 900], b: [1, 50]} and [l["name"] for l in p.js(STORE.format("lists"))] == ["Rain"]
    # the browser's own is still there, and is not offered again
    assert json.loads(page.js("localStorage['hdplayer:fav']")) == [a]
    page.js("HD.openWho(); 1")
    wait(page, "#who .new_")
    page.click("#who .new_")
    assert page.js("document.querySelectorAll('#who form [type=checkbox]').length") == 0


@pytest.fixture
def two(shared):
    shared()
    a, b = shared.device(), None
    make(a, "Asha")
    b = shared.device()
    enter(b, "Asha")
    return a, b


def test_two_devices(two):
    a, b = two
    x, y, z = ids(a)[:3]
    a.js(f"HD.rate([HD.byId.get('{x}')], 5); HD.love([HD.byId.get('{x}'), HD.byId.get('{y}')], true); HD.addToList('Rain', [HD.byId.get('{x}'), HD.byId.get('{y}')]); 1")
    synced(a)
    synced(b)
    assert b.js(STORE.format("rate")) == {x: 5} and sorted(b.js(STORE.format("fav"))) == sorted([x, y])
    # both change the same playlist, and each something else, before either hears of the other
    a.js(f"HD.sync.after = 1e6; HD.addToList('Rain', [HD.byId.get('{z}')]); HD.favourite(HD.byId.get('{x}')); 1")
    b.js(f"HD.sync.after = 1e6; HD.removeFromList('Rain', [0]); HD.rate([HD.byId.get('{y}')], 3); 1")
    for p in (a, b, a):
        synced(p)
    for p in (a, b):
        assert [s["id"] for s in p.js(STORE.format("lists"))[0]["songs"]] == [y, z]
        assert p.js(STORE.format("fav")) == [y] and p.js(STORE.format("rate")) == {x: 5, y: 3}
    assert a.errors == b.errors == []


def test_plays_add_up(two):
    a, b = two
    x = ids(a)[0]
    play = "HD.store.change('plays', p => ({{...p, '{0}': [(p['{0}']?.[0] || 0) + 1, {1}]}}), {{}}); HD.store.change('log', l => [...l, [{1}, '{0}', 30]], []);"
    a.js("HD.sync.after = 1e6; " + "".join(play.format(x, t) for t in (1000, 2000, 3000)) + "1")
    b.js("HD.sync.after = 1e6; " + "".join(play.format(x, t) for t in (1500, 2500)) + "1")
    for p in (a, b, a, b):
        synced(p)
    for p in (a, b):
        assert p.js(STORE.format("plays")) == {x: [5, 3000]} and [e[0] for e in p.js(STORE.format("log"))] == [1000, 1500, 2000, 2500, 3000]


def test_a_playlist_of_the_same_name(two):
    a, b = two
    x, y = ids(a)[:2]
    a.js(f"HD.sync.after = 1e6; HD.addToList('Rain', [HD.byId.get('{x}')]); 1")
    b.js(f"HD.sync.after = 1e6; HD.addToList('Rain', [HD.byId.get('{y}')]); 1")
    for p in (a, b, a):
        synced(p)
    for p in (a, b):
        assert {l["name"]: [s["id"] for s in l["songs"]] for l in p.js(STORE.format("lists"))} == {"Rain": [x], "Rain (2)": [y]}


def test_by_itself(two):
    """Nobody presses anything: a change arrives, and the other device hears of it when it is looked at."""
    a, b = two
    x = ids(a)[0]
    a.js(f"HD.favourite(HD.byId.get('{x}')); 1")
    a.wait("HD.sync.when.fav.size === 0 && HD.sync.known.fav.size === 1")
    b.js("document.dispatchEvent(new Event('visibilitychange')); 1")
    b.wait(f"{STORE.format('fav')}?.length === 1")


def test_the_server_is_away(shared):
    shared()
    page = shared.device()
    make(page, "Asha")
    x, y = ids(page)[:2]
    page.js(f"HD.favourite(HD.byId.get('{x}')); 1")
    synced(page)
    shared.stop()
    page.js(f"HD.favourite(HD.byId.get('{x}')); HD.favourite(HD.byId.get('{y}')); 1")
    assert page.js("HD.sync.now()") is False and page.js("HD.sync.state") == "away"
    shared(port=shared.port)
    synced(page)
    other = shared.device()
    enter(other, "Asha")
    assert other.js(STORE.format("fav")) == [y] == page.js(STORE.format("fav"))
    assert page.errors == []


def test_a_browser_that_lost_its_data(two):
    """The storage was cleared by the browser: nobody threw the favourites away."""
    a, b = two
    x = ids(a)[0]
    a.js(f"HD.favourite(HD.byId.get('{x}')); 1")
    synced(a)
    loaded(a, lambda: a.js("Object.keys(localStorage).filter(k => k.includes('@') && k.endsWith(':fav')).forEach(k => localStorage.removeItem(k)); location.reload()"))
    synced(a)
    synced(b)
    assert a.js(STORE.format("fav")) == b.js(STORE.format("fav")) == [x]


def test_an_older_copy_of_the_server(shared, tmp_path):
    """The database of the server was put back to that of yesterday. The device has the rest, and gives it."""
    shared()
    page = shared.device()
    make(page, "Asha")
    x, y = ids(page)[:2]
    page.js(f"HD.favourite(HD.byId.get('{x}')); 1")
    synced(page)
    shared.stop()
    for f in tmp_path.glob("people.db*"):
        shutil.copy(f, tmp_path / ("old-" + f.name))
    shared(port=shared.port)
    page.js(f"HD.favourite(HD.byId.get('{y}')); 1")
    synced(page)
    shared.stop()
    for f in tmp_path.glob("people.db*"):
        f.unlink()
    for f in tmp_path.glob("old-people.db*"):
        shutil.copy(f, tmp_path / f.name[4:])
    shared(port=shared.port)
    synced(page)
    other = shared.device()
    enter(other, "Asha")
    assert sorted(other.js(STORE.format("fav"))) == sorted([x, y]) == sorted(page.js(STORE.format("fav")))


def test_many_records(two):
    a, b = two
    a.js("HD.sync.after = 1e6; HD.store.change('log', () => Array.from({length: 7000}, (_, n) => [1000 + n, HD.songs[n % 8].i, 5])); HD.store.change('plays', () => Object.fromEntries(HD.songs.slice(0, 8).map(s => [s.i, [875, 7999]]))); 1")
    synced(a)
    synced(b)
    assert b.js(f"[{STORE.format('log')}.length, Object.values({STORE.format('plays')}).map(p => p[0])]") == [7000, [875] * 8]


def test_bad_records_from_the_server(two, shared):
    a, b = two
    who = shared.server.people.who(b.js("Object.values(HD.store.get('who'))[0].key"))
    rev = shared.server.people.sync(who, 0, [])["rev"]
    x = ids(a)[0]
    out = shared.server.people.sync(who, rev, [["rate", x, 9, 1], ["fav", x, {"a": 1}, 1], ["lists", "L", {"songs": 5}, 1], ["log", "nothing", "x", 1], ["marks", x, "no", 1], ["rate", ids(a)[1], 4, 1]])
    assert out["done"]
    synced(a)
    assert a.js(STORE.format("rate")) == {ids(a)[1]: 4} and not a.js(STORE.format("lists")) and a.errors == []


def test_the_owner(shared):
    srv = shared()
    page, other = shared.device(), shared.device()
    make(page, "Asha", "2468")
    make(other, "Ravi", "1357")
    page.send("Page.bringToFront")  # a window in a tab behind another one says only later that it closed
    # a search for new songs asks for the code
    page.js("document.querySelector('#srcscan').click(); 1")
    wait(page, "#who[open] form input")
    page.js("document.querySelector('#who form input').value = 'WRON-GONE'")
    page.click("#who form .go")
    page.wait(SAID)
    page.js(f"document.querySelector('#who form input').value = {json.dumps(srv.people.code)}")
    page.click("#who form .go")
    page.wait("[...document.querySelectorAll('#who h3')].some(h => h.textContent === 'Everyone here')")
    assert page.js("HD.source.owner") is True
    press = "[...[...document.querySelectorAll('#who .whos_ li')].find(l => l.textContent.startsWith('Ravi')).querySelectorAll('button')].find(b => b.textContent.startsWith('{0}')).click(); 1"
    page.js(press.format("Take the PIN"))
    page.wait("[...document.querySelectorAll('#who .whos_ li')].some(l => l.textContent.includes('No PIN'))")
    page.js(press.format("Remove"))
    page.wait("document.querySelector('#dlg').open")
    page.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Remove').click(); 1")
    page.wait(f"{SAID} !== ''")
    assert page.js(SAID) == "Removed Ravi." and "Ravi" not in page.text("#who .whos_ b")
    # the other device hears of it, and keeps what it has
    other.js("HD.favourite(HD.songs[0]); 1")
    assert other.js("HD.sync.now()") is False
    wait(other, "#whoout")
    assert len(other.js(STORE.format("fav"))) == 1
    assert page.errors == other.errors == []


def test_name_pin_and_devices(two):
    a, b = two
    a.js("HD.whoIs(); 1")
    a.wait("document.querySelectorAll('#who .whos_ li').length === 2")
    a.js("(([n, p]) => { n.value = 'Asha K'; p.value = '9753' })(document.querySelectorAll('#who form input'))")
    a.click("#who form .go")
    a.wait(f"{SAID} === 'Saved.'")
    assert a.js("document.querySelector('#whotop').tip") == "Asha K listens"
    i = a.js("[...document.querySelectorAll('#who .whos_ li')].findIndex(l => !l.textContent.includes('This one'))")
    a.click("#who .whos_ button", i)
    a.wait("document.querySelectorAll('#who .whos_ li').length === 1")
    assert b.js("HD.sync.now()") is False and b.js("HD.sync.state") == "out"
    # signing out here: the next one who opens the page chooses
    loaded(a, lambda: a.click("#who .whos_ button"))
    assert a.js("document.querySelector('#whotop').tip") == "Who is listening?" and a.js(STORE.format("fav")) is None


def test_new_songs(shared, own_library):
    shared()
    page = shared.device()
    make(page, "Asha")
    page.js("document.dispatchEvent(new Event('visibilitychange')); new Promise(r => setTimeout(r, 300))")
    assert page.js("!!document.querySelector('#newsongs')") is False
    file = own_library.parent / "_Player/library.js"
    file.write_text(file.read_text("utf-8").replace("Pulveli", "Pulveli!"), "utf-8")
    page.js("HD.watchLibrary(true); 1")
    wait(page, "#newsongs")
    loaded(page, lambda: page.click("#newsongs button"))
    assert page.js("HD.songs.some(s => s.t === 'Pulveli!')")


def test_a_playlist_file_has_no_token(shared, open_page):
    shared(token="secret-123")
    page = open_page(f"http://127.0.0.1:{shared.port}/?token=secret-123")
    page.wait("HD.songs?.length > 0")
    page.js("HD.addToList('Rain', HD.songs.slice(0, 2)); 1")
    text = page.js("HD.m3u8('Rain')")
    assert text.count("http://127.0.0.1") == 2 and "secret" not in text and "token" not in text


# ---- shared playlists
LISTS = "Object.fromEntries(HD.store.get('lists', []).map(l => [l.name, l.songs.map(s => s.id)]))"


@pytest.fixture
def friends(shared):
    """Asha and Ravi, each at a browser of their own, and the IDs of the songs. Nothing is sent before synced()."""
    shared()
    a, r = shared.device(), shared.device()
    make(a, "Asha")
    make(r, "Ravi")
    for p in (a, r):
        p.js("HD.sync.after = 1e6")
    return a, r, ids(a)


def share(page, name="Rain", **said):
    page.js(f"HD.shareList('{name}', {json.dumps({'everyone': True, 'with': [], 'edit': False, **said})})")


def test_share_a_playlist(friends):
    a, r, i = friends
    a.js("HD.addToList('Rain', HD.songs.slice(0, 2)); HD.addToList('Mine', HD.songs.slice(3, 4)); 1")
    a.js("HD.openShare('Rain'); 1")
    wait(a, "#who[open] form")
    assert a.text("#who .some_ label") == ["Ravi"]
    a.click("#who .some_ input")  # which means: only these
    a.click("#who form .go")
    a.wait("!document.querySelector('#who').open")
    synced(r)
    assert r.js(LISTS) == {"Rain": i[:2]}
    r.js("HD.setSource({kind: 'list', name: 'Rain'}); 1")
    assert r.js("HD.query.source.name") == "Rain" and a.js(LISTS) == {"Rain": i[:2], "Mine": i[3:4]}
    # a change by Asha arrives, one by Ravi is taken back
    a.js("HD.addToList('Rain', [HD.songs[4]]); 1")
    synced(a)
    synced(r)
    assert r.js(LISTS)["Rain"] == [*i[:2], i[4]]
    r.js("HD.removeFromList('Rain', [0]); 1")
    synced(r)
    assert r.js(LISTS)["Rain"] == [*i[:2], i[4]] and "Only Asha" in r.js("document.querySelector('#msg').textContent")
    # it does not come back as one's own on another day
    r.reload()
    r.wait("HD.songs?.length > 0")
    synced(r)
    assert r.js(LISTS) == {"Rain": [*i[:2], i[4]]} and a.errors == r.errors == []


def test_a_playlist_together(friends):
    a, r, i = friends
    a.js("HD.addToList('Rain', HD.songs.slice(0, 2)); 1")
    share(a, edit=True)
    synced(r)
    # both change it before they hear of each other
    a.js("HD.addToList('Rain', [HD.songs[4]]); 1")
    r.js("HD.removeFromList('Rain', [0]); HD.addToList('Rain', [HD.songs[5]]); 1")
    for p in (a, r, a):
        synced(p)
    assert sorted(a.js(LISTS)["Rain"]) == sorted([i[1], i[4], i[5]]) and a.js(LISTS) == r.js(LISTS)


def test_the_end_of_sharing(friends):
    a, r, i = friends
    a.js("HD.addToList('Rain', HD.songs.slice(0, 2)); HD.addToList('Sun', HD.songs.slice(2, 3)); 1")
    share(a)
    share(a, "Sun")
    synced(r)
    assert set(r.js(LISTS)) == {"Rain", "Sun"}
    a.js("HD.unshareList('Rain')")
    synced(r)
    assert set(r.js(LISTS)) == {"Sun"} and set(a.js(LISTS)) == {"Rain", "Sun"} and a.js("HD.store.get('lists').filter(l => l.shared).length") == 1
    # Ravi takes the other one off the list, and Asha still has it
    r.js("HD.store.change('lists', l => l.filter(x => x.name !== 'Sun')); 1")
    for p in (r, a, r):
        synced(p)
    assert r.js(LISTS) == {} and set(a.js(LISTS)) == {"Rain", "Sun"}


def test_a_shared_playlist_with_a_name_that_is_taken(friends):
    a, r, i = friends
    r.js("HD.addToList('Rain', [HD.songs[6]]); 1")
    synced(r)
    a.js("HD.addToList('Rain', HD.songs.slice(0, 2)); 1")
    share(a)
    for p in (r, r, a, r):
        synced(p)
    assert r.js(LISTS) == {"Rain": [i[6]], "Rain (2)": i[:2]} and a.js(LISTS) == {"Rain": i[:2]}


def test_sharing_from_two_devices(two):
    """Shared on one, ended on the other: there is one playlist all the time."""
    a, b = two
    for p in two:
        p.js("HD.sync.after = 1e6")
    a.js("HD.addToList('Rain', HD.songs.slice(0, 2)); 1")
    synced(a)
    synced(b)
    share(a)
    synced(b)
    count = "[HD.store.get('lists', []).map(l => l.name), HD.store.get('lists', []).filter(l => l.shared).length]"
    assert a.js(count) == b.js(count) == [["Rain"], 1]
    b.js("HD.unshareList('Rain')")
    synced(a)
    assert a.js(count) == b.js(count) == [["Rain"], 0]


def test_a_backup_and_a_shared_playlist(friends):
    """An import that replaces everything must not take it from the others, or bring it twice."""
    a, r, i = friends
    a.js("HD.addToList('Rain', HD.songs.slice(0, 2)); HD.addToList('Mine', HD.songs.slice(3, 4)); 1")
    share(a, edit=True)
    a.js("window.kept = HD.exportData(); HD.addToList('Mine', [HD.songs[5]]); HD.importData(kept, 'replace')")
    synced(a)
    synced(r)
    assert a.js(LISTS) == {"Rain": i[:2], "Mine": i[3:4]} and r.js(LISTS) == {"Rain": i[:2]}


# ---- a remote for the other devices ----

FAR = "document.querySelector('#remote .far')"


@pytest.fixture
def both(shared, own_library, make_flac):
    """A computer that plays a long song, and a phone with the remote open."""
    for i in (1, 2):
        make_flac(own_library.parent / "Long" / f"{i}.flac", freq=300 * i, seconds=60, ALBUM="Long", TITLE=f"Long {i}", TRACKNUMBER=str(i), ARTIST="Tone")
    build(own_library.parent, progress=lambda *_: None)
    shared()
    computer = shared.device()
    make(computer, "Asha")
    computer.js("HD.audio.muted = true; HD.play(HD.albums.find(a => a.t === 'Long').s, 0); 1")
    computer.wait("HD.audio.currentTime > .3 && HD.remote.busy")
    phone = shared.device()
    enter(phone, "Asha")
    phone.send("Page.bringToFront")
    phone.js("HD.openRemote(); 1")
    phone.wait(f"!!{FAR}")
    return computer, phone


def test_remote(both):
    computer, phone = both
    assert phone.text("#remote .far b") == ["Long 1"] and phone.text("#remote .far .t .s")[0].endswith(", playing")
    press = lambda label: phone.js(f"[...{FAR}.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === {label!r}).click()")
    press("Pause")
    computer.wait("HD.audio.paused")
    phone.wait(f"{FAR}.querySelector('.t .s').textContent.endsWith(', paused')")
    press("Play")
    computer.wait("!HD.audio.paused")
    press("Next")
    phone.wait(f"{FAR}.querySelector('b').textContent === 'Long 2'")
    for box, value in ((".seek_ input", 40), (".vol_ input", 30)):
        phone.js(f"(e => {{ e.value = {value}; e.dispatchEvent(new Event('input', {{bubbles: true}})); e.dispatchEvent(new Event('change', {{bubbles: true}})) }})({FAR}.querySelector('{box}'))")
    computer.wait("HD.audio.currentTime >= 40 && document.querySelector('#vol').value === '30'")
    phone.wait(f"/^0:4/.test({FAR}.querySelector('.seek_ .num').textContent)")
    assert computer.errors == phone.errors == []


def test_go_on_here_and_there(both):
    computer, phone = both
    computer.js("HD.audio.currentTime = 30; 1")
    phone.wait(f"/^0:3/.test({FAR}.querySelector('.seek_ .num').textContent)")
    phone.js("HD.audio.muted = true; 1")
    phone.click("#remote .foot_ button")
    phone.wait("HD.state.queue[HD.state.pos]?.t === 'Long 1' && HD.audio.currentTime >= 30")
    computer.wait("HD.audio.paused")
    assert phone.js("HD.state.queue.map(s => s.t)") == ["Long 1", "Long 2"] and phone.js("document.querySelector('#remote').open") is False
    phone.js("HD.step(1); 1")
    phone.wait("HD.audio.currentTime > .1")
    phone.js("HD.audio.currentTime = 20; HD.openRemote(); 1")
    phone.wait(f"!!{FAR}")
    phone.click("#remote .foot_ button", 1)
    computer.wait("HD.state.queue[HD.state.pos]?.t === 'Long 2' && HD.audio.currentTime >= 20 && !HD.audio.paused")
    phone.wait("HD.audio.paused")


def test_no_remote_when_it_is_not_wanted(both):
    computer, phone = both
    assert computer.js("document.querySelector('#remoteln').hidden") is False
    computer.click("#remoteon")
    phone.js(f"(b => b.click())([...{FAR}.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === 'Next'))")
    computer.wait("!HD.remote.busy", 40)
    assert computer.js("HD.setting?.('remote')") in (False, None)
    # what came before it stopped listening is done, and nothing after it
    title = computer.js("HD.state.queue[HD.state.pos].t")
    phone.js(f"(b => b.click())([...{FAR}.querySelectorAll('button')].find(b => b.getAttribute('aria-label') === 'Previous'))")
    computer.js("new Promise(r => setTimeout(r, 800))")
    assert computer.js("HD.state.queue[HD.state.pos].t") == title


def test_filters_for_headphones_come_along(shared):
    shared()
    one = shared.device()
    make(one, "Asha")
    one.js("HD.store.change('phones', () => [{name: 'HD 600', filters: [{k: 'PK', f: 100, g: 3, q: 1}]}], []); 1")
    synced(one)
    two = shared.device()
    enter(two, "Asha")
    two.wait("HD.store.get('phones')?.[0]?.name === 'HD 600'")


def test_what_was_said_about_names_goes_along(two):
    a, b = two
    a.js("HD.store.change('names', () => ({'chitra': {to: 'k s chithra', n: 'Chitra', t: 'K. S. Chithra'}}), {}); HD.store.change('tops', () => ({x: 160}), {}); 1")
    synced(a)
    synced(b)
    assert b.js(STORE.format("names")) == {"chitra": {"to": "k s chithra", "n": "Chitra", "t": "K. S. Chithra"}} and b.js(STORE.format("tops")) == {"x": 160}


def test_what_was_made_for_practice_goes_along(two):
    """Parts of a song, its Sa and the mix of the day, which is the same on every device."""
    a, b = two
    a.js("HD.store.change('drills', () => ({x: [[1, 5.5, 'The high one', 75]]}), {}); HD.store.change('tonic', () => ({x: 0}), {}); HD.store.change('daily', () => ({'2026-12-24': [['x', 'You like it']]}), {}); 1")
    synced(a)
    synced(b)
    assert [b.js(STORE.format(k)) for k in ("drills", "tonic", "daily")] == [{"x": [[1, 5.5, "The high one", 75]]}, {"x": 0}, {"2026-12-24": [["x", "You like it"]]}]
    b.js("HD.store.change('daily', () => ({'2026-12-25': [['y', 'You like it']]}), {}); HD.store.change('tonic', () => ({}), {}); 1")
    synced(b)
    synced(a)
    assert a.js(STORE.format("daily")) == {"2026-12-25": [["y", "You like it"]]} and a.js("HD.store.get('tonic', {})") == {}


def test_a_server_that_does_not_know_all_kinds(two, monkeypatch):
    """One from before 3.5 refuses everything when there is something in it that it does not know. So that stays here, and the rest goes."""
    a, b = two
    monkeypatch.setattr(people, "KINDS", people.KINDS - {"names", "tops", "drills", "daily", "tonic"})
    a.js("delete HD.source.kinds; HD.store.change('drills', () => ({x: [[1, 5, '', 75]]}), {}); HD.store.change('names', () => ({a: {no: 1}}), {}); HD.love([HD.songs[0]], true); 1")
    synced(a)
    synced(b)
    assert len(b.js(STORE.format("fav"))) == 1 and b.js("HD.store.get('names', {})") == {}
    monkeypatch.undo()
    a.js("HD.source.kinds = ['names', 'fav']; 1")
    synced(a)
    synced(b)
    assert b.js("HD.store.get('names', {})") == {"a": {"no": 1}}
