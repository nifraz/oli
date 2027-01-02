"""The mouse pointer: one rule for all of Oli. What looks like a button, a control or a link has the hand, rows and plain text have the arrow."""
import json

import pytest

# gives what breaks the rule, each once: [what it is, the pointer it has, the one it should have]
LOOK = """(() => {
    const ROW = '.tr,.ah,.qi,.fr,.li,.sg,.fr > .cut,.li > .cut,.res button,#menu > button,#submenu > button', CONTROL = 'button,select,summary,a[href],[role=button],input:is([type=range],[type=checkbox],[type=radio])',
        ORDER = '#barticks > div,.order > div', OWN = {'.opens': 'zoom-in', '.grip': 'grab', '#bigcover button': 'zoom-out', '.sx:not(.still),.hd i': 'col-resize', '.sy:not(.still)': 'row-resize', '.still': 'default', '.live canvas + canvas': 'crosshair'};
    const top = [...document.querySelectorAll('dialog[open]')].at(-1) || document.body, wrong = new Map();
    for (const e of top.querySelectorAll('*')) {
        if (e.closest('svg') || !e.checkVisibility({visibilityProperty: true}) || !e.getBoundingClientRect().width) continue;
        const is = getComputedStyle(e).cursor, own = Object.keys(OWN).find(s => e.matches(s)), says = [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim());
        const want = own ? OWN[own] : e.matches(ROW) || e.disabled || e.matches('label:has(:disabled)') ? 'default' : e.matches(CONTROL) || e.matches('label:has([type=checkbox])') ? 'pointer' : e.matches(ORDER) ? 'grab'
            : e.matches('input,textarea') ? 'text' : e.closest('#story .page') ? 'auto' : e.matches('.pane > header') ? 'default' : says && !e.closest(ROW + ',' + CONTROL + ',label,.opens,' + ORDER + ',.abc,#now') ? 'default' : null;
        if (want && is !== want) wrong.set(e.tagName + (e.id ? '#' + e.id : '') + [...e.classList].map(c => '.' + c).join('') + ' in ' + (e.closest('.pane')?.dataset.k || e.parentElement.closest('[id]')?.id), [is, want]);
    }
    return [...wrong].map(([k, v]) => [k, ...v])})()"""


@pytest.fixture
def page(library, open_page):
    p = open_page(library, width=1700, height=1000)
    p.js("""HD.store.change('lists', () => [{name: 'Mine', songs: []}], []); HD.play(HD.albums[0].s, 0); HD.audio.pause(); HD.about(HD.albums[0].s[0]); 1""")
    return p


def settle(page):
    page.js("new Promise(r => setTimeout(r, 200))")


def test_panels(page):
    found = {}
    for n in range(page.js("document.querySelectorAll('#tabs [role=tab]').length")):
        page.js(f"HD.ui.use({n}); 1")
        settle(page)
        found[n] = page.js(LOOK)
    for k in ("lists", "stats", "meters", "albums", "filter"):
        page.js(f"HD.ui.show('{k}'); 1")
        settle(page)
        found[k] = page.js(LOOK)
    assert not any(found.values()), json.dumps(found, indent=1)


def test_with_the_sound_tools(page):
    page.connect()
    page.js("HD.ui.use(4); 1")
    settle(page)
    assert page.js("document.querySelectorAll('#bands input').length") > 5 and page.js(LOOK) == []


def test_menu_and_palette(page):
    page.js("HD.ui.use(1); 1")
    page.tap(".tr", 2, button="right")
    assert page.js("document.querySelectorAll('#menu button').length") > 5 and page.js(LOOK) == []
    page.press("Escape")
    page.press("k", ctrl=True)
    page.set("#pal input", "a")
    settle(page)
    assert page.js("document.querySelectorAll('#palres button').length") > 5 and page.js(LOOK) == []


def test_settings_and_pages(page):
    found = {}
    page.js("HD.settings('look'); 1")
    settle(page)
    for n in range(page.js("document.querySelectorAll('#set nav button').length")):
        page.js(f"document.querySelectorAll('#set nav button')[{n}].click(); document.querySelectorAll('#set details').forEach(d => d.open = true); 1")
        settle(page)
        found[page.text("#set nav button")[n]] = page.js(LOOK)
    page.press("Escape")
    for name, code in {"help": "document.querySelector('#bh').click()", "year": "HD.openYear()", "journey": "HD.openJourney()", "djs": "HD.openDJs()", "mood": "HD.openMood()", "queues": "HD.openQueues()",
                       "person": "HD.openPerson('deva')", "sing": "HD.sing()"}.items():
        page.js(f"document.querySelectorAll('dialog[open]').forEach(d => d.close()); {code}; 1")
        settle(page)
        assert page.js("document.querySelectorAll('dialog[open]').length") == 1, name
        found[name] = page.js(LOOK)
    assert not any(found.values()), json.dumps(found, indent=1)
