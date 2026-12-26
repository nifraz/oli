import hashlib
import subprocess

import pytest

from flactags import read_audio


def raw_flac(path, *args, freq=440):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    f"sine=frequency={freq}:duration=1:sample_rate=44100", *args, str(path)], check=True)
    return path


def add_comments(path, *lines):
    """Rewrite the comment block, so that repeated tags are possible."""
    data = path.read_bytes()
    pos, blocks = 4, []
    while True:
        kind, size = data[pos], int.from_bytes(data[pos + 1:pos + 4], "big")
        if kind & 127 != 4:
            blocks.append((kind & 127, data[pos + 4:pos + 4 + size]))
        pos += 4 + size
        if kind & 128:
            break
    body = (0).to_bytes(4, "little") + len(lines).to_bytes(4, "little")
    for line in lines:
        raw = line.encode()
        body += len(raw).to_bytes(4, "little") + raw
    blocks.append((4, body))
    out = b"fLaC"
    for n, (kind, block) in enumerate(blocks):
        out += bytes([kind | (128 if n == len(blocks) - 1 else 0)]) + len(block).to_bytes(3, "big") + block
    path.write_bytes(out + data[pos:])


def test_basic_tags(make_flac, tmp_path):
    f = make_flac(tmp_path / "03 - x.flac", TITLE="Vaa", ALBUM="Aasai", DATE="1995-04-02", TRACKNUMBER="3/12",
                  ORGANIZATION="Pyramid", LYRICS="la la")
    r = read_audio(f)
    assert (r["title"], r["album"], r["year"], r["track"], r["seconds"]) == ("Vaa", "Aasai", "1995", 3, 1)
    assert (r["bits"], r["rate"], r["ok"], r["label"], r["lyrics"]) == (16, 44100, True, "Pyramid", "la la")


def test_people_split(make_flac, tmp_path):
    a = make_flac(tmp_path / "a.flac", ARTIST="Ilaiyaraaja; Malaysia Vasudevan;ilaiyaraaja", COMPOSER="Shankar & Ganesh, X")
    assert read_audio(a)["artist"] == ["Ilaiyaraaja", "Malaysia Vasudevan"]
    assert read_audio(a)["composer"] == ["Shankar & Ganesh, X"]
    add_comments(a, "artist=Ilaiyaraaja", "ARTIST=Malaysia Vasudevan", "Artist=ilaiyaraaja")
    assert read_audio(a)["artist"] == ["Ilaiyaraaja", "Malaysia Vasudevan"]


def test_disc_defaults_to_1(make_flac, tmp_path):
    assert read_audio(make_flac(tmp_path / "a.flac"))["disc"] == 1
    assert read_audio(make_flac(tmp_path / "b.flac", DISCNUMBER="2/3"))["disc"] == 2


@pytest.mark.parametrize("lines,want", [
    (["BPM=90"], 90), (["bpm=124.2"], 124), (["TBPM=98,6"], 99), (["BPM= 130 BPM"], 130), (["BPM=0", "TBPM=120"], 120),
    (["BPM=0"], 0), (["BPM=BMW"], 0), (["BPM="], 0), (["BPM=9000"], 0), (["BPM=-90"], 0), (["TITLE=x"], 0)])
def test_tempo(make_flac, tmp_path, lines, want):
    f = make_flac(tmp_path / "a.flac")
    add_comments(f, *lines)
    assert read_audio(f)["bpm"] == want


@pytest.mark.parametrize("text,want", [("-8.80 dB", -8.8), ("+1.5 dB", 1.5), ("junk", 0.0), (None, 0.0)])
def test_gain(make_flac, tmp_path, text, want):
    tags = {"REPLAYGAIN_TRACK_GAIN": text, "REPLAYGAIN_ALBUM_GAIN": text} if text else {}
    r = read_audio(make_flac(tmp_path / "a.flac", **tags))
    assert (r["gain_track"], r["gain_album"]) == (want, want)


def test_title_from_file_name(make_flac, tmp_path):
    assert read_audio(make_flac(tmp_path / "01 - Raga of Revenge.flac"))["title"] == "Raga of Revenge"
    assert read_audio(make_flac(tmp_path / "1-02. Song.flac"))["title"] == "Song"
    assert read_audio(make_flac(tmp_path / "96.flac"))["title"] == "96"
    assert read_audio(make_flac(tmp_path / "7G Rainbow Colony.flac"))["title"] == "7G Rainbow Colony"


def test_id_survives_retag(make_flac, tmp_path):
    a = read_audio(make_flac(tmp_path / "a.flac", TITLE="One"))
    b = read_audio(make_flac(tmp_path / "b.flac", TITLE="Two", ARTIST="X" * 500))
    c = read_audio(make_flac(tmp_path / "c.flac", freq=880))
    assert a["id"] == b["id"] != c["id"]
    assert len(a["id"]) == 16


def test_id_without_checksum(make_flac, tmp_path):
    def blank(path):
        data = bytearray(path.read_bytes())
        data[8 + 18:8 + 34] = bytes(16)
        path.write_bytes(data)
        return read_audio(path)
    a = blank(make_flac(tmp_path / "a.flac", TITLE="One"))
    b = blank(make_flac(tmp_path / "b.flac", TITLE="Two", COMMENT="Z" * 900))
    c = blank(make_flac(tmp_path / "c.flac", freq=880))
    assert a["id"] == b["id"] != c["id"]
    assert a["id"][0] == "f" and len(a["id"]) == 16


def test_id3_prefix(make_flac, tmp_path):
    f = make_flac(tmp_path / "a.flac", TITLE="Vaa")
    plain = read_audio(f)
    f.write_bytes(b"ID3\x03\x00\x00\x00\x00\x00\x64" + bytes(100) + f.read_bytes())
    assert read_audio(f) == plain
    assert plain["title"] == "Vaa" and 0 < plain["sound"] < f.stat().st_size - 110


def test_damaged(make_flac, tmp_path):
    cut = make_flac(tmp_path / "02 - Cut.flac")
    cut.write_bytes(cut.read_bytes()[:30])
    bad = tmp_path / "Bad.flac"
    bad.write_bytes(b"nope")
    for path, title in ((cut, "Cut"), (bad, "Bad")):
        r = read_audio(path)
        assert (r["ok"], r["title"], r["seconds"], r["artist"]) == (False, title, 0, [])


def test_damaged_comments_do_not_crash(make_flac, tmp_path):
    f = make_flac(tmp_path / "a.flac", TITLE="Vaa")
    data = f.read_bytes()
    at = data.index(b"title=Vaa") if b"title=Vaa" in data else data.index(b"TITLE=Vaa")
    f.write_bytes(data[:at - 4] + b"\xff\xff\xff\x7f" + data[at:])
    assert read_audio(f)["ok"] is False


MP4 = {"title": "Ponni", "artist": "A;B", "album": "PS", "composer": "ARR", "date": "2022-09-30", "track": "3/6", "disc": "2/2", "lyrics": "la"}


def m4a(path, *args, rate=44100, **tags):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency=440:duration=3:sample_rate={rate}",
                    *(x for k, v in tags.items() for x in ("-metadata", f"{k}={v}")), *args, str(path)], check=True)
    return path


@pytest.mark.parametrize("args,rate,bits", [(["-c:a", "alac", "-sample_fmt", "s32p"], 96000, 24), (["-c:a", "alac", "-sample_fmt", "s16p"], 44100, 16),
                                            (["-c:a", "aac"], 44100, 0), (["-c:a", "aac", "-movflags", "+faststart"], 48000, 0)])
def test_m4a(tmp_path, args, rate, bits):
    r = read_audio(m4a(tmp_path / "01 - x.m4a", *args, rate=rate, **MP4))
    assert (r["title"], r["artist"], r["album"], r["composer"], r["year"], r["track"], r["disc"], r["lyrics"]) == (
        "Ponni", ["A", "B"], "PS", ["ARR"], "2022", 3, 2, "la")
    assert (r["ok"], r["seconds"], r["rate"], r["bits"]) == (True, 3, rate, bits) and r["sound"] > 1000


def test_m4a_with_other_names(tmp_path):
    from mutagen.mp4 import MP4 as Tags
    f = m4a(tmp_path / "01 - x.m4a", "-c:a", "alac")
    tags = Tags(f)
    tags["----:com.apple.iTunes:LYRICIST"] = [b"Vairamuthu"]
    tags["----:com.apple.iTunes:replaygain_track_gain"] = [b"-6.5 dB"]
    tags["tmpo"] = [96]
    tags["covr"] = [bytes(400_000)]
    tags.save()
    r = read_audio(f)
    assert (r["lyricist"], r["gain_track"], r["bpm"], r["title"]) == (["Vairamuthu"], -6.5, 96, "x")


def test_m4a_keeps_the_id_it_had(tmp_path):
    """Before Oli could read these files, their ID came from the size and the first bytes. Hearts and plays are kept under it."""
    f = m4a(tmp_path / "01 - Ponni Nadhi.m4a", "-c:a", "alac")
    data = f.read_bytes()
    was = "f" + hashlib.sha1(str(len(data)).encode() + b"\0" + data[:65536]).hexdigest()[:15]
    assert (read_audio(f)["id"], read_audio(f)["title"]) == (was, "Ponni Nadhi")


def test_m4a_with_cut_tags_still_counts(tmp_path):
    f = m4a(tmp_path / "x.m4a", "-c:a", "alac", **MP4)
    f.write_bytes(f.read_bytes()[:-200])
    assert (read_audio(f)["ok"], read_audio(f)["seconds"], read_audio(f)["title"]) == (True, 3, "x")


def test_damaged_m4a(tmp_path):
    data = m4a(tmp_path / "x.m4a", "-c:a", "alac", **MP4).read_bytes()
    for n, junk in enumerate((b"", data[:7], data[:40], data[:len(data) // 2], b"\0" * 64, data[:4] + b"ftyp" + b"\xff" * 500, data[:24] + b"\0\0\0\x02moov" + data[32:])):
        f = tmp_path / f"0{n} - Bad.m4a"
        f.write_bytes(junk)
        r = read_audio(f)
        assert (r["ok"], r["title"], r["seconds"], r["artist"], len(r["id"])) == (False, "Bad", 0, [], 16), n


def test_missing_file_is_an_os_error(tmp_path):
    with pytest.raises(OSError):
        read_audio(tmp_path / "gone.flac")
