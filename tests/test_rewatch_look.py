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

    def test_every_photo_is_free_to_use_small_and_credited(self):
        """Brent, Dec 31, 2026: "Can we add photos". Places and things only, each with its author and licence beside it."""
        import struct
        photos = json.loads(read("data/extras/photos.json"))["photos"]
        used = set()
        for k in rewatch.keys():
            doc = rewatch.raw(k)
            used |= {s["photo"]["id"] for s in doc["seasons"] if s.get("photo")} | {e["photo"]["id"] for e in doc["episodes"] if e.get("photo")}
            used |= {w["photo"] for s in doc["seasons"] for w in (s.get("before") or {}).get("who", []) if w.get("photo")}
        self.assertEqual(used, set(photos))   # none missing, none left over
        for pid, p in photos.items():
            with open(os.path.join(ROOT, "extras", "img", pid + ".webp"), "rb") as f:
                b = f.read()
            self.assertEqual((b[:4], b[12:16]), (b"RIFF", b"VP8 "), pid)
            self.assertEqual(struct.unpack("<HH", b[26:30]), (p["w"], p["h"]), pid)
            self.assertLessEqual(len(b), 90000, pid)
        page = read("extras/rewatch/rhod/season-3/index.html")
        d = photos["rhod/dallas"]
        for x in (d["author"], d["url"], d["licenseUrl"], "None is from the show"):
            self.assertIn(x, page)
        data = json.loads(read("extras/data/rewatch-rhod-s3.json"))
        for p in [e[21] for e in data["e"] if len(e) > 21] + [x[1] for x in data["p"]]:
            self.assertTrue(p[3] and p[5] and p[6].startswith("https://") and p[7] and p[8].startswith("https://"), p[0])

    def test_the_dallas_portraits(self):
        """Brent's own illustrations (Dec 31, 2026): "these are the right direction". Anyone without one keeps her initials."""
        from src.build import extras
        doc = extras.rewatch_doc("rhod")
        face = extras.rewatch_faces(doc, *extras.rewatch_people(doc))
        self.assertEqual({n for n, f in face.items() if f[1]}, {"Brandi", "Stephanie", "LeeAnne", "D'Andra", "Kameron", "Cary"})
        self.assertTrue(all(len(f[0]) == len(n.split()[:1]) + 1 for n, f in face.items() if n != "Marie"), face)
        for n, f in face.items():
            if f[1]:
                self.assertLessEqual(os.path.getsize(os.path.join(ROOT, f[1][1:])), 15000, n)
                self.assertIn(f[1], read("extras/rewatch/rhod/season-3/index.html"))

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
