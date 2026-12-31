"""The day-of Tonight card on a phone (Brent, Dec 21, 2026, D-48). DESIGN.md 4.5 is the rule; this file holds the page to it.

    python3 -m unittest tests.test_dayof

Under 900 px the Tonight card's tall rows lead with the show: the glyph at the left, the time as a small line, a big name,
and the episode's summary under its title until the row opens. From 900 px nothing changes. The summary is the data's own
text, so the tests check it is that text, only on tonight's rows, and hidden from screen readers (the panel keeps the fact).
Every made-up show and episode here is a TEST FIXTURE: none of it is real, and none of it is ever published.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import test_tonight as T  # noqa: E402

SUMMARY = "A made-up summary for the test fixture only."
EP = [T.NIGHT, "20:00", "RHONY", "S1 E1 · Made Up", "ok", SUMMARY, None, "", None]
LATER = [T.NEXT, "20:00", "RHONY", "S1 E2 · Made Up Too", "ok", SUMMARY, None, "", None]


def css():
    with open(os.path.join(ROOT, "src/ui/home.css")) as f:
        return f.read()


def phone_block():
    m = re.search(r"@media \(max-width:899\.98px\)\{\n(.*?)\n\}", css(), re.S)
    assert m, "the day-of card's phone rules are missing from src/ui/home.css"
    return m.group(1)


class TheSummary(unittest.TestCase):
    def setUp(self):
        self.seen = T.one(eps=[EP, LATER], ww=T.NO_WWHL)

    def test_tonights_row_shows_its_own_summary_hidden_from_screen_readers(self):
        pv = T.card(self.seen).all(".row .pv")
        self.assertEqual(len(pv), 1)
        self.assertEqual(pv[0].text.strip(), SUMMARY)
        self.assertEqual(pv[0].get("aria-hidden"), "true")

    def test_the_panel_still_holds_the_summary_as_a_fact(self):
        self.assertTrue(T.card(self.seen).one('.panel [data-fact="syn"]'))

    def test_other_nights_rows_have_no_summary_in_the_closed_row(self):
        self.assertEqual(T.card(self.seen, T.NEXT).all(".pv"), [])

    def test_a_row_with_no_summary_draws_none(self):
        bare = EP[:5] + [""] + EP[6:]
        self.assertEqual(T.card(T.one(eps=[bare], ww=T.NO_WWHL)).all(".pv"), [])


class TheLook(unittest.TestCase):
    def test_the_summary_is_hidden_unless_the_phone_rules_show_it(self):
        self.assertIn(".pv{display:none}", css())
        self.assertIn(".do .pv{display:-webkit-box", phone_block())

    def test_on_a_phone_the_bar_goes_and_the_summary_leaves_an_open_row(self):
        b = phone_block()
        self.assertIn(".do .row>button::before{display:none}", b)
        self.assertIn(".do [aria-expanded=true] .pv{display:none}", b)

    def test_the_name_leads(self):
        self.assertIn(".do .what b{font-size:21px", phone_block())


# ------------------------------------------------------------------------------------------------- in a browser
# The fixture night plus a show that skips it (TEST FIXTURE: Southern Charm was not really off that night).
OFF_NODE = """
const path = require("path"), [repo, root, night] = process.argv.slice(1);
const loader = require(path.join(repo, "src/data/loader.js")), real = loader.data;
loader.data = r => Object.assign(JSON.parse(JSON.stringify(real(r))), { SKIPS: [[night, "Southern Charm", "Holiday: no new episode"]] });
process.stdout.write(require(path.join(repo, "src/build/home.js")).render({ root, build: "abcdefabcdef", desc: "A test page.", seo: "A test page for search.", pages: [] }));
"""
LINES = """function(){
  var c=d.getElementById("fr").contentDocument.querySelector("#days .day.now");
  return JSON.stringify([].map.call(c.querySelectorAll(".row"),function(r){
    var t=r.querySelector(".tm small,.tm [data-fact=time]"),n=r.querySelector(".what b"),a=t.getBoundingClientRect(),b=n.getBoundingClientRect();
    return {name:n.textContent,says:t.textContent,from:Math.round(a.left-b.left),tall:Math.round(a.height),over:a.bottom<=b.top+1}}))}"""


@unittest.skipUnless(T.HAVE_CHROME, "the browser tests need headless Chrome")
class OnAPhone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = T.fixture_home.build()
        cls.addClassCleanup(shutil.rmtree, cls.home, ignore_errors=True)
        r = subprocess.run(["node", "-e", OFF_NODE, ROOT, cls.home, T.NIGHT], capture_output=True, text=True, env=dict(os.environ, CT_NOW=T.NOW), timeout=60)
        if r.returncode or "</html>" not in r.stdout:
            raise AssertionError("the page could not be drawn: " + r.stderr.strip()[-400:])
        with open(os.path.join(cls.home, "index.html"), "w", encoding="utf-8") as f:
            f.write(r.stdout)

    def rows(self, width):
        plan = '[["loaded", %s, %s, %s]]' % (T.test_rows.FRAME % (width, "/"), LINES, T.test_rows.READY)
        return json.loads(T.draw.notes(T.draw.draw(self.home, T.NOW, start="/", taps=T.draw.steps(plan), budget=8000))["loaded"])

    def test_off_this_week_is_one_line_over_the_name_like_a_time(self):
        """Dec 30, 2026: the line sat in the middle of the row, on two lines, while every other row's started where its name does."""
        rows = self.rows(430)
        self.assertEqual([r["name"] for r in rows if r["says"] == "Off this week"], ["Southern Charm"])
        self.assertGreater(len(rows), 1, "an ordinary row to compare it with")
        for r in rows:
            self.assertEqual(r["from"], 0, r["name"] + ": the line starts where the name does")
            self.assertTrue(r["over"], r["name"] + ": and sits over it")
            self.assertLess(r["tall"], 24, r["name"] + ": on one line")


if __name__ == "__main__":
    unittest.main()
