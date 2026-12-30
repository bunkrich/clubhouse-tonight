"""The prefetch workflow's Playwright install and its backup times (audit ENG-09 and DATA-13).

- The Dec 16 outage (incident PR #148, npm ETARGET on @opentelemetry/api-logs) came from package.json's @netlify/blobs tree,
  which `npm install playwright@1` in the repo root installed too. Playwright is now pinned and installed in its own
  folder, so only playwright and playwright-core are installed, and bravo_grid.js finds it through NODE_PATH.
- GitHub started every timed run 5 to 9.5 hours late from Dec 17 to 23 (7:47 UTC ran at 13:38-17:15 UTC). A grid helps
  tonight and tomorrow only if it was read today, Eastern time (apply_grid.py), so at least one timed run must land between
  midnight and the 6:13 AM ET refresh, whether GitHub is that late or on time.
The install step's own script is run here with stand-ins for npm and the Playwright CLI: nothing is downloaded.
"""
import datetime as dt
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ET = ZoneInfo("America/New_York")
REFRESH = dt.time(6, 13)
LATE = (dt.timedelta(hours=4, minutes=56), dt.timedelta(hours=9, minutes=28))   # the fastest and slowest start, Dec 17-23
ON_TIME = (dt.timedelta(0), dt.timedelta(hours=1))


def workflow():
    with open(os.path.join(ROOT, ".github", "workflows", "prefetch.yml"), encoding="utf-8") as f:
        return f.read()


def install_step():
    """The env and run script of the "Install Playwright" step."""
    m = re.search(r"- name: Install Playwright[^\n]*\n((?: {8}[^\n]*\n|\n)+)", workflow())
    if not m:
        raise AssertionError("no Install Playwright step in prefetch.yml")
    block = m.group(1)
    version = re.search(r'^ {10}PLAYWRIGHT_VERSION: "([^"]+)"$', block, re.M)
    run = re.search(r"^ {8}run: \|\n((?: {10}[^\n]*\n)+)", block, re.M)
    if not version or not run:
        raise AssertionError("the install step needs a PLAYWRIGHT_VERSION and a run script")
    return version.group(1), "".join(l[10:] for l in run.group(1).splitlines(True))


def crons():
    return re.findall(r'^ +- cron: "(\d+) (\d+) \* \* \*"', workflow(), re.M)


class Install(unittest.TestCase):
    def test_the_version_is_exact(self):
        version, script = install_step()
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")
        self.assertNotIn("playwright@1\n", workflow())

    def test_the_repos_package_json_is_never_installed(self):
        """Every npm install in the workflow names its own folder: in the repo root, npm would also install @netlify/blobs."""
        for line in re.findall(r"^.*\bnpm (?:install|i|ci)\b.*$", workflow(), re.M):
            self.assertIn('--prefix "$pw"', line, line)
        self.assertNotIn("npx playwright", workflow(), "npx could fetch a different Playwright than the pinned one")

    def test_the_step_installs_the_pinned_version_and_its_own_browser(self):
        version, script = install_step()
        tmp = tempfile.mkdtemp(prefix="ct-pw-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        bin_dir, runner_temp, repo = (os.path.join(tmp, d) for d in ("bin", "runner", "repo"))
        for d in (bin_dir, runner_temp, repo):
            os.makedirs(d)
        with open(os.path.join(repo, "package.json"), "w", encoding="utf-8") as f:
            f.write('{"dependencies": {"@netlify/blobs": "^11.1.12"}}\n')
        # stand-in npm: writes down its arguments and lays out what the real one would
        with open(os.path.join(bin_dir, "npm"), "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\necho "npm $*" >> "$LOG"\n'
                    'while [ "$1" != "--prefix" ]; do shift; done; p="$2"\n'
                    'mkdir -p "$p/node_modules/.bin" "$p/node_modules/playwright"\n'
                    'echo "module.exports = { chromium: \'TEST FIXTURE\' };" > "$p/node_modules/playwright/index.js"\n'
                    'printf \'#!/bin/sh\\necho "playwright $*" >> "$LOG"\\n\' > "$p/node_modules/.bin/playwright"\n'
                    'chmod +x "$p/node_modules/.bin/playwright"\n')
        os.chmod(os.path.join(bin_dir, "npm"), 0o755)
        log, github_env = os.path.join(tmp, "log.txt"), os.path.join(tmp, "github_env")
        env = {**os.environ, "PATH": bin_dir + os.pathsep + os.environ["PATH"], "RUNNER_TEMP": runner_temp, "GITHUB_ENV": github_env,
               "LOG": log, "PLAYWRIGHT_VERSION": version}
        r = subprocess.run(["bash", "-e", "-c", script], cwd=repo, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(log, encoding="utf-8") as f:
            calls = f.read().splitlines()
        prefix = os.path.join(runner_temp, "playwright")
        self.assertEqual(len(calls), 2, calls)
        self.assertIn(f"--prefix {prefix} ", calls[0])
        self.assertTrue(calls[0].endswith(f"playwright@{version}"), calls[0])
        self.assertEqual(calls[1], "playwright install --with-deps chromium")
        self.assertFalse(os.path.exists(os.path.join(repo, "node_modules")), "nothing is installed in the repo")
        with open(github_env, encoding="utf-8") as f:
            node_path = dict(l.split("=", 1) for l in f.read().splitlines())["NODE_PATH"]
        self.assertEqual(node_path, os.path.join(prefix, "node_modules"))
        # bravo_grid.js's require('playwright'), from the repo, finds the pinned copy through NODE_PATH
        r = subprocess.run(["node", "-e", "process.stdout.write(require('playwright').chromium)"], cwd=repo,
                           env={**os.environ, "NODE_PATH": node_path}, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout, "TEST FIXTURE", r.stderr)


class BackupTimes(unittest.TestCase):
    def lands_before_the_refresh(self, day, lateness):
        """Which timed runs start between midnight and 6:13 AM ET on `day`, if every run starts `lateness` late."""
        hits = []
        for minute, hour in crons():
            for start_day in (day - dt.timedelta(days=1), day):
                start = dt.datetime.combine(start_day, dt.time(int(hour), int(minute)), dt.timezone.utc) + lateness
                local = start.astimezone(ET)
                if local.date() == day and local.time() < REFRESH:
                    hits.append(f"{hour}:{minute} UTC")
        return hits

    def covered(self, span, day):
        lateness = span[0]
        while lateness <= span[1]:
            self.assertTrue(self.lands_before_the_refresh(day, lateness), f"no timed run before 6:13 AM ET on {day} at {lateness} late")
            lateness += dt.timedelta(minutes=1)

    def test_one_run_lands_before_the_refresh_while_github_is_late(self):
        for day in (dt.date(2026, 12, 24), dt.date(2027, 7, 1)):   # winter and summer time
            self.covered(LATE, day)

    def test_one_run_lands_before_the_refresh_when_github_is_on_time(self):
        for day in (dt.date(2026, 12, 24), dt.date(2027, 7, 1)):
            self.covered(ON_TIME, day)

    def test_five_runs_a_day(self):
        self.assertEqual(len(crons()), 5)   # the four backups, and the afternoon read for the same-day job (Dec 30, 2026)

    def test_one_run_lands_in_the_afternoon_while_github_is_late(self):
        """The same-day job needs a read after the morning refresh and before 8 PM ET, when the evening's shows start."""
        for day in (dt.date(2026, 12, 24), dt.date(2027, 7, 1)):
            lateness = LATE[0]
            while lateness <= LATE[1]:
                starts = [(dt.datetime.combine(day, dt.time(int(h), int(m)), dt.timezone.utc) + lateness).astimezone(ET) for m, h in crons()]
                self.assertTrue([s for s in starts if s.date() == day and 13 <= s.hour < 20], f"{day} at {lateness} late: {starts}")
                lateness += dt.timedelta(minutes=1)


if __name__ == "__main__":
    unittest.main()
