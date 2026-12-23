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
NONE_LATE = ("Late", "No new episode listed")   # said once (DES-19): it read "No new episode · No new episode listed"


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
        self.assertEqual(build([])[WED], [("Early", "No new episode listed"), NONE_LATE])

    def test_a_reason_that_already_says_no_new_episode_is_not_said_twice(self):
        """DES-19: "No new episode · Christmas Eve: Bravo's grid has holiday movies all evening, no new episode" said it twice."""
        reason = "Christmas Eve: TEST FIXTURE grid has holiday movies all evening, no new episode"
        nights = build([ep(WED, "20:00", "Early")], skips=[(THU, "Eve", reason)])
        self.assertEqual(nights[THU], [("Eve", reason)])
        other = "Another show premieres in the slot; TEST FIXTURE grid lists no new Eve that night"
        self.assertEqual(build([], skips=[(THU, "Eve", other)])[THU], [("Eve", other)])

    def test_a_night_waiting_alone_does_not_repeat_its_date(self):
        """DES-19: a card for one night still waiting on listings read "Not listed yet · Sun, Jan 3", then "Sun, Jan 3" again."""
        def waits(listed):
            c = {"EPISODES": [ep(WED, "20:00", "Early")], "GRID": GRID, "SKIPS": [], "LISTED_THROUGH": listed, "FULL": {},
                 "UPDATED": "2026-12-13", "WWHL": {"airings": {}, "off": [], "guests": {}}}
            with mock.patch.object(showpages, "today_ny", lambda: dt.date(2026, 12, 13)):
                page = holiday.build(c, showpages, [], lambda show, *words: show)
            return [(d["span"], [r["id"] for r in d["rows"]]) for d in page["days"] if d["t"] == "wait"]
        self.assertEqual(waits("2026-12-31"), [("Fri, Jan 1 – Sun, Jan 3", ["2027-01-01", "2027-01-02", "2027-01-03"])], "a run keeps its span")
        self.assertEqual(waits("2027-01-02"), [("", ["2027-01-03"])], "one night alone has none")

    def test_another_show_in_the_slot_replaces_the_usual_one(self):
        nights = build([ep(WED, "20:00", "Early"), ep(WED, "21:00", "Newcomer")])
        self.assertEqual(nights[WED], [NEW_EARLY, ("Newcomer", "New · 9:00 PM ET · S1 E2")])


def model(today, episodes=(), arch=None, skips=(), listed="2027-01-02", wwhl=None):
    """The whole page model on a made-up day (TEST FIXTURE data)."""
    c = {"EPISODES": [list(e) for e in episodes], "GRID": GRID, "SKIPS": [list(s) for s in skips], "LISTED_THROUGH": listed, "FULL": {},
         "UPDATED": today.isoformat(), "WWHL": wwhl or {"airings": {}, "off": [], "guests": {}}}
    with mock.patch.object(showpages, "today_ny", lambda: today):
        return holiday.build(c, showpages, [], lambda show, *words: show, arch)


def lines(m):
    return {d["id"]: [(r["show"], "".join(r["what"])) for r in d["rows"]] for d in m["days"] if d["t"] == "day"}


# The archive (history.json) as it stands in January: data.js has dropped the December nights (it keeps 8 days).
ARCH = {"episodes": [["2026-12-23", "20:00", "Early", "S1 E5 · Test Episode", "ok", "TEST FIXTURE synopsis."]],
        "wwhl": {"2026-12-21": {"ep": 208, "at": "2026-12-21 21:00", "st": "ok", "guests": "Test Guest & Other Guest", "gst": "ok"}}}
XMAS_EVE_SKIP = ("2026-12-24", "Eve", "Christmas Eve: TEST FIXTURE movies all evening")


class AfterTheSeason(unittest.TestCase):
    """Audit SEO-03: from Jan 11 the page turned into a "not listed yet" card for next December and dropped the record of
    what aired. Now the season that ended stays, in the past tense, until data.js lists next season's nights."""

    def test_in_january_the_season_that_ended_stays_with_what_aired(self):
        for day in (dt.date(2027, 1, 11), dt.date(2027, 1, 12), dt.date(2027, 6, 1), dt.date(2027, 12, 19)):
            m = model(day, arch=ARCH, skips=[XMAS_EVE_SKIP])
            self.assertEqual(m["h1"], "Bravo Holiday Schedule 2026", day)
            self.assertEqual(m["title"], "Bravo Holiday Schedule 2026: Christmas & New Year's", day)
            self.assertEqual([d["t"] for d in m["days"]], ["day"] * 15, "every night of the season gets its card, none waits for listings")
            self.assertEqual((m["days"][0]["id"], m["days"][-1]["id"]), ("2026-12-20", "2027-01-03"))
            got = lines(m)
            self.assertEqual(got[WED], [("Early", "New · 8:00 PM ET · S1 E5 · Test Episode")], "from the archive")
            self.assertEqual(got["2026-12-21"], [("WWHL", "New · 9:00 PM ET · Episode 208 · Test Guest & Other Guest")])
            self.assertEqual(got[THU], [("Eve", "No new episode · Christmas Eve: TEST FIXTURE movies all evening")])
            self.assertNotIn("not announced", repr(got), "the weekly grid is this season's, so a past night never guesses from it")
            self.assertNotIn("No new episode listed", repr(got))
            lead = "".join(m["ans"])
            self.assertTrue(lead.startswith("What aired on Bravo over the holidays, Sun, Dec 20, 2026 – Sun, Jan 3, 2027"), lead)
            self.assertNotIn("Listings run through", lead)
            self.assertEqual([q for q, _ in m["qa"]][:2], ["Was there new Bravo on Christmas Eve 2026?", "Was there new Bravo on Christmas Day 2026?"])
            self.assertEqual(dict(m["qa"])["Was there new Bravo on Christmas Day 2026?"], "No. Bravo aired no new episodes on Fri, Dec 25, 2026.")

    def test_next_season_takes_over_once_data_js_lists_one_of_its_nights(self):
        m = model(dt.date(2027, 1, 12), episodes=[["2027-12-22", "20:00", "Early", "S2 E3", "ok", ""]], arch=ARCH)
        self.assertEqual(m["h1"], "Bravo Holiday Schedule 2027")
        self.assertEqual(m["days"][0]["id"] if m["days"][0]["t"] == "day" else m["days"][0]["rows"][0]["id"], "2027-12-20")
        lead = "".join(m["ans"])
        self.assertNotIn("Listings run through Sat, Jan 2", lead, "no promise dated before the nights it is about")
        self.assertIn("Listings don't reach Mon, Dec 20 – Mon, Jan 3 yet", lead)

    def test_until_jan_10_the_season_is_as_it_was(self):
        m = model(dt.date(2027, 1, 10), arch=ARCH, listed="2027-01-16")
        self.assertEqual(m["h1"], "Bravo Holiday Schedule 2026")
        self.assertTrue("".join(m["ans"]).startswith("Every new episode, skipped night and WWHL break from Dec 20 to Jan 3"))
        self.assertEqual(m["qa"][0][0], "Is there new Bravo on Christmas Eve 2026?")

    def test_in_season_a_night_data_js_has_dropped_still_shows_what_aired(self):
        """From Dec 29 data.js no longer holds Dec 20 and 21. The page said "No new episode listed" for a show that aired."""
        got = lines(model(dt.date(2026, 12, 31), arch=ARCH))
        self.assertEqual(got[WED], [("Early", "New · 8:00 PM ET · S1 E5 · Test Episode"), NONE_LATE])

    def test_the_title_and_description_keep_their_words(self):
        """The search experiment runs until Dec 27: the in-season title and description are unchanged."""
        m = model(dt.date(2026, 12, 13), listed="2026-12-25")
        self.assertEqual(m["title"], "Bravo Holiday Schedule 2026: Christmas & New Year's")
        self.assertEqual(m["desc"], "Is your Bravo show new on Christmas or New Year's? Every new episode and skipped night, Dec 20 – Jan 3, updated as Bravo announces them.")


if __name__ == "__main__":
    unittest.main()
