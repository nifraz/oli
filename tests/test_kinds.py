"""MP3, AAC, WAV and Ogg: their tags and length, in Python and in the browser, their sound, and what the server makes of them."""
import base64
import json
import random
import subprocess
import urllib.request

import pytest

import build_player
from flactags import read_audio
from test_app import HANDLES
from test_hosted import BUILD, PLAYS, SAID, music, server, song, web  # noqa: F401

NAMES = {"title": "Ponni Nadhi", "album": "Ponniyin Selvan", "artist": "A. R. Rahman;Bamba Bakya", "album_artist": "A. R. Rahman", "composer": "A. R. Rahman",
         "genre": "Soundtrack", "date": "2022-07-31", "track": "3/12", "disc": "2/2"}
KINDS = {  # name: (arguments, rate, bits)
    "lame.mp3": (["-c:a", "libmp3lame", "-b:a", "192k"], 44100, 0),
    "vbr.mp3": (["-c:a", "libmp3lame", "-q:a", "4"], 48000, 0),
    "plain.mp3": (["-c:a", "libmp3lame", "-b:a", "128k", "-write_xing", "0"], 44100, 0),
    "vbr-plain.mp3": (["-c:a", "libmp3lame", "-q:a", "4", "-write_xing", "0"], 44100, 0),
    "low.mp3": (["-c:a", "libmp3lame", "-b:a", "48k", "-ac", "1"], 22050, 0),
    "old-tags.mp3": (["-c:a", "libmp3lame", "-b:a", "128k", "-id3v2_version", "3", "-write_id3v1", "1"], 44100, 0),
    "x.aac": (["-c:a", "aac", "-b:a", "128k"], 44100, 0),
    "x.ogg": (["-c:a", "libvorbis"], 44100, 0),
    "flac.oga": (["-c:a", "flac", "-sample_fmt", "s16"], 44100, 16),
    "x.opus": (["-c:a", "libopus", "-b:a", "96k"], 48000, 0),
    "x.wav": (["-c:a", "pcm_s16le"], 44100, 16),
    "deep.wav": (["-c:a", "pcm_s24le"], 96000, 24),
    "float.wav": (["-c:a", "pcm_f32le"], 44100, 32),
}


def sound(path, *args, seconds=7.3, rate=44100, tags=NAMES):
    """Quiet, then loud, so that the bitrate of some files varies."""
    path.parent.mkdir(parents=True, exist_ok=True)
    meta = [x for k, v in tags.items() for x in ("-metadata", f"{k}={v}")]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anoisesrc=d={seconds}:r={rate}:seed=5:a=.4,volume='.01+.9*gt(t,3)':eval=frame", "-ac", "2",
                    "-ar", str(rate), *args, *meta, str(path)], check=True)
    return path


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    root = tmp_path_factory.mktemp("kinds")
    for n, (name, (args, rate, _)) in enumerate(KINDS.items(), 1):
        sound(root / "All" / name, *args, rate=rate, seconds=7.3 + n / 10)
    return root


@pytest.mark.parametrize("name", KINDS)
def test_tags_and_length(files, name):
    n, (_, rate, bits) = list(KINDS).index(name) + 1, KINDS[name]
    f = files / "All" / name
    r = read_audio(f)
    assert r["ok"] and (r["rate"], r["bits"], r["seconds"]) == (rate, bits, int(7.8 + n / 10 + 1e-6)) and 0 < r["sound"] <= f.stat().st_size
    if name.endswith(".aac"):  # ffmpeg writes no tags into these
        assert r["title"] == "x"
        return
    assert (r["title"], r["album"], r["year"], r["genre"], r["track"]) == ("Ponni Nadhi", "Ponniyin Selvan", "2022", ["Soundtrack"], 3)
    assert r["artist"] == ["A. R. Rahman", "Bamba Bakya"]
    if not name.endswith(".wav"):  # nor these into WAV
        assert (r["composer"], r["albumartist"], r["disc"]) == (["A. R. Rahman"], ["A. R. Rahman"], 2)


def tagged(f, version=4, coding=3, big=0):
    from mutagen import id3
    tags = id3.ID3()
    for kind, text in (("TIT2", "Vaa வா"), ("TPE1", ["One", "Two"]), ("TALB", "Aasai"), ("TCON", "(24)"), ("TEXT", "Vaali"), ("TBPM", "98"), ("TPUB", "Sony"), ("TLAN", "tam"), ("TRCK", "7")):
        tags.add(getattr(id3, kind)(encoding=coding, text=text))
    tags.add(id3.TYER(encoding=0, text="1995") if version == 3 else id3.TDRC(encoding=0, text="1995"))
    tags.add(id3.TXXX(encoding=coding, desc="REPLAYGAIN_TRACK_GAIN", text="-7.25 dB"))
    tags.add(id3.USLT(encoding=coding, lang="tam", desc="", text="[00:01.00]வா\nவா"))
    if big:
        tags.add(id3.APIC(encoding=0, mime="image/jpeg", type=3, desc="", data=random.Random(1).randbytes(big)))
    tags.save(f, v2_version=version, v23_sep=None if version == 3 else "/")
    return f


@pytest.mark.parametrize("version,coding,big", [(4, 3, 0), (4, 1, 0), (3, 1, 0), (3, 1, 700_000), (4, 2, 0)])
@pytest.mark.parametrize("name", ["lame.mp3", "x.aac"])
def test_id3(files, tmp_path, name, version, coding, big):
    """Also a picture that is longer than what the browser reads at first. The ID stays, since the sound is the same."""
    f = tmp_path / name
    f.write_bytes((files / "All" / name).read_bytes())
    before = read_audio(f)
    r = read_audio(tagged(f, version, coding, big))
    assert (r["title"], r["artist"], r["album"], r["genre"], r["lyricist"]) == ("Vaa வா", ["One", "Two"], "Aasai", ["Soundtrack"], ["Vaali"])
    assert (r["year"], r["bpm"], r["label"], r["track"], r["gain_track"], r["language"], r["lyrics"]) == ("1995", 98, "Sony", 7, -7.25, "tam", "[00:01.00]வா\nவா")
    assert all(r[k] == before[k] for k in ("id", "seconds", "rate", "sound"))


def test_retagged_songs_stay_the_same(files, tmp_path):
    """In Ogg the tags move the sound to other pages, and in WAV the tags are behind it."""
    import mutagen
    for name in ("lame.mp3", "x.ogg", "x.opus", "flac.oga", "x.wav"):
        f = tmp_path / name
        f.write_bytes((files / "All" / name).read_bytes())
        before = read_audio(f)
        if name.endswith((".mp3", ".wav")):
            tagged(f) if name.endswith(".mp3") else None
        if name.endswith(".mp3"):
            from mutagen.apev2 import APEv2
            ape = APEv2()
            ape["Title"], ape["replaygain_album_gain"] = "Ape", "-3.5 dB"
            ape.save(f)
        elif name.endswith(".wav"):
            m = mutagen.File(f)
            m.add_tags()
            m.tags.add(__import__("mutagen.id3").id3.TIT2(encoding=3, text="Other"))
            m.save()
        else:
            m = mutagen.File(f)
            m["title"], m["comment"] = "Other", "x" * 200_000
            m.save()
        after = read_audio(f)
        assert after["ok"] and after["title"] == {"lame.mp3": "Vaa வா"}.get(name, "Other") and after["id"] == before["id"] and after["seconds"] == before["seconds"], name
        assert after["gain_album"] == (-3.5 if name == "lame.mp3" else 0)
    assert len({read_audio(f)["id"] for f in (files / "All").iterdir()}) == len(KINDS)


def test_only_old_tags(files, tmp_path):
    f = tmp_path / "03 - x.mp3"
    data = (files / "All/plain.mp3").read_bytes()
    text = lambda t, n: t.encode("cp1252").ljust(n, b"\0")  # noqa: E731
    f.write_bytes(data[len(data) - read_audio(files / "All/plain.mp3")["sound"]:] + b"TAG" + text("Café", 30) + text("Mano", 30) + text("Kadhalan", 30) + b"1994" + bytes(28) + b"\0\5" + b"\x18")
    r = read_audio(f)
    assert (r["title"], r["artist"], r["album"], r["year"], r["track"], r["genre"]) == ("Café", ["Mano"], "Kadhalan", "1994", 5, ["Soundtrack"])


def test_lengths_that_are_written_wrong(files, tmp_path):
    """Some programs write the lengths of ID3v2.4 as in 2.3."""
    part = lambda kind, text: kind + (len(text) + 1).to_bytes(4, "big") + b"\0\0\3" + text  # noqa: E731
    body = part(b"TIT2", b"x" * 300) + part(b"TALB", b"Album")
    n = len(body)
    f = tmp_path / "a.mp3"
    f.write_bytes(b"ID3\4\0\0" + bytes([n >> 21 & 127, n >> 14 & 127, n >> 7 & 127, n & 127]) + body + (files / "All/plain.mp3").read_bytes())
    r = read_audio(f)
    assert r["title"] == "x" * 300 and r["album"] == "Album"


def test_loudness_of_opus(files, tmp_path):
    import mutagen
    f = tmp_path / "a.opus"
    f.write_bytes((files / "All/x.opus").read_bytes())
    m = mutagen.File(f)
    m["R128_TRACK_GAIN"] = "-2048"
    m.save()
    assert read_audio(f)["gain_track"] == -3


def damaged(files, tmp_path):
    """Files that are cut, or have wrong bytes in them."""
    rng = random.Random(7)
    for name in KINDS:
        data = (files / "All" / name).read_bytes()
        for n in range(8):
            f = tmp_path / "Bad" / f"{n} {name}"
            f.parent.mkdir(exist_ok=True)
            b = bytearray(data[:rng.choice([0, 3, 9, 30, 200, 5000, 60000])] if n < 4 else data[:90_000])
            for _ in range(0 if n < 4 else 40):
                b[rng.randrange(min(len(b), 4000))] = rng.randrange(256)
            f.write_bytes(b)
            yield f
    f = tmp_path / "Bad" / "noise.mp3"
    f.write_bytes(rng.randbytes(400_000))
    yield f


def test_damaged_files_do_not_stop_the_scan(files, tmp_path):
    for f in damaged(files, tmp_path):
        assert read_audio(f)["id"]
    assert read_audio(tmp_path / "Bad/noise.mp3")["ok"] is False


def test_the_browser_reads_the_same(files, server, open_page, tmp_path):  # noqa: F811
    import mutagen
    root = tmp_path / "lib"
    for name in KINDS:
        (root / "All").mkdir(parents=True, exist_ok=True)
        (root / "All" / name).write_bytes((files / "All" / name).read_bytes())
    for n, (version, coding, big) in enumerate([(4, 3, 0), (3, 1, 500_000), (4, 2, 0)]):
        (root / "Tags").mkdir(exist_ok=True)
        f = root / "Tags" / f"{n}.mp3"
        f.write_bytes((files / "All/lame.mp3").read_bytes() + bytes(n))
        tagged(f, version, coding, big)
    f = root / "Tags/9.ogg"
    f.write_bytes((files / "All/x.ogg").read_bytes())
    m = mutagen.File(f)
    m["comment"] = "y" * 300_000
    m.save()
    for _ in damaged(files, root):
        pass
    build_player.build(root, progress=lambda *_: None)
    page = open_page(server(root=root))
    page.wait("HD.songs?.length")
    given = {p.relative_to(root).as_posix(): base64.b64encode(p.read_bytes()).decode() for p in sorted(root.glob("?*/*")) if p.parent.name != "_Player"}
    page.js("window.given = {}")
    for k, v in given.items():  # one at a time, since they are long
        page.js(f"given[{json.dumps(k)}] = {json.dumps(v)}; 1")
    albums, lyrics = page.js(f"{BUILD}(given)")
    want = page.js("LIBRARY.albums.map(({p, t, y, by, q, s}) => ({p, t, y, by, q, s: s.map(({i, f, t, a, c, l, g, n, k, d, rt, ra, b, z, r, q, ly, x}) => ({i, f, t, a, c, l, g, n, k, d, rt, ra, b, z, r, q, ly, x}))}))")
    got = [{k: a.get(k) for k in ("p", "t", "y", "by", "q")} | {"s": [{k: s.get(k) for k in "i f t a c l g n k d rt ra b z r q ly x".split()} for s in a["s"]]} for a in albums]
    want = [{k: a.get(k) for k in ("p", "t", "y", "by", "q")} | {"s": [{k: s.get(k) for k in "i f t a c l g n k d rt ra b z r q ly x".split()} for s in a["s"]]} for a in want]
    songs = lambda al: {a["p"] + "/" + s["f"]: {k: v for k, v in s.items() if v} for a in al for s in a["s"]}  # noqa: E731
    mine, theirs = songs(got), songs(want)
    assert mine.keys() == theirs.keys()
    assert {k: (mine[k], theirs[k]) for k in mine if mine[k] != theirs[k]} == {}
    assert len(lyrics) >= 1 and page.errors == []


# ---- they play ----

@pytest.fixture(scope="module")
def long_songs(tmp_path_factory):
    root = tmp_path_factory.mktemp("long") / "music"
    for n, (end, args) in enumerate({"mp3": ["-b:a", "128k"], "aac": ["-b:a", "128k"], "wav": [], "ogg": ["-c:a", "libvorbis"], "opus": ["-b:a", "96k"], "flac": []}.items(), 1):
        sound(root / "Mixed" / f"{n}.{end}", *args, seconds=40, rate=48000 if end == "opus" else 44100, tags={"title": end, "track": n, "album": "Mixed"})
    sound(root / "Mixed/7.mp3", "-b:a", "320k", seconds=40, tags={"title": "big", "track": 7, "album": "Mixed"})
    build_player.build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def mixed(long_songs, server, open_page):  # noqa: F811
    page = open_page(server(root=long_songs))
    page.wait("HD.songs?.length === 7")
    page.js(SAID)
    page.js("HD.songs.find(s => s.f === '2.aac').t = 'aac'")  # it has no tags
    return page


def test_each_plays_and_seeks(mixed):
    page = mixed
    for kind in ("mp3", "aac", "wav", "ogg", "opus", "big"):
        song(page, kind)
        page.wait(f"{PLAYS} && HD.state.queue[HD.state.pos].t === '{kind}'")
        page.js("HD.audio.currentTime = 30")
        page.wait("HD.audio.currentTime > 30.2 && !HD.audio.paused")
        assert page.js("HD.audio.src.includes('/stream/')") is False
        assert abs(page.js("HD.audio.duration") - 40) < 1, kind
    assert page.js("said") == [] and page.errors == []


@pytest.mark.parametrize("quality,made", [("opus-160", ["wav", "flac", "big"]), ("opus-320", ["wav", "flac"]), ("aac-128", ["wav", "flac", "big"])])
def test_songs_that_are_small_already_come_as_they_are(mixed, quality, made):
    """An MP3 of 128 kbps would only lose by being made again."""
    page = mixed
    page.js(f"HD.store.change('settings', s => ({{...s, quality: '{quality}'}}), {{}})")
    page.reload()
    page.wait("HD.songs?.length === 7")
    urls = page.js("Object.fromEntries(HD.songs.map(s => [s.f, HD.source.streamUrl(s)]))")
    ends = {"wav": "3.wav", "flac": "6.flac", "big": "7.mp3"}
    assert {f for f, u in urls.items() if "/stream/" in u} == {ends[m] for m in made}
    fmt, kbps = quality.split("-")
    assert f"format={fmt}&bitrate={kbps}" in urls["6.flac"]
    song(page, "flac")
    page.wait(f"{PLAYS} && HD.audio.src.includes('/stream/')")
    assert page.errors == []


def test_the_qualities_to_choose_from(mixed):
    for pick in ("quality", "offfmt"):
        got = mixed.js(f"[...document.querySelectorAll('#{pick} option')].map(o => o.value)")
        assert got[0] == "orig" and {f"{k}-{n}" for k in ("opus", "aac") for n in (128, 160, 320)} <= set(got)


@pytest.mark.parametrize("fmt", ["opus", "aac"])
@pytest.mark.parametrize("channels", [1, 2])
@pytest.mark.parametrize("kbps", [128, 160, 320])
def test_what_the_server_makes(server, tmp_path, fmt, channels, kbps):  # noqa: F811
    """Opus has no 320 kbps for one channel, so then it is made with two."""
    sound(tmp_path / "m/a.wav", "-ac", str(channels), seconds=20)
    with urllib.request.urlopen(server(root=tmp_path / "m") + f"stream/a.wav?format={fmt}&bitrate={kbps}", timeout=30) as r:
        assert r.status == 200
        data = r.read()
    out = tmp_path / "out"
    out.write_bytes(data)
    said = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(out)], capture_output=True, text=True, check=True).stdout)
    assert said["streams"][0]["codec_name"] == fmt and abs(float(said["format"]["duration"]) - 20) < .2
    if channels == 2:
        assert .6 * kbps < len(data) / 125 / 20 < 1.25 * kbps


@pytest.mark.parametrize("fmt", ["opus", "aac"])
def test_a_long_song_comes_whole(server, open_page, tmp_path, fmt):  # noqa: F811
    """AAC that ffmpeg wrote in one piece was damaged after two minutes, and the file kept for the next time was as well."""
    root = tmp_path / "m"
    sound(root / "A/1.flac", seconds=150, tags={"title": "Long", "album": "A"})
    build_player.build(root, progress=lambda *_: None)
    base = server(root=root)
    for _ in range(2):  # while it is made, and the one that was kept
        with urllib.request.urlopen(f"{base}stream/A/1.flac?format={fmt}&bitrate=128", timeout=40) as r:
            (tmp_path / "out").write_bytes(r.read())
        said = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp_path / "out"), "-f", "null", "-"], capture_output=True, text=True)
        assert (said.returncode, said.stderr) == (0, "")
    page = open_page(base)
    page.wait("HD.songs?.length === 1")
    page.js("HD.store.change('settings', s => ({...s, quality: '%s-160'}), {})" % fmt)
    page.reload()
    page.wait("HD.songs?.length === 1")
    page.js(SAID)
    song(page, "Long")
    page.wait(f"{PLAYS} && HD.audio.src.includes('format={fmt}')")
    for t in (20, 140):  # the server may not have come so far
        page.js("new Promise(r => setTimeout(r, 1200))")
        assert page.js("HD.audio.duration") == pytest.approx(150, abs=1) and page.js("HD.players.filter(a => a.u).length") == 1
        page.js(f"HD.audio.currentTime = {t}")
        page.wait(f"HD.audio.currentTime > {t}.3 && !HD.audio.paused")
    assert page.js("said") == [] and page.errors == []


def test_an_iphone_waits_for_the_whole_song(server, open_page, long_songs):  # noqa: F811
    """It takes no sound that can't be had in parts."""
    page = open_page(server(root=long_songs))
    page.send("Page.addScriptToEvaluateOnNewDocument", source="Object.defineProperty(navigator, 'vendor', {get: () => 'Apple Computer, Inc.'})")
    page.js("localStorage.setItem('hdplayer:settings', JSON.stringify({quality: 'aac-160'}))")
    page.reload()
    page.wait("HD.songs?.length === 7")
    song(page, "flac")
    page.wait(f"{PLAYS} && HD.audio.src.endsWith('&whole=1') && HD.audio.seekable.end(0) > 39")


def test_kinds_of_address(server, long_songs):  # noqa: F811
    base = server(root=long_songs)
    for name, kind in {"1.mp3": "audio/mpeg", "2.aac": "audio/aac", "3.wav": "audio/wav", "4.ogg": "audio/ogg", "5.opus": "audio/ogg"}.items():
        with urllib.request.urlopen(f"{base}Mixed/{name}") as r:
            assert r.headers["Content-Type"] == kind


def test_a_browser_without_them(mixed):
    """The server then sends another kind: AAC for lossy songs, and AAC in place of Opus."""
    page = mixed
    page.send("Page.addScriptToEvaluateOnNewDocument", source="{ const can = HTMLMediaElement.prototype.canPlayType; HTMLMediaElement.prototype.canPlayType = function (t) { return /ogg/.test(t) ? '' : can.call(this, t) } }")
    page.reload()
    page.wait("HD.songs?.length === 7")
    url = "HD.source.streamUrl(HD.songs.find(s => s.f === '%s'))"
    assert "format=aac&bitrate=320" in page.js(url % "4.ogg") and "/stream/" not in page.js(url % "1.mp3")
    page.js("HD.store.change('settings', s => ({...s, quality: 'opus-160'}), {})")
    page.reload()
    page.wait("HD.songs?.length === 7")
    assert "format=aac&bitrate=160" in page.js(url % "6.flac")


def test_the_cover_in_the_file(mixed, files, tmp_path):
    """For songs that are opened from outside the library."""
    import mutagen
    from mutagen import id3
    from mutagen.flac import Picture
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=teal:s=64x64", "-frames:v", "1", str(tmp_path / "c.png")], check=True)
    png, given = (tmp_path / "c.png").read_bytes(), []
    for name in ("lame.mp3", "x.wav", "x.ogg", "x.opus", "plain.mp3"):
        f = tmp_path / name
        f.write_bytes((files / "All" / name).read_bytes())
        m = mutagen.File(f)
        if name.endswith((".mp3", ".wav")):
            if m.tags is None:
                m.add_tags()
            coding = 1 if name == "lame.mp3" else 3
            m.tags.add(id3.APIC(encoding=coding, mime="image/png", type=3, desc="Ā" if coding == 1 else "", data=png))
        else:
            p = Picture()
            p.type, p.mime, p.data = 3, "image/png", png
            m["metadata_block_picture"] = base64.b64encode(p.write()).decode()
        m.save()
        given.append(f)
    mixed.js(HANDLES % json.dumps([[f.name, base64.b64encode(f.read_bytes()).decode()] for f in given]))
    got = mixed.js("""(async () => { const out = []; for (const h of handles) { const f = await h.getFile(); await HD.openFiles([f]); const b = HD.state.queue.find(s => s.f === f.name).al.art, i = b && await createImageBitmap(b); out.push(b && [b.type, b.size, i.width]) } return out })()""")
    assert got == [["image/png", len(png), 64]] * 5


# ---- the equaliser starts with the presets of github.com/xSwagboy69x/EQ-Presets ----

def test_the_presets_of_oli(mixed):
    page = mixed
    song(page, "mp3")
    page.wait(PLAYS)
    page.js("HD.ui.show('eq')")
    page.wait("document.querySelectorAll('#eq optgroup').length === 4")
    assert page.js("[HD.eq.bands.length, HD.eq.name, HD.eq.on]") == [18, "Flat", False]
    groups = page.js("[...document.querySelectorAll('#eq optgroup')].map(g => [g.label, [...g.children].map(o => o.textContent)])")
    pack = json.loads((build_player.PACK).read_text("utf-8"))["presets"]
    assert [g[0] for g in groups] == ["Age of the recording", "Genres", "Tone & space", "More"] and set(groups[1][1] + groups[2][1]) == set(pack)
    assert "Bass boost" in groups[3][1] and "Clear" not in groups[3][1]
    page.set("#eq select", "Clear")
    assert page.js("[HD.eq.on, HD.eq.name, HD.eq.bands]") == [True, "Clear", pack["Clear"]]
