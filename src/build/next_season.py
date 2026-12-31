"""Where a show's next season stands, and our guess at when it starts: the "Where It Stands" section of a show's page.

The facts are in data/next-season.json (its "about" says how to fill it in). This file reads and checks them, and works out
the guess from the show's own past. showpages.py asks for one section per page; src/build/shows.js draws it.

A guess is only ever a guess. It is labelled on the page, it never reaches the schedule or a feed, and it is not made when
a date is out, when the press has named a month (RADAR in data.js), when the show has ended or is reported to be running late, or when
fewer than three seasons have started. The two never sit side by side, so the site cannot disagree with itself."""
import datetime as dt
import json
import re

FILE = "data/next-season.json"
STEPS = ["renewed", "filming", "filmed", "trailer", "date"]   # in the order they happen; "date" is PREMIERES' alone
LABELS = ["Renewed", "Filming", "Filmed", "Trailer", "Date"]
GAPS = 3   # how many of the latest gaps between premieres the guess is made from
WORDS = ["zero", "one", "two", "three", "four"]
KEYS = {"season", "step", "reported", "text", "st", "src", "checked", "late"}
NEWS = ("reported", "text", "st", "src")


def D(s):
    return dt.date.fromisoformat(s)


def _date(s):
    try:
        return bool(re.fullmatch(r"\d{4}-\d\d-\d\d", s or "")) and bool(D(s))
    except (TypeError, ValueError):
        return False


def problems(data, shows, today):
    """Everything wrong with the file, in words. An empty list means it is good."""
    out = []
    for show, e in data.get("shows", {}).items():
        at = f'{FILE}: "{show}"'
        if show not in shows:
            out.append(f"{at} is not a show in data.js (SHOWS)")
        if set(e) - KEYS:
            out.append(f"{at} has a field it shouldn't: {', '.join(sorted(set(e) - KEYS))}")
        if type(e.get("season")) is not int or e["season"] < 1:
            out.append(f"{at}: season must be a number")
        step = e.get("step")
        if step is not None and step not in STEPS[:-1] + ["ended"]:
            out.append(f'{at}: step must be one of {", ".join(STEPS[:-1])}, ended or null (a premiere date goes in PREMIERES in data.js)')
        if not _date(e.get("checked")) or D(e["checked"]) > today + dt.timedelta(days=1):   # a run before 6 AM ET is still in the TV day before
            out.append(f"{at}: checked must be the day it was last looked up (YYYY-MM-DD), not later than today")
        if e.get("late", False) not in (True, False):
            out.append(f"{at}: late must be true or false")
        have = [k for k in NEWS if e.get(k)]
        if have and len(have) < len(NEWS) or step and not have:
            out.append(f"{at}: reported, text, st and src go together, and a step needs all four")
        elif have:
            if e["st"] not in ("ok", "rep", "chk"):
                out.append(f"{at}: st must be ok, rep or chk")
            if not re.fullmatch(r"https?://[^\s\"'<>]+", e["src"]) or re.match(r"https?://([^/]*\.)?bravotv\.com(/|$)", e["src"]):
                out.append(f"{at}: src must be a web address, and never one on bravotv.com")
            if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", e["reported"]) or e["reported"] > today.isoformat()[:7]:
                out.append(f"{at}: reported must be a month that has begun (YYYY-MM)")
    for show, seasons in data.get("premieres", {}).items():
        if not all(n.isdigit() and _date(d) for n, d in seasons.items()):
            out.append(f'{FILE}: premieres of "{show}" must be season number: YYYY-MM-DD')
    return out


def load(shows, today):
    """The file, checked. A mistake in it stops the build, so a page never shows a half-filled status."""
    try:
        with open(FILE, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:   # a build without it: pages carry no such section
        return None
    bad = problems(data, shows, today)
    if bad:
        raise SystemExit("build stopped: the next-season file has mistakes:\n- " + "\n- ".join(bad))
    return data


def premieres(data, show, season, today, extras, episodes):
    """[(season, date)] of the seasons before `season`, oldest first: the file's own list, then the Extras data (the
    Housewives), then the first episode in history.json, which is what this site saw on Bravo itself."""
    got = {int(n): d for n, d in data.get("premieres", {}).get(show, {}).items()}
    got.update({x["season"]: x["premiere"] for x in extras})
    for r in episodes:
        m = re.match(r"S(\d+) E1(?!\d)", r[3]) if r[2] == show else None
        if m:
            got[int(m.group(1))] = r[0]
    return sorted((n, d) for n, d in got.items() if n < season and D(d) <= today)


def between(lo, hi):
    """'September 2027', 'September to October 2027' or 'December 2027 to February 2028'."""
    if (lo.year, lo.month) == (hi.year, hi.month):
        return f"{hi:%B %Y}"
    return f"{lo:%B}{'' if lo.year == hi.year else f' {lo.year}'} to {hi:%B %Y}"


def guess(starts, season, today):
    """{"when", "why"}: the last premiere plus the shortest and the longest of the last three gaps between premieres.
    None when there are fewer than two gaps, when a season is missing from the run, or when that window has gone by."""
    run = starts[-(GAPS + 1):]
    if len(run) < 3 or [n for n, _ in run] != list(range(season - len(run), season)):
        return None
    days = [(D(b[1]) - D(a[1])).days for a, b in zip(run, run[1:])]
    last = D(run[-1][1])
    lo, hi = last + dt.timedelta(days=min(days)), last + dt.timedelta(days=max(days))
    if hi < today:
        return None
    months = sorted({round(n / 30.44) for n in (min(days), max(days))})
    apart = f"{months[0]} to {months[-1]}" if len(months) > 1 else f"about {months[0]}"
    return {"when": between(max(lo, today), hi), "why": f"Its last {WORDS[len(run)]} seasons started {apart} months apart."}


def section(data, show, season, today, starts, dated=False, timing=None):
    """What the page says, or None when there is nothing to say. dated: PREMIERES has the season. timing: its RADAR row."""
    if not data:
        return None
    e = data.get("shows", {}).get(show) or {}
    if e.get("season") != season:   # last season's entry says nothing about this one
        e = {}
    step = e.get("step")
    g = None if dated or timing or step == "ended" or e.get("late") else guess(starts, season, today)
    if not (e or g or dated):
        return None
    at = len(STEPS) if dated else STEPS.index(step) + 1 if step in STEPS else 0
    out = {"t": "next", "id": "stands", "h2": f"Season {season}: Where It Stands", "season": season, "ended": step == "ended", "timed": bool(dated or timing),
           "steps": [[name, i < at] for i, name in enumerate(LABELS)]}
    if e.get("text"):
        out["news"] = {"date": f"{D(e['reported'] + '-01'):%b %Y}", "text": e["text"], "st": e["st"], "src": e["src"]}
    elif not dated and not timing:   # with a RADAR row the page says what is known in its own section
        out["none"] = f"No word on Season {season} yet" + ("." if g or len(starts) > 2 else ", and too few seasons so far to make a guess.")
    if g:
        out["guess"] = g
    if e and not dated:
        out["checked"] = e["checked"]
    return out


def answer(sec, label):
    """The Quick Answer for a season nobody has dated: (question, answer), or None."""
    if not sec or sec["ended"] or sec["timed"]:
        return None
    n, g = sec["season"], sec.get("guess")
    return (f"When does {label} Season {n} premiere?",
            "Bravo hasn't announced a date." + (f" Our guess is {g['when']}. {g['why']} That is a pattern, not a date from Bravo." if g else
                                                " This page changes when one is out."))
