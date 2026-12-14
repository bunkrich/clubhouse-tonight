#!/usr/bin/env python3
"""How bad is this prefetch run? One decision for the Healthchecks ping, the Discord card and the incident routine.

Before Dec 14, 2026 any run that couldn't read Bravo's grid sent a fail ping, posted to #alerts and started the incident
routine, even when a run a few hours earlier had already read that day's grid (the evening alarms of Dec 9 and Dec 11).
Nothing on the site was weaker, because the daily refresh only needs one read that day. Now:

  level    when                                                               ping      card      incident routine
  ok       this run read the grid (and all of TVmaze)                         success   ok        no
  partial  this run read the grid, but not all of TVmaze                      success   partial   no
  partial  grid not read, but an earlier run already read it today (ET)       log only  partial   no
  stale    grid not read today; the last good read is 36 hours old or newer   fail      failed    yes
  outage   grid not read, and the last good read is over 36 hours old or gone fail      failed    yes
  broken   the job itself failed (a crash, or the snapshot never got pushed)  fail      failed    yes

"log only" is Healthchecks' /log address: the run is written down there, but the check neither turns green nor goes down.
36 hours is the same limit the daily refresh uses (docs/routines/daily.md, step 2a).

It never touches the network. The workflow gives it the job's status; the clock can be passed in (tests do).

Usage (prints key=value lines for $GITHUB_OUTPUT; exit code 0):
  python3 .github/prefetch_alert.py --job-status success
"""
import argparse, datetime as dt, json, sys
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
MAX_AGE_H = 36


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def when(read_at):
    try:
        t = dt.datetime.fromisoformat(str(read_at).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else None


def decide(job_status, status, grid, now):
    """-> {level, ping (success | log | fail), card (ok | partial | failed), incident (yes | no), reason, last_read, incident_reason}.

    incident_reason never carries a date or an age: the incident routine recognises a repeat by that text."""
    last = when(grid.get("read_at")) if isinstance(grid, dict) and grid.get("rows") else None
    age = (now - last).total_seconds() / 3600 if last else None
    last_read = f"{last.astimezone(ET).strftime('%b %-d %-I:%M %p')} ET, {age:.1f} h ago" if last else "none"

    def out(level, ping, card, reason, incident_reason=""):
        return {"level": level, "ping": ping, "card": card, "incident": "yes" if ping == "fail" else "no", "reason": reason,
                "last_read": last_read, "incident_reason": incident_reason}

    if job_status != "success":
        return out("broken", "fail", "failed", f"the prefetch job ended as {job_status or 'unknown'}", "Schedule prefetch job failed")
    status = status if isinstance(status, dict) else {}
    if (status.get("bravo_grid") or {}).get("ok") is True:
        tv = (status.get("tvmaze") or {}).get("state")
        if tv == "ok":
            return out("ok", "success", "ok", "Bravo's grid and TVmaze were read")
        return out("partial", "success", "partial", f"Bravo's grid was read; TVmaze was {tv or 'not read'}")

    # The grid wasn't read this time. How good is the last one that was?
    first = next((str(e) for e in status.get("errors") or [] if str(e).startswith("bravo_grid")), "")[:200]
    why = "Bravo's grid was not read" + (f": {first}" if first else "")
    stable = "Bravo grid was not read" + (f": {first}" if first else "")
    if last is None:
        return out("outage", "fail", "failed", f"{why}. There is no earlier read to use", stable)
    if age > MAX_AGE_H:
        return out("outage", "fail", "failed", f"{why}. The last good read is too old to use ({last_read})", stable)
    if last.astimezone(ET).date() == now.astimezone(ET).date():
        return out("partial", "log", "partial", f"{why}. Today's grid is already saved ({last_read})")
    return out("stale", "fail", "failed", f"{why}. Not read today; the last good read was {last_read}", stable)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--job-status", required=True, help="the workflow's job.status: success, failure or cancelled")
    ap.add_argument("--status", default="prefetch/status.json")
    ap.add_argument("--grid", default="prefetch/bravo-grid.json")
    ap.add_argument("--now", help="ISO time with an offset (tests); default: the clock")
    a = ap.parse_args(argv)
    now = when(a.now) if a.now else dt.datetime.now(dt.timezone.utc)
    if now is None:
        ap.error("--now must be an ISO time with an offset")
    for k, v in decide(a.job_status, load(a.status), load(a.grid), now).items():
        print(f"{k}={' '.join(str(v).split())}")  # one line each, so an error text can't add a line of its own
    return 0


if __name__ == "__main__":
    sys.exit(main())
