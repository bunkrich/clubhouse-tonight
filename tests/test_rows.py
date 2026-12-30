"""The show row (Afterglow step 2, D-30): time, a bar in the show's colour, the name with its season pill and the
episode title under it, an arrow. DESIGN.md 4.5 is the rule; this file holds the page to it.

    python3 -m unittest tests.test_rows

The pages are drawn by the real build step (src/build/home.js) from the Dec 8 fixture day with a made-up night on top:
"busy" has 6 shows on one night, "long" has the longest names and titles the row has to carry. Every made-up show and
episode here is a TEST FIXTURE: none of it is real, and none of it is ever published.
The browser tests (class InABrowser) need headless Chrome; the rest need only node.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from parity import draw, fixture_home  # noqa: E402
from src.checks import dom  # noqa: E402

NOW = fixture_home.NOW                     # Tue Dec 8, 2026, 3:00 PM ET
NIGHT = "2026-12-08"
LATER = "2026-12-09"
HAVE_CHROME = draw.browser() is not None

# TEST FIXTURE nights: [date, time, show, line, status, summary, Peacock, link]
BUSY = [
    [NIGHT, "19:00", "Vanderpump Rules: Lisa Las Vegas", "S1 E4 · A Very Long Episode Title That Will Not Fit On One Line Of A Phone", "ok", "Made-up summary for a layout test.", None, ""],
    [NIGHT, "20:00", "RHOSLC", "S7 E14 · Roast Redux · a made-up note", "ok", "Made-up summary for a layout test.", None, ""],
    [NIGHT, "21:00", "Ladies of London: The New Reign", "S4 E2 · Tea & No Sympathy", "li", "Made-up summary for a layout test.", None, ""],
    [NIGHT, "21:00", "Below Deck Down Under", "S4 E9", "ok", "", None, ""],
    [NIGHT, "22:00", "Kandi & The Gang ATL", "Reunion special", "ok", "Made-up summary for a layout test.", None, ""],
    [NIGHT, "", "Southern Charm", "S12 premiere · time not announced", "chk", "", None, ""],
]
LONG = [
    [NIGHT, "20:00", "Small Town Trouble: Texas", "S1 E6–7 · Cowgirls Don’t Cry / Witchful Thinking", "ok", "Made-up summary for a layout test.", None, ""],
    [NIGHT, "21:00", "Married at First Sight", "S19 E12", "li", "Made-up summary for a layout test.", None, ""],
    [LATER, "20:00", "Test Show Twenty Chr", "S2 E1 · Exactly Twenty", "ok", "Made-up summary for a layout test.", None, ""],
    [LATER, "21:00", "Test Show Twenty1 Chr", "S2 E2 · Twenty-One", "ok", "Made-up summary for a layout test.", None, ""],
]
NODE = """
const path = require("path"), [repo, root, extra] = process.argv.slice(1);
const loader = require(path.join(repo, "src/data/loader.js")), real = loader.data, more = JSON.parse(extra);
const nights = new Set(more.map(e => e[0]));
loader.data = r => { const d = JSON.parse(JSON.stringify(real(r))); d.EPISODES = d.EPISODES.filter(e => !nights.has(e[0])).concat(more); return d; };
process.stdout.write(require(path.join(repo, "src/build/home.js")).render({ root, build: "abcdefabcdef", desc: "A test page.", seo: "A test page for search.", pages: [] }));
"""


def made_up(folder, rows):
    """The homepage for the fixture day with the made-up rows in place of their nights' own."""
    r = subprocess.run(["node", "-e", NODE, ROOT, folder, json.dumps(rows)], capture_output=True, text=True,
                       env=dict(os.environ, CT_NOW=NOW), timeout=60)
    if r.returncode or "</html>" not in r.stdout:
        raise AssertionError("the made-up page could not be drawn: " + r.stderr.strip()[-400:])
    return r.stdout


def setUpModule():
    global FOLDERS, PAGE, BUSY_PAGE, LONG_PAGE
    home = fixture_home.build()
    with open(os.path.join(home, "index.html"), encoding="utf-8") as f:
        PAGE = f.read()
    BUSY_PAGE, LONG_PAGE = made_up(home, BUSY), made_up(home, LONG)
    FOLDERS = {"real": home}
    for name, page in (("busy", BUSY_PAGE), ("long", LONG_PAGE)):          # a folder each: the page a browser opens is index.html
        FOLDERS[name] = home + "-" + name
        shutil.copytree(home, FOLDERS[name])
        with open(os.path.join(FOLDERS[name], "index.html"), "w", encoding="utf-8") as f:
            f.write(page)


def tearDownModule():
    for folder in FOLDERS.values():
        shutil.rmtree(folder, ignore_errors=True)


def days(page):
    return dom.parse(page).one("#days").all(".day")


def rows(page, night=NIGHT):
    return [d for d in days(page) if d.get("data-date") == night][0].all(".row")


def named(page, name, night=NIGHT):
    hit = [r for r in rows(page, night) if r.one('[data-fact="show"]').text == name]
    assert len(hit) == 1, (name, len(hit))
    return hit[0]


def classes(node):
    return (node.get("class") or "").split()


class TheRow(unittest.TestCase):
    def test_a_row_is_a_time_a_name_and_an_arrow_in_that_order(self):
        for r in rows(PAGE) + rows(BUSY_PAGE) + rows(LONG_PAGE):
            kids = [k for k in r.one("button").kids if getattr(k, "tag", None)]
            self.assertEqual([(k.tag, classes(k)[:1]) for k in kids], [("span", ["tm"]), ("span", ["what"]), ("svg", ["chev"])], r.text[:60])
            self.assertEqual(r.one(".what").kids[0].tag, "b", "the show's name comes first inside the words")

    def test_the_letter_tile_is_gone_from_the_row(self):
        """The colour bar and the wash say which show it is now; the tile stays on the premiere cards (DESIGN.md 4.6)."""
        for page in (PAGE, BUSY_PAGE, LONG_PAGE):
            self.assertEqual(dom.parse(page).one("#days").all(".badge"), [])

    def test_every_row_carries_its_shows_colour(self):
        for r in rows(PAGE) + rows(BUSY_PAGE):
            self.assertRegex(r.get("style"), r"^--c1:#[0-9a-f]{6};--c2:#[0-9a-f]{6}(;--n1:#[0-9a-f]{6})?$")

    def test_the_bar_and_the_wash_are_drawn_from_the_shows_colour(self):
        with open(os.path.join(ROOT, "src", "ui", "home.css"), encoding="utf-8") as f:   # the row is the homepage's alone (Afterglow step 4)
            css = f.read()
        self.assertIn(".row>button::before{content:\"\";align-self:stretch;border-radius:3px;background:var(--c1)}", css)
        self.assertRegex(css, r"\.row\{[^}]*background:var\(--rbase\) linear-gradient\(90deg,color-mix\(in srgb,var\(--c1\) var\(--ws\),transparent\),var\(--wash2\) var\(--wstop\)\)")
        self.assertRegex(css, r"\.row>button\{[^}]*grid-template-columns:62px 3px minmax\(0,1fr\) 18px;[^}]*min-height:58px;padding:9px 12px 9px var\(--rp\)")
        self.assertRegex(css, r"\.big \.row>button\{min-height:92px;padding:14px 12px 14px var\(--rp\)\}")
        self.assertRegex(css, r"(?m)^(?:\.day,)?\.row\{[^}]*--rp:16px|:root\{[^}]*--rp:16px|\.day\{[^}]*--rp:16px", "16 px, unless a night asks for more (D-42)")


class SeasonPill(unittest.TestCase):
    def line(self, page, name, night=NIGHT):
        return named(page, name, night).one('[data-fact="desc"]')

    def test_the_fact_is_still_the_whole_line(self):
        """Parity reads the words inside data-fact="desc": the pill and the title are two looks of one fact."""
        for page, made in ((BUSY_PAGE, BUSY), (LONG_PAGE, LONG)):
            for e in made:
                self.assertEqual(self.line(page, e[2], e[0]).text, e[3], e[2])
        self.assertEqual(self.line(PAGE, "RHONY").text, "S16 E13 · Good Vibes Only")

    def test_season_and_episode_are_the_pill_and_the_rest_is_the_title(self):
        s = self.line(BUSY_PAGE, "RHOSLC")
        self.assertEqual([(k.tag, classes(k), k.text) for k in s.kids],
                         [("span", ["sp"], "S7 E14"), ("span", ["dot"], "·"), ("span", ["et"], "Roast Redux · a made-up note")])

    def test_a_line_with_only_a_season_is_only_a_pill(self):
        s = self.line(BUSY_PAGE, "Below Deck Down Under")
        self.assertEqual([(classes(k), k.text) for k in s.kids], [(["sp"], "S4 E9")])

    def test_a_line_with_no_season_has_no_pill(self):
        s = self.line(BUSY_PAGE, "Kandi & The Gang ATL")
        self.assertEqual([(classes(k), k.text) for k in s.kids], [(["et"], "Reunion special")])

    def test_a_premiere_keeps_its_word_in_the_pill(self):
        s = self.line(BUSY_PAGE, "Southern Charm")
        self.assertEqual([(classes(k), k.text) for k in s.kids][::2], [(["sp"], "S12 premiere"), (["et"], "time not announced")])

    def test_a_title_with_an_ampersand_is_written_safely(self):
        self.assertIn('<span class="et">Tea &amp; No Sympathy</span>', BUSY_PAGE)
        self.assertEqual(self.line(BUSY_PAGE, "Ladies of London: The New Reign").one(".et").text, "Tea & No Sympathy")

    def test_the_dot_between_them_is_for_readers_of_the_fact_not_the_eye(self):
        with open(os.path.join(ROOT, "src", "ui", "home.css"), encoding="utf-8") as f:
            self.assertIn("\nspan.dot{display:none}", f.read())
        # D-42: until then the rule was ".dot" in a file every page loads, and it hid every show's colour dot on Extras too
        for name in ("schedule.css", "kit.css", "show.css", "extras.css"):
            with open(os.path.join(ROOT, "src", "ui", name), encoding="utf-8") as f:
                self.assertNotIn(".dot{display:none}", f.read(), name)

    def test_a_row_that_is_not_an_episode_has_a_line_and_no_pill(self):
        for name in ("WWHL", "RHONY After Show"):
            r = named(PAGE, name)
            self.assertIsNone(r.one(".sp"), name)
            self.assertEqual(len(r.one(".s").all(".et")), 1, name)

    def test_without_javascript_the_title_is_never_cut_short(self):
        """A closed row cuts a long title with "…" and shows it whole when opened. With JavaScript off a row cannot be opened."""
        m = re.search(r"<noscript><style>(.*?)</style></noscript>", PAGE, re.S)
        self.assertIsNotNone(m)
        self.assertIn(".et{white-space:normal}", m.group(1))


class LongNames(unittest.TestCase):
    def name(self, page, name, night=NIGHT):
        return named(page, name, night).one('[data-fact="show"]')

    def test_a_name_over_20_characters_is_set_a_size_smaller(self):
        for name in ("Small Town Trouble: Texas", "Married at First Sight"):
            self.assertEqual(classes(self.name(LONG_PAGE, name)), ["ln"], name)
        for name in ("Vanderpump Rules: Lisa Las Vegas", "Ladies of London: The New Reign", "Below Deck Down Under"):
            self.assertEqual(classes(self.name(BUSY_PAGE, name)), ["ln"], name)

    def test_20_characters_is_not_long_and_21_is(self):
        self.assertEqual(classes(self.name(LONG_PAGE, "Test Show Twenty Chr", LATER)), [])
        self.assertEqual(classes(self.name(LONG_PAGE, "Test Show Twenty1 Chr", LATER)), ["ln"])

    def test_an_ampersand_counts_as_one_character(self):
        """"Kandi & The Gang ATL" is 20 characters to a reader and 24 in the page ("&amp;")."""
        self.assertIn('<b data-fact="show">Kandi &amp; The Gang ATL</b>', BUSY_PAGE)

    def test_short_names_are_left_alone(self):
        for name in ("RHONY", "RHONY After Show", "WWHL"):
            self.assertEqual(classes(self.name(PAGE, name)), [], name)


class FourOrMoreShows(unittest.TestCase):
    def cards(self, page):
        return [(d.get("data-date"), [c for c in classes(d) if c in ("now", "big")], len(d.all(".row"))) for d in days(page)]

    def test_tonight_with_fewer_than_4_shows_gets_the_tall_row(self):
        self.assertEqual(self.cards(PAGE)[0], (NIGHT, ["now", "big"], 3))
        self.assertEqual(self.cards(LONG_PAGE)[0][1], ["now", "big"])

    def test_tonight_with_4_or_more_shows_gets_the_everyday_row(self):
        night, cls, count = self.cards(BUSY_PAGE)[0]
        self.assertEqual((night, cls), (NIGHT, ["now"]))
        self.assertGreaterEqual(count, 6, "the 6 made-up shows, and WWHL if it is on")

    def test_no_other_night_is_ever_tall(self):
        for page in (PAGE, BUSY_PAGE, LONG_PAGE):
            for night, cls, _ in self.cards(page)[1:]:
                self.assertEqual(cls, [], night)

    def test_a_busy_night_keeps_its_order_by_air_time(self):
        """Six shows, two of them at 9:00: by time, and the one with no time yet first (v1's order, unchanged)."""
        got = [(r.one('[data-fact="show"]').text, (r.one('[data-fact="time"]') or r.one(".tm")).text) for r in rows(BUSY_PAGE)]
        eps = [g for g in got if g[0] in {e[2] for e in BUSY}]
        self.assertEqual([g[0] for g in eps], ["Southern Charm", "Vanderpump Rules: Lisa Las Vegas", "RHOSLC", "Ladies of London: The New Reign",
                                               "Below Deck Down Under", "Kandi & The Gang ATL"])
        self.assertEqual([g[1] for g in eps[1:]], ["7:00 PM", "8:00 PM", "9:00 PM", "9:00 PM", "10:00 PM"])

    def test_a_show_with_no_time_yet_says_so_in_a_word(self):
        tm = named(BUSY_PAGE, "Southern Charm").one(".tm")
        self.assertEqual(classes(tm), ["tm", "w"])
        self.assertEqual(tm.text, "TBA")
        for name in ("RHOSLC", "Below Deck Down Under"):
            self.assertEqual(classes(named(BUSY_PAGE, name).one(".tm")), ["tm"], name)


class Icons(unittest.TestCase):
    def sprite(self, page):
        m = re.search(r'<svg class="spr" aria-hidden="true">(.*?)</svg>', page, re.S)
        self.assertIsNotNone(m, "the page has no icon sheet")
        return dict(re.findall(r'<symbol id="i-([a-z]+)" viewBox="0 0 24 24"><path d="([^"]+)"/></symbol>', m.group(1)))

    def used(self, page):
        return re.findall(r'<svg class="si" aria-hidden="true"><use href="#i-([a-z]+)"/></svg>', page)

    def test_every_row_with_a_time_column_has_its_shows_icon(self):
        for page in (PAGE, BUSY_PAGE, LONG_PAGE):
            for d in days(page):
                for r in d.all(".row"):
                    self.assertEqual([classes(k) for k in r.one(".tm").children("svg")], [["si"]], r.text[:50])
            week = page.split('id="coming"')[0]   # Coming up's cards about a show carry their icon too (step 8); this counts the week's
            last = dom.parse(page).all("#days .last li")   # the "Last night" card's lines carry theirs too (D-55)
            self.assertEqual(len(self.used(week)), len(dom.parse(page).one("#days").all(".row")) + len(last))

    def test_every_icon_a_row_asks_for_is_on_the_page_once(self):
        for page in (PAGE, BUSY_PAGE, LONG_PAGE):
            sheet = self.sprite(page)
            self.assertEqual(set(self.used(page)) - set(sheet), set())
            self.assertEqual(len(re.findall(r"<symbol ", page)), len(sheet), "an icon is drawn twice")
            self.assertEqual(page.count('class="spr"'), 1)

    def test_the_icons_are_the_ones_in_looks_json(self):
        with open(os.path.join(ROOT, "src", "render", "looks.json"), encoding="utf-8") as f:
            icons = json.load(f)["icons"]
        for name, d in self.sprite(PAGE).items():
            self.assertEqual(d, icons[name], name)

    def test_a_show_the_data_does_not_list_gets_the_tv_icon(self):
        self.assertIn("tv", self.sprite(PAGE))
        use = named(BUSY_PAGE, "Kandi & The Gang ATL").one(".tm").children("svg")[0].children("use")
        self.assertEqual([u.get("href") for u in use], ["#i-tv"])

    def test_an_icon_is_decoration_and_says_nothing(self):
        for page in (PAGE, BUSY_PAGE):
            self.assertNotIn("<title", re.search(r'<svg class="spr".*?</svg>', page, re.S).group(0))
            # all from the sheet, but one: the film strip of a trailer link, which is no show's (D-42)
            film = re.findall(r'<a class="trl"[^>]*><svg class="si" viewBox="0 0 24 24" aria-hidden="true">', page)
            self.assertEqual(len(self.used(page)) + len(film), page.count('<svg class="si"'), "every icon is hidden from a screen reader")


# The page is measured inside a frame of the width asked for: headless Chrome's own window is never narrower than
# 500px, and a frame's width is what the page's own rules (its media queries) go by. Only the outer page makes a frame.
FRAME = """function(){if(top!==window)return;var f=d.createElement("iframe");f.id="fr";f.style.cssText="width:%dpx;height:1000px;border:0";f.src="%s";d.body.appendChild(f)}"""
READY = """function(){var f=d.getElementById("fr"),D=f&&f.contentDocument;return !!(D&&D.readyState==="complete"&&D.querySelector("#days .row>button"))}"""
MEASURE = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document;
  function px(v){return Math.round(parseFloat(v)*10)/10}
  function one(r){var b=r.querySelector("button"),cs=W.getComputedStyle(b),n=r.querySelector(".what b"),ns=W.getComputedStyle(n),si=r.querySelector(".si"),
      et=r.querySelector(".et"),tm=r.querySelector(".tm"),bar=W.getComputedStyle(b,"::before");
    return {name:n.textContent,cols:cs.gridTemplateColumns.split(" ").map(px),pad:[cs.paddingTop,cs.paddingRight,cs.paddingBottom,cs.paddingLeft].map(px),
      h:px(b.getBoundingClientRect().height),lines:Math.round(n.getBoundingClientRect().height/parseFloat(ns.lineHeight)),size:px(ns.fontSize),
      icon:si?W.getComputedStyle(si).display!=="none":null,et:et?[px(et.getBoundingClientRect().height),et.scrollWidth>et.clientWidth,W.getComputedStyle(et).whiteSpace]:null,
      tmx:tm?px(tm.getBoundingClientRect().left-b.getBoundingClientRect().left):null,tmy:tm?px(tm.getBoundingClientRect().top):null,
      namey:px(n.getBoundingClientRect().top),barw:px(bar.width),radius:px(W.getComputedStyle(r).borderTopLeftRadius),
      wide:r.scrollWidth>r.clientWidth+1,open:b.getAttribute("aria-expanded")}}
  var all=[].slice.call(D.querySelectorAll("#days .day")).map(function(c){return {night:c.getAttribute("data-date"),big:c.classList.contains("big"),
      rows:[].slice.call(c.querySelectorAll(".row")).map(one)}});
  return JSON.stringify({w:W.innerWidth,sideways:D.documentElement.scrollWidth>W.innerWidth,nopk:!!D.querySelector(".nopk"),days:all})}"""
TAP_LATER = """function(){if(top!==window)return;d.getElementById("fr").contentDocument.querySelector('#days .day[data-date="%s"] [data-track="row_open"]').click()}""" % LATER


@unittest.skipUnless(HAVE_CHROME, "the browser tests need headless Chrome")
class InABrowser(unittest.TestCase):
    """What DESIGN.md 4.5 says about sizes, measured in a browser at a phone's width and at the 7-day strip's."""
    seen = {}

    def look(self, page, width, start="/", tap=False):
        key = (page, width, start, tap)
        if key not in self.seen:
            plan = '[["closed", %s, %s, %s]%s]' % (FRAME % (width, start), MEASURE, READY, ', ["open", %s, %s]' % (TAP_LATER, MEASURE) if tap else "")
            got = draw.draw(FOLDERS[page], NOW, start="/", taps=draw.steps(plan), budget=8000)
            self.seen[key] = {k: json.loads(v) for k, v in draw.notes(got).items()}
        return self.seen[key]

    def night(self, seen, night=NIGHT):
        return [c for c in seen["days"] if c["night"] == night][0]

    def test_a_phone_tonight_with_3_shows_the_tall_row(self):
        seen = self.look("real", 430)["closed"]
        self.assertEqual(seen["w"], 430)
        card = self.night(seen)
        self.assertTrue(card["big"])
        for r in card["rows"]:
            # the day-of card (D-48): on a phone the show leads. No time column and no bar: the glyph sits at the left, in the
            # padding, and the time is a small line over the name, which is 21 px (tests/test_dayof.py has the rest)
            self.assertEqual(len(r["cols"]), 2, r["name"])
            self.assertEqual(r["cols"][1], 18, r["name"])
            self.assertEqual(r["pad"], [16, 12, 16, 56], r["name"])
            self.assertGreaterEqual(r["h"], 92, r["name"])
            self.assertEqual((r["radius"], r["size"]), (22, 21), r["name"])
            self.assertTrue(r["icon"], r["name"] + ": the Tonight card shows the show's glyph")
            self.assertEqual(r["tmx"], 56, r["name"])

    def test_a_phone_the_rest_of_the_week_the_everyday_row(self):
        seen = self.look("real", 430)["closed"]
        later = [r for c in seen["days"][1:] for r in c["rows"]]
        self.assertGreater(len(later), 5)
        for r in later:
            self.assertEqual(r["cols"][:2] + r["cols"][3:], [62, 3, 18], r["name"])
            self.assertEqual(r["pad"], [17, 14, 17, 18], r["name"] + ": more room than the Tonight card's rows (D-42)")
            self.assertGreaterEqual(r["h"], 74, r["name"])
            self.assertLess(r["h"], 108, r["name"] + ": still the short row (92 px, plus the 16 px more padding D-42 gives it)")
            self.assertEqual((r["radius"], r["barw"]), (18, 3), r["name"])
            self.assertFalse(r["icon"], r["name"] + ": a closed row in the week has no icon")

    def test_a_phone_a_night_with_6_shows(self):
        seen = self.look("busy", 430)["closed"]
        card = self.night(seen)
        self.assertFalse(card["big"])
        self.assertGreaterEqual(len(card["rows"]), 6)
        self.assertFalse(seen["sideways"], "the page scrolls sideways")
        for r in card["rows"]:
            self.assertEqual(r["pad"], [9, 12, 9, 16], r["name"])
            self.assertGreaterEqual(r["h"], 58, r["name"])
            self.assertEqual((r["radius"], r["size"] <= 15.5), (18, True), r["name"])
            self.assertLessEqual(r["lines"], 2, r["name"] + " takes more than 2 lines")
            self.assertFalse(r["wide"], r["name"] + " is wider than its row")
            self.assertFalse(r["icon"], r["name"])
        long_title = [r for r in card["rows"] if r["name"] == "Vanderpump Rules: Lisa Las Vegas"][0]
        self.assertEqual(long_title["et"][1:], [True, "nowrap"], "a closed row cuts a long title on one line")
        self.assertLess(long_title["et"][0], 20)

    def test_a_phone_the_longest_names_fit_on_two_lines(self):
        seen = self.look("long", 430)["closed"]
        self.assertFalse(seen["sideways"])
        for c in seen["days"]:
            for r in c["rows"]:
                self.assertLessEqual(r["lines"], 2, r["name"])
                self.assertFalse(r["wide"], r["name"])
        sizes = {r["name"]: r["size"] for c in seen["days"] for r in c["rows"]}
        self.assertEqual(sizes["Small Town Trouble: Texas"], 19)   # on the Tonight card, whose names are bigger on a phone (D-48)
        self.assertEqual((sizes["Test Show Twenty Chr"], sizes["Test Show Twenty1 Chr"]), (15.5, 15))

    def test_an_open_row_shows_its_icon_and_its_whole_title(self):
        both = self.look("busy", 430, tap=True)
        before, after = [self.night(both[k], LATER)["rows"][0] for k in ("closed", "open")]
        self.assertEqual((before["open"], before["icon"]), ("false", False))
        self.assertEqual((after["open"], after["icon"]), ("true", True))
        self.assertEqual(after["et"][2], "normal")
        self.assertEqual(after["pad"], before["pad"], "opening a row moves nothing inside its button")
        self.assertEqual(after["cols"][:2], before["cols"][:2])

    def test_the_peacock_view_has_no_time_column(self):
        """Step 5 (Brent, Dec 12): no time, no colour bar, the show's icon at the left (tests/test_peacock_rows.py has the rest)."""
        seen = self.look("real", 430, start="/?view=peacock")["closed"]
        self.assertTrue(seen["nopk"])
        some = [r for c in seen["days"] for r in c["rows"]]
        self.assertGreater(len(some), 2)
        for r in some:
            self.assertEqual(len(r["cols"]), 3, r["name"])
            self.assertEqual((r["cols"][0], r["cols"][2], r["barw"]), (24, 18, None), r["name"])
            self.assertTrue(r["icon"], r["name"] + ": no time column, so the icon sits at the left")
            self.assertIsNone(r["tmx"], r["name"])
        self.assertFalse(seen["sideways"])

    def test_the_7_day_strip_puts_the_time_on_a_line_of_its_own(self):
        for page in ("real", "busy", "long"):
            seen = self.look(page, 1920)["closed"]
            self.assertFalse(seen["sideways"], page)
            for c in seen["days"]:
                for r in c["rows"]:
                    self.assertEqual(len(r["cols"]), 3, r["name"])
                    self.assertEqual((r["cols"][0], r["cols"][2]), (3, 16), r["name"])
                    self.assertEqual(r["pad"], [9, 9, 9, 11], r["name"])
                    self.assertLess(r["tmy"], r["namey"], r["name"] + ": the time sits above the name")
                    self.assertFalse(r["wide"], r["name"] + " is wider than its row at " + page)
                    self.assertLessEqual(r["lines"], 3, r["name"])

    def test_an_ipad_draws_the_row_the_phone_does(self):
        seen = self.look("busy", 1180)["closed"]
        self.assertFalse(seen["sideways"])
        for r in self.night(seen)["rows"]:
            self.assertEqual(r["cols"][:2] + r["cols"][3:], [62, 3, 18], r["name"])
            self.assertEqual(r["lines"], 1, r["name"])


if __name__ == "__main__":
    unittest.main()
