"""When songs were last played in MusicBee: its log, matching it to the library, and keeping what it forgets."""
import json
import struct
import time
from datetime import datetime, timezone

import pytest

import history

NOON = 1788696000  # 2026-09-06, 12:00 world time
LOCAL, WORLD = 0, 1


def word(text):
    data, out = text.encode(), b""
    n = len(data)
    while n > 127:
        out += bytes([n & 127 | 128])
        n >>= 7
    return out + bytes([n]) + data


def record(at, singers, title, path, kind=WORLD, type_=2):
    ticks = (at + 62135596800) * 10_000_000
    return bytes([type_]) + struct.pack("<Q", ticks | kind << 62) + word(singers) + word(title) + word(path)


def log(path, *records, cut=0, start=b"\1\0\0\0", end=b"\0"):
    data = start + b"".join(records) + end
    path.write_bytes(data[:len(data) - cut])
    return path


def album(folder, title, *songs):
    return {"p": folder, "t": title, "s": [{"i": i, "f": f"{n:02} - s.flac", "t": t, "a": list(a)} for n, (i, t, *a) in enumerate(songs, 1)]}


def found(albums, singers, title, path):
    """The song that one play is matched to, or None."""
    songs, lost = history.match([(NOON, singers, title, path)], albums, "G:/Music")
    assert bool(songs) != bool(lost)
    assert not lost or lost == [(NOON, singers, title, path)]
    return next(iter(songs), None)


def test_read(tmp_path):
    long = "x" * 200
    file = log(tmp_path / "a.dat", record(NOON, "Dhee; Siva", "முத்த மழை", "G:\\a.flac"),
               record(NOON + 5, "", long, "E:\\cd.ape\0" + "10", type_=32))
    assert history.read_log(file) == [(NOON, "Dhee; Siva", "முத்த மழை", "G:\\a.flac"), (NOON + 5, "", long, "E:\\cd.ape")]
    assert history.read_log(log(tmp_path / "b.dat")) == []


def test_local_time(tmp_path):
    here = datetime(2026, 9, 6, 12)
    as_written = int(here.replace(tzinfo=timezone.utc).timestamp())
    file = log(tmp_path / "a.dat", record(as_written, "", "a", "a", kind=LOCAL))
    assert history.read_log(file)[0][0] == int(here.timestamp())


@pytest.mark.parametrize("damage", [
    {"start": b"\x09\0\0\0"}, {"cut": 1}, {"cut": 9}, {"end": b"\0more"}, {"end": b"\7\0"}, {"at": 315532800}])
def test_damaged(tmp_path, damage):
    at = damage.pop("at", NOON)
    with pytest.raises(ValueError):
        history.read_log(log(tmp_path / "a.dat", record(at, "a", "b", "c.flac"), **damage))


LIBRARY = [
    album("Tamil/Aayutha Ezhuthu (2004)", "Aayutha Ezhuthu", ("ae1", "Jana Gana Mana", "A. R. Rahman", "Karthik")),
    album("Tamil/Hits of Karthik", "Hits of Karthik", ("hk1", "Jana Gana Mana", "Karthik"), ("hk2", "Fanaa", "Yuvan")),
    album("Tamil/Zeta", "Zeta", ("z1", "Jana Gana Mana", "Karthik")),
    album("_Duplicates/Fanaa", "Fanaa", ("d1", "Dol Dol", "Blaaze")),
]


def test_same_file_wins():
    assert found(LIBRARY, "Someone", "Other title", "g:\\MUSIC\\Tamil\\Zeta\\01 - S.flac") == "z1"


def test_film_in_the_folder_name():
    path = "E:\\Tamil 16 bit FLAC\\057. Aaytha Ezhuthu (2004) - Sony\\06 - Jana Gana Mana (Aaytha Ezhuthu).flac"
    assert found(LIBRARY, "", "Jana Gana Mana (Aaytha Ezhuthu)", path) == "ae1"


def test_title_and_singer():
    assert found(LIBRARY, "Yuvan; Someone", "Fanaa", "C:\\Downloads\\x.flac") == "hk2"


def test_title_alone_is_not_enough():
    assert found(LIBRARY, "Someone", "Fanaa", "C:\\Downloads\\x.flac") is None


def test_first_of_several():
    assert found(LIBRARY[::-1], "Karthik", "Jana Gana Mana", "C:\\Downloads\\x.flac") == "ae1"


def test_set_aside_folders_match_by_file_only():
    assert found(LIBRARY, "Blaaze", "Dol Dol", "C:\\Fanaa\\x.flac") is None
    assert found(LIBRARY, "Blaaze", "Dol Dol", "G:\\Music\\_Duplicates\\Fanaa\\01 - s.flac") == "d1"


@pytest.mark.parametrize("here, played, same", [
    ("Yaayi", "Aaya", False), ("நானே", "நீயே", False), ("நா", "நீ", False), ("நீயே", "நீயே", True),
    ("Vaaraayo Vennilave", "Varayo Vennilavae", True), ("Café", "Cafe", True), ("...", "!!!", False), ("(Theme)", "(Song)", False)])
def test_short_and_tamil_titles(here, played, same):
    assert (found([album("A", "A", ("x", here, "Karthik"))], "Karthik", played, "C:\\x.flac") == "x") == same


def test_all_times_of_a_song():
    plays = [(NOON + 9, "Yuvan", "Fanaa", "C:\\x.flac"), (NOON, "Yuvan", "Fanaa", "D:\\y.flac"), (NOON + 1, "", "Unknown", "D:\\z.flac")]
    assert history.match(plays, LIBRARY, "G:/Music") == ({"hk2": [NOON, NOON + 9]}, [plays[2]])


def test_keep(tmp_path):
    file = tmp_path / "heard.json"
    first, later = (NOON, "a", "Song", "C:\\a.flac"), (NOON + 99, "a", "Song", "C:\\a.flac")
    assert history.keep(file, [first]) == [first]
    assert history.keep(file, [later]) == [first, later]  # the log has only the latest play of a file
    moved = (NOON + 99, "a", "Song", "G:\\moved.flac")
    before = file.stat().st_mtime_ns
    assert history.keep(file, [moved]) == [first, later]
    assert history.keep(file, []) == [first, later]
    assert file.stat().st_mtime_ns == before
    assert json.loads(file.read_text("utf-8"))["v"] == 1


@pytest.mark.parametrize("junk", ["", "{", "[]", '{"v":1,"plays":[[1,2]]}', '{"v":1,"plays":3}'])
def test_keep_damaged(tmp_path, junk):
    file = tmp_path / "heard.json"
    file.write_text(junk, "utf-8")
    play = (NOON, "a", "Song", "C:\\a.flac")
    assert history.keep(file, [play]) == [play]
    assert (tmp_path / "heard-damaged.json").read_text("utf-8") == junk
    assert history.keep(file, []) == [play]


def test_finds_the_log(tmp_path, monkeypatch):
    store = tmp_path / "Local/Packages/50072.MusicBee_x/LocalCache/Roaming/MusicBee"
    store.mkdir(parents=True)
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    assert history.find_log() is None
    file = log(store / "ActivityLog.dat")
    assert history.find_log() == file


def test_version_of_a_song():
    albums = [album("Anbe Sivam", "Anbe Sivam", ("o", "Ela Machi Machi", "Kamal"), ("r", "Ela Machi Machi (Reprise)", "Kamal"))]
    assert found(albums, "Kamal", "Ela Machi Machi (Reprise)", "C:\\Anbe Sivam\\x.flac") == "r"
    assert found(albums, "Kamal", "Ela Machi Machi", "C:\\Anbe Sivam\\x.flac") == "o"


def test_song_loose_in_the_top_folder():
    """The album of such songs has no folder."""
    loose = {"t": "", "s": [{"i": "l1", "f": "loose.flac", "t": "Kadhal", "a": ["Unni"]}]}
    assert found([loose, *LIBRARY], "", "x", "G:\\Music\\loose.flac") == "l1"
    assert found([loose, *LIBRARY], "Unni", "Kadhal", "E:\\Old\\1.mp3") == "l1"


@pytest.mark.parametrize("wrong", [315532800, int(time.time()) + 2 * 86400])
def test_one_impossible_time(tmp_path, wrong):
    """From a day when the computer's clock was wrong. The other plays are still good."""
    file = log(tmp_path / "a.dat", record(wrong, "a", "b", "c.flac"), record(NOON, "a", "x", "y.flac"))
    assert history.read_log(file) == [(NOON, "a", "x", "y.flac")]


@pytest.mark.parametrize("here,played", [("Paadu Paadu", "Appadipodu"), ("Vaanile", "Vennila"), ("Theme 11", "Theme 1"), ("Minnale", "Manila")])
def test_other_songs_with_the_same_consonants(here, played):
    library = [album("Tamil/X", "X", ("x", here, "Karthik"))]
    assert found(library, "Karthik", played, "E:\\Old\\1.mp3") is None


@pytest.mark.parametrize("here,played", [("Aayutha Kanave", "Aaytha Kanavae"), ("Munbe Vaa", "Munbae Vaa"), ("Kadhal Vandhale", "Kaadhal Vandhaale"), ("Poongatrile", "Poongaatrile (Sad)")])
def test_other_spellings_still_match(here, played):
    library = [album("Tamil/X", "X", ("x", here, "Karthik"))]
    assert found(library, "Karthik", played, "E:\\Old\\1.mp3") == "x"
