"""The site's links: one menu at the bar's top-right corner, the same on every page and every screen (D-44). DESIGN.md 4.1 is the rule.

    python3 -m unittest tests.test_tabs

Brent's Dec 15 review replaced the phone's tab bar, the wide screen's row of links, the More sheet and the Extras menu
(D-32, D-42) with one round glass button that opens one sheet. The list is MENU in src/build/page.js and is written into
every page as real links. The sheet is the browser's own popover (popovertarget), so it needs no script: Esc, a tap
outside and a second tap on the button close it. The shared script (src/ui/site.js) only hangs it under the button and
closes it when a link in it is followed. A browser with no popover shows the links as a plain row under the bar.

The first classes read the built pages and the sources; class InABrowser needs headless Chrome.
"""
import json
import os
import re
import shutil
import sys
import unittest
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402
from src.checks import dom, output  # noqa: E402

NOW = fixture_home.NOW
HAVE_CHROME = draw.browser() is not None


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


PAGES = sorted(output.migrated(ROOT))          # every page v2 builds
GROUPS = ["Schedule", "Extras", "Site"]
MENU = [("Tonight", "/"), ("This week", "/#week"), ("Coming up", "/#coming"), ("Past 7 days", "/#past"), ("WWHL", "/wwhl"),
        ("Holidays", "/holiday-schedule"), ("Shows", "/#lineup"),
        ("All Extras", "/extras/"), ("Watch guide", "/extras/watch/"), ("Holiday episodes", "/extras/watch/holidays/"), ("Trip Atlas", "/extras/trips/"),
        ("Bravo Spots", "/extras/spots/"), ("Iconic episodes", "/extras/iconic/"), ("Rewatch guides", "/extras/rewatch/"),
        ("Calendar feed", "/#calendar"), ("iPhone widget", "/widget"), ("About", "/about"), ("Send a schedule fix", "/about#contact"),
        ("For developers", "/developers"), ("Privacy", "/about#privacy")]
# every address the tab bar, the bar's links, the More sheet and the Extras menu linked to before D-44
BEFORE = {"/", "/#week", "/#coming", "/wwhl", "/holiday-schedule", "/extras/", "/#lineup", "/#past", "/calendar.ics", "/widget", "/about",
          "/about#contact", "/developers", "/extras/watch/christmas/", "/about#privacy", "/extras/watch/", "/extras/trips/", "/extras/iconic/",
          "/extras/episodes/rhobh/season-1/"}
# an old address the menu no longer links itself: the menu link that leads to it now, and the pages that still link it.
# The menu's "Calendar feed" downloaded the raw feed, a one-time copy; since the audit (UX-05, Dec 23, 2026) it jumps to the
# homepage's "Put it in your calendar" card, whose buttons subscribe to that same feed. /developers keeps the raw link.
MOVED = {"/calendar.ics": ("/#calendar", {"index.html": 'href="webcal://clubhousetonight.com/calendar.ics"',
                                          "developers.html": '<a href="/calendar.ics">'}),
         # Brent, Dec 26, 2026: the menu's "Christmas episodes" became "Holiday episodes", the holiday guides' front page,
         # whose first card is the Christmas guide
         # Brent, Dec 30, 2026: the RHOBH Season 1 guide went into the Beverly Hills rewatch guide
         "/extras/episodes/rhobh/season-1/": ("/extras/rewatch/", {"netlify.toml": 'to = "/extras/rewatch/rhobh/season-1/"'}),
         "/extras/watch/christmas/": ("/extras/watch/holidays/", {"extras/watch/holidays/index.html": 'href="/extras/watch/christmas/"'})}
_seen = {}


def page(f):
    if f not in _seen:
        _seen[f] = dom.parse(read(f))
    return _seen[f]


def menu(f):
    nav = [n for n in page(f).walk(False) if n.get("id") == "nav"]
    assert len(nav) == 1, "%s has %d menus" % (f, len(nav))
    return nav[0]


def links(f):
    return [a for a in menu(f).walk(False) if a.tag == "a"]


def button(f):
    b = [n for n in page(f).walk(False) if n.tag == "button" and "mb" in n.classes]
    assert len(b) == 1, "%s has %d menu buttons" % (f, len(b))
    return b[0]


def bar(f):
    return [n for n in page(f).walk(False) if n.tag == "header" and "bar" in n.classes][0]


def inside(node, outer):
    while node is not None and node is not outer:
        node = node.parent
    return node is outer


class OnEveryPage(unittest.TestCase):
    def test_every_page_v2_builds_has_the_same_menu_in_the_same_order(self):
        self.assertGreater(len(PAGES), 30)
        for f in PAGES:
            home = f == "index.html"
            want = [(t, h[1:] if home and h.startswith("/#") else h) for t, h in MENU]
            self.assertEqual([(a.text, a.get("href")) for a in links(f)], want, f)
            self.assertEqual([p.text for p in menu(f).walk(False) if p.tag == "p"], GROUPS, f)

    def test_no_address_the_old_links_had_was_lost(self):
        now = {h for _, h in MENU}
        self.assertEqual(BEFORE - now - set(MOVED), set())
        for old, (via, pages) in MOVED.items():
            self.assertIn(old, BEFORE)
            self.assertIn(via, now, old)
            for f, link in pages.items():
                self.assertIn(link, read(f), "%s is still linked from %s" % (old, f))

    def test_the_button_opens_the_menu_as_the_browsers_own_popover(self):
        for f in PAGES:
            b, m = button(f), menu(f)
            self.assertEqual((b.get("popovertarget"), b.get("aria-label")), ("nav", "Menu"), f)
            self.assertEqual((m.tag, m.get("aria-label"), m.get("popover")), ("nav", "Site", ""), f)
            self.assertTrue(inside(b, bar(f)) and inside(m, bar(f)), f + ": the button and its sheet are the bar's")
            self.assertEqual([n.get("aria-hidden") for n in b.walk(False) if n.tag == "i"], ["true"], f + ": the three lines are a drawing")

    def test_every_link_is_a_real_link_with_its_place_in_the_icon_drawing(self):
        for f in PAGES:
            self.assertEqual([a.get("style") for a in links(f)], ["--i:%d" % i for i in range(len(MENU))], f)
            for a in links(f):
                self.assertIsNone(a.get("role"), "a link, not a button")

    def test_no_page_uses_one_id_twice(self):
        """Trip Atlas has a button with id="more"; the menu is id="nav". This holds every page to one element per id."""
        for f in PAGES:
            ids = Counter(n.get("id") for n in page(f).walk(False) if n.get("id"))
            self.assertEqual({k: v for k, v in ids.items() if v > 1}, {}, f)

    def test_the_page_you_are_on_and_the_side_of_the_site_it_belongs_to_are_marked(self):
        cur = lambda f: {a.text: a.get("aria-current") for a in links(f) if a.get("aria-current")}
        self.assertEqual(cur("index.html"), {"Tonight": "page"})
        self.assertEqual(cur("wwhl.html"), {"Tonight": "true", "WWHL": "page"})
        self.assertEqual(cur("holiday-schedule.html"), {"Tonight": "true", "Holidays": "page"})
        self.assertEqual(cur("about.html"), {"Tonight": "true", "About": "page"})
        self.assertEqual(cur("widget.html"), {"Tonight": "true", "iPhone widget": "page"})
        self.assertEqual(cur("rhoslc.html"), {"Tonight": "true"})
        self.assertEqual(cur("extras/index.html"), {"All Extras": "page"})
        self.assertEqual(cur("extras/watch/christmas/index.html"), {"All Extras": "true", "Holiday episodes": "page"})
        self.assertEqual(cur("extras/watch/holidays/index.html"), {"All Extras": "true", "Holiday episodes": "page"})
        self.assertEqual(cur("extras/watch/halloween/index.html"), {"All Extras": "true", "Holiday episodes": "page"})
        self.assertEqual(cur("extras/watch/rhobh/index.html"), {"All Extras": "true", "Watch guide": "page"})
        for f in PAGES:
            if f in output.EXTRAS or f.startswith("beta/"):
                self.assertIn(cur(f).get("All Extras"), ("true", "page"), f)
            self.assertLessEqual(len(cur(f)), 2, f)

    def test_the_mark_is_the_way_home_and_the_second_word_is_the_coloured_one(self):
        for f in PAGES:
            brand = [a for a in page(f).walk(False) if a.tag == "a" and "brand" in a.classes]
            self.assertEqual(len(brand), 1, f)
            self.assertEqual((brand[0].get("href"), brand[0].get("aria-label"), brand[0].text), ("/", "Clubhouse Tonight home", "Clubhouse Tonight"), f)
            self.assertEqual([b.text for b in brand[0].walk(False) if b.tag == "b"], ["Tonight"], f)

    def test_no_page_carries_the_menus_icons(self):
        """The icons are drawn by the stylesheet. Written into every page they put RHOBH season 1 over its 12,000 budget."""
        for f in PAGES:
            self.assertEqual([n for a in links(f) for n in a.walk(False) if n.tag in ("svg", "img")], [], f)

    def test_the_tab_bar_the_more_sheet_and_the_extras_menu_are_gone(self):
        for f in PAGES:
            nodes = list(page(f).walk(False))
            self.assertEqual([n for n in nodes if n.tag == "nav" and ({"tabs", "area", "jumps"} & set(n.classes))], [], f)
            self.assertEqual([n for n in nodes if n.get("id") in ("menu", "xm") or n.get("popovertarget") == "xm"], [], f)
            foot = [n for n in nodes if n.tag == "footer"]
            self.assertEqual([n for x in foot for n in x.walk(False) if n.tag == "nav"], [], f + ": the footer is its three lines (D-44)")


class TheHomepage(unittest.TestCase):
    def test_the_bravo_peacock_switch_sits_in_the_top_bar_beside_the_button_and_only_there(self):
        b = bar("index.html")
        seg = [n for n in page("index.html").walk(False) if "seg" in n.classes]
        self.assertEqual(len(seg), 1)
        self.assertTrue(inside(seg[0], b), "the switch is inside the bar, never in the menu")
        self.assertFalse(inside(seg[0], menu("index.html")))
        self.assertEqual([(x.text, x.get("data-v"), x.get("aria-pressed")) for x in seg[0].walk(False) if x.tag == "button"],
                         [("Bravo", "bravo", "true"), ("Peacock", "peacock", "false")])
        row = [k for k in seg[0].parent.kids if not isinstance(k, str)]
        self.assertEqual(row.index(button("index.html")) - row.index(seg[0]), 1, "the switch comes just before the button")
        for f in PAGES:
            if f != "index.html":
                self.assertEqual([n for n in bar(f).walk(False) if "seg" in n.classes], [], f)

    def test_every_jump_has_somewhere_to_land(self):
        ids = {n.get("id") for n in page("index.html").walk(False) if n.get("id")}
        for a in links("index.html"):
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

    def rule(self, sel):
        return re.search(r"\n%s\{([^}]*)\}" % re.escape(sel), self.kit).group(1)

    def test_the_button_is_a_round_glass_target_at_the_bars_right_end(self):
        r = self.rule(".mb")
        for part in ("width:44px", "height:44px", "margin-left:auto", "border-radius:99px", "background:var(--card2)", "backdrop-filter:"):
            self.assertIn(part, r)
        self.assertNotIn(".mb span", self.kit, "the lines alone at every width (D-47)")
        self.assertNotIn("<span>Menu</span>", read("src", "build", "page.js"))

    def test_the_sheet_is_glass_hung_under_the_button(self):
        r = self.rule(".mn")
        for part in ("position:fixed", "inset:calc(var(--barH,54px) + 8px) var(--mr,12px) auto auto", "overflow:auto", "overscroll-behavior:contain",
                     "color-mix(in srgb,var(--solid) var(--tb),transparent)", "backdrop-filter:"):
            self.assertIn(part, r)
        self.assertIn("@media (max-width:699.98px){.mn{left:12px;right:12px;width:auto}}", self.kit)
        self.assertIn("grid-template-columns:repeat(3,minmax(0,1fr))", re.search(r"@media \(min-width:700px\)\{([^\n]*)", self.kit).group(1))

    def test_the_lines_turn_into_an_x_and_the_sheet_animates_in_and_out(self):
        """Brent, Dec 16, 2026: the three lines become an X while the sheet is open, and the sheet opens and closes with motion."""
        for part in (".mb:has(+.mn:popover-open) i{background:transparent}", ".mb:has(+.mn:popover-open) i::before{translate:0 0;rotate:45deg}",
                     ".mb:has(+.mn:popover-open) i::after{translate:0 0;rotate:-45deg}"):
            self.assertIn(part, self.kit)
        r = self.rule(".mn")
        self.assertIn("opacity:0", r, "closed, the sheet is clear and a little smaller: that is where it animates to")
        self.assertIn("display .22s allow-discrete", r, "it stays on screen while it leaves")
        self.assertNotIn("display:grid", r, "the layout is on .mn itself so it does not jump while the sheet leaves; only display turns on with :popover-open")
        self.assertIn(".mn:popover-open{display:grid;opacity:1;scale:1;translate:0 0}", self.kit)
        self.assertIn("transition-delay:calc(60ms + var(--i)*9ms)", self.kit, "the links rise in one after another")

    def test_a_link_is_a_full_touch_target_with_its_icon(self):
        self.assertIn("min-height:44px", self.rule(".mn a"))
        self.assertIn("mask:var(--mi) calc(var(--i)*-20px) 0/400px 20px", self.rule(".mn a::before"))

    def test_the_icons_are_one_drawing_of_one_per_link(self):
        sprite = re.search(r'\n:root\{--mi:url\("data:image/svg\+xml,([^"]*)"\)\}', self.kit).group(1)
        self.assertIn("viewBox='0 0 480 24'", sprite)
        self.assertEqual(sprite.count("%3Cpath"), len(MENU))
        self.assertEqual(re.findall(r"translate\((\d+)\)", sprite), [str(24 * i) for i in range(1, len(MENU))])
        self.assertNotIn("http", sprite.replace("http://www.w3.org/2000/svg", ""), "nothing is fetched")
        self.assertEqual(400, 20 * len(MENU), "the 20 px icons: one drawing, as wide as every icon side by side")

    def test_a_browser_with_no_popover_shows_the_links_under_the_bar(self):
        self.assertIn("@supports not selector(:popover-open){.mb,.mn p{display:none}.bar{position:relative}.bar .bar-in{flex-wrap:wrap}"
                      ".mn{flex:1 0 100%;", self.kit)

    def test_the_script_hangs_it_under_the_button_and_closes_it_on_a_link(self):
        self.assertIn("if (nav && mb && nav.showPopover) {", self.js)
        self.assertIn('nav.addEventListener("beforetoggle"', self.js)
        self.assertIn("nav.hidePopover()", self.js)

    def test_on_a_narrow_phone_the_bar_stays_one_line(self):
        for w in ("459.98", "399.98", "369.98"):
            self.assertRegex(self.kit, r"@media \(max-width:%spx\)\{[^\n]*\.mb\{width:\d\dpx;height:\d\dpx\}" % re.escape(w))
        self.assertIn(".bar-in{flex-wrap:nowrap", self.kit)

    def test_the_footer_has_no_tab_bar_to_clear(self):
        self.assertRegex(self.kit, r"\n\.foot\{[^}]*padding:[^;}]*calc\(40px \+ env\(safe-area-inset-bottom\)\)")
        self.assertNotIn("scroll-padding-bottom", self.kit)

    def test_a_tap_draws_no_blue_and_the_keyboard_keeps_its_ring(self):
        """D-42: Safari's tap highlight is off and a press shows as a tint instead; the focus ring itself is untouched."""
        base = read("src", "ui", "base.css")
        self.assertRegex(base, r"(?m)^html\{[^}]*-webkit-tap-highlight-color:transparent")
        self.assertIn(".mb:active{transform:scale(.96)}", self.kit)
        self.assertRegex(base, r":focus-visible\{[^}]*outline:\d", "the ring every control has from the keyboard")
        off = re.findall(r"([^{}\n]+)\{[^}]*outline:(?:0|none)", re.sub(r"/\*.*?\*/", "", self.kit, flags=re.S))
        self.assertEqual(off, [], "nothing in the kit takes a ring away")

    def test_reduce_transparency_turns_the_glass_solid(self):
        self.assertIn("@media (prefers-reduced-transparency:reduce){:root{--card:var(--solid);--bar:var(--solid);--tb:100%}.bar::before,.mb,.mn,.card{-webkit-backdrop-filter:none;backdrop-filter:none}}", self.motion)

    def test_the_glass_of_the_top_bar_is_a_layer_of_its_own(self):
        """A blur on the bar itself would trap the sheet inside it: a fixed box is placed against the nearest blurred parent."""
        self.assertNotIn("backdrop-filter", self.rule(".bar"))
        self.assertIn("backdrop-filter:saturate(180%) blur(22px)", self.rule(".bar::before"))


FRAME_AT = """function(){if(top!==window)return;var f=d.getElementById("fr");if(f)f.remove();f=d.createElement("iframe");f.id="fr";f.style.cssText="width:%dpx;height:900px;border:0";f.src="/";d.body.appendChild(f)}"""
READY = """function(){var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelector(".mb")&&f.contentWindow.getComputedStyle(D.querySelector(".mb")).borderRadius!=="0px")}"""
MEASURE = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document,m=D.getElementById("nav"),b=D.querySelector(".mb");
  function r(e){var x=e.getBoundingClientRect();return [Math.round(x.left),Math.round(x.top),Math.round(x.right),Math.round(x.bottom)]}
  var seen=[].filter.call(m.querySelectorAll("a"),function(a){return a.getBoundingClientRect().height>0});
  return JSON.stringify({w:W.innerWidth,h:W.innerHeight,sideways:D.documentElement.scrollWidth>W.innerWidth,bar:r(D.querySelector(".bar")),btn:r(b),seg:r(D.querySelector(".bar .seg")),
    word:b.textContent.trim()||"none",open:m.matches(":popover-open"),sheet:r(m),
    links:seen.map(function(a){var x=a.getBoundingClientRect();return [a.textContent,Math.round(x.width),Math.round(x.height),Math.round(x.right)]}),
    icon:seen.length?W.getComputedStyle(seen[0],"::before").content:null,
    week:Math.round(D.getElementById("week").getBoundingClientRect().top),hash:W.location.hash})}"""
TAP = """function(){if(top!==window)return;d.getElementById("fr").contentDocument.querySelector(".mb").click()}"""
LINK = """function(){if(top!==window)return;d.getElementById("fr").contentDocument.querySelector('#nav [href="%s"]').click()}"""
# open, and done growing in: measured mid-way, the sheet's .97 scale would make a 44 px link read 43
IS_OPEN = """function(){var m=d.getElementById("fr").contentDocument.getElementById("nav");return m.matches(":popover-open")&&!m.getAnimations().length}"""
IS_SHUT = """function(){return !d.getElementById("fr").contentDocument.getElementById("nav").matches(":popover-open")}"""
# the test page stops every link's own jump (tests/parity/draw.py), so the Week link's address is set by hand: where it lands is what is measured
GO = """function(){if(top!==window)return;var W=d.getElementById("fr").contentWindow;W.location.hash=W.document.querySelector('#nav [href="#week"]').getAttribute("href")}"""
AT_WEEK = """function(){var W=d.getElementById("fr").contentWindow;return W.location.hash==="#week"&&W.scrollY>50}"""
# Tab out of the open sheet: focus its last link, then a control outside it (the brand link), as a Tab past the end does
LEAVE = """function(){if(top!==window)return;var D=d.getElementById("fr").contentDocument,a=D.querySelectorAll("#nav a");a[a.length-1].focus();D.querySelector(".brand").focus()}"""
FOLDER = None


def setUpModule():
    global FOLDER
    if HAVE_CHROME:
        FOLDER = fixture_home.build()


def tearDownModule():
    if FOLDER:
        shutil.rmtree(FOLDER, ignore_errors=True)


class OldBrowsersAndContrastThemes(unittest.TestCase):
    """The shared stylesheet's two safety nets, read from the built file every page loads."""
    css = read("assets", "site.css")

    def test_with_no_popover_the_bar_wraps_and_stops_sticking(self):
        """Audit ENG-02: on iOS Safari 16 and older the 18 links squeezed the brand to 0 px and the switch to 8 px, and the
        sticky bar grew to 405 px. In the no-popover block the bar wraps and scrolls away with the page."""
        block = re.search(r"@supports not selector\(:popover-open\)\{(.*?)\}\}", self.css, re.S).group(1)
        self.assertIn(".bar{position:relative}", block)
        self.assertIn(".bar .bar-in{flex-wrap:wrap}", block)

    def test_the_menu_button_is_a_44_px_target_at_every_width(self):
        """Audit DES-06: the button shrinks to 42, 40 and 38 px on narrow phones; its tap area reaches 3 px past its edge."""
        self.assertIn('.mb::after{content:"";position:absolute;inset:-3px;border-radius:inherit}', self.css)
        sizes = [int(n) for n in re.findall(r"\.mb\{width:(\d+)px;height:\1px\}", self.css)] + [44]
        self.assertGreaterEqual(min(sizes) + 6, 44, sizes)

    def test_a_windows_contrast_theme_keeps_the_menu_icon_the_picked_side_and_the_page_you_are_on(self):
        """Audit A11Y-08, DES-05: the theme removes backgrounds, so the menu's lines and icons vanished, the switch showed no
        picked side and the sheet was see-through."""
        block = re.search(r"@media \(forced-colors:active\)\{(.*?)\}\}", self.css, re.S).group(1)
        for part in (".mb i,.mb i::before,.mb i::after,.mn a::before{forced-color-adjust:none;background:ButtonText",
                     "[aria-pressed=true]{outline:2px solid Highlight", ".mn{background:Canvas}", ".mn [aria-current]{outline:2px solid CanvasText"):
            self.assertIn(part, block)


@unittest.skipUnless(HAVE_CHROME, "the browser tests need headless Chrome")
class InABrowser(unittest.TestCase):
    """The homepage as a browser draws it, at a phone's width and at a laptop's."""
    seen = {}

    def look(self, width):
        if width not in self.seen:
            plan = '[["loaded", %s, %s, %s], ["open", %s, %s, %s], ["again", %s, %s, %s], ["link", %s, %s, %s], ["followed", %s, %s, %s], ["week", %s, %s, %s], ["reopen", %s, %s, %s], ["left", %s, %s, %s]]' % (
                FRAME_AT % width, MEASURE, READY, TAP, MEASURE, IS_OPEN, TAP, MEASURE, IS_SHUT, TAP, MEASURE, IS_OPEN,
                LINK % "#lineup", MEASURE, IS_SHUT, GO, MEASURE, AT_WEEK, TAP, MEASURE, IS_OPEN, LEAVE, MEASURE, IS_SHUT)
            got = draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=12000)
            self.assertFalse(got.get("error"), got.get("error"))
            self.seen[width] = {k: json.loads(v) for k, v in draw.notes(got).items()}
        return self.seen[width]

    def test_on_a_phone_the_button_sits_at_the_top_right_beside_the_switch(self):
        s = self.look(430)["loaded"]
        self.assertEqual((s["w"], s["sideways"], s["open"], s["word"]), (430, False, False, "none"))
        left, top, right, bottom = s["btn"]
        self.assertGreaterEqual(right - left, 40)
        self.assertGreaterEqual(bottom - top, 40)
        self.assertGreaterEqual(430 - right, 12, "inside the gutter")
        self.assertLessEqual(430 - right, 20)
        self.assertLessEqual(s["seg"][2], left, "the switch is left of the button")
        self.assertLess(s["bar"][3] - s["bar"][1], 72, "the bar is one line")

    def test_on_a_phone_the_sheet_opens_under_the_bar_with_every_link(self):
        m = self.look(430)["open"]
        self.assertTrue(m["open"])
        self.assertEqual([x[0] for x in m["links"]], [t for t, _ in MENU])
        self.assertGreaterEqual(m["sheet"][0], 12, "inside the gutter")
        self.assertEqual(m["sheet"][2], 418, "its right edge is the button's gutter")
        self.assertGreaterEqual(m["sheet"][2] - m["sheet"][0], 380, "it spans the phone")
        self.assertGreaterEqual(m["sheet"][1], m["bar"][3], "it starts below the bar")
        self.assertLessEqual(m["sheet"][3], m["h"], "and ends on the screen")
        for name, w, h, right in m["links"]:
            self.assertGreaterEqual(h, 44, name)
            self.assertLessEqual(right, 418, name)
        self.assertEqual(m["icon"], '""', "the icon is the link's ::before")
        self.assertFalse(m["sideways"])

    def test_a_second_tap_on_the_button_closes_it(self):
        self.assertFalse(self.look(430)["again"]["open"])

    def test_following_a_link_closes_it(self):
        s = self.look(430)
        self.assertTrue(s["link"]["open"])
        self.assertFalse(s["followed"]["open"])

    def test_focus_leaving_the_sheet_closes_it(self):
        """WCAG 2.2 2.4.11: Tab past the sheet's last link must not leave the open sheet covering the control in focus."""
        for width in (430, 1180):
            s = self.look(width)
            self.assertTrue(s["reopen"]["open"], width)
            self.assertFalse(s["left"]["open"], width)

    def test_the_week_link_lands_the_week_just_under_the_top_bar(self):
        for width in (430, 1180):
            s = self.look(width)["week"]
            self.assertEqual(s["hash"], "#week")
            self.assertGreaterEqual(s["week"], s["bar"][3], width)
            self.assertLess(s["week"] - s["bar"][3], 40, width)

    def test_on_a_wide_screen_the_button_is_still_the_lines_and_the_sheet_drops_under_it(self):
        s = self.look(1180)
        lo, m = s["loaded"], s["open"]
        self.assertEqual((lo["w"], lo["sideways"]), (1180, False))
        self.assertEqual(lo["word"], "none", "no word beside the lines (D-47)")
        self.assertTrue(m["open"])
        self.assertGreaterEqual(m["sheet"][1], m["bar"][3])
        self.assertLess(m["sheet"][1] - m["bar"][3], 20)
        self.assertLessEqual(abs(m["sheet"][2] - lo["btn"][2]), 1, "its right edge is the button's")
        self.assertLessEqual(m["sheet"][2] - m["sheet"][0], 660)
        self.assertEqual(len(m["links"]), len(MENU))
        self.assertFalse(s["again"]["open"])


if __name__ == "__main__":
    unittest.main()
