"""Bundle check, run by build.py on the staged build before anything is copied back.

Every public output must describe the same week from the same data: the homepage (pre-rendered for search engines),
schedule.json, tonight.txt, the show pages and the archive. Returns a list of problems; empty = safe to publish.
"""
import json, os, re, subprocess, sys
import datetime as dt

IDS = ["upd", "days", "lu", "prem", "stack", "covered"]


def _data(base):
    """data.js as Python values (only the parts this check needs)."""
    sys.path.insert(0, base)
    try:
        import importlib, showpages
        importlib.reload(showpages)
        cwd = os.getcwd()
        os.chdir(base)
        try:
            return showpages.load()
        finally:
            os.chdir(cwd)
    finally:
        sys.path.pop(0)


def bundle(stage, root):
    p = []
    rd = lambda f: open(os.path.join(stage, f), encoding="utf-8").read()
    c = _data(stage)

    # 1. homepage: every pre-rendered section filled, build id matches version.txt
    try:
        idx = rd("index.html")
        for i in IDS:
            if not re.search(r'<(\w+)\b[^>]*\bid="%s"[^>]*>\s*\S' % re.escape(i), idx):
                p.append(f'index.html: pre-rendered section "{i}" is empty')
        ver = rd("version.txt").strip()
        if not ver or ver not in idx:
            p.append("index.html and version.txt disagree on the build id")
    except OSError as ex:
        p.append(f"missing output: {ex.filename}")
        return p

    # 1b. size budget (Brent wants it fast, not bloated): compressed size of what a phone downloads
    import gzip
    BUDGET = {"index.html": 43_000}  # bytes after gzip; raise only on purpose (Brent raised it from 36,000 on Dec 7, 2026, and from 42,000 on Dec 30)
    for f, cap in BUDGET.items():
        gz = len(gzip.compress(rd(f).encode(), 9))
        if gz > cap:
            p.append(f"{f} is {gz:,} bytes compressed, over its {cap:,} budget: trim something before adding more")
    for f in os.listdir(stage):
        if f.endswith(".html") and not f.startswith(".") and not f.endswith(".tpl.html") and f not in BUDGET and f not in ("widget.html", "template.html"):
            gz = len(gzip.compress(rd(f).encode(), 9))
            if gz > 12_000:
                p.append(f"{f} is {gz:,} bytes compressed, over the 12,000 page budget")

    # 2. schedule.json: today's date, 7 nights, and every listed episode in that window
    try:
        sj = json.loads(rd("schedule.json"))
    except (OSError, ValueError) as ex:
        return p + [f"schedule.json unreadable: {ex}"]
    if sj.get("updated") != c.get("UPDATED"):
        p.append(f'schedule.json updated {sj.get("updated")} but data.js says {c.get("UPDATED")}')
    days = {d["date"]: d for d in sj.get("days", [])}
    if len(sj.get("days", [])) < 2:
        return p + ["schedule.json has no days"]
    today = sj["days"][1]["date"]
    week = [(dt.date.fromisoformat(today) + dt.timedelta(days=i)).isoformat() for i in range(7)]
    for d in week:
        if d not in days:
            p.append(f"schedule.json is missing {d}")
    for e in c["EPISODES"]:
        if e[0] in week and e[0] in days:
            code = e[3].split(" · ")[0]
            if not any(x["show"] == e[2] and x["title"].split(" · ")[0] == code for x in days[e[0]]["bravo"]):
                p.append(f"schedule.json {e[0]} is missing {e[2]} {code}")
    for night, a in (c["WWHL"].get("airings") or {}).items():
        if night in week and night in days and not any(x["show"] == "WWHL" for x in days[night]["bravo"]):
            p.append(f"schedule.json {night} is missing WWHL")

    # 3. tonight.txt: same date and the same episodes
    try:
        tt = rd("tonight.txt")
        if c.get("UPDATED") not in tt and dt.date.fromisoformat(c["UPDATED"]).strftime("%b") not in tt:
            p.append("tonight.txt doesn't carry today's update date")
        for e in c["EPISODES"]:
            if e[0] in week and e[3].split(" · ")[0] not in tt and (len(e[3].split(" · ")) < 2 or e[3].split(" · ")[1] not in tt):
                p.append(f"tonight.txt is missing {e[2]} {e[3].split(' · ')[0]} ({e[0]})")
    except OSError:
        p.append("tonight.txt missing")

    # 4. show pages: every page the build says it made exists and is in the sitemap
    try:
        pages = json.loads(rd("showpages.json"))
        sm = rd("sitemap.xml")
        for pg in pages:
            if not os.path.exists(os.path.join(stage, pg + ".html")):
                p.append(f"{pg}.html missing")
            if f"/{pg}<" not in sm:
                p.append(f"sitemap.xml is missing /{pg}")
        if not os.path.exists(os.path.join(stage, "holiday-schedule.html")) or "/holiday-schedule<" not in sm:
            p.append("holiday-schedule.html missing or not in sitemap.xml")
    except (OSError, ValueError) as ex:
        p.append(f"showpages.json / sitemap.xml unreadable: {ex}")

    # 5. archive: nothing lost compared with the working copy and the last commit
    sys.path.insert(0, stage)
    try:
        import importlib, history
        importlib.reload(history)
        new = json.loads(rd("history.json"))
        olds = []
        try:
            olds.append(("working copy", json.load(open(os.path.join(root, "history.json")))))
        except (OSError, ValueError):
            pass
        try:
            out = subprocess.run(["git", "show", "HEAD:history.json"], cwd=root, capture_output=True, text=True)
            if out.returncode == 0:
                olds.append(("last commit", json.loads(out.stdout)))
        except (OSError, ValueError):
            pass
        for label, old in olds:
            gone = history.lost(old, new)
            if gone:
                p.append(f"history.json would lose (vs {label}): " + ", ".join(gone[:8]) + (" ..." if len(gone) > 8 else ""))
    finally:
        sys.path.pop(0)

    # 6. run logs are append-only (N21): nothing committed may be lost or changed (see logcheck.py)
    import logcheck
    p += logcheck.problems(root)
    return p


if __name__ == "__main__":
    probs = bundle(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ".")
    print("\n".join(probs) or "bundle ok")
    sys.exit(1 if probs else 0)
