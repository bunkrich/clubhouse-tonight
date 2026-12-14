#!/usr/bin/env python3
"""Schedule pre-fetch for Clubhouse Tonight.

Runs in GitHub Actions (which has open internet): when the 6:13 AM ET daily refresh asks for it, and again whenever GitHub gets
to the timed backups (in practice the afternoon or evening).
It saves raw schedule data into prefetch/ so the daily refresh can read it from the cloned repo
instead of fetching pages itself (its web tools are often blocked).

  prefetch/bravo-grid.json   Bravo's own schedule (bravo_grid.js --all, every row, ~16 days)
  prefetch/tvmaze-bravo.json TVmaze's US schedule filtered to Bravo, next 16 days (cross-check only)
  prefetch/status.json       what this run got, so the daily task knows what to trust
  prefetch/run-log.csv       one honest row per run (ok / partial / failed)

TVmaze data is CC BY-SA 4.0 (https://www.tvmaze.com/api#licensing); the site credits TVmaze.
Read-only: it never touches data.js. Exits 0 even when a source fails (the log says so),
so a bad morning never blocks the daily refresh.
"""
import csv, datetime as dt, html, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
OUT = "prefetch"
DAYS = 16
UA = "ClubhouseTonight-prefetch/1.0 (+https://clubhousetonight.com; github.com/bunkrich/clubhouse-tonight)"
LOG_FIELDS = ["date_et", "started_et", "finished_et", "outcome", "bravo_grid", "bravo_rows", "bravo_premieres",
              "bravo_changed", "tvmaze", "tvmaze_days_ok", "tvmaze_rows", "tvmaze_wwhl_rows", "tvmaze_changed",
              "needs_brent", "errors", "diff_items", "diff_tonight_tomorrow"]


def now_et():
    return dt.datetime.now(ET)


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def save(path, obj):
    with open(path + ".tmp", "w") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(path + ".tmp", path)


def changed(old_rows, new_rows, key):
    """How many rows were added, dropped or edited compared with the last snapshot."""
    o = {key(r): r for r in (old_rows or [])}
    n = {key(r): r for r in new_rows}
    return sum(1 for k in n if k not in o or o[k] != n[k]) + sum(1 for k in o if k not in n)


GRID_TRIES = 2
GRID_RETRY_WAIT_S = 20


def bravo_grid(errors):
    """Bravo's grid, or None. One bad read isn't the answer: on Dec 6, 2026 (9:29 AM) a read timed out that worked two hours
    later, so a failed read is tried once more. A first failure stays in errors even when the second try works."""
    for i in range(GRID_TRIES):
        if i:
            time.sleep(GRID_RETRY_WAIT_S)
        tried = []
        data = read_grid(tried)
        errors += [e if i == 0 else f"{e} (try {i + 1})" for e in tried]
        if data is not None:
            if i:
                errors.append(f"bravo_grid: try {i + 1} worked")
            return data
    return None


def read_grid(errors):
    try:
        r = subprocess.run(["node", "bravo_grid.js", "--all"], capture_output=True, text=True, timeout=240)
    except Exception as e:  # noqa: BLE001
        errors.append(f"bravo_grid: {type(e).__name__}: {e}")
        return None
    if r.returncode:
        msg = re.sub(r"\x1b\[[0-9;]*m", "", r.stderr or "").split("Call log:")[0]
        errors.append(" ".join(msg.split())[:300] or f"bravo_grid exited {r.returncode}")
        return None
    try:
        data = json.loads(r.stdout)
    except ValueError as e:
        errors.append(f"bravo_grid: bad JSON ({e})")
        return None
    if not data.get("rows"):
        errors.append("bravo_grid: page read but 0 rows")
        return None
    return data


def get_json(url, errors, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 429 and i < tries - 1:  # TVmaze rate limit: back off and retry
                time.sleep(5 * (i + 1))
                continue
            errors.append(f"tvmaze {url.split('?')[-1]}: HTTP {e.code}")
            return None
        except Exception as e:  # noqa: BLE001
            if i < tries - 1:
                time.sleep(3)
                continue
            errors.append(f"tvmaze {url.split('?')[-1]}: {type(e).__name__}: {e}")
            return None


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def tvmaze(today, errors):
    rows, days_ok = [], 0
    for i in range(DAYS):
        d = (today + dt.timedelta(days=i)).isoformat()
        items = get_json(f"https://api.tvmaze.com/schedule?country=US&date={d}", errors)
        time.sleep(0.7)  # stay well under TVmaze's 20 calls / 10 s limit
        if items is None:
            continue
        days_ok += 1
        for ep in items:
            show = ep.get("show") or {}
            if ((show.get("network") or {}).get("name") or "").lower() != "bravo":
                continue
            rows.append({
                "date": ep.get("airdate"), "time": ep.get("airtime") or None, "runtime": ep.get("runtime"),
                "show": show.get("name"), "season": ep.get("season"), "episode": ep.get("number"),
                # TVmaze's episode summary is left out on purpose (Dec 14, 2026): it is often the network's own text word for word,
                # this file is public on GitHub, and nothing reads it. Synopses are written from Bravo's grid or Peacock.
                "title": clean(ep.get("name")) or None, "url": ep.get("url"),
            })
    rows.sort(key=lambda r: ((r["date"] or "") + (r["time"] or ""), r["show"] or ""))
    return rows, days_ok


def reconcile_step(errors):
    """Compare the saved grid with data.js (reconcile.py) and write prefetch/diff.json. Never fails the prefetch."""
    try:
        r = subprocess.run([sys.executable, "reconcile.py"], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise RuntimeError((r.stderr or r.stdout).strip()[:300])
        d = load(f"{OUT}/diff.json") or {}
        return {"ok": True, "file": f"{OUT}/diff.json", "items": d.get("total"), "tonight_or_tomorrow": d.get("tonight_or_tomorrow"),
                "grid_read_at": d.get("grid_read_at")}
    except Exception as e:  # noqa: BLE001
        errors.append(f"reconcile: {e}")
        return {"ok": False, "file": None, "note": str(e)[:300]}


def main():
    os.makedirs(OUT, exist_ok=True)
    start = now_et()
    today = start.date()
    errors = []

    old_grid = load(f"{OUT}/bravo-grid.json")
    grid = bravo_grid(errors)
    grid_ok = grid is not None
    if grid_ok:
        grid["fetched_by"] = "GitHub Actions prefetch"
        save(f"{OUT}/bravo-grid.json", grid)
    grid_rows = grid["rows"] if grid_ok else []
    grid_changed = changed((old_grid or {}).get("rows"), grid_rows, lambda r: (r["date"], r["time"])) if grid_ok else 0

    old_tv = load(f"{OUT}/tvmaze-bravo.json")
    tv_rows, days_ok = tvmaze(today, errors)
    tv_state = "ok" if days_ok == DAYS else ("partial" if days_ok else "failed")
    if days_ok:
        save(f"{OUT}/tvmaze-bravo.json", {
            "source": "https://api.tvmaze.com/schedule?country=US", "license": "CC BY-SA 4.0 (https://www.tvmaze.com/api#licensing)",
            "attribution": "Data from TVmaze (https://www.tvmaze.com)", "use": "cross-check only; a TV listing, not Bravo's word",
            "read_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "days": [(today + dt.timedelta(days=i)).isoformat() for i in range(DAYS)], "days_ok": days_ok, "rows": tv_rows,
        })
    tv_changed = changed((old_tv or {}).get("rows"), tv_rows, lambda r: (r["date"], r["time"], r["show"])) if days_ok else 0
    wwhl = sum(1 for r in tv_rows if "watch what happens" in (r["show"] or "").lower())

    outcome = "ok" if grid_ok and tv_state == "ok" else ("failed" if not grid_ok and not days_ok else "partial")
    end = now_et()
    status = {
        "date_et": today.isoformat(), "finished_et": end.isoformat(timespec="seconds"), "outcome": outcome,
        "bravo_grid": {"ok": grid_ok, "rows": len(grid_rows), "premieres": sum(1 for r in grid_rows if r.get("premiere")),
                       "tabs": (grid or {}).get("tabs", []), "page_copy": (grid or {}).get("page_copy"),
                       "not_listed_yet": (grid or {}).get("not_listed_yet", []), "file": f"{OUT}/bravo-grid.json" if grid_ok else None,
                       "note": None if grid_ok else "not read by this run; bravo-grid.json (if any) is from an earlier run, check its read_at"},
        "tvmaze": {"state": tv_state, "days_ok": days_ok, "rows": len(tv_rows), "wwhl_rows": wwhl,
                   "file": f"{OUT}/tvmaze-bravo.json" if days_ok else None},
        "errors": errors,
        "how_to_use": "Freshness goes by bravo-grid.json's read_at, not date_et. Read within the last 36 hours: it is Bravo's own "
                      "schedule (cite https://www.bravotv.com/schedule); rows with premiere=true are new episodes. Tonight's rows "
                      "come from this read too: never open bravotv.com to re-check them. Older than 36 hours: cross-check only. "
                      "The daily refresh starts a fresh run itself (workflow_dispatch) before reading this. tvmaze-bravo.json is a TV "
                      "listing for cross-checks and WWHL guest hints only, under the same 36-hour rule; Bravo wins when they disagree. "
                      "diff.json (reconcile.py) lists every place data.js differs from this grid: apply each item or record why not.",
    }
    status["diff"] = reconcile_step(errors)
    save(f"{OUT}/status.json", status)

    log = f"{OUT}/run-log.csv"
    new = not os.path.exists(log)
    with open(log, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            "date_et": today.isoformat(), "started_et": start.strftime("%H:%M"), "finished_et": end.strftime("%H:%M"),
            "outcome": outcome, "bravo_grid": "ok" if grid_ok else "failed", "bravo_rows": len(grid_rows),
            "bravo_premieres": status["bravo_grid"]["premieres"], "bravo_changed": grid_changed,
            "tvmaze": tv_state, "tvmaze_days_ok": days_ok, "tvmaze_rows": len(tv_rows), "tvmaze_wwhl_rows": wwhl,
            "tvmaze_changed": tv_changed, "needs_brent": "yes" if outcome == "failed" else "no",
            "errors": " | ".join(errors)[:500],
            "diff_items": status["diff"].get("items", ""), "diff_tonight_tomorrow": status["diff"].get("tonight_or_tomorrow", ""),
        })
    print(json.dumps({k: status[k] for k in ("outcome", "bravo_grid", "tvmaze", "errors")}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
