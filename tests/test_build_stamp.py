"""build.py no longer ignores a failed `reconcile.py --stamp`, and closes every file it opens (audit ENG-17).

The staged build stamps checked.json from Bravo's grid before check.js runs. A crash there used to pass in silence, so
nothing said why no row was marked as checked. It now prints a WARNING and the build goes on to check.js, whose freshness
rules (C64-C66) still decide whether the build can ship: the warning adds no new way to stop the morning build.
"""
import ast
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK_JS = 'console.log("TEST FIXTURE: check.js ran"); process.exit(1);\n'   # stops the build right after the stamp step


class StampStep(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ct-stamp-")
        shutil.copy(os.path.join(ROOT, "build.py"), self.tmp)
        with open(os.path.join(self.tmp, "check.js"), "w", encoding="utf-8") as f:
            f.write(CHECK_JS)
        os.makedirs(os.path.join(self.tmp, "prefetch"))
        with open(os.path.join(self.tmp, "prefetch", "bravo-grid.json"), "w", encoding="utf-8") as f:
            f.write("{}\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, reconcile):
        """The staged half of build.py, with a stand-in reconcile.py, up to check.js."""
        with open(os.path.join(self.tmp, "reconcile.py"), "w", encoding="utf-8") as f:
            f.write(reconcile)
        env = {**os.environ, "CT_STAGE": "1", "CT_ROOT": self.tmp}
        r = subprocess.run([sys.executable, "build.py"], cwd=self.tmp, env=env, capture_output=True, text=True, timeout=60)
        self.assertIn("TEST FIXTURE: check.js ran", r.stdout, r.stdout + r.stderr)   # the build went on to check.js
        self.assertIn("build stopped: fix the freshness errors above", r.stderr)
        return r

    def test_a_failed_stamp_is_reported_and_check_js_still_decides(self):
        r = self.build('import sys\nsys.stderr.write("TEST FIXTURE: the grid could not be read\\n")\nsys.exit(3)\n')
        self.assertIn("TEST FIXTURE: the grid could not be read", r.stderr)
        self.assertIn("WARNING: reconcile.py --stamp failed (exit 3", r.stderr)
        self.assertIn("checked.json was not stamped from Bravo's grid", r.stderr)

    def test_a_good_stamp_says_nothing_extra(self):
        r = self.build('print("checked.json: stamped 0 grid-matched rows")\n')
        self.assertNotIn("WARNING", r.stdout + r.stderr)

    def test_no_grid_means_no_stamp_and_no_warning(self):
        os.remove(os.path.join(self.tmp, "prefetch", "bravo-grid.json"))
        r = self.build('import sys\nsys.exit(3)\n')
        self.assertNotIn("WARNING", r.stdout + r.stderr)


class OpenFiles(unittest.TestCase):
    def test_every_file_build_py_opens_is_closed(self):
        """Every open() in build.py is the subject of a `with`, so no file is left for the garbage collector."""
        with open(os.path.join(ROOT, "build.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        held = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.With):
                for item in node.items:
                    held |= {id(n) for n in ast.walk(item.context_expr)}
        loose = [n.lineno for n in ast.walk(tree)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open" and id(n) not in held]
        self.assertEqual(loose, [], "open() outside a with block in build.py, line(s)")


if __name__ == "__main__":
    unittest.main()
