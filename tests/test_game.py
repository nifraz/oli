"""Guess the song."""
import pytest

from browser import made_up

ANSWERS = "#game .answer"


def album(n, **more):
    return {"p": f"Tamil/A{n} (1990)", "t": f"Film {n}", "y": "1990", "by": ["Deva"],
            "s": [{"i": f"s{n}{k}", "f": f"{k}.flac", "t": f"Song {n}-{k}", "a": ["Mano"], "c": ["Deva"], "n": k, "d": 200, **more} for k in range(3)]}


@pytest.fixture
def page(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "lib", [album(n) for n in range(6)]))
    p.js("""window.made=[];const A_=window.Audio;window.Audio=function(){const a=new A_();made.push(a);a.on=false;a.play=()=>{a.on=true;setTimeout(()=>{a.onplay?.();a.onplaying?.()});return Promise.resolve()};
        a.pause=()=>{a.on=false;setTimeout(()=>a.onpause?.())};Object.defineProperty(a,'paused',{get:()=>!a.on});a.load=()=>{};Object.defineProperty(a,'src',{get:()=>a.u_,set:v=>{a.u_=v;setTimeout(()=>a.onloadedmetadata?.())}});return a};
        window.said=[];HD.say=t=>said.push(t);HD.game();1""")
    return p


def right(page):
    return page.js(f"[...document.querySelectorAll('{ANSWERS}')].findIndex(b => b.querySelector('b').textContent === HD.byId.get(decodeURIComponent(made[0].u_).match(/A(\\d)/)[1] ? 's' + decodeURIComponent(made[0].u_).match(/A(\\d)/)[1] + decodeURIComponent(made[0].u_).match(/(\\d)\\.flac/)[1] : '').t)")


def test_four_answers_from_four_films(page):
    page.wait("made[0].u_")
    names = page.js(f"[...document.querySelectorAll('{ANSWERS}')].map(b => [b.querySelector('b').textContent, b.querySelector('.m').textContent])")
    assert len(names) == 4 and len({n for n, _ in names}) == 4 and len({f for _, f in names}) == 4
    assert page.js("document.querySelector('#game select').hidden")  # nobody knows any songs yet


def test_right_and_wrong(page):
    page.wait("made[0].u_")
    good = right(page)
    assert good >= 0
    page.click(ANSWERS, good)
    assert page.text("#game .count") == ["1 of 1 right"] and page.text(".right_ .tell_") == ["✓ This one"] and page.text(".wrong_") == []
    page.js("[...document.querySelectorAll('#game .btn')].find(b => b.textContent === 'Next').click()")
    page.wait("made[0].u_ && !document.querySelector('.right_')")
    good = right(page)
    page.click(ANSWERS, (good + 1) % 4)
    assert page.text("#game .count") == ["1 of 2 right"] and page.text(".wrong_ .tell_") == ["✗ Your answer"] and len(page.text(".right_")) == 1
    assert page.js("Object.keys(HD.store.get('plays', {})).length") == 0


def test_five_seconds(page):
    page.js("const old=setTimeout;window.asked=[];window.setTimeout=(f,ms)=>{asked.push(ms);return old(f,ms===5000?50:ms)};1")
    page.click("#game .go")
    page.wait("asked.includes(5000)")
    page.wait("document.querySelector('#game .go').textContent === 'Play five seconds' && made[0].paused")


def test_ends_quiet(page):
    page.click("#game .go")
    page.wait("!made[0].paused")
    page.js("document.querySelector('#game').close()")
    page.wait("made[0].paused")
    assert page.errors == []


def test_too_few_songs(open_page, tmp_path):
    p = open_page(made_up(tmp_path / "small", [album(1, d=60)]))
    p.js("window.said=[];HD.say=t=>said.push(t);HD.game();1")
    assert p.js("said") == ["The game needs at least 4 songs."] and not p.js("document.querySelector('#game').open")
