"""Episode archive (history.json).

data.js only keeps the last 8 days of aired episodes, so every build copies aired rows into history.json
and never deletes them. Show pages read it for their "Season N So Far" list and WWHL's past guests.
history.json is committed with the build output. It is data, not a generated page: to fix a mistake in an
archived row, edit history.json directly (a row still in data.js is simply refreshed from data.js).

Format (one row per line so diffs stay readable):
  episodes: EPISODES rows exactly as in data.js [date, time, show, "S E · title · note", status, synopsis,
            peacock, peacockEpisodeUrl, runtime]
  wwhl:     {"<viewing night>": {"ep": 192, "at": "YYYY-MM-DD HH:MM", "st": "ok", "guests": "A & B", "gst": "li"}}
            st = how sure the airtime is; gst = how sure the guests are (they are confirmed separately)
  sources:  {"RHONY S16": "where rows not copied from data.js were verified (two sources each)"}
Backfilled rows leave the time blank unless it was confirmed for that exact episode (an evergreen "airs Tuesdays at
8" can't be trusted for a holiday week).
"""
import json, os, re, sys

PATH = "history.json"
ABOUT = ("Every Bravo episode and WWHL night Clubhouse Tonight has listed, kept after it leaves the 7-day schedule. "
         "Tracked daily since November 2026; earlier episodes of the current seasons were added from Peacock and TV listings "
         "(see sources). Times are Eastern; a blank time means it wasn't confirmed for that episode. https://clubhousetonight.com")


EP = re.compile(r"S(\d+) E(\d+(?:[–-]\d+)?)")


def key(row):
    """Show + season/episode, so a corrected air date replaces the old row instead of adding a second one.
    A row with no episode number yet ("S7 · new episode, number not posted yet") is keyed by show + air date."""
    m = EP.match(row[3])
    return f"{row[2]}|S{m.group(1)}E{m.group(2)}" if m else f"{row[2]}|{row[0]}"


def numbered(row):
    return bool(EP.match(row[3]))


def _same_airing(a, b):
    """The same show on the same night, at the same time when both times are known."""
    return a[2] == b[2] and a[0] == b[0] and (not a[1] or not b[1] or a[1] == b[1])


def fold(rows, x):
    """Fold row x into rows (key -> row) the way the archive does, and return rows.

    Dec 26, 2026 (audit DATA-07): the key comes from the label, so a row archived before its number was posted
    ("S7 · new episode, number not posted yet", keyed by date) and the same row once data.js fills the number in
    ("S7 E16 · ...", keyed by episode) used to become two rows for good. Now the numbered row takes the unnumbered
    one's place, and an unnumbered row for an airing already numbered is merged into it, keeping the number."""
    k = key(x)
    if numbered(x):
        for kk in [kk for kk, r in rows.items() if not numbered(r) and _same_airing(r, x)]:
            old = rows.pop(kk)
            rows[k] = merge_row(merge_row(old, rows[k]) if k in rows else old, x)
            return rows
    else:
        twins = [kk for kk, r in rows.items() if numbered(r) and _same_airing(r, x)]
        if len(twins) == 1:
            r = rows[twins[0]]
            rows[twins[0]] = merge_row(r, x[:3] + [r[3]] + list(x[4:]))
            return rows
    rows[k] = merge_row(rows[k], x) if k in rows else list(x)
    return rows


RANK = {"ok": 3, "chk": 2, "li": 1, "rep": 0}


def merge_row(old, new):
    """Newer data wins, but an empty field never wipes one that was already filled in. A status downgrade
    (e.g. ok -> li) is allowed, because data.js is the live, checked source, but it is reported, never silent."""
    out = list(old)
    if len(old) > 4 and len(new) > 4 and RANK.get(new[4], 0) < RANK.get(old[4], 0):
        print(f"WARNING history: {old[2]} {old[3].split(' · ')[0]} status {old[4]} -> {new[4]} (data.js changed it)", file=sys.stderr)
    for i, v in enumerate(new):
        if i >= len(out):
            out.append(v)
        elif v not in (None, ""):
            out[i] = v
    while len(out) > 5 and out[-1] in (None, ""):
        out.pop()
    return out


class ArchiveError(SystemExit):
    pass


def load():
    """The archive must exist and look right. A missing, empty or malformed history.json stops the build instead of
    being treated as a first run (that would silently replace the whole archive with the last 8 days).
    Starting a brand-new archive is a one-time, explicit step: HISTORY_INIT=1 python3 build.py"""
    init = os.environ.get("HISTORY_INIT") == "1"
    try:
        h = json.load(open(PATH))
    except FileNotFoundError:
        if not init:
            raise ArchiveError("build stopped: history.json is missing. Restore it from git (git checkout -- history.json); "
                               "only for a brand-new archive run HISTORY_INIT=1 python3 build.py")
        h = {}
    except ValueError as ex:
        raise ArchiveError(f"build stopped: history.json is not valid JSON ({ex}). Restore it from git.")
    if not isinstance(h, dict) or not isinstance(h.get("episodes", []), list) or not isinstance(h.get("wwhl", {}), dict):
        raise ArchiveError("build stopped: history.json has the wrong shape (needs an episodes list and a wwhl object). Restore it from git.")
    if not init and not h.get("episodes") and not h.get("wwhl"):
        raise ArchiveError("build stopped: history.json is empty. Restore it from git (an empty archive would wipe the episode history).")
    eps = h.get("episodes", [])
    bad = [r for r in eps if not (isinstance(r, list) and len(r) >= 5 and all(isinstance(r[i], str) for i in (0, 2, 3)))]
    if bad:
        raise ArchiveError(f"build stopped: history.json has {len(bad)} malformed episode row(s), e.g. {bad[0]!r}")
    keys = [key(r) for r in eps]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ArchiveError(f"build stopped: history.json lists the same episode twice: {', '.join(dup)}. Merge those rows by hand.")
    return {"about": ABOUT, "episodes": eps, "wwhl": h.get("wwhl", {}), "sources": h.get("sources", {})}


def lost(old, new):
    """Episodes / WWHL nights / filled-in fields in archive old that are missing from archive new (should always be empty)."""
    out = []
    nk = {key(r): r for r in new.get("episodes", [])}
    for r in old.get("episodes", []):
        k = key(r)
        if k not in nk and not numbered(r):   # its number was filled in: the numbered row carries it now (DATA-07)
            took = [n for n in new.get("episodes", []) if numbered(n) and _same_airing(n, r)]
            if len(took) == 1:
                n = took[0]
                out += [f"{k} field {i}" for i, v in enumerate(r) if i != 3 and v not in (None, "") and (i >= len(n) or n[i] in (None, ""))]
                continue
        if k not in nk:
            out.append(f"episode {k}")
        else:
            out += [f"{k} field {i}" for i, v in enumerate(r) if v not in (None, "") and (i >= len(nk[k]) or nk[k][i] in (None, ""))]
    for night, n in old.get("wwhl", {}).items():
        m = new.get("wwhl", {}).get(night)
        if m is None:
            out.append(f"WWHL night {night}")
        else:
            out += [f"WWHL {night} {f}" for f, v in n.items() if v not in (None, "") and m.get(f) in (None, "")]
    return out


def dump(h):
    """Stable, line-per-row JSON so the daily commit only shows the rows that changed."""
    j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    eps = ",\n".join(j(r) for r in h["episodes"])
    ww = ",\n".join(f"{j(k)}:{j(h['wwhl'][k])}" for k in sorted(h["wwhl"]))
    src = ",\n".join(f"{j(k)}:{j(h['sources'][k])}" for k in sorted(h.get("sources", {})))
    return f'{{"about":{j(h["about"])},\n"episodes":[\n{eps}\n],\n"wwhl":{{\n{ww}\n}},\n"sources":{{\n{src}\n}}}}\n'


def add(h, c, before):
    """Fold the aired rows of one data.js (dict from showpages.load) into archive h. before = first TV day not yet aired."""
    rows = {key(r): r for r in h["episodes"]}
    for r in c.get("EPISODES", []):
        if r[0] < before:
            fold(rows, r)
    h["episodes"] = sorted(rows.values(), key=lambda r: (r[0], r[1] or "", r[2]))
    w = c.get("WWHL", {})
    for night, a in (w.get("airings") or {}).items():  # only Bravo's real airtimes (no invented default times)
        if night < before:
            n = h["wwhl"].setdefault(night, {})
            n.update({"ep": a[0], "at": a[1], "st": a[2]})
            if len(a) > 3 and a[3]:
                n["mins"] = a[3]
    for night, g in (w.get("guests") or {}).items():
        if night < before and g and g[0]:
            n = h["wwhl"].setdefault(night, {})
            n["guests"] = g[0]
            n["gst"] = g[1]  # guest confidence, kept apart from the airtime's st
    return h


def update(c, today):
    """Called by showpages.run on every build. Returns the archive (with today's data.js folded in)."""
    before = load()
    h = add(json.loads(json.dumps(before)), c, today)
    gone = lost(before, h)
    if gone:
        raise ArchiveError("build stopped: the archive would lose " + ", ".join(gone[:10]) + (" ..." if len(gone) > 10 else ""))
    out = dump(h)
    try:
        same = open(PATH).read() == out
    except FileNotFoundError:
        same = False
    if not same:
        tmp = PATH + ".tmp"
        with open(tmp, "w") as f:  # write a temp file, then swap it in, so an interrupted build never leaves half a file
            f.write(out)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, PATH)
    return h
