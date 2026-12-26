"""Build the hosted static PWA bundle for Oli (GitHub Pages, Cloudflare Pages, or serve.py --web-dir).

    python3 build_web.py [--out dist] [--eq-presets /path/to/EQ-Presets]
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
                  for do, name in (("prev", "Previous"), ("play", "Play or pause"), ("next", "Next"))],
}
# the pictures of that menu, on a square of 24: triangles have three corners, bars are left, top, right, bottom
SIGNS = {"prev": ([(19, 5), (19, 19), (8, 12)], [(5, 5, 7, 19)]),
         "play": ([(2, 5), (2, 19), (12, 12)], [(14, 5, 17, 19), (19, 5, 22, 19)]),
         "next": ([(5, 5), (5, 19), (16, 12)], [(17, 5, 19, 19)])}

CLOUDFLARE_HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: same-origin

/sw.js
  Cache-Control: no-cache

/index.html
  Cache-Control: no-cache

/presets-pack.json
  Cache-Control: public, max-age=86400

/icons/*
  Cache-Control: public, max-age=31536000, immutable
"""


def _sw_source(version):
    return f"""/* Oli Service Worker: caches the app shell and browsed metadata for instant startup and offline playback */
const CACHE = 'oli-shell-{version}';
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
  if (req.headers.has('authorization')) return;
  /* An address with a token is never kept. The app itself still opens from such a link without a connection */
  if (url.searchParams.has('token')) {{
    if (req.mode === 'navigate') e.respondWith(fetch(req).catch(() => caches.match('./index.html')));
    return;
  }}
  if (req.headers.has('range')) return;

  /* App shell, navigation, and _Player metadata scripts: network-first with cache fallback so updates and rescans arrive promptly */
  if (req.mode === 'navigate' || url.pathname.endsWith('/index.html') || url.pathname.endsWith('/') || /\\/_Player\\/[^/]+\\.js$/.test(url.pathname)) {{
    e.respondWith(fetch(req).then(res => {{
      if (res.ok) {{ const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }}
      return res;
    }}).catch(() => caches.match(req).then(r => r || (req.mode === 'navigate' ? caches.match('./index.html').then(x => x || caches.match('./')) : undefined))));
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
        for name, (triangle, bars) in SIGNS.items():
            big = Image.new("RGBA", (384, 384), (31, 143, 163, 0))  # drawn large and made smaller, for smooth edges
            draw = ImageDraw.Draw(big)
            draw.polygon([(x * 16, y * 16) for x, y in triangle], fill=(31, 143, 163, 255))
            for bar in bars:
                draw.rectangle([n * 16 for n in bar], fill=(31, 143, 163, 255))
            big.resize((96, 96), Image.Resampling.LANCZOS).save(icons_dir / f"{name}-96.png", "PNG")
        return True
    except Exception:
        return False


def build_web(out_dir, eq_dir=None, page_dir=HERE / "page"):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    html = build_player.page_text(page_dir)
    # Remove offline file:// _Player script tags so the hosted app boots cleanly without 404s
    html = html.replace('<script src="_Player/library.js"></script>\n', "")
    html = html.replace('<script src="_Player/info.js"></script>\n', "")
    html = html.replace("<title>Oli</title>", f"<title>Oli</title>\n{PWA_HEAD}", 1)
    (out / "index.html").write_text(html, "utf-8", newline="\n")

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
    (out / "manifest.webmanifest").write_text(json.dumps(MANIFEST, indent=2) + "\n", "utf-8", newline="\n")

    version = hashlib.sha256((html + pack_dst.read_text("utf-8")).encode("utf-8")).hexdigest()[:12]
    (out / "sw.js").write_text(_sw_source(version), "utf-8", newline="\n")
    (out / "_headers").write_text(CLOUDFLARE_HEADERS, "utf-8", newline="\n")
    (out / ".nojekyll").write_text("", "utf-8")

    return {"out": str(out.resolve()), "version": version, "presets": preset_count, "icons": icons_ok}


def main():
    parser = argparse.ArgumentParser(description="Build the hosted static PWA bundle for Oli.")
    parser.add_argument("--out", type=Path, default=HERE / "dist", help="output directory (default: ./dist)")
    parser.add_argument("--eq-presets", type=Path, default=None, help="optional directory of .feq presets to import")
    args = parser.parse_args()
    done = build_web(args.out, eq_dir=args.eq_presets)
    print(f"Built static PWA in {done['out']} (v={done['version']}, {done['presets']} EQ presets, icons={'yes' if done['icons'] else 'no'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
