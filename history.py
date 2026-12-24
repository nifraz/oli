"""Songs you played before Oli, from a file of your own: _Player/heard.json. It is only read."""
import json
import re
import time
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path, PureWindowsPath

OLDEST = 946684800  # the year 2000
NOT_PLAIN = re.compile("[^A-Za-z0-9]+")
BRACKETS = re.compile(r"[(\[].*?[)\]]")
ALIKE = ("zh", "l"), ("th", "t"), ("dh", "d"), ("sh", "s"), ("ck", "k"), ("w", "v")


def read(file):
    """[(seconds since 1970, singers, title, path)], sorted by time. ValueError when the file is damaged."""
    file = Path(file)
    if not file.exists():
        return []
    try:
        plays = [(int(at), str(who), str(title), str(path)) for at, who, title, path in json.loads(file.read_text("utf-8"))["plays"]]
    except (ValueError, KeyError, TypeError) as e:
        raise ValueError(f"heard.json is damaged ({e})") from None
    return sorted(p for p in plays if OLDEST <= p[0] <= time.time() + 86400)  # a clock may have been wrong once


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
