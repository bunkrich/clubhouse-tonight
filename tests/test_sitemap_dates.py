"""Sitemap dates move only when a page changed what it says (Dec 14, 2026)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import showpages  # noqa: E402


class SitemapDates(unittest.TestCase):
    def test_a_page_keeps_its_date_until_it_says_something_new(self):
        dates = showpages.sitemap_dates(
            ["same", "changed", "new", "undated"],
            before={"same": "a", "changed": "b", "undated": "d"},
            after={"same": "a", "changed": "c", "new": "e", "undated": "d"},
            previous={"same": "2026-12-10", "changed": "2026-12-10"},
            today="2026-12-14")
        self.assertEqual(dates, {"same": "2026-12-10", "changed": "2026-12-14", "new": "2026-12-14", "undated": "2026-12-14"})

    def test_the_built_sitemap_has_a_date_for_every_show_page(self):
        root = os.path.join(os.path.dirname(__file__), "..")
        with open(os.path.join(root, "sitemap.xml"), encoding="utf-8") as f:
            sm = f.read()
        with open(os.path.join(root, "showpages.json"), encoding="utf-8") as f:
            import json
            for slug in json.load(f) + ["holiday-schedule"]:
                self.assertRegex(sm, rf"<loc>https://clubhousetonight\.com/{slug}</loc><lastmod>\d{{4}}-\d{{2}}-\d{{2}}</lastmod>")


if __name__ == "__main__":
    unittest.main()
