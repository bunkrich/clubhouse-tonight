"""The titles and descriptions people see in Google (Dec 14, 2026). They use the words people search, say the same thing as
the page, and never promise a new episode on a night without one."""
import datetime as dt
import html
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import showpages  # noqa: E402

MON = dt.date(2026, 12, 14)


class Titles(unittest.TestCase):
    def test_the_words_people_search(self):
        self.assertEqual(showpages.page_title("Southern Charm"), "What Night & Time Is Southern Charm On? Next Episode & Peacock")
        self.assertEqual(showpages.page_title("RHONY"), "Is RHONY On Tonight? Next New Episode, Time & Peacock")
        self.assertEqual(showpages.page_title("RHONJ", "15"), "When Is RHONJ Back? Season 15 Episodes & Peacock")

    def test_long_names_get_a_shorter_ending(self):
        for name in ("Small Town Trouble: Texas", "Below Deck Down Under", "Below Deck Sailing Yacht", "Ladies of London: The New Reign",
                     "Summer House: Martha's Vineyard", "Married to Medicine"):
            for wrapped in ("", "12"):
                t = showpages.page_title(name, wrapped)
                self.assertLessEqual(len(t), showpages.TITLE_MAX, t)
                self.assertIn(name, t)

    def test_tonight_is_only_a_question_or_true(self):
        """A show's title never states that it's on tonight; WWHL's says "tonight" only on a day with a show."""
        for name in ("Southern Charm", "RHOP", "Below Deck", "Small Town Trouble: Texas"):
            t = showpages.page_title(name)
            self.assertTrue("Tonight" not in t or t.startswith("Is "), t)
        self.assertIn("Tonight & This Week", showpages.wwhl_title(["2026-12-14", "2026-12-15"], MON))
        self.assertEqual(showpages.wwhl_title(["2026-12-15"], MON), "WWHL Guests This Week: Watch What Happens Live Schedule")
        for nights in ([], ["2026-12-27"]):
            self.assertEqual(showpages.wwhl_title(nights, MON), "WWHL Guests & Schedule: Watch What Happens Live")


@unittest.skipUnless(shutil.which("node"), "needs node")
class Pages(unittest.TestCase):
    """The real pages, made from the real data.js in a throwaway folder."""
    @classmethod
    def setUpClass(cls):
        cls.dir, cls.back = tempfile.mkdtemp(), os.getcwd()
        for f in os.listdir(ROOT):
            if f.endswith((".py", ".js", ".json")):
                shutil.copy(os.path.join(ROOT, f), cls.dir)
        updated = re.search(r'UPDATED\s*=\s*"([\d-]+)"', open(os.path.join(ROOT, "data.js")).read()).group(1)
        os.chdir(cls.dir)
        try:
            with mock.patch.object(showpages, "today_ny", lambda: dt.date.fromisoformat(updated)):
                cls.pages = {p: open(p + ".html").read() for p in showpages.run()}
        finally:
            os.chdir(cls.back)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def test_title_description_and_structured_data_agree(self):
        seen = set()
        for page, h in self.pages.items():
            title = html.unescape(re.search("<title>(.*?)</title>", h).group(1))
            desc = html.unescape(re.search('name="description" content="(.*?)"', h).group(1))
            with self.subTest(page=page):
                self.assertLessEqual(len(title), showpages.TITLE_MAX, title)
                self.assertLessEqual(len(desc), 160, desc)
                self.assertNotIn("tonight", desc.lower())     # Google may show it tomorrow
                lds = [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)]
                self.assertEqual(next(x["name"] for x in lds if x["@type"] == "WebPage"), title)
                faq = next((x for x in lds if x["@type"] == "FAQPage"), {"mainEntity": []})
                for q in faq["mainEntity"]:                   # nothing for search engines that a visitor can't read
                    self.assertIn(html.escape(q["acceptedAnswer"]["text"]), h)
                self.assertNotIn(title, seen)
                seen.add(title)

    def test_wwhl_names_this_weeks_guests_on_the_page(self):
        h = html.unescape(self.pages["wwhl"])
        if not re.search(r"Who are the WWHL guests this week\?", h):
            self.skipTest("no guests announced in this data")
        self.assertIn("Guests are from", h)

    def test_descriptions_carry_no_date(self):
        """Google can show a description days after it read the page, so it never names a day or a date."""
        days = r"\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun),|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w* \d"
        for page, h in self.pages.items():
            desc = html.unescape(re.search('name="description" content="(.*?)"', h).group(1))
            with self.subTest(page=page):
                self.assertNotRegex(desc, days)


if __name__ == "__main__":
    unittest.main()
