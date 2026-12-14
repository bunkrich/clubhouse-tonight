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
"""
import csv, io, os, subprocess

APPEND_ONLY = [
    "logs/ops-log.csv",
    "logs/source-ledger.csv",
    "logs/source-grades.csv",
    "logs/fail-log.csv",
    "logs/deep-dive-log.csv",
    "logs/cost-log.csv",
    "logs/grid-apply-log.csv",
    "logs/site-changes.csv",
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


if __name__ == "__main__":
    import sys
    probs = problems(sys.argv[1] if len(sys.argv) > 1 else ".")
    print("\n".join(probs) or "logs ok: nothing lost or changed since the last commit")
    sys.exit(1 if probs else 0)
