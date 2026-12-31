"""Tests for the published folder (public_folder.py): Netlify serves _public/, a copy of the repo without the private files.

Why the folder exists: Netlify finds a file in any letter case but matches the 404 rules exactly, so /Build.py served
build.py on the live site (until Dec 9, 2026). A file that is not in the folder can't be served at any address.

Each test makes a small pretend repo in a temp folder, runs the real script on it and looks at what came out.
Run: python3 -m unittest discover tests
"""
import os, re, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import public_folder as pf  # noqa: E402


def rule(path, status=404, force=True):
    return '[[redirects]]\n  from = "%s"\n  to = "/404.html"\n  status = %d\n%s' % (path, status, "  force = true\n" if force else "")


RULES = rule("/build.py") + rule("/README.md") + rule("/logs/*") + rule("/docs/*") + rule("/template.html") + rule("/template")
SITE = {"index.html": "<h1>home</h1>", "404.html": "not found", "data.js": "const A=1;", "extras/watch/index.html": "watch"}


def listing(folder):
    return sorted(os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/")
                  for d, _, names in os.walk(folder) for n in names)


class Folder(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="ct-public-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def repo(self, files, rules=RULES):
        for name, text in dict(SITE, **files).items():
            path = os.path.join(self.root, *name.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        with open(os.path.join(self.root, "netlify.toml"), "w", encoding="utf-8") as f:
            f.write('[build]\n  publish = "_public"\n' + rules)

    def made(self, files=None, rules=RULES):
        self.repo(files or {}, rules)
        pf.make(self.root)
        return listing(os.path.join(self.root, "_public"))

    def test_public_files_are_copied_as_they_are(self):
        self.assertEqual(self.made(), sorted(SITE))
        for name, text in SITE.items():
            with open(os.path.join(self.root, "_public", *name.split("/")), encoding="utf-8") as f:
                self.assertEqual(f.read(), text)

    def test_a_file_with_a_rule_is_left_out(self):
        self.assertEqual(self.made({"build.py": "import os", "README.md": "# notes", "template.html": "/*DATA*/"}), sorted(SITE))

    def test_a_folder_rule_leaves_out_everything_inside(self):
        self.assertEqual(self.made({"logs/ops-log.csv": "a,b", "logs/old/2025.csv": "a,b", "docs/routines/daily.md": "x"}), sorted(SITE))

    def test_letter_case_does_not_matter(self):
        # Netlify would serve these at their lowercase addresses too, so a rule in one case hides the file in every case
        self.assertEqual(self.made({"Build.PY": "import os", "readme.MD": "# notes", "Docs/Plan.md": "x", "LOGS/ops-log.csv": "a"}), sorted(SITE))

    def test_a_file_without_a_rule_is_public(self):
        self.assertIn("newpage.html", self.made({"newpage.html": "new"}))

    def test_only_a_forced_404_rule_makes_a_file_private(self):
        # Netlify serves the file when the rule has no force, and a 301 is a move, not a block
        rules = RULES + rule("/about.html", force=False) + rule("/old.html", status=301)
        got = self.made({"about.html": "about", "old.html": "old"}, rules)
        self.assertIn("about.html", got)
        self.assertIn("old.html", got)

    def test_what_netlify_never_serves_stays_out(self):
        got = self.made({".gitignore": "x", ".github/workflows/a.yml": "x", "node_modules/pkg/index.js": "x",
                         "__pycache__/a.pyc": "x", ".well-known/security.txt": "Contact: x"})
        self.assertEqual(got, sorted(list(SITE) + [".well-known/security.txt"]))  # netlify.toml is not in it either

    def test_the_folder_is_made_from_scratch_each_time(self):
        self.made({"gone-tomorrow.html": "x"})
        os.remove(os.path.join(self.root, "gone-tomorrow.html"))
        pf.make(self.root)
        self.assertEqual(listing(os.path.join(self.root, "_public")), sorted(SITE))  # no leftover, and no _public/_public

    def test_an_old_folder_left_in_the_repo_is_not_copied_into_a_new_one(self):
        self.made()                                    # leaves <repo>/_public behind, as a run by hand does
        other = os.path.join(tempfile.mkdtemp(prefix="ct-public-"), "_public")
        self.addCleanup(shutil.rmtree, os.path.dirname(other), ignore_errors=True)
        pf.make(self.root, other)
        self.assertEqual(listing(other), sorted(SITE))

    def test_it_stops_when_there_are_no_rules(self):
        self.repo({"build.py": "import os"}, rules="")
        with self.assertRaises(SystemExit) as stop:
            pf.make(self.root)
        self.assertIn("every file would be published", str(stop.exception))
        self.assertFalse(os.path.exists(os.path.join(self.root, "_public")))

    def test_it_stops_when_the_homepage_or_404_page_would_be_missing(self):
        self.repo({}, RULES + rule("/index.html"))
        with self.assertRaises(SystemExit) as stop:
            pf.make(self.root)
        self.assertIn("index.html would be missing", str(stop.exception))
        self.assertFalse(os.path.exists(os.path.join(self.root, "_public")))

    def test_it_only_writes_to_a_folder_named_public(self):
        self.repo({})
        for bad in (self.root, os.path.join(self.root, "extras"), os.path.dirname(self.root)):
            with self.assertRaises(SystemExit):
                pf.make(self.root, bad)
        self.assertEqual(listing(self.root), sorted(list(SITE) + ["netlify.toml"]))  # nothing was deleted or added


# What the site serves today. A new kind of file in the published folder fails the test below until someone decides
# whether it is public (add its ending here) or private (add a 404 rule in netlify.toml).
SERVED = {".html", ".css", ".js", ".json", ".md", ".txt", ".xml", ".ics", ".png", ".jpg", ".svg", ".webmanifest", ".webp"}   # .webp: the rewatch guides' photos and portraits (Dec 31, 2026)
# v2 (Phase 2): template.html is retired here (D-02), so the homepage's template is listed at its new place, with
# the render code and the service worker's source. Phase 3B retired the widget and developers templates the same way.
# This one list is the only line v2's copy changes.
PRIVATE = ["build.py", "src/pages/home.html", "src/render/schedule.js", "src/sw/sw.js", "src/pages/widget.html", "src/pages/developers.html", "README.md", "CLAUDE.md", "AGENTS.md", "package.json",
           "netlify.toml", "public_folder.py", "checked.json", "logs/ops-log.csv", "docs/routines/daily.md",
           "tests/test_public_folder.py", "netlify/functions/submission-created.js", "extras/make.py",
           "scripts/extras/validate.py", ".github/workflows/heartbeat.yml"]


class ThisRepo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ct-public-")
        cls.out = os.path.join(cls.tmp, "_public")
        cls.copied, cls.left_out = pf.make(ROOT, cls.out)
        cls.files = listing(cls.out)
        with open(os.path.join(ROOT, "netlify.toml"), encoding="utf-8") as f:
            cls.toml = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_no_published_file_names_the_creator(self):
        """Brent, Dec 28, 2026: take his name and links off the site "for now" (an anonymous Instagram account is planned).
        No file Netlify publishes may show his name, his own site or his handle. Putting the credit back needs his yes:
        then change this test in the same PR."""
        # one WWHL guest has it as a last name: Jeremiah Brent, the designer (the guest archive, Dec 30, 2026)
        words = re.compile(r"(?<!\bJeremiah )\bBrent\b|Unkrich|bunkrich\.com|@bunkrich|tiktok\.com/@", re.I)
        for f in self.copied:
            if f.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".woff2", ".woff", ".gz", ".br")):
                continue
            with open(os.path.join(self.out, *f.split("/")), encoding="utf-8", errors="replace") as fh:
                hit = words.search(fh.read())
            self.assertIsNone(hit, f"{f} names the creator: {hit and hit.group(0)!r}")

    def test_netlify_serves_the_folder_this_script_makes(self):
        build = self.toml.split("[build]", 1)[1].split("\n[", 1)[0]
        self.assertRegex(build, r'(?m)^\s*publish\s*=\s*"_public"\s*$')
        # it runs first, and "&&" means a folder it refuses to make still stops the deploy; IndexNow only adds one file after it
        self.assertRegex(build, r'(?m)^\s*command\s*=\s*"python3 public_folder\.py && python3 scripts/indexnow\.py _public clubhousetonight\.com"\s*$')
        with open(os.path.join(ROOT, ".gitignore"), encoding="utf-8") as f:
            self.assertIn("_public/", f.read().split())  # made on Netlify at deploy time, never committed

    def test_no_private_file_is_in_the_folder_in_any_letter_case(self):
        froms = pf.blocks(self.toml)
        self.assertEqual([f for f in self.files if pf.private("/" + f, froms)], [])
        lower = {f.lower() for f in self.files}
        for name in PRIVATE:
            self.assertTrue(os.path.exists(os.path.join(ROOT, *name.split("/"))), name + " (the list in this test is out of date)")
            self.assertNotIn(name.lower(), lower)
        self.assertTrue({"logs/ops-log.csv", "build.py"} <= set(self.left_out))

    def test_every_page_in_the_sitemap_is_in_the_folder(self):
        with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
            pages = re.findall(r"<loc>https://clubhousetonight\.com/([^<]*)</loc>", f.read())
        self.assertGreater(len(pages), 20)
        for p in pages:
            want = "index.html" if p == "" else p + "index.html" if p.endswith("/") else p + ".html"
            self.assertIn(want, self.files, "/" + p)

    def test_the_feeds_and_site_files_are_in_the_folder(self):
        for name in ("index.html", "404.html", "about.html", "schedule.json", "history.json", "calendar.ics", "tonight.txt",
                     "llms.txt", "weekly.md", "version.txt", "robots.txt", "sitemap.xml", "site.webmanifest", "sw.js",
                     "widget.js", "data.js", "icon.svg", "og.jpg", "assets/extras.css", "extras/data/watch.json"):   # Phase 4B: main's extras/ui/extras.css is /assets/extras.css on v2
            self.assertIn(name, self.files)
        self.assertTrue([f for f in self.files if re.match(r"^[0-9a-f]{32}\.txt$", f)], "the IndexNow key file")

    def test_every_file_in_the_folder_is_a_kind_the_site_serves(self):
        odd = [f for f in self.files if os.path.splitext(f)[1].lower() not in SERVED]
        self.assertEqual(odd, [], "these would be published, and the site has never served this kind of file. If they "
                         "are private, add a 404 rule in netlify.toml; if they are public, add the ending to SERVED "
                         "in this test: " + ", ".join(odd))

    def test_every_file_is_the_same_as_in_the_repo(self):
        for f in self.files:
            with open(os.path.join(self.out, *f.split("/")), "rb") as a, open(os.path.join(ROOT, *f.split("/")), "rb") as b:
                self.assertEqual(a.read(), b.read(), f)


if __name__ == "__main__":
    unittest.main()
