"""The show pages and the WWHL page in Afterglow (step 6, D-36). DESIGN.md 4.7 is the rule; this file holds the pages to it.

    python3 -m unittest tests.test_show_tiles

The plan's rules for step 6: the top of a show page is open, with no bubble, and a band of the show's colour and its
icon pattern runs behind the header. The next-episode date sits in a 66px square tile. Coming Up and the season so far
use one tile build. The top bar has a dark fade behind it and the logo word a lighter pink to lilac (#ffb6e0 to
#dccbff): without both, the logo word measured as low as 2.3 to 1 on the band. WWHL is the same build in cyan, and a
late-night airing reads "Late night · airs Mon 3:00 AM ET". Section headings are plain text. Watch on an aired tile is
22px tall with 10.5px words and a 44px tap area. The play triangle is Watch's alone (D-34).

It reads the built pages, so run python3 build.py first (the build runs every test in its own copy).
"""
import glob
import importlib
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.checks import output as O  # noqa: E402

CSS = os.path.join(ROOT, "src", "ui", "showpage.css")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def rule(css, selector):
    """The declarations of the first rule whose selector list is exactly `selector`."""
    m = re.search(r"(?:^|[}\s])" + re.escape(selector) + r"\{([^}]*)\}", css)
    if not m:
        raise AssertionError("showpage.css has no rule for %s" % selector)
    return m.group(1)


def px(decls, prop):
    m = re.search(r"(?:^|;)" + re.escape(prop) + r":(-?[\d.]+)px", decls)
    return float(m.group(1)) if m else None


def show_pages():
    slugs = [s for s in json.loads(read("showpages.json"))]
    return {s: read(s + ".html") for s in slugs}


class TheBuiltPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = show_pages()

    def test_every_show_page_and_wwhl_is_built(self):
        self.assertIn("wwhl", self.pages)
        self.assertGreater(len(self.pages), 2)

    def test_only_show_pages_load_the_show_page_styles(self):
        for slug, html in self.pages.items():
            self.assertIn('href="/assets/showpage.css?v=', html, slug)
            self.assertIn('class="lit showpg"', html, slug)
        hol = read("holiday-schedule.html")   # the holiday page loads it too, for its open top (polish pass, D-40)
        self.assertIn('href="/assets/showpage.css?v=', hol)
        self.assertIn('<body class="holiday showpg"', hol)
        for f in ["index.html", "premieres.html", "about.html", "developers.html", "widget.html", "404.html", "me.html"] + \
                glob.glob(os.path.join(ROOT, "extras", "**", "index.html"), recursive=True):
            self.assertNotIn("showpage.css", read(f), f)

    def test_the_top_is_open_with_a_band_of_seven_icons(self):
        for slug, html in self.pages.items():
            top = html[html.index('<main id="main">'):html.index('<div class="wrap cols">')]
            self.assertNotIn("badge", top, slug + ": the top has no show tile any more")
            self.assertNotIn("card", top, slug + ": the top is not in a bubble")
            band = re.search(r'<div class="band" aria-hidden="true">(.*?)</div>', html)
            self.assertTrue(band, slug)
            self.assertEqual(band.group(1).count('<use href="#pi"/>'), 7, slug)
            self.assertIn('<symbol id="pi" viewBox="0 0 24 24">', band.group(1), slug)
            self.assertLess(html.index('class="band"'), html.index('<header'), slug + ": the band runs behind the header")

    def test_the_holiday_page_has_the_open_top_with_a_tree(self):
        """Brent, polish pass (D-40), "Top only": the holiday page has the show pages' open top, a festive red band with a
        tree drawn in it, and the title with no badge. Its night cards stay as they were."""
        html = read("holiday-schedule.html")
        top = html[html.index('<main id="main">'):html.index('<div class="wrap cols">')]
        self.assertNotIn("badge", top)
        self.assertNotIn("card", top)
        self.assertIn('<div class="hero"><h1 class="title" data-fact="h1">', top)
        band = re.search(r'<div class="band" aria-hidden="true">(.*?)</div>', html)
        self.assertTrue(band)
        self.assertEqual(band.group(1).count('<use href="#pi"/>'), 7)
        self.assertIn('<path d="%s"/>' % json.loads(read("src", "render", "looks.json"))["icons"]["tree"], band.group(1))
        self.assertLess(html.index('class="band"'), html.index('<header'))
        self.assertRegex(html, r'<body class="holiday showpg" data-show="holiday" style="--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6}">')
        self.assertIn('<article class="pad card"', html, "the night cards are the same build as before")

    def test_the_next_card_has_a_date_tile_that_matches_its_date(self):
        seen = 0
        for slug, html in self.pages.items():
            for m in re.finditer(r'<article class="next card"[^>]*data-key="(\d{4})-(\d\d)-(\d\d)[^"]*"[^>]*>(.*?)</article>', html):
                y, mo, d, body = m.groups()
                t = re.search(r'<i class="dt" aria-hidden="true" data-w="(\w+)" data-m="(\w+)"><b data-d="(\d+)"></b></i>', body)
                self.assertTrue(t, slug)
                self.assertEqual(t.group(3), str(int(d)), slug)
                self.assertEqual(t.group(2), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][int(mo) - 1], slug)
                when = re.search(r'data-fact="when">(.*?)</p>', body).group(1)
                if when.startswith("Tonight · "):
                    # an airing on the day the page is built keeps its word, which says the date for every reader (whenOn() in src/build/shows.js)
                    self.assertNotIn('class="sr"', when, slug)
                    seen += 1
                    continue
                self.assertIn('<span class="sr">%s, %s %s · </span>' % (t.group(1), t.group(2), int(d)), when,
                              slug + ": the card's line still says the date in full, for screen readers")
                seen += 1
        self.assertGreater(seen, 0)

    def test_sections_have_plain_headings_outside_their_cards(self):
        for slug, html in self.pages.items():
            for m in re.finditer(r'<section class="blk[^"]*" data-facts="[^"]+"[^>]*>(.{0,200})', html):
                self.assertTrue(m.group(1).startswith('<h2 class="sh" data-fact="h2">'), slug)
            self.assertNotIn('<section class="pad card', html, slug)

    def test_lists_are_one_tile_build(self):
        seen = 0
        for slug, html in self.pages.items():           # a page may have no list yet (a show between seasons)
            tiles = re.findall(r'<div class="ep dr( un)?( gf)?" data-facts="ep"', html)
            self.assertEqual(len(tiles), html.count('data-facts="ep"'), slug)
            self.assertEqual(len([t for t in tiles if t[1]]), len(tiles) if slug == "wwhl" else 0, slug + ": guests first on WWHL's page, and only there (D-42)")
            seen += len(tiles)
        self.assertGreater(seen, 0)

    def test_wwhl_puts_the_guests_first_and_the_number_in_a_pill(self):
        """D-42: who is on is the first thing a tile says, then when, then "Episode 203" in the season pill's look."""
        html = self.pages["wwhl"]
        tiles = re.findall(r'<div class="ep dr(?: un)? gf" data-facts="ep".*?(?=<div class="ep |</section>|</details>)', html, re.S)
        self.assertGreater(len(tiles), 5)
        numbered = 0
        for t in tiles:
            who, when = t.index('data-fact="title"'), re.search(r'data-fact="(?:when|time|air)"', t)
            self.assertTrue(when is None or who < when.start(), "the guests come first: " + t[:160])
            n = re.search(r'<span class="spl">(Episode \d+)</span>', t)
            if "Episode " in re.sub(r"<[^>]+>", " ", t):
                self.assertTrue(n, "the number is a pill: " + t[:200])
                numbered += 1
        self.assertGreater(numbered, 0)

    def test_the_play_triangle_is_watchs_alone(self):
        for slug, html in self.pages.items():
            for a in re.findall(r'<a class="pk[^"]*"[^>]*>.*?</a>', html):
                self.assertEqual("<svg" in a, "Watch on Peacock" in a, slug + ": " + a[:120])

    def test_wwhl_late_nights_read_late_night(self):
        html = self.pages["wwhl"]
        self.assertNotRegex(html, r"Late (Mon|Tue|Wed|Thu|Fri|Sat|Sun) · airs")
        self.assertNotIn("late night, airs", html.replace('class="sr"', ""))
        if "airs " in html:
            self.assertIn("Late night · airs ", html)


def BuiltPages():
    """Every page with the open top: the shows', WWHL's and the holiday schedule."""
    return {f[:-5]: t for f in sorted(os.listdir(ROOT)) if f.endswith(".html") for t in [read(f)] if 'showpg' in t[t.index("<body"):t.index("<body") + 400]}


class TheStyles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.css = re.sub(r"/\*.*?\*/", "", read("src", "ui", "showpage.css"), flags=re.S)

    def test_the_date_tile_is_66px_square(self):
        d = rule(self.css, ".dt")
        self.assertEqual(px(d, "width"), 66)
        self.assertEqual(px(d, "height"), 66)
        self.assertIn("grid-template-columns:66px", rule(self.css, ".nt"))

    def test_watch_on_an_aired_tile_is_22px_with_a_44px_tap_area(self):
        d = rule(self.css, ".ep.dr .pk")
        self.assertEqual(px(d, "min-height"), 22)
        self.assertEqual(px(d, "font-size"), 10.5)
        inset = re.search(r"\.ep\.dr \.pk::after\{inset:-(\d+)px 0\}", self.css)
        self.assertTrue(inset)
        self.assertEqual(22 - 2 + 2 * int(inset.group(1)), 44, "the ::after is placed inside the pill's 1 px edge (D-42)")

    def test_the_date_is_centred_in_its_column(self):
        d = rule(self.css, ".ep .d")
        self.assertIn("text-align:center", d)
        self.assertIn("align-self:center", d)

    def test_section_headings_have_no_colour_bar(self):
        d = rule(self.css, ".sh")
        self.assertNotIn("border", d)
        self.assertNotIn("background", d)
        self.assertNotIn(".sh::before", self.css)

    def test_the_logo_word_and_the_bar_over_the_band(self):
        """D-42: the strip behind the status bar, the top bar and the band's start are one colour, with no line between them."""
        self.assertIn("--top:color-mix(in srgb,var(--c1) var(--bd1),var(--bg))", rule(self.css, ".showpg"))
        self.assertIn("background-color:var(--top)", rule(self.css, ".showpg .bar"), "solid: Safari paints the strip from the bar's own colour (D-43)")
        self.assertIn(".showpg .bar::before{display:none}", self.css, "and no glass over it")
        self.assertIn("background:linear-gradient(180deg,var(--top) var(--bh),", rule(self.css, ".band"))
        self.assertRegex(self.css, r"\.showpg \.bar\{[^}]*border[^}]*(0|none|transparent)", "no hairline under the bar")
        for colours in ("#8c0c55,#4a25b5", "#ffc9e8,#e4d7ff"):
            self.assertIn("linear-gradient(95deg,%s)" % colours, self.css)

    def test_the_browser_is_told_the_same_colour(self):
        """theme-color is what Safari paints above the page: --top, worked out at build time because a meta tag cannot read a token."""
        mix = lambda c, bg, k: "#" + "".join("%02x" % int(int(c[i:i + 2], 16) * k + int(bg[i:i + 2], 16) * (1 - k) + .5) for i in (1, 3, 5))
        for slug, html in list(BuiltPages().items()):
            body = re.search(r"<body[^>]*>", html).group(0)
            if "showpg" not in body:
                continue
            c1 = re.search(r"--c1:(#[0-9a-f]{6})", body).group(1)
            neon = (re.search(r"--n1:(#[0-9a-f]{6})", body) or re.search(r"--c1:(#[0-9a-f]{6})", body)).group(1)
            own = re.search(r";--bl:(\d+)%;--bk:(\d+)%", body)      # a show whose colour turns to mud at the usual strength has its own (D-43)
            kl, kd = (int(own.group(1)) / 100, int(own.group(2)) / 100) if own else (.22, .32)
            for theme, c, bg, k in (("light", c1, "#f1ecff", kl), ("dark", neon, "#08051c", kd)):
                told = re.search(r'<meta name="theme-color" content="(#[0-9a-f]{6})" media="\(prefers-color-scheme: %s\)">' % theme, html).group(1)
                want = mix(c, bg, k)
                self.assertTrue(all(abs(int(told[i:i + 2], 16) - int(want[i:i + 2], 16)) <= 1 for i in (1, 3, 5)), "%s %s: %s, not %s" % (slug, theme, told, want))

    def test_only_show_page_rules(self):
        """Every rule here is scoped to a show page's own parts, so a short name cannot leak (the file only loads there)."""
        for sel in re.findall(r"([^{}@]+)\{[^{}]*\}", self.css):
            for part in re.split(r",(?![^()]*\))", sel):   # not the commas inside :not(...)
                part = part.strip()
                if part.startswith(("from", "to")) or not part:
                    continue
                self.assertRegex(part, r"^(\.showpg|\.band|\.back|\.hero|\.next|\.nt|\.dt|\.spl|\.blk|\.sh|\.ep|\.tba|\.drawer|\.find|details\[open\])", part)


class TheContrast(unittest.TestCase):
    """The words at the top of a show page, measured on its band (the show's colour, --bd1 strong, over the page),
    for every show and Extras franchise, as N20 measures the rest of the site. The top bar sits where the band is at
    its strongest (its colour twice over, for the corner glow), behind the bar's own glass."""

    @classmethod
    def setUpClass(cls):
        global O
        # The parity tests run earlier and can leave this repo's src package pointing at a copy they have since deleted
        # (output.dressed imports the loader when it is called), so take src from this checkout again.
        for k in [k for k, m in sys.modules.items() if (k == "src" or k.startswith("src.")) and not (getattr(m, "__file__", None) or "").startswith(ROOT)]:
            del sys.modules[k]
        O = importlib.import_module("src.checks.output")
        cls.light, cls.dark, _, _ = O.tokens(ROOT)
        cls.L, cls.D = O.dressed(ROOT)
        hol = re.search(r'<body class="holiday showpg"[^>]*style="--c1:(#[0-9a-f]{6})', read("src", "pages", "holiday.html")).group(1)
        cls.hol = [("holiday", hol, hol)]   # the holiday page's band (polish pass, D-40), measured with the shows' bands
        css = read("src", "ui", "showpage.css")
        usual = {"light": float(re.search(r"\.showpg\{--bd1:var\(--bl,([\d.]+)%\)", css).group(1)) / 100,
                 "dark": float(re.search(r"\.showpg\{--bd1:var\(--bk,([\d.]+)%\);--bd2", css[css.index("prefers-color-scheme:dark"):]).group(1)) / 100}
        looks = {O._look_key(k): v["band"] for k, v in O.looks(ROOT)["shows"].items() if "band" in v}
        codes = {row[0]: O._look_key(name) for name, row in importlib.import_module("src.data.loader").data(ROOT)["SHOWS"].items()}
        own = {code: dict(zip(("light", "dark"), (x / 100 for x in looks[key]))) for code, key in codes.items() if key in looks}
        cls.own = own
        cls.bd = staticmethod(lambda theme, code: own.get(code, usual)[theme])
        cls.css = css
        cls.logo = {"light": ("#8c0c55", "#4a25b5"), "dark": ("#ffc9e8", "#e4d7ff")}

    def check(self, theme, pairs, least=4.5):
        bad = ["%s %s: %.2f to 1" % (theme, name, r) for name, r in pairs if r < least]
        self.assertFalse(bad, "under %.1f to 1 on a show page's band: %s" % (least, "; ".join(bad)))

    def test_words_on_the_band(self):
        P = O._rgba
        for theme, shows, t in (("light", self.L, self.light), ("dark", self.D, self.dark)):
            pairs = []
            for code, c1, _ in list(shows) + self.hol:
                band = O._over(P(c1)[:3] + [self.bd(theme, code)], P(t["bg"]))
                pairs += [(code + " " + k, O.ratio(P(t[k]), band)) for k in ("ink", "mute")]
                pairs.append((code + " Updated pill", O.ratio(P(t["ok"]), O._over(P(t["ok-bg"]), P(t["bg"])))))
            self.check(theme, pairs)

    def test_the_logo_word_on_the_bar(self):
        P = O._rgba
        for theme, shows, t in (("light", self.L, self.light), ("dark", self.D, self.dark)):
            pairs = []
            for code, c1, _ in list(shows) + self.hol:
                top = O._over(P(c1)[:3] + [self.bd(theme, code)], P(t["bg"]))       # the bar is solid --top (D-43)
                pairs += [("%s logo %s" % (code, w), O.ratio(P(w), top)) for w in self.logo[theme]]
            self.check(theme, pairs)

    def test_the_show_with_its_own_band_is_the_one_brent_named(self):
        self.assertEqual(self.own, {"STT": {"light": .42, "dark": .59}}, "orange on navy is brown at the usual 32%")

    def test_words_on_a_card_lit_by_its_show(self):
        """The next-up card and the tiles: see-through glass (--pane) with --lit of the show's colour on it, over the page's own glow (D-43)."""
        P = O._rgba
        pane = {"light": re.search(r"--pane:(rgba\([^)]*\))", self.css).group(1),
                "dark": re.search(r"--pane:(rgba\([^)]*\))", self.css[self.css.index("prefers-color-scheme:dark"):]).group(1)}
        pct = lambda v: float(v.rstrip("%")) / 100
        for theme, shows, t in (("light", self.L, self.light), ("dark", self.D, self.dark)):
            pairs = []
            for code, c1, c2 in shows:
                for glow in (P(t["bg"]), O._over(P(c1)[:3] + [pct(t["lw1"])], P(t["bg"])), O._over(P(c2)[:3] + [pct(t["lw2"])], P(t["bg"]))):
                    tile = O._over(P(c1)[:3] + [pct(t["lit"])], O._over(P(pane[theme]), glow))
                    pairs += [(code + " " + k, O.ratio(P(t[k]), tile)) for k in ("ink", "mute", "time", "pkc")]
            self.check(theme, pairs)

    def test_a_holiday_tag_is_neutral_and_readable(self):
        """DES-04: the holiday page drew "Christmas Eve" in Peacock gold, which means Peacock and nothing else (DESIGN 5). It
        is the homepage's holiday pill now: --card2 on the pill's solid ground, a --line2 edge and --ink words."""
        P = O._rgba
        decls = re.search(r"(?:^|[}\s])\.st\.hol\{([^}]*)\}", read("src", "ui", "show.css")).group(1)
        self.assertNotRegex(decls, r"--g1|--g2|--gold|--on-gold|--pk", "gold is Peacock's alone")
        self.assertIn("--sb:var(--card2)", decls)
        self.assertIn("color:var(--ink)", decls)
        for theme, t in (("light", self.light), ("dark", self.dark)):
            self.check(theme, [("holiday tag", O.ratio(P(t["ink"]), O._over(P(t["card2"]), P(t["solid"]))))], least=7)

    def test_the_date_tile(self):
        P = O._rgba
        pairs = []
        for code, c1, _ in self.D:            # dark: near-black words on the show's neon colour, light at the top
            pairs += [(code + " tile foot", O.ratio(P("#08051c"), P(c1))), (code + " tile head", O.ratio(P("#08051c"), O._over(P(c1)[:3] + [.45], P("#ffffff"))))]
        self.check("dark", pairs)
        pairs = [(code + " tile foot", O.ratio(P(self.light["ink"]), O._over(P(c1)[:3] + [.34], P("#ffffff")))) for code, c1, _ in self.L]
        self.check("light", pairs)


if __name__ == "__main__":
    unittest.main()
