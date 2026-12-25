"""Made-up libraries with a history, for the tests of Home and of the year."""
import json
from datetime import datetime, timedelta

import pytest

from browser import made_up

NOW = datetime(2026, 12, 24, 6)


def ago(days, hours=0):
    return int((NOW - timedelta(days=days, hours=hours)).timestamp())


def album(title, year="2000", songs=4, by="Deva", folder=None):
    folder = folder or f"Tamil/{title}"
    return {"p": folder, "t": title, "y": year, "by": [by],
            "s": [{"i": f"{folder}#{n}", "f": f"{n}.flac", "t": f"{title} {n}", "a": ["Singer"], "c": [by], "n": n, "d": 200} for n in range(1, songs + 1)]}


def ids(title, *numbers):
    return [f"Tamil/{title}#{n}" for n in numbers]


@pytest.fixture
def at_home(open_page, tmp_path):
    """at_home(albums, heard={}, films=[(album or albums, date[, 1 if unsure])], fav, rate, lost) opens the page on 24 December 2026, with home=True on Home."""
    def start(albums, heard=None, films=(), fav=(), rate=None, now=NOW, lost=None, home=False, width=1400):
        html = made_up(tmp_path / f"lib{len(list(tmp_path.iterdir()))}", albums)
        info = {"heard": heard or {}, "lost": lost or {}, "films": {}, "songs": {}}
        for n, (title, date, *unsure) in enumerate(films):
            names = [title] if isinstance(title, str) else title  # or several, each a title or a folder
            info["films"][str(n)] = {"t": names[0], "y": int(date[:4]), "r": date}
            for a in albums:
                if a["t"] in names or a["p"] in names:
                    info["songs"].update({s["i"]: [str(n), *unsure] for s in a["s"]})
        (html.parent / "_Player/info.js").write_text("window.INFO=" + json.dumps(info), "utf-8")
        page = open_page(html, home=home, width=width)
        page.blank = html.with_name("blank.html")  # shares what the browser saved
        page.blank.write_text("<!doctype html>", "utf-8")
        page.js(f"HD.store.change('fav',()=>{json.dumps(list(fav))});HD.store.change('rate',()=>({json.dumps(rate or {})}));1")
        page.js("HD.store.change('settings', o => ({...o, fresh: true}), {});1")  # a new browser, and not one that was emptied
        clock(page, now)
        page.js("HD.refresh('home');1")
        return page
    return start


def clock(page, now):
    page.js(f"HD.now=()=>new Date({now.year},{now.month - 1},{now.day},{now.hour},{now.minute});1")


def pretend(page):
    """The made-up songs have no files: let them seem to play. "said" collects the messages."""
    page.js("for(const a of HD.players){a.play=()=>Promise.resolve();a.onerror=null}window.said=[];const say=HD.say;HD.say=(...x)=>{said.push(x[0]);say(...x)};1")
    return page
