"""The episode archive keeps one row per airing when an episode's number is filled in later (audit DATA-07).

    python3 -m unittest tests.test_archive_keys

history.key() comes from the row's label: "S7 E16 · ..." is keyed by episode, a row whose number isn't posted yet
("S7 · new episode, number not posted yet", which data.js had for RHOSLC on Dec 30, 2026) by show and air date.
Before Dec 26, 2026 the unnumbered row was archived under its date, the numbered one under its episode, and the
archive kept both for good (lost() refuses to drop a row). The unnumbered row also never showed on the show page,
which only read "S7 E" rows. Every row here is a TEST FIXTURE.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import history  # noqa: E402

LATER = "2027-01-02"
BARE = ["2026-12-30", "20:00", "RHOSLC", "S7 · new episode, number not posted yet", "ok", "A made-up summary."]
NUMBERED = ["2026-12-30", "20:00", "RHOSLC", "S7 E16 · Made-Up Title", "ok", "", None, "https://www.peacocktv.com/made-up"]


def archive(*rows):
    return {"episodes": [list(r) for r in rows], "wwhl": {}}


class Fold(unittest.TestCase):
    def test_the_number_filled_in_later_replaces_the_unnumbered_row(self):
        h = history.add(archive(BARE), {"EPISODES": [NUMBERED]}, LATER)
        self.assertEqual(len(h["episodes"]), 1, h["episodes"])
        row = h["episodes"][0]
        self.assertEqual(row[3], NUMBERED[3])
        self.assertEqual(row[5], BARE[5], "the summary the unnumbered row had is kept")
        self.assertEqual(row[7], NUMBERED[7])
        self.assertEqual(history.key(row), "RHOSLC|S7E16")

    def test_nothing_counts_as_lost_when_the_number_takes_over(self):
        old = archive(BARE)
        new = history.add(archive(BARE), {"EPISODES": [NUMBERED]}, LATER)
        self.assertEqual(history.lost(old, new), [])

    def test_a_field_dropped_with_the_twin_still_counts_as_lost(self):
        old = archive(BARE)
        new = archive(NUMBERED[:5])            # the summary went missing
        self.assertEqual(history.lost(old, new), ["RHOSLC|2026-12-30 field 5"])

    def test_an_unnumbered_row_after_the_number_keeps_the_number(self):
        h = history.add(archive(NUMBERED), {"EPISODES": [BARE]}, LATER)
        self.assertEqual(len(h["episodes"]), 1)
        self.assertEqual(h["episodes"][0][3], NUMBERED[3])
        self.assertEqual(h["episodes"][0][5], BARE[5])

    def test_two_episodes_on_one_night_stay_two_rows(self):
        nine = ["2026-12-30", "21:00", "RHOSLC", "S7 E17 · Made-Up Second Hour", "ok"]
        h = history.add(archive(NUMBERED), {"EPISODES": [BARE[:1] + ["21:00"] + BARE[2:]]}, LATER)
        self.assertEqual(len(h["episodes"]), 2, "an 8 PM episode does not swallow a 9 PM one")
        h = history.add(h, {"EPISODES": [nine]}, LATER)
        self.assertEqual(sorted(r[3] for r in h["episodes"]), [NUMBERED[3], nine[3]])

    def test_another_show_the_same_night_is_left_alone(self):
        other = ["2026-12-30", "20:00", "Below Deck", "S13 · number not posted yet", "ok"]
        h = history.add(archive(other), {"EPISODES": [NUMBERED]}, LATER)
        self.assertEqual(len(h["episodes"]), 2)

    def test_the_archive_loads_without_a_duplicate_after_the_merge(self):
        h = history.add(archive(BARE), {"EPISODES": [NUMBERED]}, LATER)
        keys = [history.key(r) for r in h["episodes"]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_pages_merge_the_same_way(self):
        rows = {}
        for x in (BARE, NUMBERED):        # archive first, then data.js: what showpages, weekly and holiday do
            history.fold(rows, x)
        self.assertEqual(list(rows), ["RHOSLC|S7E16"])


class ShowPage(unittest.TestCase):
    """The show page's season list reads unnumbered rows of the season from the archive too."""

    def test_the_season_filter_takes_an_unnumbered_row(self):
        with open(os.path.join(ROOT, "showpages.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn('re.match(rf"S{season}(?!\\d)", r[3])', src)
        self.assertNotIn('re.match(rf"S{season} E", r[3])] + past', src)


if __name__ == "__main__":
    unittest.main()
