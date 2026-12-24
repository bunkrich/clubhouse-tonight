"""Coming up's cards (Afterglow step 8). DESIGN.md 4.4 and 4.6 are the rule; this file holds the page to it.

    python3 -m unittest tests.test_coming

Brent's decisions (Dec 11, 2026): a dated premiere gets a card with the same 66 px square date tile as the show page.
Cards under On the radar and Reunions carry the show's icon and a wash of its colour, with the status word at the right
and the source. Event cards stay plain.

The consistency pass (D-42, from Brent's real-iPhone feedback of Dec 13) changed two of them. Statuses are coloured pills, one
look on the whole site: mint for Confirmed, sky for Reported, rose for Unconfirmed, plain for a TV listing, always with the
word. "Holiday weeks" wears the holiday page's red and tree, so its words start where the other cards' do. And a card opens
the page the site has for its show, when it has one: the name is the link, stretched over the card, and the source link sits
on top of it, so neither is inside the other.

The page is drawn by the real build step from the Dec 8 fixture day, whose radar lists five shows and one line about
no show ("Holiday weeks"), whose reunions are three shows, and whose premieres are two.
"""
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import fixture_home  # noqa: E402

PAGE, SAID = fixture_home.render(os.path.dirname(fixture_home.data_file("day-dec08")), fixture_home.NOW)
UI = os.path.join(ROOT, "src", "ui")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def fold(fid):
    m = re.search(r'<details class="fold card" id="%s".*?</details>' % fid, PAGE, re.S)
    return m.group(0) if m else ""


def cards(fid):
    """Each item in a fold, as (its opening tag, all of it)."""
    return re.findall(r'(<div class="ep[^"]*" data-facts="[a-z]+"[^>]*>)(.*?)(?=<div class="ep|</div></details>)', fold(fid), re.S)


def css(name):
    return re.sub(r"/\*.*?\*/", "", read("src", "ui", name), flags=re.S)


def rules(text, sel):
    """Every declaration block for exactly this selector, in order."""
    return [m.group(1) for m in re.finditer(r"(?:^|[}\s])" + re.escape(sel) + r"\{([^}]*)\}", text)]


class TheRadarAndReunions(unittest.TestCase):
    def test_the_page_was_drawn(self):
        self.assertIn("</html>", PAGE, SAID[-300:])

    def test_a_card_about_a_show_wears_its_colour_and_icon(self):
        want = {"RHOBH S16": "diamond", "RHOA S18": "peach", "RHORI S2": "sailboat", "Summer House S11": "umbrella", "Married to Medicine S13": "cross"}
        got = {}
        for tag, body in cards("s-radar"):
            t = re.search(r'data-fact="title"[^>]*>([^<]+)<', body).group(1)
            got[t] = tag
            if t in want:
                self.assertIn(' class="ep sc"', tag, t)
                self.assertRegex(tag, r'style="--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6}', t)
                self.assertIn(f'<svg class="si" aria-hidden="true"><use href="#i-{want[t]}"/></svg>', body, t)
                self.assertIn(f'<symbol id="i-{want[t]}"', PAGE, f"the icon sheet carries {want[t]}")
        self.assertEqual(set(want) - set(got), set(), "every radar show is drawn")

    def test_holiday_weeks_lines_up_with_the_other_cards(self):
        hol = [(tag, body) for tag, body in cards("s-radar") if "Holiday weeks" in body]
        self.assertEqual(len(hol), 1)
        self.assertIn(' class="ep sc"', hol[0][0])
        self.assertIn('<use href="#i-tree"/>', hol[0][1])
        self.assertIn('<symbol id="i-tree"', PAGE)
        pair = re.search(r'<body class="holiday[^>]*style="(--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6})"', read("src", "pages", "holiday.html")).group(1)
        self.assertIn('style="%s"' % pair, hol[0][0], "the holiday page's own colours")

    def test_the_events_stay_plain(self):
        for tag, body in cards("s-events"):
            self.assertNotIn(" sc", tag)
            self.assertNotIn("<svg", body)

    def test_a_reunion_wears_its_shows_colour(self):
        found = cards("s-reunion")
        self.assertEqual(len(found), 3)
        for tag, body in found:
            self.assertIn(' class="ep sc"', tag)
            self.assertIn('<svg class="si"', body)

    def test_the_status_sits_in_the_heading_after_the_title(self):
        """At the right of the card: the heading is a row with the title first and the status last."""
        for fid in ("s-radar", "s-reunion"):
            for _, body in cards(fid):
                self.assertRegex(body, r'<h3><(a|span)[^>]* data-fact="title"[^>]*>[^<]+</\1> <span class="st[^"]*" data-fact="status">[^<]+</span></h3>')
        self.assertTrue(rules(css("home.css"), ".folds .ep h3"), "the heading is laid out as a row")
        self.assertIn("justify-content:space-between", rules(css("home.css"), ".folds .ep h3")[0])

    def test_a_linked_card_s_chevron_sits_at_the_top_right_after_the_status(self):
        """Brent, Dec 16: the chevron is the heading's last item, so it never drops under the title and the status
        stays on the title's row. It is drawn by the heading, not by the link's text."""
        c = css("home.css")
        self.assertFalse(rules(c, ".go::after"), "the chevron is not part of the title's text, where it wraps alone")
        self.assertIn('content:"›"', rules(c, "h3:has(.go)::after")[0])
        self.assertIn("auto", rules(c, ".folds .ep h3 .st")[0], "the status is pushed to the right, next to the chevron")

    def test_a_card_opens_the_page_the_site_has_for_its_show_and_no_other(self):
        got = {}
        for fid in ("s-radar", "s-reunion", "s-after"):
            for _, body in cards(fid):
                t = re.search(r'data-fact="title"[^>]*>([^<]+)<', body).group(1)
                go = re.findall(r'<a class="go" href="([^"]+)"', body)
                self.assertLessEqual(len(go), 1, t)
                got[t] = go[0] if go else None
        self.assertEqual({k: got[k] for k in ("RHOBH S16", "RHOA S18", "RHORI S2", "Summer House S11", "Married to Medicine S13", "Holiday weeks")},
                         {"RHOBH S16": "/extras/watch/rhobh/", "RHOA S18": "/extras/watch/rhoa/", "RHORI S2": "/extras/watch/rhori/",
                          "Summer House S11": None, "Married to Medicine S13": None, "Holiday weeks": "/holiday-schedule"})
        self.assertTrue([h for h in got.values() if h and not h.startswith("/extras/") and h != "/holiday-schedule"], "a reunion opens its show's page")
        for t, h in got.items():               # nothing is made up: every page a card opens is a file this build has
            if h:
                f = os.path.join(ROOT, h.strip("/"), "index.html") if h.endswith("/") else os.path.join(ROOT, h.strip("/") + ".html")
                self.assertTrue(os.path.exists(f), "%s opens %s, which the site does not have" % (t, h))

    def test_the_card_link_and_the_source_link_are_side_by_side(self):
        seen = 0
        for fid in ("s-radar", "s-reunion", "s-after"):
            for tag, body in cards(fid):
                self.assertNotRegex(tag, r"onclick|role=|tabindex", "the card is not a control; its name is the link")
                self.assertNotRegex(body, r"<a\b(?:(?!</a>).)*<(a|button)\b", "a link inside a link")
                seen += 'class="go"' in body and "Source:" in body
        self.assertGreater(seen, 0, "some card has both")
        c = css("home.css")
        self.assertIn("inset:0", rules(c, ".go::before")[0])
        self.assertIn("position:relative", rules(c, ".sc")[0], "the stretched link stops at its own card")
        self.assertIn("position:relative", rules(c, ".sc .acts")[0], "the source link sits on top of it")

    def test_a_link_on_a_wash_is_ink(self):
        """The teal link colour measured 3.69 to 1 on RHONY's light wash; on a wash a link is ink (as in a row, step 5)."""
        self.assertIn("color:var(--ink)", rules(css("home.css"), ".folds .ep .txt")[0])


    def test_a_plain_card_led_by_the_shows_glyph_alone(self):
        """D-45's plain card; since Dec 20 (D-47) the icon is the glyph alone in the show's colour: no tile, no glow. The source quieter, still a link."""
        c, sel = css("home.css"), ":is(#s-radar,#s-reunion) .sc"
        self.assertIn("background:var(--card2)", rules(c, sel)[0], "no wash behind the words")
        self.assertIn("grid-template-columns:28px", rules(c, sel)[0])
        icon = rules(c, sel + ">.si")[0]
        for want in ("width:28px", "height:28px", "filter:none"):
            self.assertIn(want, icon)
        for gone in ("background", "box-shadow", "stroke:#fff", "padding"):
            self.assertNotIn(gone, icon, "the glyph alone")
        self.assertIn("color:var(--mute)", rules(c, sel + " .txt")[0])
        self.assertNotIn("text-decoration:none", rules(c, sel + " .txt")[0], "the source stays an underlined link")


class ThePremiereCard(unittest.TestCase):
    def test_a_dated_premiere_has_the_date_tile_and_no_code_tile(self):
        arts = re.findall(r'<article class="prem card".*?</article>', PAGE, re.S)
        self.assertEqual(len(arts), 2)
        for a in arts:
            self.assertNotIn('class="badge', a)
            m = re.search(r'<i class="pt" aria-hidden="true" data-w="([A-Z][a-z]{2})" data-m="([A-Z][a-z]{2})"><b data-d="(\d{1,2})"></b></i>', a)
            self.assertTrue(m, a[:300])
        self.assertIn('data-w="Wed" data-m="Dec"><b data-d="30">', arts[0])   # Wife Swap: RH Edition, Wed Dec 30
        self.assertIn('data-w="Tue" data-m="Jan"><b data-d="19">', arts[1])   # RHONJ, Tue Jan 19

    def test_the_tile_is_the_show_pages_tile(self):
        """One look per job: the premiere tile's rules are the show page's .dt rules, word for word."""
        home, show = css("home.css"), css("showpage.css")
        for part in ("", "::before", " b", " b::before", "::after"):
            self.assertEqual(rules(home, ".pt" + part)[:1], rules(show, ".dt" + part)[:1], f".pt{part} drifted from showpage.css's .dt{part}")
        dark = lambda t, s: re.search(r"@media \(prefers-color-scheme:dark\)\{" + re.escape(s) + r"\{([^}]*)\}\}", t).group(1)
        self.assertEqual(dark(home, ".pt"), dark(show, ".dt"))


class OneSetOfStatusPills(unittest.TestCase):
    """D-42: the same four pills on every page. N20 measures each of them (tests/test_output_rules.py)."""

    def test_each_status_has_its_colour_and_no_page_changes_it(self):
        k = css("kit.css")
        self.assertIn("background:linear-gradient(var(--sb),var(--sb)) var(--solid)", rules(k, ".st")[0], "the tint sits on a solid fill")
        for cls, t in (("ok", "ok"), ("rep", "rep"), ("chk", "bad")):
            self.assertEqual(rules(k, ".st." + cls), ["--sb:var(--%s-bg);color:var(--%s)" % (t, t)])
        for f in ("home.css", "showpage.css", "extras.css", "schedule.css"):
            for sel in re.findall(r"([^{}]*\.st\b[^{}]*)\{[^{}]*(?:background|color|border)[^{}]*\}", css(f)):
                self.fail("%s gives a status pill a look of its own: %s" % (f, sel.strip()))

    def test_a_word_always_wears_the_same_class(self):
        want = {"✓ Confirmed": "st ok", "Listing": "st", "Reported": "st rep", "Unconfirmed": "st chk"}
        found = re.findall(r'<span class="(st[^"]*)" data-fact="status">([^<]+)</span>', PAGE)
        self.assertGreater(len(found), 10)
        for cls, word in found:
            if word in want:
                self.assertEqual(cls, want[word], word)

    def test_every_status_on_coming_up_is_one_of_the_four_words(self):
        sec = re.search(r'<section id="coming".*?</section>', PAGE, re.S).group(0)
        words = re.findall(r'<span class="st[^"]*" data-fact="status">([^<]+)</span>', sec)
        self.assertTrue(words)
        self.assertLessEqual(set(words), {"✓ Confirmed", "Listing", "Reported", "Unconfirmed"})


TRIM = r"""
const path = require("path"), [repo, datajs, at] = process.argv.slice(1);
const loader = require(path.join(repo, "src/data/loader.js")), looks = require(path.join(repo, "src/build/looks.js")), R = require(path.join(repo, "src/render/schedule.js"));
const pages = require(path.join(repo, "showpages.json"));
const full = JSON.parse(JSON.stringify(loader.data(datajs))); full.SHOWS = looks.shows(full.SHOWS);
const out = []; let dropped = 0;
for (const start of [0, 3, 5]) for (let n = 0; n < 4; n++) {   // built on a later day, then left open for three more days
  const built = Date.parse(at) + start * 864e5, now = built + n * 864e5, from = R.addDays(R.today(built), -9);
  const cut = Object.assign({}, full, { FIRST: full.EPISODES.map(e => e[0]).sort()[0], EPISODES: full.EPISODES.filter(e => e[0] >= from) });
  cut.WWHL = Object.assign({}, full.WWHL, { airings: Object.fromEntries(Object.entries(full.WWHL.airings).filter(([k]) => k >= from)),
    guests: Object.fromEntries(Object.entries(full.WWHL.guests || {}).filter(([k]) => k >= from)) });
  dropped += full.EPISODES.length - cut.EPISODES.length;
  for (const view of ["bravo", "peacock"]) out.push(R.schedule(full, pages).days(now, view, true) === R.schedule(cut, pages).days(now, view, true));
}
process.stdout.write(JSON.stringify({ out, dropped }));
"""


class TheDataThePageCarries(unittest.TestCase):
    """A trim for the homepage budget (step 8): the page leaves out nights older than 9 days, which it can never draw."""

    def test_nothing_older_than_nine_days(self):
        data = json.loads(re.search(r'<script[^>]*type="application/json"[^>]*>(.*?)</script>', PAGE, re.S).group(1).replace("\\u003c", "<"))
        self.assertTrue(data["D"]["EPISODES"])
        self.assertGreaterEqual(min(e[0] for e in data["D"]["EPISODES"]), "2026-11-29")   # the Dec 8 fixture day, less 9
        self.assertGreaterEqual(min(data["D"]["WWHL"]["airings"]), "2026-11-29")

    def test_the_trim_changes_no_night_the_page_draws(self):
        """Past 7 days in both views, from the full data and from the trimmed data: built on the fixture day and 3 and 5 days
        later (so real nights are cut), each on its day and the three after it."""
        r = subprocess.run(["node", "-e", TRIM, ROOT, os.path.dirname(fixture_home.data_file("day-dec08")), fixture_home.NOW], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-400:])
        got = json.loads(r.stdout)
        self.assertGreater(got["dropped"], 0, "the test must cut real nights, or it proves nothing")
        self.assertEqual(got["out"], [True] * 24)


class TheTonightWash(unittest.TestCase):
    def test_the_tonight_rows_wash_drifts_and_reduced_motion_stops_it(self):
        c = css("home.css")
        self.assertIn("animation:drift 16s ease-in-out infinite alternate", rules(c, ".big .row")[-1])
        self.assertIn("@keyframes drift{to{background-position:100% 0}}", c)
        self.assertIn("@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important",
                      css("motion.css"))


class AfterShowNext(unittest.TestCase):
    """Audit DATA-09: on Dec 23 the After Show card said "Next: Dec 15, after RHONY E14" beside a Confirmed pill. A "next"
    whose date has passed is left out until the routine moves it on; today's, a later one and plain words stay."""

    def drawn(self, nxt):
        import shutil, tempfile
        folder = tempfile.mkdtemp(prefix="ct-after-")
        try:
            with open(fixture_home.data_file("day-dec08"), encoding="utf-8") as f:
                js = f.read()
            js2, n = re.subn(r'(title:"RHONY After Show[^}]*?next:")[^"]*(")', lambda m: m.group(1) + nxt + m.group(2), js, count=1)
            self.assertEqual(n, 1, "the fixture's RHONY After Show has a next to change")
            with open(os.path.join(folder, "data.js"), "w", encoding="utf-8") as f:
                f.write(js2)
            page, said = fixture_home.render(folder, fixture_home.NOW)
            self.assertIn("</html>", page, said[-300:])
            m = re.search(r'<details class="fold card" id="s-after".*?</details>', page, re.S)
            return re.findall(r'data-fact="next">([^<]*)<', m.group(0))
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def test_a_date_already_gone_is_left_out(self):          # the fixture's day is Tue, Dec 8, 2026
        self.assertNotIn("Dec 1, after RHONY E12", self.drawn("Dec 1, after RHONY E12"))
        self.assertNotIn("Nov 30, after RHONY E12", self.drawn("Nov 30, after RHONY E12"))

    def test_tonight_a_later_date_and_plain_words_stay(self):
        for nxt in ("Dec 8, after RHONY E13", "Dec 15, after RHONY E14", "Jan 5, after RHONY E16", "Watch for a mid-season launch"):
            self.assertIn(nxt, self.drawn(nxt), nxt)


if __name__ == "__main__":
    unittest.main()
