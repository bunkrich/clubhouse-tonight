"""bravo_grid.js against a local stand-in for Bravo's schedule page (no network).

Dec 9 and Dec 11, 2026: the evening prefetch failed with "waitForSelector: Timeout 20000ms exceeded". Around
7 PM ET Bravo adds a new last day to its date tabs, and that day can have no listings for a while. An empty tab
at the far end now counts as "not listed yet"; an empty tab anywhere else still fails the read, naming the date.
Dec 25, 2026: Bravo's page now opens with the first tab's rows hidden, so the reader waits for rows in the page,
not on screen.

Needs node and Playwright with Chromium (the prefetch workflow installs them); skipped when they're missing.
"""
import functools
import http.server
import json
import os
import shutil
import subprocess
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "bravo_grid"


def playwright_ready():
    if not shutil.which("node"):
        return False
    r = subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True,
                       env={**os.environ, "NODE_PATH": _node_path()})
    return r.returncode == 0


def _node_path():
    try:
        root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()
    except OSError:
        root = ""
    return os.pathsep.join(p for p in (os.environ.get("NODE_PATH", ""), str(ROOT / "node_modules"), root) if p)


@unittest.skipUnless(playwright_ready(), "needs node + Playwright with Chromium")
class BravoGridEmptyTabs(unittest.TestCase):
    def test_the_page_is_read_on_eastern_time(self):
        # Bravo's page decides which shows to show from the visitor's clock; GitHub's runners are on UTC.
        self.assertIn("timezoneId: 'America/New_York'", (ROOT / "bravo_grid.js").read_text())

    @classmethod
    def setUpClass(cls):
        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        handler = functools.partial(Quiet, directory=str(FIXTURE))
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}/page.html"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def read(self, empty="", late="", hidden=""):
        env = {**os.environ, "NODE_PATH": _node_path(), "BRAVO_TAB_WAIT_MS": "1500"}
        return subprocess.run(["node", "bravo_grid.js", "--all", "--url",
                               f"{self.base}?empty={empty}&late={late}&hidden={hidden}"],
                              cwd=ROOT, capture_output=True, text=True, env=env, timeout=120)

    def test_a_slot_that_crosses_midnight_gets_its_real_runtime(self):
        # DATA-01 (Dec 23, 2026): Bravo dates the end of a slot that ends after midnight on the slot's own start date,
        # so 23:30 to 00:45 read as -1365 minutes, and a negative runtime stops the morning build (C30/C31).
        r = self.read(late="2026-12-12")
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = json.loads(r.stdout)["rows"]
        self.assertEqual(len(rows), 5)
        late = next(x for x in rows if x["show"] == "Late Show 2026-12-12")
        self.assertEqual((late["night"], late["date"], late["time"], late["end"], late["runtime"]),
                         ("2026-12-12", "2026-12-12", "23:30", "00:45", 75))
        self.assertTrue(all(x["runtime"] == 60 for x in rows if x is not late), rows)   # the plain slots are untouched

    def test_every_tab_listed(self):
        r = self.read()
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(len(out["rows"]), 4)
        self.assertEqual(out["not_listed_yet"], [])
        self.assertEqual(sorted(out["page_copy"]), ["age", "cache", "last_modified"])  # how old Bravo's copy of the page is

    def test_the_first_tab_is_read_while_bravo_hides_it(self):
        # Dec 25, 2026: since 9:31 PM ET on Dec 24, Bravo's page opens with tab 1's rows loaded but hidden under an
        # "is-loading" box, and clicking the open tab loads nothing. Waiting for the rows to be visible failed every
        # prefetch from 1:52 AM ET with "no shows on the 2026-12-24 tab (tab 1 of 16)".
        r = self.read(hidden="1")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual([x["date"] for x in out["rows"]], ["2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14"])
        self.assertEqual(out["not_listed_yet"], [])

    def test_an_empty_newest_tab_is_not_listed_yet(self):
        r = self.read("2026-12-14")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["not_listed_yet"], ["2026-12-14"])
        self.assertEqual([x["date"] for x in out["rows"]], ["2026-12-11", "2026-12-12", "2026-12-13"])

    def test_an_empty_early_tab_still_fails_and_names_the_date(self):
        r = self.read("2026-12-12")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no shows on the 2026-12-12 tab (tab 2 of 4)", r.stderr)


if __name__ == "__main__":
    unittest.main()
