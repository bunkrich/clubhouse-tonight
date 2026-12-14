"""Append-only check for the run logs (N21, Track P1). Run by validate.py inside every build.

The logs are the site's honest record, so a build must never go out with a log that lost or changed a row.
For each log below, the working copy is compared with the last commit (git show HEAD:<log>):
  - every row that was committed is still there, in the same place, with the same cells;
  - the header still starts with the committed columns;
  - new rows are only added at the bottom.
One thing is allowed besides new rows: adding a column. The new name goes at the end of the header and old rows
may gain blank cells at the end (that is how the Dec 6, 2026 columns were added). A blank cell never becomes
filled later, and no cell is ever edited.

logs/source-scores.csv is not in the list: it is rebuilt from source-grades.csv every week.
A log that isn't committed yet (a brand-new file) or isn't there is skipped. No git = nothing to compare, so no error.

The source ledger check (Dec 14, 2026; Brent approved it Dec 7): `python3 logcheck.py --ledger` compares data.js with the last
commit and lists every fact that changed without a row in logs/source-ledger.csv dated today. Only the daily refresh runs it
(docs/routines/daily.md, step 9), before it commits. It is a separate command on purpose: the build runs before the ledger is
written, and the weekly deep dive changes facts but must not write in the ledger, so neither may ever stop on it.
"""
import csv, datetime as dt, io, os, subprocess, sys, tempfile

APPEND_ONLY = [
    "logs/ops-log.csv",
    "logs/source-ledger.csv",
    "logs/source-grades.csv",
    "logs/fail-log.csv",
    "logs/deep-dive-log.csv",
    "logs/cost-log.csv",
    "logs/grid-apply-log.csv",
    "logs/site-changes.csv",
    "logs/accuracy-log.csv",
    "prefetch/run-log.csv",
    "logs/lighthouse-log.csv",
]


def _rows(text):
    return [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]


def _label(row):
    return (row[0] if row else "").strip() or "blank"


def compare(old_text, new_text, name):
    """Problems (a list of strings) if new_text lost or changed anything that old_text had. Empty list = fine."""
    try:
        old, new = _rows(old_text), _rows(new_text)
    except csv.Error as ex:
        return [f"{name}: can't be read as CSV ({ex}); this log is append-only"]
    if not old:
        return []
    p = []
    if not new:
        return [f"{name}: the file was emptied; this log is append-only (it had {len(old) - 1} rows in the last commit)"]
    if new[0][:len(old[0])] != old[0]:
        p.append(f"{name}: the header changed. Columns may only be added at the end, never renamed, removed or reordered")
    if len(new) < len(old):
        p.append(f"{name}: {len(old) - len(new)} committed row(s) are gone ({len(old) - 1} rows in the last commit, {len(new) - 1} now); this log is append-only")
    for i, (o, n) in enumerate(zip(old[1:], new[1:]), 2):
        if n[:len(o)] != o or any(c.strip() for c in n[len(o):]):
            p.append(f"{name}: line {i} (the {_label(o)} row) was changed, moved or removed; this log is append-only, so add a new row instead")
            if len(p) >= 6:
                p.append(f"{name}: (more differences not listed)")
                break
    return p


def committed(root, path):
    """The log as of the last commit, or None when there's nothing to compare with (no git, or not committed yet)."""
    try:
        r = subprocess.run(["git", "show", f"HEAD:{path}"], cwd=root, capture_output=True)
    except OSError:
        return None
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", "replace")


def problems(root, logs=None):
    p = []
    for path in logs or APPEND_ONLY:
        old = committed(root, path)
        if old is None:
            continue
        try:
            with open(os.path.join(root, path), encoding="utf-8", newline="") as f:
                new = f.read()
        except OSError:
            p.append(f"{path}: the file is missing; this log is append-only and must never be deleted")
            continue
        p += compare(old, new, path)
    return p


# ---------------------------------------------------------------- the source ledger (daily refresh only)

LEDGER, OPS = "logs/source-ledger.csv", "logs/ops-log.csv"


def _today():
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def _pad(row, n):
    return list(row) + [None] * (n - len(row))


def _label_parts(label):
    """'S16 E13 · Good Vibes Only' -> ('S16 E13', 'Good Vibes Only')."""
    head, _, title = (label or "").partition("·")
    return head.strip(), title.strip()


def changed_facts(old, new, today):
    """Facts that differ between two versions of data.js: [(accepted fact_types, show, air_date, what changed)].

    Only things a visitor can read as a fact and the ledger has a fact_type for. Not counted: synopses, the radar's daily
    re-verified date, events, skips, and rows that only left because their date has passed."""
    out = []

    def add(types, show, night, what):
        out.append((tuple(types.split()), show, night, what))

    a, b = ({(e[0], e[2]): _pad(e, 9) for e in d.get("EPISODES") or []} for d in (old, new))
    for k in sorted(set(a) | set(b)):
        night, show = k
        if k not in a:
            add("episode_added", show, night, f"new episode: {b[k][3]}")
        elif k not in b:
            if night >= today:
                add("episode_removed", show, night, f"episode taken off: {a[k][3]}")
        else:
            o, n = a[k], b[k]
            (onum, otitle), (nnum, ntitle) = _label_parts(o[3]), _label_parts(n[3])
            before = len(out)
            if o[1] != n[1]:
                add("episode_time", show, night, f"time {o[1] or 'blank'} -> {n[1] or 'blank'}")
            if onum != nnum:
                add("episode_number", show, night, f"{onum} -> {nnum}")
            if otitle != ntitle:
                add("episode_title", show, night, f"title -> {ntitle or 'blank'}")
            if (o[8] or 60) != (n[8] or 60):
                add("runtime", show, night, f"runtime {o[8] or 60} -> {n[8] or 60}")
            if (o[6] or None) != (n[6] or None):
                add("peacock_early_drop", show, night, f"Peacock drop -> {n[6] or 'next morning'}")
            if (o[7] or "") != (n[7] or ""):
                add("peacock_link", show, night, "Peacock link")
            if o[4] != n[4] and len(out) == before:  # with another change on the row, that change's ledger row carries the status
                add("episode_time episode_added episode_number episode_title", show, night, f"status {o[4]} -> {n[4]}")

    wo, wn = old.get("WWHL") or {}, new.get("WWHL") or {}
    a, b = wo.get("airings") or {}, wn.get("airings") or {}
    for night in sorted(set(a) | set(b)):
        if night not in a:
            add("wwhl_airtime wwhl_episode_number", "WWHL", night, f"new airing {b[night][1]}")
        elif night not in b:
            if night >= today:
                add("wwhl_airtime episode_removed", "WWHL", night, "airing taken off")
        elif _pad(a[night], 4) != _pad(b[night], 4):
            o, n = _pad(a[night], 4), _pad(b[night], 4)
            if o[0] != n[0]:
                add("wwhl_episode_number", "WWHL", night, f"E{o[0]} -> E{n[0]}")
            if o[1] != n[1] or (o[0] == n[0] and o[3] == n[3]):
                add("wwhl_airtime", "WWHL", night, f"airtime {o[1]} {o[2]} -> {n[1]} {n[2]}")
            if o[3] != n[3]:
                add("runtime wwhl_airtime", "WWHL", night, f"runtime {o[3] or 30} -> {n[3] or 30}")
    a, b = wo.get("guests") or {}, wn.get("guests") or {}
    for night in sorted(set(a) | set(b)):
        if a.get(night) != b.get(night) and (night in b or night >= today):
            add("wwhl_guests", "WWHL", night, f"guests {' '.join(b[night])}" if night in b else "guests taken off")

    a, b = ({r[0]: r[2:5] for r in d.get("REUNIONS") or []} for d in (old, new))
    for show in sorted(set(a) | set(b)):
        if a.get(show) != b.get(show) and show in b:
            add("reunion", show, None, f"reunion: {b[show][0]}")
    a, b = ({p["show"]: (p.get("date"), p.get("time"), p.get("st")) for p in d.get("PREMIERES") or []} for d in (old, new))
    for show in sorted(set(a) | set(b)):
        if a.get(show) != b.get(show) and (show in b or (a[show][0] or "") > today):
            add("premiere_date", show, None, f"premiere {' '.join(str(x) for x in b[show] if x)}" if show in b else "premiere taken off")
    keys = ("title", "on", "time", "pk", "when", "where", "st")
    a, b = ({p["show"]: [p.get(k) for k in keys] for p in d.get("AFTERSHOWS") or []} for d in (old, new))
    for show in sorted(set(a) | set(b)):
        if a.get(show) != b.get(show) and show in b:
            add("aftershow", show, None, "After Show")
    a, b = ({r[0]: r[1:4] for r in d.get("RADAR") or []} for d in (old, new))
    for item in sorted(set(a) | set(b)):
        if a.get(item) != b.get(item):
            add("radar_item premiere_date episode_added reunion", None, None, f"radar: {item}" + ("" if item in b else " (taken off)"))
    return out


def missing_rows(facts, rows):
    """The changed facts that no ledger row covers. rows: today's ledger rows, as dicts. A row without a source doesn't count.
    A radar item has no show code to match on, so each one just needs a row of its own of an accepted kind."""
    good = [r for r in rows if (r.get("source_name") or "").strip()]
    used, missing = set(), []
    for types, show, night, what in facts:
        for i, r in enumerate(good):
            if r.get("fact_type") in types and (show is None or r.get("show") == show) and (night is None or r.get("air_date") == night):
                if show is None and i in used:
                    continue
                used.add(i)
                break
        else:
            missing.append((types, show, night, what))
    return missing


def _dicts(text):
    rows = _rows(text)
    return [dict(zip(rows[0], r)) for r in rows[1:]] if rows else []


def ledger_problems(root, today=None, old_data=None):
    """Changed facts with no ledger row dated today, as sentences. [] = fine, or nothing to judge (no git, data.js unchanged, or
    today's run is logged as failed, so nothing ships)."""
    today = today or _today()
    old_text = old_data if old_data is not None else committed(root, "data.js")
    if old_text is None:
        return []

    def read(path):
        try:
            with open(os.path.join(root, path), encoding="utf-8", newline="") as f:
                return f.read()
        except OSError:
            return ""
    ops = [r for r in _dicts(read(OPS)) if r.get("date") == today]
    if ops and ops[-1].get("outcome") == "failed":
        return []
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import apply_grid
    with tempfile.TemporaryDirectory() as d:
        before = os.path.join(d, "data.js")
        with open(before, "w", encoding="utf-8") as f:
            f.write(old_text)
        facts = changed_facts(apply_grid.full_load(before), apply_grid.full_load(os.path.join(root, "data.js")), today)
    rows = [r for r in _dicts(read(LEDGER)) if r.get("date_logged") == today]
    return [f"{LEDGER}: no row dated {today} for {show or 'the radar'}{' ' + night if night else ''} ({what}); fact_type {' or '.join(types)}"
            for types, show, night, what in missing_rows(facts, rows)]


def main(argv):
    ledger = "--ledger" in argv
    root = next((a for a in argv if not a.startswith("--")), ".")
    if ledger:
        try:
            probs = ledger_problems(root)
        except Exception as ex:  # noqa: BLE001  a broken check must not hold up the morning run
            print(f"ledger check could not run ({type(ex).__name__}: {str(ex)[:200]}): carry on, and add a fail-log row (source source_ledger)")
            return 0
        print("\n".join(probs) or "ledger ok: every fact that changed has a source row dated today")
        return 1 if probs else 0
    probs = problems(root)
    print("\n".join(probs) or "logs ok: nothing lost or changed since the last commit")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
