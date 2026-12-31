"""What the site may publish, and how netlify.toml's 404 rules are read (audit SEC-10).

- Allowlist: every file public_folder.py would publish must match a kind of file the site is meant to serve. Before, a new
  NOTES.md, data/accounts.json or scratch.js was published unless someone remembered a 404 rule, and every test passed.
  A new kind of public file needs a line here; a private one needs a rule in netlify.toml.
- Reader: Python 3.11+ reads netlify.toml as real TOML. An older Python's reader stops on a 404 rule it can't read cleanly
  ("status = 404 # note" used to read as "404 # note", so the rule didn't count and its file was published).
"""
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import public_folder as pf  # noqa: E402

try:
    import tomllib  # noqa: F401
    HAS_TOMLLIB = True
except ImportError:
    HAS_TOMLLIB = False
NEEDS_TOMLLIB = unittest.skipUnless(HAS_TOMLLIB, "this Python has no tomllib (3.11+)")

# The kinds of file the site serves (paths as public_folder.py lists them).
ALLOWED = [
    r"[a-z0-9-]+\.html",                      # the homepage, show pages, /wwhl, /holiday-schedule and the utility pages
    r"weekly(?:-[a-z0-9-]+)?\.md",            # the weekly Markdown digests
    r"(?:schedule|history)\.json", r"calendar(?:-pt)?\.ics", r"(?:tonight|llms|robots|version)\.txt", r"sitemap\.xml",
    r"sw\.js", r"widget\.js", r"data\.js",    # the service worker, the embeddable widget and its data
    r"extras/img/[a-z]+/[a-z-]+\.webp",   # the rewatch guides' free-licence photos and the cast's portraits (Dec 31, 2026)
    r"site\.webmanifest", r"icon(?:-\d+)?\.(?:png|svg)", r"apple-touch-icon\.png", r"og\.jpg",
    r"[0-9a-f]{32}\.txt",                     # the IndexNow key
    r"assets/[a-z0-9-]+\.(?:css|js)",
    r"beta/[a-z0-9-]+/index\.html",
    r"extras/(?:[a-z0-9-]+/)*index\.html",
    r"extras/data/[a-z0-9-]+\.json",
    r"\.well-known/[a-z0-9.-]+",              # public_folder.py's one served dot-folder (none today)
]
PATTERN = re.compile("(?:" + "|".join(ALLOWED) + r")\Z")


def unlisted(files):
    return [f for f in files if not PATTERN.match(f)]


def rule(frm, status="404", force="true", extra=""):
    return f'[[redirects]]\n  from = "{frm}"\n  to = "/404.html"\n  status = {status}\n  force = {force}\n{extra}\n'


class Allowlist(unittest.TestCase):
    def test_every_published_file_is_a_kind_the_site_serves(self):
        with open(os.path.join(ROOT, "netlify.toml"), encoding="utf-8") as f:
            files = pf.public_files(ROOT, pf.blocks(f.read()))
        self.assertIn("index.html", files)
        self.assertEqual(unlisted(files), [], "a new kind of public file: add it to ALLOWED, or a 404 rule to netlify.toml")

    def test_a_new_private_looking_file_is_caught(self):
        tmp = tempfile.mkdtemp(prefix="ct-allow-")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        for name, text in {"netlify.toml": rule("/build.py"), "index.html": "<!doctype html>", "404.html": "x", "build.py": "x",
                           "NOTES.md": "x", "data/accounts.json": "{}", "scratch.js": "x", "assets/site.css": "x",
                           "extras/watch/index.html": "x"}.items():
            path = os.path.join(tmp, *name.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        files, _ = pf.make(tmp)
        self.assertEqual(sorted(unlisted(files)), ["NOTES.md", "data/accounts.json", "scratch.js"])


class Reader(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "netlify.toml"), encoding="utf-8") as f:
            self.toml = f.read()

    @NEEDS_TOMLLIB
    def test_both_readers_agree_on_the_real_file(self):
        """A deploy on a Python without tomllib publishes exactly the same folder."""
        full, simple = pf.redirects(self.toml), pf.simple_redirects(self.toml)
        self.assertEqual(len(full), len(simple))
        blocks = lambda rules: [r["from"] for r in rules if r.get("status") == "404" and r.get("force") == "true"]
        self.assertEqual(blocks(full), blocks(simple))
        self.assertGreater(len(blocks(full)), 40)

    @NEEDS_TOMLLIB
    def test_a_comment_after_a_value_still_blocks(self):
        toml = rule("/secret.md", status="404 # private notes") + rule("/other.md", force="true # always")
        self.assertEqual(pf.blocks(toml), ["/secret.md", "/other.md"])

    @NEEDS_TOMLLIB
    def test_single_quotes_still_block(self):
        self.assertEqual(pf.blocks("[[redirects]]\n  from = '/secret.md'\n  status = 404\n  force = true\n"), ["/secret.md"])

    def test_without_tomllib_an_unclear_404_rule_stops_the_deploy(self):
        for toml in (rule("/secret.md", status="404 # private notes"),
                     "[[redirects]]\n  from = '/secret.md'\n  status = 404\n  force = true\n"):
            with mock.patch.dict(sys.modules, {"tomllib": None}):
                with self.assertRaises(SystemExit) as cm:
                    pf.blocks(toml)
            self.assertIn("can't read this line of a 404 rule", str(cm.exception))

    def test_without_tomllib_clean_rules_read_as_before(self):
        expected = pf.blocks(self.toml)
        with mock.patch.dict(sys.modules, {"tomllib": None}):
            self.assertEqual(pf.blocks(self.toml), expected)
            self.assertEqual(pf.blocks(rule("/a.md") + rule("/b.md", status="301", force="false")), ["/a.md"])

    @NEEDS_TOMLLIB
    def test_a_broken_file_stops_the_deploy(self):
        with self.assertRaises(SystemExit) as cm:
            pf.blocks('[[redirects]]\n  from = "/a.md\n  status = 404\n')
        self.assertIn("isn't valid TOML", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
