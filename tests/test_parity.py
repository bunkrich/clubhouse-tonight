"""Proof that the parity script can fail (PLAN 6.6). Phase 1 shows each of these on purpose before anything is built on parity.

Each test starts from two real builds that match (main and this working tree, the Dec 8 fixture day at 3:00 PM ET),
breaks one thing in v2's output, and requires parity to name it. The messages are also written to .parity/proof-parity.md
so they can be pasted into a PR.

Phase 2 moved the homepage from "identical" to "facts": main's page and v2's no longer share a byte of markup, so they
are compared fact by fact, tag by tag in the <head>, and view by view in a browser. HomepageFacts shows each of those
comparisons failing on purpose. (The readers themselves are tested in tests/test_facts.py.)

Needs git, node and a headless Chrome, like the parity script itself. Takes about 40 seconds.
Run: python3 -m unittest discover tests        (or: python3 -m unittest tests/test_parity.py -v)
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "parity"))
import run as parity  # noqa: E402

DAY = os.path.join(HERE, "fixtures", "day-dec08")
NOW = "2026-12-08T15:00:00-05:00"
PROOF = []


def setUpModule():
    if parity.browser() is None:
        raise unittest.SkipTest("no headless Chrome here; the parity script itself fails loudly in that case (see NoBrowser)")


PROOF_HOME = []
PROOF_SHOW = []
PROOF_UTIL = []
PROOF_EXTRAS = []
BUILT = {}   # the two builds every proof starts from: made once, shared by Proofs and HomepageFacts


def two_builds():
    if parity.v1_is_gone():   # never before the cutover is merged: see V1Gone below
        raise unittest.SkipTest(parity.V1_GONE)
    if not BUILT:
        BUILT["tmp"] = tempfile.mkdtemp(prefix="ct-parity-test-")
        BUILT["rules"] = parity.load_manifest()
        BUILT["main"], BUILT["v2"], BUILT["meta"] = parity.prepare("origin/main", False, BUILT["tmp"])
        case = {"name": "day-dec08 @ 3:00 PM ET", "now": NOW, "data": DAY}
        BUILT["base"] = parity.run_case(case, BUILT["main"], BUILT["v2"], BUILT["rules"])
    return BUILT


def tearDownModule():
    if BUILT:
        shutil.rmtree(BUILT["tmp"], ignore_errors=True)
    if len(PROOF) < 12 or len(PROOF_HOME) < 8 or len(PROOF_SHOW) < 12 or len(PROOF_UTIL) < 18 or len(PROOF_EXTRAS) < 14:
        return   # only write the table from a full run
    os.makedirs(parity.OUT, exist_ok=True)
    with open(os.path.join(parity.OUT, "proof-parity.md"), "w", encoding="utf-8") as f:
        f.write("| What was broken on purpose | What parity said |\n|---|---|\n")
        for what, said in PROOF + PROOF_HOME + PROOF_SHOW + PROOF_UTIL + PROOF_EXTRAS:
            f.write(f"| {what} | {said.replace('|', '¦')} |\n")


class Two(unittest.TestCase):
    """Two real builds that match, and the ways to break v2's side of them."""
    LOG = None

    @classmethod
    def setUpClass(cls):
        b = two_builds()
        cls.tmp, cls.rules, cls.main, cls.v2, cls.base = b["tmp"], b["rules"], b["main"], b["v2"], b["base"]

    def problems(self):
        rows, probs = parity.compare(self.main, self.v2, self.rules, parity.facts.READERS)
        for _, more in parity.both_sides_checks(self.main, self.v2):
            probs += more
        return probs

    def views(self):
        """The homepage drawn in a browser on both sides, in each view (PLAN 6.3)."""
        return parity.check_views(self.main, self.v2, NOW)

    def show_views(self):
        """Every show page and /wwhl drawn in a browser on both sides, at four moments (Phase 3A)."""
        return parity.check_show_views(self.main, self.v2, NOW)

    def utility_views(self):
        """/me in both its states and the beta page at every stage, drawn in a browser on both sides (Phase 3B)."""
        return parity.check_utility_views(self.main, self.v2, NOW)

    def tamper(self, path, change, views=False):
        """Change one v2 output file, collect what parity says, then put the file back."""
        full = os.path.join(self.v2, path)
        before = parity.read(full).decode("utf-8")
        after = change(before)
        self.assertNotEqual(before, after, f"the tamper did not change {path}")
        parity.write_text(full, after)
        try:
            return (self.utility_views() if views == "utility" else self.show_views() if views == "show" else self.extras_views() if views == "extras"
                    else self.views() if views else self.problems())
        finally:
            parity.write_text(full, before)

    def said(self, what, probs, pattern):
        hit = [p for p in probs if re.search(pattern, p)]
        self.assertTrue(hit, f"parity did not report it. It said: {probs}")
        self.LOG.append((what, hit[0][:330]))


class Proofs(Two):
    LOG = PROOF

    def test_0_the_two_builds_match_to_begin_with(self):
        self.assertEqual(self.base["problems"], [])
        self.assertEqual(self.problems(), [])
        self.assertGreater(len(self.base["rows"]), 150)
        self.assertEqual(self.base["frozen"]["main"]["chrome"], 1, "the frozen clock must reach v1's pre-render exactly once")
        self.assertEqual(self.base["frozen"]["v2"]["chrome"], 0, "v2's build draws its homepage in Node: it starts no browser (D-02)")
        self.assertEqual(self.views(), [])
        self.assertIn(("homepage views drawn in a browser: Bravo, Peacock, each with Past 7 days (PLAN 6.3)", []), self.base["checks"])

    def test_1_a_changed_air_time_fails(self):
        # until Phase 4B this was a page v1's code still built, compared byte for byte; the Watch guide is v2's now and compared as what it says
        probs = self.tamper("extras/watch/index.html", lambda s: s.replace("The numbers.", "The numbrs.", 1))
        self.said("One word on the Watch guide: 'The numbers.' became 'The numbrs.' in v2's extras/watch/index.html", probs,
                  r"^extras/watch/index\.html: facts differ: only main says 'the numbers'; only v2 says 'the numbrs'")
        probs = self.tamper("extras/data/watch.json", lambda s: s.replace('"Rhode Island"', '"Rhode  Island"', 1))
        self.said("One space added to the planner's data, v2's extras/data/watch.json", probs, r"^extras/data/watch\.json: differs, and it must be the same byte for byte")
        probs = self.tamper("schedule.json", lambda s: s.replace('"time":"8:00 PM"', '"time":"9:00 PM"', 1))
        self.said("One air time in a feed: the same change in v2's schedule.json", probs, r"^schedule\.json: differs")
        self.said("(the same change, seen by the feed-format check)", probs, r"N09 schedule\.json .* disagree")

    def test_2_a_dropped_calendar_event_fails(self):
        probs = self.tamper("calendar.ics", lambda s: re.sub(r"BEGIN:VEVENT.*?END:VEVENT\r?\n", "", s, count=1, flags=re.S))
        self.said("One calendar event removed from v2's calendar.ics", probs, r"calendar\.ics: v2 lost 1 event ID")
        self.said("(the same change, seen by the byte comparison)", probs, r"^calendar\.ics: differs")

    def test_3_a_changed_status_tag_fails(self):
        probs = self.tamper("schedule.json", lambda s: s.replace('"status":"li"', '"status":"ok"', 1))
        self.said('One status tag: a "TV listing" row became "confirmed" in v2\'s schedule.json', probs, r"^schedule\.json: differs")
        probs = self.tamper("history.json", lambda s: s.replace('"ok"', '"li"', 1))
        self.said("One status tag in the archive (v2's history.json)", probs, r"^history\.json: differs")

    def test_4_an_unclassified_file_fails(self):
        stray = os.path.join(self.v2, "mystery.bin")
        parity.write_text(stray, "nobody listed me")
        try:
            probs = self.problems()
        finally:
            os.remove(stray)
        self.said("A file nobody listed (mystery.bin) added to v2", probs, r"^mystery\.bin: in no class")

    def test_5_a_file_that_is_only_in_v2_fails_even_with_a_known_extension(self):
        stray = os.path.join(self.v2, "surprise.html")
        parity.write_text(stray, "<!doctype html>")
        try:
            probs = self.problems()
        finally:
            os.remove(stray)
        self.said("A new page (surprise.html) that the manifest does not list as new", probs, r"^surprise\.html: only v2 has it")

    def test_6_a_page_missing_from_v2_fails(self):
        full = os.path.join(self.v2, "wwhl.html")
        keep = parity.read(full).decode("utf-8")
        os.remove(full)
        try:
            probs = self.problems()
        finally:
            parity.write_text(full, keep)
        self.said("A page (wwhl.html) deleted from v2", probs, r"^wwhl\.html: v2 is missing it")
        self.said("(the same change, seen by the old-address check)", probs, r"N12 /wwhl: main serves this address")

    def test_7_a_service_worker_that_breaks_the_handover_fails(self):
        """sw.js differs from main's by design (PLAN 7), so it is held to the handover cases against the worker main
        built in this same run, not to main's bytes."""
        probs = self.tamper("sw.js", lambda s: s.replace("throw err;", "", 1))
        self.said("v2's built sw.js no longer fails its install when a shared file cannot be saved", probs,
                  r"^sw\.js: service worker handover: install when a shared CSS or JS file is unreachable.*the install went through")
        probs = self.tamper("sw.js", lambda s: s.replace('await Promise.all(keys.filter(k=>k.startsWith("ct-")&&k!==CACHE).map(k=>caches.delete(k)));', "", 1))
        self.said("v2's built sw.js no longer deletes main's cache when it takes over", probs,
                  r"^sw\.js: service worker handover: activate with a v1-style cache present.*v1's cache is still there")

    def test_7b_version_txt_holds_the_build_id_and_nothing_else(self):
        probs = self.tamper("version.txt", lambda s: s.strip() + "\nTEST FIXTURE\n")
        self.said("version.txt is the build ID and nothing else: a second line was added", probs, r"^version\.txt: a side has no readable build ID")

    def test_7c_the_manifest_may_change_its_two_colours_and_nothing_else(self):
        probs = self.tamper("site.webmanifest", lambda s: s.replace('"Clubhouse Tonight"', '"TEST FIXTURE"', 1))
        self.said("site.webmanifest may differ only in its two colours: the app's name was changed", probs, r"^site\.webmanifest: differs in more than its two colours")
        probs = self.tamper("site.webmanifest", lambda s: re.sub(r'("theme_color"\s*:\s*)"#[0-9a-f]{6}"', r'\1"violet"', s, count=1))
        self.said("(a colour that is not a colour)", probs, r"^site\.webmanifest: theme_color is not a #rrggbb colour")

    def test_8_a_line_of_mains_netlify_toml_dropped_fails(self):
        probs = self.tamper("netlify.toml", lambda s: s.replace('  from = "/build.py"\n', "", 1))
        self.said("netlify.toml may only gain lines: one of main's lines removed", probs, r"^netlify\.toml: v2 may only add lines")

    def test_9_main_changing_a_data_rule_fails_until_it_is_ported(self):
        """main keeps its rules in check.js, v2 in src/checks/data_rules.js: a rule changed on main must not be missed."""
        full = os.path.join(self.main, "check.js")
        before = parity.read(full).decode("utf-8")
        self.assertIn(">=7", before)
        parity.write_text(full, before.replace(">=7", ">=6", 1))
        try:
            probs = self.problems()
        finally:
            parity.write_text(full, before)
        self.said("main changed a data rule (RADAR verified within 6 days, not 7) and v2 has not ported it", probs, r"^main's check\.js is no longer .* main changed a rule")

    def test_9b_main_changing_a_bundle_rule_fails_until_it_is_ported(self):
        full = os.path.join(self.main, "validate.py")
        before = parity.read(full).decode("utf-8")
        self.assertIn("12_000", before)
        parity.write_text(full, before.replace("12_000", "14_000", 1))
        try:
            probs = self.problems()
        finally:
            parity.write_text(full, before)
        self.said("main changed a bundle rule (page budget 14,000, not 12,000) and v2 has not ported it", probs, r"^main's validate\.py is no longer .* main changed a rule")

    def test_9c_a_recorded_calendar_id_list_that_main_no_longer_makes_fails(self):
        self.assertEqual(parity.check_recorded_ids(DAY, self.main), [])
        self.assertIn(("recorded calendar IDs still match main (N10)", []), self.base["checks"])
        stale = os.path.join(self.tmp, "stale", "day-dec08")
        os.makedirs(stale)
        listed = parity.read(os.path.join(DAY, "calendar-uids.txt")).decode("utf-8")
        parity.write_text(os.path.join(stale, "calendar-uids.txt"), listed.replace("rhop-20261206@", "rhop-20261207@", 1))
        self.said("One ID in a fixture day's recorded calendar list was changed, so it no longer matches what main makes",
                  parity.check_recorded_ids(stale, self.main), r"calendar-uids\.txt no longer matches the calendar main makes .*recorded but no longer made: rhop-20261207@")
        os.remove(os.path.join(stale, "calendar-uids.txt"))
        self.said("(a fixture day with no recorded list at all)", parity.check_recorded_ids(stale, self.main), r"calendar-uids\.txt is missing")


class HomepageFacts(Two):
    """The homepage is class "facts" (Phase 2). Each test breaks one thing on v2's side only."""
    LOG = PROOF_HOME

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.page = parity.read(os.path.join(cls.v2, "index.html")).decode("utf-8")

    def test_1_a_changed_air_time_on_the_homepage(self):
        probs = self.tamper("index.html", lambda s: re.sub(r'(data-fact="time">)8:00', r"\g<1>9:00", s, count=1))
        self.said("Homepage: one air time, 8:00 PM became 9:00 PM in v2's built page", probs,
                  r"^index\.html: facts differ: only main says week\[1\]/day\[2026-12-08\]/ep\[1\]/time = '8:00 PM'; only v2 says .*/time = '9:00 PM'")

    def test_2_a_changed_source_tag_on_the_homepage(self):
        self.assertIn('data-fact="status">Listing<', self.page)
        probs = self.tamper("index.html", lambda s: s.replace('data-fact="status">Listing<', 'data-fact="status">✓ Confirmed<', 1))
        self.said('Homepage: one source tag, "Listing" became "Confirmed"', probs, r"^index\.html: facts differ: only main says .*/status = 'Listing'; only v2 says .*/status = 'Confirmed'")

    def test_3_a_row_missing_from_the_homepage(self):
        def drop(s):
            a = s.index('<div class="row"')
            return s[:a] + s[s.index('<div class="row"', a + 1):]
        probs = self.tamper("index.html", drop)
        self.said("Homepage: tonight's first row removed from v2's built page", probs, r"^index\.html: facts differ: only main says week\[1\]/day\[2026-12-08\]/ep\[")

    def test_4_a_fact_that_lost_its_tag(self):
        """v2's reader only sees tagged facts, so text without a tag must be reported, never ignored."""
        probs = self.tamper("index.html", lambda s: s.replace(' data-fact="syn">', ">", 1))
        self.said("Homepage: one episode summary lost its data-fact tag", probs, r"^index\.html: facts differ: .*v2 shows .* with no data-fact tag, so nothing compares it with main")

    def test_5_a_changed_peacock_link(self):
        probs = self.tamper("index.html", lambda s: s.replace('href="https://www.peacocktv.com/', 'href="https://www.example.com/', 1))
        self.said("Homepage: one Peacock link points somewhere else", probs, r"^index\.html: facts differ: .*@ = 'https://www\.(?:peacocktv|example)\.com/")

    def test_6_a_head_tag_that_differs(self):
        probs = self.tamper("index.html", lambda s: s.replace("og.jpg?v=3", "og.jpg?v=4", 1))
        self.said("Homepage: the share image's address changed in <head>", probs, r"^index\.html: facts differ: head: <meta og:image> differs: main \['https://clubhousetonight\.com/og\.jpg\?v=3'\], v2 \['https://clubhousetonight\.com/og\.jpg\?v=4'\]")
        probs = self.tamper("index.html", lambda s: re.sub(r"<title>[^<]*</title>", "<title>TEST FIXTURE</title>", s, count=1))
        self.said("Homepage: the page title changed", probs, r"^index\.html: facts differ: head: <title> differs")
        probs = self.tamper("index.html", lambda s: s.replace('<meta name="msvalidate.01"', '<meta name="x-msvalidate.01"', 1))
        self.said("Homepage: Bing's ownership tag removed", probs, r"head: main has <meta msvalidate\.01> .* and v2 has none")

    def test_7_what_the_browser_draws_differs(self):
        """The built HTML is untouched here: only the script the browser runs is changed, so only the drawn views can see it."""
        probs = self.tamper("assets/home.js", lambda s: s.replace('parts(t).join(" ")', 'parts(t).join(".")', 1), views=True)
        self.said("Homepage in a browser: v2's script draws times as 8:00.PM (the built HTML is right)", probs,
                  r"^homepage, the Peacock view \(/\?view=peacock\): only v2 says .*\d+:\d\d\.[AP]M")
        self.said("(the same change, seen as the page's script drawing something its built HTML does not say)", probs,
                  r"^v2's built page against the same page after its script ran: only the page with JavaScript on says")
        for state in ("the Bravo view", "the Bravo view with Past 7 days", "the Peacock view with Past 7 days"):
            self.assertTrue([p for p in probs if p.startswith(f"homepage, {state}:")], f"{state} was not compared")

    def test_8_the_built_html_says_less_than_the_script_draws(self):
        """The JavaScript-off case (N17): a row missing from the HTML, which the script puts back as soon as it runs."""
        def drop(s):
            a = s.index('<div class="row"')
            return s[:a] + s[s.index('<div class="row"', a + 1):]
        probs = self.tamper("index.html", drop, views=True)
        self.said("Homepage with JavaScript off: a row is missing from the built HTML that the script draws", probs,
                  r"^v2's built page against the same page after its script ran: only the page with JavaScript on says week\[1\]/day\[2026-12-08\]/ep\[")


class ShowPageFacts(Two):
    """The show pages, /wwhl and /holiday-schedule are class "facts" (Phase 3A). Each test breaks one thing on v2's side only."""
    LOG = PROOF_SHOW

    def test_0_the_show_pages_match_in_a_browser_to_begin_with(self):
        self.assertEqual(self.show_views(), [])
        self.assertIn(("show pages and /wwhl drawn in a browser at four moments: the card rolls forward the same on both sides (PLAN 2.7.7)", []), self.base["checks"])
        done = [p for p, c, _ in self.base["rows"] if c == "facts"]
        # the homepage, /wwhl, /holiday-schedule and 8 shows; since Phase 3B the six utility pages; since Phase 4A five Extras pages;
        # since Phase 4B the Watch guide and its 13 franchise guides
        self.assertEqual(len(done), 11 + 6 + 5 + 14, done)
        # a saved page under tests/ is a test's fixture, not a page of the site (main's tests/fixtures/bravo_grid/page.html)
        self.assertEqual([p for p, c, _ in self.base["rows"] if p.endswith(".html") and not p.startswith("tests/") and c == "identical"], [],
                         "no page is compared byte for byte any more")

    def test_1_a_changed_air_time_on_a_show_page(self):
        probs = self.tamper("rhony.html", lambda s: re.sub(r'(data-fact="when">Tonight · <span class="tm">)8:00', r"\g<1>9:00", s, count=1))
        self.said("Show page: one air time, 8:00 PM became 9:00 PM on v2's /rhony card", probs,
                  r"^rhony\.html: facts differ: only main says next\[2026-12-0820:00\]/when = 'Tonight · 8:00 PM'; only v2 says next\[2026-12-0820:00\]/when = 'Tonight · 9:00 PM'")

    def test_2_a_changed_source_tag_on_wwhl(self):
        probs = self.tamper("wwhl.html", lambda s: s.replace('data-fact="status">Guests: Listing<', 'data-fact="status">Guests: Confirmed<', 1))
        self.said('/wwhl: one guest tag, "Guests: Listing" became "Guests: Confirmed"', probs,
                  r"^wwhl\.html: facts differ: only main says next\[2026-12-08\]/status = 'Guests: Listing'; only v2 says next\[2026-12-08\]/status = 'Guests: Confirmed'")

    def test_2_a_peacock_button_on_an_earlier_wwhl_night(self):
        """D-43: v2 gives the nights under Earlier WWHL Guests the button main gives the last 8. It may say one thing and go to one place."""
        row = re.compile(r'(data-facts="earlier".*?<a class="pk pko" href=")[^"]+(")', re.S)
        self.assertRegex(parity.read(os.path.join(self.v2, "wwhl.html")).decode("utf-8"), row, "the fixture day has earlier nights, with the button")
        probs = self.tamper("wwhl.html", lambda s: row.sub(r"\g<1>https://www.peacocktv.com/watch-online/tv/another-show/1\2", s, count=1))
        self.said("/wwhl: an earlier night's Peacock button goes to another show", probs,
                  r"^wwhl\.html: facts differ: only v2 says earlier\[1\]/ep\[\d+\]/pk@ = 'https://www\.peacocktv\.com/watch-online/tv/another-show/1'")

    def test_3_a_fact_that_lost_its_tag(self):
        probs = self.tamper("rhony.html", lambda s: s.replace(' data-fact="syn">', ">", 1))
        self.said("Show page: one episode summary lost its data-fact tag", probs,
                  r"^rhony\.html: facts differ: .*v2 shows .* with no data-fact tag, so nothing compares it with main")

    def test_4_a_row_missing_from_a_list(self):
        def drop(s):
            a = s.index('<div class="ep dr"')
            return s[:a] + s[s.index('<div class="ep dr"', a + 1):]
        probs = self.tamper("rhony.html", drop)
        self.said("Show page: the first list row removed from v2's /rhony", probs, r"^rhony\.html: facts differ: only main says coming\[1\]/ep\[2026-12-1520:00\]/")

    def test_5_a_changed_peacock_link(self):
        probs = self.tamper("rhony.html", lambda s: s.replace('href="https://www.peacocktv.com/', 'href="https://www.example.com/', 1))
        self.said("Show page: one Peacock link points somewhere else", probs, r"^rhony\.html: facts differ: .*pk@ = 'https://www\.(?:peacocktv|example)\.com/")
        self.said("(the same change, seen as a link main's page does not have)", probs, r"v2's page links to https://www\.example\.com/.* and main's does not")

    def test_6_the_json_ld_and_the_head(self):
        probs = self.tamper("rhony.html", lambda s: s.replace('"@type": "TVSeries"', '"@type": "TVShow"', 1))
        self.said("Show page: the TVSeries JSON-LD was given another type", probs, r"^rhony\.html: facts differ: head: <json-ld> differs")
        probs = self.tamper("wwhl.html", lambda s: re.sub(r"<title>[^<]*</title>", "<title>TEST FIXTURE</title>", s, count=1))
        self.said("/wwhl: the page title changed", probs, r"^wwhl\.html: facts differ: head: <title> differs")

    def test_7_what_rolls_over_and_when(self):
        """The card a visitor sees tomorrow is in the HTML today, hidden; its end time decides when it shows."""
        probs = self.tamper("rhony.html", lambda s: s.replace('data-end="2026-12-08T21', 'data-end="2026-12-08T22', 1))
        self.said("Show page: tonight's card would roll over an hour late (its end time changed)", probs,
                  r"^rhony\.html: facts differ: only main says roll/card\[2026-12-0820:00\]/end = '2026-12-08T21:30:00-05:00'; only v2 says .*'2026-12-08T22:30:00-05:00'")
        probs = self.tamper("rhony.html", lambda s: re.sub(r'(data-key="2026-12-1520:00"[^>]*?) hidden>', r"\1>", s, count=1))
        self.said("Show page: next week's card is on show today as well", probs, r"^rhony\.html: facts differ: only main says roll/card\[2026-12-1520:00\]/hidden = 'yes'; only v2 says .* = 'no'")

    def test_8_the_holiday_schedule(self):
        probs = self.tamper("holiday-schedule.html", lambda s: s.replace("<b>New</b> · 8:00 PM ET", "<b>New</b> · 7:00 PM ET", 1))
        self.said("/holiday-schedule: one air time, 8:00 PM became 7:00 PM", probs, r"^holiday-schedule\.html: facts differ: only main says .*8:00 PM.*; only v2 says .*7:00 PM")

    def test_9_what_the_browser_draws_while_the_episode_is_on(self):
        """The built pages are untouched: only the script is changed, so only the drawn pages can see it."""
        probs = self.tamper("assets/show.js", lambda s: s.replace('label.textContent = "On now"', 'label.textContent = "Airing"', 1), views="show")
        self.said('Show pages in a browser: v2\'s script labels the card "Airing", not "On now", while the episode is on', probs,
                  r"^/rhony in a browser, 6 hours 15 minutes later: only main says next\[2026-12-0820:00\]/label = 'On now'")
        self.assertFalse([p for p in probs if "at the build's moment" in p], "nothing is on at 3:00 PM, so that moment must still match")

    def test_9b_a_script_that_never_runs(self):
        probs = self.tamper("assets/show.js", lambda s: s.replace("if (!cards.length) return;", "return;", 1), views="show")
        self.said("Show pages in a browser: v2's rollover script does nothing at all", probs,
                  r"^/rhony in a browser, 60 days later: v2's page should show one card labelled 'Latest episode · aired' once every airing is over")
        self.said("(the same change, seen 30 hours later: yesterday's episode is still the card)", probs, r"^/rhony in a browser, 30 hours later: only (?:main|v2) says")

    def test_9c_a_page_the_build_checks_but_parity_does_not_compare_as_facts(self):
        rows = [(p, "identical" if p == "wwhl.html" else c, how) for p, c, how in self.base["rows"]]
        probs = parity.check_migrated_list(self.v2, rows)
        self.said("A page v2 builds that the manifest would compare byte for byte instead of as facts", probs,
                  r"^wwhl\.html: the build's checks treat it as a page v2 builds, but parity compares it as identical, not as facts")


class UtilityPageFacts(Two):
    """/about, /me, /widget, /developers, the 404 page and the beta page are class "facts" (Phase 3B): compared as what
    they say. Each test breaks one thing on v2's side only."""
    LOG = PROOF_UTIL
    BETA = "beta/slc-receipts/index.html"

    def test_00_they_match_to_begin_with_built_and_in_a_browser(self):
        self.assertEqual(self.utility_views(), [])
        self.assertIn(("/me in both states and the beta page at every ?through= stage, drawn in a browser on both sides (Phase 3B)", []), self.base["checks"])
        rows = {p: (c, state) for p, c, state in self.base["rows"]}
        for page in ("about.html", "me.html", "widget.html", "developers.html", "404.html", self.BETA):
            self.assertEqual(rows[page], ("facts", "ok"), page)
        self.assertEqual(rows["widget.js"], ("identical", "ok"), "widget.js is main's, byte for byte (PLAN 2.7.4)")
        for gone in ("widget.tpl.html", "developers.tpl.html"):
            self.assertEqual(rows[gone], ("retired", "ok"), gone)

    def test_01_a_changed_word(self):
        probs = self.tamper("about.html", lambda s: s.replace("One page, no clutter", "One page, some clutter", 1))
        self.said("About: 'no clutter' became 'some clutter' on v2's page", probs, r"^about\.html: facts differ: only main says 'Every new Bravo episode for the next 7 nights")
        probs = self.tamper("404.html", lambda s: s.replace("got cut", "was cut", 1))
        self.said("404: the heading was reworded", probs, r"^404\.html: facts differ: only main says 'This episode got cut'; only v2 says 'This episode was cut'")
        probs = self.tamper("me.html", lambda s: s.replace(">This device<", ">Your device<", 1))
        self.said("/me: its label was reworded", probs, r"^me\.html: facts differ: only main says 'This device'")

    def test_02_a_dropped_row(self):
        probs = self.tamper("developers.html", lambda s: re.sub(r'<tr><td><a href="/tonight\.txt">.*?</tr>\n', "", s, count=1, flags=re.S))
        self.said("Developers: the /tonight.txt row was dropped from the feeds table", probs, r"^developers\.html: facts differ: only main says '/tonight\.txt'")
        self.said("(the same change: the link is gone too)", probs, r"main's page links to /tonight\.txt and v2's page links to it nowhere")

    def test_03_the_contact_form(self):
        probs = self.tamper("about.html", lambda s: s.replace('<input name="name" autocomplete="name">', '<input name="name" autocomplete="name" placeholder="You">', 1))
        self.said("About: one attribute added to a field of the contact form", probs, r"^about\.html: facts differ: the form's markup differs \(main has 1 form\(s\), v2 1\): it must be the same byte for byte")
        probs = self.tamper("about.html", lambda s: s.replace("Thanks, your message was sent! 💌", "Thanks, sent.", 1))
        self.said("About: the thank-you note was reworded", probs, r"^about\.html: facts differ: .*the thank-you note shown after the form is sent differs")

    def test_04_links_and_anchors(self):
        probs = self.tamper("about.html", lambda s: s.replace(' rel="me noopener" target="_blank"', ' target="_blank"', 1))
        self.said("About: the TikTok link lost rel=\"me noopener\"", probs, r"v2's page links to https://www\.tiktok\.com/@bunkrich \(rel none, target _blank\) and main's has no such link")
        probs = self.tamper("about.html", lambda s: s.replace('<a href="https://github.com/bunkrich/clubhouse-tonight">Code and run logs on GitHub</a>', "Code and run logs on GitHub", 1))
        self.said("About: the GitHub link became plain words", probs, r"main's page links to https://github\.com/bunkrich/clubhouse-tonight and v2's page links to it nowhere")
        probs = self.tamper("about.html", lambda s: s.replace('id="privacy"', 'id="private"', 1))
        self.said("About: the Privacy section's anchor was renamed", probs, r"main's page has the anchor #privacy and v2's has none")

    def test_05_the_head(self):
        probs = self.tamper("about.html", lambda s: s.replace("checked every morning against official sources", "checked every evening against official sources", 1))
        self.said("About: one word in the search description", probs, r"^about\.html: facts differ: head: <meta description> differs")
        probs = self.tamper("widget.html", lambda s: s.replace("<title>Bravo Schedule iPhone Widget", "<title>Bravo iPhone Widget", 1))
        self.said("Widget: the title was shortened", probs, r"^widget\.html: facts differ: head: <title> differs")
        probs = self.tamper(self.BETA, lambda s: s.replace('content="noindex,nofollow,noarchive"', 'content="noindex"', 1))
        self.said("Beta: the robots tag lost nofollow and noarchive", probs, r"^beta/slc-receipts/index\.html: facts differ: head: <meta robots> differs")
        probs = self.tamper("me.html", lambda s: s.replace('<meta name="robots" content="noindex, nofollow">\n', "", 1))
        self.said("/me: the robots tag is gone", probs, r"^me\.html: facts differ: head: main has <meta robots> \['noindex, nofollow'\] and v2 has none")

    def test_06_a_difference_made_on_purpose_that_is_no_longer_there(self):
        probs = self.tamper("about.html", lambda s: s.replace('<meta property="og:site_name" content="Clubhouse Tonight">', "", 1))
        self.said("About: og:site_name, listed as added on purpose, was not added", probs, r"head: <meta og:site_name> is listed as a difference made on purpose and no longer differs")
        probs = self.tamper("widget.html", lambda s: s.replace('<p class="note">Not affiliated with Scriptable.</p>\n', "", 1))
        self.said("Widget: the sentence kept from v1's footer is missing", probs, r"^widget\.html: facts differ: v2's page no longer says 'Not affiliated with Scriptable\.', which is listed as a difference made on purpose")

    def test_07_the_widget_code(self):
        probs = self.tamper("widget.html", lambda s: s.replace("const FEED = ", "const  FEED = ", 1))
        self.said("Widget: one space added to the code in the box", probs, r"^widget\.html: facts differ: .*the code in the box differs between main's page and v2's")
        probs = self.tamper("widget.js", lambda s: s + "// one more line\n")
        self.said("widget.js itself: one line added", probs, r"^widget\.js: differs, and it must be the same byte for byte")

    def test_08_the_beta_page_as_built(self):
        probs = self.tamper(self.BETA, lambda s: s.replace("How far have you watched?", "Where are you up to?", 1))
        self.said("Beta: the picker's label was reworded", probs, r"^beta/slc-receipts/index\.html: facts differ: only main says 'How far have you watched\?'")
        probs = self.tamper(self.BETA, lambda s: s.replace('<a href="/rhoslc">RHOSLC show guide</a>', "", 1))
        self.said("Beta: the link to the show's page was dropped", probs, r"^beta/slc-receipts/index\.html: facts differ: only main says 'RHOSLC show guide'")

    def test_09_me_in_a_browser(self):
        probs = self.tamper("me.html", lambda s: s.replace('"Not counted"', '"Hidden"', 1), views="utility")
        self.said("/me in a browser: 'Not counted' became 'Hidden' once the button is used", probs, r"^/me in a browser, after its button: only main says 'Not counted'")
        self.assertFalse([p for p in probs if "as it opens" in p], "the page as it opens still matches")
        probs = self.tamper("me.html", lambda s: s.replace("localStorage.setItem(K, \"1\")", "localStorage.setItem(K + \"x\", \"1\")", 1), views="utility")
        self.said("/me in a browser: the button stores its switch under another name", probs, r"^/me in a browser, after its button: main's page leaves stored = '1' and v2's leaves None")

    def test_10_the_beta_page_in_a_browser(self):
        probs = self.tamper(self.BETA, lambda s: s.replace('<article class="card" data-date="2024-01-02" hidden>', '<article class="card" data-date="2023-09-01" hidden>', 1), views="utility")
        self.said("Beta in a browser: the finale's entry is dated early, so it shows at the premiere stage (a spoiler)", probs,
                  r"^/beta/slc-receipts/ in a browser, premiere picked: only v2 says 'Jan 2, 2024'")
        self.said("(the same change, counted)", probs, r"^/beta/slc-receipts/ in a browser, premiere picked: main's page leaves entries = 1 and v2's leaves 2")
        probs = self.tamper(self.BETA, lambda s: s.replace('value="reunion2" data-end="2024-01-16"', 'value="reunion2" data-end="2024-01-23"', 1), views="utility")
        self.said("Beta in a browser: Reunion Part 2's cutoff moved a week later", probs, r"^/beta/slc-receipts/ in a browser, opened at \?through=reunion2: only v2 says")
        probs = self.tamper(self.BETA, lambda s: s.replace('cut.value = known ? want : cut.options[0].value;', 'cut.value = known ? want : "all";', 1), views="utility")
        self.said("Beta in a browser: an unknown stage opens the full archive (every spoiler)", probs,
                  r"^/beta/slc-receipts/ in a browser, an address with a stage nobody knows: main's page leaves picked = 'premiere' and v2's leaves 'all'")
        probs = self.tamper(self.BETA, lambda s: s.replace('"Link copied with episode cutoff."', '"Copied."', 1), views="utility")
        self.said("Beta in a browser: the Copy button's message was reworded", probs, r"^/beta/slc-receipts/ in a browser, Copy this timeline: only main says 'Link copied with episode cutoff\.'")
        probs = self.tamper(self.BETA, lambda s: s.replace('link.hidden = false; ', '', 1), views="utility")
        self.said("Beta in a browser: when the browser will not copy, the link is no longer shown", probs,
                  r"^/beta/slc-receipts/ in a browser, Copy this timeline, in a browser that will not copy: main's page leaves link = '/\?through=reunion3' and v2's leaves None")

    def test_11_the_analytics_values(self):
        probs = self.tamper("assets/site.js", lambda s: s.replace("cfb9dce1-a6ac-41b5-8f97-0c982d277fe9", "00000000-0000-0000-0000-000000000000", 1))
        self.said("The shared script sends another Umami website ID than main's pages do", probs,
                  r"^analytics: main's pages send the Umami website ID 'cfb9dce1-a6ac-41b5-8f97-0c982d277fe9' and v2's shared script sends \['00000000-0000-0000-0000-000000000000'\]")

    def test_12_a_page_the_checks_hold_as_v2s_must_be_compared_as_facts(self):
        rows = [(p, "identical" if p == "me.html" else c, s) for p, c, s in self.base["rows"]]
        self.assertEqual(parity.check_migrated_list(self.v2, rows), ["me.html: the build's checks treat it as a page v2 builds, but parity compares it as identical, not as facts"])
        self.assertEqual(parity.check_migrated_list(self.v2, self.base["rows"]), [])

    def test_13_a_page_with_no_rules_cannot_be_compared(self):
        self.assertEqual(parity.facts.compare_utility("new-page.html", "<body><p>a</p></body>", "<main><p>a</p></main>"),
                         ["no rules for the utility page new-page.html (tests/parity/facts.py, UTILITY), so it cannot be compared"])
        self.assertEqual(parity.facts.compare_utility("404.html", "<body><p>a</p><p>b</p></body>", "<main><p>a</p><p>b</p></main>"),
                         ["too few words were read to compare anything (main 2 blocks, v2 2): a reader has lost the page"])
        self.assertEqual(parity.facts.compare_utility("404.html", "<body><p>a</p><p>b</p><p>c</p></body>", "<main><p>a</p><p>b</p><p>c</p><p hidden>d</p></main><footer><p>e</p></footer>"), [])
        self.assertEqual(parity.facts.compare_utility("404.html", "<body><p>a</p><p>b</p><p>c</p></body>", "<main><p>a</p><p>b</p><p>c</p><p>d</p></main>"), ["only v2 says 'd'"])


class ExtrasPageFacts(Two):
    """The Watch guide and the franchise guides are class "facts" since Phase 4B: compared as what they say, and the
    Watch guide also as a browser draws it, choice by choice. Each test breaks one thing on v2's side only."""
    LOG = PROOF_EXTRAS
    WATCH, NY = "extras/watch/index.html", "extras/watch/rhony/index.html"

    def extras_views(self):
        return parity.check_extras_views(self.main, self.v2, NOW)

    def test_0_they_match_to_begin_with_built_and_in_a_browser(self):
        self.assertEqual(self.extras_views(), [])
        self.assertIn(("the episode guide (every view of main's), Trip Atlas (nine views, both sides) and the Watch guide (ten views, both sides) drawn in a browser (Phases 4A and 4B)", []), self.base["checks"])
        rows = {p: (c, state) for p, c, state in self.base["rows"]}
        guides = [p for p in rows if parity.facts.FRANCHISE_PAGE.fullmatch(p)]
        self.assertEqual(len(guides), 13)
        for page in [self.WATCH] + guides:
            self.assertEqual(rows[page], ("facts", "ok"), page)
        self.assertEqual(rows["extras/data/watch.json"], ("identical", "ok"), "the planner's data is main's, byte for byte")
        for gone in ("extras/src/watch.html", "extras/src/_franchise.html", "extras/ui/extras.css", "extras/ui/extras.js", "extras/ui/plan.js", "extras/ui/watch.js"):
            self.assertEqual(rows[gone], ("retired", "ok"), gone)

    def test_1_a_changed_number_on_the_watch_guide(self):
        probs = self.tamper(self.WATCH, lambda s: s.replace("<strong>1,932</strong>", "<strong>1,931</strong>", 1))
        self.said("The Watch guide's plan card: 1,932 episodes became 1,931", probs, r"^extras/watch/index\.html: facts differ: only main says '1,932'; only v2 says '1,931'")
        probs = self.tamper(self.WATCH, lambda s: re.sub(r'<tr><td>RHONY</td><td class="n">2</td>.*?</tr>', "", s, count=1))
        self.said("The Watch guide's season table lost a row (RHONY Season 2)", probs, r"^extras/watch/index\.html: facts differ: only main says")

    def test_2_a_changed_word_on_a_franchise_guide(self):
        probs = self.tamper(self.NY, lambda s: s.replace("Season 14 is a full reboot", "Season 13 is a full reboot", 1))
        self.said("A franchise guide: the reason for the start-here pick names another season", probs, r"^extras/watch/rhony/index\.html: facts differ: only main says 'season 14 is a full reboot")
        probs = self.tamper(self.NY, lambda s: s.replace('<td class="n">9</td>', '<td class="n">8</td>', 1))
        self.said("A franchise guide: Season 1's episode count is one lower", probs, r"^extras/watch/rhony/index\.html: facts differ: only main says '9'; only v2 says '8'")

    def test_3_links_and_anchors(self):
        probs = self.tamper(self.NY, lambda s: s.replace('id="season-3"', 'id="s-3"', 1))
        self.said("A franchise guide: a season's row lost the anchor other pages link to (#season-3)", probs,
                  r"^extras/watch/rhony/index\.html: facts differ: main's page has the anchor #season-3 and v2's has none")
        probs = self.tamper(self.NY, lambda s: s.replace('href="/extras/watch/?f=rhony&amp;start=rec#plan"', 'href="/extras/watch/?f=rhony#plan"', 1))
        self.said("A franchise guide: the Plan it button lost start=rec from its link", probs,
                  r"^extras/watch/rhony/index\.html: facts differ: main's page links to /extras/watch/\?f=rhony&start=rec#plan and v2's page links to it nowhere")
        probs = self.tamper(self.WATCH, lambda s: s.replace('<a class="chip" href="/extras/watch/rhodc/">', '<a class="chip" href="/extras/watch/rhod/">', 1))
        self.said("The Watch guide: the D.C. chip links to Dallas", probs, r"^extras/watch/index\.html: facts differ: main's page links to /extras/watch/rhodc/ and v2's page links to it nowhere")

    def test_4_the_head(self):
        probs = self.tamper(self.NY, lambda s: re.sub(r"<title>.*?</title>", "<title>TEST FIXTURE</title>", s, count=1))
        self.said("A franchise guide's <title> was changed", probs, r"^extras/watch/rhony/index\.html: facts differ: .*title")
        probs = self.tamper(self.NY, lambda s: s.replace('"numberOfSeasons":16', '"numberOfSeasons":15', 1))
        self.said("A franchise guide's JSON-LD counts one season fewer", probs, r"^extras/watch/rhony/index\.html: facts differ: head: <json-ld> differs: main .*\"numberOfSeasons\": 16.*v2 .*\"numberOfSeasons\": 15")

    def test_5_the_planner_in_a_browser(self):
        probs = self.tamper("assets/watch.js", lambda s: s.replace("x.setDate(x.getDate() + n)", "x.setDate(x.getDate() + n + 1)", 1), views="extras")
        self.said("The Watch guide in a browser: every date in the plan is a day late", probs, r"^the Watch guide in a browser, as it opens: only main says ")
        probs = self.tamper("assets/watch.js", lambda s: s.replace('localStorage.setItem("hwg"', 'localStorage.setItem("hwg2"', 1), views="extras")
        self.said("The Watch guide in a browser: the choices are saved under another name", probs,
                  r"^the Watch guide in a browser, as it opens: the choices saved on the device: main has '\{.*\}' and v2 has None")
        probs = self.tamper("assets/watch.js", lambda s: s.replace('Q.has("start")', 'Q.has("from")', 1), views="extras")
        self.said("The Watch guide in a browser: a shared link's start= is no longer read", probs, r"^the Watch guide in a browser, a shared link: ")
        probs = self.tamper("assets/watch.js", lambda s: s.replace('time: S.st ? "stream" : "tv"', 'time: S.st ? "tv" : "stream"', 1), views="extras")
        self.said("The Watch guide in a browser: the link the page writes says tv for streaming time", probs,
                  r"^the Watch guide in a browser, as it opens: the address the page writes for sharing: main has '\?f=all&start=rec&pace=2&nights=5&time=stream' and v2 has '\?f=all&start=rec&pace=2&nights=5&time=tv'")

    def test_6_a_script_that_never_runs(self):
        probs = self.tamper("assets/watch.js", lambda s: "throw new Error('TEST FIXTURE');" + s, views="extras")
        self.said("The Watch guide's script stops at its first line", probs, r"in a browser: NOT RUN\. the page hit a problem while it was drawn")

    def test_7_a_page_with_no_rules_cannot_be_compared(self):
        self.assertEqual(parity.facts.extras("extras/someday/index.html", b"<body><p>a</p></body>", b"<main><p>a</p></main>"),
                         ["no rules for the Extras page extras/someday/index.html (EXTRAS in tests/parity/facts.py), so it cannot be compared"])
        self.assertIsNotNone(parity.facts.extras_rules("extras/watch/rhony/index.html"))
        self.assertIsNotNone(parity.facts.extras_rules("extras/watch/a-new-city/index.html".replace("-", "")), "a franchise added to the data is compared by the same rules")
        self.assertIsNone(parity.facts.extras_rules("extras/watch/rhony/season-1/index.html"))


class FeedLists(Two):
    """The before and after lists PLAN section 8 asks Phase 3A for (.parity/feeds-before-after.md)."""

    def test_every_field_of_a_json_value_is_named_once(self):
        got = parity.json_fields({"updated": "x", "days": [{"date": "d", "bravo": [{"time": "t"}, {"time": "u", "url": "v"}], "peacock": []}]})
        self.assertEqual(sorted(got), ["days", "days[].bravo", "days[].bravo[].time", "days[].bravo[].url", "days[].date", "days[].peacock", "updated"])

    def test_the_two_builds_give_the_same_lists_and_the_same_bytes(self):
        f = self.base["feeds"]
        self.assertEqual(f["ids"][0], f["ids"][1])
        recorded = [x for x in parity.read(os.path.join(DAY, "calendar-uids.txt")).decode().splitlines() if x and not x.startswith("#")]
        self.assertEqual(f["ids"][0], recorded, "the list recorded for this fixture day (N10)")
        self.assertEqual(f["fields"][0], f["fields"][1])
        self.assertGreaterEqual(len(f["fields"][0]), 25)
        names = [p for p, _, _, _ in f["feeds"]]
        for feed in ("schedule.json", "history.json", "calendar.ics", "tonight.txt", "llms.txt", "weekly.md", "weekly-wwhl.md", "sitemap.xml", "showpages.json"):
            self.assertIn(feed, names)
        self.assertEqual([p for p, _, _, same in f["feeds"] if not same], [])
        text = "\n".join(parity.feeds_section("x", f))
        self.assertIn("event IDs: main %d, v2 %d: **the same list, in the same order**" % (len(f["ids"][0]), len(f["ids"][0])), text)
        self.assertNotIn("DIFFERENT", text)

    def test_a_list_that_differs_is_said_to_differ(self):
        f = dict(self.base["feeds"], ids=[["a", "b"], ["a"]])
        text = "\n".join(parity.feeds_section("x", f))
        self.assertIn("event IDs: main 2, v2 1: **DIFFERENT**", text)
        self.assertIn("| 2 | `b` | `—` |", text)


class PagesListed(unittest.TestCase):
    """The report says which pages v2 builds itself and lists the rest as not yet migrated."""
    ROWS = [("index.html", "facts", "ok"), ("rhony.html", "identical", "ok"), ("extras/someday/index.html", "identical", "ok"),   # made-up rows: since Phase 4B no real page is waiting
            ("about.html", "facts", "ok"), ("v2-design/home.html", "new", "ok"), ("src/pages/widget.html", "new", "ok"),
            ("src/pages/home.html", "new", "ok"), ("schedule.json", "identical", "ok"), ("sw.js", "by-design", "ok")]

    def test_the_homepage_is_v2s_and_every_other_page_is_listed_as_not_yet_migrated(self):
        done, waiting, other = parity.page_status(self.ROWS)
        self.assertEqual(done, [("index.html", "facts"), ("about.html", "facts")])
        self.assertEqual(waiting, ["rhony.html", "extras/someday/index.html"])
        self.assertEqual(other, [])

    def test_mockups_templates_sources_and_feeds_are_not_pages(self):
        done, waiting, other = parity.page_status(self.ROWS)
        listed = [p for p, _ in done] + waiting + [p for p, _ in other]
        for path in ("v2-design/home.html", "src/pages/widget.html", "src/pages/home.html", "schedule.json", "sw.js"):
            self.assertNotIn(path, listed)

    def test_a_page_that_is_neither_is_named_not_hidden(self):
        _, _, other = parity.page_status(self.ROWS + [("new-page.html", "new", "ok")])
        self.assertEqual(other, [("new-page.html", "new")])

    def test_the_report_says_it_in_words(self):
        text = "\n".join(parity.pages_section(self.ROWS))
        self.assertIn("**Built by v2's own code (2):** `index.html` (compared as facts), `about.html` (compared as facts).", text)
        self.assertIn("**Not yet migrated (2):** still made by v1's code on v2, and compared with main byte for byte. `rhony.html`, `extras/someday/index.html`.", text)


class ShallowCheckout(unittest.TestCase):
    """A cloud session's checkout is shallow. git then ignores `clone --shared` and copies only what the local
    branches reach, so a main that no local branch has merged yet was missing from parity's throwaway copy and the
    run stopped with "reference is not a tree" (it happened on Dec 9, 2026, an hour after main got a new commit)."""

    def git(self, where, *args):
        r = subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", *args],
                           cwd=where, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, " ".join(args) + ": " + r.stderr)
        return r.stdout.strip()

    def test_a_main_that_no_local_branch_has_merged_can_still_be_copied(self):
        tmp = tempfile.mkdtemp(prefix="ct-shallow-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        origin, here, copy = (os.path.join(tmp, n) for n in ("origin", "here", "copy"))
        os.mkdir(origin)
        self.git(origin, "init", "-q", "-b", "main")
        for n in ("one", "two"):
            parity.write_text(os.path.join(origin, "page.txt"), n)
            self.git(origin, "add", "page.txt")
            self.git(origin, "commit", "-q", "-m", n)
        self.git(tmp, "clone", "-q", "--depth", "1", "file://" + origin, here)        # a shallow checkout
        self.assertEqual(self.git(here, "rev-parse", "--is-shallow-repository"), "true")
        self.git(here, "checkout", "-q", "-b", "work")
        self.git(here, "branch", "-q", "-D", "main")
        parity.write_text(os.path.join(origin, "page.txt"), "three")                  # main moves on ...
        self.git(origin, "commit", "-q", "-am", "three")
        self.git(here, "fetch", "-q", "origin", "main")                               # ... and is fetched, but not merged
        newest = self.git(here, "rev-parse", "origin/main")
        self.assertNotEqual(newest, self.git(here, "rev-parse", "HEAD"))
        real = parity.REPO
        parity.REPO = here
        try:
            self.assertEqual(parity.clone("origin/main", copy), newest)
        finally:
            parity.REPO = real
        self.assertEqual(parity.read(os.path.join(copy, "page.txt")).decode(), "three")


class V1Gone(unittest.TestCase):
    """The tests that compare v2 with main's v1 build stand down only once main itself is v2 (after the cutover merge).
    Every other state of main, the cutover PR's included, keeps them running."""

    def test_only_a_live_main_without_v1s_pre_render_counts(self):
        tmp = tempfile.mkdtemp(prefix="ct-v1gone-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        git = lambda *a: subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", *a],
                                        cwd=tmp, capture_output=True, text=True, check=True)
        git("init", "-q", "-b", "main")

        def main_holds(files):
            for n in ("prerender.py", "src/stage.json"):
                if os.path.exists(os.path.join(tmp, n)):
                    os.remove(os.path.join(tmp, n))
            for n, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(tmp, n)), exist_ok=True)
                parity.write_text(os.path.join(tmp, n), text)
            git("add", "-A")
            git("commit", "-q", "--allow-empty", "-m", "state")
            return parity.v1_is_gone("main")

        real, live, preview = parity.REPO, '{"stage": "live"}', '{"stage": "preview"}'
        parity.REPO = tmp
        try:
            self.assertFalse(main_holds({"prerender.py": "# v1"}), "main is v1")
            self.assertFalse(main_holds({"prerender.py": "# v1", "src/stage.json": live}), "v1's pre-render is still there")
            self.assertFalse(main_holds({"src/stage.json": preview}), "v2, still marked a preview")
            self.assertFalse(main_holds({}), "neither sign")
            self.assertFalse(main_holds({"src/stage.json": "not json"}), "an unreadable marker is not a sign")
            self.assertTrue(main_holds({"src/stage.json": live}), "the cutover is merged")
            self.assertFalse(parity.v1_is_gone("no-such-branch"), "a ref that can't be read is not a sign")
        finally:
            parity.REPO = real

    def test_the_script_says_why_instead_of_listing_hundreds_of_differences(self):
        real = parity.v1_is_gone
        parity.v1_is_gone = lambda ref="origin/main": True
        try:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(parity.main(["--no-fetch"]), 2)
            self.assertIn("PARITY COULD NOT RUN: main is v2 now", err.getvalue())
        finally:
            parity.v1_is_gone = real


class NoBrowser(unittest.TestCase):
    def test_no_browser_is_a_failure_not_a_skip(self):
        """Parity with no Chrome on PATH: the homepage step is NOT RUN and the case fails."""
        bindir = tempfile.mkdtemp(prefix="ct-nobrowser-")
        try:
            for tool in ("node", "git", "python3"):
                os.symlink(shutil.which(tool), os.path.join(bindir, tool))
            self.assertIsNone(parity.browser(bindir))
            res = parity.run_case({"name": "no browser", "now": NOW}, "/nonexistent-main", "/nonexistent-v2", [], path=bindir)
            self.assertEqual(res["rows"], [], "nothing may be compared without the pre-render")
            self.assertTrue(any("NOT RUN" in p and "R-07" in p for p in res["problems"]), res["problems"])
            PROOF.append(("No headless Chrome on PATH", res["problems"][0][:330]))
        finally:
            shutil.rmtree(bindir, ignore_errors=True)


class TwoRuns(unittest.TestCase):
    """The same frozen moment, built twice at different real times, must give the same bytes (PLAN 6.6, risk 3)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ct-parity-test-")
        _, cls.v2, cls.meta = parity.prepare("origin/main", False, cls.tmp)
        parity.apply_fixture(DAY, cls.v2)
        parity.commit_copy(cls.v2)
        cls.sha = parity.sh(["git", "rev-parse", "HEAD"], cwd=cls.v2).stdout.strip()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, now):
        parity.reset_copy(self.v2, self.sha)
        b = parity.run_build(self.v2, now, "v2")
        self.assertTrue(b["ok"], b["out"][-600:])
        return {p: parity.read(full) for p, full in parity.walk(self.v2).items()}

    def test_same_moment_twice_gives_the_same_bytes(self):
        first = self.build(NOW)
        started = time.time()
        while int(time.time()) == int(started):   # make sure the real clock has moved to another second
            time.sleep(0.05)
        second = self.build(NOW)
        differ = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
        self.assertEqual(differ, [], "these files changed between two builds frozen at the same moment, so a clock was missed")

    def test_a_different_moment_changes_the_output(self):
        """The control: if freezing did nothing, the test above would pass for the wrong reason."""
        a, b = self.build("2026-12-08T05:59:00-05:00"), self.build("2026-12-08T06:00:00-05:00")
        differ = sorted(p for p in a if a[p] != b.get(p))
        for must in ("index.html", "tonight.txt", "schedule.json", "wwhl.html"):
            self.assertIn(must, differ, f"{must} should change when the TV day rolls over at 6:00 AM ET")
        day = lambda files: json.loads(files["schedule.json"])["days"][1]["date"]
        self.assertEqual((day(a), day(b)), ("2026-12-07", "2026-12-08"), "the feeds must follow the frozen clock across 6:00 AM ET")


class ClockCoverage(unittest.TestCase):
    def test_a_time_source_the_freeze_does_not_cover_is_reported(self):
        tmp = tempfile.mkdtemp(prefix="ct-cover-")
        try:
            parity.write_text(os.path.join(tmp, "template.html"), "<script>\nconst t = performance.now();\n</script>")
            parity.write_text(os.path.join(tmp, "build.py"), "import time\nstart = time.monotonic()\n")
            parity.write_text(os.path.join(tmp, "costlog.py"), "import os\nos.path.getmtime('x')  # not build code\n")
            got = parity.clock_coverage(tmp, "v2")
            self.assertEqual(len(got), 2, got)
            self.assertTrue(any("template.html:2" in g and "performance.now" in g for g in got), got)
            self.assertTrue(any("build.py:2" in g and "time.monotonic" in g for g in got), got)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_todays_build_code_uses_nothing_uncovered(self):
        self.assertEqual(parity.clock_coverage(parity.REPO, "v2"), [])


class Manifest(unittest.TestCase):
    def test_every_rule_is_well_formed_and_by_design_names_a_decision(self):
        for r in parity.load_manifest():
            self.assertIn(r["class"], parity.CLASSES)
            if r["class"] == "by-design":
                self.assertTrue(r["decision"] and r["check"] in ("build-id", "additions-only", "source", "sw-handover", "manifest-colours", "trip-pins"))
            if r["class"] == "facts":
                self.assertIn(r["reader"], parity.facts.READERS, "a facts file needs a reader that exists")

    def test_facts_never_go_in_by_design(self):
        """PLAN 6.2: a page or feed a visitor reads is identical or facts. by-design is for files whose difference is
        the point (the build ID, the worker, the manifest's colours) or that the public cannot open."""
        import fnmatch
        public_kinds = ("*.html", "*.json", "*.ics", "*.txt", "*.xml", "*.md")
        allowed = {"version.txt", "CLAUDE.md", "DESIGN.md", "README.md", "lighthouserc.json"}   # the last two: the cutover PR (Brent's yes)
        for r in parity.load_manifest():
            if r["class"] == "by-design":
                for pat in r["match"]:
                    if any(fnmatch.fnmatch(pat, k) for k in public_kinds) and "/" not in pat:
                        self.assertIn(pat, allowed, f"{pat} is by-design: a page or feed must be compared, not waved through")

    def test_first_match_wins_and_nothing_is_a_catch_all(self):
        rules = parity.load_manifest()
        self.assertEqual(parity.classify("index.html", rules)["class"], "facts")
        self.assertEqual(parity.classify("index.html", rules)["reader"], "homepage")
        self.assertEqual(parity.classify("rhony.html", rules)["class"], "facts")       # Phase 3A: a show page
        self.assertEqual(parity.classify("rhony.html", rules)["reader"], "showpage")
        self.assertEqual(parity.classify("holiday-schedule.html", rules)["reader"], "showpage")
        for utility in ("about.html", "widget.html", "developers.html", "me.html", "404.html", "beta/slc-receipts/index.html"):   # Phase 3B
            self.assertEqual((parity.classify(utility, rules)["class"], parity.classify(utility, rules)["reader"]), ("facts", "utility"), utility)
        for extra in ("extras/index.html", "extras/iconic/index.html", "extras/watch/christmas/index.html",
                      "extras/episodes/rhobh/season-1/index.html", "extras/trips/index.html"):   # Phase 4A
            self.assertEqual((parity.classify(extra, rules)["class"], parity.classify(extra, rules)["reader"]), ("facts", "extras"), extra)
        for extra in ("extras/watch/index.html", "extras/watch/rhony/index.html", "extras/watch/rhodubai/index.html"):   # Phase 4B
            self.assertEqual((parity.classify(extra, rules)["class"], parity.classify(extra, rules)["reader"]), ("facts", "extras"), extra)
        self.assertEqual(parity.classify("extras/data/trips.json", rules)["check"], "trip-pins")
        for waiting in ("beta/another-page/index.html", "extras/data/world.json", "extras/data/watch.json",
                        "extras/episodes/rhony/season-1/index.html", "extras/watch/rhony/season-1/index.html"):   # the Extras data, and any Extras page added later
            self.assertEqual(parity.classify(waiting, rules)["class"], "identical", waiting)
        for gone in ("extras/src/watch.html", "extras/src/_franchise.html", "extras/ui/extras.css", "extras/ui/extras.js", "extras/ui/plan.js", "extras/ui/watch.js"):   # Phase 4B
            self.assertEqual(parity.classify(gone, rules)["class"], "retired", gone)
        for feed in ("schedule.json", "calendar.ics", "history.json", "tonight.txt", "llms.txt", "weekly.md", "weekly-rhop.md"):
            self.assertEqual(parity.classify(feed, rules)["class"], "identical", feed)
        for retired in ("template.html", "prerender.py", "prerendered.json", "sw.tpl.js", "widget.tpl.html", "developers.tpl.html"):
            self.assertEqual(parity.classify(retired, rules)["class"], "retired")
        self.assertEqual(parity.classify("sw.js", rules)["check"], "sw-handover")
        self.assertEqual(parity.classify("assets/site.css", rules)["class"], "new")
        self.assertEqual(parity.classify("tests/parity/run.py", rules)["class"], "new")
        self.assertEqual(parity.classify("tests/test_reconcile.py", rules)["class"], "identical")
        self.assertEqual(parity.classify("version.txt", rules)["class"], "by-design")
        self.assertIsNone(parity.classify("mystery.bin", rules))
        self.assertIsNone(parity.classify("some/new/folder/page.html", rules))

    def test_a_facts_file_with_no_reader_fails(self):
        rules = [dict(r) for r in parity.load_manifest()]
        rules.insert(0, {"class": "facts", "match": ["rhony.html"], "reader": "show-page", "why": "test", "_res": [parity.glob_re("rhony.html")]})
        tmp = tempfile.mkdtemp(prefix="ct-facts-")
        try:
            for side in ("a", "b"):
                os.makedirs(os.path.join(tmp, side))
                parity.write_text(os.path.join(tmp, side, "rhony.html"), "<p>same</p>")
            _, probs = parity.compare(os.path.join(tmp, "a"), os.path.join(tmp, "b"), rules)
            self.assertTrue(any("no facts reader" in p for p in probs), probs)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
