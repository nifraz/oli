"""Minimal companion static server & on-the-fly transcoding proxy for Oli.

    python3 serve.py /path/to/music --port 8080 --web-dir dist

Serves _Player/* and audio files with HTTP Range (206) and CORS headers, plus
optional ffmpeg transcoding (/stream/<path>?format=opus&bitrate=160) for mobile
bandwidth savings and for what a browser does not play, such as ALAC in Chrome. With --profiles each listener has
favourites, ratings, playlists and plays of their own on all their devices (people.py).
"""
import argparse
import contextlib
import errno
import gzip
import hashlib
import hmac
import ipaddress
import json
import mimetypes
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import agent_tools
import agents
import build_player
import info
import people
import sung
from catalogue import Catalogue
from scan import AUDIO, ScanStopped, changed

HERE = Path(__file__).resolve().parent
AUDIO_EXTS = set(AUDIO)
TEXT_EXTS = {".html", ".css", ".js", ".json", ".webmanifest"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
PLAYER_PUBLIC = {"_Player/library.js", "_Player/info.js", "_Player/lyrics.js", "_Player/story.js"}
ALLOWED_BITRATES = {64, 96, 128, 160, 192, 256, 320}
# pieces of a second. In one piece, a long song that goes through a pipe comes out damaged
PIECES = ["-movflags", "empty_moov+default_base_moof", "-frag_duration", "1000000", "-f", "mp4"]
FORMATS = {  # Opus takes no more than 256 kbps for one channel, and ffmpeg stops if it is asked to
    "opus": ("audio/ogg", ".ogg", lambda br: [*(["-ac", "2"] if br > 256 else []), "-c:a", "libopus", "-b:a", f"{br}k", "-f", "ogg"]),
    "aac": ("audio/mp4", ".m4a", lambda br: ["-c:a", "aac", "-b:a", f"{br}k", *PIECES]),
    "flac": ("audio/flac", ".flac", lambda _br: ["-c:a", "flac", "-f", "flac"]),
}
HOSTED = "https://nifraz.github.io"  # the published Oli
LOCAL_NAMES = (".localhost", ".local", ".lan", ".home", ".home.arpa", ".internal", ".test", ".ts.net")
WEB_PUBLIC = {"", "index.html", "manifest.webmanifest", "sw.js", "version.json", "presets-pack.json"}
RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
SMALL, LARGE = 20_000, 40_000_000  # bytes that may be sent to the server: for most things, and for what a profile saves
ASKED = 200_000  # bytes of one request of an AI agent
BUILT = re.compile(rb'"built":\s*"[^"]*",?')

mimetypes.add_type("audio/flac", ".flac")
mimetypes.add_type("audio/mp4", ".m4a")
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("audio/aac", ".aac")
mimetypes.add_type("audio/wav", ".wav")
mimetypes.add_type("audio/ogg", ".ogg")
mimetypes.add_type("audio/ogg", ".oga")
mimetypes.add_type("audio/ogg", ".opus")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("application/manifest+json", ".webmanifest")


def _windows_colours():
    """The older window of Windows shows colours only when it is asked to."""
    if sys.platform != "win32":
        return True
    import ctypes
    screen, mode = ctypes.windll.kernel32, ctypes.c_ulong()
    out = ctypes.c_void_p(screen.GetStdHandle(-11))
    return bool(screen.GetConsoleMode(out, ctypes.byref(mode)) and screen.SetConsoleMode(out, mode.value | 4))


def has_colours(out):
    return bool(out and out.isatty() and not os.environ.get("NO_COLOR") and os.environ.get("TERM") != "dumb" and _windows_colours())


def many(n, thing):
    return f"{n:,} {thing}{'' if n == 1 else 's'}"


# what a connection ends with when the other device has left the network. Windows has names of its own for them
GONE = {getattr(errno, before + name) for name in ("EHOSTUNREACH", "EHOSTDOWN", "ENETUNREACH", "ENETDOWN", "ENETRESET", "ETIMEDOUT")
        for before in ("", "WSA") if hasattr(errno, before + name)}
# the first that is found counts, since most browsers also say that they are Chrome or Safari
BROWSERS = {"Edg": "Edge", "OPR/": "Opera", "SamsungBrowser": "Samsung Internet", "Firefox": "Firefox", "FxiOS": "Firefox", "CriOS": "Chrome", "Chrome": "Chrome", "Safari": "Safari"}
SYSTEMS = {"iPhone": "iPhone", "iPad": "iPad", "Android": "Android", "CrOS": "ChromeOS", "Windows": "Windows", "Mac OS X": "Mac", "Linux": "Linux"}


def device(agent):
    """"Chrome on Android", or as much of it as is known. Only names from the lists above, since anyone can send anything."""
    known = (next((name for sign, name in names.items() if sign in (agent or "")), "") for names in (BROWSERS, SYSTEMS))
    return " on ".join(filter(None, known))


class Terminal:
    """What the server says while it runs: who connects, the songs they load, scans, and what goes wrong."""
    AGAIN = 900  # seconds. A browser asks for a song in many pieces, and for the next one before this one ends
    HOLD = 20  # seconds, in which what is refused after the first time is gathered into one line

    def __init__(self, music_root):
        self.library = music_root / "_Player" / "library.js"
        self.lock, self.seen, self.held, self.names, self.read = threading.Lock(), {}, {}, {}, None
        self.tells_songs = True
        self.colours = has_colours(sys.stdout)

    def paint(self, text, code):
        return f"\x1b[{code}m{text}\x1b[0m" if self.colours else text

    def say(self, text, who="", code=""):
        if os.environ.get("OLI_SERVE_QUIET"):
            return
        text = "".join(c if c.isprintable() else "?" for c in " ".join(text.split()))  # it may come from anyone who asks
        with self.lock:
            print(f"  {self.paint(time.strftime('%Y-%m-%d %H:%M'), 2)}  {self.paint(f'{who:<15}', 36) + '  ' if who else ''}{self.paint(text, code) if code else text}", flush=True)

    def once(self, text, who, code=""):
        """Not again while the same goes on."""
        if self.fresh(text, who):
            self.say(text, who, code)

    def fresh(self, text, who):
        now = time.monotonic()
        with self.lock:
            new = now - self.seen.get((who, text), -self.AGAIN) >= self.AGAIN
            if len(self.seen) > 1000:
                self.seen = {k: at for k, at in self.seen.items() if now - at < self.AGAIN}
            self.seen[who, text] = now
        return new

    def refused(self, who, why, path, code):
        """Whoever tries many addresses gets a line for the first, and one for all that follow soon after it."""
        if not self.fresh(f"{why}: {path}", who):
            return
        with self.lock:
            first = (who, why) not in self.held
            if first:
                self.held[who, why] = []
                wait = threading.Timer(self.HOLD, self.gathered, (who, why, code))
                wait.daemon = True
                wait.start()
            else:
                self.held[who, why].append(path)
        if first:
            self.say(f"{why}: {path}", who, code)

    def gathered(self, who, why, code):
        with self.lock:
            paths = self.held.pop((who, why), [])
        if paths:
            self.say(f"{why}: {', '.join(paths[:3])}{f' and {len(paths) - 3:,} more' if len(paths) > 3 else ''}", who, code)

    def close(self):
        """What still waits is told now."""
        for who, why in list(self.held):
            self.gathered(who, why, 33)

    def songs(self):
        """{path: "title, album (year)"} of the library as it is now."""
        try:
            read = self.library.stat().st_mtime_ns
        except OSError:
            return self.names
        with self.lock:
            if read != self.read:
                names = {}
                for album in info.last(self.library).get("albums", ()):
                    folder, title, year = (album.get(k, "") for k in "pty")
                    name = title + (f" ({year})" if year and str(year) not in title else "")
                    for song in album.get("s", ()):
                        file = song.get("f", "")
                        names[f"{folder}/{file}" if folder else file] = ", ".join(x for x in (song.get("t") or Path(file).stem, name) if x)
                self.names, self.read = names, read
            return self.names

    def answered(self, who, method, path, status, why, agent=""):
        """After each answer. Most of them are routine, such as covers."""
        path = unquote(urlparse(path).path).lstrip("/")
        if status >= 400:
            self.refused(who, why or HTTPStatus(status).phrase, f"/{path}", 31 if status >= 500 else 33)
        elif path == "api/meta":  # the first thing that Oli asks
            what = device(agent)
            self.once(f"connected: {what}" if what else "connected", who, 32)
        elif self.tells_songs and method == "GET" and Path(path).suffix.lower() in AUDIO_EXTS:
            path = path.removeprefix("stream/")
            self.once(self.songs().get(path) or Path(path).stem, who)


class TranscodeCache:
    """Bounded LRU disk cache for transcoded tracks so seeking and repeat plays are instant."""

    def __init__(self, directory, max_mb=2048):
        self.dir = Path(directory) if directory else None
        self.max_bytes = max(0, int(max_mb)) * 1024 * 1024
        self.lock = threading.Lock()
        if self.dir and self.max_bytes > 0:
            self.dir.mkdir(parents=True, exist_ok=True)
            for left in self.dir.glob("*.tmp"):  # by a server that was stopped in the middle of a song
                with contextlib.suppress(OSError):
                    if time.time() - left.stat().st_mtime > 86400:
                        left.unlink()

    def path_for(self, src_path, fmt, bitrate):
        if not self.dir or self.max_bytes <= 0:
            return None
        st = src_path.stat()
        how = " ".join(FORMATS[fmt][2](bitrate))  # so that what an older Oli made in another way is not used again
        key = hashlib.sha256(f"{src_path}:{st.st_size}:{st.st_mtime_ns}:{how}".encode()).hexdigest()[:24]
        return self.dir / f"{key}{FORMATS[fmt][1]}"

    def get(self, target):
        if target and target.is_file():
            try:
                os.utime(target, None)
            except OSError:
                pass
            return target
        return None

    def prune(self):
        if not self.dir or self.max_bytes <= 0:
            return
        with self.lock:
            entries = []
            total = 0
            for p in self.dir.iterdir():
                if not p.is_file() or p.suffix == ".tmp":
                    continue
                try:
                    st = p.stat()
                    entries.append((st.st_atime, st.st_size, p))
                    total += st.st_size
                except OSError:
                    continue
            if total <= self.max_bytes:
                return
            entries.sort()
            for _, size, p in entries:
                if total <= self.max_bytes * 0.85:
                    break
                try:
                    p.unlink()
                    total -= size
                except OSError:
                    pass


class Transcode:
    """One run of ffmpeg into a file of its own. Everyone who asks for that song meanwhile reads the file as it grows,
    so that nobody has to wait for the slowest listener. It begins when one of the places is free."""

    def __init__(self, cmd, path, places):
        self.cmd, self.path, self.changed = cmd, path, threading.Condition()
        self.size, self.ended, self.error, self.listeners = 0, False, "", 0
        self.process, self.dropped = None, False
        self.errors = tempfile.TemporaryFile()  # a pipe that nobody reads would stop ffmpeg when it is full
        path.parent.mkdir(parents=True, exist_ok=True)
        self.out = path.open("wb")
        self.writer = threading.Thread(target=self._write, args=(places,), daemon=True)
        self.writer.start()

    def _start(self):
        with self.changed:  # not when the last listener has just left
            if not self.dropped:
                self.process = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=self.errors)
        return self.process

    def _write(self, places):
        error = "Nobody waits for it any more"
        while not self.dropped:
            if places.acquire(timeout=.25):
                try:
                    error = self._run()
                finally:
                    places.release()
                break
        self.out.close()
        self.errors.close()
        with self.changed:
            self.ended, self.error = True, error
            self.changed.notify_all()

    def _run(self):
        """Gives what went wrong."""
        error = ""
        try:
            if not self._start():
                return "Nobody waits for it any more"
            with self.out:
                while chunk := self.process.stdout.read1(65536):
                    self.out.write(chunk)
                    self.out.flush()
                    with self.changed:
                        self.size += len(chunk)
                        self.changed.notify_all()
        except OSError as e:  # such as a full disk, or no ffmpeg
            error = str(e)
            if not self.process:
                return error
            self.process.kill()
        failed = self.process.wait() != 0 or not self.size
        if failed and not error:
            self.errors.seek(0)
            error = self.errors.read(8192).decode("utf-8", "replace").strip() or "Transcoding failed"
        return error

    def wait(self, whole):
        """For the first bytes, or for the whole file. False when it can't be had."""
        with self.changed:
            self.changed.wait_for(lambda: self.ended or self.size and not whole)
            return self.size > 0 and not (whole and self.error)

    def chunks(self):
        at = 0
        with self.path.open("rb") as f:
            while True:
                with self.changed:
                    self.changed.wait_for(lambda: self.size > at or self.ended)
                    size = self.size
                if at == size:
                    return
                while at < size:
                    chunk = f.read(min(65536, size - at))
                    at += len(chunk)
                    yield chunk

    def close(self, keep_as):
        """After the last listener. A whole file is kept for the next time, and anything else goes."""
        with self.changed:
            self.dropped = True
            if self.process and not self.ended:
                self.process.kill()
        self.writer.join()
        if keep_as and not self.error:
            for tries_left in range(9, -1, -1):
                try:
                    return os.replace(self.path, keep_as)
                except PermissionError as e:  # on Windows, while a virus scanner still reads the new file
                    if not tries_left:
                        print(f"Could not keep {keep_as.name}: {e}", file=sys.stderr)
                    else:
                        time.sleep(.05)
        with contextlib.suppress(PermissionError):  # then it goes a day later, see TranscodeCache
            self.path.unlink(missing_ok=True)


class Loudness:
    """How loud a song is, in LUFS, for songs without ReplayGain tags. Measured when somebody plays it, once for everybody, and kept
    in a file. One at a time and with little of the processor, since a song may be playing from the same computer."""

    def __init__(self, file, ffmpeg):
        self.file, self.ffmpeg = file, ffmpeg
        self.nice = [shutil.which("nice"), "-n", "15"] if os.name == "posix" and shutil.which("nice") else []
        self.lock, self.one = threading.Lock(), threading.Lock()
        self.known = {}  # {path in the library: [time, size, LUFS or None]}
        if file:
            with contextlib.suppress(OSError, ValueError):
                found = json.loads(file.read_text("utf-8"))
                self.known = {k: v for k, v in found.items() if isinstance(v, list) and len(v) == 3} if isinstance(found, dict) else {}

    def of(self, name, path):
        st = path.stat()
        key = [st.st_mtime_ns, st.st_size]
        with self.one:
            with self.lock:
                had = self.known.get(name)
            if had and had[:2] == key:
                return had[2]
            if not self.ffmpeg:
                return None
            try:
                ran = subprocess.run([*self.nice, self.ffmpeg, "-hide_banner", "-nostdin", "-i", str(path), "-vn", "-map", "0:a:0", "-af", "ebur128=framelog=verbose", "-f", "null", "-"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=180)
            except (OSError, subprocess.TimeoutExpired):
                return None  # it may go better the next time
            said = re.findall(rb"I:\s+(-?[\d.]+) LUFS", ran.stderr)
            lufs = float(said[-1]) if said and not ran.returncode else None
            with self.lock:
                self.known[name] = [*key, lufs]
                self._save()
            return lufs

    def _save(self):
        if not self.file:
            return
        with contextlib.suppress(OSError):  # it is measured again then
            self.file.parent.mkdir(parents=True, exist_ok=True)
            fresh = self.file.with_name(self.file.name + ".tmp")
            fresh.write_text(json.dumps(self.known, ensure_ascii=False, separators=(",", ":")), "utf-8", errors="surrogatepass")
            os.replace(fresh, self.file)


def safe_resolve(root, rel_path):
    """Resolve rel_path under root, returning None on traversal or missing file."""
    cleaned = unquote(rel_path).lstrip("/")
    if not cleaned or "\x00" in cleaned:
        return None
    try:
        target = (root / cleaned).resolve()
        if not target.is_relative_to(root):
            return None
        return target
    except (OSError, ValueError):
        return None


def is_allowed_music_path(rel_path, target):
    """Restrict HTTP serving under music_root to Oli player data, covers, and audio files."""
    parts = Path(rel_path).parts
    if not parts or any(p.startswith(".") for p in parts):
        return False
    if parts[0].lower() == "_player":
        norm = "/".join(parts)
        return norm in PLAYER_PUBLIC or (len(parts) == 3 and parts[1] == "covers" and target.suffix.lower() == ".webp")
    return target.suffix.lower() in (AUDIO_EXTS | IMAGE_EXTS)


def is_local_name(host):
    """127.0.0.1:8080, my-pc, my-pc.local and the like: names that nobody can hand out on the internet."""
    name = (urlparse(f"//{host}").hostname or "").rstrip(".") if host.count("[") < 2 else ""
    with contextlib.suppress(ValueError):
        ipaddress.ip_address(name)
        return True
    return "." not in name or name.endswith(LOCAL_NAMES)


def make_server(music_root, host="127.0.0.1", port=8080, web_dir=None, token="", cors_origin="",
                cache_dir=None, cache_mb=2048, ffmpeg_bin=None, verbose=False, jobs=0, rescan=0,
                profiles=False, people_file=None, show_songs=None, loud_file=None):
    """people_file: where the profiles and the owner's devices are kept. Without it they are gone when the server stops."""
    music_root = Path(music_root).resolve()
    terminal = Terminal(music_root)
    terminal.tells_songs = not profiles if show_songs is None else show_songs
    listeners, links = people.People(people_file), people.Links()
    web_root = Path(web_dir).resolve() if web_dir and Path(web_dir).is_dir() else None
    ffmpeg = ffmpeg_bin or shutil.which("ffmpeg")
    if cache_dir is None:
        cache_dir = Path(tempfile.gettempdir()) / "oli-transcode-cache"
    cache = TranscodeCache(cache_dir, cache_mb)
    loudness = Loudness(loud_file, ffmpeg)
    words = sung.Sung(music_root / "_Player" / "lyrics.js")

    def agent_trouble(e):
        terminal.say(f"Something went wrong for an agent: {type(e).__name__}: {e}", code=31)
        traceback.print_exception(e)
    assistants = agents.Agents(agent_tools.Toolbox(listeners, links, Catalogue(music_root / "_Player"), words), build_player.VERSION, wrong=agent_trouble)
    packed, packed_locks = {}, {}  # {file: ((time, size), packed)}
    running, running_lock = {}, threading.Lock()  # {(file, format, bitrate): Transcode}
    places = threading.BoundedSemaphore(jobs or max(2, (os.cpu_count() or 2) // 2))  # for ffmpeg. The others wait: one song takes seconds
    read, read_lock = {}, threading.Lock()  # {name: ((time, size) of its file, what was made of it)}
    scan_lock = threading.Lock()
    scan_state = {"running": False, "last": None, "error": ""}

    def run_scan():
        if not scan_lock.acquire(blocking=False):
            return False
        scan_state.update(running=True, error="")
        terminal.say("Looking for new songs")
        def worker():
            try:
                res = build_player.build(music_root, progress=lambda *_: None)
                scan_state.update(running=False, last={"at": int(time.time()), "songs": res["songs"], "albums": res["albums"]}, error="")
                terminal.say(f"The library is up to date: {many(res['songs'], 'song')}, {many(res['albums'], 'album')}", code=32)
            except Exception as e:
                scan_state.update(running=False, error=str(e))
                terminal.say(f"The library stays as it was: {e}", code=31)
            finally:
                scan_lock.release()
        threading.Thread(target=worker, daemon=True).start()
        return True

    def look_again():
        """Now and then, for new songs. The library is only written anew when there are some, so that nobody is told of nothing."""
        while not server.stopped.wait(rescan * 60):
            try:
                if changed(music_root, music_root / "_Player" / "cache.json"):
                    run_scan()
            except (ScanStopped, OSError) as e:
                terminal.once(f"Did not look for new songs: {e}", "", 31)

    def once_for(name, path, make):
        """make(path), kept until the file changes. None without the file."""
        with read_lock:
            try:
                st = path.stat()
                key = st.st_mtime_ns, st.st_size
                if read.get(name, (None,))[0] != key:
                    read[name] = key, make(path)
            except OSError:
                return None
            return read[name][1]

    def library_id():
        """Changes with the songs, and not with the time of the build."""
        return once_for("library", music_root / "_Player" / "library.js", lambda p: hashlib.sha256(BUILT.sub(b"", p.read_bytes(), count=1)).hexdigest()[:16])

    def split_info(path):
        """info.js without the plays from before Oli, which are the owner's, and those plays. The first is None when the file has none and can go as it is."""
        about = info.last(path)
        plays = {k: about.pop(k) for k in ("heard", "lost") if k in about}
        return info.handed("INFO", about).encode() if any(plays.values()) else None, plays

    def shared_info():
        return once_for("info", music_root / "_Player" / "info.js", split_info) or (None, {})

    @contextlib.contextmanager
    def transcoding(src, fmt, bitrate, cached_path):
        """The run of ffmpeg that makes this file, shared with whoever else listens to it. Or the file, if it was finished just now."""
        key = (src, fmt, bitrate)
        with running_lock:
            job = running.get(key)
            hit = None if job else cache.get(cached_path)
            if not hit and (job is None or job.error):
                cmd = [ffmpeg, "-v", "error", "-nostdin", "-i", str(src), "-vn", *FORMATS[fmt][2](bitrate), "pipe:1"]
                folder = cached_path.parent if cached_path else Path(tempfile.gettempdir())
                job = running[key] = Transcode(cmd, folder / f"oli-{os.getpid()}-{secrets.token_hex(8)}.tmp", places)
            if not hit:
                job.listeners += 1
        if hit:
            yield hit
            return
        try:
            yield job
        finally:
            with running_lock:
                job.listeners -= 1
                last = not job.listeners
                if last and running.get(key) is job:
                    del running[key]
                whole = last and job.ended
                if whole:  # with the lock, or someone who asks now would find it neither here nor in the cache
                    job.close(cached_path)
            if last and not whole:
                job.close(cached_path)
            if last:
                cache.prune()

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def handle(self):
            """Everything that is asked over one connection. Browsers drop them at a reload or a jump in a song, also between two requests."""
            try:
                super().handle()
            except ConnectionError:
                pass
            except OSError as e:
                if e.errno not in GONE:
                    raise
                terminal.once(f"out of reach: {e.strerror}", self.client_address[0])

        def _own_name(self):
            """Was the server asked by a name that only this network gives? A website can point its own name at this computer, and
            the browser would then let it read the answers. A token, or --cors-origin, says that other names are fine."""
            host = self.headers.get("Host", "")
            return bool(token) or cors_origin == "*" or is_local_name(host) or bool(cors_origin) and host == urlparse(cors_origin).netloc

        def _refuse_name(self):
            self._send_error(HTTPStatus.FORBIDDEN, "Oli does not know this address. Start serve.py with --token or --cors-origin to use it")

        why = ""  # of an answer that is an error

        def log_message(self, fmt, *args):
            if verbose and not os.environ.get("OLI_SERVE_QUIET"):
                super().log_message("%s", re.sub(r"([?&]token=)[^&\s\"]*", r"\1...", fmt % args))

        def log_request(self, code="-", size="-"):
            super().log_request(code, size)
            why, self.why = self.why, ""
            # without a path it was no request that could be read, such as https to this plain server
            terminal.answered(self.client_address[0], self.command, getattr(self, "path", ""), int(code), why, getattr(self, "headers", None) and self.headers.get("User-Agent"))

        def _welcome(self, origin):
            """May a page from this address use the server? With a token any may, since it has to know the token. Without one it is
            the page of this server, the published Oli or a page of this computer: any other website could read the library."""
            if token or cors_origin in ("*", origin):
                return True
            at = urlparse(origin)  # what comes here was asked by a name of its own (_own_name), so the same name is its own page
            if at.netloc and at.netloc == self.headers.get("Host"):
                return True
            return not cors_origin and (origin == HOSTED or at.hostname in ("localhost", "127.0.0.1", "::1"))

        def _cors(self):
            origin = self.headers.get("Origin")
            if cors_origin not in ("", "*"):
                allow = cors_origin
            elif origin:
                allow = origin if self._welcome(origin) else ""
            else:
                allow = "*" if cors_origin or token else ""
            if cors_origin in ("", "*"):
                self.send_header("Vary", "Origin")
            if not allow:
                return
            self.send_header("Access-Control-Allow-Origin", allow)
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Range, Content-Type, X-Oli-Key")
            self.send_header("Access-Control-Expose-Headers", "Content-Length, Content-Range, Accept-Ranges, ETag")

        def _authed(self, qs):
            if not token:
                return True
            hdr = self.headers.get("Authorization", "")
            cand = hdr[7:].strip() if hdr.startswith("Bearer ") else (qs.get("token", [""])[0] or "")
            return hmac.compare_digest(cand, token)

        def _who(self):
            """Whose device asks: it says so with a key in a header, and never in an address, where others may read it."""
            return listeners.who(self.headers.get("X-Oli-Key", ""))

        def _takes_gzip(self):
            takes = {k.strip().lower(): q.strip().replace(" ", "") for k, _, q in (part.partition(";") for part in self.headers.get("Accept-Encoding", "").split(","))}
            return takes.get("gzip", "q=0") not in ("q=0", "q=0.0", "q=0.00", "q=0.000")

        unread = False  # something came along that nobody has read yet

        def _length(self):
            """How much comes along, or None when that is not said, or not as it has to be."""
            size = self.headers.get("Content-Length") or "0"
            return int(size) if size.isascii() and size.isdigit() and len(size) < 16 and not self.headers.get("Transfer-Encoding") else None

        def _leave(self):
            """What came along with a request that is refused must not be taken for the next request of this connection: it could be a request that a website hid there."""
            if self.unread:
                self.unread, size = False, self._length()
                if size is not None and size <= ASKED:
                    self.rfile.read(size)
                else:
                    self.close_connection = True

        def _send_json(self, status, payload, headers=()):
            self._leave()
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8", "replace")
            packed_ = len(body) > 4096 and self._takes_gzip()
            if packed_:
                body = gzip.compress(body, 3, mtime=0)
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            if packed_:
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            if self.close_connection:
                self.send_header("Connection", "close")
            for name, value in headers:
                self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def _send_error(self, status, msg, headers=()):
            self.why = msg
            self._send_json(status, {"error": msg}, headers)

        def _packed(self, path, st):
            """The text files packed, for whoever takes them so: the lyrics are then a sixth. Kept until the file changes."""
            if path.suffix.lower() not in TEXT_EXTS or st.st_size < 1024 or not self._takes_gzip():
                return None
            key = (st.st_mtime_ns, st.st_size)
            with packed_locks.setdefault(path, threading.Lock()):  # two who ask at once wait for one packing, and others for none
                if packed.get(path, (None,))[0] != key:
                    packed[path] = key, gzip.compress(path.read_bytes(), 6, mtime=0)
                return packed[path][1]

        def _send_file(self, path, head_only=False, content_type=None, immutable=False):
            try:
                st = path.stat()
            except OSError:
                return self._send_error(HTTPStatus.NOT_FOUND, "Not found")
            if not path.is_file():
                return self._send_error(HTTPStatus.NOT_FOUND, "Not found")

            size = st.st_size
            # a strong one for songs, or browsers would not keep the parts of them that they have
            etag = f'"{st.st_mtime_ns:x}-{size:x}"'
            if path.suffix.lower() in TEXT_EXTS:
                etag = "W/" + etag  # it stands for the plain and the packed one
            if self.headers.get("If-None-Match") == etag and not self.headers.get("Range"):
                self.send_response(HTTPStatus.NOT_MODIFIED)
                self._cors()
                self.send_header("ETag", etag)
                self.end_headers()
                return

            ctype = content_type or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype += "; charset=utf-8"

            range_hdr = self.headers.get("Range")
            if range_hdr and self.headers.get("If-Range", etag) != etag:
                range_hdr = None  # the rest of a file that has changed is no use
            body = None if range_hdr or head_only else self._packed(path, st)
            if body is not None:
                self.send_response(HTTPStatus.OK)
                self._cors()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Cross-Origin-Resource-Policy", "same-origin")
                self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("ETag", etag)
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                with contextlib.suppress(ConnectionError):
                    self.wfile.write(body)
                return
            start, end, status = 0, size - 1, HTTPStatus.OK
            if range_hdr and size > 0:
                m = RANGE_RE.match(range_hdr.strip())
                if not m:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self._cors()
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                raw_start, raw_end = m.groups()
                if raw_start == "" and raw_end == "":
                    return self._send_error(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE, "Invalid range")
                if raw_start == "":
                    length = int(raw_end)
                    start = max(0, size - length)
                    end = size - 1
                else:
                    start = int(raw_start)
                    end = int(raw_end) if raw_end else size - 1
                if start >= size or start > end:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self._cors()
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                end = min(end, size - 1)
                status = HTTPStatus.PARTIAL_CONTENT

            length = max(0, end - start + 1) if size > 0 else 0
            self.send_response(status)
            self._cors()
            self.send_header("Content-Type", ctype)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(length))
            self.send_header("ETag", etag)
            if path.suffix.lower() in TEXT_EXTS:
                self.send_header("Vary", "Accept-Encoding")
                self.send_header("Cross-Origin-Resource-Policy", "same-origin")  # or any website could load the library as a script
            self.send_header("Cache-Control", "public, max-age=31536000, immutable" if immutable else "no-cache")
            if status == HTTPStatus.PARTIAL_CONTENT:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            if head_only or length == 0:
                return
            try:
                with path.open("rb") as f:
                    f.seek(start)
                    remaining = length
                    while remaining > 0:
                        chunk = f.read(min(65536, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
            except ConnectionError:  # the listener left
                pass

        def _send_info(self, path, head_only):
            """What goes with the library, but for the plays from before Oli."""
            body = shared_info()[0]
            if body is None:
                return self._send_file(path, head_only=head_only)
            etag = f'W/"{hashlib.sha256(body).hexdigest()[:24]}"'
            if self.headers.get("If-None-Match") == etag:
                self.send_response(HTTPStatus.NOT_MODIFIED)
                self._cors()
                self.send_header("ETag", etag)
                self.end_headers()
                return
            self.send_response(HTTPStatus.OK)
            self._cors()
            self.send_header("Content-Type", (mimetypes.guess_type(path.name)[0] or "text/javascript") + "; charset=utf-8")
            if self._takes_gzip():
                body = gzip.compress(body, 6, mtime=0)
                self.send_header("Content-Encoding", "gzip")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("ETag", etag)
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if not head_only:
                with contextlib.suppress(ConnectionError):
                    self.wfile.write(body)

        def _body(self, most):
            """The JSON that came along, or {} without any."""
            size = self._length()
            if size is None:
                raise people.Refused(400, "That can't be read")
            if size > most:
                raise people.Refused(413, "That is too much at once")
            self.unread = False
            raw = self.rfile.read(size)
            try:
                found = json.loads(raw) if raw else {}
            except (ValueError, RecursionError):
                found = None
            if not isinstance(found, dict):
                raise people.Refused(400, "That can't be read")
            return found

        def _people(self, what, said):
            """What a page asks about profiles. Gives the answer, or raises Refused."""
            who, get = self._who(), said.get
            if what == "own":
                key, me = listeners.own(who, get("code"), get("device", ""))
                terminal.say("is an owner of this server now", self.client_address[0], 32)
                return {"key": key, "me": me}
            if not profiles:
                raise people.Refused(404, "This server has no profiles")
            if what == "add":
                key, me = listeners.add(get("name"), get("pin", ""), get("device", ""), self.client_address[0])
                return {"key": key, "me": me}
            if what == "enter":
                key, me = listeners.enter(get("id"), get("pin", ""), get("device", ""))
                return {"key": key, "me": me}
            if not who:
                raise people.Refused(403, "This device is signed out")
            if what == "agents":
                return {"agents": listeners.agents(who)}
            if what == "agent-add":
                key, agent = listeners.add_agent(who, get("name"), get("may"))
                return {"key": key, "agent": agent}
            if what == "agent-allow":
                listeners.allow_agent(who, get("id"), get("may"))
                return {}
            if what == "agent-remove":
                listeners.remove_agent(who, get("id"))
                return {}
            if what == "agent-changes":
                return {"changes": listeners.changes(who)}
            if what == "agent-undo":
                if not who.profile:
                    raise people.Refused(403, "Only for a profile")
                return listeners.undo(who.profile, get("id"))
            if what == "sync":
                return listeners.sync(who, get("since"), get("changes"))
            if what == "shared":
                return listeners.shared(who, get("known", {}))
            if what == "share":
                return listeners.share(who, get("name"), get("songs"), get("everyone"), get("with", []), get("edit"), get("id"))
            if what == "edit":
                return listeners.edit(who, get("id"), get("rev"), get("name"), get("songs"))
            if what == "unshare":
                listeners.unshare(who, get("id"))
                return {}
            if what in ("here", "others", "tell") and not who.profile:
                raise people.Refused(403, "Only for a profile")
            if what == "here":
                label = next((d["label"] for d in listeners.devices(who) if d["here"]), "")
                return links.here(who, label, get("tab"), get("state"), get("wait"))
            if what == "others":
                return links.others(who, get("tab"), get("known"), get("wait"))
            if what == "tell":
                links.tell(who, get("to"), get("what"))
                return {}
            if what == "me":
                if "name" in said or "pin" in said:
                    listeners.change(who, get("name"), get("pin"))
                return {"me": listeners.about(who.profile), "devices": listeners.devices(who) if who.profile else []}
            if what == "leave":
                listeners.leave(who, get("device"))
                links.forget(who, get("device") or who.device)
            elif what == "remove":
                listeners.remove(who, get("id"))
            elif what == "unpin":
                listeners.unpin(who, get("id"))
            else:
                raise people.Refused(404, "Not found")
            return {}

        def _refused(self, e):
            self._send_json(e.status, {"error": str(e), **({"wait": e.wait} if e.wait else {})})

        def _mcp(self):
            """An AI agent asks (agents.py). It has a key of its own, which opens nothing but this, and nothing else opens this."""
            if not self._own_name():
                return self._refuse_name()
            origin = self.headers.get("Origin")  # agents send none. A page of another address is no agent, also where it may use the rest
            if origin and urlparse(origin).netloc != self.headers.get("Host"):
                return self._send_error(HTTPStatus.FORBIDDEN, "Not from this website")
            if not profiles:
                return self._send_error(HTTPStatus.NOT_FOUND, "This server has no profiles, and so no agents. Start serve.py with --profiles")
            size = self._length()
            if size is None:
                return self._send_error(HTTPStatus.LENGTH_REQUIRED, "How long is it?")
            if size > ASKED:
                return self._send_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "That is too much at once")
            self.unread = False
            raw = self.rfile.read(size)
            kind, _, key = self.headers.get("Authorization", "").partition(" ")
            agent = listeners.agent(key.strip()) if kind.lower() == "bearer" else None
            if not agent:
                return self._send_error(HTTPStatus.UNAUTHORIZED, "This needs the key of an agent. Connect one in Oli, on the page of your profile", [("WWW-Authenticate", 'Bearer realm="Oli"')])
            terminal.once(f"connected: agent {agent.name}", self.client_address[0], 32)
            status, said = assistants.answer(agent, self.headers, raw)
            if said is not None:
                if status >= 400:
                    self.why = said["error"]["message"]
                return self._send_json(status, said)
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def _handle_stream(self, rel_path, qs, head_only=False):
            src = safe_resolve(music_root, rel_path)
            if not src or not src.is_file() or src.suffix.lower() not in AUDIO_EXTS:
                return self._send_error(HTTPStatus.NOT_FOUND, "Audio file not found")
            fmt = (qs.get("format", ["orig"])[0] or "orig").lower()
            if fmt == "orig":
                return self._send_file(src, head_only=head_only)
            if fmt not in FORMATS:
                return self._send_error(HTTPStatus.BAD_REQUEST, f"Unsupported format: {fmt}")
            if not ffmpeg:
                return self._send_error(HTTPStatus.SERVICE_UNAVAILABLE, "ffmpeg is not installed on this server")
            try:
                bitrate = int(qs.get("bitrate", ["160"])[0])
            except ValueError:
                bitrate = 160
            if bitrate not in ALLOWED_BITRATES:
                bitrate = min(ALLOWED_BITRATES, key=lambda b: abs(b - bitrate))

            ctype = FORMATS[fmt][0]
            cached_path = cache.path_for(src, fmt, bitrate)
            hit = cache.get(cached_path)
            if hit:
                return self._send_file(hit, head_only=head_only, content_type=ctype, immutable=True)

            if head_only:
                self.send_response(HTTPStatus.OK)
                self._cors()
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return

            with transcoding(src, fmt, bitrate, cached_path) as job:
                if isinstance(job, Path):
                    return self._send_file(job, content_type=ctype, immutable=True)
                if not job.wait(whole="whole" in qs):
                    return self._send_error(HTTPStatus.INTERNAL_SERVER_ERROR, job.error)
                if job.ended and not job.error:  # someone else still listens to it, but the file is whole
                    return self._send_file(job.path, content_type=ctype, immutable=True)
                try:
                    self.send_response(HTTPStatus.OK)
                    self._cors()
                    self.send_header("Content-Type", ctype)
                    self.send_header("Transfer-Encoding", "chunked")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    for chunk in job.chunks():
                        self.wfile.write(f"{len(chunk):x}\r\n".encode("ascii") + chunk + b"\r\n")
                    if job.error:  # without the end mark the browser knows that a part is missing
                        terminal.once(f"Stopped in the middle of {src.name}: {job.error}", self.client_address[0], 31)
                        self.close_connection = True
                    else:
                        self.wfile.write(b"0\r\n\r\n")
                except ConnectionError:
                    self.close_connection = True

        def do_OPTIONS(self):
            self.send_response(HTTPStatus.NO_CONTENT)
            self._cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self):
            self.unread = True
            parsed = urlparse(self.path)
            if parsed.path == "/mcp":
                return self._mcp()
            qs = parse_qs(parsed.query)
            if not self._authed(qs):
                return self._send_error(HTTPStatus.UNAUTHORIZED, "Invalid or missing token")
            if not self._own_name():
                return self._refuse_name()
            origin = self.headers.get("Origin")
            if origin and not self._welcome(origin):
                return self._send_error(HTTPStatus.FORBIDDEN, "Not from this website. Start serve.py with --token or --cors-origin to let it in")
            if parsed.path.startswith("/api/people/"):
                what = parsed.path.removeprefix("/api/people/")
                try:
                    return self._send_json(HTTPStatus.OK, self._people(what, self._body(LARGE if what == "sync" and self._who() else SMALL)))
                except people.Refused as e:
                    return self._refused(e)
            if parsed.path == "/api/scan":
                who = self._who()
                if not (who and who.owner):
                    return self._send_error(HTTPStatus.FORBIDDEN, "Only the owner of the server can look for new songs. The code for it is in the terminal")
                started = run_scan()
                return self._send_json(HTTPStatus.ACCEPTED if started else HTTPStatus.OK,
                                       {"started": started, **scan_state})
            self._send_error(HTTPStatus.NOT_FOUND, "Not found")

        def do_DELETE(self):
            """Only programs that speak MCP try this, to end a session. There are none."""
            self.unread = True
            if urlparse(self.path).path == "/mcp":
                return self._send_error(HTTPStatus.METHOD_NOT_ALLOWED, "Agents ask with POST", [("Allow", "POST")])
            self._send_error(HTTPStatus.NOT_FOUND, "Not found")

        def do_HEAD(self):
            self._dispatch(head_only=True)

        def do_GET(self):
            self._dispatch(head_only=False)

        def _dispatch(self, head_only=False):
            if self.headers.get("Transfer-Encoding") or self._length() != 0:
                self.close_connection = True  # nothing comes along with these, and if it does, it is no next request
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            raw_path = unquote(parsed.path).lstrip("/")
            if not self._own_name():
                return self._refuse_name()
            if raw_path == "mcp":
                return self._send_error(HTTPStatus.METHOD_NOT_ALLOWED, "Agents ask with POST", [("Allow", "POST")])

            # Static web app shell routes (always public so the UI can load and ask for a token if needed)
            if web_root and (raw_path in WEB_PUBLIC or raw_path.startswith(("icons/", "screens/"))):
                target = safe_resolve(web_root, "index.html" if raw_path == "" else raw_path)
                if target and target.is_file():
                    return self._send_file(target, head_only=head_only)

            if not self._authed(qs):
                return self._send_error(HTTPStatus.UNAUTHORIZED, "Invalid or missing token")

            if raw_path == "api/meta":
                who = self._who()
                return self._send_json(HTTPStatus.OK, {
                    "app": "oli",
                    "v": 1,
                    "transcode": bool(ffmpeg),
                    "sung": True,
                    "kinds": sorted(people.KINDS),
                    "can_scan": True,
                    "formats": list(FORMATS) if ffmpeg else [],
                    "scan": scan_state,
                    "library": library_id(),
                    "profiles": profiles,
                    "agents": profiles,
                    "owner": bool(who and who.owner),
                    "me": listeners.about(who.profile) if profiles and who and who.profile else None,
                })

            if raw_path == "api/people" and profiles:
                return self._send_json(HTTPStatus.OK, {"people": listeners.everyone()})

            if raw_path == "api/heard":  # the songs that the owner played before Oli
                who = self._who()
                if not (who and who.owner):
                    return self._send_error(HTTPStatus.FORBIDDEN, "Only for the owner of the server")
                return self._send_json(HTTPStatus.OK, shared_info()[1])

            if raw_path == "api/sung":  # songs with these words in their lyrics
                found = words.find(qs.get("q", [""])[0][:300])
                if found is None:
                    return self._send_error(HTTPStatus.NOT_FOUND, "No lyrics here")
                return self._send_json(HTTPStatus.OK, {"songs": found})

            if raw_path.startswith("api/loudness/"):
                name = raw_path[len("api/loudness/"):]
                song = safe_resolve(music_root, name)
                if not song or not song.is_file() or song.suffix.lower() not in AUDIO_EXTS:
                    return self._send_error(HTTPStatus.NOT_FOUND, "Audio file not found")
                return self._send_json(HTTPStatus.OK, {"lufs": loudness.of(song.relative_to(music_root).as_posix(), song)})

            if raw_path.startswith("stream/"):
                return self._handle_stream(raw_path[len("stream/"):], qs, head_only=head_only)

            target = safe_resolve(music_root, raw_path)
            if not target or not target.is_file() or not is_allowed_music_path(raw_path, target):
                return self._send_error(HTTPStatus.NOT_FOUND, "Not found")
            if target == music_root / "_Player" / "info.js":
                return self._send_info(target, head_only)
            # the player asks for covers with the time of the build
            immutable = raw_path.startswith("_Player/covers/") and raw_path.endswith(".webp") or "v" in qs and target.suffix.lower() in IMAGE_EXTS
            self._send_file(target, head_only=head_only, immutable=immutable)

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request, client_address):
            """A file that cannot be read is one line. A mistake in the server is told in full, so that it can be found."""
            e = sys.exc_info()[1]
            if isinstance(e, OSError) and not isinstance(e, ConnectionError):
                return terminal.once(f"Something went wrong: {e}", client_address[0], 31)
            terminal.say(f"Something went wrong: {type(e).__name__}: {e}", client_address[0], 31)
            super().handle_error(request, client_address)

        def server_close(self):
            self.stopped.set()
            terminal.close()
            links.close()
            super().server_close()
            listeners.close()

    server = Server((host, port), Handler)
    server.stopped = threading.Event()
    server.terminal, server.people = terminal, listeners
    if rescan:
        threading.Thread(target=look_again, daemon=True).start()
    return server


def lan_ip():
    """Best-effort local LAN IPv4 address for printing a phone-friendly URL."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def data_folder():
    """Where programs of this system keep what is theirs."""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "Oli"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Oli"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "oli"


def greet(server, folder, host, web_dir, token, profiles=False):
    """The first lines: what is served, and the addresses to open."""
    paint, port, everywhere = server.terminal.paint, server.server_address[1], host in ("0.0.0.0", "::")
    songs = server.terminal.songs()
    albums = len({path.rpartition("/")[0] for path in songs})
    print(f"\n  {paint(f'Oli {build_player.VERSION}', 1)}\n")
    print(f"  Music     {folder}  ({many(len(songs), 'song')}, {many(albums, 'album')})")
    print(f"  Here      {paint(f'http://127.0.0.1:{port}/' if everywhere else f'http://{host}:{port}/', 36)}")
    if everywhere:
        print(f"  Network   {paint(f'http://{lan_ip()}:{port}/', 36)}")
    print(f"  Smaller streams {'on' if shutil.which('ffmpeg') else 'off (ffmpeg not found)'}, {'access token needed' if token else 'no access token'}")
    print(f"  Profiles  {'on' if profiles else 'off (--profiles gives each listener favourites and playlists of their own)'}")
    print(f"  Owner     {paint(server.people.code, 1)}  (Oli asks for this code when you look for new songs{' or manage the profiles' if profiles else ''})")
    if not web_dir:
        print("  These addresses have no page yet. Make it with: python3 build_web.py --out dist")
    print("  Ctrl+C to stop\n", flush=True)


def main():
    parser = argparse.ArgumentParser(description="Serve your Oli music library over HTTP with Range and optional transcoding.")
    parser.add_argument("--version", action="version", version=f"Oli {build_player.VERSION}")
    parser.add_argument("folder", type=Path, nargs="?", default=build_player.music_folder(),
                        help="music folder containing _Player/ (default: auto-detect)")
    parser.add_argument("--host", default="127.0.0.1", help="bind address (use 0.0.0.0 for LAN / Tailscale)")
    parser.add_argument("--port", type=int, default=8080, help="port to listen on (default: 8080)")
    parser.add_argument("--web-dir", type=Path, default=HERE / "dist",
                        help="optional static web bundle directory (default: ./dist if present)")
    parser.add_argument("--token", default=os.environ.get("OLI_TOKEN", ""),
                        help="optional access token (or OLI_TOKEN env var)")
    parser.add_argument("--cors-origin", default="",
                        help="address of the web page that may use this server, or * for any (default: any with a token, and without one only this server's own page, the published Oli and pages of this computer)")
    parser.add_argument("--cache-dir", type=Path, default=None, help="transcode cache directory")
    parser.add_argument("--cache-mb", type=int, default=2048, help="max transcode cache size in MB (default: 2048)")
    parser.add_argument("--build", action="store_true", help="run build_player.py before starting")
    parser.add_argument("--profiles", action="store_true", default=os.environ.get("OLI_PROFILES", "") not in ("", "0"),
                        help="each listener has a profile, with favourites, ratings, playlists and plays on all their devices (or OLI_PROFILES=1)")
    parser.add_argument("--data-dir", type=Path, default=Path(os.environ["OLI_DATA"]) if os.environ.get("OLI_DATA") else data_folder(),
                        help="where the profiles are kept (or OLI_DATA; default: %(default)s)")
    parser.add_argument("--jobs", type=int, default=0, help="how many songs ffmpeg makes at once (default: half of the processors, and at least 2)")
    parser.add_argument("--rescan", type=float, default=0, metavar="MINUTES", help="look for new songs every so many minutes (default: only when asked)")
    parser.add_argument("--show-songs", action=argparse.BooleanOptionalAction, default=None,
                        help="print which songs are loaded, and by which address (default: yes, and with --profiles no)")
    parser.add_argument("--verbose", action="store_true", help="also print every request")
    args = parser.parse_args()
    if sys.stdout:
        sys.stdout.reconfigure(errors="replace")  # the name of a song may hold any character

    if not args.folder or not args.folder.is_dir():
        parser.error("specify your music folder, e.g.: python3 serve.py /path/to/music")
    if args.build or not (args.folder / "_Player" / "library.js").is_file():
        print("Building library index...")
        build_player.build(args.folder)

    web_dir = args.web_dir if args.web_dir and args.web_dir.is_dir() else None
    server = make_server(args.folder, host=args.host, port=args.port, web_dir=web_dir,
                         token=args.token, cors_origin=args.cors_origin,
                         cache_dir=args.cache_dir, cache_mb=args.cache_mb, verbose=args.verbose, jobs=max(0, args.jobs), rescan=max(0, args.rescan),
                         profiles=args.profiles, people_file=args.data_dir / "people.db", loud_file=args.data_dir / "loudness.json", show_songs=args.show_songs)
    greet(server, args.folder.resolve(), args.host, web_dir, args.token, args.profiles)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
