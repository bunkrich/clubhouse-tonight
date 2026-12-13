"""Tests for the git steps inside two workflows, run on small throwaway repos (no network, nothing outside a temp folder).

heartbeat.yml: a log row pushed underneath another commit must still count as changed (.github/scripts/push_base.sh).
prefetch.yml:  a run that waited behind another one must still get its snapshot onto main, and a failed rebase must not
               break the retries. The push loop is read from the workflow file itself, so the test can't drift from it.
Run: python3 -m unittest discover tests
"""
import os, re, shutil, subprocess, tempfile, textwrap, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PUSH_BASE = os.path.join(ROOT, ".github", "scripts", "push_base.sh")
LOG = "logs/ops-log.csv"
ENV = dict({k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
           GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com",
           GIT_EDITOR="true")


def workflow(name):
    with open(os.path.join(ROOT, ".github", "workflows", name), encoding="utf-8") as f:
        return f.read()


class Repos(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ct-git-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.origin = os.path.join(self.tmp, "origin.git")
        self.git(self.tmp, "init", "-q", "--bare", "-b", "main", self.origin)
        self.git(self.origin, "config", "uploadpack.allowAnySHA1InWant", "true")  # as on GitHub
        self.work = os.path.join(self.tmp, "work")
        self.git(self.tmp, "clone", "-q", "file://" + self.origin, self.work)
        self.git(self.work, "checkout", "-q", "-B", "main")
        self.commit(self.work, LOG, "date,outcome\n")
        self.commit(self.work, "prefetch/run-log.csv", "head\n")
        self.git(self.work, "push", "-q", "origin", "main")

    def git(self, cwd, *args):
        r = subprocess.run(["git", *args], cwd=cwd, env=ENV, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, f"git {args}: {r.stderr}")
        return r.stdout.strip()

    def commit(self, repo, path, text, mode="a"):
        full = os.path.join(repo, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, mode) as f:
            f.write(text)
        self.git(repo, "add", path)
        self.git(repo, "commit", "-q", "-m", path)
        return self.git(repo, "rev-parse", "HEAD")

    def checkout(self, name, depth):
        d = os.path.join(self.tmp, name)
        self.git(self.tmp, "clone", "-q", f"--depth={depth}", "file://" + self.origin, d)
        return d

    def read(self, repo, path):
        with open(os.path.join(repo, path)) as f:
            return f.read()


class PushBase(Repos):
    """Which commit heartbeat.yml compares with."""

    def base(self, before):
        self.runner = self.checkout("runner", 2)  # fetch-depth: 2, as in heartbeat.yml
        r = subprocess.run(["bash", PUSH_BASE, before], cwd=self.runner, env=ENV, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def unchanged(self, base):
        return subprocess.run(["git", "diff", "--quiet", base, "HEAD", "--", LOG], cwd=self.runner, env=ENV).returncode == 0

    def test_log_row_under_later_commits_is_seen(self):
        before = self.git(self.work, "rev-parse", "HEAD")
        self.commit(self.work, LOG, "2026-12-13,failed\n")
        for i in range(3):
            self.commit(self.work, "other.txt", f"{i}\n")
        self.git(self.work, "push", "-q", "origin", "main")
        base = self.base(before)
        self.assertEqual(base, before)
        self.assertFalse(self.unchanged(base))
        self.assertTrue(self.unchanged("HEAD~1"))  # the old comparison missed it

    def test_push_without_a_log_row_is_unchanged(self):
        before = self.git(self.work, "rev-parse", "HEAD")
        self.commit(self.work, "other.txt", "1\n")
        self.commit(self.work, "other.txt", "2\n")
        self.git(self.work, "push", "-q", "origin", "main")
        self.assertTrue(self.unchanged(self.base(before)))

    def test_falls_back_when_the_commit_is_not_there(self):
        self.commit(self.work, LOG, "2026-12-13,ok\n")
        self.git(self.work, "push", "-q", "origin", "main")
        for before in ("", "0" * 40, "1" * 40, "not a commit"):
            with self.subTest(before=before):
                shutil.rmtree(os.path.join(self.tmp, "runner"), ignore_errors=True)
                base = self.base(before)
                self.assertEqual(base, "HEAD~1")
                self.assertFalse(self.unchanged(base))

    def test_heartbeat_uses_it_everywhere(self):
        t = workflow("heartbeat.yml")
        self.assertIn("github.event.before", t)
        self.assertNotIn("HEAD~1", t)
        self.assertEqual(t.count('git diff --quiet "$BASE" HEAD --'), 3)  # the ping, the Discord card, the incident


class PrefetchPush(Repos):
    """The commit-and-push loop in prefetch.yml."""

    def setUp(self):
        super().setUp()
        m = re.search(r"^ +for i in 1 2 3; do\n.*?^ +done\n[^\n]*\n", workflow("prefetch.yml"), re.S | re.M)
        self.assertTrue(m, "push loop not found in prefetch.yml")
        self.loop = textwrap.dedent(m.group(0)).replace("sleep 10", 'eval "${BETWEEN:-:}"')

    def push(self, repo, between=""):
        return subprocess.run(["bash", "-e", "-c", self.loop], cwd=repo, env=dict(ENV, BETWEEN=between), capture_output=True, text=True)

    def test_checks_out_the_newest_main(self):
        self.assertRegex(workflow("prefetch.yml"), r"uses: actions/checkout@v4\n +with:\n +ref: main\n")

    def test_other_commits_on_main_do_not_stop_it(self):
        runner = self.checkout("runner", 1)
        self.commit(self.work, "data.js", "new\n")
        self.git(self.work, "push", "-q", "origin", "main")
        self.commit(runner, "prefetch/run-log.csv", "row\n")
        r = self.push(runner)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.git(self.work, "pull", "-q", "origin", "main")
        self.assertEqual(self.read(self.work, "prefetch/run-log.csv"), "head\nrow\n")
        self.assertEqual(self.read(self.work, "data.js"), "new\n")

    def test_a_conflict_does_not_leave_the_rebase_open(self):
        runner = self.checkout("runner", 50)
        good = self.git(self.work, "rev-parse", "HEAD")
        self.commit(self.work, "prefetch/run-log.csv", "other run\n")
        self.git(self.work, "push", "-q", "origin", "main")
        self.commit(runner, "prefetch/run-log.csv", "this run\n")
        # the conflict goes away before the second try: the retry must be able to use that
        r = self.push(runner, between=f"git -C '{self.origin}' update-ref refs/heads/main {good}")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.git(self.origin, "show", "main:prefetch/run-log.csv"), "head\nthis run")

    def test_a_conflict_that_stays_fails_cleanly(self):
        runner = self.checkout("runner", 50)
        self.commit(self.work, "prefetch/run-log.csv", "other run\n")
        self.git(self.work, "push", "-q", "origin", "main")
        self.commit(runner, "prefetch/run-log.csv", "this run\n")
        r = self.push(runner)
        self.assertEqual(r.returncode, 1)
        self.assertIn("push failed after 3 tries", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(runner, ".git", "rebase-merge")))
        self.assertEqual(self.git(self.origin, "show", "main:prefetch/run-log.csv"), "head\nother run")


if __name__ == "__main__":
    unittest.main()
