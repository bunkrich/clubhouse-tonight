"""The shared design files under src/ui/ and what the build makes of them in /assets/ (Phase 1 item 5, Phase 2).

What these tests hold:
- every colour written in DESIGN.md's token table is the value in src/ui/tokens.css, in light and in dark
- every show's neon colour and icon in src/render/looks.json is well formed, and the builders and the check read it the same way
- the stylesheets and the scripts are well formed, and the scripts ask only for what the site allows
- /assets/ is exactly what src/build/assets.js makes from the sources, and nobody can open the sources on the site
- only pages v2 builds load /assets/ (the homepage, from Phase 2)
"""
import glob
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.checks import netlify_rules as nr, output  # noqa: E402

UI = os.path.join(ROOT, "src", "ui")
HEXC = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def table_rows():
    """DESIGN.md section 2 as [(token names, light cell, dark cell)]."""
    text = read(os.path.join(ROOT, "DESIGN.md"))
    part = text[text.index("## 2. Tokens"):text.index("**Show colours.**")]
    rows = []
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 4 and cells[0].startswith("`--"):
            names = []
            for n in re.findall(r"`--([\w/-]+)`", cells[0]):
                if n == "mesh1/2/3":
                    names += ["mesh1", "mesh2", "mesh3"]
                else:
                    names.append(n)
            rows.append((names, cells[1], cells[2]))
    return rows


def pieces(cell):
    """A table cell split into one piece per token: "`#a`, `#b` → `#c`" gives three."""
    return [p.strip() for p in re.split(r"→|/| on |,", cell.replace("cubic-bezier(.2,.8,.2,1)", "curve"))]


class Tokens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.light, cls.dark, cls.hol_light, cls.hol_dark = output.tokens(ROOT)

    def test_the_design_rulebook_and_the_tokens_agree(self):
        rows = table_rows()
        self.assertGreaterEqual(len(rows), 24, "DESIGN.md's token table could not be read")
        checked = 0
        for names, light_cell, dark_cell in rows:
            for theme, cell, have in (("light", light_cell, self.light), ("dark", dark_cell, self.dark)):
                if cell.startswith("same"):
                    for n in names:
                        with self.subTest(token=n, theme=theme):
                            self.assertEqual(self.dark[n], self.light[n], f"DESIGN.md says --{n} is the same in dark")
                            checked += 1
                    continue
                parts = pieces(cell)
                if len(parts) != len(names):
                    continue   # a cell written in words ("violet 11% / 22%"): nothing exact to compare
                for n, part in zip(names, parts):
                    want = HEXC.search(part)
                    if want:
                        with self.subTest(token=n, theme=theme):
                            self.assertEqual(have[n].lower(), want.group(0).lower(), f"DESIGN.md gives --{n} as {want.group(0)} in {theme}")
                            checked += 1
        self.assertGreaterEqual(checked, 50, "too few values were compared; the table's layout may have changed")

    def test_the_few_tokens_the_table_gives_in_words(self):
        self.assertEqual(self.light["card"], "rgba(255,255,255,.74)")       # "white 74%"
        self.assertEqual(self.dark["card"], "rgba(26,20,54,.56)")
        self.assertEqual(self.light["r"], "22px")
        self.assertEqual(self.light["ease"], "cubic-bezier(.2,.8,.2,1)")
        self.assertEqual(self.light["edge"], "max(16px,4vw)")

    # Retired on Dec 11, 2026 with Brent's yes (D-30): test_they_are_the_approved_mockups_tokens_unchanged held this file
    # to the Phase D mockups' tokens (v2-design/ui.css). Afterglow replaces those colours, so the tokens are held to
    # DESIGN.md's table alone (the test above), and the mockups stay as history until cutover. What takes its place:
    def test_the_afterglow_canvas_colours_are_the_tokens(self):
        """The colours Brent picked on the Afterglow canvas (its rules doc, "Colours"), written out once more here."""
        for theme, have, want in (
                ("light", self.light, {"bg": "#f1ecff", "ink": "#1a1033", "mute": "#574c78", "faint": "#5f5585", "time": "#1a1033"}),
                ("dark", self.dark, {"bg": "#08051c", "ink": "#f8f5ff", "mute": "#d6cfea", "faint": "#a79fc4", "time": "#f8f5ff",
                                     "accent": "#ff5fb8", "accent2": "#b18cff", "fill1": "#5cc8ff", "fill2": "#a78bfa"})):
            for name, value in want.items():
                with self.subTest(token=name, theme=theme):
                    self.assertEqual(have[name], value)
        for have in (self.light, self.dark):                       # Peacock gold is one gradient in both themes
            self.assertEqual((have["g1"], have["g2"]), ("#ffd257", "#ffb020"))

    def test_the_one_rule_that_turns_a_shows_neon_colour_on(self):
        css = re.sub(r"/\*.*?\*/", "", read(os.path.join(UI, "tokens.css")), flags=re.S)
        self.assertEqual(css.count("--n1"), 4, "the neon colour is read in one place: the last rule of tokens.css")
        self.assertTrue(css.rstrip().endswith('@media (prefers-color-scheme:dark){[style*="--n1"]{--c1:var(--n1)!important}.lit[style*="--n1"]{--mesh1:var(--n1)!important}}'))
        for f in glob.glob(os.path.join(UI, "*.css")):
            if not f.endswith("tokens.css"):
                self.assertNotIn("--n1", read(f), f"{os.path.basename(f)}: a component reads --c1, never --n1")

    def test_no_light_dark_function(self):
        for f in glob.glob(os.path.join(UI, "*.css")):
            self.assertNotIn("light-dark(", re.sub(r"/\*.*?\*/", "", read(f), flags=re.S), f"{os.path.basename(f)}: light-dark() needs Safari 17.5+ (DESIGN.md section 2)")

    def test_every_token_a_stylesheet_uses_is_defined(self):
        known = set(self.light) | {"c1", "c2", "n1", "mx", "my", "barH", "w", "h", "t", "a1", "a2", "b1", "b2", "ring", "mr", "lt1", "lt2", "dk1", "dk2", "bl", "bk", "mi", "i"}   # set per component or by the script (D-44: --mi is the menu's one drawing of line icons, in kit.css, which Extras pages draw their icons from too, and --i an icon's place in it, set in the link's or icon's style; D-43: --bl and --bk are how strong the top of a show's page is, for a show with its own; step 7: --lt1, --lt2, --dk1 and --dk2 carry the Tonight card's colours to the page light; Phase 4A: --w and --h size a bar; 4B: --t is where today falls on the Watch guide's timeline; Afterglow: --n1 is a show's neon colour; step 3: --a1, --a2, --b1, --b2 and --ring are the Tonight card's show colours, set in its style)
        for f in glob.glob(os.path.join(UI, "*.css")):
            css = read(f)
            own = set(re.findall(r"@property\s+--([\w-]+)", css))   # a property the stylesheet registers itself (the Peacock button's --spin)
            own |= set(re.findall(r"[{;]\s*--([\w-]+)\s*:", re.sub(r"/\*.*?\*/", "", css, flags=re.S)))   # or gives a value itself (Phase 4A: the map's sea, land and coast in extras.css)
            used = set(re.findall(r"var\(--([\w-]+)", css))
            self.assertFalse(used - known - own, f"{os.path.basename(f)} uses a token that tokens.css does not define")

    def test_the_properties_a_script_sets_are_the_ones_the_styles_expect(self):
        set_by_script = set(re.findall(r'style\.setProperty\("--([\w-]+)"', read(os.path.join(UI, "site.js")) + read(os.path.join(UI, "home.js"))))
        self.assertEqual(set_by_script, {"barH", "mx", "my", "mr", "lt1", "lt2", "dk1", "dk2"})   # --mr: how far More is from the right edge, so its sheet drops under it (Afterglow step 4); --lt1 to --dk2: the Tonight card's colours on the page light (step 7)
        css = "".join(read(f) for f in glob.glob(os.path.join(UI, "*.css")))
        for name in set_by_script:
            self.assertIn(f"var(--{name}", css, f"--{name} is set by the script and used by no style")

    def test_dark_changes_only_tokens_light_has(self):
        css = re.sub(r"/\*.*?\*/", "", read(os.path.join(UI, "tokens.css")), flags=re.S)
        dark_only = re.findall(r":root\{([^}]*)\}", css)[1]
        for name in re.findall(r"--([\w-]+):", dark_only):
            self.assertIn(name, self.light)


def top_level(css):
    """A stylesheet's top-level rules, as the text before each one's first brace."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, depth, start = [], 0, 0
    for i, ch in enumerate(css):
        if ch == "{":
            if depth == 0:
                out.append(css[start:i].strip())
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                start = i + 1
    return out


SCRIPTS = ("site.js", "home.js", "show.js")
STORAGE = {"localStorage": {"umami.disabled", "ctView", "bravoOpen"},   # the owner's opt-out, the view you chose, the sections you opened
           "sessionStorage": {"ctReloadFor", "ctSwFor"}}                # "already reloaded for this build", so a reload never loops


class WellFormed(unittest.TestCase):
    def test_braces_balance_in_each_stylesheet(self):
        for f in glob.glob(os.path.join(UI, "*.css")) + [os.path.join(ROOT, "assets", "site.css")]:
            css = re.sub(r"/\*.*?\*/", "", read(f), flags=re.S)
            self.assertEqual(css.count("{"), css.count("}"), os.path.basename(f))
            self.assertGreater(css.count("{"), 3)

    def test_the_scripts_parse(self):
        for name in SCRIPTS + ("../render/schedule.js", "../sw/sw.js", "../build/home.js", "../build/shows.js", "../build/page.js", "../build/assets.js"):
            r = subprocess.run(["node", "--check", os.path.join(UI, name)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_the_scripts_ask_only_for_what_the_site_allows(self):
        """Phase 1's script talked to nobody. Phase 2's may: read /version.txt (is there a newer build?), register
        /sw.js, load the two analytics scripts on the live hostname, and remember five small things on the device.
        Anything beyond that list fails here, so a new request or a new stored value is a decision, not a side effect."""
        for name in SCRIPTS:
            code = read(os.path.join(UI, name))
            for banned in ("XMLHttpRequest", "document.cookie", "import(", "eval(", "sendBeacon", "WebSocket", "indexedDB", "new Function"):
                self.assertNotIn(banned, code, name)
            self.assertEqual(set(re.findall(r"\bfetch\(\s*([^,)]+)", code)), {'"/version.txt"'} if name == "site.js" else set(), name)
            for store, allowed in STORAGE.items():
                keys = set(re.findall(r"\b%s\.\w+\(\s*\"([^\"]+)\"" % store, code))
                self.assertLessEqual(keys, allowed, f"{name} keeps something new in {store}")
                self.assertEqual(len(re.findall(r"\b%s\." % store, code)), len(re.findall(r"\b%s\.\w+\(\s*\"" % store, code)), f"{name}: a {store} key that is not written out")
        render = read(os.path.join(ROOT, "src", "render", "schedule.js"))
        for banned in ("fetch(", "localStorage", "sessionStorage", "document.", "window.", "Date.now", "new Date()"):
            self.assertNotIn(banned, render, "the shared render code runs in the build too: it reads no clock, no page and no storage")

    def test_a_broken_script_would_be_caught(self):
        r = subprocess.run(["node", "--check", "-"], input=read(os.path.join(UI, "site.js")).replace("})();", "}();", 1) + "\n(", capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)

    def test_the_two_reduce_rules_come_last(self):
        """Motion and glass are switched off by the last two rules a browser reads, so nothing after them can switch
        them back on. They live in motion.css, which is the last file in the built stylesheet."""
        for f in (os.path.join(UI, "motion.css"), os.path.join(ROOT, "assets", "site.css")):
            rules = top_level(read(f))
            self.assertEqual(re.sub(r"\s+", "", rules[-2]), "@media(prefers-reduced-motion:reduce)", os.path.basename(f))
            self.assertEqual(re.sub(r"\s+", "", rules[-1]), "@media(prefers-reduced-transparency:reduce)", os.path.basename(f))
        order = subprocess.run(["node", "-e", 'console.log(JSON.stringify(require(process.argv[1]).CSS))', os.path.join(ROOT, "src", "build", "assets.js")],
                               capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(order.stdout), ["ui/tokens.css", "ui/base.css", "ui/kit.css", "ui/schedule.css", "ui/motion.css"])


class Built(unittest.TestCase):
    """/assets/ is build output: what src/build/assets.js makes from the sources, and nothing else."""

    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", "-e", 'console.log(JSON.stringify(require(process.argv[1]).build()))', os.path.join(ROOT, "src", "build", "assets.js")],
                           capture_output=True, text=True, check=True)
        cls.fresh = json.loads(r.stdout)

    def test_the_committed_files_are_what_the_sources_build(self):
        self.assertEqual(sorted(os.listdir(os.path.join(ROOT, "assets"))), sorted(self.fresh), "a file in assets/ that the build does not make, or one it makes that is missing")
        for name, text in self.fresh.items():
            self.assertEqual(read(os.path.join(ROOT, "assets", name)), text, f"assets/{name} was edited by hand or is out of date: run python3 build.py")

    def test_what_ships_is_the_tested_code_without_its_comments(self):
        """The build drops blank lines, indentation and comments that fill whole lines, and rewrites nothing else.
        Worked out again here in Python, line by line, and compared with what Node wrote."""
        def stripped(text):
            out, block = [], False
            for raw in text.split("\n"):
                l = raw.strip()
                if block:
                    block = not l.endswith("*/")
                    continue
                if not l or l.startswith("//"):
                    continue
                if l.startswith("/*"):
                    block = not l.endswith("*/")
                    continue
                out.append(l)
            return "\n".join(out) + "\n"
        for name, sources in (("site.js", ["ui/site.js"]), ("home.js", ["render/schedule.js", "ui/home.js"]), ("show.js", ["ui/show.js"])):
            want = "".join(stripped(read(os.path.join(ROOT, "src", f))) for f in sources)
            self.assertGreater(len(want), 1200)
            if name == "home.js":   # the homepage's own script also loses the spaces the language doesn't need (D-55)
                self.assertEqual(self.fresh[name].replace(" ", ""), want.replace(" ", ""), "only spaces may go")
                self.same_program(want, self.fresh[name])
            else:
                self.assertEqual(self.fresh[name], want, name)

    def same_program(self, a, b):
        """Both texts parse to one and the same program: every string, template, pattern and operator alike. The parser is the one
        inside Node, so nothing is installed."""
        js = """const p = require("internal/deps/acorn/acorn/dist/acorn"), [a, b] = JSON.parse(require("fs").readFileSync(0, "utf8"));
          const tree = s => JSON.stringify(p.parse(s, { ecmaVersion: "latest" }), (k, v) => k === "start" || k === "end" ? undefined : v);
          process.stdout.write(String(tree(a) === tree(b)));"""
        r = subprocess.run(["node", "--expose-internals", "-e", js], input=json.dumps([a, b]), capture_output=True, text=True, timeout=60)
        self.assertEqual((r.returncode, r.stdout), (0, "true"), r.stderr[-400:])

    def test_a_space_lost_from_a_string_is_caught(self):
        with self.assertRaises(AssertionError):
            self.same_program('x = "a b";', 'x = "ab";')
        self.same_program("x = a + b;", "x=a+b;")

    def test_the_stylesheet_keeps_every_rule(self):
        """Comments and spacing go; every rule and every value stays, in the same order."""
        src = "".join(read(os.path.join(ROOT, "src", f)) + "\n" for f in ("ui/tokens.css", "ui/base.css", "ui/kit.css", "ui/schedule.css", "ui/motion.css"))
        bare = lambda css: re.sub(r"\s+", "", re.sub(r"/\*.*?\*/", "", css, flags=re.S)).replace(";}", "}")
        self.assertEqual(bare(self.fresh["site.css"]), bare(src))
        self.assertEqual(len(top_level(self.fresh["site.css"])), len(top_level(src)))
        self.assertNotIn("/*", self.fresh["site.css"])


class NothingIsDrawnOffTheScreen(unittest.TestCase):
    """D-42. The skip link waits 999 px to the left until the keyboard reaches it. Its rule was ".skip", and the holiday schedule's lines
    for a show with no new episode are class "skip" too (holiday.py's word for them), so from Phase 3A to this pass those lines were
    in the page and nobody could see them."""

    def test_the_rule_is_the_skip_links_alone(self):
        for f in glob.glob(os.path.join(UI, "*.css")) + glob.glob(os.path.join(ROOT, "src", "pages", "**", "*.css"), recursive=True):
            css = re.sub(r"/\*.*?\*/", "", read(f), flags=re.S)
            for sel in re.findall(r"([^{}]+)\{[^{}]*left:-\d{3,}px", css):
                self.assertIn(sel.strip(), ("a.skip", ".hp"), "%s moves %r off the screen: only the skip link and the contact form's trap may be" % (os.path.basename(f), sel.strip()))

    def test_the_holiday_pages_quiet_lines_are_not_skip_links(self):
        page = read(os.path.join(ROOT, "holiday-schedule.html"))
        self.assertEqual(len(re.findall(r'<a class="skip"', page)), 1)
        self.assertNotRegex(page, r'<a class="[^"]*\bhrow\b')


class WhoUsesThem(unittest.TestCase):
    """Phase 2: the homepage is the first page on the shared files. Phase 3A: the show pages, /wwhl and
    /holiday-schedule join it. A page that is not on the list of pages v2 builds (none is left since Phase 4B) does
    not load them."""

    def test_only_pages_v2_builds_load_the_shared_files(self):
        cfg = nr.load(ROOT)
        for path in output.public_files(ROOT, cfg):
            if path.endswith((".html", ".js", ".css")) and not path.startswith(("v2-design/", "assets/")):
                text = read(os.path.join(ROOT, path))
                self.assertNotIn("src/ui", text, path)
                if path not in output.migrated(ROOT) and path != "sw.js":
                    self.assertNotIn("/assets/", text, f"{path} is still built by v1 and must not depend on v2's files")

    def test_only_the_homepage_loads_its_own_stylesheet(self):
        """Afterglow step 4: what only the homepage draws is in /assets/home.css. Before that it sat in the shared
        stylesheet, where the show row's .row, the season pill's .sp and the timeline's .tl restyled the contact form, Trip
        Atlas, the Watch guide, RHOBH season 1 and the beta page, which use those names for parts of their own."""
        cfg = nr.load(ROOT)
        for path in output.public_files(ROOT, cfg):
            if path.endswith(".html") and path != "index.html" and not path.startswith("v2-design/"):
                self.assertNotIn("/assets/home.css", read(os.path.join(ROOT, path)), path)
        shared = read(os.path.join(ROOT, "assets", "site.css"))
        for name in ("row", "sp", "tl", "day", "dt", "panel", "strip", "lu", "prem", "cal"):
            self.assertIsNone(re.search(r"\.%s(?![\w-])" % name, shared), f".{name} is the homepage's: the shared stylesheet must not style it")
        self.assertRegex(read(os.path.join(ROOT, "assets", "home.css")), r"(?:^|})\.row\{")

    def test_the_homepage_loads_each_of_them_once_with_the_build_id(self):
        home, build = read(os.path.join(ROOT, "index.html")), read(os.path.join(ROOT, "version.txt")).strip()
        self.assertEqual(re.findall(r'(?:href|src)="(/assets/[^"]+)"', home),
                         [f"/assets/site.css?v={build}", f"/assets/home.css?v={build}", f"/assets/site.js?v={build}", f"/assets/home.js?v={build}"])
        self.assertNotIn("<style>", home.split("<noscript>")[0], "the page's styles live in the shared stylesheet, not in the page")
        self.assertEqual(len(re.findall(r"<script\b(?![^>]*\bsrc=)(?![^>]*type=\"(?:application/ld\+json|application/json|speculationrules)\")", home)), 0,
                         "the homepage runs no inline script: its code is in the two shared files")

    def test_the_site_does_not_serve_the_sources(self):
        cfg = nr.load(ROOT)
        for folder in ("ui", "render", "pages", "build", "sw", "checks", "data"):
            for name in sorted(os.listdir(os.path.join(ROOT, "src", folder))):
                self.assertTrue(nr.blocked(cfg, f"/src/{folder}/{name}"), f"/src/{folder}/{name} must answer 404")

    def test_the_built_files_are_public(self):
        cfg = nr.load(ROOT)
        for name in os.listdir(os.path.join(ROOT, "assets")):
            self.assertTrue(nr.is_public(cfg, "assets/" + name))
            self.assertTrue(output.public_by_design("assets/" + name))


if __name__ == "__main__":
    unittest.main()
