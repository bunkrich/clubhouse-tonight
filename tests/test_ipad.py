"""Brent's iPad finding of Dec 29 (D-52): from the Home Screen, the homepage's right side was "a long skinny column".

    python3 -m unittest tests.test_ipad

The side pane (Coming Up, Schedule Notes) sat beside the 860 px nights from 900 px, so on every iPad (1024 to 1376 px)
it came out 300 to 384 px wide. Two panes now start at 1440 px; under that the homepage is one column.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


class TwoPanesStartAt1440(unittest.TestCase):
    def test_the_side_pane_starts_at_1440px(self):
        for css in (read("src", "ui", "home.css"), read("assets", "home.css")):
            m = re.findall(r"@media \(min-width:(\d+)px\) and \(max-width:1839\.98px\)\{\.split\{display:grid", css)
            self.assertEqual(m, ["1440"], "two panes only where the side pane gets 440 px or more")

    def test_design_md_says_so(self):
        d = read("DESIGN.md")
        self.assertIn("Under 1440 px: one column", d)
        self.assertIn("1440 to 1839 px: two panes", d)


if __name__ == "__main__":
    unittest.main()
