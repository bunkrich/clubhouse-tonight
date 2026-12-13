"""The polish pass (D-40): one back link on every page that has one, every page top left-aligned, and the row of
Extras pages kept off the homepage's stylesheet. The quiet Tonight card's height is held in tests/test_states.py and
the holiday page's open top in tests/test_show_tiles.py."""
import glob
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


CHEVRON = '<a class="back" href="/" data-track="nav"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m14 6-6 6 6 6"/></svg>Tonight\'s schedule</a>'


class TheBackLink(unittest.TestCase):
    def test_every_page_with_a_way_back_uses_the_one_back_link(self):
        pages = ["about.html", "widget.html", "developers.html", "holiday-schedule.html"] + [s + ".html" for s in json.loads(read("showpages.json"))]
        for f in pages:
            with self.subTest(page=f):
                html = read(f)
                self.assertEqual(html.count(CHEVRON), 1, f)
                self.assertNotIn("← Tonight's schedule", html, f + ": the old teal arrow link")

    def test_its_look_is_shared(self):
        kit = read("src", "ui", "kit.css")
        self.assertIn(".back{display:inline-flex;align-items:center;gap:2px;min-height:44px;font-size:14px;font-weight:650;color:var(--ink);text-decoration:none}", kit)
        self.assertNotIn(".back{", read("src", "ui", "showpage.css"), "one copy of the rule, in the stylesheet every page loads")


class TheExtrasTops(unittest.TestCase):
    CSS = read("src", "ui", "extras.css")

    def test_the_editorial_hero_is_left_aligned(self):
        hero = re.search(r"(?m)^\.hero\{([^}]*)\}", self.CSS).group(1)
        self.assertNotIn("text-align:center", hero)
        for sel in (".hero .eyebrow", ".hero h1", ".hero .lede"):
            decl = re.search(r"(?m)^" + re.escape(sel) + r"\{([^}]*)\}", self.CSS).group(1)
            self.assertNotRegex(decl, r"justify-content:center|margin:[^;]*auto|margin-inline:auto", sel)

    def test_every_extras_top_is_built_the_same(self):
        for f in glob.glob(os.path.join(ROOT, "extras", "**", "index.html"), recursive=True):
            html = open(f, encoding="utf-8").read()
            if '<header class="hero wrap">' in html:
                self.assertNotIn('style="text-align:center', html[html.index('<header class="hero wrap">'):][:2000], f)


class TheExtrasRow(unittest.TestCase):
    def test_it_lives_in_the_extras_stylesheet(self):
        """Only Extras pages have the row, so its rules are not in the stylesheet the homepage loads (and weighs)."""
        self.assertNotIn(".jumps", read("src", "ui", "kit.css"))
        self.assertNotIn(".jumps", read("assets", "site.css"))
        self.assertIn(".jumps{", read("src", "ui", "extras.css"))
        self.assertNotIn('class="jumps"', read("index.html"))

    def test_it_fades_at_its_right_edge(self):
        row = re.search(r"(?m)^\.jumps\{([^}]*)\}", read("src", "ui", "extras.css")).group(1)
        self.assertIn("mask-image:linear-gradient(90deg,#000 calc(100% - 28px),transparent)", row)
        self.assertIn("-webkit-mask-image:", row)
        self.assertRegex(row, r"padding:0 28px 4px 0", "the last name can scroll clear of the fade")


if __name__ == "__main__":
    unittest.main()
