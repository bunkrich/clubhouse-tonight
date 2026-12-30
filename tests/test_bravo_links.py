"""Bravo links are published at their clean address (audit DATA-15, Dec 26, 2026).

    python3 -m unittest tests.test_bravo_links

Search results sometimes return a Bravo page as bravotv.com/index%2ephp/<path> (encoded) or /index.php/<path>.
It's the same page, but the encoded form looks broken, and a Dec 3 daily run that sent one to Bravo was refused by
the permission check. The site published 16 of them (Extras sources, Bravo Spots and the holiday page) until today.
scripts/extras/validate.py now refuses one in data/extras/; this test holds every other source and the built pages.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))

import validate  # noqa: E402

BAD = re.compile(r"bravotv\.com/index(?:%2e|\.)php/", re.I)


def tracked(*patterns):
    r = subprocess.run(["git", "ls-files", *patterns], cwd=ROOT, capture_output=True, text=True, check=True)
    return [f for f in r.stdout.split("\n") if f]


class CleanLinks(unittest.TestCase):
    def assertClean(self, files):
        found = []
        for f in files:
            with open(os.path.join(ROOT, f), encoding="utf-8", errors="replace") as fh:
                found += [f"{f}: ...{m.group(0)}..." for m in BAD.finditer(fh.read())]
        self.assertEqual(found, [], "use https://www.bravotv.com/<path>, without index.php")

    def test_the_sources_have_none(self):
        self.assertClean(["data.js", "holiday.py", "showpages.py"] + tracked("data/extras/*.json"))

    def test_the_published_pages_and_feeds_have_none(self):
        self.assertClean(tracked("*.html", "extras/data/*.json", "schedule.json", "llms.txt", "tonight.txt"))


class ExtrasRule(unittest.TestCase):
    """validate.py names the field and the clean address."""

    def test_an_encoded_link_fails_validation(self):
        tmp = tempfile.mkdtemp(prefix="ct-links-")
        try:
            data = os.path.join(tmp, "extras")
            shutil.copytree(os.path.join(ROOT, "data", "extras"), data)
            path = os.path.join(data, "sources.json")
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            bravo = next(s for s in doc["sources"] if "bravotv.com/the-daily-dish/" in s.get("url", ""))
            bravo["url"] = bravo["url"].replace("bravotv.com/", "bravotv.com/index%2Ephp/")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            errs, _, _ = validate.validate(data)
            hit = [e for e in errs if "index.php" in e]
            self.assertEqual(len(hit), 1, errs)
            self.assertIn("use https://www.bravotv.com/the-daily-dish/", hit[0])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_a_guide_never_rests_on_a_bravo_page(self):
        """No AI run opens bravotv.com (hard rule 3), so a rewatch guide links Bravo's cast blogs and cites something else."""
        tmp = tempfile.mkdtemp(prefix="ct-links-")
        try:
            data = os.path.join(tmp, "extras")
            shutil.copytree(os.path.join(ROOT, "data", "extras"), data)
            path = os.path.join(data, "editorial", "rewatch-rhod.json")
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            url = "https://www.bravotv.com/the-daily-dish/a-story"
            eps = [e for e in doc["episodes"] if e.get("fact")]
            self.assertTrue(any(e.get("blogs") for e in doc["episodes"]), "a blog link is allowed, so the real data has some")
            eps[0]["fact"] = {"text": "Something only Bravo's page says.", "url": url, "by": "Bravo"}
            doc["now"][0]["source"]["url"] = url
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f)
            errs, _, _ = validate.validate(data)
            hit = [e for e in errs if "no AI run may read it" in e]
            self.assertEqual(len(hit), 2, errs)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_the_real_data_passes(self):
        errs, _, _ = validate.validate()
        self.assertEqual([e for e in errs if "index.php" in e], [])


if __name__ == "__main__":
    unittest.main()
