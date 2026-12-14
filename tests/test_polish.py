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


class ADropDown(unittest.TestCase):
    """D-42: found by drawing the pages in Safari's engine. With no appearance:none, Safari ignores the height and the padding."""

    def test_every_page_with_one_gets_our_box_and_arrow(self):
        rule = re.search(r"(?m)^select\.inp,form\[name=contact\] select\[name\]\{([^}]*)\}", read("src", "ui", "show.css")).group(1)
        self.assertIn("-webkit-appearance:none;appearance:none", rule)
        self.assertIn("background-image:linear-gradient(", rule)
        for f in ("about.html", "beta/slc-receipts/index.html", "extras/trips/index.html"):
            page = read(*f.split("/"))
            self.assertIn("<select", page)
            self.assertTrue("select.inp,form[name=contact] select[name]{" in page or "/assets/extras.css" in page, f)


class TheExtrasMenu(unittest.TestCase):
    """The consistency pass (D-42): the sideways row of Extras pages, which a finger could drag, is a button that names the
    page you are on and opens a menu like More. tests/test_tabs.py holds what it says and how it opens."""

    def test_it_lives_in_the_extras_stylesheet(self):
        """Only Extras pages have the menu, so its rules are not in the stylesheet the homepage loads (and weighs)."""
        for name in (".xb", "#xm"):
            self.assertNotIn(name, read("assets", "site.css"))
            self.assertIn(name + "{" if name == ".xb" else name + ":popover-open{", read("src", "ui", "extras.css"))
            self.assertNotIn(name[1:] + '"', read("index.html"))

    def test_the_draggable_row_is_gone(self):
        for f in ("src/ui/kit.css", "src/ui/extras.css", "assets/site.css", "assets/extras.css"):
            self.assertNotIn(".jumps", read(*f.split("/")), f)

    def test_it_is_the_more_sheets_look(self):
        kit = read("src", "ui", "kit.css")
        sheet = re.search(r"(?m)^nav:popover-open\{([^}]*)\}", kit).group(1)
        for part in ("border-radius:26px", "background:var(--solid)", "overscroll-behavior:contain", "max-height:"):
            self.assertIn(part, sheet)
        for f, sel in ((kit, "#menu"), (read("src", "ui", "extras.css"), "#xm")):
            own = re.search(r"(?m)^%s:popover-open\{([^}]*)\}" % sel, f).group(1)
            self.assertRegex(own, r"^inset:[^;]*$", sel + " adds only where it opens")


if __name__ == "__main__":
    unittest.main()
