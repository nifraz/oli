"""Small covers, gathered into sheets."""
import json
import os
import sys

import pytest
from PIL import Image

from build_player import build

quiet = {"progress": lambda *_: None}
COLOURS = [(200, 30, 30), (30, 160, 40), (40, 60, 200)]


@pytest.fixture
def make(tmp_path):
    from covers import sheets

    class Make:
        root, out, cache = tmp_path / "music", tmp_path / "out", tmp_path / "covers.json"

        def cover(self, name, colour, size=(300, 200)):
            path = self.root / name / "cover.jpg"
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", size, colour).save(path)
            return f"{name}/cover.jpg"

        def run(self, covers):
            return sheets(self.root, covers, self.out, self.cache)

        def colour(self, slot):
            sheet, at = divmod(slot - 1, 64)
            with Image.open(self.out / f"{sheet}.webp") as im:
                return im.convert("RGB").getpixel((at % 8 * 160 + 80, at // 8 * 160 + 80))
    return Make()


def close(a, b):
    return all(abs(x - y) <= 12 for x, y in zip(a, b))


def test_sheets(make):
    covers = [make.cover(f"a{n}", c) for n, c in enumerate(COLOURS)]
    slots = make.run(covers)
    assert set(slots.values()) == {1, 2, 3} and [f.name for f in make.out.iterdir()] == ["0.webp"]
    with Image.open(make.out / "0.webp") as im:
        assert im.size == (1280, 1280)
    assert all(close(make.colour(slots[c]), want) for c, want in zip(covers, COLOURS))


def test_only_changed_sheets(make):
    covers = [make.cover(f"{n:02}", (n * 3, 90, 90)) for n in range(70)]
    slots = make.run(covers)
    for f in make.out.iterdir():
        os.utime(f, (1, 1))
    assert make.run(covers) == slots and {f.stat().st_mtime for f in make.out.iterdir()} == {1}
    make.cover("69", COLOURS[1], (301, 201))
    assert make.run(covers) == slots
    assert (make.out / "0.webp").stat().st_mtime == 1 and (make.out / "1.webp").stat().st_mtime > 1
    assert close(make.colour(slots[covers[69]]), COLOURS[1])


def test_slots_are_kept_and_reused(make):
    a, b, c = (make.cover(n, k) for n, k in zip("abc", COLOURS))
    old = make.run([a, b, c])
    d = make.cover("d", (250, 250, 0))
    new = make.run([a, c, d])
    assert (new[a], new[c], new[d]) == (old[a], old[c], old[b]) and close(make.colour(new[d]), (250, 250, 0))
    assert close(make.colour(new[a]), COLOURS[0])


def test_missing_sheet_is_made_again(make):
    a = make.cover("a", COLOURS[0])
    make.run([a])
    (make.out / "0.webp").unlink()
    assert close(make.colour(make.run([a])[a]), COLOURS[0])


@pytest.mark.parametrize("junk", ["", "[]", '{"a/cover.jpg": 3}'])
def test_damaged_cache(make, junk):
    a = make.cover("a", COLOURS[0])
    make.cache.write_text(junk, "utf-8")
    assert make.run([a]) == {a: 1}


def test_drive_gone_is_not_a_damaged_cover(make):
    with pytest.raises(OSError):
        make.run(["nowhere/cover.jpg"])


@pytest.mark.parametrize("colour,low,high", [((200, 30, 30), 15, 40), ((0, 128, 128), 185, 205), ((40, 60, 200), 255, 280),
                                             ((128, 128, 128), 0, 0), ((8, 8, 9), 0, 0), ((250, 250, 250), 0, 0)])
def test_light_of_a_cover(colour, low, high):
    from covers import light
    assert low <= light(Image.new("RGB", (160, 160), colour)) <= high


def test_light_is_the_strongest_colour_not_the_average():
    from covers import light
    cover = Image.new("RGB", (160, 160), (20, 20, 22))
    cover.paste((220, 40, 30), (0, 0, 60, 160))
    cover.paste((30, 60, 200), (60, 0, 80, 160))
    assert 15 <= light(cover) <= 40


def test_light_is_remembered(make, monkeypatch):
    import covers
    a, b = make.cover("a", COLOURS[0]), make.cover("b", COLOURS[2])
    make.run([a, b])
    lights = covers.lights(make.cache)
    assert 15 <= lights[a] <= 40 and 255 <= lights[b] <= 280
    monkeypatch.setattr(covers, "light", lambda im: 1 / 0)
    make.run([a, b])
    assert covers.lights(make.cache) == lights


def test_light_of_covers_from_an_older_build(make):
    """Their small covers are on the sheets already, so the images are not read again."""
    from covers import lights
    a, b = make.cover("a", COLOURS[0]), make.cover("b", COLOURS[2])
    slots = make.run([a, b])
    make.cache.write_text(json.dumps({p: v[:3] for p, v in json.loads(make.cache.read_text("utf-8")).items()}), "utf-8")
    os.utime(make.out / "0.webp", (1, 1))
    assert make.run([a, b]) == slots and (make.out / "0.webp").stat().st_mtime == 1
    assert 15 <= lights(make.cache)[a] <= 40 and 255 <= lights(make.cache)[b] <= 280


def albums(root):
    text = (root / "_Player/library.js").read_text("utf-8")
    return json.loads(text[text.index("=") + 1:].rstrip(";\n"))["albums"]


def test_build_numbers_the_covers(lib):
    done = build(lib, **quiet)
    assert [a["t"] for a in albums(lib) if a.get("v")] == ["Aasai"] and done["bad_covers"] == []
    assert [185 <= a["h"] <= 205 for a in albums(lib) if a.get("v")] == [True]  # teal
    assert (lib / "_Player/covers/0.webp").exists() and (lib / "_Player/covers.json").exists()


def test_damaged_cover(lib):
    (lib / "Tamil/2000s/Alai Payuthey (2000)/cover.jpg").write_bytes(b"nope")
    done = build(lib, **quiet)
    assert done["bad_covers"] == ["Tamil/2000s/Alai Payuthey (2000)/cover.jpg"]
    assert [a["t"] for a in albums(lib) if a.get("v")] == ["Aasai"]


def test_without_pillow(lib, monkeypatch, capsys):
    import build_player
    monkeypatch.setitem(sys.modules, "PIL", None)
    monkeypatch.setattr(sys, "argv", ["build_player.py", str(lib)])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **_: None, raising=False)
    assert build_player.main() == 0
    assert "Small covers need Pillow, so the page uses the full images." in capsys.readouterr().out
    assert not any(a.get("v") for a in albums(lib))


def test_cover_in_page(library, open_page):
    page = open_page(library)
    page.js("for (const t of ['Aasai', 'Alai Payuthey']) HD.cover(HD.albums.find(a => a.t === t), 40, document.body).id = t[1]")
    assert "covers/0.webp" in page.js("document.getElementById('a').style.backgroundImage")
    assert page.js("""new Promise(r => { const g = new Image(); g.onload = () => r(g.naturalWidth); g.onerror = () => r(0);
        g.src = document.getElementById('a').style.backgroundImage.slice(5, -2) })""") == 1280
    assert page.text("#a, #l") == ["", "A"] and page.js("document.getElementById('a').offsetWidth") == 40


def test_full_image_when_there_is_no_sheet(library, open_page):
    page = open_page(library)
    page.js("(() => { const a = HD.albums.find(a => a.t === 'Aasai'); delete a.v; HD.cover(a, 40, document.body).id = 'x' })()")
    page.wait("document.querySelector('#x img')?.naturalWidth === 64")
    page.js("(() => { const a = {p: 'gone', c: 'cover.jpg', t: 'Zed'}; HD.cover(a, 40, document.body).id = 'z' })()")
    page.wait("document.querySelector('#z').textContent === 'Z' && !document.querySelector('#z img')")
