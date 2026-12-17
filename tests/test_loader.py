"""The one loader and the one clock (PLAN 4.2, Phase 1).

The loader replaces four separate ways v1 read data.js. These tests keep v1's own reader snippets, word for word, and
require the loader to give the same values (and, for the homepage script, the same bytes) on the live data and on every
fixture day. The clock tests cover both faces (Node and Python) on ordinary days, at the 6:00 AM TV-day rollover and
on the two days a year the New York clock changes.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.data import clock, loader  # noqa: E402

FIXTURES = os.path.join(ROOT, "tests", "fixtures")
DAYS = [ROOT] + sorted(d for d in glob.glob(os.path.join(FIXTURES, "day-*")) if os.path.isfile(os.path.join(d, "data.js")))

# v1's readers, kept exactly as they were on main on Dec 8, 2026 (showpages.load() and the slimming step in build.py)
V1_LOAD = r"""const fs=require('fs'),vm=require('vm');const c={};vm.createContext(c);
vm.runInContext(fs.readFileSync('data.js','utf8').replace(/^const /gm,'var '),c);
const o={};for(const k of Object.keys(c))o[k]=c[k];process.stdout.write(JSON.stringify(o));"""
V1_SLIM = "const s=require('fs').readFileSync(0,'utf8');const n=JSON.parse(process.argv[1]);const o=new Function(s+';return {'+n.join(',')+'}')();process.stdout.write(n.map(k=>'const '+k+'='+JSON.stringify(o[k])+';').join('\\n'))"
PAGE_SKIP = {"CAST", "TBA_CHECK", "SKIPS", "PEACOCK_DROP"}   # build.py's list


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def node(*args, **kw):
    return subprocess.run(["node", *args], capture_output=True, text=True, **kw)


class Loader(unittest.TestCase):
    def test_there_is_data_to_test_with(self):
        self.assertGreaterEqual(len(DAYS), 3, DAYS)

    def test_data_matches_v1s_reader_on_every_day(self):
        for day in DAYS:
            with self.subTest(day=os.path.relpath(day, ROOT)):
                v1 = json.loads(node("-e", V1_LOAD, cwd=day).stdout)
                self.assertEqual(loader.data(day), v1)
                self.assertGreater(len(v1["EPISODES"]), 5)

    def test_page_script_matches_v1s_slimming_step_byte_for_byte(self):
        for day in DAYS:
            with self.subTest(day=os.path.relpath(day, ROOT)):
                d = read(os.path.join(day, "data.js"))
                names = re.findall(r'^const\s+([A-Z_][A-Z0-9_]*)\s*=', d, re.M)
                v1 = node("-e", V1_SLIM, json.dumps([n for n in names if n not in PAGE_SKIP]), input=d).stdout
                self.assertEqual(loader.page_script(sorted(PAGE_SKIP), day), v1)
                self.assertNotIn("const CAST=", v1)
                self.assertIn("const EPISODES=", v1)

    def test_the_default_folder_is_the_current_one(self):
        cwd = os.getcwd()
        os.chdir(DAYS[1])
        try:
            self.assertEqual(loader.data(), loader.data(DAYS[1]))
        finally:
            os.chdir(cwd)

    def test_history_and_checked_are_the_files_as_json(self):
        for day in DAYS:
            if os.path.isfile(os.path.join(day, "history.json")):
                self.assertEqual(loader.history(day), json.loads(read(os.path.join(day, "history.json"))))
            if os.path.isfile(os.path.join(day, "checked.json")):
                self.assertEqual(loader.checked(day), json.loads(read(os.path.join(day, "checked.json"))))

    def test_node_and_python_faces_agree(self):
        js = "const l=require(process.argv[1]);const d=l.data(process.argv[2]);const o={};for(const k of Object.keys(d))o[k]=d[k];process.stdout.write(JSON.stringify(o))"
        r = node("-e", js, os.path.join(ROOT, "src", "data", "loader.js"), DAYS[1])
        self.assertEqual(json.loads(r.stdout), loader.data(DAYS[1]))

    def test_a_missing_or_broken_file_is_an_error_that_says_which(self):
        d = tempfile.mkdtemp(prefix="ct-loader-")
        try:
            for call, name in ((loader.data, "data"), (loader.history, "history"), (loader.checked, "checked")):
                with self.assertRaises(loader.LoadError) as cm:
                    call(d)
                self.assertIn(f"could not read {name} from {d}", str(cm.exception))
            with open(os.path.join(d, "data.js"), "w") as f:
                f.write("const EPISODES = [ ;\n")
            with self.assertRaises(loader.LoadError) as cm:
                loader.data(d)
            self.assertIn("data.js:1", str(cm.exception))   # the line of data.js that is wrong
            with open(os.path.join(d, "history.json"), "w") as f:
                f.write("{ not json")
            with self.assertRaises(loader.LoadError):
                loader.history(d)
        finally:
            import shutil
            shutil.rmtree(d, ignore_errors=True)

    def test_an_unknown_request_fails(self):
        self.assertNotEqual(node(os.path.join(ROOT, "src", "data", "loader.js"), ROOT, "nonsense").returncode, 0)

    def test_nothing_else_opens_data_js(self):
        """The loader is the only parser of data.js in the build. This lists every other place that opens the file,
        and why, so a new reader has to be added here on purpose (or, better, use the loader)."""
        allowed = {
            "src/data/loader.js": "the loader itself",
            "build.py": "reads the text for the build ID hash and the UPDATED line (v1 code, not a parse of the lists)",
            "prerender.py": "reads the text for a fingerprint only (v1 code)",
            "reconcile.py": "main owns it (PLAN 2.4), so v2 does not rewire it; it parses data.js with Node, like the loader",
            "apply_grid.py": "main owns it (PLAN 2.4); the routine's own tool, no build runs it",
            "costlog.py": "main owns it; no build runs it",
            "logcheck.py": "main owns it; its ledger check hands the path to apply_grid.py's reader (Brent said yes, Dec 14, 2026)",
        }
        pat = re.compile(r"""(?:readFileSync|open)\([^)\n]*data\.js|["']data\.js["']\s*\)""")
        found = set()
        files = glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "*.js")) + \
            glob.glob(os.path.join(ROOT, "src", "**", "*.py"), recursive=True) + glob.glob(os.path.join(ROOT, "src", "**", "*.js"), recursive=True)
        for f in files:
            rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
            if rel != "data.js" and pat.search(read(f)):
                found.add(rel)
        self.assertEqual(sorted(found - set(allowed)), [], "these files open data.js themselves; use src/data/loader instead")


MOMENTS = [   # (instant, today in New York, TV day in New York)
    ("2026-12-08T15:00:00-05:00", "2026-12-08", "2026-12-08"),
    ("2026-12-08T05:59:59-05:00", "2026-12-08", "2026-12-07"),   # before 6:00 AM still belongs to the night before
    ("2026-12-08T06:00:00-05:00", "2026-12-08", "2026-12-08"),
    ("2026-12-09T00:30:00-05:00", "2026-12-09", "2026-12-08"),
    ("2026-12-09T04:59:00Z", "2026-12-08", "2026-12-08"),        # 11:59 PM in New York, written in UTC
    ("2026-12-09T05:00:00Z", "2026-12-09", "2026-12-08"),        # midnight in New York
    ("2027-01-01T00:10:00-05:00", "2027-01-01", "2026-12-31"),   # across the year
    ("2027-03-01T03:00:00-05:00", "2027-03-01", "2027-02-28"),   # across a month end
    ("2027-03-14T01:30:00-05:00", "2027-03-14", "2027-03-13"),   # clocks go forward at 2:00 AM this morning
    ("2027-03-14T05:59:00-04:00", "2027-03-14", "2027-03-13"),
    ("2027-03-14T06:00:00-04:00", "2027-03-14", "2027-03-14"),
    ("2026-11-01T01:30:00-04:00", "2026-11-01", "2026-10-31"),   # clocks go back at 2:00 AM this morning
    ("2026-11-01T01:30:00-05:00", "2026-11-01", "2026-10-31"),   # the same wall time, an hour later
    ("2026-11-01T06:00:00-05:00", "2026-11-01", "2026-11-01"),
    ("2026-12-08T20:00:00+00:00", "2026-12-08", "2026-12-08"),
]
CLOCK_JS = os.path.join(ROOT, "src", "data", "clock.js")
ASK = "const c=require(process.argv[1]);process.stdout.write(JSON.stringify([c.now().getTime(),c.today(),c.tvDay()]))"


class Clock(unittest.TestCase):
    def js(self, now=None):
        env = {k: v for k, v in os.environ.items() if k not in ("CT_NOW", "NODE_OPTIONS")}
        if now is not None:
            env["CT_NOW"] = now
        return node("-e", ASK, CLOCK_JS, env=env)

    def py(self, now):
        with mock.patch.dict(os.environ, {"CT_NOW": now}):
            return [int(clock.now().timestamp() * 1000), clock.today(), clock.tv_day()]

    def test_both_faces_give_the_same_day_at_every_moment(self):
        for now, today, tv in MOMENTS:
            with self.subTest(now=now):
                r = self.js(now)
                self.assertEqual(r.returncode, 0, r.stderr)
                got_js, got_py = json.loads(r.stdout), self.py(now)
                self.assertEqual(got_js, got_py)
                self.assertEqual(got_py[1:], [today, tv])

    def test_new_york_time_is_wall_clock_time(self):
        with mock.patch.dict(os.environ, {"CT_NOW": "2027-03-14T12:00:00Z"}):
            self.assertEqual(clock.now_ny().strftime("%Y-%m-%d %H:%M %Z"), "2027-03-14 08:00 EDT")
        with mock.patch.dict(os.environ, {"CT_NOW": "2026-12-08T12:00:00Z"}):
            self.assertEqual(clock.now_ny().strftime("%Y-%m-%d %H:%M %Z"), "2026-12-08 07:00 EST")

    def test_a_frozen_time_without_an_offset_is_refused_by_both(self):
        for bad in ("2026-12-08T15:00:00", "2026-12-08", "tomorrow", "2026-12-08 15:00"):
            with self.subTest(bad=bad):
                r = self.js(bad)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("is not an instant with a UTC offset", r.stderr)
                with mock.patch.dict(os.environ, {"CT_NOW": bad}):
                    with self.assertRaises(ValueError) as cm:
                        clock.now()
                self.assertIn("is not an instant with a UTC offset", str(cm.exception))

    def test_with_nothing_frozen_both_read_the_real_clock(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("CT_NOW", None)
            py_ms = clock.now().timestamp() * 1000
        self.assertLess(abs(py_ms - time.time() * 1000), 5_000)
        r = self.js()
        self.assertLess(abs(json.loads(r.stdout)[0] - time.time() * 1000), 5_000)

    def test_an_empty_ct_now_means_not_frozen(self):
        r = self.js("")
        self.assertEqual(r.returncode, 0, r.stderr)
        with mock.patch.dict(os.environ, {"CT_NOW": ""}):
            self.assertLess(abs(clock.now().timestamp() - time.time()), 5)


if __name__ == "__main__":
    unittest.main()
