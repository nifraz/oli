"""What an AI agent can do in Oli: find songs, look up what is known of them and what was played.

Each tool takes and gives plain data. What is wrong is told as a sentence (agents.Trouble), which the agent reads and can act on."""
import contextlib
import math
import random
import re
import secrets
import time
from collections import Counter
from datetime import date, datetime, timedelta
from typing import NamedTuple

import sung
from agents import Trouble
from catalogue import joined_names, person_key
from people import LEVELS, TITLE, Refused, Who

ROLES = {"composer": "composed", "singer": "sung", "lyricist": "written", "director": "directed", "actor": "acted"}
GONE = "A song that is not in the library any more"
NOWHERE = "Oli is not playing anywhere. Open it, start any song once, and try again."
ORDERS = {"resume": "resume", "pause": "pause", "next": "next", "previous": "prev", "seek": "seek", "volume": "volume"}  # {what an agent says: what the page hears (OBEY in page/8z-remote.js)}
MOST_NEXT = 10  # songs of a queue that are told


# ---- what comes in

def _text(about, longest=300):
    return {"type": "string", "maxLength": longest, "description": about}


def _number(about, least, most, kind="integer"):
    return {"type": kind, "minimum": least, "maximum": most, "description": about}


def _one_of(about, *values):
    return {"type": "string", "enum": list(values), "description": about}


def _yes(about):
    return {"type": "boolean", "description": about}


def _ids(about, most):
    return {"type": "array", "items": {"type": "string", "maxLength": 300}, "minItems": 1, "maxItems": most, "description": about}


def _tool(name, title, about, /, needs=(), may="look", changes=False, **fields):
    return may, {"name": name, "title": title, "description": about,
                 "inputSchema": {"type": "object", "properties": fields, "additionalProperties": False, **({"required": list(needs)} if needs else {})},
                 "annotations": {"title": title, "readOnlyHint": may == "look", "destructiveHint": changes, "openWorldHint": False}}


_DEVICE = _text("Which device, by the name or the tab that now_playing gives. Only needed when more than one could be meant", 120)
_LIMIT, _OFFSET = _number("How many to give. 25 if left out", 1, 100), _number("How many to pass over, for the next page", 0, 1_000_000)
TOOLS = [
    _tool("find_songs", "Find songs",
          "Find songs of the library. All conditions that are given have to fit. Words are forgiving: names that sound the same are found as well. Gives the total and one page of songs, with "
          "how often each was played and skipped. Without any condition it gives the whole library, page by page.",
          words=_text("Words of the title, the album, the film or the people"), person=_text("The name of a composer, singer, lyricist, director or actor"),
          role=_one_of("What the person did. Any if left out", "any", *ROLES), album=_text("The title of an album or a film, or its folder"),
          year_from=_number("The first year", 1000, 3000), year_to=_number("The last year", 1000, 3000), language=_text("Such as Tamil or Hindi"), genre=_text("As in the tags of the songs"),
          min_stars=_number("Rated with at least so many stars", 1, 5), favourite=_yes("Only favourites, or with false only the others"),
          played=_one_of("Only songs that were ever played, or never", "any", "ever", "never"),
          not_played_for_days=_number("Not played in the last so many days. Those that were never played are among them, unless played is ever", 1, 36500),
          min_skips=_number("Skipped at least so often", 1, 100_000),
          sort=_one_of("best: the closest to the words first, otherwise by album. last_played, longest_ago and most_played leave out what was never played, and most_skipped what was never skipped",
                       "best", "random", "most_played", "last_played", "longest_ago", "most_skipped", "newest", "year"),
          limit=_LIMIT, offset=_OFFSET),
    _tool("about", "About a song, an album or a person",
          "What is known of one song, album or person. Give exactly one of the three. A song has its film and, if asked for, its lyrics. An album has its songs, and a person their years, albums "
          "and most played songs.",
          song=_text("The ID of a song, from find_songs"), album=_text("The title of an album, or its folder"), person=_text("A name"), lyrics=_yes("With the lyrics of the song")),
    _tool("find_in_lyrics", "Find a line in the lyrics", "Find songs by words that are sung in them, in the script of the language or in English letters as they sound. Gives the line of each.",
          needs=["words"], words=_text("At least two or three words of a line"), limit=_LIMIT),
    _tool("listening", "What was played", "What the listener played between two days, and how long: by song, album, person (singers and composers both count) or day. The last 30 days if left out.",
          **{"from": _text("The first day, such as 2026-12-01", 10)}, to=_text("The last day", 10), by=_one_of("song if left out", "song", "album", "person", "day"), limit=_LIMIT),
    _tool("playlists", "Playlists", "All playlists, or with a name the songs of one. The kind is own, shared (by someone else or with others) or fills_itself, whose songs only Oli's page can work out.",
          name=_text("The name of a playlist"), limit=_LIMIT, offset=_OFFSET),
    _tool("now_playing", "What plays now", "What plays on each device of the listener where Oli is open and has played something, where in the song it is, and what comes next."),
    _tool("control", "Control what plays", "Go on, pause, skip, go to a place in the song or set the volume, on a device where Oli is open. Says what plays there afterwards.", needs=["action"], may="play",
          action=_one_of("What to do", *ORDERS), value=_number("For seek the second in the song, for volume 0 to 100", 0, 86400, "number"), device=_DEVICE),
    _tool("play_songs", "Play songs", "Play songs on a device where Oli is open: now, in place of the queue there, or next, or after all others. Says what plays there afterwards, and how many songs "
          "are still to come.", needs=["ids"], may="play",
          ids=_ids("The IDs of the songs in their order, from find_songs", 300), when=_one_of("now if left out", "now", "next", "last"),
          start=_number("With now: the place in ids to begin at, where 0 is the first", 0, 299), device=_DEVICE),
    _tool("save_playlist", "Make or change a playlist", "Make a new playlist, add songs to one, take songs out, or put them in another order. Shared playlists can't be changed, and none is ever deleted. "
          "Gives the number of the change, with which undo takes it back.", needs=["name", "how", "ids"], may="change", changes=True,
          name=_text("The name of the playlist. A new one whose name is taken gets a number", TITLE),
          how=_one_of("new: with these songs. add: at the end. remove: every copy of these. order: all songs of the playlist, in their new order", "new", "add", "remove", "order"),
          ids=_ids("The IDs of the songs", 1000)),
    _tool("rate_songs", "Rate songs", "Give songs stars, or make them favourites. Gives the number of the change, with which undo takes it back.", needs=["ids"], may="change", changes=True,
          ids=_ids("The IDs of the songs", 100), stars=_number("1 to 5, or 0 to take the stars off", 0, 5), favourite=_yes("true makes them favourites, false ends that")),
    _tool("undo", "Take a change back", "Take back a change that you made with save_playlist or rate_songs. What was changed since then stays as it is.", needs=["change"], may="change", changes=True,
          change=_number("The number of the change", 1, 2**53)),
]


def checked(schema, args, name=None):
    """Gives args, or says which one is wrong and what it should be."""
    def wrong(what):
        raise Trouble(f'"{name}" {what}' if name else what)
    kind = schema["type"]
    if kind == "object":
        if not isinstance(args, dict):
            wrong("has to be an object")
        fields = schema["properties"]
        for key in schema.get("required", ()):
            if key not in args:
                raise Trouble(f'"{key}" is missing')
        for key, value in args.items():
            if key not in fields:
                raise Trouble(f'There is no "{key}" here. It takes: {", ".join(fields) or "nothing"}')
            checked(fields[key], value, key)
    elif kind == "array":
        if not isinstance(args, list) or not schema.get("minItems", 0) <= len(args) <= schema["maxItems"]:
            wrong(f"has to be a list of {schema.get('minItems', 0)} to {schema['maxItems']}")
        for value in args:
            checked(schema["items"], value, name)
    elif kind == "string":
        if "enum" in schema and args not in schema["enum"]:
            wrong(f"has to be one of: {', '.join(schema['enum'])}")
        if not isinstance(args, str) or len(args) > schema.get("maxLength", 300):
            wrong(f"has to be a text of up to {schema.get('maxLength', 300)} letters")
    elif kind == "boolean":
        if not isinstance(args, bool):
            wrong("has to be true or false")
    elif isinstance(args, bool) or not isinstance(args, int if kind == "integer" else (int, float)) or not math.isfinite(args) or not schema["minimum"] <= args <= schema["maximum"]:
        wrong(f"has to be {'a whole number' if kind == 'integer' else 'a number'} from {schema['minimum']} to {schema['maximum']}")
    return args


# ---- what goes out

def _day(at):
    return datetime.fromtimestamp(at).strftime("%Y-%m-%d") if at else None


def _said(**fields):
    """Without what is empty"""
    return {k: v for k, v in fields.items() if v not in (None, "", [], {})}


def _film(film, sure=True):
    return film and _said(title=film.get("t"), year=film.get("y"), released=film.get("r"), directors=film.get("d"), cast=film.get("k"), producers=film.get("p"), notes=film.get("n"), unsure=not sure or None)


# The server keeps what devices save as it comes. What is not as it should be is left out here, as in the page (right_ in page/8z-people.js)
_STAMP = re.compile(r"\d{1,12}(\.\d+)?")


def _is_number(v):
    return type(v) in (int, float) and math.isfinite(v)


def _numbers(kept):
    return {k: v for k, v in kept.items() if _is_number(v)}


def _is_entry(s):
    return isinstance(s, dict) and isinstance(s.get("id"), str) and isinstance(s.get("t"), str) and isinstance(s.get("a"), list)


def _many(n):
    return f"{n:,} song{'' if n == 1 else 's'}"


def _none_of(unknown, where):
    if unknown:
        raise Trouble(f"These IDs are not in the {where}: {', '.join(unknown[:5])}. Nothing was changed.")


def _loads(state):
    """It is to play, and there is no sound yet. An older page does not say that."""
    return state.get("on") is True and state.get("runs") is False


def _plays(state):
    return state.get("on") is True and not _loads(state)


def _after(state):
    """The songs that come next, from what a page says"""
    queue, place = state.get("ids"), state.get("n")
    return queue[place + 1:] if isinstance(queue, list) and type(place) is int and place >= 0 else []


class Taste(NamedTuple):
    """What a listener did with the songs."""
    plays: dict  # {song: [how often, when last]}
    log: list  # (when, song, seconds)
    skips: dict
    stars: dict
    favourites: set
    joined: dict
    left_out: set  # songs that are not to be suggested


class Toolbox:
    """words: the lyrics (sung.Sung). wait: seconds that a device has to answer."""

    def __init__(self, people, links, catalogue, words, now=time.time, wait=5.0):
        self.people, self.links, self.catalogue, self.words, self.now, self.wait = people, links, catalogue, words, now, wait
        self.tastes = {}  # {profile: (its rev, the songs, Taste)}

    def tools(self, may):
        return [tool for level, tool in TOOLS if LEVELS.index(level) <= LEVELS.index(may)]

    def call(self, agent, name, args):
        schema = next(tool["inputSchema"] for tool in self.tools(agent.may) if tool["name"] == name)
        checked(schema, args)
        try:
            return getattr(self, "_" + name)(agent, **{("since" if k == "from" else k): v for k, v in args.items()})
        except Refused as e:
            raise Trouble(str(e)) from None

    # ---- for all of them
    @staticmethod
    def _who(agent):
        return Who("agent:" + agent.id, agent.profile, agent.owner, False)

    def _taste(self, agent):
        rev, songs = self.people.rev(agent.profile), self.catalogue.songs()
        had = self.tastes.get(agent.profile)
        if had and had[0] == rev and had[1] is songs:
            return had[2]
        kept = self.people.records(agent.profile, "base", "log", "skips", "rate", "fav", "names", "mute")
        plays = {i: list(v) for i, v in kept["base"].items() if isinstance(v, list) and len(v) == 2 and all(map(_is_number, v))}
        log = []
        for key, seconds in kept["log"].items():
            at, _, song = key.partition("|")
            if not _STAMP.fullmatch(at) or not _is_number(seconds):
                continue
            at = float(at)
            log.append((at, song, seconds))
            had = plays.setdefault(song, [0, 0])
            had[0], had[1] = had[0] + 1, max(had[1], at)
        joined = joined_names(kept["names"])
        taste = Taste(plays, sorted(log), _numbers(kept["skips"]), _numbers(kept["rate"]), set(kept["fav"]), joined, self._left_out(kept["mute"], songs, joined))
        if len(self.tastes) > 50:
            self.tastes.clear()
        self.tastes[agent.profile] = rev, songs, taste
        return taste

    def _left_out(self, mute, songs, joined):
        """A song stands for its other versions too, an album for its other discs, and a person for all that they composed, sang or wrote."""
        if not mute:
            return set()
        by_id, versions, people = self.catalogue.by_id(), set(), set()
        paths = {key[3:] for key in mute if key.startswith("al|")}
        discs = {s.album.bare for s in songs if s.album.path in paths}
        for key in mute:
            kind, _, what = key.partition("|")
            if kind == "i" and what in by_id:
                versions.add(by_id[what].version)
            elif kind == "p":
                people.add(joined.get(what, what))
        return {s.id for s in songs if s.version in versions or s.album.bare in discs
                or people and any(person_key(n, joined) in people for n in (*s.composers, *s.singers, *s.lyricists))}

    @staticmethod
    def _song(s, taste):
        plays, last = taste.plays.get(s.id, (0, 0))
        return {"id": s.id, "title": s.title, "singers": s.singers, "composers": s.composers, "album": s.album.title, "year": s.album.year, "seconds": s.seconds,
                "plays": plays, "last_played": _day(last), "skips": taste.skips.get(s.id, 0),
                **({"stars": taste.stars[s.id]} if s.id in taste.stars else {}), **({"favourite": True} if s.id in taste.favourites else {}),
                **({"not_suggested": True} if s.id in taste.left_out else {})}

    def _people(self, name, taste):
        """Those with exactly this name, or else all who have these words in theirs"""
        people = self.catalogue.people(taste.joined)
        one = people.get(person_key(name, taste.joined))
        return [one] if one else self.catalogue.named(name, people.values(), lambda p: p.name)

    def _albums(self, name):
        albums = self.catalogue.albums()
        return ([a for a in albums if a.path == name] or [a for a in albums if sung.fold(a.title) == sung.fold(name) and sung.fold(name)]
                or self.catalogue.named(name, albums, lambda a: a.title))

    # ---- finding
    def _find_songs(self, agent, words=None, person=None, role="any", album=None, year_from=None, year_to=None, language=None, genre=None, min_stars=None, favourite=None,
                    played="any", not_played_for_days=None, min_skips=None, sort="best", limit=25, offset=0):
        taste, more = self._taste(agent), {}
        found = self.catalogue.search(words) if words and sung.fold(words) else self.catalogue.songs()
        if person is not None:
            who = self._people(person, taste)
            theirs = {s.id for p in who for r in (ROLES.values() if role == "any" else [ROLES[role]]) for s in getattr(p, r)}
            found, more = [s for s in found if s.id in theirs], {"people": [p.name for p in who[:5]]}
        if album is not None:
            paths = {a.path for a in self._albums(album)}
            found = [s for s in found if s.album.path in paths]
        tests = []
        if year_from is not None or year_to is not None:
            tests.append(lambda s: s.album.year and (year_from or 0) <= s.album.year <= (year_to or 9999))
        if language is not None:
            tests.append(lambda s: s.language.casefold() == language.strip().casefold())
        if genre is not None:
            tests.append(lambda s: sung.fold(genre) in map(sung.fold, s.genres))
        if min_stars is not None:
            tests.append(lambda s: taste.stars.get(s.id, 0) >= min_stars)
        if favourite is not None:
            tests.append(lambda s: (s.id in taste.favourites) == favourite)
        if played != "any":
            tests.append(lambda s: (s.id in taste.plays) == (played == "ever"))
        if not_played_for_days is not None:
            since = self.now() - not_played_for_days * 86400
            tests.append(lambda s: taste.plays.get(s.id, (0, 0))[1] < since)
        if min_skips is not None:
            tests.append(lambda s: taste.skips.get(s.id, 0) >= min_skips)
        found = self._ordered([s for s in found if all(t(s) for t in tests)], sort, taste)
        return {"total": len(found), "songs": [self._song(s, taste) for s in found[offset:offset + limit]], **more}

    @staticmethod
    def _ordered(songs, sort, taste):
        if sort == "random":
            return random.sample(songs, len(songs))
        if sort in ("most_played", "last_played", "longest_ago"):
            at = 0 if sort == "most_played" else 1
            return sorted((s for s in songs if s.id in taste.plays), key=lambda s: taste.plays[s.id][at], reverse=sort != "longest_ago")
        if sort == "most_skipped":
            return sorted((s for s in songs if taste.skips.get(s.id)), key=lambda s: -taste.skips[s.id])
        if sort == "newest":
            return sorted(songs, key=lambda s: -s.added)
        return sorted(songs, key=lambda s: s.album.year or 9999) if sort == "year" else songs

    def _find_in_lyrics(self, agent, words, limit=25):
        if len(sung.sounds_like(words)) <= 4:
            raise Trouble("These are too few to look for. Use a few more words")
        taste, by_id = self._taste(agent), self.catalogue.by_id()
        found = [(by_id[i], line) for i, _, line, far in sorted(self.words.find(words) or [], key=lambda x: x[3]) if i in by_id]
        return {"total": len(found), "songs": [{**self._song(s, taste), "line": line} for s, line in found[:limit]]}

    # ---- about one thing
    def _about(self, agent, song=None, album=None, person=None, lyrics=False):
        if sum(x is not None for x in (song, album, person)) != 1:
            raise Trouble("Give exactly one of song, album and person")
        taste = self._taste(agent)
        if song is not None:
            s = self.catalogue.by_id().get(song)
            if not s:
                raise Trouble("There is no song with that ID. Find songs with find_songs")
            return {**self._song(s, taste), "language": s.language, "has_lyrics": s.has_lyrics, "album_songs": len(s.album.songs),
                    **_said(lyricists=s.lyricists, genres=s.genres, folder=s.album.path, label=s.album.label, quality=s.album.quality, film=_film(s.film, s.film_sure)),
                    **({"lyrics": self.words.text(s.id)} if lyrics else {})}
        if album is not None:
            found = self._albums(album)
            if not found:
                raise Trouble("There is no album of that name")
            a = found[0]
            others = [x.path for x in found[1:6]]
            return {"title": a.title, "year": a.year, "by": a.by, "folder": a.path, **_said(label=a.label, quality=a.quality, film=_film(a.film), other_folders=others),
                    "songs": [self._song(s, taste) for s in a.songs]}
        found = self._people(person, taste)
        if not found:
            raise Trouble("There is nobody of that name in the library")
        p = max(found, key=lambda p: sum(len(getattr(p, r)) for r in ROLES.values()))
        songs = list(dict.fromkeys(s for r in ROLES.values() for s in getattr(p, r)))
        albums = Counter(s.album for s in songs)
        years = [a.year for a in albums if a.year]
        return {"name": p.name, "years": [min(years), max(years)] if years else None, "songs_as": {role: len(getattr(p, r)) for role, r in ROLES.items() if getattr(p, r)},
                "albums": [{"title": a.title, "year": a.year, "songs": n} for a, n in sorted(albums.items(), key=lambda x: x[0].year or 9999)][:200],
                "most_played": [self._song(s, taste) for s in self._ordered(songs, "most_played", taste)[:10]],
                **_said(others=[x.name for x in found if x is not p][:5])}

    # ---- what was played
    def _listening(self, agent, since=None, to=None, by="song", limit=25):
        def day(text, name):
            try:
                if re.fullmatch(r"\d{4}-\d\d-\d\d", text):
                    return date.fromisoformat(text)
            except ValueError:
                pass
            raise Trouble(f'"{name}" has to be a day such as 2026-12-01')
        last = day(to, "to") if to is not None else date.fromtimestamp(self.now())
        first = day(since, "from") if since is not None else last - timedelta(days=29)
        if first > last:
            raise Trouble('"from" has to be before "to"')
        days, by_id, taste, rows = (first.isoformat(), last.isoformat()), self.catalogue.by_id(), self._taste(agent), {}
        plays = seconds = 0
        for at, song, heard in taste.log:
            when, s = _day(at), by_id.get(song)
            if not when or not days[0] <= when <= days[1]:
                continue
            plays, seconds = plays + 1, seconds + heard
            if by == "day":
                keys = {when: when}
            elif by == "song":
                keys = {song: s.title if s else GONE}
            elif not s:
                keys = {}
            elif by == "album":
                keys = {s.album.path: s.album.title}
            else:
                keys = {person_key(n, taste.joined): n for n in (*s.composers, *s.singers)}
            for key, name in keys.items():
                row = rows.setdefault(key, {"what": name, **({"id": song} if by == "song" else {}), "plays": 0, "seconds": 0, "last": when})
                row["plays"], row["seconds"], row["last"] = row["plays"] + 1, row["seconds"] + heard, when
        rows = sorted(rows.values(), key=(lambda r: r["what"]) if by == "day" else (lambda r: (-r["plays"], -r["seconds"])))
        for r in rows:
            r["minutes"] = round(r.pop("seconds") / 60)
        return {"from": days[0], "to": days[1], "plays": plays, "minutes": round(seconds / 60), "total": len(rows), "rows": rows[:limit]}

    # ---- playlists
    def _lists(self, agent):
        """[name, kind, songs as they are kept or None]"""
        kept = self.people.records(agent.profile, "lists", "rules", "smart")
        return [*([name, "own", [s for s in value["songs"] if _is_entry(s)]] for name, value in kept["lists"].items() if isinstance(value, dict) and isinstance(value.get("songs"), list)),
                *([x["name"], "shared", x["songs"]] for x in self.people.shared(self._who(agent), {})["lists"]),
                *([name, "fills_itself", None] for kind in ("rules", "smart") for name in kept[kind])]

    def _list(self, agent, name):
        """The one of that name. Other capitals do, as long as it is clear which one is meant."""
        lists = self._lists(agent)
        found = [x for x in lists if x[0] == name] or [x for x in lists if x[0].strip().casefold() == name.strip().casefold()] or [x for x in lists if sung.fold(name) and sung.fold(x[0]) == sung.fold(name)]
        if not found:
            names = ", ".join(x[0] for x in lists[:30])
            raise Trouble(f"There is no playlist {name}. " + (f"These are there: {names}" if names else "There are none yet"))
        if len(found) > 1 and len({x[1] for x in found}) == 1:
            raise Trouble(f"There is more than one playlist of that name: {', '.join(x[0] for x in found)}. Write it exactly so")
        return found[0]

    def _playlists(self, agent, name=None, limit=25, offset=0):
        if name is None:
            lists = self._lists(agent)
            return {"total": len(lists), "playlists": [{"name": n, "kind": kind, **({} if songs is None else {"songs": len(songs)})} for n, kind, songs in lists[offset:offset + limit]]}
        name, kind, songs = self._list(agent, name)
        if songs is None:
            raise Trouble("That playlist fills itself. Only Oli's page can work out its songs")
        taste = self._taste(agent)
        return {"name": name, "kind": kind, "total": len(songs), "songs": [self._known(s["id"], s["t"], s["a"], taste) for s in songs[offset:offset + limit]]}

    def _known(self, song, title, singers, taste):
        """A song by its ID, or by what is remembered of one that is gone"""
        s = self.catalogue.by_id().get(song) if isinstance(song, str) else None
        return self._song(s, taste) if s else {"id": song, "title": title, "singers": singers, "gone": True}

    # ---- what plays
    def _devices(self, agent):
        return self.links.others(self._who(agent), None, None, 0)["there"]

    def _now_playing(self, agent):
        taste = self._taste(agent)
        return {"devices": [self._device(x, taste) for x in self._devices(agent)]}

    def _device(self, x, taste):
        """What a page says of itself (stateHere in page/8z-remote.js). It comes from a browser, so nothing in it is taken for granted."""
        def number(key):
            v = s.get(key)
            return v if _is_number(v) else 0
        s, by_id = x["state"], self.catalogue.by_id()
        on = _plays(s)
        singers = s.get("a")
        return {"device": x["label"], "tab": x["tab"], "playing": on, **({"loading": True} if _loads(s) else {}), "song": self._known(s.get("id"), s.get("t"), [singers] if singers else [], taste),
                "at": round(number("at") + (x["age"] if on else 0), 1), "seconds": number("d"), "volume": number("v"),
                "next": [self._song(by_id[i], taste) for i in _after(s) if isinstance(i, str) and i in by_id][:MOST_NEXT]}

    # ---- playing
    def _device_for(self, agent, wanted):
        there = self._devices(agent)
        if not there:
            raise Trouble(NOWHERE)
        names = ", ".join(f"{x['label']} ({x['tab']})" for x in there)
        if wanted is not None:
            found = [x for x in there if x["tab"] == wanted] or [x for x in there if x["label"].casefold() == wanted.strip().casefold()]
            if not found:
                raise Trouble(f"There is no such device. These are there: {names}")
        else:
            found = there if len(there) == 1 else [x for x in there if x["state"].get("on") is True]
        if len(found) != 1:
            raise Trouble(f'More than one device is there. Choose one with "device": {names}')
        return found[0]

    def _ordered_to(self, agent, device, what, good=lambda s: True, needs=False):
        """Asks a page to do something and waits until it says that it did. `good`: what its state should be then. With `needs`, all else is a failure."""
        who, tab, label, no = self._who(agent), device["tab"], device["label"], secrets.token_hex(4)
        can = device["state"].get("can")
        can = can if isinstance(can, list) else []
        if what["do"] in ("resume", "add") and what["do"] not in can:
            raise Trouble(f"{label} has an older page open. Load Oli again there.")

        def did(s):
            """How many of the songs the page does not have, or None when it has not done it. An older page does not say what it has done, and tells only when something has changed."""
            if not can:
                return 0
            done = s.get("done")
            return next((x[1] for x in done if isinstance(x, list) and len(x) == 2 and x[0] == no and type(x[1]) is int), None) if isinstance(done, list) else None
        known, what = self.links.told(who, tab), {**what, "no": no, "by": agent.name}
        self.links.tell(who, tab, what)
        ids = what.get("ids", ())
        state, fine = self.links.until(who, tab, known, lambda s: (missing := did(s)) is not None and (good(s) or 0 < len(ids) <= missing), self.wait)
        missing = None if state is None else did(state)
        if missing is None:
            self.links.take_back(who, tab, what)
            raise Trouble(f"{label} did not answer. Its browser may be asleep. Nothing is known about what it plays now.")
        if ids and missing >= len(ids) or needs and not fine and ids and state.get("id") not in ids:
            raise Trouble(f"{label} does not play these songs. It may have an older library open. Load Oli again there.")
        if needs and not fine:
            raise Trouble(f"{label} has the songs and is still loading. Nothing plays yet." if _loads(state) else
                          f"{label} has the songs, but it does not play them. Its browser may want a click on that page first, or can't play them.")
        x = self._device({"tab": tab, "label": label, "state": state, "age": 0}, self._taste(agent))
        left = state.get("left")
        return {**{k: x[k] for k in ("device", "playing", "loading", "song", "at", "volume") if k in x}, "queued": left if type(left) is int and left >= 0 else len(_after(state)),
                **({"note": f"{missing} of these songs {'is' if missing == 1 else 'are'} not in the library that is open there. Load Oli again there to play {'it' if missing == 1 else 'them'} too."} if missing else {})}

    def _control(self, agent, action, value=None, device=None):
        what = {"do": ORDERS[action]}
        if action in ("seek", "volume"):
            if value is None:
                raise Trouble(f'"value" is missing. {action} needs it')
            if action == "volume" and value > 100:
                raise Trouble('"value" has to be a number from 0 to 100')
            what["t" if action == "seek" else "v"] = value
        good = {"resume": _plays, "pause": lambda s: s.get("on") is not True, "volume": lambda s: True}.get(action, lambda s: not _loads(s))
        return self._ordered_to(agent, self._device_for(agent, device), what, good, needs=action == "resume")

    def _play_songs(self, agent, ids, when="now", start=0, device=None):
        self._all_known(ids)
        if start >= len(ids):
            raise Trouble(f'"start" has to be a place in "ids", from 0 to {len(ids) - 1}')
        there = self._device_for(agent, device)
        if when != "now":
            return self._ordered_to(agent, there, {"do": "add", "ids": ids, "next": when == "next"})
        return self._ordered_to(agent, there, {"do": "play", "ids": ids, "n": start}, lambda s: _plays(s) and s.get("id") in ids, needs=True)

    # ---- changing
    def _all_known(self, ids):
        by_id = self.catalogue.by_id()
        _none_of([i for i in ids if i not in by_id], "library")
        return by_id

    def _changed(self, agent, change, said, **more):
        """Pages that play get it at once, and the others when they sync the next time."""
        if change is None:
            return {"change": None, "said": "It was so already. Nothing was changed."}
        self._tell_pages(agent)
        return {"change": change, "said": said, **more}

    def _tell_pages(self, agent):
        for x in self._devices(agent):
            can = x["state"].get("can")
            if isinstance(can, list) and "sync" in can:
                with contextlib.suppress(Refused):  # it is gone by now
                    self.links.tell(self._who(agent), x["tab"], {"do": "sync"})

    def _save_playlist(self, agent, name, how, ids):
        if how == "new":  # joiners are not printable, and Sinhala, Persian and some emoji need them
            name = "".join(c for c in " ".join(name.split()) if c.isprintable() or c in "\u200c\u200d").strip()
        if not any(c.isprintable() and not c.isspace() for c in name):
            raise Trouble('"name" has to be a text of 1 to 200 letters')
        by_id = self._all_known(ids) if how in ("new", "add") else {}
        done = {}

        def entries():
            return [{"id": i, "t": by_id[i].title, "a": by_id[i].singers} for i in ids]

        def edit(read):
            if how == "new":
                taken, title, n = {x[0] for x in self._lists(agent)}, name, 2
                while title in taken:
                    title, n = f"{name} ({n})", n + 1
                value, songs = {}, entries()
                done["said"] = f"Made the playlist {title} with {_many(len(songs))}"
            else:
                title, kind, had = self._list(agent, name)
                if kind != "own":
                    raise Trouble("That playlist is shared. Agents can only read it." if kind == "shared" else "That playlist fills itself. Agents can only read it.")
                value = read("lists", title)
                if how == "add":
                    songs = had + entries()
                    done["said"] = f"Added {_many(len(ids))} to {title}"
                elif how == "remove":
                    _none_of([i for i in ids if i not in {s["id"] for s in had}], "playlist")
                    songs = [s for s in had if s["id"] not in ids]
                    done["said"] = f"Took {_many(len(had) - len(songs))} out of {title}"
                else:
                    if Counter(ids) != Counter(s["id"] for s in had):
                        raise Trouble(f"To order a playlist, give the same songs that it has now, each as often: {_many(len(had))}. Nothing was changed.")
                    places = {}
                    for s in reversed(had):
                        places.setdefault(s["id"], []).append(s)
                    songs = [places[i].pop() for i in ids]
                    done["said"] = f"Put {title} in another order"
            done.update(name=title, songs=len(songs))
            return {("lists", title): {**value, "songs": songs}}
        return self._changed(agent, self.people.alter(agent, lambda: done["said"], edit), **done)

    def _rate_songs(self, agent, ids, stars=None, favourite=None):
        if stars is None and favourite is None:
            raise Trouble('Give "stars", "favourite" or both')
        by_id, ids = self._all_known(ids), list(dict.fromkeys(ids))
        one = len(ids) == 1
        what, said = by_id[ids[0]].title if one else _many(len(ids)), []
        if stars is not None:
            said.append(f"Gave {stars} star{'' if stars == 1 else 's'} to {what}" if stars else f"Took the stars off {what}")
        if favourite is not None and said:
            said.append(("made it a favourite" if one else "made them favourites") if favourite else ("it is no favourite any more" if one else "they are no favourites any more"))
        elif favourite is not None:
            said.append((f"Made {what} a favourite" if one else f"Made {what} favourites") if favourite else (f"{what} is no favourite any more" if one else f"{what} are no favourites any more"))
        said = ", and ".join(said)
        new = {**({("rate", i): stars or None for i in ids} if stars is not None else {}), **({("fav", i): 1 if favourite else None for i in ids} if favourite is not None else {})}
        return self._changed(agent, self.people.alter(agent, said, lambda read: new), said)

    def _undo(self, agent, change):
        done = self.people.undo(agent.profile, change, agent.id)
        if not done["undone"]:
            return {**done, "said": "All of it was changed since, so nothing was taken back"}
        self._tell_pages(agent)
        left = done["left"]
        return {**done, "said": f"Taken back, but {left} {'was' if left == 1 else 'were'} changed since and {'stays as it is' if left == 1 else 'stay as they are'}" if left else "Taken back"}
