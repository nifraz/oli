"""Run the tests in Chrome, a few groups at a time. The groups where Edge can differ run in Edge too.

    python tests/run.py [--browser chrome|edge|both] [-k words] [group ...]

A group is the middle of a file name, test_<group>.py. Without groups, all of them run.
"""
import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
NO_PAGE = {"tags", "scan", "history", "catalogue", "agents", "agent_tools", "agent_server", "agent_bridge"}  # these never open a browser, so once is enough
EDGE = {"sound", "sound_basics", "tools", "join", "live", "meters", "whole", "visuals", "saving", "safe", "mood", "practice"}  # sound, graphics and saving
parser = argparse.ArgumentParser()
parser.add_argument("groups", nargs="*")
parser.add_argument("--browser", choices=["chrome", "edge", "both"], help="this one for all groups")
parser.add_argument("-k", default="")
parser.add_argument("--jobs", type=int, default=2, help="how many at once")
args = parser.parse_args()
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a failure may hold any character
groups = args.groups or sorted(f.stem[5:] for f in HERE.glob("test_*.py"))


def browsers(group):
    if group in NO_PAGE:
        return ["chrome"]
    if args.browser in ("chrome", "edge"):
        return [args.browser]
    return ["chrome", "edge"] if args.browser == "both" or group in EDGE else ["chrome"]


def run(job):
    group, browser = job
    start = time.time()
    done = subprocess.run([sys.executable, "-m", "pytest", str(HERE / f"test_{group}.py"), "-q", "-p", "no:cacheprovider",
                           *(["-k", args.k] if args.k else [])], env={**os.environ, "PLAYER_BROWSER": browser}, cwd=HERE.parent,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = done.stdout.splitlines()
    bad = [x[:300] for x in lines if re.match(r"E  |FAILED|ERROR", x)][:40] if done.returncode else []
    print(f"{browser} {group}: {lines[-1] if lines else done.stderr[-300:]} ({time.time() - start:.0f} s)", *bad, sep="\n    ", flush=True)
    return done.returncode in (0, 5)  # 5: no test has these words


with ThreadPoolExecutor(args.jobs) as pool:
    ok = list(pool.map(run, [(g, b) for g in groups for b in browsers(g)]))
print("ALL PASSED" if all(ok) else f"{ok.count(False)} RUNS FAILED")
sys.exit(not all(ok))
