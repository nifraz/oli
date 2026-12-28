"""Plays that go to ListenBrainz, at a server that stands in for it, and only when somebody asked for that."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"


@pytest.fixture
def brainz():
    """brainz.got holds what came, brainz.answer(path, body) may give another status."""
    class Fake(BaseHTTPRequestHandler):
        def _answer(self, body=None):
            token, status, said = self.headers.get("Authorization"), 200, {"status": "ok"}
            srv.got.append((self.command, self.path, token, body))
            if self.path == "/1/validate-token":
                good = token == "Token good"
                said, status = {"valid": good, **({"user_name": "asha"} if good else {})}, 200 if good else 401
            elif srv.answer:
                status = srv.answer(body)
            raw = json.dumps(said).encode()
            self.send_response(status)
            self._cors()
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _cors(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")

        def do_OPTIONS(self):
            self.send_response(200)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            self._answer()

        def do_POST(self):
            self._answer(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))

        def log_message(self, *_):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    srv.got, srv.answer = [], None
    srv.sent = lambda: [b for m, p, t, b in srv.got if p == "/1/submit-listens"]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def page(library, open_page, brainz):
    p = open_page(library)
    p.js(f"HD.brainzSite.at = 'http://127.0.0.1:{brainz.server_address[1]}'; window.said = []; HD.say = (...t) => said.push(t[0]); HD.ask = async () => window.token; HD.audio.muted = true; 1")
    return p


def play(page, i=0):
    """Until it counts as played."""
    n = page.js("HD.store.get('log', []).length")
    page.js(f"HD.play({AASAI}, {i}); 1")
    page.wait(f"HD.store.get('log', []).length > {n}")
    page.js("HD.audio.pause(); 1")


def sign_in(page):
    page.js("window.token = 'good'; HD.askBrainz()")
    assert page.js("said.at(-1)") == "Your plays go to asha from now on."


def test_nothing_goes_out_unless_asked(page, brainz):
    play(page)
    page.js("new Promise(r => setTimeout(r, 300))")
    assert brainz.got == [] and page.js("HD.store.get('brainzwait', []).length") == 0


def test_a_play_is_sent(page, brainz):
    sign_in(page)
    play(page)
    page.wait("HD.store.get('brainzwait', []).length === 0 && HD.store.get('log').length === 1")
    [body] = brainz.sent()
    title, singers = page.js(f"(s => [s.t, s.a])({AASAI}[0])")
    [listen] = body["payload"]
    assert body["listen_type"] == "single" and listen["listened_at"] == page.js("HD.store.get('log')[0][0]")
    data = listen["track_metadata"]
    assert [data["track_name"], data["release_name"], data["artist_name"]] == [title, "Aasai", page.js(f"{AASAI}[0].a.join(', ')")] and singers
    assert data["additional_info"]["submission_client"] == "Oli" and set(data["additional_info"]) == {"media_player", "submission_client", "submission_client_version", "duration_ms"}
    assert all(t == "Token good" for _, _, t, _ in brainz.got)
    # the token is in no file that leaves the browser
    assert "good" not in json.dumps(page.js("HD.exportData()"))
    # and it stops when asked to
    page.js("HD.askBrainz(); 1")
    page.click("#dlg .row button")
    page.wait('HD.brainz() === null')
    play(page, 1)
    page.js("new Promise(r => setTimeout(r, 300))")
    assert len(brainz.sent()) == 1


def test_a_wrong_token(page, brainz):
    page.js("window.token = 'bad'; HD.askBrainz()")
    assert page.js("said.at(-1)") == "ListenBrainz does not know this token." and page.js("HD.brainz()") is None


def test_plays_wait_while_it_is_away(page, brainz):
    sign_in(page)
    brainz.answer = lambda body: 503
    play(page)
    play(page, 1)
    page.wait("HD.store.get('brainzwait', []).length === 2")
    brainz.answer = None
    page.js("dispatchEvent(new Event('online')); 1")
    page.wait("HD.store.get('brainzwait', []).length === 0")
    assert brainz.sent()[-1]["listen_type"] == "import" and len(brainz.sent()[-1]["payload"]) == 2


def test_one_bad_play_does_not_hold_the_others(page, brainz):
    sign_in(page)
    bad = page.js(f"{AASAI}[0].t")
    brainz.answer = lambda body: 400 if any(x["track_metadata"]["track_name"] == bad for x in body["payload"]) else 200
    page.js("HD.store.put('brainzwait', ['%s', 'Other'].map((track_name, i) => ({listened_at: 1700000000 + i, track_metadata: {artist_name: 'A', track_name}}))); HD.sendListens()" % bad)
    assert page.js("HD.store.get('brainzwait')") == [] and [len(b["payload"]) for b in brainz.sent()] == [2, 1, 1]


def test_a_token_that_was_taken_back(page, brainz):
    sign_in(page)
    brainz.answer = lambda body: 401
    play(page)
    page.wait("HD.brainz().refused === true")
    assert page.js("HD.store.get('brainzwait').length") == 1
    brainz.answer = None
    sign_in(page)
    page.wait("HD.store.get('brainzwait').length === 0")
