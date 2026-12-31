"""Lyrics from LRCLIB, at a server that stands in for it, and only when somebody asked for that."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

import pytest

from homes import album, at_home, pretend  # noqa: F401

TIMES = "\n".join(f"[00:{n * 10:02d}.00] Sung line {n}" for n in range(1, 6))
SONG = "Tamil/Roja#1"


def record(title="Roja 1", artist="Singer", film="Roja (Original Motion Picture Soundtrack)", seconds=200, synced=TIMES, plain="Sung line 1\nSung line 2"):
    return {"trackName": title, "artistName": artist, "albumName": film, "duration": seconds, "syncedLyrics": synced, "plainLyrics": plain, "instrumental": False}


@pytest.fixture
def lrclib():
    """lrclib.got holds the questions, lrclib.has what it answers, or a status"""
    class Fake(BaseHTTPRequestHandler):
        def do_GET(self):
            srv.got.append(dict(parse_qsl(urlsplit(self.path).query)))
            raw = json.dumps(srv.has if isinstance(srv.has, list) else []).encode()
            self.send_response(srv.has if isinstance(srv.has, int) else 200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *_):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    srv.got, srv.has = [], [record()]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()


@pytest.fixture
def page(at_home, lrclib):
    p = at_home([album("Roja", "1992")])
    ready(p, lrclib)
    return p


def ready(page, lrclib):
    pretend(page)
    page.js(f"HD.lrclib.at = 'http://127.0.0.1:{lrclib.server_address[1]}'; HD.lrclib.after = 50; HD.ui.show('lyrics'); HD.play(HD.albums[0].s, 0); 1")


def lines(page):
    return page.js("[...document.querySelectorAll('#lyr .line')].map(e => e.textContent)")


def test_nothing_is_asked_by_itself(page, lrclib):
    page.wait("document.querySelector('#lyr').textContent.includes('This song has no lyrics.')")
    page.js("new Promise(r => setTimeout(r, 400))")
    assert lrclib.got == []


def test_only_this_song(page, lrclib):
    page.js("[...document.querySelectorAll('#lyr .btn')].find(b => b.textContent.startsWith('Look')).click(); 1")
    page.js("[...document.querySelectorAll('#dlg button')].find(b => b.textContent === 'Only this song').click(); 1")
    page.wait("document.querySelectorAll('#lyr .line').length === 5")
    assert lines(page)[0].strip() == "Sung line 1" and lrclib.got == [{"track_name": "Roja 1", "album_name": "Roja"}]
    page.js("HD.step(1); new Promise(r => setTimeout(r, 400))")
    assert len(lrclib.got) == 1


def test_always_and_kept(page, lrclib):
    page.js("HD.setLrclib(true); 1")
    page.wait("document.querySelectorAll('#lyr .line').length === 5")
    page.reload()
    ready(page, lrclib)
    page.wait("document.querySelectorAll('#lyr .line').length === 5")
    assert len(lrclib.got) == 1 and page.errors == []


def test_nothing_there_is_remembered(page, lrclib):
    lrclib.has = []
    page.js("HD.setLrclib(true); 1")
    page.wait("document.querySelector('#lyr').textContent.includes('LRCLIB has none')")
    asked = len(lrclib.got)
    page.js("HD.step(1); HD.step(-1); 1")
    page.reload()
    ready(page, lrclib)
    page.wait("document.querySelector('#lyr').textContent.includes('LRCLIB has none')")
    assert [g["track_name"] for g in lrclib.got[asked:]].count("Roja 1") == 0


def test_no_answer(page, lrclib):
    lrclib.has = 503
    page.js("HD.setLrclib(true); 1")
    page.wait("document.querySelector('#lyr').textContent.includes('gives no answer')")
    lrclib.has = [record()]
    page.js("[...document.querySelectorAll('#lyr .btn')].find(b => b.textContent === 'Try again').click(); 1")
    page.wait("document.querySelectorAll('#lyr .line').length === 5")


def test_removed_again(page, lrclib):
    page.js("HD.lookForWords(HD.albums[0].s[0])")
    page.wait("document.querySelectorAll('#lyr .line').length === 5")
    page.js("document.querySelector('.pane[data-k=lyrics] .more').click(); [...document.querySelectorAll('#menu button')].find(b => b.textContent.includes('Remove what came')).click(); 1")
    page.wait("document.querySelector('#lyr').textContent.includes('This song has no lyrics.')")
    assert page.js("HD.byId.get('Tamil/Roja#1').ly") == 0 and page.errors == []


@pytest.mark.parametrize("found, right", [
    (record(), "timed"),
    (record(artist="Someone Else"), "timed"),            # the film is right
    (record(film="Hits of 1992"), "timed"),              # the singer is right
    (record(film="Hits of 1992", artist="Else"), None),  # only the title is
    (record(title="Another Song"), None),
    (record(seconds=209), "plain"),                      # another cut: the words are the same, the times are not
    (record(seconds=209, plain=None), None),
    (record(synced=None), "plain"),
])
def test_which_is_right(page, found, right):
    best = page.js(f"HD.lrcBest(HD.albums[0].s[0], [{json.dumps(found)}])")
    assert (best and ("timed" if best["timed"] else "plain")) == right


def test_the_best_of_many(page):
    many = [record(seconds=203), record(synced=None), record(seconds=200, synced=TIMES + "\n[01:10.00] End")]
    assert page.js(f"HD.lrcBest(HD.albums[0].s[0], {json.dumps(many)}).text.endsWith('End')")


# ---- a song without lyrics has more to show ----

def test_the_story_of_the_film(at_home):
    page = at_home([album("Roja", "1992")], films=[("Roja", "1992-08-15")])
    folder = page.html.parent / "_Player"
    info = json.loads((folder / "info.js").read_text("utf-8").removeprefix("window.INFO="))
    info["films"]["0"]["w"] = 1
    (folder / "info.js").write_text("window.INFO=" + json.dumps(info), "utf-8")
    (folder / "story.js").write_text("window.STORY=" + json.dumps({"0": ["Roja (film)", [[2, "", "Roja is a film of 1992."], [2, "Plot", "Rishi goes to Kashmir."]]]}), "utf-8")
    page.reload()
    pretend(page)
    page.js("HD.ui.show('lyrics'); HD.play(HD.albums[0].s, 0); 1")
    page.wait("document.querySelector('#lyr .tale h3')?.textContent === 'The film: Roja'")
    assert "Rishi goes to Kashmir." in page.text("#lyr")[0]
    page.js("[...document.querySelectorAll('#lyr .tale .btn')].at(-1).click(); 1")
    page.wait("document.querySelector('#story').open")
    assert page.errors == []


def test_words_of_another_version(at_home):
    a, b = album("Roja", "1992"), album("Roja", "1992", folder="Tamil/Roja again")
    b["s"][0]["ly"] = 1
    page = at_home([a, b])
    (page.html.parent / "_Player/lyrics.js").write_text("window.LYRICS=" + json.dumps({"Tamil/Roja again#1": "First words\nSecond words"}), "utf-8")
    pretend(page)
    page.js("HD.ui.show('lyrics'); HD.play(HD.albums.find(a => a.p === 'Tamil/Roja').s, 0); 1")
    page.js("[...document.querySelectorAll('#lyr .btn')].find(b => b.textContent.startsWith('Words of')).click(); 1")
    page.wait("document.querySelector('#lyr').textContent.includes('Second words')")
    assert "From another version" in page.text("#lyr")[0]
