# Ideas for Oli

The plan for 3.2.0, made from the code of 3.1.1 on 27 December 2026. Two things were settled first: the server is shared with other people on the
LAN, and anyone who can open it may make a profile. All of it is built now. What follows is the plan as it was, and the next part says where Oli
differs from it and what is left.

[Where it stands](#where-it-stands) | [Shared server](#what-a-shared-server-means-today) | [Order of the work](#the-order-of-the-work) | [Other features](#other-features-in-order) |
[New looks](#new-looks) | [Improvements](#improvements)

## Where it stands

Built: the shared server (all five steps), the other features (all eight), the five skins, Home in two columns, the object in large, the history
without a limit, and joining MP3, AAC and Opus.

Different from the plan:

- **Taking data into a profile** makes no backup, because nothing is taken away: the browser keeps its own copy as it was.
- **The remote** works between the devices of one profile only. Letting other people control yours is not built.
- **AutoEq:** Oli reads its files. It does not fetch them, so that it stays offline.
- **ListenBrainz:** the token is on one device and is not sent to the server of Oli. Each device needs it once.
- **The check-up** tells what is wrong and saves it as a list. It changes no files.
- **Joining without a gap** needs the original files. Smaller streams from the server still have the short gap.

Left to do:

- **`localStorage` still holds the rest of what is saved.** Only the history, which grew without end, has moved to a database. Favourites, ratings
  and playlists are read before the page is drawn, and a database answers too late for that.
- **New pictures for the README,** of the new skins, Home in two columns and the profiles.
- **A try on real devices:** an iPhone, an Android phone and Edge. So far all of it ran only in Chrome on Linux.

## What a shared server means today

- **The server does not know who is who.** There is one token for everybody, or none (`_authed` in `serve.py`).
- **Everyone gets the owner's earlier plays.** The build puts `heard.json` into `_Player/info.js`, which every page loads. Home, the diary and
  *Your year* of other people then count songs that the owner played.
- **Everyone may start a scan** of the library (`/api/scan`).
- **Nothing limits how many songs are transcoded at once.** Several people who start different songs each start an `ffmpeg`.
- **An exported `.m3u8` holds the token** in its addresses, if the server has one.

## First choice: profiles, with sync between the devices of each

Each person has a profile on the server. Favourites, ratings, playlists, plays, bookmarks and notes belong to it, and follow it to every
device of that person. Today they stay in one browser.

### Profiles

- When Oli opens from a server with profiles, it asks "Who is listening?". Choose a name or make a new one, with a PIN if you like. The device
  remembers it. *Just listen* goes on without a profile, and everything stays in that browser, as now.
- Anyone who can open the server may make a profile, without asking the owner. With `--token`, that is everyone who has the token. The server
  slows down a device that makes many, and the owner can remove those that nobody uses.
- A profile is private. Others see its name in the list and nothing else.
- The server gives each device a key of its own. A profile lists its devices and can sign one out. Wrong PINs are slowed down.
- That key goes only in a header, never in an address, so that it can't leave with an exported playlist or a copied link.
- What a browser keeps is separate for each profile, so two people can share a tablet.
- The first time, Oli offers to take what this browser already has into the profile. It makes a backup before that.

### The owner

- The owner's profile is made with a code that the server prints in its terminal at the start. The address of a device is no proof: behind Caddy
  or Tailscale Serve, everybody seems to come from the same computer.
- Only the owner may start a scan, remove a profile or take away a forgotten PIN.
- `heard.json` goes to the owner's profile only, and no longer into `info.js` for a server. `Player.html` keeps it as it is.

### Sync

- Each device sends its changes when it is online, and picks up those of the others when it opens or comes back into focus. A phone away from
  home keeps working and catches up later.
- Plays are counted from the listening history. Import keeps the higher count today, so 3 plays on the phone and 5 on the desktop become 5,
  not 8.
- Removals are recorded, so a song that is no longer a favourite does not come back from another device.
- Layout, skin, equaliser and quality stay separate on each device.

### On the server

- The profiles are in one SQLite file (Python has it built in), in a folder given with `--data-dir`. It is not in the music folder, which may
  be read-only in Docker, and which goes along when it is copied to someone. `lan-server.sh` and the `Dockerfile` need a place for it.
- PINs are stored only as salted hashes.
- Profiles are off until `--profiles` is given. Without it the server works as it does now, and so does `Player.html`.

### What it does not promise

- At a plain `http://` address, someone who listens in on the network can read PINs and keys. A PIN keeps housemates apart and does not stop
  an attacker. For that, use `https`, as the README describes.
- The owner of the server can read its files. The terminal also shows which device loads which song. With profiles on, that should be a choice.

### Other ways, and why not

- **A name without a PIN** is simpler, but anyone could open or change the data of anyone else. The PIN is optional, so this is still possible
  for those who want it.
- **Accounts with an e-mail address and a password** are too much for a home, and Oli promises to need no account.
- **One token for each person,** set by the owner, needs little code, but the owner would have to manage every person by hand.

## The order of the work

The shared server:

1. **Ready for sharing,** useful before profiles: `heard.json` no longer goes to everyone, scans are for the owner, a limit on songs
   transcoded at once, and `.m3u8` files without the token.
2. **IndexedDB** in place of `localStorage`, separate for each profile, without the limit on the history (see Improvements).
3. **Profiles** on the server: names, PINs, devices and the owner.
4. **Sync** of the data of a profile.
5. **Shared playlists** (below), which need profiles.

Each step can be released by itself. Until step 3 there is no owner's profile, so in step 1 the code from the terminal allows a scan.

The looks need none of that and can go on beside it:

1. **Home in two columns,** the smallest, and seen by everyone.
2. **The object in large,** with the cassette that is there and a new radio.
3. **Record and Lamps,** whose objects gain most from being large.
4. **Cinema, Signboard and Palm leaf,** one at a time.

*Your week* counts what this browser knows, and after step 4 of the shared server what all devices of the profile played.

## Other features, in order

1. **Automatic rescan on the server.** New music appears only after a scan at the start or one by hand, and then each page needs a reload. The
   server could look on a timer and tell all the pages that are open.
2. **Shared playlists.** Private at first. The one who made it chooses who sees it, and whether they may change it.
3. **Volume levelling without tags.** Songs without ReplayGain tags are not levelled, though Oli already measures their loudness for Details,
   in the background while a song plays. On a server, one measurement could serve everybody, so only the very first play would not be levelled.
4. **A check-up of the library** for the owner: duplicates, missing covers, missing years or composers, and songs without ReplayGain.
5. **Import of `.m3u8` playlists.** Oli only exports them.
6. **The phone as a remote** for the Oli that plays on the computer. Only between devices of one profile, unless its owner allows more.
7. **Scrobbling to ListenBrainz,** set for each profile and off at first, since Oli promises to stay offline.
8. **A parametric equaliser with AutoEq headphone profiles,** beside the equaliser with bands.

## New looks

From the mock-ups of 27 December 2026: five skins, and two changes outside the skins.

### What is there to build on

- A skin is an entry in `SKINS` (colours for light and dark, shapes, letters), a way to draw the progress in `DRAW` (`page/8t-skins.js`), and
  its patterns in `style.css`. It never moves a panel or a button, and that stays so.
- The object of a skin is in `THINGS` (`page/8w-things.js`), as a drawing that fits any width. Only the cassette has one, and only the mini
  player shows it.
- A new skin can also be mixed into *Your own*, with its letters and its progress.

### The skins

| Skin | The page | The progress | The object |
|---|---|---|---|
| **Record** | Cream paper and a wooden edge. Albums are sleeves, and the record looks out when you point at one | The arm moves inwards | A turntable. The label has the album, and side A or B where Oli can split the album (`HD.sides`) |
| **Cinema** | A red curtain. Rows look like tickets | A strip of film. Its frames light up, and are fuller where the song is louder | A screen between curtains, with the cover on it and the title below |
| **Lamps** | Night, with warm light. Oli means light | One clay lamp after the other is lit | Three rows of lamps under the title |
| **Signboard** | Enamel colours in a yellow and red frame, painted titles with a shadow | A brush stroke | A painted board with the title, the album and the composer |
| **Palm leaf** | Leaves on a red thread. Quiet, for reading | The sound, scratched into the leaf | Four leaves: title, singers, album with year, and the sound |

What needs care:

- **Light and dark:** each mock-up shows one of them. Every skin needs both, and the tests check that all of it can be read.
- **Record:** the record that looks out must not cover the next album or move anything.
- **Cinema:** the screen is wide and a cover is square, so the cover stands whole in the middle, with its colours blurred at the sides.
- **Lamps:** the flames stand still when the system asks for less motion, and when nothing plays. In the thin player bar there is one row.
- **Signboard:** Tamil has no capitals, and Oli brings no fonts of its own. The painted look has to come from the shadow and the colours, and be
  tried with long Tamil titles. Only titles are painted. Lists stay plain.
- **Palm leaf:** the thread goes behind the words, not through them.

### Outside the skins

- **Home in two columns.** On a wide screen two thirds of Home are empty. *Continue* stands beside *On this day*, and *Start something* beside
  *Your week*. *Not played for a long time* and other long rows of covers go across both. In a narrow panel and on a phone it stays one column.
  - *Your week* is new on Home: a bar for each of the last seven days, from the listening history. A click opens the statistics.
  - The number of covers in a row is worked out from the width of all of Home today (`row_` in `page/8a-home.js`). It has to come from the
    section.
  - The order that you chose for Home stays, and the Tab key follows it.
- **The object in large.** *Now playing* with the object of the skin in the middle, also in full screen, with the title and the next song under
  it. From across the room it is a radio, a record or a lamp.
  - It is a choice beside the cover, not in place of it. Skins without an object show the cover.
  - The radio needs its object first: a wooden set with a lit dial, stations from Colombo to Madurai, a needle that moves with the song, and a
    green eye that follows the sound. Without the sound tools the eye rests.
  - In full screen the buttons come with the mouse or a tap, and the screen stays on where the browser allows it.

### Tests

`test_things` in `tests/test_skins_mini.py` looks for the two reels of a tape in every object. It has to ask each object for its own movement
before a second one is added. The lists of skins in the tests need the new names, and so do the README and its pictures.

## Improvements

- **The listening history has a limit.** It holds 20,000 plays and then drops the oldest without a word (`LOGSIZE` in `page/8-more.js`). At 50
  songs a day that is about 13 months, so *Your year* would lose data.
- **What is saved sits in `localStorage`,** which is small. When it is full, changes last only until the page closes, after one warning
  (`HD.store` in `page/1-core.js`).
- **Joining songs without a gap works for FLAC only** (`page/7-join.js`). MP3, AAC and Opus could follow.
