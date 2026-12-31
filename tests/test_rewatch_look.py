"""The rewatch season pages' look (Brent, Dec 30, 2026: "It's just like a wall of text"): short moments with faces, one
graphic per episode, a colour per Housewife, and the band the show pages have."""
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "extras")]
import rewatch


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


class Look(unittest.TestCase):
    def test_an_episode_with_a_long_story_gets_at_least_three_scenes(self):
        """Two scenes are for an episode we know little about. One whose story is written out in full has more to show."""
        for k in rewatch.keys():
            for e in rewatch.raw(k)["episodes"]:
                if "beats" in e and len(e.get("drama", "")) > 200:
                    self.assertGreaterEqual(len(e["beats"]), 3, e["id"])

    def test_an_episode_is_told_in_short_moments(self):
        for k in rewatch.keys():
            for e in rewatch.raw(k)["episodes"]:
                b = e.get("beats")
                if b:
                    self.assertTrue(2 <= len(b) <= 5, e["id"])   # two only where little is known: no scene is made up to fill a row
                    for x in b:
                        self.assertLessEqual(len(x["text"]), 125, e["id"])

    def test_every_graphic_and_outfit_names_where_it_came_from(self):
        for k in rewatch.keys():
            for e in rewatch.raw(k)["episodes"]:
                for x in [e.get("art")] + (e.get("wore") or []):
                    if x:
                        self.assertTrue(x["url"].startswith("https://") and x["by"], e["id"])

    def test_a_housewife_keeps_one_colour_and_the_dallas_six_differ(self):
        from src.build import extras
        doc = rewatch.raw("rhod")
        hue = extras.rewatch_people(doc)
        hue = hue[0] if isinstance(hue, tuple) else hue
        six = [hue[n] for n in ("Cary", "Stephanie", "LeeAnne", "Brandi", "D'Andra", "Kameron")]
        self.assertEqual(len(set(six)), 6)
        self.assertTrue(all(0 <= h < extras.HUES for h in six))

    def test_faces_are_readable_on_every_colour(self):
        """The initial on a face: 4.5 to 1 or better on all of --h0 to --h9, dark mode and light."""
        css = read("src/ui/extras.css")
        ink = re.findall(r"--hi:(#[0-9a-f]{6})", css)
        self.assertTrue(ink)

        def lum(h):
            v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
            return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
        blocks = [b for b in re.findall(r"\{([^{}]*--h0:[^{}]*)\}", css)]
        self.assertTrue(blocks)
        for i, b in enumerate(blocks):
            hi = (re.findall(r"--hi:(#[0-9a-f]{6})", b) or ink)[0]
            for n, c in re.findall(r"--h(\d):(#[0-9a-f]{6})", b):
                a, z = sorted((lum(hi), lum(c)))
                self.assertGreaterEqual((z + .05) / (a + .05), 4.5, f"--h{n} {c} under {hi}")

    def test_the_whole_story_is_behind_one_tap(self):
        self.assertIn("The whole story", read("src/ui/rewatch.js"))
        self.assertNotIn("Unlocks when", read("src/ui/rewatch.js"))


if __name__ == "__main__":
    unittest.main()
