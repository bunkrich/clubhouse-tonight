"""The site's links: the tab bar, the links in the bar and the More sheet (Afterglow step 4, D-32). DESIGN.md 4.1 is the rule.

    python3 -m unittest tests.test_tabs

One list of links is written into every page (src/build/page.js). On a phone it is a tab bar that floats at the foot
of the screen: Tonight, Week, Coming up, Extras and More. From 900 px it is a row of links in the top bar. More is a
real link to the footer's links; the shared script (src/ui/site.js) lifts that same list into a sheet. Every tab is a
real link, so the page works with JavaScript off and no address changed.

The first classes read the built pages and the sources; class InABrowser needs headless Chrome.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402
from src.checks import dom, output  # noqa: E402
import test_rows  # noqa: E402  (the iframe a browser test measures a phone's width in)

NOW = fixture_home.NOW
HAVE_CHROME = draw.browser() is not None


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


PAGES = sorted(output.migrated(ROOT))          # every page v2 builds
TABS = ["Tonight", "This week", "Coming up", "WWHL", "Holidays", "Extras", "More"]
PHONE = ["Tonight", "This week", "Coming up", "Extras", "More"]          # "This week" reads "Week" on a phone: the stylesheet hides "This"
MORE = [("Shows", "/#lineup"), ("Past 7 days", "/#past"), ("Holiday schedule", "/holiday-schedule"), ("WWHL", "/wwhl"), ("Calendar feed", "/calendar.ics"),
        ("iPhone widget", "/widget"), ("About", "/about"), ("Send a schedule fix", "/about#contact"), ("For developers", "/developers"),
        ("Christmas episodes", "/extras/watch/christmas/"), ("Privacy", "/about#privacy")]
_seen = {}


def page(f):
    if f not in _seen:
        _seen[f] = dom.parse(read(f))
    return _seen[f]


def tabs(f):
    nav = [n for n in page(f).walk(False) if n.tag == "nav" and "tabs" in n.classes]
    assert len(nav) == 1, "%s has %d tab bars" % (f, len(nav))
    return [a for a in nav[0].walk(False) if a.tag == "a"]


class OnEveryPage(unittest.TestCase):
    def test_every_page_v2_builds_has_the_same_seven_links_in_the_same_order(self):
        self.assertGreater(len(PAGES), 30)
        for f in PAGES:
            links = tabs(f)
            self.assertEqual([a.text for a in links], TABS, f)
            home = f == "index.html"
            self.assertEqual([a.get("href") for a in links],
                             ["/", "#week" if home else "/#week", "#coming" if home else "/#coming", "/wwhl", "/holiday-schedule", "/extras/", "#menu"], f)

    def test_five_are_tabs_on_a_phone_and_two_wait_for_a_wide_screen(self):
        for f in PAGES:
            links = tabs(f)
            self.assertEqual([a.text for a in links if "wd" not in a.classes], PHONE, f)
            self.assertEqual([a.text for a in links if "wd" in a.classes], ["WWHL", "Holidays"], f)

    def test_every_tab_is_a_real_link_that_reports_the_nav_event(self):
        for f in PAGES:
            for a in tabs(f):
                self.assertTrue(a.get("href"), f)
                self.assertEqual(a.get("data-track"), "nav", "%s: %s" % (f, a.text))
                self.assertIsNone(a.get("role"), "a link, not a button")

    def test_more_points_at_the_footers_links_and_they_are_on_the_page(self):
        for f in PAGES:
            menu = [n for n in page(f).walk(False) if n.get("id") == "menu"]
            self.assertEqual(len(menu), 1, f)
            self.assertEqual((menu[0].tag, menu[0].get("aria-label"), menu[0].parent.parent.tag), ("nav", "More", "footer"), f)
            self.assertIsNone(menu[0].get("popover"), "%s: the list is plain links in the footer until the script lifts it" % f)
            home = f == "index.html"
            want = [(t, h[1:] if home and h.startswith("/#") else h) for t, h in MORE]
            self.assertEqual([(a.text, a.get("href")) for a in menu[0].walk(False) if a.tag == "a"], want, f)

    def test_no_page_uses_one_id_twice(self):
        """Found building this step: Trip Atlas already had a button with id="more", so the sheet's script took hold of
        the wrong element. The footer's list is id="menu"; this holds every page to one element per id."""
        for f in PAGES:
            ids = Counter(n.get("id") for n in page(f).walk(False) if n.get("id"))
            self.assertEqual({k: v for k, v in ids.items() if v > 1}, {}, f)

    def test_the_page_you_are_on_and_the_side_of_the_site_it_belongs_to_are_marked(self):
        cur = lambda f: {a.text: a.get("aria-current") for a in tabs(f) if a.get("aria-current")}
        self.assertEqual(cur("index.html"), {"Tonight": "page"})
        self.assertEqual(cur("wwhl.html"), {"Tonight": "true", "WWHL": "page"})
        self.assertEqual(cur("holiday-schedule.html"), {"Tonight": "true", "Holidays": "page"})
        self.assertEqual(cur("about.html"), {"Tonight": "true"})
        self.assertEqual(cur("rhoslc.html"), {"Tonight": "true"})
        for f in PAGES:
            if f in output.EXTRAS or f.startswith("beta/"):
                self.assertEqual(cur(f), {"Extras": "true"}, f)
            self.assertLessEqual(len(cur(f)), 2, f)

    def test_the_mark_is_the_way_home_and_the_second_word_is_the_coloured_one(self):
        for f in PAGES:
            brand = [a for a in page(f).walk(False) if a.tag == "a" and "brand" in a.classes]
            self.assertEqual(len(brand), 1, f)
            self.assertEqual((brand[0].get("href"), brand[0].get("aria-label"), brand[0].text), ("/", "Clubhouse Tonight home", "Clubhouse Tonight"), f)
            self.assertEqual([b.text for b in brand[0].walk(False) if b.tag == "b"], ["Tonight"], f)

    def test_no_page_carries_the_tab_icons(self):
        """The icons are drawn by the stylesheet. Written into every page they put RHOBH season 1 over its 12,000 budget."""
        for f in PAGES:
            self.assertEqual([n for a in tabs(f) for n in a.walk(False) if n.tag == "svg"], [], f)

    def test_the_old_tonight_extras_switch_and_the_homepages_jump_row_are_gone(self):
        for f in PAGES:
            self.assertEqual([n for n in page(f).walk(False) if n.tag == "nav" and "area" in n.classes], [], f)
        self.assertEqual([n for n in page("index.html").walk(False) if n.tag == "nav" and "jumps" in n.classes], [], "the homepage's sections are tabs now")
        self.assertEqual(len([n for n in page("extras/trips/index.html").walk(False) if n.tag == "nav" and "jumps" in n.classes]), 1, "an Extras page keeps its row of Extras pages")


class TheHomepage(unittest.TestCase):
    def test_the_bravo_peacock_switch_sits_in_the_top_bar_and_only_there(self):
        bar = [n for n in page("index.html").walk(False) if n.tag == "header" and "bar" in n.classes][0]
        seg = [n for n in page("index.html").walk(False) if "seg" in n.classes]
        self.assertEqual(len(seg), 1)
        up = seg[0]
        while up is not None and up is not bar:
            up = up.parent
        self.assertIs(up, bar, "the switch is inside the bar")
        self.assertEqual([(b.text, b.get("data-v"), b.get("aria-pressed")) for b in seg[0].walk(False) if b.tag == "button"],
                         [("Bravo", "bravo", "true"), ("Peacock", "peacock", "false")])
        for f in PAGES:
            if f != "index.html":
                bar = [n for n in page(f).walk(False) if n.tag == "header" and "bar" in n.classes][0]
                self.assertEqual([n for n in bar.walk(False) if "seg" in n.classes], [], f)

    def test_every_jump_has_somewhere_to_land(self):
        ids = {n.get("id") for n in page("index.html").walk(False) if n.get("id")}
        for a in tabs("index.html") + [a for n in page("index.html").walk(False) if n.get("id") == "menu" for a in n.walk(False) if a.tag == "a"]:
            h = a.get("href")
            if h.startswith("#") and h != "#past":
                self.assertIn(h[1:], ids, h)

    def test_past_7_days_is_the_scripts_and_hides_without_it(self):
        """The earlier days are drawn by the page's script. With JavaScript off there is nothing for the link to open, so it is hidden."""
        self.assertRegex(read("index.html"), r'<noscript><style>[^<]*\[href="#past"\][^<{]*\{display:none\}')
        self.assertIn('location.hash === "#past"', read("src", "ui", "home.js"))

    def test_one_function_moves_the_page_to_a_night(self):
        """D-32: the swipe between nights is a later feature. What it needs is here: goNight(id) is the only place that
        scrolls to a night, and the day strip and Past 7 days both go through it."""
        js = read("src", "ui", "home.js")
        start = js.index("var goNight = function (id) {")
        end = js.index("\n  };", start) + 5
        self.assertEqual(js[start:end].count("scrollIntoView"), 1)
        self.assertNotIn("scrollIntoView", js[end:], "the strip and Past 7 days go through goNight; neither scrolls on its own")
        self.assertEqual(len(re.findall(r"\bgoNight\(", js[end:])), 2, "the strip and Past 7 days call it")
        self.assertNotIn("touchstart", js)
        self.assertNotIn("pointermove", js)


class TheStyles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit, cls.motion, cls.js = read("src", "ui", "kit.css"), read("src", "ui", "motion.css"), read("src", "ui", "site.js")
        cls.wide = cls.kit[cls.kit.index("@media (min-width:900px){\n  .tabs{"):]
        cls.wide = cls.wide[:cls.wide.index("\n}") + 2]

    def test_on_a_phone_the_bar_floats_clear_of_the_home_indicator(self):
        rule = re.search(r"\n\.tabs\{([^}]*)\}", self.kit).group(1)
        for part in ("position:fixed", "left:max(12px,env(safe-area-inset-left))", "right:max(12px,env(safe-area-inset-right))",
                     "bottom:calc(12px + env(safe-area-inset-bottom))", "grid-template-columns:repeat(5,1fr)", "border-radius:30px"):
            self.assertIn(part, rule)
        self.assertIn("color-mix(in srgb,var(--solid) var(--tb),transparent)", rule, "glass: the solid surface, --tb strong")

    def test_a_tab_is_50_px_tall_with_11_px_words(self):
        rule = re.search(r"\n\.tabs a\{([^}]*)\}", self.kit).group(1)
        self.assertIn("min-height:50px", rule)
        self.assertIn("font-size:11px", rule)
        self.assertIn("color:var(--mute)", rule)
        self.assertIn(".tabs [aria-current],.tabs [aria-expanded=true]{color:var(--ink);background:var(--track)}", self.kit)

    def test_the_icons_are_one_drawing_and_each_tab_shows_its_part(self):
        sprite = re.search(r'\n\.tabs\{--ti:url\("data:image/svg\+xml,([^"]*)"\)\}', self.kit).group(1)
        self.assertEqual(sprite.count("%3Cpath "), 5)
        self.assertIn("viewBox='0 0 120 24'", sprite)
        self.assertEqual(re.findall(r"translate\((\d+)\)", sprite), ["24", "48", "72", "96"])
        self.assertNotIn("http", sprite.replace("http://www.w3.org/2000/svg", ""), "nothing is fetched")
        self.assertIn('.tabs a::before{content:"";width:21px;height:21px;background:currentColor;', self.kit)
        # the places are the list's (src/build/page.js): Tonight 1, week 2, Coming up 3, WWHL 4, Holidays 5, Extras 6, More 7
        self.assertIn(".tabs a:nth-child(2){--tx:-21px}.tabs a:nth-child(3){--tx:-42px}.tabs a:nth-child(6){--tx:-63px}.tabs a:nth-child(7){--tx:-84px}", self.kit)
        order = re.findall(r'\n  \["(?:<span><i>This </i>)?([\w ]+)', read("src", "build", "page.js").split("const TABS = [")[1].split("];")[0].replace('], ["', ']\n  ["'))
        self.assertEqual(order, ["Tonight", "week", "Coming up", "WWHL", "Holidays", "Extras", "More"])

    def test_from_900_px_it_is_a_row_of_links_in_the_bar(self):
        for part in (".tabs{position:static;display:flex;", ".tabs a:first-child{display:none}", ".tabs a::before{content:none}", ".tabs .wd{display:flex}", ".tabs i{display:inline}"):
            self.assertIn(part, self.wide)

    def test_the_footer_and_a_keyboard_jump_keep_clear_of_the_tab_bar(self):
        self.assertRegex(self.kit, r"\n\.foot\{[^}]*padding:20px 0 calc\(104px \+ env\(safe-area-inset-bottom\)\)")
        self.assertIn("@media (max-width:899.98px){html{scroll-padding-bottom:calc(86px + env(safe-area-inset-bottom))}}", self.kit)

    def test_the_sheet_is_the_footers_list_shown_as_a_popover(self):
        rule = re.search(r"\n#menu:popover-open\{([^}]*)\}", self.kit).group(1)
        for part in ("position:fixed", "inset:auto 12px calc(90px + env(safe-area-inset-bottom))", "grid-template-columns:1fr 1fr", "overflow:auto", "background:var(--solid)"):
            self.assertIn(part, rule)
        self.assertIn("#menu:popover-open{inset:calc(var(--barH,54px) + 8px) var(--mr,16px) auto auto;", self.kit, "from 900 px it drops from the bar, under More")

    def test_the_script_only_lifts_the_list_where_the_browser_has_popovers(self):
        self.assertIn("if (more && mb && more.showPopover) {", self.js)
        self.assertIn('more.popover = "auto"; more.showPopover();', self.js)
        self.assertIn('more.removeAttribute("popover")', self.js, "closed, the list is plain footer links again")
        self.assertIn('mb.setAttribute("aria-expanded", String(open));', self.js)

    def test_reduce_transparency_turns_the_bars_solid(self):
        self.assertIn("@media (prefers-reduced-transparency:reduce){:root{--card:var(--solid);--bar:var(--solid);--tb:100%}.bar::before,.tabs,.card{-webkit-backdrop-filter:none;backdrop-filter:none}}", self.motion)

    def test_the_glass_of_the_top_bar_is_a_layer_of_its_own(self):
        """A blur on the bar itself would trap the tab bar inside it: a fixed box is placed against the nearest blurred parent."""
        self.assertNotIn("backdrop-filter", re.search(r"\n\.bar\{([^}]*)\}", self.kit).group(1))
        self.assertIn("backdrop-filter:saturate(180%) blur(22px)", re.search(r"\n\.bar::before\{([^}]*)\}", self.kit).group(1))


FRAME_AT = """function(){if(top!==window)return;var f=d.getElementById("fr");if(f)f.remove();f=d.createElement("iframe");f.id="fr";f.style.cssText="width:%dpx;height:900px;border:0";f.src="/";d.body.appendChild(f)}"""
READY = """function(){var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelector(".tabs")&&f.contentWindow.getComputedStyle(D.querySelector(".tabs a")).minHeight!=="0px")}"""
MEASURE = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document,nav=D.querySelector(".tabs"),m=D.getElementById("menu"),more=nav.querySelector('[href="#menu"]');
  function r(e){var b=e.getBoundingClientRect();return [Math.round(b.left),Math.round(b.top),Math.round(b.right),Math.round(b.bottom)]}
  var seen=[].filter.call(nav.querySelectorAll("a"),function(a){return a.getBoundingClientRect().width>0});
  return JSON.stringify({w:W.innerWidth,h:W.innerHeight,sideways:D.documentElement.scrollWidth>W.innerWidth,pos:W.getComputedStyle(nav).position,nav:r(nav),bar:r(D.querySelector(".bar")),
    tabs:seen.map(function(a){var b=a.getBoundingClientRect();return [a.innerText.replace(/\\s+/g," ").trim(),Math.round(b.width),Math.round(b.height)]}),
    icon:W.getComputedStyle(seen[0],"::before").content,size:W.getComputedStyle(seen[0]).fontSize,
    open:m.matches(":popover-open"),attr:m.hasAttribute("popover"),said:more.getAttribute("aria-expanded"),sheet:r(m),focus:(D.activeElement.textContent||"").trim().slice(0,12),
    week:Math.round(D.getElementById("week").getBoundingClientRect().top),hash:W.location.hash,lit:[].map.call(nav.querySelectorAll("[aria-current],[aria-expanded=true]"),function(a){return a.textContent.trim()})})}"""
TAP = """function(){if(top!==window)return;d.getElementById("fr").contentDocument.querySelector('.tabs [href="%s"]').click()}"""
IS_OPEN = """function(){return d.getElementById("fr").contentDocument.getElementById("menu").matches(":popover-open")}"""
IS_SHUT = """function(){var m=d.getElementById("fr").contentDocument.getElementById("menu");return !m.matches(":popover-open")&&!m.hasAttribute("popover")}"""
# the test page stops every link's own jump (tests/parity/draw.py), so the Week tab's address is set by hand: where it lands is what is measured
GO = """function(){if(top!==window)return;var D=d.getElementById("fr").contentDocument;d.getElementById("fr").contentWindow.location.hash=D.querySelector('.tabs a:nth-child(2)').getAttribute("href")}"""
AT_WEEK = """function(){var W=d.getElementById("fr").contentWindow;return W.location.hash==="#week"&&W.scrollY>50}"""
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
    """The homepage as a browser draws it, at a phone's width and at a laptop's."""
    seen = {}

    def look(self, width):
        if width not in self.seen:
            plan = '[["loaded", %s, %s, %s], ["more", %s, %s, %s], ["again", %s, %s, %s], ["week", %s, %s, %s]]' % (
                FRAME_AT % width, MEASURE, READY, TAP % "#menu", MEASURE, IS_OPEN, TAP % "#menu", MEASURE, IS_SHUT, GO, MEASURE, AT_WEEK)
            got = draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=12000)
            self.assertFalse(got.get("error"), got.get("error"))
            self.seen[width] = {k: json.loads(v) for k, v in draw.notes(got).items()}
        return self.seen[width]

    def test_on_a_phone_five_tabs_float_at_the_foot_of_the_screen(self):
        s = self.look(430)["loaded"]
        self.assertEqual((s["w"], s["pos"], s["sideways"]), (430, "fixed", False))
        self.assertEqual([t[0] for t in s["tabs"]], ["Tonight", "Week", "Coming up", "Extras", "More"])
        for name, w, h in s["tabs"]:
            self.assertGreaterEqual(w, 44, name)
            self.assertGreaterEqual(h, 44, name)
        self.assertEqual(s["size"], "11px")
        self.assertEqual(s["icon"], '""', "the icon is the tab's ::before")
        left, top, right, bottom = s["nav"]
        self.assertEqual((left, right, s["h"] - bottom), (12, 418, 12))
        self.assertEqual(s["lit"], ["Tonight"])

    def test_more_lifts_the_footers_links_into_a_sheet_above_the_bar(self):
        s = self.look(430)
        self.assertEqual((s["loaded"]["open"], s["loaded"]["attr"], s["loaded"]["said"]), (False, False, None))
        m = s["more"]
        self.assertEqual((m["open"], m["attr"], m["said"], m["focus"]), (True, True, "true", "Shows"))
        self.assertLessEqual(m["sheet"][3], m["nav"][1], "the sheet ends above the tab bar")
        self.assertGreaterEqual(m["sheet"][1], m["bar"][3], "and starts below the top bar")
        self.assertEqual((m["sheet"][0], m["sheet"][2]), (12, 418))
        self.assertEqual(m["lit"], ["Tonight", "More"])

    def test_a_second_tap_on_more_puts_the_list_back_in_the_footer(self):
        a = self.look(430)["again"]
        self.assertEqual((a["open"], a["attr"], a["said"]), (False, False, "false"))
        self.assertEqual(a["focus"], "More", "the keyboard is not left on a link at the foot of the page")

    def test_the_week_tab_lands_the_week_just_under_the_top_bar(self):
        for width in (430, 1180):
            s = self.look(width)["week"]
            self.assertEqual(s["hash"], "#week")
            self.assertGreaterEqual(s["week"], s["bar"][3], width)
            self.assertLess(s["week"] - s["bar"][3], 40, width)

    def test_on_a_wide_screen_it_is_six_links_in_the_top_bar(self):
        s = self.look(1180)["loaded"]
        self.assertEqual((s["w"], s["pos"], s["sideways"]), (1180, "static", False))
        self.assertEqual([t[0] for t in s["tabs"]], ["This week", "Coming up", "WWHL", "Holidays", "Extras", "More"])
        self.assertEqual(s["icon"], "none")
        self.assertLess(s["nav"][3], s["bar"][3] + 1, "inside the bar")

    def test_on_a_wide_screen_the_sheet_drops_from_the_bar_under_more(self):
        s = self.look(1180)
        m = s["more"]
        self.assertTrue(m["open"])
        self.assertGreaterEqual(m["sheet"][1], m["bar"][3])
        self.assertLess(m["sheet"][1] - m["bar"][3], 20)
        self.assertGreater(m["sheet"][0], 590, "on the right, where More is")
        self.assertEqual(s["again"]["open"], False)


if __name__ == "__main__":
    unittest.main()
