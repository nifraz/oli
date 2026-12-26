"""Tests for Oli's online capabilities: 18-band EQ presets, static PWA build, and serve.py companion proxy."""
import json
import os
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import build_player
import build_web
import eq_presets
import info
import serve


def test_parse_feq_and_dedup(tmp_path):
    (tmp_path / "Car Stereo.feq").write_text("\n".join(["20", "-20"] + ["1.5"] * 16), "utf-8")
    (tmp_path / "car_stereo.feq").write_text("\n".join(["20", "-20"] + ["1.5"] * 16), "utf-8")
    (tmp_path / "Flat.feq").write_text("\n".join(["0"] * 18), "utf-8")
    (tmp_path / "EQ Paty.feq").write_text("\n".join(["3"] * 18), "utf-8")
    (tmp_path / "broken.feq").write_text("1\n2\n3\n", "utf-8")

    presets, cats = eq_presets.load_directory(tmp_path)
    assert "Car Stereo" in presets and "car_stereo" not in presets
    assert presets["Car Stereo"][:3] == [15, -15, 1.5]
    assert "Flat" not in presets
    assert "Party" in presets and cats["Party"] == "Genres"
    assert "broken" not in presets


def test_info_accepts_18_band_presets(tmp_path):
    file = tmp_path / "presets.json"
    file.write_text(json.dumps({"18B": [1] * 18, "Bad17": [1] * 17}), "utf-8")
    good, bad = info.presets(file)
    assert good == {"18B": [1] * 18} and bad == ["Bad17"]


def test_bundled_eq_presets_pack():
    pack = Path(__file__).resolve().parent.parent / "presets" / "eq-presets.json"
    data = json.loads(pack.read_text("utf-8"))
    assert len(data["bands"]) == 18
    assert len(data["presets"]) >= 90
    assert all(len(v) == 18 and all(-15 <= x <= 15 for x in v) for v in data["presets"].values())


def test_build_web_bundle(tmp_path):
    out = tmp_path / "dist"
    res = build_web.build_web(out)
    assert res["presets"] >= 90 and res["icons"] is True
    html = (out / "index.html").read_text("utf-8")
    assert 'rel="manifest"' in html
    assert '<script src="_Player/library.js">' not in html
    for rel in ("manifest.webmanifest", "sw.js", "presets-pack.json", "_headers", ".nojekyll",
                "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png"):
        assert (out / rel).exists(), f"missing {rel}"
    manifest = json.loads((out / "manifest.webmanifest").read_text("utf-8"))
    assert manifest["display"] == "standalone"


@pytest.fixture
def running_server(make_flac, tmp_path):
    music = tmp_path / "music"
    make_flac(music / "Album" / "01 - Tone.flac", freq=440, seconds=2, ALBUM="Test Album", TITLE="Tone", ARTIST="Singer")
    # Also create an ALAC .m4a file to verify ALAC transcoding
    alac = music / "Album" / "02 - Alac.m4a"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=520:duration=2:sample_rate=44100",
                    "-c:a", "alac", str(alac)], check=True)
    build_player.build(music, progress=lambda *_: None)
    web = tmp_path / "web"
    build_web.build_web(web)
    os.environ["OLI_SERVE_QUIET"] = "1"
    srv = serve.make_server(music, host="127.0.0.1", port=0, web_dir=web, token="secret123",
                            cache_dir=tmp_path / "cache", cache_mb=50)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{port}", music
    finally:
        srv.shutdown()
        srv.server_close()


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    return urllib.request.urlopen(req, timeout=15)


def test_serve_auth_cors_and_range(running_server):
    base, music = running_server
    # Public app shell loads without token
    with _get(f"{base}/") as r:
        assert r.status == 200 and b"Oli" in r.read()

    # Protected routes reject missing token
    with pytest.raises(urllib.error.HTTPError) as err:
        _get(f"{base}/api/meta")
    assert err.value.code == 401

    # Bearer token works and exposes CORS headers
    with _get(f"{base}/api/meta", {"Authorization": "Bearer secret123", "Origin": "https://oli.example"}) as r:
        assert r.status == 200
        assert r.headers["Access-Control-Allow-Origin"] == "https://oli.example"
        meta = json.loads(r.read())
        assert meta["transcode"] is True and "opus" in meta["formats"]

    # Range request returns 206 Partial Content with exact bytes
    raw = (music / "Album" / "01 - Tone.flac").read_bytes()
    with _get(f"{base}/Album/01%20-%20Tone.flac?token=secret123", {"Range": "bytes=0-127"}) as r:
        assert r.status == 206
        assert r.headers["Content-Range"] == f"bytes 0-127/{len(raw)}"
        assert r.read() == raw[:128]

    # Traversal attempt is blocked
    with pytest.raises(urllib.error.HTTPError) as err:
        _get(f"{base}/../web/index.html?token=secret123")
    assert err.value.code == 404


def test_serve_transcode_opus_and_alac_with_cache(running_server):
    base, _ = running_server
    # 1. Opus transcoding streams valid OggS bytes and caches them
    opus_url = f"{base}/stream/Album/01%20-%20Tone.flac?format=opus&bitrate=96&token=secret123"
    with _get(opus_url) as r:
        data1 = r.read()
        assert r.status == 200 and r.headers["Content-Type"] == "audio/ogg"
        assert data1.startswith(b"OggS") and len(data1) > 500

    # 2. Second request hits cache and supports Range (206)
    with _get(opus_url, {"Range": "bytes=0-63"}) as r:
        assert r.status == 206 and r.read() == data1[:64]

    # 3. ALAC .m4a -> FLAC transcoding outputs valid fLaC bytes
    alac_url = f"{base}/stream/Album/02%20-%20Alac.m4a?format=flac&token=secret123"
    with _get(alac_url) as r:
        flac_data = r.read()
        assert r.status == 200 and r.headers["Content-Type"] == "audio/flac"
        assert flac_data.startswith(b"fLaC") and len(flac_data) > 1000
