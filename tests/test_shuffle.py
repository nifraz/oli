"""Shuffle that spreads people, songs that are skipped, the end of the sleep timer, and two tabs."""
import pytest

from browser import made_up

AASAI = "HD.albums.find(a => a.t === 'Aasai').s"


def song(n, title, by, who, **more):
    return {"i": f"s{n}", "f": f"{n}.flac", "t": title, "a": [who], "c": [by], "n": n, "d": 200, **more}


@pytest.fixture
def many(open_page, tmp_path):
    """400 songs. Half of them are by one composer, and each title is there twice."""
    albums = [{"p": f"Tamil/A{n} (1990)", "t": f"Film {n}", "y": "1990", "by": ["x"],
               "s": [song(n * 10 + k, f"Song {(n * 10 + k) % 200}", "Raja" if k % 2 else f"By {k}", f"Singer {(n + k) % 8}") for k in range(10)]} for n in range(40)]
    p = open_page(made_up(tmp_path / "lib", albums))
    p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}window.said=[];HD.say=t=>said.push(t);1")
    return p


def test_shuffle_spreads(many):
    many.js("HD.setShuffle('songs'); HD.play(HD.songs, 0)")
    q = many.js("HD.state.queue.map(s => [s.t, s.c[0], s.a[0]])")
    assert sorted(q) == sorted(many.js("HD.songs.map(s => [s.t, s.c[0], s.a[0]])"))
    same = sum(a[2] == b[2] for a, b in zip(q[:300], q[1:300]))
    assert same <= 15  # by chance alone it is about 37
    assert all(q[n][0] not in {x[0] for x in q[max(0, n - 60):n]} for n in range(1, 200))


@pytest.fixture
def odd(open_page, tmp_path):
    """odd(songs) opens a library with one album of ordinary songs, or without them, and one of `songs`."""
    def start(*songs, ordinary=6):
        albums = [{"p": "Tamil/A (1990)", "t": "Film", "y": "1990", "by": ["x"], "s": [song(n, f"Song {n}", "Raja", "S") for n in range(ordinary)]}] if ordinary else []
        albums.append({"p": "Tamil/B (1991)", "t": "Other", "y": "1991", "by": ["x"], "s": [song(100 + n, t, "Raja", "S", d=d) for n, (t, d) in enumerate(songs)]})
        p = open_page(made_up(tmp_path / "lib", albums))
        p.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}1")
        return p
    return start


ODD = [("Dialogue 1", 200), ("Song 7 (Karaoke)", 200), ("Love Theme", 200), ("Prelude", 40)]
QUEUE = "HD.state.queue.map(s => s.t).sort()"


@pytest.mark.parametrize("start", ["HD.shuffleAll()", "HD.lookUp('shuffle all songs').acts.find(a => a[1] === 'Shuffle all songs')[3]()"])
def test_shuffle_everything_plays_songs(odd, start):
    """Not dialogues, karaoke, themes and what is very short. The mixes and the DJs leave them out too."""
    page = odd(*ODD, ("Last", 200))
    page.js(start)
    assert page.js(QUEUE) == ["Last", *(f"Song {n}" for n in range(6))] and page.js("HD.state.shuffle") == "songs"


def test_shuffle_a_list_plays_all_of_it(odd):
    page = odd(*ODD)
    page.js("HD.setShuffle('songs'); HD.play(HD.albums.find(a => a.t === 'Other').s, 0)")
    assert page.js(QUEUE) == sorted(t for t, _ in ODD)


def test_shuffle_everything_when_all_is_short(odd):
    page = odd(*ODD, ordinary=0)
    page.js("HD.shuffleAll()")
    assert page.js(QUEUE) == sorted(t for t, _ in ODD)


def test_heard_lately_and_skipped_come_later(many):
    many.js("""(() => { const now = Math.floor(HD.now() / 1000); HD.store.change('log', () => HD.songs.slice(0, 60).map(s => [now - 5000, s.i, 200]));
        HD.store.change('skips', () => Object.fromEntries(HD.songs.slice(60, 100).map(s => [s.i, 9]))) })()""")
    many.js("HD.setShuffle('songs'); HD.play(HD.songs, 200)")
    early = many.js("HD.state.queue.slice(1, 100).filter(s => HD.songs.indexOf(s) < 100).length")
    assert early <= 5  # by chance alone 25


def test_a_skip_counts(library, open_page):
    page = open_page(library)
    page.js(f"HD.play({AASAI}, 0)")
    page.js("Object.defineProperty(HD.audio, 'currentTime', {get: () => 0, configurable: true}); 1")
    page.js("HD.step(1)")
    assert page.js("HD.store.get('skips', {})") == {}  # before two seconds it is only looking for a song


def skipping(page, how):
    """Songs of 200 seconds, heard for 10, then `how`."""
    page.js("HD.play(HD.albums[0].s, 0); let t = 0; const a = HD.audio; Object.defineProperty(a, 'currentTime', {get: () => t, set: v => t = v, configurable: true});"
            "Object.defineProperty(a, 'paused', {get: () => false, configurable: true});"
            f"for (; t < 10; t += .5) a.ontimeupdate(); {how}; 1")


def test_skips_are_kept_and_taken_back(many):
    skipping(many, "HD.step(1)")
    first = many.js("HD.albums[0].s[0].i")
    assert many.js("HD.store.get('skips')") == {first: 1}
    many.js(f"HD.store.change('skips', () => ({{{first}: 3}})); HD.setSource({{kind: 'smart', name: 'Often skipped'}}); 1")
    assert many.js("HD.view.map(r => r.s.i)") == [first]
    assert many.js("HD.exportData().skips") == {first: 3} and many.errors == []


def test_not_a_skip(many):
    skipping(many, "HD.step(1, true)")
    assert many.js("HD.store.get('skips', {})") == {}


@pytest.fixture
def three(library, open_page):
    page = open_page(library)
    page.js("window.heard=[];HD.on('played',s=>heard.push(s.t));window.said=[];HD.say=t=>said.push(t);1")
    return page


def test_after_the_album(three):
    three.js(f"HD.sleep('album'); HD.play([...{AASAI}, ...HD.albums.find(a => a.t === 'Alai Payuthey').s], 1)")
    three.wait("said.some(t => t.startsWith('The sleep timer'))")
    assert three.js("heard") == ["Meenamma", "Shockadikkudhu"] and three.js("HD.audio.paused")


def test_after_some_songs(three):
    three.js(f"HD.sleep('songs', 2); HD.play([...{AASAI}, ...{AASAI}], 0)")
    three.wait("said.some(t => t.startsWith('The sleep timer'))")
    assert three.js("heard") == ["Pulveli", "Meenamma"]


def test_it_gets_quiet(three):
    three.js(f"HD.audio.loop = true; HD.play({AASAI}, 0)")
    three.wait("HD.audio.currentTime > .1")
    three.js("window.v = []; setInterval(() => v.push(HD.audio.volume), 30); HD.sleep(.05)")  # 3 seconds, so 1.5 to fade
    three.wait("HD.audio.paused")
    v = three.js("v")
    assert min(v) < v[0] * .2 and len({round(x, 3) for x in v}) > 5
    three.wait(f"HD.audio.volume === {v[0]}")


def test_two_tabs(library, open_page):
    one = open_page(library)
    one.js(f"HD.audio.loop = true; HD.play({AASAI}, 0)")
    one.wait("!HD.audio.paused && HD.audio.currentTime > 0")
    one.js("window.said=[];HD.say=t=>said.push(t);1")
    two = open_page(library)
    two.js(f"HD.audio.loop = true; HD.play({AASAI}, 1)")
    two.wait("!HD.audio.paused && HD.audio.currentTime > 0")
    one.wait("HD.audio.paused")
    assert one.js("said") == ["Paused, because Oli now plays in another tab."] and not two.js("HD.audio.paused")


def test_the_button_of_the_songs_leaves_the_same_out(odd):
    """Over the whole library it is Shuffle everything. After a search it is what is in the list."""
    page = odd(("Karaoke one", 200), ("Short", 40))
    page.js("window.said = []; HD.say = t => said.push(t); HD.ui.use(1); 1")
    page.click(".pane[data-k=songs] .shuffle")
    assert page.js("HD.state.queue.length") == 6 and page.js("said") == ["Shuffling 6 songs, without karaoke, themes and what is shorter than 100 seconds."]
    page.js("HD.setWords('other'); 1")
    page.click(".pane[data-k=songs] .shuffle")
    assert page.js("HD.state.queue.length") == 2 and page.errors == []
