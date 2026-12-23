"""What the build adds beside the songs: equaliser presets, film details, more lyrics."""
import json

import pytest

import info
from build_player import build

quiet = {"progress": lambda *_: None}


def preset(folder, name, values, bands=None, **change):
    lines = ["[Equalizer]", "LeftPreamp=0.0"] + [f"{side}{n}={v}" for n, v in enumerate(values, 1) for side in ("Left", "Right")]
    folder.mkdir(exist_ok=True)
    (folder / f"{name}.sde").write_text("\n".join([*lines, f"Bands={bands or len(values)}"]), "utf-8")


def data(root):
    text = (root / "_Player/info.js").read_text("utf-8")
    assert text.startswith("window.INFO=")
    return json.loads(text[text.index("=") + 1:].rstrip(";\n"))


def test_presets(tmp_path):
    folder = tmp_path / "Equaliser"
    fifteen, ten = [round(2 - n * .3, 1) for n in range(15)], [5.9, 4.8, 1.5, -1.8, -4.6, -1.1, 2.6, 5.5, 6.6, 7]
    preset(folder, "KZ AS16 Pro", fifteen)
    preset(folder, "Rock", ten)
    preset(folder, "Cut short", ten[:7], bands=10)
    preset(folder, "Words", [1] * 9 + ["loud"])
    preset(folder, "Seven", [1] * 7)
    preset(folder, "Too loud", [40, -40] * 5)
    (folder / "Noise.sde").write_bytes(bytes(range(256)))
    good, bad = info.presets(folder)
    assert good == {"KZ AS16 Pro": fifteen, "Rock": ten, "Too loud": [15, -15] * 5}
    assert sorted(bad) == ["Cut short", "Noise", "Seven", "Words"]


def test_presets_are_in_the_page_data(lib, tmp_path, monkeypatch):
    monkeypatch.setattr(info, "PRESETS", lambda: tmp_path / "Equaliser")
    preset(tmp_path / "Equaliser", "Rock", [1] * 10)
    preset(tmp_path / "Equaliser", "Bad", [1] * 3)
    done = build(lib, **quiet)
    assert data(lib)["presets"] == {"Rock": [1] * 10} and done["bad_presets"] == ["Bad"]
    monkeypatch.setattr(info, "PRESETS", lambda: None)  # on another computer the presets of the last build stay
    build(lib, **quiet)
    assert data(lib)["presets"] == {"Rock": [1] * 10}


@pytest.mark.parametrize("junk", ["", "window.INFO={", "window.INFO=[];"])
def test_damaged_data_of_the_last_build(lib, junk):
    build(lib, **quiet)
    (lib / "_Player/info.js").write_text(junk, "utf-8")
    build(lib, **quiet)
    assert data(lib)["presets"] == {}
