"""The "Last night, now on Peacock" card (D-55). DESIGN.md 4.5 is the rule; this file holds the page to it.

    python3 -m unittest tests.test_last_night

Over the Tonight card, from 6:00 AM ET until tonight's first show starts: one line per episode that aired last night, each
with its Peacock link. Every line is a copy of facts the episode's own row states, and the tests compare the two.
Every made-up show and episode here is a TEST FIXTURE: none of it is real, and none of it is ever published.
"""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))

import test_tonight as T  # noqa: E402

Y, NIGHT = "2026-12-07", T.NIGHT           # last night, tonight
LINK = "https://www.peacocktv.com/watch-online/tv/made-up/1"
WW = "https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/8809822949267363112"


def ep(show="RHONY", night=Y, time="20:00", st="ok", pk=None, link=LINK):
    return [night, time, show, "S1 E1 · Made Up", st, "", pk, link, None]


NO_WW = {Y: None, NIGHT: None}
TONIGHT = ep("RHOSLC", NIGHT, link="")


def lines(clock="09:00", eps=(ep(), TONIGHT), ww=NO_WW, day=NIGHT, **kw):
    """The card's lines at a moment: [(show, words, link)], or None with no card."""
    seen = T.one(at_={"now": T.at(clock, day)}, eps=list(eps), ww=ww, **kw)
    cards = seen["days"].all(".last")
    if not cards:
        return None
    return [(li.one('[data-fact="show"]').text.strip(), li.one(".what").text, li.one("a").get("href")) for li in cards[0].all("li")]


class WhenItShows(unittest.TestCase):
    def test_from_six_until_tonights_first_show(self):
        self.assertEqual(len(lines("06:00")), 1)
        self.assertEqual(len(lines("19:59")), 1)
        self.assertIsNone(lines("20:00"))
        self.assertIsNone(lines("23:30"), "and it stays away for the rest of the evening")

    def test_before_six_nothing_has_landed(self):
        self.assertIsNone(lines("05:59"))

    def test_a_quiet_night_keeps_it_until_midnight(self):
        self.assertEqual(len(lines("23:59", eps=[ep(), ep(night="2026-12-09")])), 1)
        self.assertIsNone(lines("00:30", eps=[ep(), ep(night="2026-12-09")], day="2026-12-09"))

    def test_a_night_with_only_wwhl_ends_it_when_wwhl_starts(self):
        ww = {Y: None, NIGHT: [1, NIGHT + " 22:00", "ok"]}
        self.assertEqual(len(lines("21:59", eps=[ep(), ep(night="2026-12-09")], ww=ww)), 1)
        self.assertIsNone(lines("22:00", eps=[ep(), ep(night="2026-12-09")], ww=ww))

    def test_nothing_last_night_no_card(self):
        self.assertIsNone(lines(eps=[TONIGHT, ep(night="2026-12-05"), ep(night=Y, link="", show="Made Up Show")]))

    def test_not_in_the_peacock_view_nor_with_past_nights_on(self):
        self.assertIsNone(lines(view="peacock"))
        self.assertIsNone(lines(past=True))


class WhatItSays(unittest.TestCase):
    def test_each_line_is_the_episodes_own(self):
        got = lines(eps=[ep("Below Deck", time="21:00"), ep(), TONIGHT])
        self.assertEqual([g[0] for g in got], ["RHONY", "Below Deck"], "in the order they aired")
        self.assertIn("S1 E1 · Made Up", re.sub(r"\s+", " ", got[0][1]))
        self.assertEqual(got[0][2], LINK)

    def test_the_button_names_the_episode_and_holds_its_own_word(self):
        a = T.one(at_={"now": T.at("09:00")}, eps=[ep(), TONIGHT], ww=NO_WW)["days"].one(".last a")
        self.assertEqual(a.get("aria-label"), "Watch RHONY S1 E1 on Peacock")
        self.assertEqual(a.text.strip(), "Peacock")

    def test_a_blank_beats_a_guess(self):
        for why, bad in {"a press report": ep(st="rep"), "sources disagree": ep(st="chk"), "no air time": ep(time=""),
                         "a season already streaming": ep(pk="streaming"), "lands later": ep(pk="2026-12-10"),
                         "no Peacock link anywhere": ep("Made Up Show", link="")}.items():
            self.assertIsNone(lines(eps=[bad, TONIGHT]), why)

    def test_an_early_drop_is_there_to_watch(self):
        self.assertEqual(len(lines(eps=[ep(pk="2026-12-05"), TONIGHT])), 1)

    def test_wwhl_after_midnight_still_counts_as_last_night(self):
        got = lines(eps=[ep(), TONIGHT], ww={Y: [1, NIGHT + " 00:30", "ok"], NIGHT: None})
        self.assertEqual([g[0] for g in got], ["RHONY", "WWHL"])
        self.assertEqual(got[1][2], WW)
        self.assertNotIn("not announced", got[1][1], "a show that aired never says its guests are still to come")

    def test_wwhl_a_press_report_stands_behind_is_left_out(self):
        self.assertEqual(len(lines(ww={Y: [1, Y + " 22:00", "rep"], NIGHT: None})), 1)


class NothingJumps(unittest.TestCase):
    def test_the_page_waits_for_its_script_before_the_first_paint(self):
        with open(os.path.join(ROOT, "index.html")) as f:
            self.assertRegex(f.read(), r'<script src="/assets/home\.js\?v=[^"]+" defer blocking="render"></script>')


if __name__ == "__main__":
    unittest.main()
