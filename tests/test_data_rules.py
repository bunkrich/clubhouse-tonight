"""The Node tests, run inside the Python test run.

tests/js/data_rules.test.js shows each data rule (C01 to C69) failing on purpose and compares the new check.js with a
frozen copy of v1's, message for message. This wrapper makes `python3 -m unittest discover tests` cover it, so there
is still one command that runs every test.
"""
import glob
import os
import re
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class NodeTests(unittest.TestCase):
    def test_node_tests_pass(self):
        files = sorted(glob.glob(os.path.join(ROOT, "tests", "js", "*.test.js")))
        self.assertTrue(files, "no Node test files found under tests/js/")
        env = {k: v for k, v in os.environ.items() if k not in ("CT_NOW", "CT_ROOT", "NODE_OPTIONS", "CT_FREEZE_LOG")}
        r = subprocess.run(["node", "--test", "--test-reporter=tap", *files], cwd=ROOT, env=env,
                           capture_output=True, text=True, timeout=900)
        tail = r.stdout[-6000:] + r.stderr[-2000:]
        self.assertEqual(r.returncode, 0, tail)
        count = lambda word: int(re.search(r"^# %s (\d+)$" % word, r.stdout, re.M).group(1))
        self.assertEqual(count("fail"), 0, tail)
        self.assertEqual(count("cancelled"), 0, tail)
        self.assertEqual(count("skipped"), 0, tail)
        # 69 rules, each with at least one failing-on-purpose case: a run that quietly found nothing must not pass
        self.assertGreaterEqual(count("pass"), 69 + 4, tail)


if __name__ == "__main__":
    unittest.main()
