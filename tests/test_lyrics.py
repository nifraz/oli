"""Lyrics: Tamil in English letters, times tapped while the song plays, and singing along."""
import json

import pytest

from homes import album, at_home, pretend  # noqa: F401

TAMIL = "ஆண்:\nபட்டுப் பூச்சி போல…\nஎத்தனையோ வண்ணம் மின்னும்\n\nபெண்:\nசின்ன சின்ன ஆசை"
PLAIN = "Male:\nFirst line\nSecond line\n\nFemale:\nThird line\nFourth line"
TIMED = "\n".join(f"[00:{10 * n:02d}.50]Line {n}" for n in range(1, 6))
LINES = "#lyr .line"


@pytest.fixture
def page(at_home):
    a = album("Film", songs=5)
    texts = [TAMIL, PLAIN, TIMED, None, "\n".join(f"Row {n}" for n in range(200))]
    for s, text in zip(a["s"], texts):
        s["ly"] = 1 if text else 0
    p = at_home([a])
    (p.html.parent / "_Player/lyrics.js").write_text("window.LYRICS=" + json.dumps({s["i"]: t for s, t in zip(a["s"], texts) if t}), "utf-8")
    prepare(p)
    return p


def prepare(page):
    pretend(page)
    page.js("""for(const a of HD.players){let t=0,on=false;Object.defineProperties(a,{currentTime:{get:()=>t,set:v=>{t=v}},duration:{get:()=>200},readyState:{get:()=>4},paused:{get:()=>!on}});
        a.play=()=>{on=true;a.onplay();return Promise.resolve()};a.pause=()=>{if(on){on=false;a.onpause()}}}
        window.at=t=>{HD.audio.currentTime=t;HD.audio.ontimeupdate()};HD.ui.show('lyrics');1""")


def play(page, n):
    page.js(f"HD.play(HD.songs,{n - 1});1")
    page.wait("window.LYRICS")


# ---- letters

@pytest.mark.parametrize("tamil, latin", [
    ("பட்டுப் பட்டு பூச்சி போல", "pattu pattu poochi pola"), ("எத்தனையோ வண்ணம்", "ethanaiyo vannam"), ("வந்தேனே", "vandhenae"), ("எங்கிருந்தோ", "engirundho"),
    ("மின்சாரம்", "minsaaram"), ("நெஞ்சம்", "nenjam"), ("காற்று", "kaatru"), ("அன்றாடம்", "andraadam"), ("அம்பு", "ambu"), ("வாழ்க்கை", "vaazhkkai"),
    ("மழை", "mazhai"), ("ஜன்னல்", "jannal"), ("ஸ்ரீராம்", "sreeraam"), ("ஃபேன்", "fen"), ("லக்ஷ்மி", "lakshmi"), ("ஔவை", "auvai"),
    ("Hello காதல், 24!", "Hello kaadhal, 24!"), ("", ""), ("no tamil", "no tamil"), ("௧ ௨", "1 2"), ("காதல் हम", "kaadhal हम")])
def test_letters(page, tamil, latin):
    assert page.js(f"HD.latin({tamil!r})") == latin


def test_choose_the_letters(page):
    play(page, 1)
    page.wait("document.querySelector('#lyr').textContent.includes('பூச்சி')")
    choice = ".pane[data-k=lyrics] select"
    assert page.text(choice + " option") == ["Tamil", "English letters", "Both"]
    page.set(choice, "latin")
    assert page.js("document.querySelector('#lyr').innerText.trim()") == "Male:\nPattu poochi pola…\nEthanaiyo vannam minnum\n\nFemale:\nSinna sinna aasai"
    page.set(choice, "both")
    assert page.text("#lyr .own") == [x for x in TAMIL.split("\n") if x] and "Pattu poochi pola…" in page.text("#lyr .latin")
    page.reload()
    prepare(page)
    play(page, 1)
    page.wait("document.querySelectorAll('#lyr .latin').length")
    play(page, 2)
    assert page.js(f"document.querySelector('{choice}').hidden") and page.js("document.querySelector('#lyr').innerText.trim()") == PLAIN


def test_the_strip_of_letters_leaves_them_alone(page):
    """It once had the same setting."""
    choice = ".pane[data-k=lyrics] select"
    play(page, 1)
    page.set(choice, "latin")
    page.js("HD.settings('library')")
    for _ in "off", "on":
        page.click("#letters")
        page.js("HD.refresh('lyrics');1")
        assert page.js(f"document.querySelector('{choice}').value") == "latin" and page.text("#lyr .own") == []


# ---- times

CLOCK = ".pane[data-k=lyrics] .clock"
SAVED = "HD.store.get('timed',{})['Tamil/Film#2']"


def tap(page, *times, key=" "):
    for t in times:
        page.js(f"at({t});1")
        page.key(key)


def test_time_the_lines(page):
    play(page, 2)
    page.js("at(50);1")
    page.click(CLOCK)
    assert page.js("HD.audio.currentTime") == 0 and page.text("#lyr .next") == ["First line"]
    tap(page, 5, 9)
    assert page.text("#lyr .next") == ["Third line"] and page.js(SAVED) is None
    tap(page, 14.2, 20, key="Enter")
    assert page.js(SAVED)["at"] == [None, 4.85, 8.85, None, None, 14.05, 19.85] and page.text("#lyr .next") == []
    page.js("at(15);1")
    assert page.text("#lyr .line.on") == ["Third line"]
    page.js("[...document.querySelectorAll('#lyr .line')].find(e=>e.textContent==='Second line').click()")
    assert page.js("HD.audio.currentTime") == 8.85


def test_one_back(page):
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 9)
    page.key("Backspace")
    assert page.text("#lyr .next") == ["Second line"] and 2 <= page.js("HD.audio.currentTime") < 9
    tap(page, 10, 14, 20)
    assert page.js(SAVED)["at"][1:3] == [4.85, 9.85]


def test_buttons_do_the_same(page):
    play(page, 2)
    page.click(CLOCK)
    assert page.text("#lyr .timing button") == ["Now", "One back", "Done", "Cancel"]
    page.js("at(5);1")
    page.click("#lyr .timing button")
    page.click("#lyr .timing button", 2)
    assert page.js(SAVED)["at"] == [None, 4.85, None, None, None, None, None] and page.text("#lyr .timing") == []


def test_cancel_keeps_the_old_times(page):
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 9, 14, 20)
    had = page.js(SAVED)
    page.click(CLOCK)
    assert page.text("#menu button") == ["Time the lines again", "Save as .lrc", "Remove the times"]
    page.click("#menu button")
    tap(page, 1)
    page.key("Escape")
    assert page.js(SAVED) == had and page.text("#lyr .timing") == []


def test_another_song_while_timing(page):
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 9)
    page.js("HD.step(1,true);1")
    assert page.js(SAVED)["at"][1:3] == [4.85, 8.85] and page.text("#lyr .timing") == [] and page.text(LINES)[0] == "Line 1"


def test_timing_ends_when_the_lyrics_are_out_of_sight(page):
    """Otherwise the space bar would go on tapping lines that nobody sees."""
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 9)
    page.js("HD.ui.hide('lyrics');1")
    assert page.js(SAVED)["at"][1:3] == [4.85, 8.85]
    page.key(" ")
    assert page.js("HD.audio.paused") is True


def test_messages_outlive_the_panel_they_were_in(page):
    """In full screen a message is shown inside the panel. The panel can be made anew after that."""
    page.js("""HD.ui.show('spectrum');Object.defineProperty(document,'fullscreenElement',{configurable:true,get:()=>document.querySelector('.pane[data-k=spectrum]')});HD.say('One');delete document.fullscreenElement;1""")
    assert page.text(".pane #msg") == ["One"]
    page.js("HD.importData(HD.exportData(),'replace');HD.say('Two');1")
    assert page.text("body > #msg") == ["Two"] and page.errors == []


def test_keys_are_the_players_again(page):
    play(page, 2)
    page.click(CLOCK)
    page.key("Escape")
    page.key(" ")
    assert page.js("HD.audio.paused") is True


def test_remove_and_undo(page):
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 9, 14, 20)
    page.click(CLOCK)
    page.click("#menu button", 2)
    assert page.js(SAVED) is None and page.text("#lyr .on") == []
    page.click("#msg button")
    assert page.js(SAVED)["at"][1] == 4.85


def test_changed_lyrics(page):
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 9, 14, 20)
    page.js("LYRICS['Tamil/Film#2']+=' new';HD.play(HD.songs,2);HD.play(HD.songs,1);at(15);1")
    assert page.text("#lyr .on") == [] and page.js(SAVED) is not None


def test_times_in_the_file(page):
    play(page, 3)
    page.js("at(31);1")
    assert page.text("#lyr .on") == ["Line 3"]
    page.click(CLOCK)
    tap(page, 1, 2, 3, 4, 5)
    page.js("at(3.5);1")
    assert page.text("#lyr .on") == ["Line 3"]


def test_lines_light_up_on_time(page):
    """The browser tells the time only four times a second, so the page can't wait to be told."""
    play(page, 3)
    page.js("""window.lit=[];new MutationObserver(()=>{const e=document.querySelector('#lyr .line.on');if(e&&lit.at(-1)?.[0]!==e.textContent)lit.push([e.textContent,HD.audio.currentTime])})
        .observe(document.querySelector('#lyr'),{subtree:true,attributes:true,attributeFilter:['class']});
        at(20.2);const from=performance.now();setInterval(()=>HD.audio.currentTime=20.2+(performance.now()-from)/1000,4);1""")
    page.wait("lit.some(x=>x[0]==='Line 2')", 5)
    late = page.js("lit.find(x=>x[0]==='Line 2')[1]") - 20.5
    assert -.1 < late < .1


def test_no_line_lights_up_while_paused(page):
    play(page, 3)
    page.js("at(20.4);HD.toggle();1")
    page.js("new Promise(r=>setTimeout(r,300))")
    assert page.text("#lyr .line.on") == ["Line 1"]


def test_lrc(page):
    play(page, 2)
    page.click(CLOCK)
    tap(page, 5, 69, 74, 80)
    page.js("window.saved=[];HD.save=(...x)=>saved.push(x);1")
    page.click(CLOCK)
    page.click("#menu button", 1)
    name, text = page.js("saved[0]")
    assert name == "Singer - Film 2.lrc"
    assert text.splitlines() == ["[ti:Film 2]", "[ar:Singer]", "[al:Film]", "[00:04.85]First line", "[01:08.85]Second line", "[01:13.85]Third line", "[01:19.85]Fourth line"]


def test_export_and_import(page):
    mine, theirs = {"n": 3, "at": [1, None, 2]}, {"n": 3, "at": [5]}
    page.js(f"HD.store.change('timed',()=>({json.dumps({'a': mine})}));1")
    data = page.js("HD.exportData()")
    assert data["timed"] == {"a": mine}
    page.js(f"HD.importData({json.dumps({**data, 'timed': {'a': theirs, 'b': theirs}})},'merge');1")
    assert page.js("HD.store.get('timed')") == {"a": mine, "b": theirs}
    page.js(f"HD.importData({json.dumps({k: v for k, v in data.items() if k != 'timed'})},'replace');1")
    assert page.js("HD.store.get('timed')") == {"a": mine, "b": theirs}
    for bad in ({"a": 1}, {"a": {"n": 1, "at": ["x"]}}, []):
        assert "damaged" in page.js(f"HD.importData({json.dumps({**data, 'timed': bad})},'merge')")


# ---- singing along

def test_sing_along(page):
    play(page, 3)
    page.key("k")
    assert page.js("document.querySelector('#sing').open") and page.text("#sing h2") == ["Film 3"]
    page.js("at(21);1")
    page.wait("document.querySelector('#sing .line.on')?.textContent==='Line 2'")
    page.key(" ", "#sing")
    assert page.js("HD.audio.paused") is True
    page.key("ArrowRight", "#sing")
    page.wait("document.querySelector('#sing .line.on')?.textContent==='Line 3'")
    page.key("k", "#sing")
    assert page.js("document.querySelector('#sing').open") is False and page.errors == []


def test_sing_along_follows_the_songs(page):
    play(page, 1)
    page.click(".pane[data-k=lyrics] .sing")
    page.set("#sing select", "latin")
    assert "Ethanaiyo vannam minnum" in page.text("#sing .line") and page.js("document.querySelector('.pane[data-k=lyrics] select').value") == "latin"
    page.key("n", "#sing")
    assert page.text("#sing h2") == ["Film 2"] and page.js("document.querySelector('#sing select').hidden")
    page.js("HD.step(1);HD.step(1);1")
    assert "This song has no lyrics." in page.text("#sing .words")[0]


def test_rolls_without_times(page):
    play(page, 5)
    page.key("k")
    top = "document.querySelector('#sing .words').scrollTop"
    page.js("at(100);1")
    page.wait(f"{top}>1000")
    whole = page.js("(w=>w.scrollHeight-w.clientHeight)(document.querySelector('#sing .words'))")
    page.wait(f"Math.abs({top}-{whole / 2})<{whole * .06}")
    page.js("document.querySelector('#sing .words').dispatchEvent(new WheelEvent('wheel',{deltaY:-100,bubbles:true}));document.querySelector('#sing .words').scrollTop=0;at(110);1")
    page.js("new Promise(r=>setTimeout(r,300))")
    assert page.js(top) < 200


# ---- duets

@pytest.mark.parametrize("label, voice", [
    ("Male:", "m"), ("female :", "f"), ("ஆண்:", "m"), ("பெண் :", "f"), ("ஆண்கள்:", "m"), ("Females:", "f"), ("[Male]:", "m"), ("(Female:)", "f"), ("Male 2:", "m"),
    ("Chorus:", "c"), ("Chorous :", "c"), ("குழு (ஆண்கள்):", "c"), ("Female Chorus:", "c"), ("பெண் குழு:", "c"), ("பெண்குழு:", "c"), ("ஆண் மற்றும் குழந்தை:", "m"), ("All:", "c"),
    ("Male & Female:", "b"), ("ஆண் & பெண்:", "b"), ("பெண் மற்றும் ஆண்:", "b"), ("Both:", "b"), ("இருவர்:", "b"),
    ("Male and Chorus:", "m"), ("ஆண் மற்றும் குழு:", "m"), ("ஆண் & குழு (பெண்கள்):", "m"), ("Male Rap:", "m"), ("ஆண் (வசனம்):", "m"),
    ("Notes:", ""), ("Music by:", ""), ("Male", ""), ("He said:", ""), ("Maleficent:", "")])
def test_who_sings(page, label, voice):
    """The voice of a label, and of the line below it."""
    assert page.js(f"HD.voices([{json.dumps(label)}, 'A line'])") == [voice, voice]


def test_how_far_a_label_reaches(page):
    """To the end of its verse. What has no label is nobody's, and is never dimmed."""
    of = lambda text: page.js(f"HD.voices({json.dumps(text)}.split('|')).map(v => v || '-').join('')")
    assert of("Male:|one|two||Female:|three||(music)||four") == "mmm-ff----"
    assert of("Male : one|two|Female : three|four||five") == "mmff--"
    assert of("intro||Male:||one|two||three") == "--m-mm--"  # a blank line between the label and its verse


DUET = "Oh oh\n\nMale:\nHis line\n\nFemale:\nHer line\n\nMale & Female:\nTheir line\n\nChorus:\nLa la"
STAMPED = "[00:01.00]Male : One\n[00:05.00]Female : Two\n[00:09.00]Both : Three"
PART = "#sing .part_"
DIM = "[...document.querySelectorAll('#sing .line:not(.head)')].filter(e => getComputedStyle(e).opacity < .5).map(e => e.textContent)"


@pytest.fixture
def duet(at_home):
    a = album("Film", songs=3)
    texts = [DUET, STAMPED, "Male:\nAlone\n\nMale:\nStill alone"]
    for s in a["s"]:
        s["ly"] = 1
    p = at_home([a])
    (p.html.parent / "_Player/lyrics.js").write_text("window.LYRICS=" + json.dumps({s["i"]: t for s, t in zip(a["s"], texts)}), "utf-8")
    prepare(p)
    p.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])  # the lines fade otherwise
    return p


def test_a_colour_for_each_voice(duet):
    play(duet, 1)
    duet.key("k")
    colour = "getComputedStyle([...document.querySelectorAll('#sing .line')].find(e => e.textContent === {!r})).color".format
    his, hers, theirs, choir, intro = (duet.js(colour(t)) for t in ("His line", "Her line", "Their line", "La la", "Oh oh"))
    assert len({his, hers, theirs}) == 3 and theirs == choir == intro
    assert duet.js(DIM) == []


def test_sing_one_part(duet):
    play(duet, 1)
    duet.key("k")
    assert duet.text(PART + " option") == ["Both parts", "Male part", "Female part"] and not duet.js(f"document.querySelector('{PART}').hidden")
    duet.set(PART, "m")
    assert duet.js(DIM) == ["Her line"]
    duet.set(PART, "f")
    assert duet.js(DIM) == ["His line"]
    duet.reload()
    prepare(duet)
    play(duet, 1)
    duet.key("k")
    duet.wait("!!document.querySelector('#sing .line')")
    assert duet.js(DIM) == ["His line"]  # it remembers
    duet.set(PART, "")
    assert duet.js(DIM) == [] and duet.errors == []


def test_choosing_a_part_keeps_the_place(duet):
    play(duet, 1)
    duet.key("k")
    duet.js("(w => { w.style.maxHeight = '200px'; w.onwheel(); w.scrollTop = 120; w.onwheel() })(document.querySelector('#sing .words'))")
    at = duet.js("document.querySelector('#sing .words').scrollTop")
    duet.set(PART, "m")
    assert at > 60 and duet.js("document.querySelector('#sing .words').scrollTop") == at


def test_the_line_of_the_other_voice_is_seen_when_it_is_sung(duet):
    """Dimmed, but brighter than the lines that wait, so that one can follow."""
    play(duet, 2)
    duet.key("k")
    duet.set(PART, "m")
    light = "+getComputedStyle(document.querySelectorAll('#sing .line')[{}]).opacity".format
    duet.js("at(2);1")
    duet.wait("document.querySelector('#sing .line.on')?.textContent === 'Male : One'")
    mine, waits = duet.js(light(0)), duet.js(light(1))
    duet.js("at(6);1")
    duet.wait("document.querySelector('#sing .line.on')?.textContent === 'Female : Two'")
    assert mine == 1 and waits < duet.js(light(1)) < 1
    duet.js("at(10);1")
    duet.wait("document.querySelector('#sing .line.on')?.textContent === 'Both : Three'")
    assert duet.js(light(2)) == 1


def test_the_title_has_room_on_a_phone(duet):
    """The two choices once lay on top of it."""
    duet.send("Emulation.setDeviceMetricsOverride", width=390, height=844, deviceScaleFactor=1, mobile=True)
    play(duet, 1)
    duet.key("k")
    title, parts = (duet.js(f"(r => [r.left, r.top, r.right, r.bottom])(document.querySelector('#sing {x}').getBoundingClientRect())") for x in ("h2", ".part_"))
    assert title[2] - title[0] > 200 and (parts[1] >= title[3] or parts[0] >= title[2]) and parts[2] <= 390


def test_no_parts_to_choose(duet):
    """One voice alone is no duet: no colours, and the part that was chosen before dims nothing."""
    play(duet, 1)
    duet.key("k")
    duet.set(PART, "f")
    duet.js("HD.step(1); HD.step(1); 1")
    duet.wait("document.querySelector('#sing h2').textContent === 'Film 3'")
    assert duet.js(f"document.querySelector('{PART}').hidden") and duet.js(DIM) == []
    assert len(set(duet.js("[...document.querySelectorAll('#sing .line')].map(e => getComputedStyle(e).color)"))) == 1


def test_nothing_plays(page):
    page.key("k")
    assert page.js("document.querySelector('#sing').open") is False and page.js("said.at(-1)") == "Play a song first."
