"""The one clock, Python face (PLAN 4.2). New v2 code asks this for the time and never reads the system clock itself.

Set CT_NOW to an instant with a UTC offset (2026-12-08T15:00:00-05:00) to freeze it for a test or a parity run.
clock.js is the Node face and follows the same rules.
"""
import datetime as dt
import os
import re
from zoneinfo import ZoneInfo  # required: never fall back to the server's own date

NY = ZoneInfo("America/New_York")


def now():
    """The current instant, as a datetime in UTC."""
    raw = os.environ.get("CT_NOW")
    if not raw:
        return dt.datetime.now(dt.timezone.utc)
    try:
        if not re.search(r"(Z|[+-]\d\d:\d\d)$", raw):
            raise ValueError(raw)
        return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    except ValueError:
        raise ValueError(f'CT_NOW="{raw}" is not an instant with a UTC offset (like 2026-12-08T15:00:00-05:00)') from None


def now_ny():
    """The current instant on New York's wall clock."""
    return now().astimezone(NY)


def today():
    """Today's calendar date in New York, "YYYY-MM-DD"."""
    return now_ny().date().isoformat()


def tv_day():
    """The TV day in New York: it rolls over at 6:00 AM, so 1:00 AM still belongs to the night before."""
    n = now_ny()
    return (n.date() if n.hour >= 6 else n.date() - dt.timedelta(days=1)).isoformat()
