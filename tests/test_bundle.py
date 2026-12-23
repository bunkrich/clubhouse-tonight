"""The bundle rules, V01 to V20: each one shown failing on purpose (PLAN 5.2, Phase 1).

The starting point is a real, good build: a copy of this repo's own built files, which validate.py passes. Every test
breaks ONE thing in that copy and then requires:
  1. the rule under test fires, with exactly the message v1 printed for it;
  2. no other rule fires, unless the test says so;
  3. v1's validate.py (tests/v1_validate.py, a frozen copy of main's file from Dec 8, 2026) says the same thing about
     the same broken build, run as a separate process. The two places v2 differs on purpose say so: V01 is stricter,
     and V04 counts the homepage with the shared CSS and JS it links (they were inside the page in v1).
     v2's gate may add lines after v1's, from the rules that are new in v2 (N01 to N22, tests/test_output_rules.py).

It also writes .parity/proof-bundle-rules.md, the table that goes in the pull request.
"""
import contextlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import history  # noqa: E402
# The site's validate.py is loaded by its path, under a name of its own. main's tests/test_extras.py imports a
# different module that is also called "validate" (scripts/extras/validate.py), and one test run can hold only one
# module per name: whichever test file loaded first would decide what the other one gets.
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("ct_site_validate", os.path.join(ROOT, "validate.py"))
validate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(validate)
from src.checks import bundle as rules  # noqa: E402
from src.data import loader  # noqa: E402

SKIP = {".git", "node_modules", "__pycache__", ".netlify", "prefetch", ".github", "tests", ".parity", ".screenshots"}
PROOF = {}   # rule -> (what was broken, what the check said)
SEEN = set()


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args],
                          cwd=root, capture_output=True, text=True, check=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def emptied(page, ident):
    """The page with everything inside the element id=ident taken out (its own tags stay)."""
    m = re.search(r'<(\w+)\b[^>]*\bid="%s"[^>]*>' % re.escape(ident), page)
    assert m, f'no element with id="{ident}"'
    tag, depth, at = m.group(1), 1, m.end()
    for t in re.finditer(r"<(/?)%s\b[^>]*>" % tag, page[m.end():]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return page[:at] + page[m.end() + t.start():]
    raise AssertionError(f'id="{ident}" is never closed')


def filler(n):
    """Text that barely compresses, so a page padded with it really gets bigger on the wire. TEST FIXTURE, not real."""
    r = random.Random(1)
    return "<!-- TEST FIXTURE " + "".join(r.choice("0123456789abcdef") for _ in range(n)) + " -->"


class Bundle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ct-bundle-")
        cls.stage = os.path.join(cls.tmp, "stage")
        shutil.copytree(ROOT, cls.stage, ignore=lambda d, names: [n for n in names if n in SKIP or n.endswith(".tmp")])
        # what the build compares against: the archive and the run logs, as last committed
        cls.root = os.path.join(cls.tmp, "root")
        os.makedirs(os.path.join(cls.root, "prefetch"))
        shutil.copy(os.path.join(ROOT, "history.json"), cls.root)
        shutil.copytree(os.path.join(ROOT, "logs"), os.path.join(cls.root, "logs"))
        shutil.copy(os.path.join(ROOT, "prefetch", "run-log.csv"), os.path.join(cls.root, "prefetch"))
        git(cls.root, "init", "-q")
        git(cls.root, "add", "-A")
        git(cls.root, "commit", "-q", "-m", "the last good build")
        cls.c = loader.data(cls.stage)
        cls.sj = json.loads(read(os.path.join(cls.stage, "schedule.json")))
        cls.today = cls.sj["days"][1]["date"]
        cls.week = [d["date"] for d in cls.sj["days"][1:8]]
        cls.eps = [e for e in cls.c["EPISODES"] if e[0] in cls.week]
        assert cls.eps, "the built week has no episodes to test with"

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)
        missing = [i for i in rules.IDS if i not in PROOF]
        if missing:
            return   # only write the table from a full, passing run
        os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
        cell = lambda x: str(x).replace("|", "¦").replace(cls.tmp, "<folder>")
        with open(os.path.join(ROOT, ".parity", "proof-bundle-rules.md"), "w", encoding="utf-8") as f:
            f.write("# Bundle rules V01 to V20, each failing on purpose\n\nStarting point: this repo's own built files, which pass. "
                    "Each row breaks one thing. v1's validate.py said the same thing for every row, except where noted.\n\n"
                    "| Rule | What was broken on purpose | What the check said |\n|---|---|---|\n")
            for rule in rules.IDS:
                f.write(f"| {rule} | {cell(PROOF[rule][0])} | `{cell(PROOF[rule][1])}` |\n")

    # ---------------------------------------------------------------- helpers
    def path(self, name):
        return os.path.join(self.stage, name)

    @contextlib.contextmanager
    def changed(self, name, change, base=None):
        """Change one file of the build (change=None removes it), then put it back."""
        full = os.path.join(base or self.stage, name)
        before = read(full)
        if change is None:
            os.remove(full)
        else:
            after = change(before)
            self.assertNotEqual(before, after, f"the change did not alter {name}")
            write(full, after)
        try:
            yield
        finally:
            write(full, before)

    def v1(self, root=None):
        """What v1's validate.py says about the build, as its own process."""
        code = "import sys, json; sys.path.insert(0, sys.argv[1]); import v1_validate; print(json.dumps(v1_validate.bundle(sys.argv[2], sys.argv[3])))"
        r = subprocess.run([sys.executable, "-c", code, os.path.join(ROOT, "tests"), self.stage, root or self.root],
                           cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        return json.loads(r.stdout.strip().splitlines()[-1])

    def same_as_v1(self, root=None, stricter=()):
        """v2's gate must say everything v1's gate says, in the same order, word for word. After that it may add
        lines from the rules that are new in v2 (they start with their ID, N01 to N22), and nothing else."""
        said, old = validate.bundle(self.stage, root or self.root), self.v1(root)
        kept = [m for m in said if m not in stricter]
        self.assertEqual(kept[:len(old)], old, "v1's validate.py and the new one must say the same thing")
        extra = [m for m in kept[len(old):] if not re.match(r"^(N\d\d|R-11) ", m)]
        self.assertEqual(extra, [], "v2 added a message that is not from one of its new rules")
        return said

    def expect(self, rule, what, want, root=None, also=(), same_as_v1=True):
        """The build is broken right now: `rule` must say exactly `want`, and nothing else may fire but `also`."""
        found, finished = rules.check(self.stage, root or self.root)
        mine = [m for r, m in found if r == rule]
        self.assertTrue(mine, f"{rule} did not fire. Fired: {found}")
        if isinstance(want, str):
            self.assertEqual(mine, [want])
        else:
            self.assertTrue(all(want.search(m) for m in mine), mine)
        self.assertEqual(sorted({r for r, _ in found}), sorted({rule, *also}), found)
        said = self.same_as_v1(root, stricter=() if same_as_v1 else mine)
        self.assertEqual(said[:len(found)], [m for _, m in found])
        SEEN.add(rule)
        PROOF.setdefault(rule, (what, mine[0] + ("" if same_as_v1 else "  (v1 let this through: see the note on V01)")))
        return found, finished

    # ---------------------------------------------------------------- the tests
    def test_00_the_good_build_passes_in_v1_and_v2(self):
        self.assertEqual(rules.check(self.stage, self.root), ([], True))
        self.assertEqual(validate.bundle(self.stage, self.root), [])
        self.assertEqual(self.v1(), [])

    def test_V01_a_homepage_section_missing(self):
        with self.changed("index.html", lambda s: s.replace('id="lu"', 'id="lu-gone"', 1)):
            self.expect("V01", 'the homepage lost its "last updated" section', 'index.html: pre-rendered section "lu" is empty')

    def test_V01_a_homepage_section_left_unfilled(self):
        """v2 is stricter here on purpose: v1's pattern could not see an empty section, only a missing one."""
        with self.changed("index.html", lambda s: emptied(s, "days")):
            self.assertRegex(read(self.path("index.html")), r'id="days"[^>]*></div>')
            self.assertEqual(self.v1(), [], "v1 lets an unfilled section through (its build stopped earlier instead, gates B4 and B5)")
            # N17 speaks up too, after V01: the same page has no schedule with JavaScript off
            self.expect("V01", "the 7-day section was left unfilled (the build's render returned nothing)", 'index.html: pre-rendered section "days" is empty', same_as_v1=False)
            PROOF["V01"] = ("the 7-day section was left unfilled (the build's render returned nothing)", 'index.html: pre-rendered section "days" is empty  (v1 let this through; v2 is stricter here on purpose)')

    def test_V01_a_page_with_nothing_rendered_fails_all_six_sections(self):
        """What B4 and B5 used to stop before the checks ran: a homepage whose sections were never filled (PLAN 5.3).
        There is no pre-render any more, so this rule is the one that holds it."""
        def nothing(page):
            for i in rules.SECTIONS:
                page = emptied(page, i)
            return page
        with self.changed("index.html", nothing):
            found, _ = rules.check(self.stage, self.root)
            self.assertEqual([m for r, m in found if r == "V01"], [f'index.html: pre-rendered section "{i}" is empty' for i in rules.SECTIONS])

    def test_V02_build_id_mismatch(self):
        with self.changed("version.txt", lambda s: "000000000000\n"):
            self.expect("V02", "version.txt names a different build than the homepage", "index.html and version.txt disagree on the build id")

    def test_V03_homepage_missing(self):
        with self.changed("index.html", None):
            found, finished = self.expect("V03", "index.html is missing", f"missing output: {self.path('index.html')}")
            self.assertFalse(finished, "nothing else can be judged without the homepage, so the check stops (as v1 did)")

    def test_V03_version_txt_missing(self):
        with self.changed("version.txt", None):
            self.expect("V03", "version.txt is missing", f"missing output: {self.path('version.txt')}")

    def test_V04_homepage_over_budget(self):
        """v2 counts the page with the CSS and JS it links (D-13). In v1 they sat inside the page, so v1's count held
        them too: the rule is the same, the files moved. v1's frozen copy reads the HTML alone, so its number is smaller."""
        with self.changed("index.html", lambda s: s.replace("</body>", filler(64_000) + "</body>", 1)):
            found, _ = rules.check(self.stage, self.root)
            self.assertEqual([r for r, _ in found], ["V04"], found)
            mine = found[0][1]
            self.assertRegex(mine, r"^index\.html is \d\d,\d{3} bytes compressed with the CSS and JS it links \(assets/site\.css [\d,]+, assets/home\.css [\d,]+, assets/site\.js [\d,]+, "
                                   r"assets/home\.js [\d,]+\), over its 42,000 budget: trim something before adding more$")
            old = self.v1()
            self.assertEqual(len(old), 1, old)
            self.assertRegex(old[0], r"^index\.html is \d\d,\d{3} bytes compressed, over its 42,000 budget: trim something before adding more$")
            size = lambda m: int(re.search(r"is ([\d,]+) bytes", m).group(1).replace(",", ""))
            self.assertGreater(size(mine), size(old[0]) + 15_000, "v2's count holds the shared CSS and JS, v1's does not")
            said = validate.bundle(self.stage, self.root)
            self.assertEqual(said[0], mine)
            self.assertTrue(all(re.match(r"^N\d\d ", m) for m in said[1:]), said)
            SEEN.add("V04")
            PROOF.setdefault("V04", ("the homepage grew past 42,000 bytes compressed, counted with its shared CSS and JS", mine))

    def test_V04_counts_the_shared_css_and_js(self):
        """The case v1's rule cannot see: the page itself did not grow, a stylesheet it links did."""
        with self.changed("assets/site.css", lambda s: s + "/* " + filler(30_000) + " */"):
            self.assertEqual(self.v1(), [], "v1's rule read the HTML alone, and its styles were inside the HTML")
            self.expect("V04", "the shared stylesheet grew until the homepage's total passed 42,000 bytes",
                        re.compile(r"^index\.html is \d\d,\d{3} bytes compressed with the CSS and JS it links \(assets/site\.css \d\d,\d{3}, "), same_as_v1=False)

    def test_V05_another_page_over_budget(self):
        with self.changed("about.html", lambda s: s.replace("</body>", filler(40_000) + "</body>", 1)):
            self.expect("V05", "the About page grew past 12,000 bytes compressed",
                        re.compile(r"^about\.html is \d\d,\d{3} bytes compressed, over the 12,000 page budget$"))

    def test_V06_schedule_json_not_json(self):
        with self.changed("schedule.json", lambda s: "{ not json"):
            found, finished = self.expect("V06", "schedule.json is not JSON",
                                          "schedule.json unreadable: Expecting property name enclosed in double quotes: line 1 column 3 (char 2)")
            self.assertFalse(finished)

    def test_V06_schedule_json_missing(self):
        with self.changed("schedule.json", None):
            self.expect("V06", "schedule.json is missing",
                        f"schedule.json unreadable: [Errno 2] No such file or directory: '{self.path('schedule.json')}'")

    def test_V07_schedule_json_has_another_update_date(self):
        def stale(s):
            sj = json.loads(s)
            sj["updated"] = "2026-01-01"
            return json.dumps(sj)
        with self.changed("schedule.json", stale):
            self.expect("V07", "schedule.json carries a different update date than data.js",
                        f"schedule.json updated 2026-01-01 but data.js says {self.c['UPDATED']}")

    def test_V08_schedule_json_has_no_days(self):
        def cut(s):
            sj = json.loads(s)
            sj["days"] = sj["days"][:1]
            return json.dumps(sj)
        with self.changed("schedule.json", cut):
            found, finished = self.expect("V08", "schedule.json lost its days", "schedule.json has no days")
            self.assertFalse(finished)

    def test_V09_schedule_json_missing_a_night(self):
        gone = self.week[3]
        def cut(s):
            sj = json.loads(s)
            sj["days"] = [d for d in sj["days"] if d["date"] != gone]
            return json.dumps(sj)
        with self.changed("schedule.json", cut):
            self.expect("V09", "schedule.json lost one of the 7 nights", f"schedule.json is missing {gone}")

    def test_V10_schedule_json_missing_an_episode(self):
        e = self.eps[0]
        code = e[3].split(" · ")[0]
        def cut(s):
            sj = json.loads(s)
            for d in sj["days"]:
                if d["date"] == e[0]:
                    d["bravo"] = [x for x in d["bravo"] if x["show"] != e[2]]
            return json.dumps(sj)
        with self.changed("schedule.json", cut):
            self.expect("V10", "schedule.json lost an episode that data.js lists this week", f"schedule.json {e[0]} is missing {e[2]} {code}")

    def test_V11_schedule_json_missing_wwhl(self):
        """WWHL takes breaks (no new WWHL from Dec 22, 2026 to Jan 2, 2027), so the committed week may hold no WWHL
        night at all. The test never depends on that: it picks the night itself and makes both sides of the rule true
        there. data.js lists a WWHL airing that night (one is added when the week has none), and schedule.json has no
        WWHL row that night (the row is taken out when there is one)."""
        airings = self.c["WWHL"].get("airings") or {}
        night = next((n for n in self.week if n in airings), self.week[1])
        rows = {d["date"]: d["bravo"] for d in self.sj["days"]}
        def listed(s):
            # a WWHL airing in the shape data.js uses: night -> [episode no., "YYYY-MM-DD HH:MM" ET, st]. TEST FIXTURE.
            opening = re.search(r"\n  airings:\{(\s*/\*.*?\*/)?", s, re.S)
            assert opening, "data.js has no WWHL airings list"
            return s[:opening.end()] + f'\n    "{night}":[999,"{night} 23:00","ok"],' + s[opening.end():]
        def cut(s):
            sj = json.loads(s)
            for d in sj["days"]:
                if d["date"] == night:
                    d["bravo"] = [x for x in d["bravo"] if x["show"] != "WWHL"]
            return json.dumps(sj)
        with contextlib.ExitStack() as stack:
            if night not in airings:
                stack.enter_context(self.changed("data.js", listed))
                self.assertIn(night, loader.data(self.stage)["WWHL"]["airings"], "the added airing must be read as data")
                what = "data.js lists a WWHL night that schedule.json has no WWHL row for"
            if any(x["show"] == "WWHL" for x in rows[night]):
                stack.enter_context(self.changed("schedule.json", cut))
                what = "schedule.json lost WWHL on one of its nights"
            now = {d["date"]: d["bravo"] for d in json.loads(read(self.path("schedule.json")))["days"]}
            self.assertFalse(any(x["show"] == "WWHL" for x in now[night]), "the night must have no WWHL row now")
            self.expect("V11", what, f"schedule.json {night} is missing WWHL")

    def test_V11_holds_whether_or_not_the_week_has_a_wwhl_night(self):
        """Every week, on nights the test picks: a WWHL airing that data.js lists on a night with no WWHL row in
        schedule.json fires V11, once per night, in data.js's order, and v1 says the same."""
        rows = {d["date"]: d["bravo"] for d in self.sj["days"]}
        free = [n for n in self.week if not any(x["show"] == "WWHL" for x in rows[n])]
        self.assertTrue(free, "WWHL never airs 7 nights a week, so the week has a night with no WWHL row")
        a, b = free[0], free[-1]
        def two(s):
            opening = re.search(r"\n  airings:\{(\s*/\*.*?\*/)?", s, re.S)
            assert opening, "data.js has no WWHL airings list"
            extra = "".join(f'\n    "{n}":[999,"{n} 23:00","ok"],' for n in sorted({a, b}))   # TEST FIXTURE
            return s[:opening.end()] + extra + s[opening.end():]
        with self.changed("data.js", two):
            found, _ = rules.check(self.stage, self.root)
            self.assertEqual([r for r, _ in found], ["V11"] * len({a, b}), found)
            self.assertEqual([m for _, m in found], [f"schedule.json {n} is missing WWHL" for n in sorted({a, b})])
            self.same_as_v1()
        self.assertEqual(rules.check(self.stage, self.root), ([], True), "the build is good again once data.js is back")

    def test_V12_tonight_txt_without_todays_date(self):
        import datetime as dt
        month = dt.date.fromisoformat(self.c["UPDATED"]).strftime("%b")
        with self.changed("tonight.txt", lambda s: s.replace(self.c["UPDATED"], "").replace(month, "Xxx")):
            self.expect("V12", "tonight.txt no longer carries the update date", "tonight.txt doesn't carry today's update date")

    def test_V13_tonight_txt_missing_an_episode(self):
        # the episode with the longest code, so removing its text cannot also remove a shorter code (S11 E1 inside S11 E10)
        e = max(self.eps, key=lambda x: len(x[3].split(" · ")[0]))
        parts = e[3].split(" · ")
        def cut(s):
            for part in parts[:2]:
                s = s.replace(part, "")
            return s
        with self.changed("tonight.txt", cut):
            found, _ = rules.check(self.stage, self.root)
            want = f"tonight.txt is missing {e[2]} {parts[0]} ({e[0]})"
            self.assertIn(("V13", want), found)
            self.assertEqual({r for r, _ in found}, {"V13"})
            self.same_as_v1()
            PROOF.setdefault("V13", ("tonight.txt lost an episode that data.js lists this week", want))

    def test_V14_tonight_txt_missing(self):
        with self.changed("tonight.txt", None):
            self.expect("V14", "tonight.txt is missing", "tonight.txt missing")

    def test_V15_a_show_page_missing(self):
        pg = json.loads(read(self.path("showpages.json")))[0]
        with self.changed(pg + ".html", None):
            self.expect("V15", "a show page the build says it made is not there", f"{pg}.html missing")

    def test_V16_a_show_page_not_in_the_sitemap(self):
        pg = json.loads(read(self.path("showpages.json")))[0]
        with self.changed("sitemap.xml", lambda s: s.replace(f"/{pg}<", f"/{pg}-gone<")):
            self.expect("V16", "a show page is not in sitemap.xml", f"sitemap.xml is missing /{pg}")

    def test_V17_holiday_page_not_in_the_sitemap(self):
        with self.changed("sitemap.xml", lambda s: s.replace("/holiday-schedule<", "/holiday<")):
            self.expect("V17", "the holiday page is not in sitemap.xml", "holiday-schedule.html missing or not in sitemap.xml")

    def test_V17_holiday_page_missing(self):
        with self.changed("holiday-schedule.html", None):
            self.expect("V17", "the holiday page is missing", "holiday-schedule.html missing or not in sitemap.xml")

    def test_V18_showpages_json_not_json(self):
        with self.changed("showpages.json", lambda s: "not json"):
            self.expect("V18", "showpages.json is not JSON", "showpages.json / sitemap.xml unreadable: Expecting value: line 1 column 1 (char 0)")

    def test_V18_sitemap_missing(self):
        with self.changed("sitemap.xml", None):
            self.expect("V18", "sitemap.xml is missing",
                        f"showpages.json / sitemap.xml unreadable: [Errno 2] No such file or directory: '{self.path('sitemap.xml')}'")

    # V19 and V20 look at the same loss from two sides, so each gets a root where only its side can see it.
    def drop_rows(self, n):
        def cut(s):
            h = json.loads(s)
            h["episodes"] = h["episodes"][n:]
            return json.dumps(h)
        return cut

    def test_V19_archive_loses_a_row_against_the_working_copy(self):
        first = json.loads(read(self.path("history.json")))["episodes"][0]
        plain = os.path.join(self.tmp, "root-no-git")   # a working copy with no commits: only V19 can see the loss
        os.makedirs(plain, exist_ok=True)
        shutil.copy(os.path.join(self.root, "history.json"), plain)
        with self.changed("history.json", self.drop_rows(1)):
            self.expect("V19", "the new archive dropped its oldest episode (compared with the working copy)",
                        f"history.json would lose (vs working copy): episode {history.key(first)}", root=plain)

    def test_V20_archive_loses_a_row_against_the_last_commit(self):
        first = json.loads(read(self.path("history.json")))["episodes"][0]
        # the working copy was already cut the same way, so only the last commit still remembers the row
        with self.changed("history.json", self.drop_rows(1)), self.changed("history.json", self.drop_rows(1), base=self.root):
            self.expect("V20", "the new archive dropped its oldest episode (compared with the last commit)",
                        f"history.json would lose (vs last commit): episode {history.key(first)}")

    def test_V19_V20_both_fire_and_long_lists_are_cut_at_eight(self):
        rows = json.loads(read(self.path("history.json")))["episodes"][:9]
        listed = ", ".join(f"episode {history.key(r)}" for r in rows[:8]) + " ..."
        with self.changed("history.json", self.drop_rows(9)):
            found, _ = rules.check(self.stage, self.root)
            self.assertEqual(found, [("V19", f"history.json would lose (vs working copy): {listed}"),
                                     ("V20", f"history.json would lose (vs last commit): {listed}")])
            self.same_as_v1()

    def test_several_rules_at_once_come_out_in_v1s_order(self):
        with self.changed("version.txt", lambda s: "000000000000\n"), self.changed("tonight.txt", None), \
                self.changed("sitemap.xml", lambda s: s.replace("/holiday-schedule<", "/holiday<")):
            found, _ = rules.check(self.stage, self.root)
            self.assertEqual([r for r, _ in found], ["V02", "V14", "V17"])
            self.same_as_v1()

    def test_the_log_check_still_runs_after_the_bundle_rules_and_not_after_an_early_stop(self):
        """N21 (append-only logs) rides behind the bundle rules, exactly as in v1: it runs when they finish."""
        log = os.path.join("logs", "ops-log.csv")
        def edit(s):
            lines = s.split("\n")
            lines[1] = lines[1] + "x"
            return "\n".join(lines)
        with self.changed(log, edit, base=self.root):
            said = self.same_as_v1()
            self.assertEqual(len(said), 1, said)
            self.assertIn("ops-log.csv", said[0])
            with self.changed("schedule.json", lambda s: "{ not json"):
                said = self.same_as_v1()
                self.assertEqual(len(said), 1, said)
                self.assertTrue(said[0].startswith("schedule.json unreadable"))

    def test_zz_every_rule_has_a_failing_on_purpose_test(self):
        self.assertEqual([i for i in rules.IDS if i not in PROOF], [], "bundle rules with no failing-on-purpose test")
        self.assertEqual(len(rules.IDS), 20)


if __name__ == "__main__":
    unittest.main()
