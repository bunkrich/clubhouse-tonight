"""The bundle rules, V01 to V20 (PLAN 5.2).

Every public output must describe the same week from the same data: the homepage (rendered by the build, PLAN 4.4),
schedule.json, tonight.txt, the show pages and the archive. v1 kept these rules inside validate.py. They are the same
rules here, in the same order, with the same messages, each tagged with its ID so it can be tested by itself
(tests/test_bundle.py breaks one thing per rule and proves the rule fires).

validate.py is still the gate build.py calls. It runs these, then the append-only log check (N21).

check(stage, root) -> (problems, finished)
    problems   [("V07", "schedule.json updated 2026-12-07 but data.js says 2026-12-08"), ...] in the order v1 printed them
    finished   False when v1 stopped at that point (a missing homepage, an unreadable schedule.json, no days), because
               nothing after it can be judged. validate.py then stops too, exactly as v1 did.

Two rules differ from v1's: V01 is stricter (see the note on it below), and V04 counts the homepage with the shared
CSS and JS it links, now that they are separate files (D-13). Every other rule is unchanged.
No rule may be dropped, loosened or skipped to get a build through (PLAN 2.1.8). A change to a rule is listed in the PR.
"""
import datetime as dt
import gzip
import json
import os
import re
import subprocess

from src.data import loader

from . import output

SECTIONS = ["upd", "days", "lu", "prem", "stack", "covered"]   # the homepage parts that are baked into the HTML
HOME_BUDGET = {"index.html": 43_000}   # bytes after gzip, the page with its shared CSS and JS; raise only on purpose (Brent raised it from 36,000 on Dec 7, 2026, and from 42,000 on Dec 30)
PAGE_BUDGET = 12_000                   # every other page in the site's root
IDS = ["V%02d" % i for i in range(1, 21)]


def _read(stage, name):
    with open(os.path.join(stage, name), encoding="utf-8") as f:
        return f.read()


def _gz(text):
    return len(gzip.compress(text.encode(), 9))


def check(stage, root):
    p = []
    add = lambda rule, msg: p.append((rule, msg))
    rd = lambda name: _read(stage, name)
    c = loader.data(stage)   # the one loader (PLAN 4.2); v1 read data.js here through showpages.load()

    # 1. homepage: every build-rendered section filled, build id matches version.txt
    try:
        idx = rd("index.html")
        for i in SECTIONS:
            # Tightened in v2 (Dec 9, 2026). v1's pattern ended in "\s*\S", and the section's own closing tag counted as
            # that \S, so an unfilled <div id="days"></div> passed: the rule only noticed a section that was missing
            # altogether. (v1's build stops earlier in that case, gates B4 and B5, so nothing shipped empty.) The
            # lookahead makes the rule do what its message says: the placeholder must hold something.
            if not re.search(r'<(\w+)\b[^>]*\bid="%s"[^>]*>\s*(?!</\1>)\S' % re.escape(i), idx):
                add("V01", f'index.html: pre-rendered section "{i}" is empty')
        ver = rd("version.txt").strip()
        if not ver or ver not in idx:
            add("V02", "index.html and version.txt disagree on the build id")
    except OSError as ex:
        add("V03", f"missing output: {ex.filename}")
        return p, False

    # 1b. size budget (Brent wants it fast, not bloated): compressed size of what a phone downloads
    # v2 (Phase 2): the homepage's styles and scripts moved out of the page into shared files, so the count is the
    # HTML plus every stylesheet and script of the site's own that it links (D-13). The budget is the same number.
    for f, cap in HOME_BUDGET.items():
        gz, parts = output.home_weight(stage)
        if gz > cap:
            more = " with the CSS and JS it links (" + ", ".join(f"{x} {n:,}" for x, n in parts[1:]) + ")" if parts[1:] else ""
            add("V04", f"{f} is {gz:,} bytes compressed{more}, over its {cap:,} budget: trim something before adding more")
    for f in os.listdir(stage):
        if f.endswith(".html") and not f.startswith(".") and not f.endswith(".tpl.html") and f not in HOME_BUDGET and f not in ("widget.html", "template.html"):
            gz = _gz(rd(f))
            if gz > PAGE_BUDGET:
                add("V05", f"{f} is {gz:,} bytes compressed, over the 12,000 page budget")

    # 2. schedule.json: today's date, 7 nights, and every listed episode in that window
    try:
        sj = json.loads(rd("schedule.json"))
    except (OSError, ValueError) as ex:
        add("V06", f"schedule.json unreadable: {ex}")
        return p, False
    if sj.get("updated") != c.get("UPDATED"):
        add("V07", f'schedule.json updated {sj.get("updated")} but data.js says {c.get("UPDATED")}')
    days = {d["date"]: d for d in sj.get("days", [])}
    if len(sj.get("days", [])) < 2:
        add("V08", "schedule.json has no days")
        return p, False
    today = sj["days"][1]["date"]
    week = [(dt.date.fromisoformat(today) + dt.timedelta(days=i)).isoformat() for i in range(7)]
    for d in week:
        if d not in days:
            add("V09", f"schedule.json is missing {d}")
    for e in c["EPISODES"]:
        if e[0] in week and e[0] in days:
            code = e[3].split(" · ")[0]
            if not any(x["show"] == e[2] and x["title"].split(" · ")[0] == code for x in days[e[0]]["bravo"]):
                add("V10", f"schedule.json {e[0]} is missing {e[2]} {code}")
    for night, a in (c["WWHL"].get("airings") or {}).items():
        if night in week and night in days and not any(x["show"] == "WWHL" for x in days[night]["bravo"]):
            add("V11", f"schedule.json {night} is missing WWHL")

    # 3. tonight.txt: same date and the same episodes
    try:
        tt = rd("tonight.txt")
        if c.get("UPDATED") not in tt and dt.date.fromisoformat(c["UPDATED"]).strftime("%b") not in tt:
            add("V12", "tonight.txt doesn't carry today's update date")
        for e in c["EPISODES"]:
            if e[0] in week and e[3].split(" · ")[0] not in tt and (len(e[3].split(" · ")) < 2 or e[3].split(" · ")[1] not in tt):
                add("V13", f"tonight.txt is missing {e[2]} {e[3].split(' · ')[0]} ({e[0]})")
    except OSError:
        add("V14", "tonight.txt missing")

    # 4. show pages: every page the build says it made exists and is in the sitemap
    try:
        pages = json.loads(rd("showpages.json"))
        sm = rd("sitemap.xml")
        for pg in pages:
            if not os.path.exists(os.path.join(stage, pg + ".html")):
                add("V15", f"{pg}.html missing")
            if f"/{pg}<" not in sm:
                add("V16", f"sitemap.xml is missing /{pg}")
        if not os.path.exists(os.path.join(stage, "holiday-schedule.html")) or "/holiday-schedule<" not in sm:
            add("V17", "holiday-schedule.html missing or not in sitemap.xml")
    except (OSError, ValueError) as ex:
        add("V18", f"showpages.json / sitemap.xml unreadable: {ex}")

    # 5. archive: nothing lost compared with the working copy and the last commit
    import history   # history.lost() is the archive's own "what would go missing" rule (H7); the stage holds the same file
    new = json.loads(rd("history.json"))
    olds = []
    try:
        with open(os.path.join(root, "history.json")) as f:
            olds.append(("V19", "working copy", json.load(f)))
    except (OSError, ValueError):
        pass
    try:
        out = subprocess.run(["git", "show", "HEAD:history.json"], cwd=root, capture_output=True, text=True)
        if out.returncode == 0:
            olds.append(("V20", "last commit", json.loads(out.stdout)))
    except (OSError, ValueError):
        pass
    for rule, label, old in olds:
        gone = history.lost(old, new)
        if gone:
            add(rule, f"history.json would lose (vs {label}): " + ", ".join(gone[:8]) + (" ..." if len(gone) > 8 else ""))
    return p, True
