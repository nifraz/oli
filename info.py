"""What the build adds beside the songs: equaliser presets from MusicBee, and film details and lyrics from a catalogue."""
import contextlib
import json
import os
import sqlite3
from datetime import date
from pathlib import Path

LOUDEST = 15  # dB, either way
SURE, SURE_LYRICS = .8, .9
CAST, NOTES = 10, 600  # people, letters


def PRESETS():
    """MusicBee's folder of presets on this computer, from its installer or from the Microsoft Store, or None."""
    places = []
    if os.environ.get("APPDATA"):
        places.append(Path(os.environ["APPDATA"]) / "MusicBee" / "Equaliser")
    if os.environ.get("LOCALAPPDATA"):
        places += Path(os.environ["LOCALAPPDATA"], "Packages").glob("*MusicBee*/LocalCache/Roaming/MusicBee/Equaliser")
    return next((p for p in places if p.is_dir()), None)


def presets(folder):
    """({name: a level in dB for each band}, names of the files that can't be used) from the .sde files in a folder."""
    good, bad = {}, []
    for file in sorted(Path(folder).glob("*.sde")):
        try:
            pairs = (line.split("=", 1) for line in file.read_text("utf-8-sig").splitlines() if "=" in line)
            values = {name.strip(): value.strip() for name, value in pairs}
            bands = int(values["Bands"])
            if bands not in (10, 15):
                raise ValueError(bands)
            levels = [float(values[f"Left{n}"]) for n in range(1, bands + 1)]
            good[file.stem] = [max(-LOUDEST, min(LOUDEST, level)) for level in levels]
        except (OSError, ValueError, KeyError):
            bad.append(file.stem)
    return good, bad


def connect(db):
    """Open the catalogue for reading only.

    Reading a database in WAL mode makes two files beside it, unless it is opened as one that can't change.
    That is right while there is no log with newer data in it.
    """
    db = Path(db).resolve()
    with db.open("rb") as f:
        logs = f.read(20)[18:19] == b"\2"
    log = Path(f"{db}-wal")
    fixed = logs and not (log.exists() and log.stat().st_size)
    return contextlib.closing(sqlite3.connect(db.as_uri() + "?mode=ro" + ("&immutable=1" if fixed else ""), uri=True, timeout=1))


def films(db, ids):
    """{"songs": {id: [key, 1 if unsure]}, "films": {key: title, year, release date, directors, cast, producers and notes}}"""
    credits, albums, songs, found = {}, {}, {}, {}
    with connect(db) as c:
        for film, role, name in c.execute("SELECT c.film_id, c.role, p.display_name FROM film_credit c JOIN person p ON p.id = c.person_id "
                                          "WHERE c.role IN ('director', 'actor', 'producer') ORDER BY c.film_id, c.ord"):
            names = credits.setdefault((film, role), [])
            if name and name not in names:
                names.append(name)
        dated = any(column[1] == "release_date" for column in c.execute("PRAGMA table_info(film)"))
        for album, film, title, year, notes, day in c.execute(
                f"SELECT a.id, a.film_id, coalesce(f.title, a.title), coalesce(f.year, a.year), a.notes, {'f.release_date' if dated else 'NULL'} "
                "FROM album a LEFT JOIN film f ON f.id = a.film_id"):
            about = {"d": credits.get((film, "director")), "k": credits.get((film, "actor"), [])[:CAST],
                     "p": credits.get((film, "producer")), "n": _cut((notes or "").strip()), "r": _day(day, year)}
            about = {k: v for k, v in about.items() if v}
            if about:
                albums[album] = {"t": title, "y": year, **about}
        for md5, album, sure in c.execute("SELECT f.audio_md5, coalesce(t.album_id, f.album_id), f.confidence "
                                          "FROM tagged_file f LEFT JOIN track t ON t.id = f.track_id"):
            song = (md5 or "")[:16]
            if song in ids and album in albums:
                songs[song] = [str(album)] if (sure or 0) >= SURE else [str(album), 1]
                found[str(album)] = albums[album]
    return {"songs": songs, "films": found}


def extra_lyrics(db, ids):
    """{id: text} for the songs in `ids` that the catalogue is sure about. Latin letters win over Tamil ones on a tie."""
    with connect(db) as c:
        rows = c.execute("SELECT f.audio_md5, l.body FROM tagged_file f JOIN lyric l ON l.track_id = f.track_id "
                         "WHERE f.confidence >= ? AND l.confidence >= ? AND trim(l.body) <> '' AND f.audio_md5 <> '' "
                         "ORDER BY l.confidence, l.script = 'latn', l.id DESC", (SURE_LYRICS, SURE_LYRICS))
        return {md5[:16]: body for md5, body in rows if md5[:16] in ids}


def _day(text, year):
    """An exact release date that fits the year of the film, or None."""
    try:
        return text if text and len(text) == 10 and date.fromisoformat(text).year == (year or date.fromisoformat(text).year) else None
    except ValueError:
        return None


def _cut(text):
    return text if len(text) <= NOTES else text[:NOTES + 1].rpartition(" ")[0].rstrip() + "…"


def last(file):
    """The data of the last build, for what can't be read this time."""
    try:
        text = Path(file).read_text("utf-8")
        found = json.loads(text[text.index("=") + 1:].rstrip(";\n"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}
