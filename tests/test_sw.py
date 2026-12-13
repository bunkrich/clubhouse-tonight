"""The service worker's handover rules (PLAN section 7.3, check N13), each shown failing on purpose.

The cases run in Node against a small stand-in for the browser's cache, client and fetch APIs (src/checks/sw_rules.js).
No installs, no browser. Three things are held here:

- v2's worker passes every case, as source (src/sw/sw.js) and as built (/sw.js), against main's worker
- a worker with one rule broken fails the case for that rule (so a green run means something)
- /sw.js and /version.txt keep their no-cache header, and the page side listens for the "ct-build" message
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.checks import netlify_rules as nr, output  # noqa: E402
from src.build import extras  # noqa: E402

RULES = os.path.join(ROOT, "src", "checks", "sw_rules.js")
SOURCE = os.path.join(ROOT, "src", "sw", "sw.js")
BUILT = os.path.join(ROOT, "sw.js")
V1 = os.path.join(ROOT, "src", "checks", "v1_sw.js")

# PLAN 7.3's table, row by row: the words each case's name must contain
PLAN_ROWS = [
    "activate with a v1-style cache present",
    "activate with no older cache",
    "install when a shared CSS or JS file",
    "a request for /extras/data/world.json",
    "an Extras page v2 builds: saved when visited",   # PLAN 7.2.6
    "a page visit with ?v=<build>",
    "v1's worker (from main) activates over a v2 cache",
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def cases(v2_file, v1_file=V1):
    r = subprocess.run(["node", RULES, v2_file, v1_file], capture_output=True, text=True)
    if r.returncode:
        raise AssertionError("the handover cases could not be run:\n" + r.stderr[-800:])
    return json.loads(r.stdout)


class Handover(unittest.TestCase):
    def passes(self, worker):
        got = cases(worker)
        self.assertGreaterEqual(len(got), 14)
        for name, res in got.items():
            with self.subTest(case=name):
                self.assertTrue(res["ok"], res["why"])
        return got

    def test_the_source_passes_every_case(self):
        got = self.passes(SOURCE)
        for row in PLAN_ROWS:
            self.assertTrue([n for n in got if row in n], f"PLAN 7.3's row {row!r} has no case")

    def test_the_built_worker_passes_every_case(self):
        self.passes(BUILT)

    def test_the_built_worker_is_the_source_filled_in(self):
        built, src = read(BUILT), read(SOURCE)
        build = read(os.path.join(ROOT, "version.txt")).strip()
        self.assertRegex(build, r"^[0-9a-f]{12}$")
        pages = re.search(r"const PAGES=(\[.*?\]);", built).group(1)
        shared = re.search(r"const SHARED=(\[.*?\]);", built).group(1)
        later = re.search(r"const LATER=(\[.*?\]);", built).group(1)
        lazy = re.search(r"const LAZY=(\[.*?\]);", built).group(1)
        self.assertEqual(built, src.replace("__BUILD__", build).replace("__PAGES__", pages).replace("__SHARED__", shared)
                         .replace("__LATER__", later).replace("__LAZY__", lazy))
        self.assertNotIn("__", re.sub(r"/\*.*?\*/", "", built, flags=re.S), "a placeholder was left unfilled")
        self.assertIn("/", json.loads(pages))
        # every shared file the homepage loads is on the worker's required list, with this build's ID in its address
        # (the three files only Extras pages load are on the saved-when-asked list instead: PLAN 7.2.6)
        extras_only = sorted(f"/assets/{f}?v={build}" for f in extras.ASSETS)
        self.assertEqual(sorted(json.loads(lazy)), extras_only)
        want = sorted(f"/assets/{f}?v={build}" for f in os.listdir(os.path.join(ROOT, "assets")) if f not in extras.ASSETS)
        self.assertEqual(sorted(json.loads(shared)), want)
        self.assertEqual(json.loads(later), ["/" + p[:-len("index.html")] for p in extras.PAGES], "every Extras page (Phase 4B: the Watch guide and the franchise guides too), and only those")
        self.assertFalse(set(json.loads(later)) & set(json.loads(pages)), "an Extras page is saved at install")
        for page in extras.PAGES:   # every Extras page loads the Extras stylesheet; Trip Atlas and the Watch guide each load their script
            self.assertIn(f'"/assets/extras.css?v={build}"', read(os.path.join(ROOT, page)), page)
            for name, owner in (("trips.js", extras.PAGES[4]), ("watch.js", extras.WATCH)):
                self.assertEqual(f'"/assets/{name}?v={build}"' in read(os.path.join(ROOT, page)), page == owner, f"{page} and {name}")
        home, show = read(os.path.join(ROOT, "index.html")), read(os.path.join(ROOT, "wwhl.html"))
        for u in want:   # show.js and showpage.css are the show pages' own (Phase 3A, Afterglow step 6); everything else the homepage loads
            page, who = (show, "a show page") if u.startswith(("/assets/show.js?", "/assets/showpage.css?")) else (home, "the homepage")
            self.assertIn(f'"{u}"', page, f"{who} does not load {u}, so the copy the worker saved would never be used")

    def test_the_frozen_copy_of_v1s_worker_is_a_real_worker(self):
        v1 = read(V1)
        self.assertIn('k.startsWith("ct-")&&k!==CACHE', v1, "v1's clean-up rule: delete every other ct- cache")
        self.assertIn('postMessage({type:"ct-build"', v1)


class EachRuleCanFail(unittest.TestCase):
    """One rule is taken out of a copy of the worker; the case for that rule must then fail, and say why."""

    BREAKS = [
        ("old caches are not deleted on activate",
         'await Promise.all(keys.filter(k=>k.startsWith("ct-")&&k!==CACHE).map(k=>caches.delete(k)));', "",
         "activate with a v1-style cache present", "v1's cache is still there"),
        ("ct-build is posted even when no older cache existed",
         "if(hadOld)(await self.clients", "(await self.clients",
         "activate with no older cache", "a message was posted"),
        ("ct-build is never posted",
         'c.postMessage({type:"ct-build",build:BUILD})', "0",
         "activate with a v1-style cache present", "expected one ct-build message"),
        ("a shared file that fails is skipped instead of failing the install",
         "throw err;", "",
         "install when a shared CSS or JS file is unreachable", "the install went through"),
        ("a shared file that answers 404 is accepted",
         'if(!r.ok||r.redirected)throw new Error("shared file not saved: "+u);', "",
         "install when a shared CSS or JS file answers 404", "the install went through"),
        ("a failed install leaves its half-filled cache behind",
         "await caches.delete(CACHE);", "",
         "install when a shared CSS or JS file is unreachable", "a half-filled cache was left behind"),
        ("the shared files are not saved at install",
         "await c.put(u,r);", "",
         "install saves the shared CSS and JS with the pages", "not saved: /assets/"),
        ("every page visited is saved, whatever it is",
         "&&(PAGES.includes(url.pathname)||LATER.includes(url.pathname)))(await caches.open(CACHE))", ")(await caches.open(CACHE))",
         "a request for /extras/data/world.json", "/extras/data/world.json was saved"),
        ("an Extras page is not saved when it is visited",
         "||LATER.includes(url.pathname)", "",
         "an Extras page v2 builds", "was not saved when it was visited"),
        ("the Extras files are saved at install, with the shared ones",
         "await Promise.all(SHARED.map(async u=>{", "await Promise.all(SHARED.concat(LAZY).map(async u=>{",
         "an Extras page v2 builds", "asked for or saved at install"),
        ("an Extras file is fetched every time and never kept",
         "if(r.ok&&!r.redirected)(await caches.open(CACHE)).put(full,r.clone());", "",
         "an Extras page v2 builds", "was not saved when it was first asked for"),
        ("an Extras file that answers with a redirect is kept",
         "if(r.ok&&!r.redirected)(await caches.open(CACHE)).put(full,r.clone());", "(await caches.open(CACHE)).put(full,r.clone());",
         "an Extras page v2 builds", "a failed or redirected answer was saved"),
        ("a ?v= visit is answered from the saved copy",
         'if(url.searchParams.has("v")){', 'if(url.searchParams.has("never")){',
         "a page visit with ?v=<build>", "the network was not asked"),
        ("the cache name loses its ct- prefix",
         'const CACHE="ct-"+BUILD;', 'const CACHE="v2-"+BUILD;',
         "v1's worker (from main) activates over a v2 cache", "v2's cache is still there"),
        ("the offline page is dark only",
         'content="light dark"><title>Offline', 'content="dark"><title>Offline',
         "offline: a saved page still opens", "does not follow the device theme"),
    ]

    def test_each_break_fails_its_case(self):
        src = read(SOURCE)
        self.assertTrue(all(res["ok"] for res in cases(SOURCE).values()), "control: the unbroken worker passes")
        with tempfile.TemporaryDirectory(prefix="ct-sw-") as tmp:
            for what, old, new, case, why in self.BREAKS:
                with self.subTest(broken=what):
                    self.assertEqual(src.count(old), 1, f"the line this test removes is not in src/sw/sw.js exactly once: {old}")
                    bad = os.path.join(tmp, "sw.js")
                    with open(bad, "w", encoding="utf-8") as f:
                        f.write(src.replace(old, new))
                    got = cases(bad)
                    hit = [(n, r) for n, r in got.items() if n.startswith(case)]
                    self.assertTrue(hit, f"no case named {case!r}")
                    self.assertFalse(hit[0][1]["ok"], f"{what}: the case still passed")
                    self.assertIn(why, hit[0][1]["why"])
                    PROOF.append((what, f"{hit[0][0]}: {hit[0][1]['why']}"))

    def test_the_build_check_reports_a_broken_worker(self):
        """N13 as the build runs it (output.sw_handover): a broken /sw.js in a built folder is reported."""
        with tempfile.TemporaryDirectory(prefix="ct-sw-") as tmp:
            os.makedirs(os.path.join(tmp, "src", "checks"))
            for name in ("sw_rules.js", "v1_sw.js"):
                with open(os.path.join(tmp, "src", "checks", name), "w", encoding="utf-8") as f:
                    f.write(read(os.path.join(ROOT, "src", "checks", name)))
            with open(os.path.join(tmp, "sw.js"), "w", encoding="utf-8") as f:
                f.write(read(BUILT))
            self.assertEqual(output.sw_handover(tmp), [])
            with open(os.path.join(tmp, "sw.js"), "w", encoding="utf-8") as f:
                f.write(read(BUILT).replace("throw err;", ""))
            said = output.sw_handover(tmp)
            self.assertTrue(said and all(m.startswith("N13 sw.js: ") for m in said), said)
            self.assertTrue([m for m in said if "the install went through" in m], said)
            os.remove(os.path.join(tmp, "sw.js"))
            self.assertEqual(output.sw_handover(tmp), ["N13 sw.js: the build wrote no service worker"])


class Headers(unittest.TestCase):
    """PLAN 7.3's last row: the worker file itself must never be served from a browser's cache."""

    def test_sw_js_and_version_txt_are_still_no_cache(self):
        toml = read(os.path.join(ROOT, "netlify.toml"))
        for path in ("/sw.js", "/version.txt"):
            block = re.search(r'\[\[headers\]\]\n  for = "%s"\n  \[headers\.values\]\n((?:    .*\n)+)' % re.escape(path), toml)
            self.assertTrue(block, f"netlify.toml has no header block for {path}")
            self.assertRegex(block.group(1), r'Cache-Control = "[^"]*no-cache', path)

    def test_the_build_check_says_so_when_the_header_goes(self):
        toml = read(os.path.join(ROOT, "netlify.toml"))
        self.assertEqual(output.sw_headers(toml), [])
        gone = re.sub(r'(\[\[headers\]\]\n  for = "/sw\.js"\n  \[headers\.values\]\n)((?:    .*\n)+)',
                      lambda m: m.group(1) + '    X-Test-Fixture = "1"\n', toml)
        self.assertNotEqual(gone, toml)
        self.assertEqual(output.sw_headers(gone), ["N13 netlify.toml: /sw.js must be served with Cache-Control no-cache, or a browser could keep an old worker (PLAN 7.2)"])

    def test_the_worker_is_public_and_its_source_is_not(self):
        cfg = nr.load(ROOT)
        self.assertTrue(nr.is_public(cfg, "sw.js"))
        for private in ("/src/sw/sw.js", "/src/checks/sw_rules.js", "/src/checks/v1_sw.js"):
            self.assertTrue(nr.blocked(cfg, private), private)


class PageSide(unittest.TestCase):
    """The page's half of the handover: it registers /sw.js and reloads once on "ct-build" (v1's pages do the same)."""

    def test_the_shared_script_registers_the_worker_and_listens(self):
        js = read(os.path.join(ROOT, "assets", "site.js"))
        self.assertIn('navigator.serviceWorker.register("/sw.js")', js)
        self.assertIn('e.data.type === "ct-build"', js)
        self.assertIn("loc.reload()", js)
        self.assertIn('sessionStorage.getItem("ctSwFor")', js, "the reload happens once per build, never in a loop")


PROOF = []   # (what was broken, what the case said), for the table in the pull request


def tearDownModule():
    if len(PROOF) < len(EachRuleCanFail.BREAKS):
        return   # only write the table from a full, passing run
    os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
    cell = lambda x: str(x).replace("|", "¦")
    with open(os.path.join(ROOT, ".parity", "proof-sw.md"), "w", encoding="utf-8") as f:
        f.write("# Service worker handover (N13), each rule failing on purpose\n\n| What was broken on purpose | What the case said |\n|---|---|\n"
                + "\n".join(f"| {cell(a)} | `{cell(b)}` |" for a, b in PROOF) + "\n")


if __name__ == "__main__":
    unittest.main()
