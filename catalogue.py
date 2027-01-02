"""The library as the server knows it: songs, albums and people from library.js and info.js, and the songs that have some words.

The page does the same by itself (page/1-core.js and page/4a-alike.js). Both must find the same songs, and tests/test_catalogue.py
compares the two. What only comes close (page/4c-closest.js) is left to the page."""
import functools
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

import info
import sung

TOP = "Top folder"  # the language of songs that are in no folder
_LONE = re.compile(r"(?<![^ ])([^\W\d_]) (?=[^\W\d_](?: |$))")
_BEGINS = re.compile("[a-z]")
_sound = functools.lru_cache(200_000)(sung.sound_of)


@dataclass(eq=False)
class Album:
    path: str
    title: str
    year: int | None
    by: list
    label: str
    quality: str
    songs: list = field(default_factory=list, repr=False)
    film: dict | None = field(default=None, repr=False)
    bare: str = field(default="", repr=False)  # the same for all discs of it


@dataclass(eq=False)
class Song:
    id: str
    title: str
    singers: list
    composers: list
    lyricists: list
    genres: list
    seconds: int
    added: int
    has_lyrics: bool
    album: Album
    language: str
    film: dict | None = field(default=None, repr=False)
    film_sure: bool = False
    words: str = field(default="", repr=False)  # what it is found by, with a space in front of every word
    sounds: str = field(default="", repr=False)
    version: str = field(default="", repr=False)  # the same for all versions of it (versionKey in page/4a-alike.js)


@dataclass(eq=False)
class Person:
    key: str
    name: str = ""
    composed: list = field(default_factory=list)
    sung: list = field(default_factory=list)
    written: list = field(default_factory=list)
    directed: list = field(default_factory=list)
    acted: list = field(default_factory=list)


@functools.lru_cache(100_000)
def _key(name):
    return sung.fold(name) or name


def person_key(name, joined):
    """"S.P." and "S. P." are the same person, and those that were joined in the page are too."""
    key = _key(name)
    return joined.get(key, key)


def joined_names(records):
    """{key: the key it belongs to} from what was said about names in the page (readNames in page/4d-names.js)."""
    out = {}
    for key, said in records.items():
        to = said.get("to") if isinstance(said, dict) else None
        if not to:
            continue
        for _ in range(9):
            further = records.get(to)
            if to == key or not isinstance(further, dict) or not further.get("to"):
                break
            to = further["to"]
        if to != key:
            out[key] = to
    return out


def _index(parts):
    """"A. R. Rahman" is found as "a r rahman" and as "ar rahman"."""
    plain = sung.fold(" ".join(p for p in parts if p))
    joined = _LONE.sub(r"\1", plain)
    return " " + (plain if joined == plain else f"{plain} {joined}")


def _initials(names):
    """SPB. Two spaces go before each, so that they are not taken for words that sound like something."""
    out = []
    for name in dict.fromkeys(names):
        words = sung.fold(name).split(" ")
        if 2 < len(words) < 7 and all(_BEGINS.match(w) for w in words):
            out.append("  " + "".join(w[0] for w in words))
    return "".join(out)


def _sounds(words):
    return "".join(" " + _sound(w) for w in re.sub(r" {2}\S+", "", words).split(" ") if w)


@functools.lru_cache(100_000)
def _words(name):
    words = _index([name]) + _initials([name])
    return words + _index([sung.latin(name)]) if sung.TAMIL.search(name) else words


def _bare(title):
    """The sound of a title without what is in brackets"""
    return _sounds(sung.fold(re.sub(r"[(\[].*?[)\]]", " ", title))) or _sounds(sung.fold(title))


def _year(text):
    found = re.match(r"\d{4}", str(text or ""))
    return int(found[0]) if found else None


def _language(path):
    top, _, rest = path.partition("/")
    return (rest.partition("/")[0] or top if top == "Other" else top) or TOP


class Catalogue:
    """Read when somebody first asks, and again when the files have changed."""

    def __init__(self, folder):
        self.files = Path(folder) / "library.js", Path(folder) / "info.js"
        self.lock, self.key = threading.Lock(), None
        self.data = [], [], {}  # albums, songs, {id: song}
        self.folk = None, None, {}

    def _times(self):
        out = []
        for file in self.files:
            try:
                st = file.stat()
                out.append((st.st_mtime_ns, st.st_size))
            except OSError:
                out.append(None)
        return tuple(out)

    def _now(self):
        with self.lock:
            key = self._times()
            if key != self.key and key[0]:
                library = info.last(self.files[0])
                if isinstance(library.get("albums"), list):  # else it is being written, and the one before still counts
                    self.data, self.key = self._read(library["albums"], info.last(self.files[1])), key
            return self.data

    @staticmethod
    def _read(found, about):
        films, film_of = about.get("films") or {}, about.get("songs") or {}
        film_words = {}
        for key, f in films.items():
            names = [*f.get("d", ()), *f.get("k", ())]
            film_words[key] = _index([f.get("t"), *names]) + _initials(names)
        albums, songs, by_id = [], [], {}
        for a in found:
            path, title, year = a.get("p", ""), a.get("t", ""), a.get("y", "")
            album = Album(path, title, _year(year), a.get("by", []), a.get("o", ""), a.get("q", ""), bare=_bare(title))
            hidden, language = path.startswith("_"), _language(path)
            for s in a.get("s", ()):
                singers, composers, lyricists = s.get("a", []), s.get("c", []), s.get("l", [])
                film, *unsure = film_of.get(s["i"]) or [None]
                names = [*singers, *composers, *lyricists]
                song = Song(s["i"], s.get("t", ""), singers, composers, lyricists, s.get("g", []), s.get("d", 0), s.get("m", 0), bool(s.get("ly")), album, language,
                            films.get(film), film in films and not (unsure and unsure[0]))
                song.words = _index([song.title, title, year, *names]) + _initials(names) + film_words.get(film, "")
                if tamil := [sung.latin(x) for x in (title, song.title, *singers) if sung.TAMIL.search(x)]:
                    song.words += _index(tamil)
                song.sounds, song.version = _sounds(song.words), f"{_bare(song.title)}|{album.bare}"
                album.songs.append(song)
                album.film = album.film or song.film
                if s["i"] not in by_id or by_id[s["i"]].album.path.startswith("_") and not hidden:
                    by_id[s["i"]] = song
            if not hidden:
                albums.append(album)
                songs.extend(album.songs)
        return albums, songs, by_id

    def albums(self):
        return self._now()[0]

    def songs(self):
        """Without those in folders that start with _, which the page hides too."""
        return self._now()[1]

    def by_id(self):
        return self._now()[2]

    def search(self, words, things=None, text=lambda s: (s.words, s.sounds)):
        """Songs with words that begin so, and then those with words that sound so. Or other things, of which `text` gives both."""
        want = sung.fold(sung.latin(words) if sung.TAMIL.search(words) else words).split()
        if not want:
            return []
        keys = [_sound(w) for w in want]
        # short words would sound like too many others, so they have to be spelled right
        plain, heard = [" " + w for w in want], [(len(k) > 2, " " + (k if len(k) > 2 else w)) for w, k in zip(want, keys)]
        exact, alike, rest = [], [], []
        for x in self.songs() if things is None else things:
            words, sounds = text(x)
            if all(w in words for w in plain):
                exact.append(x)
            elif all(w in (sounds if by_sound else words) for by_sound, w in heard):
                alike.append(x)
            elif all(w in words for w in want):
                rest.append(x)
        return exact + alike or rest  # in the middle of a word only when there is nothing else

    def named(self, name, things, name_of):
        """Those whose name has these words, as in search"""
        def text(x):
            words = _words(name_of(x))
            return words, _sounds(words)
        return self.search(name, things, text)

    def people(self, joined):
        """{key: Person}. Each has the spelling that is used most."""
        songs = self.songs()
        with self.lock:
            if self.folk[0] is songs and self.folk[1] == joined:
                return self.folk[2]
        people, spelled = {}, {}
        for s in songs:
            film = s.film or {}
            for role, names in (("composed", s.composers), ("sung", s.singers), ("written", s.lyricists), ("directed", film.get("d", ())), ("acted", film.get("k", ()))):
                for name in names:
                    key = person_key(name, joined)
                    theirs = getattr(people.setdefault(key, Person(key)), role)
                    if not theirs or theirs[-1] is not s:
                        theirs.append(s)
                    counts = spelled.setdefault(key, {})
                    counts[name] = counts.get(name, 0) + 1
        for key, person in people.items():
            person.name = max(spelled[key], key=spelled[key].get)
        with self.lock:
            self.folk = songs, dict(joined), people
        return people
