"""What the build adds beside the songs: your equaliser presets, and film details and lyrics from a catalogue."""
import contextlib
import json
import math
import re
import sqlite3
from datetime import date
from pathlib import Path

from scan import write

LOUDEST = 15  # dB, either way
SURE, SURE_LYRICS = .8, .9
SCRIPTS = {"tamil": "taml", "tam": "taml", "ta": "taml"}  # of lyrics, by the language tag of the song
CAST, NOTES = 10, 600  # people, letters
WORKING = re.compile(r"\s*(https?://|\S*\s*Phase \d+ )", re.I)  # notes on how the catalogue was made, not about the film


def presets(file):
    """({name: a level in dB for each of 10 or 15 bands}, what can't be used) from a file such as {"Mine": [3, 2.5, ...]}."""
    file, good, bad = Path(file), {}, []
    try:
        found = json.loads(file.read_text("utf-8-sig"))
        if not isinstance(found, dict):
            raise ValueError
    except (OSError, ValueError):
        return {}, [file.name]
    for name, levels in found.items():
        if isinstance(levels, list) and len(levels) in (10, 15, 18) and all(type(v) in (int, float) and math.isfinite(v) for v in levels):
            good[name] = [max(-LOUDEST, min(LOUDEST, v)) for v in levels]
        else:
            bad.append(name)
    return good, bad


def keep_presets(file, levels):
    """Write them with one line for each, to be read and changed by people."""
    lines = (f"  {json.dumps(name, ensure_ascii=False)}: {json.dumps(bands)}" for name, bands in levels.items())
    write(file, "{\n" + ",\n".join(lines) + "\n}\n")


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
        told = _told(c)
        dated = any(column[1] == "release_date" for column in c.execute("PRAGMA table_info(film)"))
        for album, film, title, year, notes, day in c.execute(
                f"SELECT a.id, a.film_id, coalesce(f.title, a.title), coalesce(f.year, a.year), a.notes, {'f.release_date' if dated else 'NULL'} "
                "FROM album a LEFT JOIN film f ON f.id = a.film_id"):
            about = {"d": credits.get((film, "director")), "k": credits.get((film, "actor"), [])[:CAST],
                     "p": credits.get((film, "producer")), "n": "" if WORKING.match(notes or "") else _cut((notes or "").strip()),
                     "r": _day(day, year), "w": int(album in told)}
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


def _told(c):
    """The albums with the text of an article."""
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name = 'album_section'").fetchone():
        return set()
    return {a for a, in c.execute("SELECT DISTINCT album_id FROM album_section WHERE trim(clean_text) <> ''")}


def stories(db, films):
    """{key: [title of the article, [[level, heading or "", text], ...]]} for the films that have one."""
    out, wanted = {}, {int(k) for k, f in films.items() if f.get("w")}
    if not wanted:
        return out
    with connect(db) as c:
        for album, title, level, heading, text in c.execute("SELECT album_id, wiki_title, level, heading, clean_text FROM album_section ORDER BY album_id, ord"):
            if album not in wanted:
                continue
            text = re.sub(r"\s*\([\s;,]*\)", "", (text or "").strip())  # what is left of a name in Tamil letters
            story = out.setdefault(str(album), [title or films[str(album)]["t"], []])
            if text:
                story[1].append([level, "" if heading == "(lead)" else heading, text])
    return out


def extra_lyrics(db, languages):
    """{id: text} for the songs in `languages`, {id: language tag}, that the catalogue is sure about.

    In the script of that language, and in Latin letters if the tag is missing or says something else. In the other script if there is only that one.
    """
    best = {}
    with connect(db) as c:
        rows = c.execute("SELECT f.audio_md5, l.script, l.body, l.confidence FROM tagged_file f JOIN lyric l ON l.track_id = f.track_id "
                         "WHERE f.confidence >= ? AND l.confidence >= ? AND trim(l.body) <> '' AND f.audio_md5 <> '' "
                         "ORDER BY l.id", (SURE_LYRICS, SURE_LYRICS))
        for md5, written, body, sure in rows:
            i = md5[:16]
            if i in languages:
                rank = written == SCRIPTS.get(languages[i].casefold(), "latn"), sure
                if i not in best or rank > best[i][0]:
                    best[i] = rank, body
    return {i: body for i, (_, body) in best.items()}


def _day(text, year):
    """An exact release date that fits the year of the film, or None."""
    try:
        return text if text and len(text) == 10 and date.fromisoformat(text).year == (year or date.fromisoformat(text).year) else None
    except ValueError:
        return None


def _cut(text):
    return text if len(text) <= NOTES else text[:NOTES + 1].rpartition(" ")[0].rstrip() + "…"


def script(value):
    """JSON that can stand in a script."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text.replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def handed(name, value):
    """A script that gives the page `value`, as text for JSON.parse. Browsers read that much faster than the same thing as a script."""
    text = script(value).replace("\\", "\\\\").replace("'", "\\'")
    return f"window.{name}=JSON.parse('{text}');\n"


def last(file):
    """The data of the last build, for what can't be read this time. In either form: as a script, or as `handed` writes it."""
    try:
        text = Path(file).read_text("utf-8")
        text = text[text.index("=") + 1:].rstrip(";\n")
        if text.startswith("JSON.parse('"):
            text = re.sub(r"\\(.)", r"\1", text[len("JSON.parse('"):-len("')")])
        found = json.loads(text)
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}
