"""Validate every file in data/extras/ (CI runs this; exit 1 on any error).

1. Each file against its JSON Schema in data/extras/schema/ (a small stdlib-only subset of draft 2020-12:
   type, enum, not, pattern, minLength, minimum, maximum, required, properties, additionalProperties, items,
   minItems, uniqueItems; no third-party packages, per the repo's rule for checks).
2. Cross-file rules the schemas can't express:
   - every source id resolves in sources.json; every franchise and season exists
   - holiday, iconic and card episodes resolve in episodes/*.json; trip episodes fall inside seasons.json
   - holiday ranks run 1..N with no gaps; picks (rows with a blurb) have a Peacock link
   - a conflict fact keeps at least two sources (both values shown)
   - no pin at a private home: stop types home/address/residence fail, and so does a venue-precision stop whose
     name says it is someone's home
   - a confirmed iconic flag names its episode and a source
   - no Bravo link goes through index.php or its encoded form index%2ephp (audit DATA-15)

3. logs/extras-log.csv is append-only: compared with the same file at --log-base (default HEAD; CI passes
   origin/main), using the site's own rule in logcheck.py.

Run: python3 scripts/extras/validate.py [--data DIR] [--quiet] [--log-base REF]
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import dictionary  # noqa: E402
import wwhl_guests  # noqa: E402

# Cast trips a rewatch guide names and Trip Atlas cannot pin: a private house, a ship, and a wood the show never named
NO_PIN = {("rhop", 5, "Monique's lake house"), ("rhom", 7, "a cruise"), ("rhoa", 9, "glamping")}


def trips_agree(docs, errs):
    """Brent, Dec 31, 2026: Trip Atlas and the rewatch guides name the same trips in the same episodes. Every cast trip in
    a season's line has a Trip Atlas trip with those episodes, and every Trip Atlas trip is in its season's line (after
    "Also" counts here: that is one woman's own trip). One Trip Atlas trip may cover a whole season's line (RHUGT S5)."""
    rel, atlas = "editorial/trips.json", {}
    for t in docs[rel]["trips"]:
        atlas.setdefault((t["franchise"], t["season"]), []).append(t)
    for r, doc in docs.items():
        if not r.startswith("editorial/rewatch-"):
            continue
        for s in doc["seasons"]:
            k, line = (doc["franchise"], s["season"]), s.get("trips") or ""
            if not line or "all of it" in line:   # not written yet (the season is airing), or the season is one trip
                continue
            mine = {t["id"]: [int(e[-2:]) for e in t["episodeIds"]] for t in atlas.get(k, [])}
            cast, every = common.trip_items(line), [e for _, e in common.trip_items(line, also=True)]
            whole = sorted({n for _, e in cast for n in e})
            for name, eps in cast:
                if k + (name,) not in NO_PIN and eps not in mine.values() and whole not in mine.values():
                    errs.append(f"{rel}: no {k[0]} Season {k[1]} trip has the episodes of {name!r} (E{eps[0]} to E{eps[-1]}), which {r} lists")
            for tid, eps in mine.items():
                if eps not in every and eps != whole:
                    errs.append(f"{rel}: {tid}: its episodes {eps} are not a trip in {r}, Season {k[1]}: {line!r}")


BRAVO_INDEX = re.compile(r"bravotv\.com/index(?:%2e|\.)php/", re.I)
TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def type_ok(v, t):
    if t == "integer":
        return isinstance(v, int) and not isinstance(v, bool)
    if t == "number":
        return isinstance(v, (int, float)) and not isinstance(v, bool)
    return isinstance(v, TYPES[t])


def check(v, s, at, errs):
    """Validate value v against schema s; append 'path: message' strings to errs."""
    t = s.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(type_ok(v, x) for x in ts):
            errs.append(f"{at}: expected {'/'.join(ts)}, got {type(v).__name__}")
            return
    if "enum" in s and v not in s["enum"]:
        errs.append(f"{at}: {v!r} is not one of {s['enum']}")
    if "not" in s:
        sub = []
        check(v, s["not"], at, sub)
        if not sub:
            errs.append(f"{at}: {v!r} is not allowed")
    if isinstance(v, str):
        if "pattern" in s and not re.search(s["pattern"], v):
            errs.append(f"{at}: {v!r} does not match {s['pattern']}")
        if len(v) < s.get("minLength", 0):
            errs.append(f"{at}: empty text")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if "minimum" in s and v < s["minimum"]:
            errs.append(f"{at}: {v} < {s['minimum']}")
        if "maximum" in s and v > s["maximum"]:
            errs.append(f"{at}: {v} > {s['maximum']}")
    if isinstance(v, dict):
        for k in s.get("required", []):
            if k not in v:
                errs.append(f"{at}: missing {k!r}")
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props:
                check(x, props[k], f"{at}.{k}", errs)
            elif s.get("additionalProperties") is False:
                errs.append(f"{at}: unknown field {k!r}")
    if isinstance(v, list):
        if len(v) < s.get("minItems", 0):
            errs.append(f"{at}: needs at least {s['minItems']} item(s)")
        if s.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in v}) != len(v):
            errs.append(f"{at}: duplicate items")
        if "items" in s:
            for i, x in enumerate(v):
                check(x, s["items"], f"{at}[{i}]", errs)


RESIDENCE = re.compile(r"\b(house|residence|apartment|condo|mansion)\b|\bhome\b(?! (arena|games?|court|base|stadium|field|team))"
                       r"|['’]s (place|pad)\b", re.I)


def validate(data_dir=None):
    """Return (errors, warnings, stats) for the data folder."""
    d = data_dir or common.DATA
    errs, warns = [], []

    def load(rel):
        try:
            with open(os.path.join(d, rel), encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            errs.append(f"{rel}: missing")
        except json.JSONDecodeError as e:
            errs.append(f"{rel}: not valid JSON ({e})")
        return None

    def schema(name):
        with open(os.path.join(d, "schema", f"{name}.schema.json"), encoding="utf-8") as f:
            return json.load(f)

    files = {"franchises.json": "franchises", "seasons.json": "seasons", "sources.json": "sources",
             "editorial/start-here.json": "start-here", "editorial/holiday.json": "holiday",
             "editorial/iconic.json": "iconic", "editorial/trips.json": "trips",
             "editorial/spots.json": "spots", "editorial/holidays.json": "holidays",
             "editorial/wwhl-guests.json": "wwhl-guests",
             "editorial/dictionary.json": "dictionary"}
    for rel in sorted(os.listdir(os.path.join(d, "editorial"))):   # one rewatch guide per franchise (Dec 28 and 30, 2026)
        if rel.startswith("rewatch-") and rel.endswith(".json"):
            files[f"editorial/{rel}"] = "rewatch"
    for rel in sorted(os.listdir(os.path.join(d, "episodes"))):
        files[f"episodes/{rel}"] = "episodes"
    for rel in sorted(os.listdir(os.path.join(d, "editorial", "cards"))):
        files[f"editorial/cards/{rel}"] = "cards"
    docs = {}
    for rel, sch in files.items():
        obj = load(rel)
        if obj is None:
            continue
        docs[rel] = obj
        check(obj, schema(sch), rel, errs)
    if errs:  # cross-file rules assume the shapes are right
        return errs, warns, {}

    sources = {s["id"] for s in docs["sources.json"]["sources"]}
    if len(sources) != len(docs["sources.json"]["sources"]):
        errs.append("sources.json: duplicate source ids")
    used = set()

    def refs(rel, at, ids):
        for sid in ids:
            used.add(sid)
            if sid not in sources:
                errs.append(f"{rel}: {at}: unknown source {sid!r}")

    fr = {f["key"]: f for f in docs["franchises.json"]["franchises"]}
    for f in fr.values():
        if f["nextPremiere"]:
            refs("franchises.json", f["key"], f["nextPremiere"]["sources"])
    seasons = {}
    for s in docs["seasons.json"]["seasons"]:
        k = (s["franchise"], s["season"])
        if k in seasons:
            errs.append(f"seasons.json: duplicate {k}")
        seasons[k] = s
        if s["franchise"] not in fr:
            errs.append(f"seasons.json: unknown franchise {s['franchise']}")
        refs("seasons.json", f"{k}", [s["source"]])
    for f in docs["editorial/start-here.json"]["franchises"]:
        for which in ("startHere", "altStart"):
            if f[which] and (f["franchise"], f[which]["season"]) not in seasons:
                errs.append(f"editorial/start-here.json: {f['franchise']} {which} season {f[which]['season']} not in seasons.json")

    episodes = {}
    for rel, doc in docs.items():
        if not rel.startswith("episodes/"):
            continue
        for e in doc["episodes"]:
            if common.ep_id(e["franchise"], e["season"], e["number"]) != e["id"]:
                errs.append(f"{rel}: id {e['id']} doesn't match franchise/season/number")
            if rel != f"episodes/{e['franchise']}.json":
                errs.append(f"{rel}: {e['id']} is in the wrong file")
            if e["id"] in episodes:
                errs.append(f"{rel}: duplicate episode {e['id']}")
            episodes[e["id"]] = e
            s = seasons.get((e["franchise"], e["season"]))
            if not s:
                errs.append(f"{rel}: {e['id']}: season not in seasons.json")

    def in_season(eid):
        f, s, n = common.parse_ep_id(eid)
        ss = seasons.get((f, s))
        return bool(ss) and 1 <= n <= ss["episodeCount"] + 3  # +3: specials/reunion parts keep TVmaze numbers

    def conflict_ok(rel, at, item):
        if item["confidence"] == "conflict" and len(item["sources"]) < 2:
            errs.append(f"{rel}: {at}: a conflict needs both sources")

    # holiday
    rel = "editorial/holiday.json"
    rows = docs[rel]["episodes"]
    ranks = sorted(r["playlistRank"] for r in rows)
    if ranks != list(range(1, len(rows) + 1)):
        errs.append(f"{rel}: playlistRank must run 1..{len(rows)} with no gaps or repeats")
    seen = set()
    for r in rows:
        at = r["episodeId"]
        if at in seen:
            errs.append(f"{rel}: {at} listed twice")
        seen.add(at)
        if at not in episodes:
            errs.append(f"{rel}: {at} not in episodes/*.json")
        refs(rel, at, r["sources"])
        conflict_ok(rel, at, r)
        if "blurb" in r and not r["peacock"]:
            errs.append(f"{rel}: {at}: a pick needs its Peacock link")
    franchises_h = {common.parse_ep_id(r["episodeId"])[0] for r in rows if r["confidence"] in common.PUBLIC}
    for qa in docs[rel].get("faq", []):
        for n in re.findall(r"(\d+) franchises", qa["a"]):
            if int(n) != len(franchises_h):
                errs.append(f"{rel}: FAQ says {n} franchises, data has {len(franchises_h)}")
        for n in re.findall(r"all (\d+) holiday episodes", qa["a"]):
            if int(n) != len(rows):
                errs.append(f"{rel}: FAQ says all {n}, data has {len(rows)}")

    # iconic
    rel = "editorial/iconic.json"
    for i, x in enumerate(docs[rel]["iconic"]):
        at = x["episodeId"] or x.get("label", f"#{i}")
        refs(rel, at, x["sources"])
        if x["episodeId"] and x["episodeId"] not in episodes:
            errs.append(f"{rel}: {at} not in episodes/*.json")
        if x["confidence"] in common.PUBLIC and (not x["episodeId"] or not x["sources"]):
            errs.append(f"{rel}: {at}: a shown iconic flag needs its episode and a source")
        if not x["episodeId"] and not (x.get("franchise") and x.get("label")):
            errs.append(f"{rel}: #{i}: an idea without an episode needs franchise and label")
        pin = x.get("pin")
        if pin:
            if x["episodeId"] or not pin["episodeId"].startswith(f"{x.get('franchise')}-s"):
                errs.append(f"{rel}: {at}: a pin belongs on an idea without an episode, in its own franchise")
            elif pin["episodeId"] in episodes and x["sources"]:
                warns.append(f"{rel}: {at}: pinned to {pin['episodeId']}, which now exists; promote it by hand if the sources hold up")

    # cards
    for rel, doc in docs.items():
        if not rel.startswith("editorial/cards/"):
            continue
        refs(rel, "season", doc["season"]["sources"])
        for c in doc["episodes"]:
            at = c["episodeId"]
            if at not in episodes:
                errs.append(f"{rel}: {at} not in episodes/*.json")
            refs(rel, at, c["dramaSources"])
            for j, f in enumerate(c["facts"]):
                refs(rel, f"{at} fact {j + 1}", f["sources"])
                conflict_ok(rel, f"{at} fact {j + 1}", f)
            for j, l in enumerate(c["locations"]):
                refs(rel, f"{at} location {j + 1}", l["sources"])
                if l["kind"] == "venue" and RESIDENCE.search(l["name"]):
                    errs.append(f"{rel}: {at}: venue {l['name']!r} looks like a private home")

    # trips
    rel = "editorial/trips.json"
    ids = set()
    for t in docs[rel]["trips"]:
        at = t["id"]
        if at in ids:
            errs.append(f"{rel}: duplicate trip id {at}")
        ids.add(at)
        refs(rel, at, t["sources"])
        if (t["franchise"], t["season"]) not in seasons:
            errs.append(f"{rel}: {at}: season not in seasons.json")
        if not at.startswith(f"{t['franchise']}-s{t['season']:02d}-"):
            errs.append(f"{rel}: {at}: id doesn't match franchise and season")
        for eid in t["episodeIds"]:
            if not in_season(eid):
                errs.append(f"{rel}: {at}: episode {eid} is outside its season")
        for s in t["stops"]:
            if s["precision"] == "venue" and RESIDENCE.search(s["name"]):
                errs.append(f"{rel}: {at}: venue stop {s['name']!r} looks like a private home")
    trips_agree(docs, errs)

    # The other holidays (Dec 26, 2026): every row names a holiday in the file and an episode that exists, appears once,
    # and each holiday's ranks run 1..n. A holiday's page address must not be a franchise's (/extras/watch/<key>/).
    hrel = "editorial/holidays.json"
    hdoc = docs.get(hrel, {"holidays": [], "episodes": []})
    hkeys = [h["key"] for h in hdoc["holidays"]]
    if len(set(hkeys)) != len(hkeys):
        errs.append(f"{hrel}: a holiday key is listed twice")
    hpages = [h["page"] for h in hdoc["holidays"] if h["page"]]
    if len(set(hpages)) != len(hpages):
        errs.append(f"{hrel}: two holidays share a page")
    for h in hdoc["holidays"]:
        if h["page"] in fr or h["page"] in ("christmas", "holidays"):
            errs.append(f"{hrel}: {h['key']}: page {h['page']!r} is taken")
        if h["page"] and not h.get("lede"):
            errs.append(f"{hrel}: {h['key']}: a holiday with a page needs its lede")
    hseen = set()
    for r in hdoc["episodes"]:
        at = f"{r['holiday']} {r['episodeId']}"
        if r["holiday"] not in hkeys:
            errs.append(f"{hrel}: {at}: unknown holiday")
        if (r["holiday"], r["episodeId"]) in hseen:
            errs.append(f"{hrel}: {at}: listed twice")
        hseen.add((r["holiday"], r["episodeId"]))
        if r["episodeId"] not in episodes:
            errs.append(f"{hrel}: {at}: not in episodes/*.json")
        refs(hrel, at, r["sources"])
        conflict_ok(hrel, at, r)
    for k in hkeys:
        ranks = sorted(r["rank"] for r in hdoc["episodes"] if r["holiday"] == k)
        if ranks != list(range(1, len(ranks) + 1)):
            errs.append(f"{hrel}: {k}: rank must run 1..{len(ranks)} with no gaps or repeats")
        if not ranks:
            errs.append(f"{hrel}: {k}: no episodes")

    # The WWHL guest archive (Dec 30, 2026): nights in date order, all before the day the site's own archive takes over; a night has
    # guests or a title; nobody is named twice on one night, or under a name wwhl_guests.py gives another spelling.
    wrel = "editorial/wwhl-guests.json"
    wdoc = docs.get(wrel, {"before": "", "nights": []})
    if [n[0] for n in wdoc["nights"]] != sorted(n[0] for n in wdoc["nights"]):
        errs.append(f"{wrel}: the nights are not in date order")
    for n in wdoc["nights"]:
        if len(n) != 3 or not isinstance(n[1], list) or not isinstance(n[2], str) or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(n[0])):
            errs.append(f"{wrel}: {n!r} is not [date, [guests], title]")
            continue
        if n[0] >= wdoc["before"]:
            errs.append(f"{wrel}: {n[0]}: history.json holds the nights from {wdoc['before']} on")
        if not n[1] and not n[2]:
            errs.append(f"{wrel}: {n[0]}: no guests and no title")
        if len(set(n[1])) != len(n[1]) or any(not g.strip() for g in n[1]):
            errs.append(f"{wrel}: {n[0]}: a guest is empty or named twice")
        for g in n[1]:
            if g in wwhl_guests.NAME:
                errs.append(f"{wrel}: {n[0]}: {g!r} is {wwhl_guests.NAME[g]!r} (ONE in wwhl_guests.py)")

    # Bravo Spots: public places only. A spot whose name reads like a home must be a business or landmark, and a
    # season's rented house is a town-level pin with no street address.
    srel = "editorial/spots.json"
    sids = set()
    for s in docs.get(srel, {}).get("spots", []):
        at = s["id"]
        if at in sids:
            errs.append(f"{srel}: duplicate spot id {at}")
        sids.add(at)
        if s["precision"] == "town" and s.get("address"):
            errs.append(f"{srel}: {at}: a town-level spot has no street address")
        if RESIDENCE.search(s["name"]) and s["kind"] in ("town", "other") and s["precision"] != "town":
            errs.append(f"{srel}: {at}: {s['name']!r} looks like a private home, so it can only be a town-level pin")
        if s["status"] != "closed" and s.get("closed"):
            errs.append(f"{srel}: {at}: has a closing year but is not marked closed")
        if s.get("opened") and s.get("closed") and s["closed"] < s["opened"]:
            errs.append(f"{srel}: {at}: closed before it opened")


    # The Housewives Dictionary (Jan 1, 2027): every word has a story and a source, and every episode and person it names is real.
    xrel = "editorial/dictionary.json"
    xdoc = docs[xrel]
    gdocs = {d["franchise"]: d for r, d in docs.items() if r.startswith("editorial/rewatch-")}
    sys.path.insert(0, os.path.join(common.ROOT, "src", "build"))
    from extras import outlet_of as xoutlet   # the outlets a link may name (src/build/extras.py)
    for w in xdoc["words"]:
        at = f"{xrel}: {w['word']!r}"
        if w["show"] not in gdocs:
            errs.append(f"{at}: no rewatch guide for the show {w['show']!r}")
            continue
        cast = {t["name"] for g in gdocs.values() for t in g["timeline"]} | set(xdoc["also"])
        for n in w["who"]:
            if n not in cast:
                errs.append(f"{at}: {n!r} is in no guide's cast; fix the name, or add it to \"also\"")
        for i in w["eps"]:
            if i not in episodes or not i.startswith(w["show"] + "-"):
                errs.append(f"{at}: {i} is not an episode of {w['show']}")
        for u in w["sources"] + ([w["originUrl"]] if w.get("originUrl") else []):
            if "bravotv.com" in u:
                errs.append(f"{at}: Bravo's site is never a source ({u})")
            elif not xoutlet(u):
                errs.append(f"{at}: {u.split('/')[2]} has no name in data/extras/outlets.json")
        if bool(w.get("origin")) != bool(w.get("originUrl")):
            errs.append(f"{at}: an origin needs its link, and a link its origin")
        if w.get("guide") and w["guide"] not in [t["term"] for t in gdocs[w["show"]]["dictionary"]]:
            errs.append(f"{at}: the {w['show']} guide has no term {w['guide']!r}")
    xkeys = [dictionary.sort_key(w["word"]) for w in xdoc["words"]]
    for k in sorted({k for k in xkeys if xkeys.count(k) > 1}):
        errs.append(f"{xrel}: {k!r} is in it twice")

    # The rewatch guides (Dallas Dec 28, 2026; every franchise from Dec 30): every episode of the franchise appears
    # once, in order; every episode, place and person it names exists; a place is a town or a public venue (never a
    # home); a corrected air date says why and where from; a link names the outlet it goes to.
    sys.path.insert(0, os.path.join(common.ROOT, "src", "build"))
    from extras import OUTLETS, outlet_of   # the outlets a recap or a fun fact may link to (src/build/extras.py)
    for rrel in sorted(r for r in docs if r.startswith("editorial/rewatch-")):
        rdoc = docs[rrel]
        fk = rdoc["franchise"]
        if rrel != f"editorial/rewatch-{fk}.json":
            errs.append(f"{rrel}: its franchise is {fk!r}, so the file is editorial/rewatch-{fk}.json")
        mine = sorted(i for i, e in episodes.items() if e["franchise"] == fk and e["type"] in ("episode", "reunion"))
        ids = [e["id"] for e in rdoc["episodes"]]
        # A season still airing: an episode that aired after the guide was checked (or hasn't aired) may be missing. The
        # page adds it by itself the morning after it airs (rewatch.py), and the weekly deep dive writes its notes.
        mine = [i for i in mine if i in ids or (episodes[i]["aired"] or "9999") <= rdoc["checked"]]
        if ids != mine:
            errs.append(f"{rrel}: episodes must be every {fk} episode once, in order ({len(ids)} listed, {len(mine)} in episodes/{fk}.json)"
                        + (f"; missing {sorted(set(mine) - set(ids))[:5]}" if set(mine) - set(ids) else "") + (f"; not in it {sorted(set(ids) - set(mine))[:5]}" if set(ids) - set(mine) else ""))
        pkeys = [p["key"] for p in rdoc["places"]]
        if len(set(pkeys)) != len(pkeys):
            errs.append(f"{rrel}: a place key is listed twice")
        if sum(1 for p in rdoc["places"] if p.get("home")) != 1:
            errs.append(f"{rrel}: exactly one place is home (the globe's home pin)")
        for pl in rdoc["places"]:
            if pl.get("src") and outlet_of(pl["src"]["url"]) != pl["src"]["by"]:
                errs.append(f"{rrel}: place {pl['key']}: its source says {pl['src']['by']}, but its link goes to {pl['src']['url'].split('/')[2]}")
            if RESIDENCE.search(re.sub(r"^House of ", "", pl["name"])):   # "House of Blues" is a venue
                errs.append(f"{rrel}: place {pl['key']}: {pl['name']!r} looks like a private home")
        seasons_n = [s["season"] for s in rdoc["seasons"]]
        if seasons_n != sorted({int(i[-5:-3]) for i in ids}):
            errs.append(f"{rrel}: seasons must be every season with episodes, in order ({seasons_n})")
        for e in rdoc["episodes"]:
            for k in e["places"]:
                if k not in pkeys:
                    errs.append(f"{rrel}: {e['id']}: unknown place {k!r}")
        named = lambda xs: [x for x in xs if x not in ids]
        for x in rdoc["dictionary"]:
            for i in named(x["eps"]):
                errs.append(f"{rrel}: dictionary {x['term']!r}: unknown episode {i}")
        for x in (rdoc.get("tour") or {"stops": []})["stops"]:
            for i in named(x["eps"]):
                errs.append(f"{rrel}: tour {x['name']!r}: unknown episode {i}")
        for f in rdoc["airedFix"]:
            if f["id"] not in ids:
                errs.append(f"{rrel}: airedFix {f['id']}: unknown episode")
        people = set(rdoc["quiz"]["people"])
        for q in rdoc["quiz"]["questions"]:
            for a in q["a"]:
                if a[1] not in people:
                    errs.append(f"{rrel}: quiz {q['q']!r}: {a[1]!r} has no result")
        for t in rdoc["timeline"]:
            if len(t["roles"]) != len(seasons_n):
                errs.append(f"{rrel}: timeline {t['name']}: one role per season ({len(seasons_n)}), not {len(t['roles'])}")
        for c in rdoc["web"]["chapters"]:
            if c["from"] not in ids:
                errs.append(f"{rrel}: web {c['label']}: unknown episode {c['from']}")
            both = {frozenset(x) for x in c["close"]} & {frozenset(x) for x in c["feud"]}
            for pair in both:   # a line is close or feuding, never both at once
                errs.append(f"{rrel}: web {c['label']}: {' and '.join(sorted(pair))} are both close and feuding")
        if len(set(rdoc["bingo"])) != len(rdoc["bingo"]) or len(rdoc["bingo"]) < 24:
            errs.append(f"{rrel}: bingo needs at least 24 squares, none listed twice")
        # Nothing a guide says rests on one of Bravo's own pages: no AI run opens bravotv.com (docs/v2/PLAN.md hard rule 3,
        # D-04; Brent, Dec 30, 2026). A cast blog may be linked ("blogs"), and so may a tour stop's page: links, not sources.
        def bravo(at, url):
            if url and re.search(r"(^|[/.])bravotv\.com(/|$)", url):
                errs.append(f"{rrel}: {at}: {url} is Bravo's own page, and no AI run may read it. Use another source, or leave the fact out")
        for e in rdoc["episodes"]:
            for g in [e.get("fact") or {}] + e.get("more", []) + e.get("said", []) + e.get("wore", []):
                bravo(e["id"], g.get("url"))
            bravo(e["id"] + " recap", e.get("recap"))
        for pl in rdoc["places"]:
            bravo("place " + pl["key"], (pl.get("src") or {}).get("url"))
        for x in rdoc["now"]:
            bravo("now " + x["name"], x["source"]["url"])
        for x in rdoc["sources"]:
            bravo("sources", x["url"])
        for f in rdoc["airedFix"]:
            for x in f["sources"]:
                bravo("airedFix " + f["id"], x["url"])
        # What to know before a season and before its reunion: each item names the outlet its link goes to, and a reunion
        # section needs a reunion to sit above.
        for s in rdoc["seasons"]:
            b, r = s.get("before") or {}, s.get("reunion") or {}
            for g in b.get("who", []) + s.get("money", []) + b.get("between", []) + b.get("then", []) + b.get("after", []) + r.get("since", []) + ([r["taped"]] if r.get("taped") else []):
                bravo(f"Season {s['season']}", g["url"])
                if outlet_of(g["url"]) != g["by"]:
                    errs.append(f"{rrel}: Season {s['season']}: {g['text'][:40]!r} says it is from {g['by']}, but its link goes to {g['url'].split('/')[2]}")
            # These four set the hand-written sections beside TVmaze's list: warnings here, so a change at TVmaze never stops the
            # weekly refresh, and failures on the data we ship (tests/test_rewatch_live.py).
            if r and not any(e["type"] == "reunion" for e in episodes.values() if e["franchise"] == fk and int(e["id"][-5:-3]) == s["season"]):
                warns.append(f"{rrel}: Season {s['season']} has a reunion section but no reunion episode")
            n = sum(1 for e in episodes.values() if e["franchise"] == fk and e["type"] in ("episode", "reunion") and int(e["id"][-5:-3]) == s["season"])
            for f in s.get("feuds", []):
                es = [x["e"] for x in f["beats"]]
                if es != sorted(set(es)) or f["turn"] not in es:
                    errs.append(f"{rrel}: Season {s['season']}: {f['title']!r}: its moments go in order, one per episode, and the turn is one of them")
                if es[-1] > n:
                    warns.append(f"{rrel}: Season {s['season']}: {f['title']!r} has a moment in episode {es[-1]}, and the season has {n}")
            for m in s.get("money", []):
                if m["ep"] > n:
                    warns.append(f"{rrel}: Season {s['season']}: {m['text']!r} is from episode {m['ep']}, and the season has {n}")
            on = (r.get("taped") or {}).get("on")
            if on and on >= max((e["aired"] or "9999") for e in episodes.values() if e["franchise"] == fk and int(e["id"][-5:-3]) == s["season"]):
                warns.append(f"{rrel}: Season {s['season']}: the reunion can't be filmed on {on}, after it aired")
        # A sold home names its area and its news story: never an address, never a listing site.
        for h in rdoc.get("homes", []):
            bravo(h["name"], h["url"])
            if outlet_of(h["url"]) != h["by"]:
                errs.append(f"{rrel}: {h['name']}'s sold home says it is from {h['by']}, but its link goes to {h['url'].split('/')[2]}")
            if re.search(r"\d", h["place"]) or re.search(r"\b\d+ [A-Z]\w+( \w+)? (St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Way|Blvd|Ct|Pl)\b", h["text"]) or re.search(r"zillow|redfin|trulia|/www\.realtor\.com", h["url"]):
                errs.append(f"{rrel}: {h['name']}'s sold home gives an address or a listing site; name the area and link a news story")
        # A tagline we checked says what we found, where, and names the outlet: all three or none.
        for s in rdoc["seasons"]:
            for t in s.get("taglines", []):
                if len(t) not in (2, 5) or (len(t) == 5 and outlet_of(t[3]) != t[4]):
                    errs.append(f"{rrel}: Season {s['season']} tagline, {t[0]}: a check is [text, link, outlet], and the outlet must match the link")
        for who, pid in [x for p in [rdoc] + rdoc["seasons"] for x in p.get("portraits", {}).items()]:
            for pf in (f"{pid}.webp", f"{pid}-l.webp"):   # the round one, and the large one for the comic panels
                if not os.path.exists(os.path.join(common.ROOT, "extras", "img", pf)):
                    errs.append(f"{rrel}: {who}'s portrait extras/img/{pf} is missing")
        for s in rdoc["seasons"]:
            for f in s.get("feuds", []):
                if "art" in f and not os.path.exists(os.path.join(common.ROOT, "extras", "img", f["art"]["file"] + ".webp")):
                    errs.append(f"{rrel}: the picture for \"{f['title']}\", extras/img/{f['art']['file']}.webp, is missing")
        # A fun fact names the outlet its link goes to, and a recap link is never the fact's own link again.
        for e in rdoc["episodes"]:
            f = e.get("fact")
            if e.get("more") and not f:
                errs.append(f"{rrel}: {e['id']}: its first fun fact goes in fact, the others in more")
            for g in e.get("more", []) + e.get("said", []) + e.get("wore", []):
                if outlet_of(g["url"]) != g["by"]:
                    errs.append(f"{rrel}: {e['id']}: a fact says it is from {g['by']}, but its link goes to {g['url'].split('/')[2]}")
            if f and outlet_of(f["url"]) != f["by"]:
                errs.append(f"{rrel}: {e['id']}: the fact says it is from {f['by']}, but its link goes to {f['url'].split('/')[2]}")
            if e.get("recap") and not outlet_of(e["recap"]):
                errs.append(f"{rrel}: {e['id']}: the recap goes to {e['recap'].split('/')[2]}, which is not in OUTLETS (src/build/extras.py)")
            if f and e.get("recap") == f["url"]:
                errs.append(f"{rrel}: {e['id']}: the recap link is the fact's own link; list it once, as the fact's")
            a = e.get("art")
            if a:
                need = {"chat": ["title", "lines"], "quote": ["who", "text"], "price": ["big", "text"], "trip": ["place", "text"], "count": ["n", "on", "title", "text"], "num": ["big", "unit", "title", "text"], "temp": ["f", "title", "text"]}[a["kind"]]
                if any(k not in a for k in need) or outlet_of(a["url"]) != a["by"] or a.get("on", 0) > a.get("n", 0) or ("place" in a and a["place"] not in {p["key"] for p in rdoc["places"]}):
                    errs.append(f"{rrel}: {e['id']}: its graphic needs {', '.join(need)}, a place that is in the guide, and the outlet its link goes to")
            g = e.get("game")
            if g and (isinstance(g["after"], list) and len(g["after"]) != len(g["a"]) if g["kind"] == "side" else not isinstance(g["after"], str) or not 0 <= g.get("c", -1) < len(g["a"])):
                errs.append(f"{rrel}: {e['id']}: its game needs a right answer and one line after it, or, for whose side, a line for every answer")
            t = e["trivia"]
            if not 0 <= t["c"] < len(t["a"]) or len(set(t["a"])) != len(t["a"]):
                errs.append(f"{rrel}: {e['id']}: the trivia's right answer must be one of its answers, each listed once")

    # Bravo links are the clean address (Dec 26, 2026, audit DATA-15). Search results sometimes hand back
    # bravotv.com/index%2ephp/... or /index.php/...: the same page under an encoded or internal path, which the site
    # then published. Write https://www.bravotv.com/<path> instead.
    def links(rel, v, at):
        if isinstance(v, dict):
            for k, x in v.items():
                links(rel, x, f"{at}.{k}" if at else k)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                links(rel, x, f"{at}[{i}]")
        elif isinstance(v, str) and BRAVO_INDEX.search(v):
            errs.append(f"{rel}: {at}: Bravo link {v!r} goes through index.php; use https://www.bravotv.com/{BRAVO_INDEX.split(v)[-1]}")
    for lrel, doc in docs.items():
        links(lrel, doc, "")

    for sid in sorted(sources - used):
        warns.append(f"sources.json: {sid} is not used anywhere")

    stats = {
        "episodes": len(episodes),
        "holiday": len(rows),
        "iconic_shown": sum(1 for x in docs["editorial/iconic.json"]["iconic"] if x["confidence"] in common.PUBLIC),
        "trips": len(docs[rel]["trips"]),
        "spots": len(docs.get(srel, {}).get("spots", [])),
        "holidays": len(hdoc["episodes"]),
        "wwhl_nights": len(wdoc["nights"]),
        "words": len(xdoc["words"]),
        "facts": sum(len(c["facts"]) for r, doc in docs.items() if r.startswith("editorial/cards/") for c in doc["episodes"]),
        "sources": len(sources),
    }
    return errs, warns, stats


def log_problems(base="HEAD"):
    """Rows of logs/extras-log.csv that were lost or changed compared with `base` (a new file passes)."""
    import subprocess
    sys.path.insert(0, common.ROOT)
    import logcheck
    rel = "logs/extras-log.csv"
    old = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=common.ROOT, capture_output=True, text=True)
    if old.returncode or not os.path.exists(os.path.join(common.ROOT, rel)):
        return []
    with open(os.path.join(common.ROOT, rel), encoding="utf-8") as f:
        return logcheck.compare(old.stdout, f.read(), rel)


def main():
    d = None
    if "--data" in sys.argv:
        d = sys.argv[sys.argv.index("--data") + 1]
    errs, warns, stats = validate(d)
    if d is None:
        errs += log_problems(sys.argv[sys.argv.index("--log-base") + 1] if "--log-base" in sys.argv else "HEAD")
    if "--quiet" not in sys.argv:
        for w in warns:
            print("warning: " + w)
    for e in errs:
        print("ERROR: " + e)
    if errs:
        print(f"data/extras: {len(errs)} error(s)")
        return 1
    print("data/extras OK: " + ", ".join(f"{k} {v}" for k, v in stats.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
