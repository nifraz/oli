"""The lyrics are searched at the server (sung.py), with the same answers as the page finds by itself."""
import json
import threading

import pytest

import build_web
import serve
import sung
from browser import made_up
from homes import album

WORDS = {
    "a#1": "ஆண்:\nமுன்பே வா என் அன்பே வா\nஊனே வா உயிரே வா\nபட்டுப் பூச்சி போல",
    "a#2": "[00:10.00]Sinna sinna aasai\n[00:14.50]Siragadikka aasai\n[00:20.00]Muthu muthu aasai",
    "b#1": "Kaadhal rojaave\nengae nee engae\n\nkanneer vazhiyudhadi kanne",
    "b#2": "நெஞ்சுக்குள் பெய்திடும் மாமழை\nஞாயிறு என்பது கண்ணாக\nஃபேஷன் க்ஷணம் ௧௨௩",
    "b#3": "",
}
SAMPLES = ["முன்பே வா என் அன்பே வா", "பட்டுப் பூச்சி", "தென்றல் பறக்க பஞ்சு இன்று", "ஞாயிறு ஃபேஷன் க்ஷணம் ௧௨", "Kaadhal kadhal KATHAL", "vaaranam aayiram", "Zhagaram, ksheera — x-ray!", "É.R. Ünni", "ph f ck qu ooee aiyo y", "123 go", "மேகம் கே கேள்"]


@pytest.fixture
def server(tmp_path, monkeypatch):
    """server(True) knows how to look for words, server(False) is one from before"""
    monkeypatch.setenv("OLI_SERVE_QUIET", "1")
    albums = [{**album("Film A", folder="A", songs=2)}, {**album("Film B", folder="B", songs=3)}]
    for a, ids in zip(albums, (["a#1", "a#2"], ["b#1", "b#2", "b#3"])):
        for s, i in zip(a["s"], ids):
            s.update(i=i, ly=1 if WORDS[i] else 0)
    root = made_up(tmp_path / "lib", albums).parent
    (root / "_Player/lyrics.js").write_text("window.LYRICS=" + json.dumps(WORDS), "utf-8")
    build_web.build_web(tmp_path / "web")
    running = []

    def start(knows=True):
        srv = serve.make_server(root, port=0, web_dir=tmp_path / "web", cache_dir=tmp_path / "cache")
        srv.asked = []

        class Handler(srv.RequestHandlerClass):
            def _dispatch(self, head_only=False):
                srv.asked.append(self.path)
                return super()._dispatch(head_only) if knows or not self.path.startswith("/api/sung") else self._send_error(404, "Not found")
        srv.RequestHandlerClass = Handler
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        running.append(srv)
        return srv, f"http://127.0.0.1:{srv.server_address[1]}/"
    yield start
    for srv in running:
        srv.shutdown()
        srv.server_close()


def test_the_same_sounds(server, open_page):
    page = open_page(server()[1])
    page.wait("HD.songs?.length === 5")
    said = page.js(f"{json.dumps(SAMPLES)}.map(t => [HD.latin(t), HD.fold(t), HD.soundsLike(t)])")
    assert said == [[sung.latin(t), sung.fold(t), sung.sounds_like(t)] for t in SAMPLES]


def look(page, text):
    page.set("#q", text)
    page.wait("HD.view.length > 0 && HD.view.some(r => r.s.line_)")
    return page.js("HD.view.map(r => r.s.i)")


@pytest.mark.parametrize("text, song", [("munbe vaa en anbe", "a#1"), ("sirakadika asai", "a#2"), ("kannir valiyuthati", "b#1"), ("enge kadhal", "b#1"), ("மாமழை", "b#2")])
def test_words_are_found_without_the_lyrics(server, open_page, text, song):
    srv, at = server()
    page = open_page(at)
    page.wait("HD.songs?.length === 5")
    assert look(page, text) == [song]
    assert page.js("typeof window.LYRICS") == "undefined" and not any("lyrics.js" in p for p in srv.asked) and page.errors == []


def test_the_line_is_shown(server, open_page):
    page = open_page(server()[1])
    page.wait("HD.songs?.length === 5")
    look(page, "siragadikka")
    assert any("Siragadikka aasai" in t and "[00" not in t for t in page.text(".tr"))


def test_an_older_server(server, open_page):
    """Then the page reads the lyrics itself, as it did before."""
    srv, at = server(False)
    page = open_page(at)
    page.wait("HD.songs?.length === 5")
    assert look(page, "munbe vaa en anbe") == ["a#1"]
    assert any("lyrics.js" in p for p in srv.asked) and page.errors == []


def test_new_lyrics(tmp_path):
    file = tmp_path / "lyrics.js"
    words = sung.Sung(file)
    assert words.find("sinna sinna") is None
    file.write_text('window.LYRICS={"x":"sinna sinna"}', "utf-8")
    assert words.find("chinna chinna") == [["x", 0, "sinna sinna", 0]]
    file.write_text('window.LYRICS={"x":"sinna sinna","y":"la\\nsinna  sinna aasai"}', "utf-8")
    assert [f[:2] for f in words.find("chinna chinna")] == [["x", 0], ["y", 1]]
    assert words.find("") == words.find("la") == []
