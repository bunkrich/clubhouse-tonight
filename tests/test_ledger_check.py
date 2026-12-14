"""Tests for the source ledger check (python3 logcheck.py --ledger, Dec 14, 2026).

Rule: a fact the daily refresh adds or changes in data.js has a row in logs/source-ledger.csv dated that day. Two things matter
as much as the rule: it must never stop the build or the weekly deep dive, and it must never hold up a morning that can't ship.
Run: python3 -m unittest discover tests
"""
import contextlib, copy, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import apply_grid, logcheck  # noqa: E402

TODAY = "2026-12-11"
HEAD = "date_logged,fact_type,show,air_date,value,source_name,source_url,status\n"
DATA = {
    "EPISODES": [["2026-12-02", "20:00", "RHOSLC", "S7 E12 · Old One", "ok", "x"],
                 ["2026-12-15", "20:00", "RHONY", "S16 E14", "ok", "", None, "", 90],
                 ["2026-12-16", "20:00", "RHOSLC", "S7 E14 · Roast Redux", "li", "words"]],
    "WWHL": {"airings": {"2026-12-02": [196, "2026-12-03 03:00", "ok"], "2026-12-14": [203, "2026-12-14 21:00", "ok"]},
             "guests": {"2026-12-02": ["A & B", "ok"], "2026-12-14": ["C & D", "li"]}},
    "REUNIONS": [["RHOP", "RHOP Season 11 reunion", "Nothing announced yet", "chk", ""]],
    "PREMIERES": [{"date": "2027-01-19", "time": "", "show": "RHONJ", "title": "RHONJ S15", "st": "ok"}],
    "AFTERSHOWS": [{"show": "RHONY", "title": "After Show", "on": True, "time": "21:00", "pk": True, "st": "ok"}],
    "RADAR": [["RHOBH Season 16", "Filming", "rep", "https://example.com", "2026-12-10"]],
}


def edit(fn):
    d = copy.deepcopy(DATA)
    fn(d)
    return logcheck.changed_facts(DATA, d, TODAY)


def kinds(facts):
    return [(f[0][0], f[1], f[2]) for f in facts]


def js(d):
    return "".join(f"const {k} = {json.dumps(v)};\n" for k, v in d.items())


class ChangedFacts(unittest.TestCase):
    def one(self, fn, kind, show, night):
        self.assertEqual(kinds(edit(fn)), [(kind, show, night)])

    def test_each_kind_of_change_is_seen(self):
        e = lambda i, j, v: lambda d: d["EPISODES"][i].__setitem__(j, v)
        self.one(e(1, 1, "21:00"), "episode_time", "RHONY", "2026-12-15")
        self.one(e(1, 3, "S16 E15"), "episode_number", "RHONY", "2026-12-15")
        self.one(e(1, 3, "S16 E14 · The Princess"), "episode_title", "RHONY", "2026-12-15")
        self.one(e(1, 8, 75), "runtime", "RHONY", "2026-12-15")
        self.one(e(1, 6, "2026-12-14"), "peacock_early_drop", "RHONY", "2026-12-15")
        self.one(e(1, 7, "https://www.peacocktv.com/x"), "peacock_link", "RHONY", "2026-12-15")
        self.one(e(2, 4, "ok"), "episode_time", "RHOSLC", "2026-12-16")  # li -> ok is a change too
        self.one(lambda d: d["EPISODES"].append(["2026-12-22", "20:00", "RHONY", "S16 E15", "ok", ""]), "episode_added", "RHONY", "2026-12-22")
        self.one(lambda d: d["EPISODES"].pop(1), "episode_removed", "RHONY", "2026-12-15")
        self.one(lambda d: d["WWHL"]["airings"].__setitem__("2026-12-20", [207, "2026-12-20 21:00", "ok"]), "wwhl_airtime", "WWHL", "2026-12-20")
        self.one(lambda d: d["WWHL"]["airings"].__setitem__("2026-12-14", [203, "2026-12-15 03:00", "ok"]), "wwhl_airtime", "WWHL", "2026-12-14")
        self.one(lambda d: d["WWHL"]["airings"].__setitem__("2026-12-14", [204, "2026-12-14 21:00", "ok"]), "wwhl_episode_number", "WWHL", "2026-12-14")
        self.one(lambda d: d["WWHL"]["airings"].__setitem__("2026-12-14", [203, "2026-12-14 21:00", "li"]), "wwhl_airtime", "WWHL", "2026-12-14")
        self.one(lambda d: d["WWHL"]["guests"].__setitem__("2026-12-14", ["C & D", "ok"]), "wwhl_guests", "WWHL", "2026-12-14")
        self.one(lambda d: d["REUNIONS"][0].__setitem__(2, "Taped"), "reunion", "RHOP", None)
        self.one(lambda d: d["PREMIERES"][0].__setitem__("time", "20:00"), "premiere_date", "RHONJ", None)
        self.one(lambda d: d["AFTERSHOWS"][0].__setitem__("pk", False), "aftershow", "RHONY", None)
        self.one(lambda d: d["RADAR"][0].__setitem__(1, "Wrapped"), "radar_item", None, None)

    def test_housekeeping_is_not_a_change(self):
        def tidy(d):
            d["EPISODES"].pop(0)                          # its night has passed
            d["WWHL"]["airings"].pop("2026-12-02")
            d["WWHL"]["guests"].pop("2026-12-02")
            d["EPISODES"][0][5] = "A synopsis."           # our own words
            d["EPISODES"][1] += [None, "", 60]             # 60 is what a blank runtime means
            d["RADAR"][0][4] = TODAY                      # re-verified
        self.assertEqual(edit(tidy), [])

    def test_a_new_episode_needs_one_row_not_one_per_field(self):
        facts = edit(lambda d: d["EPISODES"].append(["2026-12-22", "20:00", "RHONY", "S16 E15 · T", "ok", "", None, "https://p", 75]))
        self.assertEqual(len(facts), 1)


class MissingRows(unittest.TestCase):
    FACT = (("wwhl_guests",), "WWHL", "2026-12-14", "guests")

    def row(self, **kw):
        return {"date_logged": TODAY, "fact_type": "wwhl_guests", "show": "WWHL", "air_date": "2026-12-14", "source_name": "tvmaze", **kw}

    def test_a_matching_row_covers_the_fact(self):
        self.assertEqual(logcheck.missing_rows([self.FACT], [self.row()]), [])

    def test_the_wrong_night_show_kind_or_no_source_does_not(self):
        for kw in ({"air_date": "2026-12-15"}, {"show": "RHONY"}, {"fact_type": "wwhl_airtime"}, {"source_name": " "}):
            self.assertEqual(logcheck.missing_rows([self.FACT], [self.row(**kw)]), [self.FACT], kw)

    def test_each_radar_item_needs_its_own_row(self):
        item = (("radar_item",), None, None, "radar: x")
        row = self.row(fact_type="radar_item", show="RHOBH", air_date="")
        self.assertEqual(len(logcheck.missing_rows([item, item], [row])), 1)
        self.assertEqual(logcheck.missing_rows([item, item], [row, row]), [])


class Command(unittest.TestCase):
    """The command itself, on a throwaway repo whose last commit is yesterday's site."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-ledger-")
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        os.makedirs(os.path.join(self.d, "logs"))
        self.write("data.js", js(DATA))
        self.write(logcheck.LEDGER, HEAD)
        self.write(logcheck.OPS, "date,outcome\n2026-12-10,ok\n")
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "yesterday"]):
            subprocess.run(cmd, cwd=self.d, check=True, env=env, capture_output=True)
        p = mock.patch.object(logcheck, "_today", lambda: TODAY)
        p.start()
        self.addCleanup(p.stop)

    def write(self, path, text):
        with open(os.path.join(self.d, path), "w", encoding="utf-8") as f:
            f.write(text)

    def change_guests(self):
        d = copy.deepcopy(DATA)
        d["WWHL"]["guests"]["2026-12-14"] = ["C & D", "ok"]
        self.write("data.js", js(d))

    def run_it(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = logcheck.main([*args, self.d])
        return code, out.getvalue()

    def test_nothing_changed(self):
        code, text = self.run_it("--ledger")
        self.assertEqual((code, text[:9]), (0, "ledger ok"))

    def test_a_missing_row_is_named_and_adding_it_passes(self):
        self.change_guests()
        code, text = self.run_it("--ledger")
        self.assertEqual(code, 1)
        self.assertIn("no row dated 2026-12-11 for WWHL 2026-12-14 (guests C & D ok); fact_type wwhl_guests", text)
        self.write(logcheck.LEDGER, HEAD + '2026-12-11,wwhl_guests,WWHL,2026-12-14,"C & D",peacock,"https://www.peacocktv.com/x",ok\n')
        self.assertEqual(self.run_it("--ledger")[0], 0)

    def test_yesterdays_row_does_not_count(self):
        self.change_guests()
        self.write(logcheck.LEDGER, HEAD + '2026-12-10,wwhl_guests,WWHL,2026-12-14,"C & D",tvmaze,"https://x",li\n')
        self.assertEqual(self.run_it("--ledger")[0], 1)

    def test_a_failed_run_ships_nothing_so_nothing_is_asked_for(self):
        self.change_guests()
        self.write(logcheck.OPS, "date,outcome\n2026-12-10,ok\n2026-12-11,failed\n")
        self.assertEqual(self.run_it("--ledger")[0], 0)

    def test_a_check_that_breaks_says_so_and_lets_the_run_go_on(self):
        self.write("data.js", "this is not javascript (")
        code, text = self.run_it("--ledger")
        self.assertEqual(code, 0)
        self.assertIn("could not run", text)
        self.assertNotIn("ledger ok", text)

    def test_the_plain_check_and_the_build_never_look_at_the_ledger(self):
        # the weekly deep dive runs the plain command after changing facts it may not log, and the build runs before the ledger is written
        self.change_guests()
        self.assertEqual(self.run_it(), (0, "logs ok: nothing lost or changed since the last commit\n"))
        self.assertEqual(logcheck.problems(self.d), [])


class Routines(unittest.TestCase):
    def text(self, name):
        with open(os.path.join(ROOT, "docs", "routines", name), encoding="utf-8") as f:
            return f.read()

    def test_only_the_daily_refresh_runs_it(self):
        self.assertIn("python3 logcheck.py --ledger", self.text("daily.md"))
        self.assertNotIn("--ledger", self.text("weekly.md"))


class RealRuns(unittest.TestCase):
    """The daily refreshes of Dec 7 to 13, 2026, from this repo's own history."""

    def show(self, ref, path):
        r = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            self.skipTest(f"{ref} is not in this clone")
        return r.stdout

    def missing(self, commit, day):
        with tempfile.TemporaryDirectory() as d:
            sides = []
            for name, ref in (("a.js", commit + "^"), ("b.js", commit)):
                with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                    f.write(self.show(ref, "data.js"))
                sides.append(apply_grid.full_load(os.path.join(d, name)))
        rows = [r for r in logcheck._dicts(self.show(commit, logcheck.LEDGER)) if r["date_logged"] == day]
        facts = logcheck.changed_facts(*sides, day)
        return len(facts), [(f[1], f[3][:20]) for f in logcheck.missing_rows(facts, rows)]

    def test_replay(self):
        self.assertEqual(self.missing("15444bf", "2026-12-07"), (5, [("RHONY", "reunion: Taped Nov 1")]))
        self.assertEqual(self.missing("e73a49c", "2026-12-08"), (7, []))
        self.assertEqual(self.missing("a22709e", "2026-12-09"), (0, []))  # its own count said 1 fact changed: a synopsis
        self.assertEqual(self.missing("c616e4a", "2026-12-10"), (5, []))
        self.assertEqual(self.missing("ab4dd86", "2026-12-11"), (6, []))
        self.assertEqual(self.missing("0544648", "2026-12-12"), (4, []))
        self.assertEqual(self.missing("4b0eee1", "2026-12-13"), (5, []))


if __name__ == "__main__":
    unittest.main()
