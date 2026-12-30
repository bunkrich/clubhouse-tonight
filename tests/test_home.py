"""The v2 homepage: what the build draws, and what the page does once a browser has it (PLAN section 8, Phase 2).

Phase 2's list, and where each item is held:
    /?view=peacock, /?view=bravo        Views (a browser)
    /?v=<build>, /version.txt polling   NewerBuild (a browser)
    the 6:00 AM ET rollover             Rollover (the build, then a browser)
    speculation rules, head tags        Head (the built page)
    /?me, analytics, the 14 events      tests/test_events.py
    the service worker                  tests/test_sw.py
    facts against main                  tests/parity/ and tests/test_parity.py

The page is a real v2 build of the Dec 8 fixture day at 3:00 PM ET (tests/parity/fixture_home.py), never today's data.
The browser tests need headless Chrome and are skipped without one (the CI workflow has one). Nothing a browser test
does leaves this machine (draw.LOCAL_ONLY).
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402

NOW = fixture_home.NOW                     # Tue Dec 8, 2026, 3:00 PM ET
BUILD = fixture_home.BUILD
NEWER = "123456abcdef"
HAVE_CHROME = draw.browser() is not None

# what the page shows, read the way a person would: the first night, the heading, which view is pressed
LOOK = """function(){return JSON.stringify({first:q("#days .day").getAttribute("data-date"),nights:d.querySelectorAll("#days .day").length,
  h1:q("#wkH").textContent,today:q("#today").textContent,peacock:d.body.classList.contains("pkview"),
  pressed:q('.seg [aria-pressed="true"]').getAttribute("data-v"),kept:localStorage.getItem("ctView")})}"""
ONE_LOOK = '[["look", function(){}, ' + LOOK + "]]"


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def setUpModule():
    global FOLDER, PAGE
    FOLDER = fixture_home.build()
    PAGE = read(FOLDER, "index.html")


def tearDownModule():
    shutil.rmtree(FOLDER, ignore_errors=True)


def nights(page):
    i = page.index('id="days"')
    return re.findall(r'<article class="day[^"]*" data-date="(\d{4}-\d\d-\d\d)"', page[i:])


def skipped(levels):
    """Where a list of heading levels jumps down by more than one (an <h3> straight after an <h1>, say)."""
    return ["h%d straight after h%d (heading %d of %d)" % (b, a, i + 2, len(levels))
            for i, (a, b) in enumerate(zip(levels, levels[1:])) if b > a + 1]


class TheBuiltPage(unittest.TestCase):
    """What the build writes, before any script runs."""

    def test_seven_nights_in_a_row_from_today(self):
        self.assertEqual(nights(PAGE), ["2026-12-%02d" % n for n in range(8, 15)])

    def test_the_tv_day_starts_at_6_am_eastern(self):
        folder = os.path.dirname(fixture_home.data_file("day-dec08"))
        before, _ = fixture_home.render(folder, "2026-12-09T05:59:59-05:00")
        after, _ = fixture_home.render(folder, "2026-12-09T06:00:00-05:00")
        self.assertEqual(nights(before)[0], "2026-12-08", "at 5:59 AM it is still last night")
        self.assertEqual(nights(after)[0], "2026-12-09", "at 6:00 AM the new day starts")
        self.assertEqual(len(nights(before)), 7)
        self.assertEqual(len(nights(after)), 7)

    def test_the_clock_is_the_one_clock(self):
        """The build step reads CT_NOW through src/data/clock.js and nowhere else, so two builds at one moment match."""
        folder = os.path.dirname(fixture_home.data_file("day-dec08"))
        a, _ = fixture_home.render(folder, NOW)
        b, _ = fixture_home.render(folder, NOW)
        self.assertEqual(a, b)
        self.assertEqual(a, PAGE)

    def test_times_are_written_the_house_way(self):
        text = re.sub(r"<script\b.*?</script>", "", PAGE, flags=re.S)
        self.assertNotRegex(text, r"\d\s*[ap]\.m\.")
        self.assertRegex(text, r"\d{1,2}:\d\d PM ET")

    def test_no_slot_is_left_unfilled(self):
        self.assertNotIn("{{", PAGE)

    def test_the_page_carries_its_build_id(self):
        self.assertIn('<html lang="en" data-build="%s">' % BUILD, PAGE)

    def test_the_data_the_browser_gets_is_the_data_the_week_needs_and_no_more(self):
        box = json.loads(re.search(r'<script type="application/json" id="ct-data">(.*?)</script>', PAGE, re.S).group(1))
        self.assertEqual(sorted(box), ["D", "day", "pages", "sig"])
        self.assertEqual(sorted(box["D"]), ["AFTERSHOWS", "EPISODES", "FIRST", "FULL", "GRID", "LISTED_THROUGH", "SHOWS", "SKIPS", "WWHL"])
        self.assertEqual(box["day"], "2026-12-08")

    def test_headings_step_down_one_level_at_a_time(self):
        """What a screen reader's heading list holds: one <h1>, then no level skipped on the way down (PLAN section 8 asks
        for Lighthouse accessibility 100, and its heading-order audit is this rule)."""
        levels = [int(n) for n in re.findall(r"<h([1-6])\b", PAGE[PAGE.index("<body"):])]
        self.assertEqual(levels[0], 1, "the page's own heading comes first")
        self.assertEqual(levels.count(1), 1, "one <h1>")
        self.assertEqual(skipped(levels), [])
        days = re.findall(r'<article class="day[^>]*><header><h([1-6])>', PAGE)
        self.assertEqual(days, ["2"] * 7, "a day's name sits right under the page's heading")
        items = re.findall(r'<div class="ep[^"]*" data-facts="[a-z]+"[^>]*>(?:<svg.*?</svg>)?<h([1-6])>', PAGE)
        self.assertGreater(len(items), 5)
        self.assertEqual(set(items), {"3"}, "an item inside a fold sits under its section's <h2>")

    def test_the_heading_rule_catches_a_skipped_level(self):
        self.assertEqual(skipped([1, 3, 2, 2, 4]), ["h3 straight after h1 (heading 2 of 5)", "h4 straight after h2 (heading 5 of 5)"])
        self.assertEqual(skipped([1, 2, 3, 3, 2, 3, 4, 2]), [])

    def test_every_row_starts_closed(self):
        """Brent, Dec 10 (D-23): no episode is open when the page loads. With JavaScript off the panels all show (the <noscript> rule)."""
        self.assertGreater(PAGE.count('data-track="row_open"'), 5)
        self.assertNotIn('aria-expanded="true"', PAGE)
        self.assertIn("<noscript><style>.panel{display:block}", PAGE)
        # audit DES-02: with no script the chevron is hidden, so a phone's day-of row would put its words in the 18 px
        # chevron column (and the page would scroll sideways); the words keep the first column, and the menu button its place
        self.assertIn(".do .row .what{grid-column:1}", PAGE)
        self.assertIn(".bar .mb{margin-left:auto}", PAGE)

    def test_the_menu_s_calendar_link_lands_on_the_subscribe_card(self):
        """Audit UX-05: the menu's "Calendar feed" downloaded the raw .ics (a one-time copy). It now jumps to the card with the
        subscribe buttons, which still carries the feed's own address."""
        m = re.search(r'<section class="band" aria-labelledby="calh"><div class="wrap wide lbl" id="calendar">(.*?)</section>', PAGE, re.S)
        self.assertIsNotNone(m, "the calendar card has its own id, on its inside: a section with an id reports \"seen\" (test_events)")
        self.assertIn("webcal://", m.group(1))
        self.assertIn('href="#calendar"', PAGE, "on the homepage the menu jumps down the page")

    def test_show_page_and_peacock_links_say_whose_they_are(self):
        """Audit A11Y-02 (DESIGN.md: an aria-label on any link whose words don't name the show): a links list read "Show page,
        Show page, Show page". Each name now says whose it is, its visible words first (WCAG 2.5.3)."""
        pages = re.findall(r'<a class="txt" href="/[^"]+" data-fact="page" data-track="show_page"( aria-label="[^"]*")?>Show page</a>', PAGE)
        self.assertGreater(len(pages), 3)
        self.assertNotIn("", pages, "every Show page link has a name")
        for label in pages:
            self.assertRegex(label, r'^ aria-label="Show page: [^"]+"$')
        soon = re.findall(r'<a class="pk" href="[^"]+" data-fact="pk" data-track="peacock"( aria-label="([^"]*)")?>(Peacock · [^<]+)</a>', PAGE)
        self.assertGreater(len(soon), 1)
        for _, label, words in soon:
            self.assertTrue(label.startswith(words + ": "), (label, words))

    def test_leaving_past_7_days_does_not_count_a_page_view(self):
        """Audit AN-02: Umami wraps history.replaceState and counts each call as a page view. Taking #past off the address
        uses the prototype's own replaceState, as the Watch guide and Trip Atlas do."""
        js = read(os.path.join(ROOT, "src", "ui", "home.js"))
        self.assertIn("History.prototype.replaceState.call(history,", js)
        self.assertNotRegex(js, r"(?<![.\w])history\.replaceState\(")

    def test_the_trailer_link_s_name_keeps_the_host_but_not_the_arrow(self):
        """Audit A11Y-19: the trailer link's name ended "bravotv.com ↗". The arrow is drawn; the name says the host."""
        css = read(os.path.join(ROOT, "src", "ui", "home.css"))
        self.assertIn('.trl::after{content:attr(data-on) " ↗";content:attr(data-on) " ↗"/attr(data-on);', css,
                      "the plain rule first, for a browser that can't read the alternative text")

    def test_a_source_link_names_whose_page_it_is(self):
        """D-23: "Source: Bravo", from the Sources list (the name before the colon), else the site's own address."""
        from urllib.parse import urlparse
        from src.data import loader
        host = lambda u: (urlparse(u).hostname or "").replace("www.", "", 1)
        named = {}
        for label, url in (row[:2] for row in loader.data(FOLDER)["SOURCES"]):
            if ":" in label and host(url):
                named.setdefault(host(url), label.split(":")[0].strip())
        links = re.findall(r'<a(?: class="txt")? href="([^"]+)" data-fact="src" data-track="source">(Source[^<]*)</a>', PAGE)
        self.assertGreater(len(links), 8)
        for url, text in links:
            self.assertEqual(text, "Source: " + html.unescape(named.get(host(url), host(url))), url)
        self.assertIn("Source: Bravo", {text for _, text in links})
        self.assertNotIn(">Source</a>", PAGE)

    def test_the_page_keeps_clear_of_the_notch_and_the_bar_reaches_the_top(self):
        """The page asks for the whole screen (viewport-fit=cover), so the styles must leave room on all four sides. The top bar
        starts in the colour the strip behind the status bar has (--top), so the two read as one (D-23, D-42)."""
        self.assertIn("viewport-fit=cover", PAGE)
        css = read(FOLDER, "assets", "site.css")
        rule = lambda sel: re.search(r"(?:^|})" + re.escape(sel) + r"\{([^}]*)\}", css).group(1)
        self.assertIn("padding-top:env(safe-area-inset-top)", rule(".bar"))
        self.assertIn("linear-gradient(var(--top),transparent)", rule(".bar::before"))   # the bar's glass is a layer of its own since Afterglow step 4
        self.assertIn("position:sticky;top:0", rule(".bar"))
        for side in ("left", "right"):
            self.assertRegex(css, r"--g%s:max\(var\(--edge\),env\(safe-area-inset-%s\)\)" % (side[0], side), "the gutter is the notch's inset where that is wider")
            self.assertIn("var(--g%s)" % side[0], rule(".wrap"))
        self.assertIn("env(safe-area-inset-bottom)", rule(".foot"))

    def test_countdown_numbers_glow_in_dark_only(self):
        css = read(FOLDER, "assets", "home.css")
        dark = re.findall(r"@media \(prefers-color-scheme:dark\)\{\.count b\{([^}]*)\}\}", css)
        self.assertEqual(len(dark), 1)
        self.assertIn("color:var(--c1,var(--ink))", dark[0])
        self.assertIn("text-shadow:", dark[0])
        plain = re.search(r"(?:^|})\.count b\{([^}]*)\}", css).group(1)
        self.assertNotIn("text-shadow", plain)
        self.assertNotIn("color:", plain)
        self.assertRegex(PAGE, r'<article class="prem card" style="--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6}"')

    def test_the_footer_credits_sources_not_people(self):
        """Brent's attribution rule (CLAUDE.md, main's PR 84): no personal name, "vibe coded" or AI-tool credit in the homepage footer.
        Who made the site is on /about. The source credit and the "not affiliated" line stay."""
        foot = re.search(r"<footer.*?</footer>", PAGE, re.S).group(0)
        for word in ("Brent", "Unkrich", "ibe coded", "Claude", "Designed and built"):
            self.assertNotIn(word, foot)
        self.assertIn("Not affiliated with Bravo, NBCUniversal or Peacock", foot)
        self.assertIn('<a href="https://www.tvmaze.com">TVmaze</a>', foot)
        self.assertIn('<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>', foot, "the licence asks for its own link (D-42)")
        self.assertNotIn("<nav", foot, "D-44: the footer is its three lines; the menu holds every link")
        self.assertIn('<a href="/about" style="--i:16">About</a>', re.search(r'<nav class="mn".*?</nav>', PAGE, re.S).group(0), "who made it is one tap away, in the menu")

    def test_the_disclaimer_the_clock_and_the_credit_are_said_once(self):
        """D-42: one footer says who we are not, which clock the times are on and where the data comes from; no page says it twice."""
        for f in ("index.html", "about.html", "widget.html", "developers.html", "wwhl.html", "holiday-schedule.html", "extras/index.html"):
            words = re.sub(r"<[^>]+>", "", re.sub(r"<(script|style)\b.*?</\1>", "", read(ROOT, *f.split("/")), flags=re.S))
            self.assertEqual(words.count("Not affiliated with Bravo"), 1, f)
            if not f.startswith("extras/"):            # an Extras page also credits the exact data it took (episode counts, a season's synopses)
                self.assertEqual(words.count("CC BY-SA"), 1, f)

    def test_no_pictures_and_no_fonts_from_anywhere(self):
        """PLAN 2.7: no logos or cast photos, and nothing loaded from another site."""
        self.assertNotRegex(PAGE, r"<img\b")
        self.assertNotRegex(PAGE, r"@font-face|fonts\.googleapis")


class Head(unittest.TestCase):
    def test_light_and_dark_are_both_offered(self):
        self.assertIn('<meta name="color-scheme" content="light dark">', PAGE)

    def test_the_browser_bar_takes_the_page_colour_in_each_mode(self):
        tokens = read(ROOT, "src", "ui", "tokens.css")
        light, dark = re.findall(r"--bg:(#[0-9a-f]{6})", tokens)[:2]
        self.assertIn('<meta name="theme-color" content="%s" media="(prefers-color-scheme: light)">' % light, PAGE)
        self.assertIn('<meta name="theme-color" content="%s" media="(prefers-color-scheme: dark)">' % dark, PAGE)
        self.assertEqual(len(re.findall(r'name="theme-color"', PAGE)), 2)

    def test_the_home_screen_app_opens_on_the_dark_page_colour(self):
        dark = re.findall(r"--bg:(#[0-9a-f]{6})", read(ROOT, "src", "ui", "tokens.css"))[1]
        m = json.loads(read(ROOT, "site.webmanifest"))
        self.assertEqual((m["background_color"], m["theme_color"]), (dark, dark))

    def test_the_speculation_rule_is_v1s(self):
        """Links on this site pre-render on hover; /me and files (a dot in the name) never do."""
        rule = json.loads(re.search(r'<script type="speculationrules">(.*?)</script>', PAGE, re.S).group(1))
        self.assertEqual(rule, {"prerender": [{"where": {"and": [{"href_matches": "/*"}, {"not": {"href_matches": "/me"}},
                                                                   {"not": {"href_matches": "/*\\.*"}}]}, "eagerness": "moderate"}]})

    def test_one_title_one_description_one_canonical(self):
        for tag in ("<title>", '<meta name="description"', '<link rel="canonical"', '<link rel="manifest"'):
            self.assertEqual(PAGE.count(tag), 1, tag)

    def test_the_search_line_and_the_social_line_are_two_lines(self):
        """main's SEO change (Dec 2026): search engines get the weekly line, a shared link gets tonight's dated one."""
        self.assertIn('<meta name="description" content="A test page for search.">', PAGE)
        self.assertIn('<meta property="og:description" content="A test page.">', PAGE)
        self.assertIn("<title>Bravo TV Schedule Tonight &amp; This Week · Clubhouse Tonight</title>", PAGE)

    def test_a_missing_description_stops_the_page(self):
        r = subprocess.run(["node", os.path.join(ROOT, "src", "build", "home.js")], capture_output=True, text=True, timeout=60,
                           input=json.dumps({"root": FOLDER, "build": "abcdefabcdef", "pages": [], "desc": "A test page."}))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("needs both descriptions", r.stderr)


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Views(unittest.TestCase):
    def look(self, start, before="", now=NOW):
        got = draw.draw(FOLDER, now, start=start, taps=draw.steps(ONE_LOOK, before=before), budget=4000)
        return json.loads(draw.notes(got)["look"])

    def test_the_plain_address_opens_on_bravo(self):
        seen = self.look("/")
        self.assertEqual((seen["peacock"], seen["pressed"], seen["h1"]), (False, "bravo", "Next 7 Nights on Bravo"))
        self.assertEqual((seen["first"], seen["nights"]), ("2026-12-08", 7))

    def test_view_peacock_opens_on_peacock(self):
        seen = self.look("/?view=peacock")
        self.assertEqual((seen["peacock"], seen["pressed"]), (True, "peacock"))
        self.assertIn("Peacock", seen["h1"])
        self.assertEqual((seen["first"], seen["nights"]), ("2026-12-08", 7))
        self.assertIsNone(seen["kept"], "a link that names a view does not change the visitor's own choice")

    def test_every_row_starts_closed_in_both_views(self):
        """D-23. The Peacock view used to open today's rows once they were on Peacock."""
        count = 'function(){return d.querySelectorAll("#days [data-track=row_open]").length+" rows, "+d.querySelectorAll(\'#days [aria-expanded="true"]\').length+" open"}'
        plan = """[["on load", function(){}, %s], ["after a tap", function(){tap('#days [data-track="row_open"]')}, %s]]""" % (count, count)
        for start in ("/", "/?view=peacock"):
            got = draw.notes(draw.draw(FOLDER, NOW, start=start, taps=draw.steps(plan), budget=5000))
            rows, was_open = re.match(r"(\d+) rows, (\d+) open", got["on load"]).groups()
            self.assertGreater(int(rows), 3, start)
            self.assertEqual(was_open, "0", start)
            self.assertTrue(got["after a tap"].endswith(", 1 open"), (start, got["after a tap"]))

    def test_a_premiere_s_countdown_goes_once_it_has_started(self):
        """Audit UX-06: from 9:00 PM until the card left at 6 AM, the Wife Swap premiere's countdown read "0 hrs 0 min"."""
        look = 'function(){return JSON.stringify([].map.call(d.querySelectorAll("#prem .count"),function(c){return [c.getAttribute("data-date"),c.getAttribute("data-time"),c.hidden]}))}'
        plan = """[["look", function(){}, %s]]""" % look
        before = json.loads(draw.notes(draw.draw(FOLDER, "2026-12-30T20:30:00-05:00", start="/", taps=draw.steps(plan), budget=5000))["look"])
        after = json.loads(draw.notes(draw.draw(FOLDER, "2026-12-30T21:30:00-05:00", start="/", taps=draw.steps(plan), budget=5000))["look"])
        ws = lambda got: [c for c in got if c[0] == "2026-12-30" and c[1]]
        self.assertEqual([c[2] for c in ws(before)], [False], before)
        self.assertEqual([c[2] for c in ws(after)], [True], after)
        self.assertTrue([c for c in after if c[0] > "2026-12-30" and not c[2]], "a later premiere still counts down")

    def test_the_last_view_picked_is_remembered(self):
        seen = self.look("/", before='localStorage.setItem("ctView","peacock");')
        self.assertEqual((seen["peacock"], seen["pressed"]), (True, "peacock"))

    def test_view_bravo_wins_over_a_remembered_peacock(self):
        seen = self.look("/?view=bravo", before='localStorage.setItem("ctView","peacock");')
        self.assertEqual((seen["peacock"], seen["pressed"]), (False, "bravo"))

    def test_a_view_the_site_does_not_have_is_ignored(self):
        seen = self.look("/?view=hulu")
        self.assertEqual((seen["peacock"], seen["pressed"]), (False, "bravo"))

    def test_picking_a_view_keeps_it_for_next_time(self):
        plan = """[["tap Peacock", function(){tap('.seg [data-v="peacock"]')}, %s],
                   ["tap Bravo", function(){tap('.seg [data-v="bravo"]')}, %s]]""" % (LOOK, LOOK)
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=5000))
        pk, br = json.loads(got["tap Peacock"]), json.loads(got["tap Bravo"])
        self.assertEqual((pk["peacock"], pk["pressed"], pk["kept"]), (True, "peacock", "peacock"))
        self.assertEqual((br["peacock"], br["pressed"], br["kept"], br["h1"]), (False, "bravo", "bravo", "Next 7 Nights on Bravo"))

    def test_open_folds_are_remembered(self):
        plan = """[["open a fold", function(){tap('#s-radar summary')}, function(){return localStorage.getItem("bravoOpen")}]]"""
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=4000))
        self.assertEqual(json.loads(got["open a fold"]), ["s-radar"])
        plan = """[["come back", function(){}, function(){return [].map.call(d.querySelectorAll("details.fold[open]"),function(x){return x.id}).join(",")}]]"""
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan, before='localStorage.setItem("bravoOpen",\'["s-history"]\');'), budget=4000))
        self.assertEqual(got["come back"], "s-history")

    def test_past_7_days_from_the_more_sheet_works_every_time(self):
        """Its address is #past. Left in the address, a second tap changed nothing and the browser said nothing."""
        days = 'function(){return d.querySelectorAll("#days .day").length+" "+d.getElementById("pastB").textContent.trim()+" "+location.hash}'
        until = 'function(){return d.querySelectorAll("#days .day").length===%d}'
        on, off = 'function(){location.hash="past"}', 'function(){tap("#pastB")}'
        plan = "[" + ", ".join('["%s", %s, %s, %s]' % (n, do, days, until % k) for n, do, k in (("on", on, 14), ("off", off, 7), ("on again", on, 14))) + "]"
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=7000))
        self.assertEqual([got[k].strip() for k in ("on", "off", "on again")], ["14 Back to tonight", "7 Past 7 days", "14 Back to tonight"])

    def test_the_pill_is_redone_when_the_tab_is_back_on_screen(self):
        """A phone stops a hidden tab's timers, so the pill could say "Starts in 20 min" for a show already on."""
        plan = """[["left alone", function(){d.getElementById("tp").textContent="OLD"}, function(){return d.getElementById("tp").textContent}],
                   ["back on screen", function(){d.dispatchEvent(new Event("visibilitychange"))}, function(){return d.getElementById("tp").textContent}]]"""
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=4000))
        self.assertEqual((got["left alone"], got["back on screen"]), ("OLD", "Starts in 5 hr"))

    def test_a_damaged_list_of_open_folds_does_not_stop_the_script(self):
        for saved in ('{"a":1}', "null", "not json"):
            plan = """[["copy", function(){tap("#calCopy")}, function(){return d.getElementById("calCopy").textContent}]]"""
            before = "localStorage.setItem(\"bravoOpen\",%s);Object.defineProperty(navigator,\"clipboard\",{configurable:true,value:{writeText:function(){return Promise.resolve()}}});" % json.dumps(saved)
            got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan, before=before), budget=3000))
            self.assertEqual(got["copy"], "Link copied ✓", f"bravoOpen = {saved}: the script stopped before the calendar button")

    def test_headings_step_down_one_level_at_a_time_in_every_view(self):
        """The headings a screen reader gets (the ones drawn), with every fold open, in each of the four views."""
        heads = ('function(){return [].filter.call(d.querySelectorAll("h1,h2,h3,h4,h5,h6"),function(h){return h.getClientRects().length})'
                 '.map(function(h){return h.tagName.charAt(1)}).join("")}')
        plan = """[["Bravo", function(){[].forEach.call(d.querySelectorAll("details.fold"),function(x){x.open=true})}, %s],
                   ["Peacock", function(){tap('.seg [data-v="peacock"]')}, %s],
                   ["Peacock with the past 7 days", function(){tap("#pastB")}, %s],
                   ["Bravo with the past 7 days", function(){tap('.seg [data-v="bravo"]')}, %s]]""" % (heads, heads, heads, heads)
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=7000))
        for view, days in (("Bravo", 7), ("Peacock", 7), ("Peacock with the past 7 days", 14), ("Bravo with the past 7 days", 14)):
            levels = [int(c) for c in got[view]]
            self.assertEqual((levels[0], levels.count(1)), (1, 1), view)
            self.assertEqual(skipped(levels), [], view)
            self.assertGreaterEqual(levels.count(2), days + 4, "%s: a heading for each day and each section" % view)
            self.assertGreater(levels.count(3), 5, "%s: the open folds' items are in the list" % view)

    def test_the_calendar_link_copies_or_shows_itself_to_copy(self):
        clip = 'Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:function(t){window.copied=t;return %s}}});'
        say = """function(){var i=d.querySelector("#calSt input");return JSON.stringify({button:q("#calCopy").textContent,status:q("#calSt").textContent,shown:i?i.value:null,copied:window.copied})}"""
        plan = '[["copy", function(){tap("#calCopy")}, ' + say + "]]"
        ok = json.loads(draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan, before=clip % "Promise.resolve()"), budget=3000))["copy"])
        self.assertEqual(ok, {"button": "Link copied ✓", "status": "Calendar link copied.", "shown": None, "copied": "https://clubhousetonight.com/calendar.ics"})
        no = json.loads(draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan, before=clip % "Promise.reject()"), budget=3000))["copy"])
        self.assertEqual(no["shown"], "https://clubhousetonight.com/calendar.ics", "a failed copy shows the link to select (DESIGN 4.9)")
        self.assertIn("Couldn't copy", no["status"])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Rollover(unittest.TestCase):
    """The page was built on Dec 8. What a browser shows when it is opened, or left open, into Dec 9."""

    STALE = 'function(){return q("#upd").textContent}'

    def look(self, now):
        got = draw.draw(FOLDER, now, start="/", taps=draw.steps('[["look", function(){}, %s], ["stale", function(){}, %s]]' % (LOOK, self.STALE)), budget=4000)
        n = draw.notes(got)
        return json.loads(n["look"]), n["stale"]

    def test_opened_before_6_am_it_is_still_last_night(self):
        seen, _ = self.look("2026-12-09T05:59:30-05:00")
        self.assertEqual((seen["first"], seen["today"]), ("2026-12-08", "Tue, Dec 8"))

    def test_opened_after_6_am_the_week_starts_on_the_new_day(self):
        seen, stale = self.look("2026-12-09T06:00:30-05:00")
        self.assertEqual((seen["first"], seen["nights"], seen["today"]), ("2026-12-09", 7, "Wed, Dec 9"))
        self.assertEqual(stale, "✓ Updated Dec 8", "at 6 AM the refresh is not late yet (tests/test_late.py)")

    def test_a_copy_three_days_old_says_so(self):
        seen, stale = self.look("2026-12-11T15:00:00-05:00")
        self.assertEqual(seen["first"], "2026-12-11")
        self.assertEqual(stale, "Update late · last Dec 8")

    def test_offline_says_so_with_the_date_of_the_copy(self):
        off = 'Object.defineProperty(navigator,"onLine",{configurable:true,get:function(){return false}});'
        got = draw.draw(FOLDER, NOW, start="/", taps=draw.steps('[["stale", function(){}, %s]]' % self.STALE, before=off), budget=4000)
        self.assertEqual(draw.notes(got)["stale"], "Offline · saved Dec 8")

    def test_a_tab_left_open_rolls_over_at_6_am_without_a_reload(self):
        first = 'function(){return q("#days .day").getAttribute("data-date")+" "+q("#today").textContent}'
        at = 'function(){var t=Date.parse("%s");Date.now=function(){return t};d.dispatchEvent(new Event("visibilitychange"))}'
        plan = "[" + ",".join([
            '["as opened", function(){}, %s]' % first,
            '["5:59:58 AM", %s, %s]' % (at % "2026-12-09T05:59:58-05:00", first),
            '["6:00:02 AM", %s, %s]' % (at % "2026-12-09T06:00:02-05:00", first),
        ]) + "]"
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan), budget=5000))
        self.assertEqual(got["as opened"], "2026-12-08 Tue, Dec 8")
        self.assertEqual(got["5:59:58 AM"], "2026-12-08 Tue, Dec 8")
        self.assertEqual(got["6:00:02 AM"], "2026-12-09 Wed, Dec 9")

    def test_the_page_sets_an_alarm_for_the_next_6_am(self):
        """Right at 6:00 AM, not up to a few minutes late: from 3:00 PM that is 15 hours away, plus a second and a half."""
        spy = "var waits=[],st=window.setTimeout;window.setTimeout=function(f,ms){waits.push(ms);return st.apply(window,arguments)};"
        plan = '[["waits", function(){}, function(){return JSON.stringify(waits)}]]'
        got = draw.notes(draw.draw(FOLDER, NOW, start="/", taps=draw.steps(plan, before=spy), budget=4000))
        self.assertIn(15 * 3600 * 1000 + 1500, json.loads(got["waits"]))


# counts the visits in this tab, asks the page to check for a newer build, then says what happened
POLL = r"""
(function(){
  var d=document,n=+(sessionStorage.getItem("loads")||0)+1;sessionStorage.setItem("loads",n);
  __BEFORE__
  addEventListener("load",function(){setTimeout(function(){
    if(__ASK__)window.ctCheckBuild();
    setTimeout(function(){
      var pre=d.createElement("pre");pre.id="ct-parity";
      pre.textContent=JSON.stringify({loads:n,search:location.search,hash:location.hash,reloadFor:sessionStorage.getItem("ctReloadFor")});
      d.body.appendChild(pre);
    },1500);
  },300)});
})();
"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class NewerBuild(unittest.TestCase):
    def serve_version(self, text):
        """What /version.txt answers for this test; put back afterwards."""
        path = os.path.join(FOLDER, "version.txt")
        self.addCleanup(write, path, read(path))
        write(path, text)

    def visit(self, version, start="/", ask=True, before=""):
        self.serve_version(version)
        script = POLL.replace("__ASK__", "true" if ask else "false").replace("__BEFORE__", before)
        return draw.draw(FOLDER, NOW, start=start, taps=script, budget=8000)

    def test_a_newer_build_reloads_the_page_once_onto_it(self):
        got = self.visit(NEWER + "\n")
        self.assertEqual(got["loads"], 2, "one reload, and never a loop, even though this server still gives the old page")
        self.assertEqual(got["reloadFor"], NEWER)
        self.assertEqual(got["search"], "", "?v= did its job and is off the address again")

    def test_the_reload_keeps_the_view_and_the_place(self):
        got = self.visit(NEWER + "\n", start="/?view=peacock#coming")
        self.assertEqual((got["loads"], got["search"], got["hash"]), (2, "?view=peacock", "#coming"))

    def test_the_same_build_changes_nothing(self):
        got = self.visit(BUILD + "\n")
        self.assertEqual((got["loads"], got["reloadFor"]), (1, None))

    def test_an_answer_that_is_not_a_build_id_changes_nothing(self):
        for junk in ("<!doctype html><title>Page not found</title>", "", "123456ABCDEF\n", NEWER + "0\n"):
            with self.subTest(junk):
                got = self.visit(junk)
                self.assertEqual((got["loads"], got["reloadFor"]), (1, None))

    def test_without_storage_the_page_never_reloads_by_itself(self):
        """With nowhere to note "already reloaded for this build", a reload could loop. So it does not start."""
        block = 'Object.defineProperty(window,"sessionStorage",{configurable:true,get:function(){throw new Error("blocked")}});'
        self.serve_version(NEWER + "\n")
        script = r"""(function(){var d=document;window.name=(window.name||"")+"x";""" + block + r"""
          addEventListener("load",function(){setTimeout(function(){window.ctCheckBuild();setTimeout(function(){
            var pre=d.createElement("pre");pre.id="ct-parity";pre.textContent=JSON.stringify({loads:window.name.length,search:location.search});d.body.appendChild(pre)},1500)},300)});})();"""
        got = draw.draw(FOLDER, NOW, start="/", taps=script, budget=8000)
        self.assertEqual(got, {"loads": 1, "search": ""})

    def test_v_in_the_address_is_taken_off_and_the_rest_stays(self):
        got = self.visit(BUILD + "\n", start="/?v=%s&view=peacock#lineup" % BUILD, ask=False)
        self.assertEqual((got["loads"], got["search"], got["hash"]), (1, "?view=peacock", "#lineup"))


if __name__ == "__main__":
    unittest.main()
