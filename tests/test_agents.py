"""AI agents that use Oli: their keys and what they may do (people.py), and the protocol they speak (agents.py)."""
import base64
import json

import pytest

import agents
import people
from test_people import clock, refused, store  # noqa: F401


@pytest.fixture
def anna(store):  # noqa: F811
    store.anna_key, _ = store.add("Anna", "", "Phone")
    return store.who(store.anna_key)


@pytest.fixture
def ravi(store):  # noqa: F811
    return store.who(store.add("Ravi", "", "Tablet")[0])


# ---- keys

def test_an_agent_has_a_key_of_its_own(store, anna):  # noqa: F811
    key, said = store.add_agent(anna, " Claude Code ", "look")
    assert (said["name"], said["may"]) == ("Claude Code", "look")
    a = store.agent(key)
    assert (a.id, a.profile, a.name, a.may, a.owner) == (said["id"], anna.profile, "Claude Code", "look", "Anna")
    assert store.who(key) is None and store.agent(store.anna_key) is None
    assert store.agent("") is None and store.agent(None) is None and store.agent("nonsense") is None
    assert [d["label"] for d in store.devices(anna)] == ["Phone"]


def test_what_it_may_do_can_change(store, anna):  # noqa: F811
    key, said = store.add_agent(anna, "Claude Code", "look")
    store.allow_agent(anna, said["id"], "change")
    assert store.agent(key).may == "change" and store.agents(anna)[0]["may"] == "change"
    refused(400, store.allow_agent, anna, said["id"], "all")
    assert store.agent(key).may == "change"


def test_wrong_agents(store, anna, ravi):  # noqa: F811
    nobody = store.who(store.own(None, "ABCD-2345")[0])  # an owner without a profile
    for name in ("", "  ", None, 5, "x" * 61):
        refused(400, store.add_agent, anna, name, "look")
    for may in ("everything", "", None, ["look"]):
        refused(400, store.add_agent, anna, "x", may)
    for who in (None, nobody):
        refused(403, store.add_agent, who, "x", "look")
        refused(403, store.agents, who)
    _, said = store.add_agent(anna, "Claude Code", "look")
    refused(404, store.remove_agent, ravi, said["id"])
    refused(404, store.allow_agent, ravi, said["id"], "play")
    refused(404, store.remove_agent, anna, None)
    assert store.agents(ravi) == [] and len(store.agents(anna)) == 1


def test_not_more_than_ten(store, anna, ravi):  # noqa: F811
    for n in range(people.AGENTS):
        store.add_agent(anna, f"Agent {n}", "look")
    assert people.AGENTS == 10
    refused(409, store.add_agent, anna, "One more", "look")
    store.add_agent(ravi, "Of someone else", "look")


def test_a_removed_agent(store, anna):  # noqa: F811
    key, said = store.add_agent(anna, "Claude Code", "look")
    other, _ = store.add_agent(anna, "Another", "play")
    store.remove_agent(anna, said["id"])
    assert store.agent(key) is None and store.agent(other).name == "Another"
    refused(404, store.remove_agent, anna, said["id"])


def test_a_profile_takes_its_agents_along(store, anna):  # noqa: F811
    key, _ = store.add_agent(anna, "Claude Code", "look")
    store.remove(anna, anna.profile)
    assert store.agent(key) is None


def test_when_it_was_there(store, anna, clock):  # noqa: F811
    key, _ = store.add_agent(anna, "Claude Code", "look")
    store.add_agent(anna, "Later", "look")
    clock.now += 7200
    store.agent(key)
    assert [(a["name"], a["seen"]) for a in store.agents(anna)] == [("Claude Code", int(clock.now)), ("Later", int(clock.now) - 7200)]


def test_the_key_of_an_agent_is_not_kept(tmp_path):
    with people.People(tmp_path / "people.db") as p:
        who = p.who(p.add("Anna")[0])
        key, _ = p.add_agent(who, "Claude Code", "look")
    assert key.encode() not in b"".join(f.read_bytes() for f in tmp_path.iterdir())
    with people.People(tmp_path / "people.db") as p:
        assert p.agent(key).name == "Claude Code"


# ---- the protocol

NEW, META = "2026-07-28", "io.modelcontextprotocol/"
ECHO = {"name": "echo", "description": "Says it again", "inputSchema": {"type": "object"}}


class Box:
    """The tools of these tests. "shout" is only for those who may play."""

    def tools(self, may):
        return [ECHO] if may == "look" else [ECHO, {**ECHO, "name": "shout"}]

    def call(self, agent, name, args):
        if args.get("a") == "trouble":
            raise agents.Trouble("There is no such song.")
        if args.get("a") == "broken":
            raise ValueError("secret path")
        return {**args, "who": agent.name} if "who" in args else args


class Headers(dict):
    def get(self, name, default=None):
        return next((v for k, v in self.items() if k.lower() == name.lower()), default)


@pytest.fixture
def say():
    """say(method, params) asks in the new way, and with new=False in the older one. Gives (status, body)."""
    now, wrong = [0.0], []
    served = agents.Agents(Box(), "3.7.0", clock=lambda: now[0], wrong=wrong.append)

    def ask(method, params=None, new=True, may="look", raw=None, id=7, version=NEW, **headers):
        params = {**(params or {})}
        sent = {}
        if new:
            params["_meta"] = {META + "protocolVersion": version, META + "clientInfo": {"name": "test", "version": "1"}, META + "clientCapabilities": {}}
            sent = {"MCP-Protocol-Version": version, "Mcp-Method": method}
            if method == "tools/call":
                sent["Mcp-Name"] = params.get("name", "")
        message = {"jsonrpc": "2.0", "method": method, "params": params, **({} if id is None else {"id": id})}
        sent = {k: v for k, v in {**sent, **{k.replace("_", "-"): v for k, v in headers.items()}}.items() if v is not None}
        return served.answer(people.Agent("a1", "p1", "Claude Code", may, "Anna"), Headers(sent), json.dumps(message).encode() if raw is None else raw)
    ask.now, ask.wrong = now, wrong
    return ask


def failed(answer, status, code):
    assert (answer[0], answer[1]["error"]["code"]) == (status, code), answer
    return answer[1]["error"]


def test_a_tool_is_called(say):
    status, body = say("tools/call", {"name": "echo", "arguments": {"a": "ஒலி"}})
    assert status == 200 and body["jsonrpc"] == "2.0" and body["id"] == 7
    assert body["result"] == {"resultType": "complete", "structuredContent": {"a": "ஒலி"}, "content": [{"type": "text", "text": '{"a":"ஒலி"}'}], "isError": False}
    status, body = say("tools/call", {"name": "echo", "arguments": {"a": 1}}, new=False)
    assert status == 200 and "resultType" not in body["result"] and body["result"]["structuredContent"] == {"a": 1}
    assert say("tools/call", {"name": "echo"})[1]["result"]["structuredContent"] == {}  # without arguments


def test_it_says_what_it_can(say):
    status, body = say("server/discover")
    r = body["result"]
    assert status == 200 and r["resultType"] == "complete" and r["supportedVersions"] == [NEW] and r["capabilities"] == {"tools": {}}
    assert (r["ttlMs"], r["cacheScope"]) == (300000, "private") and r["instructions"] == agents.INSTRUCTIONS
    assert r["_meta"][META + "serverInfo"]["name"] == "oli" and r["_meta"][META + "serverInfo"]["version"] == "3.7.0"


def test_the_list_of_tools(say):
    r = say("tools/list")[1]["result"]
    assert [t["name"] for t in r["tools"]] == ["echo"] and (r["resultType"], r["ttlMs"], r["cacheScope"]) == ("complete", 0, "private")
    assert [t["name"] for t in say("tools/list", may="play", new=False)[1]["result"]["tools"]] == ["echo", "shout"]
    assert set(say("tools/list", new=False)[1]["result"]) == {"tools"}


@pytest.mark.parametrize("asked, gets", [("2025-11-25", "2025-11-25"), ("2025-06-18", "2025-06-18"), ("2024-11-05", "2025-11-25"), (NEW, "2025-11-25"), (None, "2025-11-25")])
def test_the_older_beginning(say, asked, gets):
    status, body = say("initialize", {"protocolVersion": asked, "capabilities": {}, "clientInfo": {"name": "x", "version": "1"}}, new=False)
    r = body["result"]
    assert status == 200 and r["protocolVersion"] == gets and r["capabilities"] == {"tools": {}} and r["serverInfo"]["name"] == "oli" and r["instructions"]


def test_the_older_way(say):
    assert say("notifications/initialized", new=False, id=None) == (202, None)
    assert say("ping", new=False, MCP_Protocol_Version="2025-06-18")[1]["result"] == {}
    failed(say("server/discover", new=False), 200, -32601)
    failed(say("ping", new=False, MCP_Protocol_Version="2024-11-05"), 400, -32022)


def test_a_notification_gets_no_answer(say):
    assert say("notifications/cancelled", {"requestId": 1}, id=None) == (202, None)


@pytest.mark.parametrize("raw, code", [(b"{", -32700), (b"\xff", -32700), (b"[" * 100_000, -32700), (b"[]", -32600), (b"5", -32600), (b'{"id": 1, "method": "ping"}', -32600),
                                       (b'{"jsonrpc": "2.0", "id": 1}', -32600), (b'{"jsonrpc": "2.0", "id": null, "method": "ping"}', -32600),
                                       (b'{"jsonrpc": "2.0", "id": {}, "method": "ping"}', -32600), (b'{"jsonrpc": "2.0", "id": 1, "method": "ping", "params": []}', -32600)])
def test_what_can_not_be_read(say, raw, code):
    failed(say("", raw=raw), 400, code)


@pytest.mark.parametrize("headers", [{"Mcp_Name": "other"}, {"Mcp_Name": None}, {"Mcp_Method": "tools/list"}, {"Mcp_Method": None}, {"MCP_Protocol_Version": None},
                                     {"MCP_Protocol_Version": "2025-11-25"}, {"Mcp_Name": "=?base64?###?="}])
def test_headers_that_do_not_match(say, headers):
    assert failed(say("tools/call", {"name": "echo", "arguments": {}}, **headers), 400, -32020)


def test_a_name_in_other_letters(say):
    """Unknown, but the header that says it in Base64 is right."""
    name = "ஒலி"
    failed(say("tools/call", {"name": name}, Mcp_Name=f"=?base64?{base64.b64encode(name.encode()).decode()}?="), 200, -32602)


def test_versions_that_nobody_knows(say):
    error = failed(say("tools/list", version="2030-01-01"), 400, -32022)
    assert error["data"] == {"supported": [NEW], "requested": "2030-01-01"}
    failed(say("tools/list", new=False, MCP_Protocol_Version="2030-01-01"), 400, -32022)
    failed(say("tools/list", new=False, MCP_Protocol_Version=NEW), 400, -32602)  # the header says so, and the message does not


def test_what_is_not_there(say):
    failed(say("resources/list"), 404, -32601)
    failed(say("resources/list", new=False), 200, -32601)
    failed(say("ping"), 404, -32601)
    for params in ({"name": "shout"}, {"name": "nonsense"}, {"name": 5}, {}):
        error = failed(say("tools/call", params, Mcp_Name=str(params.get("name", ""))), *((200, -32602) if isinstance(params.get("name"), str) else (400, -32602)))
    assert failed(say("tools/call", {"name": "shout"}), 200, -32602)["message"] == "There is no tool shout, or this agent may not use it"
    assert say("tools/call", {"name": "shout"}, may="play")[1]["result"]["isError"] is False
    failed(say("tools/call", {"name": "echo", "arguments": [1]}), 400, -32602)


def test_a_mistake_is_told_as_a_sentence(say):
    r = say("tools/call", {"name": "echo", "arguments": {"a": "trouble"}})[1]["result"]
    assert r == {"resultType": "complete", "content": [{"type": "text", "text": "There is no such song."}], "isError": True} and say.wrong == []


def test_a_mistake_in_oli_is_told_without_its_inside(say):
    status, body = say("tools/call", {"name": "echo", "arguments": {"a": "broken"}})
    assert status == 200 and body["result"]["isError"] and "secret" not in json.dumps(body) and "terminal" in body["result"]["content"][0]["text"]
    assert [str(e) for e in say.wrong] == ["secret path"]


def test_not_too_fast(say):
    assert all(say("tools/list")[0] == 200 for _ in range(agents.PACE))
    assert agents.PACE == 120
    failed(say("tools/list"), 429, -32000)
    say.now[0] = 61
    assert say("tools/list")[0] == 200


# ---- what they change, and taking it back (people.py)

def agent_of(store, who, name="Claude Code"):  # noqa: F811
    return store.agent(store.add_agent(who, name, "change")[0])


def give(store, agent, **records):  # noqa: F811
    """Stars, by song"""
    return store.alter(agent, "Gave stars", lambda read: {("rate", song): stars for song, stars in records.items()})


def stars(store, who):  # noqa: F811
    return store.records(who.profile, "rate")["rate"]


def test_other_devices_get_it(store, anna):  # noqa: F811
    store.sync(anna, 0, [["rate", "a", 2, 5]])
    rev = store.rev(anna.profile)
    assert give(store, agent_of(store, anna), a=4, b=5) is not None
    got = store.sync(anna, rev, [["rate", "c", 1, 6]])  # a device with a change of its own hears this first
    assert got["done"] is False and sorted(c[:3] for c in got["changes"]) == [["rate", "a", 4], ["rate", "b", 5]] and got["rev"] == rev + 2
    assert store.sync(anna, got["rev"], [["rate", "c", 1, 6]])["done"] is True and stars(store, anna) == {"a": 4, "b": 5, "c": 1}


def test_a_change_that_changes_nothing(store, anna):  # noqa: F811
    agent = agent_of(store, anna)
    give(store, agent, a=4)
    rev = store.rev(anna.profile)
    assert give(store, agent, a=4) is None and give(store, agent, b=None) is None
    assert store.rev(anna.profile) == rev and len(store.changes(anna)) == 1


def test_all_of_a_change_or_nothing(store, anna, monkeypatch):  # noqa: F811
    agent = agent_of(store, anna)
    monkeypatch.setattr(people, "BIGGEST", 50)
    refused(400, give, store, agent, a=4, b="x" * 60)
    monkeypatch.setattr(people, "ROOM", 100)
    refused(413, give, store, agent, **{f"song {n}": 5 for n in range(30)})
    assert stars(store, anna) == {} and store.rev(anna.profile) == 0 and store.changes(anna) == []


def test_undo_puts_back_what_is_still_so(store, anna):  # noqa: F811
    store.sync(anna, 0, [["rate", "a", 2, 5]])
    change = give(store, agent_of(store, anna), a=4, b=5)
    store.sync(anna, store.rev(anna.profile), [["rate", "b", 1, 6]])
    rev = store.rev(anna.profile)
    assert store.undo(anna.profile, change) == {"undone": 1, "left": 1}
    assert stars(store, anna) == {"a": 2, "b": 1} and [c[:3] for c in store.sync(anna, rev, [])["changes"]] == [["rate", "a", 2]]


def test_undo_a_new_record(store, anna):  # noqa: F811
    change = give(store, agent_of(store, anna), a=4)
    rev = store.rev(anna.profile)
    assert store.undo(anna.profile, change) == {"undone": 1, "left": 0}
    assert stars(store, anna) == {} and [c[:3] for c in store.sync(anna, rev, [])["changes"]] == [["rate", "a", None]]


def test_undo_twice(store, anna):  # noqa: F811
    change = give(store, agent_of(store, anna), a=4)
    store.undo(anna.profile, change)
    refused(409, store.undo, anna.profile, change)
    assert store.changes(anna)[0]["undone"] is True


def test_undo_when_all_was_changed_since(store, anna):  # noqa: F811
    change = give(store, agent_of(store, anna), a=4)
    store.sync(anna, store.rev(anna.profile), [["rate", "a", 1, 6]])
    assert store.undo(anna.profile, change) == {"undone": 0, "left": 1}
    assert stars(store, anna) == {"a": 1} and store.changes(anna)[0]["undone"] is False


def test_only_its_own(store, anna, ravi):  # noqa: F811
    one, two = agent_of(store, anna, "One"), agent_of(store, anna, "Two")
    change = give(store, one, a=4)
    refused(404, store.undo, anna.profile, change, two.id)
    refused(404, store.undo, ravi.profile, change)
    for wrong in (None, "1", True, 99, 2**70):
        refused(404, store.undo, anna.profile, wrong)
    assert store.changes(ravi) == [] and store.undo(anna.profile, change, one.id)["undone"] == 1


def test_changes_outlive_the_agent(store, anna, clock):  # noqa: F811
    agent = agent_of(store, anna)
    change = give(store, agent, a=4)
    store.remove_agent(anna, agent.id)
    said = store.changes(anna)
    assert said == [{"id": change, "agent": "Claude Code", "at": said[0]["at"], "said": "Gave stars", "undone": False}]
    assert store.undo(anna.profile, change)["undone"] == 1


def test_the_201st_pushes_the_first_out(store, anna, ravi):  # noqa: F811
    other = give(store, agent_of(store, ravi), a=1)
    agent = agent_of(store, anna)
    ids = [give(store, agent, a=n) for n in range(1, 202)]
    assert people.CHANGES == 200 and [c["id"] for c in store.changes(anna)] == ids[:0:-1]
    refused(404, store.undo, anna.profile, ids[0])
    assert store.changes(ravi)[0]["id"] == other


def test_large_changes_do_not_fill_the_disk(store, anna, monkeypatch):  # noqa: F811
    monkeypatch.setattr(people, "ROOM", 1000)
    agent = agent_of(store, anna)
    for n in range(5):
        store.alter(agent, "x", lambda read: {("lists", "x"): {"songs": [], "n": str(n) * 300}})
    assert len(store.changes(anna)) == 1  # the newest stays, whatever its size
