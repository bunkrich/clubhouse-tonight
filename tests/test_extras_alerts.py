"""Tests for the Discord step of the weekly Extras data refresh (.github/workflows/extras-refresh.yml, Dec 14, 2026): a failed run, or
one GitHub refused a pull request for, must reach #alerts. Runs the step's real script with a stand-in for the card script's posting.
Run: python3 -m unittest discover tests
"""
import datetime as dt, json, os, re, shutil, subprocess, tempfile, textwrap, unittest
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKFLOW = os.path.join(ROOT, ".github", "workflows", "extras-refresh.yml")
HEAD = ("run_at,outcome,franchises_checked,seasons_added,episodes_added,counts_changed,partial_cleared,stale_peacock_links,broken_refs,"
        "conflicts_found,conflicts_open,validation_errors,needs_brent,pr\n")


def step(name):
    with open(WORKFLOW, encoding="utf-8") as f:
        text = f.read()
    part = text[text.index(f"- name: {name}\n"):]
    part = part[:part.index("\n      - name:", 10)] if "\n      - name:" in part[10:] else part
    return part, textwrap.dedent(part[part.index("run: |\n") + 7:])


class DiscordStep(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-extras-")
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        os.makedirs(os.path.join(self.d, "logs"))
        os.makedirs(os.path.join(self.d, ".github", "scripts"))
        shutil.copy(os.path.join(ROOT, ".github", "scripts", "discord_notify.py"), os.path.join(self.d, ".github", "scripts"))
        self.today = dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()

    def cards(self, row, job="success"):
        if row is not None:
            with open(os.path.join(self.d, "logs", "extras-log.csv"), "w", encoding="utf-8") as f:
                f.write(HEAD + row + "\n")
        script = step("Post to Discord")[1].replace('"Extras data refresh" "$@"', '"Extras data refresh" --dry-run "$@"')
        self.assertIn("--dry-run", script)  # nothing is ever posted from a test
        env = {k: v for k, v in os.environ.items() if not k.startswith(("DISCORD_", "GITHUB_"))}
        r = subprocess.run(["bash", "-e", "-c", script], cwd=self.d, env={**env, "JOB_STATUS": job}, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        text = lambda c: c and c["embeds"][0]["description"]
        return text(out["run_logs"]), text(out["alerts"])

    def row(self, outcome, needs="", pr="", day=None):
        return f"{day or self.today}T10:52-05:00,{outcome},13,0,2185,3,0,0,0,1,1,0,{needs},{pr}"

    def test_a_refused_pull_request_reaches_alerts(self):
        log, alert = self.cards(self.row("partial", "PR creation refused; data is on branch extras-refresh/x"))
        self.assertIn("partial", log)
        self.assertEqual(alert, "PR creation refused; data is on branch extras-refresh/x")

    def test_a_failed_refresh_reaches_alerts(self):
        self.assertIn("refresh crashed", self.cards(self.row("failed", "refresh crashed: x"))[1])

    def test_a_good_run_is_only_a_log_line(self):
        log, alert = self.cards(self.row("ok", pr="https://github.com/x/pull/1"))
        self.assertIn("ok", log)
        self.assertIsNone(alert)

    def test_a_broken_step_is_a_failure_even_when_the_row_says_ok(self):
        log, alert = self.cards(self.row("ok"), job="failure")
        self.assertIn("failed", log)
        self.assertIsNotNone(alert)

    def test_an_old_row_is_never_passed_off_as_this_run(self):
        for row in (self.row("ok", day="2026-12-09"), None):
            log, alert = self.cards(row, job="failure")
            self.assertIn("before it could write its log row", log)
            self.assertIsNotNone(alert)

    def test_it_is_the_last_step_and_always_runs(self):
        part, _ = step("Post to Discord")
        self.assertIn("if: always()", part)
        with open(WORKFLOW, encoding="utf-8") as f:
            names = re.findall(r"- name: (.+)", f.read())
        self.assertEqual(names[-2:], ["Log the run on main (always, even on failure)", "Post to Discord"])


if __name__ == "__main__":
    unittest.main()
