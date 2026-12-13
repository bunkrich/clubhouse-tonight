"""Afterglow step 7: the states the canvas drew and the build had not (DESIGN.md 4.5).

    python3 -m unittest tests.test_states

- On now: the row is marked "onair", "On now" takes the time's place, the time stays in the page (parity reads it), and
  the Tonight card's pill says when it ends.
- Aired: on the Tonight card only, a row whose runtime is over is marked "aired" and says "Aired".
- The timeline dims what has aired and carries a tick at the time now; the page's script moves it (data-s, data-z).
- A quiet Tonight card names Bravo, then shows the next new episode as one row and when it lands on Peacock.
- A night a show is off (SKIPS, WWHL.off) gets a dimmed "Off this week" row.
- A holiday names itself in a pill and links the holiday schedule.
- A row not confirmed by Bravo names its source in words ("per TV listings"); the open row says it in a sentence.

Each new line is a v2-only label to the parity run (tests/parity/facts.py), so this file is what holds it to the facts.
The nights are drawn by the real render code from the Dec 8 fixture day. Every made-up show, episode and skip here is a
TEST FIXTURE: none of it is real, and none of it is ever published. Needs node only.
"""
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import fixture_home  # noqa: E402
from src.checks import dom, page_facts  # noqa: E402

DATA = os.path.dirname(fixture_home.data_file("day-dec08"))
NIGHT, NEXT = "2026-12-08", "2026-12-09"
at = lambda clock, day=NIGHT: "%sT%s:00-05:00" % (day, clock)
ms = lambda iso: int(subprocess.run(["node", "-e", "process.stdout.write(String(Date.parse(process.argv[1])))", iso], capture_output=True, text=True).stdout)

# TEST FIXTURE rows: [date, time, show, line, status, summary, Peacock, link, minutes]
ep = lambda time, show, st="ok", night=NIGHT, minutes=None, peacock=None: [night, time, show, "S1 E1 · Made Up", st, "", peacock, "", minutes]

NODE = r"""
const path = require("path"), [repo, datajs, ask] = process.argv.slice(1), q = JSON.parse(ask);
const loader = require(path.join(repo, "src/data/loader.js")), looks = require(path.join(repo, "src/build/looks.js")), R = require(path.join(repo, "src/render/schedule.js"));
const D = JSON.parse(JSON.stringify(loader.data(datajs)));
if (q.eps) { const n = new Set(q.nights.concat(q.eps.map(e => e[0]))); D.EPISODES = D.EPISODES.filter(e => !n.has(e[0])).concat(q.eps); }
for (const [d, v] of Object.entries(q.ww || {})) { if (v) D.WWHL.airings[d] = v; else { delete D.WWHL.airings[d]; delete (D.WWHL.guests || {})[d]; } }
if (q.guests) Object.assign(D.WWHL.guests, q.guests);
if (q.skips) D.SKIPS = q.skips;
if (q.off) D.WWHL.off = q.off;
if (q.listed) D.LISTED_THROUGH = q.listed;
D.SHOWS = looks.shows(D.SHOWS);
const S = R.schedule(D, []), now = Date.parse(q.at);
process.stdout.write(JSON.stringify({ days: S.days(now, q.view || "bravo", false), soon: S.soon(now) }));
"""
_seen = {}


def drawn(clock, day=NIGHT, eps=None, nights=(NIGHT,), ww=None, **kw):
    ask = dict(at=at(clock, day), eps=eps, nights=list(nights), ww=ww, **kw)
    key = json.dumps(ask, sort_keys=True)
    if key not in _seen:
        r = subprocess.run(["node", "-e", NODE, ROOT, DATA, key], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError("the night could not be drawn: " + r.stderr.strip()[-400:])
        got = json.loads(r.stdout)
        got["dom"] = dom.parse('<main><div id="days">%s</div></main>' % got["days"])
        _seen[key] = got
    return _seen[key]


def card(got, night=NIGHT):
    return [c for c in got["dom"].all(".day") if c.get("data-date") == night][0]


def classes(n):
    return (n.get("class") or "").split()


TWO = [ep("20:00", "RHOSLC", minutes=60), ep("21:00", "Southern Charm", minutes=60)]
NO_WWHL = {NIGHT: None}


class OnNowAndAired(unittest.TestCase):
    def rows(self, clock, day=NIGHT, night=NIGHT):
        c = card(drawn(clock, day, eps=TWO, ww=NO_WWHL), night)
        return [(r.one('[data-fact="show"]').text, classes(r)) for r in c.all(".row")]

    def test_before_the_night_no_row_has_a_state(self):
        self.assertEqual(self.rows("15:00"), [("RHOSLC", ["row"]), ("Southern Charm", ["row"])])

    def test_the_show_on_the_air_is_marked_and_the_one_before_it_has_aired(self):
        self.assertEqual(self.rows("21:10"), [("RHOSLC", ["row", "aired"]), ("Southern Charm", ["row", "onair"])])
        c = card(drawn("21:10", eps=TWO, ww=NO_WWHL))
        on, done = c.one(".row.onair"), c.one(".row.aired")
        self.assertEqual(on.one('[data-fact="onnow"]').text, "On now")
        self.assertEqual(done.one(".ai").text, "Aired")
        self.assertEqual([r.one('[data-fact="time"]').text for r in (done, on)], ["8:00 PM", "9:00 PM"], "the time stays for parity and screen readers")
        self.assertIn("w", classes(on.one(".tm")), "a word in the time column is centred")

    def test_after_the_night_both_have_aired_and_the_pill_says_nothing(self):
        got = drawn("23:00", eps=TWO, ww=NO_WWHL)
        self.assertEqual([x[1] for x in self.rows("23:00")], [["row", "aired"], ["row", "aired"]])
        self.assertEqual(got["soon"], "")

    def test_only_the_tonight_card_says_aired(self):
        """The next morning, before 6 AM, last night is still tonight; once the TV day turns, the card is Last night, and its rows have no state."""
        self.assertEqual([x[1] for x in self.rows("02:00", NEXT)], [["row", "aired"], ["row", "aired"]])
        past = drawn("12:00", NEXT, eps=TWO, ww=NO_WWHL)
        self.assertEqual(past["dom"].all(".row.aired"), [])

    def test_the_pill_says_when_it_ends(self):
        self.assertEqual(drawn("20:30", eps=TWO, ww=NO_WWHL)["soon"], "On now · until 9:00 PM")
        long = [ep("20:00", "RHOSLC", minutes=135)]
        self.assertEqual(drawn("21:00", eps=long, ww=NO_WWHL)["soon"], "On now · until 10:15 PM")


class TheTimeline(unittest.TestCase):
    def tl(self, clock):
        return card(drawn(clock, eps=TWO, ww=NO_WWHL)).one(".tl")

    def test_it_spans_the_night_from_the_first_start_to_the_last_end(self):
        t = self.tl("15:00")
        self.assertEqual(int(t.get("data-s")), ms(at("20:00")))
        self.assertEqual(int(t.get("data-z")), ms(at("22:00")))

    def test_the_tick_shows_only_while_the_night_is_on(self):
        self.assertEqual((classes(self.tl("15:00")), self.tl("15:00").get("style")), (["tl"], "--now:0%"))
        self.assertEqual((classes(self.tl("21:00")), self.tl("21:00").get("style")), (["tl", "go"], "--now:50%"))
        self.assertEqual((classes(self.tl("23:00")), self.tl("23:00").get("style")), (["tl"], "--now:100%"), "all of it has aired: dimmed, no tick")


class TheQuietCard(unittest.TestCase):
    def quiet(self, eps=(), **kw):
        later = [ep("20:00", "RHOP", night="2026-12-10")] + list(eps)
        return card(drawn("15:00", eps=later, nights=(NIGHT, "2026-12-09", "2026-12-10"), ww={NIGHT: None, "2026-12-09": None, "2026-12-10": None}, **kw))

    def test_it_names_bravo_and_shows_the_next_new_episode(self):
        c = self.quiet()
        self.assertEqual(c.one('[data-fact="quiet"]').text, "Nothing new on Bravo tonight")
        self.assertEqual(c.one(".nx").text, "Next new episode")
        r = c.one(".row.nxt")
        self.assertEqual(r.one("b").text, "RHOP")
        self.assertIn("Thu", r.one(".tm").text, "the day it airs sits under the time")
        self.assertEqual(c.one(".pkl").text, "Lands on Peacock Fri at 6 AM")

    def test_the_next_row_carries_no_tag(self):
        """Its facts belong to its own night's card; here they are a v2-only label, so parity does not count them twice."""
        r = self.quiet().one(".row.nxt")
        self.assertEqual([n for n in r.walk(False) if n.get("data-fact") is not None or n.get("data-facts") is not None], [])

    def test_a_reported_next_episode_gets_no_peacock_line(self):
        c = card(drawn("15:00", eps=[ep("20:00", "RHOP", st="rep", night="2026-12-10")], nights=(NIGHT, "2026-12-09", "2026-12-10"), ww={NIGHT: None, "2026-12-09": None, "2026-12-10": None}))
        self.assertEqual(c.all(".pkl"), [])
        self.assertEqual(c.one(".row.nxt .src").text, "per press reports")

    def test_the_quiet_card_has_no_ring_and_no_glow(self):
        self.assertNotIn("glow", classes(self.quiet()))


class OffAndHolidays(unittest.TestCase):
    def test_a_skipped_night_gets_an_off_row_with_no_tag(self):
        skips = [[NIGHT, "Southern Charm", "Holiday: no new episode tonight"]]
        c = card(drawn("15:00", eps=[ep("20:00", "RHOSLC")], ww=NO_WWHL, skips=skips))
        off = c.one(".row.off")
        self.assertEqual(off.one("small").text, "Off this week")
        self.assertEqual(off.one("b").text, "Southern Charm")
        self.assertEqual(off.one(".et").text, "no new episode tonight", "the reason, without its label")
        self.assertIsNone(off.get("data-facts"))

    def test_wwhl_off_keeps_its_facts(self):
        off = [[NIGHT, NIGHT, "Off for the holiday · back next week", "ok"]]
        c = card(drawn("15:00", eps=[ep("20:00", "RHOSLC")], ww=NO_WWHL, off=off))
        r = c.one(".row.off")
        self.assertEqual(r.get("data-facts"), "off")
        self.assertEqual(r.one('[data-fact="text"]').text, "Off for the holiday")
        self.assertEqual(r.one('[data-fact="status"]').text, "Confirmed")
        self.assertIn("sr", classes(r.one('[data-fact="status"]')), "a confirmed row carries no visible tag")

    def test_a_holiday_names_itself_and_links_the_holiday_page(self):
        c = card(drawn("15:00", "2026-12-24", eps=[], nights=("2026-12-24",), ww={"2026-12-24": None}, listed="2026-12-31"), "2026-12-24")
        self.assertEqual(c.one(".tp.hol").text, "Christmas Eve")
        self.assertEqual(c.one(".hl a").get("href"), "/holiday-schedule")
        self.assertEqual(card(drawn("15:00", eps=TWO, ww=NO_WWHL)).all(".hl"), [], "an ordinary night has neither")


class SourcesInWords(unittest.TestCase):
    def row(self, st):
        c = card(drawn("15:00", eps=[ep("20:00", "RHOSLC", st=st)], ww=NO_WWHL))
        return c.one(".row")

    def test_a_confirmed_row_carries_no_tag(self):
        r = self.row("ok")
        self.assertEqual(r.all(".src"), [])
        self.assertEqual(r.all(".why"), [])

    def test_an_unconfirmed_row_names_its_source_in_words(self):
        for st, words in (("li", "per TV listings"), ("rep", "per press reports"), ("chk", "sources disagree")):
            r = self.row(st)
            self.assertEqual(r.one(".what .src").text, words)
            self.assertEqual(r.one(".what .src").get("data-fact"), "status")
            self.assertEqual(r.all(".what .st"), [], "no badge")
            self.assertEqual(r.one(".why a").get("href"), "#s-src", "the open row says it in full and links the sources")

    def test_parity_reads_the_words_as_the_pill(self):
        for v2, v1 in (("per TV listings", "Listing"), ("per press reports", "Reported"), ("sources disagree", "Unconfirmed"),
                       ("Guests per TV listings", "Source: Guests: Listing"), ("Guest sources disagree", "Guests: Unconfirmed")):
            self.assertEqual(page_facts.say("x/status", v2), page_facts.say("x/status", v1), v2)


class TheStylesheet(unittest.TestCase):
    CSS = open(os.path.join(ROOT, "src/ui/home.css"), encoding="utf-8").read()

    def test_the_states_are_drawn(self):
        for rule in (r"\.row:is\(\.onair,\.aired\) \.tm>\[data-fact=time\]\{position:absolute", r"\.glow:has\(\.row\.onair\)::before\{opacity:1\}",
                     r"\.row\.aired \.si,\.row\.aired>button::before\{opacity:\.45\}", r"\.tl\.go \.tb::before\{",
                     r"@media \(prefers-reduced-transparency:reduce\)\{:root\{--rbase:var\(--solid\)"):
            self.assertRegex(self.CSS, rule)

    def test_a_quiet_card_fits_what_it_holds(self):
        """Brent, polish pass (D-40): a night with nothing new is only as tall as what it says. It used to keep a
        two-show card's height (398 px) so the day strip stayed put, which left an empty patch at its foot."""
        self.assertNotRegex(self.CSS, r"\.day\.now:not\(\.glow\)\{min-height")

    def test_no_state_name_clashes_with_the_on_now_word(self):
        """.on is the small "On now" word; a row on the air is .onair, so the word's dot never lands on the row."""
        self.assertNotRegex(self.CSS, r"\.row\.on\b(?!air)")


if __name__ == "__main__":
    unittest.main()
