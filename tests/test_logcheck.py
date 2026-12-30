"""Tests for the append-only log check (logcheck.py, N21, Track P1).

Each test starts from a good log, breaks one thing, and proves the rule fires with its message.
Run: python3 -m unittest discover tests
"""
import os, shutil, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import logcheck  # noqa: E402

OLD = ('date,run,source,error,impact,resolved\n'
       '2026-12-06,daily,interbridge,"Not returned by WebSearch","No second check, guests already li",yes: guests already li\n'
       '2026-12-07,daily,seat42f,"WebSearch returned only November pages","None, two other listings",yes: two other listings\n')
NEW_ROW = '2026-12-08,daily,latenighter,"No December lineup","None",yes: two other listings\n'


def check(new, old=OLD):
    return logcheck.compare(old, new, "logs/fail-log.csv")


class Compare(unittest.TestCase):
    def test_unchanged_is_fine(self):
        self.assertEqual(check(OLD), [])

    def test_appended_rows_are_fine(self):
        self.assertEqual(check(OLD + NEW_ROW + NEW_ROW.replace("12-08", "12-09")), [])

    def test_missing_final_newline_is_fine(self):
        self.assertEqual(check(OLD.rstrip("\n")), [])
        self.assertEqual(check(OLD + NEW_ROW.rstrip("\n")), [])

    def test_removed_last_row_fails(self):
        p = check(OLD.rsplit("\n", 2)[0] + "\n")
        self.assertTrue(any("committed row(s) are gone" in x for x in p), p)

    def test_removed_middle_row_fails(self):
        lines = OLD.splitlines(True)
        p = check(lines[0] + lines[2] + NEW_ROW)
        self.assertTrue(any("line 2 (the 2026-12-06 row) was changed, moved or removed" in x for x in p), p)

    def test_edited_cell_fails(self):
        p = check(OLD.replace("yes: guests already li", "no"))
        self.assertEqual(len(p), 1, p)
        self.assertIn("line 2 (the 2026-12-06 row) was changed", p[0])
        self.assertIn("append-only", p[0])

    def test_edit_inside_quoted_text_fails(self):
        self.assertTrue(check(OLD.replace("only November pages", "only October pages")))

    def test_inserted_row_above_an_old_one_fails(self):
        lines = OLD.splitlines(True)
        p = check(lines[0] + lines[1] + NEW_ROW + lines[2])
        self.assertTrue(any("line 3 (the 2026-12-07 row)" in x for x in p), p)

    def test_reordered_rows_fail(self):
        lines = OLD.splitlines(True)
        self.assertTrue(check(lines[0] + lines[2] + lines[1]))

    def test_emptied_file_fails(self):
        p = check("")
        self.assertIn("emptied", p[0])

    def test_header_rename_fails(self):
        p = check(OLD.replace("date,run,source", "day,run,source"))
        self.assertTrue(any("header changed" in x for x in p), p)

    def test_header_column_removed_fails(self):
        self.assertTrue(any("header changed" in x for x in check(OLD.replace(",impact,resolved", ",impact"))))

    def test_new_column_with_blank_padding_is_allowed(self):
        widened = "".join(l.rstrip("\n") + (",minutes_lost\n" if i == 0 else ",\n") for i, l in enumerate(OLD.splitlines(True)))
        self.assertEqual(check(widened), [])
        self.assertEqual(check(widened + NEW_ROW.rstrip("\n") + ",4\n"), [])

    def test_new_column_left_unpadded_is_allowed(self):
        # old rows may simply stay shorter than the new header
        self.assertEqual(check(OLD.replace("impact,resolved\n", "impact,resolved,minutes_lost\n", 1)), [])

    def test_filling_a_new_column_on_an_old_row_fails(self):
        widened = "".join(l.rstrip("\n") + (",minutes_lost\n" if i == 0 else ",12\n") for i, l in enumerate(OLD.splitlines(True)))
        p = check(widened)
        self.assertTrue(any("was changed" in x for x in p), p)

    def test_filling_a_blank_cell_later_fails(self):
        old = "date,a,b\n2026-12-01,x,\n"
        self.assertTrue(logcheck.compare(old, "date,a,b\n2026-12-01,x,late\n", "log"))

    def test_brand_new_log_is_fine(self):
        self.assertEqual(logcheck.compare("", OLD, "log"), [])

    def test_many_changes_are_capped(self):
        old = "date,v\n" + "".join(f"2026-11-{d:02d},1\n" for d in range(1, 21))
        p = logcheck.compare(old, old.replace(",1\n", ",2\n"), "log")
        self.assertLessEqual(len(p), 8)
        self.assertIn("more differences", p[-1])


class AgainstGit(unittest.TestCase):
    """problems() compares the working copy with the last commit of a real (throwaway) git repo."""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-logcheck-")
        os.makedirs(os.path.join(self.d, "logs"))
        self.log = os.path.join(self.d, "logs", "fail-log.csv")
        self.write(OLD)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        for cmd in (["git", "init", "-q"], ["git", "add", "-A"], ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "logs"]):
            subprocess.run(cmd, cwd=self.d, check=True, env=env, capture_output=True)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def write(self, text):
        with open(self.log, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def test_clean_and_appended(self):
        self.assertEqual(logcheck.problems(self.d), [])
        self.write(OLD + NEW_ROW)
        self.assertEqual(logcheck.problems(self.d), [])

    def test_changed_row_is_reported(self):
        self.write(OLD.replace("seat42f", "seat42"))
        p = logcheck.problems(self.d)
        self.assertEqual(len(p), 1, p)
        self.assertIn("logs/fail-log.csv: line 3 (the 2026-12-07 row)", p[0])

    def test_deleted_log_is_reported(self):
        os.remove(self.log)
        self.assertIn("missing", logcheck.problems(self.d)[0])

    def test_uncommitted_new_log_is_skipped(self):
        with open(os.path.join(self.d, "logs", "cost-log.csv"), "w") as f:
            f.write("date,kind\n2026-12-07,daily\n")
        self.assertEqual(logcheck.problems(self.d), [])

    def test_no_git_is_not_an_error(self):
        shutil.rmtree(os.path.join(self.d, ".git"))
        outside = tempfile.mkdtemp(prefix="ct-nogit-")
        try:
            self.assertEqual(logcheck.problems(outside), [])
        finally:
            shutil.rmtree(outside, ignore_errors=True)


class ThisRepo(unittest.TestCase):
    def test_every_append_only_log_from_the_plan_is_listed(self):
        # PLAN 2.1.5; source-scores.csv is rebuilt weekly, so it must NOT be in the list
        for path in ("logs/ops-log.csv", "logs/source-ledger.csv", "logs/source-grades.csv", "logs/fail-log.csv",
                     "logs/deep-dive-log.csv", "prefetch/run-log.csv", "logs/cost-log.csv", "logs/grid-apply-log.csv"):
            self.assertIn(path, logcheck.APPEND_ONLY)
        self.assertNotIn("logs/source-scores.csv", logcheck.APPEND_ONLY)

    def test_validate_runs_the_check(self):
        with open(os.path.join(ROOT, "validate.py"), encoding="utf-8") as f:
            self.assertIn("logcheck.problems(root)", f.read())

    def test_committed_history_of_each_log_only_ever_grew(self):
        """Replay: walk every commit that touched a log and check each step against the one before it."""
        if subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT, capture_output=True, text=True).stdout.strip() == "true":
            self.skipTest("shallow clone: history not available")
        known = {  # real rewrites from before this check existed, found by this replay on Dec 7, 2026 (kept visible, not hidden)
            ("logs/ops-log.csv", "0159724"): "Dec 1 daily run: its gap check inserted the Nov 24 and Nov 25 'missed' rows above older rows",
            ("logs/ops-log.csv", "5bc46ed"): "Dec 1 catch-up run: rewrote the row it had pushed two minutes earlier",
            ("logs/deep-dive-log.csv", "0ee5c75"): "PR #45 (Dec 6): took back the three columns PR #44 had added that afternoon",
        }
        seen = set()
        for path in logcheck.APPEND_ONLY:
            commits = subprocess.run(["git", "log", "--first-parent", "--reverse", "--format=%H", "origin/main", "--", path],
                                     cwd=ROOT, capture_output=True, text=True).stdout.split()
            commits = [c[:7] for c in commits]   # always 7, as in known: git's own short form (%h) grew to 8 once the repo was big enough
            prev = None
            for c in commits:
                r = subprocess.run(["git", "show", f"{c}:{path}"], cwd=ROOT, capture_output=True, text=True)
                if r.returncode != 0:
                    prev = None
                    continue
                if prev is not None:
                    probs = logcheck.compare(prev, r.stdout, path)
                    if (path, c) in known:
                        self.assertTrue(probs, f"{path} at {c} was a real rewrite; the check must flag it")
                        seen.add((path, c))
                    else:
                        self.assertEqual(probs, [], f"{path} at {c}")
                prev = r.stdout
        self.assertEqual(seen, set(known))


if __name__ == "__main__":
    unittest.main()
