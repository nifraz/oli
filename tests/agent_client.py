"""A small agent for the tests: it asks a real server as Claude Code would."""
import http.client
import json

NEW, META = "2026-07-28", "io.modelcontextprotocol/"


def message(method, params=None, new=True, id=1):
    params = {**(params or {}), **({"_meta": {META + "protocolVersion": NEW, META + "clientInfo": {"name": "test", "version": "1"}, META + "clientCapabilities": {}}} if new else {})}
    return {"jsonrpc": "2.0", "method": method, "params": params, **({} if id is None else {"id": id})}


def head(said, key=None):
    """The headers that go with a message"""
    new = "_meta" in said.get("params", {})
    return {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", **({"Authorization": f"Bearer {key}"} if key else {}),
            **({"MCP-Protocol-Version": NEW, "Mcp-Method": said["method"]} if new else {}), **({"Mcp-Name": said["params"]["name"]} if new and said["method"] == "tools/call" else {})}


def ask(port, key, method, params=None, new=True, path="/mcp", headers=None, connection=None, id=1):
    """(status, answer, headers)"""
    said = message(method, params, new, id)
    c = connection or http.client.HTTPConnection("127.0.0.1", port, timeout=20)
    c.request("POST", path, body=json.dumps(said), headers={**head(said, key), **(headers or {})})
    r = c.getresponse()
    body = r.read()
    if not connection:
        c.close()
    return r.status, json.loads(body) if body else None, r.headers


def use(port, key, tool, /, **args):
    """What a tool gives. A mistake comes as its sentence."""
    status, body, _ = ask(port, key, "tools/call", {"name": tool, "arguments": args})
    assert status == 200 and "result" in body, body
    return body["result"].get("structuredContent") or body["result"]["content"][0]["text"]
