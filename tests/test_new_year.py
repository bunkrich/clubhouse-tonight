"""New Year's week: every date the site works out keeps its order, its weekday and its year across Dec 31 -> Jan 1.

    python3 -m unittest tests.test_new_year

Dec 26, 2026 (audit ENG-15): many tests read the live committed week, and no fixture crossed a year, so the first
build of 2027 would have been the first test of it. These tests move the real Dec 8 fixture day (tests/fixtures/
day-dec08) forward by whole weeks, so every weekday stays true: +3 weeks makes "today" Tue Dec 29, 2026, with the
year boundary inside the 7 nights ahead; +4 weeks makes it Tue Jan 5, 2027, with the boundary inside the past 7 days.
Only ISO dates are moved; nothing else in the data changes, and nothing here is ever published.
They need only node, like the build.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import calfeed  # noqa: E402
import history  # noqa: E402
import weekly  # noqa: E402
from parity import fixture_home  # noqa: E402
from src.data import clock, loader  # noqa: E402

BASE = os.path.join(ROOT, "tests", "fixtures", "day-dec08")
ISO = re.compile(r"(?<!\d)20\d\d-[01]\d-[0-3]\d(?!\d)")
NYE = dt.date(2026, 12, 31)


def moved(weeks):
    """A folder with day-dec08's data.js, checked.json and history.json, every ISO date moved by whole weeks."""
    folder = tempfile.mkdtemp(prefix="ct-newyear-")
    step = dt.timedelta(weeks=weeks)
    for name in ("data.js", "checked.json", "history.json"):
        with open(os.path.join(BASE, name), encoding="utf-8") as f:
            text = ISO.sub(lambda m: (dt.date.fromisoformat(m.group(0)) + step).isoformat(), f.read())
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text)
    return folder


def setUpModule():
    global AHEAD, BEHIND
    AHEAD, BEHIND = moved(3), moved(4)      # today Tue Dec 29, 2026 / today Tue Jan 5, 2027


def tearDownModule():
    for folder in (AHEAD, BEHIND):
        shutil.rmtree(folder, ignore_errors=True)


def home(folder, now):
    page, said = fixture_home.render(folder, now)
    if "</html>" not in page:
        raise AssertionError("the homepage could not be drawn at %s: %s" % (now, said.strip()[-400:]))
    return page


def cards(page):
    """(date, its label, its "Mon D" date) of every day card, in page order. Tonight's card reads "Tue, Dec 29 · times ET"."""
    out = []
    for date, head in re.findall(r'<article class="day card[^"]*" data-date="([0-9-]+)"[^>]*><header>(.*?)</header>', page):
        label = re.search(r'data-fact="label">([^<]+)<', head).group(1)
        when = re.search(r'data-fact="date">(?:\w{3}, )?([A-Z][a-z]{2} \d{1,2})\b', head).group(1)
        out.append((date, label, when))
    return out


def tiles(page):
    """(date, weekday, day of month) of every tile in the day strip, in page order."""
    return re.findall(r'<a class="dt[^"]*" href="#n-([0-9-]+)"[^>]*><span>(\w+)</span><b>(\d+)</b>', page)


def tonight(page):
    return re.findall(r'href="#n-([0-9-]+)" aria-current="date"', page)


class Homepage(unittest.TestCase):
    """The homepage, drawn by the real build step with the clock frozen either side of the new year."""

    def check_days(self, found, first, n):
        want = [first + dt.timedelta(days=i) for i in range(n)]
        self.assertEqual([d for d, *_ in found], [d.isoformat() for d in want], "nights out of order or missing")
        return want

    def test_the_seven_nights_ahead_run_through_new_years_day_in_order(self):
        page = home(AHEAD, "2026-12-29T15:00:00-05:00")
        found = cards(page)
        want = self.check_days(found, dt.date(2026, 12, 29), 7)
        for (date, dn, label), d in zip(found, want):
            self.assertEqual(dn, {0: "Tonight", 1: "Tomorrow"}.get((d - want[0]).days, d.strftime("%A")), date)
            self.assertEqual(label, f"{d.strftime('%b')} {d.day}", date)
        self.assertEqual(found[3][2], "Jan 1")

    def test_the_strip_runs_from_last_week_into_the_new_year(self):
        page = home(AHEAD, "2026-12-29T15:00:00-05:00")
        found = tiles(page)
        want = self.check_days(found, dt.date(2026, 12, 22), 14)
        for (date, wd, day), d in zip(found, want):
            self.assertEqual((wd, int(day)), (d.strftime("%a"), d.day), date)
        self.assertEqual(tonight(page), ["2026-12-29"])

    def test_the_past_seven_days_reach_back_into_the_old_year(self):
        page = home(BEHIND, "2027-01-05T15:00:00-05:00")
        self.check_days(cards(page), dt.date(2027, 1, 5), 7)
        self.check_days(tiles(page), dt.date(2026, 12, 29), 14)
        self.assertIn('href="#n-2026-12-31"', page)

    def test_new_years_eve_stays_tonight_until_6_am_on_new_years_day(self):
        for now, night in (("2026-12-31T23:59:00-05:00", "2026-12-31"),
                           ("2027-01-01T00:00:00-05:00", "2026-12-31"),
                           ("2027-01-01T05:59:00-05:00", "2026-12-31"),
                           ("2027-01-01T06:00:00-05:00", "2027-01-01")):
            with self.subTest(now=now):
                page = home(AHEAD, now)
                self.assertEqual(tonight(page), [night])
                self.assertEqual(cards(page)[0][0], night)

    def test_no_episode_row_is_lost_at_the_turn_of_the_year(self):
        data = loader.data(AHEAD)
        page = home(AHEAD, "2026-12-29T15:00:00-05:00")
        days = {d for d, *_ in cards(page)}
        rows = [e for e in data["EPISODES"] if e[0] in days]
        self.assertTrue(any(e[0] >= "2027-01-01" for e in rows), "the moved fixture should have shows in January")
        drawn = len(re.findall(r'<div class="row"[^>]*data-facts="ep"', page))
        self.assertEqual(drawn, len(rows))


class Clock(unittest.TestCase):
    """The one clock, both faces: the TV day rolls over at 6 AM on New Year's Day too."""
    CASES = [("2026-12-31T23:30:00-05:00", "2026-12-31", "2026-12-31"),
             ("2027-01-01T01:00:00-05:00", "2027-01-01", "2026-12-31"),
             ("2027-01-01T05:59:59-05:00", "2027-01-01", "2026-12-31"),
             ("2027-01-01T06:00:00-05:00", "2027-01-01", "2027-01-01"),
             ("2027-01-01T04:30:00Z", "2026-12-31", "2026-12-31")]

    def test_python(self):
        for now, today, tv in self.CASES:
            with self.subTest(now=now), mock.patch.dict(os.environ, {"CT_NOW": now}):
                self.assertEqual((clock.today(), clock.tv_day()), (today, tv))

    def test_node(self):
        js = 'const c=require(process.argv[1]);process.stdout.write(JSON.stringify([c.today(),c.tvDay()]))'
        for now, today, tv in self.CASES:
            with self.subTest(now=now):
                r = subprocess.run(["node", "-e", js, os.path.join(ROOT, "src", "data", "clock.js")], capture_output=True, text=True,
                                   env=dict(os.environ, CT_NOW=now), timeout=30)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads(r.stdout), [today, tv])


class DataRules(unittest.TestCase):
    """check.js's 70 rules pass on a good week that crosses the year, ahead and behind. A rule that compared dates as
    month and day, or counted days without the year, would fail here."""
    NODE = """
const [repo, dir] = process.argv.slice(1);
const loader = require(repo + "/src/data/loader.js"), clock = require(repo + "/src/data/clock.js"), rules = require(repo + "/src/checks/data_rules.js");
const none = () => { const e = new Error("no grid"); e.code = "ENOENT"; throw e; };
process.stdout.write(JSON.stringify(rules.run({ data: loader.data(dir), today: clock.today(), nowMs: clock.now().getTime(),
  history: () => loader.history(dir), checked: () => loader.checked(dir), grid: none, gridDiff: () => "" })));
"""

    def test_rules_pass_on_both_sides_of_the_year(self):
        for folder, now in ((BASE, "2026-12-08T15:00:00-05:00"), (AHEAD, "2026-12-29T15:00:00-05:00"), (BEHIND, "2027-01-05T15:00:00-05:00")):
            with self.subTest(now=now):
                r = subprocess.run(["node", "-e", self.NODE, ROOT, folder], capture_output=True, text=True,
                                   env=dict(os.environ, CT_NOW=now), timeout=60)
                self.assertEqual(r.returncode, 0, r.stderr[-600:])
                self.assertEqual(json.loads(r.stdout), [])


class Feeds(unittest.TestCase):
    """The Python side: the calendar feed, the weekly post's week and the episode archive."""

    def test_a_late_new_years_eve_airing_ends_and_streams_in_the_new_year(self):
        c = loader.data(AHEAD)
        c["EPISODES"] = [e for e in c["EPISODES"] if e[0] != "2026-12-31"] + [
            ["2026-12-31", "23:30", "RHONY", "S16 E99 · TEST FIXTURE", "ok", "", None, "", 90]]
        out = os.path.join(AHEAD, "calendar.ics")
        calfeed.write(c, {"rhony": "RHONY"}, out)
        with open(out, encoding="utf-8", newline="") as f:
            ics = f.read().replace("\r\n ", "")          # unfold the long lines
        ev = next(e for e in ics.split("BEGIN:VEVENT") if "UID:rhony-20261231@" in e)
        self.assertIn("DTSTART;TZID=America/New_York:20261231T233000", ev)
        self.assertIn("DTEND;TZID=America/New_York:20270101T010000", ev)
        self.assertIn("On Peacock Fri\\, Jan 1 at 6:00 AM ET.", ev)
        starts = re.findall(r"DTSTART[^:]*:(\d{8})", ics.split("END:VTIMEZONE")[-1])   # the time zone's own rules start in 1970
        self.assertTrue(any(s.startswith("2027") for s in starts))
        for s in starts:
            self.assertIn(s[:4], ("2026", "2027"))

    def test_the_weekly_post_week_holds_both_years(self):
        for day in (dt.date(2026, 12, 27), NYE, dt.date(2027, 1, 1), dt.date(2027, 1, 2)):
            with self.subTest(day=day):
                self.assertEqual(weekly.week_of(day), (dt.date(2026, 12, 27), dt.date(2027, 1, 2)))
        self.assertEqual(weekly.week_of(dt.date(2027, 1, 3))[0], dt.date(2027, 1, 3))
        self.assertEqual(weekly.short("2027-01-01"), "Fri 1/1")

    def test_the_archive_keeps_new_years_rows_in_order(self):
        h = {"episodes": [["2026-12-30", "20:00", "RHOSLC", "S7 E15 · TEST", "ok"]], "wwhl": {}}
        c = {"EPISODES": [["2027-01-01", "21:00", "Southern Charm", "S12 E9 · TEST", "ok"],
                          ["2026-12-31", "22:00", "RHONY", "S16 E99 · TEST", "ok"],
                          ["2027-01-02", "20:00", "RHOP", "S11 E99 · TEST", "ok"]],
             "WWHL": {"airings": {"2026-12-31": [300, "2027-01-01 00:30", "ok"]}}}
        out = history.add(h, c, "2027-01-02")
        self.assertEqual([r[0] for r in out["episodes"]], ["2026-12-30", "2026-12-31", "2027-01-01"])
        self.assertEqual(out["wwhl"]["2026-12-31"]["at"], "2027-01-01 00:30")


if __name__ == "__main__":
    unittest.main()
