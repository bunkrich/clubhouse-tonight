"""Tests for .github/same_day.py: Bravo's change to tonight or tomorrow goes up the same day, or nothing changes at all.

Built on the Dec 5, 2026 snapshot in tests/fixtures/dec5/ (UPDATED and the grid's read are both Dec 5). The build is a stand-in,
except in the last class, which runs the real ledger check.
"""
import csv, datetime as dt, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import logcheck, reconcile  # noqa: E402

_spec = importlib.util.spec_from_file_location("same_day", os.path.join(ROOT, ".github", "same_day.py"))
same_day = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(same_day)

FX = os.path.join(HERE, "fixtures", "dec5")
NOW = dt.datetime(2026, 12, 5, 18, 10, tzinfo=dt.timezone.utc)   # 1:10 PM ET
TONIGHT, TOMORROW = "2026-12-05", "2026-12-06"
HEADERS = {same_day.APPLY_LOG: "date,item,kind,from,to,result,reason\n",
           same_day.LEDGER: "date_logged,fact_type,show,air_date,value,source_name,source_url,status\n"}


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ct-same-day-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        for d in ("logs", "prefetch"):
            os.makedirs(os.path.join(self.root, d))
        shutil.copy(os.path.join(FX, "data.js"), os.path.join(self.root, "data.js"))
        for p, t in HEADERS.items():
            self.write(p, t)
        self.write("checked.json", "{}")
        with open(os.path.join(FX, "bravo-grid.json"), encoding="utf-8") as f:
            self.grid = json.load(f)
        self.builds = 0

    def write(self, path, text):
        with open(os.path.join(self.root, path), "w", encoding="utf-8") as f:
            f.write(text)

    def text(self, path):
        with open(os.path.join(self.root, path), encoding="utf-8") as f:
            return f.read()

    def row(self, night=TOMORROW, wwhl=False):
        """A new episode on the grid that the site also has."""
        site = reconcile.load_data(os.path.join(self.root, "data.js"))
        full = {reconcile.norm(v): k for k, v in site["FULL"].items()}
        for r in self.grid["rows"]:
            if r["night"] != night or not r.get("premiere"):
                continue
            is_wwhl = reconcile.norm(r["show"]) == reconcile.norm(reconcile.WWHL)
            if is_wwhl == wwhl and (wwhl or any(e[0] == night and e[2] == full.get(reconcile.norm(r["show"])) for e in site["EPISODES"])):
                return r
        self.fail(f"the fixture has no such row on {night}")

    def go(self, now=NOW, start="2026-12-01", problem=""):
        self.write("prefetch/bravo-grid.json", json.dumps(self.grid))

        def build(root):
            self.builds += 1
            return problem
        return same_day.run(self.root, now, start=start, build=build)

    def untouched(self):
        with open(os.path.join(FX, "data.js"), encoding="utf-8") as f:
            self.assertEqual(self.text("data.js"), f.read())
        for p, t in HEADERS.items():
            self.assertEqual(self.text(p), t)


class Publishes(Base):
    def test_a_moved_show_goes_up_with_its_log_and_ledger_rows(self):
        self.row()["time"] = "21:30"
        r = self.go()
        self.assertEqual(r["result"], "ready", r)
        self.assertEqual(r["needs_brent"], "no")
        self.assertRegex(r["title"], r"^Same-day update 2026-12-05: .*21:30$")
        self.assertNotIn("skip netlify", r["title"])
        self.assertEqual(self.builds, 1)
        log = list(csv.DictReader(self.text(same_day.APPLY_LOG).splitlines()))
        self.assertEqual([(x["kind"], x["to"], x["result"]) for x in log], [("time", "21:30", "applied")])
        self.assertTrue(log[0]["reason"].startswith("same-day update 13:10 ET: "))
        ledger = list(csv.DictReader(self.text(same_day.LEDGER).splitlines()))
        self.assertEqual([(x["fact_type"], x["air_date"], x["value"], x["source_name"], x["status"]) for x in ledger],
                         [("episode_time", TOMORROW, "21:30", "bravo_schedule", "ok")])

    def test_later_nights_wait_for_the_morning(self):
        """The fixture's own seven differences are all for Dec 14 to 17."""
        self.row()["time"] = "21:30"
        self.go()
        diff = reconcile.reconcile(self.grid, reconcile.load_data(os.path.join(self.root, "data.js")), TONIGHT)
        self.assertEqual(len(diff["items"]), 7)
        self.assertEqual(diff["tonight_or_tomorrow"], 0)


class ChangesNothing(Base):
    def test_when_tonight_and_tomorrow_already_match(self):
        self.assertEqual(self.go()["result"], "nothing")
        self.untouched()

    def test_before_the_start_date(self):
        self.row()["time"] = "21:30"
        self.assertEqual(self.go(start=same_day.START)["result"], "nothing")
        self.assertEqual(same_day.START, "2027-01-01")
        self.untouched()

    def test_when_the_morning_refresh_has_not_shipped(self):
        self.row()["time"] = "21:30"
        self.grid["read_at"] = "2026-12-06T07:00:00Z"
        r = self.go(now=dt.datetime(2026, 12, 6, 7, 5, tzinfo=dt.timezone.utc))
        self.assertIn("refresh hasn't shipped", r["summary"])
        self.untouched()

    def test_when_the_grid_is_from_yesterday(self):
        self.row()["time"] = "21:30"
        self.grid["read_at"] = "2026-12-04T18:05:00Z"
        self.assertIn("wasn't read today", self.go()["summary"])
        self.untouched()

    def test_when_the_difference_was_already_decided(self):
        r = self.row()
        show = next(k for k, v in reconcile.load_data(os.path.join(self.root, "data.js"))["FULL"].items() if reconcile.norm(v) == reconcile.norm(r["show"]))
        r["time"] = "21:30"
        self.write("checked.json", json.dumps({"decisions": {f"EP|{TOMORROW}|{show}|time": "a reason"}}))
        self.assertEqual(self.go()["result"], "nothing")
        self.untouched()


class HeldForAPerson(Base):
    def held(self, r):
        self.assertEqual((r["result"], r["needs_brent"]), ("held", "yes"), r)
        self.untouched()

    def test_a_show_bravo_pulled_holds_everything(self):
        """Code never deletes a row, and the build would stop on it, so the change it could make waits too."""
        self.row(wwhl=True)["time"] = "22:45"
        self.grid["rows"].remove(self.row())
        r = self.go()
        self.held(r)
        self.assertIn("no longer on Bravo's grid", r["summary"])
        self.assertEqual(self.builds, 0)

    def test_a_build_that_stops_puts_every_file_back(self):
        self.row()["time"] = "21:30"
        r = self.go(problem="build.py stopped: C49")
        self.held(r)
        self.assertIn("C49", r["summary"])

    def test_a_third_update_in_one_day_waits(self):
        self.row()["time"] = "21:30"
        rows = "".join(f"{TONIGHT},EP|{TOMORROW}|X,time,1,2,applied,same-day update {t} ET: grid read today\n" for t in ("10:20", "10:20", "12:05"))
        self.write(same_day.APPLY_LOG, HEADERS[same_day.APPLY_LOG] + rows)
        self.assertEqual(same_day.updates_today(self.text(same_day.APPLY_LOG), TONIGHT), 2)
        r = self.go()
        self.assertEqual((r["result"], r["needs_brent"]), ("held", "yes"))
        self.assertEqual(self.builds, 0)

    def test_an_unreadable_grid(self):
        self.write("prefetch/bravo-grid.json", "{")
        self.held(same_day.run(self.root, NOW, start="2026-12-01", build=lambda root: ""))


class Ledger(Base):
    def test_every_kind_it_can_apply_has_a_ledger_name_the_ledger_check_accepts(self):
        self.assertEqual(set(same_day.FACT), same_day.apply_grid.APPLY_KINDS)

    def test_the_real_ledger_check_accepts_its_rows(self):
        self.row()["time"] = "21:30"
        self.row(wwhl=True)["episode"] += 1
        old = self.text("data.js")
        self.assertEqual(self.go()["result"], "ready")
        self.assertEqual(logcheck.ledger_problems(self.root, today=TONIGHT, old_data=old), [])


class Workflow(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, ".github", "workflows", "prefetch.yml"), encoding="utf-8") as f:
            self.job = f.read().split("\n  same-day:\n")[1]

    def test_only_after_a_timed_or_hand_run_and_only_when_something_differs(self):
        cond = re.search(r"if: \$\{\{ (.*) \}\}", self.job).group(1)
        self.assertIn("github.event_name != 'push'", cond)
        self.assertIn("near != '0'", cond)

    def test_the_step_publishes_once_and_starts_over_when_main_moved(self):
        """The step's own script, with a stand-in same_day.py, against a real remote that moves before the first push."""
        script = re.search(r"id: same_day\n +run: \|\n((?: {10}.*\n)+)", self.job).group(1).replace("sleep 10", ":")
        script = re.sub(r"^ {10}", "", script, flags=re.M)
        tmp = tempfile.mkdtemp(prefix="ct-same-day-wf-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        env = {**os.environ, "RUNNER_TEMP": tmp, "GITHUB_OUTPUT": os.path.join(tmp, "out"), "GIT_CONFIG_GLOBAL": os.devnull, "TMP_DIR": tmp}

        def git(*a, cwd):
            r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.strip()
        origin, work, other = (os.path.join(tmp, d) for d in ("origin", "work", "other"))
        git("init", "-q", "--bare", "-b", "main", origin, cwd=tmp)
        git("clone", "-q", origin, work, cwd=tmp)
        os.makedirs(os.path.join(work, ".github"))
        with open(os.path.join(work, ".github", "same_day.py"), "w", encoding="utf-8") as f:
            f.write("import json,os,subprocess,sys\nt=os.environ['TMP_DIR']\nn=os.path.join(t,'tries')\n"
                    "c=int(open(n).read())+1 if os.path.exists(n) else 1\nopen(n,'w').write(str(c))\n"
                    "open('page.txt','w').write(open('src.txt').read()+' built')\n"
                    "if c==1:\n  o=os.path.join(t,'other')\n  open(os.path.join(o,'src.txt'),'w').write('new')\n"
                    "  subprocess.run(['git','-c','user.name=o','-c','user.email=o@o','commit','-qam','other'],cwd=o,check=True)\n"
                    "  subprocess.run(['git','push','-q','origin','HEAD:main'],cwd=o,check=True)\n"
                    "json.dump({'result':'ready','title':'Same-day update X','summary':'s','needs_brent':'no'},open(sys.argv[2],'w'))\n")
        with open(os.path.join(work, "src.txt"), "w", encoding="utf-8") as f:
            f.write("old")
        git("add", "-A", cwd=work)
        git("commit", "-qm", "first", cwd=work)
        git("push", "-q", "origin", "HEAD:main", cwd=work)
        git("clone", "-q", origin, other, cwd=tmp)
        r = subprocess.run(["bash", "-e", "-c", script], cwd=work, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(git("show", "main:page.txt", cwd=origin), "new built")   # built from the newest main, not merged
        self.assertEqual(git("log", "--format=%s", "main", cwd=origin).splitlines(), ["Same-day update X", "other", "first"])
        with open(env["GITHUB_OUTPUT"], encoding="utf-8") as f:
            self.assertIn("pushed=yes", f.read())


if __name__ == "__main__":
    unittest.main()
