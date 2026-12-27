"""The build of the panels page: joined sources, small covers."""
from pathlib import Path

import pytest

import build_player
from build_player import build

quiet = {"progress": lambda *_: None}
PAGE = Path(build_player.__file__).with_name("page")


def test_joined_in_order(tmp_path):
    (tmp_path / "page.html").write_text("<meta content='{VERSION}'><style>/*STYLE*/</style><script>/*SCRIPT*/</script>", "utf-8")
    (tmp_path / "style.css").write_text("b{}", "utf-8")
    (tmp_path / "2-b.js").write_text("second();", "utf-8")
    (tmp_path / "1-a.js").write_text("first();", "utf-8")
    text = build_player.page_text(tmp_path)
    assert text.index("b{}") < text.index("first();") < text.index("second();")
    assert text.count("first();") == text.count("second();") == 1 and "/*S" not in text
    assert f"<meta content='{build_player.VERSION}'>" in text


@pytest.mark.parametrize("marker", ["/*STYLE*/", "/*SCRIPT*/", "{VERSION}"])
def test_missing_marker(tmp_path, marker):
    (tmp_path / "page.html").write_text("/*STYLE*/ /*SCRIPT*/ {VERSION}".replace(marker, ""), "utf-8")
    (tmp_path / "style.css").write_text("", "utf-8")
    with pytest.raises(ValueError, match=marker.strip("/*")):
        build_player.page_text(tmp_path)


def test_page_is_written(lib):
    build(lib, **quiet)
    assert (lib / "Player.html").read_text("utf-8") == build_player.page_text(PAGE)
    assert not (lib / "Player-preview.html").exists()


def test_an_older_page_is_kept(lib, tmp_path, monkeypatch):
    """While old/template.html is there, it stays Player.html and the new page goes beside it."""
    (tmp_path / "template.html").write_text("the old page", "utf-8")
    monkeypatch.setattr(build_player, "OLD", tmp_path / "template.html")
    build(lib, **quiet)
    assert (lib / "Player.html").read_text("utf-8") == "the old page"
    assert (lib / "Player-preview.html").read_text("utf-8") == build_player.page_text(PAGE)


def test_finds_the_music_folder(tmp_path):
    here = tmp_path / "music/tools/oli"
    here.mkdir(parents=True)
    assert build_player.music_folder(here) is None
    (tmp_path / "music/_Player").mkdir()
    assert build_player.music_folder(here) == tmp_path / "music"


def test_sources_cannot_end_the_script():
    assert [f.name for f in PAGE.glob("*.js") if "</script" in f.read_text("utf-8").lower()] == []
    assert len(list(PAGE.glob("*.js"))) >= 2
