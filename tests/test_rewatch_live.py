"""The rewatch guides keep up by themselves (Brent, Dec 30, 2026): an episode joins its guide the morning after it airs,
a new season gets its page, and nothing written by hand is touched (scripts/extras/rewatch.py)."""
import json
import os
import html
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
import rewatch  # noqa: E402

KEY = "rhori"   # one finished season, so a made-up Season 2 is the first thing after it


class Live(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        shutil.copytree(os.path.join(ROOT, "data", "extras"), os.path.join(self.dir, "data", "extras"))
        self.old = rewatch.ROOT, rewatch.X
        rewatch.ROOT, rewatch.X = self.dir, os.path.join(self.dir, "data", "extras")
        self.history([])

    def tearDown(self):
        rewatch.ROOT, rewatch.X = self.old
        shutil.rmtree(self.dir)

    def history(self, rows):
        with open(os.path.join(self.dir, "history.json"), "w", encoding="utf-8") as f:
            json.dump({"episodes": rows}, f)

    def test_with_nothing_new_the_guide_is_as_written(self):
        doc, raw = rewatch.load(KEY), rewatch.raw(KEY)
        self.assertEqual(doc["episodes"], raw["episodes"])
        self.assertEqual(doc["seasons"], raw["seasons"])

    def test_an_aired_episode_joins_and_a_new_season_gets_a_page(self):
        self.history([["2027-04-04", "21:00", "RHORI", "S2 E1 · Back to the Bay · 90 minutes", "ok", "TEST FIXTURE synopsis."],
                      ["2027-04-05", "20:00", "RHOA", "S99 E1 · Another show's", "ok", ""]])
        doc = rewatch.load(KEY)
        new = [e for e in doc["episodes"] if e.get("auto")]
        self.assertEqual([(e["id"], e["note"], e["hook"]) for e in new], [("rhori-s02e01", "TEST FIXTURE synopsis.", "")])
        self.assertNotIn("trivia", new[0])
        self.assertEqual((doc["tv"]["rhori-s02e01"]["title"], doc["tv"]["rhori-s02e01"]["aired"]), ("Back to the Bay", "2027-04-04"))
        self.assertEqual([s["season"] for s in doc["seasons"]], [1, 2])
        self.assertIn(2, doc["airing"])
        self.assertIn("extras/rewatch/rhori/season-2/index.html", rewatch.pages(KEY))
        self.assertTrue(any(x.startswith("EPISODE rhori-s02e01") for x in rewatch.due()))

    def test_a_hand_written_episode_is_never_replaced(self):
        self.history([["2026-05-01", "21:00", "RHORI", "S1 E1 · Not its title", "ok", "Not its note."]])
        self.assertEqual(rewatch.load(KEY)["episodes"], rewatch.raw(KEY)["episodes"])

    def test_a_repeat_listing_keeps_the_first_date(self):
        self.history([["2027-04-11", "21:00", "RHORI", "S2 E1 · B", "ok", ""], ["2027-04-04", "21:00", "RHORI", "S2 E1 · A", "ok", ""]])
        self.assertEqual(rewatch.aired(KEY)["rhori-s02e01"][:2], ("2027-04-04", "A"))


class Sections(unittest.TestCase):
    """What to know before a season and its reunion, and the season in charts (Brent, Dec 30, 2026)."""
    def test_the_hand_written_sections_fit_their_season(self):
        import validate
        errs, warns, _ = validate.validate(os.path.join(ROOT, "data", "extras"))
        self.assertEqual(errs, [])
        self.assertEqual([w for w in warns if w.startswith("editorial/rewatch-")], [])

    def test_every_season_has_its_before_section(self):
        for k in rewatch.keys():
            for s in rewatch.raw(k)["seasons"]:
                self.assertTrue(s.get("before"), f"{k} Season {s['season']} has nothing under Before you watch")

    def test_sold_homes_name_an_area_and_never_an_address(self):
        n = 0
        for k in rewatch.keys():
            homes = rewatch.raw(k).get("homes", [])
            with open(os.path.join(ROOT, f"extras/rewatch/{k}/cast/index.html"), encoding="utf-8") as f:
                page = f.read()
            self.assertEqual("Homes they've sold" in page, bool(homes), k)
            for h in homes:
                n += 1
                self.assertNotRegex(h["place"], r"\d")
                self.assertIn(h["url"], page)
        self.assertGreater(n, 0)

    def test_the_charts_leave_the_watch_guides_bars_alone(self):
        """On Dec 30 the charts reused the class .cb and flattened the Watch guide's bars, live."""
        with open(os.path.join(ROOT, "src/ui/extras.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertEqual(re.findall(r"(?m)(?:^|[},])\.cb\{display:(\w+)", css), ["grid"])

    def test_the_charts_and_the_map_are_drawn_from_the_data(self):
        S = [s for s in rewatch.raw("rhod")["seasons"] if s["season"] == 3][0]
        with open(os.path.join(ROOT, "extras/rewatch/rhod/season-3/index.html"), encoding="utf-8") as f:
            page = f.read()
        charts = page[page.index('id="h-ch"'):]
        self.assertEqual(charts.count('class="rwcb" role="img" aria-label='), 1)   # the viewers
        for f in S["feuds"]:   # each feud is told in its own moments, with one turning point
            self.assertIn(f"<h3>{html.escape(f['title'], quote=False)}</h3>".replace("&#x27;", "'"), page)
            self.assertIn(f["turn"], [b["e"] for b in f["beats"]])
        self.assertIn("On one side of Andy: D'Andra, Brandi and Stephanie.", html.unescape(page))
        for m in S["money"]:
            self.assertIn(f">E{m['ep']} ↗</a>", charts)
        for w in ("Beaver Creek", "Copenhagen", "<i>5,050 mi</i>", "Miles from Dallas"):
            self.assertIn(w, charts)


class Drawn(unittest.TestCase):
    def test_the_pages_draw_with_an_episode_nobody_has_written_up(self):
        """The whole path, model to HTML and data file: a missing note, hook and trivia must never stop the build."""
        sys.path.insert(0, ROOT)
        from src.build import extras
        real, listed = rewatch.aired, extras.PAGES
        rewatch.aired = lambda k: dict(real(k), **({"rhori-s02e01": ("2027-04-04", "Back to the Bay", "")} if k == KEY else {}))
        extras.PAGES = sorted(set(listed + ["extras/rewatch/rhori/season-2/index.html", "extras/rewatch/air-order/2027/index.html"]))   # a new season's page and a new year's in the air order; worked out when the module loads, so a real build has it
        try:
            import datetime
            pages = extras.pages("0123456789ab", datetime.date(2027, 4, 5))
            data = extras.rewatch_data(KEY)
        finally:
            rewatch.aired, extras.PAGES = real, listed
        page = pages["extras/rewatch/rhori/season-2/index.html"]
        self.assertIn("Back to the Bay", page)
        self.assertIn("Our note is on its way", page)
        self.assertIn("Airing now", page)
        row = data["extras/data/rewatch-rhori-s2.json"]["e"][0]
        self.assertEqual((row[7], row[11], row[12], row[13]), ([], "", 0, ""))


if __name__ == "__main__":
    unittest.main()
