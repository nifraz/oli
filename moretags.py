"""Read the kinds of sound that are not FLAC or MP4: MP3, AAC, WAV and Ogg (Vorbis, Opus, FLAC). flactags.py asks. Never writes.

page/1c-kinds.js does the same in the browser, and gives the same.
"""
import hashlib
import re

HEAD = 64 * 1024
SEARCH = 256 * 1024  # how far the sound may be from where it should start
BITRATES = {  # in kbps, for MPEG 1 layer 3 and 2, and for MPEG 2, which has one for both
    (1, 3): (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320),
    (1, 2): (0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384),
    (2, 3): (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160),
}
BITRATES[2, 2] = BITRATES[2, 3]
AAC_RATES = (96000, 88200, 64000, 48000, 44100, 32000, 24000, 22050, 16000, 12000, 11025, 8000, 7350)
ID3 = {b"TIT2": "title", b"TT2": "title", b"TALB": "album", b"TAL": "album", b"TPE1": "artist", b"TP1": "artist",
       b"TPE2": "albumartist", b"TP2": "albumartist", b"TCOM": "composer", b"TCM": "composer", b"TEXT": "lyricist", b"TXT": "lyricist",
       b"TCON": "genre", b"TCO": "genre", b"TDRC": "date", b"TYER": "date", b"TYE": "date", b"TDRL": "year", b"TRCK": "tracknumber",
       b"TRK": "tracknumber", b"TPOS": "discnumber", b"TPA": "discnumber", b"TPUB": "organization", b"TPB": "organization",
       b"TBPM": "bpm", b"TBP": "bpm", b"TLAN": "language", b"TLA": "language"}
OTHER_NAMES = {"album artist": "albumartist", "year": "date", "track": "tracknumber", "disc": "discnumber", "publisher": "organization",
               "unsynced lyrics": "lyrics"}  # in APE tags, and in the free part of ID3
INFO = {b"INAM": "title", b"IART": "artist", b"IPRD": "album", b"ICRD": "date", b"IGNR": "genre", b"ITRK": "tracknumber",
        b"IPRT": "tracknumber", b"IMUS": "composer", b"IWRI": "lyricist", b"IPUB": "organization"}
GENRES = ("Blues|Classic Rock|Country|Dance|Disco|Funk|Grunge|Hip-Hop|Jazz|Metal|New Age|Oldies|Other|Pop|R&B|Rap|Reggae|Rock|"
          "Techno|Industrial|Alternative|Ska|Death Metal|Pranks|Soundtrack|Euro-Techno|Ambient|Trip-Hop|Vocal|Jazz+Funk|Fusion|"
          "Trance|Classical|Instrumental|Acid|House|Game|Sound Clip|Gospel|Noise|Alt. Rock|Bass|Soul|Punk|Space|Meditative|"
          "Instrumental Pop|Instrumental Rock|Ethnic|Gothic|Darkwave|Techno-Industrial|Electronic|Pop-Folk|Eurodance|Dream|"
          "Southern Rock|Comedy|Cult|Gangsta Rap|Top 40|Christian Rap|Pop/Funk|Jungle|Native American|Cabaret|New Wave|Psychedelic|"
          "Rave|Showtunes|Trailer|Lo-Fi|Tribal|Acid Punk|Acid Jazz|Polka|Retro|Musical|Rock & Roll|Hard Rock|Folk|Folk-Rock|"
          "National Folk|Swing|Fast-Fusion|Bebop|Latin|Revival|Celtic|Bluegrass|Avantgarde|Gothic Rock|Progressive Rock|"
          "Psychedelic Rock|Symphonic Rock|Slow Rock|Big Band|Chorus|Easy Listening|Acoustic|Humour|Speech|Chanson|Opera|"
          "Chamber Music|Sonata|Symphony|Booty Bass|Primus|Porn Groove|Satire|Slow Jam|Club|Tango|Samba|Folklore|Ballad|"
          "Power Ballad|Rhythmic Soul|Freestyle|Duet|Punk Rock|Drum Solo|A Cappella|Euro-House|Dance Hall|Goa|Drum & Bass|"
          "Club-House|Hardcore|Terror|Indie|BritPop|Afro-Punk|Polsk Punk|Beat|Christian Gangsta Rap|Heavy Metal|Black Metal|"
          "Crossover|Contemporary Christian|Christian Rock|Merengue|Salsa|Thrash Metal|Anime|JPop|Synthpop").split("|")


class Unreadable(Exception):
    """The file opens, but is nothing that these readers understand."""


def read_other(f, size):
    """Return (id, seconds, rate, bits, bytes of sound, tags). Lossy sound has no bits. The ID is of the sound, so other tags don't change it."""
    start, tags = 0, {}
    while True:
        f.seek(start)
        head = f.read(12)
        if head[:3] != b"ID3" or len(head) < 12:
            break
        length = 10 + _safe(head[6:10]) + (10 if head[5] & 16 else 0)
        f.seek(start)
        _fill(tags, _id3(f.read(length)))
        start += length
    if head[:4] == b"OggS":
        return _ogg(f, start, size)
    if head[:4] in (b"RIFF", b"RF64") and head[8:12] == b"WAVE":
        return _wav(f, start, size, tags)
    if head[:4] == b"fLaC" or head[4:8] == b"ftyp":  # a damaged one of those
        raise Unreadable
    return _mpeg(f, start, size, tags)


# ---- MP3 and AAC ----

def _frame(b, at):
    """(what all frames of a file share, bytes, samples, kbps) of the frame at this place, or None."""
    if at + 7 > len(b) or b[at] != 255 or b[at + 1] & 0xE0 != 0xE0:
        return None
    if b[at + 1] & 0xF6 == 0xF0:  # AAC
        rate, length = b[at + 2] >> 2 & 15, (b[at + 3] & 3) << 11 | b[at + 4] << 3 | b[at + 5] >> 5
        return (("aac", AAC_RATES[rate]), length, ((b[at + 6] & 3) + 1) * 1024, 0) if rate < 13 and length > 7 else None
    version, layer, step, rate = b[at + 1] >> 3 & 3, 4 - (b[at + 1] >> 1 & 3), b[at + 2] >> 4, b[at + 2] >> 2 & 3
    if version == 1 or layer not in (2, 3) or step in (0, 15) or rate == 3:
        return None
    first = version == 3
    kbps, rate = BITRATES[1 if first else 2, layer][step], (44100, 48000, 32000)[rate] // {3: 1, 2: 2, 0: 4}[version]
    samples = 1152 if first or layer == 2 else 576
    return ("mp3", rate), samples * 125 * kbps // rate + (b[at + 2] >> 1 & 1), samples, kbps


def _first_frame(b):
    """The place of the first frame that has two more after it, or the end. Some bytes only look like one."""
    at = b.find(b"\xff")
    while at >= 0:
        to, kind = at, None
        for n in range(3):
            frame = _frame(b, to)
            if not frame or kind and frame[0] != kind:
                if n > 1 and to >= len(b):
                    return at
                break
            kind, to = frame[0], to + frame[1]
        else:
            return at
        at = b.find(b"\xff", at + 1)
    raise Unreadable


def _walk(b, at):
    """(samples, bitrates) of all the frames from here."""
    samples, kbps, kind = 0, set(), _frame(b, at)[0]
    while at >= 0:
        frame = _frame(b, at)
        if frame and frame[0] == kind:
            samples += frame[2]
            kbps.add(frame[3])
            at += frame[1]
        else:
            at = b.find(b"\xff", at + 1)
    return samples, kbps


def _mpeg(f, start, size, tags):
    end = size
    f.seek(max(start, end - 128))
    last = f.read(128)
    old = {}
    if len(last) == 128 and last[:3] == b"TAG":
        old, end = _id3v1(last), end - 128
    f.seek(max(start, end - 32))
    foot = f.read(32)
    if foot[:8] == b"APETAGEX":
        length = int.from_bytes(foot[12:16], "little")
        if 32 <= length <= end - start:
            f.seek(end - length)
            _fill(tags, _ape(f.read(length - 32)))
            end -= length + (32 if foot[23] & 128 else 0)
    _fill(tags, old)

    f.seek(start)
    b = f.read(min(SEARCH, max(0, end - start)))
    at = _first_frame(b)
    (kind, rate), _, samples, kbps = _frame(b, at)
    sound = end - start - at
    f.seek(start + at)
    lasting = _hash(str(sound).encode(), f.read(min(HEAD, sound)))

    total = _counted(b, at, samples) if kind == "mp3" else 0
    if not total and kind == "mp3":
        f.seek(start + at + sound // 2)
        middle = f.read(min(HEAD, sound - sound // 2))
        try:
            steady = _walk(b[at:at + HEAD], 0)[1] | _walk(middle, _first_frame(middle))[1] == {kbps}
        except Unreadable:  # too short to have a middle
            steady = False
        if steady:
            return lasting, sound / 125 / kbps, rate, 0, sound, tags
    if not total:
        f.seek(start + at)
        total = _walk(f.read(sound), 0)[0]
    return lasting, total / rate, rate, 0, sound, tags


def _counted(b, at, samples):
    """How many samples the first frame says there are. Without that, 0."""
    alone = b[at + 3] >> 6 == 3
    p = at + 4 + ((17 if alone else 32) if b[at + 1] & 8 else (9 if alone else 17))
    if b[p:p + 4] in (b"Xing", b"Info") and b[p + 7] & 1:
        total, has = int.from_bytes(b[p + 8:p + 12], "big") * samples, b[p + 7]
        q = p + 12 + 4 * (has >> 1 & 1) + 100 * (has >> 2 & 1) + 4 * (has >> 3 & 1)
        if b[q:q + 1].isalpha() and len(b) >= q + 24:  # the encoder, and how much silence it added at both ends
            total -= (b[q + 21] << 4 | b[q + 22] >> 4) + ((b[q + 22] & 15) << 8 | b[q + 23])
        return max(0, total)
    p = at + 36
    return int.from_bytes(b[p + 14:p + 18], "big") * samples if b[p:p + 4] == b"VBRI" else 0


def _id3(data):
    """The tags of an ID3v2 tag. Of its pictures, and what else is no text, nothing."""
    tags, major, flags, body = {}, data[3], data[5], data[10:10 + _safe(data[6:10])]
    if major not in (2, 3, 4) or major == 2 and flags & 64:
        return tags
    if flags & 128 and major < 4:
        body = body.replace(b"\xff\0", b"\xff")
    at = 0
    if flags & 64:
        at = 4 + int.from_bytes(body[:4], "big") if major == 3 else _safe(body[:4])
    name, head = (3, 6) if major == 2 else (4, 10)
    while at + head <= len(body) and body[at]:
        kind, start = body[at:at + name], at + head
        length = int.from_bytes(body[at + name:at + 2 * name], "big")
        if major == 4:
            length = _length4(body, start, length, _safe(body[at + 4:at + 8]))
        how = body[at + 9] if major > 2 else 0
        at = start + length
        if at > len(body):
            break
        if kind not in ID3 and kind not in (b"TXXX", b"TXX", b"USLT", b"ULT"):
            continue
        part = body[start:at]
        if major == 3:
            if how & 0xC0:  # packed or secret
                continue
            part = part[how >> 5 & 1:]
        elif major == 4:
            if how & 12:
                continue
            part = part[(how >> 6 & 1) + 4 * (how & 1):]
            if how & 2 or flags & 128:
                part = part.replace(b"\xff\0", b"\xff")
        if kind in (b"USLT", b"ULT"):
            texts = _texts(part[:1] + part[4:])
            tags.setdefault("lyrics", []).append(texts[1] if len(texts) > 1 else texts[0])
            continue
        label, texts = ID3.get(kind), _texts(part)
        if not label:
            label = texts.pop(0).strip().lower()
            label = OTHER_NAMES.get(label, label)
        elif label == "genre":
            texts = [g for t in texts for g in _genres(t)]
        tags.setdefault(label, []).extend(texts)
    return tags


def _length4(body, start, plain, safe):
    """Some programs write the length of a part of ID3v2.4 as in 2.3. The right one ends where another part starts."""
    def fits(length):
        after = body[start + length:start + length + 4]
        return start + length == len(body) or after[:1] == b"\0" or re.fullmatch(rb"[A-Z][A-Z0-9]{3}", after) is not None
    return plain if plain != safe and not fits(safe) and fits(plain) else safe


def _texts(part):
    kind, data = part[:1], part[1:]
    if kind in (b"\1", b"\2"):
        text = data.decode("utf-16-be" if kind == b"\2" or data[:2] == b"\xfe\xff" else "utf-16-le", "replace")
    else:
        text = data.decode("utf-8" if kind == b"\3" else "cp1252", "replace")
    return text.replace("\ufeff", "").split("\0")


def _genres(text):
    """ID3 may have the number of a genre: "17", "(17)" or "(17)Rock"."""
    found = re.fullmatch(r"\s*((?:\(\d+\))*)\s*(.*?)\s*", text, re.S)
    if found[2] and not found[2].isdecimal():
        return [found[2]]
    return [GENRES[int(n)] for n in re.findall(r"\d+", found[1] or found[2]) if int(n) < len(GENRES)]


def _id3v1(data):
    text = lambda a, b: data[a:b].partition(b"\0")[0].decode("cp1252", "replace").strip()  # noqa: E731
    return {"title": [text(3, 33)], "artist": [text(33, 63)], "album": [text(63, 93)], "date": [text(93, 97)],
            "tracknumber": [str(data[126])] if not data[125] and data[126] else [], "genre": _genres(str(data[127]))}


def _ape(data):
    tags, at = {}, data.find(b"APETAGEX") + 32 if data[:8] == b"APETAGEX" else 0
    while at + 8 < len(data):
        length, kind, stop = int.from_bytes(data[at:at + 4], "little"), data[at + 4] >> 1 & 3, data.find(b"\0", at + 8)
        if stop < 0 or stop + 1 + length > len(data):
            break
        name = data[at + 8:stop].decode("latin-1").lower()
        at = stop + 1 + length
        if not kind:
            tags.setdefault(OTHER_NAMES.get(name, name), []).extend(data[stop + 1:at].decode("utf-8", "replace").split("\0"))
    return tags


# ---- WAV ----

def _wav(f, start, size, tags):
    at, fmt, sound, where, listed = start + 12, b"", None, 0, {}
    while at + 8 <= size:
        f.seek(at)
        head = f.read(8)
        length, begin = int.from_bytes(head[4:], "little"), at + 8
        if head[:4] == b"data" and sound is None:
            if not length or begin + length > size:  # nobody came back to write it
                length = size - begin
            sound, where = length, begin
        elif head[:4] == b"fmt ":
            fmt = f.read(min(length, 64))
        elif head[:4] in (b"id3 ", b"ID3 "):
            data = f.read(length)
            if data[:3] == b"ID3" and len(data) > 10:
                _fill(tags, _id3(data))
        elif head[:4] == b"LIST" and f.read(4) == b"INFO":
            data, p = f.read(length - 4), 0
            while p + 8 <= len(data):
                n = int.from_bytes(data[p + 4:p + 8], "little")
                if data[p:p + 4] in INFO:
                    listed.setdefault(INFO[data[p:p + 4]], []).append(_either(data[p + 8:p + 8 + n].partition(b"\0")[0]))
                p += 8 + n + (n & 1)
        at = begin + length + (length & 1)
    if len(fmt) < 16 or sound is None:
        raise Unreadable
    _fill(tags, listed)
    kind, rate, flow, bits = (int.from_bytes(fmt[a:b], "little") for a, b in ((0, 2), (4, 8), (8, 12), (14, 16)))
    if kind == 0xFFFE and len(fmt) >= 26:  # it says so further on
        kind, bits = int.from_bytes(fmt[24:26], "little"), int.from_bytes(fmt[18:20], "little") or bits
    if not rate or not flow:
        raise Unreadable
    f.seek(where)
    return _hash(str(sound).encode(), f.read(min(HEAD, sound))), sound / flow, rate, bits if kind in (1, 3) else 0, sound, tags


def _either(data):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


# ---- Ogg ----

def _pages(f, at):
    """(who it belongs to, whether it is the first of those, the lengths of its pieces, the pieces, where the next one is)"""
    while True:
        f.seek(at)
        head = f.read(27)
        if len(head) < 27 or head[:4] != b"OggS":
            return
        lengths = f.read(head[26])
        body = f.read(sum(lengths))
        at += 27 + len(lengths) + len(body)
        yield head[14:18], head[5] & 2, lengths, body, at


def _ogg(f, start, size):
    who, packets, part, need = None, [], bytearray(), 1
    for owner, begins, lengths, body, at in _pages(f, start):
        if who is None:
            if body[:7] == b"\1vorbis" and len(body) >= 16:
                need = 3
            elif body[:8] == b"OpusHead" and len(body) >= 16:
                need = 2
            elif body[:5] == b"\x7fFLAC" and len(body) >= 51:
                need = 1 + max(1, int.from_bytes(body[7:9], "big"))
            elif begins:  # such as the picture of a video
                continue
            else:
                break
            who = owner
        if owner != who:
            continue
        p = 0
        for n in lengths:
            part += body[p:p + n]
            p += n
            if n < 255:
                packets.append(bytes(part))
                part.clear()
        if len(packets) >= need:
            break
    if who is None or len(packets) < need:
        raise Unreadable

    head, bits, skip = packets[0], 0, 0
    if head[:1] == b"\1":
        rate, tags = int.from_bytes(head[12:16], "little"), comments(packets[1][7:])
    elif head[:1] == b"O":
        rate, skip, tags = 48000, int.from_bytes(head[10:12], "little"), comments(packets[1][8:])
        gain = re.match(r"\s*(-?\d+)", (tags.get("r128_track_gain") or [""])[0])
        if gain and "replaygain_track_gain" not in tags:  # in 256ths, and 5 dB quieter than ReplayGain
            tags["replaygain_track_gain"] = [f"{int(gain[1]) / 256 + 5:.2f}"]
    else:
        info = int.from_bytes(head[27:35], "big")
        rate, bits = info >> 44, (info >> 36 & 31) + 1
        tags = next((comments(p[4:]) for p in packets[1:] if p and p[0] & 127 == 4), {})
    if not rate:
        raise Unreadable

    f.seek(max(at, size - 2 * HEAD))
    end = f.read()
    last, p = 0, end.rfind(b"OggS")
    while p >= 0:
        if end[p + 14:p + 18] == who and end[p + 6:p + 14] != b"\xff" * 8:
            last = int.from_bytes(end[p + 6:p + 14], "little")
            break
        p = end.rfind(b"OggS", 0, p)
    sound = bytearray()  # without the heads of the pages, which are numbered on from the tags
    for owner, _, _, body, _ in _pages(f, at):
        if owner == who:
            sound += body
        if len(sound) >= HEAD:
            break
    return _hash(f"{last} {rate}".encode(), bytes(sound[:HEAD])), max(0, last - skip) / rate, rate, bits, size - at, tags


def comments(data):
    """The tags of FLAC and Ogg."""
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


def _fill(tags, more):
    for name, values in more.items():
        if any(v.strip() for v in values) and not any(v.strip() for v in tags.get(name, [])):
            tags[name] = values


def _safe(data):
    return sum((b & 127) << s for b, s in zip(data, (21, 14, 7, 0)))


def _hash(*parts):
    return "f" + hashlib.sha1(b"\0".join(parts)).hexdigest()[:15]
