import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]
import build_player  # noqa: E402
import history  # noqa: E402
import info  # noqa: E402
from browser import _built, _sample, lib, library, open_page, own_library  # noqa: E402,F401

info.PRESETS = lambda: None  # not the presets of this computer
history.LOG = lambda: None  # nor what was played on it
build_player.OLD = HERE / "no-old-page"  # the tests are for the page in page/, also where an older one is kept


TEMP = tempfile.TemporaryDirectory(prefix="oli-tests-", dir=Path.home())
# not in the usual place: browsers don't let a page read folders in AppData, or with a dot in front
os.environ["PYTEST_DEBUG_TEMPROOT"] = TEMP.name


@pytest.fixture
def make_flac():
    def make(path, freq=440, seconds=1, **tags):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        meta = [x for k, v in tags.items() for x in ("-metadata", f"{k}={v}")]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        f"sine=frequency={freq}:duration={seconds}:sample_rate=44100",
                        *meta, str(path)], check=True)
        return path
    return make
