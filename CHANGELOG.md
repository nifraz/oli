# What is new in Oli

The numbers follow [semantic versioning](https://semver.org): the first changes when something you rely on works in another way, the second when
Oli can do more, and the last when something was put right.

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
