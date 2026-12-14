"""Tests for the site accuracy log (.github/accuracy.py, Dec 14, 2026): what counts as a miss, which version of the site and which
grid are compared, and that a night is never scored without a grid read after it ended.
Run: python3 -m unittest discover tests
"""
import csv, datetime as dt, importlib.util, io, json, os, re, shutil, subprocess, sys, tempfile, textwrap, unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
_spec = importlib.util.spec_from_file_location("accuracy", os.path.join(ROOT, ".github", "accuracy.py"))
ac = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ac)
import logcheck  # noqa: E402

NIGHT = "2026-12-14"


def g_row(show, time, season, episode, title="", runtime=60, night=NIGHT, date=None):
    return {"night": night, "date": date or night, "time": time, "runtime": runtime, "show": show, "season": season, "episode": episode,
            "title": title, "premiere": True}


def grid(*rows, read_at="2026-12-15T11:14:00Z", tabs=(NIGHT, "2026-12-15")):
    return {"read_at": read_at, "tabs": list(tabs), "rows": list(rows)}


BD = g_row("Below Deck", "20:00", 13, 10, "Nauti Boys")
WWHL = g_row("Watch What Happens Live", "21:00", 23, 203, ".", 30)
# a later night on the grid, so the comparison's window reaches past the scored night, as it always does
NEXT = g_row("The Real Housewives of New York City", "20:00", 16, 14, "", 90, night="2026-12-15")


def site(episodes=None, airings=None):
    return {"EPISODES": episodes if episodes is not None else [[NIGHT, "20:00", "Below Deck", "S13 E10 · Nauti Boys", "ok", ""]],
            "WWHL": {"airings": airings if airings is not None else {NIGHT: [203, f"{NIGHT} 21:00", "ok"]}},
            "SHOWS": {"Below Deck": [], "RHONY": [], "WWHL": []}, "SKIPS": [],
            "FULL": {"Below Deck": "Below Deck", "RHONY": "The Real Housewives of New York City", "WWHL": "Watch What Happens Live with Andy Cohen"}}


def score(data, *rows, decisions=None, before=None):
    when = dt.datetime(2026, 12, 14, 6, 17, tzinfo=ac.ET)
    g = grid(*rows, NEXT)
    return ac.score(NIGHT, ("abc1234", when, data, decisions or {}), (ac.parse(g["read_at"]), g), before)


class Scoring(unittest.TestCase):
    def test_everything_right(self):
        r = score(site(), BD, WWHL)
        self.assertEqual((r["outcome"], r["airings"], r["right"], r["pct_right"], r["misses"]), ("scored", 2, 2, "100.0", ""))

    def test_each_kind_of_miss(self):
        cases = {
            "wrong_time": (site(), dict(BD, time="21:00"), WWHL), "wrong_episode": (site(), dict(BD, episode=11), WWHL),
            "wrong_title": (site(), dict(BD, title="Another Title"), WWHL), "wrong_runtime": (site(), dict(BD, runtime=75), WWHL),
            "missing": (site(episodes=[]), BD, WWHL), "extra": (site(), WWHL),
        }
        for column, (data, *rows) in cases.items():
            r = score(data, *rows)
            self.assertEqual((r["airings"], r["right"], r["pct_right"], r[column]), (2, 1, "50.0", 1), column)
            self.assertIn("Below Deck: ", r["misses"])

    def test_wwhl_misses_count_too(self):
        r = score(site(airings={NIGHT: [203, "2026-12-15 03:30", "ok"]}), BD, WWHL)
        self.assertEqual((r["right"], r["wrong_time"]), (1, 1))
        self.assertIn("WWHL: wwhl_time, site 2026-12-15 03:30, Bravo 2026-12-14 21:00", r["misses"])

    def test_one_airing_wrong_twice_is_one_airing(self):
        r = score(site(), dict(BD, time="21:00", runtime=75), WWHL)
        self.assertEqual((r["airings"], r["right"], r["wrong_time"], r["wrong_runtime"]), (2, 1, 1, 1))

    def test_a_quiet_night_has_no_percentage(self):
        r = score(site(episodes=[], airings={}))
        self.assertEqual((r["outcome"], r["airings"], r["pct_right"]), ("quiet", 0, ""))

    def test_left_off_on_purpose_is_not_a_miss(self):
        club = g_row("Extra Mile Club", "10:00", 1, 10, "Belgium")
        r = score(site(), BD, WWHL, club, decisions={f"EP|{NIGHT}|Extra Mile Club|missing_episode": "can't be confirmed"})
        self.assertEqual((r["airings"], r["right"], r["left_off"]), (2, 2, 1))
        self.assertIn("Extra Mile Club", r["note"])
        self.assertEqual(score(site(), BD, WWHL, club)["missing"], 1)

    def test_a_change_bravo_made_later_is_still_a_miss_but_says_so(self):
        moved = dict(BD, time="21:00")
        late = score(site(), moved, WWHL, before=grid(BD, WWHL, NEXT))
        self.assertEqual((late["right"], late["changed_late"]), (1, 1))
        self.assertIn("(Bravo changed it later)", late["misses"])
        known = score(site(), moved, WWHL, before=grid(moved, WWHL, NEXT))
        self.assertEqual((known["right"], known["changed_late"]), (1, 0))


class WhichGrid(unittest.TestCase):
    def test_only_a_read_after_the_night_that_still_has_its_tab(self):
        def at(text, tabs):
            g = grid(BD, read_at=text, tabs=tabs)
            return ac.parse(text), g
        evening = at("2026-12-15T02:00:00Z", [NIGHT])                # 9 PM that night: WWHL may not have aired
        late = at("2026-12-15T10:59:00Z", [NIGHT])                   # 5:59 AM: the night isn't over
        rolled = at("2026-12-15T11:10:00Z", ["2026-12-15"])          # the page had moved on
        good = at("2026-12-15T11:14:00Z", [NIGHT, "2026-12-15"])
        self.assertIsNone(ac.grid_after([evening, late, rolled], NIGHT))
        self.assertIs(ac.grid_after([evening, late, rolled, good], NIGHT)[1], good[1])


class Repo(unittest.TestCase):
    """The whole script on a small throwaway repo with its own history."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-accuracy-")
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        os.makedirs(os.path.join(self.d, "prefetch"))
        os.makedirs(os.path.join(self.d, "logs"))
        self.git("init", "-q", "-b", "main")

    def git(self, *args, when="2026-12-14T11:17:00Z"):
        env = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_COMMITTER_DATE": when, "GIT_AUTHOR_DATE": when}
        subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=self.d, check=True, env=env, capture_output=True)

    def commit(self, path, text, when):
        with open(os.path.join(self.d, path), "w", encoding="utf-8") as f:
            f.write(text)
        self.git("add", path)
        self.git("commit", "-q", "-m", path, when=when)

    def put_site(self, data, when):
        self.commit("data.js", "".join(f"const {k} = {json.dumps(v)};\n" for k, v in data.items()), when)

    def put_grid(self, g):
        self.commit("prefetch/bravo-grid.json", json.dumps(g), g["read_at"])

    def run_it(self, now, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            ac.main(["--root", self.d, "--now", now, *args])
        return out.getvalue()

    def log(self):
        return ac.read_log(os.path.join(self.d, ac.LOG))

    def test_scores_what_was_up_at_8_pm_not_the_fix_made_later(self):
        self.put_site(site(episodes=[]), "2026-12-14T11:17:00Z")
        self.put_site(site(), "2026-12-15T01:30:00Z")  # 8:30 PM ET: too late for a visitor at 8
        self.put_grid(grid(BD, WWHL, NEXT))
        self.run_it("2026-12-15T11:20:00Z", "--from", NIGHT)
        self.assertEqual([(r["night"], r["missing"], r["pct_right"]) for r in self.log()], [(NIGHT, "1", "50.0")])

    def test_each_night_is_scored_once(self):
        self.put_site(site(), "2026-12-14T11:17:00Z")
        self.put_grid(grid(BD, WWHL, NEXT))
        self.run_it("2026-12-15T11:20:00Z", "--from", NIGHT)
        self.assertIn("no new night to score", self.run_it("2026-12-15T23:20:00Z"))
        self.assertEqual(len(self.log()), 1)

    def test_a_night_waits_for_its_read_then_is_logged_as_not_scored(self):
        self.put_site(site(), "2026-12-14T11:17:00Z")
        self.put_grid(grid(BD, WWHL, NEXT, read_at="2026-12-14T11:14:00Z"))  # that morning's read: not evidence of what aired
        self.run_it("2026-12-15T11:20:00Z", "--from", NIGHT)
        self.assertEqual(self.log(), [])
        self.run_it("2026-12-18T11:20:00Z", "--from", NIGHT)
        self.assertEqual([(r["night"], r["outcome"], r["pct_right"]) for r in self.log()], [(NIGHT, "not_scored", "")])

    def test_dry_run_writes_nothing(self):
        self.put_site(site(), "2026-12-14T11:17:00Z")
        self.put_grid(grid(BD, WWHL, NEXT))
        self.assertIn("2 of 2 right", self.run_it("2026-12-15T11:20:00Z", "--from", NIGHT, "--dry-run"))
        self.assertEqual(self.log(), [])


class RealHistory(unittest.TestCase):
    """This repo's own grids and site versions."""

    def setUp(self):
        if subprocess.run(["git", "cat-file", "-e", "b2f570a"], cwd=ROOT, capture_output=True).returncode:
            self.skipTest("history not in this clone")
        self.h = ac.History(ROOT, "b2f570a")

    def test_the_backfilled_rows_can_be_made_again(self):
        made = ac.new_rows(self.h, "2026-12-03", ac.parse("2026-12-14T16:00:00Z"), "backfilled Dec 14 2026 from git history")
        logged = [r for r in ac.read_log(os.path.join(ROOT, ac.LOG)) if r["night"] <= "2026-12-13"]
        short = lambda r: {k: (str(v)[:7] if k == "site_commit" else str(v)) for k, v in r.items()}
        self.assertEqual([short(r) for r in made], [short(r) for r in logged])

    def test_it_finds_the_gaps_the_dec_5_deep_dive_found(self):
        # the site as it was on the morning of Dec 5, against the grid read that afternoon
        old = self.h.site_at(ac.at("2026-12-05", 8))
        after = next(x for x in self.h.grids() if x[0] > ac.at("2026-12-05", 13))
        found = {n: ac.score(n, old, after) for n in ("2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17")}
        self.assertEqual({n: (r["missing"], r["wrong_runtime"]) for n, r in found.items()},
                         {"2026-12-14": (1, 0), "2026-12-15": (1, 1), "2026-12-16": (1, 1), "2026-12-17": (2, 0)})


class Wiring(unittest.TestCase):
    def test_the_log_is_append_only_and_matches_the_header(self):
        self.assertIn(ac.LOG, logcheck.APPEND_ONLY)
        with open(os.path.join(ROOT, ac.LOG), encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], ac.HEADER)
        self.assertEqual([r[0] for r in rows[1:]], sorted({r[0] for r in rows[1:]}))

    def test_the_workflow_only_commits_the_log(self):
        with open(os.path.join(ROOT, ".github", "workflows", "accuracy.yml"), encoding="utf-8") as f:
            yml = f.read()
        self.assertEqual(re.findall(r"git add (.+)", yml), ["logs/accuracy-log.csv"])
        self.assertIn("[skip netlify]", yml)
        self.assertNotIn("DISCORD_ALERTS_WEBHOOK", yml)


if __name__ == "__main__":
    unittest.main()
