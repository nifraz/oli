"""When songs were last played in MusicBee.

Its log has each file once, with the latest play, so it forgets the one before. What was ever read is kept in a file of
our own. MusicBee's file is only read.
"""
import json
import os
import re
import struct
import time
import unicodedata
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path, PureWindowsPath

from scan import write

ORIGIN = datetime(1, 1, 1)
UNIX = 62135596800  # seconds from the year 1 to 1970
OLDEST = 946684800  # the year 2000
NOT_PLAIN = re.compile("[^A-Za-z0-9]+")
BRACKETS = re.compile(r"[(\[].*?[)\]]")
ALIKE = ("zh", "l"), ("th", "t"), ("dh", "d"), ("sh", "s"), ("ck", "k"), ("w", "v")


def find_log():
    """MusicBee's log on this computer, from its installer or from the Microsoft Store, or None."""
    places = []
    if os.environ.get("APPDATA"):
        places.append(Path(os.environ["APPDATA"]) / "MusicBee")
    if os.environ.get("LOCALAPPDATA"):
        places += Path(os.environ["LOCALAPPDATA"], "Packages").glob("*MusicBee*/LocalCache/Roaming/MusicBee")
    return next((p / "ActivityLog.dat" for p in places if (p / "ActivityLog.dat").is_file()), None)


LOG = find_log


def read_log(file):
    """[(seconds since 1970, singers, title, path)]. ValueError when any part of it is not as expected."""
    data, at, plays = Path(file).read_bytes(), 4, []

    def word():
        nonlocal at
        size = shift = 0
        while True:
            byte = data[at]
            at += 1
            size |= (byte & 127) << shift
            shift += 7
            if byte < 128:
                break
        if at + size > len(data):
            raise ValueError("it ends too early")
        at += size
        return data[at - size:at].decode("utf-8")

    if data[:4] != b"\1\0\0\0":
        raise ValueError("its format is not known")
    try:
        while data[at]:
            if data[at] not in (2, 32):
                raise ValueError("its format is not known")
            when = _seconds(struct.unpack_from("<Q", data, at + 1)[0])
            at += 9
            plays.append((when, word(), word(), word().partition("\0")[0]))  # songs of a CD image have a number behind the path
    except (IndexError, struct.error):
        raise ValueError("it ends too early") from None
    if at != len(data) - 1:
        raise ValueError("there is more after its end")
    good = [p for p in plays if OLDEST <= p[0] <= time.time() + 86400]  # a clock may have been wrong once
    if plays and not good:
        raise ValueError("its times can't be right")
    return good


def _seconds(value):
    """From .NET: two bits for the kind of time, then ticks of 100 ns since the year 1."""
    kind, seconds = value >> 62, (value & (1 << 62) - 1) // 10_000_000
    if kind:
        return seconds - UNIX
    try:
        return int((ORIGIN + timedelta(seconds=seconds)).timestamp())
    except (OverflowError, OSError, ValueError):  # beyond what a computer can say
        return 0


def keep(file, plays):
    """All plays ever read, sorted by time. The file changes only when there is a new one."""
    file, had = Path(file), []
    if file.exists():
        try:
            had = [(int(at), str(who), str(title), str(path)) for at, who, title, path in json.loads(file.read_text("utf-8"))["plays"]]
        except (ValueError, KeyError, TypeError):
            os.replace(file, file.with_name(f"{file.stem}-damaged.json"))
    known = {(p[0], p[2]) for p in had}  # a file may have been moved since
    new = [p for p in plays if (p[0], p[2]) not in known]
    if new:
        had = sorted(had + new)
        write(file, json.dumps({"v": 1, "plays": had}, ensure_ascii=False, separators=(",", ":")))
    return had


def match(plays, albums, root):
    """({song ID: times}, plays without a song). By file, by title and film, or by title and singer."""
    files, titles, songs, lost = {}, {}, {}, []
    top = str(root).replace("\\", "/").rstrip("/").lower() + "/"
    for album in sorted(albums, key=lambda a: a.get("p", "")):  # songs loose in the top folder have none
        folder = album.get("p", "")
        for song in album["s"]:
            files.setdefault(f"{folder}/{song['f']}".lstrip("/").lower(), song["i"])
            if not folder.startswith("_"):
                titles.setdefault(loose(song.get("t", "")), []).append(
                    (song["i"], loose(album.get("t", "")), {_plain(a) for a in song.get("a", ())}, _plain(song.get("t", "")), song.get("t", "")))
    for play in sorted(plays):
        at, who, title, path = play
        place = path.replace("\\", "/").lower()
        song = files.get(place[len(top):]) if place.startswith(top) else None
        if not song:
            film, singers = _film(path), {_plain(w) for w in who.split(";")} - {""}
            alike = titles.get(loose(title), []) if loose(title) != "=" else []
            of_film = [s for s in alike if film and s[1] == film]
            by_singer = [s for s in alike if s[2] & singers and _similar(s[4], title)]
            best = [s for s in of_film if s in by_singer] or of_film or by_singer
            song = next((s[0] for s in best if s[3] == _plain(title)), best[0][0] if best else None)  # such as "(Reprise)"
        if song:
            songs.setdefault(song, []).append(at)
        else:
            lost.append(play)
    return songs, lost


def _film(path):
    """The name of the film, from a folder such as "057. Aaytha Ezhuthu (2004) - Sony"."""
    folder = re.sub(r"^\s*\d+\.\s*", "", PureWindowsPath(path).parent.name).split(" - ")[0]
    return loose(folder).removeprefix("=") and loose(folder)


def _similar(one, other):
    """Whether two titles with the same loose form look alike. "Appadipodu" and "Paadu Paadu" have the same consonants."""
    one, other = (_plain(BRACKETS.sub("", t)) for t in (one, other))
    return SequenceMatcher(None, one, other, False).ratio() >= .7


def name(who, title):
    """The same for one song played again, to count songs that are not in the library."""
    return loose(title), _plain(who)


@lru_cache(None)
def _plain(text):
    """Lower case, no accents, only letters and digits. Tamil vowel signs are marks too, so only Latin accents go."""
    if text.isascii():
        return NOT_PLAIN.sub("", text).lower()
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", text))
    return "".join(c for c in unicodedata.normalize("NFC", text).lower() if unicodedata.category(c)[0] in "LMN")


@lru_cache(None)
def loose(text):
    """The same for spellings such as "Aaytha" and "Aayutha": without vowels, doubled letters and an h."""
    plain = _plain(BRACKETS.sub("", text))
    short = re.sub("[aeiou]", "", plain)
    for a, b in ALIKE:
        short = short.replace(a, b)
    short = re.sub(r"(\D)\1+", r"\1", short)
    return short if len(short) >= 3 else "=" + plain  # too little left to compare loosely
