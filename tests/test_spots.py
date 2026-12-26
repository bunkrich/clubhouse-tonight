"""Bravo Spots (/extras/spots/, Dec 25, 2026): real places from Bravo shows that a fan can go to.

1. The data. data/extras/editorial/spots.json passes scripts/extras/validate.py; every spot has a source on https, a
   show with colours and a name the page can print; no spot is a home (a season's rented house is a town-level pin
   with no street address); every spot lands in exactly one place on the page, and the metros hold the spots you'd
   expect (SUR in Los Angeles, the Brownstone in New Jersey, the Atlantis in the rest of the world).
2. The built page. It is in the sitemap and llms.txt, under the 12,000-byte page budget, and lists every spot in its
   HTML (so it reads with JavaScript off), open ones first in each place, with the numbers in its tiles worked out from
   the same data. Its two data files have budgets. The Extras hub links to it.
3. The browser (headless Chrome; skipped without one): the map draws a pin for every spot, a place chip filters the
   list and the pins, a row opens its spot in the card with a Directions link and its sources, "Still open" hides
   the closed spots, and an address that names a spot opens it.
"""
import gzip
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))

from src.build import extras  # noqa: E402
from src.checks import output  # noqa: E402
import validate  # noqa: E402

PAGE = "extras/spots/index.html"


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


DOC = json.loads(read("data", "extras", "editorial", "spots.json"))
SHOWS = {k: v for k, v in json.loads(read("src", "pages", "extras", "shows.json")).items() if not k.startswith("_")}
NAMES = {k: v for k, v in re.findall(r'(\w+): "([^"]+)"', re.search(r"const SPOT_SHOW = (\{[\s\S]*?\});", read("src", "build", "extras.js")).group(1))}
COLKEY = lambda k: k if k.startswith("rh") else re.sub(r"[^a-z0-9]", "", NAMES[k].lower())   # spotCol() in src/build/extras.js
PICKED = ["vanderpumprules", "vanderpumpvilla", "thevalley", "winterhouse", "topchef"]   # the colours Claude picked for Bravo Spots


class Data(unittest.TestCase):
    def test_the_data_passes_its_schema_and_rules(self):
        errs, _warns, stats = validate.validate()
        self.assertEqual(errs, [])
        self.assertEqual(stats["spots"], len(DOC["spots"]))
        self.assertGreaterEqual(len(DOC["spots"]), 150, "the research found 213; a big drop means spots were lost")

    def test_every_spot_has_a_source_a_show_with_colours_and_a_name_for_its_show(self):
        for s in DOC["spots"]:
            self.assertTrue(s["sources"] and all(u.startswith("https://") for u in s["sources"]), s["id"])
            for k in s["shows"]:
                self.assertIn(k, NAMES, f"{s['id']}: {k} has no name in SPOT_SHOW")
                self.assertIn(COLKEY(k), SHOWS, f"{s['id']}: {k} has no colours in src/pages/extras/shows.json")

    def test_the_shows_only_bravo_spots_draws_sit_apart(self):
        """The five colours picked for Bravo Spots are each far from every other show colour Extras draws, in both
        themes (CIE76 over 15, the rule test_looks holds the Real Housewives to)."""
        def lab(h):
            v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
            x, y, z = (.4124 * v[0] + .3576 * v[1] + .1805 * v[2]) / .95047, .2126 * v[0] + .7152 * v[1] + .0722 * v[2], (.0193 * v[0] + .1192 * v[1] + .9505 * v[2]) / 1.08883
            f = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116
            return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))
        dist = lambda a, b: sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** .5
        light, dark = output.dressed(ROOT)
        codes = {v[0]: k for k, v in SHOWS.items()}
        for theme in (light, dark):
            rows = [r for r in theme if r[0] in codes]
            for a in rows:
                if codes[a[0]] not in PICKED:
                    continue
                for b in rows:
                    if b is not a:
                        self.assertGreater(dist(a[1], b[1]), 15, f"{a[0]} {a[1]} and {b[0]} {b[1]} are too close to tell apart")

    def test_no_spot_is_a_home(self):
        for s in DOC["spots"]:
            if s["precision"] == "town":
                self.assertNotIn("address", s, f"{s['id']}: a town-level pin carries no street")
            if validate.RESIDENCE.search(s["name"]) and s["kind"] in ("town", "other"):
                self.assertEqual(s["precision"], "town", s["id"])

    def test_the_rule_catches_a_house_pinned_to_its_door(self):
        """validate.py, on a copy of the data with one made-up season house pinned to its door and one closed date on
        an open spot."""
        import shutil
        import tempfile
        tmp = tempfile.mkdtemp(prefix="ct-spots-")
        try:
            d = os.path.join(tmp, "extras")
            shutil.copytree(os.path.join(ROOT, "data", "extras"), d)
            doc = json.loads(json.dumps(DOC))
            doc["spots"].append(dict(doc["spots"][0], id="a-house", name="The Summer House", kind="town", precision="venue"))
            doc["spots"].append(dict(doc["spots"][0], id="still-open", status="open", closed=2020))
            with open(os.path.join(d, "editorial", "spots.json"), "w", encoding="utf-8") as f:
                json.dump(doc, f)
            errs, _w, _s = validate.validate(d)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        self.assertTrue(any("a-house" in e and "private home" in e for e in errs), errs)
        self.assertTrue(any("still-open" in e and "not marked closed" in e for e in errs), errs)

    def test_each_spot_lands_in_one_place(self):
        m = {s["id"]: extras.metro(s) for s in DOC["spots"]}
        keys = {k for k, *_ in extras.METROS} | {"us", "world"}
        self.assertTrue(set(m.values()) <= keys)
        self.assertEqual(m["sur-restaurant-and-lounge"], "la")
        self.assertEqual(m["the-brownstone"], "nj")
        self.assertEqual(m["atlantis-the-palm"], "world")
        self.assertEqual(m["republic-garden-and-lounge"], "chs")

    def test_ids_are_unique(self):
        ids = [s["id"] for s in DOC["spots"]]
        self.assertEqual(len(ids), len(set(ids)))


class Built(unittest.TestCase):
    def setUp(self):
        self.html = read(PAGE)

    def test_it_is_listed_where_the_site_lists_its_pages(self):
        self.assertIn(PAGE, output.EXTRAS)
        self.assertIn(PAGE, extras.PAGES)
        self.assertIn("https://clubhousetonight.com/extras/spots/", read("sitemap.xml"))
        self.assertIn("/extras/spots/", read("llms.txt"))
        self.assertIn('href="/extras/spots/"', read("extras", "index.html"), "the Extras hub links to Bravo Spots")
        self.assertIn("assets/spots.js", output.EXTRAS_ONLY)

    def test_it_is_under_its_budgets(self):
        self.assertLessEqual(len(gzip.compress(self.html.encode())), output.PAGE_BUDGET)
        for f in ("extras/data/spots.json", "extras/data/us.json"):
            self.assertIn(f, output.DATA_BUDGET)
            with open(os.path.join(ROOT, f), "rb") as fh:
                self.assertLessEqual(len(gzip.compress(fh.read())), output.DATA_BUDGET[f], f)

    def test_every_spot_is_in_the_html_open_ones_first(self):
        ids = re.findall(r'<li data-id="([a-z0-9-]+)"', self.html)
        self.assertEqual(sorted(ids), sorted(s["id"] for s in DOC["spots"]))
        rank = {"open": 0, "unknown": 1, "closed": 2}
        by = {s["id"]: s for s in DOC["spots"]}
        for card in re.findall(r'<ul class="sl">(.*?)</ul>', self.html):
            r = [rank[by[i]["status"]] for i in re.findall(r'data-id="([a-z0-9-]+)"', card)]
            self.assertEqual(r, sorted(r))

    def test_the_tiles_count_the_data(self):
        S = DOC["spots"]
        tile = lambda i: re.search(r'id="%s">([\d,]+)<' % i, self.html).group(1)
        self.assertEqual(tile("nT"), str(len(S)))
        self.assertEqual(tile("nO"), str(sum(1 for s in S if s["link"] != "filmed")))
        self.assertEqual(tile("nP"), str(sum(1 for s in S if s["status"] == "open")))

    def test_the_data_file_is_the_builders(self):
        self.assertEqual(json.loads(read("extras", "data", "spots.json")), json.loads(json.dumps(extras.spots_data(), ensure_ascii=False)))

    def test_no_home_address_in_the_data_file(self):
        for s in json.loads(read("extras", "data", "spots.json"))["spots"]:
            if s["precision"] == "town":
                self.assertNotIn("address", s)


CHROME = subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, cwd=ROOT).returncode == 0


@unittest.skipUnless(CHROME, "needs Playwright and headless Chrome")
class Browser(unittest.TestCase):
    """The committed page, served from the repo, in headless Chrome (Playwright)."""

    def drive(self, steps):
        js = r"""
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const root = process.argv[1];
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html';
  const f = path.join(root, u); fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'content-type': f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : f.endsWith('.css') ? 'text/css' : 'application/json' }); r.end(b); }); });
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch(), out = {}, errs = [];
  const p = await b.newPage({ viewport: { width: 430, height: 900 } });
  p.on('pageerror', e => errs.push(String(e)));
  await p.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  await p.goto(`http://127.0.0.1:${port}/extras/spots/`); await p.waitForFunction(() => document.querySelectorAll('#pins circle').length > 0);
  out.pins = await p.$$eval('#pins circle', c => c.length);
  out.rows = await p.$$eval('#list li', l => l.length);
  await p.click('#places .chip[data-m="chs"]'); await p.waitForTimeout(100);
  out.chsRows = await p.$$eval('#list li:not([hidden])', l => l.length);
  out.chsPins = await p.$$eval('#pins circle', c => c.length);
  out.chsCards = await p.$$eval('#list .pl:not([hidden])', l => l.length);
  await p.click('#places .chip[data-m=""]');
  await p.click('#list li[data-id="sur-restaurant-and-lounge"] button');
  out.sheet = await p.$eval('#sheet h3', h => h.textContent);
  out.dir = await p.$eval('#sheet .acts a', a => a.href);
  out.srcs = await p.$$eval('#sheet .srcs a', a => a.map(x => x.href));
  out.hash = await p.evaluate(() => location.hash);
  await p.click('#filters [data-c="0"]');
  out.openRows = await p.$$eval('#list li:not([hidden])', l => l.length);
  out.openPins = await p.$$eval('#pins circle', c => c.length);
  await p.evaluate(() => localStorage.clear());
  await p.goto('about:blank');
  await p.goto(`http://127.0.0.1:${port}/extras/spots/#the-brownstone`); await p.waitForFunction(() => (document.querySelector('#sheet h3') || {}).textContent === 'The Brownstone', null, { timeout: 5000 }).catch(() => {});
  out.fromHash = await p.$eval('#sheet h3', h => h.textContent);
  out.errs = errs; console.log(JSON.stringify(out)); await b.close(); srv.close();
});"""
        r = subprocess.run(["node", "-e", js, ROOT], capture_output=True, text=True, timeout=120, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout.strip().splitlines()[-1])

    def test_the_map_the_filters_and_the_card(self):
        o = self.drive([])
        S = DOC["spots"]
        self.assertEqual(o["errs"], [])
        self.assertEqual(o["pins"], len(S))
        self.assertEqual(o["rows"], len(S))
        chs = sum(1 for s in S if extras.metro(s) == "chs")
        self.assertEqual((o["chsRows"], o["chsPins"], o["chsCards"]), (chs, chs, 1))
        self.assertEqual(o["sheet"], "SUR Restaurant & Lounge")
        self.assertTrue(o["dir"].startswith("https://www.google.com/maps/search/?api=1&query="))
        self.assertTrue(o["srcs"] and all(u.startswith("https://") for u in o["srcs"]))
        self.assertEqual(o["hash"], "#sur-restaurant-and-lounge")
        still = sum(1 for s in S if s["status"] != "closed")
        self.assertEqual((o["openRows"], o["openPins"]), (still, still))
        self.assertEqual(o["fromHash"], "The Brownstone")


if __name__ == "__main__":
    unittest.main()
