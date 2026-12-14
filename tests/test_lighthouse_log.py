"""Tests for the speed history (.github/lighthouse_log.py, Dec 14, 2026). The report below has the shape Lighthouse CI 0.14 writes
(checked against real reports of this site, Lighthouse 12.1.0), cut down to the parts the script reads.
Run: python3 -m unittest discover tests
"""
import contextlib, csv, importlib.util, io, json, os, re, shutil, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_spec = importlib.util.spec_from_file_location("lighthouse_log", os.path.join(ROOT, ".github", "lighthouse_log.py"))
ll = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ll)
import logcheck  # noqa: E402


class LighthouseLog(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ct-lh-")
        self.addCleanup(shutil.rmtree, self.d, ignore_errors=True)
        self.log = os.path.join(self.d, "log.csv")
        self.manifest = []

    def report(self, path, total, best=True, performance=0.97):
        name = f"r{len(self.manifest)}.report.json"
        items = [{"resourceType": "total", "requestCount": 4, "transferSize": total}, {"resourceType": "document", "requestCount": 1, "transferSize": 36156}]
        audits = {"largest-contentful-paint": {"numericValue": 1055.4476}, "cumulative-layout-shift": {"numericValue": 0.01234},
                  "total-blocking-time": {"numericValue": 0}, "resource-summary": {"details": {"items": items}}}
        with open(os.path.join(self.d, name), "w", encoding="utf-8") as f:
            json.dump({"lighthouseVersion": "12.1.0", "audits": audits}, f)
        self.manifest.append({"url": f"http://localhost:51463{path}", "isRepresentativeRun": best, "jsonPath": f"/home/runner/x/{name}",
                              "summary": {"performance": performance, "accessibility": 1, "best-practices": 1, "seo": 1}})
        with open(os.path.join(self.d, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(self.manifest, f)

    def run_it(self, commit="abc1234"):
        with contextlib.redirect_stdout(io.StringIO()):
            ll.main(["--reports", self.d, "--log", self.log, "--commit", commit, "--date", "2026-12-19"])
        with open(self.log, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    def test_one_row_per_page_from_the_median_run(self):
        self.report("/index.html", 99999, best=False)
        self.report("/index.html", 38261)
        self.report("/extras/watch/index.html", 50000)
        self.report("/rhony.html", 10500)
        got = self.run_it()
        self.assertEqual([r["page"] for r in got], ["/", "/extras/watch/", "/rhony"])
        self.assertEqual(got[0], {"date": "2026-12-19", "commit": "abc1234", "page": "/", "performance": "97", "accessibility": "100",
                                  "best_practices": "100", "seo": "100", "lcp_ms": "1055", "cls": "0.012", "tbt_ms": "0", "total_kb": "38.3",
                                  "html_kb": "36.2", "requests": "4", "lighthouse": "12.1.0"})

    def test_the_same_commit_is_logged_once_and_a_new_week_adds_rows(self):
        self.report("/index.html", 38261)
        self.assertEqual(len(self.run_it()), 1)
        self.assertEqual(len(self.run_it()), 1)
        self.assertEqual([r["commit"] for r in self.run_it("def5678")], ["abc1234", "def5678"])

    def test_a_score_lighthouse_could_not_give_stays_blank(self):
        self.report("/index.html", 38261, performance=None)
        self.assertEqual(self.run_it()[0]["performance"], "")

    def test_the_wiring(self):
        self.assertIn("logs/lighthouse-log.csv", logcheck.APPEND_ONLY)
        with open(os.path.join(ROOT, ".github", "workflows", "lighthouse-log.yml"), encoding="utf-8") as f:
            yml = f.read()
        self.assertEqual(re.findall(r"git add (.+)", yml), ["logs/lighthouse-log.csv"])
        self.assertIn("[skip netlify]", yml)
        with open(os.path.join(ROOT, "lighthouserc.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["ci"]["upload"], {"target": "filesystem", "outputDir": ".lighthouseci-reports"})


if __name__ == "__main__":
    unittest.main()
