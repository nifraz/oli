"""Open pages in headless Chrome or Edge (set PLAYER_BROWSER=edge). One browser per test run, clean storage per test."""
import atexit
import base64
import contextlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pytest
import websocket

WINDOWS = {"chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
           "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"}
LINUX = {"chrome": ["google-chrome", "google-chrome-stable"], "edge": ["microsoft-edge", "microsoft-edge-stable"]}


def program(name):
    if sys.platform == "win32":
        return WINDOWS[name]
    found = next(filter(None, map(shutil.which, LINUX[name])), None)
    if not found:
        raise RuntimeError(f"{name} is not installed")
    return found
FLAGS = ["--headless=new", "--disable-gpu", "--enable-unsafe-swiftshader",  # since 159, Chrome draws WebGL without a graphics chip only when told to
         "--mute-audio", "--no-first-run", "--no-default-browser-check",
         "--autoplay-policy=no-user-gesture-required", "--remote-debugging-port=0", "--remote-allow-origins=*",
         "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
         "--disable-backgrounding-occluded-windows",
         "--host-resolver-rules=MAP oli.test 127.0.0.1",  # an address that isn't secure, as from another computer. 127.0.0.1 is
         *([] if sys.platform == "win32" else ["--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4"])]
START = 90  # seconds; a busy computer needs long
# Chrome for Linux crashes when a page of a separate context finds a remembered folder. So there the tests use the browser's
# own profile, emptied after each test, and it may read folders "on every visit", which Windows gives a separate context by itself
OWN_PROFILE = sys.platform != "win32"
ALLOWED = {"profile": {"content_settings": {"exceptions": {"file_system_access_extended_permission": {
    where: {"setting": 1, "last_modified": "13400000000000000"} for where in ("file:///*,*", "file:///,*", "http://127.0.0.1:*,*")}}}}}


def draws():
    """For groups that draw a lot: with the graphics chip, where there is one. Without it the processor would do that work."""
    if "--disable-gpu" in FLAGS:
        FLAGS.remove("--disable-gpu")


class Browser:
    def __init__(self, name):
        self.profile = tempfile.mkdtemp(prefix="player-test-")
        if OWN_PROFILE:
            Path(self.profile, "Default").mkdir()
            Path(self.profile, "Default/Preferences").write_text(json.dumps(ALLOWED))
        self.blank = Path(self.profile, "blank.html")
        self.blank.write_text("<!doctype html><title>blank</title>")
        self.process = subprocess.Popen([program(name), *FLAGS, f"--user-data-dir={self.profile}", "about:blank"],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        start_new_session=sys.platform != "win32")
        port_file, end = Path(self.profile, "DevToolsActivePort"), time.time() + START
        while not self._ready(port_file):
            if time.time() > end:
                self.stop()
                raise RuntimeError("The browser did not start")
            time.sleep(.05)
        port, path = port_file.read_text().split("\n")[:2]
        self.ws = websocket.create_connection(f"ws://127.0.0.1:{port}{path}", timeout=90)
        self.count, self.pages, self.cleaner = 0, {}, None
        self.first = next(t["targetId"] for t in self.send("Target.getTargets")["targetInfos"] if t["type"] == "page")

    @staticmethod
    def _ready(port_file):
        try:
            return port_file.read_text().count("\n")
        except OSError:  # not there yet, or still being written
            return False

    def send(self, method, session=None, **params):
        self.count += 1
        number = self.count
        self.ws.send(json.dumps({"id": number, "method": method, "params": params,
                                 **({"sessionId": session} if session else {})}))
        while True:
            reply = json.loads(self.ws.recv())
            page = self.pages.get(reply.get("sessionId"))
            if page and reply.get("method") == "Runtime.exceptionThrown":
                details = reply["params"]["exceptionDetails"]
                page.errors.append(details.get("exception", {}).get("description") or details["text"])
            if reply.get("id") == number:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']['message']}")
                return reply["result"]

    def open_context(self):
        """Storage of its own for one test. None is the browser's own profile."""
        return None if OWN_PROFILE else self.send("Target.createBrowserContext")["browserContextId"]

    def close_context(self, context, pages):
        if context:
            return self.send("Target.disposeBrowserContext", browserContextId=context)
        if not self.cleaner:
            self.cleaner = self.send("Target.createTarget", url=self.blank.as_uri())["targetId"]
            self.cleaning = self.send("Target.attachToTarget", targetId=self.cleaner, flatten=True)["sessionId"]
        end = time.time() + 10
        while others := [t["targetId"] for t in self.send("Target.getTargets")["targetInfos"]  # with the mini player, if a test left it
                         if t["type"] == "page" and t["targetId"] not in (self.cleaner, self.first)]:
            if time.time() > end:
                raise RuntimeError("A page did not close")
            for target in others:
                with contextlib.suppress(RuntimeError):  # it is closing already
                    self.send("Target.closeTarget", targetId=target)
            time.sleep(.01)
        for origin in {"file://"}.union(*(page.origins for page in pages)):
            self.send("Storage.clearDataForOrigin", self.cleaning, origin=origin, storageTypes="all")

    def close(self):
        try:
            self.send("Browser.close")
        except Exception:
            pass
        try:
            self.process.wait(10)
        except subprocess.TimeoutExpired:
            pass
        self.stop()

    def stop(self):
        if self.process.poll() is None:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.process.pid)], capture_output=True)
            else:
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    self.process.wait(10)
                except subprocess.TimeoutExpired:
                    pass
        for _ in range(20):  # the browser's helpers hold its files a little longer
            shutil.rmtree(self.profile, ignore_errors=True)
            if not Path(self.profile).exists():
                return
            time.sleep(.25)


class Page:
    def __init__(self, browser, context, html, width, height, home=False):
        self.browser, self.context, self.html, self.errors, self.origins = browser, context, html, [], set()
        self.target = browser.send("Target.createTarget", url="about:blank", **({"browserContextId": context} if context else {}))["targetId"]
        self.session = browser.send("Target.attachToTarget", targetId=self.target, flatten=True)["sessionId"]
        browser.pages[self.session] = self
        self.send("Runtime.enable")
        self.send("Page.enable")
        self.size(width, height)
        self.home = home
        self.goto(html)

    def send(self, method, **params):
        return self.browser.send(method, self.session, **params)

    def size(self, width, height):
        self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)
        if getattr(self, "_ready_size", False):
            self.js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

    def phone(self, width=360, height=732):
        """A small screen under a finger. For a page that starts on a phone, reload after it."""
        self.send("Emulation.setTouchEmulationEnabled", enabled=True, maxTouchPoints=5)
        self.send("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=2, mobile=True)
        self.js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")

    def finger(self, selector, index=0, x=.5, y=.5):
        """A real tap. The browser gives it to a button nearby if there is none right under it, as on a phone."""
        a, b = self.at(selector, index, x, y)
        self.send("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": a, "y": b}])
        self.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        self.js("new Promise(r => setTimeout(r, 80))")

    def swipe(self, selector, dx, dy, index=0, x=.5, y=.5, hold=False):
        """A finger that is put down, moved and lifted. With hold it stays down, for a look at the page meanwhile, until lift()."""
        a, b = self.at(selector, index, x, y)
        self.send("Input.dispatchTouchEvent", type="touchStart", touchPoints=[{"x": a, "y": b}])
        for n in range(1, 9):
            self.send("Input.dispatchTouchEvent", type="touchMove", touchPoints=[{"x": a + dx * n / 8, "y": b + dy * n / 8}])
            self.js("new Promise(r => setTimeout(r, 16))")
        if not hold:
            self.lift()

    def lift(self):
        self.send("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])
        self.js("new Promise(r => setTimeout(r, 350))")

    def goto(self, html):
        """Open a file, or an address."""
        url = str(html) if str(html).startswith("http") else Path(html).as_uri()
        if not url.startswith("file:"):
            self.origins.add("/".join(url.split("/")[:3]))
        elif not self.home:  # as for someone who chose to go on where they were. A new browser then starts on Library
            # written by an empty page, and not by a script before the page: the sooner storage is asked for, the more often Chrome gives an empty one
            if not self.js("location.href").startswith("file:"):
                self._go(self.browser.blank.as_uri())
            self.js("""localStorage.getItem('hdplayer:settings') || localStorage.setItem('hdplayer:settings', '{"start":"last"}')""")
        self._go(url)
        self._ready_size = True

    def _go(self, url):
        # Edge now and then loses what was saved in the last moment before a page goes, also in an empty page (2 of 46 times)
        self.js("window.__old = 1; new Promise(r => setTimeout(r, 100))")
        self.send("Page.navigate", url=url)
        self.wait("!window.__old && !window.AGAIN && document.readyState === 'complete' && !document.querySelector('#boot')")  # the start view fades out first

    def reload(self):
        self.goto(self.html)

    def js(self, code):
        r = self.send("Runtime.evaluate", expression=code, awaitPromise=True, returnByValue=True, userGesture=True)
        if "exceptionDetails" in r:
            raise AssertionError(r["exceptionDetails"].get("exception", {}).get("description", "script failed"))
        return r["result"].get("value")

    def wait(self, condition, seconds=float(os.environ.get("PLAYER_WAIT", 15))):
        end = time.time() + seconds
        while time.time() < end:
            try:
                value = self.js(condition)
            except RuntimeError:  # the page is between two documents
                value = None
            if value:
                return value
            time.sleep(.04)
        raise AssertionError(f"Never became true: {condition}")

    def text(self, selector):
        return self.js(f"[...document.querySelectorAll({json.dumps(selector)})].map(e => e.textContent)")

    def table(self):
        """The songs as a table, with a cover and the album in each row. At first they stand under their albums."""
        self.js("HD.store.change('settings', s => ({...s, panels: {sview: 'table'}}), {}); new Promise(r => setTimeout(r, 100))")
        self.reload()

    def tab(self, name):
        """Open a layout by its name."""
        self.js(f"[...document.querySelectorAll('#tabs .tab')].find(b => b.textContent === {json.dumps(name)}).click()")

    def click(self, selector, index=0):
        self.js(f"document.querySelectorAll({json.dumps(selector)})[{index}].click()")

    def set(self, selector, value):
        self.js(f"(() => {{ const e = document.querySelector({json.dumps(selector)}); e.value = {json.dumps(value)};"
                "for (const t of ['input', 'change']) e.dispatchEvent(new Event(t, {bubbles: true})) })()")

    def menu(self):
        """What the open menu offers, with what is in its submenus."""
        return self.js("[...document.querySelectorAll('#menu button')].flatMap(b => [b.getAttribute('aria-label') || b.textContent,"
                       "...(typeof b.sub === 'function' ? b.sub() : b.sub || []).filter(Boolean).map(i => i.t)])")

    def choose(self, text):
        """Choose from the open menu or from one of its submenus."""
        self.js(f"""(() => {{ const want = {json.dumps(text)}, name = b => b.getAttribute('aria-label') || b.textContent,
            all = [...document.querySelectorAll('#menu button')], b = all.find(b => name(b) === want); if (b) return void b.click();
            for (const b of all) if (b.sub) {{ b.click(); const x = [...document.querySelectorAll('#submenu button')].find(b => name(b) === want); if (x) return void x.click() }}
            throw Error('Not in the menu: ' + want + '. There is ' + all.map(name)) }})()""")

    def key(self, key, selector=None):
        where = f"document.querySelector({json.dumps(selector)})" if selector else "document.body"
        self.js(f"{where}.dispatchEvent(new KeyboardEvent('keydown', "
                f"{{key: {json.dumps(key)}, bubbles: true, cancelable: true}}))")

    def at(self, selector, index=0, x=.5, y=.5):
        """The place on screen of part of an element."""
        return self.js(f"(() => {{ const r = document.querySelectorAll({json.dumps(selector)})[{index}].getBoundingClientRect();"
                       f"return [r.left + r.width * {x}, r.top + r.height * {y}] }})()")

    def _mouse(self, kind, x, y, **more):
        self.send("Input.dispatchMouseEvent", type=kind, x=x, y=y, **more)

    def tap(self, selector, index=0, clicks=1, button="left", ctrl=False, shift=False, x=.5, y=.5):
        """Real mouse clicks, after scrolling there like a person would."""
        self.js(f"document.querySelectorAll({json.dumps(selector)})[{index}].scrollIntoView({{block: 'nearest'}}); new Promise(requestAnimationFrame)")
        x, y = self.at(selector, index, x, y)
        for n in range(1, clicks + 1):
            for kind in ("mousePressed", "mouseReleased"):
                self._mouse(kind, x, y, button=button, clickCount=n, modifiers=2 * ctrl + 8 * shift)

    def drag_by(self, x, y, dx, dy):
        """Press the mouse at a place, move it and let go."""
        self._mouse("mousePressed", x, y, button="left", clickCount=1)
        for part in (.3, .7, 1):
            self._mouse("mouseMoved", x + dx * part, y + dy * part, button="left", buttons=1)
        self._mouse("mouseReleased", x + dx, y + dy, button="left", clickCount=1)

    def drag(self, source, i, target, k, x=.5, y=.5):
        self.wait("!document.getAnimations().some(a => a.constructor === Animation && a.effect.target?.closest('.vl'))")  # rows that glide are not where they will be
        a, b = self.at(source, i), self.at(target, k, x, y)
        self.drag_by(*a, b[0] - a[0], b[1] - a[1])

    KEYS = {"Enter": 13, "Escape": 27, "End": 35, "Home": 36, "PageUp": 33, "PageDown": 34, "ArrowLeft": 37, "ArrowUp": 38, "ArrowRight": 39,
            "ArrowDown": 40, "Delete": 46, " ": 32, "Tab": 9}

    def drop(self, folder, selector="#ws"):
        """Drop a real folder on the page, as from the file manager."""
        x, y = self.at(selector)
        for kind in ("dragEnter", "dragOver", "drop"):
            self.send("Input.dispatchDragEvent", type=kind, x=x, y=y, data={"items": [], "files": [str(folder)], "dragOperationsMask": 1})

    def connect(self):
        """Turn on the sound tools."""
        self.drop(Path(self.html).parent)
        self.wait("HD.sound.on")
        self.js("HD.sound.saved")
        return self

    def press(self, key, ctrl=False, shift=False, alt=False):
        """A real key press, sent to whatever has the focus."""
        code = self.KEYS.get(key) or ord(key.upper())
        text = {"Enter": "\r"}.get(key, key if len(key) == 1 and not ctrl and not alt else "")
        for kind in ("keyDown", "keyUp"):
            self.send("Input.dispatchKeyEvent", type=kind, key=key, windowsVirtualKeyCode=code, modifiers=alt + 2 * ctrl + 8 * shift,
                      **({"text": text} if kind == "keyDown" and text else {}))

    def shot(self, path):
        Path(path).write_bytes(base64.b64decode(self.send("Page.captureScreenshot", format="png")["data"]))


def made_up(folder, albums):
    """The page over made-up albums, with no music behind it."""
    from build_player import page_text
    (folder / "_Player").mkdir(parents=True)
    (folder / "_Player/library.js").write_text("window.LIBRARY=" + json.dumps({"v": 1, "built": "x", "albums": albums}), "utf-8")
    (folder / "Player.html").write_text(page_text(), "utf-8")
    return folder / "Player.html"


_browser = None


def browser():
    global _browser
    if _browser is not None and _browser.process.poll() is not None:  # it crashed. The next test should not suffer
        atexit.unregister(_browser.close)
        _browser.stop()
        _browser = None
    if _browser is None:
        _browser = Browser(os.environ.get("PLAYER_BROWSER", "chrome"))
        atexit.register(_browser.close)
    return _browser


@pytest.fixture
def open_page():
    """open_page(html) opens a page. Pages of one test share their storage, like tabs of one browser."""
    b = browser()
    context = b.open_context()
    pages = []

    def start(html, width=1400, height=850, home=False):
        pages.append(Page(b, context, html, width, height, home))
        return pages[-1]
    yield start
    for page in pages:
        b.pages.pop(page.session, None)
    if b.process.poll() is None:
        b.close_context(context, pages)


@pytest.fixture(scope="session")
def _sample(tmp_path_factory):
    root = tmp_path_factory.mktemp("sample") / "lib"
    plan = [
        ("Tamil/1990s/Aasai (1995)", dict(ALBUM="Aasai", DATE="1995", COMPOSER="Deva", ALBUMARTIST="Deva", GENRE="Soundtrack",
                                          ORGANIZATION="Pyramid", REPLAYGAIN_ALBUM_GAIN="-3 dB", REPLAYGAIN_TRACK_GAIN="-6 dB"),
         [("Pulveli", "Unnikrishnan", {}), ("Meenamma", "S. P. Balasubrahmanyam; K. S. Chithra", {}),
          ("Shockadikkudhu", "Suresh Peters", {"REPLAYGAIN_TRACK_GAIN": "+4 dB"})]),
        ("Tamil/2000s/Alai Payuthey (2000)", dict(ALBUM="Alai Payuthey", DATE="2000", COMPOSER="A. R. Rahman",
                                                  LYRICIST="Vairamuthu", ALBUMARTIST="A. R. Rahman", GENRE="Soundtrack"),
         [("Snehithane", "Sadhana Sargam", {"LYRICS": "First line\nSecond line", "DISCNUMBER": "1"}),
          ("Pachai Nirame", "Hariharan", {"LYRICS": "\n".join(f"[00:0{n / 5:.1f}]Line {n}" for n in range(6)), "DISCNUMBER": "1"}),
          ("Endrendrum Punnagai", "Clinton Cerejo", {"DISCNUMBER": "2"})]),
        ("Tamil/2010s/A #1; 100% (x)", {}, [("</script>\u2028<b>\"x\"", "<i>Nobody</i>", {}), ("Émile’s Tune", "K. S. Chithra", {})]),
        ("_Duplicates/1990s/Old (1991)", dict(ALBUM="Old", DATE="1991", COMPOSER="Ilaiyaraaja"), [("Hidden Song", "S. Janaki", {})]),
    ]
    freq = 300
    for folder, common, songs in plan:
        (root / folder).mkdir(parents=True)
        for n, (title, artist, more) in enumerate(songs, 1):
            freq += 40
            tags = {**common, "TITLE": title, "ARTIST": artist, "TRACKNUMBER": n, **more}
            meta = [x for k, v in tags.items() for x in ("-metadata", f"{k}={v}")]
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            f"sine=frequency={freq}:duration=1:sample_rate=44100", *meta, str(root / folder / f"{n:02} - s.flac")],
                           check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=teal:s=64x64", "-frames:v", "1",
                    str(root / "Tamil/1990s/Aasai (1995)/cover.jpg")], check=True)
    return root


@pytest.fixture
def lib(_sample, tmp_path):
    """A small library of 4 albums and 9 songs, one of them in a hidden folder."""
    return Path(shutil.copytree(_sample, tmp_path / "lib"))


@pytest.fixture(scope="session")
def _built(_sample, tmp_path_factory):
    from build_player import build
    root = Path(shutil.copytree(_sample, tmp_path_factory.mktemp("built") / "lib"))
    build(root, progress=lambda *_: None)
    return root


@pytest.fixture
def library(_built):
    """The same library with the player built. Gives the path of Player.html. Shared, so tests must not change it."""
    return _built / "Player.html"


@pytest.fixture
def own_library(_built, tmp_path):
    """A copy for a test that changes files."""
    return Path(shutil.copytree(_built, tmp_path / "library")) / "Player.html"
