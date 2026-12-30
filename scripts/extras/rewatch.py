"""The rewatch guides' data, kept up to date by itself (Brent, Dec 30, 2026: "This also needs to update ... as the
episodes air").

  python3 scripts/extras/rewatch.py due [--all]     what still needs writing by hand, one line each (weekly.md, Part E)

data/extras/editorial/rewatch-<key>.json is written by hand. A season that is still airing outruns it, so load() adds
every episode that has aired since: an episode joins its guide the morning after it airs, when the daily refresh moves
it into history.json, with its title, its date and the synopsis the site already carries. It has no hook, no trivia and
no fun fact until someone writes them, and the page says so. A season nobody has written up yet gets a page the same
way. Nothing here reads the clock: history.json decides what has aired, so a build and its check always agree.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
X = os.path.join(ROOT, "data", "extras")


def _j(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return json.load(f)


def raw(key):
    """The hand-written guide, as it is on disk."""
    return _j(X, "editorial", f"rewatch-{key}.json")


def keys():
    """Every franchise with a guide, in franchises.json's order."""
    return [f["key"] for f in _j(X, "franchises.json")["franchises"] if os.path.exists(os.path.join(X, "editorial", f"rewatch-{f['key']}.json"))]


def aired(key):
    """{episode id: (date, title, synopsis)} for this franchise's episodes in history.json, the site's own archive."""
    abbr = next(f["abbr"] for f in _j(X, "franchises.json")["franchises"] if f["key"] == key)
    out = {}
    for r in _j(ROOT, "history.json")["episodes"]:
        m = re.match(r"S(\d+) E(\d+)(?: · (.*))?$", r[3] or "") if r[2] == abbr else None
        if m:
            eid = f"{key}-s{int(m[1]):02d}e{int(m[2]):02d}"
            title = re.sub(r" · .*$", "", m[3] or "") or f"Episode {int(m[2])}"   # "Title · 90 minutes" -> "Title"
            if eid not in out or r[0] < out[eid][0]:   # a repeat listing never moves the first airing
                out[eid] = (r[0], title, r[5] if len(r) > 5 else "")
    return out


def airing(key):
    """The seasons TVmaze's list says are still running (seasons.json, refreshed weekly), plus any it doesn't have yet."""
    ss = {s["season"]: s["partial"] for s in _j(X, "seasons.json")["seasons"] if s["franchise"] == key}
    return sorted({n for n, p in ss.items() if p} | {int(i[-5:-3]) for i in aired(key)} - set(ss))


def load(key):
    """The guide with every aired episode in it. doc["tv"] holds each episode's title, date and kind; an episode added
    here, and a season added here, carries "auto": True; doc["airing"] lists the seasons still running."""
    doc = raw(key)
    tv = {e["id"]: e for e in _j(X, "episodes", f"{key}.json")["episodes"]}
    have = {e["id"] for e in doc["episodes"]}
    seasons = {s["season"]: s for s in doc["seasons"]}
    for eid, (date, title, syn) in sorted(aired(key).items()):
        if eid in have:
            continue
        n = int(eid[-5:-3])
        tv.setdefault(eid, {"id": eid, "franchise": key, "season": n, "number": int(eid[-2:]), "title": title, "aired": date,
                            "type": "reunion" if re.search(r"\breunion\b", title, re.I) else "episode"})
        if n not in seasons:
            seasons[n] = {"season": n, "aired": date[:4], "cast": [], "new": [], "friends": [], "trips": "", "badge": "Caught up", "auto": True}
        doc["episodes"].append({"id": eid, "note": syn, "key": False, "places": [], "viewersM": None,
                                "peacock": seasons[n].get("peacock") or doc["peacock"], "hook": "", "auto": True})
    doc["episodes"].sort(key=lambda e: e["id"])
    doc["seasons"] = [seasons[n] for n in sorted(seasons)]
    doc["tv"], doc["airing"] = tv, [n for n in airing(key) if n in seasons]
    return doc


def pages(key, doc=None):
    """A guide's pages: the hub, one per season, the cast, the party and (when it has one) the tour."""
    doc = doc or load(key)
    b = f"extras/rewatch/{key}/"
    return ([b + "index.html"] + [f"{b}season-{s['season']}/index.html" for s in doc["seasons"]] + [b + "cast/index.html", b + "party/index.html"]
            + ([b + "tour/index.html"] if doc.get("tour") else []))


def order():
    """Every Real Housewives episode that has aired, in the order it aired, whatever the city (Brent, Dec 30, 2026):
    [(date, franchise key, episode)], the list behind /extras/rewatch/air-order/. A franchise with a guide lists exactly
    the guide's episodes, with its corrected dates; one without lists TVmaze's up to the last night in history.json.
    Two on one night keep the order their shows began in, and a show's own episodes always stay in episode order."""
    h = _j(ROOT, "history.json")
    last = max([r[0] for r in h["episodes"]] + list(h["wwhl"]))
    out = []
    for f in _j(X, "franchises.json")["franchises"]:
        k = f["key"]
        if k in keys():
            doc = load(k)
            fix = {x["id"]: x["aired"] for x in doc["airedFix"]}
            eps = [dict(doc["tv"][e["id"]], aired=fix.get(e["id"], doc["tv"][e["id"]]["aired"])) for e in doc["episodes"]]
        else:
            eps = [e for e in _j(X, "episodes", f"{k}.json")["episodes"] if e["aired"] <= last]
        out += [(e["aired"], k, e) for e in eps]
    began = {}
    for d, k, e in sorted(out, key=lambda x: (x[0], x[2]["id"])):
        began.setdefault(k, d)
    return sorted(out, key=lambda x: (x[0], began[x[1]], x[1], x[2]["id"]))


def order_pages():
    """The air order's pages: its hub, then one per year with an episode in it. A new year gets its page by itself."""
    b = "extras/rewatch/air-order/"
    return [b + "index.html"] + [f"{b}{y}/index.html" for y in sorted({d[:4] for d, _k, _e in order()})]


# The one switch for what search engines list (Brent, Dec 30, 2026: "Google sees one page per rewatch guide for now").
# These rewatch pages are in search: /extras/rewatch/, each guide's front page and the air order's. Every other one
# (seasons, cast, party, tour, a year of the air order) carries a noindex robots tag and stays out of sitemap.xml; its
# links are still followed, and fans reach it as before. "*" stands for one folder name. To open more pages in batches,
# add a line, such as "extras/rewatch/rhobh/season-*/index.html" or "extras/rewatch/*/cast/index.html", and rebuild.
# Never block them in robots.txt: a search engine has to read a page to see its noindex.
IN_SEARCH = [
    "extras/rewatch/index.html",
    "extras/rewatch/*/index.html",
]


def in_search(page):
    """Is this page meant for search results? Every page that is not a rewatch page is, as far as this list goes."""
    if not page.startswith("extras/rewatch/"):
        return True
    return any(re.fullmatch("[^/]*".join(map(re.escape, p.split("*"))), page) for p in IN_SEARCH)


def due(everything=False):
    """What a person (or the weekly deep dive) still has to write, newest first."""
    out = []
    for k in keys():
        doc = load(k)
        for e in reversed([e for e in doc["episodes"] if e.get("auto")]):
            t = doc["tv"][e["id"]]
            out.append(f"EPISODE {e['id']} | {t['aired']} | {t['title']} | {e['note'] or 'no synopsis yet'}")
        for s in doc["seasons"]:
            if s["season"] in doc["airing"]:
                continue
            miss = [w for w, bad in (("cast", not s["cast"]), ("taglines", not s.get("taglines"))) if bad]
            if s.get("auto"):
                out.append(f"SEASON OVER {k} S{s['season']} | write its entry: cast, friends, trips, badge, taglines, the web chapters, the cast table and where-are-they-now")
            elif miss and everything:
                out.append(f"SEASON {k} S{s['season']} | missing: {', '.join(miss)}")
    return out


if __name__ == "__main__":
    got = due("--all" in sys.argv)
    print("\n".join(got) if got else "nothing due: every aired episode has its notes")
