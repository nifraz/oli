import shutil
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


def test_m4a(tmp_path):
    f = raw_flac(tmp_path / "01 - Ponni Nadhi.m4a", "-c:a", "alac")
    r = read_audio(f)
    assert (r["ok"], r["title"], r["id"][0], len(r["id"])) == (False, "Ponni Nadhi", "f", 16)
    copy = tmp_path / "copy.m4a"
    shutil.copy(f, copy)
    assert read_audio(copy)["id"] == r["id"]


def test_missing_file_is_an_os_error(tmp_path):
    with pytest.raises(OSError):
        read_audio(tmp_path / "gone.flac")
