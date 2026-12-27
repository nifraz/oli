"""Songs you played before Oli: reading them, and matching them to the library."""
import json
import time

import pytest

import history

NOON = 1788696000  # 2026-09-06, 12:00 world time


def plays(file, *list_):
    """The file with earlier plays: when, singers, title, path."""
    file.parent.mkdir(exist_ok=True)
    file.write_text(json.dumps({"v": 1, "plays": list_}, ensure_ascii=False), "utf-8")
    return file


def album(folder, title, *songs):
    return {"p": folder, "t": title, "s": [{"i": i, "f": f"{n:02} - s.flac", "t": t, "a": list(a)} for n, (i, t, *a) in enumerate(songs, 1)]}


def found(albums, singers, title, path):
    """The song that one play is matched to, or None."""
    songs, lost = history.match([(NOON, singers, title, path)], albums, "G:/Music")
    assert bool(songs) != bool(lost)
    assert not lost or lost == [(NOON, singers, title, path)]
    return next(iter(songs), None)


def test_read(tmp_path):
    file = plays(tmp_path / "heard.json", [NOON + 5, "", "x" * 200, "E:\\cd.ape"], [NOON, "Dhee; Siva", "முத்த மழை", "G:\\a.flac"])
    assert history.read(file) == [(NOON, "Dhee; Siva", "முத்த மழை", "G:\\a.flac"), (NOON + 5, "", "x" * 200, "E:\\cd.ape")]
    assert history.read(plays(tmp_path / "none.json")) == [] == history.read(tmp_path / "not there.json")


@pytest.mark.parametrize("junk", ["", "{", "[]", '{"v":1,"plays":[[1,2]]}', '{"v":1,"plays":3}', '{"v":1,"plays":[["x","a","b","c"]]}'])
def test_damaged(tmp_path, junk):
    file = tmp_path / "heard.json"
    file.write_text(junk, "utf-8")
    with pytest.raises(ValueError):
        history.read(file)
    assert file.read_text("utf-8") == junk  # it is the only copy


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


def test_version_of_a_song():
    albums = [album("Anbe Sivam", "Anbe Sivam", ("o", "Ela Machi Machi", "Kamal"), ("r", "Ela Machi Machi (Reprise)", "Kamal"))]
    assert found(albums, "Kamal", "Ela Machi Machi (Reprise)", "C:\\Anbe Sivam\\x.flac") == "r"
    assert found(albums, "Kamal", "Ela Machi Machi", "C:\\Anbe Sivam\\x.flac") == "o"


def test_song_loose_in_the_top_folder():
    """The album of such songs has no folder."""
    loose = {"t": "", "s": [{"i": "l1", "f": "loose.flac", "t": "Kadhal", "a": ["Unni"]}]}
    assert found([loose, *LIBRARY], "", "x", "G:\\Music\\loose.flac") == "l1"
    assert found([loose, *LIBRARY], "Unni", "Kadhal", "E:\\Old\\1.mp3") == "l1"


@pytest.mark.parametrize("wrong", [315532800, int(time.time()) + 2 * 86400], ids=["past", "future"])  # a name with the time in it would differ between workers
def test_one_impossible_time(tmp_path, wrong):
    """From a day when the computer's clock was wrong. The other plays are still good."""
    file = plays(tmp_path / "a.json", [wrong, "a", "b", "c.flac"], [NOON, "a", "x", "y.flac"])
    assert history.read(file) == [(NOON, "a", "x", "y.flac")]


@pytest.mark.parametrize("here,played", [("Paadu Paadu", "Appadipodu"), ("Vaanile", "Vennila"), ("Theme 11", "Theme 1"), ("Minnale", "Manila")])
def test_other_songs_with_the_same_consonants(here, played):
    library = [album("Tamil/X", "X", ("x", here, "Karthik"))]
    assert found(library, "Karthik", played, "E:\\Old\\1.mp3") is None


@pytest.mark.parametrize("here,played", [("Aayutha Kanave", "Aaytha Kanavae"), ("Munbe Vaa", "Munbae Vaa"), ("Kadhal Vandhale", "Kaadhal Vandhaale"), ("Poongatrile", "Poongaatrile (Sad)")])
def test_other_spellings_still_match(here, played):
    library = [album("Tamil/X", "X", ("x", here, "Karthik"))]
    assert found(library, "Karthik", played, "E:\\Old\\1.mp3") == "x"
