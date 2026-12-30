"""The WWHL guest archive (/extras/wwhl-guests/) and the parts of /wwhl that go with it (Dec 30, 2026).

The data: one name per guest, the file's nights and then the site's own archive, with nothing counted twice. The pages: every
name in plain HTML on its year's page. /wwhl: the break, the dated list of who is on next, and the search. The search itself
runs in headless Chrome when there is one.
"""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tests", "parity"), os.path.join(ROOT, "scripts", "extras")):
    sys.path.insert(0, p)

import wwhl_guests  # noqa: E402
from parity import draw  # noqa: E402
from src.build import extras  # noqa: E402
from src.checks import dom  # noqa: E402

HAVE_CHROME = draw.browser() is not None


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


class TheData(unittest.TestCase):
    def test_one_name_per_guest(self):
        self.assertEqual(wwhl_guests.split("Nene Leakes & Kandi Burruss-Tucker"), ["NeNe Leakes", "Kandi Burruss"])
        self.assertEqual(wwhl_guests.split("Rachel Dratch, Erin Foster & Sara Foster"), ["Rachel Dratch", "Erin Foster", "Sara Foster"])
        for name, others in wwhl_guests.ONE.items():
            self.assertNotIn(name, wwhl_guests.NAME, f"{name} is both a name we use and another spelling of one")
            self.assertNotIn(name, others)

    def test_a_cast_night_keeps_its_title_and_names_nobody(self):
        self.assertEqual(wwhl_guests.night({"id": 0, "airdate": "2030-01-06", "name": "Below Deck Reunion Part 1"}), ["2030-01-06", [], "Below Deck reunion, part 1"])

    def test_the_sites_own_archive_takes_over_where_the_file_stops(self):
        doc = {"before": "2026-11-15", "nights": [["2026-11-12", ["A One", "B Two"], ""]]}
        arch = {"2026-11-12": {"guests": "Not Used"}, "2026-11-15": {"guests": "B Two & C Three"}, "2026-11-16": {"ep": 3}}
        self.assertEqual(extras.wwhl_nights(doc, arch), [["2026-11-12", ["A One", "B Two"], ""], ["2026-11-15", ["B Two", "C Three"], ""]])

    def test_two_episodes_on_one_date_are_one_night_for_a_guest(self):
        by = extras.wwhl_visits([["2020-01-01", ["A"], ""], ["2020-01-01", ["A", "B"], ""], ["2020-01-02", ["B"], ""]])
        self.assertEqual(by, {"B": ["2020-01-01", "2020-01-02"], "A": ["2020-01-01"]})

    def test_the_nights_checked_against_bravo(self):
        """Where TVmaze's list, Bravo's podcast and Bravo's own pages disagreed (scripts/extras/wwhl_guests.py says why)."""
        by = {n[0]: n[1] for n in extras.wwhl_nights()}
        self.assertEqual(by["2026-01-25"], ["Stacey Rusch", "Dr. Heavenly Kimes"])
        self.assertEqual(by["2026-04-28"], ["Lindsay Hubbard", "Bailey Taylor"])
        self.assertEqual(by["2026-05-19"], ["Lindsay Hubbard", "Kyle Cooke"])
        self.assertEqual(by["2026-05-20"], ["Tom Schwartz", "Luke Broderick"])

    def test_the_searchs_file_holds_the_same_nights(self):
        nights = extras.wwhl_nights()
        d = extras.wwhl_data(nights)
        self.assertEqual([[n[0], [d["g"][i] for i in n[1]], n[2] if len(n) > 2 else ""] for n in d["n"]], nights)
        self.assertEqual(json.loads(read(extras.WWHL_DATA)), json.loads(json.dumps(d)), "the built file is behind: run python3 build.py")
        self.assertIn("Erika Girardi", d["a"][d["g"].index("Erika Jayne")])

    def test_every_year_with_nights_has_a_page(self):
        """Raise WWHL_LAST in src/build/extras.py, and the same year in src/checks/output.py, when this fails."""
        self.assertLessEqual(max(int(n[0][:4]) for n in extras.wwhl_nights()), extras.WWHL_LAST)


class ThePages(unittest.TestCase):
    def test_every_name_is_in_plain_html_on_its_years_page(self):
        pages = {}
        for d, guests, title in extras.wwhl_nights():
            text = pages.setdefault(d[:4], dom.parse(read("extras", "wwhl-guests", d[:4], "index.html")).text)
            for word in guests + ([title] if title else []):
                self.assertIn(" ".join(word.split()), text, d)
        self.assertEqual(len(pages), 18)

    def test_a_year_with_no_night_yet_says_so(self):
        o = extras.wwhl([["2026-12-21", ["A", "B"], ""]])
        self.assertEqual([(y["year"], y["episodes"]) for y in o["years"][:2]], [(2027, 0), (2026, 1)])

    def test_the_source_is_named(self):
        for f in extras.WWHL_PAGES:
            page = read(f)
            self.assertIn('href="https://www.tvmaze.com/shows/2836/watch-what-happens-live"', page, f)
            self.assertIn("CC BY-SA 4.0", page, f)

    def test_wwhl_has_the_search(self):
        page = read("wwhl.html")
        self.assertRegex(page, r'<form class="find" action="/extras/wwhl-guests/" role="search">.*?name="q"')
        self.assertIn('<a href="/extras/wwhl-guests/"', page)


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class TheSearch(unittest.TestCase):
    PLAN = """[
      ["asked in the address", function(){}, snap],
      ["another name", function(){type("erika girardi")}, snap],
      ["accents and capitals", function(){type("KHLOÉ kard")}, snap],
      ["a night with no guest list", function(){type("schitt")}, snap],
      ["nobody", function(){type("zzqx <b>")}, snap],
      ["one letter", function(){type("a")}, snap]]"""

    def test_what_it_finds(self):
        before = ('var type=function(s){var b=document.getElementById("wq");b.value=s;b.dispatchEvent(new Event("input"))};'
                  'var snap=function(){return JSON.stringify({say:document.getElementById("say").textContent,'
                  'names:[].map.call(document.querySelectorAll("#found summary span"),function(x){return x.firstChild.nodeValue}),'
                  'open:document.querySelectorAll("#found details[open]").length,first:(document.querySelector("#found li")||{}).textContent||"",'
                  'bold:document.querySelectorAll("#say b").length})};')
        drawn = draw.draw_extras(ROOT, extras.WWHL, "2026-12-30T15:00:00-05:00", start="/?q=nene", taps=draw.steps(self.PLAN, before=before), budget=9000)
        self.assertNotIn("error", drawn)
        got = {k: json.loads(v) for k, v in draw.notes(drawn).items()}
        a = got["asked in the address"]
        self.assertEqual((a["names"], a["open"], a["say"]), (["NeNe Leakes"], 1, "1 guest found."))
        self.assertRegex(a["first"], r"^[A-Z][a-z]{2} \d+, 20\d\dwith ")
        self.assertEqual(got["another name"]["names"], ["Erika Jayne"])
        self.assertEqual(got["accents and capitals"]["names"], ["Khloé Kardashian"])
        self.assertIn("Specials and cast nights", got["a night with no guest list"]["names"])
        self.assertEqual((got["nobody"]["names"], got["nobody"]["bold"]), ([], 0))
        self.assertIn("No guest matches “zzqx <b>”", got["nobody"]["say"])
        self.assertEqual((got["one letter"]["names"], got["one letter"]["say"]), ([], ""))


if __name__ == "__main__":
    unittest.main()
