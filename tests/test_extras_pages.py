"""The Extras pages v2 builds (PLAN section 8). Phase 4A: the hub, the Iconic page, the Christmas guide, the RHOBH
Season 1 episode guide and Trip Atlas. Phase 4B: the Watch guide and one guide per franchise, which is all of them.

Everything is held against one real v2 build of the Dec 8 fixture day at 3:00 PM ET (never today's data):

1. As built. The five pages are v2's, each under 12,000 bytes with a title of 62 characters or fewer, with the share
   tags every public page has; the day-one list of known failures is empty; the sitemap holds their addresses; the
   theme switch and light-dark() are gone; the episode guide holds every episode in its HTML.
2. The rules. N13 (the worker saves Extras when it is visited), N08 (Peacock buttons and folds), N20 (the franchise
   colours), N01, N02 and N06 are each made to fail on purpose, and the message is checked by pattern.
3. The builder. It stops on a franchise with no colours and on a build ID that is not one.
4. The browser. Trip Atlas is opened in headless Chrome: a stop that is not confirmed gets no pin until
   "+ Unverified", the three doubtful pins named in the plan are not drawn, and the pins, the list and the sheet work
   from the keyboard (the walk-through in docs/v2/BUILD-LOG.md, step by step). The episode guide opens the fold an
   address names. Umami is never loaded: a stand-in collects the calls, and every host name answers from this machine.
5. Phase 4B. The Watch guide holds its default plan in its HTML, drawn by the code the browser redraws it with; the
   planner's data file has a budget (4,000 bytes); v1's Extras sources are gone and each address they were served at
   answers with a 301; the timeline works from the keyboard (the walk-through in docs/v2/BUILD-LOG.md, key by key);
   a plan saved on the device and a plan in a link both open again; the planner reports no event.

That v2's pages say what main's say is parity's job (tests/parity/run.py: facts.EXTRAS and check_extras_views).
The browser tests need headless Chrome; without one they are skipped (the CI workflow has one).
"""
import contextlib
import datetime
import gzip
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))

import run as parity  # noqa: E402
from parity import draw  # noqa: E402
from src.build import extras  # noqa: E402
from src.checks import day_one, dom, output  # noqa: E402
from src.data import loader  # noqa: E402

DAY = os.path.join(ROOT, "tests", "fixtures", "day-dec08")
NOW = "2026-12-08T15:00:00-05:00"
HAVE_CHROME = draw.browser() is not None
HUB, ICONIC, XMAS, EPISODES, TRIPS = extras.PAGES[:5]
WATCH = extras.WATCH                                   # Phase 4B
REWATCH = [extras.REWATCH, extras.REWATCH_CAST, extras.REWATCH_PARTY, extras.REWATCH_TOUR]   # the Dallas rewatch companion (Dec 28, 2026)
GUIDES = [p for p in extras.PAGES[6:] if p not in (extras.SPOTS, extras.HOLIDAYS, extras.CONFESSIONAL) and p not in extras.HOLIDAY_PAGES and p not in REWATCH and p not in extras.WWHL_PAGES]   # one per franchise in data/extras/franchises.json
HOLS = ["extras/watch/christmas/index.html", extras.HOLIDAYS] + extras.HOLIDAY_PAGES   # the holiday guides (Dec 26, 2026): the menu's entry for them is Holiday episodes
NY = extras.FRANCHISE("rhony")
DOUBTFUL = ["rhoa-6-061", "rhony-4-027", "rhony-6-032"]   # PLAN Phase 4: the three doubtful pins (Dec 26 fact-check: RHONY S9's Tequila stop is confirmed, Morocco's town is still unnamed)
TITLES = {HUB: "Clubhouse Extras: Real Housewives Watch Guide, Trip Map & More",
          ICONIC: None, XMAS: None,
          EPISODES: "RHOBH Season 1 Episode Guide: Every Episode, Places, Fun Facts", TRIPS: None,
          WATCH: "Real Housewives Watch Order & Binge Planner: Where to Start"}
PROOF = []
S = {}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def setUpModule():
    """One v2 build of the fixture day, from this working tree, with the clock frozen."""
    S["tmp"] = tempfile.mkdtemp(prefix="ct-extras-")
    site = os.path.join(S["tmp"], "site")
    parity.clone("HEAD", site)
    parity.overlay_working_tree(site)
    parity.apply_fixture(DAY, site)
    parity.commit_copy(site)
    b = parity.run_build(site, NOW, "v2")
    if not b["ok"]:
        raise RuntimeError("the fixture day did not build:\n" + b["out"][-1500:])
    S["site"] = site


def tearDownModule():
    shutil.rmtree(S.get("tmp", ""), ignore_errors=True)
    if len(PROOF) < 10:
        return   # only write the table from a full run
    os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
    cell = lambda x: str(x).replace("|", "¦")
    with open(os.path.join(ROOT, ".parity", "proof-extras-pages.md"), "w", encoding="utf-8") as f:
        f.write("# The Extras pages v2 builds: each rule failing on purpose (Phases 4A and 4B)\n\n"
                "The Dec 8 fixture day at 3:00 PM ET. Made by tests/test_extras_pages.py.\n\n| Rule | What was broken on purpose | What the check said |\n|---|---|---|\n"
                + "\n".join(f"| {r} | {cell(w)} | `{cell(s)}` |" for r, w, s in PROOF) + "\n")


class Site(unittest.TestCase):
    @property
    def site(self):
        return S["site"]

    def page(self, name):
        return read(os.path.join(self.site, name))

    @contextlib.contextmanager
    def changed(self, name, change):
        """Change one file of the built site, then put it back."""
        full = os.path.join(self.site, name)
        before = read(full)
        after = change(before)
        self.assertNotEqual(before, after, f"the change did not alter {name}")
        write(full, after)
        try:
            yield
        finally:
            write(full, before)

    def swap(self, old, new, count=1):
        def change(s):
            self.assertGreaterEqual(s.count(old), 1, f"the file does not hold {old!r}")
            return s.replace(old, new, count)
        return change

    def says(self, rule, what, problems, want):
        hit = [m for m in problems if re.search(want, m)]
        self.assertTrue(hit, f"{rule} did not say it. It said: {problems}")
        self.assertTrue(all(m.startswith(rule + " ") for m in hit), hit)
        PROOF.append((rule, what, hit[0][:260]))


# ------------------------------------------------------------------------------------------------------ as built
class AsBuilt(Site):
    def test_the_five_pages_are_v2s(self):
        self.assertEqual(output.EXTRAS, extras.PAGES, "the checks and the builder name the same pages")
        self.assertEqual((len(extras.PAGES), len(GUIDES)), (52, 13))   # 20 WWHL guest pages since Dec 30, 2026. Before: 19, Bravo Spots since Dec 25, 2026, the 7 holiday guides since Dec 26, Confessional since Dec 27 and the 4 Dallas rewatch pages since Dec 28
        self.assertEqual(sorted(f for f in output.pages(self.site) if f.startswith("extras/")), sorted(extras.PAGES), "an Extras page that v2's builder does not make")
        self.assertEqual(output.EXTRAS_ONLY, ["assets/" + f for f in extras.ASSETS])
        mine = output.migrated(self.site)
        for f in extras.PAGES:
            self.assertIn(f, mine)
            self.assertTrue(os.path.isfile(os.path.join(self.site, f)), f)
            self.assertNotIn(f, dict(output.show_pages(self.site)), f"{f} is not a show's schedule")
            self.assertNotIn(f, output.UNLISTED, f"{f} is a public page")
            self.assertRegex(self.page(f), r'<html lang="en" data-build="[0-9a-f]{12}">')

    def test_every_rule_passes_to_begin_with(self):
        for rule in (output.share_tags, output.analytics, output.events, output.nosnippet, output.sw_handover, output.contrast,
                     output.json_ld, output.noindex, output.own_hosts_only, output.no_cookies, output.js_syntax):
            self.assertEqual(rule(self.site), [], rule.__name__)

    def test_the_day_one_list_is_empty_and_nothing_needs_it(self):
        """R-11: the list of failures known on day one was five rows, all for these pages. It is empty, and the size
        and title checks pass for every page in every folder without it."""
        self.assertEqual(day_one.KNOWN, [])
        self.assertEqual([m[-1] for m in output.sizes(self.site)], [])
        self.assertEqual([m[-1] for m in output.titles(self.site)], [])
        self.assertEqual(output.apply_day_one(output.sizes(self.site) + output.titles(self.site), live=True), [], "nothing left to clear before going live")

    def test_each_page_is_under_12000_bytes_with_a_title_of_62_characters_or_fewer(self):
        for f in extras.PAGES:
            raw = self.page(f).encode("utf-8")
            self.assertLessEqual(len(gzip.compress(raw, 9)), output.PAGE_BUDGET, f)
            title = html_lib.unescape(re.search(r"<title>(.*?)</title>", raw.decode()).group(1))
            self.assertLessEqual(len(title), output.TITLE_MAX, f"{f}: {title}")
            if TITLES.get(f):
                self.assertEqual(title, TITLES[f])
        self.assertRegex(html_lib.unescape(re.search(r"<title>(.*?)</title>", self.page(XMAS)).group(1)),
                         r"^Real Housewives Christmas Episodes: \d+ to Watch, Plus All \d+$")
        for f, cap in output.DATA_BUDGET.items():   # the data files load after first paint and have budgets of their own
            self.assertLessEqual(len(gzip.compress(self.page(f).encode("utf-8"), 9)), cap, f)
        self.assertEqual(output.DATA_BUDGET["extras/data/watch.json"], 4_000, "Brent, Dec 11 (D-28)")

    def test_the_sitemap_holds_their_addresses(self):
        sm = self.page("sitemap.xml")
        for u in ["/" + f[:-len("index.html")] for f in extras.PAGES]:
            self.assertIn(f"<loc>https://clubhousetonight.com{u}</loc>", sm)

    def test_they_sit_on_the_shared_system(self):
        """The shared bar with Tonight and Extras, the shared footer, the shared stylesheet and script; the Extras
        stylesheet on top; no theme switch (D-11); no light-dark(); nothing of v1's Extras look."""
        css = read(os.path.join(self.site, "assets", "extras.css"))
        self.assertNotIn("light-dark(", css)
        self.assertNotIn("prefers-color-scheme:light", css.replace(" ", ""), "the light theme is the default; only dark is a media query")
        for f in extras.PAGES:
            page = self.page(f)
            root = dom.parse(page)
            build = re.search(r'data-build="([0-9a-f]{12})"', page).group(1)
            for need in (f'href="/assets/site.css?v={build}"', f'href="/assets/extras.css?v={build}"', f'src="/assets/site.js?v={build}"'):
                self.assertIn(need, page, f)
            for gone in ("themebtn", "/extras/ui/", "light-dark(", 'class="xnav"', 'class="xfoot"', "v1 prototype"):
                self.assertNotIn(gone, page, f"{f} still carries v1's {gone}")
            # Afterglow step 4, in the one menu since D-44 (tests/test_tabs.py holds the rest): the menu marks Extras, and the page itself
            menu = [n for n in root.walk(False) if n.get("id") == "nav"][0]
            areas = [(a.text, a.get("aria-current")) for a in menu.walk(False) if a.tag == "a"]
            self.assertEqual(len(areas), 20, f)   # 19, and Bravo Spots since Dec 25, 2026
            self.assertIn(dict(areas).get("All Extras"), ("true", "page"), f"{f}: the menu does not mark Extras")
            self.assertEqual([x for x in areas if x[1] and not x[0] == "All Extras" and not x[1] == "page"], [], f"{f}: the menu marks something else")
            marked = [a.get("href") for a in menu.walk(False) if a.tag == "a" and a.get("aria-current") == "page"]
            here = "/extras/watch/" if f in GUIDES or f in REWATCH else "/extras/watch/holidays/" if f in HOLS else "/" + f[:-len("index.html")]   # a franchise guide is part of the Watch guide, the menu's entry for it
            if f == extras.CONFESSIONAL or f in extras.WWHL_PAGES:   # Dec 27 and 30, 2026: no menu line of its own, so only the Extras side is marked
                self.assertEqual((marked, dict(areas).get("All Extras")), ([], "true"), f)
                continue
            self.assertIn(here, marked, f"{f}: the menu does not mark the page it is on")
            self.assertEqual(len([n for n in root.walk(False) if n.tag == "footer"]), 1, f)
            self.assertEqual(len([n for n in root.walk(False) if n.tag == "h1"]), 1, f)
        self.assertIn(f'src="/assets/trips.js?v={build}" defer', self.page(TRIPS))
        self.assertIn(f'src="/assets/watch.js?v={build}" defer', self.page(WATCH))
        self.assertIn(f'src="/assets/episodes.js?v={build}" defer', self.page(EPISODES))   # Dec 16, 2026: out of the page for the 12,000-byte budget
        for f in extras.PAGES:
            if f != TRIPS:
                self.assertNotIn("/assets/trips.js", self.page(f), f"{f} has no map and must not load its script")
            if f != WATCH:
                self.assertNotIn("/assets/watch.js", self.page(f), f"{f} has no planner and must not load its script")
            if f != EPISODES:
                self.assertNotIn("/assets/episodes.js", self.page(f), f"{f} is not the episode guide and must not load its script")

    def test_no_name_or_tool_credit_in_the_footer(self):
        for f in extras.PAGES:
            foot = re.search(r"<footer\b.*?</footer>", self.page(f), re.S).group(0)
            for word in ("Brent", "vibe", "Claude", "AI-"):
                self.assertNotIn(word, foot, f)
            self.assertIn("ffiliated with Bravo", foot, f)

    def test_v1s_sources_are_gone_and_make_py_is_still_the_entry_point(self):
        for f in ("hub", "iconic", "christmas", "cards", "trips", "watch", "_franchise"):   # the last two went in Phase 4B
            self.assertFalse(os.path.exists(os.path.join(self.site, "extras", "src", f + ".html")), f)
        for f in ("extras.css", "extras.js", "plan.js", "watch.js"):   # Phase 4B: v1's Extras stylesheet and scripts
            self.assertFalse(os.path.exists(os.path.join(self.site, "extras", "ui", f)), f)
        env = {**os.environ, "EXTRAS_TODAY": "2026-12-08"}
        env.pop("CT_BUILD", None)
        r = subprocess.run([sys.executable, "extras/make.py", "--check"], cwd=self.site, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)   # on its own it takes the build ID from version.txt
        self.assertIn("up to date", r.stdout)

    def test_make_py_alone_needs_a_build_id(self):
        with self.changed("version.txt", lambda s: "not-a-build"):
            env = {**os.environ, "EXTRAS_TODAY": "2026-12-08"}
            env.pop("CT_BUILD", None)
            r = subprocess.run([sys.executable, "extras/make.py", "--check"], cwd=self.site, env=env, capture_output=True, text=True, timeout=120)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("version.txt holds no build ID", r.stdout + r.stderr)

    def test_the_franchise_colours_are_the_schedules_where_the_schedule_has_the_show(self):
        """One look per job: a show wears the same two colours on a schedule page and on an Extras page."""
        mine = {k: v for k, v in json.loads(read(os.path.join(ROOT, extras_shows()))).items() if not k.startswith("_")}
        by_code = {}
        for row in loader.data(self.site)["SHOWS"].values():
            by_code.setdefault(row[0], set()).add((row[1], row[2]))
        shared = [k for k, v in mine.items() if v[0] in by_code]
        self.assertGreaterEqual(len(shared), 3, "the fixture day's schedule carries several Real Housewives shows")
        for k in shared:
            self.assertIn((mine[k][1], mine[k][2]), by_code[mine[k][0]], f"{k}: Extras draws {mine[k][0]} in other colours than the schedule")
        self.assertEqual(len({v[0] for v in mine.values()}), len(mine), "each franchise has its own tile code")

    def test_the_episode_guide_holds_every_episode_in_its_html(self):
        """PLAN Phase 4: the cards are rendered at build, not only by JavaScript."""
        data = json.loads(read(os.path.join(ROOT, "src", "pages", "extras", "rhobh-s01.json")))
        root = dom.parse(self.page(EPISODES))
        folds = [n for n in root.walk(False) if n.tag == "details" and re.fullmatch(r"e\d+", n.get("id") or "")]
        self.assertEqual([n.get("id") for n in folds], ["e%d" % e["e"] for e in data["episodes"]])
        self.assertEqual(len(folds), 17)
        for n, e in zip(folds, data["episodes"]):
            text = n.text
            for need in [e["title"], e["logline"], e["drama"]] + [x["text"] for x in e["facts"]] + [x["name"] for x in e["locations"]] + e["cast"]:
                self.assertIn(" ".join(need.split()), text, f"episode {e['e']}")
            self.assertEqual(n.get("data-track"), "section_open")
        bars = [b for b in root.walk(False) if b.tag == "span" and b.get("role") == "img" and re.fullmatch(r"Episode \d+: [\d.]+ million viewers", b.get("aria-label") or "")]
        self.assertEqual(len(bars), 17, "the chart: one bar an episode, each with its number in words")
        self.assertEqual([a for a in root.walk(False) if a.tag == "a" and re.fullmatch(r"#e\d+", a.get("href") or "")], [],
                         "a bar is not a link: 17 on a phone are too narrow to tap (Lighthouse's target-size audit)")
        heads = [n.tag for n in root.walk(False) if n.tag in ("h1", "h2", "h3", "h4", "h5")]
        self.assertEqual(heads[0], "h1")
        self.assertFalse([b for a, b in zip(heads, heads[1:]) if int(b[1]) > int(a[1]) + 1], "no heading level is skipped")
        self.assertNotIn('id="data"', self.page(EPISODES), "the data is not shipped to the browser a second time")
        scripts = [s for s in re.findall(r"<script\b[^>]*>(.*?)</script>", self.page(EPISODES), re.S) if s.strip() and "@context" not in s]
        self.assertLess(sum(len(s) for s in scripts), 900, "the page's own script only opens the fold an address names")

    def test_no_page_skips_a_heading_level_and_a_peacock_button_s_name_starts_with_its_words(self):
        """Two things Lighthouse found on Dec 11, held here so they stay fixed: a heading two levels below the one
        before it, and a button whose spoken name did not hold the words printed on it (WCAG 2.5.3)."""
        for name in output.EXTRAS:
            root = dom.parse(self.page(name))
            heads = [n.tag for n in root.walk(False) if n.tag in ("h1", "h2", "h3", "h4", "h5")]
            self.assertEqual(heads.count("h1"), 1, name)
            self.assertFalse([(a, b) for a, b in zip(["h0"] + heads, heads) if int(b[1]) > int(a[1]) + 1], f"{name}: a heading level is skipped")
            for a in root.walk(False):
                if a.tag == "a" and "pk" in (a.get("class") or "").split() and a.get("aria-label"):
                    words = re.sub(r"[^a-z ]", "", a.text.lower()).strip()
                    self.assertIn(words, a.get("aria-label").lower(), f"{name}: the button says '{words}' but is named '{a.get('aria-label')}'")
        self.assertNotIn('role="tooltip"', self.page(TRIPS), "the pointer label repeats what each pin and row already says; an empty tooltip has no name")

    def test_the_christmas_page_is_main_s_content_on_the_shared_look(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
        import bundle
        import datetime
        x = bundle.christmas(bundle.load_all(), datetime.date(2026, 12, 8))
        page, root = self.page(XMAS), dom.parse(self.page(XMAS))
        self.assertIn('<body class="holiday"', page.replace("  ", " "))
        picks = [n for n in root.walk(False) if n.tag == "article" and "pick" in n.classes]
        self.assertEqual(len(picks), len(x["picks"]))
        buttons = [a for a in root.walk(False) if a.tag == "a" and "pk" in a.classes]
        self.assertEqual(len(buttons), len([p for p in x["picks"] if p.get("watch")]), "a Peacock button only where main's rule allows one that day")
        for a in buttons:
            self.assertEqual(a.get("data-track"), "peacock")
            self.assertIn("peacocktv.com", a.get("href"))
            self.assertTrue(a.get("aria-label"), "a list of buttons that all say Watch on Peacock: each says which episode")
        self.assertEqual(len([n for n in root.walk(False) if n.tag == "li" and n.inside("ol") is not None and "rank" in n.inside("ol").classes]), x["count"])
        ld = [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
        self.assertTrue([b for b in ld if b.get("@type") == "FAQPage"], "the Quick answers keep their FAQPage block")

    def test_trip_atlas_ships_a_shell_and_its_script_moved_out(self):
        page = self.page(TRIPS)
        inline = [s for s in re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>", page, re.S) if s.strip()]
        self.assertEqual(len(inline), 1, "one inline block: the franchise colours, as JSON")
        colours = json.loads(inline[0])
        self.assertEqual(sorted(colours), sorted(["RHOBH", "RHONY", "RHOA", "RHOSLC", "RHOP", "RHOC", "RHOM", "RHONJ", "RHOD", "RHODubai", "RHUGT"]))
        self.assertLess(len(gzip.compress(page.encode(), 9)), 4500, "it was 12,633 bytes with its script inside")
        data = json.loads(self.page("extras/data/trips.json"))
        sure = [t for t in data["trips"] if t["status"] == "confirmed"]
        shown = sum(1 for t in sure for s in t["stops"] if s["status"] == "confirmed")
        hidden = sum(1 for t in sure for s in t["stops"] if s["status"] != "confirmed")
        self.assertIn(f'id="nS">{shown}<', page, "the tile is right before the script runs")
        self.assertIn(f'id="nH">{hidden} unverified pins hidden<', page)
        self.assertIn(f'id="nT">{len(sure)}<', page)

    def test_the_three_doubtful_pins_are_marked_unverified_in_the_data(self):
        """PLAN Phase 4 and R-12, with the status fields trips.json already had: no new field."""
        data = json.loads(self.page("extras/data/trips.json"))
        by = {t["id"]: t for t in data["trips"]}
        for tid in DOUBTFUL:
            self.assertEqual(by[tid]["status"], "confirmed", f"{tid}: the trip happened; only where its pin sits is in doubt")
            self.assertEqual([s["status"] for s in by[tid]["stops"]], ["unconfirmed"], tid)
        self.assertEqual(by["rhonj-9-119"]["status"], "title-only", "a doubtful trip is hidden by default as a whole")
        self.assertEqual(set(by[DOUBTFUL[0]]["stops"][0]), {"name", "type", "lat", "lng", "precision", "status"} & set(by[DOUBTFUL[0]]["stops"][0]))


def extras_shows():
    return output.EXTRAS_SHOWS


def said_date(iso):
    """A season's premiere as the timeline names it to a reader (A11Y-20, Dec 23 audit): "Mar 4, 2008", never "2008-03-04"."""
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%b')} {d.day}, {d.year}"


# ------------------------------------------------------------------------- the Watch guide as built (Phase 4B)
def watch_data():
    """The planner's data, in the order the guide lists the franchises: the order to watch them in (plan.py's, which main owns)."""
    sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
    import plan
    by = {f["k"]: f for f in json.loads(read(os.path.join(S["site"], "extras", "data", "watch.json")))}
    assert sorted(by) == sorted(plan.ORDER), "a franchise the watch order does not place"
    return [by[k] for k in plan.ORDER]


class WatchGuideAsBuilt(Site):
    @classmethod
    def setUpClass(cls):
        cls.data = watch_data()
        cls.keys = [f["k"] for f in cls.data]

    def drawn(self):
        """The default plan as the browser's own render code draws it (src/render/plan.js and watch.js, in Node)."""
        code = ('const P=require(process.argv[1]),W=require(process.argv[2]);const D=JSON.parse(require("fs").readFileSync(0,"utf8"));'
                'const S={f:"all",rec:true,pace:2,nights:5,st:true},p=P.plan(D,S),o={pace:2,nights:5,st:true};'
                'process.stdout.write(JSON.stringify({ticket:W.ticket(D,S,p,"@@FINISH@@"),itin:W.itinerary(D,p),bars:W.bars(D,S),sub:W.barsSub(S),note:W.note(S),'
                'facts:W.facts(D,S,P.plan(D,Object.assign({},o,{f:"all",rec:false})),P.plan(D,Object.assign({},o,{f:"all",rec:true})))}))')
        r = subprocess.run(["node", "-e", code, os.path.join(ROOT, "src", "render", "plan.js"), os.path.join(ROOT, "src", "render", "watch.js")],
                           input=json.dumps(self.data), capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_built_plan_is_drawn_by_the_code_the_browser_redraws_it_with(self):
        """One renderer (PLAN 2.3): what the page holds before its script runs is what the script would draw first."""
        page, d = self.page(WATCH), self.drawn()
        before, after = d["ticket"].split("@@FINISH@@")
        self.assertIn(before, page)
        self.assertIn(after, page)
        for part in ("itin", "bars", "facts"):
            self.assertIn(d[part], page, part)
        self.assertIn(f'<p class="sub" id="lb-sub">{d["sub"]}</p>', page)
        self.assertIn(f'id="itin-note">{d["note"]}</p>', page)

    def test_with_javascript_off_the_plan_reads_in_nights_and_the_controls_are_hidden(self):
        page = self.page(WATCH)
        self.assertIn("<noscript><style>.ctl{display:none}</style></noscript>", page, "controls that cannot work are not shown")
        root = dom.parse(page)
        ticket = next(n for n in root.walk(False) if n.get("id") == "ticket")
        self.assertRegex(ticket.text, r"You’d finish\s*in \d+(\.\d)? (years|months|weeks|days)")
        times = [n for n in root.walk(False) if n.tag == "time" and n.get("data-d0") is not None]
        self.assertGreater(len(times), 100)
        for t in times:
            self.assertRegex(t.text, r"^Nights? [\d,]+(–[\d,]+)?$", "a date written at build time would be wrong the next morning")
        self.assertNotRegex(ticket.text, r"\b20\d\d\b")
        self.assertEqual(len([n for n in root.walk(False) if n.tag == "details" and "it" in n.classes]), len(self.keys), "one fold a franchise")

    def test_the_timeline_holds_every_season_and_a_row_for_every_franchise(self):
        root = dom.parse(self.page(WATCH))
        tl = next(n for n in root.walk(False) if n.get("id") == "tl")
        rows = [n for n in tl.walk(False) if "tr" in n.classes]
        self.assertEqual([r.get("data-k") for r in rows], self.keys)
        for r, f in zip(rows, self.data):
            lab = [n for n in r.walk(False) if n.tag == "button" and "tl-lab" in n.classes]
            self.assertEqual(len(lab), 1)
            self.assertEqual((lab[0].text, lab[0].get("aria-label")), (f["a"], f"{f['a']}: plan {f['n']}"), "the row's button says what it does")
            bars = [n for n in r.walk(False) if n.tag == "i" and "b" in n.classes]
            self.assertEqual(len(bars), len(f["s"]), f["k"])
            for b, s in zip(bars, f["s"]):
                self.assertEqual(b.get("title"), f"{f['a']} S{s[0]}: {s[1]} episodes, premiered {said_date(s[2])}")
            self.assertEqual(len([b for b in bars if "st" in b.classes]), 1, f"{f['k']}: one season is the place to start")
            self.assertIn(f".k-{f['k']}{{--c1:", self.page(WATCH), "the row's colour")
        self.assertTrue(next(n for n in tl.walk(False) if "now" in n.classes).hidden, "today's line waits for the script: the build does not know today")

    def test_the_season_table_has_every_number_the_timeline_draws(self):
        """The timeline is a picture; the table under it says the same in words, with or without a script."""
        root = dom.parse(self.page(WATCH))
        fold = next(n for n in root.walk(False) if n.get("id") == "seasons")
        self.assertEqual((fold.tag, fold.get("data-track")), ("details", "section_open"))
        rows = [[c.text for c in tr.walk(False) if c.tag == "td"] for tr in fold.walk(False) if tr.tag == "tr"]
        rows = [r for r in rows if r]
        want = [[f["a"], str(s[0]) + ("*" if s[5] else ""), str(s[1]), s[2]] for f in self.data for s in f["s"]]   # * marks a season still airing, and the note under the table says so
        self.assertEqual([r[:4] for r in rows], want)
        self.assertEqual([n.get("scope") for n in fold.walk(False) if n.tag == "th"], ["col"] * 5)
        self.assertIn("* Still airing", fold.text)

    def test_every_franchise_guide_links_to_its_plan_its_seasons_and_real_trips(self):
        trips = {t["id"] for t in json.loads(self.page("extras/data/trips.json"))["trips"]}
        titles = set()
        for f in self.data:
            page = self.page(extras.FRANCHISE(f["k"]))
            root = dom.parse(page)
            titles.add(re.search(r"<title>(.*?)</title>", page).group(1))
            hrefs = [a.get("href") for a in root.walk(False) if a.tag == "a" and a.get("href")]
            self.assertIn(f"/extras/watch/?f={f['k']}&start=rec#plan", hrefs, "Plan it opens the planner on this franchise")
            alt = (f.get("alt") or {}).get("season")   # the planner starts at the recommended season or at Season 1, nowhere else
            self.assertEqual(f"/extras/watch/?f={f['k']}&start=s1#plan" in hrefs, alt == 1, f"{f['k']}: the other way in (season {alt}) offers a plan the planner cannot make")
            self.assertEqual(sum(h.endswith("#plan") for h in hrefs), 2 if alt == 1 else 1, f["k"])
            ids = {n.get("id") for n in root.walk(False) if n.get("id")}
            self.assertTrue({f"season-{s[0]}" for s in f["s"]} <= ids, f"{f['k']}: every season's row can be linked to")
            for h in hrefs:
                if h.startswith("/extras/trips/#"):
                    self.assertIn(h.split("#")[1], trips, f"{f['k']}: a trip link Trip Atlas cannot open")
                m = re.match(r"^/extras/watch/(\w+)/#(season-\d+)$", h)
                if m and m.group(1) == f["k"]:
                    self.assertIn(m.group(2), ids)
            self.assertIn(f'<body class="lit" style="--c1:', page, "the page is lit by the franchise's own colours")
            ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S).group(1))
            self.assertEqual((ld["@type"], ld["numberOfSeasons"], ld["numberOfEpisodes"]), ("TVSeries", len(f["s"]), sum(s[1] for s in f["s"])))
        self.assertEqual(len(titles), len(self.data), "every guide has a title of its own")

    def test_the_planner_reports_no_event_and_adds_no_name(self):
        """N08 allows 19 names and none fits a planner control (Brent has not been asked for a new one)."""
        page = self.page(WATCH)
        self.assertEqual(sorted(set(re.findall(r'data-track="([^"]+)"', page.split("<footer")[0].split("</header>", 1)[1]))), ["section_open"],
                         "the one thing on the page that reports anything is the season table's fold")
        for name in ("render/plan.js", "render/watch.js", "ui/watch.js"):
            self.assertNotRegex(read(os.path.join(ROOT, "src", name)), r"umami|\.track\(|data-track", name)

    def test_the_old_addresses_answer_with_a_301_to_the_file_that_took_over(self):
        """D-28: extras/ui/ is deleted and N12 is not loosened; each of its four addresses is sent on."""
        from src.checks import netlify_rules as nr
        cfg = nr.load(self.site)
        want = {"/extras/ui/extras.css": "/assets/extras.css", "/extras/ui/extras.js": "/assets/site.js",
                "/extras/ui/plan.js": "/assets/watch.js", "/extras/ui/watch.js": "/assets/watch.js"}
        listed = read(os.path.join(ROOT, "src", "checks", "v1_addresses.txt")).split()
        for old, new in want.items():
            self.assertIn(old, listed, "the list of v1's addresses never loses a line")
            self.assertEqual(nr.moved(cfg, old), new)
            self.assertTrue(os.path.isfile(os.path.join(self.site, new.lstrip("/"))), new)
        self.assertTrue(nr.blocked(cfg, "/extras/src/watch.html"), "the folder stays private if a merge ever brings it back")
        self.assertEqual(output.v1_addresses_kept(self.site), [])


# ------------------------------------------------------------------------- the site audit of Dec 23, 2026, as built
CHART_CARDS = ["Trips by year", "Home or away", "How sure are we", "Trips by franchise", "Favorite countries abroad"]
EMOJI = re.compile("[\U0001F000-\U0001FAFF\uFE0F]")   # pictographs and the emoji form of a symbol; a typed ★ or ↗ is a character, allowed


def trip_names():
    """Trip Atlas's own list of franchises, in its order (NAME in src/ui/trips.js, main's words)."""
    m = re.search(r"var NAME = (\{[^{}]*\});", read(os.path.join(ROOT, "src", "ui", "trips.js")))
    return json.loads(re.sub(r"([A-Za-z]+):", r'"\1":', m.group(1)))


class AuditFixesAsBuilt(Site):
    """What the Dec 23 audit found on the Extras pages, held in what the build writes."""

    def test_no_heading_ships_empty_and_each_chart_card_is_named(self):
        """SEO-18: Trip Atlas shipped five empty <h3>s that its script filled. A chart card's heading is now its name, and
        the line the script writes about it is a paragraph."""
        for name in output.EXTRAS:
            root = dom.parse(self.page(name))
            empty = [n.get("id") or n.tag for n in root.walk(False) if n.tag in ("h1", "h2", "h3", "h4", "h5", "h6") and not n.text]
            self.assertEqual(empty, [], f"{name}: a heading with no words")
        root = dom.parse(self.page(TRIPS))
        cards = [n for n in root.walk(False) if "bars" in n.classes and "card" in n.classes]
        self.assertEqual([[h.text for h in c.walk(False) if h.tag == "h3"] for c in cards], [[x] for x in CHART_CARDS])
        self.assertEqual([[(n.tag, n.get("id")) for n in c.walk(False) if "hl" in n.classes] for c in cards],
                         [[("p", i)] for i in ("yrHead", "dHead", "mHead", "fHead", "cHead")], "the script's line about each chart")

    def test_section_headings_end_without_a_full_stop(self):
        """DES-11 and DESIGN.md 2 and 7. The franchise guides' and the Watch guide's h1s keep theirs: a headline's voice
        is Brent's call, and an Extras h1 is not changed before Dec 27 (a search test runs until then)."""
        for name in output.EXTRAS:
            root = dom.parse(self.page(name))
            stops = [n.text for n in root.walk(False) if n.tag in ("h2", "h3", "h4") and n.text.endswith(".")]
            self.assertEqual(stops, [], name)

    def test_trip_atlas_draws_its_chips_and_legend_before_its_script(self):
        """PERF-07: the chips and the legend arrived with the data and pushed the map down (CLS 0.027 at 1920 px). They
        are in the built page now, for the view the page opens in: every show, confirmed trips only."""
        names, root = trip_names(), dom.parse(self.page(TRIPS))
        chips = [n for n in root.walk(False) if n.tag == "button" and n.inside("#chips") is not None]
        self.assertEqual([(c.get("data-k"), c.text, c.get("aria-pressed")) for c in chips],
                         [("*", "All shows", "true")] + [(k, v, "false") for k, v in names.items()])
        sure = {t["franchise"] for t in json.loads(self.page("extras/data/trips.json"))["trips"] if t["status"] == "confirmed"}
        legend = next(n for n in root.walk(False) if n.get("id") == "legend")
        self.assertEqual([sp.text for sp in legend.children("span")],
                         ["Each pin wears its show's colour:"] + [v for k, v in names.items() if k in sure] + ["Town or region", "Named venue"])

    def test_a_franchise_guide_links_to_its_show_s_schedule_and_the_crumb_to_a_guide(self):
        """SEO-08: a guide and the show's own schedule page were two pages about one show that never linked. A guide links
        to its show's page when the site has one (showpages.json), and the episode guide's crumb names the RHOBH guide,
        not a planner address with a query."""
        pages = json.loads(self.page("showpages.json"))
        linked = []
        for key in extras.franchise_keys():
            root = dom.parse(self.page(extras.FRANCHISE(key)))
            hrefs = [a.get("href") for a in root.walk(False) if a.tag == "a"]
            self.assertEqual(f"/{key}" in hrefs, key in pages, key)
            if key in pages:
                a = next(a for a in root.walk(False) if a.tag == "a" and a.get("href") == f"/{key}")
                self.assertEqual(("txt" in a.classes, a.text.endswith(" schedule: next episode and Peacock")), (True, True), key)
                linked.append(key)
        self.assertTrue(linked, "the fixture day has show pages for some franchises, so a link is proved")
        root = dom.parse(self.page(EPISODES))
        crumb = next(n for n in root.walk(False) if "crumb" in n.classes)
        self.assertEqual([a.get("href") for a in crumb.walk(False) if a.tag == "a"], ["/extras/", "/extras/watch/rhobh/"])
        self.assertIn('href="/extras/watch/?f=rhobh"', self.page(EPISODES), "Plan an RHOBH binge keeps its planner link")

    def test_a_christmas_pick_says_which_episode_a_peacock_tap_was_for(self):
        """AN-06: the site's script reads data-facts and data-fact="show" as the homepage's rows carry them."""
        root = dom.parse(self.page(XMAS))
        for art in [n for n in root.walk(False) if n.tag == "article" and "pick" in n.classes]:
            self.assertEqual(art.get("data-facts"), "pick")
            said = [n.text for n in art.walk(False) if n.get("data-fact") == "show"]
            self.assertEqual(len(said), 1)
            self.assertRegex(said[0], r"^[A-Z][\w .']+ · Season \d+, Episode \d+$")
            self.assertLessEqual(len(said[0]), 60, "the site's script keeps 60 characters")

    def test_an_episode_fold_names_its_episode_for_a_peacock_tap(self):
        """AN-06, the RHOBH Season 1 guide: each fold is a record whose title the site's script reads."""
        folds = [n for n in dom.parse(self.page(EPISODES)).walk(False) if n.tag == "details" and "epc" in n.classes]
        self.assertEqual(len(folds), 17)
        for f in folds:
            self.assertEqual(f.get("data-facts"), "episode", f.get("id"))
            said = [n.text for n in f.walk(False) if n.get("data-fact") in ("show", "title")]
            self.assertEqual(len(said), 1, f.get("id"))
            self.assertTrue(said[0] and len(said[0]) <= 60, said)

    def test_extras_draws_no_emoji(self):
        """DES-07 and D-44: Trip Atlas's script drew a globe, a pin and a suitcase emoji on its fact cards."""
        for name in output.EXTRAS:
            self.assertEqual(EMOJI.findall(self.page(name).split("<footer")[0]), [], name)
        for name in ("trips.js", "watch.js", "extras.css"):
            self.assertEqual(EMOJI.findall(self.page("assets/" + name)), [], name)

    def test_a_jump_counts_the_bar_once(self):
        """PERF-12: html's scroll-padding-top keeps a jump clear of the bar; the episode cards and the season rows added a
        scroll-margin of the same size, so a link to #e6 landed 79 px under the bar, not 12."""
        self.assertIn("scroll-padding-top:calc(var(--barH,96px) + 12px)", self.page("assets/site.css"))
        self.assertNotIn("scroll-margin", self.page("assets/extras.css"))

    def test_the_iconic_chip_and_the_search_hint_pass_contrast_in_both_themes(self):
        """A11Y-06: the ★ Iconic words were 4.2 to 4.3 to 1 on their tint where the itinerary's row (--track) lies under
        it, in light mode (measured), and 4.1 to 1 in dark mode over the strongest glow (worked out). A11Y-05: the
        search field's hint was the browser's own grey, 3.2 to 1 on the dark field. Worked out as DESIGN.md asks and
        the build's table (N20) does: over the plain page and every glow at full strength."""
        light, dark, hol_l, hol_d = output.tokens(self.site)
        shows, neon = output.dressed(self.site)
        css = re.sub(r"/\*.*?\*/", "", self.page("assets/extras.css"), flags=re.S)
        own = lambda body: dict(re.findall(r"--([\w-]+):([^;}]+)", body))
        mine = {"light": own(re.search(r":root\{([^}]*)\}", css).group(1)), "dark": own(re.search(r"@media \(prefers-color-scheme:dark\)\{:root\{([^}]*)\}", css).group(1))}
        O, R = output._over, output._rgba
        for theme, t, sh in (("light", light, shows), ("dark", dark, neon)):
            T = output._Theme(t, sh, {**t, **hol_l, **(hol_d if theme == "dark" else {})})
            star = mine[theme]["star"].strip()
            star = t["accent"] if star == "var(--accent)" else star
            tint = R(t["accent"])[:3] + [.08]
            row = lambda b: O(tint, O(R(t["track"]), T.on_card(b)))           # the itinerary: chip, on a row, on a card
            self.assertGreaterEqual(T.low(star, row), output.AA_TEXT, f"★ Iconic on an itinerary row, {theme}")
            self.assertGreaterEqual(T.low(star, T.tint(t["accent"], .08)), output.AA_TEXT, f"★ Iconic on a card, {theme}")
            self.assertGreaterEqual(T.low(star, T.page), output.AA_TEXT, f"the timeline key's star on the page, {theme}")
            field = lambda b: O(R(t["card2"]), T.on_card(b))                 # the search field: --card2 on the filters card
            self.assertGreaterEqual(T.low(t["mute"], field), output.AA_TEXT, f"the search field's hint, {theme}")
            self.assertLess(T.low(t["accent"], row), output.AA_TEXT, f"the brand pink itself fails there: this is what --star fixes, {theme}")
            if theme == "dark":
                self.assertLess(T.low("#757575", field), output.AA_TEXT, "the browser's own grey fails on the dark field")
        self.assertIn(".filters .inp::placeholder{color:var(--mute);opacity:1}", css)
        self.assertRegex(css, r"\.star\{[^}]*color:var\(--star\)")
        self.assertIn(".holiday{--star:var(--accent)}", css, "the Christmas page's chip stays its own red")


# ------------------------------------------------------------------------------------------- each rule can fail
class EachRuleCanFail(Site):
    def build_id(self):
        return self.page("version.txt").strip()

    def test_n13_an_extras_page_the_worker_does_not_save_when_visited(self):
        with self.changed("sw.js", self.swap('"/extras/trips/"', '"/extras/nope/"')):
            got = output.sw_handover(self.site)
        self.says("N13", "the worker's saved-when-visited list loses /extras/trips/", got, r"extras/trips/index\.html is an Extras page v2 builds, but the worker does not save it")
        self.says("N13", "the worker's saved-when-visited list names a page v2 does not build", got, r"saves /extras/nope/ when it is visited, but it is not an Extras page v2 builds")

    def test_n13_an_extras_file_the_worker_does_not_know(self):
        b = self.build_id()
        with self.changed("sw.js", self.swap(f'"/assets/trips.js?v={b}"', f'"/assets/site.js?v={b}"')):
            got = output.sw_handover(self.site)
        self.says("N13", "Trip Atlas's script is not on the worker's saved-when-asked list", got, r"extras/trips/index\.html loads /assets/trips\.js\?v=[0-9a-f]{12}, which the worker does not save")
        self.says("N13", "a shared file is put on the saved-when-asked list", got, r"/assets/site\.js\?v=[0-9a-f]{12} is on the worker's saved-when-asked list, but it is not one of the files only Extras pages load")

    def test_n13_a_schedule_page_that_loads_an_extras_file(self):
        b = self.build_id()
        with self.changed("wwhl.html", self.swap("</head>", f'<link rel="stylesheet" href="/assets/extras.css?v={b}"></head>')):
            got = output.sw_handover(self.site)
        self.says("N13", "/wwhl loads the Extras stylesheet, which is not saved at install", got, r"wwhl\.html loads /assets/extras\.css\?v=[0-9a-f]{12}, an Extras file the worker only saves once someone asks for it")

    def test_n13_the_extras_files_are_not_saved_at_install(self):
        built = self.page("sw.js")
        shared = json.loads(re.search(r"const SHARED=(\[.*?\]);", built).group(1))
        self.assertEqual([u for u in shared if "extras" in u or "trips" in u], [], "nobody downloads Trip Atlas to read tonight's schedule")
        self.assertEqual(len(shared), 6)   # site.css, site.js, show.js, the homepage's own home.css and home.js (Afterglow step 4), and the show pages' showpage.css (step 6)

    def test_n08_a_peacock_button_that_reports_nothing(self):
        with self.changed(XMAS, self.swap(' data-track="peacock"', "")):
            got = output.events(self.site)
        self.says("N08", "a Watch on Peacock button on the Christmas page loses data-track", got, r"extras/watch/christmas/index\.html: the Peacock button to https://www\.peacocktv\.com/\S+ does not report the event peacock")

    def test_n08_a_plain_link_to_peacock(self):
        with self.changed(XMAS, self.swap(' data-track="source"', "")):
            got = output.events(self.site)
        if not got:   # the first source link on the page was not a Peacock one: take the tag off every source link
            with self.changed(XMAS, lambda s: s.replace(' data-track="source"', "")):
                got = output.events(self.site)
        self.says("N08", "a source link to Peacock on the Christmas page loses data-track", got, r"goes to Peacock but reports neither peacock \(a button\) nor source")

    def test_n08_a_fold_that_cannot_say_which_one_it_is(self):
        with self.changed(EPISODES, self.swap('id="e9" data-track="section_open"', 'data-track="section_open"')):
            got = output.events(self.site)
        self.says("N08", "an episode's fold loses its id", got, r"extras/episodes/rhobh/season-1/index\.html: a section that reports section_open has no id")

    def test_n08_an_event_name_nobody_reads(self):
        with self.changed(HUB, self.swap("<main", '<main data-track="extras_open"')):
            got = output.events(self.site)
        self.says("N08", "the hub names an event that is not one of the 19", got, r'extras/index\.html: data-track="extras_open" is not one of the site\'s 19 event names')

    def test_n20_a_franchise_colour_too_dark_for_its_tile(self):
        with self.changed(extras_shows(), self.swap('"#6fe6b8"', '"#5a2a7a"')):
            got = output.contrast(self.site)
        self.says("N20", "Beverly Hills's bright colour is made dark", got, r"contrast: .*(BH show tile|lowest show)")

    def test_n20_a_colour_that_is_not_one(self):
        with self.changed(extras_shows(), self.swap('"#6fe6b8"', '"purple"')):
            got = output.contrast(self.site)
        self.says("N20", "a franchise colour is a word, not #rrggbb", got, r"shows\.json: rhobh must be \[code, bright colour, deep colour\]")

    def test_n20_the_colours_file_is_gone(self):
        full = os.path.join(self.site, extras_shows())
        os.rename(full, full + ".away")
        try:
            got = output.contrast(self.site)
        finally:
            os.rename(full + ".away", full)
        self.says("N20", "src/pages/extras/shows.json is missing", got, r"shows\.json is missing, so the contrast of the Extras franchise colours cannot be checked")

    def test_n01_a_page_over_its_budget_is_no_longer_excused(self):
        import random
        rnd = random.Random(4)
        junk = "<!--" + "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(900)) + "-->"
        with self.changed(EPISODES, self.swap("</main>", junk + "</main>")):
            got = output.apply_day_one(output.sizes(self.site))
        self.says("N01", "the episode guide grows past 12,000 bytes; the day-one list no longer lets it through", got, r"extras/episodes/rhobh/season-1/index\.html: 12,\d{3} bytes compressed, over the 12,000 page budget")

    def test_n02_a_title_over_62_characters_is_no_longer_excused(self):
        with self.changed(HUB, self.swap("<title>Clubhouse Extras:", "<title>Clubhouse Extras, all of them:")):
            got = output.apply_day_one(output.titles(self.site))
        self.says("N02", "the hub's title grows past 62 characters", got, r"extras/index\.html: the title is 7\d characters, over 62")

    def test_n06_an_extras_page_without_its_share_picture(self):
        with self.changed(TRIPS, lambda s: re.sub(r'<meta property="og:image" [^>]*>', "", s, count=1)):
            got = output.share_tags(self.site)
        self.says("N06", "Trip Atlas loses og:image", got, r"extras/trips/index\.html: og:image must be 'https://clubhousetonight\.com/og\.jpg\?v=3'")

    def test_n06_an_extras_page_with_the_wrong_canonical(self):
        with self.changed(ICONIC, self.swap('<link rel="canonical" href="https://clubhousetonight.com/extras/iconic/"', '<link rel="canonical" href="https://clubhousetonight.com/extras/"')):
            got = output.share_tags(self.site)
        self.says("N06", "the Iconic page's canonical points at the hub", got, r"extras/iconic/index\.html: the canonical address must be https://clubhousetonight\.com/extras/iconic/")

    # ---- Phase 4B
    def test_n01_the_planner_s_data_over_its_budget(self):
        import random
        rnd = random.Random(7)
        junk = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(2000))
        with self.changed("extras/data/watch.json", lambda t: t[:-1] + ',{"k":"zz","pad":"' + junk + '"}]'):
            got = [m[-1] for m in output.sizes(self.site)]
        self.says("N01", "extras/data/watch.json grows past 4,000 bytes", got, r"extras/data/watch\.json: \d,\d{3} bytes compressed, over its 4,000 budget")

    def test_n01_a_franchise_guide_over_12000(self):
        import random
        rnd = random.Random(5)
        junk = "<!--" + "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(16000)) + "-->"
        with self.changed(NY, self.swap("</main>", junk + "</main>")):
            got = output.apply_day_one(output.sizes(self.site))
        self.says("N01", "a franchise guide grows past 12,000 bytes", got, r"extras/watch/rhony/index\.html: 1\d,\d{3} bytes compressed, over the 12,000 page budget")

    def test_n02_the_watch_guide_s_title_over_62(self):
        with self.changed(WATCH, self.swap("<title>Real Housewives Watch Order", "<title>The Real Housewives Watch Order")):
            got = output.apply_day_one(output.titles(self.site))
        self.says("N02", "the Watch guide's title grows past 62 characters", got, r"extras/watch/index\.html: the title is 63 characters, over 62")

    def test_n12_an_old_extras_address_that_stops_answering(self):
        rule = '[[redirects]]\n  from = "/extras/ui/plan.js"\n  to = "/assets/watch.js"\n  status = 301\n'
        with self.changed("netlify.toml", self.swap(rule, "")):
            got = output.v1_addresses_kept(self.site)
        self.says("N12", "the 301 for /extras/ui/plan.js is taken out of netlify.toml", got, r"/extras/ui/plan\.js: v1 served this address .*; this build neither serves it nor sends it on with a 301")

    def test_n13_the_watch_guide_s_script_and_page(self):
        b = self.build_id()
        with self.changed("sw.js", self.swap(f'"/assets/watch.js?v={b}"', f'"/assets/home.js?v={b}"')):
            got = output.sw_handover(self.site)
        self.says("N13", "the planner's script is not on the worker's saved-when-asked list", got, r"extras/watch/index\.html loads /assets/watch\.js\?v=[0-9a-f]{12}, which the worker does not save")
        with self.changed("sw.js", self.swap('"/extras/watch/rhony/",', "")):
            got = output.sw_handover(self.site)
        self.says("N13", "the worker's saved-when-visited list loses a franchise guide", got, r"extras/watch/rhony/index\.html is an Extras page v2 builds, but the worker does not save it")
        with self.changed("index.html", self.swap("</head>", f'<script src="/assets/watch.js?v={b}" defer></script></head>')):
            got = output.sw_handover(self.site)
        self.says("N13", "the homepage loads the planner's script, which is not saved at install", got, r"the homepage loads /assets/watch\.js\?v=[0-9a-f]{12}, an Extras file the worker only saves once someone asks for it")

    def test_n08_the_season_table_s_fold_and_a_planner_event_nobody_reads(self):
        with self.changed(WATCH, self.swap('id="seasons" data-track="section_open"', 'data-track="section_open"')):
            got = output.events(self.site)
        self.says("N08", "the Watch guide's season table fold loses its id", got, r"extras/watch/index\.html: a section that reports section_open has no id")
        with self.changed(WATCH, self.swap('id="p-rec"', 'id="p-rec" data-track="plan_start"')):
            got = output.events(self.site)
        self.says("N08", "a planner control names an event that is not one of the 19", got, r'extras/watch/index\.html: data-track="plan_start" is not one of the site\'s 19 event names')

    def test_n05_a_franchise_guide_s_json_ld_that_does_not_parse(self):
        with self.changed(NY, self.swap('<script type="application/ld+json">{', '<script type="application/ld+json">{ TEST FIXTURE ')):
            got = output.json_ld(self.site)
        self.says("N05", "a franchise guide's JSON-LD is not JSON", got, r"extras/watch/rhony/index\.html: a JSON-LD block is not valid JSON")

    def test_n06_a_franchise_guide_with_another_guide_s_canonical(self):
        with self.changed(NY, self.swap('<link rel="canonical" href="https://clubhousetonight.com/extras/watch/rhony/"', '<link rel="canonical" href="https://clubhousetonight.com/extras/watch/rhoa/"')):
            got = output.share_tags(self.site)
        self.says("N06", "the New York guide's canonical points at Atlanta's", got, r"extras/watch/rhony/index\.html: the canonical address must be https://clubhousetonight\.com/extras/watch/rhony/")

    def test_n20_a_new_franchise_colour_too_dark(self):
        with self.changed(extras_shows(), self.swap('"#c8e66a"', '"#3a4a12"')):
            got = output.contrast(self.site)
        self.says("N20", "Dubai's bright colour (new in Phase 4B) is made dark", got, r"contrast: .*(DXB show tile|lowest show)")

    def test_make_py_stops_when_one_of_v1_s_extras_sources_is_back(self):
        """A merge from main that changed extras/ui/ or extras/src/ brings the file back; the build says so instead of ignoring main's change."""
        full = os.path.join(self.site, "extras", "ui", "watch.js")
        os.makedirs(os.path.dirname(full), exist_ok=True)
        write(full, "/* TEST FIXTURE: main changed its planner */\n")
        try:
            env = {**os.environ, "EXTRAS_TODAY": "2026-12-08"}
            env.pop("CT_BUILD", None)
            r = subprocess.run([sys.executable, "extras/make.py", "--check"], cwd=self.site, env=env, capture_output=True, text=True, timeout=120)
        finally:
            shutil.rmtree(os.path.dirname(full))
        self.assertNotEqual(r.returncode, 0)
        self.assertRegex(r.stdout + r.stderr, r"extras/ui/watch\.js is back\. v2 builds every Extras page from src/pages/extras/ and src/ui/")
        PROOF.append(("make.py", "extras/ui/watch.js comes back in a merge from main", (r.stdout + r.stderr).strip()[-200:]))

    def test_n22_an_extras_page_whose_footer_can_be_quoted(self):
        with self.changed(HUB, self.swap('<footer class="foot" data-nosnippet>', '<footer class="foot">')):
            got = output.nosnippet(self.site)
        self.says("N22", "the hub's footer loses data-nosnippet", got, r"extras/index\.html: the footer lost data-nosnippet")


# ----------------------------------------------------------------------------------------------------- the builder
class Builder(unittest.TestCase):
    def run_node(self, code):
        return subprocess.run(["node", "-e", code, os.path.join(ROOT, "src", "build", "extras.js")], capture_output=True, text=True, timeout=60)

    def test_it_stops_on_a_build_id_that_is_not_one(self):
        r = subprocess.run(["node", os.path.join(ROOT, "src", "build", "extras.js")], input=json.dumps({"build": "today", "models": {}}), capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("build", r.stderr.lower())

    def test_python_reports_a_page_that_could_not_be_drawn(self):
        with self.assertRaises(RuntimeError) as cm:
            extras.pages("not-a-build-id", __import__("datetime").date(2026, 12, 8))
        self.assertIn("Extras", str(cm.exception))

    def test_every_franchise_on_a_page_has_colours(self):
        shows = {k: v for k, v in json.loads(read(os.path.join(ROOT, output.EXTRAS_SHOWS))).items() if not k.startswith("_")}
        sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
        import bundle
        used = {t["franchise"].lower() for t in bundle.trips_legacy(bundle.load_all())["trips"]} | {"rhobh"}
        self.assertEqual(sorted(used - set(shows)), [], "a franchise with trips has no colours; the builder stops on it")

    def test_the_built_pages_are_the_builder_s_output(self):
        """Nothing hand-edited: the five committed pages are what the builder makes for the committed build ID, today."""
        env = {k: v for k, v in os.environ.items() if k not in ("CT_BUILD", "EXTRAS_TODAY", "CT_NOW")}
        r = subprocess.run([sys.executable, os.path.join(ROOT, "extras", "make.py"), "--check"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


# ----------------------------------------------------------------------------------------------------- the browser
UMAMI = 'window.umami={track:function(n,p){got.push([n,p===undefined?null:p])}};'
# Umami wraps history.replaceState and counts a page view on every call (AN-02): this counts the calls the same way
RS = 'var rs=0,rsO=history.replaceState;history.replaceState=function(){rs++;return rsO.apply(history,arguments)};'
# No network (UX-11): the data never arrives. NO_NET also says the device is offline. /__done is the harness's own.
NO_DATA = 'var F0=window.fetch;window.fetch=function(u){return /__done/.test(String(u))?F0.apply(this,arguments):Promise.reject(new TypeError("Failed to fetch"))};'
NO_NET = NO_DATA + 'Object.defineProperty(Navigator.prototype,"onLine",{configurable:true,get:function(){return false}});'
VISITS = {}
TRIP_HELP = r"""
  var rs=0,rsO=history.replaceState;history.replaceState=function(){rs++;return rsO.apply(history,arguments)};   // as Umami does: a page view on every change of address (AN-02)
  function ring(){var h=q("#halo"),a=d.activeElement;return !h.classList.contains("on")?"off":a&&a.matches("#pins circle")&&h.getAttribute("cx")===a.getAttribute("cx")&&h.getAttribute("cy")===a.getAttribute("cy")?"on the focused pin":"on, elsewhere"}
  function stop(){var p=d.querySelector('#pins circle[tabindex="0"]');if(!p)return null;var v=q("#map").getAttribute("viewBox").split(" ").map(Number),x=+p.getAttribute("cx"),y=+p.getAttribute("cy"),r=p.getBoundingClientRect();
    return {inView:x>=v[0]&&x<=v[0]+v[2]&&y>=v[1]&&y<=v[1]+v[3],onTop:d.elementFromPoint(r.left+r.width/2,r.top+r.height/2)===p}}
  function ys(){var y=function(s){return Math.round((q(s).getBoundingClientRect().top+scrollY)*2)/2};return [y("#atlas"),y("#map"),y("#numbers")]}
  var y0=ys();   // where the map and what follows it stand before the page's script has drawn anything (PERF-07)
  function pins(){return [].slice.call(d.querySelectorAll("#pins circle[data-id]"))}
  function key(el,k){el.dispatchEvent(new KeyboardEvent("keydown",{key:k,bubbles:true,cancelable:true}))}
  function act(){var a=d.activeElement;return !a||a===d.body?"body":a.matches("#pins circle")?"pin:"+a.getAttribute("data-id")+":"+a.getAttribute("data-t"):a.matches("button.trip")?"trip:"+a.getAttribute("data-id"):a.id?"#"+a.id:a.closest("#sheet")?"sheet:"+a.tagName.toLowerCase()+":"+a.textContent.trim().slice(0,40):a.tagName.toLowerCase()+"."+a.className}
  function state(){var ps=pins();return JSON.stringify({pins:ps.map(function(p){return p.getAttribute("data-id")}),un:d.querySelectorAll("#pins circle.un").length,
    tab0:ps.filter(function(p){return p.getAttribute("tabindex")==="0"}).length,tabOther:ps.filter(function(p){return p.getAttribute("tabindex")!=="0"&&p.getAttribute("tabindex")!=="-1"}).length,
    roles:ps.filter(function(p){return p.getAttribute("role")==="button"&&p.getAttribute("aria-label")}).length,
    focus:act(),nT:q("#nT").textContent,nS:q("#nS").textContent,nH:q("#nH").textContent,listed:d.querySelectorAll("#list button.trip").length,
    ids:[].map.call(d.querySelectorAll("#list button.trip"),function(b){return b.getAttribute("data-id")}),
    more:q("#moreP").hidden?null:q("#more").textContent,sheet:q("#sheet").textContent.trim().slice(0,400),current:(d.querySelector('button.trip[aria-current="true"]')||{getAttribute:function(){return null}}).getAttribute("data-id"),
    legend:q("#legend").textContent,hash:location.hash,view:q("#map").getAttribute("viewBox"),sel:d.querySelectorAll("#pins circle.sel").length,
    source:[].map.call(d.querySelectorAll("#sheet a[href^=http]"),function(a){return a.getAttribute("data-track")}),live:q("#sheet").getAttribute("aria-live"),
    year:d.querySelectorAll("#cols [tabindex], #cols a, #cols button").length,table:!!d.querySelector("#yrTable"),
    rs:rs,ring:ring(),stop:stop(),chips:q("#chips").innerHTML,lgd:q("#legend").innerHTML,y0:y0,ys:ys(),
    picked:(function(){var p=d.querySelector("#pins circle.sel");return p?getComputedStyle(p).stroke:null})()})}
"""


def visit(page, plan, before="", start="/", real=True, now=NOW):
    """One visit to one built Extras page, with the stand-in for Umami. Returns {step name: step}.
    real=True runs the page on the real clock (the map moves frame by frame, and Chrome draws no frame on its
    fast-forward clock); the page is then read while it is still loading. real=False fast-forwards a page that has
    finished loading, which is what the episode guide's focus needs: Chrome goes to the address's target when the
    load ends. now: the frozen clock the page is opened at."""
    key = (page, plan, before, start, real, now)
    if key not in VISITS:
        how = dict(real=60, taps=draw.steps(plan, before=UMAMI + "\n  " + before, wait=700, real=True)) if real else \
            dict(budget=12000, taps=draw.steps(plan, before=UMAMI + "\n  " + before))
        got = draw.draw_extras(S["site"], page, now, start=start, flags=("--window-size=1280,2000",), **how)
        VISITS[key] = {s["name"]: s for s in got["steps"]}
    return VISITS[key]


TRIP_PLAN = r"""[
  ["as it opens", function(){}, state],
  ["focus on the map's pin", function(){d.querySelector('#pins circle[tabindex="0"]').focus()}, state],
  ["ArrowRight", function(){key(d.activeElement,"ArrowRight")}, state],
  ["ArrowRight again", function(){key(d.activeElement,"ArrowRight")}, state],
  ["ArrowLeft", function(){key(d.activeElement,"ArrowLeft")}, state],
  ["End", function(){key(d.activeElement,"End")}, state],
  ["Home", function(){key(d.activeElement,"Home")}, state],
  ["Enter on a pin", function(){key(d.activeElement,"Enter")}, state],
  ["Escape", function(){key(d.activeElement,"Escape")}, state],
  ["Space on a pin", function(){key(d.activeElement," ")}, state],
  ["Escape again", function(){key(d.activeElement,"Escape")}, state],
  ["plus", function(){key(d.activeElement,"+")}, state],
  ["zero", function(){key(d.activeElement,"0")}, state],
  ["a trip opened from the list", function(){var b=q('#list button.trip');b.focus();b.click()}, state],
  ["Next in the sheet", function(){var b=[].filter.call(d.querySelectorAll("#sheet button"),function(x){return /Next/.test(x.textContent)})[0];b.focus();b.click()}, state],
  ["Escape from the sheet", function(){key(d.activeElement,"Escape")}, state],
  ["Show all", function(){var b=q("#more");b.focus();b.click()}, state],
  ["a doubtful trip opened from the list", function(){var b=q('#list button.trip[data-id="rhony-4-027"]');b.focus();b.click()}, state],
  ["+ Unverified", function(){key(d.activeElement,"Escape");var b=q('.seg [data-s="all"]');b.focus();b.click()}, state],
  ["Confirmed again", function(){var b=q('.seg [data-s="sure"]');b.focus();b.click()}, state]
]"""


TRIP_TURN = r"""[
  ["as it opens", function(){}, look],
  ["on its side", function(){shape(900,300)}, look],
  ["upright again", function(){shape(400,530)}, look],
  ["on its side twice", function(){shape(900,300)}, look],
  ["upright twice", function(){shape(400,530)}, look],
  ["after a zoom", function(){q("#zin").click()}, look],
  ["zoomed, on its side", function(){shape(900,300)}, look],
  ["zoomed, upright", function(){shape(400,530)}, look]
]"""
TRIP_TURN_HELP = r"""
  function shape(w,h){var m=q("#map");m.style.cssText="width:"+w+"px;height:"+h+"px;max-width:none;min-height:0;max-height:none"}
  function look(){var b=[].map.call(d.querySelectorAll("#cols .yr i"),function(i){return Math.round(i.getBoundingClientRect().bottom)});
    return JSON.stringify({view:q("#map").getAttribute("viewBox").split(" ").map(Number),busiest:d.querySelectorAll("#cols .yr.busiest").length,feet:b.filter(function(x,i){return b.indexOf(x)===i}).length})}
"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class TripAtlasInABrowser(Site):
    def test_turning_the_phone_and_back_gives_the_same_map(self):
        """The map was fitted to its new shape from the already fitted view, so every turn zoomed it further out."""
        v = {k: json.loads(x["note"])["view"] for k, x in visit(TRIPS, TRIP_TURN, TRIP_TURN_HELP).items()}
        near = lambda a, b: self.assertLess(max(abs(x - y) for x, y in zip(v[a], v[b])), 0.5, f"{a}: {v[a]}, {b}: {v[b]}")
        self.assertNotEqual(v["on its side"], v["upright again"], "the map never changed shape, so this proves nothing")
        near("upright again", "upright twice")
        near("on its side", "on its side twice")
        self.assertLess(v["after a zoom"][2], v["upright twice"][2])
        near("after a zoom", "zoomed, upright")

    def test_the_busiest_year_stands_on_the_same_line_as_the_others(self):
        s = json.loads(visit(TRIPS, TRIP_TURN, TRIP_TURN_HELP)["as it opens"]["note"])
        self.assertGreaterEqual(s["busiest"], 1)
        self.assertEqual(s["feet"], 1, "every bar's foot is at one height")

    @classmethod
    def setUpClass(cls):
        cls.v = {k: dict(s, state=json.loads(s["note"])) for k, s in visit(TRIPS, TRIP_PLAN, TRIP_HELP).items()}
        cls.data = json.loads(read(os.path.join(S["site"], "extras", "data", "trips.json")))

    def st(self, name):
        return self.v[name]["state"]

    def test_a_stop_that_is_not_confirmed_gets_no_pin_by_default(self):
        s = self.st("as it opens")
        sure = [t for t in self.data["trips"] if t["status"] == "confirmed"]
        want = sorted(t["id"] for t in sure for x in t["stops"] if x["status"] == "confirmed")
        hidden = sum(1 for t in sure for x in t["stops"] if x["status"] != "confirmed")
        self.assertEqual(sorted(s["pins"]), want)
        self.assertEqual(s["un"], 0, "no dashed pin while Confirmed is picked")
        self.assertGreaterEqual(hidden, 3)
        self.assertEqual((s["nT"], s["nS"], s["nH"]), (str(len(sure)), str(len(want)), f"{hidden} unverified pins hidden"))

    def test_the_three_doubtful_pins_are_hidden_and_their_trips_still_listed(self):
        s = self.st("Show all")
        for tid in DOUBTFUL:
            self.assertNotIn(tid, self.st("as it opens")["pins"], f"{tid}'s pin is drawn by default")
            self.assertIn(tid, s["ids"], f"{tid} happened and stays in the list")
        self.assertNotIn("rhonj-9-119", s["ids"], "a title-only trip is not listed until + Unverified")

    def test_plus_unverified_brings_them_back_marked_and_confirmed_hides_them_again(self):
        a, b, c = self.st("as it opens"), self.st("+ Unverified"), self.st("Confirmed again")
        every = sorted(t["id"] for t in self.data["trips"] for _ in t["stops"])
        self.assertEqual(sorted(b["pins"]), every)
        self.assertEqual(b["un"], len(every) - len(a["pins"]), "every pin that was hidden comes back dashed")
        self.assertEqual(b["nH"], "")
        self.assertIn("Unverified", b["legend"])
        self.assertNotIn("Unverified", a["legend"])
        self.assertEqual((c["pins"], c["nH"]), (a["pins"], a["nH"]))

    def test_a_doubtful_trip_opens_from_the_list_with_no_pin_and_says_so(self):
        s = self.st("a doubtful trip opened from the list")
        self.assertEqual(s["current"], "rhony-4-027")
        self.assertEqual(s["sel"], 0, "it has no pin to mark while Confirmed is picked")
        self.assertIn("Marrakech", s["sheet"])
        self.assertIn("Unconfirmed", s["sheet"])
        self.assertEqual(s["hash"], "#rhony-4-027")

    def test_every_pin_is_a_named_button_and_one_is_in_the_tab_order(self):
        for name in ("as it opens", "ArrowRight", "Enter on a pin", "Escape", "+ Unverified", "Confirmed again"):
            s = self.st(name)
            self.assertEqual(s["roles"], len(s["pins"]), f"{name}: every pin has role=button and a name")
            self.assertEqual((s["tab0"], s["tabOther"]), (1, 0), f"{name}: one pin is a Tab stop, the arrows reach the rest")

    def test_the_arrows_home_and_end_move_between_pins(self):
        first = self.st("focus on the map's pin")["focus"]
        self.assertTrue(first.startswith("pin:"), first)
        right, right2, left = self.st("ArrowRight")["focus"], self.st("ArrowRight again")["focus"], self.st("ArrowLeft")["focus"]
        self.assertTrue(right.startswith("pin:") and right != first, right)
        self.assertTrue(right2.startswith("pin:") and right2 != right, right2)
        self.assertTrue(left.startswith("pin:") and left != right2, left)
        end, home = self.st("End")["focus"], self.st("Home")["focus"]
        self.assertTrue(end.startswith("pin:") and home.startswith("pin:") and end != home, (home, end))
        xs = {(t["id"], x["name"]): x["lng"] for t in self.data["trips"] for x in t["stops"]}
        lng = lambda f: xs[(f.split(":")[1], f.split(":", 2)[2])]
        self.assertEqual(lng(home), min(v for (tid, _), v in xs.items() if tid in self.st("Home")["pins"] and (tid, _) in self._shown()), "Home is the pin furthest west")
        self.assertEqual(lng(end), max(v for (tid, _), v in xs.items() if (tid, _) in self._shown()), "End is the pin furthest east")

    def _shown(self):
        sure = [t for t in self.data["trips"] if t["status"] == "confirmed"]
        return {(t["id"], x["name"]) for t in sure for x in t["stops"] if x["status"] == "confirmed"}

    def test_enter_and_space_open_the_trip_and_escape_closes_it_with_the_focus_kept(self):
        before = self.st("Home")
        for opened, closed in (("Enter on a pin", "Escape"), ("Space on a pin", "Escape again")):
            o, c = self.st(opened), self.st(closed)
            tid = before["focus"].split(":")[1]
            self.assertIn(o["current"], (tid, None), f"{opened}: the list marks the open trip (when its row is among those shown)")
            self.assertEqual(o["hash"], "#" + tid, f"{opened}: the address names the open trip")
            self.assertGreaterEqual(o["sel"], 1)
            self.assertEqual(o["focus"], before["focus"], f"{opened}: the focus stays on the pin")
            self.assertNotIn("Pick a pin", o["sheet"])
            self.assertIn("Read the source", o["sheet"])
            self.assertEqual(o["source"], ["source"], "the sheet's source link reports the event source")
            self.assertEqual(o["live"], "polite", "the sheet is announced when it fills")
            self.assertIn("Pick a pin", c["sheet"])
            self.assertEqual((c["current"], c["hash"], c["sel"]), (None, "", 0))
            self.assertEqual(c["focus"], before["focus"], f"{closed}: the focus is back on the same pin, not lost")

    def test_plus_zooms_in_and_zero_shows_the_whole_world_again(self):
        whole = [float(x) for x in self.st("Escape again")["view"].split()]
        zoomed = [float(x) for x in self.st("plus")["view"].split()]
        back = [float(x) for x in self.st("zero")["view"].split()]
        self.assertLess(zoomed[2], whole[2] * 0.8, "the view is narrower after +")
        self.assertAlmostEqual(back[2], whole[2], delta=whole[2] * 0.02)
        self.assertTrue(self.st("plus")["focus"].startswith("pin:"), "zooming does not drop the focus")

    def test_a_trip_opened_from_the_list_moves_the_focus_to_the_sheet_and_escape_brings_it_back(self):
        o, n, c = self.st("a trip opened from the list"), self.st("Next in the sheet"), self.st("Escape from the sheet")
        first = o["ids"][0]
        self.assertEqual(o["current"], first)
        self.assertTrue(o["focus"].startswith("sheet:h3:"), o["focus"])
        self.assertNotEqual(n["current"], first, "Next opens the next trip in the list")
        self.assertEqual(n["current"], o["ids"][1])
        self.assertTrue(n["focus"].startswith("sheet:button:Next"), "the focus stays on Next, so it can be pressed again: " + n["focus"])
        self.assertEqual(c["focus"], "trip:" + n["current"], "Escape puts the focus on the list row of the trip that was open")
        self.assertIn("Pick a pin", c["sheet"])

    def test_the_list_starts_short_and_show_all_moves_the_focus_to_the_first_new_row(self):
        a, s = self.st("as it opens"), self.st("Show all")
        self.assertEqual(a["listed"], 12)
        self.assertEqual(a["more"], f"Show all {a['nT']} trips")
        self.assertEqual(s["listed"], int(a["nT"]))
        self.assertIsNone(s["more"])
        self.assertEqual(s["focus"], "trip:" + s["ids"][12], "the 13th row, the first one that was not there")

    def test_the_legend_names_the_shows_in_view(self):
        legend = self.st("as it opens")["legend"]
        for name in ("Each pin wears its show's colour:", "Beverly Hills", "New York", "Town or region", "Named venue"):
            self.assertIn(name, legend)

    def test_the_year_chart_has_a_table(self):
        self.assertTrue(self.st("as it opens")["table"], "the numbers behind the year chart are in a table a screen reader can read")

    def test_opening_a_trip_names_it_in_the_address_and_counts_no_page_view(self):
        """AN-02 (Dec 23 audit): Umami counts a page view on every change of history.replaceState, so every trip opened
        was a page view. The stand-in counts calls the way Umami's wrapper does: none, while the address still follows."""
        hashes = [self.st(n)["hash"] for n in ("Enter on a pin", "Escape", "a trip opened from the list", "Next in the sheet", "Escape from the sheet")]
        self.assertTrue(hashes[0] and hashes[2] and hashes[3] and hashes[2] != hashes[3], hashes)
        self.assertEqual((hashes[1], hashes[4]), ("", ""))
        self.assertEqual({self.st(n)["rs"] for n in self.v}, {0}, "the page wrote its address past the analytics' wrapper every time")

    def test_the_map_does_not_move_when_the_script_draws_the_chips_and_legend(self):
        """PERF-07: what the built page holds is what the script draws for the view it opens in, so nothing shifts."""
        page, a = self.page(TRIPS), self.st("as it opens")
        built = lambda i, tag: re.search(r'<%s class="[^"]*" id="%s"[^>]*>(.*?)</%s>' % (tag, i, tag), page, re.S).group(1)
        self.assertEqual(a["chips"], built("chips", "div"))
        self.assertEqual(a["lgd"], built("legend", "p"))
        for n in ("as it opens", "ArrowRight"):   # the map, and the section after it, stand where they stood before the data came
            self.assertEqual(self.st(n)["ys"], a["y0"], f"{n}: the map moved once the data was in (96 px at 1920 px wide, before)")

    def test_a_focused_pin_has_a_ring_on_top_and_the_first_stop_is_in_view(self):
        """A11Y-07: the pin's inline colours beat the focus look, a pin drawn later could cover the focused one, and the
        first Tab stop could be off the map or under another pin."""
        for n in ("as it opens", "Confirmed again"):   # the map drawn afresh, with no pin in focus to keep
            self.assertEqual(self.st(n)["stop"], {"inView": True, "onTop": True}, n)
        for n in ("focus on the map's pin", "ArrowRight", "End", "Home", "Enter on a pin"):
            self.assertEqual(self.st(n)["ring"], "on the focused pin", n)
        self.assertEqual(self.st("a trip opened from the list")["ring"], "off", "the focus is on the trip card, not a pin")
        self.assertEqual(self.st("Enter on a pin")["picked"], "rgb(26, 16, 51)", "the picked pin wears the ink edge extras.css gives it")


TRIP_ODD = r"""[["as it opens", function(){}, function(){var c=d.querySelectorAll("#cols .yr"),x=d.querySelectorAll("#xl span");
  return JSON.stringify({pins:d.querySelectorAll("#pins circle").length,sheet:q("#sheet").textContent.trim(),hash:location.hash,
    last:c.length?c[c.length-1].getAttribute("data-t"):null,label:x.length?x[x.length-1].textContent:null,years:c.length})}]]"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class TripAtlasOddVisits(Site):
    """Visits the walk-through above does not make: a broken link, next year, no network."""

    def odd(self, before="", start="/", now=NOW):
        return json.loads(visit(TRIPS, TRIP_ODD, before, start=start, now=now)["as it opens"]["note"])

    def test_a_link_with_a_broken_hash_still_draws_the_map(self):
        """SEC-15: decodeURIComponent threw on #%E0%A4%A, so the map said it couldn't load, on every reload too."""
        s = self.odd(start="/#%E0%A4%A")
        self.assertGreater(s["pins"], 100)
        self.assertTrue(s["sheet"].startswith("Pick a pin."), s["sheet"])

    def test_the_year_chart_runs_to_the_year_it_is_read_in(self):
        """ENG-21: the axis stopped at 2026, so from New Year's Day a 2027 trip had no column."""
        now = self.odd()
        self.assertEqual((now["last"].split(":")[0], now["label"]), ("2026", "’26"))
        s = self.odd(now="2027-01-15T12:00:00-05:00")
        self.assertEqual((s["last"], s["label"]), ("2027: 0 trips", "’27"))
        self.assertEqual(s["years"], now["years"] + 1)

    def test_with_no_network_the_card_says_so(self):
        """UX-11: offline, the page told the visitor to reload, which cannot help."""
        s = self.odd(NO_NET)
        self.assertEqual((s["pins"], s["sheet"]), (0, "You're offline.Open this page again when you're back online."))
        s = self.odd(NO_DATA)
        self.assertEqual(s["sheet"], "The map couldn't load.Reload the page to try again.", "online, a reload is the right advice")


# Trip Atlas at 390 px (DES-03, A11Y-15, A11Y-07). Headless Chrome's window is at least 500 px wide, so the page is
# opened in a 390 x 844 frame on top of itself; the steps run in the top page and read the frame.
PHONE_HELP = r"""
  var siv=window.siv=[],sivO=Element.prototype.scrollIntoView;
  Element.prototype.scrollIntoView=function(o){siv.push(o&&typeof o==="object"?{block:o.block||"",behavior:o.behavior||""}:{block:String(o)});return sivO.apply(this,arguments)};
  function F(){return d.getElementById("fr").contentWindow}
  function card(){var W=F(),D=W.document,r=D.getElementById("sheet").getBoundingClientRect(),b=D.querySelector(".bar").getBoundingClientRect();
    return {top:Math.round(r.top),bottom:Math.round(r.bottom),bar:Math.round(b.bottom),screen:W.innerHeight,hash:W.location.hash,sheet:D.getElementById("sheet").textContent.trim().slice(0,60),siv:W.siv.slice()}}
"""
PHONE_PLAN = r"""[
  ["a phone", function(){if(top!==window)return;var f=d.createElement("iframe");f.id="fr";f.style.cssText="position:fixed;top:0;left:0;width:390px;height:844px;border:0;z-index:2147483647";f.src="/";d.body.appendChild(f)}, null,
    function(){if(top!==window)return true;var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelectorAll("#pins circle").length&&D.querySelector("#list button.trip")&&f.contentWindow.innerWidth===390)}],
  ["as it opens", function(){if(top!==window)return;F().document.getElementById("map").scrollIntoView({block:"center"})}, function(){if(top!==window)return "";var W=F(),D=W.document;
    var cut=[].filter.call(D.querySelectorAll(".bars li span"),function(s){return s.scrollWidth>s.clientWidth+1}).map(function(s){return s.textContent});
    var p=D.querySelector('#pins circle[tabindex="0"]'),v=D.getElementById("map").getAttribute("viewBox").split(" ").map(Number),x=+p.getAttribute("cx"),y=+p.getAttribute("cy"),r=p.getBoundingClientRect();
    return JSON.stringify({cut:cut,labels:D.querySelectorAll(".bars li span").length,inView:x>=v[0]&&x<=v[0]+v[2]&&y>=v[1]&&y<=v[1]+v[3],onTop:D.elementFromPoint(r.left+r.width/2,r.top+r.height/2)===p})}],
  ["a trip opened from the list", function(){if(top!==window)return;var D=F().document;F().siv.length=0;var b=D.querySelector("#list button.trip");b.scrollIntoView();F().siv.length=0;b.click()}, function(){return top!==window?"":JSON.stringify(card())}],
  ["Escape", function(){if(top!==window)return;var D=F().document;D.activeElement.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true,cancelable:true}))}, function(){return top!==window?"":JSON.stringify(card())}],
  ["a pin tapped", function(){if(top!==window)return;var W=F(),D=W.document;D.getElementById("map").scrollIntoView({block:"start"});W.siv.length=0;
    var p=[].filter.call(D.querySelectorAll("#pins circle"),function(c){var r=c.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;return y>0&&y<W.innerHeight&&D.elementFromPoint(x,y)===c})[0],r=p.getBoundingClientRect();
    W.tapped=p.getAttribute("data-id");p.dispatchEvent(new W.MouseEvent("click",{bubbles:true,cancelable:true,clientX:r.left+r.width/2,clientY:r.top+r.height/2}))},
    function(){if(top!==window)return "";var c=card();c.tapped=F().tapped;return JSON.stringify(c)}]
]"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class TripAtlasOnAPhone(Site):
    @classmethod
    def setUpClass(cls):
        def go(*flags):
            got = draw.draw_extras(S["site"], TRIPS, NOW, budget=20000, flags=("--window-size=1280,2000",) + flags,
                                   taps=draw.steps(PHONE_PLAN, before=UMAMI + PHONE_HELP))
            return {k: json.loads(v) for k, v in draw.notes(got).items() if v}
        cls.calm = go("--force-prefers-reduced-motion")
        cls.moving = go()

    def in_view(self, c, name):
        self.assertGreaterEqual(c["top"], c["bar"] - 1, f"{name}: the card's top is not under the bar: {c}")
        if c["bottom"] - c["top"] <= c["screen"] - c["bar"]:
            self.assertLessEqual(c["bottom"], c["screen"] + 1, f"{name}: the whole card is on the screen: {c}")
        else:
            self.assertLessEqual(c["top"], c["bar"] + 13, f"{name}: a card taller than the screen starts under the bar: {c}")

    def test_the_trip_card_comes_into_view_when_a_trip_is_picked(self):
        """DES-03: on a phone the card sits under the map and the legend, below the screen, so a tap seemed to do nothing."""
        lst, pin = self.calm["a trip opened from the list"], self.calm["a pin tapped"]
        self.assertTrue(lst["hash"] and not lst["sheet"].startswith("Pick a pin"), lst)
        self.in_view(lst, "from the list")
        self.assertEqual(pin["hash"], "#" + pin["tapped"])
        self.in_view(pin, "from a pin")
        self.assertEqual(self.calm["Escape"]["hash"], "")

    def test_it_moves_without_motion_when_reduced_motion_is_asked_for(self):
        for name in ("a trip opened from the list", "a pin tapped"):
            self.assertEqual({x["behavior"] for x in self.calm[name]["siv"]}, {"auto"}, name)
            self.assertEqual({x["behavior"] for x in self.moving[name]["siv"]}, {"smooth"}, name)

    def test_no_chart_label_is_cut(self):
        """A11Y-15: "Orange County" and "Ultimate Girls Trip" were cut off at 390 px, with no ellipsis."""
        s = self.calm["as it opens"]
        self.assertGreater(s["labels"], 10)
        self.assertEqual(s["cut"], [])

    def test_the_first_tab_stop_on_the_map_is_a_pin_you_can_see(self):
        """A11Y-07, on a phone, where most of the world is off the map at first."""
        s = self.calm["as it opens"]
        self.assertEqual((s["inView"], s["onTop"]), (True, True))

EP_HELP = r"""
  function ep(){var open=[].map.call(d.querySelectorAll("details.epc[open]"),function(x){return x.id});var a=d.activeElement,t=location.hash&&d.querySelector(location.hash);
    return JSON.stringify({open:open,focus:a&&a.tagName==="SUMMARY"?a.parentNode.id:(a&&a!==d.body?a.tagName:"body"),
      gap:t?Math.round(t.getBoundingClientRect().top-q(".bar").getBoundingClientRect().bottom):null})}
"""
EP_PLAN = r"""[
  ["opened at #e9", function(){}, ep],
  ["the address changes to #e3", function(){location.hash="e3"}, ep],
  ["a fold opened by hand", function(){got.length=0;q("#e5 summary").click()}, ep],
  ["its Peacock pill", function(){q("#e5 .pk").click()}, ep]
]"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class EpisodeGuideInABrowser(Site):
    @classmethod
    def setUpClass(cls):
        cls.v = visit(EPISODES, EP_PLAN, EP_HELP, start="/#e9", real=False)

    def test_an_address_that_names_an_episode_opens_its_fold_and_puts_the_focus_there(self):
        """Links to one episode (the Iconic page's "Episode card" links go to #e9) land on that episode, open."""
        s = json.loads(self.v["opened at #e9"]["note"])
        self.assertEqual(s["open"], ["e9"])
        self.assertEqual(s["focus"], "e9")
        s = json.loads(self.v["the address changes to #e3"]["note"])
        self.assertIn("e3", s["open"])
        self.assertEqual(s["focus"], "e3")

    def test_a_jump_to_an_episode_lands_just_under_the_bar(self):
        """PERF-12: the folds added the bar's height to a scroll padding that already counts it: 79 px of gap, not 12."""
        self.assertAlmostEqual(json.loads(self.v["the address changes to #e3"]["note"])["gap"], 12, delta=1)

    def test_a_peacock_tap_says_which_episode_it_was_for(self):
        """AN-06: the tap was reported as "Watch on Peacock" in every fold; only the fold's id told them apart."""
        title = html_lib.unescape(re.search(r'id="e5"[^>]*data-facts="episode"><summary><b class="n">5</b><span class="w"><b data-fact="title">(.*?)</b>', self.page(EPISODES)).group(1))
        got = [e for e in self.v["its Peacock pill"]["events"] if e[0] != "seen"]
        self.assertEqual(got, [["peacock", {"show": title, "area": "e5", "night": ""}]])

    def test_opening_a_fold_reports_section_open_with_its_id(self):
        step = self.v["a fold opened by hand"]
        self.assertIn("e5", json.loads(step["note"])["open"])
        self.assertIn(["section_open", {"id": "e5"}], [e for e in step["events"] if e[0] != "seen"])


# The Watch guide (Phase 4B). The keyboard walk-through in docs/v2/BUILD-LOG.md, key by key. The keys are sent to the
# control that has the focus, as a keyboard sends them; Enter on a franchise's name is the button's own click.
WATCH_HELP = r"""
  function key(el,k){el.dispatchEvent(new KeyboardEvent("keydown",{key:k,bubbles:true,cancelable:true}))}
  function act(){var a=d.activeElement;if(!a||a===d.body)return "body";var r=a.closest("#tl .tr");
    if(r)return r.getAttribute("data-k")+(a.classList.contains("tl-lab")?":name":":season "+([].indexOf.call(r.querySelectorAll(".b"),a)+1));
    return a.id?"#"+a.id:a.getAttribute("data-k")?(a.closest("[id]")||{id:"?"}).id+":"+a.getAttribute("data-k"):a.tagName.toLowerCase()}
  function state(){var tl=q("#tl .tl"),bs=[].slice.call(tl.querySelectorAll(".b"));return JSON.stringify({focus:act(),say:q("#tl-say").textContent,
    tab0:[].map.call(tl.querySelectorAll('[tabindex="0"]'),function(e){return e.closest(".tr").getAttribute("data-k")+(e.classList.contains("b")?":season":":name")}),
    stray:[].filter.call(tl.querySelectorAll(".tl-lab,.b"),function(e){return e.tabIndex!==0&&e.tabIndex!==-1}).length,
    named:bs.filter(function(b){return b.getAttribute("role")==="button"&&/ Season \d+: \d+ episodes, premiered [A-Z][a-z]{2} \d{1,2}, \d{4}$/.test(b.getAttribute("aria-label")||"")}).length,bars:bs.length,
    role:tl.getAttribute("role"),label:tl.getAttribute("aria-label"),sel:[].map.call(tl.querySelectorAll(".tr.sel"),function(r){return r.getAttribute("data-k")}),
    name:q("#ticket .tk-name").textContent,ticket:q("#ticket").textContent,lit:q("#ticket").className,open:d.querySelectorAll("#itin details[open]").length,
    url:location.search+location.hash,saved:localStorage.getItem("hwg"),live:q("#say").textContent,now:!q("#tl .now").hidden,
    pressed:[].map.call(d.querySelectorAll('#chips [aria-pressed="true"],.seg [aria-pressed="true"],#bars [aria-pressed="true"]'),function(b){return b.id||b.getAttribute("data-k")}),
    pace:q("#pace").value,nights:q("#nights").value,fold:q("#seasons").open})}
"""
WATCH_KEYS = r"""[
  ["as it opens", function(){}, state],
  ["focus on the timeline", function(){q('#tl [tabindex="0"]').focus()}, state],
  ["ArrowDown", function(){key(d.activeElement,"ArrowDown")}, state],
  ["ArrowRight", function(){key(d.activeElement,"ArrowRight")}, state],
  ["ArrowRight again", function(){key(d.activeElement,"ArrowRight")}, state],
  ["End", function(){key(d.activeElement,"End")}, state],
  ["ArrowRight at the last season", function(){key(d.activeElement,"ArrowRight")}, state],
  ["Home", function(){key(d.activeElement,"Home")}, state],
  ["ArrowDown from a season", function(){key(d.activeElement,"ArrowDown")}, state],
  ["ArrowUp from a season", function(){key(d.activeElement,"ArrowUp")}, state],
  ["Enter on a season", function(){key(d.activeElement,"Enter")}, state],
  ["Home, then ArrowLeft", function(){key(d.activeElement,"Home");key(d.activeElement,"ArrowLeft")}, state],
  ["ArrowLeft on the name", function(){key(d.activeElement,"ArrowLeft")}, state],
  ["ArrowUp twice", function(){key(d.activeElement,"ArrowUp");key(d.activeElement,"ArrowUp")}, state],
  ["End of the list of franchises", function(){for(var i=0;i<20;i++)key(d.activeElement,"ArrowDown")}, state],
  ["Space on a season", function(){key(d.activeElement,"ArrowRight");key(d.activeElement," ")}, state],
  ["Enter on a franchise's name", function(){var b=q('#tl .tr[data-k="rhoa"] .tl-lab');b.focus();b.click()}, state],
  ["a season tapped", function(){q('#tl .tr[data-k="rhobh"] .b').click()}, state],
  ["the season table opened", function(){var f=q("#seasons");f.open=true}, state]
]"""
WATCH_ONE = r"""[["as it opens", function(){}, state]]"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class WatchGuideInABrowser(Site):
    @classmethod
    def setUpClass(cls):
        cls.v = visit(WATCH, WATCH_KEYS, WATCH_HELP, real=False)
        cls.st = {k: json.loads(s["note"]) for k, s in cls.v.items()}
        cls.data = watch_data()
        cls.by = {f["k"]: f for f in cls.data}

    def test_the_timeline_is_one_tab_stop_and_every_season_has_a_name(self):
        for name, s in self.st.items():
            self.assertEqual((len(s["tab0"]), s["stray"]), (1, 0), f"{name}: one control of the timeline is a Tab stop, the arrows reach the rest")
            self.assertEqual((s["named"], s["bars"]), (121, 121), f"{name}: every season is a button with a name")
        first = self.st["as it opens"]
        self.assertEqual(first["tab0"], [self.data[0]["k"] + ":name"])
        self.assertEqual(first["role"], "group")
        for word in ("Up and Down", "Left and Right", "Home and End", "Enter plans", "season table"):
            self.assertIn(word, first["label"], "the group says how its keys work")
        self.assertTrue(first["now"], "today's line is drawn once the script knows today")

    def test_up_and_down_move_between_franchises(self):
        keys = [f["k"] for f in self.data]
        self.assertEqual(self.st["focus on the timeline"]["focus"], keys[0] + ":name")
        self.assertEqual(self.st["ArrowDown"]["focus"], keys[1] + ":name")
        self.assertEqual(self.st["ArrowDown"]["say"], "", "a franchise's name needs no label")
        down, up = self.st["ArrowDown from a season"], self.st["ArrowUp from a season"]
        self.assertRegex(down["focus"], rf"^{keys[2]}:season \d+$", "Down from a season lands on a season of the next franchise")
        self.assertRegex(up["focus"], rf"^{keys[1]}:season \d+$")
        self.assertEqual(self.st["ArrowUp twice"]["focus"], keys[0] + ":name", "Up stops at the first franchise")
        self.assertEqual(self.st["End of the list of franchises"]["focus"], keys[-1] + ":name", "Down stops at the last franchise")

    def test_left_and_right_walk_the_seasons_and_say_each_one(self):
        f = self.data[1]
        say = lambda i: f"{f['a']} Season {f['s'][i][0]}: {f['s'][i][1]} episodes, premiered {said_date(f['s'][i][2])}"
        self.assertEqual((self.st["ArrowRight"]["focus"], self.st["ArrowRight"]["say"]), (f["k"] + ":season 1", say(0)))
        self.assertEqual((self.st["ArrowRight again"]["focus"], self.st["ArrowRight again"]["say"]), (f["k"] + ":season 2", say(1)))
        last = len(f["s"])
        self.assertEqual((self.st["End"]["focus"], self.st["End"]["say"]), (f"{f['k']}:season {last}", say(last - 1)))
        self.assertEqual(self.st["ArrowRight at the last season"]["focus"], f"{f['k']}:season {last}", "Right stops at the last season")
        self.assertEqual((self.st["Home"]["focus"], self.st["Home"]["say"]), (f["k"] + ":season 1", say(0)))
        self.assertEqual(self.st["Home, then ArrowLeft"]["focus"], f["k"] + ":name", "Left from the first season goes back to the franchise's name")
        self.assertEqual(self.st["Home, then ArrowLeft"]["say"], "")
        self.assertEqual(self.st["ArrowLeft on the name"]["focus"], f["k"] + ":name")

    def test_enter_and_space_plan_the_franchise_and_keep_the_focus(self):
        before, s = self.st["ArrowUp from a season"], self.st["Enter on a season"]
        f = self.data[1]
        self.assertEqual(before["name"], "The whole Housewives universe")
        self.assertEqual((s["name"], s["sel"], s["open"]), (f["n"], [f["k"]], 1))
        self.assertEqual(s["focus"], before["focus"], "the focus stays on the season the key was pressed on")
        self.assertIn(f"f={f['k']}&", s["url"])
        self.assertIn(f"k-{f['k']}", s["lit"], "the plan card is lit by the franchise's colour")
        self.assertRegex(s["live"], rf"^{re.escape(f['n'])}: \d+ episodes, [\d.,]+ hours\. You'd finish \w{{3}} \d+, 20\d\d\.$", "a screen reader hears the new plan")
        sp = self.st["Space on a season"]
        last = self.data[-1]
        self.assertEqual((sp["name"], sp["sel"], sp["focus"]), (last["n"], [last["k"]], last["k"] + ":season 1"))
        by_name = self.st["Enter on a franchise's name"]
        self.assertEqual((by_name["name"], by_name["sel"], by_name["focus"]), (self.by["rhoa"]["n"], ["rhoa"], "rhoa:name"))
        self.assertEqual(by_name["pressed"][0], "rhoa", "the chip above reads as picked too")

    def test_a_tap_on_a_season_says_which_one_it_is_and_plans_nothing(self):
        before, s = self.st["Enter on a franchise's name"], self.st["a season tapped"]
        bh = self.by["rhobh"]
        self.assertEqual(s["say"], f"RHOBH Season {bh['s'][0][0]}: {bh['s'][0][1]} episodes, premiered {said_date(bh['s'][0][2])}")
        self.assertEqual((s["name"], s["focus"]), (before["name"], "rhobh:season 1"))

    def test_the_planner_sends_no_event_and_the_fold_reports_its_own(self):
        for name, step in self.v.items():
            got = [e for e in step["events"] if e[0] != "seen"]
            self.assertEqual(got, [["section_open", {"id": "seasons"}]] if name == "the season table opened" else [], name)
        self.assertTrue(self.st["the season table opened"]["fold"])

    def test_the_choices_are_saved_and_written_into_the_address(self):
        s = self.st["Enter on a franchise's name"]
        self.assertEqual(json.loads(s["saved"]), {"f": "rhoa", "rec": True, "pace": 2, "nights": 5, "st": True})
        self.assertEqual(s["url"], "?f=rhoa&start=rec&pace=2&nights=5&time=stream")

    def test_a_saved_plan_opens_again_and_a_link_wins_over_it(self):
        seed = 'try{localStorage.setItem("hwg",JSON.stringify({f:"rhop",rec:false,pace:4,nights:3,st:false}))}catch(e){}\n  '
        s = json.loads(visit(WATCH, WATCH_ONE, seed + WATCH_HELP, real=False)["as it opens"]["note"])
        self.assertEqual((s["name"], s["pace"], s["nights"], s["sel"]), ("Potomac", "4", "3", ["rhop"]))
        self.assertEqual(s["pressed"], ["rhop", "p-one", "m-tv", "rhop"])
        self.assertEqual(s["url"], "?f=rhop&start=s1&pace=4&nights=3&time=tv")
        s = json.loads(visit(WATCH, WATCH_ONE, seed + WATCH_HELP, start="/?f=rhony&start=rec#plan", real=False)["as it opens"]["note"])
        self.assertEqual((s["name"], s["pace"], s["nights"]), ("New York City", "4", "3"), "the link names the franchise and the start; the pace is still the saved one")
        self.assertEqual(s["pressed"], ["rhony", "p-rec", "m-tv", "rhony"])
        self.assertEqual(s["url"], "?f=rhony&start=rec&pace=4&nights=3&time=tv#plan", "the #plan a franchise guide's button adds is kept")

    def test_a_link_that_names_nothing_real_opens_the_default_plan(self):
        s = json.loads(visit(WATCH, WATCH_ONE, WATCH_HELP, start="/?f=nope&pace=99&nights=0&start=x&time=y", real=False)["as it opens"]["note"])
        self.assertEqual((s["name"], s["pace"], s["nights"]), ("The whole Housewives universe", "2", "5"))
        self.assertEqual(s["url"], "?f=all&start=rec&pace=2&nights=5&time=stream")


WATCH_LOOK = RS + WATCH_HELP + r"""
  function look(){var s=JSON.parse(state()),c=d.querySelector(".ctl"),off=c.querySelector(".off");s.rs=rs;
    s.lab=Math.min.apply(null,[].map.call(d.querySelectorAll("#tl .tl-lab"),function(b){return b.getBoundingClientRect().height}));
    s.off=off?[off.textContent,off.getAttribute("role")]:null;s.dead=c.querySelectorAll("button:disabled,input:disabled").length;s.controls=c.querySelectorAll("button,input").length;
    s.when=q("#ticket [data-d0], #itin [data-d0]").textContent;return JSON.stringify(s)}
"""
WATCH_ADDR = r"""[
  ["as it opens", function(){}, look],
  ["a franchise chip", function(){q('#chips [data-k="rhoslc"]').click()}, look],
  ["From Season 1", function(){q("#p-one").click()}, look],
  ["TV slot", function(){q("#m-tv").click()}, look],
  ["4 a night", function(){var p=q("#pace");p.value="4";p.dispatchEvent(new Event("input",{bubbles:true}))}, look]
]"""
WATCH_LOOK_ONE = r"""[["as it opens", function(){}, look]]"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class WatchGuideAddressInABrowser(Site):
    """The address the planner writes (AN-02, AN-03), the links it is given (UX-10) and a visit with no network (UX-11)."""
    TAGS = "utm_source=reddit&utm_campaign=xmas&ref=ai"

    @classmethod
    def setUpClass(cls):
        cls.st = {k: json.loads(v["note"]) for k, v in visit(WATCH, WATCH_ADDR, WATCH_LOOK, start="/?" + cls.TAGS, real=False).items()}

    def one(self, start="/", before=""):
        return json.loads(visit(WATCH, WATCH_LOOK_ONE, before + WATCH_LOOK, start=start, real=False)["as it opens"]["note"])

    def test_each_choice_is_written_into_the_address_without_counting_a_page_view(self):
        """AN-02: Umami counts every history.replaceState as a page view, so each tap in the planner was one."""
        want = {"as it opens": "?f=all&start=rec&pace=2&nights=5&time=stream",
                "a franchise chip": "?f=rhoslc&start=rec&pace=2&nights=5&time=stream",
                "From Season 1": "?f=rhoslc&start=s1&pace=2&nights=5&time=stream",
                "TV slot": "?f=rhoslc&start=s1&pace=2&nights=5&time=tv",
                "4 a night": "?f=rhoslc&start=s1&pace=4&nights=5&time=tv"}
        for name, url in want.items():
            self.assertEqual(self.st[name]["url"], url + "&" + self.TAGS, name)
            self.assertEqual(self.st[name]["rs"], 0, f"{name}: the address was written past the analytics' wrapper")

    def test_a_campaign_tag_stays_in_the_address_and_out_of_the_saved_plan(self):
        """AN-03: the rewritten address dropped utm_* and ref, so a visit's campaign was lost."""
        self.assertTrue(self.st["as it opens"]["url"].endswith("&" + self.TAGS))
        self.assertEqual(json.loads(self.st["4 a night"]["saved"]), {"f": "rhoslc", "rec": False, "pace": 4, "nights": 5, "st": False})

    def test_a_franchise_s_name_on_the_timeline_is_a_44_px_target(self):
        """DES-14: the names were 34 px tall and stacked with no gap."""
        self.assertGreaterEqual(self.st["as it opens"]["lab"], 44)

    def test_odd_links_open_a_real_plan(self):
        """UX-10: ?f=constructor (any name every object has) broke the first drawing, 2.5 episodes a night was taken
        as it came, and ?f=RHONY fell back to every franchise."""
        default = "?f=all&start=rec&pace=2&nights=5&time=stream"
        for start in ("/?f=constructor", "/?f=__proto__", "/?f=toString&pace=2.5&nights=3.7", "/?f=hasOwnProperty&pace=1e0x&nights=-3"):
            s = self.one(start)
            self.assertEqual((s["url"], s["name"], s["pace"], s["nights"]), (default, "The whole Housewives universe", "2", "5"), start)
        s = self.one("/?f=RHONY&pace=3&nights=4")
        self.assertEqual((s["url"], s["name"], s["sel"]), ("?f=rhony&start=rec&pace=3&nights=4&time=stream", "New York City", ["rhony"]))
        seed = 'try{localStorage.setItem("hwg",JSON.stringify({f:"constructor",rec:true,pace:2.5,nights:"7",st:true}))}catch(e){}\n  '
        s = self.one(before=seed)
        self.assertEqual((s["url"], s["pace"], s["nights"]), ("?f=all&start=rec&pace=2&nights=7&time=stream", "2", "7"), "a saved plan is held to the same rules")

    def test_with_no_network_the_planner_says_so_and_its_controls_rest(self):
        """UX-11: offline, the controls did nothing and said nothing."""
        s = self.one(before=NO_NET)
        self.assertEqual(s["off"], ["You're offline. Open this page again when you're back online to change the plan.", "status"])
        self.assertEqual(s["dead"], s["controls"])
        self.assertGreater(s["controls"], 10)
        self.assertEqual(s["name"], "The whole Housewives universe", "the plan in the page stays")
        self.assertNotRegex(s["when"], r"^Nights? ", "its nights are still turned into dates")
        s = self.one(before=NO_DATA)
        self.assertEqual(s["off"], ["The planner couldn't load. Reload the page to try again.", "status"])
        self.assertIsNone(self.st["as it opens"]["off"], "online, nothing is said and nothing is turned off")
        self.assertEqual(self.st["as it opens"]["dead"], 0)

@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class ChristmasPicksOnAPhone(Site):
    """A pick's number stands in its card's top right corner. Until Dec 14, 2026 a long line ("New York City · Season 10,
    Episode 9") ran into it on a phone."""
    FRAME = """function(){if(top!==window)return;var f=d.getElementById("fr");if(f)f.remove();f=d.createElement("iframe");f.id="fr";f.style.cssText="width:%dpx;height:900px;border:0";f.src="/";d.body.appendChild(f)}"""
    READY = """function(){var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelector(".pick")&&f.contentWindow.innerWidth===%d&&f.contentWindow.getComputedStyle(D.querySelector(".pick .no")).position==="absolute")}"""
    MEASURE = """function(){var W=d.getElementById("fr").contentWindow,D=W.document;
      return JSON.stringify([].map.call(D.querySelectorAll(".pick"),function(p){var n=p.querySelector(".no").getBoundingClientRect(),s=p.querySelector(".k span"),g=D.createRange();g.selectNodeContents(s);
        var b=[].filter.call(g.getClientRects(),function(b){return b.bottom>n.top&&b.top<n.bottom});
        return [s.textContent,Math.round(n.left-Math.max.apply(null,b.map(function(b){return b.right}).concat(0)))]}))}"""

    def test_the_number_never_touches_the_line_beside_it(self):
        widths = (320, 375, 402, 440)
        plan = "[" + ",".join('["%d", %s, %s, %s]' % (w, self.FRAME % w, self.MEASURE, self.READY % w) for w in widths) + "]"
        got = draw.draw_extras(S["site"], "extras/watch/christmas/index.html", NOW, budget=12000, taps=draw.steps(plan))
        self.assertFalse(got.get("error"), got.get("error"))
        notes = draw.notes(got)
        for w in widths:
            picks = json.loads(notes[str(w)])
            self.assertEqual(len(picks), 8, w)
            for line, gap in picks:
                self.assertGreaterEqual(gap, 8, f"{w} px: {line} is {gap} px from its number")


XMAS_TAP = r"""[
  ["as it opens", function(){}, function(){return JSON.stringify([].map.call(d.querySelectorAll(".pick .pk.pko"),function(a){a.scrollIntoView({block:"center"});
    var r=a.getBoundingClientRect(),x=Math.round(r.left+r.width/2),t=null,b=null;
    for(var y=Math.floor(r.top)-12;y<=r.bottom+12;y++){var e=d.elementFromPoint(x,y),hit=e&&e.closest("a")===a;if(hit&&t===null)t=y;if(hit)b=y}
    return [a.closest("[data-facts]").querySelector('[data-fact="show"]').textContent,b-t+1]}))}],
  ["the first pick's Peacock pill", function(){q(".pick .pk.pko").click()}, null]
]"""


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class ChristmasPeacockInABrowser(Site):
    @classmethod
    def setUpClass(cls):
        cls.v = visit(XMAS, XMAS_TAP)
        cls.picks = json.loads(cls.v["as it opens"]["note"])

    def test_a_peacock_tap_says_which_episode_it_was_for(self):
        """AN-06: the tap was reported as the pill's own words, "Watch on Peacock", for all eight picks."""
        got = [e for e in self.v["the first pick's Peacock pill"]["events"] if e[0] != "seen"]
        self.assertEqual(got, [["peacock", {"show": self.picks[0][0], "area": "page", "night": ""}]])
        self.assertRegex(self.picks[0][0], r"^[A-Z][\w .]+ · Season \d+, Episode \d+$")

    def test_each_watch_pill_is_a_44_px_target(self):
        """DES-14: the source links under a pill took its bottom 5 px, so the pill took taps over 41 px only."""
        self.assertEqual(len(self.picks), self.page(XMAS).count('class="pk pko"'))   # a pick has a pill once its Peacock link is checked
        self.assertGreater(len(self.picks), 0)
        for line, hit in self.picks:
            self.assertGreaterEqual(hit, 44, line)

def _holiday_rows():
    with open(os.path.join(ROOT, "data", "extras", "editorial", "holiday.json"), encoding="utf-8") as f:
        return sorted(json.load(f)["episodes"], key=lambda r: r["playlistRank"])


def _drama_order(rows):
    """D-46: "Most good" is the drama score, ties by the Christmas score, then by the Christmas order; unscored rows last."""
    scored = [r for r in rows if r.get("dramaScore") is not None]
    return sorted(scored, key=lambda r: (-r["dramaScore"], -r["christmasScore"], r["playlistRank"])) + [r for r in rows if r.get("dramaScore") is None]


class ChristmasScores(Site):
    """D-46 (Brent, Dec 15, 2026): every scored episode says its Christmas and drama scores, out of 10, and the full
    list carries both for its switch. The switch is in the built page but hidden: without JavaScript the list stays in
    its Christmas order."""

    def test_every_row_carries_its_place_and_both_scores(self):
        rows, root = _holiday_rows(), dom.parse(self.page(XMAS))
        lis = [n for n in root.walk(False) if n.tag == "li" and n.inside("ol") is not None and "rank" in n.inside("ol").classes]
        self.assertEqual([li.get("data-r") for li in lis], [str(r["playlistRank"]) for r in rows], "the built list is in the Christmas order")
        num = lambda v: "" if v is None else (str(int(v)) if v == int(v) else str(v))
        for li, r in zip(lis, rows):
            self.assertEqual((li.get("data-x"), li.get("data-d")), (num(r.get("christmasScore")), num(r.get("dramaScore"))), r["episodeId"])

    def test_each_score_is_said_out_of_10_and_the_switch_waits_for_its_script(self):
        page, rows = self.page(XMAS), _holiday_rows()
        said = re.findall(r'<p class="sc"><span>Christmas <b>([\d.]+)</b><span class="sr"> out of 10</span><span aria-hidden="true">/10</span></span> · '
                          r'<span>Drama <b>([\d.]+)</b><span class="sr"> out of 10</span><span aria-hidden="true">/10</span></span></p>', page)
        picks = [r for r in rows if r.get("blurb")]
        self.assertEqual(len(said), len([r for r in rows if r.get("christmasScore") is not None]) + len(picks), "once in the list, and again on each pick")
        self.assertIn('<div class="seg sort" role="group" aria-label="Order the list" hidden>', page)
        self.assertIn('<button type="button" aria-pressed="true" data-k="x">Most Christmassy</button><button type="button" aria-pressed="false" data-k="d">Most good</button>', page)
        self.assertNotIn("data-track", page.split('class="seg sort"', 1)[1].split("</div>", 1)[0], "the switch adds no event: nothing new is counted")


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class ChristmasSwitchInABrowser(Site):
    ROWS = r"""function(){return JSON.stringify({shown:!d.querySelector(".sort").hidden,pressed:[].map.call(d.querySelectorAll(".sort button"),function(b){return b.getAttribute("aria-pressed")}),
      rows:[].map.call(d.querySelectorAll("ol.rank li"),function(li){return [li.getAttribute("data-r"),li.querySelector("b").textContent]})})}"""

    def test_most_good_reorders_the_rows_and_numbers_them_and_back(self):
        plan = ('[["as it opens", function(){}, %s], ["most good", function(){d.querySelector(\'.sort [data-k="d"]\').click()}, %s], '
                '["most christmassy", function(){d.querySelector(\'.sort [data-k="x"]\').click()}, %s]]') % (self.ROWS, self.ROWS, self.ROWS)
        steps = visit(XMAS, plan)
        rows = _holiday_rows()
        numbered = lambda rs: [[str(r["playlistRank"]), str(i)] for i, r in enumerate(rs, 1)]
        first, good, back = (json.loads(steps[k]["note"]) for k in ("as it opens", "most good", "most christmassy"))
        self.assertTrue(first["shown"], "the script shows the switch")
        self.assertEqual(first["pressed"], ["true", "false"])
        self.assertEqual(first["rows"], numbered(rows))
        self.assertEqual(good["pressed"], ["false", "true"])
        self.assertEqual(good["rows"], numbered(_drama_order(rows)), "drama first, ties by Christmas, the New Year's and Lunar New Year rows last")
        self.assertEqual(back["rows"], numbered(rows))
        self.assertEqual(back["pressed"], ["true", "false"])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class HubInABrowser(Site):
    def test_the_season_banner_shows_in_december_and_the_page_sends_nothing_by_itself(self):
        plan = r"""[["as it opens", function(){}, function(){var b=d.querySelector(".banner");return JSON.stringify({banner:!!b&&!b.hidden&&b.offsetParent!==null,text:b?b.textContent:""})}]]"""
        step = visit(HUB, plan)["as it opens"]
        s = json.loads(step["note"])
        self.assertTrue(s["banner"], "Dec 8 is inside the holiday season")
        self.assertIn("Christmas", s["text"])
        self.assertEqual([e for e in step["events"] if e[0] not in ("seen",)], [])


class OnlyAnExceptionWearsAStatus(unittest.TestCase):
    """Brent, Dec 16: "Confirmed" on every trip and stop read like our own checklist. The Trip Atlas card says a status
    only for what is not confirmed, and a stop no longer says how exactly it is pinned."""

    def test_the_trip_card_keeps_quiet_about_what_is_confirmed(self):
        js = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "ui", "trips.js"), encoding="utf-8").read()
        self.assertIn('if (s === "confirmed") return "";', js, "a confirmed trip or stop wears no pill")
        self.assertIn('t.status === "confirmed" ? "" : \'<p class="meta"><span>Trip status</span>\'', js, "the Trip status line is for exceptions")
        for words in ("Pinned at town level", "Pinned at region level", "Venue pin"):
            self.assertNotIn(words, js)
        for label in ("Title only", "Unconfirmed"):
            self.assertIn(label, js, "what is not confirmed still says so")


if __name__ == "__main__":
    unittest.main()
