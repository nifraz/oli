"""Build the hosted static PWA bundle for Oli (GitHub Pages, Cloudflare Pages, or serve.py --web-dir).

    python3 build_web.py [--out dist] [--eq-presets /path/to/EQ-Presets] [--id oli/]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import build_player
import eq_presets

HERE = Path(__file__).resolve().parent
DEFAULT_PACK = HERE / "presets" / "eq-presets.json"

PWA_HEAD = (
    '<link rel="manifest" href="manifest.webmanifest">'
    '<link rel="apple-touch-icon" href="icons/icon-192.png">'
    '<meta name="mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-capable" content="yes">'
    '<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">'
)

MANIFEST = {
    "name": "Oli",
    "short_name": "Oli",
    "description": "A player for the music you own: local folders, self-hosted streaming, equaliser, spectrum and offline playback.",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    # the top row of Oli can stand in the title bar. page/8x-app.js makes room for the buttons of the window
    "display_override": ["window-controls-overlay"],
    "background_color": "#090e12",
    "theme_color": "#090e12",  # Android also paints the bar at the bottom of the screen with it
    # a second start, or a choice from the menu below, comes to the window that is open. page/9-start.js does what "do" says
    "launch_handler": {"client_mode": ["focus-existing", "auto"]},
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
    # the menu of Oli's icon on the taskbar
    "shortcuts": [{"name": name, "url": f"./?do={do}", "icons": [{"src": f"icons/{do}-96.png", "sizes": "96x96", "type": "image/png"}]}
                  for do, name in (("prev", "Previous"), ("play", "Play or pause"), ("next", "Next"), ("shuffle", "Shuffle everything"), ("search", "Search"))],
    # "Open with" in the file manager. page/8y-files.js plays what comes
    "file_handlers": [{"action": "./?do=open", "accept": {"audio/flac": [".flac"], "audio/mp4": [".m4a"], "audio/mpeg": [".mp3"], "audio/aac": [".aac"],
                                                              "audio/wav": [".wav"], "audio/ogg": [".ogg", ".oga", ".opus"]}}],
    # in the window that asks whether to install it
    "screenshots": [{"src": f"screens/{name}.webp", "type": "image/webp", "form_factor": shape, "label": label} for name, shape, label in (
        ("library", "wide", "The library, with filters, the songs under their albums, and what plays now"),
        ("home", "wide", "Home, with what you played last and what you forgot"),
        ("sound", "wide", "A live picture of the sound, with the equaliser"),
        ("app-home", "narrow", "Home on a phone"), ("app-songs", "narrow", "The songs on a phone"), ("app-playing", "narrow", "Now playing on a phone"))],
}
# the pictures of that menu, on a square of 24, each a list of shapes: a triangle has three corners, a bar is left, top, right, bottom, and a line has its width first
SIGNS = {"prev": [[(19, 5), (19, 19), (8, 12)], (5, 5, 7, 19)],
         "play": [[(2, 5), (2, 19), (12, 12)], (14, 5, 17, 19), (19, 5, 22, 19)],
         "next": [[(5, 5), (5, 19), (16, 12)], (17, 5, 19, 19)],
         "shuffle": [(2.4, [(3, 7), (7, 7), (15, 17), (18, 17)]), (2.4, [(3, 17), (7, 17), (15, 7), (18, 7)]), [(17, 3), (17, 11), (22, 7)], [(17, 13), (17, 21), (22, 17)]],
         "search": [(2.8, [(10.5, 10.5)]), (2.8, [(15, 15), (20.5, 20.5)])]}  # the ring of a glass is a line around one point

CLOUDFLARE_HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: same-origin

/sw.js
  Cache-Control: no-cache

/index.html
  Cache-Control: no-cache

/version.json
  Cache-Control: no-cache

/presets-pack.json
  Cache-Control: public, max-age=86400

/icons/*
  Cache-Control: public, max-age=31536000, immutable
"""


def _sw_source(version):
    return f"""/* Oli Service Worker: caches the app shell and browsed metadata for instant startup and offline playback */
const CACHE = 'oli-shell-{version}';
const PATIENCE = 2500;
const SHELL = ['./', './index.html', './manifest.webmanifest', './presets-pack.json', './icons/icon-192.png', './icons/icon-512.png'];

self.addEventListener('install', e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL).catch(() => {{}})).then(() => self.skipWaiting()));
}});

self.addEventListener('activate', e => {{
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('oli-shell-') && k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
}});

self.addEventListener('fetch', e => {{
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (url.pathname.includes('/stream/') || url.pathname.includes('/api/')) return;
  if (url.pathname.endsWith('/version.json')) return; // whether there is a new version is asked of the server itself
  if (req.headers.has('authorization')) return;
  /* An address with a token is never kept. The app itself still opens from such a link without a connection */
  if (url.searchParams.has('token')) {{
    if (req.mode === 'navigate') e.respondWith(fetch(req).catch(() => caches.match('./index.html')));
    return;
  }}
  if (req.headers.has('range')) return;

  /* The page itself comes from the server, but a server that says nothing keeps nobody waiting: then it is the copy, and what comes later is for the next time */
  if (req.mode === 'navigate') {{
    const saved = () => caches.match(req).then(r => r || caches.match('./index.html')).then(r => r || caches.match('./'));
    const net = fetch(req).then(res => {{
      if (res.ok) {{ const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(req, copy))); }}
      return res;
    }});
    const late = new Promise(done => setTimeout(done, PATIENCE)).then(saved);
    e.respondWith(Promise.race([net, late.then(r => r || net)]).catch(() => saved().then(r => r || Response.error())));
    e.waitUntil(net.catch(() => {{}}));
    return;
  }}

  /* App shell and _Player metadata scripts: network-first with cache fallback so updates and rescans arrive promptly */
  if (url.pathname.endsWith('/index.html') || url.pathname.endsWith('/') || /\\/_Player\\/[^/]+\\.js$/.test(url.pathname)) {{
    e.respondWith(fetch(req).then(res => {{
      if (res.ok) {{ const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }}
      return res;
    }}).catch(() => caches.match(req).then(r => r || Response.error())));
    return;
  }}

  /* Static assets & _Player metadata/covers: stale-while-revalidate */
  e.respondWith(caches.match(req).then(hit => {{
    const net = fetch(req).then(res => {{
      if (res.ok) {{ const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }}
      return res;
    }}).catch(() => hit);
    return hit || net;
  }}));
}});
"""


def _write_icons(out_dir):
    icons_dir = out_dir / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    ico = HERE / "oli.ico"
    try:
        from PIL import Image, ImageDraw
        with Image.open(ico) as im:
            # Pick the largest frame inside oli.ico
            best = im.convert("RGBA")
            for size in (192, 512):
                best.resize((size, size), Image.Resampling.LANCZOS).save(icons_dir / f"icon-{size}.png", "PNG")
            # Maskable icon with safe-zone padding on dark Oli background
            bg = Image.new("RGBA", (512, 512), (9, 14, 18, 255))
            inner = best.resize((384, 384), Image.Resampling.LANCZOS)
            bg.paste(inner, (64, 64), inner)
            bg.save(icons_dir / "icon-maskable-512.png", "PNG")
        ink = (31, 143, 163, 255)
        for name, shapes in SIGNS.items():
            big = Image.new("RGBA", (384, 384), (*ink[:3], 0))  # drawn large and made smaller, for smooth edges
            draw = ImageDraw.Draw(big)
            for shape in shapes:
                if isinstance(shape, list):
                    draw.polygon([(x * 16, y * 16) for x, y in shape], fill=ink)
                elif len(shape) == 4:
                    draw.rectangle([n * 16 for n in shape], fill=ink)
                elif len(shape[1]) == 1:
                    [(x, y)], r = shape[1], 7
                    draw.ellipse([(x - r) * 16, (y - r) * 16, (x + r) * 16, (y + r) * 16], outline=ink, width=round(shape[0] * 16))
                else:
                    draw.line([(x * 16, y * 16) for x, y in shape[1]], fill=ink, width=round(shape[0] * 16), joint="curve")
            big.resize((96, 96), Image.Resampling.LANCZOS).save(icons_dir / f"{name}-96.png", "PNG")
        return True
    except Exception:
        return False


def _screenshots(out_dir):
    """The pictures of the manifest, with their sizes."""
    (out_dir / "screens").mkdir(exist_ok=True)
    pictures = []
    for picture in MANIFEST["screenshots"]:
        data = (HERE / picture["src"]).read_bytes()
        (out_dir / picture["src"]).write_bytes(data)
        pictures.append({**picture, "sizes": "{}x{}".format(*_webp_size(data))})
    return pictures


def _webp_size(data):
    """Read from the file itself, since Pillow may not be there."""
    kind = data[12:16]
    if kind == b"VP8X":
        return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    if kind == b"VP8L":
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    return int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF


def build_web(out_dir, eq_dir=None, page_dir=HERE / "page", app_id=None):
    """`app_id` is what a browser knows the installed app by. Without it that is the address of the page."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    html = build_player.page_text(page_dir)
    # Remove offline file:// _Player script tags so the hosted app boots cleanly without 404s
    html = html.replace('<script src="_Player/library.js"></script>\n', "")
    html = html.replace('<script src="_Player/info.js"></script>\n', "")
    html = html.replace("<title>Oli</title>", f"<title>Oli</title>\n{PWA_HEAD}", 1)

    pack_dst = out / "presets-pack.json"
    if eq_dir and Path(eq_dir).is_dir():
        preset_count = eq_presets.export_pack(eq_dir, pack_dst)
    elif DEFAULT_PACK.is_file():
        raw = DEFAULT_PACK.read_text("utf-8")
        pack_dst.write_text(raw, "utf-8", newline="\n")
        preset_count = len(json.loads(raw).get("presets", {}))
    else:
        pack_dst.write_text('{"v":1,"bands":[],"presets":{},"categories":{}}\n', "utf-8", newline="\n")
        preset_count = 0

    icons_ok = _write_icons(out)
    manifest = {**MANIFEST, **({"id": app_id} if app_id else {}), "screenshots": _screenshots(out)}
    (out / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2) + "\n", "utf-8", newline="\n")

    # an open page knows its own build, and asks version.json now and then whether there is another
    build = hashlib.sha256((html + pack_dst.read_text("utf-8") + _sw_source("") + json.dumps(manifest)).encode("utf-8")).hexdigest()[:12]
    (out / "index.html").write_text(html.replace("<title>", f'<meta name="build" content="{build}">\n<title>', 1), "utf-8", newline="\n")
    (out / "version.json").write_text(json.dumps({"version": build_player.VERSION, "build": build}) + "\n", "utf-8", newline="\n")
    (out / "sw.js").write_text(_sw_source(build), "utf-8", newline="\n")
    (out / "_headers").write_text(CLOUDFLARE_HEADERS, "utf-8", newline="\n")
    (out / ".nojekyll").write_text("", "utf-8")

    return {"out": str(out.resolve()), "version": build_player.VERSION, "build": build, "presets": preset_count, "icons": icons_ok}


def main():
    parser = argparse.ArgumentParser(description="Build the hosted static PWA bundle for Oli.")
    parser.add_argument("--out", type=Path, default=HERE / "dist", help="output directory (default: ./dist)")
    parser.add_argument("--eq-presets", type=Path, default=None, help="optional directory of .feq presets to import")
    parser.add_argument("--id", default=None, help="fixed identity of the installed app, such as oli/ (default: the address of the page)")
    parser.add_argument("--version", action="version", version=f"Oli {build_player.VERSION}")
    args = parser.parse_args()
    done = build_web(args.out, eq_dir=args.eq_presets, app_id=args.id)
    print(f"Built static PWA in {done['out']} (Oli {done['version']}, build {done['build']}, {done['presets']} EQ presets, icons={'yes' if done['icons'] else 'no'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
