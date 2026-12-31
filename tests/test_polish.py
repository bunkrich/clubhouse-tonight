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
        pages = ["premieres.html", "about.html", "widget.html", "developers.html", "holiday-schedule.html"] + [s + ".html" for s in json.loads(read("showpages.json"))]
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
    """The consistency pass (D-42) made the sideways row of Extras pages a button with a menu of its own. The final polish
    (D-44) folded that menu into the site's one menu, the same on every page; tests/test_tabs.py holds it."""

    def test_the_extras_menu_is_gone_from_every_stylesheet_and_page(self):
        for f in ("src/ui/kit.css", "src/ui/extras.css", "assets/site.css", "assets/extras.css", "index.html", "extras/index.html", "extras/watch/index.html"):
            text = read(*f.split("/"))
            self.assertNotIn(".xb", text, f)
            self.assertNotIn("#xm", text, f)
            self.assertNotIn('popovertarget="xm"', text, f)

    def test_the_draggable_row_is_gone(self):
        for f in ("src/ui/kit.css", "src/ui/extras.css", "assets/site.css", "assets/extras.css"):
            self.assertNotIn(".jumps", read(*f.split("/")), f)

    def test_every_extras_page_reaches_every_other_from_the_one_menu(self):
        want = ["/extras/", "/extras/watch/", "/extras/watch/holidays/", "/extras/trips/", "/extras/spots/", "/extras/iconic/", "/extras/rewatch/"]
        for f in ("extras/index.html", "extras/trips/index.html", "extras/watch/rhobh/index.html"):
            nav = re.search(r'<nav class="mn" id="nav" popover aria-label="Site">(.*?)</nav>', read(*f.split("/")), re.S).group(1)
            self.assertEqual([h for h in re.findall(r'href="([^"]+)"', nav) if h.startswith("/extras/")], want, f)

if __name__ == "__main__":
    unittest.main()
