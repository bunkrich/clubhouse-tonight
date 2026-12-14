#!/usr/bin/env python3
"""Site accuracy: after a night has aired, compare what the site said with Bravo's own listing for that night.

No AI and no network: it only reads this repo's git history. For each finished night it takes
  - the site: data.js as it stood on main at 8:00 PM ET that night (what a visitor saw before the shows), and
  - Bravo:    the first saved grid (prefetch/bravo-grid.json) read after the night ended at 6:00 AM ET that still has the
              night's own date tab, so the whole evening is in it.
reconcile.py, the comparison the morning run already uses, finds the differences. One row per night goes in
logs/accuracy-log.csv (append-only; the columns are explained in logs/README.md).

What it can't see: the grid is Bravo's schedule, not a recording of what went out, so a last-minute change Bravo never wrote
into its schedule is invisible. WWHL guests and Peacock links aren't on the grid and aren't scored.

  outcome     scored      at least one new episode or WWHL that night, on the site or on Bravo's grid
              quiet       nothing new that night on either side (no percentage)
              not_scored  no grid read after the night ended still listed it; the note says so, and it is never guessed

Run by .github/workflows/accuracy.yml after each daily refresh.
  python3 .github/accuracy.py                      # score every finished night that has no row yet
  python3 .github/accuracy.py --from 2026-12-03    # where to start when the log is empty
  python3 .github/accuracy.py --dry-run            # print the rows, write nothing
  python3 .github/accuracy.py --summary            # totals so far
"""
import argparse, csv, datetime as dt, json, os, subprocess, sys, tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import reconcile  # noqa: E402

ET = ZoneInfo("America/New_York")
LOG = "logs/accuracy-log.csv"
HEADER = ["night", "site_commit", "site_updated_et", "grid_read_et", "outcome", "airings", "right", "pct_right", "missing", "extra",
          "wrong_time", "wrong_episode", "wrong_title", "wrong_runtime", "changed_late", "left_off", "misses", "note"]
COLUMN = {"missing_episode": "missing", "wwhl_missing": "missing", "extra_episode": "extra", "wwhl_extra": "extra",
          "time": "wrong_time", "wwhl_time": "wrong_time", "episode_number": "wrong_episode", "wwhl_number": "wrong_episode",
          "title": "wrong_title", "runtime": "wrong_runtime", "wwhl_runtime": "wrong_runtime"}
WAIT_DAYS = 3  # how long a night may wait for a grid read after it ended before it is logged as not_scored


def parse(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(ET)


def at(night, hour, days=0):
    d = dt.date.fromisoformat(night) + dt.timedelta(days=days)
    return dt.datetime(d.year, d.month, d.day, hour, tzinfo=ET)


def next_night(night):
    return (dt.date.fromisoformat(night) + dt.timedelta(days=1)).isoformat()


class History:
    """data.js, checked.json and the saved grids, as main had them at any moment."""

    def __init__(self, root=ROOT, ref="HEAD"):
        self.root, self.ref, self.cache = root, ref, {}

    def git(self, *args):
        r = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise RuntimeError(f"git {args[0]} failed: {r.stderr.strip()[:200]}")
        return r.stdout

    def commits(self, path):
        """[(commit, when it landed, ET)], oldest first."""
        if path not in self.cache:
            lines = self.git("log", "--first-parent", "--reverse", "--format=%h|%cI", self.ref, "--", path).splitlines()
            self.cache[path] = [(c, parse(t)) for c, t in (l.split("|") for l in lines)]
        return self.cache[path]

    def site_at(self, moment):
        """(commit, when, data, decisions) of the newest data.js at that moment, or None."""
        past = [x for x in self.commits("data.js") if x[1] <= moment]
        if not past:
            return None
        commit, when = past[-1]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "data.js")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.git("show", f"{commit}:data.js"))
            data = reconcile.load_data(path)
        try:
            decisions = json.loads(self.git("show", f"{commit}:checked.json")).get("decisions", {})
        except (RuntimeError, ValueError):
            decisions = {}  # checked.json is from Dec 6, 2026
        return commit, when, data, decisions

    def grids(self):
        """[(read at, ET, grid)], oldest read first."""
        if "grids" not in self.cache:
            out = []
            for commit, _ in self.commits("prefetch/bravo-grid.json"):
                try:
                    g = json.loads(self.git("show", f"{commit}:prefetch/bravo-grid.json"))
                    out.append((parse(g["read_at"]), g))
                except (RuntimeError, ValueError, KeyError, AttributeError):
                    continue  # a snapshot that can't be read is no evidence either way
            self.cache["grids"] = sorted(out, key=lambda x: x[0])
        return self.cache["grids"]


def grid_after(grids, night):
    """The first read after the night ended that still has the night's own tab. None if there isn't one (yet)."""
    return next(((t, g) for t, g in grids if t >= at(night, 6, 1) and night in (g.get("tabs") or [])), None)


def grid_before(grids, moment, night):
    past = [g for t, g in grids if t <= moment and any(r["night"] == night for r in g.get("rows", []))]
    return past[-1] if past else None


def differences(grid, data, night):
    return [i for i in reconcile.reconcile(grid, data, night)["items"] if i["night"] == night]


def airing_keys(data, night, items):
    """Every new episode and WWHL of the night that the site listed, plus the ones only Bravo listed."""
    keys = {f"EP|{night}|{e[2]}" for e in data["EPISODES"] if e[0] == night and e[2] not in reconcile.OUT_OF_SCOPE and e[2] != "WWHL"}
    if night in (data["WWHL"].get("airings") or {}):
        keys.add(f"WWHL|{night}")
    return keys | {i["key"] for i in items}


def short(v):
    if v is None:
        return "nothing"
    if isinstance(v, dict):
        return " ".join(str(v[k]) for k in ("time", "airtime", "title") if v.get(k)) or "listed"
    return str(v)


def score(night, site, after, before=None):
    """One log row (a dict). site = (commit, when, data, decisions); after = (read at, grid); before = the grid the site had."""
    commit, when, data, decisions = site
    read_at, grid = after
    items = differences(grid, data, night)
    left = [i for i in items if f"{i['key']}|{i['kind']}" in decisions]
    items = [i for i in items if i not in left]
    keys = airing_keys(data, night, items) - {i["key"] for i in left}
    wrong = {i["key"] for i in items}
    # A miss that wasn't there yet when the site was last compared with Bravo is Bravo changing its schedule later that day.
    known = {(i["key"], i["kind"], str(i["grid"])) for i in differences(before, data, night)} if before else None
    late = [i for i in items if known is not None and (i["key"], i["kind"], str(i["grid"])) not in known]
    row = dict.fromkeys(HEADER, "")
    row.update(night=night, site_commit=commit, site_updated_et=when.strftime("%Y-%m-%d %H:%M"), grid_read_et=read_at.strftime("%Y-%m-%d %H:%M"),
               outcome="scored" if keys else "quiet", airings=len(keys), right=len(keys - wrong),
               pct_right=f"{100 * len(keys - wrong) / len(keys):.1f}" if keys else "", changed_late=len(late), left_off=len(left))
    row.update({c: sum(1 for i in items if COLUMN.get(i["kind"]) == c) for c in dict.fromkeys(COLUMN.values())})
    row["misses"] = "; ".join(f"{i['key'].split('|', 2)[-1] if i['key'].startswith('EP') else 'WWHL'}: {i['kind']}, site {short(i['site'])}, "
                              f"Bravo {short(i['grid'])}" + (" (Bravo changed it later)" if i in late else "") for i in items)
    if left:
        row["note"] = "left off the site on purpose: " + ", ".join(i["key"].split("|", 2)[-1] for i in left)
    return row


def new_rows(history, start, now, note=""):
    """Rows for every finished night from start on, in order. Stops at a night that may still get its grid read."""
    out, night = [], start
    while at(night, 6, 1) <= now:
        site = history.site_at(at(night, 20))
        after = grid_after(history.grids(), night)
        if site and after:
            row = score(night, site, after, grid_before(history.grids(), at(night, 20), night))
        elif site and now < at(night, 6, 1 + WAIT_DAYS):
            break
        else:
            row = dict.fromkeys(HEADER, "")
            row.update(night=night, outcome="not_scored",
                       note="no grid read after the night ended still listed it" if site else "no data.js that old")
        if note:
            row["note"] = "; ".join(x for x in (row["note"], note) if x)
        out.append(row)
        night = next_night(night)
    return out


def read_log(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except OSError:
        return []


def append(path, rows):
    fresh = not os.path.exists(path)
    with open(path, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n")
        if fresh:
            w.writeheader()
        w.writerows(rows)


def summary(rows):
    scored = [r for r in rows if r["outcome"] == "scored"]
    n, ok = sum(int(r["airings"]) for r in scored), sum(int(r["right"]) for r in scored)
    text = f"{len(rows)} nights logged: {len(scored)} scored, {sum(r['outcome'] == 'quiet' for r in rows)} quiet, " \
           f"{sum(r['outcome'] == 'not_scored' for r in rows)} not scored. "
    return text + (f"{ok} of {n} airings right ({100 * ok / n:.1f}%)." if n else "Nothing to score yet.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--from", dest="start", help="first night to score when the log is empty (YYYY-MM-DD)")
    ap.add_argument("--now", help="ISO time with an offset (tests)")
    ap.add_argument("--note", default="", help="added to the note of every new row (the backfill used it)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--summary", action="store_true")
    a = ap.parse_args(argv)
    path = os.path.join(a.root, LOG)
    rows = read_log(path)
    if a.summary:
        print(summary(rows))
        return 0
    now = parse(a.now) if a.now else dt.datetime.now(ET)
    start = next_night(rows[-1]["night"]) if rows else a.start or (now.date() - dt.timedelta(days=1)).isoformat()
    new = new_rows(History(a.root), start, now, a.note)
    for r in new:
        print(f"{r['night']}: {r['outcome']}" + (f", {r['right']} of {r['airings']} right" if r["outcome"] == "scored" else "")
              + (f" | {r['misses']}" if r["misses"] else "") + (f" | {r['note']}" if r["note"] else ""))
    if not new:
        print("no new night to score")
    elif not a.dry_run:
        append(path, new)
    print(summary(rows + [{k: str(v) for k, v in r.items()} for r in new]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
