"""Records the calendar event IDs v1 makes for each fixture day (rule N10, PLAN 2.2 item 2).

A calendar app follows an event by its ID. If an ID changes, every subscriber sees the event twice. So v2 must make
exactly the IDs v1 makes. This script builds the calendar with main's own code from each day-* fixture and writes the
list to tests/fixtures/<day>/calendar-uids.txt. tests/test_output_rules.py then requires v2 to make the same list,
and the parity script fails if a recorded list stops matching what main makes.

Run: python3 tests/fixtures/record_uids.py            (uses origin/main)
     python3 tests/fixtures/record_uids.py --ref <commit>
Never edit a calendar-uids.txt by hand. If main changes how IDs are made, that is a decision for Brent, not a re-record.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "parity"))
import run as parity  # noqa: E402

NAME = "calendar-uids.txt"


def days():
    return [d for d in sorted(os.listdir(HERE)) if os.path.isfile(os.path.join(HERE, d, "parity.json"))]


def moment(day):
    """The first moment this fixture day builds at."""
    spec = parity.read_json(os.path.join(HERE, day, "parity.json"))
    return next(m["now"] for m in spec["moments"] if m.get("expect", "builds") == "builds")


def make_calendar(base, now):
    """Run the step that writes calendar.ics (showpages.run) in base with the clock frozen. Returns its event IDs in order."""
    env = {k: v for k, v in os.environ.items() if k not in ("CT_STAGE", "CT_ROOT")}
    env.update(CT_NOW=now, PYTHONPATH=parity.FREEZE, PYTHONDONTWRITEBYTECODE="1",
               NODE_OPTIONS=f'--require "{os.path.join(parity.FREEZE, "freeze.js")}"')
    r = subprocess.run([sys.executable, "-c", "import showpages; showpages.run()"], cwd=base, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("the calendar step stopped in %s:\n%s" % (base, (r.stdout + r.stderr)[-1500:]))
    return parity.calendar_uids(parity.read(os.path.join(base, "calendar.ics")).decode("utf-8"))


def recorded(day):
    """(the recorded IDs, the comment lines) for one fixture day."""
    with open(os.path.join(HERE, day, NAME), encoding="utf-8") as f:
        lines = f.read().splitlines()
    return [x for x in lines if x and not x.startswith("#")], [x for x in lines if x.startswith("#")]


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--ref", default="origin/main")
    args = a.parse_args(argv)
    tmp = tempfile.mkdtemp(prefix="ct-uids-")
    try:
        base = os.path.join(tmp, "main")
        sha = parity.clone(args.ref, base)
        for day in days():
            parity.sh(["git", "checkout", "-q", "--force", sha], cwd=base)
            parity.apply_fixture(os.path.join(HERE, day), base)
            ids = make_calendar(base, moment(day))
            head = [f"# The calendar event IDs v1 makes from this fixture day's data, in calendar.ics order. One per line.",
                    f"# Made by tests/fixtures/record_uids.py from main at {sha[:7]} (frozen clock {moment(day)}). Never edit by hand."]
            with open(os.path.join(HERE, day, NAME), "w", encoding="utf-8") as f:
                f.write("\n".join(head + ids) + "\n")
            print(f"{day}: {len(ids)} event IDs recorded from main at {sha[:7]}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
