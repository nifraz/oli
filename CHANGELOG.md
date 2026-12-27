# What is new in Oli

The numbers follow [semantic versioning](https://semver.org): the first changes when something you rely on works in another way, the second when
Oli can do more, and the last when something was put right.

## 3.1.2

- **Lyrics from the film database come in the script of the song's language tag:** Tamil script if the tag says Tamil, else English letters. If the
  database has only one of the two, you get that one. The first build after this reads all your songs once more, to learn their language.

## 3.1.1

- **Lyrics light up on time.** The browser tells the time only four times a second, so a line could come up to a quarter of a second late. Now
  each line has a timer of its own.

## 3.1.0

- **More kinds of files:** MP3, AAC, WAV, Ogg (Vorbis and FLAC) and Opus, beside FLAC and M4A. They are in the library, open from the file
  manager and can be dropped on the page, with the tags, the lyrics and the cover in the file. A retagged song keeps its rating and its plays,
  since Oli knows it by its sound. If a folder has a song as FLAC and as MP3, both are listed now.
- **More qualities to stream and to download:** Opus and AAC at 320, 160 and 128 kbps, beside Opus 96 and AAC 192. A song that is no bigger than
  that already comes as it is, so an MP3 is not made worse, and starts sooner. A browser that does not play Opus gets AAC.
- **AAC from the server** was damaged for songs of more than about two minutes, and Chrome would not play them. It is right now, and you can
  go to another place in a song while the server still makes it. Safari and the browsers of an iPhone get the song when it is whole, as they need it.
- **What a browser can't play** comes from `serve.py` in a kind that it can, also Ogg in an older Safari.
- **The equaliser starts with 18 bands** and the presets of [EQ-Presets](https://github.com/xSwagboy69x/EQ-Presets), by genre and by tone.
  The few that Oli had before are under *More*. An equaliser that you have set stays as it is.
- **Opening a music folder** shows how far it is, for the songs and then for the covers, with the time that is left and a *Stop* button. Songs are
  kept while it reads, so a scan that was stopped, or a tab that was closed, goes on from there the next time. Going back to the library ends the
  scan, so another library no longer takes its place, and stops the music, some time later. A second scan can't start beside the first.
- **Recent** on that screen has the last folders and servers that you opened, to go back to one with a click or to take it off the list.
- `lan-server.sh` looks for new songs each time it starts.

## 3.0.1

- The live view has all of its picture on sound cards that run at 44.1 kHz. Every second column was silent there, and three of four when it
  scrolls fast. The work it does is also much less now.

## 3.0.0

The first public release.

- **Oli as an app:** a button that installs it, a top row that goes into the title bar of the window, songs that open from the file manager with
  "Open with Oli", and *Shuffle everything* and *Search* in the menu of its icon.
- **It starts with your music.** An installed Oli opens the folder of last time without a click.
- **Songs from outside the library** can be dropped on the page. They play next, with the cover and the words in the file, and then your queue
  goes on.
- **New versions say so.** Oli looks for one by itself and offers to restart, and the song goes on after that. `Player.html` in a music folder
  still never goes online: Settings > App has a button for it.
- **What you made stays:** Oli asks the browser not to delete your favourites, ratings and playlists when the disk is full.
- **On a phone:** the lyrics, the equaliser, the spectrum and the queue open inside Now playing, the buttons that play are at the bottom, and signs
  have taken the place of words.
- **On a tablet** the songs share the screen with the queue, the details or the lyrics.
- The programs answer to `--version`, and Oli has a license: MIT.
