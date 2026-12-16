"""Motion Brent asked for on Dec 12, 2026 (DESIGN.md section 6): the card edge light's soft arrival, and opening a row.

A card's edge light fades in over 0.7 s on a gentle ease-in-out, so it never snaps on under the mouse, and fades out at
the usual 0.35 s. These read the built stylesheet every page loads.
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def css():
    with open(os.path.join(ROOT, "assets", "site.css"), encoding="utf-8") as f:
        return re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)


def rule(text, selector):
    """The declarations of the first rule whose selector is exactly this one."""
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", text):
        if m.group(1).strip() == selector:
            return m.group(2)
    return None


class TheEdgeLight(unittest.TestCase):
    def setUp(self):
        self.css = css()

    def test_it_comes_in_softly(self):
        hover = self.css.split("@media (hover:hover){", 1)
        self.assertEqual(len(hover), 2, "the hover rules sit inside @media (hover:hover)")
        on = rule(hover[1], ".card:hover::after")
        self.assertIsNotNone(on)
        self.assertIn("opacity:1", on)
        self.assertIn("transition:opacity .7s cubic-bezier(.4,0,.2,1)", on)

    def test_it_leaves_at_the_usual_pace(self):
        off = rule(self.css, ".card::after")
        self.assertIsNotNone(off)
        self.assertIn("opacity:0", off)
        self.assertIn("transition:opacity .35s var(--ease)", off)

    def test_reduced_motion_still_turns_it_off(self):
        self.assertIn("@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important", self.css)


class OpeningARow(unittest.TestCase):
    """An open row stands apart and opens smoothly without moving, and its icon and lines arrive with some life (Brent, Dec 12; DESIGN.md section 6)."""

    def setUp(self):
        with open(os.path.join(ROOT, "assets", "home.css"), encoding="utf-8") as f:
            self.css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)

    def test_an_open_row_has_more_room_below_it_and_never_moves(self):
        self.assertIn("margin-bottom:18px", rule(self.css, ".row:has(>[aria-expanded=true])") or "")
        self.assertIn("margin-top:10px", rule(self.css, ".row") or "")
        self.assertNotIn("margin-block", self.css, "extra room above an open row would move the row you tapped")
        self.assertIn("padding:4px var(--rp) var(--rp)", rule(self.css, "[aria-expanded=true]+.panel") or "")

    def test_the_panel_grows_open_and_shrinks_closed(self):
        closed = rule(self.css, ".panel") or ""
        for d in ("display:none", "height:0", "overflow:clip", "transition:height .35s", "display .35s allow-discrete"):
            self.assertIn(d, closed)
        self.assertIn("height:auto", rule(self.css, "[aria-expanded=true]+.panel") or "")
        self.assertIn("@starting-style{[aria-expanded=true]+.panel{height:0", self.css)

    def test_the_icon_turns_in_and_flares_with_no_overshoot(self):
        on = rule(self.css, "[aria-expanded=true] .si") or ""
        self.assertIn("pop .5s var(--ease)", on)
        self.assertIn("flare .9s", on)
        self.assertIn("@keyframes pop{from{opacity:0;scale:.5;rotate:-25deg}}", self.css)
        self.assertIn("@keyframes flare{", self.css)
        self.assertNotRegex(self.css, r"cubic-bezier\([^)]*,1\.[0-9]+,", "an overshoot is a bounce")

    def test_the_time_glides_instead_of_hopping(self):
        self.assertIn("transition:height .35s", rule(self.css, ".row .tm>.si") or "")
        self.assertIn("@starting-style{.row>[aria-expanded=true]>.tm>.si{height:0", self.css)

    def test_the_lines_rise_in_one_after_another(self):
        self.assertIn("rise .4s", rule(self.css, "[aria-expanded=true]+.panel>*") or "")
        self.assertIn("animation-delay:.05s", rule(self.css, "[aria-expanded=true]+.panel>:nth-child(2)") or "")

    def test_it_only_lives_on_the_homepage(self):
        with open(os.path.join(ROOT, "assets", "site.css"), encoding="utf-8") as f:
            shared = f.read()
        for name in ("@keyframes pop", "@keyframes flare", "@keyframes rise", "aria-expanded=true]+.panel>"):
            self.assertNotIn(name, shared)


class TheQuietTonightCard(unittest.TestCase):
    """On a night with nothing new, Today's card has as much room under "Tonight" as above the date (Brent, Dec 12)."""

    def test_its_bottom_padding(self):
        with open(os.path.join(ROOT, "assets", "home.css"), encoding="utf-8") as f:
            css = re.sub(r"/\*.*?\*/", "", f.read(), flags=re.S)
        self.assertIn("padding-bottom:16px", rule(css, ".day.now.none>header") or "")
        self.assertIn("padding-bottom:12px", rule(css, ".day.none>header") or "")


if __name__ == "__main__":
    unittest.main()
