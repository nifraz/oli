# Oli

A player for the music you own. In Tamil, ஒலி (*oli*) is sound and ஒளி (*oḷi*) is light, so the page takes its colour from
the cover of the song that plays.

Oli is one page, `Player.html`, that sits in your music folder. Double-click it and it opens in Chrome or Edge. There is
no server, no account and nothing to install, and it works without the internet. It only ever reads your music files.

## What it does

- **Panels you arrange yourself.** Drag them, stack them, resize them, and keep several arrangements as tabs.
- **Fast on a big library.** 14,000 songs open in about a second, and search and filters answer as you type.
- **Filters that combine:** composer, singer, lyricist, decade, language, genre, quality, label, rating and folder.
  Different spellings of one name, such as "S.P." and "S. P.", count as one.
- **A song table** with the columns you choose, star ratings, favourites, and play counts.
- **Playlists, a queue you can reorder, saved searches,** and export to `.m3u8`.
- **Lyrics** that follow the song, volume levelling, and crossfade.
- **Keyboard, mouse wheel and right-click** for nearly everything. Press `?` for help.

## Start

You need Python 3.10 or later. Pillow is optional and makes the small covers (`pip install pillow`).

    python build_player.py "D:\Music"

This reads the tags of your `.flac` and `.m4a` files and writes `Player.html` and the folder `_Player` into your music
folder. The first run reads every file; later ones read only what is new or changed. Run it again after adding, moving or
retagging music, then reload the page. If Oli itself is somewhere inside your music folder, you can leave the path out.

If it stops because many songs are missing, check that the drive is connected. If you removed them on purpose, add
`--accept-removals`.

## Good to know

- Favourites, ratings, playlists and play counts are saved in the browser, not in the music folder. Settings > Export
  makes a copy, and Import reads it on another computer. They follow the audio itself, so renaming, moving or retagging
  a file does not lose them.
- Chrome and Edge do not play ALAC (`.m4a`). Those songs are marked and skipped.
- Volume levelling uses ReplayGain tags. It only turns songs down, never up.
- A page can't start the file manager. *Open folder* shows the folder in a new tab, and *Copy folder path* gives you the
  path to paste.

## The code

| File | Use |
|---|---|
| `build_player.py` | reads the library and writes the page and its data |
| `scan.py`, `flactags.py` | list the music safely, read tags |
| `covers.py` | gathers small covers into sheets, and finds the colour of each |
| `page/` | the page. The build joins `page.html`, `style.css` and the numbered scripts into one file |
| `tests/` | `python tests/run.py` runs everything in Chrome and Edge; add group names such as `songs` to run only those |

The tests need Windows, `pytest`, `websocket-client`, Pillow and `ffmpeg`.

## Author

nifraz
