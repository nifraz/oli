#!/usr/bin/env python3
"""Connects an app that only starts programs, such as Claude Desktop, to Oli. This one file is enough, also on another computer. It needs Python 3.8 and nothing else.

    OLI_AGENT_KEY=<key> python3 agent_bridge.py http://192.168.1.5:8080/mcp
    python3 agent_bridge.py http://192.168.1.5:8080/mcp --key-command "secret-tool lookup service oli"

Oli shows the address and the key when you connect an agent on the page of your profile. Each line that comes in is a message of MCP, which goes to Oli. The answer goes out as one line."""
import argparse
import base64
import http.client
import json
import os
import shlex
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

META = "io.modelcontextprotocol/protocolVersion"
LONGEST = 60  # seconds for an answer
LAST = 10  # seconds for the answers that are still to come when the app has closed
HOW = "Give the key of the agent in OLI_AGENT_KEY, or with --key-command a command that prints it"


def plain(text):
    """As the value of a header, which may only hold plain letters"""
    if text.isascii() and text.isprintable() and text == text.strip():
        return text
    return f"=?base64?{base64.b64encode(text.encode('utf-8', 'replace')).decode()}?="


class Bridge:
    def __init__(self, address, key, out):
        self.address, self.to, self.key, self.out = address, urlsplit(address), key, out
        self.lock, self.version = threading.Lock(), None  # the version that an older client agreed on

    def pass_on(self, line):
        try:
            said = json.loads(line)
        except (ValueError, RecursionError):
            said = None  # Oli says what is wrong with it
        asked = said if isinstance(said, dict) else {}
        try:
            answer = self.ask(line, asked)
        except (OSError, http.client.HTTPException):
            answer = self.trouble(asked, f"Oli does not answer at {self.address}")
        if answer is None or asked.get("method") and "id" not in asked:  # a notification has no answer
            return
        if asked.get("method") == "initialize" and isinstance(answer.get("result"), dict):
            self.version = answer["result"].get("protocolVersion")
        with self.lock:
            self.out.write(json.dumps(answer).encode() + b"\n")
            self.out.flush()

    @staticmethod
    def trouble(asked, why):
        return {"jsonrpc": "2.0", "id": asked.get("id"), "error": {"code": -32000, "message": why}}

    def headers(self, asked):
        out = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": f"Bearer {self.key}"}
        params = asked.get("params") if isinstance(asked.get("params"), dict) else {}
        version = params["_meta"].get(META) if isinstance(params.get("_meta"), dict) else None
        if isinstance(version, str):
            out.update({"MCP-Protocol-Version": plain(version), "Mcp-Method": plain(str(asked.get("method")))})
            if asked.get("method") == "tools/call" and isinstance(params.get("name"), str):
                out["Mcp-Name"] = plain(params["name"])
        elif self.version and asked.get("method") != "initialize":
            out["MCP-Protocol-Version"] = plain(str(self.version))
        return out

    def ask(self, line, asked):
        """What Oli says, or None when it has nothing to say. It is asked directly, without a proxy, and no other address gets the key."""
        kind = http.client.HTTPSConnection if self.to.scheme == "https" else http.client.HTTPConnection
        connection = kind(self.to.hostname, self.to.port, timeout=LONGEST)
        try:
            connection.request("POST", self.to.path or "/", body=line, headers=self.headers(asked))
            reply = connection.getresponse()
            body = reply.read()
        finally:
            connection.close()
        if not body and reply.status < 300:
            return None
        try:
            answer = json.loads(body)
        except ValueError:
            answer = None
        if isinstance(answer, dict) and answer.get("jsonrpc") == "2.0":
            return answer
        why = answer.get("error") if isinstance(answer, dict) else None
        return self.trouble(asked, why if isinstance(why, str) else f"{self.address} gave an answer that is not from Oli ({reply.status})")


def find_key(command):
    """The key, or an error in words"""
    key = os.environ.get("OLI_AGENT_KEY", "")
    if command:
        try:
            key = subprocess.run(command if os.name == "nt" else shlex.split(command), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, timeout=LONGEST, check=True).stdout.decode("utf-8", "replace")
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            return None, f"The command for the key did not work. {HOW}"
    key = key.strip()
    if not key:
        return None, HOW
    return (key, None) if key.isascii() and key.isprintable() else (None, f"That is no key of an agent. {HOW}")


def main():
    parser = argparse.ArgumentParser(description="Connects an app that only starts programs to Oli.", epilog=HOW)
    parser.add_argument("address", help="such as http://192.168.1.5:8080/mcp")
    parser.add_argument("--key-command", metavar="COMMAND", help="a command that prints the key, such as one that reads it from a keyring")
    args = parser.parse_args()
    try:
        to = urlsplit(args.address)
        right = to.scheme in ("http", "https") and to.hostname and (to.port or True)
    except ValueError:
        right = False
    if not right:
        parser.error("the address has to be like http://192.168.1.5:8080/mcp")
    key, wrong = find_key(args.key_command)
    if wrong:
        parser.error(wrong)
    bridge, running = Bridge(args.address, key, sys.stdout.buffer), []
    for line in sys.stdin.buffer:
        if line.strip():
            running = [t for t in running if t.is_alive()]
            running.append(threading.Thread(target=bridge.pass_on, args=(line.strip(),), daemon=True))
            running[-1].start()
    end = time.monotonic() + LAST
    for t in running:
        t.join(max(0, end - time.monotonic()))


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
