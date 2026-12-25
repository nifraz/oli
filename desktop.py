"""What a build puts beside Player.html on Windows: "Update Oli.cmd", which builds again, and a shortcut that opens Oli in a window of its own."""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPDATE, SHORTCUT = "Update Oli.cmd", "Oli.lnk"
BROWSERS = {"Chrome": r"Google\Chrome\Application\chrome.exe", "MSEdge": r"Microsoft\Edge\Application\msedge.exe"}
PLACES = ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")
MAKE = """$ErrorActionPreference = 'Stop'
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:OLI_LINK)
if ($s.Arguments -like ('*' + $env:OLI_PAGE + '*')) { exit }
$s.TargetPath = $env:OLI_BROWSER; $s.Arguments = '--app="' + $env:OLI_PAGE + '"'; $s.WorkingDirectory = $env:OLI_ROOT
$s.IconLocation = $env:OLI_ICON; $s.Description = 'Oli, your music'; $s.Save()"""


def update_text(root, python=sys.executable, here=HERE):
    """A batch file that finds its folder by itself, as an outside drive may get another letter."""
    try:
        script = "%~dp0" + _plain(here.relative_to(root) / "build_player.py")
    except ValueError:
        script = _plain(here / "build_player.py")
    return "\r\n".join(["@echo off", "chcp 65001 >nul", "title Update Oli", "echo Looking for new and changed songs...", "echo.",
                        f'"{_plain(python)}" "{script}" "%~dp0."',
                        "echo.", "if errorlevel 1 (", "  echo Oli is as it was before.", "  pause", ") else (",
                        "  echo Done. Reload Oli if it is open.", "  timeout /t 20", ")", ""])


def _plain(path):
    return str(path).replace("%", "%%")


def browser():
    """The browser that opens web pages kept on this computer, as Oli's data is in that one. Else the other one, or None."""
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.html\UserChoice") as key:
            chosen = winreg.QueryValueEx(key, "ProgId")[0]
    except OSError:
        chosen = ""
    for name in sorted(BROWSERS, key=lambda name: not chosen.startswith(name)):
        for place in PLACES:
            file = Path(os.environ.get(place) or "-", BROWSERS[name])
            if file.is_file():
                return file


def beside(root, page="Player.html"):
    """Write both. A shortcut that already opens this page stays as it is. Returns what went wrong, or ""."""
    root = Path(root).resolve()
    try:
        file, text = root / UPDATE, update_text(root).encode()
        if not file.exists() or file.read_bytes() != text:
            file.write_bytes(text)
        found = browser()
        if not found:
            return "no Chrome or Edge for the shortcut"
        done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", MAKE], capture_output=True, text=True, timeout=60,
                              env={**os.environ, "OLI_LINK": str(root / SHORTCUT), "OLI_PAGE": (root / page).as_uri(), "OLI_BROWSER": str(found),
                                   "OLI_ROOT": str(root), "OLI_ICON": str(HERE / "oli.ico")})
        return done.stderr.strip().split("\n")[0] if done.returncode else ""
    except (OSError, subprocess.TimeoutExpired) as e:
        return str(e)
