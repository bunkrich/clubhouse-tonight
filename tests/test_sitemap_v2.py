"""Sitemap dates on v2 (PR 134, Dec 14, 2026). main's tests/test_sitemap_dates.py holds the rule itself. This holds v2's
build to it: on main showpages.run() writes the show pages, on v2 src/build/shows.js draws them later, so the dates must be
worked out from the pages this build drew, not from yesterday's. Two v2 builds of the fixture day, the clock frozen:
before the second, the sitemap is given an old date for every page and one page is made to say something else."""
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))

NOW = "2026-12-08T15:00:00-05:00"
OLD = "2026-01-01"
CHANGED = "rhop"          # the page that said something else yesterday
KEPT = ("southern-charm", "wwhl", "holiday-schedule")


def dates(site):
    with open(os.path.join(site, "sitemap.xml"), encoding="utf-8") as f:
        return dict(re.findall(r"<loc>https://clubhousetonight\.com/([^<]*)</loc><lastmod>([^<]+)</lastmod>", f.read()))


@unittest.skipUnless(shutil.which("node"), "needs node")
class SitemapDatesOnV2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import run as parity
        cls.dir = tempfile.mkdtemp(prefix="ct-sitemap-")
        site = cls.site = os.path.join(cls.dir, "site")
        parity.clone("HEAD", site)
        parity.overlay_working_tree(site)
        parity.apply_fixture(os.path.join(ROOT, "tests", "fixtures", "day-dec08"), site)
        parity.commit_copy(site)
        first = parity.run_build(site, NOW, "v2")
        if not first["ok"]:
            raise AssertionError("the first build failed:\n" + first["out"][-3000:])
        cls.first = dates(site)
        # yesterday's record: every page last changed long ago, and one page said something else
        path = os.path.join(site, "sitemap.xml")
        with open(path, encoding="utf-8") as f:
            sm = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(re.sub(r"(<loc>https://clubhousetonight\.com/[^<]+</loc><lastmod>)[^<]+", rf"\g<1>{OLD}", sm))
        page = os.path.join(site, CHANGED + ".html")
        with open(page, encoding="utf-8") as f:
            h = f.read()
        assert "</main>" in h, "the show page has no <main>"
        with open(page, "w", encoding="utf-8") as f:
            f.write(h.replace("</main>", "<p>A sentence this page no longer says.</p></main>", 1))
        parity.commit_copy(site)
        second = parity.run_build(site, NOW, "v2")
        if not second["ok"]:
            raise AssertionError("the second build failed:\n" + second["out"][-3000:])
        cls.second = dates(site)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_the_first_build_dates_every_show_page(self):
        for slug in (CHANGED,) + KEPT:
            self.assertRegex(self.first.get(slug, ""), r"^\d{4}-\d{2}-\d{2}$", slug)

    def test_a_page_that_says_the_same_keeps_its_date(self):
        for slug in KEPT:
            self.assertEqual(self.second.get(slug), OLD, slug)

    def test_a_page_that_changed_gets_the_builds_date(self):
        """Read before shows.js draws the pages, the changed page would still match yesterday's and keep the old date."""
        self.assertEqual(self.second.get(CHANGED), self.first[CHANGED])
        self.assertNotEqual(self.second.get(CHANGED), OLD)


if __name__ == "__main__":
    unittest.main()
