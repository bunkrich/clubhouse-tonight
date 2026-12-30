"""West Coast times (src/ui/west.js, calfeed.py's Pacific calendar).

    python3 -m unittest tests.test_west

Bravo runs an Eastern and a Pacific feed, and a show starts at the same clock time on both; a Peacock drop is one moment
everywhere. So for a browser on Pacific time:
- "8:00 PM ET" reads "8:00 PM PT", and On now, Aired, the pill and the TV day come 3 hours later
- "6 AM ET" on Peacock reads "3 AM PT", and turns into Watch on Peacock at that same moment
- "Eastern times" in the menu puts the page back as built, for a viewer whose provider carries the Eastern feed
Nobody else downloads the script. The page is the Dec 8 fixture day's, drawn in headless Chrome with the clock frozen.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import calfeed  # noqa: E402
from parity import draw, fixture_home  # noqa: E402

HAVE_CHROME = draw.browser() is not None
ZONE = """(function(){var f=Intl.DateTimeFormat.prototype.resolvedOptions;Intl.DateTimeFormat.prototype.resolvedOptions=function(){var o=f.call(this);o.timeZone="%s";return o}})();"""
PT, NY, DENVER = "America/Los_Angeles", "America/New_York", "America/Denver"
LOOK = r"""[["look", function(){}, function(){
  var one=function(s){var e=d.querySelector(s);return e?e.textContent:null}, m=d.querySelector("#main").cloneNode(true);
  m.querySelectorAll("script,#s-events").forEach(function(x){x.remove()});
  return JSON.stringify({day:one("#today"), now:d.querySelector(".day.now").getAttribute("data-date"), date:one(".day.now .date"), pill:one("#tp"), line:one(".day.now .pkl"),
    rows:[].map.call(d.querySelectorAll(".day.now .row"),function(r){return r.className.replace("row","").trim()}),
    watch:d.querySelectorAll("#days .pk.live").length,
    pk:[].map.call(d.querySelectorAll("#days .pk:not(.live)"),function(a){return a.textContent+"|"+a.getAttribute("aria-label")}),
    text:m.textContent, foot:one(".foot"), menu:one("#nav ul:last-child li:last-child"), search:location.search,
    west:!!d.querySelector('script[src*="west.js"]'), cal:[].map.call(d.querySelectorAll(".cal a"),function(a){return a.getAttribute("href")}),
    kept:localStorage.getItem("ctTz")})}, function(){return %s}]]"""


def setUpModule():
    global FOLDER
    if HAVE_CHROME:
        FOLDER = fixture_home.build()


def tearDownModule():
    if HAVE_CHROME:
        shutil.rmtree(FOLDER, ignore_errors=True)


def look(at, zone=PT, start="/", before=""):
    """The homepage at an instant, in a browser on that zone's time."""
    # settled: a Pacific page has its extra line in the menu once west.js has run
    ready = '/Eastern times|Pacific times/.test(d.querySelector("#nav").textContent)' if zone == PT else "true"
    return json.loads(draw.notes(draw.draw(FOLDER, at, start=start, budget=5000, taps=draw.steps(LOOK % ready, before=ZONE % zone + before)))["look"])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Homepage(unittest.TestCase):
    EIGHT_ET, EIGHT_PT = "2026-12-08T20:30:00-05:00", "2026-12-08T20:30:00-08:00"

    def test_the_pacific_night_runs_three_hours_behind(self):
        """8:30 PM in Los Angeles shows what 8:30 PM in New York does; 5:30 PM there shows nothing on yet."""
        east, west, early = look(self.EIGHT_ET, NY), look(self.EIGHT_PT), look(self.EIGHT_ET)
        self.assertIn("onair", " ".join(east["rows"]))
        self.assertEqual((west["rows"], west["pill"], west["now"]), (east["rows"], east["pill"], east["now"]))
        self.assertNotIn("onair", " ".join(early["rows"]))
        self.assertRegex(early["pill"], r"^Starts in 2 hr 30 min$")

    def test_every_time_says_pacific_and_peacock_is_3_am(self):
        got = look(self.EIGHT_PT)
        self.assertIn("times PT", got["date"])
        self.assertNotRegex(got["text"], r"[AP]M ET|times ET|\b6(:00)? AM\b")
        self.assertTrue(got["pk"])
        for a in got["pk"]:
            self.assertRegex(a, r"^Peacock · .*3 AM PT\|Peacock · .*3 AM PT: ")
        self.assertIn("tomorrow at 3 AM PT", got["line"])
        self.assertIn("Bravo times are Pacific", got["foot"])
        self.assertTrue(all("calendar-pt.ics" in h for h in got["cal"]) and got["cal"], got["cal"])

    def test_the_peacock_drop_is_the_same_moment(self):
        """Dec 8's episodes land at 6:00 AM ET on Dec 9, which is 3:00 AM PT."""
        before, after = look("2026-12-09T02:55:00-08:00"), look("2026-12-09T03:05:00-08:00")
        self.assertGreater(after["watch"], before["watch"])
        self.assertEqual(after["now"], "2026-12-08", "the Bravo night still ends at 6:00 AM, Pacific")
        self.assertEqual(look("2026-12-09T06:05:00-08:00")["now"], "2026-12-09")
        self.assertEqual(look("2026-12-09T03:05:00-08:00", start="/?view=peacock")["now"], "2026-12-09", "a Peacock day starts with its drops")
        self.assertEqual(look("2026-12-09T02:55:00-08:00", start="/?view=peacock")["now"], "2026-12-08")

    def test_eastern_times_puts_the_page_back_and_is_remembered(self):
        east = look(self.EIGHT_ET, NY)
        picked = look(self.EIGHT_ET, start="/?tz=et")
        self.assertEqual((picked["kept"], picked["search"]), ("et", ""))
        for k in ("text", "rows", "pill", "foot", "cal"):
            self.assertEqual(picked[k], east[k], k)
        self.assertEqual(picked["menu"], "Pacific times")
        self.assertEqual(look(self.EIGHT_ET, before='localStorage.setItem("ctTz","et");')["rows"], east["rows"])
        back = look(self.EIGHT_PT, start="/?tz=pt", before='localStorage.setItem("ctTz","et");')
        self.assertIn("times PT", back["date"])
        self.assertEqual(back["menu"], "Eastern times")

    def test_nobody_else_downloads_it(self):
        for zone in (NY, "America/Chicago", DENVER, "Europe/London"):
            got = look(self.EIGHT_ET, zone)
            self.assertFalse(got["west"], zone)
            self.assertIn("times ET", got["date"])


CARD = """<article class="next card" data-facts="next" data-key="k%(n)d" data-start="%(s)s" data-end="%(e)s" data-day="%(d)s" data-drop="%(p)s" data-ans="&lt;b&gt;Next new episode: tonight at 8:00 PM ET&lt;/b&gt; on Bravo · streaming on Peacock tomorrow at 6 AM ET."%(h)s><p><span data-fact="label">Tonight's new episode</span></p><p data-fact="when">Tonight · <span class="tm">8:00 PM ET</span></p><a class="pk" href="#">Peacock · Wed 6 AM ET</a></article>"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class ShowPage(unittest.TestCase):
    """TEST FIXTURE: a show page of one card, with the site's own scripts."""

    def card(self, at, zone=PT):
        folder = tempfile.mkdtemp(prefix="ct-west-")
        try:
            shutil.copytree(os.path.join(FOLDER, "assets"), os.path.join(folder, "assets"))
            card = CARD % dict(n=1, h="", s="2026-12-08T20:00:00-05:00", e="2026-12-08T21:00:00-05:00", d="2026-12-09T06:00:00-05:00", p="2026-12-09T06:00:00-05:00")
            with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
                f.write('<!DOCTYPE html><html data-build="x"><head><script src="/assets/site.js" defer></script><script src="/assets/show.js" defer></script></head><body class="showpg" data-show="t"><nav id="nav"><ul></ul></nav>'
                        '<main id="main"><p id="ans"></p>' + card + "</main></body></html>")
            plan = """[["look", function(){}, function(){return d.querySelector('[data-fact="label"]').textContent+" | "+d.getElementById("ans").textContent+" | "+d.querySelector('[data-fact="when"]').textContent+" | "+d.querySelector(".pk").textContent}]]"""
            return draw.notes(draw.draw(folder, at, start="/", budget=5000, taps=draw.steps(plan, before=ZONE % zone)))["look"].split(" | ")
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def test_the_card_waits_for_the_pacific_airing(self):
        """5:30 PM in Los Angeles: New York is watching, the Pacific feed is not."""
        self.assertEqual(self.card("2026-12-08T20:30:00-05:00", NY)[0], "On now")
        self.assertEqual(self.card("2026-12-08T17:30:00-08:00"), ["Tonight's new episode", "Next new episode: tonight at 8:00 PM PT on Bravo · streaming on Peacock tomorrow at 3 AM PT.",
                                                                  "Tonight · 8:00 PM PT", "Peacock · Wed 3 AM PT"])
        self.assertEqual(self.card("2026-12-08T20:30:00-08:00")[:2], ["On now", "On now: tonight at 8:00 PM PT on Bravo · streaming on Peacock tomorrow at 3 AM PT."])

    def test_the_peacock_pill_turns_at_the_drop(self):
        self.assertEqual(self.card("2026-12-09T02:55:00-08:00")[3], "Peacock · Wed 3 AM PT")
        self.assertEqual(self.card("2026-12-09T03:05:00-08:00")[3], "Watch on Peacock")


class Calendar(unittest.TestCase):
    def feed(self, west):
        out = os.path.join(tempfile.mkdtemp(prefix="ct-cal-"), "c.ics")
        self.addCleanup(shutil.rmtree, os.path.dirname(out), True)
        # TEST FIXTURE rows
        calfeed.write({"UPDATED": "2026-12-08", "EPISODES": [["2026-12-08", "20:00", "RHONY", "S1 E1 · Made Up", "ok", "", None, "", 60]],
                       "WWHL": {"airings": {"2026-12-08": [9, "2026-12-09 03:30", "ok"]}}}, {}, out, west=west)
        with open(out, encoding="utf-8") as f:
            return f.read().replace("\n ", "")

    def test_the_pacific_calendar_keeps_the_clock_time_and_changes_the_zone(self):
        pt, et = self.feed(True), self.feed(False)
        for s in ("DTSTART;TZID=America/Los_Angeles:20261208T200000", "DTSTART;TZID=America/Los_Angeles:20261209T033000", "TZOFFSETTO:-0800", "TZNAME:PST",
                  "at 3:00 AM PT.", "at 3:30 AM PT.", "UID:rhony-20261208-pt@clubhousetonight.com", "URI:https://clubhousetonight.com/calendar-pt.ics"):
            self.assertIn(s, pt)
        self.assertNotRegex(pt, r"New_York|AM ET|-0500|\bE[SD]T\b")
        self.assertNotRegex(et, r"Los_Angeles|AM PT|-pt")
        ids = lambda t: re.findall(r"^UID:(\S+)", t, re.M)
        self.assertFalse(set(ids(pt)) & set(ids(et)))


class Words(unittest.TestCase):
    def test_what_changes_and_what_does_not(self):
        """The one function that rewrites a time, asked directly. Running it on its own answer changes nothing."""
        with open(os.path.join(ROOT, "src", "ui", "west.js"), encoding="utf-8") as f:
            fn = re.search(r"var say = (function \(s\) \{.*?\n  \});", f.read(), re.S).group(1)
        cases = {"Tonight · 8:00 PM ET": "Tonight · 8:00 PM PT", "times ET": "times PT", "Peacock · Thu 6 AM ET": "Peacock · Thu 3 AM PT", "at 6:00 AM ET.": "at 3:00 AM PT.",
                 "airs Wed 3:30 AM ET": "airs Wed 3:30 AM PT", "Peacock Wed 6:00 AM": "Peacock Wed 3:00 AM PT", "ET": "PT", "16 AM": "16 AM", "Season 6": "Season 6", "ET phone home": "ET phone home"}
        r = subprocess.run(["node", "-e", "const f=%s;process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).map(s=>[f(s),f(f(s))])))" % fn, json.dumps(list(cases))], capture_output=True, text=True)
        self.assertEqual(json.loads(r.stdout), [[v, v] for v in cases.values()], r.stderr)


if __name__ == "__main__":
    unittest.main()
