"""Build the browser player: read the library's tags and write Player.html and its data.

    python build_player.py ["D:\\Music"] [--accept-removals]

Music files are only ever opened for reading.
"""
import argparse
import json
import sqlite3
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import desktop
import history
import info
from covers import lights, sheets
from scan import ScanStopped, scan, write

VERSION = "3.9.0"  # of Oli: the page, the programs and version.json say this one. What is new in it is in CHANGELOG.md
HERE = Path(__file__).resolve().parent
PACK = HERE / "presets" / "eq-presets.json"  # the equaliser presets that come with Oli
OLD = HERE / "old" / "template.html"  # an earlier page. While it is there, it stays Player.html


def build(root, accept_removals=False, progress=print, preview=False):
    """With `preview`, the page goes beside the present one instead of in its place."""
    root = Path(root)
    out = root / "_Player"
    if root.is_dir():
        out.mkdir(exist_ok=True)
    records = scan(root, out / "cache.json", accept_removals, progress, _known(out / "library.js"))

    folders = {}
    for record in records:
        folders.setdefault(record["path"].rpartition("/")[0], []).append(record)
    lyrics = {r["id"]: r["lyrics"] for r in records if r["lyrics"]}
    db = root / "db" / "tamil-music.db"
    films, extra, trouble = _catalogue(db, out, {r["id"]: r["language"] for r in records}, lyrics)
    albums = [_album(folder, songs, extra) for folder, songs in folders.items()]

    bad_covers = _small_covers(root, albums, out)
    library = {"v": 1, "built": datetime.now().isoformat(timespec="seconds"), "albums": albums}
    write(out / "lyrics.js", f"window.LYRICS={info.script({**extra, **lyrics})};\n")
    if not trouble:  # else the stories of the last build stay
        _stories(db, films, out / "story.js")
    heard, lost, heard_trouble = _heard(out / "heard.json", albums, root)
    about, bad_presets = _about(out / "info.js", films, heard)
    write(out / "info.js", info.handed("INFO", about))
    write(out / "library.js", info.handed("LIBRARY", library))
    if OLD.exists() and not preview:
        write(root / "Player.html", OLD.read_text("utf-8"))
    write(root / _page_name(preview), page_text())
    return {"songs": len(records), "albums": len(albums), "no_cover": sum("c" not in a for a in albums),
            "bad_covers": bad_covers, "bad_presets": bad_presets,
            "films": len(films.get("songs", ())), "extra_lyrics": len(extra), "catalogue": trouble,
            "heard": len(heard.get("heard", ())), "lost": lost, "heard_trouble": heard_trouble,
            "unreadable": [r["path"] for r in records if not r["ok"]]}


def _page_name(preview):
    return "Player-preview.html" if preview or OLD.exists() else "Player.html"


def _heard(file, albums, root):
    """When songs were played before Oli, for info.js, and what went wrong with the file. Then they are those of the last build."""
    try:
        plays = history.read(file)
    except (OSError, ValueError) as e:
        old = info.last(file.with_name("info.js"))
        return {k: old[k] for k in ("heard", "lost") if old.get(k)}, 0, str(e)
    songs, lost = history.match(plays, albums, root.resolve())
    names = {(str(datetime.fromtimestamp(at).year), history.name(who, title)) for at, who, title, _ in lost}  # each song once a year
    return _full({"heard": songs, "lost": dict(Counter(year for year, _ in names))}), len(lost), ""


def _about(file, films, heard):
    """What goes into info.js, and the presets that can't be used."""
    old, mine, bad = info.last(file).get("presets", {}), file.with_name("presets.json"), []
    if not mine.exists() and old:  # an earlier Oli had them only here
        info.keep_presets(mine, old)
    presets = {}
    if mine.exists():
        presets, bad = info.presets(mine)
        if bad == [mine.name]:
            presets = old
    pack = {}
    if PACK.is_file():  # a copy of Oli without the folder presets still works
        bundled = json.loads(PACK.read_text("utf-8"))
        pack = {"eqPack": {"presets": bundled["presets"], "categories": bundled.get("categories", {})}}
    return {"v": 1, "presets": presets, **pack, **films, **heard}, bad


def _catalogue(db, out, languages, lyrics):
    """languages: {song id: its language tag}. Film details, lyrics for songs that have none, and what went wrong. Then they are those of the last build."""
    try:
        if db.exists():
            return info.films(db, set(languages)), info.extra_lyrics(db, {i: v for i, v in languages.items() if i not in lyrics}), ""
        trouble = "it is not there"
    except (OSError, sqlite3.Error) as e:
        trouble = str(e)
    old = info.last(out / "info.js")
    films = {k: old[k] for k in ("songs", "films") if old.get(k)}
    if not films and not db.exists():
        return {}, {}, ""  # most people have no catalogue
    had = {s["i"] for a in info.last(out / "library.js").get("albums", ()) for s in a["s"] if s.get("ly") == 2}
    texts = info.last(out / "lyrics.js") if had else {}
    return films, {i: texts[i] for i in had & set(languages) - set(lyrics) if i in texts}, trouble


def _stories(db, films, file):
    told = info.stories(db, films["films"]) if films.get("films") and db.exists() else {}
    if told:
        write(file, f"window.STORY={info.script(told)};\n")
    elif not films:
        file.unlink(missing_ok=True)


def music_folder(start=HERE):
    """The nearest folder above that already has a player in it."""
    return next((f for f in start.parents if (f / "_Player").is_dir()), None)


def _small_covers(root, albums, out):
    """Give each album with a cover its place on the cover sheets. Returns the damaged covers, or None without Pillow."""
    covers = {f"{a['p']}/{a['c']}" if "p" in a else a["c"]: a for a in albums if "c" in a}
    try:
        slots = sheets(root, list(covers), out / "covers", out / "covers.json")
    except ImportError:
        return None
    for path, slot in slots.items():
        covers[path]["v"] = slot
    for path, hue in lights(out / "covers.json").items():
        if path in covers:
            covers[path]["h"] = hue
    return [path for path in covers if path not in slots]


def page_text(folder=HERE / "page"):
    """The whole page: page.html with the style and the numbered scripts put in."""
    text = (folder / "page.html").read_text("utf-8")
    scripts = "".join(f.read_text("utf-8") for f in sorted(folder.glob("*.js")))
    for marker, part in (("/*STYLE*/", (folder / "style.css").read_text("utf-8")), ("/*SCRIPT*/", scripts), ("{VERSION}", VERSION)):
        if text.count(marker) != 1:
            raise ValueError(f"page.html must have {marker} once")
        text = text.replace(marker, part)
    return text


def _known(library):
    """Song IDs and dates from the last build."""
    try:
        return {s["i"]: s.get("m", 0) for a in info.last(library)["albums"] for s in a["s"]}
    except (KeyError, TypeError):
        return {}


def _album(folder, records, extra=()):
    records = sorted(records, key=lambda r: (r["disc"], r["track"], r["path"]))
    formats = {_format(r) for r in records if r["ok"]}
    people = _common(tuple(r["albumartist"]) for r in records) or _common(tuple(r["composer"]) for r in records) or ()
    return _full({
        "p": folder, "t": _common(r["album"] for r in records) or folder.rpartition("/")[2] or "Loose songs",
        "y": _common(r["year"] for r in records), "o": _common(r["label"] for r in records),
        "by": list(people), "c": records[0]["cover"],
        "q": "Mixed" if len(formats) > 1 else "".join(formats),
        "m": max(r["added"] for r in records), "s": [_song(r, extra, len(formats) > 1) for r in records]})


def _format(r):
    return f"{r['bits'] or ''}-{r['rate'] / 1000:g}".lstrip("-")  # lossy songs have no bits


def _song(r, extra, mixed=False):
    """z: size in KB, r: kilobits a second, q: its format, where the album has several."""
    return _full({
        "i": r["id"], "f": r["path"].rpartition("/")[2], "t": r["title"], "a": r["artist"], "c": r["composer"],
        "l": r["lyricist"], "g": r["genre"], "n": r["track"], "k": r["disc"] if r["disc"] != 1 else 0,
        "d": r["seconds"], "rt": r["gain_track"], "ra": r["gain_album"], "b": r["bpm"], "m": r["added"],
        "z": round(r["size"] / 1024), "r": round(r["sound"] / 125 / r["seconds"]) if r["seconds"] else 0,
        "q": _format(r) if mixed and r["ok"] else "",
        "ly": 1 if r["lyrics"] else 2 if r["id"] in extra else 0, "x": 0 if r["ok"] else 1})


def _common(values):
    found = Counter(v for v in values if v).most_common(1)
    return found[0][0] if found else ""


def _full(item):
    return {k: v for k, v in item.items() if v}


def main():
    parser = argparse.ArgumentParser(description="Build the browser player.")
    parser.add_argument("--version", action="version", version=f"Oli {VERSION}")
    parser.add_argument("folder", type=Path, nargs="?", default=music_folder(), help="your music (default: the folder this is in, once built)")
    parser.add_argument("--accept-removals", action="store_true", help="many songs were removed on purpose")
    parser.add_argument("--preview", action="store_true", help="write Player-preview.html and leave Player.html alone")
    args = parser.parse_args()
    if not args.folder:
        parser.error('say where your music is, such as: python build_player.py "D:\\Music"')
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        done = build(args.folder, args.accept_removals, preview=args.preview)
    except ScanStopped as e:
        print(f"Stopped, and kept the old player data. {e}")
        return 2
    except OSError as e:
        print(f"Stopped: could not write the player's files. Is the drive still connected? {e}")
        return 2
    print(f"{done['songs']:,} songs in {done['albums']:,} albums. {done['no_cover']:,} albums have no cover image.")
    if done["bad_covers"] is None:
        print("Small covers need Pillow, so the page uses the full images.")
    elif done["bad_covers"]:
        print(f"{len(done['bad_covers'])} cover images are damaged, so their albums show a letter instead:")
        print("\n".join(f"  {path}" for path in done["bad_covers"]))
    if done["catalogue"]:
        print(f"Could not read the film catalogue: {done['catalogue']}. " +
              ("The film details are those of the last build." if done["films"] else "So there are no film details."))
    elif done["films"]:
        print(f"Film details for {done['films']:,} songs, and lyrics for {done['extra_lyrics']:,} more songs, from the catalogue.")
    if done["heard_trouble"]:
        print(f"Could not read your earlier plays: {done['heard_trouble']}. The page keeps those of the last build.")
    elif done["heard"]:
        print(f"Linked {done['heard']:,} songs you played before Oli. {done['lost']:,} plays could not be linked to a song here.")
    if done["bad_presets"]:
        print("These equaliser presets can't be used: " + ", ".join(done["bad_presets"]))
    if done["unreadable"]:
        print(f"{len(done['unreadable'])} files have no readable tags and are listed by file name:")
        print("\n".join(f"  {path}" for path in done["unreadable"]))
    if sys.platform == "win32" and _page_name(args.preview) == "Player.html":
        trouble = desktop.beside(args.folder)
        if trouble:
            print(f"Could not make the shortcut: {trouble}")
    print(f"Open {args.folder / _page_name(args.preview)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
