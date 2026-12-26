"""The two mock-up extras of D-25, built Dec 26, 2026: the widget preview on /widget and the status-tag key on /about.

1. The preview (src/build/wpreview.js) follows widget.js's own rules: the helpers that shorten a label, a title and a
   time are the same code as widget.js's, word for word, so the two cannot drift; a size stops at the row it has no
   room for; empty nights after the first are skipped.
2. It passes the site's rules: every show colour and every grey reads at 4.5:1 or better on the widget's night sky,
   no word is under 11 px, and it asks for nothing (no image, font or script).
3. The key on /about shows the site's four status pills with the words and classes the schedule uses (DESIGN 4.4).
4. Both pages stay inside the 12,000-byte page budget (compressed), as the task asked.
No browser is needed.
"""
import gzip
import json
import os
import re
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def node(js, data=None):
    r = subprocess.run(["node", "-e", js], input=json.dumps(data) if data is not None else "", capture_output=True, text=True, timeout=60, cwd=ROOT)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


def day(date, *rows):
    return {"date": date, "bravo": [{"show": s, "code": s[:3].upper(), "color": "#ff2d55", "time": "8:00 PM", "title": f"S1 E{i + 1} · Title {i + 1}"} for i, s in enumerate(rows)], "peacock": []}


PLAN = "const w=require('./src/build/wpreview.js');const sj=JSON.parse(require('fs').readFileSync(0,'utf8'));" \
       "process.stdout.write(JSON.stringify(['large','medium'].map(s=>w.plan(sj,s).map(d=>[d.label,d.rows.length]))))"


class FollowsTheWidget(unittest.TestCase):
    def test_the_helpers_are_widget_js_own_code(self):
        widget, prev = read("widget.js"), read("src", "build", "wpreview.js")
        for name in (r"const noon = ", r"const shortDate = ", r"function cleanTitle\(it\) \{", r"const shortTime = "):
            a = re.search(name + r".*?(?:\n\}|;\n)", widget, re.S)
            b = re.search(name + r".*?(?:\n\}|;\n)", prev, re.S)
            self.assertTrue(a and b, name)
            self.assertEqual(a.group(0), b.group(0), f"{name} differs from widget.js")
        # label() differs only by the Peacock words, which the preview never draws
        self.assertIn('if (diff === 0) return PK ? "Today" : "Tonight";', widget)
        self.assertIn('if (diff === 0) return "Tonight";', prev)

    def test_room_empty_nights_and_the_first_night(self):
        sj = {"updated": "2026-12-26", "days": [day("2026-12-25", "Old"), day("2026-12-26"), day("2026-12-27"),
                                                 day("2026-12-28", "A", "B", "C"), day("2026-12-29", "D"), day("2026-12-30", "E", "F"),
                                                 day("2026-12-31", "G", "H", "I", "J"), day("2027-01-01", "K")]}
        large, medium = node(PLAN, sj)
        # last night is never shown; tonight is, though empty; the empty 27th is skipped
        self.assertEqual(large[0], ["Tonight", 0])
        self.assertEqual([d[0] for d in large[1:3]], ["Monday", "Tuesday"])
        # 292 points: 22+21 for tonight, then 22 per night and 21 per row, stopping where a row no longer fits
        used = 0
        for i, (_, n) in enumerate(large):
            used += 22 + 21 * max(n, 1)
        self.assertLessEqual(used, 292)
        self.assertEqual(medium, [["Tonight", 0], ["Monday", 1]])   # 92 - (22+21) - 22 leaves room for one row

    def test_titles_and_times_are_shortened_like_the_widget(self):
        sj = {"updated": "2026-12-26", "days": [day("2026-12-25"), {"date": "2026-12-26", "peacock": [], "bravo": [
            {"show": "RHOSLC", "code": "SLC", "color": "#5ab0ff", "time": "8:00 PM", "title": "S7 · New episode"},
            {"show": "Wife Swap", "code": "WS", "color": "#ffe14a", "time": "~9:30 PM", "title": "S2 E2–1 · Two Families"},
            {"show": "WWHL", "code": "WWHL", "color": "#22d3f0", "time": "Wed 3:00 AM", "title": "Guest One & Guest Two · Episode 9"}]}]}
        html = node("const w=require('./src/build/wpreview.js');process.stdout.write(JSON.stringify(w.preview(JSON.parse(require('fs').readFileSync(0,'utf8')))))", sj)
        self.assertEqual(re.findall(r'class="wn">([^<]*)', html)[:3], ["New episode", "Two Families", "Guest One &amp; Guest Two"])
        self.assertEqual(re.findall(r'class="wt">([^<]*)', html)[:3], ["8 PM", "9:30 PM", "Wed 3:00"])
        self.assertIn('aria-label="Large widget preview. Tonight, Dec 26: RHOSLC at 8 PM, New episode;', html)


class PassesTheSiteRules(unittest.TestCase):
    def test_every_show_colour_reads_on_its_pill(self):
        cols = sorted(set(c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", read("data.js"))))
        out = node("const w=require('./src/build/wpreview.js');const c=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                   "process.stdout.write(JSON.stringify(c.map(x=>[x,w.ratio(w.readable(x),w.tint(x))])))", cols)
        for c, r in out:
            self.assertGreaterEqual(r, 4.5, c)

    def test_the_greys_and_accents_read_on_the_sky(self):
        css = read("src", "pages", "widget.css")
        body = css.split("*/", 1)[1]
        cols = sorted(set(re.findall(r"color:(#[0-9a-f]{6})", body)))
        self.assertIn("#8d82aa", cols)
        out = node("const w=require('./src/build/wpreview.js');const c=JSON.parse(require('fs').readFileSync(0,'utf8'));"
                   "process.stdout.write(JSON.stringify(c.map(x=>[x,w.ratio(x,w.SKY)])))", cols)
        for c, r in out:
            self.assertGreaterEqual(r, 4.5, c)

    def test_no_word_under_11px(self):
        sizes = [int(s) for s in re.findall(r"font(?:-size)?:(?:\d+ )?(\d+)px", read("src", "pages", "widget.css"))]
        self.assertTrue(sizes)
        self.assertGreaterEqual(min(sizes), 11)

    def test_it_asks_for_nothing(self):
        page = read("widget.html")
        fig = re.search(r'<figure class="wpv">.*?</figure>', page, re.S)
        self.assertTrue(fig, "the built /widget has no preview")
        self.assertNotRegex(fig.group(0), r"\b(src|href|srcset)=|url\(")
        self.assertNotIn("url(", read("src", "pages", "widget.css"))
        self.assertEqual(fig.group(0).count('role="img"'), 2)


class StatusKey(unittest.TestCase):
    def test_the_four_pills_are_the_schedules(self):
        sched = read("src", "render", "schedule.js")
        st = dict(re.findall(r'(\w+): "(\w+)"', re.search(r"const ST = \{([^}]*)\}", sched).group(1)))
        self.assertEqual(st, {"ok": "Confirmed", "li": "Listing", "rep": "Reported", "chk": "Unconfirmed"})
        key = re.search(r'<dl class="key".*?</dl>', read("about.html"), re.S).group(0)
        pills = re.findall(r'<span class="st( \w+)?">(.*?)</span>', key)
        want = [(" ok", "✓ Confirmed"), ("", "Listing"), (" rep", "Reported"), (" chk", "Unconfirmed")]
        self.assertEqual(pills, want)
        for k in ("li", "rep", "chk"):   # the words a row uses in place of the pill (DESIGN 4.4)
            say = re.search(r'%s: "([^"]+)"' % k, re.search(r"const SAY = \{([^}]*)\}", sched).group(1)).group(1)
            self.assertIn(f'"{say}"', key, k)


class Budget(unittest.TestCase):
    def test_both_pages_under_12000_bytes_compressed(self):
        for f in ("widget.html", "about.html"):
            with open(os.path.join(ROOT, f), "rb") as fh:
                self.assertLess(len(gzip.compress(fh.read(), 9)), 12000, f)


if __name__ == "__main__":
    unittest.main()
