# Oli

A player for the music you own. In Tamil, ஒலி (*oli*) is sound and ஒளி (*oḷi*) is light, so the page takes its colour from
the cover of the song that plays.

Oli is one page, `Player.html`, that sits in your music folder. Double-click it and it opens in Chrome or Edge. There is
no server, no account and nothing to install, and it works without the internet. It only ever reads your music files.

## What it does

- **Home** brings back what you forgot: films released on this day, albums you like and haven't played for a long time, and
  albums you never played.
- **Your year:** a look back at what you played, page by page, with a quiz.
- **Panels you arrange yourself.** Drag them, stack them, resize them, and keep several arrangements as tabs.
- **Search that forgives spelling.** "kadhal" also finds "Kaadhal"; songs that only sound the same come after the exact ones. A line you
  remember finds its song by the lyrics, in Tamil or in English letters, in the search box and in Ctrl+K.
- **Versions of a song:** the CD, the download and the vinyl of it, side by side, with their quality.
- **A page for each composer and singer:** their years, who they worked with, and the albums you have not played.
- **The story of a film,** from its Wikipedia article, if the film details have it.
- **Fast on a big library.** 14,000 songs open in about two seconds, and search and filters answer as you type.
- **Filters that combine:** composer, singer, lyricist, decade, language, genre, quality, label, rating and folder. Each list can be searched, sorted by name or by number of songs, and made taller or shorter.
  Different spellings of one name, such as "S.P." and "S. P.", count as one.
- **A strip of letters** beside long lists: click K, point at it for Ka, Ki and Ko, or drag along it. Sorted by year or time, it shows
  decades or minutes. Shift and a letter do the same.
- **A song table** with the columns you choose, star ratings, favourites, and play counts.
- **Playlists, a queue you can reorder, saved searches,** and export to `.m3u8`.
- **Playlists that fill themselves** from rules, such as one composer, the 1980s, not played for 90 days, 50 songs.
- **Mixes** of songs like the one you pick, and an endless queue that goes on with similar songs.
- **Journeys:** choose two songs, and Oli finds a way from one to the other in which each song fits the one before it.
- **Calm or lively:** Oli can listen to 40 seconds of each song and draw a map of them. It works in parts, while you let it. Mixes and journeys then use it.
- **Shuffle that spreads** composers, singers and titles, and leaves what you heard lately or often skip for later.
- **Guess the song:** five seconds, four answers.
- **Five DJs,** each with one idea, who line up songs and say why each one is there.
- **Queues that come back.** Start another list, and the queue you were in is set aside with its song and second.
- **Bookmarks and notes** at a moment of a song, shown on the progress bar, or for the whole song.
- **Lyrics** that follow the song. Tamil can be shown in English letters, or both. Tap along once to give each line its time,
  save that as an `.lrc` file, and *Sing along* with the words big on the whole screen.
- **Volume levelling** and crossfade.
- **A live picture of the sound:** a scrolling spectrogram with 13 colour sets. Point at it for the frequency, the note and the levels, drag back through
  the last five minutes, and double-click to play from there. Or see the whole song at once.
- **Visuals:** six moving pictures made from the music, such as Tunnel and Kaleidoscope. They look best on the full screen.
- **Meters:** a stereo scope, loudness, balance and correlation of what you hear.
- **The song's waveform** in the progress bar, coloured by its sound: red is bass, yellow is the middle with the voice, blue
  is high. Its loudness, true peak and tempo are in Details. If the file has a BPM tag, that is the tempo shown.
- **Sound tools:** a 10 or 15 band equaliser with presets, skipping silence, and joining songs without a
  gap.
- **It goes on when the drive drops out.** The next three songs are kept in memory, and after that Oli waits for the drive.
- **Statistics** of what you listen to and when, with a calendar of your days, a sleep timer that gets quiet slowly, a mini player that stays on top, and full screen, which is the same view without the browser.
- **Ctrl+K** finds a song, an album or a person, and does nearly everything Oli can do, from "Stop after this song" to any setting.
- **Point at things.** A song gets buttons for play and "Play next", and rests its details on a card, and so does an album. The progress bar shows the time there,
  and the line that is sung if the lyrics have times.
- **Right-click** works on songs, albums, names, filters, playlists and the player bar. A name can also be left out: everyone but one composer, for example.
  What the menu of a song holds is yours to choose.
- **A look of your own:** light, dark or black, your own colour or the colour of the cover, its light along the edges or behind the whole page, density,
  corners, and the buttons of the player bar.
- **Keyboard and mouse wheel** for nearly everything. The keys can be changed. Press `?` for help.

## Start

You need Python 3.10 or later. Pillow is optional and makes the small covers (`pip install pillow`).

    python build_player.py "D:\Music"

This reads the tags of your `.flac` and `.m4a` files and writes `Player.html` and the folder `_Player` into your music
folder. The first run reads every file; later ones read only what is new or changed. Run it again after adding, moving or
retagging music, then reload the page. If Oli itself is somewhere inside your music folder, you can leave the path out.

On Windows the build also makes two files in your music folder:

- `Update Oli.cmd`: double-click it to run the build again. With the sound tools on, Oli tells you when there are new folders.
- `Oli`: a shortcut that opens Oli in a window of its own, without tabs. You can pin it to the taskbar. It uses the browser that opens your
  `.html` files, Chrome or Edge, because your data is in that one. A shortcut you changed yourself stays as it is.

If it stops because many songs are missing, check that the drive is connected. If you removed them on purpose, add
`--accept-removals`.

With `--preview` the new page is `Player-preview.html`, and `Player.html` stays as it is.

## Files of your own

Two files in `_Player` are yours. The build reads them, and works without them:

- `presets.json` adds equaliser presets, each with a level in dB for 10 or 15 bands:
  `{"My headphones": [3, 2.4, 0.9, -0.6, -2.5, -3.5, -4.5, -4.7, -4.5, -4.1]}`
- `heard.json` holds songs you played before you had Oli, so that Home and your year know them. Each has the time in seconds since
  1970, the singers, the title and the file: `{"v": 1, "plays": [[1788696000, "Unnikrishnan", "Pulveli", "D:\\Old\\1.flac"]]}`.
  They are matched to your library by file, by title and film, or by title and singer.

## Film details, if you have them

With an SQLite database at `db/tamil-music.db` in the music folder, songs also get their film's director, cast, producer
and notes, and lyrics they don't have themselves. It is only read. It needs these tables:

| Table | Columns used |
|---|---|
| `tagged_file` | `audio_md5` (from the FLAC file), `track_id`, `album_id`, `confidence` (0 to 1) |
| `track`, `album` | `id`, `album_id`; `id`, `film_id`, `title`, `year`, `notes` |
| `film` | `id`, `title`, `year`, and if there is one, `release_date` (YYYY-MM-DD) |
| `film_credit`, `person` | `film_id`, `person_id`, `role` (`director`, `actor`, `producer`), `ord`; `id`, `display_name` |
| `lyric` | `id`, `track_id`, `script`, `body`, `confidence` |
| `album_section`, if there is one | `album_id`, `wiki_title`, `heading`, `level`, `ord`, `clean_text`: the text of the Wikipedia article |

## Good to know

- Favourites, ratings, playlists, play counts, bookmarks, notes and the times of lyrics are saved in the browser, not in the music folder. Settings > Your data can keep
  a copy by itself in a file you choose once, and bring it back. Export and Import do the same by hand. They follow the audio itself, so renaming, moving or retagging
  a file does not lose them.
- The folder `_Player` goes along when you copy your music folder to someone, also with `heard.json`, if you have that.
- Chrome and Edge do not play ALAC (`.m4a`). Those songs are marked and skipped.
- The sound tools need to read your music folder. The browser asks once, or drop the folder on the page. Everything else
  works without them, and Firefox does not have them.
- *Join songs without a gap* is off at first. It needs the sound tools, works for FLAC songs, and gives way to crossfade.
  A song that can't be joined plays the ordinary way, with a gap of about 30 ms.
- Queues that were set aside stay in this browser and are not in Export. *New playlist* keeps songs for good.
- Tamil in English letters is worked out from the spelling. It reads as people write it, but not always letter for letter.
- Volume levelling uses ReplayGain tags. It only turns songs down, never up.
- The waveform and the figures come from listening through the song once in the background, some seconds after it starts.
  They are kept in the browser. Songs over 12 minutes, or very big ones, keep the plain bar.
- A page can't start the file manager. *Open folder* shows the folder in a new tab, and *Copy folder path* gives you the
  path to paste.

## The code

| File | Use |
|---|---|
| `build_player.py` | reads the library and writes the page and its data |
| `scan.py`, `flactags.py` | list the music safely, read tags |
| `covers.py` | gathers small covers into sheets, and finds the colour of each |
| `history.py` | songs you played before Oli, matched to the library |
| `info.py` | your equaliser presets, and film details and lyrics from an optional database |
| `desktop.py`, `oli.ico` | `Update Oli.cmd` and the shortcut |
| `page/` | the page. The build joins `page.html`, `style.css` and the numbered scripts into one file |
| `page/7a-analysis.js` | the measuring: transforms, loudness by the standard, true peak, tempo. `tests/reference/` holds reference numbers for it |
| `tests/` | `python tests/run.py` runs everything in Chrome, and the sound, graphics and saving groups in Edge too (`--browser both` for all); add group names such as `songs` to run only those |

The tests need Windows, `pytest`, `websocket-client`, Pillow and `ffmpeg`.

## Author

nifraz
