"""The address for AI agents at a real server: who gets in, and what a device can say about them."""
import http.client
import json
import re
import socket
import threading

import pytest

import serve
from agent_client import ask, use
from browser import made_up
from homes import album


@pytest.fixture
def start(tmp_path, monkeypatch):
    """start(**options) gives the port of a server with a made-up library"""
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    root, running = made_up(tmp_path / "lib", [album("Roja", "1992", by="A. R. Rahman"), album("Nayakan", "1987", by="Ilaiyaraaja")]).parent, []

    def go(**options):
        srv = serve.make_server(root, port=0, cache_dir=tmp_path / "cache", **{"profiles": True, **options})
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        go.server = srv
        return srv.server_address[1]
    yield go
    for srv in running:
        srv.shutdown()
        srv.server_close()


def post(port, path, said=None, key=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("POST", path, body=json.dumps(said or {}), headers={"Content-Type": "application/json", **({"X-Oli-Key": key} if key else {}), **(headers or {})})
    r = c.getresponse()
    out = r.status, json.loads(r.read())
    c.close()
    return out


class Home:
    """A server with Anna, her phone and an agent of hers"""

    def __init__(self, port, server, headers=None):
        self.port, self.server = port, server
        self.device = post(port, "/api/people/add", {"name": "Anna", "device": "Phone"}, headers=headers)[1]["key"]
        made = post(port, "/api/people/agent-add", {"name": "Claude Code", "may": "look"}, self.device, headers)[1]
        self.key, self.agent = made["key"], made["agent"]

    def mcp(self, key=None, method="tools/list", **more):
        return ask(self.port, key or self.key, method, **more)[0]


@pytest.fixture
def home(start):
    return Home(start(), start.server)


def test_a_whole_conversation(home):
    status, body, headers = ask(home.port, home.key, "server/discover")
    assert status == 200 and body["result"]["supportedVersions"] == ["2026-07-28"] and headers["Content-Type"].startswith("application/json")
    assert len(ask(home.port, home.key, "tools/list")[1]["result"]["tools"]) == 6
    assert use(home.port, home.key, "find_songs", person="rahman")["total"] == 4


def test_a_whole_conversation_of_the_older_kind(home):
    c = http.client.HTTPConnection("127.0.0.1", home.port, timeout=10)
    begun = ask(0, home.key, "initialize", {"protocolVersion": "2025-11-25", "capabilities": {}, "clientInfo": {"name": "x", "version": "1"}}, new=False, connection=c)
    assert begun[1]["result"]["protocolVersion"] == "2025-11-25" and begun[2]["Mcp-Session-Id"] is None
    version = {"MCP-Protocol-Version": "2025-11-25"}
    assert ask(0, home.key, "notifications/initialized", new=False, connection=c, headers=version, id=None)[:2] == (202, None)
    status, body, _ = ask(0, home.key, "tools/call", {"name": "find_songs", "arguments": {"album": "Nayakan"}}, new=False, connection=c, headers=version)
    assert status == 200 and body["result"]["structuredContent"]["total"] == 4


def test_who_gets_in(home):
    assert home.mcp() == 200
    for key in ("wrong", home.device):
        status, body, headers = ask(home.port, key, "tools/list")
        assert status == 401 and headers["WWW-Authenticate"].startswith("Bearer") and "agent" in body["error"]
    assert ask(home.port, None, "tools/list")[0] == 401
    assert ask(home.port, None, "tools/list", headers={"Authorization": f"Basic {home.key}"})[0] == 401
    assert ask(home.port, None, "tools/list", headers={"X-Oli-Key": home.key})[0] == 401


def test_the_key_of_an_agent_opens_nothing_else(home):
    me = post(home.port, "/api/people/me", {}, home.device)[1]["me"]["id"]
    for what, said in (("me", {"pin": "1234"}), ("sync", {"since": 0, "changes": [["fav", "x", 1, 5]]}), ("leave", {}), ("remove", {"id": me}), ("agents", {}), ("agent-add", {"name": "x", "may": "change"}),
                       ("agent-allow", {"id": home.agent["id"], "may": "change"}), ("agent-remove", {"id": home.agent["id"]}), ("shared", {}), ("others", {}), ("tell", {"to": "x", "what": {"do": "next"}})):
        for headers in ({"X-Oli-Key": home.key}, {"Authorization": f"Bearer {home.key}"}):
            assert post(home.port, f"/api/people/{what}", said, headers=headers)[0] == 403, what
    assert post(home.port, "/api/scan", key=home.key)[0] == 403
    assert post(home.port, "/api/people/me", {}, home.device)[1]["me"] == {"id": me, "name": "Anna", "pin": False, "owner": False}


def test_a_key_in_the_address_is_nothing(home):
    for name in ("token", "key", "access_token"):
        assert ask(home.port, None, "tools/list", path=f"/mcp?{name}={home.key}")[0] == 401


def test_with_a_token_the_key_is_enough(start):
    home = Home(start(token="abc"), start.server, {"Authorization": "Bearer abc"})
    assert home.mcp() == 200 and home.mcp("abc") == 401
    c = http.client.HTTPConnection("127.0.0.1", home.port, timeout=10)  # and it is no token for the music
    c.request("GET", "/_Player/library.js", headers={"Authorization": f"Bearer {home.key}"})
    assert c.getresponse().status == 401


def meta(port):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("GET", "/api/meta")
    return json.loads(c.getresponse().read())


def test_without_profiles(start):
    port = start(profiles=False)
    assert ask(port, "any", "tools/list")[0] == 404 and meta(port)["agents"] is False
    assert meta(start())["agents"] is True


@pytest.mark.parametrize("token", ["", "abc"])
def test_from_a_website(start, token):
    home = Home(start(token=token), start.server, {"Authorization": f"Bearer {token}"} if token else None)
    for origin in ("https://evil.example", "https://nifraz.github.io", "http://localhost:3000", "null"):
        assert home.mcp(headers={"Origin": origin}) == 403, origin
    assert home.mcp(headers={"Origin": f"http://127.0.0.1:{home.port}"}) == 200


def test_by_a_strange_name(home):
    assert home.mcp(headers={"Host": "evil.example"}) == 403


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_only_post(home, method):
    c = http.client.HTTPConnection("127.0.0.1", home.port, timeout=10)
    c.request(method, "/mcp", headers={"Authorization": f"Bearer {home.key}"})
    r = c.getresponse()
    assert r.status == 405 and r.headers["Allow"] == "POST"


def test_too_big(home):
    c = http.client.HTTPConnection("127.0.0.1", home.port, timeout=10)
    c.putrequest("POST", "/mcp")
    for name, value in (("Authorization", f"Bearer {home.key}"), ("Content-Length", str(serve.ASKED + 1))):
        c.putheader(name, value)
    c.endheaders()
    r = c.getresponse()
    assert serve.ASKED == 200_000 and r.status == 413 and r.headers["Connection"] == "close"


def test_removed_while_connected(home):
    c = http.client.HTTPConnection("127.0.0.1", home.port, timeout=10)
    assert ask(0, home.key, "tools/list", connection=c)[0] == 200
    assert post(home.port, "/api/people/agent-remove", {"id": home.agent["id"]}, home.device) == (200, {})
    assert ask(0, home.key, "tools/list", connection=c)[0] == 401


def test_what_a_device_says_about_agents(home):
    assert post(home.port, "/api/people/agents", {}, home.device)[1]["agents"] == [home.agent]
    assert post(home.port, "/api/people/agent-allow", {"id": home.agent["id"], "may": "change"}, home.device) == (200, {})
    assert post(home.port, "/api/people/agents", {}, home.device)[1]["agents"][0]["may"] == "change"
    assert post(home.port, "/api/people/agent-add", {"name": "", "may": "look"}, home.device)[0] == 400
    for what in ("agents", "agent-add", "agent-allow", "agent-remove"):
        assert post(home.port, f"/api/people/{what}", {"name": "x", "may": "look", "id": "x"})[0] == 403


def test_the_terminal(start, monkeypatch, capfd):
    monkeypatch.delenv("OLI_SERVE_QUIET")
    home = Home(start(), start.server)
    monkeypatch.setattr(start.server.terminal, "colours", False)
    for _ in range(3):
        use(home.port, home.key, "find_songs", words="Roja")
    out = "".join(capfd.readouterr())
    assert out.count("connected: agent Claude Code") == 1 and "Roja" not in out and home.key not in out


def test_a_mistake_in_oli_is_told_in_the_terminal(start, monkeypatch, capfd):
    monkeypatch.delenv("OLI_SERVE_QUIET")
    home = Home(start(), start.server)
    monkeypatch.setattr("catalogue.Catalogue.songs", lambda self: 1 / 0)
    assert "terminal" in use(home.port, home.key, "find_songs")
    assert "ZeroDivisionError" in "".join(capfd.readouterr())


def test_a_body_without_a_length(home):
    """It is not read, so nothing after it can be taken for the next request."""
    c = http.client.HTTPConnection("127.0.0.1", home.port, timeout=10)
    c.request("POST", "/mcp", body=iter([b'{"jsonrpc": "2.0"}']), headers={"Authorization": f"Bearer {home.key}"}, encode_chunked=True)
    r = c.getresponse()
    assert r.status == 411 and r.headers["Connection"] == "close"


def test_what_agents_changed(home):
    post(home.port, "/api/people/agent-allow", {"id": home.agent["id"], "may": "change"}, home.device)
    song = use(home.port, home.key, "find_songs", limit=1)["songs"][0]["id"]
    change = use(home.port, home.key, "rate_songs", ids=[song], stars=5)["change"]
    said = post(home.port, "/api/people/agent-changes", {}, home.device)[1]["changes"]
    assert [(c["id"], c["agent"], c["undone"]) for c in said] == [(change, "Claude Code", False)]
    for headers in ({"X-Oli-Key": home.key}, {"Authorization": f"Bearer {home.key}"}):
        for what in ("agent-changes", "agent-undo"):
            assert post(home.port, f"/api/people/{what}", {"id": change}, headers=headers)[0] == 403
    assert post(home.port, "/api/people/agent-undo", {"id": change}, home.device) == (200, {"undone": 1, "left": 0})
    assert post(home.port, "/api/people/agent-undo", {"id": change}, home.device)[0] == 409


def raw(port, *requests):
    """Sends these over one connection, and gives all that comes back until it ends or is silent."""
    with socket.create_connection(("127.0.0.1", port), timeout=10) as s:
        s.sendall(b"".join(requests))
        s.settimeout(.4)
        out = b""
        try:
            while part := s.recv(65536):
                out += part
        except TimeoutError:
            pass
    return out


def request(port, path, body, **headers):
    lines = {"Host": f"127.0.0.1:{port}", "Content-Length": str(len(body)), **{k.replace("_", "-"): v for k, v in headers.items()}}
    return f"POST {path} HTTP/1.1\r\n".encode() + b"".join(f"{k}: {v}\r\n".encode() for k, v in lines.items() if v is not None) + b"\r\n" + body


@pytest.mark.parametrize("path", ["/mcp", "/api/people/me", "/api/scan", "/nothing"])
@pytest.mark.parametrize("headers", [{"Origin": "https://evil.example"}, {"Host": "evil.example"}, {}])
def test_what_is_refused_is_no_next_request(start, path, headers):
    """A body that looks like a request of its own. Any website could send one that way."""
    port = start()
    hidden = request(port, "/api/people/add", b'{"name": "Hidden", "device": "x"}')
    out = raw(port, request(port, path, hidden, **headers))
    assert out.count(b"HTTP/1.1 ") == 1 and start.server.people.everyone() == []


@pytest.mark.parametrize("profiles", [True, False])
def test_the_connection_stays_useful(start, profiles):
    port = start(profiles=profiles)
    out = raw(port, request(port, "/mcp", b'{"jsonrpc": "2.0"}', Origin="https://evil.example"), request(port, "/mcp", b"{}"))
    assert re.findall(rb"HTTP/1.1 (\d+)", out) == [b"403", b"401" if profiles else b"404"]


def test_a_body_in_pieces_is_not_taken(start):
    port = start()
    hidden = request(port, "/api/people/add", b'{"name": "Hidden", "device": "x"}')
    out = raw(port, request(port, "/api/people/me", hex(len(hidden))[2:].encode() + b"\r\n" + hidden + b"\r\n0\r\n\r\n", Content_Length=None, Transfer_Encoding="chunked"))
    assert out.count(b"HTTP/1.1 ") == 1 and start.server.people.everyone() == []


def test_a_length_that_makes_no_sense(start, capfd):
    port = start()
    for length in ("9" * 5000, "-5", "+5", "1_0", "five"):
        out = raw(port, request(port, "/mcp", b"", Content_Length=length))
        assert out.startswith(b"HTTP/1.1 4") and b"Connection: close" in out, length[:9]
    assert "Traceback" not in "".join(capfd.readouterr())
