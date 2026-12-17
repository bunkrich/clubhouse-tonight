"""Tests for the holiday page's nights (holiday.py): a show is on a night once, as new, skipped or not announced yet.

The bug these hold off: on Wed, Dec 23, 2026 "Small Town Trouble: Texas" aired at 9:15 PM, not its usual 9:00 PM. The page
matched the usual slot by show AND time, so it listed the show twice: "No new episode listed" and "New · 9:15 PM ET".

Each test runs the real holiday.build() on a small made-up week (TEST FIXTURE data, not real listings), with the date
frozen, so nothing here depends on today's date or on data.js. The tests are main's (PR 117). On v2 holiday.py writes no
HTML and returns the page as a model that src/build/shows.js draws, so here they read each night's lines, in the page's
own words, from that model.
Run: python3 -m unittest discover tests
"""
import datetime as dt, os, sys, unittest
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
    """{date: [(show, what its line says)]} for the made-up week, in the page's order."""
    c = {"EPISODES": episodes, "GRID": GRID, "SKIPS": [list(s) for s in skips], "LISTED_THROUGH": listed, "FULL": {},
         "UPDATED": "2026-12-13", "WWHL": {"airings": {}, "off": [], "guests": {}}}
    with mock.patch.object(showpages, "today_ny", lambda: dt.date(2026, 12, 13)):
        page = holiday.build(c, showpages, [], lambda show, *words: show)
    return {d["id"]: [(r["show"], "".join(r["what"])) for r in d["rows"]] for d in page["days"] if d["t"] == "day"}


NEW_EARLY = ("Early", "New · 8:00 PM ET · S1 E2")
NONE_LATE = ("Late", "No new episode · No new episode listed")


class OneLinePerShow(unittest.TestCase):
    def test_a_show_off_its_usual_time_is_listed_once(self):
        nights = build([ep(WED, "20:00", "Early"), ep(WED, "21:15", "Late")])
        self.assertEqual(nights[WED], [NEW_EARLY, ("Late", "New · 9:15 PM ET · S1 E2")])

    def test_an_earlier_time_counts_too(self):
        nights = build([ep(WED, "20:00", "Early"), ep(WED, "19:30", "Late")])
        self.assertEqual(nights[WED], [("Late", "New · 7:30 PM ET · S1 E2"), NEW_EARLY])

    def test_no_not_announced_line_past_the_listings(self):
        nights = build([ep(WED, "20:00", "Early"), ep(WED, "21:15", "Late")], listed="2026-12-20")
        self.assertEqual(nights[WED], [NEW_EARLY, ("Late", "New · 9:15 PM ET · S1 E2")])


class RulesThatStay(unittest.TestCase):
    """What the fix must not change."""

    def test_a_show_with_no_episode_still_says_so(self):
        self.assertEqual(build([ep(WED, "20:00", "Early")])[WED], [NEW_EARLY, NONE_LATE])

    def test_a_show_with_no_episode_past_the_listings_is_not_announced(self):
        nights = build([ep(WED, "20:00", "Early")], listed="2026-12-20")
        self.assertEqual(nights[WED], [NEW_EARLY, ("Late", "Usual 9:00 PM slot · not announced yet")])

    def test_an_episode_on_another_night_does_not_hide_the_line(self):
        nights = build([ep(WED, "20:00", "Early"), ep(THU, "21:15", "Late")])
        self.assertEqual(nights[WED], [NEW_EARLY, NONE_LATE])

    def test_an_explicit_skip_keeps_its_reason(self):
        nights = build([ep(WED, "20:00", "Early")], skips=[(THU, "Eve", "Holiday movies all evening")])
        self.assertEqual(nights[THU], [("Eve", "No new episode · Holiday movies all evening")])

    def test_after_shows_never_get_a_line(self):
        self.assertEqual(build([])[WED], [("Early", "No new episode · No new episode listed"), NONE_LATE])

    def test_another_show_in_the_slot_replaces_the_usual_one(self):
        nights = build([ep(WED, "20:00", "Early"), ep(WED, "21:00", "Newcomer")])
        self.assertEqual(nights[WED], [NEW_EARLY, ("Newcomer", "New · 9:00 PM ET · S1 E2")])


if __name__ == "__main__":
    unittest.main()
