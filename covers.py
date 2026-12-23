"""Gather small copies of the album covers into a few large sheets, so that the page can show many at once."""
import io
import json
import math
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scan import write

PX, ACROSS = 160, 8
EACH = ACROSS * ACROSS


def sheets(root, covers, out, cache_file):
    """Make or update the sheets. Gives {cover path: slot}, counting from 1. Covers that can't be read are left out.

    Slot n is on sheet (n - 1) // 64. A cover keeps its slot, and only sheets with a changed cover are written.
    """
    from PIL import Image
    root, out, cache_file = Path(root), Path(out), Path(cache_file)
    old = _load(cache_file)
    now, changed = {}, []
    for path in covers:
        stat = os.stat(root / path)
        size, mtime, slot, hue = old.get(path, (None, None, 0, None))
        same = (size, mtime) == (stat.st_size, stat.st_mtime_ns)
        now[path] = [stat.st_size, stat.st_mtime_ns, slot, hue if same else None]
        if not same or slot and not _sheet(out, slot).exists():
            changed.append(path)

    used = {slot for _, _, slot, _ in now.values()}
    free = (n for n in range(1, len(now) + len(used) + 2) if n not in used)
    for path in changed:
        now[path][2] = now[path][2] or next(free)

    on_sheet = defaultdict(list)
    for path, (_, _, slot, _) in now.items():
        if slot:
            on_sheet[(slot - 1) // EACH].append(path)
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for number in sorted({(now[path][2] - 1) // EACH for path in changed}):
            sheet = Image.new("RGB", (PX * ACROSS, PX * ACROSS))
            paths = on_sheet[number]
            for path, small in zip(paths, pool.map(lambda p: _small((root / p).read_bytes()), paths)):
                if small is None:
                    now[path][2] = 0
                    continue
                now[path][3] = light(small)
                at = (now[path][2] - 1) % EACH
                sheet.paste(small, (at % ACROSS * PX, at // ACROSS * PX))
            _save(sheet, out / f"{number}.webp")
    for number, paths in on_sheet.items():  # from a build that didn't look for the light yet
        paths = [path for path in paths if now[path][2] and now[path][3] is None]
        if paths:
            with Image.open(out / f"{number}.webp") as sheet:
                for path in paths:
                    x, y = (now[path][2] - 1) % EACH % ACROSS * PX, (now[path][2] - 1) % EACH // ACROSS * PX
                    now[path][3] = light(sheet.crop((x, y, x + PX, y + PX)))
    write(cache_file, json.dumps(now, ensure_ascii=False, separators=(",", ":")))
    return {path: slot for path, (_, _, slot, _) in now.items() if slot}


def lights(cache_file):
    """{cover path: hue from 1 to 360} for the covers that have a colour of their own."""
    return {path: hue for path, (_, _, slot, hue) in _load(Path(cache_file)).items() if slot and hue}


def light(cover):
    """The hue of the strongest colour of a cover, from 1 to 360 on the OKLCH wheel, or 0 for a cover without colour."""
    bins, total = defaultdict(lambda: [0.0, 0.0, 0.0]), 0.0
    data = cover.convert("RGB").resize((32, 32)).tobytes()
    pixels = [data[n:n + 3] for n in range(0, len(data), 3)]
    for pixel in pixels:
        r, g, b = ((x / 255 + .055) ** 2.4 / 1.055 ** 2.4 if x > 10 else x / 255 / 12.92 for x in pixel)
        k, m, s = (math.cbrt(x) for x in (.4122 * r + .5363 * g + .0515 * b, .2119 * r + .6807 * g + .1074 * b, .0883 * r + .2817 * g + .6300 * b))
        a, b = 1.978 * k - 2.4286 * m + .4506 * s, .0259 * k + .7828 * m - .8087 * s
        strength = a * a + b * b
        total += math.sqrt(strength)
        for part, x in enumerate((strength, a * math.sqrt(strength), b * math.sqrt(strength))):
            bins[int(math.degrees(math.atan2(b, a)) % 360 // 15)][part] += x
    if total / len(pixels) < .02:
        return 0
    _, a, b = max(bins.values())
    return round(math.degrees(math.atan2(b, a)) % 360) or 360


def _sheet(out, slot):
    return out / f"{(slot - 1) // EACH}.webp"


def _small(data):
    from PIL import Image, ImageOps
    try:
        with Image.open(io.BytesIO(data)) as im:
            im.draft("RGB", (PX * 2, PX * 2))
            return ImageOps.fit(im.convert("RGB"), (PX, PX), Image.Resampling.LANCZOS)
    except Exception:  # Pillow raises many kinds for damaged images
        return None


def _save(sheet, path):
    tmp = Path(f"{path}.tmp")
    try:
        sheet.save(tmp, "WEBP", quality=74, method=2)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _load(cache_file):
    try:
        return {path: (int(size), int(mtime), int(slot), hue[0] if hue else None) for path, (size, mtime, slot, *hue) in json.loads(cache_file.read_text("utf-8")).items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}
