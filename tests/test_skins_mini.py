"""The mini player wears the skin of the page."""
import pytest

from test_mini import CLIPPED, W, opened, page, sized  # noqa: F401


@pytest.mark.parametrize("name", ["oli", "glass", "radio", "cassette", "kolam", "book", "silk", "amp", "text", "nine", "own"])
def test_mini_player_in_a_skin(page, name):  # noqa: F811
    mini = opened(page)
    page.js("HD.whole.learn(HD.songs.find(s => s.t === 'Pulveli'), {v: 2, wave: Array.from({length: 2000}, (_, i) => 60 + i % 190)}); 1")
    page.js(f"HD.skin('{name}')")
    same = "[document.documentElement, w.documentElement].map(e => { const s = getComputedStyle(e); return [s.fontFamily, e.dataset.shape, e.dataset.prog, s.getPropertyValue('--rad'), s.color].join() })"
    assert len(set(page.js(same))) == 1
    for size in ((320, 52), (380, 150), (320, 560), (320, 130)):
        sized(page, mini, *size)
        assert page.js(CLIPPED) == [], size
        if size[1] > 110:
            assert page.js("(() => { const c = w.querySelector('.prog canvas'); return w.querySelector('.prog').classList.contains('on') && c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x) })()"), size
    if name == "cassette":
        assert page.js("[...w.querySelectorAll('.reel')].map(e => [e.offsetWidth > 4, w.defaultView.getComputedStyle(e).animationPlayState])") == [[True, "running"]] * 2
    assert page.errors == [] and mini.errors == []
