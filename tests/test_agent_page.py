"""AI agents in the page of a profile: connecting one, what it may do, and what it does to the devices that are open."""
import json

import pytest

import serve
from agent_client import ask, use
from build_player import build
from people import Who
from test_profiles import _web, make, shared, wait  # noqa: F401

AGENTS = "[...document.querySelectorAll('#who .agents_ li:has(select)')].map(li => [li.querySelector('b').textContent, li.querySelector('select').value])"
SHOWN = "[...document.querySelectorAll('#who .key_ pre')].map(e => e.textContent)"


def home(page):
    """The page of the profile, with its agents"""
    page.js("HD.whoIs().then(() => 1)")
    wait(page, "#who .agents_")


def connect(page, name="Claude Code", may="Only look"):
    """As people do it. Gives what is shown then."""
    home(page)
    page.click("#who .connect_")
    wait(page, "#who form.agent_")
    page.js(f"document.querySelector('#who form.agent_ input').value = {json.dumps(name)}; [...document.querySelectorAll('#who form.agent_ label')].find(l => l.querySelector('b')?.textContent === {json.dumps(may)}).click()")
    page.click("#who form.agent_ .go")
    page.wait(f"{SHOWN}.length > 0")
    return page.js(SHOWN)


@pytest.fixture
def anna(shared):  # noqa: F811
    shared()
    page = shared.device()
    make(page, "Anna")
    return page


def test_connect(shared, anna):  # noqa: F811
    address, key, command = connect(anna, may="Look and play")[:3]
    assert address.endswith(f".localhost:{shared.port}/mcp") and address.startswith("http://")
    assert command == f'claude mcp add --transport http oli {address} --header "Authorization: Bearer {key}"'
    assert json.loads(anna.js(SHOWN)[3]) == {"mcpServers": {"oli": {"command": "python3", "args": ["/path/to/agent_bridge.py", address], "env": {"OLI_AGENT_KEY": key}}}}
    assert ask(shared.port, key, "tools/list")[0] == 200
    text = anna.js("document.querySelector('#who').innerText")
    assert "The key is shown only now. Whoever has it can do what this agent may." in text and "It travels over your network without encryption." in text and "headersHelper" in text and "--key-command" in text
    anna.click("#who .done_")
    wait(anna, "#who .agents_ li")
    assert anna.js(AGENTS) == [["Claude Code", "play"]] and anna.errors == []


def test_what_is_said_before(anna):
    home(anna)
    anna.click("#who .connect_")
    wait(anna, "#who form.agent_")
    anna.wait("document.querySelector('#who').innerText.includes('has no PIN')")
    text = anna.js("document.querySelector('#who').innerText")
    for said in ("Only look", "Look and play", "Look, play and change", "Find songs, read lyrics, see what you play", "Also playlists, ratings and favourites",
                 "What it reads goes to the company that runs it: titles, lyrics, and what you listen to and when.", "Your profile has no PIN. Anyone on this network can open it and connect an agent."):
        assert said in text
    assert anna.js("document.querySelector('#who form.agent_ [type=radio]:checked').value") == "look"
    anna.click("#who form.agent_ .go")  # without a name
    assert anna.js("document.querySelectorAll('#who .key_').length") == 0


def test_no_warning_with_a_pin(shared):  # noqa: F811
    shared()
    page = shared.device()
    make(page, "Ravi", "1234")
    home(page)
    page.click("#who .connect_")
    wait(page, "#who form.agent_")
    page.js("new Promise(r => setTimeout(r, 300))")
    assert "has no PIN" not in page.js("document.querySelector('#who').innerText")


def test_the_key_is_gone_after(anna):
    key = connect(anna)[1]
    here = f"document.documentElement.outerHTML.includes({json.dumps(key)}) || [...document.querySelectorAll('input')].some(i => i.value.includes({json.dumps(key)}))"
    assert anna.js(here) is True
    anna.js("navigator.clipboard.writeText = () => Promise.reject(Error('no')); document.querySelector('#who .key_ button').click()")  # as at a plain http address
    anna.wait("document.querySelector('#dlg').open")
    anna.js("document.querySelector('#dlg').close('')")
    anna.js("document.querySelector('#who').close(); new Promise(r => setTimeout(r, 100))")
    assert anna.js(here) is False
    assert anna.js(f"JSON.stringify({{...localStorage, ...sessionStorage}}).includes({json.dumps(key)})") is False


def test_change_and_remove(shared, anna):  # noqa: F811
    key = connect(anna)[1]
    home(anna)
    wait(anna, "#who .agents_ li select")
    anna.js("(e => { e.value = 'change'; e.dispatchEvent(new Event('change', {bubbles: true})) })(document.querySelector('#who .agents_ select'))")
    agent = shared.server.people.agent
    anna.wait("document.querySelector('#who .agentpart_ .whosay')?.textContent === 'Saved.'")
    assert agent(key).may == "change"
    press = "document.querySelector('#who .agents_ li button').click()"
    anna.js(press)
    anna.wait("document.querySelector('#dlg').open")
    anna.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Cancel').click()")
    anna.js("new Promise(r => setTimeout(r, 200))")  # the answer of a dialog comes a moment after it closes
    assert agent(key) is not None
    anna.js(press)
    anna.wait("document.querySelector('#dlg').open")
    anna.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Remove').click()")
    anna.wait(f"{AGENTS}.length === 0")
    assert agent(key) is None and ask(shared.port, key, "tools/list")[0] == 401


def test_an_older_server(shared, monkeypatch):  # noqa: F811
    monkeypatch.setattr(serve.json, "dumps", lambda x, _old=json.dumps, **more: _old({k: v for k, v in x.items() if k != "agents"} if isinstance(x, dict) and x.get("app") == "oli" else x, **more))
    shared()
    page = shared.device()
    make(page, "Anna")
    page.js("HD.whoIs().then(() => 1)")
    wait(page, "#who .whos_ li")
    assert page.js("document.querySelectorAll('#who .agents_, #who .connect_').length") == 0
    assert page.js("HD.lookUp('connect an agent').acts.filter(d => d[1].startsWith('Connect an agent')).length") == 0


def test_from_the_palette(anna):
    for words in ("connect an agent", "mcp", "claude"):
        assert anna.js(f"HD.lookUp({json.dumps(words)}).acts.some(d => d[1] === 'Connect an agent')"), words
    anna.js("HD.lookUp('connect an agent').acts.find(d => d[1] === 'Connect an agent')[3](); 1")
    wait(anna, "#who[open] form.agent_")


def test_the_words_stand_beside_their_button(anna):
    home(anna)
    anna.click("#who .connect_")
    wait(anna, "#who form.agent_")
    assert anna.js("document.querySelector('#who form.agent_ [type=radio]').getBoundingClientRect().width") < 30  # text fields are as wide as the form


def test_on_a_phone(anna):
    anna.phone()
    wide = "[...document.querySelectorAll('#who *')].filter(e => e.getBoundingClientRect().right > innerWidth + 1).map(e => e.className || e.tagName)"
    connect(anna, "An agent with a rather long name on my computer")
    assert anna.js(wide) == [] and anna.js("document.querySelector('#who').scrollWidth <= document.querySelector('#who').clientWidth")
    home(anna)
    wait(anna, "#who .agents_ li")
    assert anna.js(wide) == []


# ---- playing

NOWHERE = "Oli is not playing anywhere. Open it, start any song once, and try again."
QUEUE = "HD.state.queue.map(s => s.t)"


def agent_of(shared, name="Anna", may="play"):  # noqa: F811
    """The key of an agent of this profile"""
    people = shared.server.people
    profile = next(p["id"] for p in people.everyone() if p["name"] == name)
    return people.add_agent(Who("test", profile, name, False), "Claude Code", may)[0]


@pytest.fixture
def computer(shared, own_library, make_flac):  # noqa: F811
    """A computer of Anna that plays a long song. computer.ask(tool, **arguments) is her agent."""
    for i in (1, 2):
        make_flac(own_library.parent / "Long" / f"{i}.flac", freq=300 * i, seconds=60, ALBUM="Long", TITLE=f"Long {i}", TRACKNUMBER=str(i), ARTIST="Tone")
    build(own_library.parent, progress=lambda *_: None)
    shared()
    page = shared.device()
    make(page, "Anna")
    page.js("HD.audio.muted = true; HD.play(HD.albums.find(a => a.t === 'Long').s, 0); 1")
    page.wait("HD.audio.currentTime > .3 && HD.remote.busy")
    key = agent_of(shared)
    page.ask = lambda tool, **args: use(shared.port, key, tool, **args)
    page.ids = page.js("Object.fromEntries(HD.songs.map(s => [s.t, s.i]))")
    page.others = [t for t in page.ids if not t.startswith("Long")]
    return page


def test_play_now_next_and_last(computer):
    one, two, three = computer.others[:3]
    i = computer.ids
    computer.js("HD.step(1); 1")  # a queue is kept once more than its first song was heard
    computer.wait("HD.state.pos === 1 && HD.audio.currentTime > .1")
    said = computer.ask("play_songs", ids=[i["Long 2"], i["Long 1"]], start=1)
    assert said["playing"] is True and said["song"]["title"] == "Long 1" and said["queued"] == 0, said
    assert computer.js(QUEUE) == ["Long 2", "Long 1"] and computer.js("HD.queues().length") >= 1  # the one before is among the earlier queues
    assert computer.ask("play_songs", ids=[i[one]], when="last")["queued"] == 1
    assert computer.ask("play_songs", ids=[i[two], i[three]], when="next")["queued"] == 3
    assert computer.js(QUEUE) == ["Long 2", "Long 1", two, three, one] and computer.errors == []


def test_control_a_page(computer):
    for _ in range(2):
        assert computer.ask("control", action="resume")["playing"] is True
    for _ in range(2):
        assert computer.ask("control", action="pause")["playing"] is False
    assert computer.js("HD.audio.paused") is True
    assert computer.ask("control", action="resume")["playing"] is True
    assert computer.ask("control", action="next")["song"]["title"] == "Long 2"
    assert 40 <= computer.ask("control", action="seek", value=40)["at"] < 44 and computer.ask("control", action="volume", value=30)["volume"] == 30
    computer.wait("HD.audio.currentTime >= 40 && document.querySelector('#vol').value === '30'")
    assert computer.errors == []


def test_the_page_says_who(computer):
    ids = [computer.ids[t] for t in computer.others[:2]]
    for when, said in (("next", "Claude Code: 2 songs play next"), ("last", "Claude Code: 2 songs added to the queue"), ("now", f"Claude Code plays {computer.others[0]}")):
        assert isinstance(answer := computer.ask("play_songs", ids=ids, when=when), dict), answer
        assert computer.js("document.querySelector('#msg').textContent") == said


def test_a_page_that_never_played(shared, anna):  # noqa: F811
    key = agent_of(shared)
    assert use(shared.port, key, "play_songs", ids=anna.js("[HD.songs[0].i]")) == NOWHERE


def test_without_the_remote(computer):
    """The setting for other devices holds for agents as well."""
    computer.js("HD.openRemote(); 1")
    wait(computer, "#remoteon")
    computer.click("#remoteon")
    computer.ask("control", action="volume", value=50)  # it still waits for something to do, up to 25 seconds, and sees only then that it is off
    computer.wait("!HD.remote.busy", 40)
    assert "did not answer" in computer.ask("control", action="pause") and computer.js("HD.audio.paused") is False


# ---- what they changed

CHANGES = "[...document.querySelectorAll('#who .changes_ li')].map(li => [li.querySelector('b').textContent, li.querySelector('button')?.textContent ?? li.querySelector('.back_').textContent])"
LISTS = "Object.fromEntries(HD.store.get('lists', []).map(l => [l.name, l.songs.map(s => s.t)]))"


@pytest.fixture
def changing(shared, computer):  # noqa: F811
    """The computer, with an agent that may change things"""
    key = agent_of(shared, may="change")
    computer.ask = lambda tool, **args: use(shared.port, key, tool, **args)
    return computer


def changes(page):
    home(page)
    wait(page, "#who .changed_:not([hidden])")
    page.click("#who .changed_")
    wait(page, "#who .changes_ li")


def undo(page, n=0):
    page.click("#who .changes_ button", n)
    page.wait("!!document.querySelector('#who .whosay')?.textContent")
    return page.js("document.querySelector('#who .whosay').textContent")


def test_a_playlist_comes_by_itself(changing):
    one, two = changing.others[:2]
    changing.ask("save_playlist", name="மழை", how="new", ids=[changing.ids[one], changing.ids[two]])
    changing.wait(f"!!{LISTS}['மழை']", 5)
    assert changing.js(LISTS) == {"மழை": [one, two]} and changing.errors == []


def test_undo_in_the_page(changing):
    changing.ask("save_playlist", name="Rain", how="new", ids=[changing.ids[changing.others[0]]])
    changing.wait(f"!!{LISTS}.Rain", 5)
    changes(changing)
    assert changing.js(CHANGES) == [["Made the playlist Rain with 1 song", "Undo"]] and "Claude Code" in changing.js("document.querySelector('#who .changes_').innerText")
    assert undo(changing) == "Taken back."
    changing.wait(f"!{LISTS}.Rain")
    assert changing.js(CHANGES) == [["Made the playlist Rain with 1 song", "Taken back"]] and changing.errors == []


def test_what_was_changed_since_stays(changing):
    one, two = (changing.ids[t] for t in changing.others[:2])
    changing.ask("rate_songs", ids=[one, two], stars=5)
    changing.wait(f"HD.store.get('rate', {{}})[{json.dumps(one)}] === 5", 5)
    changing.js(f"HD.store.change('rate', r => ({{...r, [{json.dumps(one)}]: 2}}), {{}}); 1")
    assert changing.js("HD.sync.now()") is True
    changes(changing)
    assert undo(changing) == "1 was put back. 1 was changed since, and stays."
    changing.wait(f"!HD.store.get('rate', {{}})[{json.dumps(two)}]")
    assert changing.js(f"HD.store.get('rate', {{}})[{json.dumps(one)}]") == 2


def test_both_change_one_playlist(changing):
    """The page adds a song while it can't reach the server, and the agent another."""
    one, two, three = changing.others[:3]
    changing.ask("save_playlist", name="Rain", how="new", ids=[changing.ids[one]])
    changing.wait(f"!!{LISTS}.Rain", 5)
    changing.js("window.real = fetch; window.fetch = () => Promise.reject(new TypeError('offline')); 1")
    changing.js(f"HD.addToList('Rain', [HD.byId.get({json.dumps(changing.ids[two])})]); HD.sync.now().then(() => 1)")
    changing.ask("save_playlist", name="Rain", how="add", ids=[changing.ids[three]])
    changing.js("window.fetch = window.real; 1")
    changing.js("HD.sync.now().then(() => 1)")
    assert sorted(changing.js(LISTS)["Rain"]) == sorted([one, two, three])
    changing.js("HD.sync.now().then(() => 1)")
    assert sorted(s["title"] for s in changing.ask("playlists", name="Rain")["songs"]) == sorted([one, two, three])


def test_changes_of_a_removed_agent(shared, changing):  # noqa: F811
    changing.ask("rate_songs", ids=[changing.ids[changing.others[0]]], stars=5)
    people = shared.server.people
    profile = people.everyone()[0]
    who = Who("test", profile["id"], "Anna", False)
    for a in people.agents(who):
        people.remove_agent(who, a["id"])
    changes(changing)
    assert undo(changing) == "Taken back."


def test_nothing_changed_yet(computer):
    home(computer)
    wait(computer, "#who .agents_ li:has(select)")
    computer.js("new Promise(r => setTimeout(r, 300))")
    assert computer.js("document.querySelector('#who .changed_').hidden") is True


# ---- help

POINT = "Let an agent find and play music"


def help_points(page, words="agent mcp"):
    """Found in Help, and with Ctrl+K"""
    return page.js(f"HD.lookUp({json.dumps(words)}).help.map(h => h.x[0])")


def test_help_tells_of_agents(anna):
    assert POINT in help_points(anna)
    anna.key("?")
    wait(anna, "#help[open]")
    found = "[...document.querySelectorAll('#help .point')].find(p => p.textContent.includes('" + POINT + "'))"
    anna.js(f"(i => {{ i.value = 'agent'; i.dispatchEvent(new Event('input', {{bubbles: true}})) }})(document.querySelector('#help nav input'))")
    anna.wait(f"!!{found}")
    anna.js(f"{found}.querySelector('button').click()")
    anna.wait("document.querySelector('#ring')?.offsetWidth > 10")  # around the button of the profile
    assert anna.errors == []


def test_help_is_silent_without_agents(open_page, library):
    page = open_page(library)
    assert POINT not in help_points(page)
    page.key("?")
    wait(page, "#help[open]")
    page.js("(i => { i.value = 'agent'; i.dispatchEvent(new Event('input', {bubbles: true})) })(document.querySelector('#help nav input'))")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert POINT not in page.js("document.querySelector('#help').innerText")


# ---- what a page says is so

def test_a_page_with_an_older_library(computer):
    one, two = (computer.ids[t] for t in computer.others[:2])
    computer.js(f"HD.byId.delete({json.dumps(one)}); 1")
    for when in ("next", "last", "now"):
        assert "older library" in computer.ask("play_songs", ids=[one], when=when), when
    assert computer.js(QUEUE) == ["Long 1", "Long 2"]
    assert computer.ask("play_songs", ids=[two, one], when="next")["note"].startswith("1 of these songs is not")


def test_a_song_whose_file_is_gone(computer, own_library):
    """The browser says for a moment that it plays."""
    for f in own_library.parent.rglob("*.flac"):
        if "Long" not in f.parts:
            f.unlink()
    said = computer.ask("play_songs", ids=[computer.ids[computer.others[0]]])
    assert isinstance(said, str) and ("does not play" in said or "still loading" in said), said


def test_playing_means_sound(computer):
    said = computer.ask("play_songs", ids=[computer.ids["Long 2"]])
    assert said["playing"] is True and computer.js("HD.audio.readyState") > 2


def test_agents_are_no_devices(anna):
    connect(anna)
    home(anna)
    wait(anna, "#who .agents_ li:has(select)")
    assert anna.js("document.querySelectorAll('#who .whos_ li').length") == 1
    assert anna.js("getComputedStyle(document.querySelector('#who .agents_')).listStyleType") == "none"
