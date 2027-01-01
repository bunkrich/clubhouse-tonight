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
    def test_a_recap_link_is_for_this_show(self):
        """Five Atlanta episodes linked to recaps of Love & Hip Hop Atlanta: the address said so, and nobody looked."""
        for k in rewatch.keys():
            for e in rewatch.raw(k)["episodes"]:
                self.assertIsNone(re.search(r"hip-hop|married-to-medicine|vanderpump-rules|shahs-of|below-deck|southern-charm|teen-mom|kardashian", e.get("recap", "").lower()), (e["id"], e.get("recap")))

    def test_nobody_shares_a_name_with_a_castmate(self):
        """New Jersey's two Teresas had one colour, and so did Jen and Jennie: the short name must fit one Housewife a season."""
        sys.path.insert(0, ROOT)
        from src.build import extras
        for k in rewatch.keys():
            doc = extras.rewatch_doc(k)
            hue, short = extras.rewatch_people(doc)
            for s in doc["seasons"]:
                names = [short[c] for c in s["cast"]]
                self.assertEqual(len(names), len(set(names)), (k, s["season"], names))
                told = {w for e in doc["episodes"] if int(e["id"][-5:-3]) == s["season"] for b in e.get("beats", []) for w in b["who"]}
                for c in s["cast"]:   # and she is called the same thing in every scene
                    self.assertEqual([w for w in told if extras._same(w, c) and w != short[c] and w not in names], [], (k, s["season"], c))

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

    def test_the_dallas_portraits(self):
        """Brent's own illustrations (Dec 31, 2026): "these are the right direction". Anyone without one keeps her initials."""
        from src.build import extras
        doc = extras.rewatch_doc("rhod")
        face = extras.rewatch_faces(doc, *extras.rewatch_people(doc))
        self.assertEqual({n for n, f in face.items() if f[1]}, {"Brandi", "Stephanie", "LeeAnne", "D'Andra", "Kameron", "Cary", "Kary", "Tiffany H", "Tiffany M"})
        self.assertTrue(all(len(f[0]) == len(n.split()[:1]) + 1 for n, f in face.items() if n != "Marie"), face)
        for n, f in face.items():
            if f[1]:
                for x in (f[1], f[1].replace(".webp", "-l.webp")):   # round, and large for the comic panels
                    self.assertLessEqual(os.path.getsize(os.path.join(ROOT, x[1:])), 15000, x)

    def test_each_dallas_season_has_its_own_looks(self):
        """Brent, Dec 31, 2026: "I made photos for each season. Based off reunion looks"."""
        for n, look in ((1, "-s1"), (2, "-s2"), (3, ""), (4, "-s4"), (5, "-s5")):
            page = read(f"extras/rewatch/rhod/season-{n}/index.html")
            self.assertEqual({m for m in re.findall(r"/extras/img/rhod/brandi(-s\d)?\.webp", page)}, {look}, n)

    def test_a_seasons_looks_are_the_same_on_every_page(self):
        """Brent, Dec 31, 2026: "make it feel more cohesive": the guide's front page and the cast page show each season's looks."""
        hub, cast = read("extras/rewatch/rhod/index.html"), read("extras/rewatch/rhod/cast/index.html")
        for n, look in ((1, "-s1"), (2, "-s2"), (3, ""), (4, "-s4"), (5, "-s5")):
            card = re.search(rf'data-s="{n}".*?</li>', hub, re.S).group(0)
            self.assertEqual(re.findall(r"/rhod/brandi(-s\d)?\.webp", card), [look])
        row = re.search(r'<th scope="row">Brandi Redmond</th>.*?</tr>', cast, re.S).group(0)
        self.assertEqual(re.findall(r"/rhod/brandi(-s\d)?\.webp", row), ["-s1", "-s2", "", "-s4", "-s5"])

    def test_every_dallas_season_has_the_same_parts(self):
        doc = json.loads(read("data/extras/editorial/rewatch-rhod.json"))
        for s in doc["seasons"]:
            n = f"s{s['season']:02d}e"
            self.assertEqual(len(s["before"]["who"]), len(s["cast"]), n)
            self.assertTrue(all(w.get("hook") for w in s["before"]["who"]) and s.get("money") and s.get("feuds"), n)
            for part in ("wore", "game"):
                self.assertTrue(any(part in e for e in doc["episodes"] if n in e["id"]), (n, part))

    def test_every_dallas_feud_has_a_picture(self):
        """Brent, Dec 31, 2026: "custom images or mashups for when they're fighting", then "Yes, all 18 Dallas feuds"."""
        for s in json.loads(read("data/extras/editorial/rewatch-rhod.json"))["seasons"]:
            page, n = read(f"extras/rewatch/rhod/season-{s['season']}/index.html"), 0
            for f in s["feuds"]:
                src = f"/extras/img/{f['art']['file']}.webp"
                self.assertEqual(len(re.findall(rf'<img class="fa" src="{src}" alt="[^"]+" width="840" height="560" loading="lazy"', page)), 1, src)
                n += os.path.getsize(os.path.join(ROOT, src[1:]))
                self.assertLessEqual(os.path.getsize(os.path.join(ROOT, src[1:])), 45000, src)
            self.assertLessEqual(n, 215000, s["season"])   # a page may weigh 250 KB, and they load as you reach them

    def test_a_month_with_no_year_comes_before_the_season(self):
        """Dallas Season 3 listed Dec 31, 2017 after the spring of 2018."""
        s = read("extras/rewatch/rhod/season-3/index.html")
        s = s[s.index("While you were away"):]
        self.assertLess(s.index("Dec 31, 2017"), s.index("<b>Feb"))

    def test_the_whole_story_is_behind_one_tap(self):
        self.assertIn("The whole story", read("src/ui/rewatch.js"))
        self.assertNotIn("Unlocks when", read("src/ui/rewatch.js"))


if __name__ == "__main__":
    unittest.main()
