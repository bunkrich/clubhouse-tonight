"""Tests for the holiday page's nights (holiday.py): a show is on a night once, as new, skipped or not announced yet.

The bug these hold off: on Wed, Dec 23, 2026 "Small Town Trouble: Texas" aired at 9:15 PM, not its usual 9:00 PM. The page
matched the usual slot by show AND time, so it listed the show twice: "No new episode listed" and "New · 9:15 PM ET".

Each test runs the real holiday.build() on a small made-up week (TEST FIXTURE data, not real listings) in a temp folder,
with the date frozen, so nothing here depends on today's date or on data.js.
Run: python3 -m unittest discover tests
"""
import datetime as dt, html, os, re, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import holiday, showpages

WED, THU = "2026-12-23", "2026-12-24"
GRID = [["Wed", [["20:00", "Early", "S1", ""], ["21:00", "Late", "S1", ""], ["22:00", "Late", "After Show", "Online only"]]],
        ["Thu", [["20:00", "Eve", "S1", ""]]]]


def ep(date, time, show, text="S1 E2"):
    return [date, time, show, text, "ok", ""]


def build(episodes, listed="2026-12-25", skips=()):
    """(rows by date, text of each night's card by date) for the made-up week."""
    c = {"EPISODES": episodes, "GRID": GRID, "SKIPS": [list(s) for s in skips], "LISTED_THROUGH": listed, "FULL": {},
         "UPDATED": "2026-12-13", "WWHL": {"airings": {}, "off": [], "guests": {}}}
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp, mock.patch.object(showpages, "today_ny", lambda: dt.date(2026, 12, 13)):
        os.chdir(tmp)  # build() writes holiday-schedule.html where it runs
        try:
            got = holiday.build(c, showpages, [], lambda s: "")
            with open("holiday-schedule.html") as f:
                page = f.read()
        finally:
            os.chdir(here)
    cards = {d: html.unescape(re.sub(r"<[^>]+>", " ", body))
             for d, body in re.findall(r'<section class="card day[^"]*" id="([\d-]+)">(.*?)</section>', page, re.S)}
    return dict(got["days"]), cards


def lines(rows, date):
    """[(show, state, time)] for one night, in the page's order."""
    return [(r[1], r[2], r[5]) for r in rows[date]]


class OneLinePerShow(unittest.TestCase):
    def test_a_show_off_its_usual_time_is_listed_once(self):
        rows, cards = build([ep(WED, "20:00", "Early"), ep(WED, "21:15", "Late")])
        self.assertEqual(lines(rows, WED), [("Early", "new", "20:00"), ("Late", "new", "21:15")])
        self.assertEqual(cards[WED].count("Late"), 1)
        self.assertIn("9:15 PM ET", cards[WED])
        self.assertNotIn("No new episode", cards[WED])

    def test_an_earlier_time_counts_too(self):
        rows, _ = build([ep(WED, "20:00", "Early"), ep(WED, "19:30", "Late")])
        self.assertEqual(lines(rows, WED), [("Late", "new", "19:30"), ("Early", "new", "20:00")])

    def test_no_not_announced_line_past_the_listings(self):
        rows, cards = build([ep(WED, "20:00", "Early"), ep(WED, "21:15", "Late")], listed="2026-12-20")
        self.assertEqual(lines(rows, WED), [("Early", "new", "20:00"), ("Late", "new", "21:15")])
        self.assertNotIn("not announced yet", cards[WED])


class RulesThatStay(unittest.TestCase):
    """What the fix must not change."""

    def test_a_show_with_no_episode_still_says_so(self):
        rows, cards = build([ep(WED, "20:00", "Early")])
        self.assertEqual(lines(rows, WED), [("Early", "new", "20:00"), ("Late", "skip", "21:00")])
        self.assertIn("No new episode listed", cards[WED])

    def test_a_show_with_no_episode_past_the_listings_is_not_announced(self):
        rows, _ = build([ep(WED, "20:00", "Early")], listed="2026-12-20")
        self.assertEqual(lines(rows, WED), [("Early", "new", "20:00"), ("Late", "tba", "21:00")])

    def test_an_episode_on_another_night_does_not_hide_the_line(self):
        rows, _ = build([ep(WED, "20:00", "Early"), ep(THU, "21:15", "Late")])
        self.assertIn(("Late", "skip", "21:00"), lines(rows, WED))

    def test_an_explicit_skip_keeps_its_reason(self):
        rows, cards = build([ep(WED, "20:00", "Early")], skips=[(THU, "Eve", "Holiday movies all evening")])
        self.assertEqual(lines(rows, THU), [("Eve", "skip", "20:00")])
        self.assertIn("Holiday movies all evening", cards[THU])

    def test_after_shows_never_get_a_line(self):
        rows, _ = build([])
        self.assertEqual(lines(rows, WED), [("Early", "skip", "20:00"), ("Late", "skip", "21:00")])

    def test_another_show_in_the_slot_replaces_the_usual_one(self):
        rows, _ = build([ep(WED, "20:00", "Early"), ep(WED, "21:00", "Newcomer")])
        self.assertEqual(lines(rows, WED), [("Early", "new", "20:00"), ("Newcomer", "new", "21:00")])


if __name__ == "__main__":
    unittest.main()
