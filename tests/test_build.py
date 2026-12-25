import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import build_player
import scan as scanner
from build_player import build
from test_history import NOON, plays

quiet = {"progress": lambda *_: None}
SCRIPT = Path(build_player.__file__)


def data(root, name="library"):
    text = (root / "_Player" / f"{name}.js").read_text("utf-8")
    return json.loads(text[text.index("=") + 1:].rstrip(";\n"))


def test_albums_and_songs(lib):
    counts = build(lib, **quiet)
    assert (counts["songs"], counts["albums"], counts["unreadable"], counts["no_cover"]) == (9, 4, [], 3)
    aasai = next(a for a in data(lib)["albums"] if a["t"] == "Aasai")
    assert (aasai["p"], aasai["y"], aasai["o"], aasai["by"], aasai["c"], aasai["q"]) == (
        "Tamil/1990s/Aasai (1995)", "1995", "Pyramid", ["Deva"], "cover.jpg", "16-44.1")
    song = aasai["s"][1]
    assert (song["t"], song["f"], song["a"], song["c"], song["n"], song["d"], song["rt"], song["ra"]) == (
        "Meenamma", "02 - s.flac", ["S. P. Balasubrahmanyam", "K. S. Chithra"], ["Deva"], 2, 1, -6, -3)
    assert "k" not in song and "ly" not in song and "x" not in song and "q" not in song
    size = (lib / aasai["p"] / song["f"]).stat().st_size
    assert song["z"] == round(size / 1024) and 0 < song["r"] < size * 8 / 1000


def test_tempo(make_flac, tmp_path):
    make_flac(tmp_path / "A" / "1.flac", freq=300, BPM="124.2")
    make_flac(tmp_path / "A" / "2.flac", freq=400, BPM="0")
    build(tmp_path, **quiet)
    assert [s.get("b") for s in data(tmp_path)["albums"][0]["s"]] == [124, None]


def test_title_falls_back_to_folder(lib):
    build(lib, **quiet)
    assert "A #1; 100% (x)" in [a["t"] for a in data(lib)["albums"]]


def test_song_order(make_flac, tmp_path):
    for name, disc, track in (("a", 2, 1), ("b", 1, 2), ("c", 1, 10), ("d", 1, 1)):
        make_flac(tmp_path / "A" / f"{name}.flac", freq=300 + ord(name), TITLE=name, DISCNUMBER=disc, TRACKNUMBER=track)
    build(tmp_path, **quiet)
    assert [s["t"] for s in data(tmp_path)["albums"][0]["s"]] == ["d", "b", "c", "a"]


def test_mixed_format_and_unreadable(make_flac, tmp_path):
    make_flac(tmp_path / "A" / "1.flac")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=duration=1:sample_rate=48000",
                    str(tmp_path / "A" / "2.flac")], check=True)
    (tmp_path / "A" / "3 - Broken.flac").write_bytes(b"nope")
    counts = build(tmp_path, **quiet)
    album = data(tmp_path)["albums"][0]
    assert album["q"] == "Mixed" and counts["unreadable"] == ["A/3 - Broken.flac"]
    broken = next(s for s in album["s"] if s["f"] == "3 - Broken.flac")
    assert (broken["t"], broken["x"]) == ("Broken", 1)


def test_lyrics_are_separate(lib):
    build(lib, **quiet)
    song = next(s for a in data(lib)["albums"] for s in a["s"] if s["t"] == "Snehithane")
    assert song["ly"] == 1 and data(lib, "lyrics")[song["i"]] == "First line\nSecond line"
    assert "Second line" not in (lib / "_Player/library.js").read_text("utf-8")


def test_awkward_text(library, open_page):
    page = open_page(library)
    titles = page.js("LIBRARY.albums.flatMap(a => a.s.map(s => s.t))")
    assert '</script>\u2028<b>"x"' in titles and page.errors == []
    raw = (library.parent / "_Player/library.js").read_text("utf-8")
    assert "<" not in raw and "\u2028" not in raw
    assert page.js("""new Promise(done => { const a = LIBRARY.albums.find(a => a.p.includes('#'));
        const x = new Audio([...a.p.split('/'), a.s[0].f].map(encodeURIComponent).join('/'));
        x.onloadedmetadata = () => done(x.readyState >= 1); x.onerror = () => done('failed') })""") is True


@pytest.mark.parametrize("fail_on", ["lyrics.js", "library.js"])
def test_outputs_swapped_in(lib, monkeypatch, fail_on):
    build(lib, **quiet)
    before = (lib / "_Player/library.js").read_bytes()
    (lib / "Tamil/1990s/Aasai (1995)/01 - s.flac").unlink()
    real = os.replace

    def broken(src, dst):
        if str(dst).endswith(fail_on):
            raise OSError("no space")
        real(src, dst)
    monkeypatch.setattr(scanner.os, "replace", broken)
    with pytest.raises(OSError):
        build(lib, accept_removals=True, **quiet)
    assert (lib / "_Player/library.js").read_bytes() == before
    assert list(lib.rglob("*.tmp")) == []


def run(lib, *args):
    return subprocess.run([sys.executable, str(SCRIPT), str(lib), *args], capture_output=True, text=True, encoding="utf-8")


def test_command_line(lib):
    done = run(lib)
    assert done.returncode == 0, done.stderr
    assert "9 songs" in done.stdout and "4 albums" in done.stdout


def test_stopped_scan_writes_nothing(lib):
    run(lib)
    before = (lib / "_Player/library.js").read_bytes()
    for f in (lib / "Tamil/1990s/Aasai (1995)").glob("*.flac"):
        f.unlink()
    done = run(lib)
    assert done.returncode == 2 and "--accept-removals" in done.stdout + done.stderr
    assert "Traceback" not in done.stderr
    assert (lib / "_Player/library.js").read_bytes() == before
    assert run(lib, "--accept-removals").returncode == 0


def test_music_untouched(lib):
    def state():
        return {p: (p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes()) for p in lib.rglob("*") if p.suffix in (".flac", ".jpg")}
    before = state()
    build(lib, **quiet)
    build(lib, **quiet)
    assert state() == before


@pytest.fixture
def played(lib):
    """The sample library, with two earlier plays, one of them of a song that is not in it."""
    return plays(lib / "_Player/heard.json", [NOON, "Unnikrishnan", "Pulveli", "C:\\Aasai\\1.flac"], [NOON + 9, "", "Other", "C:\\x.flac"])


def test_heard(lib, played):
    before = played.read_bytes()
    done = build(lib, **quiet)
    pulveli = next(s["i"] for a in data(lib)["albums"] for s in a["s"] if s["t"] == "Pulveli")
    assert data(lib, "info")["heard"] == {pulveli: [NOON]} and data(lib, "info")["lost"] == {"2026": 1}
    assert (done["heard"], done["lost"], done["heard_trouble"]) == (1, 1, "")
    assert played.read_bytes() == before


def test_lost_songs_are_counted_once_a_year(lib):
    """The same song that is not here, played again and again, is one song. The message at the end counts plays."""
    plays(lib / "_Player/heard.json", *[(NOON + n * 86400, "Anu", title, f"C:\\{n}.flac") for n, title in enumerate(["Kanne Kalaimane", "Kannae Kalaimaane", "Kanne Kalaimane", "Third"])])
    done = build(lib, **quiet)
    assert data(lib, "info")["lost"] == {"2026": 2} and done["lost"] == 4


def test_heard_trouble(lib, played):
    """A damaged file is left as it is, and the page keeps what it had."""
    build(lib, **quiet)
    before = data(lib, "info")
    played.write_bytes(played.read_bytes()[:-20])
    damaged = played.read_bytes()
    done = build(lib, **quiet)
    assert done["heard_trouble"] and data(lib, "info") == before and played.read_bytes() == damaged
    assert "earlier plays" in run(lib).stdout


def test_nothing_heard(lib):
    done = build(lib, **quiet)
    assert not {"heard", "lost"} & set(data(lib, "info")) and (done["heard"], done["lost"]) == (0, 0)
    assert not (lib / "_Player/heard.json").exists()


def test_stands_alone():
    """Nothing here needs another player, or speaks of one."""
    folder = SCRIPT.parent
    files = [f for f in folder.rglob("*") if f.suffix in (".py", ".js", ".html", ".css", ".md") and not {"old", "backups"} & set(f.parts)]
    names = "music" + "bee", "sono" + "rant"
    assert len(files) > 40 and [f.name for f in files if any(n in f.read_text("utf-8").lower() for n in names)] == []


def test_preview(lib):
    (lib / "Player.html").write_text("the present page", "utf-8")
    done = run(lib, "--preview")
    assert done.returncode == 0 and "Player-preview.html" in done.stdout
    assert (lib / "Player.html").read_text("utf-8") == "the present page"
    assert (lib / "Player-preview.html").read_text("utf-8") == build_player.page_text()
