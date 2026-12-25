"""What a build puts beside the page on Windows."""
import subprocess
import sys

import pytest

import build_player
import desktop

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="for Windows")


def shortcut(file):
    done = subprocess.run(["powershell", "-NoProfile", "-Command", f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut('{file}'); $s.TargetPath; $s.Arguments; $s.IconLocation"],
                          capture_output=True, text=True, check=True)
    return done.stdout.split("\n")


def test_beside_the_page(own_library, monkeypatch, capsys):
    root = own_library.parent
    monkeypatch.setattr(sys, "argv", ["build_player.py", str(root)])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **_: None, raising=False)
    assert build_player.main() == 0 and "shortcut" not in capsys.readouterr().out
    target, arguments, icon = shortcut(root / "Oli.lnk")[:3]
    assert target.lower().endswith(("msedge.exe", "chrome.exe")) and arguments == f'--app="{(root / "Player.html").resolve().as_uri()}"' and "oli.ico" in icon
    before = (root / "Oli.lnk").stat().st_mtime_ns
    assert desktop.beside(root) == "" and (root / "Oli.lnk").stat().st_mtime_ns == before


def test_not_for_a_preview(own_library, monkeypatch):
    root = own_library.parent
    monkeypatch.setattr(sys, "argv", ["build_player.py", str(root), "--preview"])
    monkeypatch.setattr(sys.stdout, "reconfigure", lambda **_: None, raising=False)
    assert build_player.main() == 0 and not (root / "Oli.lnk").exists() and not (root / "Update Oli.cmd").exists()


def test_the_update_file(own_library, tmp_path):
    """Run for real, from another folder and with a name that needs care."""
    root = own_library.parent
    here = root.rename(root.with_name("my 100% music & more"))
    file = here / "Update Oli.cmd"
    file.write_bytes(desktop.update_text(here).replace("timeout /t 20", "rem").encode())
    done = subprocess.run(r'".\Update Oli.cmd"', shell=True, cwd=here, capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=100)
    assert " songs in " in done.stdout and "Done. Reload Oli" in done.stdout, done.stdout + done.stderr


def test_paths_inside_and_outside(tmp_path):
    inside = desktop.update_text(tmp_path, python=r"C:\py\python.exe", here=tmp_path / "scripts" / "player")
    assert r'"%~dp0scripts\player\build_player.py" "%~dp0."' in inside
    assert f'"{tmp_path / "build_player.py"}"' in desktop.update_text(tmp_path / "music", here=tmp_path)
