"""What the Extras pages say (PLAN 8, Phases 4A and 4B): the hub, the Iconic page, the Christmas guide, the RHOBH
Season 1 episode guide, Trip Atlas, the Watch guide and one guide per franchise. v2 builds every Extras page.

This module works out every fact, from data/extras/ through scripts/extras/bundle.py and plan.py (main's rules,
unchanged: which flags are public, when a Peacock button may show, how a trip's status reads, the planner's math),
and hands one model per page to src/build/extras.js, which draws them. It writes nothing itself.

    pages(build, today)   {"extras/index.html": "<html>...", ...} for every Extras page
    PAGES                 those files, for whoever needs the list (extras/make.py, the checks, the tests): the five
                          from Phase 4A, the Watch guide, then one page per franchise in data/extras/franchises.json
    ASSETS                the files in /assets/ only Extras pages load

Who calls it: extras/make.py, which build.py runs on every build and which still works on its own
(python3 extras/make.py, --check in CI).
"""
import datetime
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
import bundle  # noqa: E402  (main's: joins data/extras/ into what each page shows)
import rewatch as guides  # noqa: E402  (the rewatch guides' data, with every episode that has aired since they were written)
import plan  # noqa: E402  (main's: the planner's math, and the order the franchises are watched in)
import dictionary  # noqa: E402  (the Housewives Dictionary's words, in order, and the page each is on)
import wwhl_guests  # noqa: E402  (one name per guest, for the WWHL guest archive)

WATCH = "extras/watch/index.html"


def franchise_keys():
    """Every franchise with a guide of its own, in the data's order (data/extras/franchises.json, which main owns)."""
    with open(os.path.join(ROOT, "data", "extras", "franchises.json"), encoding="utf-8") as f:
        return [x["key"] for x in json.load(f)["franchises"]]


FRANCHISE = lambda key: f"extras/watch/{key}/index.html"
SPOTS = "extras/spots/index.html"
CONFESSIONAL = "extras/confessional/index.html"   # the webcam booth (Dec 27, 2026): no data, the page and its script only
HOLIDAYS = "extras/watch/holidays/index.html"   # every holiday but Christmas (Dec 26, 2026), from data/extras/editorial/holidays.json
# The rewatch guides (Dallas Dec 28, 2026; every franchise from Dec 30): one per data/extras/editorial/rewatch-<key>.json,
# in data/extras/franchises.json's order. Each is a hub (progress, Up next, the seasons, the charts and the globe), one
# page per season with its episodes, the cast, the watch party and, when the data has one, the tour. /extras/rewatch/
# lists every guide. extras/data/rewatch-<key>.json carries what only the hub's script draws; extras/data/rewatch-<key>-s<N>.json
# what a season page's script adds to its episodes (links, viewers, WWHL nights, facts, the hook and the trivia).
REWATCH_INDEX = "extras/rewatch/index.html"


rewatch_keys, rewatch_doc, rewatch_pages = guides.keys, guides.load, guides.pages   # scripts/extras/rewatch.py


def rewatch_data_files(key, doc=None):
    doc = doc or rewatch_doc(key)
    return [f"extras/data/rewatch-{key}.json"] + [f"extras/data/rewatch-{key}-s{s['season']}.json" for s in doc["seasons"]]


REWATCH_PAGES = [REWATCH_INDEX] + [p for k in rewatch_keys() for p in rewatch_pages(k)] + guides.order_pages()   # the last ones: every city in one list, by air date (Dec 30, 2026)
ORDER_DATA = "extras/data/rewatch-order.json"
ROBOTS_AT = '<meta name="color-scheme"'   # the robots tag goes right before this one, as src/build/pages.js puts it


# The WWHL guest archive (Dec 30, 2026): a search over every guest, then one page per year. The past nights are in
# data/extras/editorial/wwhl-guests.json, and every night since the site began comes from history.json, so the daily build
# keeps it going. WWHL_LAST is the newest year with a page of its own. Raise it each December, here and in
# src/checks/output.py; until then a later year's nights are on the search page and in the search.
WWHL = "extras/wwhl-guests/index.html"
WWHL_FIRST, WWHL_LAST = 2009, 2027
WWHL_YEAR = lambda y: f"extras/wwhl-guests/{y}/index.html"
WWHL_PAGES = [WWHL] + [WWHL_YEAR(y) for y in range(WWHL_LAST, WWHL_FIRST - 1, -1)]
WWHL_DATA = "extras/data/wwhl-guests.json"
# The Housewives Dictionary (Jan 1, 2027): a cover (the search, the word of the day, the quiz and the index), then a page per
# group of letters with every word in full. The words are data/extras/editorial/dictionary.json plus the rewatch guides' own
# dictionaries (scripts/extras/dictionary.py). DICT_DATA is what the cover's script loads on the first search.
DICT = "extras/dictionary/index.html"
DICT_PAGES = [DICT] + [f"extras/dictionary/{slug}/index.html" for slug, _ in dictionary.GROUPS]
DICT_DATA = "extras/data/dictionary.json"


def holidays_doc():
    with open(os.path.join(ROOT, "data", "extras", "editorial", "holidays.json"), encoding="utf-8") as f:
        return json.load(f)


HOLIDAY = lambda page: f"extras/watch/{page}/index.html"
HOLIDAY_PAGES = [HOLIDAY(h["page"]) for h in holidays_doc()["holidays"] if h["page"]]   # one page per holiday with a page key
PAGES = ["extras/index.html", "extras/iconic/index.html", "extras/watch/christmas/index.html",
         "extras/trips/index.html", WATCH] + [FRANCHISE(k) for k in franchise_keys()] + [SPOTS, HOLIDAYS] + HOLIDAY_PAGES + [CONFESSIONAL] + REWATCH_PAGES + WWHL_PAGES + DICT_PAGES
ASSETS = ["extras.css", "trips.js", "watch.js", "spots.js", "confessional.js", "rewatch.js", "wwhl.js", "dictionary.js"]   # built into /assets/, loaded only by Extras pages (the service worker saves them when asked)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
WORDS = {n: w for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}


def long_date(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{MONTHS[m - 1]} {d}, {y}"            # December 5, 2012


def med_date(iso):
    y, m, d = map(int, iso.split("-"))
    return f"{MONTHS[m - 1][:3]} {d}, {y}"         # Mar 4, 2008: how a season is named to a reader (A11Y-20)


def show_pages():
    """The show pages this build has (showpages.json, which showpages.py writes earlier in the same build): a franchise
    guide links to its show's page when there is one (SEO-08). Read here, never written."""
    try:
        with open(os.path.join(ROOT, "showpages.json"), encoding="utf-8") as f:
            return [p for p in json.load(f) if isinstance(p, str)]
    except (OSError, ValueError):
        return []


def short_date(iso):
    d = datetime.date.fromisoformat(iso)
    return d.strftime("%a, %b ") + f"{d.day}, {d.year}"   # Thu, Dec 16, 2010


def hub(data):
    h = bundle.hub(data)
    checked = bundle.data_checked()
    return {
        "episodes_fmt": f"{h['episodes']:,}", "hours_fmt": f"{h['hours']:,}", "trips_fmt": f"{h['trips']:,}",
        "franchises": h["franchises"], "trips_confirmed": h["trips_confirmed"], "countries": h["countries"],
        "holiday": h["holiday"], "holiday_franchises": h["holiday_franchises"], "picks": h["picks"],
        "picks_word": WORDS.get(h["picks"], h["picks"]),
        "checked": checked, "checked_long": long_date(checked) if checked else "", "stale_after": bundle.STALE_AFTER_DAYS,
        "spots": len(spots_doc()["spots"]), "spots_places": len({metro(s) for s in spots_doc()["spots"]}),
        "iconic": [{"key": i["fr"]["key"], "short": i["fr"]["short"], "season": i["ep"]["season"], "number": i["ep"]["number"],
                    "year": i["ep"]["aired"][:4], "title": i["ep"]["title"], "why": i["why"], "href": i["href"]} for i in h["iconic"]],
    }


def _iconic_links(data, x):
    """Where an iconic episode leads: its place in the franchise's rewatch guide when there is one, the Christmas guide when it is on it, and its season in the watch guide."""
    e = x["ep"]
    f, s = e["franchise"], e["season"]
    out = []
    if bundle.rewatch_link(x["episodeId"]):
        out.append([bundle.rewatch_link(x["episodeId"]), "Rewatch guide"])
    if any(r["episodeId"] == x["episodeId"] for r in data["holiday"]["episodes"]):
        out.append(["/extras/watch/christmas/", "Christmas guide"])
    out.append([bundle.watch_link(f, s), f"Season {s} in the watch guide"])
    return out


def iconic(data):
    groups = bundle.iconic(data)
    return {
        "count": sum(len(xs) for _, xs in groups), "franchises": len(groups),
        "groups": [{"key": fr["key"], "short": fr["short"],
                    "items": [{"code": f'S{x["ep"]["season"]} E{x["ep"]["number"]}', "year": x["ep"]["aired"][:4], "title": x["ep"]["title"],
                               "why": x["why"], "links": _iconic_links(data, x)} for x in xs]} for fr, xs in groups],
    }


def christmas(data, today):
    x = bundle.christmas(data, today)
    row = lambda r: {"rank": r["playlistRank"], "key": r["fr"]["key"], "short": r["fr"]["short"], "season": r["ep"]["season"],
                     "number": r["ep"]["number"], "title": r["ep"]["title"], "year": r["ep"]["aired"][:4],
                     "holiday": r["holidayLabel"], "hook": r["hook"],
                     # Brent, Dec 15 (D-46): two scores, 0-10, for the list's two orders. None on a bonus holiday (New Year's Eve, Lunar New Year)
                     "xs": r.get("christmasScore"), "ds": r.get("dramaScore")}
    pick = lambda r: dict(row(r), aired_long=long_date(r["ep"]["aired"]), blurb=r["blurb"], watch=r["watch"],
                          label=f'Watch on Peacock: {r["fr"]["short"]} Season {r["ep"]["season"]} Episode {r["ep"]["number"]}, {r["ep"]["title"]}',  # starts with the button's own words (WCAG 2.5.3)
                          sources=[[u, t] for u, t in r["sourceLinks"]])
    return {"picks": [pick(r) for r in x["picks"]], "rows": [row(r) for r in x["rows"]], "faq": x["faq"],
            "count": x["count"], "franchises": x["franchises"]}


def holidays(data, today, doc=None):
    """The holiday guides: the index (/extras/watch/holidays/) and one page per holiday with a page key. Only public
    rows (bundle.shown) are drawn, in each holiday's rank order. Christmas keeps its own guide; the index points to it."""
    doc = doc or holidays_doc()
    xmas = bundle.christmas(data, today)
    out = []
    for h in doc["holidays"]:
        rows = []
        for r in sorted((r for r in doc["episodes"] if r["holiday"] == h["key"] and bundle.shown(r)), key=lambda r: r["rank"]):
            e = data["episodes"][r["episodeId"]]
            f = data["fr"][e["franchise"]]
            rows.append({"key": f["key"], "short": f["short"], "season": e["season"], "number": e["number"], "title": e["title"],
                         "aired_long": long_date(e["aired"]), "year": e["aired"][:4], "hook": r["hook"],
                         "guide": bundle.watch_link(f["key"], e["season"]),
                         "sources": [[data["sources"][sid]["url"], data["sources"][sid].get("label", data["sources"][sid]["publisher"])] for sid in r["sources"]]})
        if rows:
            out.append({"key": h["key"], "name": h["name"], "page": h["page"], "lede": h.get("lede", ""), "rows": rows,
                        "franchises": len({r["key"] for r in rows})})
    return {"holidays": out, "count": sum(len(h["rows"]) for h in out), "franchises": len({r["key"] for h in out for r in h["rows"]}),
            "christmas": xmas["count"]}


def trips(data):
    """The four numbers Trip Atlas shows before its script runs: what the script itself counts for the view it opens
    in (confirmed trips; a pin for every stop that is confirmed too)."""
    all_trips = bundle.trips_legacy(data)["trips"]
    sure = [t for t in all_trips if t["status"] == "confirmed"]
    stops = [s for t in sure for s in t["stops"]]
    pins = [s for s in stops if s["status"] == "confirmed"]
    abbr = {f["abbr"]: f["key"] for f in data["franchises"]}
    return {
        "total": len(all_trips), "trips": len(sure), "shows": len({t["franchise"] for t in all_trips}),
        "countries": len({t["country"] for t in sure}), "pins": len(pins), "hidden": len(stops) - len(pins),
        "venues": sum(1 for s in pins if s["precision"] == "venue"),
        "keys": sorted([a, abbr[a]] for a in {t["franchise"] for t in all_trips}),
        "seen": sorted({t["franchise"] for t in sure}),   # the shows the legend names in the view the page opens in (PERF-07)
    }


# ------------------------------------------------------------------------------------------------------- Bravo Spots
# Every spot sits in one place on the page: a metro when it is near one (or in its state), else the rest of the US or the
# world. A metro's box is what the map zooms to when its chip is picked. The order here is the order of the chips.
METROS = [   # key, name, [lat, lng] centre, radius in km, states that count wholly
    ("la", "Los Angeles", (34.06, -118.33), 40, ()), ("oc", "Orange County", (33.65, -117.8), 32, ()),
    ("nyc", "New York City", (40.74, -73.99), 12, ()), ("nj", "New Jersey", (40.88, -74.2), 60, ("NJ",)),
    ("atl", "Atlanta", (33.8, -84.35), 60, ()), ("slc", "Salt Lake & Park City", (40.7, -111.7), 60, ("UT",)),
    ("chs", "Charleston", (32.79, -79.93), 25, ()), ("lv", "Las Vegas", (36.12, -115.17), 30, ()),
    ("dmv", "D.C. & Maryland", (38.98, -77.05), 75, ("DC", "MD")), ("hamptons", "The Hamptons", (40.97, -72.2), 40, ()),
    ("ri", "Rhode Island", (41.7, -71.5), 50, ("RI",)), ("mia", "Miami", (25.78, -80.2), 30, ()),
    ("dal", "Dallas", (32.85, -96.85), 50, ()), ("chi", "Chicago", (41.89, -87.65), 25, ()),
]
REST_US, WORLD = ("us", "Around the US"), ("world", "Around the world")
KIND = {"restaurant": "Restaurant", "bar": "Bar", "lounge": "Lounge", "cafe": "Cafe", "bakery": "Bakery", "club": "Club", "winery": "Winery",
        "boutique": "Boutique", "shop": "Shop", "salon": "Salon", "spa": "Spa", "fitness": "Gym", "hotel": "Hotel", "venue": "Event hall",
        "landmark": "Landmark", "park": "Park", "town": "Season base", "other": "Spot"}
GROUP = {"restaurant": "eat", "bar": "eat", "lounge": "eat", "cafe": "eat", "bakery": "eat", "club": "eat", "winery": "eat",
         "boutique": "shop", "shop": "shop", "salon": "shop", "spa": "shop", "fitness": "shop",
         "hotel": "see", "venue": "see", "landmark": "see", "park": "see", "town": "see", "other": "see"}


def _km(a, b):
    r = math.pi / 180
    x = math.sin((b[0] - a[0]) * r / 2) ** 2 + math.cos(a[0] * r) * math.cos(b[0] * r) * math.sin((b[1] - a[1]) * r / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(x))


def metro(s):
    """The place on the page a spot belongs to: a metro by its state, else the nearest metro it is inside of."""
    if s["country"] != "USA":
        return WORLD[0]
    for k, _n, _c, _r, states in METROS:
        if s.get("region") in states:
            return k
    near = sorted((_km((s["lat"], s["lng"]), c), k) for k, _n, c, r, states in METROS if not states and _km((s["lat"], s["lng"]), c) <= r)
    return near[0][1] if near else REST_US[0]


def spots_doc():
    with open(os.path.join(ROOT, "data", "extras", "editorial", "spots.json"), encoding="utf-8") as f:
        return json.load(f)


def spots_data(doc=None):
    """extras/data/spots.json, which /assets/spots.js loads: every spot with the place it belongs to, short keys kept."""
    doc = doc or spots_doc()
    out = []
    for s in doc["spots"]:
        o = {k: s[k] for k in ("id", "name", "kind", "link", "people", "shows", "scene", "hook", "city", "region", "country",
                               "neighborhood", "address", "lat", "lng", "precision", "status", "opened", "closed", "confidence", "sources") if k in s}
        o["m"] = metro(s)
        out.append(o)
    return {"checked": doc["checked"], "spots": out}


def spots(doc=None):
    """What Bravo Spots says before its script runs: the tiles, the place chips and the index of every spot by place."""
    data = spots_data(doc)
    S = data["spots"]
    names = dict([(k, n) for k, n, *_ in METROS] + [REST_US, WORLD])
    order = [k for k, *_ in METROS] + [REST_US[0], WORLD[0]]
    by = {k: [s for s in S if s["m"] == k] for k in order}
    rank = {"open": 0, "unknown": 1, "closed": 2}
    places = [{"key": k, "name": names[k], "n": len(by[k]),
               "spots": [{"id": s["id"], "name": s["name"], "show": s["shows"][0], "kind": KIND[s["kind"]], "status": s["status"],
                          "city": s["city"], "owned": s["link"] != "filmed"}
                         for s in sorted(by[k], key=lambda s: (rank[s["status"]], s["name"].lower()))]}
              for k in order if by[k]]
    box = {}
    for k in order:
        if by[k] and k not in ("us", "world"):
            la, ln = [s["lat"] for s in by[k]], [s["lng"] for s in by[k]]
            box[k] = [min(la), min(ln), max(la), max(ln)]
    shows = []
    for s in S:
        for k in s["shows"]:
            if k not in shows:
                shows.append(k)
    count = {k: sum(1 for s in S if k in s["shows"]) for k in shows}
    shows.sort(key=lambda k: -count[k])
    return {
        "total": len(S), "open": sum(1 for s in S if s["status"] == "open"), "closed": sum(1 for s in S if s["status"] == "closed"),
        "owned": sum(1 for s in S if s["link"] != "filmed"), "filmed": sum(1 for s in S if s["link"] == "filmed"),
        "cities": len({(s["city"], s.get("region", ""), s["country"]) for s in S}), "countries": len({s["country"] for s in S}),
        "shows": [[k, count[k]] for k in shows], "places": places, "box": box, "checked": data["checked"],
        "checked_long": long_date(data["checked"]), "kinds": KIND, "groups": GROUP,
    }


# ------------------------------------------------------------------------------------------- the Watch guide (Phase 4B)
# The sums below are main's, moved here from extras/make.py line for line when v1's page code was retired.
N = lambda n: f"{n:,}"
H = lambda h: N(round(h)) if h >= 100 else f"{h:.1f}"


def timeline(D):
    """Every season at true time scale: where each bar starts and how wide it is, in percent of the line.
    {"y0", "y1", "ticks": [[left, year]], "rows": [{"k", "a", "n", "bars": [[left, width, start-here?, still airing?,
    title, star's left or None]]}]}."""
    def yr(iso):
        d = datetime.date.fromisoformat(iso)
        return d.year + (d.timetuple().tm_yday - 1) / 365.25

    def end(s):
        if s[3]:
            return s[3]
        return (datetime.date.fromisoformat(s[2]) + datetime.timedelta(days=max(1, s[1] - 1) * 7)).isoformat()
    y0 = 2006
    y1 = math.floor(max(yr(end(s)) for f in D for s in f["s"])) + 1
    x = lambda t: (t - y0) / (y1 - y0) * 100
    by = {f["k"]: f for f in D}
    rows = []
    for k in plan.ORDER:
        f = by[k]
        bars = []
        for s in f["s"]:
            a, b = yr(s[2]), yr(end(s))
            bars.append([f"{x(a):.2f}", f"{max(0.35, x(b) - x(a)):.2f}", s[0] == f["start"], bool(s[5]),
                         f'{f["a"]} S{s[0]}: {s[1]} episodes, premiered {med_date(s[2])}', f"{x((a + b) / 2):.2f}" if s[0] in f["ic"] else None])
        rows.append({"k": k, "a": f["a"], "n": f["n"], "bars": bars})
    return {"y0": y0, "y1": y1, "ticks": [[f"{x(y):.2f}", y] for y in range(y0, y1 + 1, 2)], "rows": rows}


def watch(data, today):
    """The Watch guide. D is the bundle the page's script also loads (extras/data/watch.json, written by
    extras/make.py from the same call); the three plans are the default one the page opens with and the two the
    numbers card quotes. src/render/watch.js turns them into the page's words, in the build and in the browser."""
    D = bundle.watch(data)
    o = dict(plan.DEFAULT)
    p = plan.plan(D, o)
    x = bundle.christmas(data, today)   # the Watch guide names how many holiday episodes and picks there are
    by = {f["k"]: f for f in D}
    return {
        "D": D, "order": [k for k in plan.ORDER if k in by], "opts": o, "plan": p, "finish": "in " + plan.span(p["finishDay"] + 1),
        "every": plan.plan(D, dict(o, f="all", rec=False)), "rec": plan.plan(D, dict(o, f="all", rec=True)),
        "holiday": x["count"], "picks": len(x["picks"]), "timeline": timeline(D),
        "seasons": sum(len(f["s"]) for f in D), "first_year": min(s[2] for f in D for s in f["s"])[:4],
        "table": [[by[k]["a"], f'{s[0]}{"*" if s[5] else ""}', s[1], s[2], f"{s[1] * s[4] / 60:.1f}"] for k in plan.ORDER if k in by for s in by[k]["s"]],
    }


def franchise(data, key, premieres, shows=()):
    """One franchise's guide: what bundle.franchise says, in the words main's page used. shows: the show pages there are."""
    x = bundle.franchise(data, key, premieres)
    f = x["fr"]
    n_s = len(x["seasons"])
    start = x["start"]["season"]
    nx = x["next"]
    if nx:
        d = datetime.date.fromisoformat(nx["date"])
        nxt = f'{"Season " + str(nx["season"]) + ": " if nx["season"] else ""}{d.strftime("%a")}, {MONTHS[d.month - 1][:3]} {d.day}, {d.year}'
    other = x["other"]
    return {
        "key": key, "abbr": f["abbr"], "name": f["name"], "short": f["short"], "status": f["statusLabel"], "stream": f["streaming"] or "Not known",
        "title": f'Where to Start {f["abbr"]}: Seasons, Hours & Watch Order',
        "desc": f'New to {f["name"]}? Start at Season {start}: why{", the other way in" if other else ""} and {f"all {n_s} seasons" if n_s > 1 else "its one season"} with episode counts and hours.',
        "seasons": n_s, "episodes": x["episodes"], "episodes_fmt": N(x["episodes"]), "hours_fmt": H(x["hours"]),
        "rec_episodes_fmt": N(x["rec_episodes"]), "rec_hours_fmt": H(x["rec_hours"]),
        "start": start, "why": x["start"]["reason"],
        "other": {"season": other["season"], "reason": other["reason"], "plan": other["season"] == 1} if other else None,   # the planner starts at Season 1 or at the recommended season, nowhere else
        "eras": [{"name": e["name"], "from": e["from"], "to": e["to"]} for e in x["eras"]],
        "rows": [{"season": s["season"], "year": s["year"], "episodes": s["episodeCount"], "hours": f'{s["episodeCount"] * s["streamMinEst"] / 60:.1f}',
                  "start": s["season"] == start, "star": s["season"] in x["stars"], "partial": bool(s["partial"])} for s in x["seasons"]],
        "next": nxt if nx else None, "next_when": nx["when"] if nx else None,
        "show_page": f"/{key}" if key in shows else None,   # the show's schedule page, when it has one (SEO-08)
    }


def _franchise(key):
    with open(os.path.join(ROOT, "data", "extras", "franchises.json"), encoding="utf-8") as f:
        return next(x for x in json.load(f)["franchises"] if x["key"] == key)


# The outlets a recap or a fun fact may link to, by host: the name the page gives the link. A link to any other host
# stops the build (scripts/extras/validate.py says which), so a page never names the wrong outlet.
OUTLETS = {"www.yahoo.com": "Yahoo", "news.yahoo.com": "Yahoo", "prestonhollow.advocatemag.com": "Preston Hollow Advocate", "champagneandshade.com": "Champagne and Shade", "www.jezebel.com": "Jezebel", "katytrailweekly.com": "Katy Trail Weekly", "www.amlu.com": "Authentic Luxury", "www.mysanantonio.com": "San Antonio Express-News", "www.chron.com": "Houston Chronicle", "therealdeal.com": "The Real Deal", "www.sfgate.com": "SFGate", "www.tmz.com": "TMZ",
           "www.thelist.com": "The List", "www.metacritic.com": "Metacritic", "www.imdb.com": "IMDb", "www.dmagazine.com": "D Magazine", "www.dallasobserver.com": "Dallas Observer", "www.bravotv.com": "Bravo",
           "www.dallasnews.com": "Dallas Morning News", "people.com": "People", "www.vulture.com": "Vulture",
           "www.washingtonian.com": "Washingtonian", "www.washingtonpost.com": "Washington Post", "www.thenational.ae": "The National",
           "www.nytimes.com": "New York Times", "variety.com": "Variety", "www.hollywoodreporter.com": "Hollywood Reporter",
           "www.ocregister.com": "OC Register", "www.sltrib.com": "Salt Lake Tribune", "www.ksl.com": "KSL", "www.miaminewtimes.com": "Miami New Times",
           "www.ajc.com": "Atlanta Journal-Constitution", "www.nj.com": "NJ.com", "www.providencejournal.com": "Providence Journal",
           "www.bostonglobe.com": "Boston Globe", "www.boston.com": "Boston.com", "turnto10.com": "NBC 10 WJAR", "www.primetimer.com": "Primetimer", "www.latimes.com": "Los Angeles Times", "deadline.com": "Deadline",
           "www.eonline.com": "E! News", "www.usmagazine.com": "Us Weekly", "en.wikipedia.org": "Wikipedia", "www.tvmaze.com": "TVmaze",
           "www.miamiherald.com": "Miami Herald", "www.bostonmagazine.com": "Boston Magazine", "www.cosmopolitan.com": "Cosmopolitan",
           "www.thedailybeast.com": "Daily Beast", "www.today.com": "Today", "www.townandcountrymag.com": "Town & Country",
           "www.elle.com": "Elle", "www.vanityfair.com": "Vanity Fair", "www.newsweek.com": "Newsweek", "www.gulfnews.com": "Gulf News",
           "gulfnews.com": "Gulf News", "www.khaleejtimes.com": "Khaleej Times", "www.timeoutdubai.com": "Time Out Dubai",
           "www.washingtoncitypaper.com": "Washington City Paper", "www.deseret.com": "Deseret News", "www.saltlakemagazine.com": "Salt Lake Magazine", "saltlakemagazine.com": "Salt Lake Magazine",
           "www.atlantamagazine.com": "Atlanta Magazine", "www.ocweekly.com": "OC Weekly", "www.newportri.com": "Newport Daily News",
           "www.peacocktv.com": "Peacock", "voices.washingtonpost.com": "Washington Post", "live.washingtonpost.com": "Washington Post",
           "wmagazine.com": "W Magazine", "sltrib.com": "Salt Lake Tribune", "www.visitsaltlake.com": "Visit Salt Lake", "www.visitutah.com": "Visit Utah", "www.bustle.com": "Bustle", "www.thewrap.com": "TheWrap", "www.nbcnews.com": "NBC News", "www.cbsnews.com": "CBS News", "real-housewives.fandom.com": "Real Housewives Wiki",
           "entertainmentnow.com": "EntertainmentNow", "www.sportskeeda.com": "Sportskeeda", "www.talkingwithtami.com": "Talking With Tami", "screenrant.com": "Screen Rant", "www.hollywoodoutbreak.com": "Hollywood Outbreak", "www.redlioninn.com": "The Red Lion Inn", "allabouttrh.com": "All About TRH", "www.yahoo.com": "Yahoo", "starcasm.net": "Starcasm", "www.huffpost.com": "HuffPost", "www.etonline.com": "ET", "www.realitytea.com": "Reality Tea", "www.royalgazette.com": "Royal Gazette", "www.fame10.com": "Fame10", "bethesdamagazine.com": "Bethesda Magazine", "visitmontgomery.com": "Visit Montgomery", "www.mashed.com": "Mashed", "nia.gov.kn": "Nevis Island Administration", "www.delawarepublic.org": "Delaware Public Media", "realityblurb.com": "Reality Blurb", "www.tvinsider.com": "TV Insider", "www.therealhotels.com": "The Real Hotels", "vineyardgazette.com": "Vineyard Gazette"}


with open(os.path.join(ROOT, "data", "extras", "outlets.json"), encoding="utf-8") as _f:
    OUTLETS.update(json.load(_f))   # the hosts added on Dec 31, 2026, when the guides went well past Reality Tea


def outlet_of(url):
    """Who a link belongs to, or None for a host that isn't listed. An old story kept by the Internet Archive belongs to its outlet."""
    m = re.match(r"https://web\.archive\.org/web/\d+/https?://([^/]+)", url)
    return OUTLETS.get(m[1] if m else url.split("/")[2])


def outlet(url):
    n = outlet_of(url)
    if not n:
        raise KeyError(url)
    return n


def _span(se, ids):
    """["rhod-s02e08", "rhod-s02e09"] -> ["S2 E8–9"]; a reunion part is "S2 Reunion"."""
    out, by = [], {}
    for i in ids:
        by.setdefault(se[i][0], []).append(se[i])
    for s_, xs in by.items():
        n = [x[1] for x in xs if not x[2]]
        runs, a = [], None
        for v in n:
            if a and v == a[1] + 1:
                a[1] = v
            else:
                a = [v, v]
                runs.append(a)
        out.append(f"S{s_} E" + ", ".join(f"{r[0]}–{r[1]}" if r[1] > r[0] else str(r[0]) for r in runs) if n else f"S{s_} Reunion")
    return out


# How sure a fun fact or a place is, when its source doesn't simply state it (the Beverly Hills Season 1 page's badges,
# in every guide since Dec 30, 2026). No tag: the linked source states it.
TAGS = {"inferred": "Our deduction", "says": "A cast member's claim", "conflict": "Sources disagree", "unconfirmed": "Unconfirmed"}


def code(eid):
    return eid.split("-")[-1]   # rhod-s01e04 -> s01e04


def _same(short, full):
    """Does a short name in the friendship web ("Lisa V.", "Rinna", "Boz") mean this Housewife?"""
    s, f = [x.replace("Dr. ", "").replace(".", "").lower().split() for x in (short, full)]
    return s == f or (len(s) == 1 and (s[0] in (f[0], f[-1]) or len(s[0]) > 2 and f[0].startswith(s[0]))) or (len(s) == 2 and len(f) > 1 and s[0] == f[0] and f[1].startswith(s[1]))


def _short(names, full):
    """The short name that fits this Housewife best: "Teresa A." before "Teresa", and "Jennie" before "Jen", so two people never share one."""
    f = full.lower().split()
    fit = [x for x in dict.fromkeys(names) if _same(x, full)]
    return min(fit, key=lambda x: (0 if x.lower() == full.lower() else 1 if " " in x.replace("Dr. ", "") else 2 if x.replace("Dr. ", "").lower() in (f[0], f[-1]) else 3), default=None)


HUES = 10   # --h0 to --h9 in src/ui/extras.css


def rewatch_people(doc):
    """A colour for everyone in a guide, the same one on every page of it: {short name: colour number}, and who each
    Housewife is by her short name. Two people in one season share a colour only when the season has more than ten."""
    seen = {}   # short name -> the seasons it is in, in the order people joined
    for s in doc["seasons"]:
        n = s["season"]
        web = [x for c in doc["web"]["chapters"] if int(code(c["from"])[1:3]) == n for p in c["close"] + c["feud"] for x in p]
        told = [x for f in s.get("feuds", []) for x in f["who"]] + [x for e in doc["episodes"] if int(e["id"][-5:-3]) == n for b in e.get("beats", []) for x in b["who"]] + [x for side in (s.get("reunion") or {}).get("seats", {}).get("sides", []) for x in side]
        for full in s["cast"]:
            short = _short(web + told, full) or _short(seen, full) or full.split()[0]
            seen.setdefault(short, set()).add(n)
        for x in web + told:
            seen.setdefault(x, set()).add(n)
    hue = dict(doc["web"].get("hue", {}))   # a colour picked by hand (Kameron has to be pink)
    for x, at in seen.items():
        if x in hue:
            continue
        used = [sum(1 for y, h in hue.items() if h == k and seen.get(y, set()) & at) for k in range(HUES)]
        hue[x] = min(range(HUES), key=lambda k: (used[k], sum(1 for h in hue.values() if h == k), k))
    return hue, {full: _short(seen, full) for s in doc["seasons"] for full in s["cast"]}


def rewatch_faces(doc, hue, short, season=None):
    """{short name: [her initials, her portrait's file or ""]} for a guide that has "portraits" (Dallas first, Dec 31, 2026):
    the illustration on her colour, or two letters for anyone without one. {} for every other guide."""
    if not doc.get("portraits"):
        return {}
    pics = dict(doc["portraits"], **((season or {}).get("portraits") or {}))   # a season can have looks of its own
    full = {v: k for k, v in short.items()}
    two = lambda n: "".join(w[0] for w in re.sub(r"^Dr\. ", "", n).split()[:2]).upper()
    return {n: [two(full.get(n, n)), f"/extras/img/{pics[n]}.webp" if n in pics else ""] for n in hue}


def _miles(a, b):
    r = math.radians
    c = math.sin(r(a["lat"])) * math.sin(r(b["lat"])) + math.cos(r(a["lat"])) * math.cos(r(b["lat"])) * math.cos(r(a["lng"] - b["lng"]))
    return round(math.acos(min(1, c)) * 3958.8 / 50) * 50


def rewatch(data, key="rhod", doc=None):
    """One franchise's rewatch guide: every episode (TVmaze's title and date, with any date TVmaze has wrong put right),
    our note, its iconic flag (editorial/iconic.json, confirmed only) and its links; the seasons, the cast, the people,
    the facts, the dictionary, the party and the tour. One model for all of the guide's pages."""
    doc = doc or rewatch_doc(key)
    tvs, live = doc["tv"], doc["airing"]
    fr = _franchise(key)
    base = f"/extras/rewatch/{key}/"
    fix = {f["id"]: f for f in doc["airedFix"]}
    ic = {x["episodeId"]: x["why"] for x in data["iconic"] if x["episodeId"] and x["confidence"] == "confirmed"}
    places = {p["key"]: p for p in doc["places"]}
    eps = []
    for x in doc["episodes"]:
        tv = tvs[x["id"]]
        aired = fix[x["id"]]["aired"] if x["id"] in fix else tv["aired"]
        eps.append({"id": x["id"], "code": code(x["id"]), "s": tv["season"], "e": tv["number"], "title": tv["title"], "aired": aired, "aired_fmt": med_date(aired),
                    "reunion": tv["type"] == "reunion", "note": x["note"], "auto": bool(x.get("auto")), "key": x["key"], "iconic": ic.get(x["id"], ""),
                    "places": [places[k]["name"] for k in x["places"]], "href": f"{base}season-{tv['season']}/#e-{code(x['id'])}"})
    se = {e["id"]: (e["s"], e["e"], e["reunion"]) for e in eps}
    seasons = []
    for s in doc["seasons"]:
        mine = [e for e in eps if e["s"] == s["season"]]
        seasons.append(dict(s, episodes=len(mine), hours=round(len(mine) * 43 / 60, 1), year=mine[0]["aired"][:4], first=mine[0]["code"],
                            href=f"{base}season-{s['season']}/", ids=[e["code"] for e in mine], keys=sum(1 for e in mine if e["key"]),
                            iconic=sum(1 for e in mine if e["iconic"]), airing=s["season"] in live))
        tagged = lambda xs: [dict(x, tag=TAGS[x["tag"]]) if x.get("tag") else x for x in xs]
        for k in ("before", "reunion"):
            if s.get(k):
                seasons[-1][k] = {a: tagged(v) if isinstance(v, list) else tagged([v])[0] if isinstance(v, dict) else v for a, v in s[k].items()}
        byid = {x["id"]: x for x in doc["episodes"]}
        seasons[-1]["looks"] = [{"e": e["e"], "items": tagged(byid[e["id"]]["wore"])} for e in mine if byid[e["id"]].get("wore")]
        i_ = doc["seasons"].index(s)
        if s.get("before"):   # who is close and who is feuding as it begins, and the dates either side of the break
            was = [c for c in doc["web"]["chapters"] if int(code(c["from"])[1:3]) < s["season"]]
            seasons[-1]["web"] = s["before"].get("web") or ({"close": was[-1]["close"], "feud": was[-1]["feud"]} if was else None)
            old = [e for e in eps if e["s"] < s["season"]]
            seasons[-1]["gap"] = {"from": old[-1]["aired_fmt"] if old else "", "to": mine[0]["aired_fmt"]}
            for k in ("between", "then"):   # no date of its own: the month of the story it links to
                for x in seasons[-1]["before"].get(k, []):
                    m = re.search(r"/(20\d\d)/(\d\d)/", x["url"])
                    late = m and f"{m[1]}-{m[2]}" > mine[0]["aired"][:7]   # a story written once the season was on dates itself, not what it tells
                    x["at"] = x.get("when") or (f"{MONTHS[int(m[2]) - 1][:3]} {m[1]}" if m and not late else "")
        # the season in charts, for every season (Brent, Dec 30, 2026): viewers go in only when every episode has a number
        if mine:
            v = [byid[e["id"]].get("viewersM") for e in mine]
            seasons[-1]["views"] = v if all(v) and len(v) > 3 else []
            home = next((p for p in doc["places"] if p.get("home")), None)
            went = [(p, [x["id"] for x in doc["episodes"] if p["key"] in x["places"] and x["id"] in {e["id"] for e in mine if not e["reunion"]}]) for p in doc["places"] if p["area"] != "home"]
            if home and any(i for _, i in went):   # home first, then each trip with its episodes
                seasons[-1]["map"] = [{k: home[k] for k in ("name", "lat", "lng")}] + [dict({k: p[k] for k in ("name", "lat", "lng")}, label="; ".join(_span({e["id"]: (e["s"], e["e"], e["reunion"]) for e in eps}, i))) for p, i in went if i]
            seasons[-1]["mine"] = [{"code": e["code"], "e": e["e"], "title": e["title"], "reunion": e["reunion"]} for e in mine]
        t = (s.get("reunion") or {}).get("taped")
        if t and t.get("on"):   # what the cast could have watched by the day the reunion was filmed, worked out from the air dates
            reg = [e for e in mine if not e["reunion"]]
            n = sum(1 for e in reg if e["aired"] < t["on"])
            seasons[-1]["taped_seen"] = ("No episode had aired yet." if not n else f"All {len(reg)} episodes before the reunion had aired by then." if n == len(reg)
                                         else f"By then {n} of the season's {len(reg)} episodes before the reunion had aired.")
    known = [(e["viewersM"], i) for i, e in enumerate(doc["episodes"]) if e.get("viewersM") is not None]
    top = max(known)[1] if known else None
    at = {p["key"]: [x["id"] for x in doc["episodes"] if p["key"] in x["places"]] for p in doc["places"]}
    stamps = [{"key": p["key"], "name": p["name"], "eps": [code(i) for i in at[p["key"]]], "label": "; ".join(_span(se, at[p["key"]]))}
              for p in doc["places"] if p["area"] != "home" and any(not se[i][2] for i in at[p["key"]])]   # a reunion taping isn't a trip
    plist = [{"name": p["name"], "maps": p["maps"], "src": p.get("src"), "tag": TAGS.get(p.get("tag"), ""), "labels": _span(se, at[p["key"]]) if not p.get("home") or fr.get("crossover") else ["every season"]} for p in doc["places"]]
    cast = list(dict.fromkeys(c for s_ in doc["seasons"] for c in s_["cast"]))   # every Housewife, in the order she joined
    ep_link = lambda i: {"href": eps[[e["id"] for e in eps].index(i)]["href"], "label": f"S{se[i][0]} " + ("Reunion" if se[i][2] else f"E{se[i][1]}")}
    tour = doc.get("tour")
    if tour:
        tour = dict(tour, stops=[dict(s_, links=[ep_link(i) for i in s_["eps"]]) for s_ in tour["stops"]])
    first_with = [e for e in doc["episodes"] if e.get("viewersM") is not None]
    years = (eps[0]["aired"][:4], eps[-1]["aired"][:4])
    hue, short = rewatch_people(doc)
    for s in seasons:
        s["face"] = rewatch_faces(doc, hue, short, s)
    return {"key": key, "hue": hue, "short": short, "face": rewatch_faces(doc, hue, short), "abbr": fr["abbr"], "city": doc.get("city", fr["short"]), "show": fr["name"], "base": base,
            "years": years[0] if years[0] == years[1] else f"{years[0]}–{years[1]}",
            "episodes": eps, "seasons": seasons, "hours": round(len(eps) * 43 / 60, 1), "peacock": doc["peacock"], "podcast": doc.get("podcast"),
            "fixes": [dict(f, aired_fmt=med_date(f["aired"]), label=f"S{se[f['id']][0]} E{se[f['id']][1]}") for f in doc["airedFix"]], "now": doc["now"], "homes": doc.get("homes", []), "facts": doc["facts"],
            "dictionary": [dict(d, links=[ep_link(i) for i in d["eps"]]) for d in doc["dictionary"]],
            "timeline": doc["timeline"], "airing": live[-1] if live else 0, "table": len(doc["timeline"][0]["roles"]), "sources": doc["sources"], "tour": tour, "tvmaze": doc["tvmaze"], "wiki": doc["wiki"],
            "bingo": doc["bingo"], "ballot": doc["ballot"], "quiz": doc["quiz"], "web_note": doc["web"]["note"], "lede": doc["lede"],
            "peak": {"m": doc["episodes"][top]["viewersM"], "label": f"S{eps[top]['s']} E{eps[top]['e']}"} if top is not None else None,
            "stamps": stamps, "places": plist, "cast": cast, "web": [c["label"] for c in doc["web"]["chapters"]] + (["All seasons" if len(doc["seasons"]) > 1 else "The whole season"] if len(doc["web"]["chapters"]) > 1 else []),
            "views": {"first": first_with[0]["viewersM"], "last": first_with[-1]["viewersM"]} if first_with else None,
            "first": eps[0], "first_pk": doc["episodes"][0]["peacock"], "checked_fmt": med_date(doc["checked"]),
            "wwhl": sum(1 for e in doc["episodes"] if "wwhl" in e), "iconic_n": sum(1 for e in eps if e["iconic"]), "key_n": sum(1 for e in eps if e["key"])}


def rewatch_rank(doc):
    """Each episode's place by viewers, worked out from viewersM: "#3 of 78", with "tied" when another episode drew
    the same, and "Season 4 high" or "Season 4 low" when it was its season's best or worst. "" with no viewers."""
    eps = doc["episodes"]
    vs = [e["viewersM"] for e in eps if e.get("viewersM") is not None]
    out = []
    for e in eps:
        v, s_ = e.get("viewersM"), int(e["id"][-5:-3])
        if v is None:
            out.append("")
            continue
        mine = [x["viewersM"] for x in eps if int(x["id"][-5:-3]) == s_ and x.get("viewersM") is not None]
        r = f"{'tied ' if vs.count(v) > 1 else ''}#{1 + sum(1 for x in vs if x > v)} of {len(vs)}"
        if len(mine) > 1 and v == max(mine):
            r += f" · Season {s_} high"
        elif len(mine) > 1 and v == min(mine):
            r += f" · Season {s_} low"
        out.append(r)
    return out


def rewatch_data(key="rhod", doc=None):
    """{file: data} for a guide's scripts. extras/data/rewatch-<key>.json, for the hub: every episode's code, title,
    viewers and places (the links and hooks are in the season files), the seasons ([number, episodes, badge]), the places, the friendship web
    and where the globe starts. extras/data/rewatch-<key>-s<N>.json, for a season page, per episode in the page's
    order: [peacock, podcast or "", viewers in millions or null, WWHL guests or "", WWHL link or "", place keys,
    viewer rank or "", the fun facts as [text, link, outlet, honesty tag when it has one], recap as [link, outlet] or 0, who else is in it or "",
    moment to watch for or "", the spoiler-free hook, the trivia question as [question, answers, index of the right one] or 0, the drama in full or "", the cast blogs as [who, link], and what was said afterwards
    as [who, words, link, outlet], the other storylines as [whose, words], what they wore as [text, link, outlet, honesty tag or "", the look's name or ""],
    the one-tap game or 0, the episode in short beats as [who, mood, words], and its small graphic or 0]. Beside them, "n":
    [short name, colour number, the word to look for] for everyone a story in the season can name.
    Only an episode a source backs has a fact, a recap, guests or a moment; the rest stay empty."""
    doc = doc or rewatch_doc(key)
    rank = rewatch_rank(doc)
    E = doc["episodes"]
    tv = doc["tv"]
    out = {f"extras/data/rewatch-{key}.json": {
        "c": [code(e["id"]) for e in E], "t": [tv[e["id"]]["title"] for e in E], "r": [1 if tv[e["id"]]["type"] == "reunion" else 0 for e in E], "v": [e.get("viewersM") for e in E],
        "l": [e["places"] for e in E],
        "s": [[s["season"], sum(1 for e in E if int(e["id"][-5:-3]) == s["season"]), s["badge"], 1 if s["season"] in doc["airing"] else 0] for s in doc["seasons"]],
        "p": {p["key"]: [p["name"], p["lat"], p["lng"], p["area"], p["note"], p["maps"], 1 if p.get("home") else 0, 1 if p.get("left") else 0] for p in doc["places"]},
        "w": [[c["label"], code(c["from"]), c["close"], c["feud"]] for c in doc["web"]["chapters"]],
        "g": doc["globe"]}}
    tagged = lambda fs: [[f["text"], f["url"], f["by"]] + ([TAGS[f["tag"]]] if f.get("tag") else []) for f in fs]
    facts = lambda e: tagged(([e["fact"]] if "fact" in e else []) + e.get("more", []))
    hue, short = rewatch_people(doc)
    home = next((p for p in doc["places"] if p.get("home")), None)
    at = {p["key"]: p for p in doc["places"]}
    art = lambda a: dict(a, to=at[a["place"]]["name"], home=home["name"], miles=_miles(home, at[a["place"]])) if a["kind"] == "trip" else a

    def flight(s, e):
        """The first episode of a cast trip, with no graphic of its own, gets the trip's: home, there and the miles, all from the guide's own places."""
        for name, eps in bundle.common.trip_items(s.get("trips"), also=True):
            if home and eps[0] == int(e["id"][-2:]):
                for p in (at[k] for k in e["places"]):
                    there, said = re.sub(r" City$", "", p["name"].split(",")[0]).lower(), name.lower()
                    if (said in p["name"].lower() or there in said) and _miles(home, p) >= 150:
                        return art({"kind": "trip", "place": p["key"]})
        return 0
    for s in doc["seasons"]:
        # who can be named in this season's stories: her short name, and her first name when nobody else here has it
        here = list(dict.fromkeys([short[c] for c in s["cast"]] + [x for c in doc["web"]["chapters"] if int(code(c["from"])[1:3]) == s["season"] for p in c["close"] + c["feud"] for x in p]
                                  + [x for e in E if int(e["id"][-5:-3]) == s["season"] for b in e.get("beats", []) for x in b["who"]] + [x for f in s.get("feuds", []) for x in f["who"]]))
        firsts = [x.split()[0] for x in here]
        face = rewatch_faces(doc, hue, short, s)
        names = [[x, hue[x], x.split()[0] if firsts.count(x.split()[0]) == 1 and len(x.split()[0]) > 2 else x] + ([face[x]] if face else []) for x in here]
        mine = [(i, e) for i, e in enumerate(E) if int(e["id"][-5:-3]) == s["season"]]
        out[f"extras/data/rewatch-{key}-s{s['season']}.json"] = {"n": names, "e": [
            [e["peacock"], e.get("podcast", ""), e.get("viewersM"), e.get("wwhl", {}).get("guests", ""), e.get("wwhl", {}).get("url", ""), e["places"],
             rank[i], facts(e), [e["recap"], outlet(e["recap"])] if e.get("recap") else 0, "; ".join(e.get("with", [])), e.get("watch", ""),
             e["hook"], [e["trivia"]["q"], e["trivia"]["a"], e["trivia"]["c"]] if "trivia" in e else 0, e.get("drama", ""),
             [[b["who"], b["url"]] for b in e.get("blogs", [])], [[q["who"], q["text"], q["url"], q["by"]] for q in e.get("said", [])],
             [[a["who"], a["text"]] for a in e.get("also", [])], [(f + [""])[:4] + [w.get("name", "")] for f, w in zip(tagged(e.get("wore", [])), e.get("wore", []))],
             e.get("game", 0), [[b["who"], b["mood"], b["text"]] for b in e.get("beats", [])], art(e["art"]) if "art" in e else flight(s, e)] for i, e in mine]}
    return out


def rewatch_index(data):
    """/extras/rewatch/: every guide, with its colours, its size and its seasons."""
    out = []
    for k in rewatch_keys():
        doc, fr = rewatch_doc(k), _franchise(k)
        eps = [doc["tv"][e["id"]] for e in doc["episodes"]]
        out.append({"key": k, "city": doc.get("city", fr["short"]), "show": fr["name"], "episodes": len(eps), "seasons": len(doc["seasons"]),
                    "years": f"{eps[0]['aired'][:4]}–{eps[-1]['aired'][:4]}" if eps[0]["aired"][:4] != eps[-1]["aired"][:4] else eps[0]["aired"][:4],
                    "hours": round(len(eps) * 43 / 60), "card": doc["card"], "codes": [code(e["id"]) for e in doc["episodes"]][:0]})
    return out


def _names(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def rewatch_order():
    """/extras/rewatch/air-order/: every episode of every city in the order it aired. The hub's numbers and its years, and
    each year's episodes by month. An episode links to its place in its city's guide when that city has one."""
    eps, have = guides.order(), set(rewatch_keys())
    city = {f["key"]: "D.C." if f["key"] == "rhodc" else f["short"].replace("New York City", "New York") for f in guides._j(guides.X, "franchises.json")["franchises"]}
    day = datetime.date.fromisoformat
    began, years = {}, {}
    for d, k, e in eps:
        new = k not in began
        began.setdefault(k, d)
        y = years.setdefault(d[:4], {"year": d[:4], "n": 0, "cities": [], "new": [], "months": []})
        y["n"] += 1
        if k not in y["cities"]:
            y["cities"].append(k)
        if new:
            y["new"].append(f"{city[k]} ({MONTHS[int(d[5:7]) - 1][:3]} {int(d[8:])})")
        m = MONTHS[int(d[5:7]) - 1]
        if not y["months"] or y["months"][-1][0] != m:
            y["months"].append([m, []])
        y["months"][-1][1].append({"key": k, "code": code(e["id"]), "title": e["title"], "day": f"{day(d):%a}, {med_date(d)[:-6]}", "s": e["season"], "e": e["number"],
                                   "reunion": e["type"] == "reunion", "tag": "New city" if new else f"Season {e['season']} starts" if e["number"] == 1 else "",
                                   "href": f"/extras/rewatch/{k}/season-{e['season']}/#e-{code(e['id'])}" if k in have else ""})
    ds = sorted({d for d, _k, _e in eps})
    gap = max(((day(b) - day(a)).days, a, b) for a, b in zip(ds, ds[1:]))
    busy = max(years.values(), key=lambda y: y["n"])
    d0, k0, e0 = eps[0]
    pk = next((x["peacock"] for x in rewatch_doc(k0)["episodes"] if x["id"] == e0["id"]), "") if k0 in have else ""
    return {"n": N(len(eps)), "since": long_date(d0), "last": long_date(eps[-1][0]), "cities": [[k, city[k]] for k in began], "years": list(years.values()),
            "gap": [gap[0], med_date(gap[1]), med_date(gap[2])], "busy": [busy["year"], busy["n"], len(busy["cities"])],
            "first": dict(years[d0[:4]]["months"][0][1][0], date=med_date(d0), year=d0[:4], pk=pk), "city": city}


def rewatch_order_data():
    """extras/data/rewatch-order.json, for the hub's Up next: "k" the franchise keys and "n" their names in the order they
    began, "g" 1 for one with a guide, and "y" each year's episodes as [place in k, code] run together ("0s01e01")."""
    x, have = rewatch_order(), set(rewatch_keys())
    at = {k: i for i, (k, _n) in enumerate(x["cities"])}
    return {"k": [k for k, _n in x["cities"]], "n": [n for _k, n in x["cities"]], "g": [1 if k in have else 0 for k, _n in x["cities"]],
            "y": {y["year"]: " ".join(f"{at[e['key']]}{e['code']}" for _m, es in y["months"] for e in es) for y in x["years"]}}


# ------------------------------------------------------------------------------------------- the WWHL guest archive
def wwhl_nights(doc=None, arch=None):
    """Every WWHL episode with its guests, oldest first: [date, [guests], title or ""]. The file's nights, then the site's own
    archive (history.json) from the day the file stops. A date can have two episodes. A night whose guests the site never
    learned is left out."""
    if doc is None:
        with open(os.path.join(ROOT, "data", "extras", "editorial", "wwhl-guests.json"), encoding="utf-8") as f:
            doc = json.load(f)
    if arch is None:
        with open(os.path.join(ROOT, "history.json"), encoding="utf-8") as f:
            arch = json.load(f)["wwhl"]
    mine = [wwhl_guests.night({"id": 0, "airdate": d, "name": n["guests"]}) for d, n in sorted(arch.items()) if d >= doc["before"] and n.get("guests")]
    return doc["nights"] + mine


def wwhl_visits(nights):
    """{guest: [the nights they were on, oldest first]}, the most visits first (then by name). Two episodes on one date are one night."""
    by = {}
    for d, guests, _t in nights:
        for g in guests:
            if d not in by.setdefault(g, []):
                by[g].append(d)
    return dict(sorted(by.items(), key=lambda x: (-len(x[1]), x[0])))


def wwhl_data(nights=None):
    """extras/data/wwhl-guests.json, which the search page's script loads on the first search: "g" the guests, most visits
    first; "n" the episodes, oldest first, as [date, the guests' places in g, a special's title]; "a" the other names a guest
    has gone by or is often listed under, as {place in g: "name, name"}, so a search for one finds them."""
    nights = wwhl_nights() if nights is None else nights
    names = list(wwhl_visits(nights))
    at = {g: i for i, g in enumerate(names)}
    also = {at[g]: ", ".join(v) for g, v in wwhl_guests.ONE.items() if g in at}
    return {"g": names, "n": [[d, [at[g] for g in gs]] + ([t] if t else []) for d, gs, t in nights], "a": dict(sorted(also.items()))}


def _guests(names, title):
    who = " & ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " & " + names[-1]
    return f"{title}: {who}" if title and who else title or who


def wwhl(nights=None):
    """The guest archive's pages: the search page's numbers, its most frequent guests and latest nights, and each year by month."""
    nights = wwhl_nights() if nights is None else nights
    by = wwhl_visits(nights)
    day = lambda iso: datetime.date.fromisoformat(iso)
    years = []
    for y in range(WWHL_LAST, WWHL_FIRST - 1, -1):
        mine = [n for n in nights if n[0].startswith(f"{y}-")]
        months = []
        for m in range(12, 0, -1):
            rows = [[f"{day(d):%a} {day(d).day}", _guests(g, t)] for d, g, t in reversed(mine) if int(d[5:7]) == m]
            if rows:
                months.append([MONTHS[m - 1], rows])
        seen = wwhl_visits(mine)
        most = max((len(v) for v in seen.values()), default=0)
        often = [g for g, v in seen.items() if len(v) == most]   # named only when it is one, two or three guests, not a long tie
        years.append({"year": y, "episodes": len(mine), "guests": len({g for n in mine for g in n[1]}), "months": months, "often": [_guests(often, ""), most] if most > 2 and len(often) < 4 else None})
    return {"episodes": N(len(nights)), "guests": N(len(by)), "since": long_date(nights[0][0]), "last": long_date(nights[-1][0]),
            "top": [[g, len(v), v[0][:4], med_date(v[-1])] for g, v in list(by.items())[:20]],
            "latest": [[f"{day(d):%a}, {med_date(d)}", _guests(g, t)] for d, g, t in reversed(nights[-10:])], "years": years}


def updated():
    """The day the schedule was last refreshed (data.js's UPDATED): the word of the day's date, so it turns over with the
    morning refresh, and the same files always draw the same page."""
    if ROOT not in sys.path:
        sys.path.append(ROOT)   # last, so the site's own validate.py never hides scripts/extras/validate.py
    from src.data import loader
    return loader.data(ROOT)["UPDATED"]


def dict_data(entries=None):
    """extras/data/dictionary.json, which the cover's script loads on the first search or quiz: "p" the pages, "k" the kinds,
    "s" the shows, "n" the people, "w" each word as [word, id without its "w-", page, kind, show, people, meaning, 1 if the quiz may ask it]."""
    entries = entries or dictionary.entries()
    pages, kinds = [g[0] for g in dictionary.GROUPS], [k[0] for k in dictionary.KINDS]
    with open(os.path.join(ROOT, "data", "extras", "franchises.json"), encoding="utf-8") as f:
        short = {x["key"]: x["short"] for x in json.load(f)["franchises"]}
    shows = [k for k in short if any(w["show"] == k for w in entries)]
    names = sorted({n for w in entries for n in w["who"]})
    # the quiz asks what a word means, so a word said wrong is out: its meaning gives the joke away
    ask = lambda w: int(dictionary.fair(w) and w["kind"] in ("looked", "big", "made") and not w["word"][0].isdigit())
    return {"p": pages, "k": [a for _, a, _ in dictionary.KINDS], "s": [[k, short[k]] for k in shows], "n": names,
            "w": [[w["word"], w["id"][2:], pages.index(dictionary.page_of(w["word"])), kinds.index(w["kind"]), shows.index(w["show"]),
                   [names.index(n) for n in w["who"]], w["means"], ask(w)] for w in entries]}


def words(data):
    """The dictionary's pages: every word with its episodes and sources, the index, the day's word and who gave us the most."""
    short = {f["key"]: f["short"] for f in data["franchises"]}
    entries = dictionary.entries()

    def ep(i):
        e = data["episodes"][i]
        return {"href": bundle.rewatch_link(i), "label": f"S{e['season']} " + ("Reunion" if e["type"] == "reunion" else f"E{e['number']}")}

    def one(w):
        return {"word": w["word"], "id": w["id"], "page": dictionary.page_of(w["word"]), "kind": dictionary.LABEL[w["kind"]], "show": w["show"],
                "short": short[w["show"]], "who": w["who"], "means": w["means"], "story": w.get("story", ""), "say": w.get("say", ""), "part": w.get("part", ""),
                "origin": [w["origin"], w["originUrl"], outlet(w["originUrl"])] if w.get("origin") else None,
                "eps": [ep(i) for i in sorted(w["eps"])], "when": w.get("when", ""), "sources": [[u, outlet(u)] for u in w.get("sources", [])]}

    drawn = [one(w) for w in entries]
    groups = []
    for slug, letters in dictionary.GROUPS:
        mine = [w for w in drawn if w["page"] == slug]
        by = [["0–9" if c == "#" else c.upper(), [w for w in mine if dictionary.letter(w["word"]) == c]] for c in letters]
        groups.append({"slug": slug, "name": slug.upper().replace("-", "–"), "n": len(mine), "letters": [x for x in by if x[1]]})
    most = {}
    for w in entries:
        if w["who"]:
            most[w["who"][0]] = most.get(w["who"][0], 0) + 1   # the first name is whose word it is
    top = sorted(most.items(), key=lambda x: (-x[1], x[0]))
    day = dictionary.of_the_day(entries, updated())
    return {"n": N(len(entries)), "shows": len({w["show"] for w in entries}), "groups": groups, "top": [[n, c] for n, c in top if c >= 3][:10],
            "day": dict(next(w for w in drawn if w["id"] == day["id"]), date=long_date(updated())),
            "kinds": [[i, b, sum(1 for w in entries if w["kind"] == k)] for i, (k, _, b) in enumerate(dictionary.KINDS)],
            "franchises": [[f["key"], f["short"]] for f in data["franchises"] if any(w["show"] == f["key"] for w in entries)]}


def models(data, today):
    premieres = bundle.schedule_premieres(today)   # the dated premieres the schedule shows, so the two never disagree
    return {"hub": hub(data), "iconic": iconic(data), "christmas": christmas(data, today), "trips": trips(data), "spots": spots(),
            "holidays": holidays(data, today), "rewatch": [rewatch(data, k) for k in rewatch_keys()], "rewatch_index": rewatch_index(data), "rewatch_order": rewatch_order(), "wwhl": wwhl(), "dictionary": words(data),
            "watch": watch(data, today), "franchises": [franchise(data, f["key"], premieres, show_pages()) for f in data["franchises"]]}


def pages(build, today, data=None):
    """Every Extras page, drawn. Raises RuntimeError with Node's own message if a page cannot be drawn."""
    data = data or bundle.load_all()
    r = subprocess.run(["node", os.path.join(HERE, "extras.js")], input=json.dumps(dict(models(data, today), build=build)),
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("the Extras pages could not be drawn:\n" + r.stderr.strip()[-1500:])
    out = json.loads(r.stdout)
    if sorted(out) != sorted(PAGES):
        raise RuntimeError(f"the Extras builder drew {sorted(out)}, not the {len(PAGES)} pages it is meant to ({sorted(PAGES)})")
    for f in out:   # a rewatch page that is not in search yet (IN_SEARCH in scripts/extras/rewatch.py) says so in its head
        if not guides.in_search(f):
            if out[f].count(ROBOTS_AT) != 1:
                raise RuntimeError(f"{f}: no single place in its head for the robots tag")
            out[f] = out[f].replace(ROBOTS_AT, '<meta name="robots" content="noindex">\n' + ROBOTS_AT)
    return out
