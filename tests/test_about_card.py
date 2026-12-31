"""The card about a person, a film or an album, when the pointer rests on its name. Wikipedia is never asked by a test: what it answers is made up here."""
import json

import pytest

from browser import made_up
from test_person import ALBUMS, FILM, STORY

CARD = "#aboutcard"
PIC = "https://thumb.wikimedia.org/x.png"
WIKI = {
    "S._Janaki": {"type": "standard", "title": "S. Janaki", "description": "Indian playback singer", "extract": "S. Janaki is an Indian <b>playback</b> singer.",
                  "thumbnail": {"source": PIC}, "content_urls": {"desktop": {"page": "https://en.wikipedia.org/wiki/S._Janaki"}}},
    "Mano": {"type": "disambiguation", "title": "Mano", "extract": "Mano may refer to:"},
    "Mano_(singer)": {"type": "standard", "title": "Mano (singer)", "description": "Indian singer", "extract": "Mano is a singer."},
    "Later_(1990_film)": {"type": "standard", "title": "Later", "description": "1990 Indian film", "extract": "Later is a film.", "thumbnail": {"source": PIC}},
    "Vaali": {"type": "standard", "title": "Vaali", "description": "1999 film directed by S. J. Suryah", "extract": "Vaali is a film with songs by a lyricist and poet."},
}


@pytest.fixture
def page(open_page, tmp_path):
    html = made_up(tmp_path / "lib", ALBUMS)
    (html.parent / "_Player/info.js").write_text("window.INFO=" + json.dumps(FILM), "utf-8")
    (html.parent / "_Player/story.js").write_text("window.STORY=" + json.dumps(STORY), "utf-8")
    p = open_page(html)
    p.js("""for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}window.asked=[];window.answers=%s;window.down=false;window.slow=null;
        window.fetch=async(u,o)=>{const t=decodeURIComponent(String(u).split('/').pop());asked.push(t);window.how=o;if(down===u||down>0)return new Response('',{status:down>0?down:503});
          if(t==='x.png'){await slow;const c=new OffscreenCanvas(8,8);c.getContext('2d').fillRect(0,0,8,8);return new Response(await c.convertToBlob())}
          return answers[t]?new Response(JSON.stringify(answers[t])):new Response('{}',{status:404})};HD.wiki.clear().then(()=>HD.about(HD.byId.get('s1')))""" % json.dumps(WIKI))
    p.wait("document.querySelectorAll('#det .nm').length > 3")
    return p


def rest(page, name, box="#det"):
    """Rest the pointer on this name, and wait for its card."""
    i = page.js(f"[...document.querySelectorAll('{box} .nm')].findIndex(b => b.textContent === {json.dumps(name)})")
    assert i >= 0
    page._mouse("mouseMoved", *page.at(f"{box} .nm", i))
    page.wait(f"!!document.querySelector('{CARD}')")


def away(page):
    page._mouse("mouseMoved", *page.at("#tabs"))
    page.wait(f"!document.querySelector('{CARD}')")


def button(page, text):
    return page.js(f"[...document.querySelectorAll('{CARD} button')].findIndex(b => b.textContent === {json.dumps(text)})")


def test_a_person(page):
    rest(page, "S. Janaki")
    assert page.text(f"{CARD} b") == ["S. Janaki"]
    assert page.text(f"{CARD} .own_ div") == ["Singer of 4 songs, 1986 to 1990", "Sang most for Ilaiyaraaja · Never played"]
    page.js("new Promise(r => setTimeout(r, 800))")
    assert page.js("document.querySelector('#tipname')") is None  # it does not say "Singers" beside the word "Singers"
    assert page.js("asked") == [] and page.errors == []


def test_it_does_not_cover_the_name(page):
    for name in ("S. Janaki", "Ilaiyaraaja", "Vaali"):
        rest(page, name)
        assert page.js(f"""(() => {{ const c = document.querySelector('{CARD}').getBoundingClientRect(), n = [...document.querySelectorAll('#det .nm')].find(b => b.textContent === '{name}').getBoundingClientRect();
            return c.left >= 0 && c.top >= 0 && c.right <= innerWidth && c.bottom <= innerHeight && (c.top >= n.bottom || c.bottom <= n.top) }})()""")
        away(page)


def test_the_pointer_can_go_into_it(page):
    rest(page, "S. Janaki")
    page._mouse("mouseMoved", *page.at(f"{CARD} .own_"))
    page.js("new Promise(r => setTimeout(r, 1300))")
    assert page.text(f"{CARD} b") == ["S. Janaki"]
    page.tap(f"{CARD} .btn", button(page, "All about them"))
    page.wait("document.querySelector('#person').open")
    assert page.text("#person h2") == ["S. Janaki"] and page.js(f"!document.querySelector('{CARD}')")


def test_play_and_the_name_itself(page):
    rest(page, "S. Janaki")
    page.tap(f"{CARD} .btn", button(page, "Play"))
    assert page.js("HD.state.queue.length") == 4 and page.js(f"!document.querySelector('{CARD}')")
    rest(page, "Mano")
    page.js("[...document.querySelectorAll('#det .nm')].find(b => b.textContent === 'Mano').click()")
    assert page.js("[...HD.query.pick.a]") == ["mano"]  # a click does what it did


def test_from_one_name_to_the_next(page):
    rest(page, "S. Janaki")
    rest(page, "Mano")
    page.wait(f"document.querySelector('{CARD} b').textContent === 'Mano'")
    assert page.js(f"document.querySelectorAll('{CARD}').length") == 1
    page.press("Escape")
    assert page.js(f"!document.querySelector('{CARD}')")


def test_a_film_with_its_story(page):
    rest(page, "Raja (1986)")
    page.wait(f"document.querySelector('{CARD} .extract_').textContent === 'Raja is a <b>film</b>.'")
    assert page.text(f"{CARD} b") == ["Raja"] and page.text(f"{CARD} .from_") == ["From Wikipedia, CC BY-SA 4.0"]
    assert button(page, "Story") >= 0 and page.js(f"document.querySelector('{CARD} .from_ a').href") == "https://en.wikipedia.org/wiki/Raja_(1986_film)"
    assert page.js("asked") == []  # it is in the library


def test_a_film_without_a_saved_story(page):
    page.js("HD.setWiki(true);HD.about(HD.byId.get('s5'))")
    rest(page, "Later (1990)")
    page.wait(f"document.querySelector('{CARD} .extract_').textContent === 'Later is a film.'")
    assert page.js("asked") == ["Later_(1990_film)"]  # its cover is there, so no picture is asked for


def test_nothing_is_asked_until_it_is_turned_on(page):
    rest(page, "S. Janaki")
    assert "Photos and a few words from Wikipedia?" in page.text(f"{CARD} .offer_")[0] and not page.js("document.querySelector('#wiki').checked")
    page.tap(f"{CARD} .offer_ .nm", 0)
    page.wait(f"!!document.querySelector('{CARD} .face_ img')")
    assert page.text(f"{CARD} .extract_") == ["S. Janaki is an Indian <b>playback</b> singer."] and page.text(f"{CARD} .top_ .m") == ["Indian playback singer"]
    assert page.js(f"document.querySelector('{CARD} .extract_').checkVisibility({{visibilityProperty: true, opacityProperty: true}}) && document.querySelector('{CARD} .extract_').offsetHeight > 10")
    assert page.js("asked") == ["S._Janaki", "x.png"] and page.js("[how.credentials, how.referrerPolicy]") == ["omit", "no-referrer"]
    assert page.js("document.querySelector('#wiki').checked")
    away(page)
    page.js("HD.wiki.known.clear()")  # as after a reload: it comes from the browser
    rest(page, "S. Janaki")
    page.wait(f"!!document.querySelector('{CARD} .face_ img')")
    assert len(page.js("asked")) == 2 and page.text(f"{CARD} .offer_") == [] and page.errors == []


def test_no_thanks(page):
    rest(page, "S. Janaki")
    page.tap(f"{CARD} .offer_ .nm", 1)
    away(page)
    rest(page, "Mano")
    assert page.text(f"{CARD} .offer_") == [] and page.js("asked") == []


def test_only_an_article_that_fits(page):
    page.js("HD.setWiki(true)")
    rest(page, "Mano")
    page.wait(f"document.querySelector('{CARD} .extract_').textContent === 'Mano is a singer.'")
    away(page)
    rest(page, "Vaali")  # a film has the name of the lyricist
    page.wait("asked.includes('Vaali_(poet)')")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert page.js(f"document.querySelector('{CARD} .extract_').hidden") and page.text(f"{CARD} .own_ div")[0] == "Lyricist of 1 song, 1986"
    n = len(page.js("asked"))
    away(page)
    rest(page, "Vaali")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert len(page.js("asked")) == n


def test_wikipedia_does_not_answer(page):
    page.js("HD.setWiki(true);down=429")
    rest(page, "S. Janaki")
    page.wait("asked.length === 1")
    away(page)
    rest(page, "Mano")
    page.js("new Promise(r => setTimeout(r, 200))")
    assert page.js("asked.length") == 1 and page.text(f"{CARD} b") == ["Mano"]  # it asked to wait
    page.js("down=false;HD.wiki.pause=0")
    away(page)
    rest(page, "S. Janaki")
    page.wait(f"!!document.querySelector('{CARD} .face_ img')")  # a failure is not taken for "there is none"
    assert page.errors == []


def test_the_words_do_not_wait_for_the_picture(page):
    page.js("HD.setWiki(true);slow=new Promise(r=>{window.come=r});1")
    rest(page, "S. Janaki")
    page.wait(f"!document.querySelector('{CARD} .extract_').hidden")
    was = page.js(f"document.querySelector('{CARD}').getBoundingClientRect().toJSON()")
    assert page.js(f"!!document.querySelector('{CARD} .face_') && !document.querySelector('{CARD} .face_ img')")
    page.js("come();1")
    page.wait(f"document.querySelector('{CARD} .face_ img')?.naturalWidth === 8")
    assert page.js(f"document.querySelector('{CARD}').getBoundingClientRect().toJSON()") == was and page.errors == []


def test_a_picture_that_does_not_come_is_asked_again(page):
    page.js(f"HD.setWiki(true);down='{PIC}'")
    rest(page, "S. Janaki")
    page.wait(f"!document.querySelector('{CARD} .extract_').hidden")
    page.wait(f"!document.querySelector('{CARD} .face_')")
    away(page)
    page.js("down=false")
    rest(page, "S. Janaki")
    page.wait(f"!!document.querySelector('{CARD} .face_ img')")
    assert page.js("asked") == ["S._Janaki", "x.png"] * 2 and page.errors == []


def test_turning_it_off_forgets(page):
    page.js("HD.setWiki(true)")
    rest(page, "S. Janaki")
    page.wait(f"!!document.querySelector('{CARD} .face_ img')")
    away(page)
    page.js("HD.setWiki(false)")
    page.wait("new Promise(r => { const q = indexedDB.open('oliwiki'); q.onsuccess = () => { const c = q.result.transaction('pages').objectStore('pages').count(); c.onsuccess = () => { q.result.close(); r(c.result === 0) } } })")
    rest(page, "S. Janaki")
    assert page.js(f"!document.querySelector('{CARD} .face_')") and page.text(f"{CARD} .offer_") == []


def test_not_by_touch(page):
    page.js("""(() => { const b = [...document.querySelectorAll('#det .nm')].find(b => b.textContent === 'Mano'); b.dispatchEvent(new PointerEvent('pointerover', {bubbles: true, pointerType: 'touch'})) })()""")
    page.js("new Promise(r => setTimeout(r, 700))")
    assert page.js(f"!document.querySelector('{CARD}')")
