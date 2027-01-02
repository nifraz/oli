"""Songs by the words that are sung, looked up in lyrics.js at the server, so that a phone does not have to load all lyrics for it.

The page does the same by itself without a server (page/8j-words.js). Both must find the same songs, so the rules for the
letters and the sounds are those of page/5a-letters.js and page/4a-alike.js, and tests/test_sung.py compares the two."""
import re
import threading
import time
import unicodedata

import info

VOWELS = dict(zip("அஆஇஈஉஊஎஏஐஒஓஔ", "a aa i ee u oo e e ai o o au".split()))
SIGNS = {"ா": "aa", "ி": "i", "ீ": "ee", "ு": "u", "ூ": "oo", "ெ": "e", "ே": "ae", "ை": "ai", "ொ": "o", "ோ": "o", "ௌ": "au", "்": ""}
PLAIN = {"ங": "ng", "ஞ": "gn", "ண": "n", "ந": "n", "ம": "m", "ய": "y", "ர": "r", "ல": "l", "வ": "v", "ழ": "zh", "ள": "l", "ன": "n",
         "ஜ": "j", "ஷ": "sh", "ஸ": "s", "ஹ": "h", "ஶ": "sh", "ஃப": "f", "க்ஷ": "ksh"}
STOPS = {"க": ("k", "g", "kk"), "ச": ("s", "s", "ch"), "ட": ("t", "d", "tt"), "த": ("th", "dh", "th"), "ப": ("p", "b", "pp"), "ற": ("r", "r", "tr")}
NASAL = "ஙஞணநமன"
TAMIL = re.compile("[\u0b80-\u0bff]")
_WORD = re.compile("[\u0b82-\u0bff]+")
_OVER = re.compile("([கசதப])்$")
_UNIT = re.compile("(ஃப|க்ஷ|[க-ஹ])([\u0bbe-\u0bcd]?)|([அ-ஔ])|.")
STAMP = re.compile(r"^\s*((?:\[[0-9]+:[0-9]+(?:[.:][0-9]+)?\]\s*)+)(.*)$")


def latin(text):
    """Tamil script in English letters, as HD.latin"""
    text = unicodedata.normalize("NFC", text)

    def word(found):
        w = found[0]
        over = _OVER.search(w)
        if over and len(w) > 2 and text[found.end():].lstrip()[:1] == over[1]:
            w = w[:-2]
        units, out = list(_UNIT.finditer(w)), ""
        for i, u in enumerate(units):
            c, sign, vowel = u[1], u[2], u[3]
            if vowel:
                out += VOWELS.get(vowel, "undefined")
            if not c:
                if "௦" <= u[0] <= "௯":
                    out += str(ord(u[0]) - 0xbe6)
                continue
            p, n = units[i - 1] if i else None, units[i + 1][1] if i + 1 < len(units) else None
            dead, stop = p[1] if p and p[2] == "்" else None, STOPS.get(c)
            if not stop:
                x = "n" if c == "ங" and n == "க" or c == "ஞ" and n == "ச" else PLAIN.get(c, "")
            elif sign == "்" and n == c:
                x = ""
            elif dead == c:
                x = stop[2]
            elif dead and dead in NASAL:
                x = ("j" if dead == "ஞ" else "s") if c == "ச" else "dr" if c == "ற" else stop[1]
            elif not p or sign == "்":
                x = stop[0]
            elif dead in STOPS:
                x = "ch" if c == "ச" else stop[0]
            else:
                x = stop[1]
            out += x + ("e" if sign == "ே" and i < len(units) - 1 else SIGNS.get(sign, "undefined") if sign else "a")
        return out
    return _WORD.sub(word, text)


def _letters(text, other):
    """only letters, marks and digits. Anything else becomes "other", several of them one"""
    out, gap = [], False
    for c in text:
        if unicodedata.category(c)[0] in "LMN":
            if gap:
                out.append(other)
            gap = False
            out.append(c)
        else:
            gap = True
    return "".join(out).strip(other)


def fold(text):
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not "\u0300" <= c <= "\u036f")
    return _letters(unicodedata.normalize("NFC", text).lower(), " ")


_SOUND = [(re.compile(a), b) for a, b in (
    ("zh", "l"), ("ksh|sh|ch", "s"), ("t+h+|d+h+", "0"), ("ph|f", "p"), ("([bgkj])h", r"\1"), ("x", "ks"), ("ck|[cqg]", "k"), ("[jz]", "s"), ("b", "p"), ("d", "t"), ("w", "v"),
    ("aiy", "ay"), ("ee|ii", "i"), ("oo", "u"), ("ae", "e"), ("ou", "o"), ("y(?![aeiou])", "i"), ("h", ""), (r"(.)\1+", r"\1"))]
_PLAIN_WORD = re.compile("[a-z]+")


def sound_of(word):
    if not _PLAIN_WORD.fullmatch(word):
        return word
    out = word
    for find, put in _SOUND:
        out = find.sub(put, out)
    return out or word


def sounds_like(text):
    return "".join(" " + sound_of(w) for w in fold(latin(text) if TAMIL.search(text) else text).split(" ") if w)


def line_sounds(line, known):
    """a line, word by word, since most words come again and again"""
    out, words = [], _letters(line, " ").split(" ")
    for i, w in enumerate(words):
        if not w:
            continue
        if len(w) > 2 and w[-1] == "்" and w[-2] in "கசதப" and i + 1 < len(words) and words[i + 1][:1] == w[-2]:
            w = w[:-2]
        if w not in known:
            known[w] = sounds_like(w)
        out.append(known[w])
    return "".join(out)


def unstamped(line):
    m = STAMP.match(line)
    return m[2] if m else line


class Sung:
    """The lyrics of a library. They are read when somebody looks for words, and again when the file has changed."""
    def __init__(self, file):
        self.file, self.lock, self.key, self.songs = file, threading.Lock(), None, []

    def _read(self):
        st = self.file.stat()
        key = st.st_mtime_ns, st.st_size
        if key == self.key:
            return self.songs
        songs, known, began, done = [], {}, time.monotonic(), {}
        for song, text in info.last(self.file).items():
            if not isinstance(text, str):
                continue
            if text not in done:  # versions of a song often have the same words
                lines, at, parts, size = re.split(r"\r?\n", text), [], [], 0
                for line in lines:
                    at.append(size)
                    parts.append(line_sounds(unstamped(line), known))
                    size += len(parts[-1])
                done[text] = "".join(parts), at, lines
            songs.append((song, *done[text]))
            if time.monotonic() - began > .02:  # the music comes first
                time.sleep(.004)
                began = time.monotonic()
        self.key, self.songs = key, songs
        return songs

    def text(self, song):
        """The words of a song without the times, or None."""
        try:
            with self.lock:
                lines = next((lines for i, _, _, lines in self._read() if i == song), None)
        except (OSError, ValueError):
            return None
        return "\n".join(unstamped(line) for line in lines).strip() or None if lines else None

    def find(self, text):
        """[song, number of the line, the line, 0 when the words follow each other or 1 when they are only near each other], or None without lyrics"""
        want = sounds_like(text)
        words = [w for w in want.split(" ") if w]
        try:
            with self.lock:
                songs = self._read()
        except (OSError, ValueError):
            return None
        if len(want) <= 4:
            return []
        rare, out = " " + max(words, key=len), []
        for song, x, at, lines in songs:
            i, far = x.find(want), 0
            if i < 0 and len(words) > 1:
                far, j = 1, x.find(rare)
                while j >= 0:
                    n = _line(at, j)
                    near = x[at[n - 1] if n else 0:at[n + 2] if n + 2 < len(at) else None]
                    if all(" " + w in near for w in words):
                        i = j
                        break
                    j = x.find(rare, j + 1)
            if i >= 0:
                n = _line(at, i)
                out.append([song, n, unstamped(lines[n]).strip(), far])
        return out


def _line(at, i):
    a, b = 0, len(at) - 1
    while a < b:
        m = (a + b + 1) >> 1
        if at[m] <= i:
            a = m
        else:
            b = m - 1
    return a
