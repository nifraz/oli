# Design: Oli 3.7.0, make it yours and keep it

Agreed on 2 January 2027, and built the same day. What is marked *(my call)* was not discussed and can still be changed.

## Why

Oli can be changed a lot already: 16 skins, six player bars, movable panels, keys and menus. What is missing is not another switch:

- What you chose can be lost. Export and the automatic copy hold the layouts and the equaliser, but not the skin, the colours, the player bar, the
  panel styles, the order of Home or the keys, although Settings says "All of it".
- Two people who share a device with a profile each still share one look.
- Nobody can tell Oli that a song, an album or a person should not be suggested, and three of the places that suggest ignore the skips.
- Home can only show the rows that Oli has made up.

It is for the owner and the people on their server. New visitors of the public page come later, with saved looks in 3.8.0.

## What is in it

1. Listen without counting
2. Don't suggest this
3. Keep my look
4. Pin to Home

Not in it, and planned for 3.8.0: saved looks, tuning the daily mix, and choosing the phone's buttons. Also not in it: new skins, a Tamil interface.

What would make it a failure: music that someone left out disappears from the library or from search, an import changes the look without asking, or
somebody's look is different after the update.

## 1. Listen without counting

For guests, children, or a song that plays all night.

- A switch in Settings > Your data, and in Ctrl+K as "Listen without counting". While it is on, a mark stands on the player bar and in Now playing on
  a phone. A click on the mark turns it off.
- While it is on, a song adds nothing to the play counts, the history, the skips or ListenBrainz. So Your week, Your year, the statistics, the daily mix
  and "Jump back in" don't change.
- Hearts, ratings, playlists and bookmarks work as always, since those are done on purpose.
- A song that began while it was on is never counted, also when it is turned off in the middle. One that had counted already stays counted. *(my call)*
- It ends when Oli is closed or opened again, so that it can't be forgotten for weeks. *(my call)*
- It belongs to the device that plays, and not to the profile.

In the code: one test where a song starts to count (`2-play.js`, before `tell('played')`) and one in `passedOver` (`3-keep.js`). The four places that
listen for `played` need no change.

## 2. Don't suggest this

### What one does

- "Don't suggest this song", "… album" and "… person" in the right-click menus of songs, albums and names. It works for several chosen songs at once.
  The message that follows has Undo. When something is left out already, the item says "Suggest it again".
- Settings > Library has "Not suggested", with a list of what was left out, by songs, albums and people, each with a button to bring it back.
- The item can be taken out of the song menu in Settings > Menus, like the others.

### What it does

- It counts for: the daily mix, the rows "On this day", "Not played for a long time" and "Never played" on Home, mixes, the DJs, *Surprise me*, journeys,
  the moods, and the endless queue.
- It does not count for the library, search, filters, playlists (also those that fill themselves), or what is in the queue already.
- "New", "Jump back in", "Your week" and "Your year" tell what happened. They suggest nothing, so they stay as they are. *(my call)*
- *Shuffle everything* still plays everything, because it is no suggestion. *(my call, and the one most worth a second look)*
- What you choose yourself always wins: a mix, a DJ or a journey can start from a song that is left out.
- A person counts in every role: as composer, singer and lyricist. A duet with them is left out too. *(my call)*
- A song also stands for its other versions, and an album for its other pressings, as far as Oli knows them. Otherwise the same song would come back from
  another disc. *(my call)*
- Today's mix loses such a song at once. The rest of it stays the same.

### Skips count in more places

The daily mix, "Not played for a long time" and "Never played" use the skips as mixes and DJs do already: a song that was skipped often comes up less, and
never disappears because of it. For an album it is the average of its songs.

### In the code

- A new kind of record, `mute`, as `{key: {t: title, n: whose}}` with keys `i|<song>`, `al|<path>` and `p|<person>`. The title is there so that the list in
  Settings can name what has left the library. It is part of `KEEP`, `EMPTY`, `SHAPE` and both ways
  to import, and of `SYNCED`.
- It follows the profile to all devices. The server needs the kind in `KINDS` (`people.py`), and the page needs it in `NEWER` (`8z-people.js`), because an
  older server refuses a whole sync that has a kind it doesn't know.
- One function, `welcome(s)`, answers for a song. It goes into `choice()`, `HD.like`, `makeMix`, `HD.dailyMix` and the Home rows. `choice()` is cached, so a
  change of `mute` has to clear it. *Guess the song* uses `choice()` too and leaves the same songs out.
- Names that were joined by hand (`names`) count as one person.

## 3. Keep my look

### What the look is

| Part of the look | Stays with the device, and is in no copy |
|---|---|
| Skin, your own skin, accent, theme, black, light, pattern, letters, contrast, corners | Volume, levelling, crossfade, silence, joining, speakers |
| Density, row height, text size, Simple | Streaming and download quality |
| Player bar, panel styles, the order of Home, pinned rows | Remote, new versions, title bar |
| Tabs, panels and columns (the layouts) | Wikipedia and LRCLIB |
| Song menu, keys, the strip of letters, "Open Oli on" | Notices that were shown already |
| Live view and its saved looks, visuals, the colours of the waveform, the object in large, the mini player, letters of lyrics and the picture behind them | Endless, the equaliser by age, and the last choice in the statistics, in Sing along and in the game |
| | Folders that start with _ |

Wikipedia and LRCLIB send names to others. A file that somebody imports must never turn them on. *(my call)*

### One for each profile

- Each profile has its own look on each device. A phone and a desktop need different ones, so a look does not travel between devices by itself.
- A profile without one shows the look of the device. The first change makes its own copy, and the device's look stays as it was. So nothing looks
  different after the update.
- Without a profile, everything stays as it is now.

### In copies

- Export and the automatic copy get a part `look`. A change of the look also makes the automatic copy write, but it does not bring up the reminder to
  export. *(my call)*
- Import asks "This copy also has a look. Use it here?" with "Use it" and "Keep mine". It asks for both "Add" and "Replace", and only if the two differ. In a
  browser where nothing was chosen yet, it takes the look without asking. Undo brings the old look back.
- Cancel in that question cancels the import.
- The layouts go along with that answer. A file from before 3.7.0 has no look, and its layouts work as they do now.
- Only known settings with a right value are taken. The rest is ignored, and the import goes on.
- The format stays `v: 2`. An older Oli can read such a file and ignores the look.

### In the code

Chosen: the split is made inside `HD.store`, for the keys `settings` and the layouts. Reading `settings` gives those of the device with the look of the profile over
them, and writing puts each part in its place. About ten places change `settings` directly, and none of them has to know about it.

- `switchTo` changes the profile without loading the page again, so it has to apply the look anew: theme, skin, bar, panels, keys and layouts.
- `frame`, the picture of Oli for the next start, is thrown away when the profile changes, so that nobody sees the look of somebody else.
- The layouts of `Player-preview.html` stay apart, as now.

## 4. Pin to Home

- "Pin to Home" in the menus of a playlist, a playlist from rules, a smart list, a saved search, an album and a person. When it is there already, it says
  "Take it off Home".
- A playlist or a search gets a row with the covers of its first albums, a Play button, and its name, which opens it. A click on a cover plays from there, as in
  the daily mix.
- A person gets a row with their albums. Those you never played come first. *(my call)*
- All pinned albums share one row, "Pinned albums". A row for one cover would be empty. *(my call)*
- A new row comes after "Start something". All rows are in the list in "Look of Home", where they can be moved, hidden or taken off.
- A row follows when its playlist gets another name. When the playlist is deleted, the row goes, and Undo brings both back. A pin whose music is not here,
  such as with another library, is not shown but kept.
- Up to 12 rows, so that Home stays quick. Albums share one, so there can be more of them. *(my call)*
- What is pinned belongs to the look, so each device has its own Home, as it has its own order now. *(my call)*
- Something you pinned is no suggestion, so it also shows what "Don't suggest" leaves out.

In the code: the pins are a list in `panels`, and the order `hrows` can hold their keys. `paneRead` takes only known keys today and has to learn these.

**The uncertain part** is a saved search. Search writes its marks on the songs and there is one query for the whole page, so a second one can't simply run beside
it. First try: put the saved query in place, read the result, and put the old one back in one go. If that is slow with 14,000 songs or disturbs the list, the row of
a search only has its name and a button to open it.

## Other ways, and why not

| Question | Other way | Why not |
|---|---|---|
| Where the look lives | All settings per profile | The volume, the speaker and the quality belong to the device |
| | The look as a record that is synced | A phone would get the bar and panels of the desktop, and the other way round |
| How to leave music out | More weight on ratings and skips only | Slow and a guess. People want to say it once |
| | One star means "never" | It already means "I don't like it", and albums and people have no stars |
| Pins | A row that is a self-filling playlist only | Ordinary playlists and albums are what people go back to |

## Order of the work

Each step can be released by itself.

1. **Listen without counting.** Small, and touches nothing else.
2. **Don't suggest this,** with the server. First the skips and `welcome`, then the menus, then the list in Settings.
3. **Keep my look.** First the split in the store, then profiles, then copies.
4. **Pin to Home,** which is saved with the look and so comes after it.
5. Help, Ctrl+K, README, CHANGELOG, and the version.

## What the tests show

- **Not counting:** plays, history, skips and ListenBrainz stay the same, the mark shows, and a song that began under it never counts.
- **Don't suggest:** for a song, an album and a person, none of the places above suggests it, while search, filters, playlists and Shuffle everything still have
  it. Undo, versions, pressings, duets and joined names. It syncs between two devices, and sync goes on with a server that doesn't know it.
- **Skips:** with the same seed, an album that was skipped comes up less in the three places.
- **Look:** two profiles in one browser have two looks, and the device keeps its own. Export and import bring it back. Keep mine, Undo, a damaged look, an old
  file, and a file that tries to turn on Wikipedia.
- **Pins:** each kind, a new name, deleting and Undo, the order, a library without it, two columns, and a phone.
- All groups that exist still pass. `test_live.py` runs by itself at the end.

Still to be tried by hand: two real profiles on one tablet, and the long press for the menus on a real phone.
