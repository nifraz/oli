"""AI agents in the page of a profile: connecting one, what it may do, and what it does to the devices that are open."""
import json

import pytest

import serve
from agent_client import ask, use
from test_profiles import _web, enter, make, shared, wait  # noqa: F401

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
    assert ask(shared.port, key, "tools/list")[0] == 200
    text = anna.js("document.querySelector('#who').innerText")
    assert "The key is shown only now. Whoever has it can do what this agent may." in text and "It travels over your network without encryption." in text and "headersHelper" in text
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
