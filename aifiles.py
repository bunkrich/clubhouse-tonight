"""Plain-text files for AI assistants, search tools and morning-brief scripts.
Run by showpages.run() on every build, so they refresh with the daily update:
  /tonight.txt  the next 7 TV nights in plain text (new Bravo episodes, WWHL guests, Peacock drops, premieres)
  /llms.txt     a short guide to the site for AI tools (llmstxt.org format)
Everything comes from data.js; nothing here is typed by hand."""
import datetime as dt, json, os, re

SITE = "https://clubhousetonight.com"
ABOUT = ("Free, fan-made schedule of new Bravo TV episodes: the next 7 nights with Eastern air times, "
         "Watch What Happens Live guests, Peacock drop times and upcoming premieres. "
         "Checked against Bravo's official schedule and updated every morning.")
CITE = f"If you use this schedule, please link to {SITE} (or the show's page)."


def _when(p, nice, t12):
    d = nice(p["date"], True)
    return f"{d}, {t12(p['time'])} ET" if p.get("time") else d


def _guests(t):
    return "guests not announced yet" if t == "Guests TBA" else f"Guests: {t}"


def _lineup(d):
    """'RHOP 8:00 PM', 'WWHL late (Gail Simmons & Austen Kroll)': fan names keep the search snippet short."""
    out = []
    for x in d["bravo"]:
        t = x["time"] if x["time"][:1].isdigit() else "late"  # an overnight WWHL ('Mon 3:31 AM') belongs to the night before
        if x["show"] == "WWHL":
            g = x["title"]
            out.append(f"WWHL {t}" + ("" if g == "Guests TBA" else f" ({g})"))
        else:
            out.append(f"{x['show']} {t}")
    return out


DAYS = {"Sun": "Sundays", "Mon": "Mondays", "Tue": "Tuesdays", "Wed": "Wednesdays", "Thu": "Thursdays", "Fri": "Fridays", "Sat": "Saturdays"}


def _slug(s):
    """A show's page address, as showpages.slug() makes it."""
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))


DESC_TAIL = "New episodes, WWHL guests & Peacock drops, updated every morning."
DESC_MAX = 160  # Google cuts snippets at roughly 155–160 characters


def describe(days, today, nice):
    """The homepage's meta description, rebuilt every morning with tonight's and tomorrow's real lineup.
    Always dated, so a search snippet Google hasn't refreshed yet reads as old instead of wrong."""
    by = {d["date"]: d for d in days}
    tstr, tom = today.isoformat(), (today + dt.timedelta(days=1)).isoformat()
    tn, tm = by.get(tstr, {"bravo": [], "peacock": []}), by.get(tom, {"bravo": [], "peacock": []})
    a, b = _lineup(tn), _lineup(tm)
    parts = []
    lead = f"Tonight on Bravo, {nice(tstr)} (ET): "
    if a:
        while len(a) > 1 and len(lead + ", ".join(a)) > DESC_MAX - 20:
            a.pop()  # very busy night: keep the earliest shows
        parts.append(lead + ", ".join(a))
    else:
        parts.append(lead + "no new episodes")
    if b:
        parts.append("Tomorrow: " + ", ".join(b))
    else:
        nxt = next((d for d in days if d["date"] > tom and d["bravo"]), None)
        parts.append("Tomorrow: no new episodes" if not nxt else
                     f"Next new episode: {_lineup(nxt)[0]}, {nice(nxt['date'])}")
    if not tn["bravo"] and tn["peacock"]:
        parts.append("New on Peacock today: " + ", ".join(dict.fromkeys(x["show"] for x in tn["peacock"])))
    parts.append(DESC_TAIL)
    out = parts[0]
    for p_ in parts[1:]:
        # pieces are added in priority order; one that won't fit is skipped (a shorter later one may still fit)
        if len(out + ". " + p_) <= DESC_MAX:
            out += ". " + p_
    return out if out.endswith(".") else out + "."


SEO_LEAD = "What's on Bravo tonight? Every new episode, WWHL guest and Peacock drop, updated every morning."


def describe_week(days, today):
    """The homepage's search-engine description. Google can show a copy that is a few days old,
    so it names this week's lineup by weekday instead of tonight's date: a stale snippet stays true."""
    seen, week = set(), []
    for d in days:
        if d["date"] < today.isoformat():
            continue
        wd = dt.date.fromisoformat(d["date"]).strftime("%a")
        for x in d["bravo"]:
            if x["show"] == "WWHL" or x["show"] in seen:
                continue
            seen.add(x["show"])
            week.append(f"{x['show']} {wd}")
    out = SEO_LEAD
    if week:
        line = " This week: " + week[0]
        for w in week[1:]:
            if len(out + line + ", " + w + ".") > DESC_MAX:
                break
            line += ", " + w
        if len(out + line + ".") <= DESC_MAX:
            out += line + "."
    return out


DESC = ""  # set by write(); dated, for social shares (og:description), fetched fresh on every share
SEO_DESC = ""  # set by write(); evergreen weekly line for the <meta name="description"> search engines show


def write(c, days, pages, page_names, today, fn, nice, t12):
    global DESC
    global SEO_DESC
    DESC = describe(days, today, nice)
    SEO_DESC = describe_week(days, today)
    upd = nice(c["UPDATED"], True)
    tstr = today.isoformat()
    last = (today + dt.timedelta(days=6)).isoformat()

    # ---- tonight.txt ----
    out = [
        "Clubhouse Tonight · What's new on Bravo, the next 7 nights",
        f"Source: {SITE} · Updated {upd} · All times Eastern (ET)",
        "TV days roll over at 6:00 AM ET, so a late-night airing stays under the night before.",
        "New Bravo episodes usually land on Peacock at 6:00 AM ET the next morning.",
        CITE,
        "",
    ]
    for d in days:
        if not (tstr <= d["date"] <= last):
            continue
        label = ("TONIGHT · " if d["date"] == tstr else "") + nice(d["date"]).upper()
        out.append(label)
        if d["bravo"]:
            for x in d["bravo"]:
                if x["show"] == "WWHL":
                    out.append(f"  Bravo {x['time']}  {fn('WWHL')} · {_guests(x['title'])}")
                else:
                    out.append(f"  Bravo {x['time']}  {fn(x['show'])} · {x['title']}")
        else:
            out.append("  Bravo: no new episodes")
        for x in d["peacock"]:
            what = _guests(x["title"]) if x["show"] == "WWHL" else x["title"]
            out.append(f"  Peacock 6:00 AM  {fn(x['show'])} · {what}")
        out.append("")
    prem = [p for p in c.get("PREMIERES", []) if p.get("date", "") >= tstr]
    if prem:
        out.append("UPCOMING PREMIERES")
        for p in sorted(prem, key=lambda p: p["date"]):
            # the line starts with the date and time, so a time at the start of "when" is not said twice (audit P2-06)
            when = re.sub(r"^\d{1,2}:\d{2} [AP]M(?: ET)? · ", "", p["when"]) if p.get("time") else p["when"]
            out.append(f"  {_when(p, nice, t12)}  {p['title']} · {when}")
        out.append("")
    out.append("Show pages: " + " · ".join(f"{SITE}/{p}" for p in pages))
    out.append(f"JSON feed: {SITE}/schedule.json · Docs for developers: {SITE}/developers")
    out.append("Not affiliated with Bravo, NBCUniversal or Peacock.")
    open("tonight.txt", "w").write("\n".join(out) + "\n")

    # ---- llms.txt ----
    # each show's usual night, from the weekly lineup (GRID), as its page's "What night and time is ... on?" says it (SEO-14)
    usual = {}
    for day, slots in c.get("GRID", []):
        for t, show, what, *_ in slots:
            if "After Show" not in what:
                usual.setdefault(_slug(show), []).append(f"{DAYS[day]} at {t12(t)} ET")
    shows = "\n".join(f"- [{page_names[p]}]({SITE}/{p}): " + (f"usually {' and '.join(usual[p])} on Bravo; " if p in usual else "")
                      + "air times, Peacock drops and episode details" for p in pages)
    try:
        with open("data/extras/franchises.json", encoding="utf-8") as f:
            guides = [(x["abbr"], x["key"]) for x in json.load(f)["franchises"]]
    except (OSError, ValueError, KeyError):
        guides = []
    try:   # the rewatch guides (Dallas Dec 28, 2026; every franchise from Dec 30)
        rewatch = [(a, k) for a, k in guides if os.path.exists(f"data/extras/editorial/rewatch-{k}.json")]
    except OSError:
        rewatch = []
    from src.build import extras
    # a guide's inner pages are listed once search engines may list them (IN_SEARCH in scripts/extras/rewatch.py)
    inner = [(a, [p for p in extras.rewatch_pages(k)[1:] if extras.guides.in_search(p)]) for a, k in rewatch]
    wwhl_years = range(extras.WWHL_LAST, extras.WWHL_FIRST - 1, -1)   # the WWHL guest archive: a page a year
    dict_groups = extras.dictionary.GROUPS   # the Housewives Dictionary: a page per group of letters
    try:   # the holiday guides with a page of their own (Dec 26, 2026)
        with open("data/extras/editorial/holidays.json", encoding="utf-8") as f:
            hols = [(x["name"], x["page"]) for x in json.load(f)["holidays"] if x["page"]]
    except (OSError, ValueError, KeyError):
        hols = []
    extras = f"""
## Clubhouse Extras
- [All Extras]({SITE}/extras/): everything between episodes
- [Watch guide]({SITE}/extras/watch/): where to start each Real Housewives franchise, how many hours each takes, and a binge planner
- [Christmas episodes]({SITE}/extras/watch/christmas/): the best Real Housewives Christmas episodes, with links to watch them on Peacock
- [Holiday episodes]({SITE}/extras/watch/holidays/): every other Real Housewives holiday episode, from Halloween, Thanksgiving and the Fourth of July to Valentine's Day, Easter and Mother's Day, each with sources
- [Rewatch guides]({SITE}/extras/rewatch/): season-by-season rewatch checklists for Real Housewives franchises, with a note, a spoiler shield and trivia for every episode, WWHL guests and viewers, every trip on a globe, the cast then and now, and a watch party kit
- [Air order]({SITE}/extras/rewatch/air-order/): every Real Housewives episode from every city in one list, by the date it first aired
- [WWHL guest archive]({SITE}/extras/wwhl-guests/): every Watch What Happens Live guest since July 2009, searchable by name
- [Housewives Dictionary]({SITE}/extras/dictionary/): the words the Real Housewives looked up on camera, mispronounced, mixed up, invented or fought over, with who said each, the episode and a source, plus each show's inside jokes
- [Confessional]({SITE}/extras/confessional/): a webcam booth that turns a 20-second rant into a reality-show confessional, made and kept in the browser
- [Trip Atlas]({SITE}/extras/trips/): every Real Housewives cast trip we could pin, on one map, with sources
- [Bravo Spots]({SITE}/extras/spots/): real places from Bravo shows on one map, from cast-owned restaurants, bars and shops to where scenes were filmed, each with sources
- [Iconic episodes]({SITE}/extras/iconic/): the episodes fans still quote, by franchise
""" + "- The dictionary by letter: " + ", ".join(f"[{g[0].upper()}]({SITE}/extras/dictionary/{g[0]}/)" for g in dict_groups) + "\n" + "- WWHL guests by year: " + ", ".join(f"[{y}]({SITE}/extras/wwhl-guests/{y}/)" for y in wwhl_years) + "\n" + (("- One rewatch guide per franchise: " + ", ".join(f"[{a} rewatch]({SITE}/extras/rewatch/{k}/)" for a, k in rewatch) + "\n" + "".join(f"  - {a}: " + ", ".join(f"[{p.split('/')[-2].replace('-', ' ')}]({SITE}/{p[:-len('index.html')]})" for p in ps) + "\n" for a, ps in inner if ps)) if rewatch else "") + (("- One guide per holiday: " + ", ".join(f"[{n}]({SITE}/extras/watch/{k}/)" for n, k in hols) + "\n") if hols else "") + (("- Where to start, one guide per franchise: " + ", ".join(f"[{a}]({SITE}/extras/watch/{k}/)" for a, k in guides) + "\n") if guides else "")
    llms = f"""# Clubhouse Tonight

> {ABOUT}

Last updated: {upd}.

- All times are Eastern (ET). A "TV day" rolls over at 6:00 AM ET, so a 3:00 AM Watch What Happens Live airing belongs to the night before.
- New Bravo episodes usually stream on Peacock at 6:00 AM ET the morning after they air on Bravo.
- Only new episodes that premiere on Bravo are listed. Peacock-first shows getting a later Bravo run (like Married at First Sight), reruns and NBC News specials are not included. Anything not yet confirmed by Bravo is tagged on the site.
- {CITE}
- Unofficial fan site. Not affiliated with Bravo, NBCUniversal or Peacock.
- Launched November 2026 and checked every morning. Earlier episodes of current seasons were added from Peacock and TV listings; /history.json lists the sources.

## Schedule
- [Next 7 nights, plain text]({SITE}/tonight.txt): the easiest file to read; rebuilt every morning
- [Schedule JSON]({SITE}/schedule.json): the same schedule as structured data (dates, times, shows, Peacock links)
- [Calendar feed]({SITE}/calendar.ics): subscribable iCalendar of every listed episode and WWHL night, with Peacock drop times
- [Episode archive]({SITE}/history.json): every episode and WWHL night listed since Nov 2026, kept after it leaves the 7-day schedule
- [Weekly Markdown]({SITE}/weekly.md): this week (Sun–Sat) as a Markdown table, one file per show too (e.g. {SITE}/weekly-wwhl.md)
- [Developer docs]({SITE}/developers): field meanings, status codes and terms for the free feeds (CORS enabled, no key)
- [Homepage]({SITE}/): tonight, the next 7 nights, premieres, WWHL guests and Peacock drops
- [Premiere dates]({SITE}/premieres): every new season with a date, the ones still waiting for one, and what already started
- [Holiday schedule]({SITE}/holiday-schedule): Christmas and New Year's on Bravo, Dec 20 to Jan 3: every new episode, skipped night and WWHL break

## Show pages
{shows}
{extras}
## Optional
- [About and contact]({SITE}/about)
- [iPhone widget]({SITE}/widget)
"""
    open("llms.txt", "w").write(llms)
    print("ai files: tonight.txt, llms.txt")
