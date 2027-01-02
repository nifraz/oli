"""AI agents that use Oli: their keys and what they may do (people.py), and the protocol they speak (agents.py)."""
import pytest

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
