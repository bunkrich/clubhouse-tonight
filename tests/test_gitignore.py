"""Local tool state, secrets and OS junk can't be committed by a `git add -A` (audit ENG-18).

`netlify link` and `netlify dev` write .netlify/ (build.py already skips it), and a local .env could hold a Discord or
Healthchecks webhook URL, which CLAUDE.md says lives only in Netlify and GitHub secrets.
"""
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUST_IGNORE = [".netlify/state.json", ".env", ".env.local", ".env.production", ".DS_Store", "extras/.DS_Store", "Thumbs.db",
               "data.js.tmp", ".data.js.swp", "_public/index.html", "node_modules/x/index.js"]
MUST_KEEP = ["data.js", "index.html", ".gitignore", ".env.example", "netlify/functions/submission-created.js", ".github/workflows/tests.yml",
             "build.py", "checked.json"]


class GitIgnore(unittest.TestCase):
    def setUp(self):
        if not shutil.which("git") or not os.path.exists(os.path.join(ROOT, ".git")):
            self.skipTest("needs git and a checkout")

    def ignored(self, names):
        r = subprocess.run(["git", "check-ignore", "--no-index", "--stdin"], cwd=ROOT, input="\n".join(names) + "\n",
                           capture_output=True, text=True)
        self.assertIn(r.returncode, (0, 1), r.stderr)
        return set(r.stdout.split())

    def test_local_state_secrets_and_os_junk_are_ignored(self):
        self.assertEqual(sorted(set(MUST_IGNORE) - self.ignored(MUST_IGNORE)), [])

    def test_the_site_and_its_sources_are_not(self):
        self.assertEqual(sorted(self.ignored(MUST_KEEP)), [])

    def test_no_committed_file_is_covered(self):
        tracked = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
        r = subprocess.run(["git", "check-ignore", "--no-index", "--stdin", "-z"], cwd=ROOT, input="\0".join(t for t in tracked if t) + "\0",
                           capture_output=True, text=True)
        self.assertIn(r.returncode, (0, 1), r.stderr)
        self.assertEqual([x for x in r.stdout.split("\0") if x], [])


if __name__ == "__main__":
    unittest.main()
