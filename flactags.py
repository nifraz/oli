"""Read one audio file: tags, length, format and a lasting ID. Never writes."""
import hashlib
import re
from pathlib import Path

HEAD = 64 * 1024
NUMBER = re.compile(r"^(?:\d+-)?\d{1,3}(?:\s*-\s+|\.\s+)(?=\S)")


class Unreadable(Exception):
    """The file opens, but is not FLAC this reader understands."""


def read_audio(path):
    path = Path(path)
    result = {"title": NUMBER.sub("", path.stem), "album": "", "albumartist": [], "artist": [], "composer": [],
              "lyricist": [], "genre": [], "year": "", "label": "", "track": 0, "disc": 1, "seconds": 0, "bits": 0,
              "rate": 0, "gain_track": 0.0, "gain_album": 0.0, "bpm": 0, "lyrics": "", "id": "", "sound": 0, "ok": False}
    with open(path, "rb") as f:
        try:
            info, tags = _blocks(f)
        except Unreadable:
            size = f.seek(0, 2)
            f.seek(0)
            result["id"] = _hash(str(size).encode(), f.read(HEAD))
            return result
        bits = int.from_bytes(info[10:18], "big")
        rate, samples = bits >> 44, bits & ((1 << 36) - 1)
        checksum, start = info[18:34], f.tell()
        if any(checksum):
            result["id"] = checksum.hex()[:16]
        else:
            result["id"] = _hash(f"{samples} {rate}".encode(), f.read(HEAD))
        result["sound"] = f.seek(0, 2) - start  # bytes, without the tags and pictures

    def first(name):
        return next((v.strip() for v in tags.get(name, []) if v.strip()), "")

    for key in ("albumartist", "artist", "composer", "lyricist", "genre"):
        result[key] = _names(tags.get(key, []))
    year = re.search(r"\d{4}", first("date") or first("year"))
    result.update(title=first("title") or result["title"], album=first("album"), year=year[0] if year else "",
                  label=first("organization") or first("label"), track=_int(first("tracknumber")),
                  disc=_int(first("discnumber")) or 1, seconds=round(samples / rate) if rate else 0,
                  bits=(bits >> 36 & 31) + 1, rate=rate, gain_track=_gain(first("replaygain_track_gain")),
                  gain_album=_gain(first("replaygain_album_gain")), bpm=_tempo(tags.get("bpm", []) + tags.get("tbpm", [])),
                  lyrics=first("lyrics") or first("unsyncedlyrics"), ok=True)
    return result


def _blocks(f):
    """Return (STREAMINFO, tags) and leave the file at the start of the audio."""
    start = f.read(10)
    if start[:3] == b"ID3" and len(start) == 10:
        f.seek(10 + sum((b & 127) << s for b, s in zip(start[6:10], (21, 14, 7, 0))))
        start = f.read(4)
    else:
        f.seek(4)
    if start[:4] != b"fLaC":
        raise Unreadable
    info, tags = None, {}
    while True:
        head = _exactly(f, 4)
        kind, size = head[0] & 127, int.from_bytes(head[1:], "big")
        if kind == 0:
            info = _exactly(f, size)
        elif kind == 4:
            tags = _comments(_exactly(f, size))
        else:
            f.seek(size, 1)
        if head[0] & 128:
            break
    if info is None or len(info) < 34:
        raise Unreadable
    return info, tags


def _exactly(f, size):
    data = f.read(size)
    if len(data) != size:
        raise Unreadable
    return data


def _comments(data):
    pos, tags = 0, {}

    def take(size):
        nonlocal pos
        if pos + size > len(data):
            raise Unreadable
        pos += size
        return data[pos - size:pos]

    def number():
        return int.from_bytes(take(4), "little")

    take(number())
    for _ in range(number()):
        name, _, value = take(number()).decode("utf-8", "replace").partition("=")
        tags.setdefault(name.lower(), []).append(value)
    return tags


def _names(values):
    seen = {}
    for name in ";".join(values).split(";"):
        if name.strip():
            seen.setdefault(name.strip().casefold(), name.strip())
    return list(seen.values())


def _int(text):
    found = re.match(r"\s*(\d+)", text)
    return int(found[1]) if found else 0


def _gain(text):
    found = re.match(r"\s*([-+]?\d+(?:\.\d+)?)", text)
    return float(found[1]) if found else 0.0


def _tempo(values):
    """The first that can be a tempo, in whole beats a minute. Many files say 0, which means nobody knew."""
    found = (re.match(r"\s*(\d+(?:[.,]\d+)?)", v) for v in values)
    return next((round(n) for n in (float(m[1].replace(",", ".")) for m in found if m) if 20 <= n <= 400), 0)


def _hash(*parts):
    return "f" + hashlib.sha1(b"\0".join(parts)).hexdigest()[:15]
