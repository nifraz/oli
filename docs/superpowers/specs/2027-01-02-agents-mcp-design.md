# Design: let AI agents find, play and keep music in Oli (MCP)

Written on 2 January 2027. Nothing of it is built yet. Agreed so far: it is part of Oli's own server (`serve.py`), and only for the home network. What is
marked *(my call)* was not discussed and can still be changed.

## Why

To say to an agent such as Claude Code "play the Ilaiyaraaja songs I have not heard for a year", or "make a playlist for a rainy evening from what I own",
and have it happen in Oli. MCP is the protocol that such agents use to reach other programs.

It is for the listeners of a server that runs with `--profiles`. *(The reason is my reading, since it was not said.)*

What would make it a failure:

- An agent loses or damages something that somebody made by hand, and it can't be brought back.
- It says "playing now" when nothing plays.
- This sends anything out for somebody who never connected an agent.

## What is in it

1. Connect an agent, and choose what it may do
2. Eleven tools: six to look, two to play, three to change
3. Undo for everything that an agent changed
4. A small program for apps that can't open an address themselves

Not in it: Claude on the web or on a phone (it connects from Anthropic's cloud, so the server would need a public address and a real sign-in), mixes, DJs and
journeys (the page works them out), WebMCP, `Player.html` without a server, deleting anything, looking for new songs, settings and skins.

## 1. Connect an agent

### What one does

"Who is listening?" > your profile gets a part under Devices. Ctrl+K finds it as "Connect an agent".

    Agents
      Claude Code     May look and play. Used today      [What it changed]  [Remove]
      [Connect an agent…]

    Connect an agent
      Name     [ Claude Code          ]
      It may   (•) only look     find songs, read lyrics, see what you play
               ( ) look and play
               ( ) look, play and change     playlists, ratings and favourites
      What it reads goes to the company that runs it: titles, lyrics, and what you listen to and when.
      [Connect]

Then it shows, once, the address, the key and the command to copy for Claude Code, and the lines for an app that starts a program.

### The rules

- Off until somebody connects an agent. Without one, the server answers every request at `/mcp` with 401, and without `--profiles` with 404.
- An agent belongs to one profile. It sees and changes only what is of that profile, and the playlists that others share with it.
- Each agent has its own key. "Remove" ends it at once.
- What it may do can be changed later, without a new key. *(my call)*
- An agent's key opens `/mcp` and nothing else. So it can't sign in devices, change the PIN, remove a profile, become the owner or look for new songs.
- A profile without a PIN is open to everyone on the network, as today. So is connecting an agent to it. The form says so there. *(my call)*
- Up to 10 agents for a profile. *(my call)*

## 2. The tools

An agent is only shown the tools that it may use.

| Tool | May | What it does |
|---|---|---|
| `find_songs` | look | By words, person, album, years, language, genre, rating, favourite, plays, last played or skips. In an order, or at random. 25 at a time, at most 100, with the total |
| `about` | look | One song, album or person, with film details, and the lyrics of a song if asked for |
| `find_in_lyrics` | look | Songs with these words, and the line |
| `listening` | look | What was played between two days: by song, album, person or day |
| `playlists` | look | All of them, or the songs of one |
| `now_playing` | look | What plays on each device, where in the song, and what comes next |
| `control` | play | Resume, pause, next, previous, go to a time, volume |
| `play_songs` | play | Up to 300 songs: now, next, or at the end of the queue |
| `save_playlist` | change | A new one, or add, take out or put in another order |
| `rate_songs` | change | Stars and favourites, up to 100 songs at once |
| `undo` | change | Takes back one change that this agent made |

### Finding

- Words find songs as in Oli: "kadhal" finds "Kaadhal", and Tamil letters find names in English letters. `fold` and `sounds_like` of `sung.py` do this
  already. "Nearly right" matches stay in the page for now.
- A song comes with its ID, title, singers, composer, album, year, length, plays, last time, skips, and stars or heart if it has them.
- Names that were joined by hand (`names`) count as one person.
- "Don't suggest this" from 3.7.0 counts here too. Such songs are still found, marked `not_suggested`, and agents are told not to choose them unless one asks
  for them by name. *(my call)* An older server without that record works as well.
- Playlists that fill themselves are listed by name, but not their songs: the page works them out.
- What the owner played before Oli is not in it. *(my call)*

### Playing

- It uses the remote that the devices of a profile have already (`Links` in `people.py`, `8z-remote.js`). So it reaches a page that is open and has played
  something since. A browser lets no page begin with sound before somebody has clicked there.
- With no such page, the tool says: "Oli is not playing anywhere. Open it, start any song once, and try again."
- With several, the one that plays now is taken, and otherwise the agent gets their names and has to choose. *(my call)*
- After an order the tool waits up to 5 seconds for the page to tell what it does now, and answers with that. If nothing comes, it says that the device did
  not answer. It never says "done" because the order was only sent.
- "Now" replaces the queue. The old one is under "Earlier queues", as always.
- The page shows a message with the agent's name, such as "Claude Code: 20 songs play next". *(my call)*
- New orders for the page: `resume` (today there is only a switch, which could do the opposite), `add` (next or at the end) and `sync`. A page tells in
  its state which orders it knows (`can`), so that an older open page gets "Load Oli again on that device" and not silence.

### Changing

- No tool deletes a playlist. A new one whose name is taken gets "(2)", as in Oli.
- Playlists that are shared can be read, and not changed. *(my call)*
- The change goes into the records of the profile, as if one more device had made it. Devices get it by the sync they have. A page that plays is told to
  sync at once, and the others have it when somebody looks at them, or after two minutes.

## 3. Undo

- The server keeps each change of an agent: when, which one, in words, and the records before and after. The last 200 for a profile. *(my call)*
- "What it changed" lists them with Undo. The agent has the tool `undo` for its own.
- Undo only puts back what is still as the agent left it. What was changed since stays, and the message says so.
- Removing an agent keeps its list until the profile goes, so that its changes can still be taken back.

## 4. How agents reach it

- **With an address:** Claude Code and others. `claude mcp add --transport http oli http://<address>/mcp --header "Authorization: Bearer <key>"`
- **By starting a program:** the apps whose local servers are commands, such as Claude Desktop. `agent_bridge.py` is one file without anything to install. It
  passes each line on to the address.
- **The key need not be in a file.** The bridge takes it from `OLI_AGENT_KEY`, or from the output of a command (`--key-command`), such as one that reads the
  keyring. Claude Code has `headersHelper` for the same. The page mentions both. *(my call)*

## Safety

- The checks that the server has stay: the name it is asked by, and which website asks. For `/mcp` only Oli's own page may ask from a browser. Agents send no
  `Origin`.
- The key goes only in the `Authorization` header, never in an address. It replaces `--token` for `/mcp`, because both would be in the same header. The server
  keeps only a hash.
- On the network the key travels without encryption, like the keys of devices today. This is for a home network, and the page says so.
- Titles, lyrics and film notes come from files and from the internet, and may hold text that looks like an order to the agent. Answers are data in fixed
  fields, agents are told to treat them so, and no tool deletes or sends anything elsewhere. That limits it, and does not rule it out.
- At most 120 requests a minute for an agent. *(my call)* Everything that comes in is checked before it is used.
- The terminal says which agent connects, and never the key or, with profiles, the songs.

## Approaches

| | For | Against |
|---|---|---|
| **A. In Oli's server (chosen)** | One address. Search and history work without an open page. Profiles, sync and the remote are there | Mixes and journeys stay in the page |
| B. The server passes everything to the open page | Every feature of Oli at once | Nothing works without an open page, and agents depend on the inside of the page |
| C. Tools in the page (WebMCP) | Needs no server | A trial in Chrome, the API still changes, and no documented way in for Claude Code |

Two smaller choices, both my call:

- **A table of its own for agents**, and not a "may" column for devices. Every other part of the server then doesn't know an agent's key at all, so nothing
  can be forgotten when a new part is added.
- **The protocol by hand**, and not the Python SDK. Oli's server needs nothing but Python, and tools alone are a small part of MCP. If it ever needs more
  than tools, the SDK is the better choice.

## In the code

- `agents.py`: the protocol and the tools. It knows nothing of HTTP sockets, so it can be tested without a server. Not called `mcp.py`, which is the name of
  the SDK.
- `catalogue.py`: songs, albums and people from `library.js` and `info.js`, read when first needed and again when the files change.
- `people.py`: the tables `agent` and `agent_change`, and one function that reads and writes records in one step. It raises `rev` like `sync` does.
- `serve.py`: `POST /mcp` before the check for `--token`, 405 for GET and DELETE, `agents: true` in `/api/meta`, and the requests of the page to add, change,
  list and remove agents, and to undo. Only a signed-in device of the profile may make them.
- `agent_bridge.py`.
- `8z-remote.js` for the new orders, and a new page file for the part about agents. It is hidden when the server is older.

The protocol:

- Version 2026-07-28: every request stands alone. `server/discover`, `tools/list`, `tools/call`, the `_meta` fields, and the headers `MCP-Protocol-Version`,
  `Mcp-Method` and `Mcp-Name`, which have to match the body (400, code -32020).
- Also 2025-11-25 and 2025-06-18, for programs that still begin with `initialize`. Without a session ID, which is optional there. Notifications get 202.
- Answers are plain JSON, without streams. What goes wrong in a tool is an answer with `isError` and a sentence that says what to do.

## What the tests show

- **Protocol:** both kinds of beginning, headers that don't match, an unknown version, method and tool, and broken JSON.
- **Keys:** an agent's key is refused everywhere but at `/mcp`, and a device's key at `/mcp`. A removed agent is out at once. Each level sees and can call
  only its tools.
- **Tools:** each one on a made-up library, with wrong and too large input. Words find the same songs as in the page, by comparing the two, as `test_sung.py` does.
- **Playing:** in a browser: now, next, at the end, resume twice, no page, two pages, a page that doesn't answer, and an older one.
- **Changing:** a playlist made by an agent comes to two devices. One that is changed on a device at the same time loses nothing. Undo, also after a later change.
- **The page:** connect, copy, change what it may do, remove, and a server without agents.
- **Bridge:** started as a program, with both ways to give the key, and with a server that is off.
- **Speed:** `find_songs` takes less than 0.2 seconds with 14,000 songs, after the first time.

To be tried by hand before a release: Claude Code over the address, Claude Desktop over the bridge, and a phone as the device that plays.

## Order of the work

1. Keys, protocol and the six tools to look, with the page part. This is useful by itself.
2. Playing, with the new orders in the page.
3. Changing and undo.
4. The bridge, the README, Help and the changelog. The README has to say what an agent sends out, as it does for
   Wikipedia and LRCLIB.

3.7.0 is being built at the same time and touches `people.py` and `8z-people.js`. This begins after it is committed, on a branch of its own. *(my call)*

Later: mixes and journeys through the open page, playlists that fill themselves, shared playlists, and a way in from outside the home.
