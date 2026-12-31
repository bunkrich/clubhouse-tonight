"""Where a show's next season stands, and our guess at when it starts (D-56, Dec 30, 2026): src/build/next_season.py,
data/next-season.json and the section on the built show pages.

    python3 -m unittest tests.test_next_season

It reads the built pages, so run python3 build.py first."""
import copy
import datetime as dt
import glob
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.build import next_season as N  # noqa: E402
from src.data import loader  # noqa: E402

TODAY = dt.date(2026, 12, 30)
RHOP = [(8, "2023-11-05"), (9, "2024-10-06"), (10, "2025-10-05"), (11, "2026-10-11")]
NEWS = {"reported": "2026-12", "text": "It is filming.", "st": "rep", "src": "https://example.com/a"}


def entry(**k):
    return dict({"season": 12, "step": None, "checked": "2026-12-30"}, **k)


def sec(e=None, starts=RHOP, season=12, **k):
    return N.section({"shows": {"RHOP": e} if e else {}}, "RHOP", season, TODAY, starts, **k)


class TheGuess(unittest.TestCase):
    def test_it_is_the_last_premiere_plus_the_shortest_and_longest_gap(self):
        self.assertEqual(N.guess(RHOP, 12, TODAY), {"when": "September to October 2027", "why": "Its last four seasons started 11 to 12 months apart."})

    def test_only_the_last_three_gaps_count(self):
        self.assertEqual(N.guess([(7, "2015-01-01")] + RHOP, 12, TODAY), N.guess(RHOP, 12, TODAY))

    def test_months_are_said_as_a_reader_says_them(self):
        d = dt.date
        self.assertEqual(N.between(d(2027, 9, 1), d(2027, 9, 30)), "September 2027")
        self.assertEqual(N.between(d(2027, 12, 1), d(2028, 2, 3)), "December 2027 to February 2028")

    def test_none_without_enough_seasons_in_a_row(self):
        self.assertIsNone(N.guess(RHOP[-2:], 12, TODAY))
        self.assertIsNone(N.guess([], 12, TODAY))
        self.assertIsNone(N.guess([RHOP[0], RHOP[1], RHOP[3]], 12, TODAY), "season 10 is missing, so its gap would be two seasons long")
        self.assertIsNone(N.guess(RHOP, 13, TODAY), "season 12 has not started")

    def test_a_window_that_has_begun_starts_now_and_one_that_has_gone_is_dropped(self):
        self.assertEqual(N.guess(RHOP, 12, dt.date(2027, 10, 2))["when"], "October 2027")
        self.assertIsNone(N.guess(RHOP, 12, dt.date(2027, 11, 1)))

    def test_past_premieres_come_from_all_three_places(self):
        data = {"premieres": {"X": {"1": "2023-01-01"}}}
        got = N.premieres(data, "X", 4, TODAY, [{"season": 2, "premiere": "2024-01-01"}, {"season": 4, "premiere": "2027-01-07"}],
                          [["2025-01-01", "20:00", "X", "S3 E1 · Hi"], ["2025-03-01", "20:00", "X", "S3 E10 · No"]])
        self.assertEqual(got, [(1, "2023-01-01"), (2, "2024-01-01"), (3, "2025-01-01")])


class TheSection(unittest.TestCase):
    def test_no_word(self):
        s = sec(entry())
        self.assertEqual(s["none"], "No word on Season 12 yet.")
        self.assertFalse(any(on for _, on in s["steps"]))
        self.assertIn("too few seasons", sec(entry(season=2), starts=RHOP[:1], season=2)["none"])

    def test_a_step_lights_the_ones_before_it(self):
        s = sec(entry(step="filmed", **NEWS))
        self.assertEqual([on for _, on in s["steps"]], [True, True, True, False, False])
        self.assertEqual(s["news"]["date"], "Dec 2026")

    def test_a_date_or_press_timing_replaces_the_guess(self):
        self.assertIn("guess", sec(entry()))
        for k in ({"dated": True}, {"timing": ["RHOP S12", "Expected May"]}):
            s = sec(entry(), **k)
            self.assertNotIn("guess", s)
            self.assertNotIn("none", s, "the page says what is known elsewhere")
            self.assertIsNone(N.answer(s, "RHOP"))
        self.assertTrue(all(on for _, on in sec(entry(), dated=True)["steps"]))

    def test_a_season_running_late_gets_no_guess(self):
        self.assertTrue(sec(entry()).get("guess"))
        self.assertFalse(sec(entry(late=True)).get("guess"), "the guess is made from the usual pattern, which a late season breaks")

    def test_an_ended_show_gets_no_guess(self):
        s = sec(entry(step="ended", **NEWS))
        self.assertTrue(s["ended"])
        self.assertNotIn("guess", s)
        self.assertIsNone(N.answer(s, "RHOP"))

    def test_an_entry_for_another_season_is_ignored(self):
        s = sec(entry(season=11, step="trailer", **NEWS))
        self.assertNotIn("news", s)
        self.assertFalse(any(on for _, on in s["steps"]))

    def test_nothing_known_is_no_section(self):
        self.assertIsNone(sec(starts=[]))
        self.assertIsNone(N.section(None, "RHOP", 12, TODAY, RHOP))

    def test_the_quick_answer_says_it_is_a_guess(self):
        q, a = N.answer(sec(entry()), "RHOP")
        self.assertEqual(q, "When does RHOP Season 12 premiere?")
        self.assertTrue(a.startswith("Bravo hasn't announced a date. Our guess is September to October 2027."))


class TheFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, N.FILE), encoding="utf-8") as f:
            cls.data = json.load(f)
        cls.site = loader.data(ROOT)
        cls.today = max(dt.date.fromisoformat(cls.site["UPDATED"]), max(dt.date.fromisoformat(e["checked"]) for e in cls.data["shows"].values()))

    def test_the_real_file_is_good(self):
        self.assertEqual(N.problems(self.data, self.site["SHOWS"], self.today), [])

    def test_each_mistake_is_named(self):
        good = {"shows": {"RHOP": entry(step="filming", **NEWS)}}
        self.assertEqual(N.problems(good, {"RHOP": 1}, TODAY), [])
        for change, says in (({"season": "12"}, "season"), ({"step": "date"}, "PREMIERES"), ({"step": "wrapped"}, "step"), ({"checked": "2027-01-02"}, "checked"),
                             ({"src": "https://www.bravotv.com/x"}, "bravotv"), ({"src": "javascript:1"}, "web address"), ({"st": "li"}, "st must"),
                             ({"text": ""}, "go together"), ({"reported": "2027-01"}, "reported"), ({"guess": "May"}, "field")):
            bad = copy.deepcopy(good)
            bad["shows"]["RHOP"].update(change)
            self.assertTrue(any(says in p for p in N.problems(bad, {"RHOP": 1}, TODAY)), change)
        self.assertTrue(N.problems(good, {}, TODAY))
        self.assertTrue(N.problems({"premieres": {"X": {"1": "2026-13-01"}}}, {}, TODAY))


class TheBuiltPages(unittest.TestCase):
    def test_a_guess_is_labelled_and_stays_on_the_show_pages(self):
        with open(os.path.join(ROOT, "showpages.json"), encoding="utf-8") as f:
            shows = {s + ".html" for s in json.load(f)}
        for p in glob.glob(os.path.join(ROOT, "*.*")):
            if not p.endswith((".html", ".json", ".txt", ".ics", ".md", ".xml")) or os.path.basename(p) in ("DESIGN.md", "CLAUDE.md"):
                continue
            with open(p, encoding="utf-8") as f:
                t = f.read()
            if os.path.basename(p) not in shows:
                self.assertNotIn("Our guess", t, p)
            for box in re.findall(r'<div class="guess">.*?</div>', t):
                self.assertIn('data-fact="label">Our guess<', box)
                self.assertIn("not a date from Bravo", box)


if __name__ == "__main__":
    unittest.main()
