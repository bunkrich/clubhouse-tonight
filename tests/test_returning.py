"""Pages for shows on their way back (Dec 30, 2026; audit SEO-07): /rhobh before Bravo has given Season 16 a date, the same
page once a date is reported, and a show whose premiere is dated but not on Bravo's grid (/summer-house). The facts are worked
out by showpages.run() on the Dec 8 fixture day, with the clock frozen."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))
import run as parity  # noqa: E402
import showpages  # noqa: E402

SRC = "https://example.com/news"
SETUP = """
SHOWS["RHOBH"] = ["BH", "#6fe6b8", "#0e6b52", "crown", ""];
for (let i = RADAR.length; i--;) if (RADAR[i][0] === "RHOBH S16") RADAR.splice(i, 1);
var RETURNING = {"RHOBH": {season: 16, news: [["2026-12-01", "Still shown.", "rep", "%s", "2026-12-08"], ["2026-12-01", "Gone by now.", "rep", "%s", "2026-12-07"]]}};
""" % (SRC, SRC)
WINDOW = SETUP + 'RADAR.push(["RHOBH S16", "Renewed; expected February, after RHOSLC; a new face joins", "rep", "%s", "2026-12-08"]);' % SRC
DATED = SETUP + 'PREMIERES.push({date: "2027-02-10", time: "20:00", show: "RHOBH", title: "The Real Housewives of Beverly Hills S16", when: "8:00 PM", st: "rep", eps: []});'
NO_NEWS = SETUP
LISTED = SETUP + 'EPISODES.push(["2026-12-15", "20:00", "RHOBH", "S16 premiere", "ok", ""]);'
CASES = {"window": WINDOW, "dated": DATED, "quiet": NO_NEWS, "listed": LISTED}


@unittest.skipUnless(shutil.which("node"), "needs node")
class Returning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="ct-returning-")
        cls.pages = {}
        for name, js in CASES.items():
            site = os.path.join(cls.dir, name)
            parity.clone("HEAD", site)
            parity.overlay_working_tree(site)
            parity.apply_fixture(os.path.join(ROOT, "tests", "fixtures", "day-dec08"), site)
            with open(os.path.join(site, "data.js"), "a", encoding="utf-8") as f:
                f.write(js)
            env = dict(os.environ, CT_NOW="2026-12-08T15:00:00-05:00", PYTHONPATH=parity.FREEZE, PYTHONDONTWRITEBYTECODE="1")
            r = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, '.'); import showpages; showpages.run(); json.dump(showpages.MODELS, open('models.json', 'w'))"],
                               cwd=site, env=env, capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(r.stderr[-1500:])
            with open(os.path.join(site, "models.json"), encoding="utf-8") as f:
                cls.pages[name] = {m["slug"]: m for m in json.load(f)}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def section(self, page, kind):
        return next((s for s in page["sections"] if s["t"] == kind), None)

    def test_no_date_yet_says_so_and_names_the_window(self):
        p = self.pages["window"]["rhobh"]
        self.assertEqual("".join(p["ans"]), "Season 16 has no premiere date yet · expected February, after RHOSLC, per press reports.")
        self.assertEqual(p["title"], "When Does RHOBH Season 16 Premiere? Date, News & Peacock")
        self.assertEqual(p["cards"], [], "nothing is scheduled, so there is no next-up card")
        self.assertEqual(p["qa"][0], ["When does RHOBH Season 16 premiere?", "Bravo hasn't announced a date. Press reports expect February, after RHOSLC. This page is checked every morning and changes when a date is out."])

    def test_every_line_of_news_has_its_source_and_leaves_on_its_last_day(self):
        items = self.section(self.pages["window"]["rhobh"], "news")["items"]
        self.assertEqual([x["text"] for x in items], ["Expected February, after RHOSLC.", "Still shown."])
        self.assertTrue(all(x["src"] == SRC and x["st"] == "rep" for x in items))

    def test_the_last_season_comes_from_the_extras_data(self):
        p = self.pages["window"]["rhobh"]
        season = self.section(p, "list")
        self.assertEqual(season["h2"], "Season 15 Episodes")
        self.assertEqual(season["rows"][0]["title"], "S15 E21 · Reunion Part 3")
        self.assertEqual(len(season["rows"]) + len(season["more"]["rows"]), 21)
        self.assertTrue(season["more"]["rows"][-1]["year"], "the season began in December 2025, so that row says its year")
        self.assertEqual(self.section(p, "past")["items"][0], ["Season 15", "Thu, Dec 4, 2025"])

    def test_no_window_means_none_is_made_up(self):
        p = self.pages["quiet"]["rhobh"]
        self.assertEqual("".join(p["ans"]), "Season 16 has no premiere date yet · Bravo hasn't announced one.")
        self.assertNotIn("expect", json.dumps(p["qa"]))

    def test_a_reported_date_takes_over_by_itself(self):
        p = self.pages["dated"]["rhobh"]
        self.assertEqual("".join(p["ans"]), "Season 16 premiere: Wed, Feb 10 at 8:00 PM ET on Bravo, per press reports. It isn't on Bravo's own schedule yet.")
        self.assertIsNone(self.section(p, "news"))
        self.assertIsNotNone(self.section(p, "prem"))

    def test_where_the_season_stands_follows_the_date(self):
        for name in ("dated", "listed"):   # PREMIERES has the date, or Bravo's grid already lists the first night
            s = self.section(self.pages[name]["rhobh"], "next")
            self.assertEqual(s["h2"], "Season 16: Where It Stands", name)
            self.assertTrue(all(on for _, on in s["steps"]), name)
            self.assertNotIn("guess", s)
        s = self.section(self.pages["window"]["rhop"], "next")
        self.assertEqual((s["h2"], s["guess"]["when"]), ("Season 12: Where It Stands", "September to October 2027"))
        self.assertTrue(s["side"], "while a season is on, the next one sits beside the episodes")
        self.assertIsNone(self.section(self.pages["window"]["wwhl"], "next"))

    def test_other_pages_link_to_it(self):
        self.assertIn("rhobh", [n[0] for n in self.pages["window"]["rhony"]["nav"]])
        self.assertNotIn("rhobh", [n[0] for n in self.pages["window"]["rhobh"]["nav"]])


class Words(unittest.TestCase):
    def test_titles_fit(self):
        for name in ("RHOBH", "RHORI", "Summer House", "Below Deck Down Under", "The Valley: Persian Style", "Ladies of London: The New Reign"):
            t = showpages.premiere_title(name, "12")
            self.assertLessEqual(len(t), showpages.TITLE_MAX, t)
            self.assertIn(name, t)

    def test_the_window_is_read_from_the_radar_row(self):
        self.assertEqual(showpages.expected(["RHORI S2", "Renewed in May; expected April"]), "April")
        self.assertEqual(showpages.expected(["Top Chef S24", "Renewed at May upfronts; no date yet"]), "")
        self.assertEqual(showpages.expected(None), "")


if __name__ == "__main__":
    unittest.main()
