"""Afterglow's show colours and icons (D-30): src/render/looks.json, src/build/looks.js and the pages they dress.

What these tests hold:
- the 14 shows Afterglow lists wear its neon colour in dark mode and its icon
- data.js is not changed by any of it: the feeds and the widget keep the colours they have
- the builders (Node) and the contrast check (Python) read looks.json the same way
- every show on the schedule has an icon the set can draw, and every drawing is plain path data
- the built pages carry the neon colour as --n1 beside the everyday pair, and only where it differs
The contrast of every neon colour is check N20's job (tests/test_output_rules.py proves each of its failures).
"""
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.checks import output  # noqa: E402
from src.data import loader  # noqa: E402

# Afterglow's rules doc, "Show colours and icons": the colour each show wears in dark mode, and its icon.
AFTERGLOW = {
    "Southern Charm": ("#b6ff3a", "palm"), "WWHL": ("#22d3f0", "mic"), "RHOP": ("#ff4bd2", "flute"),
    "RHOSLC": ("#3da5ff", "snowflake"), "RHONY": ("#ff2d55", "city"), "Below Deck": ("#ffc53d", "anchor"),
    "Small Town Trouble: Texas": ("#ff5f1f", "star"), "Wife Swap: RH Edition": ("#ffe14a", "house"),   # the doc says #ffe24a; data.js's #ffe14a is one step away and is kept (D-30). Small Town Trouble's orange is Brent's of Dec 14 (D-43): the doc's #ff7a3d came out brown
    "RHONJ": ("#ff9f43", "sunrise"), "RHOBH": ("#3dffc0", "diamond"), "RHOA": ("#ffab91", "peach"),
    "RHORI": ("#8fa8ff", "sailboat"), "Summer House": ("#5dff7a", "umbrella"), "Married to Medicine": ("#ff8fb1", "cross"),
}


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as f:
        return f.read()


def node(code):
    r = subprocess.run(["node", "-e", code], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


class Looks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.L = output.looks(ROOT)
        cls.shows = loader.data(ROOT)["SHOWS"]
        cls.extras = {k: v for k, v in json.loads(read("src", "pages", "extras", "shows.json")).items() if not k.startswith("_")}
        cls.dressed = node('const l=require("./src/build/looks.js"),D=require("./src/data/loader.js").data(".");console.log(JSON.stringify(l.shows(D.SHOWS)))')

    def everyday(self, name):
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        return self.shows[name][1:3] if name in self.shows else self.extras[key][1:3] if key in self.extras else None

    def test_the_14_afterglow_shows_wear_its_colour_in_dark_and_its_icon(self):
        self.assertEqual(set(self.L["shows"]), set(AFTERGLOW))
        for name, (neon, icon) in AFTERGLOW.items():
            with self.subTest(show=name):
                v = self.L["shows"][name]
                self.assertEqual(v["icon"], icon)
                pair = v.get("light") or self.everyday(name)
                self.assertIsNotNone(pair, "a show that is off the schedule needs its light pair written here")
                self.assertEqual(v.get("neon", pair[0]), neon, "the colour dark mode draws")

    def test_data_js_is_not_changed(self):
        """data.js is frozen until cutover and feeds schedule.json and the widget: the looks sit on top of it."""
        self.assertEqual(self.shows["RHORI"][1:4], ["#5fe3d3", "#1f6aa5", "crown"])
        self.assertEqual(self.shows["RHOSLC"][1:4], ["#5ab0ff", "#1f31a8", "crown"])
        self.assertNotIn("looks", read("showpages.py") + read("widget.js"))

    def test_a_dressed_row_keeps_data_js_shape_and_adds_the_neon_colour_last(self):
        self.assertEqual(list(self.dressed), list(self.shows))
        for name, row in self.dressed.items():
            with self.subTest(show=name):
                raw, v = self.shows[name], self.L["shows"].get(name, {})
                self.assertEqual(len(row), 6)
                self.assertEqual([row[0], row[4]], [raw[0], raw[4]], "the tile code and the Peacock link are data.js's")
                self.assertEqual(row[1:3], v.get("light", raw[1:3]))
                self.assertEqual(row[3], v.get("icon", raw[3]))
                self.assertEqual(row[5], v["neon"] if v.get("neon", row[1]).lower() != row[1].lower() else "")

    def test_the_builders_and_the_check_dress_a_show_the_same_way(self):
        light, dark = output.dressed(ROOT)
        mine = {a[0]: (a[1], a[2], b[1]) for a, b in zip(light, dark)}
        for name, row in self.dressed.items():
            self.assertEqual(mine[row[0]], (row[1], row[2], row[5] or row[1]), name)
        for key, row in node('const l=require("./src/build/looks.js"),S=require("./src/pages/extras/shows.json");const o={};'
                             'for(const k in S)if(k[0]!=="_")o[k]=[S[k][0]].concat(l.colours(k,S[k][1],S[k][2]));console.log(JSON.stringify(o))').items():
            self.assertEqual(mine[row[0]], (row[1], row[2], row[3] or row[1]), key)

    def test_a_show_wears_one_look_on_the_schedule_and_in_extras(self):
        for key, row in self.extras.items():
            name = next((n for n in self.shows if re.sub(r"[^a-z0-9]", "", n.lower()) == key), None)
            if name:
                self.assertEqual(row[1:3], self.shows[name][1:3], f"{key}: shows.json and data.js give one everyday pair, and looks.json dresses both")

    def test_every_show_on_the_schedule_has_an_icon_the_set_can_draw(self):
        for name, row in self.dressed.items():
            self.assertIn(row[3], self.L["icons"], f"{name} asks for the icon {row[3]}")
        self.assertEqual(len(self.L["icons"]), 18, "Afterglow's 14, crown, tv and glass for the shows it does not list, and tree for the holiday page (D-40)")
        self.assertEqual(set(self.L["icons"]) - {v[1] for v in AFTERGLOW.values()}, {"crown", "tv", "glass", "tree"})

    def test_every_drawing_is_plain_path_data_inside_the_24_box(self):
        for name, path in self.L["icons"].items():
            with self.subTest(icon=name):
                self.assertRegex(path, r"\A[MmLlHhVvCcSsQqTtAaZz0-9 .,\-]+\Z")
                self.assertTrue(path[0] in "Mm")
                self.assertLessEqual(len(path), 420, "a line icon, not an illustration")
                first = re.match(r"[Mm]\s*(-?[\d.]+)[ ,](-?[\d.]+)", path)
                self.assertTrue(first and 0 <= float(first.group(1)) <= 24 and 0 <= float(first.group(2)) <= 24)

    def test_an_icon_the_set_does_not_have_stops_the_build(self):
        r = subprocess.run(["node", "-e", 'require("./src/build/looks.js").icon("taxi")'], cwd=ROOT, capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('no icon called "taxi"', r.stderr)

    def test_shows_that_sat_on_top_of_each_other_no_longer_do(self):
        """Dec 11: RHOD's periwinkle was RHORI's, and RHOC's peach was RHOA's. Measured as the distance between two
        colours (CIE76); under about 10 two tiles read as one show at a glance."""
        def lab(h):
            v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
            x, y, z = (.4124 * v[0] + .3576 * v[1] + .1805 * v[2]) / .95047, .2126 * v[0] + .7152 * v[1] + .0722 * v[2], (.0193 * v[0] + .1192 * v[1] + .9505 * v[2]) / 1.08883
            f = lambda t: t ** (1 / 3) if t > .008856 else 7.787 * t + 16 / 116
            return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))
        dist = lambda a, b: sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** .5
        light, dark = output.dressed(ROOT)
        # the Real Housewives franchises (every row of shows.json until Bravo Spots, Dec 25, 2026, added the other shows;
        # those are held by test_the_shows_only_bravo_spots_draws_sit_apart below)
        keys = {f["key"] for f in json.loads(read(os.path.join(ROOT, "data", "extras", "franchises.json")))["franchises"]}
        housewives = {row[0] for k, row in self.extras.items() if k in keys}
        self.assertEqual(len(housewives), 13)
        for theme in (light, dark):
            rows = [r for r in theme if r[0] in housewives]
            self.assertEqual(len(rows), len(housewives))
            for i, a in enumerate(rows):
                for b in rows[i + 1:]:
                    self.assertGreater(dist(a[1], b[1]), 15, f"{a[0]} {a[1]} and {b[0]} {b[1]} are too close to tell apart on one page")


class Pages(unittest.TestCase):
    """The built pages: a show's neon colour rides beside its everyday pair, and only the one CSS rule reads it."""

    def test_the_homepage_rows(self):
        home = read("index.html")
        styles = set(re.findall(r'style="(--c1:[^"]*?)"', home))
        self.assertTrue(styles)
        by_pair = {}
        for name, row in Looks.node_rows().items():
            by_pair[f"--c1:{row[1]};--c2:{row[2]}"] = row[5]
        # Coming up's cards about a show the schedule does not carry (step 8) wear Extras' colours, or looks.json's light
        # pair, dressed the same way: those are the only other colours the homepage may write
        r = subprocess.run(["node", "-e", """
const L = require(process.argv[1] + '/src/build/looks.js'), X = require(process.argv[1] + '/src/pages/extras/shows.json'), J = require(process.argv[1] + '/src/render/looks.json');
const out = {};
for (const [k, v] of Object.entries(X)) if (k[0] !== '_') { const c = L.colours(k, v[1], v[2]); out['--c1:' + c[0] + ';--c2:' + c[1]] = c[2]; }
for (const [k, v] of Object.entries(J.shows)) if (v.light) { const c = L.colours(k); out['--c1:' + c[0] + ';--c2:' + c[1]] = c[2]; }
process.stdout.write(JSON.stringify(out));""", ROOT], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        for pair, neon in json.loads(r.stdout).items():
            by_pair.setdefault(pair, neon)
        # "Holiday weeks" on the radar wears the holiday page's own pair (D-42)
        by_pair[re.search(r'<body class="holiday[^>]*style="(--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6})"', read("src", "pages", "holiday.html")).group(1)] = ""
        for st in styles:
            m = re.fullmatch(r"(--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6})(?:;--n1:(#[0-9a-f]{6}))?", st)
            self.assertTrue(m, st)
            self.assertIn(m.group(1), by_pair, st)
            self.assertEqual(m.group(2) or "", by_pair[m.group(1)], st)
        data = json.loads(re.search(r'<script type="application/json" id="ct-data"[^>]*>(.*?)</script>', home, re.S).group(1))
        mine = data["D"]["SHOWS"]
        self.assertGreaterEqual(len(mine), 5)
        for name, row in mine.items():                             # the page carries the shows it draws, each one dressed
            self.assertEqual(row, Looks.node_rows()[name], f"{name}: the browser draws from the page's own copy, so it must be the dressed one")

    def test_a_shows_own_page_and_the_beta_page(self):
        for page, want in (("rhoslc.html", "--mesh1:#5ab0ff;--mesh2:#1f31a8;--c1:#5ab0ff;--c2:#1f31a8;--n1:#3da5ff"),
                           ("rhony.html", "--mesh1:#ff2d55;--mesh2:#a3001f;--c1:#ff2d55;--c2:#a3001f"),
                           (os.path.join("beta", "slc-receipts", "index.html"), "--mesh1:#5ab0ff;--mesh2:#1f31a8;--c1:#5ab0ff;--c2:#1f31a8;--n1:#3da5ff")):
            if os.path.exists(os.path.join(ROOT, page)):
                self.assertIn(f'style="{want}"', re.search(r"<body[^>]*>", read(page)).group(0), page)
        if os.path.exists(os.path.join(ROOT, "rhori.html")):
            self.assertIn("--c1:#8fa8ff;--c2:#2f3f9e", re.search(r"<body[^>]*>", read("rhori.html")).group(0))

    def test_the_extras_pages(self):
        bh = re.search(r"<body[^>]*>", read("extras", "watch", "rhobh", "index.html")).group(0)
        self.assertIn("--c1:#6fe6b8;--c2:#0e6b52;--n1:#3dffc0;--mesh1:#6fe6b8;--mesh2:#0e6b52", bh)
        watch = read("extras", "watch", "index.html")
        self.assertIn("@media (prefers-color-scheme:dark){.k-rhobh{--c1:#3dffc0}", watch)
        for key, neon in (("rhonj", "#ff9f43"), ("rhop", "#ff4bd2"), ("rhoslc", "#3da5ff")):
            self.assertIn(".k-%s{--c1:%s}" % (key, neon), watch)
        self.assertNotIn(".k-rhony{--c1:#ff2d55}}", watch, "a show with no neon colour gets no dark rule")
        trips = json.loads(re.search(r'<script type="application/json" id="shows">(.*?)</script>', read("extras", "trips", "index.html"), re.S).group(1))
        self.assertEqual(trips["RHOBH"], ["#6fe6b8", "#0e6b52", "#3dffc0"], "a third colour is the neon one; src/ui/trips.js hands it on as --n1")
        self.assertEqual(trips["RHONY"], ["#ff2d55", "#a3001f"])
        self.assertIn('(c[2] ? ";--n1:" + c[2] : "")', read("src", "ui", "trips.js"))


def _rows():
    if not hasattr(Looks, "_rows"):
        Looks._rows = node('const l=require("./src/build/looks.js"),D=require("./src/data/loader.js").data(".");console.log(JSON.stringify(l.shows(D.SHOWS)))')
    return Looks._rows


Looks.node_rows = staticmethod(_rows)

if __name__ == "__main__":
    unittest.main()
