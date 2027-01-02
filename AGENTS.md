# Oli repo rules

## Git commits

- Always commit with author `nifraz <nifraz@live.com>`.
- Do not add AI co-author trailers or attribution lines to commits or pull requests.
- Write a clear imperative subject line with a body detailing what changed, why, and what tests cover it.

## Build and tests

- Offline single-file build: `python3 build_player.py "/path/to/music"` (joins `page/page.html`, `page/style.css`, and sorted `page/*.js`).
- Hosted static PWA build: `python3 build_web.py --out dist`.
- Companion streaming server: `python3 serve.py "/path/to/music" --host 0.0.0.0 --port 8080 --web-dir dist` (or `./lan-server.sh [MUSIC_FOLDER] [PORT]`).
- AI agents (MCP) ask at `POST /mcp`: `agents.py` is the protocol, `agent_tools.py` the tools, `catalogue.py` the library, and `people.py` has their keys and changes. `agent_bridge.py` must not import anything of Oli. Nothing may be named `mcp.py`.
- Tests run on Windows and Linux via `pytest` (e.g. `pytest tests/test_online.py` or `python3 tests/run.py`).
