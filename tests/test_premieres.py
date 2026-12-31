"""D-59: /premieres, the "new or a rerun" answers and the smaller returning shows' pages. The model is tested on made-up data;
the built pages are read as they stand."""
import datetime as dt
import html
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import showpages  # noqa: E402
from src.build import premieres  # noqa: E402

TODAY = dt.date(2026, 12, 30)
DATA = {
    "UPDATED": "2026-12-30", "FULL": {"RHOA": "The Real Housewives of Atlanta", "RHONJ": "The Real Housewives of New Jersey"},
    "PREMIERES": [{"date": "2027-02-15", "time": "21:00", "show": "Summer House", "title": "Summer House S11", "st": "rep"},
                  {"date": "2026-12-30", "time": "", "show": "RHONJ", "title": "The Real Housewives of New Jersey S15", "st": "ok"},
                  {"date": "2026-12-29", "time": "20:00", "show": "Winter House", "title": "Winter House S4", "st": "ok"}],
    "RADAR": [["RHOA S18", "Expected March", "rep", "https://example.com/a", "2026-12-30"], ["Summer House S11", "Dated now", "rep", "https://example.com/b", "2026-12-30"],
              ["Holiday weeks", "No new WWHL", "ok", "https://example.com/c", "2026-12-30"]],
    "HISTORY": [["2026-12-29", "Winter House", "S4", "Tue"], ["2026-01-08", "Ladies of London", "Series premiere", "Thu"]]}


def read(f):
    with open(os.path.join(ROOT, f), encoding="utf-8") as fh:
        return fh.read()


def text(f):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", read(f))))


class TheModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = premieres.model(DATA, TODAY, {"RHOA": "rhoa"}, showpages.t12)

    def test_dated_ones_are_in_order_and_today_counts(self):
        self.assertEqual([(r["name"], r["season"], r["when"]) for r in self.m["dated"]],
                         [("The Real Housewives of New Jersey", "Season 15", ""), ("Summer House", "Season 11", "9:00 PM ET")])
        self.assertEqual(self.m["year"], 2027)

    def test_waiting_leaves_out_what_has_a_date_and_what_is_no_season(self):
        self.assertEqual([(r["name"], r["short"], r["slug"], r["text"]) for r in self.m["waiting"]], [("The Real Housewives of Atlanta", "RHOA", "rhoa", "Expected March")])

    def test_a_premiere_moves_to_already_started_the_next_day_and_only_once(self):
        self.assertEqual([(r["name"], r["season"], r["iso"]) for r in self.m["recent"]], [("Winter House", "Season 4", "2026-12-29"), ("Ladies of London", "", "2026-01-08")])


class TheBuiltPage(unittest.TestCase):
    def test_it_says_every_row_of_data_js_and_no_guess(self):
        c, page = showpages.load(), text("premieres.html")
        for p in c["PREMIERES"]:
            self.assertIn(c["FULL"].get(p["show"], p["show"]), page)
        for r in c["RADAR"]:
            (self.assertIn if premieres.split(r[0]) else self.assertNotIn)(r[1], page)
        self.assertNotIn("Our guess", page)
        self.assertNotIn("pattern", page)

    def test_it_can_be_found(self):
        self.assertIn("https://clubhousetonight.com/premieres<", read("sitemap.xml"))
        self.assertIn('"/premieres"', read("sw.js"))
        for f in ["index.html"] + [s + ".html" for s in json.loads(read("showpages.json"))]:
            self.assertIn('href="/premieres"', read(f), f)


class NewOrARerun(unittest.TestCase):
    def test_every_show_page_asks_and_answers_it(self):
        for s in json.loads(read("showpages.json")):
            if s == "wwhl":
                continue
            # read off the page's own question list: an episode title can hold "Is" too ("Your Energy Is Tragic, Tragic")
            m = re.search(r'"name": "Is ([^"?]+) new tonight or a rerun\?", "acceptedAnswer": \{"@type": "Answer", "text": "([^"]+)"', read(s + ".html"))
            self.assertTrue(m, s)
            self.assertTrue(m.group(2).startswith("Yes, it's new, not a rerun.") or f"Any {m.group(1)} on Bravo tonight is a rerun." in m.group(2), s)

    def test_the_peacock_morning_is_the_day_after(self):
        self.assertEqual([showpages.next_day(d) for d in ("Mon", "Sat", "Sun")], ["Tuesday", "Sunday", "Monday"])


class SmallerShows(unittest.TestCase):
    def test_each_returning_show_has_its_page_past_seasons_and_status(self):
        c, past = showpages.load(), json.loads(read("data/past-seasons.json"))["shows"]
        for show, x in past.items():
            page = text(showpages.slug(show) + ".html")
            self.assertIn(x["episodes"][-1]["title"], page, show)
            days = [s["premiere"] for s in x["seasons"]]
            self.assertEqual(days, sorted(days), show)
            self.assertIn(show, c["SHOWS"], show)

    def test_the_past_seasons_file_is_not_published(self):
        self.assertIn('from = "/data/past-seasons.json"', read("netlify.toml"))


if __name__ == "__main__":
    unittest.main()
