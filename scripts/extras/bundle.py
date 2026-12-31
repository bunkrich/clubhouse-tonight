"""Join data/extras/ into per-page bundles (SPEC section 3: pages never read raw files directly).

extras/make.py calls these to prerender the pages, so every number and list on a page comes from the data:
  hub(data)              stats tiles, tool-card stats, the iconic rail
  christmas(data, today) the ranked holiday list, the picks and the FAQ, with the Peacock rule applied
  watch(data)            the watch guide bundle (extras/data/watch.json): every franchise, its seasons and start points
  franchise(data, k, …)  one franchise page: start here, eras, season table, next premiere (its trips and iconic
                         episodes are on the rewatch guide since Dec 31, 2026)
  iconic(data)           confirmed iconic flags grouped by franchise
  schedule_premieres()   the dated premieres the schedule pages show (data.js PREMIERES), by franchise
  data_checked()         the newest ok row of logs/extras-log.csv (the hub's "Data checked" line)
  trips_legacy(data)     extras/data/trips.json, what Trip Atlas draws its map, chips and cards from
  trip_notes(data)       extras/data/trip-notes.json, the sentence and the source an open trip card shows
"""
import csv
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import plan  # noqa: E402
import rewatch  # noqa: E402

PEACOCK_FRESH_DAYS = 30  # SPEC: a Peacock episode button shows only when exact and checked within 30 days


def load_all(data_dir=None):
    d = data_dir or common.DATA

    def j(*p):
        import json
        with open(os.path.join(d, *p), encoding="utf-8") as f:
            return json.load(f)

    data = {
        "franchises": j("franchises.json")["franchises"],
        "seasons": j("seasons.json")["seasons"],
        "start": j("editorial", "start-here.json")["franchises"],
        "holiday": j("editorial", "holiday.json"),
        "iconic": j("editorial", "iconic.json")["iconic"],
        "trips": j("editorial", "trips.json"),
        "sources": {s["id"]: s for s in j("sources.json")["sources"]},
        "episodes": {},
        "cards": {},
    }
    for name in sorted(os.listdir(os.path.join(d, "episodes"))):
        for e in j("episodes", name)["episodes"]:
            data["episodes"][e["id"]] = e
    for name in sorted(os.listdir(os.path.join(d, "editorial", "cards"))):
        doc = j("editorial", "cards", name)
        data["cards"][(doc["season"]["franchise"], doc["season"]["number"])] = doc
    data["fr"] = {f["key"]: f for f in data["franchises"]}
    # a premiere the rewatch guide dates differently from TVmaze (a sneak peek is not the premiere: RHOD Season 5) has the
    # guide's date everywhere. seasons.json stays as TVmaze has it, because the weekly refresh writes it again
    for name in sorted(n for n in os.listdir(os.path.join(d, "editorial")) if n.startswith("rewatch-")):
        doc = j("editorial", name)
        first = {f["id"]: f["aired"] for f in doc["airedFix"]}
        for s in data["seasons"]:
            on = first.get(f"{s['franchise']}-s{s['season']:02}e01")
            if on:
                s.update(premiere=on, year=int(on[:4]))
    return data


def peacock_ok(p, today):
    if not p or not p["exact"]:
        return False
    age = (today - datetime.date.fromisoformat(p["checked"])).days
    return 0 <= age <= PEACOCK_FRESH_DAYS


def stale_peacock(data, today):
    """Exact Peacock links not rechecked within the window (for a person to recheck)."""
    out = [r["episodeId"] for r in data["holiday"]["episodes"] if r["peacock"] and r["peacock"]["exact"] and not peacock_ok(r["peacock"], today)]
    return out


def shown(x):
    return x["confidence"] in common.PUBLIC


def christmas(data, today):
    rows = []
    for r in sorted(data["holiday"]["episodes"], key=lambda r: r["playlistRank"]):
        if not shown(r):
            continue
        e = data["episodes"][r["episodeId"]]
        f = data["fr"][e["franchise"]]
        rows.append({**r, "ep": e, "fr": f, "holidayLabel": common.HOLIDAY[r["holiday"]],
                     "sourceLinks": [(data["sources"][s]["url"], data["sources"][s].get("label", data["sources"][s]["publisher"])) for s in r["sources"]],
                     "watch": r["peacock"]["url"] if peacock_ok(r["peacock"], today) else None})
    picks = [r for r in rows if r.get("blurb")]
    return {"rows": rows, "picks": picks, "count": len(rows), "faq": data["holiday"].get("faq", []),
            "franchises": len({r["fr"]["key"] for r in rows})}


def rewatch_link(eid):
    """An episode's place in its franchise's rewatch guide, or None when the franchise has no guide yet."""
    f, s, _ = common.parse_ep_id(eid)
    return f"/extras/rewatch/{f}/season-{s}/#e-{eid.split('-')[-1]}" if f in rewatch.keys() else None


def episode_link(data, eid):
    """Where an iconic episode points: the rewatch guide when its franchise has one, else the holiday guide, else its season in the watch guide."""
    f, s, _ = common.parse_ep_id(eid)
    if rewatch_link(eid):
        return rewatch_link(eid)
    if any(r["episodeId"] == eid for r in data["holiday"]["episodes"]):
        return "/extras/watch/christmas/"
    return watch_link(f, s)


def watch_link(franchise_key, season):
    """An episode's spot in the watch guide: its season's row on the franchise page."""
    return f"/extras/watch/{franchise_key}/#season-{season}"


def hub(data):
    seasons = data["seasons"]
    trips = data["trips"]["trips"]
    eps = sum(s["episodeCount"] for s in seasons)
    hours = round(sum(s["episodeCount"] * s["streamMinEst"] for s in seasons) / 60)
    cards = sorted(data["cards"].items())
    iconic = iconic_shown(data)
    xmas = christmas(data, datetime.date.today())
    first_card = cards[0][1] if cards else None
    return {
        "episodes": eps, "hours": hours, "franchises": len(data["franchises"]),
        "trips": len(trips), "trips_confirmed": sum(1 for t in trips if t["confidence"] == "confirmed"),
        "countries": len({t["country"] for t in trips}),
        "holiday": xmas["count"], "holiday_franchises": xmas["franchises"], "picks": len(xmas["picks"]),
        "iconic": iconic,
        "card_label": f"{data['fr'][first_card['season']['franchise']]['abbr']} Season {first_card['season']['number']} · {len(first_card['episodes'])} episodes" if first_card else "",
    }


def iconic_shown(data):
    """Confirmed (public) iconic flags that name their episode, with the episode and franchise joined in."""
    out = []
    for x in data["iconic"]:
        if not shown(x) or not x["episodeId"]:
            continue
        e = data["episodes"][x["episodeId"]]
        out.append({**x, "ep": e, "fr": data["fr"][e["franchise"]], "href": episode_link(data, x["episodeId"])})
    return out


def watch(data):
    """The watch guide bundle. Season rows: [season, episodes, premiere, finale, streamMin, partial, slotMin]."""
    start = {s["franchise"]: s for s in data["start"]}
    stars = {}
    for x in iconic_shown(data):
        stars.setdefault(x["ep"]["franchise"], set()).add(x["ep"]["season"])
    out = []
    for f in data["franchises"]:
        sh = start[f["key"]]
        out.append({
            "k": f["key"], "n": f["short"], "a": f["abbr"], "st": f["statusLabel"], "stream": f["streaming"],
            "start": sh["startHere"]["season"], "why": sh["startHere"]["reason"],
            "alt": {"season": sh["altStart"]["season"], "reason": sh["altStart"]["reason"]} if sh["altStart"] else None,
            "s": [[s["season"], s["episodeCount"], s["premiere"], s["finale"], s["streamMinEst"], 1 if s["partial"] else 0, s["slotMin"]]
                  for s in data["seasons"] if s["franchise"] == f["key"]],
            "ic": sorted(stars.get(f["key"], ())),
        })
    return out


def schedule_premieres(today, data_js=None):
    """The dated premieres the schedule shows (data.js PREMIERES, from today on), keyed by franchise.

    The franchise pages show this value so Extras and the schedule never disagree. Read-only: data.js is the
    daily refresh's file and Extras never writes it.
    """
    data_js = data_js or os.path.join(common.ROOT, "data.js")
    js = "const s=require('fs').readFileSync(0,'utf8');process.stdout.write(JSON.stringify(new Function(s+';return PREMIERES')()))"
    with open(data_js, encoding="utf-8") as f:
        rows = json.loads(subprocess.run(["node", "-e", js], stdin=f, capture_output=True, text=True, check=True).stdout)
    abbr = {}
    for fr in common.load("franchises.json")["franchises"]:
        abbr[fr["abbr"].lower()] = fr["key"]
    out = {}
    for p in sorted(rows, key=lambda p: p["date"]):
        k = abbr.get(str(p.get("show", "")).lower())
        if not k or k in out or p["date"] < today.isoformat():
            continue
        m = re.search(r"\bS(\d+)\b", p.get("title", ""))
        out[k] = {"date": p["date"], "season": int(m.group(1)) if m else None, "when": p.get("when", ""), "status": p.get("st", "")}
    return out


LOG = os.path.join(common.ROOT, "logs", "extras-log.csv")
LOG_COLUMNS = ["run_at", "outcome", "franchises_checked", "seasons_added", "episodes_added", "counts_changed", "partial_cleared",
               "stale_peacock_links", "broken_refs", "conflicts_found", "conflicts_open", "validation_errors", "needs_brent", "pr"]
STALE_AFTER_DAYS = 8  # SPEC section 7: the hub's line turns amber when the newest ok row is older than this


def log_rows(path=None):
    p = path or LOG
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def data_checked(path=None):
    """ISO date (Eastern) of the newest ok row of the Extras run log, or None before the first ok run."""
    ok = [r["run_at"][:10] for r in log_rows(path) if r.get("outcome") == "ok" and r.get("run_at")]
    return max(ok) if ok else None


def franchise(data, key, premieres):
    """Everything one franchise page shows."""
    f = data["fr"][key]
    sh = next(s for s in data["start"] if s["franchise"] == key)
    seasons = [s for s in data["seasons"] if s["franchise"] == key]
    stars = {x["ep"]["season"] for x in iconic_shown(data) if x["ep"]["franchise"] == key}
    eps = sum(s["episodeCount"] for s in seasons)
    mins = sum(s["episodeCount"] * s["streamMinEst"] for s in seasons)
    rec = [s for s in seasons if s["season"] >= sh["startHere"]["season"]]
    other = sh["altStart"]
    if not other and sh["startHere"]["season"] > 1:
        other = {"season": 1, "reason": "Every season from the very first episode."}
    return {
        "fr": f, "start": sh["startHere"], "other": other, "eras": sh["eras"], "seasons": seasons, "stars": stars,
        "episodes": eps, "hours": mins / 60, "rec_episodes": sum(s["episodeCount"] for s in rec),
        "rec_hours": sum(s["episodeCount"] * s["streamMinEst"] for s in rec) / 60,
        "next": premieres.get(key),
    }


def iconic(data):
    """Confirmed iconic flags grouped by franchise, in the watch guide's franchise order."""
    groups = {}
    for x in iconic_shown(data):
        groups.setdefault(x["fr"]["key"], []).append(x)
    for g in groups.values():
        g.sort(key=lambda x: x["episodeId"])
    return [(data["fr"][k], groups[k]) for k in plan.ORDER if k in groups]


LEGACY_STATUS = {"confirmed": "confirmed", "title_only": "title-only", "unconfirmed": "unconfirmed",
                 "listed": "confirmed", "inferred": "confirmed", "cast_claim": "unconfirmed", "conflict": "unconfirmed"}


def trip_source(data, x):
    """The page a trip's "Read the source" opens. TVmaze as a whole is the trip's first episode there, not its front page."""
    if x["sources"][0] == "tvmaze" and x["episodeIds"]:
        return data["episodes"][x["episodeIds"][0]]["tvmazeUrl"]
    return data["sources"][x["sources"][0]]["url"]


def trips_legacy(data):
    t = data["trips"]
    out = []
    for x in t["trips"]:
        out.append({
            "franchise": data["fr"][x["franchise"]]["abbr"], "season": x["season"], "year": x["year"],
            "destination": x["destination"], "country": x["country"], "episodes": x["episodesLabel"],
            "status": LEGACY_STATUS[x["confidence"]],
            "stops": [{"name": s["name"], "lat": s["lat"], "lng": s["lng"], "precision": s["precision"],
                       "status": LEGACY_STATUS[s["confidence"]]} for s in x["stops"]],
            "id": x.get("legacyId", x["id"])})
    return {"generated": t["generated"], "trips": out}


def trip_notes(data):
    """What only an open trip card needs, by trip id: its sentence and its source's page. Its own file since Dec 31, 2026
    (291 trips), so the file that draws the map stays inside its 16,000 bytes and a visitor who opens no trip skips this one."""
    return {x.get("legacyId", x["id"]): [x["hook"], trip_source(data, x)] for x in data["trips"]["trips"]}
