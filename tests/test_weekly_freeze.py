"""The weekly deep dive keeps Brent's build freeze (audit ENG-08).

Until Jan 1, 2027 only the daily refresh may start a Netlify build (CLAUDE.md, Brent, Dec 18, 2026). The weekly routine
pushes to main, so its commits must carry `[skip netlify]` until then; the Dec 19 run's commit did not and built.
After the freeze the doc may drop the rule, and only the costlog check below still applies.
"""
import datetime
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import costlog  # noqa: E402

FREEZE_ENDS = datetime.date(2027, 1, 1)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def commit_step(text):
    """The BUILD AND SHIP line that says how the run commits."""
    lines = [l for l in text.splitlines() if l.startswith("- Commit with the message") and "Weekly deep dive" in l]
    if len(lines) != 1:
        raise AssertionError(f"expected one commit step in weekly.md, found {len(lines)}")
    return lines[0]


class WeeklyFreeze(unittest.TestCase):
    def test_the_weekly_commit_skips_the_netlify_build_while_the_freeze_lasts(self):
        if datetime.date.today() >= FREEZE_ENDS:
            self.skipTest("the build freeze ended on Jan 1, 2027")
        step = commit_step(read("docs", "routines", "weekly.md"))
        self.assertIn("[skip netlify]", step)
        self.assertIn("Jan 1, 2027", step, "the rule must say when it ends")
        self.assertIn("log-only", step, "a run that commits only its logs pushes to main too")

    def test_the_change_is_listed_for_brent(self):
        if datetime.date.today() >= FREEZE_ENDS:
            self.skipTest("the build freeze ended on Jan 1, 2027")
        self.assertRegex(read("docs", "routines", "CHANGES.md"), r"## The weekly deep dive skips the Netlify build during the freeze")

    def test_the_cost_step_still_finds_a_tagged_weekly_run(self):
        title = "Weekly deep dive 2026-12-26: 3 Peacock links [skip netlify]"
        self.assertRegex(title, costlog.SUBJECT["weekly"])
        self.assertRegex(title, re.compile("|".join(costlog.SUBJECT.values())))
        self.assertNotRegex(title, costlog.SUBJECT["daily"])


if __name__ == "__main__":
    unittest.main()
