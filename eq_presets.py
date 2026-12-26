"""Import 18-band .feq equaliser presets (such as /home/nifraz/EQ-Presets) into Oli's JSON format."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

LOUDEST = 15
BANDS_18 = (55, 77, 110, 156, 220, 311, 440, 622, 880, 1200, 1800, 2500, 3500, 5000, 7000, 10000, 14000, 20000)

TYPOS = {
    "Paty": "Party",
    "PopEQ": "Pop EQ",
    "ShimmerVox": "Shimmer Vox",
    "SpitClear": "Spit Clear",
    "PresentDrum": "Present Drum",
    "PrePhoneCut": "Pre-Phone Cut",
    "possibleBass": "Possible Bass",
    "lo-fidelity": "Lo-Fidelity",
    "teeny-weeny-wacky": "Teeny Weeny Wacky",
    "premaster EQ": "Premaster EQ",
    "dark 'n' dull": "Dark 'n' Dull",
    "bright 'n' punchy": "Bright 'n' Punchy",
}

GENRE_RE = re.compile(
    r"\b(acoustic|alt|alternative|chamber|classical|club|dance|death|disco|drum|heavy|jazz|latin|live|metal|new age|party|pop|reggae|rock|soft|strings|techno|vocal)\b",
    re.I,
)


def parse_feq(text):
    """Parse an 18-band .feq text into a list of 18 clamped floats, or None if invalid."""
    values = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            v = float(line)
        except ValueError:
            return None
        if not math.isfinite(v):
            return None
        clamped = max(-LOUDEST, min(LOUDEST, v))
        values.append(int(clamped) if clamped == int(clamped) else round(clamped, 2))
    return values if len(values) == 18 else None


def clean_name(stem):
    """Turn a raw .feq filename stem into a readable preset label."""
    name = stem.strip()
    name = re.sub(r"^(?:EQ\s+|foo_)", "", name, flags=re.I)
    name = re.sub(r"^(?:10|20|30)-(?:(?:10|20|30)(?:-band|\s+Band)\s+)?", "", name, flags=re.I)
    name = re.sub(r"^destination-\s*", "", name, flags=re.I)
    name = name.replace("_", " ")
    name = re.sub(r"&(?!\s)", " & ", name)
    name = re.sub(r"(?<!\s)&", " & ", name)
    name = re.sub(r"\s+", " ", name).strip()
    for bad, good in TYPOS.items():
        if name.lower() == bad.lower():
            name = good
            break
    if name.islower() or name.isupper():
        name = " ".join(w.capitalize() if w.lower() not in {"&", "n", "'n'", "of"} else w.lower() for w in name.split())
    elif name and name[0].islower():
        name = name[0].upper() + name[1:]
    # Capitalize known abbreviations cleanly
    name = re.sub(r"\bEq\b", "EQ", name)
    name = re.sub(r"\bV\b", "V", name)
    name = re.sub(r"\bBass & Treble\b", "Bass & Treble", name, flags=re.I)
    return name


def _preference_rank(rel_path):
    """Lower is better when choosing the canonical name among duplicate curves."""
    stem = rel_path.stem
    in_root = 0 if len(rel_path.parts) == 1 else 1
    no_foo = 0 if not stem.lower().startswith("foo_") else 1
    no_underscore = 0 if "_" not in stem else 1
    has_upper = 0 if any(c.isupper() for c in stem) else 1
    return (in_root, no_foo, no_underscore, has_upper, len(stem), stem.lower())


def load_directory(folder):
    """Read all .feq files in folder, returning deduplicated {name: [18 bands]} and category hints."""
    root = Path(folder)
    by_curve = {}
    for file in sorted(root.rglob("*.feq")):
        vals = parse_feq(file.read_text("utf-8", errors="replace"))
        if not vals or all(v == 0 for v in vals):
            continue
        rel = file.relative_to(root)
        by_curve.setdefault(tuple(vals), []).append(rel)

    presets = {}
    categories = {}
    used_lower = set()
    for curve, rels in sorted(by_curve.items(), key=lambda kv: clean_name(min(kv[1], key=_preference_rank).stem).lower()):
        best = min(rels, key=_preference_rank)
        base = clean_name(best.stem)
        name, suffix = base, 2
        while name.lower() in used_lower:
            # Differentiate variants (e.g. foo_bass vs bass, or 10/20/30-band variants)
            if best.stem.lower().startswith("foo_"):
                candidate = f"{base} (Alt)"
                if candidate.lower() not in used_lower:
                    name = candidate
                    break
            name = f"{base} ({suffix})"
            suffix += 1
        used_lower.add(name.lower())
        presets[name] = list(curve)
        categories[name] = "Genres" if GENRE_RE.search(name) else "Tone & Space"
    return presets, categories


def export_pack(folder, out_file):
    """Write a compact JSON pack usable by both build_web.py and Oli's EQ panel."""
    presets, categories = load_directory(folder)
    payload = {
        "v": 1,
        "bands": list(BANDS_18),
        "presets": presets,
        "categories": categories,
    }
    out = Path(out_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    return len(presets)


def main():
    parser = argparse.ArgumentParser(description="Convert .feq presets into Oli's bundled preset pack.")
    parser.add_argument("folder", type=Path, help="folder containing .feq preset files")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "presets" / "eq-presets.json")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f"not a directory: {args.folder}")
    count = export_pack(args.folder, args.out)
    print(f"Exported {count} unique 18-band presets to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
