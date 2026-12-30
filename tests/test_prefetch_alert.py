"""Tests for how a prefetch run is judged (.github/prefetch_alert.py), the one retry of the grid read, and the workflow
steps that act on the answer. No network: curl and the incident script are replaced by stand-ins.

The bug: on the evenings of Dec 9 and Dec 11, 2026 a re-read of Bravo's grid failed hours after that morning's read had
worked. Nothing on the site was weaker, but Healthchecks went DOWN, #alerts got a card and the incident routine started.
Run: python3 -m unittest discover tests
"""
import datetime as dt, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, textwrap, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, ".github", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


pa = load_script("prefetch_alert")
pf = load_script("prefetch")
TIMEOUT = "bravo_grid: could not read Bravo schedule: page.waitForSelector: Timeout 20000ms exceeded."


def status(ok=True, tv="ok", errors=()):
    return {"bravo_grid": {"ok": ok}, "tvmaze": {"state": tv}, "errors": list(errors)}


def grid(read_at, rows=1):
    return {"read_at": read_at, "rows": [{}] * rows}


def at(text):
    return dt.datetime.fromisoformat(text)


class Levels(unittest.TestCase):
    EVENING = at("2026-12-11T19:52:00-05:00")

    def judge(self, st, g, now=None, job="success"):
        d = pa.decide(job, st, g, now or self.EVENING)
        return d["level"], d["ping"], d["card"], d["incident"]

    def test_a_good_read(self):
        self.assertEqual(self.judge(status(), grid("2026-12-12T00:52:00Z")), ("ok", "success", "ok", "no"))

    def test_tvmaze_trouble_is_partial_and_never_alarms(self):
        for tv in ("partial", "failed"):
            self.assertEqual(self.judge(status(tv=tv), grid("2026-12-12T00:52:00Z")), ("partial", "success", "partial", "no"))

    def test_dec_11_evening_failure_is_partial_not_an_alarm(self):
        self.assertEqual(self.judge(status(False, errors=[TIMEOUT]), grid("2026-12-11T11:15:10Z")), ("partial", "log", "partial", "no"))

    def test_a_failed_read_never_sends_a_success_ping(self):
        for read_at in ("2026-12-11T11:15:10Z", "2026-12-10T11:15:10Z", "2026-12-01T11:15:10Z", None):
            self.assertNotEqual(self.judge(status(False), grid(read_at))[1], "success")

    def test_no_read_today_alarms_even_when_yesterdays_is_recent(self):
        # 5:37 AM, and the newest grid is from 10:46 last night: the daily refresh would have to fall back to TV listings
        self.assertEqual(self.judge(status(False), grid("2026-12-11T03:46:00Z"), at("2026-12-11T05:37:00-05:00")),
                         ("stale", "fail", "failed", "yes"))

    def test_today_means_new_york_not_utc(self):
        # 00:30 UTC on Dec 11 is 7:30 PM on Dec 10 in New York
        g = grid("2026-12-11T00:30:00Z")
        self.assertEqual(self.judge(status(False), g, at("2026-12-10T21:00:00-05:00"))[0], "partial")
        self.assertEqual(self.judge(status(False), g, at("2026-12-11T06:15:00-05:00"))[0], "stale")

    def test_over_36_hours_or_nothing_saved_is_an_outage(self):
        for g in (grid("2026-12-10T06:00:00Z"), grid(None), grid("2026-12-11T11:15:10Z", rows=0), {}, None, []):
            self.assertEqual(self.judge(status(False), g), ("outage", "fail", "failed", "yes"), g)

    def test_a_job_that_failed_alarms_whatever_the_files_say(self):
        for job in ("failure", "cancelled", ""):
            self.assertEqual(self.judge(status(), grid("2026-12-12T00:52:00Z"), job=job), ("broken", "fail", "failed", "yes"))

    def test_an_unreadable_status_file_is_not_a_success(self):
        for st in (None, {}, [], {"bravo_grid": None}):
            self.assertNotEqual(pa.decide("success", st, grid("2026-12-11T11:15:10Z"), self.EVENING)["ping"], "success")

    def test_the_incident_text_stays_the_same_from_run_to_run(self):
        # fire_incident.py builds the fingerprint from it; a date or an age in there would open a new incident every time
        a = pa.decide("success", status(False, errors=[TIMEOUT]), grid("2026-12-10T11:15:10Z"), self.EVENING)
        b = pa.decide("success", status(False, errors=[TIMEOUT]), grid("2026-12-09T23:15:10Z"), at("2026-12-12T05:40:00-05:00"))
        self.assertEqual(a["incident_reason"], b["incident_reason"])
        self.assertIn("Timeout", a["incident_reason"])


class Retry(unittest.TestCase):
    def run_grid(self, *answers):
        answers = list(answers)

        def fake(errors):
            a = answers.pop(0)
            if isinstance(a, str):
                errors.append(a)
                return None
            return a
        errors = []
        with mock.patch.object(pf, "read_grid", fake), mock.patch.object(pf.time, "sleep") as nap:
            return pf.bravo_grid(errors), errors, nap.call_count, len(answers)

    def test_a_good_first_read_is_not_repeated(self):
        self.assertEqual(self.run_grid({"rows": [1]}, "never asked"), ({"rows": [1]}, [], 0, 1))

    def test_a_second_try_saves_the_read_and_the_log_says_so(self):
        got, errors, naps, _ = self.run_grid(TIMEOUT, {"rows": [1]})
        self.assertEqual(got, {"rows": [1]})
        self.assertEqual(errors, [TIMEOUT, "bravo_grid: try 2 worked"])
        self.assertEqual(naps, 1)

    def test_two_failures_give_up(self):
        got, errors, _, left = self.run_grid(TIMEOUT, TIMEOUT, "never asked")
        self.assertIsNone(got)
        self.assertEqual(errors, [TIMEOUT, TIMEOUT + " (try 2)"])
        self.assertEqual(left, 1)


class WorkflowSteps(unittest.TestCase):
    """Runs the real step scripts from prefetch.yml, with a stand-in curl that writes down the address it was given."""

    def setUp(self):
        with open(os.path.join(ROOT, ".github", "workflows", "prefetch.yml"), encoding="utf-8") as f:
            self.yml = f.read().split("\n  same-day:\n")[0]  # the prefetch job's steps; tests/test_same_day.py covers the other job
        self.tmp = tempfile.mkdtemp(prefix="ct-alert-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        os.makedirs(os.path.join(self.tmp, "bin"))
        os.makedirs(os.path.join(self.tmp, "prefetch"))
        shutil.copytree(os.path.join(ROOT, ".github"), os.path.join(self.tmp, ".github"))
        with open(os.path.join(self.tmp, "bin", "curl"), "w") as f:
            f.write('#!/bin/sh\nfor a in "$@"; do last="$a"; done\necho "$last" >> curl.txt\n')
        os.chmod(os.path.join(self.tmp, "bin", "curl"), 0o755)
        with open(os.path.join(self.tmp, "prefetch", "run-log.csv"), "w") as f:
            f.write("date_et,outcome\n2026-12-11,partial\n")

    def step(self, name):
        m = re.search(r"      - name: " + re.escape(name) + r"\n(.*?)(?=\n      - |\n\n      #|\Z)", self.yml, re.S)
        return textwrap.dedent(m.group(1).split("run: |\n", 1)[1])

    def sh(self, script, **env):
        path = os.path.join(self.tmp, "bin") + os.pathsep + os.path.dirname(sys.executable) + os.pathsep + os.environ["PATH"]
        out = os.path.join(self.tmp, "out.txt")
        open(out, "w").close()
        r = subprocess.run(["bash", "-e", "-c", script], cwd=self.tmp, capture_output=True, text=True,
                           env={**os.environ, "PATH": path, "GITHUB_OUTPUT": out, "RUNNER_TEMP": self.tmp, **env})
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(out) as f:
            return r.stdout, dict(l.rstrip("\n").split("=", 1) for l in f if "=" in l)

    def save(self, name, obj):
        with open(os.path.join(self.tmp, "prefetch", name), "w") as f:
            json.dump(obj, f)

    def pinged(self, outputs):
        self.sh(self.step("Ping Healthchecks"), HC_PREFETCH_URL="https://hc.example/abc", PING=outputs.get("ping", ""), REASON=outputs.get("reason", ""))
        with open(os.path.join(self.tmp, "curl.txt")) as f:
            return f.read().split()[-1]

    def test_the_ping_matches_the_decision(self):
        now = dt.datetime.now(dt.timezone.utc)
        fresh, old = now.isoformat(), (now - dt.timedelta(days=3)).isoformat()
        for st, read_at, job, want in ((status(), fresh, "success", ""), (status(False, errors=[TIMEOUT]), fresh, "success", "/log"),
                                       (status(False, errors=[TIMEOUT]), old, "success", "/fail"), (status(), fresh, "failure", "/fail")):
            self.save("status.json", st)
            self.save("bravo-grid.json", grid(read_at))
            _, out = self.sh(self.step("Decide how bad this run was"), JOB_STATUS=job)
            self.assertEqual(self.pinged(out), "https://hc.example/abc" + want)

    def test_a_broken_decision_script_alarms(self):
        with open(os.path.join(self.tmp, ".github", "prefetch_alert.py"), "w") as f:
            f.write("raise RuntimeError\n")
        _, out = self.sh(self.step("Decide how bad this run was"), JOB_STATUS="success")
        self.assertEqual((out["ping"], out["card"], out["incident"]), ("fail", "failed", "yes"))
        self.assertEqual(self.pinged(out), "https://hc.example/abc/fail")

    def test_no_answer_at_all_alarms(self):
        self.assertEqual(self.pinged({}), "https://hc.example/abc/fail")

    def test_the_incident_routine_only_starts_for_an_alarm(self):
        with open(os.path.join(self.tmp, ".github", "scripts", "fire_incident.py"), "w") as f:
            f.write("print('FIRED')\n")
        step = self.step("Start the incident routine when the prefetch failed")
        for incident, fires in (("no", False), ("yes", True), ("", True)):
            text, _ = self.sh(step, INCIDENT=incident, INCIDENT_REASON="x", RUN_URL="-")
            self.assertEqual("FIRED" in text, fires, incident)

    def test_nothing_is_called_a_morning_run(self):
        # the timed runs start in the afternoon or evening; a 9:56 PM card that said "Morning prefetch" was misleading
        self.assertNotRegex(self.yml, r'(?m)^name: .*Morning|--job "Morning|reason="Morning')


if __name__ == "__main__":
    unittest.main()
