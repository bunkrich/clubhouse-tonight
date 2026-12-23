#!/usr/bin/env python3
"""Reconcile: compare Bravo's grid (prefetch/bravo-grid.json) with data.js and list the exact fixes.

Writes prefetch/diff.json. It never edits data.js: apply_grid.py applies the grid-owned items, and the daily run handles the rest or records why not.
Bravo's grid owns air date, time, runtime, season/episode number and title, so every mismatch here is a fix to make.

Usage:
  python3 reconcile.py                       # today's grid vs data.js -> prefetch/diff.json
  python3 reconcile.py --today 2026-12-05 --grid G.json --data D.js --out -   # tests / replays ("-" = stdout)

Item kinds: missing_episode, extra_episode, time, runtime, title, episode_number,
            wwhl_missing, wwhl_extra, wwhl_time, wwhl_number, wwhl_runtime.
"""
import argparse, datetime as dt, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_RUNTIME = 60       # an EPISODES row with no runtime is a 60-minute slot on the page
WWHL_DEFAULT_RUNTIME = 30  # WWHL airings default to 30 minutes
# A grid runtime outside these minutes is a misread, not a fact, so it counts as unknown: it is never compared, stamped
# or applied. Bravo's page dated the end of a slot that crossed midnight 24 hours early, so 23:30 to 00:45 came through
# as -1365 minutes, and a negative runtime written into data.js stopped the morning build (Dec 23, 2026; DATA-01).
RUNTIME_MIN, RUNTIME_MAX = 10, 300
WWHL = "Watch What Happens Live"
# Shows the site deliberately leaves out even when Bravo marks them NETWORK PREMIERE
# (Peacock-first series getting a later Bravo run; see aifiles.py). Use data.js names.
OUT_OF_SCOPE = {"Married at First Sight"}


def _eastern():
    """America/New_York from Python's time-zone database. Without it there is no honest answer: the old fixed UTC-5
    fallback gave the wrong date for an hour every summer night (audit DATA-17), so it stops instead."""
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo("America/New_York")
    except Exception as e:  # no zoneinfo module, or no time-zone data on this machine
        raise RuntimeError("reconcile.py needs the time-zone database for Eastern time (Python's zoneinfo with the "
                           f"system's tzdata or the tzdata package): {type(e).__name__}: {e}") from e


def today_et():
    return dt.datetime.now(_eastern()).date().isoformat()


def load_data(path):
    js = r"""
const fs=require("fs"),vm=require("vm");const c={};vm.createContext(c);
vm.runInContext(fs.readFileSync(process.argv[1],"utf8").replace(/^const /gm,"var "),c);
process.stdout.write(JSON.stringify({EPISODES:c.EPISODES,WWHL:c.WWHL,SHOWS:c.SHOWS,FULL:c.FULL,SKIPS:c.SKIPS||[]}));
"""
    r = subprocess.run(["node", "-e", js, path], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise SystemExit(f"could not read {path}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def grid_runtime(row):
    """A grid row's runtime in minutes, or None when the grid gives none or one that can't be right."""
    v = row.get("runtime")
    if isinstance(v, bool) or not isinstance(v, int):
        return None
    return v if RUNTIME_MIN <= v <= RUNTIME_MAX else None


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def parse_label(label):
    """'S16 E13 · Good Vibes Only · note' -> (16, '13', 'Good Vibes Only'). Episode stays text ('1–2')."""
    parts = [p.strip() for p in (label or "").split("·")]
    m = re.match(r"S(\d+)\s+E([\d–\-]+)", parts[0]) if parts else None
    if not m:
        return None, None, None
    title = parts[1] if len(parts) > 1 else ""
    return int(m.group(1)), m.group(2), title


def hhmm(t):
    return t if t else "no time"


def reconcile(grid, data, today):
    full = {norm(v): k for k, v in data["FULL"].items()}
    full.update({norm(k): k for k in data["SHOWS"]})
    rows = grid.get("rows", [])
    nights = sorted({r["night"] for r in rows})
    start, end = today, (nights[-1] if nights else today)
    items, skipped = [], {"movie": 0, "out_of_scope": 0, "unknown_show": 0, "before_today": 0}

    def add(kind, key, site, grid_val, edit, night):
        items.append({"kind": kind, "key": key, "night": night, "site": site, "grid": grid_val, "edit": edit,
                      "tonight_or_tomorrow": night <= (dt.date.fromisoformat(today) + dt.timedelta(days=1)).isoformat()})

    # ---- regular episodes ----
    site_eps = {}
    for i, e in enumerate(data["EPISODES"]):
        if e[2] in OUT_OF_SCOPE or e[2] == "WWHL":
            continue
        site_eps.setdefault((e[0], e[2]), []).append(e)
    grid_eps = {}
    for r in rows:
        if not r.get("premiere") or norm(r["show"]) == norm(WWHL):
            continue
        if r.get("season") is None or r.get("episode") is None:
            skipped["movie"] += 1
            continue
        show = full.get(norm(r["show"]))
        if show is None:
            skipped["unknown_show"] += 1
            show = r["show"]
        if show in OUT_OF_SCOPE:
            skipped["out_of_scope"] += 1
            continue
        if r["night"] < today:
            skipped["before_today"] += 1
            continue
        grid_eps.setdefault((r["night"], show), []).append(r)

    for key in sorted(grid_eps):
        night, show = key
        g = sorted(grid_eps[key], key=lambda r: (r["date"], r["time"]))
        gtime, gseason, gep = g[0]["time"], g[0]["season"], str(g[0]["episode"]) if len(g) == 1 else f"{g[0]['episode']}–{g[-1]['episode']}"
        # Bravo sometimes lists a row without an end time, or one that can't be right. Then the total isn't known: say
        # nothing about the runtime.
        rts = [grid_runtime(r) for r in g]
        gruntime = sum(rts) if all(v is not None for v in rts) else None
        gtitle = " / ".join(r["title"] for r in g if r["title"] and r["title"].strip() != ".")
        k = f"EP|{night}|{show}"
        site = site_eps.get(key)
        if not site:
            add("missing_episode", k, None, {"time": gtime, "season": gseason, "episode": gep, "title": gtitle, "runtime": gruntime},
                f'add EPISODES row ["{night}","{gtime}","{show}","S{gseason} E{gep}' + (f' · {gtitle}' if gtitle else "") +
                f'","ok"' + (f',"",null,"",{gruntime}' if gruntime not in (None, DEFAULT_RUNTIME) else "") + "]", night)
            continue
        e = site[0]
        season, ep, title = parse_label(e[3])
        if e[1] != gtime:
            add("time", k, hhmm(e[1]), gtime, f"{show} {night}: time {hhmm(e[1])} -> {gtime}", night)
        sruntime = e[8] if len(e) > 8 and e[8] else DEFAULT_RUNTIME
        if gruntime is not None and sruntime != gruntime:
            add("runtime", k, sruntime, gruntime, f"{show} {night}: runtime {sruntime} -> {gruntime}"
                + (" (drop the field: 60 is the default)" if gruntime == DEFAULT_RUNTIME else ""), night)
        if season is not None and (season != gseason or ep.replace("-", "–") != gep):
            add("episode_number", k, f"S{season} E{ep}", f"S{gseason} E{gep}", f"{show} {night}: S{season} E{ep} -> S{gseason} E{gep}", night)
        if gtitle and norm(title) != norm(gtitle):
            add("title", k, title or None, gtitle, f'{show} {night}: title "{title}" -> "{gtitle}"' if title else f'{show} {night}: add title "{gtitle}"', night)

    for key in sorted(site_eps):
        night, show = key
        if start <= night <= end and key not in grid_eps:
            if any(s[0] == night and s[1] == show for s in data["SKIPS"]):
                continue
            e = site_eps[key][0]
            add("extra_episode", f"EP|{night}|{show}", f"{hhmm(e[1])} {e[3]}", None,
                f"{show} {night}: Bravo's grid has no new episode; remove it or add a SKIPS/CHANGES note", night)

    # ---- WWHL ----
    air = data["WWHL"].get("airings", {})
    gw = {}
    for r in rows:
        if r.get("premiere") and norm(r["show"]) == norm(WWHL) and r["night"] >= today:
            gw.setdefault(r["night"], r)  # one airing per viewing night; the grid's "night" already maps 3 AM to the night before
    for night in sorted(gw):
        r = gw[night]
        k = f"WWHL|{night}"
        gtime = f'{r["date"]} {r["time"]}'
        gep, gruntime = r.get("episode"), grid_runtime(r)  # either can be missing on the grid: then it isn't compared
        site = air.get(night)
        if not site:
            add("wwhl_missing", k, None, {"episode": gep, "airtime": gtime, "runtime": gruntime},
                f'add WWHL.airings["{night}"] = [{"<number: not on the grid>" if gep is None else gep},"{gtime}","ok"'
                + (f",{gruntime}" if gruntime not in (None, WWHL_DEFAULT_RUNTIME) else "") + "]", night)
            continue
        if gep is not None and site[0] != gep:
            add("wwhl_number", k, site[0], gep, f"WWHL {night}: E{site[0]} -> E{gep}", night)
        if site[1] != gtime:
            add("wwhl_time", k, site[1], gtime, f"WWHL {night}: airtime {site[1]} -> {gtime}", night)
        sr = site[3] if len(site) > 3 and site[3] else WWHL_DEFAULT_RUNTIME
        if gruntime is not None and sr != gruntime:
            add("wwhl_runtime", k, sr, gruntime, f"WWHL {night}: runtime {sr} -> {gruntime}", night)
    for night in sorted(air):
        if start <= night <= end and night not in gw:
            add("wwhl_extra", f"WWHL|{night}", air[night][1], None,
                f"WWHL {night}: Bravo's grid has no new episode that night; remove the airing or note why", night)

    counts = {}
    for it in items:
        counts[it["kind"]] = counts.get(it["kind"], 0) + 1
    return {
        "today": today, "grid_read_at": grid.get("read_at"), "window": [start, end],
        "items": items, "counts": counts, "total": len(items),
        "tonight_or_tomorrow": sum(1 for it in items if it["tonight_or_tomorrow"]),
        "skipped_grid_rows": skipped,
        "rules": "Bravo's grid owns date, time, runtime, season/episode and title. apply_grid.py applies what it may; any other "
                 "item is applied by the daily run or recorded in checked.json \"decisions\" as \"<key>|<kind>\": reason. "
                 "reconcile.py never edits data.js itself. TVmaze is not read here.",
    }


def read_date_et(read_at):
    """The ET calendar date a grid was read on (its read_at is UTC)."""
    t = dt.datetime.fromisoformat(read_at.replace("Z", "+00:00"))
    return t.astimezone(_eastern()).date().isoformat()


def stamp(grid, data, today, checked_path):
    """Record in checked.json that every future EPISODES row and WWHL airing that matches Bravo's grid exactly was checked
    against it, dated by the day the grid was read (not today), so check.js's freshness clock stays honest. Rows with any
    diff item, or a runtime or WWHL number the grid doesn't give, are not stamped. Past keys are pruned. Returns (stamped, pruned)."""
    try:
        with open(checked_path) as f:
            ch = json.load(f)
    except FileNotFoundError:
        ch = {}
    facts = ch.setdefault("facts", {})
    ch.setdefault("decisions", {})
    if not grid.get("read_at"):
        return 0, 0
    when = read_date_et(grid["read_at"])
    diff = reconcile(grid, data, today)
    bad = {it["key"] for it in diff["items"]}
    full = {norm(v): k for k, v in data["FULL"].items()}
    full.update({norm(k): k for k in data["SHOWS"]})
    keys = set()
    for r in grid.get("rows", []):
        if not r.get("premiere") or r["night"] < today:
            continue
        if norm(r["show"]) == norm(WWHL):
            if r["night"] in data["WWHL"].get("airings", {}):
                keys.add(f"WWHL|{r['night']}")
                if r.get("episode") is None or grid_runtime(r) is None:
                    bad.add(f"WWHL|{r['night']}")
        elif r.get("season") is not None:
            show = full.get(norm(r["show"]))
            if show and any(e[0] == r["night"] and e[2] == show for e in data["EPISODES"]):
                keys.add(f"EP|{r['night']}|{show}")
                if grid_runtime(r) is None:
                    bad.add(f"EP|{r['night']}|{show}")
    stamped = 0
    for k in sorted(keys - bad):
        old = facts.get(k)
        if not old or old[1] < when or (old[1] == when and old[0] != "bravo_schedule"):
            facts[k] = ["bravo_schedule", when]
            stamped += 1
    pruned = 0
    for k in list(facts):
        parts = k.split("|")
        if parts[0] in ("EP", "WWHL", "WG") and len(parts) > 1 and parts[1] < today:
            del facts[k]
            pruned += 1
    for k in list(ch["decisions"]):
        parts = k.split("|")
        if len(parts) > 1 and re.match(r"\d{4}-\d{2}-\d{2}$", parts[1]) and parts[1] < today:
            del ch["decisions"][k]
    ch["facts"] = dict(sorted(facts.items()))
    with open(checked_path, "w") as f:
        f.write(json.dumps(ch, indent=1, ensure_ascii=False) + "\n")
    return stamped, pruned


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=today_et())
    ap.add_argument("--grid", default=os.path.join(HERE, "prefetch", "bravo-grid.json"))
    ap.add_argument("--data", default=os.path.join(HERE, "data.js"))
    ap.add_argument("--out", default=os.path.join(HERE, "prefetch", "diff.json"))
    ap.add_argument("--stamp", action="store_true", help="update checked.json from the grid instead of writing diff.json")
    ap.add_argument("--checked", default=os.path.join(HERE, "checked.json"))
    a = ap.parse_args(argv)
    with open(a.grid) as f:
        grid = json.load(f)
    if a.stamp:
        s, p = stamp(grid, load_data(a.data), a.today, a.checked)
        print(f"checked.json: stamped {s} grid-matched rows (grid read {grid.get('read_at')}), pruned {p} past keys")
        return 0
    diff = reconcile(grid, load_data(a.data), a.today)
    diff["generated_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    text = json.dumps(diff, indent=1, ensure_ascii=False) + "\n"
    if a.out == "-":
        sys.stdout.write(text)
    else:
        with open(a.out, "w") as f:
            f.write(text)
        print(f"diff: {diff['total']} items ({diff['tonight_or_tomorrow']} tonight/tomorrow) -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
