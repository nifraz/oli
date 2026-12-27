"""Joining songs without a gap: reading FLAC, lining up the pieces, and going back to the ordinary player."""
import json
import shutil
import subprocess

import pytest

from build_player import build

RATE = 44100


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


@pytest.fixture
def album(tmp_path, open_page):
    """An album cut from one long tone at samples that fit no frame, and the whole tone beside it."""
    def make(rate=RATE, cuts=(5.123, 9.777), seconds=15, prepare=None, channels=2, bits="s16", start=True):
        lib, whole = tmp_path / "lib", tmp_path / "whole.flac"
        folder = lib / "Tamil/Live"
        folder.mkdir(parents=True)
        ffmpeg("-f", "lavfi", "-i", f"sine=frequency=443:duration={seconds}:sample_rate={rate}", "-ac", channels, "-sample_fmt", bits, whole)
        marks = [0, *[int(c * rate) for c in cuts], seconds * rate]
        for n, (a, b) in enumerate(zip(marks, marks[1:]), 1):
            ffmpeg("-i", whole, "-af", f"atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS", "-sample_fmt", bits, "-metadata", "ALBUM=Live",
                   "-metadata", f"TITLE=L{n}", "-metadata", f"TRACKNUMBER={n}", folder / f"{n:02}.flac")
        shutil.copy(whole, lib / "_whole.flac")
        if prepare:
            prepare(folder)
        build(lib, progress=lambda *_: None)
        page = open_page(lib / "Player.html").connect()
        page.js("window.said=[];const say=HD.say;HD.say=(...t)=>{said.push(t[0]);say(...t)};document.querySelector('#level').value='';document.querySelector('#level').onchange();HD.setJoin(true)")
        if start:
            page.js("HD.play(HD.songs.filter(s=>s.al.t==='Live'),0)")
            page.wait("HD.audio.currentTime>.2")
        return page
    return make


RECORD = """window.lined=[];{const make=AudioContext.prototype.createBufferSource;AudioContext.prototype.createBufferSource=function(){
    const n=make.call(this),start=n.start.bind(n),stop=n.stop.bind(n);n.start=t=>{n.at=Math.round(t*this.sampleRate);n.exact=t*this.sampleRate;lined.push(n);start(t)};n.stop=()=>{n.gone=this.currentTime*this.sampleRate;stop()};return n}};1"""
FILE = "(async n=>{const h=HD.sound.handle;const[d,f]=n.includes('/')?[await(await h.getDirectoryHandle('Tamil')).getDirectoryHandle('Live'),n.split('/').pop()]:[h,n];return(await d.getFileHandle(f)).getFile()})"


def decoded(page, name):
    """How many samples come out of a file, and whether they follow each other."""
    return page.js(f"(async()=>{{const s=await HD.flac.open(await {FILE}('{name}'));let n=0,gaps=0;for await(const x of HD.flac.sound(s,s.start)){{if(x.t!==n)gaps++;n+=x.n}}return[s.rate,s.channels,s.total,n,gaps]}})()")


@pytest.mark.parametrize("rate,bits,channels", [(44100, "s16", 2), (48000, "s32", 2), (96000, "s32", 2), (192000, "s32", 2), (22050, "s16", 1)])
def test_formats(album, rate, bits, channels):
    page = album(rate=rate, bits=bits, channels=channels, start=False)
    assert decoded(page, "_whole.flac") == [rate, channels, 15 * rate, 15 * rate, 0]
    assert decoded(page, "x/01.flac")[2:] == [int(5.123 * rate)] * 2 + [0]


def awkward(folder):
    tagged, pictured = folder / "01.flac", folder / "02.flac"
    tagged.write_bytes(b"ID3\x04\x00\x00\x00\x00\x02\x01" + b"\x00" * 257 + tagged.read_bytes())
    ffmpeg("-f", "lavfi", "-i", "nullsrc=s=1800x1800,geq=random(1)*255:128:128", "-frames:v", "1", folder / "cover.png")
    ffmpeg("-i", pictured, "-i", folder / "cover.png", "-map", "0:a", "-map", "1:v", "-c", "copy", "-disposition:v", "attached_pic", folder / "big.flac")
    assert (folder / "big.flac").stat().st_size > 1_500_000
    (folder / "big.flac").replace(pictured)
    (folder / "cover.png").unlink()


def test_awkward_files(album):
    page = album(prepare=awkward, start=False)
    assert decoded(page, "x/01.flac")[2:] == [225924, 225924, 0]
    assert decoded(page, "x/02.flac")[3:] == [int(9.777 * RATE) - 225924, 0]


def test_noise_has_places_that_look_like_a_frame(album):
    def noise(folder):
        ffmpeg("-f", "lavfi", "-i", "anoisesrc=duration=40:sample_rate=44100:seed=5", "-ac", "2", "-sample_fmt", "s16", "-compression_level", "0", folder.parents[1] / "noise.flac")
    page = album(prepare=noise, start=False)
    assert decoded(page, "noise.flac")[2:] == [40 * RATE, 40 * RATE, 0]


def test_byte_of_a_sample(album):
    page = album(start=False)
    got = page.js(f"(async()=>{{const s=await HD.flac.open(await {FILE}('_whole.flac')),out=[];for(const want of[1,40000,300000,600000,661499]){{for await(const x of HD.flac.sound(s,await HD.flac.byteOf(s,want))){{out.push([x.t<=want,want-x.t<200000]);break}}}}return out}})()")
    assert got == [[True, True]] * 5


def timeline(page, first):
    """What the sound card is given, put together from the pieces that were lined up. Gives [samples, holes, overlaps, biggest difference from the whole tone]."""
    return page.js(f"""(async()=>{{const ps=lined.filter(n=>!(n.gone<n.at+n.buffer.length-.01)).sort((a,b)=>a.at-b.at),t0=ps[0].at,end=Math.max(...ps.map(n=>n.at+n.buffer.length)),got=new Float32Array(end-t0);let holes=0,over=0,off=0,next=t0;
        for(const n of ps){{if(n.at>next)holes+=n.at-next;if(n.at<next)over+=next-n.at;off=Math.max(off,Math.abs(n.exact-n.at));next=n.at+n.buffer.length;got.set(n.buffer.getChannelData(0),n.at-t0)}}
        const s=await HD.flac.open(await {FILE}('_whole.flac')),r=HD.flac.resampler(s.rate,HD.sound.context.sampleRate,s.channels),want=[];for await(const x of HD.flac.sound(s,s.start))want.push(...r.push(x.p)[0]);want.push(...(r.end()?.[0]||[]));
        let worst=0;for(let i=0;i<Math.min(want.length,got.length);i++)worst=Math.max(worst,Math.abs(want[i]-got[i]));return{{got:got.length,want:want.length,holes,over,off,worst}}}})()""")


@pytest.mark.parametrize("rate", [44100, 48000, 96000])
def test_cut_tone_is_whole_again(album, rate):
    page = album(rate=rate, start=False)
    page.js(RECORD)
    page.js("window.order=[];HD.on('song',s=>order.push(s.t));HD.play(HD.songs.filter(s=>s.al.t==='Live'),0)")
    page.wait("order.length===3&&HD.audio.ended", 40)
    t = timeline(page, 0)
    assert page.js("order") == ["L1", "L2", "L3"]
    assert (t["holes"], t["over"], t["got"]) == (0, 0, t["want"]) and t["off"] < .01 and t["worst"] < 1e-5


def test_songs_with_different_rates(album):
    """The sound clock goes on without a hole, although each song is read at its own rate."""
    def other_rate(folder):
        ffmpeg("-i", folder / "02.flac", "-ar", "96000", "-map_metadata", "0", folder / "x.flac")
        (folder / "x.flac").replace(folder / "02.flac")
    page = album(prepare=other_rate, start=False)
    page.js(RECORD)
    page.js("window.order=[];HD.on('song',s=>order.push(s.t));HD.play(HD.songs.filter(s=>s.al.t==='Live'),0)")
    page.wait("order.length===3&&HD.audio.ended", 40)
    t = timeline(page, 0)
    assert page.js("order") == ["L1", "L2", "L3"] and (t["holes"], t["over"]) == (0, 0)
    # at 44,100 the last sample before a song of another rate is a little lower than it should be, and only that one
    assert abs(t["got"] - t["want"]) <= 3 and t["worst"] < (.04 if page.js("HD.sound.context.sampleRate") == 44100 else .02)


def test_resampler(album):
    page = album(start=False)
    worst = page.js("""((from,to)=>{const r=HD.flac.resampler(from,to,1),f=9000,x=Float32Array.from({length:from},(_,i)=>Math.sin(2*Math.PI*f*i/from)),out=[];for(let i=0;i<from;i+=1000)out.push(...r.push([x.slice(i,i+1000)])[0]);out.push(...r.end()[0]);
        let w=0;for(let n=200;n<to-200;n++)w=Math.max(w,Math.abs(out[n]-Math.sin(2*Math.PI*f*n/to)));return[out.length,w]})""")
    for a, b in ((44100, 48000), (48000, 44100), (96000, 48000), (192000, 44100)):
        n, w = page.js(f"""((from,to)=>{{const r=HD.flac.resampler(from,to,1),f=9000,x=Float32Array.from({{length:from}},(_,i)=>Math.sin(2*Math.PI*f*i/from)),out=[];for(let i=0;i<from;i+=1000)out.push(...r.push([x.slice(i,i+1000)])[0]);out.push(...r.end()[0]);
            let w=0;for(let n=200;n<to-200;n++)w=Math.max(w,Math.abs(out[n]-Math.sin(2*Math.PI*f*n/to)));return[out.length,w]}})({a},{b})""")
        assert n == b and w < 3e-5, (a, b, n, w)


@pytest.mark.parametrize("change,after", [
    ("HD.toggle()", None), ("HD.audio.currentTime=1", "L1"), ("HD.remove(1)", "L1"), ("HD.setRepeat('one')", "L1"), ("HD.sleep('end')", "L1"),
    ("HD.playNext([HD.songs.find(s=>s.t==='L3')])", "L1"), ("HD.step(1)", "L2"), ("HD.play(HD.songs.filter(s=>s.al.t==='Live'),2)", "L3")])
def test_changes_after_the_next_song_is_lined_up(album, change, after):
    page = album()
    page.js(RECORD)
    # all in the page, at once: on a busy computer the song would be over before the change comes
    left = page.js(f"""(async()=>{{const rest=t=>new Promise(r=>setTimeout(r,t));HD.audio.currentTime=HD.audio.duration-2.2;while(!HD.players.some(a=>a.armed))await rest(10);
        const left=HD.audio.duration-HD.audio.currentTime;window.b=HD.players.find(a=>a.armed);{change};await rest(400);window.then=[HD.state.queue[HD.state.pos].t,HD.players.filter(a=>!a.paused).length];return left}})()""")
    assert left > .5
    if after is None:
        assert page.js("HD.players.every(a=>a.paused&&!a.armed)")
        page.js("HD.toggle()")
        page.wait("HD.state.pos===1&&HD.audio.currentTime>.1")
    else:
        assert page.js("then") == [after, 1]
        before = page.js("HD.audio.currentTime")
        page.wait(f"HD.audio.currentTime>{before}+.2||HD.audio.ended||HD.audio.paused")
    if "playNext" in change:
        page.wait("HD.state.queue[HD.state.pos].t==='L3'")
    if "sleep" in change:
        page.wait("HD.state.pos===1&&HD.players.every(a=>a.paused)")
    if "one" in change:
        page.js("window.again=0;HD.on('song',()=>again++)")
        page.wait("again")
        assert page.js("HD.state.pos") == 0
    if "remove" in change:
        page.wait("HD.state.queue[HD.state.pos].t==='L3'")


def test_seeking_is_exact(album):
    page = album()
    page.js(RECORD)
    page.js("HD.audio.currentTime=4")
    page.wait("lined.some(n=>!n.gone)")
    same = page.js(f"""(async()=>{{const n=lined.filter(n=>!n.gone).sort((a,b)=>a.at-b.at)[0],d=n.buffer.getChannelData(0),sr=HD.sound.context.sampleRate;let w=0;for(let i=200;i<d.length-200;i++)w=Math.max(w,Math.abs(d[i]-Math.sin(2*Math.PI*443*(4+i/sr))*.125*Math.SQRT1_2));return w}})()""")
    assert same < 2e-3
    page.wait("HD.audio.currentTime>4.3")
    page.js("HD.toggle()")
    at = page.js("HD.audio.currentTime")
    page.js("new Promise(r=>setTimeout(r,300))")
    assert page.js("HD.audio.currentTime") == at
    page.js("HD.toggle()")
    page.wait(f"HD.audio.currentTime>{at}+.1")
    assert page.js("HD.audio.currentTime") < at + 1.5


def not_flac(folder):
    ffmpeg("-i", folder / "02.flac", "-f", "mp3", folder / "02.mp3")
    (folder / "02.mp3").replace(folder / "02.flac")


def test_ordinary_player_takes_over(album):
    """A file the page can't read itself, but the browser can."""
    page = album(prepare=not_flac, start=False)
    page.js("HD.play(HD.songs.filter(s=>/^0[123]/.test(s.f)).sort((p,q)=>p.f<q.f?-1:1),0)")
    page.wait("HD.audio.currentTime>.2")
    assert page.js("HD.audio.flow")
    page.js("HD.audio.currentTime=HD.audio.duration-1")
    page.wait("HD.state.pos===1&&HD.audio.currentTime>.2")
    assert page.js("[!!HD.audio.flow,HD.audio.error]") == [False, None]
    page.js("HD.step(1)")
    page.wait("HD.state.pos===2&&HD.audio.currentTime>.2")
    assert page.js("!!HD.audio.flow") and page.js("said") == [] and page.errors == []


def test_file_cut_off(album):
    def cut(folder):
        f = folder / "01.flac"
        f.write_bytes(f.read_bytes()[:-9000])
    page = album(prepare=cut)
    page.js("HD.audio.currentTime=4")
    page.wait("HD.state.pos===1&&HD.audio.currentTime>.1", 20)
    assert page.errors == []


def test_off_and_on(album):
    page = album()
    page.js("HD.setJoin(false);HD.step(1)")
    page.wait("HD.audio.currentTime>.1")
    assert page.js("[!!HD.audio.flow,document.querySelector('#join').checked]") == [False, False]
    page.js("HD.setJoin(true)")
    page.reload()
    assert page.js("document.querySelector('#join').checked")
