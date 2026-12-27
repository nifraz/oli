import json
import os
import shutil

import pytest

import scan as scanner
from scan import ScanStopped, scan

quiet = {"progress": lambda *_: None}


@pytest.fixture
def lib(tmp_path):
    root = tmp_path / "lib"
    root.mkdir()
    return root


@pytest.fixture
def many(make_flac, lib, tmp_path):
    """40 songs with different audio, made by copying one and changing its checksum."""
    data = bytearray(make_flac(tmp_path / "one.flac", TITLE="S").read_bytes())
    for n in range(40):
        data[26:42] = bytes([n + 1]) * 16
        p = lib / "Tamil" / f"A{n // 10}" / f"{n:02}.flac"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    return lib


def paths(records):
    return sorted(r["path"] for r in records)


def test_lists_audio_only(make_flac, lib, tmp_path):
    src = make_flac(tmp_path / "s.flac")
    for rel in ("Tamil/A/1.flac", "Tamil/A/2.M4A", "Tamil/A/x.jpg", "_Duplicates/B/1.flac", "db/1.flac", "docs/1.flac",
                "scripts/1.flac", "tamildb/1.flac", "logs/1.flac", "_Player/1.flac", ".hidden/1.flac",
                "Tamil/.x/1.flac", "Tamil/db/1.flac"):
        (lib / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, lib / rel)
    assert paths(scan(lib, tmp_path / "c.json", **quiet)) == [
        "Tamil/A/1.flac", "Tamil/A/2.M4A", "Tamil/db/1.flac", "_Duplicates/B/1.flac"]


@pytest.mark.parametrize("files,want", [(["folder.jpg", "Cover.PNG"], "Cover.PNG"), (["Folder.webp"], "Folder.webp"),
                                        (["back.jpg"], ""), (["cover.jpeg"], "cover.jpeg")])
def test_cover(make_flac, lib, tmp_path, files, want):
    make_flac(lib / "A" / "1.flac")
    for name in files:
        (lib / "A" / name).write_bytes(b"x")
    assert scan(lib, tmp_path / "c.json", **quiet)[0]["cover"] == want


def test_second_run_reads_nothing(many, tmp_path, monkeypatch):
    first = scan(many, tmp_path / "c.json", **quiet)
    calls = []
    real = scanner.read_audio
    monkeypatch.setattr(scanner, "read_audio", lambda p: calls.append(p) or real(p))
    assert scan(many, tmp_path / "c.json", **quiet) == first
    assert calls == []
    os.utime(many / "Tamil/A0/03.flac", (1, 1))
    scan(many, tmp_path / "c.json", **quiet)
    assert len(calls) == 1


@pytest.mark.parametrize("new", ["sound", "language"])
def test_songs_read_by_an_earlier_oli_are_read_again(many, tmp_path, monkeypatch, new):
    """It did not know the bitrate or the language yet."""
    cache = tmp_path / "c.json"
    monkeypatch.setattr(scanner, "created", lambda stat: 1000)
    first = scan(many, cache, **quiet)
    kept = json.loads(cache.read_text("utf-8"))
    for entry in kept["files"].values():
        del entry["song"][new]
    cache.write_text(json.dumps(kept), "utf-8")
    monkeypatch.setattr(scanner, "created", lambda stat: 9000)
    assert scan(many, cache, **quiet) == first  # with the date they were added


def test_songs_that_could_not_be_read_are_tried_again_once(lib, tmp_path, monkeypatch):
    """After an update Oli may read files that it could not read before. They keep their date."""
    cache = tmp_path / "c.json"
    (lib / "1.m4a").write_bytes(b"not a song")
    monkeypatch.setattr(scanner, "created", lambda stat: 1000)
    first = scan(lib, cache, **quiet)
    kept = json.loads(cache.read_text("utf-8"))
    del kept["files"]["1.m4a"]["reader"]  # as an earlier Oli left it
    cache.write_text(json.dumps(kept), "utf-8")
    calls, real = [], scanner.read_audio
    monkeypatch.setattr(scanner, "read_audio", lambda p: calls.append(p) or real(p))
    monkeypatch.setattr(scanner, "created", lambda stat: 9000)
    assert scan(lib, cache, **quiet) == scan(lib, cache, **quiet) == first
    assert len(calls) == 1


def test_added_is_remembered(make_flac, lib, tmp_path, monkeypatch):
    old = make_flac(lib / "A" / "1.flac", TITLE="Old")
    monkeypatch.setattr(scanner, "created", lambda stat: 1000)
    assert scan(lib, tmp_path / "c.json", **quiet)[0]["added"] == 1000
    old.unlink()
    make_flac(lib / "B" / "2.flac", TITLE="New")
    monkeypatch.setattr(scanner, "created", lambda stat: 9000)
    got = scan(lib, tmp_path / "c.json", **quiet)[0]
    assert (got["title"], got["path"], got["added"]) == ("New", "B/2.flac", 1000)


def test_stops_when_many_vanish(many, tmp_path):
    cache = tmp_path / "c.json"
    scan(many, cache, **quiet)
    before = cache.read_bytes()
    for n in range(3):
        (many / f"Tamil/A0/{n:02}.flac").unlink()
    with pytest.raises(ScanStopped, match="3 of 40"):
        scan(many, cache, **quiet)
    assert cache.read_bytes() == before
    assert len(scan(many, cache, accept_removals=True, **quiet)) == 37


def test_a_few_removals_are_fine(many, tmp_path):
    scan(many, tmp_path / "c.json", **quiet)
    for n in range(2):
        (many / f"Tamil/A0/{n:02}.flac").unlink()
    assert len(scan(many, tmp_path / "c.json", **quiet)) == 38


def test_moved_is_not_vanished(many, tmp_path):
    scan(many, tmp_path / "c.json", **quiet)
    (many / "Tamil/A0").rename(many / "Tamil/Elsewhere")
    assert len(scan(many, tmp_path / "c.json", **quiet)) == 40


def test_stops_on_unreadable_folder(many, tmp_path, monkeypatch):
    real = os.scandir

    def broken(path):
        if str(path).endswith("A2"):
            raise OSError("device not ready")
        return real(path)
    monkeypatch.setattr(scanner.os, "scandir", broken)
    with pytest.raises(ScanStopped, match="A2"):
        scan(many, tmp_path / "c.json", **quiet)


def test_stops_when_a_file_cannot_be_read_but_keeps_progress(many, tmp_path, monkeypatch):
    real, calls = scanner.read_audio, []

    def broken(path):
        calls.append(path)
        if len(calls) == 31:
            raise OSError("device not ready")
        return real(path)
    monkeypatch.setattr(scanner, "read_audio", broken)
    with pytest.raises(ScanStopped):
        scan(many, tmp_path / "c.json", **quiet)
    calls.clear()
    calls.extend([None] * 40)
    assert len(scan(many, tmp_path / "c.json", **quiet)) == 40
    assert len(calls) == 50


def test_missing_root(tmp_path):
    with pytest.raises(ScanStopped):
        scan(tmp_path / "gone", tmp_path / "c.json", **quiet)


@pytest.mark.parametrize("junk", ["", "{", "[]", '{"v": 1, "files": {"a": 3}}'])
def test_damaged_cache(many, tmp_path, junk):
    (tmp_path / "c.json").write_text(junk)
    assert len(scan(many, tmp_path / "c.json", **quiet)) == 40
