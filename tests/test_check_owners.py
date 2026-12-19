"""Tests for check.js owner sources (Track P1 scope item 4: D-04 + R-02).

A premiere or reunion may be "ok" (Confirmed) only when it was last checked against NBCUniversal's press site
(nbcumv), Peacock (peacock) or Bravo's grid (bravo_schedule). Press and listings can only back rep/li.
The three old Bravo-page names still pass until P3 removes them (so check dates stamped before P1 can run out).
R-02 changed premieres and reunions only: episode rows and WWHL guests keep their own owner lists.

Each test runs the real check.js on a tiny, valid data set dated from today (New York), changing one thing.
Run: python3 -m unittest discover tests
"""
import datetime as dt, json, os, shutil, subprocess, tempfile, unittest
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TODAY = dt.datetime.now(ZoneInfo("America/New_York")).date()
D = lambda n: (TODAY + dt.timedelta(days=n)).isoformat()
PREM, NIGHT = D(20), D(1)
P_KEY, R_KEY, E_KEY, G_KEY, A_KEY = f"PREMIERE|{PREM}|RHOX", "REUNION|RHOX", f"EP|{PREM}|RHOX", f"WG|{NIGHT}", f"WWHL|{NIGHT}"


def data_js(premiere_st="ok", reunion_st="ok", episode_st=None, guests_st=None):
    eps = f'[["{PREM}","20:00","RHOX","S2 E1 · Pilot","{episode_st}"]]' if episode_st else "[]"
    wwhl = ("{airings:{\"%s\":[1,\"%s 21:00\",\"ok\"]},guests:{\"%s\":[\"A & B\",\"%s\"]},off:[]}" % (NIGHT, NIGHT, NIGHT, guests_st)
            if guests_st else "{airings:{},guests:{},off:[]}")
    return f'''const UPDATED = "{D(0)}";
const LISTED_THROUGH = "{D(7)}";
const QUIET_THROUGH = "{D(7)}";
const SKIPS = [];
const SHOWS = {{}};
const FULL = {{"RHOX":"The Real Housewives of X","WWHL":"Watch What Happens Live"}};
const REUNIONS = [["RHOX","RHOX Season 1 reunion","Taped","{reunion_st}",""]];
const WWHL = {wwhl};
const HISTORY = [];
const EPISODES = {eps};
const PREMIERES = [{{date:"{PREM}",time:"",show:"RHOX",title:"RHOX S2",st:"{premiere_st}"}}];
const EVENTS = [];
const AFTERSHOWS = [];
const GRID = [];
const CHANGES = [];
const RADAR = [];
const SOURCES = [];
const CAST = {{}};
'''


def check(facts, **kw):
    """Run check.js on the tiny data set -> (passed, output)."""
    d = tempfile.mkdtemp(prefix="ct-owners-")
    try:
        shutil.copy(os.path.join(ROOT, "check.js"), d)
        if os.path.isdir(os.path.join(ROOT, "src")):  # v2: check.js is the entry point; its rules live in src/
            shutil.copytree(os.path.join(ROOT, "src"), os.path.join(d, "src"), ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(os.path.join(ROOT, "reconcile.py"), d)
        for name, text in (("data.js", data_js(**kw)),
                           ("history.json", json.dumps({"episodes": [], "wwhl": {}})),
                           ("checked.json", json.dumps({"facts": facts, "decisions": {}}))):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        env = {k: v for k, v in os.environ.items() if k != "CT_ROOT"}
        r = subprocess.run(["node", "check.js"], cwd=d, capture_output=True, text=True, env=env)
        return r.returncode == 0, r.stdout + r.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)


def facts(premiere="nbcumv", reunion="nbcumv", **more):
    f = {P_KEY: [premiere, D(0)], R_KEY: [reunion, D(0)]}
    f.update({k: [v, D(0)] for k, v in more.items()})
    return f


class Baseline(unittest.TestCase):
    def test_tiny_data_set_passes(self):
        ok, out = check(facts())
        self.assertTrue(ok, out)
        self.assertIn("freshness check ok", out)


class PremieresAndReunions(unittest.TestCase):
    def test_allowed_owners_back_ok(self):
        for src in ("nbcumv", "peacock", "bravo_schedule", "peacock+deadline", "tvmaze+nbcumv"):
            ok, out = check(facts(premiere=src, reunion=src))
            self.assertTrue(ok, f"{src}: {out}")

    def test_press_and_listings_cannot_back_ok(self):
        for src in ("deadline", "variety", "people", "tvmaze", "futon_critic", "deadline+variety", "bravo_schedule_page", "bravo_wwhl_page", "bravo_wwhl_x"):
            ok, out = check(facts(premiere=src))
            self.assertFalse(ok, src)
            self.assertIn(f'{P_KEY} is "ok" but was last checked against {src}, which isn\'t an owner source', out)
            ok, out = check(facts(reunion=src))
            self.assertFalse(ok, src)
            self.assertIn(f'{R_KEY} is "ok" but was last checked against {src}', out)

    def test_error_names_the_allowed_owners(self):
        _, out = check(facts(premiere="deadline"))
        self.assertIn("nbcumv, peacock, bravo_schedule", out)

    def test_reported_rows_need_no_owner(self):
        ok, out = check(facts(premiere="deadline", reunion="people"), premiere_st="rep", reunion_st="rep")
        self.assertTrue(ok, out)

    def test_bravos_own_social_post_is_an_owner(self):
        # D-47 (Brent, Dec 18, 2026): a post from Bravo's own Instagram or X account confirms a premiere or reunion date.
        ok, out = check(facts(premiere="bravo_social", reunion="bravo_social"))
        self.assertTrue(ok, out)

    def test_old_bravo_page_names_still_pass_until_p3(self):
        # R-02: kept only so check dates stamped before P1 can run out. P3 removes them and flips this test.
        for src in ("bravo_daily_dish", "bravotv"):
            ok, out = check(facts(premiere=src, reunion=src))
            self.assertTrue(ok, f"{src}: {out}")

    def test_freshness_clock_still_applies(self):
        f = facts()
        f[P_KEY] = ["nbcumv", D(-8)]  # premieres and reunions must be re-checked at least every 7 days
        ok, out = check(f)
        self.assertFalse(ok)
        self.assertIn(f"{P_KEY} was last checked {D(-8)} (nbcumv)", out)

    def test_missing_check_date_fails(self):
        f = facts()
        del f[R_KEY]
        ok, out = check(f)
        self.assertFalse(ok)
        self.assertIn(f"checked.json has no check date for {R_KEY}", out)


class OtherOwnerListsUnchanged(unittest.TestCase):
    """R-02 covers premieres and reunions only."""

    def test_episode_rows_still_need_bravos_schedule(self):
        ok, out = check(facts(**{E_KEY: "bravo_schedule"}), episode_st="ok")
        self.assertTrue(ok, out)
        for src in ("peacock", "nbcumv", "tvmaze"):
            ok, out = check(facts(**{E_KEY: src}), episode_st="ok")
            self.assertFalse(ok, src)
            self.assertIn(f'{E_KEY} is "ok" but was last checked against {src}', out)

    def test_upcoming_guests_cannot_be_ok_from_listings_or_peacock(self):
        for src in ("tvmaze+interbridge", "peacock"):
            ok, out = check(facts(**{A_KEY: "bravo_schedule", G_KEY: src}), guests_st="ok")
            self.assertFalse(ok, src)
            self.assertIn(f'{G_KEY} is "ok" but was last checked against {src}', out)
        ok, out = check(facts(**{A_KEY: "bravo_schedule", G_KEY: "tvmaze+interbridge"}), guests_st="li")
        self.assertTrue(ok, out)


if __name__ == "__main__":
    unittest.main()
