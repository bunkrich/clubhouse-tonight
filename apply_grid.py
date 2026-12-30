#!/usr/bin/env python3
"""Apply Bravo's grid to data.js: the first step of the morning routine (Track P2, decision D-03).

reconcile.py lists every place data.js differs from Bravo's grid (prefetch/bravo-grid.json). This script applies the
grid-owned fixes itself, checks each one, and hands everything else to the AI with a written reason.

It may apply on its own:
  time, runtime, episode_number, title          (an existing EPISODES row)
  wwhl_number, wwhl_time, wwhl_runtime           (an existing WWHL airing)
  missing_episode                                (a new EPISODES row, only for a show the site already knows)
  wwhl_missing                                   (a new WWHL airing)
It never: deletes a row (extra_episode, wwhl_extra), adds a show the site doesn't know, writes a synopsis, touches
guests, Peacock links, news, statuses of existing rows or any wording. Those are handed over.

The undo rule: after each fix it reloads data.js, confirms that only the intended field changed, and runs the comparison
again. If anything else changed, or the difference is still there, it puts the file back and hands the item over.

Items already rejected in checked.json "decisions" ("<key>|<kind>": reason) are left alone.
Two plausibility guards hand items over instead of writing them (audit, Dec 23, 2026):
  - an episode number that would leave a gap in the season, which check.js stops on (C49). Bravo lists a slot it hasn't
    filled with a made-up number (RHOSLC S7 E50, title ".", which stopped the Dec 17 build);
  - every time change, when 3 or more on 2 or more nights moved by the same amount, or a grid has more than 4: a reader or
    time-zone fault is likelier than a real schedule change (DATA-03).
A grid older than 36 hours applies nothing. A grid not read today (ET) applies nothing for tonight or tomorrow:
those rows follow the no-fresh-grid ladder in docs/routines/daily.md.

Every item gets one row in logs/grid-apply-log.csv (append-only):
  date,item,kind,from,to,result,reason      result = applied | undone | handed_over | left

Usage:
  python3 apply_grid.py                    # the morning step: edits data.js, appends the log, prints a summary
  python3 apply_grid.py --dry-run          # show what it would do; changes nothing
  python3 apply_grid.py --today 2026-12-07 --now 2026-12-07T11:15:00Z --grid G --data D --checked C --log L   # tests/replays
Exit code 0 always when it ran (handed-over items are normal work for the AI); 2 if an input can't be read.
"""
import argparse, copy, csv, datetime as dt, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import reconcile  # noqa: E402

APPLY_KINDS = {"time", "runtime", "episode_number", "title", "wwhl_number", "wwhl_time", "wwhl_runtime",
               "missing_episode", "wwhl_missing"}
NEVER_KINDS = {"extra_episode": "never deletes a row: Bravo's grid has no new episode that night",
               "wwhl_extra": "never deletes a row: Bravo's grid has no new WWHL that night"}
MAX_GRID_AGE_H = 36
LOG_HEADER = ["date", "item", "kind", "from", "to", "result", "reason"]
TIME_KINDS = ("time", "wwhl_time")
SAME_SHIFT_ITEMS, SAME_SHIFT_NIGHTS, SAME_SHIFT_SHOWS = 3, 2, 2   # this many time changes, on this many nights, of this
                                                                # many shows, moved by the same amount
MAX_TIME_ITEMS = 4                          # more time changes than this in one grid


# ---------------------------------------------------------------- plausibility guards

def _shift_minutes(item):
    """How far a time item moves the airing, in minutes (None when a side isn't a time)."""
    try:
        if item["kind"] == "time":
            a, b = (dt.datetime.strptime(v, "%H:%M") for v in (item["site"], item["grid"]))
            return (int((b - a).total_seconds() // 60) + 720) % 1440 - 720
        a, b = (dt.datetime.strptime(v, "%Y-%m-%d %H:%M") for v in (item["site"], item["grid"]))
        return int((b - a).total_seconds() // 60)
    except (TypeError, ValueError):
        return None


def moved_together(items):
    """Why every time change in this grid is handed over, or None when they look like real changes.

    A grid whose times all moved together (an audit test moved each one 3 h earlier) was applied and published as
    Confirmed on every page and feed. Bravo moving one night, or one show on every night it airs (up to the
    MAX_TIME_ITEMS limit), still applies: a grid that moved as a whole moves several shows."""
    times = [it for it in items if it["kind"] in TIME_KINDS]
    if len(times) > MAX_TIME_ITEMS:
        return (f"grid times moved together: {len(times)} time changes in one grid (more than {MAX_TIME_ITEMS}); "
                "check the grid before applying")
    nights, shows = {}, {}
    for it in times:
        m = _shift_minutes(it)
        if m:
            nights.setdefault(m, []).append(it["night"])
            shows.setdefault(m, set()).add(it["key"].split("|")[2] if it["key"].startswith("EP|") else "WWHL")
    for m, ns in sorted(nights.items()):
        if len(ns) >= SAME_SHIFT_ITEMS and len(set(ns)) >= SAME_SHIFT_NIGHTS and len(shows[m]) >= SAME_SHIFT_SHOWS:
            return (f"grid times moved together: {len(ns)} time changes on {len(set(ns))} nights all moved "
                    f"{'+' if m > 0 else '-'}{abs(m) // 60}:{abs(m) % 60:02d}; check the grid before applying")
    return None


def _numbers(rows, show):
    """{season: set of episode numbers} for one show, read the way check.js's C49 reads a label."""
    out = {}
    for e in rows:
        if len(e) < 4 or e[2] != show or not isinstance(e[3], str):
            continue
        m = re.match(r"S(\d+) E(\d+)(?:[–-](\d+))?", e[3])
        if m:
            out.setdefault(int(m.group(1)), set()).update(range(int(m.group(2)), int(m.group(3) or m.group(2)) + 1))
    return out


def _gaps(nums):
    a = sorted(nums)
    return [n for n in range(a[0], a[-1]) if n not in nums] if a else []


def new_gaps(archive, before, after, show):
    """Season gaps (C49) the edit would open for this show: [(season, first missing, last missing)]."""
    old, new = _numbers(archive + before, show), _numbers(archive + after, show)
    out = []
    for season, nums in sorted(new.items()):
        added = sorted(set(_gaps(nums)) - set(_gaps(old.get(season, set()))))
        if added:
            out.append((season, added[0], added[-1]))
    return out


def load_archive(data_path):
    """history.json's episodes (next to data.js), which C49 counts too. Missing or unreadable: none."""
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(data_path)), "history.json"), encoding="utf-8") as f:
            eps = json.load(f).get("episodes", [])
        return [e for e in eps if isinstance(e, list)]
    except (OSError, ValueError, AttributeError):
        return []


# ---------------------------------------------------------------- reading the file as text

def _block(lines, start_prefix):
    """Index range (first row, line after last row) of a top-level `const X = [` list, one row per line."""
    i = next(k for k, l in enumerate(lines) if l.startswith(start_prefix))
    j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith("];"))
    return i + 1, j


def _row_text(row):
    return json.dumps(row, ensure_ascii=True, separators=(",", ":"))


def _parse_row(line):
    t = line.strip()
    return json.loads(t[:-1] if t.endswith(",") else t)


def _set_row_line(line, row):
    indent = line[: len(line) - len(line.lstrip())]
    comma = "," if line.rstrip().endswith(",") else ""
    return indent + _row_text(row) + comma


def find_episode(lines, night, show):
    a, b = _block(lines, "const EPISODES = [")
    hits = []
    for k in range(a, b):
        if lines[k].strip().startswith("["):
            r = _parse_row(lines[k])
            if r[0] == night and r[2] == show:
                hits.append(k)
    return hits


AIR_RE = r'"{night}":\[[^\]]*\]'


def _airings_range(lines):
    i = next(k for k, l in enumerate(lines) if l.strip().startswith("airings:{"))
    j = next(k for k in range(i + 1, len(lines)) if lines[k].strip().startswith("}"))
    return i + 1, j


def find_airing(lines, night):
    a, b = _airings_range(lines)
    pat = re.compile(AIR_RE.format(night=re.escape(night)))
    return [k for k in range(a, b) if pat.search(lines[k])]


def _air_text(v):
    return json.dumps(v, ensure_ascii=True, separators=(",", ":"))


# ---------------------------------------------------------------- the edits (each returns new lines or raises Skip)

class Skip(Exception):
    pass


NO_NUMBER = "Bravo's grid has no WWHL episode number: never writes an empty one (the build would stop)"


# The runtimes check.js accepts in data.js (src/checks/data_rules.js: C31 for EPISODES, C30 for WWHL airings). A runtime
# outside them would stop the build, so it is never written (DATA-01: a slot that crossed midnight came through as
# -1410 minutes, was applied, and the build stopped). reconcile.py already treats a grid runtime outside 10-300 as unknown.
RUNTIME_RULE = {"EP": (15, 240), "WWHL": (10, 180)}


def _allowed(runtime, kind):
    lo, hi = RUNTIME_RULE[kind]
    return isinstance(runtime, int) and not isinstance(runtime, bool) and lo <= runtime <= hi


def _runtime_field(runtime, default, kind):
    """The runtime to write in a new row, or None to leave the field out: it's the default, the grid doesn't say, or
    it is a number check.js would stop on (then the runtime counts as unknown and the row keeps the default)."""
    return None if runtime in (None, default) or not _allowed(runtime, kind) else runtime


def _check_runtime(g, kind, rule):
    if not _allowed(g, kind):
        lo, hi = RUNTIME_RULE[kind]
        raise Skip(f"runtime {g} is outside the {lo}-{hi} minutes check.js accepts ({rule}): never written; check the grid")


def _label_parts(label):
    parts = [p.strip() for p in label.split("·")]
    return parts


def _join_label(parts):
    return " · ".join(parts)


def edit_episode(lines, item, data):
    night = item["night"]
    show = item["key"].split("|", 2)[2]
    hits = find_episode(lines, night, show)
    if len(hits) != 1:
        raise Skip(f"found {len(hits)} EPISODES rows for {show} on {night}; expected exactly 1")
    k = hits[0]
    row = _parse_row(lines[k])
    new = copy.deepcopy(row)
    kind, g = item["kind"], item["grid"]
    if kind == "time":
        new[1] = g
    elif kind == "runtime":
        _check_runtime(g, "EP", "C31")
        if g == reconcile.DEFAULT_RUNTIME:
            if len(new) > 8:
                new = new[:8]
        else:
            while len(new) < 8:
                new.append({5: "", 6: None, 7: ""}[len(new)])
            if len(new) == 8:
                new.append(g)
            else:
                new[8] = g
    elif kind == "episode_number":
        m = re.match(r"S(\d+)\s+E([\d–\-]+)", g)
        parts = _label_parts(new[3])
        if not m or not re.match(r"S\d+\s+E[\d–\-]+$", parts[0]):
            raise Skip(f"can't read the episode label {new[3]!r}")
        parts[0] = g
        new[3] = _join_label(parts)
    elif kind == "title":
        parts = _label_parts(new[3])
        if not re.match(r"S\d+\s+E[\d–\-]+$", parts[0]):
            raise Skip(f"can't read the episode label {new[3]!r}")
        if len(parts) == 1:
            parts.append(g)
        else:
            parts[1] = g
        new[3] = _join_label(parts)
    else:
        raise Skip(f"unexpected kind {kind}")
    out = list(lines)
    out[k] = _set_row_line(lines[k], new)
    return out


def add_episode(lines, item, data):
    night = item["night"]
    show = item["key"].split("|", 2)[2]
    if show not in data["SHOWS"] or show not in data["FULL"]:
        raise Skip(f"never adds a show the site doesn't know: {show!r} is not in SHOWS/FULL")
    if find_episode(lines, night, show):
        raise Skip(f"{show} already has a row on {night}")
    g = item["grid"]
    if not g.get("time"):
        raise Skip("the grid row has no time")
    label = f"S{g['season']} E{g['episode']}" + (f" · {g['title']}" if g.get("title") else "")
    row = [night, g["time"], show, label, "ok", ""]
    if _runtime_field(g["runtime"], reconcile.DEFAULT_RUNTIME, "EP"):
        row += [None, "", g["runtime"]]
    a, b = _block(lines, "const EPISODES = [")
    # keep the list in (date, time) order: insert after the last row that sorts before or with the new one
    pos = a
    for k in range(a, b):
        if lines[k].strip().startswith("["):
            r = _parse_row(lines[k])
            if (r[0], r[1] or "99:99") <= (night, g["time"]):
                pos = k + 1
    out = list(lines)
    if pos == b:  # new last row: the old last row needs a comma
        last = b - 1
        if not out[last].rstrip().endswith(","):
            out[last] = out[last].rstrip() + ","
        out.insert(pos, "  " + _row_text(row))
    else:
        out.insert(pos, "  " + _row_text(row) + ",")
    return out


def edit_airing(lines, item, data):
    night = item["night"]
    hits = find_airing(lines, night)
    if len(hits) != 1:
        raise Skip(f"found {len(hits)} WWHL airings for {night}; expected exactly 1")
    k = hits[0]
    pat = re.compile(AIR_RE.format(night=re.escape(night)))
    m = pat.search(lines[k])
    val = json.loads(m.group(0).split(":", 1)[1])
    new = list(val)
    kind, g = item["kind"], item["grid"]
    if kind == "wwhl_number":
        if g is None:
            raise Skip(NO_NUMBER)
        new[0] = g
    elif kind == "wwhl_time":
        new[1] = g
    elif kind == "wwhl_runtime":
        _check_runtime(g, "WWHL", "C30")
        if g == reconcile.WWHL_DEFAULT_RUNTIME:
            new = new[:3]
        elif len(new) > 3:
            new[3] = g
        else:
            new.append(g)
    else:
        raise Skip(f"unexpected kind {kind}")
    out = list(lines)
    out[k] = lines[k][: m.start()] + f'"{night}":' + _air_text(new) + lines[k][m.end():]
    return out


def add_airing(lines, item, data):
    night = item["night"]
    if find_airing(lines, night):
        raise Skip(f"WWHL already has an airing on {night}")
    g = item["grid"]
    if g["episode"] is None:
        raise Skip(NO_NUMBER)
    val = [g["episode"], g["airtime"], "ok"] + ([g["runtime"]] if _runtime_field(g["runtime"], reconcile.WWHL_DEFAULT_RUNTIME, "WWHL") else [])
    entry = f'"{night}":' + _air_text(val)
    a, b = _airings_range(lines)
    key_re = re.compile(r'"(\d{4}-\d{2}-\d{2})":\[[^\]]*\]')
    # find the last existing airing that sorts before the new night, and insert right after it
    best = None
    for k in range(a, b):
        for m in key_re.finditer(lines[k]):
            if m.group(1) < night:
                best = (k, m.end())
    out = list(lines)
    if best is None:  # earlier than every airing: put it first
        for k in range(a, b):
            m = key_re.search(lines[k])
            if m:
                out[k] = lines[k][: m.start()] + entry + "," + lines[k][m.start():]
                return out
        raise Skip("WWHL.airings has no rows to anchor to")
    k, end = best
    out[k] = lines[k][:end] + "," + entry + lines[k][end:]
    # an entry inserted at the very end of the last line must not leave a dangling comma problem: "...],"x":[..]" is fine
    return out


EDITORS = {"time": edit_episode, "runtime": edit_episode, "episode_number": edit_episode, "title": edit_episode,
           "missing_episode": add_episode, "wwhl_number": edit_airing, "wwhl_time": edit_airing,
           "wwhl_runtime": edit_airing, "wwhl_missing": add_airing}


# ---------------------------------------------------------------- the check after each fix

def expected_change(before, item):
    """What data.js should look like (as data) after this one fix, built from the parsed data, not from the text."""
    d = copy.deepcopy(before)
    kind, g, night = item["kind"], item["grid"], item["night"]
    if kind in ("time", "runtime", "episode_number", "title"):
        show = item["key"].split("|", 2)[2]
        e = next(e for e in d["EPISODES"] if e[0] == night and e[2] == show)
        if kind == "time":
            e[1] = g
        elif kind == "runtime":
            if g == reconcile.DEFAULT_RUNTIME:
                del e[8:]
            else:
                while len(e) < 8:
                    e.append({5: "", 6: None, 7: ""}[len(e)])
                e[8:] = [g]
        else:
            parts = _label_parts(e[3])
            if kind == "episode_number":
                parts[0] = g
            elif len(parts) == 1:
                parts.append(g)
            else:
                parts[1] = g
            e[3] = _join_label(parts)
    elif kind == "missing_episode":
        show = item["key"].split("|", 2)[2]
        row = [night, g["time"], show, f"S{g['season']} E{g['episode']}" + (f" · {g['title']}" if g.get("title") else ""), "ok", ""]
        if _runtime_field(g["runtime"], reconcile.DEFAULT_RUNTIME, "EP"):
            row += [None, "", g["runtime"]]
        d["EPISODES"].append(row)
    elif kind == "wwhl_missing":
        d["WWHL"]["airings"][night] = [g["episode"], g["airtime"], "ok"] + ([g["runtime"]] if _runtime_field(g["runtime"], reconcile.WWHL_DEFAULT_RUNTIME, "WWHL") else [])
    else:
        a = d["WWHL"]["airings"][night]
        if kind == "wwhl_number":
            a[0] = g
        elif kind == "wwhl_time":
            a[1] = g
        elif g == reconcile.WWHL_DEFAULT_RUNTIME:
            del a[3:]
        else:
            a[3:] = [g]
    return d


def _canon(d):
    """Order-free form for comparing (row order in EPISODES isn't a fact)."""
    out = copy.deepcopy(d)
    out["EPISODES"] = sorted(json.dumps(e, sort_keys=True) for e in d["EPISODES"])
    return json.dumps(out, sort_keys=True)


def full_load(path):
    """Everything in data.js, so the check sees a change to ANY list, not only the ones reconcile reads."""
    js = r"""
const fs=require("fs"),vm=require("vm");const c={};vm.createContext(c);
vm.runInContext(fs.readFileSync(process.argv[1],"utf8").replace(/^const /gm,"var "),c);
const o={};for(const k of Object.keys(c)){try{JSON.stringify(c[k]);o[k]=c[k]}catch(e){}}
process.stdout.write(JSON.stringify(o));
"""
    import subprocess
    r = subprocess.run(["node", "-e", js, path], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise ValueError(r.stderr.strip()[:300])
    return json.loads(r.stdout)


# ---------------------------------------------------------------- main loop

def grid_age_hours(grid, now):
    t = dt.datetime.fromisoformat(grid["read_at"].replace("Z", "+00:00"))
    return (now - t).total_seconds() / 3600


def run(grid, data_path, checked, today, now, dry_run=False, only=None):
    """Returns (results, final_text). results: list of dicts with the log columns.
    only: a test on an item (the same-day update passes one, .github/same_day.py). Items that fail it are left alone and not
    logged, but the plausibility guards still judge the whole grid."""
    with open(data_path, encoding="utf-8") as f:
        text = f.read()
    decisions = (checked or {}).get("decisions", {})
    results = []

    def log(item, result, reason, frm=None, to=None):
        results.append({"date": today, "item": item["key"], "kind": item["kind"],
                        "from": "" if frm is None else _short(frm), "to": "" if to is None else _short(to),
                        "result": result, "reason": reason})

    if not grid.get("read_at") or not grid.get("rows"):
        return [{"date": today, "item": "grid", "kind": "", "from": "", "to": "", "result": "handed_over",
                 "reason": "no grid file or no rows: nothing applied"}], text
    age = grid_age_hours(grid, now)
    read_today = reconcile.read_date_et(grid["read_at"]) == today
    if age > MAX_GRID_AGE_H:
        return [{"date": today, "item": "grid", "kind": "", "from": "", "to": "", "result": "handed_over",
                 "reason": f"grid is {age:.1f} h old (over {MAX_GRID_AGE_H} h): cross-check only, nothing applied"}], text

    import tempfile
    tmpdir = tempfile.mkdtemp()
    work = os.path.join(tmpdir, "data.js")

    def load_text(t):
        with open(work, "w", encoding="utf-8") as f:
            f.write(t)
        return full_load(work), reconcile.load_data(work)

    full_before, data = load_text(text)
    diff = reconcile.reconcile(grid, data, today)
    archive = load_archive(data_path)
    together = moved_together([it for it in diff["items"] if not decisions.get(f"{it['key']}|{it['kind']}")])
    for item in diff["items"]:
        kind = item["kind"]
        frm, to = item["site"], item["grid"]
        if only and not only(item):
            continue
        dec = decisions.get(f"{item['key']}|{kind}")
        if dec:
            log(item, "left", f"already decided in checked.json: {dec}", frm, to)
            continue
        if kind in NEVER_KINDS:
            log(item, "handed_over", NEVER_KINDS[kind], frm, to)
            continue
        if kind not in APPLY_KINDS:
            log(item, "handed_over", f"unknown kind {kind}", frm, to)
            continue
        if together and kind in TIME_KINDS:
            log(item, "handed_over", together, frm, to)
            continue
        if item["tonight_or_tomorrow"] and not read_today:
            log(item, "handed_over", "tonight/tomorrow and the grid wasn't read today: follow the no-fresh-grid ladder", frm, to)
            continue
        lines = text.split("\n")
        try:
            new_lines = EDITORS[kind](lines, item, data)
        except Skip as ex:
            log(item, "handed_over", str(ex), frm, to)
            continue
        new_text = "\n".join(new_lines)
        # the undo rule: reload, only the intended field changed, and the difference is gone
        try:
            full_after, data_after = load_text(new_text)
        except Exception as ex:  # the edit broke the file
            log(item, "undone", f"data.js didn't load after the fix ({ex}); put back", frm, to)
            full_before, data = load_text(text)
            continue
        want = expected_change(full_before, item)
        if _canon(full_after) != _canon(want):
            log(item, "undone", "more than the intended field changed; put back", frm, to)
            full_before, data = load_text(text)
            continue
        if kind in ("episode_number", "missing_episode"):
            show = item["key"].split("|", 2)[2]
            gaps = new_gaps(archive, data["EPISODES"], data_after["EPISODES"], show)
            if gaps:
                where = ", ".join(f"S{s} E{a}" + (f"–E{b}" if b != a else "") for s, a, b in gaps)
                log(item, "handed_over", f"the grid's number would leave {where} missing, which check.js stops on (C49). "
                    "Bravo lists a slot it hasn't filled with a made-up number (RHOSLC S7 E50 on Dec 17): never written; "
                    "keep the site's row and check the next grid", frm, to)
                full_before, data = load_text(text)
                continue
        again = reconcile.reconcile(grid, data_after, today)
        if any(it["key"] == item["key"] and it["kind"] == kind for it in again["items"]):
            log(item, "undone", "the difference was still there after the fix; put back", frm, to)
            full_before, data = load_text(text)
            continue
        text, full_before, data = new_text, full_after, data_after
        log(item, "applied", "grid read today" if read_today else f"grid {age:.1f} h old (within {MAX_GRID_AGE_H} h)", frm, to)

    if not diff["items"]:
        results.append({"date": today, "item": "grid", "kind": "", "from": "", "to": "", "result": "left",
                        "reason": "data.js already matches Bravo's grid"})
    if not dry_run:
        with open(data_path, "w", encoding="utf-8") as f:
            f.write(text)
    return results, text


def _short(v):
    if isinstance(v, dict):
        bits = []
        if "time" in v:
            bits.append(v["time"])
        if "airtime" in v:
            bits.append(v["airtime"])
        if "season" in v:
            bits.append(f"S{v['season']} E{v['episode']}")
        if "episode" in v and "season" not in v:
            bits.append("no number" if v["episode"] is None else f"E{v['episode']}")
        if v.get("title"):
            bits.append(v["title"])
        if v.get("runtime") is not None:
            bits.append(f"{v['runtime']} min")
        return " · ".join(bits)
    return str(v)


def append_log(path, results):
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    if new:
        w.writerow(LOG_HEADER)
    for r in results:
        w.writerow([r[c] for c in LOG_HEADER])
    with open(path, "a", encoding="utf-8") as f:
        if not new:
            with open(path, "rb") as g:
                g.seek(-1, os.SEEK_END)
                if g.read(1) != b"\n":
                    f.write("\n")
        f.write(buf.getvalue())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=reconcile.today_et())
    ap.add_argument("--now", default=None, help="ISO time to measure the grid's age from (default: now)")
    ap.add_argument("--grid", default=os.path.join(HERE, "prefetch", "bravo-grid.json"))
    ap.add_argument("--data", default=os.path.join(HERE, "data.js"))
    ap.add_argument("--checked", default=os.path.join(HERE, "checked.json"))
    ap.add_argument("--log", default=os.path.join(HERE, "logs", "grid-apply-log.csv"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--json", action="store_true", help="print the results as JSON")
    a = ap.parse_args(argv)
    now = dt.datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now else dt.datetime.now(dt.timezone.utc)
    try:
        with open(a.grid) as f:
            grid = json.load(f)
    except (OSError, ValueError) as ex:
        grid = {}
        print(f"grid unreadable: {ex}", file=sys.stderr)
    try:
        with open(a.checked) as f:
            checked = json.load(f)
    except FileNotFoundError:
        checked = {}
    if not os.path.exists(a.data):
        print(f"no data file at {a.data}", file=sys.stderr)
        return 2
    results, _ = run(grid, a.data, checked, a.today, now, dry_run=a.dry_run)
    if not a.dry_run:
        append_log(a.log, results)
    if a.json:
        print(json.dumps(results, indent=1, ensure_ascii=False))
    counts = {}
    for r in results:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    print(("DRY RUN " if a.dry_run else "") + "apply_grid: " +
          ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + f" (grid read {grid.get('read_at')})")
    for r in results:
        if r["result"] in ("handed_over", "undone"):
            print(f"  FOR THE AI: {r['item']} {r['kind']}: {r['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
