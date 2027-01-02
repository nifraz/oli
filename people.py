"""Who listens at a shared server: profiles with an optional PIN, their devices, the owner, and what each profile saves.

Everything is in one SQLite file, away from the music. The server knows nothing about favourites or playlists: it keeps
what a profile saves as records (kind, key, value) with a number that grows, and a device asks for all that came after the
number it knows. Putting two devices together is the work of the page (page/8z-people.js).
"""
import contextlib
import hashlib
import hmac
import json
import math
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from typing import NamedTuple

KINDS = {"fav", "base", "lists", "smart", "rate", "rules", "presets", "phones", "log", "timed", "marks", "skips", "mood", "names", "tops",
         "drills", "daily", "tonic", "mute"}
LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # none that looks like another
NAME, LABEL, KEY = 40, 60, 400  # characters
BIGGEST = 8_000_000  # characters of one record. A playlist is one
ROOM = 64_000_000  # characters of one profile
PART, PART_SIZE = 5000, 4_000_000  # how many records, and how many characters, go out at once
TRIES, FIRST_WAIT, LONGEST_WAIT = 5, 30, 900  # wrong PINs before one has to wait, and seconds
SHARED, SHARED_SIZE, TITLE = 200, 2_000_000, 200  # playlists that one profile shares, characters of one, and of its name
NEW_AN_HOUR, MOST = 10, 500  # profiles, by one address, and in all
PIN = re.compile("[0-9]{4,8}")
LEVELS = ("look", "play", "change")  # what an agent may do. Each has those before it
AGENTS = 10  # of one profile
CHANGES = 200  # of agents that one profile can take back

TABLES = """
CREATE TABLE IF NOT EXISTS profile (id TEXT PRIMARY KEY, name TEXT NOT NULL, fold TEXT NOT NULL UNIQUE, salt BLOB, pin BLOB,
    owner INTEGER NOT NULL DEFAULT 0, made REAL NOT NULL, rev INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS device (id TEXT PRIMARY KEY, hash TEXT NOT NULL UNIQUE, profile TEXT REFERENCES profile(id) ON DELETE CASCADE,
    label TEXT NOT NULL, made REAL NOT NULL, seen REAL NOT NULL);
CREATE TABLE IF NOT EXISTS record (profile TEXT NOT NULL REFERENCES profile(id) ON DELETE CASCADE, kind TEXT NOT NULL, key TEXT NOT NULL,
    value TEXT, at REAL NOT NULL, rev INTEGER NOT NULL, PRIMARY KEY (profile, kind, key)) WITHOUT ROWID;
CREATE UNIQUE INDEX IF NOT EXISTS record_rev ON record (profile, rev);
CREATE TABLE IF NOT EXISTS shared (id TEXT PRIMARY KEY, profile TEXT NOT NULL REFERENCES profile(id) ON DELETE CASCADE, name TEXT NOT NULL,
    songs TEXT NOT NULL, everyone INTEGER NOT NULL, edit INTEGER NOT NULL, made REAL NOT NULL, rev INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS sees (shared TEXT NOT NULL REFERENCES shared(id) ON DELETE CASCADE, profile TEXT NOT NULL REFERENCES profile(id) ON DELETE CASCADE,
    away INTEGER NOT NULL, PRIMARY KEY (shared, profile)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS agent (id TEXT PRIMARY KEY, hash TEXT NOT NULL UNIQUE, profile TEXT NOT NULL REFERENCES profile(id) ON DELETE CASCADE,
    label TEXT NOT NULL, may TEXT NOT NULL, made REAL NOT NULL, seen REAL NOT NULL);
CREATE TABLE IF NOT EXISTS agent_change (id INTEGER PRIMARY KEY, profile TEXT NOT NULL REFERENCES profile(id) ON DELETE CASCADE, agent TEXT NOT NULL,
    label TEXT NOT NULL, at REAL NOT NULL, said TEXT NOT NULL, was TEXT NOT NULL, now TEXT NOT NULL, undone INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS agent_change_of ON agent_change (profile, id);
"""


class Refused(Exception):
    """Why something is not done, with the status that says so."""

    def __init__(self, status, why, wait=0):
        super().__init__(why)
        self.status, self.wait = status, wait


class Who(NamedTuple):
    device: str
    profile: str | None  # None is an owner of a server without profiles
    name: str
    owner: bool


class Agent(NamedTuple):
    """A program such as Claude Code that looks things up and plays songs for a profile."""
    id: str
    profile: str
    name: str
    may: str
    owner: str  # the name of the profile


class Links:
    """What plays on the devices of a profile, and what one of them asks another to do. Only in memory: it is about now."""

    TABS, WAITING, GONE, LONGEST = 12, 50, 45, 25

    def __init__(self, clock=time.time):
        self.clock, self.news, self.closed = clock, threading.Condition(), False
        self.all, self.version = {}, 0  # {profile: {tab: {device, label, state, at, seen, do}}}

    def close(self):
        with self.news:
            self.closed = True
            self.news.notify_all()

    def _tabs(self, who):
        """Those of this profile that are still there."""
        tabs, now = self.all.setdefault(who.profile, {}), self.clock()
        for tab in [t for t, x in tabs.items() if now - x["seen"] > self.GONE]:
            del tabs[tab]
            self.version += 1
        return tabs

    @staticmethod
    def _wait(seconds):
        return max(0.0, min(Links.LONGEST, seconds)) if type(seconds) in (int, float) and math.isfinite(seconds) else 0.0

    def here(self, who, label, tab, state, wait):
        """This page plays, and says what. It then waits a while for something to do."""
        if not isinstance(tab, str) or not 0 < len(tab) <= 40 or state is not None and not isinstance(state, dict):
            raise Refused(400, "That can't be read")
        with self.news:
            tabs = self._tabs(who)
            if tab not in tabs and len(tabs) >= self.TABS:
                raise Refused(429, "Oli is open on too many devices")
            me = tabs.setdefault(tab, {"device": who.device, "label": label, "state": None, "at": 0, "told": 0, "do": []})
            me["seen"] = self.clock()
            if me["device"] != who.device:
                raise Refused(403, "That is another device")
            if state is not None:
                me.update(state=state, at=self.clock(), told=me["told"] + 1)
                self.version += 1
                self.news.notify_all()
            wait = self._wait(wait)
            if not wait:
                return {"do": []}  # it only tells. Another request of the same page waits
            self.news.wait_for(lambda: me["do"] or self.closed, wait)
            me["seen"], do, me["do"] = self.clock(), me["do"], []
            return {"do": do}

    def others(self, who, tab, known, wait):
        """The other pages of this profile that play, as soon as that is not what the caller knows."""
        with self.news:
            self._tabs(who)
            if known == self.version:
                self.news.wait_for(lambda: self.version != known or self.closed, self._wait(wait))
            now = self.clock()
            return {"version": self.version, "there": [{"tab": t, "label": x["label"], "state": x["state"], "age": round(now - x["at"], 2)}
                                                       for t, x in self._tabs(who).items() if t != tab and x["state"]]}

    def tell(self, who, tab, what):
        if not isinstance(what, dict) or not isinstance(what.get("do"), str):
            raise Refused(400, "That can't be read")
        with self.news:
            there = self._tabs(who).get(tab) if isinstance(tab, str) else None
            if not there:
                raise Refused(404, "That device is not there any more")
            there["do"] = [*there["do"], what][-self.WAITING:]
            self.news.notify_all()

    def take_back(self, who, tab, what):
        """It was asked for and not heard yet. So it won't be done later, when nobody expects it."""
        with self.news:
            if there := self._tabs(who).get(tab):
                there["do"] = [x for x in there["do"] if x is not what]

    def told(self, who, tab):
        """How often this page has said what it plays."""
        with self.news:
            there = self._tabs(who).get(tab)
            return there["told"] if there else 0

    def until(self, who, tab, known, good, seconds):
        """Waits until this page says something that is good, after the `known` times that it did before. Gives the last that it said since, or None, and whether that is good."""
        def last():
            there = self._tabs(who).get(tab)
            return there["state"] if there and there["told"] > known else None
        with self.news:
            self.news.wait_for(lambda: self.closed or (s := last()) is not None and good(s), self._wait(seconds))
            state = last()
            return state, state is not None and bool(good(state))

    def forget(self, who, device):
        """A device that is signed out hears nothing more."""
        with self.news:
            tabs = self.all.get(who.profile, {})
            for tab in [t for t, x in tabs.items() if x["device"] == device]:
                del tabs[tab]
                self.version += 1
            self.news.notify_all()


def new_code():
    """For the owner, who reads it in the terminal."""
    code = "".join(secrets.choice(LETTERS) for _ in range(8))
    return f"{code[:4]}-{code[4:]}"


def _hash(key):
    return hashlib.sha256(key.encode()).hexdigest()  # keys are long and random, so this is enough for them


def _slow(pin, salt):
    return hashlib.scrypt(pin.encode(), salt=salt, n=2**14, r=8, p=1)


def _plain(text, longest):
    return "".join(c for c in text if c.isprintable() and _whole(c)).strip()[:longest].strip() if isinstance(text, str) else ""


def _whole(text):
    """Half of a letter can't be saved. A damaged tag may hold one."""
    try:
        return bool(text.encode()) or not text
    except UnicodeEncodeError:
        return False


def _text(value):
    if value is None:
        return None
    try:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except ValueError:
        raise Refused(400, "That can't be read") from None
    return text if _whole(text) else json.dumps(value)


class Tries:
    """Wrong guesses at one thing. After a few, everyone has to wait, longer each time."""

    def __init__(self, clock):
        self.clock, self.lock, self.wrong = clock, threading.Lock(), {}

    @contextlib.contextmanager
    def one(self, what):
        """A try counts as wrong before it is looked at, so that many at once are no more than one after the other."""
        with self.lock:
            n, until = self.wrong.get(what, (0, 0))
            if (left := until - self.clock()) > 0:
                raise Refused(429, "Too many wrong tries. Wait a little", math.ceil(left))
            n += 1
            self.wrong[what] = n, self.clock() + min(LONGEST_WAIT, FIRST_WAIT * 2 ** (n - TRIES)) if n >= TRIES else 0
        yield
        with self.lock:
            self.wrong.pop(what, None)


class People:
    def __init__(self, file=None, code="", clock=time.time):
        """Without a file, all is forgotten when the server stops."""
        if file:
            Path(file).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.code, self.clock, self.tries = code or new_code(), clock, Tries(clock)
        self.lock, self.new = threading.RLock(), {}
        self.db = sqlite3.connect(file or ":memory:", check_same_thread=False, isolation_level=None)
        if file:
            with contextlib.suppress(OSError):
                Path(file).chmod(0o600)
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(TABLES)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        with self.lock:
            self.db.close()

    @contextlib.contextmanager
    def _change(self):
        """All of it or nothing."""
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                yield self.db
            except BaseException:
                self.db.execute("ROLLBACK")
                raise
            self.db.execute("COMMIT")

    def _one(self, sql, *args):
        with self.lock:
            return self.db.execute(sql, args).fetchone()

    # ---- devices
    def who(self, key):
        """Whose key this is, or None."""
        if not key:
            return None
        found = self._one("SELECT d.id, d.profile, p.name, p.owner, d.seen FROM device d LEFT JOIN profile p ON p.id = d.profile WHERE d.hash = ?", _hash(key))
        if not found:
            return None
        device, profile, name, owner, seen = found
        if self.clock() - seen > 3600:
            with self._change() as db:
                db.execute("UPDATE device SET seen = ? WHERE id = ?", (self.clock(), device))
        return Who(device, profile, name or "", profile is None or bool(owner))

    def _device(self, db, profile, label):
        key, now = secrets.token_urlsafe(32), self.clock()
        db.execute("INSERT INTO device VALUES (?, ?, ?, ?, ?, ?)", (secrets.token_hex(8), _hash(key), profile, _plain(label, LABEL), now, now))
        return key

    def devices(self, who):
        with self.lock:
            rows = self.db.execute("SELECT id, label, seen FROM device WHERE profile = ? ORDER BY seen DESC, made DESC", (who.profile,)).fetchall()
        return [{"id": i, "label": label, "seen": int(seen), "here": i == who.device} for i, label, seen in rows]

    def leave(self, who, device=None):
        """Signs out a device of the same profile, or this one."""
        with self._change() as db:
            if not db.execute("DELETE FROM device WHERE id = ? AND profile IS ?", (device or who.device, who.profile)).rowcount:
                raise Refused(404, "That device is signed out already")

    # ---- agents. Their keys are in a table of their own, so that who() knows none of them and nothing else at the server opens to them
    def agent(self, key):
        """Whose key this is, or None."""
        if not key or not isinstance(key, str):
            return None
        found = self._one("SELECT a.id, a.profile, a.label, a.may, p.name, a.seen FROM agent a JOIN profile p ON p.id = a.profile WHERE a.hash = ?", _hash(key))
        if not found:
            return None
        if self.clock() - found[5] > 3600:
            with self._change() as db:
                db.execute("UPDATE agent SET seen = ? WHERE id = ?", (self.clock(), found[0]))
        return Agent(*found[:5])

    def agents(self, who):
        with self.lock:
            rows = self.db.execute("SELECT id, label, may, seen FROM agent WHERE profile = ? ORDER BY seen DESC, made DESC", (self._someone(who),)).fetchall()
        return [{"id": i, "name": name, "may": may, "seen": int(seen)} for i, name, may, seen in rows]

    def add_agent(self, who, name, may):
        """The key for a new agent, and what is known of it."""
        profile, name = self._someone(who), _plain(name, LABEL + 1)
        if not name or len(name) > LABEL:
            raise Refused(400, f"A name has 1 to {LABEL} letters")
        self._level(may)
        key, now, agent = secrets.token_urlsafe(32), self.clock(), secrets.token_hex(8)
        with self._change() as db:
            if db.execute("SELECT count(*) FROM agent WHERE profile = ?", (profile,)).fetchone()[0] >= AGENTS:
                raise Refused(409, f"{AGENTS} agents are connected. Remove one of them first")
            db.execute("INSERT INTO agent VALUES (?, ?, ?, ?, ?, ?, ?)", (agent, _hash(key), profile, name, may, now, now))
        return key, {"id": agent, "name": name, "may": may, "seen": int(now)}

    def allow_agent(self, who, agent, may):
        self._level(may)
        self._one_agent("UPDATE agent SET may = ? WHERE id = ? AND profile = ?", may, agent, self._someone(who))

    def remove_agent(self, who, agent):
        self._one_agent("DELETE FROM agent WHERE id = ? AND profile = ?", agent, self._someone(who))

    def _one_agent(self, sql, *args):
        with self._change() as db:
            if not all(isinstance(a, str) for a in args) or not db.execute(sql, args).rowcount:
                raise Refused(404, "That agent is not there any more")

    @staticmethod
    def _level(may):
        if may not in LEVELS:
            raise Refused(400, "An agent may look, play or change")

    # ---- profiles
    def everyone(self):
        with self.lock:
            rows = self.db.execute("SELECT id, name, pin IS NOT NULL, owner FROM profile ORDER BY fold").fetchall()
        return [{"id": i, "name": name, "pin": bool(pin), "owner": bool(owner)} for i, name, pin, owner in rows]

    def about(self, profile):
        return next((p for p in self.everyone() if p["id"] == profile), None)

    def _name(self, db, name, but=""):
        name = _plain(name, NAME + 1)
        if not name or len(name) > NAME:
            raise Refused(400, f"A name has 1 to {NAME} letters")
        fold = " ".join(name.casefold().split())
        if db.execute("SELECT 1 FROM profile WHERE fold = ? AND id != ?", (fold, but)).fetchone():
            raise Refused(409, "There is a profile of that name. Choose it, or take another name")
        return name, fold

    @staticmethod
    def _pin(pin):
        """(salt, hash), or twice None without one."""
        if pin in ("", None):
            return None, None
        if not isinstance(pin, str) or not PIN.fullmatch(pin):
            raise Refused(400, "A PIN has 4 to 8 digits")
        salt = secrets.token_bytes(16)
        return salt, _slow(pin, salt)

    def add(self, name, pin="", label="", address=""):
        """A new profile, and the key for this device."""
        salt, pin = self._pin(pin)
        now = self.clock()
        with self._change() as db:
            name, fold = self._name(db, name)
            recent = [t for t in self.new.get(address, ()) if now - t < 3600]
            if len(recent) >= NEW_AN_HOUR:
                raise Refused(429, "Many profiles were made from here. Wait a while", math.ceil(3600 - (now - recent[0])))
            if db.execute("SELECT count(*) FROM profile").fetchone()[0] >= MOST:
                raise Refused(409, "This server has no room for more profiles")
            profile = secrets.token_hex(8)
            db.execute("INSERT INTO profile (id, name, fold, salt, pin, made) VALUES (?, ?, ?, ?, ?, ?)", (profile, name, fold, salt, pin, now))
            key = self._device(db, profile, label)
            self.new[address] = [*recent, now]
        return key, self.about(profile)

    def enter(self, profile, pin="", label=""):
        """The key for one more device of a profile."""
        found = self._one("SELECT salt, pin FROM profile WHERE id = ?", profile if isinstance(profile, str) else "")
        if not found:
            raise Refused(404, "That profile is not there any more")
        salt, right = found
        if right is not None:
            if not isinstance(pin, str) or not PIN.fullmatch(pin):  # such as none at all, which is no guess
                raise Refused(401, "This profile has a PIN")
            with self.tries.one(profile):
                if not hmac.compare_digest(_slow(pin, salt), right):
                    raise Refused(401, "That is not the PIN")
        with self._change() as db:
            try:
                key = self._device(db, profile, label)
            except sqlite3.IntegrityError:
                raise Refused(404, "That profile is not there any more") from None
        return key, self.about(profile)

    def change(self, who, name=None, pin=None):
        if not who.profile:
            raise Refused(403, "This device has no profile")
        if pin == "" and who.owner:
            raise Refused(409, "The owner needs a PIN, or anyone could choose this profile")
        new = self._pin(pin) if pin is not None else None
        with self._change() as db:
            if name is not None:
                db.execute("UPDATE profile SET name = ?, fold = ? WHERE id = ?", (*self._name(db, name, who.profile), who.profile))
            if new:
                db.execute("UPDATE profile SET salt = ?, pin = ? WHERE id = ?", (*new, who.profile))
        return self.about(who.profile)

    # ---- the owner
    def own(self, who, code, label=""):
        """Whoever knows the code from the terminal is the owner: with a profile, all its devices are, and without one, this device. Gives (key, profile)."""
        with self.tries.one("the code"):
            said = "".join(c for c in code.upper() if c.isalnum()) if isinstance(code, str) else ""
            if not hmac.compare_digest(said.encode(), self.code.replace("-", "").encode()):
                raise Refused(401, "That is not the code. It is in the terminal of the server")
        with self._change() as db:
            if not (who and who.profile):
                return self._device(db, None, label), None
            if not db.execute("UPDATE profile SET owner = 1 WHERE id = ? AND pin IS NOT NULL", (who.profile,)).rowcount:
                raise Refused(409, "Give your profile a PIN first, or anyone could choose it and be the owner")
        return None, self.about(who.profile)

    def unpin(self, who, profile):
        """For someone who forgot it. An owner without a PIN would be anyone, so it is the owner no more."""
        self._must_own(who)
        with self._change() as db:
            if not db.execute("UPDATE profile SET salt = NULL, pin = NULL, owner = 0 WHERE id = ?", (profile,)).rowcount:
                raise Refused(404, "That profile is not there any more")

    def remove(self, who, profile):
        """With all that it saved. One's own, or as the owner any."""
        if not who or who.profile != profile:
            self._must_own(who)
        with self._change() as db:
            if not db.execute("DELETE FROM profile WHERE id = ?", (profile,)).rowcount:
                raise Refused(404, "That profile is not there any more")

    @staticmethod
    def _must_own(who):
        if not who or not who.owner:
            raise Refused(403, "Only the owner of the server can do that")

    # ---- what they save
    def sync(self, who, since, changes):
        """`changes` are [kind, key, value or None when it is gone, when it was changed]. They are only taken from a device that knows all there is
        up to now, or it would write over what it has not seen. Else it gets that first ("done" is false), and comes again."""
        if not who or not who.profile:
            raise Refused(403, "This device has no profile")
        if type(since) is not int or since < 0 or not isinstance(changes, list):
            raise Refused(400, "That can't be read")
        now, new = self.clock(), {}
        for change in changes:
            kind, key, value, at = self._right(change)
            new[kind, key] = _text(value), min(at, now)
        if any(v and len(v) > BIGGEST for v, _ in new.values()):
            raise Refused(400, "One of these is too big")
        with self._change() as db:
            found = db.execute("SELECT rev FROM profile WHERE id = ?", (who.profile,)).fetchone()
            if not found:
                raise Refused(403, "That profile is not there any more")
            rev = found[0]
            if since > rev:  # the server went back to an older copy of its data
                return {"rev": 0, "changes": [], "done": False, "more": rev > 0, "again": True, "now": now}
            if since < rev or not new:
                rows, size, more = [], 0, False
                for row in db.execute("SELECT kind, key, value, at, rev FROM record WHERE profile = ? AND rev > ? ORDER BY rev", (who.profile, since)):
                    if len(rows) >= PART or rows and size + len(row[2] or "") > PART_SIZE:
                        more = True
                        break
                    rows.append(row)
                    size += len(row[2] or "")
                return {"rev": rows[-1][4] if more else rev, "more": more, "done": not new, "now": now,
                        "changes": [[kind, key, None if value is None else json.loads(value), at] for kind, key, value, at, _ in rows]}
            rev = self._save(db, who.profile, new)
        return {"rev": rev, "changes": [], "more": False, "done": True, "now": now}

    @staticmethod
    def _save(db, profile, new):
        """{(kind, key): (text or None, when)}. Gives the new number of the profile."""
        found = db.execute("SELECT rev FROM profile WHERE id = ?", (profile,)).fetchone()
        if not found:
            raise Refused(403, "That profile is not there any more")
        rev = found[0]
        for (kind, key), (value, at) in new.items():
            rev += 1
            db.execute("INSERT INTO record VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO UPDATE SET value = excluded.value, at = excluded.at, rev = excluded.rev", (profile, kind, key, value, at, rev))
        if db.execute("SELECT total(length(key) + coalesce(length(value), 0)) FROM record WHERE profile = ?", (profile,)).fetchone()[0] > ROOM:
            raise Refused(413, "This profile has no room for more")
        db.execute("UPDATE profile SET rev = ? WHERE id = ?", (rev, profile))
        return rev

    def rev(self, profile):
        """Changes with everything that the profile saves. None when there is no such profile."""
        found = self._one("SELECT rev FROM profile WHERE id = ?", profile)
        return found and found[0]

    def records(self, profile, *kinds):
        """{kind: {key: value}} of what the profile has of these kinds, without what is gone"""
        out = {kind: {} for kind in kinds}
        with self.lock:
            rows = self.db.execute(f"SELECT kind, key, value FROM record WHERE profile = ? AND value IS NOT NULL AND kind IN ({', '.join('?' * len(kinds))})", (profile, *kinds)).fetchall()
        for kind, key, value in rows:
            out[kind][key] = json.loads(value)
        return out

    # ---- what agents change, which can be taken back
    def alter(self, agent, said, edit):
        """An agent changes what the profile saved, as one more device would. `edit` gets a function that reads a record, and gives {(kind, key): value, or None when it is gone}.
        `said` is the change in words, or a function that gives them afterwards. Gives the number of the change, or None when all was so already."""
        with self._change() as db:
            def text(kind, key):
                found = db.execute("SELECT value FROM record WHERE profile = ? AND kind = ? AND key = ?", (agent.profile, kind, key)).fetchone()
                return found and found[0]

            def read(kind, key):
                value = text(kind, key)
                return None if value is None else json.loads(value)
            new, was, now = {}, [], self.clock()
            for (kind, key), value in edit(read).items():
                old, value = text(kind, key), _text(value)
                if (None if old is None else json.loads(old)) != (None if value is None else json.loads(value)):
                    new[kind, key] = value, now
                    was.append([kind, key, old])
            if not new:
                return None
            if any(v and len(v) > BIGGEST for v, _ in new.values()):
                raise Refused(400, "One of these is too big")
            self._save(db, agent.profile, new)
            change = db.execute("INSERT INTO agent_change (profile, agent, label, at, said, was, now) VALUES (?, ?, ?, ?, ?, ?, ?)",
                                (agent.profile, agent.id, agent.name, now, said() if callable(said) else said, json.dumps(was), json.dumps([[*k, v] for k, (v, _) in new.items()]))).lastrowid
            db.execute("""DELETE FROM agent_change WHERE profile = :me AND id != :new AND id NOT IN (SELECT id FROM (SELECT id, row_number() OVER w AS n,
                sum(length(was) + length(now)) OVER w AS size FROM agent_change WHERE profile = :me WINDOW w AS (ORDER BY id DESC)) WHERE n <= :most AND size <= :room)""",
                       {"me": agent.profile, "new": change, "most": CHANGES, "room": ROOM})
        return change

    def changes(self, who):
        """What agents changed, the newest first."""
        with self.lock:
            rows = self.db.execute("SELECT id, label, at, said, undone FROM agent_change WHERE profile = ? ORDER BY id DESC", (self._someone(who),)).fetchall()
        return [{"id": i, "agent": label, "at": int(at), "said": said, "undone": bool(undone)} for i, label, at, said, undone in rows]

    def undo(self, profile, change, agent=None):
        """Puts back what is still as the agent left it. With the ID of an agent only what that one changed."""
        if type(change) is not int or not 0 < change < 2**63:
            raise Refused(404, "That change is not there any more")
        with self._change() as db:
            found = db.execute("SELECT was, now, undone FROM agent_change WHERE id = ? AND profile = ? AND (? IS NULL OR agent = ?)", (change, profile, agent, agent)).fetchone()
            if not found:
                raise Refused(404, "That change is not there any more")
            if found[2]:
                raise Refused(409, "That is taken back already")
            back, left = {}, 0
            for (kind, key, was), (_, _, now) in zip(json.loads(found[0]), json.loads(found[1])):
                is_, = db.execute("SELECT value FROM record WHERE profile = ? AND kind = ? AND key = ?", (profile, kind, key)).fetchone()
                if (None if is_ is None else json.loads(is_)) == (None if now is None else json.loads(now)):
                    back[kind, key] = was, self.clock()
                else:
                    left += 1
            if back:
                self._save(db, profile, back)
                db.execute("UPDATE agent_change SET undone = 1 WHERE id = ?", (change,))
        return {"undone": len(back), "left": left}

    # ---- playlists that more than one listener sees
    SEEN = """SELECT s.id, s.name, s.profile, p.name, s.songs, s.everyone, s.edit, s.rev FROM shared s JOIN profile p ON p.id = s.profile
        LEFT JOIN sees x ON x.shared = s.id AND x.profile = :me WHERE (s.profile = :me OR coalesce(x.away, 1 - s.everyone) = 0)"""

    def shared(self, who, known):
        """All that this profile sees, its own too. `known` is {id: number}: the songs of one that has that number still are left out."""
        me = self._someone(who)
        if not isinstance(known, dict):
            raise Refused(400, "That can't be read")
        with self.lock:
            rows = self.db.execute(self.SEEN + " ORDER BY s.made", {"me": me}).fetchall()
            chosen = {row[0]: [p for p, in self.db.execute("SELECT profile FROM sees WHERE shared = ? AND NOT away", (row[0],))] for row in rows if row[2] == me}
        return {"lists": [{**self._list(row, me), **({"everyone": bool(row[5]), "with": chosen[row[0]]} if row[2] == me else {}),
                           **({} if known.get(row[0]) == row[7] else {"songs": json.loads(row[4])})} for row in rows]}

    def share(self, who, name, songs, everyone, chosen, edit, shared=None):
        """Makes a playlist one that others see, or with the ID of one changes who does."""
        me = self._someone(who)
        if not isinstance(chosen, list) or not all(isinstance(p, str) for p in chosen):
            raise Refused(400, "That can't be read")
        with self._change() as db:
            if shared is None:
                name, songs = self._title(name), self._songs(songs)
                if db.execute("SELECT count(*) FROM shared WHERE profile = ?", (me,)).fetchone()[0] >= SHARED:
                    raise Refused(413, f"One profile can share {SHARED} playlists")
                shared = secrets.token_hex(8)
                db.execute("INSERT INTO shared VALUES (?, ?, ?, ?, ?, ?, ?, 1)", (shared, me, name, songs, bool(everyone), bool(edit), self.clock()))
            elif db.execute("UPDATE shared SET everyone = ?, edit = ? WHERE id = ? AND profile = ?", (bool(everyone), bool(edit), shared, me)).rowcount:
                db.execute("DELETE FROM sees WHERE shared = ? AND NOT away", (shared,))
            else:
                raise Refused(404, "That playlist is not shared any more")
            if not everyone:
                db.executemany("INSERT INTO sees SELECT ?, id, 0 FROM profile WHERE id = ? AND id != ? ON CONFLICT DO UPDATE SET away = 0",
                               [(shared, p, me) for p in set(chosen)])
        return {"id": shared}

    def edit(self, who, shared, rev, name, songs):
        """Only from a page that knows the newest one. Else it gets that ("done" is false), and comes again."""
        me, songs = self._someone(who), self._songs(songs)
        with self._change() as db:
            row = db.execute(self.SEEN + " AND s.id = :id", {"me": me, "id": shared}).fetchone() if isinstance(shared, str) else None
            if not row:
                raise Refused(404, "That playlist is not shared any more")
            if row[2] != me and not row[6]:
                raise Refused(403, f"Only {row[3]} can change this playlist")
            if rev != row[7]:
                return {"done": False, "list": {**self._list(row, me), "songs": json.loads(row[4])}}
            db.execute("UPDATE shared SET name = ?, songs = ?, rev = rev + 1 WHERE id = ?", (self._title(name) if row[2] == me else row[1], songs, shared))
        return {"done": True, "rev": rev + 1}

    def unshare(self, who, shared):
        """One's own is gone for everybody. That of someone else is only not shown any more."""
        me = self._someone(who)
        with self._change() as db:
            if not db.execute("DELETE FROM shared WHERE id = ? AND profile = ?", (shared, me)).rowcount:
                db.execute("INSERT INTO sees SELECT id, ?, 1 FROM shared WHERE id = ? ON CONFLICT DO UPDATE SET away = 1", (me, shared))

    @staticmethod
    def _list(row, me):
        return {"id": row[0], "name": row[1], "by": row[3], "mine": row[2] == me, "edit": bool(row[6]) or row[2] == me, "all": bool(row[6]), "rev": row[7]}

    @staticmethod
    def _someone(who):
        if not who or not who.profile:
            raise Refused(403, "This device has no profile")
        return who.profile

    @staticmethod
    def _title(name):
        if not isinstance(name, str) or not name.strip() or len(name) > TITLE or not _whole(name):
            raise Refused(400, "A playlist needs a name")
        return name.strip()

    @staticmethod
    def _songs(songs):
        ok = isinstance(songs, list) and all(isinstance(s, dict) and isinstance(s.get("id"), str) and isinstance(s.get("t"), str)
                                             and isinstance(s.get("a"), list) and all(isinstance(a, str) for a in s["a"]) for s in songs)
        said = _text([{"id": s["id"], "t": s["t"], "a": s["a"]} for s in songs]) if ok else ""
        if not ok or len(said) > SHARED_SIZE:
            raise Refused(400, "That is too much for one playlist" if ok else "That can't be read")
        return said

    @staticmethod
    def _right(change):
        if isinstance(change, list) and len(change) == 4:
            kind, key, _, at = change
            if kind in KINDS and isinstance(key, str) and len(key) <= KEY and _whole(key) and type(at) in (int, float) and math.isfinite(at):
                return change
        raise Refused(400, "That can't be read")
