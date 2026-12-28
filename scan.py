"""List the library and read what is new or changed. Stops rather than trust a drive that dropped out."""
import contextlib
import json
import os
from pathlib import Path

from flactags import read_audio

AUDIO = (".flac", ".m4a", ".mp3", ".aac", ".wav", ".ogg", ".oga", ".opus")
SKIP = {"db", "docs", "scripts", "tamildb", "logs", "_player"}  # at the top level only
COVERS = [stem + end for stem in ("cover", "folder") for end in (".jpg", ".jpeg", ".png", ".webp")]
MAX_VANISHED = 0.05
SAVE_EVERY = 1000
READER = 3  # one more when it learns to read files it could not read before. Those are then tried again, once


class ScanStopped(Exception):
    """The scan cannot be trusted, so nothing should be replaced."""


def scan(root, cache_file, accept_removals=False, progress=print, known=None):
    """known: {song id: date added} from the player's old data, used when there is no cache to compare with."""
    root, cache_file = Path(root), Path(cache_file)
    old = _load(cache_file)
    added = {}
    for entry in old.values():
        song = entry["song"]
        added[song["id"]] = min(song["added"], added.get(song["id"], song["added"]))

    if not old:
        added = dict(known or {})
    before = set(added)

    found = _files(root)
    files, unsaved = dict(old), 0
    try:
        for n, (path, stat, cover) in enumerate(found, 1):
            entry = old.get(path)
            if not entry or entry["size"] != stat.st_size or entry["mtime"] != stat.st_mtime_ns or "sound" not in entry["song"] or "language" not in entry["song"] \
                    or not entry["song"].get("ok") and entry.get("reader") != READER:
                song = read_audio(root / path)
                song["added"] = added.setdefault(song["id"], created(stat))
                files[path] = {"size": stat.st_size, "mtime": stat.st_mtime_ns, "reader": READER, "song": song}
                unsaved += 1
                if unsaved % SAVE_EVERY == 0:
                    _save(cache_file, files)
            files[path]["song"].update(path=path, cover=cover, size=stat.st_size)
            if n % SAVE_EVERY == 0:
                progress(f"{n:,} of {len(found):,} files")
    except OSError as e:
        if unsaved:
            with contextlib.suppress(OSError):  # the cache is on the same drive
                _save(cache_file, files)
        raise ScanStopped(f"Could not read a file. Is the drive still connected? {e}") from e

    current = {path: files[path] for path, _, _ in found}
    here = {entry["song"]["id"] for entry in current.values()}
    gone = len(before - here)
    if gone > len(before) * MAX_VANISHED and not accept_removals:
        raise ScanStopped(f"{gone:,} of {len(before):,} known songs are missing. If you removed them, "
                          "run again with --accept-removals.")
    _save(cache_file, current)
    return [entry["song"] for entry in current.values()]


def changed(root, cache_file):
    """Is there something for a scan to do? Only the names, sizes and dates of the files are looked at."""
    old = _load(Path(cache_file))
    found = _files(Path(root))
    return len(found) != len(old) or any(
        (entry := old.get(path)) is None or (entry["size"], entry["mtime"], entry["song"].get("cover")) != (stat.st_size, stat.st_mtime_ns, cover)
        for path, stat, cover in found)


def created(stat):
    return int(getattr(stat, "st_birthtime", stat.st_ctime))


def _files(root):
    """All audio files as (relative path, stat, cover file name), sorted by path."""
    out, folders = [], [("", root)]
    while folders:
        rel, folder = folders.pop()
        try:
            with os.scandir(folder) as entries:
                entries = list(entries)
            names = {e.name.lower(): e.name for e in entries}
            cover = next((names[c] for c in COVERS if c in names), "")
            for e in entries:
                path = f"{rel}/{e.name}" if rel else e.name
                if e.is_dir():
                    if not e.name.startswith(".") and (rel or e.name.lower() not in SKIP):
                        folders.append((path, e.path))
                elif e.name.lower().endswith(AUDIO):
                    # os.stat, because the listing's own copy of size and date can be out of date on Windows
                    out.append((path, os.stat(e.path), cover))
        except OSError as e:
            raise ScanStopped(f"Could not read the folder {folder}. Is the drive connected? {e}") from e
    return sorted(out, key=lambda x: x[0])


def _load(cache_file):
    try:
        files = json.loads(cache_file.read_text("utf-8"))["files"]
        for entry in files.values():
            entry["size"], entry["mtime"], entry["song"]["id"], entry["song"]["added"]
        return files
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _save(cache_file, files):
    write(cache_file, json.dumps({"v": 1, "files": files}, ensure_ascii=False, separators=(",", ":")))


def write(path, text):
    """Write a whole file or nothing: the old one stays until the new one is complete."""
    tmp = Path(f"{path}.tmp")
    try:
        tmp.write_text(text, "utf-8", newline="\n")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
