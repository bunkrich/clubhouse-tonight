#!/usr/bin/env python3
"""Same-day updates: Bravo changed tonight's or tomorrow's schedule after the morning refresh, so fix the site now.

The Schedule prefetch workflow runs this after a daytime read of Bravo's grid (its same-day job). No AI and no network. It uses
the morning's own code, apply_grid.py, with the same checks, undo rule and guards, and looks only at tonight and tomorrow.
Everything further out waits for the morning refresh, which also writes the synopsis and the "what changed" line.

It publishes nothing unless all of this is true:
  - START has come (Brent's build freeze: until Jan 1, 2027 only the daily refresh may build);
  - this morning's refresh shipped (UPDATED in data.js is today) and Bravo's grid was read today;
  - every open difference for tonight and tomorrow could be applied. A row Bravo took off, an unknown show or a grid whose times
    all moved together needs a person, so nothing is changed and Brent gets an alert;
  - fewer than MAX_PER_DAY same-day updates went out today (each one is a Netlify build);
  - build.py passes, with every check, and each changed fact has its row in logs/source-ledger.csv.
Otherwise it puts every file it touched back.

Writes --out as JSON on one line: {"result", "title", "summary", "needs_brent"}. result is:
  nothing   no open difference for tonight or tomorrow, or it isn't time yet (summary says which)
  held      there is one, but a person has to look (needs_brent = yes)
  ready     the site is rebuilt in the working tree; the workflow commits and pushes it
"""
import argparse, csv, datetime as dt, io, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import apply_grid, reconcile  # noqa: E402

START = "2027-01-01"
MAX_PER_DAY = 2
APPLY_LOG, LEDGER = "logs/grid-apply-log.csv", "logs/source-ledger.csv"
TAG = "same-day update"            # how its rows in grid-apply-log.csv start their reason (the cap and the morning run read it)
SOURCE_URL = "https://www.bravotv.com/schedule"
FACT = {"time": "episode_time", "runtime": "runtime", "episode_number": "episode_number", "title": "episode_title",
        "missing_episode": "episode_added", "wwhl_time": "wwhl_airtime", "wwhl_number": "wwhl_episode_number",
        "wwhl_runtime": "runtime", "wwhl_missing": "wwhl_airtime"}


def read(root, path):
    try:
        with open(os.path.join(root, path), encoding="utf-8", newline="") as f:
            return f.read()
    except OSError:
        return ""


def updates_today(log_text, today):
    """How many same-day updates went out today: each one stamps its rows with its own time."""
    return len({m.group(1) for r in csv.reader(io.StringIO(log_text))
                if len(r) > 6 and r[0] == today and (m := re.match(TAG + r" (\d\d:\d\d) ET", r[6]))})


def words(r):
    """One log row in plain words: 'RHOP Jan 3: time 20:00 -> 21:00'."""
    parts = r["item"].split("|")
    d = dt.date.fromisoformat(parts[1])
    show = parts[2] if len(parts) > 2 else "WWHL"
    change = f"{r['from']} -> {r['to']}" if r["from"] and r["to"] else r["to"] or f"{r['from']} is no longer on Bravo's grid"
    return f"{show} {d.strftime('%b')} {d.day}: {r['kind'].replace('wwhl_', '').replace('_', ' ')} {change}"


def ledger_line(r, today):
    parts = r["item"].split("|")
    q = lambda s: '"' + str(s).replace('"', '""') + '"'  # noqa: E731
    return ",".join([today, FACT[r["kind"]], parts[2] if len(parts) > 2 else "WWHL", parts[1], q(r["to"]), "bravo_schedule", q(SOURCE_URL), "ok"])


def append(root, path, text):
    old = read(root, path)
    with open(os.path.join(root, path), "a", encoding="utf-8", newline="") as f:
        f.write(("" if not old or old.endswith("\n") else "\n") + text)


def build(root):
    """Build the site, then check that every changed fact has a source row. Returns '' or what went wrong."""
    for cmd in (["build.py"], ["logcheck.py", "--ledger"]):
        r = subprocess.run([sys.executable, *cmd], cwd=root, capture_output=True, text=True, timeout=600)
        print(r.stdout + r.stderr)
        # logcheck --ledger exits 0 when it could not run, on purpose for the morning run; here only its "ok" counts
        if r.returncode or (cmd[0] == "logcheck.py" and "ledger ok" not in r.stdout):
            return f"{cmd[0]} stopped: " + " ".join((r.stderr.strip() or r.stdout.strip()).split())[-250:]
    return ""


def run(root, now, start=START, build=build):
    def out(result, summary, title="", needs="no"):
        return {"result": result, "title": title, "summary": summary, "needs_brent": needs}

    et = now.astimezone(reconcile._eastern())
    today = et.date().isoformat()
    if today < start:
        return out("nothing", f"same-day updates start {start}")
    data_text = read(root, "data.js")
    m = re.search(r'^const UPDATED\s*=\s*"(\d{4}-\d{2}-\d{2})"', data_text, re.M)
    if not m or m.group(1) != today:
        return out("nothing", "this morning's refresh hasn't shipped: it applies the grid itself")
    try:
        grid = json.loads(read(root, "prefetch/bravo-grid.json"))
        checked = json.loads(read(root, "checked.json"))
        read_today = reconcile.read_date_et(grid["read_at"]) == today
    except (ValueError, KeyError, TypeError, AttributeError) as ex:
        return out("held", f"a data file can't be read ({type(ex).__name__}): nothing changed", needs="yes")
    if not read_today:
        return out("nothing", "Bravo's grid wasn't read today")

    path = os.path.join(root, "data.js")
    results, text = apply_grid.run(grid, path, checked, today, now, dry_run=True, only=lambda it: it["tonight_or_tomorrow"])
    rows = [r for r in results if "|" in r["item"] and r["result"] != "left"]
    if not rows:
        return out("nothing", "tonight and tomorrow match Bravo's grid")
    stuck = [r for r in rows if r["result"] != "applied"]
    if stuck:
        return out("held", "Bravo's schedule changed and the site still shows the old one. " +
                   "; ".join(f"{words(r)} ({r['reason']})" for r in stuck), needs="yes")
    what = "; ".join(words(r) for r in rows)
    if updates_today(read(root, APPLY_LOG), today) >= MAX_PER_DAY:
        return out("held", f"{MAX_PER_DAY} same-day updates already went out today, so this one waits for the morning: {what}", needs="yes")

    for r in rows:
        r["reason"] = f"{TAG} {et.strftime('%H:%M')} ET: {r['reason']}"
    before = {p: read(root, p) for p in ("data.js", APPLY_LOG, LEDGER)}
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    apply_grid.append_log(os.path.join(root, APPLY_LOG), rows)
    append(root, LEDGER, "".join(ledger_line(r, today) + "\n" for r in rows))
    try:
        problem = build(root)
    except (OSError, subprocess.SubprocessError) as ex:
        problem = f"the build didn't finish ({type(ex).__name__})"
    if problem:
        for p, t in before.items():
            with open(os.path.join(root, p), "w", encoding="utf-8", newline="") as f:
                f.write(t)
        return out("held", f"Not published: {what}. {problem}", needs="yes")
    return out("ready", what, title=f"Same-day update {today}: {what if len(what) <= 160 else what[:159] + chr(0x2026)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    res = run(ROOT, dt.datetime.now(dt.timezone.utc))
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps(res, ensure_ascii=False) + "\n")
    print(json.dumps(res, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
