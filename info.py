"""What the build adds beside the songs: equaliser presets from MusicBee."""
import json
import os
from pathlib import Path

LOUDEST = 15  # dB, either way


def PRESETS():
    """MusicBee's folder of presets on this computer, from its installer or from the Microsoft Store, or None."""
    places = []
    if os.environ.get("APPDATA"):
        places.append(Path(os.environ["APPDATA"]) / "MusicBee" / "Equaliser")
    if os.environ.get("LOCALAPPDATA"):
        places += Path(os.environ["LOCALAPPDATA"], "Packages").glob("*MusicBee*/LocalCache/Roaming/MusicBee/Equaliser")
    return next((p for p in places if p.is_dir()), None)


def presets(folder):
    """({name: a level in dB for each band}, names of the files that can't be used) from the .sde files in a folder."""
    good, bad = {}, []
    for file in sorted(Path(folder).glob("*.sde")):
        try:
            pairs = (line.split("=", 1) for line in file.read_text("utf-8-sig").splitlines() if "=" in line)
            values = {name.strip(): value.strip() for name, value in pairs}
            bands = int(values["Bands"])
            if bands not in (10, 15):
                raise ValueError(bands)
            levels = [float(values[f"Left{n}"]) for n in range(1, bands + 1)]
            good[file.stem] = [max(-LOUDEST, min(LOUDEST, level)) for level in levels]
        except (OSError, ValueError, KeyError):
            bad.append(file.stem)
    return good, bad


def last(file):
    """The data of the last build, for what can't be read this time."""
    try:
        text = Path(file).read_text("utf-8")
        found = json.loads(text[text.index("=") + 1:].rstrip(";\n"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}
