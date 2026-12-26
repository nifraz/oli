"""Read one audio file: tags, length, format and a lasting ID. Never writes."""
import hashlib
import re
from pathlib import Path

HEAD = 64 * 1024
NUMBER = re.compile(r"^(?:\d+-)?\d{1,3}(?:\s*-\s+|\.\s+)(?=\S)")


MP4_TAGS = {b"\xa9nam": "title", b"\xa9alb": "album", b"\xa9ART": "artist", b"aART": "albumartist", b"\xa9wrt": "composer",
            b"\xa9gen": "genre", b"\xa9day": "date", b"\xa9lyr": "lyrics", b"\xa9pub": "organization"}
MP4_NUMBERS = {b"trkn": ("tracknumber", 2), b"disk": ("discnumber", 2), b"tmpo": ("bpm", 0)}  # and where in the value


class Unreadable(Exception):
    """The file opens, but is not FLAC or MP4 this reader understands."""


def read_audio(path):
    path = Path(path)
    result = {"title": NUMBER.sub("", path.stem), "album": "", "albumartist": [], "artist": [], "composer": [],
              "lyricist": [], "genre": [], "year": "", "label": "", "track": 0, "disc": 1, "seconds": 0, "bits": 0,
              "rate": 0, "gain_track": 0.0, "gain_album": 0.0, "bpm": 0, "lyrics": "", "id": "", "sound": 0, "ok": False}
    with open(path, "rb") as f:
        try:
            info, tags = _blocks(f)
            bits = int.from_bytes(info[10:18], "big")
            rate, samples = bits >> 44, bits & ((1 << 36) - 1)
            checksum, start = info[18:34], f.tell()
            if any(checksum):
                result["id"] = checksum.hex()[:16]
            else:
                result["id"] = _hash(f"{samples} {rate}".encode(), f.read(HEAD))
            result["sound"] = f.seek(0, 2) - start  # bytes, without the tags and pictures
            seconds, depth = samples / rate if rate else 0, (bits >> 36 & 31) + 1
        except Unreadable:
            size = f.seek(0, 2)
            f.seek(0)
            result["id"] = _hash(str(size).encode(), f.read(HEAD))  # other tags give an MP4 file another ID, as they always did
            try:
                seconds, rate, depth, result["sound"], tags = _mp4(f, size)
            except Unreadable:
                return result

    def first(name):
        return next((v.strip() for v in tags.get(name, []) if v.strip()), "")

    for key in ("albumartist", "artist", "composer", "lyricist", "genre"):
        result[key] = _names(tags.get(key, []))
    year = re.search(r"\d{4}", first("date") or first("year"))
    result.update(title=first("title") or result["title"], album=first("album"), year=year[0] if year else "",
                  label=first("organization") or first("label"), track=_int(first("tracknumber")),
                  disc=_int(first("discnumber")) or 1, seconds=round(seconds),
                  bits=depth, rate=rate, gain_track=_gain(first("replaygain_track_gain")),
                  gain_album=_gain(first("replaygain_album_gain")), bpm=_tempo(tags.get("bpm", []) + tags.get("tbpm", [])),
                  lyrics=first("lyrics") or first("unsyncedlyrics"), ok=True)
    return result


def _mp4(f, size):
    """Return (seconds, rate, bits, bytes of sound, tags) of an MP4 file, such as .m4a. Lossy sound has no bits."""
    moov, sound, at = b"", 0, 0
    while at + 8 <= size:
        f.seek(at)
        head = f.read(16)
        length, start = _number(head[:4]), 8
        if length == 1:
            length, start = _number(head[8:16]), 16
        length = length or size - at
        if at == 0 and head[4:8] != b"ftyp" or length < start:
            raise Unreadable
        if head[4:8] == b"moov":
            f.seek(at + start)
            moov = f.read(length - start)
        elif head[4:8] == b"mdat":
            sound += min(length, size - at) - start
        at += length

    for start, end in _inside(moov, b"trak", b"mdia"):
        if any(moov[a + 8:a + 12] == b"soun" for a, _ in _inside(moov, b"hdlr", within=(start, end))):
            break
    else:
        raise Unreadable
    rate = seconds = bits = 0
    for a, _ in _inside(moov, b"mdhd", within=(start, end)):
        rate, length = (_number(moov[a + 20:a + 24]), _number(moov[a + 24:a + 32])) if moov[a:a + 1] == b"\1" else (
            _number(moov[a + 12:a + 16]), _number(moov[a + 16:a + 20]))
        seconds = length / rate if rate else 0
    for a, b in _inside(moov, b"minf", b"stbl", b"stsd", within=(start, end)):
        for c, d in _inside(moov, b"alac", within=(a + 8, b)):
            for e, _ in _inside(moov, b"alac", within=(c + 28, d)):  # what the decoder is told
                bits, rate = _number(moov[e + 9:e + 10]), _number(moov[e + 24:e + 28]) or rate
    if not rate:
        raise Unreadable

    tags = {}
    for a, b in _inside(moov, b"udta", b"meta"):
        for start, end in _inside(moov, b"ilst", within=(a + 4, b)):
            for kind, c, d in _boxes(moov, start, end):
                values = [moov[x + 8:y] for x, y in _inside(moov, b"data", within=(c, d))]
                if kind == b"----":  # any other name, such as LYRICIST
                    name = next((moov[x + 4:y].decode("utf-8", "replace").lower() for x, y in _inside(moov, b"name", within=(c, d))), "")
                    tags.setdefault(name, []).extend(v.decode("utf-8", "replace") for v in values)
                elif kind in MP4_TAGS:
                    tags.setdefault(MP4_TAGS[kind], []).extend(v.decode("utf-8", "replace") for v in values)
                elif kind in MP4_NUMBERS:
                    name, at = MP4_NUMBERS[kind]
                    tags.setdefault(name, []).extend(str(_number(v[at:at + 2])) for v in values)
    return seconds, rate, bits, sound, tags


def _boxes(data, at, end):
    """(kind, start, end) of the boxes in a part of an MP4 file."""
    while at + 8 <= end:
        length, start = _number(data[at:at + 4]), 8
        if length == 1:
            length, start = _number(data[at + 8:at + 16]), 16
        length = length or end - at
        if length < start or at + length > end:
            return
        yield data[at + 4:at + 8], at + start, at + length
        at += length


def _inside(data, *names, within=None):
    """(start, end) of each box at the end of a path of names."""
    for kind, start, end in _boxes(data, *(within or (0, len(data)))):
        if kind == names[0]:
            if names[1:]:
                yield from _inside(data, *names[1:], within=(start, end))
            else:
                yield start, end


def _number(data):
    return int.from_bytes(data, "big")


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
