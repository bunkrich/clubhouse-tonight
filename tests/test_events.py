"""The homepage's taps, counted in a real browser (check N08's browser half, PLAN 2.7.10 and section 8, Phase 2).

The build-time half of N08 (src/checks/output.py) proves every event name on the page is a known one and that each of
the homepage's 14 is wired. This file proves they are actually sent: the page is opened in headless Chrome, each kind
of thing is tapped, and what the page hands to Umami is read back.

How it stays honest, and private:
- the page is a real v2 build of the Dec 8 fixture day at 3:00 PM ET (tests/parity/fixture_home.py), not today's data
- Umami itself is never loaded. A stand-in `umami.track` collects the calls, and Chrome is told every host name lives
  on this machine (draw.LOCAL_ONLY), so nothing a test does can reach the real analytics
- links are stopped from leaving the page, after the page's own code has seen the tap
- the visits that count events run on the real clock (draw(..., real=...)), not Chrome's fast-forwarded one: a
  section is "seen" when it is drawn on screen, and Chrome draws no frame on a fast-forwarded clock. On that clock
  the five "seen" events arrived in about three runs out of four; on the real clock, every time

Also held here: events wait for Umami and are not lost, /?me turns the owner's visits off, and the two analytics
scripts are added on the live hostname only, with the exact IDs (the browser half of N07).

Needs headless Chrome; without one the browser tests are skipped (the CI workflow has one).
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
from src.checks import output  # noqa: E402

NOW = fixture_home.NOW
TALL = ("--window-size=1280,9000",)            # every section is on screen, so each one can be "seen"
PROOF = []

# A stand-in for Umami: it runs before the page's own (deferred) scripts and keeps what it is handed.
UMAMI = 'window.umami={track:function(n,p){got.push([n,p===undefined?null:p])}};'
# the page goes to the background, `later` milliseconds after it opened; and what a step waits for before it is read
HIDE = """function hide(later){
    var t=Date.now();Date.now=function(){return t+later};
    Object.defineProperty(d,"visibilityState",{configurable:true,get:function(){return "hidden"}});
    d.dispatchEvent(new Event("visibilitychange"));
  }
  function sent(){return got.length>=1}
  function firstNight(){return q("#days .day").getAttribute("data-date")}"""

# [step, what is tapped, a note read afterwards, what the step waits for]. One of every kind of thing the homepage
# tracks, and the taps that must send nothing (those wait their 400 ms and are then read).
PLAN = r"""[
  ["load", function(){}, null, function(){return got.length>=5}],
  ["calendar: Google", function(){tap('[data-track="calendar_add"][data-app="google"]')}, null, sent],
  ["calendar: Apple", function(){tap('[data-track="calendar_add"][data-app="apple"]')}, null, sent],
  ["bar link to a section", function(){tap('#nav a[href="#coming"]')}, null, sent],
  ["the Clubhouse mark", function(){tap('a.brand')}, null, sent],
  ["a premiere's trailer", function(){tap('[data-track="trailer"]')}, null, sent],
  ["a Source link in a fold", function(){tap('#s-radar [data-track="source"]')}, null, sent],
  ["All episodes", function(){tap('#days a[href="/rhony"][data-track="show_page"]')}, null, sent],
  ["a Peacock button", function(){tap('#days .day [data-track="peacock"]')}, null, sent],
  ["last night's Peacock button", function(){tap('#days .last [data-track="peacock"]')}, null, sent],
  ["a show's name under Coming up", function(){tap('#coming [data-track="show_link"]')}, null, sent],
  ["an untagged link to another site", function(){tap('#days a[data-fact="online"]')}, null, sent],
  ["an untagged link on this site", function(){tap('#s-extras a[href="/extras/"]')}, null, sent],
  ["the skip link", function(){tap('a.skip')}],
  ["a row: open", function(){tap('#days [data-track="row_open"]')}, function(){return q('#days [data-track="row_open"]').getAttribute("aria-expanded")}, sent],
  ["the same row: close", function(){tap('#days [data-track="row_open"]')}, function(){return q('#days [data-track="row_open"]').getAttribute("aria-expanded")}],
  ["a row on another night", function(){tap('#days [data-date="2026-12-09"] [data-track="row_open"]')}, null, sent],
  ["a fold: open", function(){tap('#s-radar summary')}, function(){return q('#s-radar').open}, sent],
  ["the same fold: close", function(){tap('#s-radar summary')}, function(){return q('#s-radar').open}, function(){return !q('#s-radar').open}],
  ["Past 7 days: on", function(){tap('#pastB')}, firstNight, function(){return sent()&&firstNight()==="2026-12-01"}],
  ["Past 7 days: off", function(){tap('#pastB')}, firstNight, function(){return sent()&&firstNight()==="2026-12-08"}],
  ["the Peacock view", function(){tap('.seg [data-v="peacock"]')}, function(){return d.body.classList.contains("pkview")}, function(){return sent()&&d.body.classList.contains("pkview")}],
  ["the Peacock view again", function(){tap('.seg [data-v="peacock"]')}],
  ["a row after the week was redrawn", function(){tap('#days [data-track="row_open"][aria-expanded="false"]')}, null, sent],
  ["the page is hidden after 45 seconds", function(){hide(45000)}, null, sent],
  ["hidden again", function(){d.dispatchEvent(new Event("visibilitychange"))}]
]"""

# what the analytics half reads: the scripts the page added, and what was handed to the stand-in
SCRIPTS = r"""
(function(){
  var d=document;
  __BEFORE__
  addEventListener("load",function(){setTimeout(function(){
    var added=[].map.call(d.querySelectorAll("head script[src]"),function(s){return {src:s.src,id:s.getAttribute("data-website-id"),domains:s.getAttribute("data-domains"),cf:s.getAttribute("data-cf-beacon"),defer:s.defer}});
    var pre=d.createElement("pre");pre.id="ct-parity";pre.textContent=JSON.stringify({added:added,host:location.hostname});d.body.appendChild(pre);
  },800)});
})();
"""
ME_PAGE = """<!doctype html><meta charset="utf-8"><title>stand-in for /me</title><body><script>
var p=document.createElement("pre");p.id="ct-parity";
p.textContent=JSON.stringify({path:location.pathname,search:location.search,off:localStorage.getItem("umami.disabled"),sent:sessionStorage.getItem("sent")});
document.body.appendChild(p);</script>"""

HAVE_CHROME = draw.browser() is not None


REAL = 30          # seconds a real-clock visit may take before it is given up


def taps(plan=PLAN, umami=UMAMI):
    return draw.steps(plan, before=umami + "\n  " + HIDE, wait=400, real=True)


def setUpModule():
    global FOLDER
    FOLDER = fixture_home.build()


def tearDownModule():
    shutil.rmtree(FOLDER, ignore_errors=True)
    if PROOF:
        os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
        with open(os.path.join(ROOT, ".parity", "proof-events.md"), "w", encoding="utf-8") as f:
            f.write("# Homepage events, as a browser sent them (check N08)\n\nThe Dec 8 fixture day at 3:00 PM ET, in headless Chrome. Made by tests/test_events.py.\n\n"
                    "| What was tapped | What the page sent |\n|---|---|\n" + "\n".join(PROOF) + "\n")


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class EveryEvent(unittest.TestCase):
    """One browser visit, one tap of each kind. Every test reads the same visit."""

    @classmethod
    def setUpClass(cls):
        got = draw.draw(FOLDER, NOW, start="/", taps=taps(), flags=TALL, real=REAL)
        cls.steps = {s["name"]: s for s in got["steps"]}
        cls.order = [s["name"] for s in got["steps"]]
        for s in got["steps"]:
            sent = "; ".join(n + " " + json.dumps(p, sort_keys=True) for n, p in s["events"]) or "nothing"
            PROOF.append("| %s | `%s` |" % (s["name"], sent.replace("|", "\\|")))

    def sent(self, step):
        return self.steps[step]["events"]

    def one(self, step, name, props):
        self.assertEqual(self.sent(step), [[name, props]], step)

    def nothing(self, step):
        self.assertEqual(self.sent(step), [], step + " must send nothing")

    def test_every_step_ran(self):
        self.assertEqual(len(self.order), 26)

    def test_between_them_the_taps_send_all_14_homepage_events_and_no_other(self):
        names = {n for s in self.steps.values() for n, _ in s["events"]}
        self.assertEqual(names, set(output.HOME_EVENTS))
        self.assertEqual(len(output.HOME_EVENTS), 14)

    def test_seen_each_section_of_the_page_reports_once_when_it_comes_on_screen(self):
        with open(os.path.join(FOLDER, "index.html"), encoding="utf-8") as f:
            ids = re.findall(r'<section\b[^>]*\bid="([^"]+)"', f.read())
        self.assertEqual(sorted(ids), ["about", "coming", "lineup", "notes", "week"])
        load = self.sent("load")
        self.assertEqual({n for n, _ in load}, {"seen"})
        self.assertEqual(sorted(p["section"] for _, p in load), sorted(ids))
        later = [p for s in self.order[1:] for n, p in self.sent(s) if n == "seen"]
        self.assertEqual(later, [], "a section reports once, however often the page is redrawn")

    def test_calendar_add_says_which_app(self):
        self.one("calendar: Google", "calendar_add", {"app": "google"})
        self.one("calendar: Apple", "calendar_add", {"app": "apple"})

    def test_nav_says_where_to(self):
        self.one("bar link to a section", "nav", {"to": "coming"})
        self.one("the Clubhouse mark", "nav", {"to": "/"})

    def test_trailer_names_the_show(self):
        self.one("a premiere's trailer", "trailer", {"show": "Wife Swap: The Real Housewives Edition S2"})

    def test_source_gives_the_site_linked_to_and_the_part_of_the_page(self):
        self.one("a Source link in a fold", "source", {"host": "entertainmentnow.com", "area": "s-radar"})

    def test_show_page_gives_the_page_and_the_part_of_the_page(self):
        self.one("All episodes", "show_page", {"to": "/rhony", "area": "week"})

    def test_peacock_names_the_show_the_part_of_the_page_and_the_night(self):
        self.one("a Peacock button", "peacock", {"show": "RHONY", "area": "week", "night": "2026-12-08"})
        self.one("last night's Peacock button", "peacock", {"show": "Below Deck", "area": "week", "night": "2026-12-07"})

    def test_show_link_names_the_show(self):
        self.one("a show's name under Coming up", "show_link", {"show": "Wife Swap: The Real Housewives Edition S2", "area": "coming"})

    def test_outbound_is_any_other_link_that_leaves_the_spot(self):
        self.one("an untagged link to another site", "outbound", {"host": "bravotv.com", "area": "week"})
        self.one("an untagged link on this site", "outbound", {"host": "127.0.0.1", "area": "s-extras"})   # D-44: the footer's links went into the menu, whose links are all "nav"

    def test_a_link_within_the_page_that_has_no_name_sends_nothing(self):
        self.nothing("the skip link")

    def test_row_open_reports_opening_only_and_says_if_it_is_tonight(self):
        self.one("a row: open", "row_open", {"show": "RHONY", "night": "2026-12-08", "tonight": True})
        self.assertEqual(self.steps["a row: open"]["note"], "true")
        self.nothing("the same row: close")
        self.assertEqual(self.steps["the same row: close"]["note"], "false")
        (name, props), = self.sent("a row on another night")
        self.assertEqual((name, props["night"], props["tonight"]), ("row_open", "2026-12-09", False))

    def test_rows_still_report_after_the_week_is_redrawn(self):
        (name, props), = self.sent("a row after the week was redrawn")
        self.assertEqual(name, "row_open")
        self.assertEqual(sorted(props), ["night", "show", "tonight"])

    def test_section_open_reports_opening_only(self):
        self.one("a fold: open", "section_open", {"id": "s-radar"})
        self.assertEqual(self.steps["a fold: open"]["note"], "true")
        self.nothing("the same fold: close")
        self.assertEqual(self.steps["the same fold: close"]["note"], "false")

    def test_past_toggle_says_on_or_off_and_the_view(self):
        self.one("Past 7 days: on", "past_toggle", {"on": True, "view": "bravo"})
        self.assertEqual(self.steps["Past 7 days: on"]["note"], "2026-12-01", "the week really went back 7 days")
        self.one("Past 7 days: off", "past_toggle", {"on": False, "view": "bravo"})
        self.assertEqual(self.steps["Past 7 days: off"]["note"], "2026-12-08")

    def test_view_switch_reports_a_real_change_only(self):
        self.one("the Peacock view", "view_switch", {"to": "peacock"})
        self.assertEqual(self.steps["the Peacock view"]["note"], "true")
        self.nothing("the Peacock view again")

    def test_engaged_reports_once_with_the_time_spent(self):
        self.one("the page is hidden after 45 seconds", "engaged", {"secs": 45, "bucket": "30s-2m"})
        self.nothing("hidden again")

    def test_no_event_carries_anything_personal(self):
        """PLAN 2.7: no cookies, no personal data. The only keys ever sent are these."""
        keys = {k for s in self.steps.values() for _, p in s["events"] for k in (p or {})}
        self.assertEqual(keys, {"app", "to", "show", "host", "area", "night", "tonight", "id", "on", "view", "section", "secs", "bucket"})


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Waiting(unittest.TestCase):
    def test_taps_made_before_umami_has_loaded_are_kept_and_sent_in_order(self):
        plan = r"""[
          ["before Umami", function(){tap('#days [data-track="row_open"]');tap('#pastB')}, null, function(){return firstNight()==="2026-12-01"}],
          ["Umami arrives", function(){window.umami={track:function(n,p){got.push([n,p])}}}],
          ["the next tap", function(){tap('.seg [data-v="peacock"]')}, null, sent]
        ]"""
        got = draw.draw(FOLDER, NOW, start="/", taps=taps(plan, umami=""), flags=TALL, real=REAL)
        steps = {s["name"]: [n for n, _ in s["events"]] for s in got["steps"]}
        self.assertEqual(steps["before Umami"], [])
        self.assertEqual(steps["Umami arrives"], [])
        sent = steps["the next tap"]
        self.assertEqual(sent[-1], "view_switch")
        self.assertEqual([n for n in sent if n != "seen"], ["row_open", "past_toggle", "view_switch"])
        self.assertEqual(sent.count("seen"), 5, "what was seen while waiting is sent too, once per section")

    def test_a_broken_umami_never_breaks_the_page(self):
        plan = r"""[
          ["a tap", function(){tap('.seg [data-v="peacock"]')}, function(){return d.body.classList.contains("pkview")}, function(){return d.body.classList.contains("pkview")}]
        ]"""
        got = draw.draw(FOLDER, NOW, start="/", taps=taps(plan, umami='window.umami={track:function(){throw new Error("umami is down")}};'),
                        flags=TALL, real=REAL)
        self.assertEqual(got["steps"][0]["note"], "true", "the view still changed")


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Analytics(unittest.TestCase):
    """N07 in a browser: which scripts the page adds, by hostname. Nothing is fetched from either service."""

    def added(self, host, before=""):
        got = draw.draw(FOLDER, NOW, start="/", taps=SCRIPTS.replace("__BEFORE__", before), budget=4000, host=host)
        self.assertEqual(got["host"], host)
        return [s for s in got["added"] if "/assets/" not in s["src"]]

    def test_the_live_hostname_loads_both_with_the_exact_ids(self):
        for host in ("clubhousetonight.com", "www.clubhousetonight.com"):
            with self.subTest(host):
                cf, um = sorted(self.added(host), key=lambda s: s["src"], reverse=True)
                self.assertEqual(cf["src"], "https://static.cloudflareinsights.com/beacon.min.js")
                self.assertEqual(json.loads(cf["cf"]), {"token": output.CF_TOKEN})
                self.assertEqual(um["src"], "https://cloud.umami.is/script.js")
                self.assertEqual(um["id"], output.UMAMI_ID)
                self.assertEqual(um["domains"], output.DOMAINS)
                self.assertTrue(cf["defer"] and um["defer"])

    def test_a_preview_or_any_other_hostname_loads_neither(self):
        # a Netlify preview's own name ends in .app, which Chrome only opens over https, so a stand-in name is used here
        for host in ("127.0.0.1", "deploy-preview-1--bravo-watch.example.net", output.OLD_HOST, "clubhousetonight.com.example.org"):
            with self.subTest(host):
                self.assertEqual(self.added(host), [])

    def test_the_owner_who_opted_out_loads_neither_even_on_the_live_hostname(self):
        self.assertEqual(self.added("clubhousetonight.com", before='localStorage.setItem("umami.disabled","1");'), [])

    def test_me_in_the_address_opts_out_and_goes_to_the_me_page_without_counting_anything(self):
        with open(os.path.join(FOLDER, "me.html"), "w", encoding="utf-8") as f:
            f.write(ME_PAGE)
        self.addCleanup(os.remove, os.path.join(FOLDER, "me.html"))
        stand_in = 'window.umami={track:function(n){sessionStorage.setItem("sent",(sessionStorage.getItem("sent")||"")+n+",")}};'
        got = draw.draw(FOLDER, NOW, start="/?me", taps="(function(){" + stand_in + "})();", budget=4000, host="clubhousetonight.com")
        self.assertEqual(got, {"path": "/me", "search": "", "off": "1", "sent": None})


if __name__ == "__main__":
    unittest.main()
