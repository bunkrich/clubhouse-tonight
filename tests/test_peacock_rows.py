"""The Peacock view's rows (Afterglow step 5). DESIGN.md 4.2, 4.3 and 4.5 are the rule; this file holds the page to it.

    python3 -m unittest tests.test_peacock_rows

Brent's decisions for step 5 (Dec 12, 2026): a Peacock row is the show row with no time and no colour bar, and the
show's icon at the left. Every row starts closed. An open row has the arrow flipped up, the summary, the Peacock line
with a small gold dot in the secondary text colour, and small pills: Show page and Watch on Peacock (30px tall, a 44px
tap area). No calendar pill. Gold only ever means Peacock. The main Peacock button keeps its soft gold glow; nothing
else gets a new glow.

The week is drawn by the real render code (src/render/schedule.js) from the Dec 8 fixture day (Tue Dec 8, 3:00 PM ET,
so the morning's drops are on Peacock and the next days' are coming). The browser tests need headless Chrome.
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

from parity import draw, fixture_home  # noqa: E402
from src.checks import dom  # noqa: E402
import test_rows  # noqa: E402  (the iframe a browser test measures a phone's width in, and its measuring script)

NOW = fixture_home.NOW
DATA = os.path.dirname(fixture_home.data_file("day-dec08"))
HAVE_CHROME = draw.browser() is not None

NODE = r"""
const path = require("path"), fs = require("fs"), [repo, datajs, view, at] = process.argv.slice(1);
const loader = require(path.join(repo, "src/data/loader.js")), looks = require(path.join(repo, "src/build/looks.js")), R = require(path.join(repo, "src/render/schedule.js"));
const D = JSON.parse(JSON.stringify(loader.data(datajs)));
D.SHOWS = looks.shows(D.SHOWS);
const pages = JSON.parse(fs.readFileSync(path.join(repo, "showpages.json"), "utf8"));
process.stdout.write(R.schedule(D, pages).days(Date.parse(at), view, false));
"""
_seen = {}


def week(view="peacock", at=None):
    key = (view, at or NOW)
    if key not in _seen:
        r = subprocess.run(["node", "-e", NODE, ROOT, DATA, view, at or NOW], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError("the week could not be drawn: " + r.stderr.strip()[-400:])
        _seen[key] = dom.parse('<main><div id="days">%s</div></main>' % r.stdout)
    return _seen[key]


def svgs(node):
    return [k for k in node.walk(False) if k.tag == "svg"]


def classes(node):
    return (node.get("class") or "").split()


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def rules(css, selector):
    """Every declaration block whose selector list names this exact selector."""
    out, css = [], re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if selector in [s.strip() for s in sel.split(",")]:
            out.append(body)
    return out


class TheRow(unittest.TestCase):
    def rows(self, view="peacock"):
        got = week(view).all(".row")
        self.assertGreater(len(got), 4, "the fixture week has rows")
        return got

    def test_a_peacock_row_has_no_time_and_its_icon_comes_first(self):
        for r in self.rows():
            b = r.children("button")[0]
            first = b.children()[0]
            self.assertEqual((first.tag, classes(first)), ("svg", ["si"]), r.text[:40])
            self.assertEqual(first.get("aria-hidden"), "true", "the icon is decoration: the name is beside it")
            self.assertIsNone(r.one(".tm"), r.text[:40] + ": every drop is 6:00 AM, so no time")

    def test_the_bravo_view_keeps_its_time_column_with_the_icon_above_the_time(self):
        for r in self.rows("bravo"):
            b = r.children("button")[0]
            self.assertNotIn("si", classes(b.children()[0]), r.text[:40])

    def test_every_peacock_row_starts_closed(self):
        self.assertEqual({r.one("button").get("aria-expanded") for r in self.rows()}, {"false"})

    def test_an_episode_row_says_its_peacock_line_with_the_gold_dot(self):
        eps = [r for r in self.rows() if r.get("data-facts") in ("ep", "as")]
        self.assertGreater(len(eps), 2)
        for r in eps:
            line = r.one(".panel .gd")
            self.assertIsNotNone(line, r.text[:40])
            self.assertIsNotNone(line.one('[data-fact="aired"]'), "the line's words are the row's own fact, unchanged")

    def test_a_wwhl_row_says_when_it_aired_on_bravo_like_an_episode(self):
        """Since Dec 20 (D-47) a WWHL row with an airtime has the episode rows' gold-dot line: "Aired on Bravo Wed 3:30 AM ET"."""
        ww = [r for r in self.rows() if r.get("data-facts") == "ww"]
        self.assertGreater(len(ww), 0)
        for r in ww:
            line = r.one(".panel .gd")
            self.assertIsNotNone(line, r.text[:40])
            self.assertRegex(line.text, r"^Air(s|ed) on Bravo (Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2}:\d\d (AM|PM) ET$")

    def test_the_actions_are_the_peacock_pill_and_show_page_and_nothing_else(self):
        seen_watch = seen_soon = 0
        for view in ("peacock", "bravo"):
            for r in self.rows(view):
                acts = r.one(".panel .acts")
                if acts is None:
                    continue
                for a in acts.children():
                    c = classes(a)
                    words = a.text.strip()
                    if "txt" in c:
                        if a.get("data-fact") == "page":
                            self.assertEqual(words, "Show page", r.text[:40])
                            self.assertEqual(svgs(a), [], "a Show page pill carries words only")
                        else:
                            self.assertIn(words, ("Watch online", "Where to watch"))
                    elif "pk" in c:
                        if "live" in c:
                            seen_watch += 1
                            self.assertEqual(words, "Watch on Peacock")
                            self.assertEqual(len(svgs(a)), 1, "the play triangle sits inside the Watch pill")
                        else:
                            seen_soon += 1
                            self.assertTrue(words.startswith("Peacock · "), words)
                            self.assertEqual(svgs(a), [], "the play triangle appears only inside a Watch button")
                    else:
                        self.assertIn("nolink", c, "an action that is neither a Peacock pill nor a pill link: " + words)
                    self.assertNotRegex(words.lower(), r"calendar", "no calendar pill for now")
        self.assertGreater(seen_watch, 0, "the fixture morning has drops on Peacock")
        self.assertGreater(seen_soon, 0, "the fixture week has drops still to come")


class TheLook(unittest.TestCase):
    """What the stylesheet says, read from its source and from the built file the homepage loads."""

    @classmethod
    def setUpClass(cls):
        cls.home, cls.site, cls.kit = read("src", "ui", "home.css"), read("assets", "site.css"), read("src", "ui", "kit.css")

    def test_no_bar_and_an_icon_column_in_the_peacock_view(self):
        self.assertIn("display:none", "".join(rules(self.home, ".nopk .row>button::before")))
        self.assertIn("grid-template-columns:24px minmax(0,1fr) 18px", "".join(rules(self.home, ".nopk .row>button")))

    def test_the_coming_line_is_quiet_words_with_an_empty_gold_ring(self):
        """D-42 (Brent's iPhone feedback of Dec 13), in place of the grey pill: no fill and no border, one look on every page."""
        base = re.search(r"(?m)^\.pk\{([^}]*)\}", self.kit).group(1)
        self.assertNotIn("background", base)
        self.assertNotRegex(base, r"border:")
        self.assertIn("min-height:36px", base)
        ring = re.search(r"(?m)^\.pk:not\(\.live,\.pko\)::before\{([^}]*)\}", self.kit).group(1)
        self.assertIn("solid var(--gold-edge)", ring)
        self.assertNotIn("background", ring, "empty: the gold dot that fills it means out now")
        self.assertRegex(self.kit, r"(?m)^\.pk:is\(\.live,\.pko\)\{[^}]*padding:0 14px;border:1px solid transparent")

    def test_the_small_pills_are_30px_with_a_44px_tap_area(self):
        self.assertIn("min-height:30px", "".join(rules(self.home, ".row .pk")))
        self.assertIn("min-height:30px", "".join(rules(self.home, ".row .txt")))
        tap = "".join(rules(self.home, ".row .pk::after"))
        self.assertIn("inset:-8px 0", tap, "30 px with a 1 px edge is 28 inside it, where the ::after is placed: 28 and 8 each side is 44 (D-42)")
        self.assertEqual(tap, "".join(rules(self.home, ".row .txt::after")), "one tap area for both pills")

    def test_the_peacock_line_is_secondary_text_with_a_gold_dot_and_no_glow(self):
        dot = "".join(rules(self.home, ".gd::before"))
        self.assertIn("background:var(--gold)", dot)
        self.assertNotRegex(dot, r"box-shadow:[^;]*\d+px \d+px [1-9]", "a ring, not a glow")
        self.assertRegex(self.kit, r"\.facts\{[^}]*color:var\(--mute\)", "the line's words are the secondary text colour")
        self.assertNotIn("color:", "".join(rules(self.home, ".gd")), "nothing overrides the secondary colour")

    def test_watch_keeps_its_soft_gold_glow_and_the_small_pill_adds_no_new_one(self):
        self.assertRegex(self.kit, r"\.pk\.live\{[^}]*box-shadow:0 0 16px -4px var\(--g2\)")
        self.assertNotIn("box-shadow", "".join(rules(self.home, ".row .pk")))

    def test_the_peacock_row_styles_stay_on_the_homepage(self):
        """Steps 2 and 3 once leaked homepage styles into the shared file. These live in /assets/home.css only."""
        for name in (".gd", ".nopk", ".row .pk", ".row>button>.si"):
            self.assertNotIn(name, self.site, name + " is in the shared stylesheet every page loads")
            self.assertIn(name, read("assets", "home.css"), name)


@unittest.skipUnless(HAVE_CHROME, "the browser tests need headless Chrome")
class InABrowser(unittest.TestCase):
    """Measured in a browser at a phone's width and at the 7-day strip's, in the Peacock view, a row open."""
    seen = {}
    OPEN = """function(){if(top!==window)return;var D=d.getElementById("fr").contentDocument;D.querySelector('#days .day.now [data-track="row_open"]').click()}"""
    PANEL = """function(){
  var W=d.getElementById("fr").contentWindow,D=W.document,r=D.querySelector("#days .day.now .row"),b=r.querySelector("button"),p=r.querySelector(".panel");
  function px(v){return Math.round(parseFloat(v)*10)/10}
  var gd=p.querySelector(".gd"),dot=gd?W.getComputedStyle(gd,"::before"):null;
  var ch=b.querySelector(".chev");ch.style.transition="none";
  return JSON.stringify({open:b.getAttribute("aria-expanded"),chev:W.getComputedStyle(ch).transform,
    shown:W.getComputedStyle(p).display,
    line:gd?{color:W.getComputedStyle(gd).color,mute:W.getComputedStyle(D.body).getPropertyValue("--mute").trim(),dot:[px(dot.width),dot.backgroundColor],
      dotTop:px(gd.getBoundingClientRect().top),textTop:px(gd.querySelector("span").getBoundingClientRect().top)}:null,
    pills:[].map.call(p.querySelectorAll(".acts a"),function(a){var q=a.getBoundingClientRect(),af=W.getComputedStyle(a,"::after");
      return {words:a.textContent,h:px(q.height),tap:a.clientHeight-2*px(af.top),live:a.classList.contains("live")}})})}"""

    def look(self, width):
        if width not in self.seen:
            plan = '[["closed", %s, %s, %s], ["open", %s, %s]]' % (
                test_rows.FRAME % (width, "/?view=peacock"), test_rows.MEASURE, test_rows.READY, self.OPEN, self.PANEL)
            got = draw.draw(self.folder, NOW, start="/", taps=draw.steps(plan), budget=8000)
            self.seen[width] = {k: json.loads(v) for k, v in draw.notes(got).items()}
        return self.seen[width]

    @classmethod
    def setUpClass(cls):
        cls.folder = fixture_home.build()

    def test_a_phone_row_is_icon_name_arrow_with_no_bar(self):
        seen = self.look(430)["closed"]
        rows = [r for c in seen["days"] for r in c["rows"]]
        self.assertGreater(len(rows), 2)
        self.assertFalse(seen["sideways"])
        for r in rows:
            self.assertEqual((len(r["cols"]), r["cols"][0], r["cols"][2]), (3, 24, 18), r["name"])
            self.assertTrue(r["icon"], r["name"] + ": the icon sits at the left, open or closed")
            self.assertIsNone(r["barw"], r["name"] + ": no colour bar")
            self.assertEqual(r["open"], "false")
            self.assertFalse(r["wide"], r["name"])

    def test_the_7_day_strip_keeps_the_icon_at_the_left(self):
        seen = self.look(1920)["closed"]
        self.assertFalse(seen["sideways"])
        for c in seen["days"]:
            for r in c["rows"]:
                self.assertEqual((len(r["cols"]), r["cols"][0], r["cols"][2]), (3, 20, 16), r["name"])
                self.assertTrue(r["icon"], r["name"])
                self.assertFalse(r["wide"], r["name"])

    def test_an_open_row_has_the_arrow_up_the_gold_dot_line_and_small_pills(self):
        for width in (430, 1920):
            got = self.look(width)["open"]
            self.assertEqual((got["open"], got["shown"]), ("true", "flow-root"), width)   # its own block, so no margin collapses through it as it closes (D-44)
            self.assertTrue(got["chev"].startswith("matrix(-1, "), "the arrow flips up: " + got["chev"])
            line = got["line"]
            self.assertIsNotNone(line)
            self.assertEqual(line["dot"][0], 6)
            self.assertLess(abs(line["dotTop"] - line["textTop"]), 12, "the dot stays on the line's first row of words")
            self.assertTrue(got["pills"])
            for p in got["pills"]:
                self.assertEqual(p["h"], 30, p["words"])
                self.assertGreaterEqual(p["tap"], 44, p["words"] + ": the tap area is 44px")
            self.assertEqual([p["words"] for p in got["pills"]][-1], "Show page")
            self.assertTrue(got["pills"][0]["live"], "on the fixture morning the drop is on Peacock: the gold Watch pill")


if __name__ == "__main__":
    unittest.main()
