"""The bridge for apps that only start programs (agent_bridge.py), started as they do it."""
import json
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from agent_client import message
from test_agent_server import Home, start  # noqa: F401

FILE = Path(__file__).parent.parent / "agent_bridge.py"


@pytest.fixture
def server(start):  # noqa: F811
    home = Home(start(), start.server)
    home.address = f"http://127.0.0.1:{home.port}/mcp"
    return home


class Bridge:
    def __init__(self, address, *args, key=None, cwd=None):
        env = {"PATH": "/usr/bin:/bin", "http_proxy": "http://127.0.0.1:9", **({"SYSTEMROOT": "C:\\Windows"} if sys.platform == "win32" else {}), **({"OLI_AGENT_KEY": key} if key else {})}
        self.program = subprocess.Popen([sys.executable, str(FILE), address, *args], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, cwd=cwd)

    def say(self, *said):
        for x in said:
            self.program.stdin.write((x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)).encode() + b"\n")
        self.program.stdin.flush()

    def hear(self):
        return json.loads(self.program.stdout.readline())

    def end(self):
        """(status, stdout, stderr)"""
        out, err = self.program.communicate(timeout=10)
        return self.program.returncode, out.decode(), err.decode()


@pytest.fixture
def bridge(tmp_path):
    made = []

    def go(*args, **more):
        made.append(Bridge(*args, cwd=tmp_path, **more))  # nothing of Oli is beside it
        return made[-1]
    yield go
    for b in made:
        b.program.kill()
        b.program.communicate()


def test_the_newer_kind(server, bridge):
    b = bridge(server.address, key=server.key)
    b.say(message("server/discover"))
    assert b.hear()["result"]["supportedVersions"] == ["2026-07-28"]
    b.say(message("tools/call", {"name": "find_songs", "arguments": {"words": "Roja"}}, id="two"))
    said = b.hear()
    assert said["id"] == "two" and said["result"]["structuredContent"]["total"] == 4


def test_the_older_kind(server, bridge):
    b = bridge(server.address, key=server.key)
    b.say(message("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "x", "version": "1"}}, new=False))
    assert b.hear()["result"]["protocolVersion"] == "2025-06-18"
    b.say(message("notifications/initialized", new=False, id=None), message("tools/list", new=False, id=7))
    assert b.hear()["id"] == 7  # a notification has no answer


def test_other_scripts(server, bridge):
    """In the message, and in the name of a tool, which goes into a header."""
    b = bridge(server.address, key=server.key)
    b.say(message("tools/call", {"name": "find_songs", "arguments": {"words": "ரோஜா மழை"}}))
    assert "structuredContent" in b.hear()["result"]
    b.say(message("tools/call", {"name": "மழை", "arguments": {}}))
    assert "மழை" in b.hear()["error"]["message"]


def test_the_key_from_a_command(server, bridge):
    b = bridge(server.address, "--key-command", f"\"{Path(sys.executable).as_posix()}\" -c \"print('{server.key}')\"")
    b.say(message("tools/list"))
    assert len(b.hear()["result"]["tools"]) == 6


@pytest.mark.parametrize("args", [[], ["--key-command", "no-such-program-here"], ["--key-command", f'"{Path(sys.executable).as_posix()}" -c "print()"']])
def test_without_a_key(bridge, args):
    status, out, err = bridge("http://127.0.0.1:9/mcp", *args).end()
    assert status == 2 and out == "" and "OLI_AGENT_KEY" in err and "--key-command" in err and "Traceback" not in err


def test_the_server_is_off(server, bridge):
    b = bridge("http://127.0.0.1:9/mcp", key=server.key)
    for n in (1, 2):
        b.say(message("tools/list", id=n))
        said = b.hear()
        assert said["id"] == n and said["error"] == {"code": -32000, "message": "Oli does not answer at http://127.0.0.1:9/mcp"}


def test_a_wrong_key(server, bridge):
    b = bridge(server.address, key="wrong")
    b.say(message("tools/list", id=3))
    said = b.hear()
    assert said["id"] == 3 and said["error"]["code"] == -32000 and "key of an agent" in said["error"]["message"]


def test_lines_that_make_no_sense(server, bridge):
    b = bridge(server.address, key=server.key)
    b.say("", "nonsense", "[1, 2]", message("tools/list", id=5))
    said = [b.hear() for _ in range(3)]
    assert sorted(x["error"]["code"] for x in said if "error" in x) == [-32700, -32600] and [x["id"] for x in said if "result" in x] == [5]


@pytest.fixture
def slow():
    """A server that takes its time for everything but pings, and says what it heard."""
    heard = []

    class Slow(BaseHTTPRequestHandler):
        def do_POST(self):
            said = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            heard.append((said, dict(self.headers)))
            if said["method"] != "ping":
                time.sleep(1.5)
            body = json.dumps({"jsonrpc": "2.0", "id": said["id"], "result": {}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    srv.heard = heard
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def test_a_slow_call_does_not_stop_others(slow, bridge):
    b = bridge(f"http://127.0.0.1:{slow.server_address[1]}/mcp", key="k")
    b.say(message("tools/list", id="slow"), message("ping", new=False, id="quick"))
    assert [b.hear()["id"], b.hear()["id"]] == ["quick", "slow"]


def test_it_ends_with_its_input(slow, bridge):
    """What was asked before is still answered."""
    b = bridge(f"http://127.0.0.1:{slow.server_address[1]}/mcp", key="k")
    b.say(message("tools/list", id="slow"))
    status, out, err = b.end()
    assert status == 0 and json.loads(out)["id"] == "slow" and err == ""


def test_the_key_is_never_printed(server, bridge):
    for address in (server.address, "http://127.0.0.1:9/mcp", "nonsense"):
        b = bridge(address, key=server.key)
        b.say(message("tools/list"), "nonsense")
        status, out, err = b.end()
        assert server.key not in out + err and "Traceback" not in err, address


def test_it_needs_nothing_of_oli():
    text = FILE.read_text("utf-8")
    ours = {p.stem for p in FILE.parent.glob("*.py")}
    assert not ours & {w for line in text.splitlines() if line.startswith(("import ", "from ")) for w in line.replace(",", " ").split()[1:]}
