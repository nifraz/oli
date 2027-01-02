# What is new in Oli

The numbers follow [semantic versioning](https://semver.org): the first changes when something you rely on works in another way, the second when
Oli can do more, and the last when something was put right.

## 3.9.0

Let an agent find and play music:

- **Connect an AI agent** such as Claude Code, on the page of your profile. Ask it to play songs by a composer that you have not heard for a year, what you
  listened to in December, or for a playlist for a rainy evening. It needs your own server with profiles, and is off until you connect one.
- **You say what it may do:** only look, also play on a device where Oli is open, or also change playlists, ratings and favourites. What it reads goes to the
  company that runs it.
- **What agents changed** is listed there, each change with *Undo*. No agent can delete a playlist.
- **For apps that only start programs,** such as Claude Desktop, there is `agent_bridge.py`.

Put right:

- The server left part of a request that it refused unread, and took it for the next one. Another website could get past the check of who may use the
  server that way. If you run `serve.py`, use this version.

## 3.8.0

Easier to find:

- **The best match comes first** in Ctrl+K: type "ilaiya" and the composer is at the top, before the songs. An album or a person there has a button that
  plays all of it, and Ctrl+Enter does the same.
- **Suggestions under the search box,** while you type: the best match, songs, albums and people. The list below is filtered as before, and Enter goes on
  with it.
- **Find a setting.** Settings has a search field at the top. It knows other words too, such as "backup" for *Export*. What is used less, as most of
  *Player bar*, is folded until you open it.

Tidier screens:

- **Home** has *Start something* and *Your week* beside each other, or both beside *Jump back in*, and no longer repeats its own name.
- **The player bar** shows five buttons at the right: equaliser, lyrics, details, queue and full screen. The others are under *More*, and a sleep timer
  comes out of there while it runs. Settings > Player bar brings each one back. A bar that you had changed before stays as it was.
- **Now playing and Sound** ask for the sound tools once, in little room. The lyrics, the queue and the cover have the rest until the tools are on.
- **A song without lyrics** has songs like it in that place. A click plays one next.
- **On a phone** your own playlists come before the smart lists.

Put right:

- The arrow of a submenu in the right-click menus was an empty grey box since 3.2.0.
- The words about a setting were squeezed into a narrow column. They have the whole width now.

## 3.7.0

What Oli offers you:

- **Don't suggest this.** A right-click on a song, an album or a name leaves it out of Home, mixes, DJs, journeys and the endless queue. It stays in your
  library, in searches and in playlists, and *Shuffle everything* still plays it. Settings > Library lists what you left out and brings it back. With a
  profile it counts on all your devices.
- **Songs you skip** now also come up less in *Your mix for today*, *Not played for a long time* and *Never played*.
- **Listen without counting,** for guests or for a night: what plays is not in your counts, your history, your mixes or ListenBrainz. A mark on the
  player shows that it is on. It ends when you click the mark or close Oli.

Make it yours:

- **Pin to Home.** Playlists, saved searches, albums and people get a row on Home, each with a button to play it. *Look of this panel* moves, hides and
  takes off the rows.
- **Your look is in your copies.** Export and the automatic copy now hold the skin, the colours, the player bar, the panels, Home and the keys. When you
  bring a copy back, Oli asks whether you want its look too.
- **Each profile has its own look** on each device. Until you change something, it is the look the device had.

## 3.6.0

Play and practise:

- **Practise a song.** Press R: set where a part starts and ends, and it comes again until you stop it, at 50% to 125% of the speed and at the same
  pitch. With timed lyrics a part can be a line, or several. Parts are saved with the song, with a name and their speed. It works in
  *Sing along* and on a phone too.
- **Your mix for today,** on Home: about 30 songs out of those you like, those you have not heard for long, and new ones by the same people. Each says why
  it is there. It stays the same all day, on all devices of a profile, and can be saved as a playlist.

Finding:

- **Duets.** When you pick several singers, a button in the heading of the filter asks for the songs that have all of them. It works for composers,
  lyricists, actors, directors and genres too.
- **The people of the song that plays** have a dot in the filter.
- **With a finger,** each name gets a button to pick it as well, once something is picked.

Sound:

- **Old recordings.** Three presets for songs from before 1980, from the eighties and from the nineties, which have less bass, or a sharper middle, than
  newer ones. Oli can choose by the year of each song, on top of your own preset. That is off until you turn it on.
- **The note wheel,** a seventh live view: the twelve notes in a circle, how much each was heard, and the key that the song seems to be in. Click a note
  to make it Sa, and the wheel names the swaras. Oli keeps the Sa of each song.

Make it yours:

- **Compact Disc,** a skin after the players of the nineties, with the disc and its laser in large and in the mini player.
- **A skin by the age of the song:** the radio before 1970, then the record, the cassette, the Compact Disc, and Glass from 2000. It is off until you turn
  it on.
- **Moving pictures behind the words** in *Sing along*.

## 3.5.0

Finding:

- **Nearly right is enough.** When nothing has all of your words, Oli shows what is spelled almost like them ("munbey vaa"), or what has the others,
  and says so in the heading. Words such as "songs", "from" and "movie" no longer stand in the way.
- **Initials find people:** "spb", "gvp" or "msv".
- **Names spelled in two ways** can be one. The check-up lists pairs such as Vani Jairam and Vani Jayaram, and you say which are the same person.
  Your files stay as they are.
- **One cover for all versions of an album,** the best one, with the number of versions on it. A right-click chooses another. Songs can have one line
  for all their versions too. The look of each panel has the choice.
- **Typing is quicker.** The songs and the albums follow at once, and the rest of the page a moment later.

Lyrics:

- **A song without lyrics** shows the story of its film, or offers the words of another version of the song.
- **Lyrics from LRCLIB,** a free collection. Many come with the time of each line. It is off until you turn it on, because LRCLIB then sees which songs
  are looked for.
- **Looking for words that are sung** happens at the server, so a phone no longer loads all lyrics for it.

Sound:

- **Which speaker.** Oli can play through another one than the rest of the computer, and each can keep its own equaliser.
- **Evened out twice:** when a preset for your headphones and the filters for them do the same work, the equaliser says so and offers to put it right.
- **Sound cut off early.** The check-up can find FLAC files that end near 16 kHz, most of which were made from an MP3. Measuring takes a few seconds for
  each song, together with *Calm or lively*, and only when you start it.

Everywhere:

- **Simple,** in Settings > Look: fewer buttons, with words on them.
- **Large screens:** Oli offers larger text, rows and covers once, and Home fills its right side with films of the same week.
- **Low windows,** and pages that are enlarged a lot, keep room for the songs.
- **The keyboard** needs one press of Tab for a list, not one for each row, and screen readers hear the songs as a table.
- **Narrow albums:** the size of the covers moves into the menu of the panel when there is no room for the slider.
- **When the server is away,** Oli opens at once with the songs on this device and says when the server is back. A server that does not answer no
  longer keeps the page empty.
- ***Shuffle* over the whole library** leaves out karaoke, themes and very short songs, as *Shuffle everything* does.
- **Jump back in** shows each film once.

## 3.4.0

The equaliser:

- **Find your headphones by name.** AutoEq has filters for thousands of them. The list comes from GitHub when you type and is searched in Oli, so
  GitHub sees only which ones you choose.
- **Headphones and taste are apart.** A preset that was made for your headphones can move to *For headphones*, and any other preset then works on
  top of it.
- **A line shows what you hear:** all bands and the filters for headphones together. The sliders are filled from 0 dB.
- **No more distortion from a boost.** Neighbouring bands add up, and Oli turned the sound down only by the highest slider. Presets with a strong
  boost are therefore quieter than before.
- **A fair comparison.** Turned off, the song stays about as loud as it was until the next one. *On* and *Off* now count for the filters for
  headphones too.
- **A changed preset keeps its name,** as in *Rock, changed*, with *Undo*, and with *Save* if it is yours.
- **More room:** the number of bands, *Import* and *Delete* are in the menu with the three dots, also on a phone.

Filter:

- **A double click on a name** filters and plays. The other filters still count.
- **The cross takes the filter off.** *Remove a list* is in the menu of the panel. The heading says what is picked.
- **By keyboard:** the arrows move, Space picks, and Enter filters and plays.
- **Several names:** Shift+click picks a range, and the menu of a name has *Also …*.

And:

- **The log of the server** has the date, says which device connects, and gathers many wrong addresses in one line. A phone that leaves the Wi-Fi
  no longer fills it with an error.
- **What the heading of a panel says** comes up above it, and no longer covers the buttons below.

## 3.3.0

Finding and listening:

- **Say what you want** in the search box: *ilaiyaraaja 80s unplayed*. Decades, languages, *5 stars*, *favourites*, *played*, *unplayed*, and *calm*
  or *lively* once the songs are measured, work as filters. Each shows above the songs, and a click takes it out. Ctrl+K reads them too.
- **Two new filters:** favourites, and played or not.
- **Cards for names.** Rest on a person or an album in Details or on the player bar, and a card tells what you have of them. A photo and a few words
  from Wikipedia can come along. That is off until you turn it on, because Wikipedia then sees the names.
- **The voices of a duet** have a colour each in *Sing along*, when the lyrics say who sings. Pick your part, and the lines of the other are dimmed.
- ***Shuffle everything* leaves out** dialogues, karaoke, themes, instrumentals and songs under 100 seconds, as the mixes already did.

Downloads:

- **Keep on this device.** The download of a playlist or an album follows it: new songs come, and songs that left the playlist go. What you
  downloaded by hand stays. Settings has the room it may take, 5 GB at first.
- **A download that was cut short** keeps the songs that it had. Those that earlier versions lost sight of come back.

Details:

- **The songs of the album stay in one place** when you click on one of them, so a double click plays the song that you meant.
- **A song that you picked stays** while others play, with a button *Back to what plays*.
- **Versions of a song** show their source, quality, loudness and length side by side. When one plays, another can take over at the same moment.

And:

- ***Restart* is where you looked for a new version,** in Settings > App and now also in About. Settings can turn off that Oli looks by itself.
- **One rule for the mouse pointer:** a hand on what can be clicked like a button, and an arrow on rows and text.

## 3.2.2

- **A server that can't be reached keeps nobody waiting.** Away from home, Oli stayed empty for minutes while it waited for the server of last
  time, also without *Change library…* in Settings. Now the first screen is there after a moment and says what Oli is connecting to. What you open
  meanwhile stays, and after 15 seconds without an answer Oli says so.
- **The title of the window** of an installed Oli has its name once: *Oli - Song*, and no longer *Oli - Song – Oli*.
- **Long durations** are in weeks, days and hours: a library of 1,007 hours says *5 w 6 d 23 h*.

## 3.2.1

- **The buttons of the live view work in full screen** in an installed Oli whose top row is in the title bar. The window took the clicks for
  itself, as if somebody wanted to move it. The button that enlarges a panel is not there in full screen, where it had nothing to do.
- **Long names on Home** no longer run into the album beside them in a wide window.

## 3.2.0

A server for everyone at home:

- **Profiles.** With `--profiles`, the server asks who is listening. Each listener has favourites, ratings, playlists and plays of their own, the same
  on all their devices, with a PIN if they like. What this browser had before can come along.
- **Shared playlists.** Private at first. The one who made it chooses who sees it, and whether they may change it.
- **A remote.** Another device with your profile shows what plays, controls it, and takes the queue over.
- **An owner.** Looking for new songs now needs the code that the server prints when it starts. The plays from before Oli (`heard.json`) go to the
  owner only.
- **New songs show up by themselves:** `--rescan MINUTES` looks for them, and open pages offer to show them.
- **Quieter:** only some songs are transcoded at once, and two listeners of one song share the work.
- **A start script for Windows:** `lan-server.cmd` does what `lan-server.sh` does on Linux and macOS. A double-click is enough.

For the eyes:

- **Five skins:** Record, Cinema, Lamps, Signboard and Palm leaf.
- **What plays, in large** (G): the object of the skin on the whole screen. Radio has one now too. They are also in the mini player.
- **Home in two columns** in a wide window, with *Your week*.
- **More views of the sound** in the live view: history only, curve only, waterfall, mountains and piano. With nine ready-made looks, looks of your
  own, and new settings for contrast, balance, lowest frequency, the size of the curve, lines and grid.
  A bar with the frequencies parts the left side from the right.
- **Both sides on a phone.** In a narrow place, the live view showed the left side only.
- **A clearer live view:** the glow no longer washes out what is bright, the bass is drawn finely, the loudest tones have their names, and the levels
  settle at once when the music begins.

For the ears:

- **Levelling without tags.** Songs without ReplayGain are measured, and levelled from then on.
- **Filters for headphones** in the equaliser, from AutoEq or your own.
- **Joining without a gap** also for MP3, AAC and Opus.

And:

- **The history has no limit any more.** It was cut after 20,000 plays. It moves to the browser's database by itself.
- **Import of `.m3u8` playlists.** The ones that Oli writes no longer hold the token of the server.
- **A check-up of the library:** songs that are there twice, and covers, years and names that are missing.
- **ListenBrainz,** off until you give it your token.
- The button that opens the folder of last time again was missing when the window for folders and servers was opened right after that folder.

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
