"""The Tonight card and the day strip (Afterglow step 3, D-31). DESIGN.md 4.5 is the rule; this file holds the page to it.

    python3 -m unittest tests.test_tonight

The card: the date line above a 31 px heading, a pill that counts down to the first show, a timeline, a line that says
when the night lands on Peacock, a ring and a glow in the colours of the shows on it. The strip: one tile per day.
Every new line is worked out from facts the rows already state (air times, runtimes, Peacock drops), and the tests
below compare each one with those facts: the parity run lists them as v2-only labels, so this file is what holds them.

The nights are drawn by the real render code (src/render/schedule.js) from the Dec 8 fixture day, with made-up
episodes on top where a test needs a busy, an early, a quiet or a late night. Every made-up show and episode here is
a TEST FIXTURE: none of it is real, and none of it is ever published.
The browser tests (class InABrowser) need headless Chrome; the rest need only node.
"""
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
from src.checks import dom  # noqa: E402
import test_rows  # noqa: E402  (its made-up busy night, and the iframe a browser test measures a phone's width in)

NOW = fixture_home.NOW                     # Tue Dec 8, 2026, 3:00 PM ET
NIGHT, NEXT = "2026-12-08", "2026-12-09"
DATA = os.path.dirname(fixture_home.data_file("day-dec08"))
HAVE_CHROME = draw.browser() is not None
at = lambda clock, day=NIGHT: "%sT%s:00-05:00" % (day, clock)

# TEST FIXTURE rows: [date, time, show, line, status, summary, Peacock, link, minutes]
ep = lambda time, show, peacock=None, minutes=None, night=NIGHT: [night, time, show, "S1 E1 · Made Up", "ok", "", peacock, "", minutes]
NO_WWHL = {NIGHT: None}                    # takes WWHL off the made-up night, so the night is only what the test put there

NODE = r"""
const path = require("path"), [repo, datajs, ask] = process.argv.slice(1), q = JSON.parse(ask);
const loader = require(path.join(repo, "src/data/loader.js")), looks = require(path.join(repo, "src/build/looks.js")), R = require(path.join(repo, "src/render/schedule.js"));
const D = JSON.parse(JSON.stringify(loader.data(datajs)));
if (q.eps) { const n = new Set([q.night].concat(q.eps.map(e => e[0]))); D.EPISODES = D.EPISODES.filter(e => !n.has(e[0])).concat(q.eps); }
for (const [d, v] of Object.entries(q.ww || {})) { if (v) D.WWHL.airings[d] = v; else { delete D.WWHL.airings[d]; delete (D.WWHL.guests || {})[d]; } }
if (q.as) D.AFTERSHOWS = q.as;
D.SHOWS = looks.shows(D.SHOWS);
const S = R.schedule(D, []), out = { shows: D.SHOWS };
for (const [k, t] of Object.entries(q.at)) { const now = Date.parse(t); out[k] = { days: S.days(now, q.view || "bravo", !!q.past), soon: S.soon(now), sig: S.sig(now) }; }
process.stdout.write(JSON.stringify(out));
"""
_seen = {}


def drawn(at_=None, eps=None, ww=None, aftershows=None, view="bravo", past=False):
    """The week as the render code draws it, at each moment asked for: {name: {days: Node, soon, sig}}, plus the shows' colours."""
    ask = {"at": at_ or {"now": NOW}, "eps": eps, "ww": ww, "as": aftershows, "view": view, "past": past, "night": NIGHT}
    key = json.dumps(ask, sort_keys=True)
    if key not in _seen:
        r = subprocess.run(["node", "-e", NODE, ROOT, DATA, key], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError("the night could not be drawn: " + r.stderr.strip()[-400:])
        got = json.loads(r.stdout)
        for k, v in got.items():
            if k != "shows":
                v["html"] = v["days"]
                v["days"] = dom.parse('<main><div id="days">%s</div></main>' % v["days"])
        _seen[key] = got
    return _seen[key]


def one(**kw):
    return drawn(**kw)["now"]


def card(seen, night=NIGHT):
    return [c for c in seen["days"].all(".day") if c.get("data-date") == night][0]


def classes(node):
    return (node.get("class") or "").split()


def style(node):
    return dict(p.split(":", 1) for p in (node.get("style") or "").split(";") if ":" in p)


def tiles(seen):
    return seen["days"].one(".strip").all(".dt")


def names(c):
    """The shows on a card, in its rows' order, each once ("RHONY After Show" is RHONY's row)."""
    out = []
    for r in c.all(".row"):
        n = r.one('[data-fact="show"]').text.replace(" After Show", "")
        if n not in out:
            out.append(n)
    return out


BUSY = test_rows.BUSY                      # 6 made-up shows on one night
QUIET = dict(eps=[], ww=NO_WWHL)


class TheCard(unittest.TestCase):
    def test_tonight_wears_the_colours_of_its_first_and_last_show(self):
        got = drawn()
        c, shows = card(got["now"]), got["shows"]
        self.assertEqual(names(c), ["RHONY", "WWHL"])
        self.assertEqual(classes(c)[:4], ["day", "card", "now", "glow"])
        s = style(c)
        self.assertEqual((s["--a1"], s["--a2"]), (shows["RHONY"][1], shows["WWHL"][1]), "light: each show's everyday colour")
        self.assertEqual((s["--b1"], s["--b2"]), (shows["RHONY"][5] or shows["RHONY"][1], shows["WWHL"][5] or shows["WWHL"][1]), "dark: its neon colour where it has one")

    def test_a_shows_neon_colour_is_the_one_dark_draws(self):
        got = drawn(eps=[ep("20:00", "RHOSLC"), ep("21:00", "Southern Charm")], ww=NO_WWHL)
        s, shows = style(card(got["now"])), got["shows"]
        self.assertTrue(shows["RHOSLC"][5] and shows["Southern Charm"][5], "both made-up rows are shows with a neon colour")
        self.assertEqual((s["--a1"], s["--a2"]), (shows["RHOSLC"][1], shows["Southern Charm"][1]))
        self.assertEqual((s["--b1"], s["--b2"]), (shows["RHOSLC"][5], shows["Southern Charm"][5]))
        self.assertEqual(s["--ring"], ",".join([shows["RHOSLC"][5], shows["Southern Charm"][5], shows["RHOSLC"][5]]))

    def test_the_ring_carries_every_show_and_the_glow_only_the_first_and_last(self):
        got = drawn(eps=BUSY)
        c, shows = card(got["now"]), got["shows"]
        on = names(c)
        self.assertGreaterEqual(len(on), 6)
        dark = lambda n: (shows.get(n) or [0, "#7b6be0", 0, 0, 0, ""])[5] or (shows.get(n) or [0, "#7b6be0"])[1]
        s = style(c)
        self.assertEqual(s["--ring"].split(","), [dark(n) for n in on] + [dark(on[0])], "every show's colour, and back to the first")
        self.assertEqual((s["--b1"], s["--b2"]), (dark(on[0]), dark(on[-1])))
        self.assertNotIn("big", classes(c), "4 or more shows keep the short row")

    def test_one_show_still_gives_the_ring_two_colours_to_turn_through(self):
        got = drawn(eps=[ep("20:00", "RHOSLC")], ww=NO_WWHL)
        s, slc = style(card(got["now"])), got["shows"]["RHOSLC"]
        self.assertEqual(s["--ring"].split(","), [slc[5], slc[2], slc[5]], "its bright colour, its deep colour, and back")
        self.assertEqual(s["--b1"], s["--b2"])

    def test_the_card_holds_its_parts_in_one_order(self):
        c = card(one())
        kinds = [(k.tag, classes(k)[:1]) for k in c.kids if getattr(k, "tag", None)]
        rows = [k for k in kinds if k == ("div", ["row"])]
        self.assertEqual(kinds, [("header", [])] + rows + [("div", ["tl"]), ("p", ["pkl"]), ("span", ["tg"])])
        head = [(k.tag, classes(k)[:1]) for k in c.one("header").kids if getattr(k, "tag", None)]
        self.assertEqual(head, [("h2", []), ("span", ["date"]), ("span", ["tp"])], "the pill comes last in the heading")

    def test_the_words_main_has_are_unchanged(self):
        c = card(one())
        self.assertEqual(c.one('[data-fact="label"]').text, "Tonight")
        self.assertEqual(c.one('[data-fact="date"]').text, "Tue, Dec 8 · times ET")

    def test_no_other_night_wears_the_ring_or_the_glow(self):
        for c in one(past=True)["days"].all(".day"):
            if c.get("data-date") != NIGHT:
                self.assertNotIn("glow", classes(c), c.get("data-date"))
                self.assertIsNone(c.get("style"), c.get("data-date"))
                self.assertEqual([k for k in c.walk(False) if {"tg", "tp", "tl", "pkl"} & set(classes(k))], [], c.get("data-date"))

    def test_every_card_has_an_address_the_strip_can_jump_to(self):
        for c in one(past=True)["days"].all(".day"):
            self.assertEqual(c.get("id"), "n-" + c.get("data-date"))

    def test_a_quiet_night_is_a_plain_card(self):
        """Step 3: no ring, no glow, 'Tonight' in plain text. Step 7: it names Bravo, then shows the next new episode
        (tests/test_states.py holds that row and its Peacock line); no pill and no timeline."""
        c = card(one(**QUIET))
        self.assertEqual(classes(c), ["day", "card", "now", "none"])
        self.assertIsNone(c.get("style"))
        self.assertEqual([k for k in c.walk(False) if {"tg", "tp", "tl"} & set(classes(k))], [])
        self.assertEqual(c.one('[data-fact="quiet"]').text, "Nothing new on Bravo tonight")
        self.assertEqual(len(c.all(".row.nxt")), 1)

    def test_the_peacock_view_wears_the_colours_of_todays_drops_and_adds_no_new_line(self):
        got = drawn(view="peacock")
        c, shows = card(got["now"]), got["shows"]
        on = names(c)
        self.assertGreater(len(on), 0, "the fixture day has drops on Peacock")
        self.assertIn("glow", classes(c))
        self.assertEqual(style(c)["--a1"], shows[on[0]][1])
        self.assertEqual(style(c)["--a2"], shows[on[-1]][1])
        self.assertEqual([k for k in c.walk(False) if {"tp", "tl", "pkl"} & set(classes(k))], [], "the pill, the timeline and the Peacock line are about tonight on Bravo")


class ThePill(unittest.TestCase):
    """'Starts in 20 min'. The words come from the rows' own air times and the 'On now' rule; nothing else."""

    def soon(self, clock, day=NIGHT, **kw):
        return drawn(at_={"now": at(clock, day)}, **kw)["now"]["soon"]

    def test_it_counts_down_to_the_first_show(self):
        self.assertEqual(self.soon("15:00"), "Starts in 5 hr")            # RHONY at 8:00 PM
        self.assertEqual(self.soon("17:55"), "Starts in 2 hr 5 min")
        self.assertEqual(self.soon("19:40"), "Starts in 20 min")
        self.assertEqual(self.soon("19:59"), "Starts in 1 min")

    def test_a_part_of_a_minute_counts_as_a_whole_one(self):
        got = drawn(at_={"now": "%sT19:39:30-05:00" % NIGHT})["now"]
        self.assertEqual(got["soon"], "Starts in 21 min")

    def test_it_says_on_now_for_as_long_as_the_row_does(self):
        for clock in ("20:00", "20:30", "21:29"):                         # the fixture's RHONY runs 90 minutes
            got = drawn(at_={"now": at(clock)})["now"]
            self.assertEqual(got["soon"], "On now · until 9:30 PM", clock)   # step 7: the pill says when it ends
            self.assertEqual(len(card(got).all('[data-fact="onnow"]')), 1, clock + ": the row says On now too")
        got = drawn(at_={"now": at("21:30")})["now"]
        self.assertFalse(got["soon"].startswith("On now"))
        self.assertEqual(card(got).all('[data-fact="onnow"]'), [])

    def test_between_two_shows_it_counts_to_the_next_one(self):
        eps = [ep("20:00", "RHOSLC"), ep("22:00", "Southern Charm")]
        self.assertEqual(self.soon("21:30", eps=eps, ww=NO_WWHL), "Next in 30 min")
        self.assertEqual(self.soon("19:00", eps=eps, ww=NO_WWHL), "Starts in 1 hr")

    def test_a_late_night_wwhl_counts_until_it_has_aired(self):
        self.assertEqual(self.soon("23:30"), "Next in 4 hr")              # the fixture's WWHL airs at 3:30 AM
        self.assertEqual(self.soon("03:40", NEXT), "On now · until 4:00 AM")
        self.assertEqual(self.soon("04:05", NEXT), "")

    def test_after_the_last_show_it_says_nothing(self):
        self.assertEqual(self.soon("22:30", eps=[ep("20:00", "RHOSLC")], ww=NO_WWHL), "")

    def test_a_show_with_no_time_gives_it_nothing_to_count_to(self):
        self.assertEqual(self.soon("15:00", eps=[ep("", "RHOSLC")], ww=NO_WWHL), "")

    def test_an_after_show_is_online_so_it_is_not_counted(self):
        self.assertEqual(self.soon("18:30", eps=[ep("19:00", "RHONY", minutes=60)], ww=NO_WWHL), "Starts in 30 min")
        self.assertEqual(self.soon("20:30", eps=[ep("19:00", "RHONY", minutes=60)], ww=NO_WWHL), "",
                         "RHONY has aired; its 9:00 PM After Show is online, not on Bravo's air, so there is nothing left to count to")

    def test_a_quiet_night_has_no_pill(self):
        self.assertEqual(self.soon("15:00", **QUIET), "")

    def test_the_built_page_leaves_the_pill_empty(self):
        """A page with no script, or a copy saved for offline, must never show a count that has gone stale."""
        for clock in ("15:00", "20:10"):
            c = card(drawn(at_={"now": at(clock)})["now"])
            self.assertEqual(c.all(".tp"), [], clock + ": hidden, so not among what the page shows")
            tp = [k for k in c.walk(False) if "tp" in classes(k)]
            self.assertEqual([(k.tag, k.get("id"), k.hidden, k.kids) for k in tp], [("span", "tp", True, [])], clock)


def bars(seen):
    tl = card(seen).one(".tl")
    out = []
    for i in tl.one(".tb").all("i"):
        s = style(i)
        out.append((s["--c1"], float(s["left"].rstrip("%")), float(s["width"].rstrip("%"))))
    return out


def labels(seen):
    return [(k.text, k.get("style")) for k in card(seen).one(".tx").all("span")]


class TheTimeline(unittest.TestCase):
    def test_one_bar_per_airing_before_midnight_as_long_as_its_runtime(self):
        eps = [ep("20:00", "RHOSLC"), ep("21:00", "Southern Charm", minutes=90)]
        got = drawn(eps=eps, ww={NIGHT: [1, NIGHT + " 23:00", "ok"]})
        shows = got["shows"]
        # 8:00 to 11:30 PM is 210 minutes: an hour, 90 minutes, a gap, and WWHL's 30 minutes
        self.assertEqual(bars(got["now"]), [(shows["RHOSLC"][1], 0.0, 28.57), (shows["Southern Charm"][1], 28.57, 42.86), (shows["WWHL"][1], 85.71, 14.29)])

    def test_the_labels_are_the_rows_own_start_times(self):
        eps = [ep("20:00", "RHOSLC"), ep("21:30", "Southern Charm")]
        seen = one(eps=eps, ww={NIGHT: [1, NIGHT + " 23:00", "ok"]})
        self.assertEqual([t for t, _ in labels(seen)], ["8 PM", "9:30", "11"])
        row_times = [r.one('[data-fact="time"]').text for r in card(seen).all(".row")]
        self.assertEqual(row_times, ["8:00 PM", "9:30 PM", "11:00 PM"], "each label is one of these, cut short")

    def test_a_label_too_close_to_the_one_before_is_left_out(self):
        eps = [ep("20:00", "RHOSLC", minutes=15), ep("20:15", "Southern Charm", minutes=180)]
        seen = one(eps=eps, ww=NO_WWHL)
        self.assertEqual(len(bars(seen)), 2)
        self.assertEqual([t for t, _ in labels(seen)], ["8 PM"])

    def test_a_label_near_the_right_edge_is_pinned_to_it(self):
        seen = one(eps=[ep("20:00", "RHOSLC", minutes=180)], ww={NIGHT: [1, NIGHT + " 23:00", "ok"]})
        self.assertEqual(labels(seen), [("8 PM", "left:0%"), ("11", "right:0")])

    def test_a_show_that_runs_into_the_next_one_stops_where_it_starts(self):
        eps = [ep("20:00", "RHOSLC", minutes=120), ep("21:00", "Southern Charm")]
        got = bars(one(eps=eps, ww=NO_WWHL))
        self.assertEqual([(b[1], b[2]) for b in got], [(0.0, 50.0), (50.0, 50.0)])

    def test_an_after_midnight_wwhl_stays_in_its_row(self):
        seen = one()                                                      # the fixture's WWHL airs at 3:30 AM
        self.assertEqual(names(card(seen)), ["RHONY", "WWHL"])
        self.assertEqual(len(bars(seen)), 1)
        self.assertEqual([t for t, _ in labels(seen)], ["8 PM"])

    def test_a_show_with_no_time_and_an_after_show_have_no_bar(self):
        seen = one(eps=[ep("20:00", "RHONY"), ep("", "RHOSLC")], ww=NO_WWHL)
        self.assertEqual(len(card(seen).all(".row")), 3, "RHONY, its After Show and the show with no time")
        self.assertEqual(len(bars(seen)), 1)

    def test_no_timed_show_no_timeline(self):
        self.assertEqual(card(one(eps=[ep("", "RHOSLC")], ww=NO_WWHL)).all(".tl"), [])

    def test_it_is_a_drawing_so_a_screen_reader_skips_it(self):
        self.assertEqual(card(one()).one(".tl").get("aria-hidden"), "true")


PLAIN_AS = [{"show": "RHONY", "title": "RHONY After Show S16", "on": True, "time": "21:00", "pk": False, "url": "https://example.test/", "st": "ok"}]


class ThePeacockLine(unittest.TestCase):
    def line(self, **kw):
        got = card(one(**kw)).all(".pkl")
        return got[0].text if got else None

    def test_it_counts_the_rows_on_the_card(self):
        self.assertEqual(self.line(eps=[ep("20:00", "RHOSLC")], ww=NO_WWHL), "Lands on Peacock tomorrow at 6 AM")
        self.assertEqual(self.line(eps=[ep("20:00", "RHOSLC"), ep("21:00", "Southern Charm")], ww=NO_WWHL), "Both land on Peacock tomorrow at 6 AM")
        self.assertEqual(self.line(), "All 3 land on Peacock tomorrow at 6 AM")

    def test_it_says_what_every_rows_own_peacock_pill_says(self):
        c = card(one())
        pills = [p.text for p in c.all('.row [data-fact="pk"]')]
        self.assertEqual(pills, ["Peacock · Wed 6 AM"] * 3, "the night is Tue Dec 8, so tomorrow is Wed")
        self.assertEqual(len(c.all(".row")), 3)

    def test_one_early_drop_and_the_line_is_left_out(self):
        self.assertIsNone(self.line(eps=[ep("20:00", "RHOSLC"), ep("21:00", "Southern Charm", peacock="2026-12-07")], ww=NO_WWHL))

    def test_one_season_already_streaming_and_the_line_is_left_out(self):
        self.assertIsNone(self.line(eps=[ep("20:00", "RHOSLC"), ep("21:00", "Southern Charm", peacock="streaming")], ww=NO_WWHL))

    def test_an_after_show_with_no_peacock_page_and_the_line_is_left_out(self):
        self.assertIsNone(self.line(eps=[ep("20:00", "RHONY")], ww=NO_WWHL, aftershows=PLAIN_AS))

    def test_a_row_with_no_air_time_and_the_line_is_left_out(self):
        self.assertIsNone(self.line(eps=[ep("20:00", "RHOSLC"), ep("", "Southern Charm")], ww=NO_WWHL))

    def test_an_unconfirmed_row_and_the_line_is_left_out(self):
        for status in ("rep", "chk"):
            shaky = ep("21:00", "Southern Charm")
            shaky[4] = status
            self.assertIsNone(self.line(eps=[ep("20:00", "RHOSLC"), shaky], ww=NO_WWHL), status)
        listed = ep("21:00", "Southern Charm")
        listed[4] = "li"
        self.assertEqual(self.line(eps=[ep("20:00", "RHOSLC"), listed], ww=NO_WWHL), "Both land on Peacock tomorrow at 6 AM", "a TV listing is a source")

    def test_a_quiet_night_says_when_the_next_episode_lands(self):
        """Step 7: the quiet card's Peacock line is about its next new episode (tests/test_states.py checks the day)."""
        self.assertRegex(self.line(**QUIET), r"^Lands on Peacock (Mon|Tue|Wed|Thu|Fri|Sat|Sun) at 6 AM$")

    def test_after_midnight_tomorrow_becomes_this_morning(self):
        got = drawn(at_={"late": at("23:59"), "small": at("00:01", NEXT)})
        self.assertEqual(card(got["late"]).one(".pkl").text, "All 3 land on Peacock tomorrow at 6 AM")
        self.assertEqual(card(got["small"]).one(".pkl").text, "All 3 land on Peacock this morning at 6 AM")
        self.assertNotEqual(got["late"]["sig"], got["small"]["sig"], "the page redraws the Bravo view when this changes")


class TheStrip(unittest.TestCase):
    def test_one_tile_per_day_7_back_and_6_ahead(self):
        t = tiles(one())
        self.assertEqual([x.get("href") for x in t], ["#n-2026-12-%02d" % d for d in range(1, 15)])
        self.assertEqual([i for i, x in enumerate(t) if "old" in classes(x)], list(range(7)))
        self.assertEqual([x.get("aria-current") for x in t], [None] * 7 + ["date"] + [None] * 6)

    def test_the_strip_sits_right_under_the_tonight_card(self):
        kids = [k for k in one(past=True)["days"].one("#days").kids if getattr(k, "tag", None)]
        i = [k.get("data-date") for k in kids].index(NIGHT)
        self.assertEqual((kids[i + 1].tag, classes(kids[i + 1])), ("nav", ["strip"]))
        self.assertEqual(len([k for k in kids if k.tag == "nav"]), 1)

    def test_every_tile_from_today_on_leads_to_a_card_on_the_built_page(self):
        seen = one()
        ids = {c.get("id") for c in seen["days"].all(".day")}
        for x in tiles(seen)[7:]:
            self.assertIn(x.get("href")[1:], ids)
        for x in tiles(seen)[:7]:
            self.assertNotIn(x.get("href")[1:], ids, "an earlier day has no card until Past 7 days is on")
        ids = {c.get("id") for c in one(past=True)["days"].all(".day")}
        for x in tiles(one(past=True)):
            self.assertIn(x.get("href")[1:], ids)

    def test_a_tile_has_a_dot_for_each_show_on_that_days_card(self):
        for view in ("bravo", "peacock"):
            seen = one(view=view, past=True)
            for x in tiles(seen):
                c = card(seen, x.get("href")[3:])
                on, dots = names(c), x.one(".ds").all("i")
                if on:
                    self.assertEqual(len(dots), min(5, len(on)), (view, x.get("href")))
                    self.assertEqual(x.one(".sr").text.split(", ")[-1], "%d show%s" % (len(on), "" if len(on) == 1 else "s"))
                else:
                    self.assertEqual([classes(d) for d in dots], [["no"]] if "Nothing new" in c.one('[data-fact="quiet"]').text else [], (view, x.get("href")))

    def test_a_dot_is_its_shows_colour(self):
        got = drawn(past=True)
        shows = got["shows"]
        for x in tiles(got["now"]):
            on = names(card(got["now"], x.get("href")[3:]))
            self.assertEqual([style(d).get("--c1") for d in x.one(".ds").all("i") if "no" not in classes(d)], [shows[n][1] for n in on[:5]])
            self.assertEqual([style(d).get("--n1", "") for d in x.one(".ds").all("i") if "no" not in classes(d)], [shows[n][5] for n in on[:5]])
            self.assertEqual([style(d).get("--c2") for d in x.one(".ds").all("i") if "no" not in classes(d)], [shows[n][2] for n in on[:5]], "the full dress, like a row")

    def test_a_busy_night_stops_at_5_dots_and_still_says_how_many(self):
        x = tiles(one(eps=BUSY))[7]
        self.assertEqual(len(x.one(".ds").all("i")), 5)
        self.assertRegex(x.one(".sr").text, r", tonight, [67] shows$")

    def test_a_night_with_nothing_new_gets_a_dash(self):
        x = tiles(one(**QUIET))[7]
        self.assertEqual([classes(d) for d in x.one(".ds").all("i")], [["no"]])
        self.assertEqual(x.one(".sr").text, ", tonight, nothing new")
        self.assertNotIn("nl", classes(x))

    def test_a_day_past_the_last_listed_one_is_dashed_and_says_so(self):
        got = drawn(at_={"now": at("15:00", "2026-12-28")})["now"]       # the fixture is listed through a date before this
        last = tiles(got)[-1]
        self.assertIn("nl", classes(last))
        self.assertEqual(last.one(".ds").all("i"), [])
        self.assertEqual(last.one(".sr").text, ", not listed yet")
        self.assertEqual(card(got, last.get("href")[3:]).one('[data-fact="quiet"]').text, "Not listed yet", "the tile and the card say the same")

    def test_a_tile_shows_the_weekday_and_the_day_of_the_month(self):
        t = tiles(one())
        self.assertEqual([(x.all("span")[0].text, x.one("b").text) for x in t[6:9]], [("Mon", "7"), ("Tue", "8"), ("Wed", "9")])

    def test_todays_tile_wears_tonights_colours_and_no_ring(self):
        seen = one()
        today, c = tiles(seen)[7], style(card(seen))
        self.assertEqual(style(today), {k: c[k] for k in ("--a1", "--a2", "--b1", "--b2")})
        self.assertEqual(today.one(".sr").text, ", tonight, 2 shows")
        self.assertIsNone(tiles(one(**QUIET))[7].get("style"), "a quiet night: a plain tile")
        self.assertEqual(tiles(one(view="peacock"))[7].one(".sr").text.split(", ")[1], "today")

    def test_the_dots_are_a_drawing_and_the_count_is_said_in_words(self):
        for x in tiles(one()):
            self.assertEqual(x.one(".ds").get("aria-hidden"), "true")
            self.assertIsNone(x.get("aria-label"), "the tile's name is its own words, so what is seen and what is read match")
        self.assertEqual(one()["days"].one(".strip").get("aria-label"), "Jump to a night")
        self.assertEqual(one(view="peacock")["days"].one(".strip").get("aria-label"), "Jump to a day")


class TheStyles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        read = lambda *p: open(os.path.join(ROOT, *p), encoding="utf-8").read()
        cls.css, cls.motion, cls.page, cls.js = read("src", "ui", "home.css"), read("src", "ui", "motion.css"), read("src", "pages", "home.html"), read("src", "ui", "home.js")
        cls.dark = "".join(re.findall(r"@media \(prefers-color-scheme:dark\)\{(.*?)\n\}", cls.css, re.S))

    def test_the_ring_is_drawn_in_dark_only(self):
        self.assertIn(".glow::before{display:none;", self.css)
        self.assertIn(".glow::before{display:block}", self.dark)
        self.assertIn("background:conic-gradient(from var(--spin,0deg),var(--ring))", self.css)

    def test_the_glow_pulses_in_dark_only(self):
        self.assertIn(".tg{animation:tglow 3.8s ease-in-out infinite alternate}", self.dark)
        self.assertEqual(self.css.count("animation:tglow"), 1)

    def test_reduced_motion_stops_the_ring_and_the_pulse(self):
        """The switch is the last motion rule in /assets/site.css. It is !important and the homepage's own styles (home.css,
        loaded after it since Afterglow step 4) never are, so it still takes every animation."""
        self.assertIn("@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important;scroll-behavior:auto!important}}", self.motion)
        self.assertNotIn("!important", self.css)
        self.assertIn('behavior: reduce ? "auto" : "smooth"', self.js)

    def test_the_old_ring_of_cyan_violet_and_pink_is_gone(self):
        for old in ("#ff4fae", "--now1", "var(--fill1),var(--fill2)"):
            self.assertNotIn(old, self.css[:self.css.index(".live-tag{")], old)

    def test_the_heading_is_plain_on_a_quiet_night_and_gold_in_the_peacock_view(self):
        self.assertIn(".day.now h2 .dn{color:var(--ink)}", self.css)
        self.assertIn(".glow h2 .dn{background:linear-gradient(95deg,var(--h1),var(--h2));", self.css)
        self.assertIn(".pkview .glow h2 .dn{background:none;-webkit-text-fill-color:currentColor;color:var(--gold-text)}", self.css)

    def test_from_1440_the_seven_cards_are_the_strip(self):
        wide = self.css[self.css.index("@media (min-width:1440px){"):]
        self.assertIn(".strip{display:none}", wide)
        self.assertNotIn(".strip{display:none}", self.css[:self.css.index("@media (min-width:1440px){")])

    def test_on_a_wide_screen_the_empty_pill_keeps_its_place(self):
        """There the pill has a line of its own under the heading. If it took no room until the script filled it, the card would grow and push the page down."""
        wide = self.css[self.css.index("@media (min-width:1440px){"):]
        self.assertIn(".tp[hidden]{display:block;visibility:hidden}", wide)
        self.assertIn(".tp{min-height:28px;", self.css)

    def test_nothing_new_on_the_card_or_the_strip_is_smaller_than_11_px(self):
        part = self.css[self.css.index("the Tonight card"):self.css.index(".live-tag{")]
        sizes = [float(x) for x in re.findall(r"font(?:-size)?:[^;}]*?(\d+(?:\.\d+)?)px", part)]
        self.assertGreater(len(sizes), 5)
        self.assertGreaterEqual(min(sizes), 11)

    def test_with_no_script_the_earlier_days_are_not_offered(self):
        """Their cards are drawn by the script (Past 7 days), so with JavaScript off those tiles would lead nowhere."""
        style = re.search(r"<noscript><style>([^<]*)</style></noscript>", self.page).group(1)
        hidden = [sel for sels, body in re.findall(r"([^{}]+)\{([^{}]*)\}", style) if body.strip() == "display:none" for sel in sels.split(",")]
        self.assertIn(".old", hidden)


# ------------------------------------------------------------------------------------------------- in a browser
MEASURE = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document,c=D.querySelector("#days .day.now"),cs=W.getComputedStyle(c);
  function px(v){return Math.round(parseFloat(v)*10)/10}
  function box(s){var e=c.querySelector(s);if(!e)return null;var r=e.getBoundingClientRect(),k=c.getBoundingClientRect();return {x:px(r.left-k.left),y:px(r.top-k.top),w:px(r.width),h:px(r.height)}}
  var dn=c.querySelector(".dn"),ds=W.getComputedStyle(dn),tp=c.querySelector(".tp"),tg=c.querySelector(".tg"),ring=W.getComputedStyle(c,"::before"),
      st=D.querySelector(".strip"),cur=st.querySelector("[aria-current]"),sr=st.getBoundingClientRect(),cr=cur.getBoundingClientRect(),first=c.querySelector(".what b"),
      a=D.activeElement;
  return JSON.stringify({w:W.innerWidth,dark:W.matchMedia("(prefers-color-scheme: dark)").matches,still:W.matchMedia("(prefers-reduced-motion: reduce)").matches,
    sideways:D.documentElement.scrollWidth>W.innerWidth,radius:px(cs.borderTopLeftRadius),
    date:box(".date"),h2:box("h2"),tl:box(".tl"),pkl:box(".pkl"),name:first?px(first.getBoundingClientRect().left-c.getBoundingClientRect().left):null,
    head:[px(ds.fontSize),ds.fontWeight,ds.backgroundImage.slice(0,15),ds.color],
    pill:tp?[tp.textContent,tp.hidden,W.getComputedStyle(tp).display]:null,
    ring:[ring.content,ring.display,ring.animationName,ring.backgroundImage.slice(0,14)],glow:tg?[W.getComputedStyle(tg).animationName,W.getComputedStyle(tg).boxShadow!=="none"]:null,
    strip:{show:W.getComputedStyle(st).display,tiles:st.querySelectorAll(".dt").length,off:px((cr.left+cr.width/2)-(sr.left+sr.width/2)),tile:[px(cr.width),px(cr.height)],
      small:Math.min.apply(null,[].map.call(st.querySelectorAll(".dt>span:first-child,.dt b"),function(e){return parseFloat(W.getComputedStyle(e).fontSize)}))},
    cards:D.querySelectorAll("#days .day").length,pastB:D.getElementById("pastB").textContent.trim(),
    focus:a&&a.id||"",top:a&&a.id?px(a.getBoundingClientRect().top):null,scrolled:px(W.scrollY)})}"""
TAP = """function(){if(top!==window)return;d.getElementById("fr").contentDocument.querySelector('.strip [href="#n-%s"]').click()}"""
# the card has the focus and the smooth scroll has brought it to the top, under the bar
ARRIVED = """function(){var D=d.getElementById("fr").contentDocument,a=D.activeElement;return a&&a.id==="n-%s"&&a.getBoundingClientRect().top<200}"""
QUIET_NODE = """
const path = require("path"), [repo, root, night] = process.argv.slice(1);
const loader = require(path.join(repo, "src/data/loader.js")), real = loader.data;
loader.data = r => { const d = JSON.parse(JSON.stringify(real(r))); d.EPISODES = d.EPISODES.filter(e => e[0] !== night); delete d.WWHL.airings[night]; delete (d.WWHL.guests || {})[night]; return d; };
process.stdout.write(require(path.join(repo, "src/build/home.js")).render({ root, build: "abcdefabcdef", desc: "A test page.", seo: "A test page for search.", pages: [] }));
"""


def setUpModule():
    global FOLDERS
    FOLDERS = {}
    if not HAVE_CHROME:
        return
    home = fixture_home.build()
    FOLDERS["real"] = home
    r = subprocess.run(["node", "-e", QUIET_NODE, ROOT, home, NIGHT], capture_output=True, text=True, env=dict(os.environ, CT_NOW=NOW), timeout=60)
    if r.returncode or "</html>" not in r.stdout:
        raise AssertionError("the quiet page could not be drawn: " + r.stderr.strip()[-400:])
    for name, page in (("quiet", r.stdout), ("busy", test_rows.made_up(home, BUSY))):   # a folder each: the page a browser opens is index.html
        FOLDERS[name] = home + "-" + name
        shutil.copytree(home, FOLDERS[name])
        with open(os.path.join(FOLDERS[name], "index.html"), "w", encoding="utf-8") as f:
            f.write(page)


def tearDownModule():
    for folder in FOLDERS.values():
        shutil.rmtree(folder, ignore_errors=True)


DARK, STILL = "--blink-settings=preferredColorScheme=0", "--force-prefers-reduced-motion"


@unittest.skipUnless(HAVE_CHROME, "the browser tests need headless Chrome")
class InABrowser(unittest.TestCase):
    """The card and the strip as a browser draws them, at a phone's width unless the test says otherwise."""
    seen = {}

    def look(self, page="real", width=430, flags=(), tap=None, now=NOW):
        key = (page, width, flags, tap, now)
        if key not in self.seen:
            more = ', ["tapped", %s, %s, %s]' % (TAP % tap, MEASURE, ARRIVED % tap) if tap else ""
            plan = '[["loaded", %s, %s, %s]%s]' % (test_rows.FRAME % (width, "/"), MEASURE, test_rows.READY if page != "quiet" else READY_QUIET, more)
            got = draw.draw(FOLDERS[page], now, start="/", taps=draw.steps(plan), budget=9000, flags=flags)
            self.seen[key] = {k: json.loads(v) for k, v in draw.notes(got).items()}
        return self.seen[key]

    def test_the_date_line_sits_above_a_31_px_heading(self):
        s = self.look()["loaded"]
        self.assertEqual(s["w"], 430)
        self.assertLess(s["date"]["y"] + s["date"]["h"], s["h2"]["y"] + 1)
        self.assertEqual(s["head"][:2], [31, "800"])
        self.assertEqual(s["radius"], 30)
        self.assertFalse(s["sideways"])

    def test_everything_on_the_card_starts_17_px_in(self):
        s = self.look()["loaded"]
        self.assertEqual([s["date"]["x"], s["h2"]["x"], s["tl"]["x"], s["pkl"]["x"]], [18, 18, 18, 18], "17 px and the card's 1 px edge")
        self.assertEqual(s["name"] > 0, True)

    def test_the_pill_is_filled_in_by_the_page(self):
        s = self.look()["loaded"]
        self.assertEqual(s["pill"][:2], ["Starts in 5 hr", False])        # 3:00 PM, and RHONY is on at 8:00 PM
        s = self.look(now=at("20:10"))["loaded"]
        self.assertEqual(s["pill"][:2], ["On now · until 9:30 PM", False])
        s = self.look(now=at("04:30", NEXT))["loaded"]
        self.assertEqual(s["pill"][1:], [True, "none"], "nothing left to count to: the pill is hidden")

    def test_light_has_no_ring_and_a_still_glow(self):
        s = self.look()["loaded"]
        self.assertFalse(s["dark"])
        self.assertEqual(s["ring"][1], "none")
        self.assertEqual(s["glow"], ["none", True])
        self.assertEqual(s["head"][2], "linear-gradient", "pink to violet, as before")

    def test_dark_has_the_ring_and_a_pulse(self):
        s = self.look(flags=(DARK,))["loaded"]
        self.assertTrue(s["dark"], "the browser was asked for dark mode")
        self.assertEqual(s["ring"][1:], ["block", "lkring", "conic-gradient"])
        self.assertEqual(s["glow"], ["tglow", True])

    def test_reduced_motion_stops_both(self):
        s = self.look(flags=(DARK, STILL))["loaded"]
        self.assertTrue(s["dark"] and s["still"], "the browser was asked for dark mode and reduced motion")
        self.assertEqual(s["ring"][1:3], ["block", "none"], "the ring is still drawn; it does not turn")
        self.assertEqual(s["glow"], ["none", True])

    def test_a_quiet_night_has_no_ring_no_glow_and_a_plain_heading(self):
        for flags in ((), (DARK,)):
            s = self.look("quiet", flags=flags)["loaded"]
            self.assertEqual(s["ring"][0], "none", "no ::before at all")
            self.assertIsNone(s["glow"])
            self.assertIsNone(s["pill"])
            self.assertEqual(s["head"][2], "none", "no gradient: plain text")

    def test_the_strip_opens_with_today_in_the_middle(self):
        s = self.look()["loaded"]["strip"]
        self.assertEqual((s["show"], s["tiles"]), ("flex", 14))
        self.assertLessEqual(abs(s["off"]), 2, "today's tile is centred in the strip")
        self.assertEqual(s["tile"], [45, 60], "a tile is at least 44 px wide to tap")
        self.assertGreaterEqual(s["small"], 11)

    def test_a_busy_night_keeps_the_strip_and_does_not_scroll_sideways(self):
        s = self.look("busy")["loaded"]
        self.assertFalse(s["sideways"])
        self.assertEqual(s["strip"]["tiles"], 14)

    def test_from_1440_the_strip_is_hidden(self):
        s = self.look(width=1500)["loaded"]
        self.assertEqual(s["w"], 1500)
        self.assertEqual(s["strip"]["show"], "none")

    def test_a_tap_on_a_later_day_goes_to_its_card(self):
        """Asked with reduced motion, so the jump is at once: this harness's frozen clock never finishes a smooth scroll."""
        s = self.look(tap="2026-12-10", flags=(STILL,))
        self.assertEqual(s["tapped"]["focus"], "n-2026-12-10")
        self.assertEqual(s["tapped"]["cards"], 7, "nothing was redrawn")
        self.assertGreater(s["tapped"]["scrolled"], s["loaded"]["scrolled"])
        self.assertLess(s["tapped"]["top"], 200, "the card is at the top of the screen, under the bar")

    def test_a_tap_on_an_earlier_day_turns_on_past_7_days_first(self):
        s = self.look(tap="2026-12-03", flags=(STILL,))
        self.assertEqual(s["loaded"]["cards"], 7)
        self.assertEqual(s["loaded"]["pastB"], "Past 7 days")
        self.assertEqual(s["tapped"]["cards"], 14)
        self.assertEqual(s["tapped"]["pastB"], "Back to tonight")
        self.assertEqual(s["tapped"]["focus"], "n-2026-12-03")
        self.assertLess(s["tapped"]["top"], 200, "the card is at the top of the screen, under the bar")


READY_QUIET = """function(){var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelector("#days .strip"))}"""


if __name__ == "__main__":
    unittest.main()
