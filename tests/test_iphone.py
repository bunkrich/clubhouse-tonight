"""Brent's iPhone findings of Dec 13 (D-41, and the consistency pass, D-42): the strip behind the status bar, where a
section's heading starts, and the other nights' cards.

    python3 -m unittest tests.test_iphone

1. In light mode the strip above the logo came out navy on an iPhone. A fixed strip in the colour the bar starts with
   (--top) sits behind the status bar on every page (src/ui/kit.css), the height of the safe area, so it is 0px tall where
   there is no notch. --top is the page colour, and on a show's page that colour tinted by the show (tests/test_show_tiles.py).
2. Every section's heading starts where the words in the card under it do, not at the card's edge (D-42: all of them, by one
   rule; D-41 had done two).
3. Every card on the homepage is as wide as the next, the Tonight card and the calendar card included (D-43, Dec 14; D-41 had let
   the other nights come out 6px further on a phone). Their rows get more room than the Tonight card's, 12px apart (D-42).
4. The strip was still navy in light on Dec 14: Safari paints it from the top bar, and only notices a change of theme when the bar
   itself has a colour. It has a trace of --top; a show's page, whose --top is tinted, has all of it (D-43).

The first classes read the sources and the built stylesheets; class InABrowser needs headless Chrome. A desktop
browser has no notch, so the strip's colour is held here by its rule; Brent checks it on his iPhone.
"""
import json
import os
import re
import shutil
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402

NOW = fixture_home.NOW
HAVE_CHROME = draw.browser() is not None


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def rule(css, sel):
    m = re.search(r"(?:^|[}\n])\s*" + re.escape(sel) + r"\{([^}]*)\}", css)
    return m and m.group(1)


class TheStatusBarStrip(unittest.TestCase):
    kit = read("src", "ui", "kit.css")

    def test_a_solid_strip_in_the_bars_colour_sits_behind_the_status_bar(self):
        strip = rule(self.kit, "body::after")
        self.assertTrue(strip, "the strip is body::after in kit.css")
        for decl in ('content:""', "position:fixed", "top:0", "left:0", "right:0", "height:env(safe-area-inset-top)",
                     "background:var(--top)", "pointer-events:none"):
            self.assertIn(decl, strip)
        self.assertIn("--top:var(--bg);", read("src", "ui", "tokens.css"), "the page colour, unless a page tints its top")

    def test_it_is_above_the_top_bar(self):
        bar = int(re.search(r"z-index:(\d+)", rule(self.kit, ".bar")).group(1))
        strip = int(re.search(r"z-index:(\d+)", rule(self.kit, "body::after")).group(1))
        self.assertGreater(strip, bar)

    def test_the_page_colour_is_the_one_the_browser_is_told(self):
        """--bg in each theme is the theme-color each page gives: white-lilac in light, the dark page in dark."""
        tokens = read("src", "ui", "tokens.css")
        light = re.search(r"--bg:(#[0-9a-f]{6})", tokens).group(1)
        dark = re.search(r"--bg:(#[0-9a-f]{6})", tokens[tokens.index("prefers-color-scheme:dark"):]).group(1)
        self.assertEqual((light, dark), ("#f1ecff", "#08051c"))
        for f in ("index.html", "about.html", "widget.html", "extras/index.html"):   # a show's page: tests/test_show_tiles.py
            html = read(f)
            self.assertIn('<meta name="theme-color" content="#f1ecff" media="(prefers-color-scheme: light)">', html, f)
            self.assertIn('<meta name="theme-color" content="#08051c" media="(prefers-color-scheme: dark)">', html, f)

    def test_the_bar_has_a_colour_of_its_own_so_safari_follows_a_change_of_theme(self):
        """Measured in WebKit on Dec 14: with the colour only on .bar::before, a page opened in dark and switched to light kept #08051d
        at the top for good. With a colour on .bar itself it turns at once. It is mixed with the page's, so a trace does where --top is the page's colour."""
        self.assertIn("background-color:color-mix(in srgb,var(--top) 4%,transparent)", rule(self.kit, ".bar"))
        self.assertIn("background-color:var(--top)", rule(read("src", "ui", "showpage.css"), ".showpg .bar"), "a tinted --top needs all of it, or the strip is the page's colour")

    def test_it_is_built_into_the_stylesheet_every_page_loads(self):
        self.assertIn("body::after{", read("assets", "site.css"))


class TheHomepageStyles(unittest.TestCase):
    home = read("src", "ui", "home.css")

    def test_every_heading_starts_at_its_cards_outer_edge(self):
        """D-44 (Brent's Dec 15 review): a section's heading starts at the card's outer left edge. D-42 had inset it to the
        card's words; no rule pads a heading, or the line under it, in from the edge any more."""
        kit = read("src", "ui", "kit.css")
        self.assertIsNone(rule(kit, "h2.sec,h2.sec+.sub"))
        self.assertNotRegex(re.sub(r"/\*.*?\*/", "", kit, flags=re.S), r"h2\.sec[^{]*\{[^}]*padding-(?:left|inline)")
        self.assertNotIn("#calh", self.home, "one rule for every heading, not one each")
        for card in (".cal", ".prem"):
            self.assertEqual(rule(self.home, card), "padding:var(--pad)", card)
        page = read("src", "pages", "home.html")
        self.assertIn('<h2 class="sec" id="calh">Put it in your calendar</h2><div class="cal card">', page)
        self.assertIn('<h2 class="sec" id="comh">Coming Up</h2><div class="premgrid"', page)

    def test_the_other_nights_rows_get_more_room_than_the_tonight_cards(self):
        self.assertNotIn("margin-inline:-", re.sub(r"\.strip\{[^}]*\}", "", self.home), "no card comes out past the page's edge")
        rows = re.search(r"@media \(max-width:1839\.98px\)\{(.*?)\n\}", self.home, re.S).group(1)   # under the 7-day strip (1840 px since D-44)
        self.assertIn(".day:not(.now) .row>:is(button,.rb){min-height:74px;padding:17px 14px 17px var(--rp)}", rows)
        self.assertIn(".day:not(.now) .row{margin-top:var(--gap2)}", rows)
        self.assertNotIn(".now", rows.replace(":not(.now)", ""), "the Tonight card is left as it is")


FRAME_AT = """function(){if(top!==window)return;var f=d.getElementById("fr");if(f)f.remove();f=d.createElement("iframe");f.id="fr";f.style.cssText="width:%dpx;height:900px;border:0";f.src="/";d.body.appendChild(f)}"""
READY = """function(){var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelector(".day")&&f.contentWindow.getComputedStyle(D.querySelector(".day")).paddingLeft!=="0px")}"""
MEASURE = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document;
  function r(e){var b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(W.innerWidth-b.right)]}
  function t(e){var g=D.createRange();g.selectNodeContents(e);var b=g.getBoundingClientRect();return [Math.round(b.left),Math.round(b.height)]}
  function pad(e){var s=W.getComputedStyle(e);return [s.paddingTop,s.paddingRight,s.paddingBottom,s.paddingLeft].join(" ")}
  var now=D.querySelector(".day.now"),next=D.querySelector(".day:not(.now)"),nr=next&&next.querySelector(".row>button"),tr=now&&now.querySelector(".row>button");
  return JSON.stringify({w:W.innerWidth,sideways:D.documentElement.scrollWidth>W.innerWidth,now:r(now),next:r(next),nowBig:now.classList.contains("big"),
    nowPad:tr&&pad(tr),nextPad:nr&&pad(nr),cal:t(D.getElementById("calh")),calCard:r(D.querySelector(".cal"))[0],com:t(D.getElementById("comh")),
    cards:[].filter.call(D.querySelectorAll("main .card"),function(e){return e.offsetWidth&&!e.parentNode.closest(".card")}).map(function(e){return [e.id||e.className].concat(r(e))}),
    prem:D.querySelector(".prem")?r(D.querySelector(".prem>header"))[0]:null,premCard:D.querySelector(".prem")?r(D.querySelector(".prem"))[0]:null,
    heads:[].map.call(D.querySelectorAll("h2.sec"),function(h){var c=h.parentNode.querySelector(".card")||h.closest(".wrap").querySelector(".card"),s=W.getComputedStyle(c);
      return [h.textContent,t(h)[0],Math.round(c.getBoundingClientRect().left)]})})}"""
FOLDER = None


def setUpModule():
    global FOLDER
    if HAVE_CHROME:
        FOLDER = fixture_home.build()


def tearDownModule():
    if FOLDER:
        shutil.rmtree(FOLDER, ignore_errors=True)


@unittest.skipUnless(HAVE_CHROME, "the browser tests need headless Chrome")
class InABrowser(unittest.TestCase):
    """The homepage as a browser draws it, at an iPhone's widths and at an iPad's."""
    seen = {}

    def look(self, width):
        if width not in self.seen:
            plan = '[["loaded", %s, %s, %s]]' % (FRAME_AT % width, MEASURE, READY)
            got = draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=8000)
            self.assertFalse(got.get("error"), got.get("error"))
            self.seen[width] = json.loads(draw.notes(got)["loaded"])
        return self.seen[width]

    def test_on_an_iphone_every_card_is_as_wide_as_the_next(self):
        for width in (375, 393, 430):
            with self.subTest(width=width):
                s = self.look(width)
                self.assertEqual(s["w"], width)
                self.assertFalse(s["sideways"], "nothing scrolls sideways")
                edge = round(max(16, width * .04))
                self.assertEqual(s["now"], [edge, edge], "the Tonight card")
                self.assertGreaterEqual(len(s["cards"]), 10)
                self.assertEqual([c for c in s["cards"] if c[1:] != [edge, edge]], [], "every other card")

    def test_their_rows_have_more_room_than_the_tonight_cards_which_is_unchanged(self):
        s = self.look(393)
        self.assertTrue(s["nowBig"], "the fixture's Tonight card has the tall rows")
        self.assertEqual(s["nowPad"], "16px 12px 16px 56px")   # the day-of card (D-48): the glyph sits in the left padding
        self.assertEqual(s["nextPad"], "17px 14px 17px 18px")

    def test_every_heading_lines_up_with_its_cards_outer_edge(self):
        for width in (375, 393, 430):
            with self.subTest(width=width):
                heads = self.look(width)["heads"]
                self.assertGreaterEqual(len(heads), 5)
                for name, heading, edge in heads:
                    self.assertEqual(heading, edge, name)

    def test_the_two_headings_line_up_with_their_cards_edge_on_one_line(self):
        for width in (375, 393, 430, 1180):
            with self.subTest(width=width):
                s = self.look(width)
                if width < 900:
                    self.assertEqual(s["cal"][0], s["calCard"], "Put it in your calendar")
                else:   # from 900 px the last section is laid out like About This Schedule: its heading in a column of its own, at the page's edge
                    self.assertEqual(s["cal"][0], s["now"][0], "Put it in your calendar")
                if s["prem"] is not None:
                    self.assertEqual(s["com"][0], s["premCard"], "Coming Up")
                self.assertLess(s["cal"][1], 45, "one line, no wrap")
                self.assertLess(s["com"][1], 45, "one line, no wrap")

    def test_from_600px_the_cards_keep_the_page_edge(self):
        s = self.look(1180)
        self.assertEqual(s["now"][0], s["next"][0])


if __name__ == "__main__":
    unittest.main()
