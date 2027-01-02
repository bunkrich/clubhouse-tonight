"""The output rules new in v2 (N01 to N22), each shown failing on purpose (PLAN 5.4, Phases 1 and 2).

The starting point is a copy of this repo's own built files, which pass every rule. Each test breaks ONE thing and
requires the rule to say so. Files a test invents are named TEST FIXTURE or use example.com, and never leave the
temporary folder. It also writes .parity/proof-new-rules.md, the table that goes in the pull request.
"""
import contextlib
import gzip
import json
import os
import random
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import calfeed  # noqa: E402
from src.checks import day_one, netlify_rules as nr, output  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "tests", "fixtures"))
import record_uids as uids  # noqa: E402  (also brings in the parity helpers)

SKIP = {".git", "node_modules", "__pycache__", ".netlify", "prefetch", ".github", "tests", ".parity", ".screenshots"}
PROOF = {}
IN_PHASE_1 = ["N01", "N02", "N03", "N04", "N09", "N10", "N11", "N12", "N14", "N16", "N18", "N19", "N20"]
IN_PHASE_2 = ["N05", "N06", "N07", "N08", "N17", "N22"]   # N13's proofs are in tests/test_sw.py, N08's browser proof in tests/test_events.py
AFTER_CUTOVER = ["N24", "N25"]   # the audit of Dec 23, 2026 (SEC-02, DATA-08)
PROVEN = sorted(IN_PHASE_1 + IN_PHASE_2 + AFTER_CUTOVER)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def gz(path):
    with open(path, "rb") as f:
        return len(gzip.compress(f.read(), 9))


def filler(n):
    r = random.Random(1)
    return "<!-- TEST FIXTURE " + "".join(r.choice("0123456789abcdef") for _ in range(n)) + " -->"


def without_rule(toml, address):
    """netlify.toml with the redirect rule for one address taken out."""
    out, n = re.subn(r'\[\[redirects\]\]\n  from = "%s"\n(?:  .*\n)+' % re.escape(address), "", toml)
    assert n == 1, f"expected one rule for {address}, found {n}"
    return out


def without_header(toml, path, key):
    out, n = re.subn(r'\[\[headers\]\]\n  for = "%s"\n  \[headers\.values\]\n(?:    .*\n)*?    %s = .*\n' % (re.escape(path), re.escape(key)),
                     lambda m: m.group(0).rsplit("\n", 2)[0] + "\n", toml)
    assert n >= 1, f"no {key} header found for {path}"
    return out


def tearDownModule():
    if [r for r in PROVEN if not [k for k in PROOF if k.split()[0] == r]]:
        return   # only write the table from a full, passing run
    os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
    cell = lambda x: str(x).replace("|", "¦")
    rows = [f"| {k} | {cell(PROOF[k][0])} | `{cell(PROOF[k][1])}` |" for r in PROVEN for k in sorted(PROOF) if k.split()[0] == r]
    with open(os.path.join(ROOT, ".parity", "proof-new-rules.md"), "w", encoding="utf-8") as f:
        f.write("# New v2 rules, each failing on purpose\n\n| Rule | What was broken on purpose | What the check said |\n|---|---|---|\n" + "\n".join(rows) + "\n")


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ct-rules-")
        cls.site = os.path.join(cls.tmp, "site")
        shutil.copytree(ROOT, cls.site, ignore=lambda d, names: [n for n in names if n in SKIP or n.endswith(".tmp")])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def p(self, name):
        return os.path.join(self.site, name)

    @contextlib.contextmanager
    def changed(self, name, change):
        """Change one file (change=None removes it; a file that isn't there yet is created), then put things back."""
        full = self.p(name)
        before = read(full) if os.path.exists(full) else None
        if change is None:
            os.remove(full)
        else:
            after = change(before if before is not None else "")
            self.assertNotEqual(before, after, f"the change did not alter {name}")
            write(full, after)
        try:
            yield
        finally:
            if before is None:
                os.remove(full)
                d = os.path.dirname(full)
                while d != self.site and not os.listdir(d):
                    os.rmdir(d)
                    d = os.path.dirname(d)
            else:
                write(full, before)

    def says(self, rule, what, problems, want, row=None):
        """problems must hold a message that is exactly `want` (or matches it, if it is a pattern).
        row: the proof table's name for this case, when a rule has more than one ("N20 air times")."""
        hit = [m for m in problems if (want.search(m) if hasattr(want, "search") else m == want)]
        self.assertTrue(hit, f"{rule} did not say it. It said: {problems}")
        self.assertTrue(all(m.startswith(rule + " ") for m in hit), hit)
        PROOF.setdefault(row or rule, (what, hit[0][:260]))


class Starting(Base):
    def test_the_repo_as_built_passes_every_rule(self):
        self.assertEqual(output.run(self.site, ROOT), [])

    def test_every_phase_1_rule_is_in_the_run(self):
        src = read(os.path.join(ROOT, "src", "checks", "output.py"))
        for fn in ("sizes", "titles", "private_files_blocked", "js_syntax", "feed_formats", "calendar_ids", "sitemap",
                   "v1_addresses_kept", "stage_guard", "noindex", "own_hosts_only", "no_cookies", "contrast"):
            self.assertRegex(src.split("def run(build, root=None):")[1], r"\b%s\b" % fn, f"{fn} is not called by run()")

    def test_every_phase_2_rule_is_in_the_run(self):
        src = read(os.path.join(ROOT, "src", "checks", "output.py"))
        for fn in ("json_ld", "share_tags", "analytics", "events", "contact_form", "widget_code", "sw_handover", "sw_headers", "js_off", "nosnippet"):
            self.assertRegex(src.split("def run(build, root=None):")[1], r"\b%s\b" % fn, f"{fn} is not called by run()")

    @staticmethod
    def rw_pages(k):
        """A rewatch guide's pages, read straight from its data: the hub, one per season, cast, party and any tour."""
        doc = json.loads(read(os.path.join(ROOT, "data", "extras", "editorial", f"rewatch-{k}.json")))
        b = f"extras/rewatch/{k}/"
        return [b + "index.html"] + [f"{b}season-{s['season']}/index.html" for s in doc["seasons"]] + [b + "cast/index.html", b + "party/index.html"] + ([b + "tour/index.html"] if doc.get("tour") else [])

    def test_the_pages_v2_builds_so_far(self):
        """Phase 2: the homepage. Phase 3A: /wwhl, /holiday-schedule and the show pages, whose set follows data.js.
        Phase 3B: /about, /widget and /developers, and three pages kept out of search and out of the stats on purpose
        (/me, the 404 page, the beta page), which the checks hold as v2's too."""
        five = ["extras/index.html", "extras/iconic/index.html", "extras/watch/christmas/index.html",
                "extras/trips/index.html"]   # Phase 4A: five Extras pages, four since the RHOBH Season 1 guide joined the rewatch guides (Dec 30, 2026)
        keys = [f["key"] for f in json.loads(read(os.path.join(ROOT, "data", "extras", "franchises.json")))["franchises"]]
        self.assertEqual(len(keys), 13)
        # Phase 4B: the Watch guide and one guide per franchise in the Extras data, which is every Extras page
        self.assertEqual(output.EXTRAS, five + ["extras/watch/index.html"] + [f"extras/watch/{k}/index.html" for k in keys]
                         + ["extras/spots/index.html"]   # Bravo Spots (Dec 25, 2026)
                         + ["extras/watch/holidays/index.html"]   # the holiday guides (Dec 26, 2026): the index, then one per holiday with a page
                         + [f"extras/watch/{h['page']}/index.html" for h in json.loads(read(os.path.join(ROOT, "data", "extras", "editorial", "holidays.json")))["holidays"] if h["page"]]
                         + ["extras/confessional/index.html"]   # Confessional, the webcam booth (Dec 27, 2026)
                         + ["extras/rewatch/index.html"] + [p for k in keys if os.path.exists(os.path.join(ROOT, "data", "extras", "editorial", f"rewatch-{k}.json")) for p in self.rw_pages(k)]
                         + ["extras/rewatch/air-order/index.html"] + [f"extras/rewatch/air-order/{y}/index.html" for y in range(2006, 1 + int(max(r[0] for r in json.loads(read(os.path.join(ROOT, "history.json")))["episodes"] if r[2].startswith("RH"))[:4]))]   # every city by air date (Dec 30, 2026)
                         # the Dallas rewatch companion (Dec 28, 2026)
                         + ["extras/wwhl-guests/index.html"] + [f"extras/wwhl-guests/{y}/index.html" for y in range(2027, 2008, -1)]
                         + ["extras/dictionary/index.html"] + [f"extras/dictionary/{g}/index.html" for g in ("a-b", "c-d", "e-g", "h-k", "l-n", "o-r", "s", "t-z")])   # the Housewives Dictionary (Jan 1, 2027); the WWHL guest archive (Dec 30, 2026); the Dallas rewatch companion (Dec 28, 2026)
        self.assertEqual(sorted(f for f in output.pages(ROOT) if f.startswith("extras/")), sorted(output.EXTRAS), "an Extras page v2's checks do not hold")
        self.assertEqual(output.MIGRATED, ["index.html", "wwhl.html", "holiday-schedule.html", "premieres.html", "about.html", "widget.html", "developers.html"] + output.EXTRAS)
        self.assertEqual(output.UNLISTED, ["me.html", "404.html", "beta/slc-receipts/index.html"])
        built = json.loads(read(os.path.join(ROOT, "showpages.json")))
        self.assertGreater(len(built), 3)
        self.assertEqual(sorted(output.migrated(ROOT)), sorted(set(output.MIGRATED + output.UNLISTED + [p + ".html" for p in built])))
        for f in output.UNLISTED:
            self.assertTrue(any(r.match(f) for r in output.NOINDEX_PAGES), f"{f} is left out of N06 and N07, so N16 must hold its robots tag")
        for f in output.UTILITY:
            self.assertNotIn(f, dict(output.show_pages(ROOT)), f"{f} is not a show's schedule")
        self.assertEqual(dict(output.show_pages(ROOT))["wwhl.html"], "wwhl")
        self.assertEqual(dict(output.show_pages(ROOT))["holiday-schedule.html"], "holiday")
        self.assertNotIn("index.html", dict(output.show_pages(ROOT)))

    def test_validate_py_runs_them_inside_the_build(self):
        self.assertIn("output.run(stage, root)", read(os.path.join(ROOT, "validate.py")))


class N01Sizes(Base):
    def over(self, name, n=40_000):
        return self.changed(name, lambda s: s.replace("</body>", filler(n) + "</body>", 1))

    def test_a_root_page_over_12000(self):
        with self.over("rhop.html"):
            self.says("N01", "a show page grew past 12,000 bytes compressed", output.apply_day_one(output.sizes(self.site) + output.titles(self.site)),
                      re.compile(r"^N01 rhop\.html: \d\d,\d{3} bytes compressed, over the 12,000 page budget$"))

    def test_pages_in_other_folders_count_too(self):
        for name in ("extras/watch/index.html", "beta/slc-receipts/index.html"):
            with self.subTest(name=name), self.over(name):
                found = [f for f in output.sizes(self.site) if f[1] == name]
                self.assertEqual(len(found), 1, "v1's check only looked at the root folder; N01 walks every folder")
                self.assertRegex(found[0][4], r"^N01 %s: \d\d,\d{3} bytes compressed, over the 12,000 page budget$" % re.escape(name))

    def test_the_homepage_counts_its_shared_css_and_js(self):
        total, parts = output.home_weight(self.site)
        self.assertEqual([x for x, _ in parts], ["index.html", "assets/site.css", "assets/home.css", "assets/site.js", "assets/home.js"], "the page and every file of its own it links, once each")
        self.assertEqual(total, sum(gz(self.p(x)) for x, _ in parts))
        self.assertLess(total, 43_000)
        with self.changed("assets/home.js", lambda s: s + "/* " + filler(30_000) + " */"):
            found = [f for f in output.sizes(self.site) if f[1] == "index.html"]
            self.assertEqual(len(found), 1, "the page alone fits; with its shared files it must not")
            self.assertRegex(found[0][4], r"^N01 index\.html: the homepage is \d\d,\d{3} bytes compressed with its shared files "
                                          r"\(assets/site\.css [\d,]+, assets/home\.css [\d,]+, assets/site\.js [\d,]+, assets/home\.js [\d,]+\), over its 43,000 budget$")
            self.assertGreater(found[0][2], 43_000)
            self.says("N01", "the homepage's own script grew until the page, with its shared CSS and JS, passed 43,000 bytes", [found[0][4]],
                      re.compile(r"^N01 index\.html: the homepage is "), row="N01 homepage total")

    def test_the_homepage_says_so_before_it_reaches_its_budget(self):
        """Audit P2-02: the first sign of a full homepage was a stopped morning build. From HOME_HEADS_UP the build
        still ships, and says how much room is left."""
        self.assertLess(output.HOME_HEADS_UP, output.HOME_BUDGET)
        total = output.home_weight(self.site)[0]
        with mock.patch.object(output, "HOME_HEADS_UP", total + 1):
            self.assertEqual(output.heads_up(self.site), [])
        with mock.patch.object(output, "HOME_HEADS_UP", total):
            self.assertEqual(output.heads_up(self.site), [f"HEADS UP: the homepage is {total:,} of its 43,000 bytes, {43_000 - total:,} left. This build still ships, but one over "
                                                          "the limit stops. Tell Brent in today's summary, while there is still room to trim"])
            self.assertEqual(output.sizes(self.site), [], "a heads-up is not a failure")
        self.assertIn("heads_up", read(os.path.join(ROOT, "validate.py")), "the build's own gate prints it")

    def test_the_shared_css_and_js_have_a_budget_of_their_own(self):
        """D-22 item 2: set in Phase 2, when a real page uses them. site.css and site.js are on every v2 page."""
        self.assertEqual(output.SHARED_FILES, ["assets/site.css", "assets/site.js"])
        now = sum(gz(self.p(f)) for f in output.SHARED_FILES)
        self.assertLessEqual(now, output.SHARED_BUDGET)
        self.assertEqual([f for f in output.sizes(self.site) if f[1] == "assets/"], [])
        with self.changed("assets/site.css", lambda s: s + "/* " + filler(8_000) + " */"):
            found = [f for f in output.sizes(self.site) if f[1] == "assets/"]
            self.assertEqual(len(found), 1)
            self.says("N01", "the shared stylesheet grew by about 4,000 bytes", output.apply_day_one(output.sizes(self.site)),
                      re.compile(r"^N01 assets/: the CSS and JS every page loads \(assets/site\.css [\d,]+, assets/site\.js [\d,]+\) are 1\d,\d{3} bytes compressed together, over their 12,000 budget$"),
                      row="N01 shared CSS and JS")

    def test_an_extras_data_file_over_its_budget(self):
        def pad(s):
            d = json.loads(s)
            d["TEST FIXTURE"] = filler(12_000)
            return json.dumps(d)
        with self.changed("extras/data/trips.json", pad):
            found = [f[4] for f in output.sizes(self.site) if f[1] == "extras/data/trips.json"]
            self.assertEqual(len(found), 1)
            self.assertRegex(found[0], r"^N01 extras/data/trips\.json: \d\d,\d{3} bytes compressed, over its 16,000 budget$")

    def test_mockups_and_blocked_files_are_not_pages(self):
        names = {f[1] for f in output.sizes(self.site)}
        self.assertFalse([n for n in names if n.startswith("v2-design/")], "mockups are review pages, deleted at cutover")
        self.assertNotIn("template.html", names, "a blocked build template is not a page anyone downloads")


class N02Titles(Base):
    def title(self, name, text):
        return self.changed(name, lambda s: re.sub(r"<title>.*?</title>", f"<title>{text}</title>", s, count=1, flags=re.S))

    def test_a_63_character_title(self):
        long = "TEST FIXTURE title that is exactly sixty-three characters long!"
        self.assertEqual(len(long), 63)
        with self.title("about.html", long):
            self.says("N02", "a page title is 63 characters", [f[4] for f in output.titles(self.site)],
                      f'N02 about.html: the title is 63 characters, over 62 ("{long}")')

    def test_an_entity_counts_as_the_one_character_a_reader_sees(self):
        seen = "TEST FIXTURE title, exactly sixty-two characters, Q & A style."
        self.assertEqual(len(seen), 62)
        with self.title("about.html", seen.replace("&", "&amp;")):
            self.assertEqual([f for f in output.titles(self.site) if f[1] == "about.html"], [])

    def test_a_page_with_no_title(self):
        with self.changed("about.html", lambda s: re.sub(r"<title>.*?</title>", "", s, count=1, flags=re.S)):
            self.assertIn("N02 about.html: the page has no title", [f[4] for f in output.titles(self.site)])


class DayOneList(Base):
    """R-11: the dated list of pages that were already over when the checks were switched on."""

    def findings(self):
        return output.sizes(self.site) + output.titles(self.site)

    def test_every_listed_page_really_fails_today_and_names_its_fix(self):
        found = {(f[0], f[1]): f[2] for f in self.findings()}
        for rule, name, measured, limit, phase, what in day_one.KNOWN:
            self.assertEqual(found.get((rule, name)), measured, f"{rule} {name}: the list says {measured}")
            self.assertGreater(measured, limit)
            self.assertRegex(phase, r"^Phase \d")
            self.assertTrue(what)
        self.assertRegex(day_one.MEASURED, r"^\d{4}-\d\d-\d\d$")
        self.assertEqual(output.apply_day_one(self.findings()), [])

    # The list has been empty since Phase 4A (Dec 11, 2026), so the three rules below are shown on a made-up row:
    # a real page changed in the temporary copy, listed with what it then measures. The real list is never touched.
    def listed(self, *rows):
        return mock.patch.object(day_one, "KNOWN", list(rows))

    def test_the_list_is_empty_since_phase_4a(self):
        self.assertEqual(day_one.KNOWN, [])
        self.assertEqual(output.apply_day_one(self.findings(), live=True), [])

    def test_a_listed_page_may_not_get_worse(self):
        page = "extras/trips/index.html"
        with self.changed(page, lambda s: s.replace("</body>", filler(24_000) + "</body>", 1)):
            at = next(f[2] for f in self.findings() if f[:2] == ("N01", page))
            self.assertGreater(at, 12_000)
        row = ("N01", page, at, 12_000, "Phase 4", "TEST FIXTURE: a page that was already over")
        with self.listed(row), self.changed(page, lambda s: s.replace("</body>", filler(24_000) + "</body>", 1)):
            self.assertEqual(output.apply_day_one(self.findings()), [], "a listed page that is no worse is let through")
        with self.listed(row), self.changed(page, lambda s: s.replace("</body>", filler(28_000) + "</body>", 1)):
            said = output.apply_day_one(self.findings())
            self.assertEqual(len(said), 1)
            self.assertRegex(said[0], rf"^N01 extras/trips/index\.html: it is on the day-one list at {at:,} \(measured {day_one.MEASURED}\) and is now \d\d,\d{{3}}\. A listed page may not get worse \(R-11\)$")

    def test_a_listed_page_that_passes_again_must_come_off_the_list(self):
        with self.listed(("N02", "extras/index.html", 70, 62, "Phase 4", "TEST FIXTURE: a title that was too long and is fine now")):
            self.assertEqual(output.apply_day_one(self.findings()),
                             ["N02 extras/index.html: it is on the day-one list (src/checks/day_one.py) but passes now. Take it off the list, so the list only shrinks"])

    def test_the_list_must_be_empty_before_the_site_goes_live(self):
        long = "TEST FIXTURE title that is exactly sixty-three characters long!"
        with self.listed(("N02", "extras/index.html", 63, 62, "Phase 4", "TEST FIXTURE")), \
                self.changed("extras/index.html", lambda s: re.sub(r"<title>.*?</title>", f"<title>{long}</title>", s, count=1, flags=re.S)):
            self.assertEqual(output.apply_day_one(self.findings()), [], "listed and no worse: let through while the site is a preview")
            self.assertEqual(output.apply_day_one(self.findings(), live=True),
                             ["R-11 the day-one list still has 1 entry; it must be empty before the site goes live (src/stage.json)"])

    def test_a_page_that_is_not_listed_gets_no_allowance(self):
        with self.changed("about.html", lambda s: s.replace("</body>", filler(40_000) + "</body>", 1)):
            self.assertEqual(len(output.apply_day_one(self.findings())), 1)


class N03PrivateFiles(Base):
    def test_a_new_private_file_with_no_rule(self):
        with self.changed("secrets.py", lambda s: "# TEST FIXTURE, not real\n"):
            self.says("N03", "a new script was added to the site's root with no 404 rule", output.private_files_blocked(self.site),
                      "N03 secrets.py: it is not on the public list, but /secrets.py is not blocked by a 404 rule in netlify.toml")

    def test_the_gap_v1_had_a_template_open_at_its_short_address(self):
        """Until Dec 9, 2026 the build templates were blocked at /x.html but open at /x. All three are retired on v2
        (template.html in Phase 2, D-02; the widget and developers templates in Phase 3B), and main keeps them until
        cutover, so their rules stay in netlify.toml. A copy that comes back (a bad merge) shows the rule: each
        needs both of its addresses blocked."""
        for name in ("template", "widget.tpl", "developers.tpl"):
            self.assertFalse(os.path.exists(self.p(name + ".html")), name)
        for name in ("widget.tpl", "developers.tpl"):
            with self.subTest(template=name), self.changed(name + ".html", lambda s: "<!doctype html><title>TEST FIXTURE</title>"):
                self.assertEqual(output.private_files_blocked(self.site), [])
                with self.changed("netlify.toml", lambda s: without_rule(s, "/" + name)):
                    self.assertEqual(output.private_files_blocked(self.site),
                                     [f"N03 {name}.html: it is not on the public list, but /{name} is not blocked by a 404 rule in netlify.toml"])

    def test_a_template_that_comes_back_is_still_blocked(self):
        """main keeps template.html until cutover, so its two rules stay in netlify.toml: a copy that reappears here
        (a bad merge) is private at both addresses."""
        with self.changed("template.html", lambda s: "<!doctype html><title>TEST FIXTURE</title>"):
            self.assertEqual(output.private_files_blocked(self.site), [])
            with self.changed("netlify.toml", lambda s: without_rule(s, "/template")):
                self.assertEqual(output.private_files_blocked(self.site),
                                 ["N03 template.html: it is not on the public list, but /template is not blocked by a 404 rule in netlify.toml"])

    def test_v2s_sources_need_their_rule(self):
        with self.changed("netlify.toml", lambda s: without_rule(s, "/src/*")):
            said = output.private_files_blocked(self.site)
            self.assertIn("N03 src/checks/output.py: it is not on the public list, but /src/checks/output.py is not blocked by a 404 rule in netlify.toml", said)
            self.assertTrue(all(m.startswith("N03 src/") for m in said), said)

    def test_a_private_page_in_a_folder_is_checked_at_both_its_addresses(self):
        with self.changed("notes/draft.html", lambda s: "<!doctype html><title>TEST FIXTURE</title>"):
            self.assertEqual(output.private_files_blocked(self.site),
                             ["N03 notes/draft.html: it is not on the public list, but /notes/draft and /notes/draft.html are not blocked by a 404 rule in netlify.toml"])

    def test_the_repo_adds_the_folders_a_staged_build_leaves_out(self):
        self.assertFalse(os.path.exists(self.p("tests")), "the build's staged copy has no tests/ folder")
        with self.changed("netlify.toml", lambda s: without_rule(s, "/tests/*")):
            self.assertEqual(output.private_files_blocked(self.site), [], "the build alone cannot see tests/")
            said = output.private_files_blocked(self.site, ROOT)
            self.assertIn("N03 tests/test_bundle.py: it is not on the public list, but /tests/test_bundle.py is not blocked by a 404 rule in netlify.toml", said)

    def test_the_site_must_be_served_from_the_folder_that_leaves_private_files_out(self):
        """D-22 item 3, the capital-letter gap. A 404 rule matches by exact letter case, so the rules are only a second
        lock: the first is that the private files are never published (main's public_folder.py, PR #82)."""
        self.assertEqual(output.published_folder(self.site), [])
        with self.changed("netlify.toml", lambda s: s.replace('publish = "_public"', 'publish = "."')):
            said = output.private_files_blocked(self.site)
            self.says("N03", "netlify.toml was set to publish the repo's own folder again, as it did before Dec 9", said,
                      re.compile(r'^N03 netlify\.toml: \[build\] publish must be "_public", not "\."'), row="N03 capital letters")
            self.assertEqual(len(said), 1)
        with self.changed("netlify.toml", lambda s: s.replace('command = "python3 public_folder.py && python3 scripts/indexnow.py _public clubhousetonight.com"', 'command = ""')):
            self.assertRegex(output.published_folder(self.site)[0], r'^N03 netlify\.toml: \[build\] command must be "python3 public_folder\.py && python3 scripts/indexnow\.py _public clubhousetonight\.com", not ""')
        with self.changed("netlify.toml", lambda s: s.replace(" && python3 scripts/indexnow.py _public clubhousetonight.com", "")):
            self.assertRegex(output.published_folder(self.site)[0], r'^N03 netlify\.toml: \[build\] command must be ')   # main's command, word for word
        with self.changed("public_folder.py", None):
            self.assertEqual(output.published_folder(self.site), ["N03 public_folder.py is missing: it makes _public/, the only folder Netlify may serve"])

    def test_the_published_folder_holds_only_files_that_are_public_by_design(self):
        """The real script, run on this repo: what it would publish is on the public list, and a private file written
        with capital letters stays out (the address that got through on the live site was /Build.py)."""
        import public_folder as pf
        froms = pf.blocks(read(os.path.join(ROOT, "netlify.toml")))
        would = pf.public_files(self.site, froms)
        self.assertIn("index.html", would)
        self.assertEqual([f for f in would if not output.public_by_design(f)], [])
        with self.changed("Build.PY", lambda s: "# TEST FIXTURE\n"), self.changed("SRC/Notes.md", lambda s: "TEST FIXTURE\n"):
            would = pf.public_files(self.site, froms)
            self.assertEqual([f for f in would if f.lower() in ("build.py", "src/notes.md")], [])

    def test_a_local_copy_of_the_published_folder_is_not_checked_twice(self):
        with self.changed("_public/index.html", lambda s: "<!doctype html><title>TEST FIXTURE</title>"):
            self.assertNotIn("_public/index.html", output.site_files(self.site))

    def test_dotfiles_and_netlify_toml_are_never_served(self):
        for name in (".gitignore", "netlify.toml", ".github/workflows/x.yml"):
            self.assertTrue(nr.never_served(name))
        self.assertFalse(nr.never_served("data.js"))

    def test_the_public_list_does_not_let_a_template_through(self):
        for name in ("template.html", "widget.tpl.html", "developers.tpl.html", "sw.tpl.js", "build.py", "checked.json", "src/stage.json", "v2-design/src/make.py"):
            self.assertFalse(output.public_by_design(name), name)
        for name in ("index.html", "rhop.html", "schedule.json", "weekly-rhop.md", "extras/watch/christmas/index.html", "extras/data/world.json",
                     "f96a2476a2e3ad8e9d79ae4c5d028d2c.txt", "v2-design/home.html", "assets/site.css", "beta/slc-receipts/index.html"):
            self.assertTrue(output.public_by_design(name), name)


class N04JavaScript(Base):
    def test_a_syntax_error_in_a_js_file(self):
        with self.changed("sw.js", lambda s: s + "\nfunction (\n"):
            self.says("N04", "sw.js was given a syntax error", output.js_syntax(self.site),
                      re.compile(r"^N04 sw\.js: JavaScript syntax error: .+ \(line \d+\)$"))

    def test_a_syntax_error_in_an_inline_script(self):
        with self.changed("about.html", lambda s: s.replace("</body>", "<script>const TEST_FIXTURE = ;</script></body>", 1)):
            said = output.js_syntax(self.site)
            self.assertEqual(len(said), 1)
            self.assertRegex(said[0], r"^N04 about\.html inline script \d+: JavaScript syntax error: Unexpected token ';'")

    def test_a_plain_script_using_import(self):
        with self.changed("about.html", lambda s: s.replace("</body>", '<script>import x from "/assets/x.js";</script></body>', 1)):
            said = output.js_syntax(self.site)
            self.assertEqual(len(said), 1)
            self.assertRegex(said[0], r"^N04 about\.html inline script \d+: a plain script uses import or export, which only works in a module")

    def test_a_plain_script_using_export(self):
        with self.changed("assets/trips.js", lambda s: s + "\nexport const TEST_FIXTURE = 1;\n"):   # v1's extras/ui/extras.js until Phase 4B retired it
            said = output.js_syntax(self.site)
            self.assertEqual(len(said), 1)
            self.assertRegex(said[0], r"^N04 assets/trips\.js: a plain script uses import or export")

    def test_a_module_script_may_import_and_still_gets_its_syntax_checked(self):
        with self.changed("about.html", lambda s: s.replace("</body>", '<script type="module">import x from "/assets/x.js"; export const y = 1;</script></body>', 1)):
            self.assertEqual(output.js_syntax(self.site), [])
        with self.changed("about.html", lambda s: s.replace("</body>", '<script type="module">import x from ;</script></body>', 1)):
            self.assertEqual(len(output.js_syntax(self.site)), 1)

    def test_data_blocks_are_not_javascript_and_the_widget_may_await(self):
        kinds = {i["name"]: i["kind"] for i in output.scripts(self.site)}
        self.assertEqual(kinds["widget.js"], "async-body")
        self.assertIn("await", read(self.p("widget.js")))
        self.assertIn("application/ld+json", read(self.p("index.html")))
        self.assertEqual(output.js_syntax(self.site), [])
        with self.changed("widget.js", lambda s: s + "\nlet = ;\n"):
            self.assertEqual(len(output.js_syntax(self.site)), 1)

    def test_v2s_own_build_code_is_checked(self):
        self.assertIn("src/checks/data_rules.js", [i["name"] for i in output.scripts(self.site)])


class N09FeedFormats(Base):
    def row(self, change):
        def edit(s):
            sj = json.loads(s)
            day = next(d for d in sj["days"] if d["bravo"])
            change(day["bravo"][0])
            return json.dumps(sj)
        return self.changed("schedule.json", edit)

    def first(self):
        sj = json.loads(read(self.p("schedule.json")))
        day = next(d for d in sj["days"] if d["bravo"])
        return day["date"], day["bravo"][0]

    def test_a_short_colour(self):
        d, r = self.first()
        with self.row(lambda x: x.update(color="#f0a")):
            self.says("N09", "a show colour in schedule.json was shortened to #f0a", output.feed_formats(self.site),
                      f'N09 schedule.json {d} bravo {r["show"]}: colour "#f0a" must be a six-digit #RRGGBB colour')

    def test_a_colour_that_is_not_the_shows_bright_one(self):
        with self.row(lambda x: x.update(color="#101010")):
            self.assertTrue(any("is not the show's bright colour in data.js" in m for m in output.feed_formats(self.site)))

    def test_a_time_written_the_wrong_way(self):
        d, r = self.first()
        with self.row(lambda x: x.update(time="9:00 p.m.")):
            self.assertIn(f'N09 schedule.json {d} bravo {r["show"]}: time "9:00 p.m." must read like "9:00 PM", or "Wed 3:30 AM" after midnight',
                          output.feed_formats(self.site))

    def test_a_title_that_lost_its_shape(self):
        with self.row(lambda x: x.update(title="Good Vibes Only (S16E13)")):
            self.assertTrue(any('must keep the "S16 E12 · Title" shape' in m for m in output.feed_formats(self.site)))

    def test_a_missing_field(self):
        with self.row(lambda x: x.pop("start")):
            self.assertTrue(any("lost its field(s) start" in m for m in output.feed_formats(self.site)))

    def test_an_after_midnight_airing_must_carry_its_weekday(self):
        def edit(s):
            sj = json.loads(s)
            for day in sj["days"]:
                for x in day["bravo"]:
                    if x.get("start", "")[:10] > day["date"]:
                        x["time"] = x["time"].split(" ", 1)[1]
                        return json.dumps(sj)
            self.skipTest("no after-midnight airing in this week's schedule")
        with self.changed("schedule.json", edit):
            self.assertTrue(any("it airs after midnight, so its time must carry the weekday" in m for m in output.feed_formats(self.site)))


class N10CalendarIds(Base):
    """A calendar app follows an event by its ID, so v2 must make exactly the IDs v1 makes (PLAN 2.2 item 2)."""

    def calendar_for(self, day, break_rule=False):
        """The event IDs this working tree's code makes from one fixture day's data."""
        work = tempfile.mkdtemp(prefix="ct-cal-", dir=self.tmp)
        site = os.path.join(work, "site")
        shutil.copytree(self.site, site)
        uids.parity.apply_fixture(os.path.join(uids.HERE, day), site)
        if break_rule:
            rule = 'uid = f"{slug(show)}-{key}@clubhousetonight.com"'
            code = read(os.path.join(site, "calfeed.py"))
            self.assertEqual(code.count(rule), 1, "calfeed.py's ID rule has moved; point this test at it")
            write(os.path.join(site, "calfeed.py"), code.replace(rule, 'uid = f"{slug(show)}_{key}@clubhousetonight.com"'))
        return uids.make_calendar(site, uids.moment(day))

    def test_a_changed_id_rule_is_caught(self):
        v1, _ = uids.recorded("day-dec08")
        said = output.calendar_ids_match(v1, self.calendar_for("day-dec08", break_rule=True), "day-dec08")
        self.says("N10", "the ID rule in calfeed.py was changed by one character (a hyphen became an underscore)", said,
                  re.compile(r"^N10 calendar\.ics \(day-dec08\): 26 event ID\(s\) v1 makes are gone: below-deck-20261130@"))
        self.assertRegex(said[1], r"^N10 calendar\.ics \(day-dec08\): 26 event ID\(s\) v1 never made: below-deck_20261130@")
        self.assertEqual(len(said), 2)   # the other 17 IDs (WWHL nights, premieres) come from rules this change did not touch

    def test_the_event_ids_equal_v1s_on_every_fixture_day(self):
        days = uids.days()
        self.assertGreaterEqual(len(days), 3)
        for day in days:
            with self.subTest(day=day):
                v1, notes = uids.recorded(day)
                self.assertGreater(len(v1), 30)
                self.assertRegex(" ".join(notes), r"from main at [0-9a-f]{7}", "the list must say which commit of main made it")
                made = self.calendar_for(day)
                self.assertEqual(output.calendar_ids_match(v1, made, day), [])
                self.assertEqual(made, v1, "same IDs, in the same order")

    def test_the_recorded_days_cover_a_double_episode_and_an_untimed_premiere(self):
        v1, _ = uids.recorded("day-dec08")
        self.assertEqual([x for x in v1 if x.startswith("wife-swap-rh-edition-20261230")],
                         ["wife-swap-rh-edition-20261230@clubhousetonight.com"])   # "S2 E1–2": one row, one event
        self.assertIn("rhonj-20270119@clubhousetonight.com", v1)              # a premiere with a date and no time yet

    def ids_of(self, episodes, airings=None):
        """The IDs calfeed.py gives these rows."""
        out = os.path.join(tempfile.mkdtemp(prefix="ct-ids-", dir=self.tmp), "calendar.ics")
        calfeed.write({"UPDATED": "2026-12-24", "EPISODES": episodes, "WWHL": {"airings": airings or {}}}, {}, out)
        return re.findall(r"^UID:(.+?)@clubhousetonight\.com\s*$", read(out), re.M)

    def test_an_id_stays_when_the_number_or_the_time_is_filled_in(self):
        """D-50: the old IDs held the episode number and the time, so filling one in replaced the event."""
        for row in (["2026-12-30", None, "RHOSLC", "S7 \u00b7 new episode"], ["2026-12-30", "20:00", "RHOSLC", "S7 \u00b7 new episode"],
                    ["2026-12-30", "20:00", "RHOSLC", "S7 E16 \u00b7 A Title"]):
            with self.subTest(row=row):
                self.assertEqual(self.ids_of([row]), ["rhoslc-20261230"])

    def test_wwhl_ids_never_restart_with_the_season(self):
        """D-50: WWHL counts from 1 again on Jan 4, so IDs made from its episode number came round again every season."""
        ids = self.ids_of([], {"2026-01-05": [1, "2026-01-05 21:00", "ok"], "2027-01-04": [1, "2027-01-05 03:30", "ok"]})
        self.assertEqual(ids, ["wwhl-20260105", "wwhl-20270104"])   # the viewing night, not the clock's date

    def test_two_episodes_of_one_show_on_one_date_get_two_ids(self):
        two = [["2026-12-23", "21:00", "RHOP", "S1 E6 \u00b7 A"], ["2026-12-23", "22:00", "RHOP", "S1 E7 \u00b7 B"]]
        self.assertEqual(self.ids_of(two), ["rhop-20261223", "rhop-20261223-2"])

    def test_one_id_more_or_less_is_named(self):
        v1 = ["a@x", "b@x", "c@x"]
        self.assertEqual(output.calendar_ids_match(v1, ["a@x", "b@x"], "t"), ["N10 calendar.ics (t): 1 event ID(s) v1 makes are gone: c@x"])
        self.assertEqual(output.calendar_ids_match(v1, v1 + ["d@x"], "t"), ["N10 calendar.ics (t): 1 event ID(s) v1 never made: d@x"])
        self.assertEqual(output.calendar_ids_match(v1, v1 + ["a@x"], "t"), ["N10 calendar.ics (t): an event ID is listed twice"])
        self.assertEqual(output.calendar_ids_match(v1, list(reversed(v1)), "t"), [])

    def test_an_event_id_listed_twice(self):
        first = re.search(r"^UID:(.+)$", read(self.p("calendar.ics")), re.M).group(1).strip()
        with self.changed("calendar.ics", lambda s: s.replace("END:VCALENDAR", f"BEGIN:VEVENT\nUID:{first}\nEND:VEVENT\nEND:VCALENDAR")):
            self.says("N10", "one calendar event ID appears twice", output.calendar_ids(self.site),
                      f"N10 calendar.ics lists the event ID {first} twice, so subscribers would see a duplicate")


class N11Sitemap(Base):
    def test_a_page_missing_from_the_sitemap(self):
        with self.changed("sitemap.xml", lambda s: s.replace("<url><loc>https://clubhousetonight.com/about</loc></url>", "")):
            self.says("N11", "the About page was taken out of sitemap.xml", output.sitemap(self.site),
                      "N11 about.html: a public page that is not in sitemap.xml (expected https://clubhousetonight.com/about)")

    def test_a_new_page_that_nobody_added(self):
        with self.changed("extras/new/index.html", lambda s: "<!doctype html><title>TEST FIXTURE</title>"):
            self.assertEqual(output.sitemap(self.site), ["N11 extras/new/index.html: a public page that is not in sitemap.xml (expected https://clubhousetonight.com/extras/new/)"])

    def test_the_sitemap_lists_a_page_that_is_noindex(self):
        with self.changed("sitemap.xml", lambda s: s.replace("</urlset>", "<url><loc>https://clubhousetonight.com/me</loc></url></urlset>")):
            self.assertEqual(output.sitemap(self.site), ["N11 sitemap.xml lists https://clubhousetonight.com/me, which is not a public, indexable page of this build"])

    def test_the_sitemap_lists_a_page_that_does_not_exist_or_lists_one_twice(self):
        with self.changed("sitemap.xml", lambda s: s.replace("</urlset>", "<url><loc>https://clubhousetonight.com/gone</loc></url><url><loc>https://clubhousetonight.com/about</loc></url></urlset>")):
            self.assertEqual(output.sitemap(self.site), ["N11 sitemap.xml lists https://clubhousetonight.com/about twice",
                                                         "N11 sitemap.xml lists https://clubhousetonight.com/gone, which is not a public, indexable page of this build"])

    def test_the_five_extras_pages_are_already_listed(self):
        """The plan expected these on the day-one list. main's build already lists them, so nothing needs an allowance."""
        listed = read(self.p("sitemap.xml"))
        for u in ("/extras/", "/extras/watch/", "/extras/watch/christmas/", "/extras/trips/", "/extras/rewatch/rhobh/"):
            self.assertIn(f"<loc>https://clubhousetonight.com{u}</loc>", listed)
        self.assertFalse([k for k in day_one.KNOWN if k[0] == "N11"])


class N12OldAddresses(Base):
    def test_a_v1_address_that_stopped_answering(self):
        with self.changed("about.html", None):
            self.says("N12", "the About page was deleted with no redirect", output.v1_addresses_kept(self.site),
                      "N12 /about: v1 served this address (src/checks/v1_addresses.txt); this build neither serves it nor sends it on with a 301")

    def test_a_301_keeps_the_old_address_alive(self):
        rule = '\n[[redirects]]\n  from = "/about"\n  to = "/"\n  status = 301\n'
        with self.changed("about.html", None), self.changed("netlify.toml", lambda s: s + rule):
            self.assertEqual(output.v1_addresses_kept(self.site), [])

    def test_blocking_a_v1_address_counts_as_losing_it(self):
        rule = '\n[[redirects]]\n  from = "/schedule.json"\n  to = "/404.html"\n  status = 404\n  force = true\n'
        with self.changed("netlify.toml", lambda s: s + rule):
            self.assertEqual(output.v1_addresses_kept(self.site),
                             ["N12 /schedule.json: v1 served this address (src/checks/v1_addresses.txt); this build neither serves it nor sends it on with a 301"])

    def test_the_recorded_list_holds_the_addresses_people_use(self):
        listed = output._v1_list()
        for u in ("/", "/about", "/widget", "/developers", "/me", "/schedule.json", "/history.json", "/calendar.ics", "/tonight.txt", "/weekly.md",
                  "/extras/", "/extras/trips/", "/holiday-schedule", "/sw.js", "/widget.js"):
            self.assertIn(u, listed)
        for leaked in output.CLOSED_ON_PURPOSE:
            self.assertNotIn(leaked, listed)


class N14Stage(Base):
    """Every test starts from a copy set up as the preview, whichever stage the repo itself is in, so these rules are
    proved the same way before and after the cutover. test_this_repo holds the repo's own three parts together."""
    GUARD = '\n    X-Robots-Tag = "noindex, nofollow"'

    def setUp(self):
        toml, stage = read(self.p("netlify.toml")), read(self.p("src/stage.json"))
        self.addCleanup(write, self.p("netlify.toml"), toml)
        self.addCleanup(write, self.p("src/stage.json"), stage)
        write(self.p("src/stage.json"), json.dumps({"stage": "preview"}))
        if self.GUARD not in toml:
            first = re.compile(r'(\[\[headers\]\]\n  for = "/\*"\n  \[headers\.values\])')
            toml, n = first.subn(lambda m: m.group(1) + self.GUARD, toml, count=1)
            self.assertEqual(n, 1, "netlify.toml has no header rule for /*")
            write(self.p("netlify.toml"), toml)
        if not os.path.isdir(self.p("v2-design")):
            write(self.p("v2-design/index.html"), "<!-- TEST FIXTURE -->")
            self.addCleanup(shutil.rmtree, self.p("v2-design"), ignore_errors=True)
        self.assertEqual(output.stage_guard(self.site), [], "the preview the tests start from must pass")

    def stage(self, value):
        return self.changed("src/stage.json", lambda s: json.dumps({"stage": value}))

    def no_guard(self):
        return self.changed("netlify.toml", lambda s: s.replace(self.GUARD, "", 1))

    def test_a_preview_without_its_noindex_header(self):
        with self.no_guard():
            self.says("N14", "the preview's noindex header was removed while the site is still marked preview", output.stage_guard(self.site),
                      "N14 this build is marked preview (src/stage.json), but netlify.toml no longer sends X-Robots-Tag: noindex on /*, so search engines could index the preview")

    def test_live_with_the_header_still_on_or_the_mockups_still_there(self):
        with self.stage("live"):
            self.assertEqual(output.stage_guard(self.site), [
                "N14 this build is marked live (src/stage.json), but netlify.toml still sends X-Robots-Tag: noindex on /*, which would take the site out of search",
                "N14 this build is marked live (src/stage.json), but the /v2-design/ mockups are still here; the cutover deletes them"])

    def test_live_passes_only_when_all_three_moved_together(self):
        moved = self.p("v2-design") + ".moved"
        with self.stage("live"), self.no_guard():
            os.rename(self.p("v2-design"), moved)
            try:
                self.assertEqual(output.stage_guard(self.site), [])
            finally:
                os.rename(moved, self.p("v2-design"))

    def test_an_unknown_stage_or_a_missing_marker(self):
        with self.stage("beta"):
            self.assertEqual(output.stage_guard(self.site), ['N14 src/stage.json: stage must be "preview" or "live", not \'beta\''])
        with self.changed("src/stage.json", None):
            self.assertRegex(output.stage_guard(self.site)[0], r"^N14 src/stage\.json is missing or unreadable")

    def test_this_repo(self):
        """Was "today it is a preview". It holds on both sides of the cutover: a known stage, and all three parts agree."""
        self.assertIn(output.stage(ROOT), ("preview", "live"))
        self.assertEqual(output.stage_guard(ROOT), [])


class N16Noindex(Base):
    def test_the_me_page_without_its_robots_tag(self):
        with self.changed("me.html", lambda s: s.replace('<meta name="robots" content="noindex, nofollow">', "")):
            self.says("N16", "the /me page lost its noindex tag", output.noindex(self.site),
                      'N16 me.html: it must carry <meta name="robots" content="noindex">; this page is not meant for search results')

    def test_a_feed_that_lost_its_header_even_while_the_preview_guard_is_on(self):
        with self.changed("netlify.toml", lambda s: without_header(s, "/*.json", "X-Robots-Tag")):
            said = output.noindex(self.site)
            self.assertIn("N16 /schedule.json: the feed lost its X-Robots-Tag: noindex header in netlify.toml (the pages are what should rank, not the raw feeds)", said)
            self.assertIn("N16 /history.json: the feed lost its X-Robots-Tag: noindex header in netlify.toml (the pages are what should rank, not the raw feeds)", said)
            self.assertEqual(len(said), 2)

    def test_a_rewatch_page_that_is_not_in_search_yet(self):
        """Brent, Dec 30, 2026: one page per rewatch guide for now (IN_SEARCH in scripts/extras/rewatch.py)."""
        with self.changed("extras/rewatch/rhod/season-1/index.html", lambda s: s.replace('<meta name="robots" content="noindex">', "")):
            self.assertEqual(output.noindex(self.site), ['N16 extras/rewatch/rhod/season-1/index.html: it must carry <meta name="robots" content="noindex">; this page is not meant for search results'])

    def test_the_404_and_beta_pages_are_held_too(self):
        for name in ("404.html", "beta/slc-receipts/index.html"):
            with self.subTest(name=name), self.changed(name, lambda s: re.sub(r'<meta name="robots"[^>]*>', "", s)):
                self.assertEqual(output.noindex(self.site), [f'N16 {name}: it must carry <meta name="robots" content="noindex">; this page is not meant for search results'])


class N18OwnHostsOnly(Base):
    def add(self, name, text):
        return self.changed(name, lambda s: s.replace("</body>", text + "</body>", 1) if "</body>" in s else s + "\n" + text + "\n")

    def test_a_script_from_another_host(self):
        with self.add("about.html", '<script src="https://cdn.example.com/lib.js"></script>'):
            self.says("N18", "a page was given a script from another host", output.own_hosts_only(self.site),
                      "N18 about.html: loads https://cdn.example.com/lib.js from cdn.example.com; pages may load only from this site and the two analytics hosts")

    def test_every_other_way_of_loading_something(self):
        cases = [
            ("about.html", '<img src="//img.example.com/a.png" alt="">', "img.example.com"),
            ("about.html", '<link rel="stylesheet" href="https://fonts.example.com/css">', "fonts.example.com"),
            ("about.html", '<link rel="preconnect" href="https://pre.example.com">', "pre.example.com"),
            ("about.html", '<img srcset="/a.png 1x, https://set.example.com/b.png 2x" alt="">', "set.example.com"),
            ("about.html", '<iframe src="https://frame.example.com/"></iframe>', "frame.example.com"),
            ("assets/extras.css", '.x{background:url(https://bg.example.com/x.png)}', "bg.example.com"),
            ("assets/extras.css", '@import "https://import.example.com/x.css";', "import.example.com"),
            ("sw.js", 'fetch("https://api.example.com/x");', "api.example.com"),
            ("sw.js", 'const TEST_FIXTURE = document.createElement("script"); TEST_FIXTURE.src = "https://tag.example.com/t.js";', "tag.example.com"),
            ("sw.js", 'navigator.sendBeacon("https://beacon.example.com/b", "x");', "beacon.example.com"),
            ("sw.js", 'new WebSocket("wss://ws.example.com/s");', "ws.example.com"),
        ]
        for name, text, host in cases:
            with self.subTest(host=host), self.add(name, text):
                said = output.own_hosts_only(self.site)
                self.assertEqual(len(said), 1, said)
                self.assertRegex(said[0], r"^N18 %s: loads .+ from %s; pages may load only" % (re.escape(name), re.escape(host)))

    def test_links_to_other_sites_are_not_loads(self):
        with self.add("about.html", '<a href="https://www.bravotv.com/schedule">Bravo</a><link rel="canonical" href="https://example.com/x">'):
            self.assertEqual(output.own_hosts_only(self.site), [])

    def test_the_two_analytics_hosts_and_the_sites_own_address_are_allowed(self):
        """The homepage loads analytics from its shared script (v2). The rule must be able to read both addresses
        there, or a third one written the same way would pass unseen."""
        shared = read(self.p("assets/site.js"))
        seen = output.loads(shared)
        self.assertIn("https://static.cloudflareinsights.com/beacon.min.js", seen)
        self.assertIn("https://cloud.umami.is/script.js", seen)
        self.assertEqual(output.own_hosts_only(self.site), [])
        self.assertEqual(output.ANALYTICS_HOSTS, {"static.cloudflareinsights.com", "cloud.umami.is"})

    def test_a_third_host_in_the_shared_script_is_caught(self):
        swap = lambda s: s.replace('s.src = "https://cloud.umami.is/script.js"', 's.src = "https://tracker.example.com/t.js"', 1)
        with self.changed("assets/site.js", swap):
            self.assertIn("N18 assets/site.js: loads https://tracker.example.com/t.js from tracker.example.com; pages may load only from this site and the two analytics hosts",
                          output.own_hosts_only(self.site))

    def test_the_shared_scripts_make_no_request_the_rule_cannot_read(self):
        """Every request the two scripts can make, by any route the rule knows, goes to this site or the two hosts;
        and neither script builds an address the rule could not read (a script's .src set from a variable)."""
        for name in ("assets/site.js", "assets/home.js"):
            js = read(self.p(name))
            hosts = {m.group(1) for m in map(output.HOSTED.match, output.loads(js)) if m}
            self.assertLessEqual(hosts, output.ANALYTICS_HOSTS, f"{name} loads from {hosts}")
            self.assertEqual(re.findall(r"\.src\s*=(?!\s*[\"'`])[^;]+", js), [], f"{name} sets a .src the rule cannot read")


class N24SafeLinks(Base):
    """No link or source in a published page runs script (audit SEC-02, Dec 23, 2026): a javascript: link from data.js
    shipped on the homepage and every check passed."""

    def add(self, name, text):
        return self.changed(name, lambda s: s.replace("</body>", text + "</body>", 1))

    def test_a_javascript_link_on_the_homepage(self):
        with self.add("index.html", '<a href="javascript:alert(document.domain)" data-fact="src">Source: TEST FIXTURE</a>'):
            self.says("N24", "a Source link on the homepage was given a javascript: address", output.safe_links(self.site),
                      'N24 index.html: <a href> starts with "javascript:", so it would run code on this site when it is tapped or loaded; every link and source must be a web address')

    def test_every_disguise_a_browser_still_runs(self):
        cases = [
            ('<a href="  JaVaScRiPt:alert(1)">x</a>', "a", "href", "javascript"),
            ('<a href="&#106;avascript:alert(1)">x</a>', "a", "href", "javascript"),
            ('<a href="java&#x09;script:alert(1)">x</a>', "a", "href", "javascript"),
            ('<a href="java\nscript:alert(1)">x</a>', "a", "href", "javascript"),
            ("<a href='\x01javascript:alert(1)'>x</a>", "a", "href", "javascript"),
            ("<a href=javascript:alert(1)>x</a>", "a", "href", "javascript"),
            ('<a href="vbscript:msgbox(1)">x</a>', "a", "href", "vbscript"),
            ('<iframe src="data:text/html,TEST FIXTURE"></iframe>', "iframe", "src", "data"),
            ('<script src="data:text/javascript,void 0"></script>', "script", "src", "data"),
            ('<img alt="" srcset="/a.png 1x, javascript:alert(1) 2x">', "img", "srcset", "javascript"),
            ('<form action="javascript:alert(1)"></form>', "form", "action", "javascript"),
            ('<button formaction="javascript:alert(1)">x</button>', "button", "formaction", "javascript"),
            ('<svg><a xlink:href="javascript:alert(1)"><text>x</text></a></svg>', "a", "xlink:href", "javascript"),
            ('<object data="data:text/html,TEST FIXTURE"></object>', "object", "data", "data"),
        ]
        for text, tag, attr, scheme in cases:
            with self.subTest(text=text), self.add("about.html", text):
                self.assertEqual(output.safe_links(self.site),
                                 [f'N24 about.html: <{tag} {attr}> starts with "{scheme}:", so it would run code on this site when it is tapped or loaded; every link and source must be a web address'])

    def test_pages_in_folders_too(self):
        with self.add("extras/trips/index.html", '<a href="javascript:void(0)">TEST FIXTURE</a>'):
            self.assertEqual(len(output.safe_links(self.site)), 1)

    def test_ordinary_links_are_fine(self):
        text = ('<a href="https://www.bravotv.com/schedule">a</a><a href="http://example.com/">b</a><a href="/rhony">c</a>'
                '<a href="#days">d</a><a href="mailto:test@example.com">e</a><a href="tel:+15555550100">f</a>'
                '<a href="webcal://clubhousetonight.com/calendar.ics">g</a><a href="javascript-guide.html">h</a>'
                '<a href="/data:x">i</a><img alt="" src="/icon-192.png"><a data-fact="javascript:">j</a>')
        with self.add("about.html", text):
            self.assertEqual(output.safe_links(self.site), [])

    def test_it_is_in_the_run(self):
        src = read(os.path.join(ROOT, "src", "checks", "output.py"))
        self.assertRegex(src.split("def run(build, root=None):")[1], r"\bsafe_links\b")
        with self.add("index.html", '<a href="javascript:alert(1)">TEST FIXTURE</a>'):
            self.assertTrue(any(m.startswith("N24 index.html: <a href>") for m in output.run(self.site, ROOT)))


class N25OneDay(Base):
    """The homepage, schedule.json and tonight.txt are about the same night (audit DATA-08, Dec 23, 2026): nothing compared
    them, so a build could ship two different "tonights"."""

    def test_the_built_files_agree(self):
        self.assertEqual(output.one_day(self.site), [])

    def test_a_homepage_drawn_for_another_night(self):
        with self.changed("index.html", lambda s: re.sub(r'("ct-data">\{"day":")[^"]+', r"\g<1>2001-01-01", s, count=1)):
            self.says("N25", "the homepage was drawn for a different night than schedule.json", output.one_day(self.site),
                      re.compile(r"^N25 the homepage is drawn for 2001-01-01, but schedule\.json's tonight is \d{4}-\d\d-\d\d: "))

    def test_a_tonight_txt_for_another_night(self):
        with self.changed("tonight.txt", lambda s: re.sub(r"(?m)^TONIGHT · .*$", "TONIGHT · MON, JAN 1", s, count=1)):
            found = output.one_day(self.site)
            self.assertEqual(len(found), 1, found)
            self.assertRegex(found[0], r'^N25 tonight\.txt says "TONIGHT · MON, JAN 1", but schedule\.json\'s tonight is ')

    def test_it_is_in_the_run(self):
        with self.changed("index.html", lambda s: re.sub(r'("ct-data">\{"day":")[^"]+', r"\g<1>2001-01-01", s, count=1)):
            self.assertTrue(any(m.startswith("N25 ") for m in output.run(self.site, ROOT)))


class N19Cookies(Base):
    def test_a_script_that_sets_a_cookie(self):
        with self.changed("sw.js", lambda s: s + '\ndocument.cookie = "TEST_FIXTURE=1";\n'):
            self.says("N19", "a script was given a line that sets a cookie", output.no_cookies(self.site),
                      "N19 sw.js: it reads or sets a cookie; this site uses none (no cookies, no cookie banner)")

    def test_a_header_that_sets_a_cookie(self):
        block = '\n[[headers]]\n  for = "/about"\n  [headers.values]\n    Set-Cookie = "TEST_FIXTURE=1"\n'
        with self.changed("netlify.toml", lambda s: s + block):
            self.assertEqual(output.no_cookies(self.site), ["N19 netlify.toml: the header block for /about sets a cookie; this site uses none"])

    def test_a_function_that_sends_a_cookie(self):
        with self.changed("netlify/functions/test-fixture.js", lambda s: 'exports.handler = async () => ({ statusCode: 200, headers: { "Set-Cookie": "a=1" } });\n'):
            self.assertEqual(output.no_cookies(self.site), ["N19 netlify/functions/test-fixture.js: a function sends a Set-Cookie header; this site uses no cookies"])

    def test_saying_no_cookies_in_plain_words_is_fine(self):
        self.assertIn("No cookies", read(self.p("about.html")))
        self.assertEqual(output.no_cookies(self.site), [])


class N20Contrast(Base):
    """Every colour pair passes WCAG AA in both themes, worked out from src/ui/tokens.css and the show colours in data.js."""
    T = "src/ui/tokens.css"

    def token(self, name, value, dark=False):
        """A change that gives one token a new value: the light one, or the dark one."""
        def change(css):
            hits = list(re.finditer(r"--%s:([^;]+);" % re.escape(name), css))
            self.assertGreater(len(hits), 1 if dark else 0, f"--{name} has no {'dark' if dark else 'light'} value to change")
            m = hits[1 if dark else 0]
            return css[:m.start(1)] + value + css[m.end(1):]
        return change

    def test_every_pair_passes_today(self):
        self.assertEqual(output.contrast(self.site), [])
        light, dark, hol_l, hol_d = output.tokens(self.site)
        shows = output.show_colours(self.site)
        rows = output.contrast_pairs(light, dark, shows, hol_l, hol_d)
        self.assertGreaterEqual(len(rows), 32)
        self.assertGreaterEqual(len(shows), 15)
        for group, least in (("time", 2), ("peacock", 5)):
            self.assertGreaterEqual(len([r for r in rows if r["group"] == group]), least)
        self.assertEqual(len(output.tile_pairs(shows, light["badge-ink"])), len(shows))

    def test_an_air_time_colour_too_dim_in_dark(self):
        with self.changed(self.T, self.token("time", "#6a5a8c", dark=True)):
            said = output.contrast(self.site)
            self.says("N20", "the air-time colour in dark was made a dim violet (#6a5a8c)", said,
                      re.compile(r"^N20 contrast: Air time on a day card is [0-3]\.\d\d to 1 in dark \(WCAG AA needs 4\.5\)$"), row="N20 air times")
            self.assertTrue(all(" in dark " in m and "Air time" in m for m in said), said)   # light is untouched, and only air times moved

    def test_an_air_time_colour_too_pale_in_light(self):
        with self.changed(self.T, self.token("time", "#9d93bd")):
            said = output.contrast(self.site)
            self.assertTrue(said and all(re.match(r"N20 contrast: Air time (on|and show name on) .* in light ", m) for m in said), said)
            self.assertEqual(len(said), 3, "a day card, the Tonight card and a show row's wash")

    # ----- the show row (Afterglow step 2): everything a row writes sits on a wash of the show's colour -----
    ROW = r"^N20 contrast: %s is [0-4]\.\d\d to 1 in %s \(WCAG AA needs %s\)$"

    def test_the_show_row_is_measured_on_every_shows_wash(self):
        light, dark, hol_l, hol_d = output.tokens(self.site)
        rows = [r for r in output.contrast_pairs(light, dark, output.show_colours(self.site), hol_l, hol_d) if "show row" in r["what"] or "row's wash" in r["what"]]
        self.assertEqual(len(rows), 10)
        for r in rows:
            self.assertGreaterEqual(min(r["light"], r["dark"]), r["need"], r["what"])
        self.assertEqual([r["need"] for r in rows if "icon" in r["what"]], [output.AA_GRAPHIC])
        self.assertEqual({r["need"] for r in rows if "icon" not in r["what"]}, {4.5}, "words in a row are small: none is held to the large-text 3")

    def test_a_wash_too_strong_for_the_words_on_it(self):
        with self.changed(self.T, self.token("ws", "60%")):
            said = output.contrast(self.site)
            self.says("N20", "a show row's wash was turned up from 30% to 60% of the show's colour", said,
                      re.compile(self.ROW % ("Episode title, summary and the arrow on a show row's wash \\(lowest show\\)", "light", r"4\.5")), row="N20 show rows")
            self.assertTrue(any(re.match(self.ROW % ("Air time and show name on a show row's wash \\(lowest show\\)", "dark", r"4\.5"), m) for m in said), said)
            self.assertTrue(all("show row" in m or "row's wash" in m for m in said), said)   # nothing outside the row moved

    def test_a_row_with_too_thin_a_veil_under_its_wash_in_dark(self):
        """The veil (--rbase) keeps the page's glow from showing through the wash. Without enough of it the small words fail."""
        with self.changed(self.T, self.token("rbase", "rgba(8,5,28,.2)", dark=True)):
            said = output.contrast(self.site)
            self.assertTrue(any(re.match(self.ROW % ("Episode title, summary and the arrow on a show row's wash \\(lowest show\\)", "dark", r"4\.5"), m) for m in said), said)
            self.assertTrue(any(re.match(self.ROW % ("A show's icon on its own row's wash \\(a graphic; lowest show\\)", "dark", "3"), m) for m in said), said)
            self.assertTrue(all(" in dark " in m for m in said), said)

    def test_a_row_with_too_thin_a_veil_under_its_wash_in_light(self):
        with self.changed(self.T, self.token("rbase", "rgba(255,255,255,.2)")):
            said = output.contrast(self.site)
            self.assertTrue(said and all(re.match(self.ROW % (".* show row's wash \\(lowest show\\)", "light", r"4\.5"), m) for m in said), said)

    def test_a_shows_icon_too_pale_for_its_own_wash_in_light(self):
        """In light a show's icon is its colour mixed towards black (--icm). At 100% it is the colour itself, on a wash of that colour."""
        with self.changed(self.T, self.token("icm", "100%")):
            said = output.contrast(self.site)
            self.assertEqual(len(said), 4, said)             # step 3: the day strip's dots are drawn in the same colour; D-42: so are a chip's icon and a trailer's film strip
            self.assertRegex(said.pop(0), self.ROW % ("Trailer link: the film strip on its tile \\(a graphic; lowest show\\)", "light", "3"))
            self.assertRegex(said.pop(0), self.ROW % ("A show's icon on its chip \\(a graphic; lowest show\\)", "light", "3"))
            self.assertRegex(said[0], self.ROW % ("A show's icon on its own row's wash \\(a graphic; lowest show\\)", "light", "3"))
            self.assertRegex(said[1], self.ROW % ("Day strip: a show's dot on a tile \\(a graphic; lowest show\\)", "light", "3"))

    # ---- Afterglow step 3 (D-31): the Tonight card wears its shows' colours, and the day strip sits under it ----
    def test_the_tonight_card_is_measured_in_every_shows_tint(self):
        light, dark, hol_l, hol_d = output.tokens(self.site)
        shows = output.show_colours(self.site)
        with_tint = {r["what"]: r for r in output.contrast_pairs(light, dark, shows, hol_l, hol_d)}
        no_tint = {r["what"]: r for r in output.contrast_pairs({**light, "nw": "0%"}, {**dark, "nw": "0%"}, shows, hol_l, hol_d)}
        for what in ("Second-line text on the Tonight card", "Text link on the Tonight card", "Status: Confirmed", "Status: Unconfirmed", "Peacock: the On Peacock now tag",
                     "Tonight card: the pill (Starts in 20 min)"):
            for theme in ("light", "dark"):
                self.assertLessEqual(with_tint[what][theme], no_tint[what][theme], what + ": the tint can only take contrast away")
                self.assertGreaterEqual(with_tint[what][theme], with_tint[what]["need"], what)
        self.assertLess(with_tint["Text link on the Tonight card"]["light"], no_tint["Text link on the Tonight card"]["light"], "and it does: the tint is in the sum")
        new = [r for r in with_tint.values() if r["what"].startswith(("Tonight card:", "Day strip:"))]
        self.assertEqual(sorted(r["need"] for r in new), [3.0, 4.5, 4.5], "one graphic (the dots) and two lines of words (the pill, today's tile)")

    def test_a_tonight_card_tint_as_strong_as_the_canvas_draws_it(self):
        """The canvas tints the card 20%. At 20% a show's red heading and two status pills fail on some shows' tints, which is why --nw is 12%."""
        with self.changed(self.T, self.token("nw", "20%")):
            said = output.contrast(self.site)
            self.says("N20", "the Tonight card's tint was turned up from 12% to the canvas's 20%", said,
                      re.compile(self.ROW % ("Tonight heading \\(large text\\): the pink end in light, the lowest show colour in dark", "dark", "3")), row="N20 the Tonight card")
            self.assertTrue(any(re.match(self.ROW % ("Status: Unconfirmed", "dark", r"4\.5"), m) for m in said), said)
            self.assertTrue(any(re.match(self.ROW % ("Text link on the Tonight card", "light", r"4\.5"), m) for m in said), said)

    def test_todays_tile_too_strong_for_the_words_on_it(self):
        with self.changed(self.T, self.token("tt", "70%")):
            said = output.contrast(self.site)
            self.assertEqual(len(said), 1, said)
            self.assertRegex(said[0], self.ROW % ("Day strip: the weekday, the number and the dots on today's tile, in tonight's colours \\(lowest show\\)", "dark", r"4\.5"))

    def test_a_show_badge_colour_too_dark_for_its_letters(self):
        swap = lambda s: s.replace('"#ff2d55"', '"#8a1030"', 1)   # TEST FIXTURE colour, not a real show colour
        self.assertIn('"#ff2d55"', read(self.p("data.js")))
        with self.changed("data.js", swap):
            said = output.contrast(self.site)
            self.says("N20", "one show's bright colour was made a dark red (#8a1030, a test colour)", said,
                      "N20 contrast: the NY show tile's dark letters on #8a1030 are 1.97 to 1 (WCAG AA needs 4.5)", row="N20 show badges")
            # a show's colour also lights its own page, so the same change dims text there, and the check says that too
            self.assertIn("N20 contrast: Fine print on the page is 4.18 to 1 in light (WCAG AA needs 4.5)", said)
            # and in dark the show's countdown number wears that colour (D-23), so the check says that as well
            self.assertTrue(any(re.match(r"N20 contrast: Countdown number on a premiere card .* is [0-2]\.\d\d to 1 in dark \(WCAG AA needs 3\)$", m)
                                for m in said), said)
            self.assertFalse(any("Countdown number" in m and " in light " in m for m in said), said)   # light keeps plain numbers

    def test_the_countdown_number_is_measured_in_both_themes(self):
        light, dark, hol_l, hol_d = output.tokens(self.site)
        rows = [r for r in output.contrast_pairs(light, dark, output.show_colours(self.site), hol_l, hol_d) if r["what"].startswith("Countdown number")]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["need"], 3.0)
        self.assertGreaterEqual(min(rows[0]["light"], rows[0]["dark"]), 3.0, rows[0])

    def test_a_peacock_button_with_pale_letters(self):
        with self.changed(self.T, self.token("on-gold", "#a07a00")):
            said = output.contrast(self.site)
            self.says("N20", "the letters on the gold Watch on Peacock button were made a pale gold (#a07a00)", said,
                      "N20 contrast: Peacock: Watch on Peacock and the Peacock switch, gold start is 2.77 to 1 in light (WCAG AA needs 4.5)",
                      row="N20 Peacock buttons")
            self.assertEqual(len(said), 4, said)   # both ends of the gold gradient, in both themes (the token is the same in both)
            self.assertTrue(all("Watch on Peacock and the Peacock switch" in m for m in said), said)

    def test_the_tinted_peacock_action_in_a_list(self):
        with self.changed(self.T, self.token("gold-text", "#b98a1e")):
            said = output.contrast(self.site)
            self.assertTrue(any(m.startswith("N20 contrast: Peacock: Watch in a list (tinted gold) is ") and " in light " in m for m in said), said)
            self.assertFalse(any(" in dark " in m for m in said), "the dark value is a different token value and was not touched")

    def test_any_other_pair_is_held_too(self):
        with self.changed(self.T, self.token("mute", "#8a80a8")):
            said = output.contrast(self.site)
            self.assertTrue(any(m.startswith("N20 contrast: Second-line text on the page is ") for m in said), said)

    def test_large_text_only_needs_3_to_1(self):
        light, dark, hol_l, hol_d = output.tokens(self.site)
        rows = {r["what"]: r for r in output.contrast_pairs(light, dark, output.show_colours(self.site), hol_l, hol_d)}
        word = rows["Gradient headline word, pink end (large text)"]
        self.assertEqual(word["need"], 3.0)
        self.assertLess(word["light"], 4.5, "this pair is the reason the large-text bar exists; if it now clears 4.5, pick another")
        self.assertGreaterEqual(word["light"], 3.0)

    def test_the_glow_behind_a_see_through_card_is_counted(self):
        """Text can pass on the plain page and fail over the brightest part of the glow. The lowest ratio is the one judged."""
        self.assertEqual(output.contrast(self.site), [])
        with self.changed(self.T, self.token("w2", "85%")):          # the cyan light at 85% strength instead of 20%
            said = output.contrast(self.site)
            self.assertTrue(any(m.startswith("N20 contrast: Fine print on the page is ") and " in light " in m for m in said), said)

    def test_a_new_show_colour_joins_the_glow_and_the_tiles(self):
        light, dark, hol_l, hol_d = output.tokens(self.site)
        shows = output.show_colours(self.site)
        before = {r["what"]: r for r in output.contrast_pairs(light, dark, shows, hol_l, hol_d)}
        after = {r["what"]: r for r in output.contrast_pairs(light, dark, shows + [("TST", "#101010", "#000000")], hol_l, hol_d)}
        self.assertLess(after["Fine print on the page"]["light"], before["Fine print on the page"]["light"])
        self.assertLess(output.tile_pairs([("TST", "#101010", "#000000")], light["badge-ink"])[0]["ratio"], 1.2)

    def test_no_tokens_file_is_a_failure_not_a_pass(self):
        with self.changed(self.T, None):
            self.assertEqual(output.contrast(self.site), ["N20 src/ui/tokens.css is missing, so the contrast of the design tokens cannot be checked"])

    def test_a_token_that_went_missing(self):
        with self.changed(self.T, lambda s: s.replace("--pkc:#2a1d4d; ", "", 1).replace("--pkc:#ddd3f5; ", "", 1)):
            self.assertEqual(output.contrast(self.site), ["N20 src/ui/tokens.css has no --pkc token, and the contrast check needs it"])

    def test_a_token_that_is_not_a_plain_colour(self):
        with self.changed(self.T, self.token("time", "var(--ink)")):
            self.assertEqual(output.contrast(self.site), ["N20 src/ui/tokens.css: not a plain colour: var(--ink)"])

    def test_a_width_is_not_a_theme(self):
        """D-42 gave cards more padding from 600 px with a third :root block. Without the dark one, that block must not be read in its place."""
        self.assertIn("@media (min-width:600px){:root{", output._read(self.site, self.T))
        dark = output.tokens(self.site)[1]
        self.assertEqual((dark["bg"], dark["pad"]), ("#08051c", "20px"))

    def test_no_dark_block(self):
        with self.changed(self.T, lambda s: s.replace(":root{", ":rootless{", 2).replace(":rootless{", ":root{", 1)):
            self.assertEqual(output.contrast(self.site), ["N20 src/ui/tokens.css needs a light :root block and a dark one"])

    # ---- Afterglow (D-30): the neon colours and icons in src/render/looks.json ----
    LOOKS = "src/render/looks.json"

    def look(self, show, **put):
        """A change that gives one show in looks.json new values (None takes a value away)."""
        def change(text):
            d = json.loads(text)
            for k, v in put.items():
                if v is None:
                    d["shows"][show].pop(k)
                else:
                    d["shows"][show][k] = v
            return json.dumps(d, indent=1)
        return change

    def test_dark_is_measured_with_the_neon_colours(self):
        light, dark = output.dressed(self.site)
        self.assertEqual(len(light), len(dark))
        neon = {a[0]: b[1] for a, b in zip(light, dark) if a[1] != b[1]}
        self.assertEqual(neon, {"SC": "#b6ff3a", "POT": "#ff4bd2", "SLC": "#3da5ff", "NJ": "#ff9f43", "BH": "#3dffc0", "SUM": "#5dff7a", "STT": "#ff5f1f"})
        self.assertTrue(all(a[2] == b[2] for a, b in zip(light, dark)), "a show's deep colour is the same in both themes")
        self.assertIn(("RI", "#8fa8ff", "#2f3f9e"), light, "RHORI wears Afterglow's periwinkle, on the schedule and in Extras")
        self.assertNotIn("#5fe3d3", [x[1] for x in light])
        L, D, hol_l, hol_d = output.tokens(self.site)
        lines = output.graphic_pairs(D, dark, {**D, **hol_l, **hol_d})
        self.assertEqual(len(lines), len(dark))
        self.assertGreaterEqual(lines[0]["ratio"], 3.0, lines[0])

    def test_a_neon_colour_too_dark_for_its_tile_letters(self):
        with self.changed(self.LOOKS, self.look("RHOSLC", neon="#1c3f9e")):   # TEST FIXTURE colour, not a real show colour
            said = output.contrast(self.site)
            self.says("N20", "RHOSLC's neon colour was made a deep blue (#1c3f9e, a test colour)", said,
                      re.compile(r"^N20 contrast: the SLC show tile's dark letters on its neon colour #1c3f9e are [0-3]\.\d\d to 1 in dark \(WCAG AA needs 4\.5\)$"), row="N20 neon tiles")
            self.says("N20", "the same change: the colour bar and the icon would be too dim on a dark card", said,
                      re.compile(r"^N20 contrast: the SLC show's colour #1c3f9e as a bar or an icon on a card is [0-2]\.\d\d to 1 in dark \(WCAG needs 3\)$"), row="N20 neon bars and icons")
            self.assertFalse(any(" in light " in m for m in said), "light mode never wears the neon colour")

    def test_a_neon_colour_that_is_not_one(self):
        with self.changed(self.LOOKS, self.look("RHOP", neon="hotpink")):
            self.says("N20", "a neon colour is a word, not #rrggbb", output.contrast(self.site),
                      "N20 src/render/looks.json: RHOP's neon colour must be #rrggbb", row="N20 looks.json")

    def test_a_light_pair_that_is_not_two_colours(self):
        with self.changed(self.LOOKS, self.look("RHORI", light=["#8fa8ff"])):
            self.assertEqual(output.contrast(self.site), ["N20 src/render/looks.json: RHORI's light pair must be [bright colour, deep colour], both #rrggbb"])

    def test_an_icon_the_list_does_not_have(self):
        with self.changed(self.LOOKS, self.look("RHONY", icon="taxi")):
            self.assertEqual(output.contrast(self.site), ["N20 src/render/looks.json: RHONY asks for the icon taxi, which the icons list does not have"])

    def test_an_icon_that_is_more_than_a_drawing(self):
        """An icon's path is written into the page as it stands, so it may hold path data and nothing else."""
        def change(text):
            d = json.loads(text)
            d["icons"]["star"] += '"/><script>'
            return json.dumps(d, indent=1)
        with self.changed(self.LOOKS, change):
            said = output.contrast(self.site)
            self.says("N20", "an icon's drawing was given a tag", said, re.compile(r"^N20 src/render/looks\.json: the icon star must be plain path data "), row="N20 icons")

    def test_a_band_that_is_not_two_percents(self):
        """band: how strong the show's colour is at the top of its own page, [light, dark] (D-43)."""
        for bad in (58, [42], [42, "58%"], [5, 58], [42, 90], [42, True]):
            with self.subTest(band=bad), self.changed(self.LOOKS, self.look("RHOP", band=bad)):
                self.assertEqual(output.contrast(self.site), ["N20 src/render/looks.json: RHOP's band must be [light, dark], two whole percents from 10 to 70"])

    def test_a_value_looks_json_does_not_know(self):
        with self.changed(self.LOOKS, self.look("RHOBH", glow="#ffffff")):
            self.assertEqual(output.contrast(self.site), ["N20 src/render/looks.json: RHOBH may hold neon, icon, light and band, and nothing else"])

    def test_a_show_listed_twice(self):
        def change(text):
            d = json.loads(text)
            d["shows"]["rhoslc"] = {"icon": "star"}
            return json.dumps(d, indent=1)
        with self.changed(self.LOOKS, change):
            self.assertEqual(output.contrast(self.site), ["N20 src/render/looks.json lists rhoslc twice"])

    def test_no_looks_file_is_a_failure_not_a_pass(self):
        with self.changed(self.LOOKS, None):
            self.assertEqual(output.contrast(self.site), ["N20 src/render/looks.json is missing, so the contrast of the neon show colours cannot be checked"])

    def test_a_looks_file_that_is_not_json(self):
        with self.changed(self.LOOKS, lambda s: s[:-3]):
            said = output.contrast(self.site)
            self.assertEqual(len(said), 1)
            self.assertTrue(said[0].startswith("N20 src/render/looks.json: "), said)

    def test_the_numbers_match_the_script_the_approved_mockups_used(self):
        """The maths was ported from v2-design/src/contrast.js to Python. Same colours in, same ratios out."""
        js = os.path.join(ROOT, "v2-design", "src", "contrast.js")
        if not os.path.exists(js):
            self.skipTest("the Phase D mockups are gone (they are deleted at cutover)")
        import subprocess
        light, dark, hol_l, hol_d = output.tokens(self.site)
        shows = [list(x) for x in output.show_colours(self.site)]
        prog = ("const CT=require(%s);let s='';process.stdin.on('data',d=>s+=d).on('end',()=>{const [L,D,S]=JSON.parse(s);"
                "console.log(JSON.stringify({rows:CT.check(L,D,S),tiles:CT.tiles(S,L['badge-ink'])}))})") % json.dumps(js)
        # Afterglow step 3 (D-31): the Tonight card's pink tint (--now1) became a tint of its shows' colours (--nw). The two
        # scripts are compared with the tint switched off on both sides: clear in theirs, 0% in ours. The maths is what is held here.
        clear = {"now1": "rgba(0,0,0,0)"}
        light, dark = {**light, "nw": "0%"}, {**dark, "nw": "0%"}
        r = subprocess.run(["node", "-e", prog], input=json.dumps([{**light, **clear}, {**dark, **clear}, shows]), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        theirs = json.loads(r.stdout)
        banner = [x for x in theirs["rows"] if x["what"].startswith("Christmas banner")]
        self.assertEqual(len(banner), 1, "the one row the tokens cannot answer yet (its two colours live in the Extras stylesheet)")
        rows = [x for x in theirs["rows"] if x not in banner]
        mine = output.contrast_pairs(light, dark, [tuple(x) for x in shows], hol_l, hol_d, more_glows=["#00a7a0"])
        later = [x for x in mine if x["what"].startswith(("Countdown number", "Status: Reported", "Trailer link:", "A show's icon on its chip"))]
        self.assertEqual(len(later), 5, "added after the mockups: the countdown (D-23, Dec 10), Reported's own colour, the trailer link and a chip's icon (D-42)")
        mine = [x for x in mine if x not in later]
        row = [x for x in mine if "show row" in x["what"] or "row's wash" in x["what"]]
        self.assertEqual(len(row), 10, "the show row's pairs (Afterglow step 2, D-30; Reported is one of its own since D-42): the mockups have no such row, so their script has none of these")
        mine = [x for x in mine if x not in row]
        card = [x for x in mine if x["what"].startswith(("Tonight card:", "Day strip:"))]
        self.assertEqual(len(card), 3, "the Tonight card's pill and the day strip (Afterglow step 3, D-31): the mockups have none of them")
        mine = [x for x in mine if x not in card]
        bar = [x for x in mine if x["what"].startswith(("Tab bar:", "More sheet:", "The logo's second word"))]
        self.assertEqual(len(bar), 5, "the tab bar, the More sheet and the logo's coloured word (Afterglow step 4, D-32): the mockups have none of them")
        mine = [x for x in mine if x not in bar]
        self.assertEqual(len(mine), len(rows))
        heading = moved = 0
        for a, b in zip(mine, rows):
            self.assertEqual(a["need"], b["need"], a["what"])
            if a["what"] == "Status: Listing":                # D-42: also measured on the solid fill a pill has now, so ours is never the easier number
                moved += 1
                self.assertLessEqual((a["light"], a["dark"]), (b["l"] + 1e-9, b["d"] + 1e-9), a["what"])
                continue
            if a["what"].startswith("Peacock: the coming line"):   # D-42: plain words on the page or a card; the mockups' was a pill with a fill
                moved += 1
                self.assertTrue(b["what"].startswith("Peacock: coming pill"), b["what"])
                continue
            self.assertAlmostEqual(a["light"], b["l"], places=9, msg=a["what"])
            if a["what"].startswith("Christmas pick: second-line text"):   # D-43: the wash is --lit now, 17% in dark where the mockups had 13%, so ours is the harder number
                moved += 1
                self.assertLess(a["dark"], b["d"], a["what"])
                self.assertGreaterEqual(a["dark"], a["need"], a["what"])
                continue
            if a["what"].startswith("Tonight heading"):       # in dark the heading wears its shows' colours now (step 3); the mockups' was pink to violet
                heading += 1
                continue
            self.assertAlmostEqual(a["dark"], b["d"], places=9, msg=a["what"])
        self.assertEqual((heading, moved), (2, 3))
        tiles = output.tile_pairs([tuple(x) for x in shows], light["badge-ink"])
        self.assertEqual([t["code"] for t in tiles], [t["code"] for t in theirs["tiles"]])
        for a, b in zip(tiles, theirs["tiles"]):
            self.assertAlmostEqual(a["ratio"], b["r"], places=9, msg=a["code"])


# ================================================================================================= Phase 2's rules
class Home(Base):
    """Helpers for the rules that hold the homepage v2 builds."""

    def home(self, change):
        return self.changed("index.html", change)

    @property
    def updated(self):
        return json.loads(read(self.p("schedule.json")))["updated"]

    def swap(self, old, new, count=1):
        def change(s):
            self.assertGreaterEqual(s.count(old), 1, f"the built page does not hold {old!r}")
            return s.replace(old, new, count)
        return change


class N05JsonLd(Home):
    def wrong_day(self):
        """A day the page does not show. It was always Jan 1, so both tests below failed on New Year's Day."""
        return 2 if self.updated.endswith("-01-01") else 1

    def test_the_json_ld_gives_another_date_than_the_page(self):
        day = self.wrong_day()
        with self.home(self.swap('"dateModified":"%s"' % self.updated, f'"dateModified":"2026-01-0{day}"')):
            said = output.json_ld(self.site)
            self.says("N05", "the homepage's JSON-LD was given a different date than the page shows", said,
                      f"N05 index.html: the JSON-LD says the page changed on 2026-01-0{day}, schedule.json says it was updated {self.updated}")
            self.assertRegex(said[1], rf"^N05 index\.html: the JSON-LD says the page changed on Jan {day}, the page itself says '(?:✓ )?Updated \w{{3}} \d+'$")
            self.assertEqual(len(said), 2)

    def test_the_page_says_another_day_than_its_json_ld(self):
        day = self.wrong_day()
        with self.home(lambda s: re.sub(r'(id="upd"[^>]*>)[^<]*', rf"\1Updated Jan {day}", s, count=1)):
            self.assertRegex(output.json_ld(self.site)[0], rf"^N05 index\.html: the JSON-LD says the page changed on \w{{3}} \d+, the page itself says 'Updated Jan {day}'$")

    def test_the_address_and_the_name_must_match_the_page(self):
        with self.home(self.swap('"@type":"WebSite","name":"Clubhouse Tonight"', '"@type":"WebSite","name":"TEST FIXTURE"')):
            self.assertEqual(output.json_ld(self.site), ["N05 index.html: the JSON-LD names the site 'TEST FIXTURE', the share tags say 'Clubhouse Tonight'"])
        with self.home(self.swap('"alternateName":"ClubhouseTonight","url":"https://clubhousetonight.com/"', '"alternateName":"ClubhouseTonight","url":"https://example.com/"')):
            self.assertEqual(output.json_ld(self.site), [
                "N05 index.html: the JSON-LD says the site is at 'https://example.com/', the page's canonical says 'https://clubhousetonight.com/'",
                "N05 index.html: the JSON-LD's publisher address 'https://clubhousetonight.com/' is not the site's 'https://example.com/'"])

    def test_the_homepage_must_carry_the_block(self):
        with self.home(self.swap('"@type":"WebSite"', '"@type":"Thing"')):
            self.assertEqual(output.json_ld(self.site), ["N05 index.html: the homepage must carry one WebSite JSON-LD block, found 0"])

    def test_a_block_that_is_not_json_on_any_page(self):
        """Every page, whoever builds it: a JSON-LD block that does not parse is dropped by search engines."""
        # a page whose block the rule holds to nothing else: not the homepage and not a show's schedule (a franchise guide, since Phase 4B)
        name = next(f for f in sorted(output.pages(self.site)) if f != "index.html" and f not in dict(output.show_pages(self.site)) and output.LD in read(self.p(f)))
        with self.changed(name, lambda s: re.sub(r'(<script type="application/ld\+json">)\s*\{', r"\1{ TEST FIXTURE ", s, count=1)):
            said = output.json_ld(self.site)
            self.assertEqual(len(said), 1)
            self.assertRegex(said[0], r"^N05 %s: a JSON-LD block is not valid JSON \(.+\), so search engines drop it$" % re.escape(name))


class N06ShareTags(Home):
    def test_each_tag_the_homepage_must_carry(self):
        cases = [
            ("the canonical tag was removed", self.swap('<link rel="canonical" href="https://clubhousetonight.com/">', ""),
             "N06 index.html: the canonical address must be https://clubhousetonight.com/ (once), found none"),
            ("the canonical points at another address", self.swap('<link rel="canonical" href="https://clubhousetonight.com/">', '<link rel="canonical" href="https://clubhousetonight.com/about">'),
             "N06 index.html: the canonical address must be https://clubhousetonight.com/ (once), found ['https://clubhousetonight.com/about']"),
            ("the share image lost its ?v=3", self.swap("og.jpg?v=3", "og.jpg"),
             "N06 index.html: og:image must be 'https://clubhousetonight.com/og.jpg?v=3' (once), found ['https://clubhousetonight.com/og.jpg']"),
            ("og:site_name was removed", self.swap('<meta property="og:site_name" content="Clubhouse Tonight">', ""),
             "N06 index.html: og:site_name must be 'Clubhouse Tonight' (once), found none"),
            ("og:url names another page", self.swap('<meta property="og:url" content="https://clubhousetonight.com/">', '<meta property="og:url" content="https://clubhousetonight.com/wwhl">'),
             "N06 index.html: og:url must be 'https://clubhousetonight.com/' (once), found ['https://clubhousetonight.com/wwhl']"),
            ("twitter:card was removed", self.swap('<meta name="twitter:card" content="summary_large_image">', ""),
             "N06 index.html: the page has no twitter:card tag, so a shared link shows no picture"),
            ("Bing's ownership tag was changed", self.swap(output.BING, "0" * 32),
             "N06 index.html: Bing's ownership tag (msvalidate.01) must be 7765178C1DBE782AD28A32F0FE0C4DCD, found ['00000000000000000000000000000000']"),
        ]
        for i, (what, change, want) in enumerate(cases):
            with self.subTest(what=what), self.home(change):
                said = output.share_tags(self.site)
                self.assertEqual(said, [want])
                self.says("N06", what, said, want, row=f"N06 {chr(97 + i)}")

    def test_a_tag_written_twice(self):
        with self.home(self.swap('<link rel="canonical" href="https://clubhousetonight.com/">', '<link rel="canonical" href="https://clubhousetonight.com/"><link rel="canonical" href="https://clubhousetonight.com/">')):
            self.assertEqual(output.share_tags(self.site), ["N06 index.html: the canonical address must be https://clubhousetonight.com/ (once), "
                                                            "found ['https://clubhousetonight.com/', 'https://clubhousetonight.com/']"])

    def test_pages_v1_still_builds_are_skipped_and_what_they_lack_is_written_down(self):
        """PLAN 5.4: N06 holds migrated pages only until cutover. This is what the others lack today, so the gap is
        known and a phase that migrates a page cannot leave it behind: the page joins MIGRATED and must pass.
        Since Phase 4B no page is left for v1's code, so no page is skipped."""
        self.assertEqual(output.share_tags(self.site), [])
        rest = [f for f in output.pages(self.site) if f not in output.migrated(self.site) and not output._noindex(read(self.p(f)))]
        self.assertEqual(rest, [], "an indexed page that v2's checks do not hold")
        lacking = {}
        for m in output.share_tags(self.site, only=rest):
            name, what = re.match(r"^N06 (\S+): (?:the page has no )?(og:\w+|twitter:card|the canonical address)", m).groups()
            lacking.setdefault(what, set()).add(name)
        self.assertEqual(lacking.get("the canonical address", set()), set(), "every indexed page has its canonical address today")
        self.assertEqual({f for f in lacking.get("og:site_name", set()) if not f.startswith("extras/")}, set(),
                         "about, widget and developers lacked og:site_name until Phase 3B migrated them; only Extras pages are left")
        self.assertEqual({f for f in rest if not f.startswith("extras/")}, set(), "every indexed page outside Extras is v2's now")
        self.assertTrue(all(f.startswith("extras/") for f in lacking.get("twitter:card", set()) | lacking.get("og:image", set())), lacking)


class N07Analytics(Home):
    def one(self, name, change, want, what=None, row=None):
        with self.changed(name, change):
            said = output.analytics(self.site)
            self.assertEqual(said, [want] if isinstance(want, str) else want)
            if what:
                self.says("N07", what, said, said[0], row=row)

    def test_the_cloudflare_token(self):
        self.one("assets/site.js", self.swap(output.CF_TOKEN, "0" * 32),
                 "N07 assets/site.js: the Cloudflare token is '00000000000000000000000000000000', and the only one allowed is 'e327c2f1f9b24f13bec12fed2dfbdeb0'",
                 "the Cloudflare token in the shared script was changed", "N07 a token")

    def test_the_umami_id_on_a_page_that_pastes_its_own_loader(self):
        """Since Phase 3B no page carries a loader of its own (v1 pasted one into about, widget and developers). One
        that comes back, on any page, is held to the same three values and to the opt-out."""
        self.assertEqual([f for f in output.pages(self.site) if output.UMAMI_SCRIPT in read(self.p(f))], [])
        loader = ('<script>(()=>{let me=false;try{me=!!localStorage.getItem("umami.disabled")}catch(e){}if(me)return;'
                  'const s=document.createElement("script");s.src="https://cloud.umami.is/script.js";s.dataset.websiteId="00000000-0000-0000-0000-000000000000";'
                  's.dataset.domains="clubhousetonight.com,www.clubhousetonight.com";document.head.appendChild(s)})();</script>')
        self.one("extras/index.html", self.swap("</body>", loader + "</body>"),
                 "N07 extras/index.html: the Umami website ID is '00000000-0000-0000-0000-000000000000', and the only one allowed is 'cfb9dce1-a6ac-41b5-8f97-0c982d277fe9'",
                 "a page pasted its own Umami loader, with another website ID", "N07 b id")

    def test_the_one_data_domains_value(self):
        self.one("assets/site.js", self.swap('DOMAINS = "clubhousetonight.com,www.clubhousetonight.com"', 'DOMAINS = "clubhousetonight.com"'),
                 "N07 assets/site.js: the data-domains value is 'clubhousetonight.com', and the only one allowed is 'clubhousetonight.com,www.clubhousetonight.com'",
                 "data-domains in the shared script lost the www address", "N07 c domains")
        self.one("assets/site.js", self.swap('DOMAINS = "clubhousetonight.com,www.clubhousetonight.com"', 'DOMAINS = "bravo.bunkrich.com,clubhousetonight.com"'),
                 ["N07 assets/site.js: it still names bravo.bunkrich.com, the site's old address",
                  "N07 assets/site.js: the data-domains value is 'bravo.bunkrich.com,clubhousetonight.com', and the only one allowed is 'clubhousetonight.com,www.clubhousetonight.com'"])

    def test_a_value_the_check_can_no_longer_find_is_a_failure_not_a_pass(self):
        self.one("assets/site.js", lambda s: s.replace("UMAMI_ID", "SITE_KEY"),
                 "N07 assets/site.js: it loads the analytics script but its Umami website ID could not be found")

    def test_the_owners_opt_out(self):
        self.one("assets/site.js", lambda s: s.replace("umami.disabled", "umami.off"),
                 ["N07 assets/site.js: it loads analytics without reading umami.disabled first, so /me would no longer keep the owner's own visits out",
                  "N07 index.html: /?me no longer sets umami.disabled on the homepage"],
                 "the shared script stopped reading the owner's opt-out", "N07 d opt-out")
        self.one("me.html", lambda s: s.replace("umami.disabled", "umami.off"),
                 "N07 me.html: /me no longer sets umami.disabled, so it cannot turn the owner's own visits off",
                 "/me stopped setting umami.disabled", "N07 e me")
        self.one("assets/site.js", self.swap('localStorage.setItem("umami.disabled", "1"); ', ""),
                 "N07 index.html: /?me no longer sets umami.disabled on the homepage")

    def test_the_homepage_must_still_load_both(self):
        self.one("assets/site.js", lambda s: re.sub(r'\n[^\n]*s\.src = "https://cloud\.umami\.is/script\.js"[^\n]*', "", s, count=1),
                 [f"N07 {f}: the {'homepage' if f == 'index.html' else 'page'}'s scripts no longer load Umami" for f in output.migrated(self.site) if f not in output.UNLISTED],   # every public page v2 builds runs the shared script
                 "the line that loads Umami was removed from the shared script", "N07 f loads")

    def test_the_three_values_are_the_ones_v1s_pages_use(self):
        """The allowed values are not invented here: they are what every page main builds sends today. Until Phase 3B
        that was read off the pages v1 still built on v2 (about, widget, developers). They are v2's now and carry no
        loader, so the proof moved to where main is at hand: every parity run reads the three values out of main's own
        pages and compares them with the ones v2's shared script sends (check_analytics_values, proved in
        tests/test_parity.py). Here: the one place v2 keeps them holds exactly the allowed three."""
        self.assertEqual([f for f in output.pages(self.site) if f not in output.migrated(self.site) and output.UMAMI_SCRIPT in read(self.p(f))], [])
        shared = read(self.p("assets/site.js"))
        for rx, value in ((output._CF, output.CF_TOKEN), (output._UM, output.UMAMI_ID), (output._DM, output.DOMAINS)):
            self.assertEqual(sorted(set(rx.findall(shared))), [value])
        sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))
        import run as parity
        self.assertEqual(parity.analytics_values(self.site), {"Cloudflare token": [output.CF_TOKEN], "Umami website ID": [output.UMAMI_ID], "data-domains value": [output.DOMAINS]})


class N08Events(Home):
    def test_the_19_names_are_the_plans(self):
        line = next(x for x in read(os.path.join(ROOT, "docs", "v2", "PLAN.md")).splitlines() if "The 19 events:" in x)
        names = re.findall(r"`([a-z_]+)`", line.split("The 19 events:")[1])
        self.assertEqual(names, output.EVENTS)
        self.assertEqual(len(output.EVENTS), 19)
        self.assertEqual(output.HOME_EVENTS, output.EVENTS[:14])

    def test_an_element_names_an_event_that_does_not_exist(self):
        with self.home(self.swap('data-track="peacock"', 'data-track="peacok"')):
            said = output.events(self.site)
            self.says("N08", "one Peacock button's data-track was misspelled", said,
                      'N08 index.html: data-track="peacok" is not one of the site\'s 19 event names, so that tap would be counted under a name nobody reads')
            self.assertEqual(len(said), 1)
        with self.changed("assets/home.js", self.swap('data-track="row_open"', 'data-track="row_opened"')):
            self.assertIn('N08 assets/home.js: data-track="row_opened" is not one of the site\'s 19 event names, so that tap would be counted under a name nobody reads',
                          output.events(self.site))

    def test_an_event_nothing_reports_any_more(self):
        with self.changed("assets/site.js", self.swap('track("engaged"', 'track("engagd"')):
            self.says("N08", "the shared script reports 'engagd' instead of 'engaged'", output.events(self.site),
                      "N08 index.html: the event engaged is not wired up: no element names it and no script reports it", row="N08 unwired")
        with self.home(lambda s: s.replace('data-track="view_switch"', "")):
            self.assertEqual(output.events(self.site), ["N08 index.html: the event view_switch is not wired up: no element names it and no script reports it"])

    def test_every_homepage_event_is_wired_today(self):
        self.assertEqual(output.events(self.site), [])


class N17JavaScriptOff(Home):
    def row(self, s):
        """The first episode row of the built page, whole. A page built while its show is on the air marks that row (.onair).
        Only a row that states facts counts: on a night with nothing new the Tonight card previews the next show in a
        row of its own (.nxt, no data-facts). The row's end is the next row on the same night, so the cut never takes
        a whole night with it."""
        starts = [m.start() for m in re.finditer(r'<div class="row[ "][^>]*\bdata-facts=', s)]
        for a, b in zip(starts, starts[1:]):
            if s.find("</article>", a) > b:
                return s[a:b]
        self.fail("the built page has no night with two rows in a row")

    def test_a_row_missing_from_the_built_page(self):
        with self.home(lambda s: s.replace(self.row(s), "", 1)):
            said = output.js_off(self.site)
            self.says("N17", "tonight's first row was taken out of the built HTML", said,
                      re.compile(r"^N17 index\.html: with JavaScript off, \d{4}-\d\d-\d\d lacks .+ · \d+:\d\d [AP]M · .+, which schedule\.json lists$"))
            self.assertEqual(len(said), 1)

    def test_a_time_that_differs_from_the_feed(self):
        with self.home(lambda s: re.sub(r'(data-fact="time">)\d+:\d\d', r"\g<1>4:44", s, count=1)):
            said = output.js_off(self.site)
            self.assertEqual(len(said), 2)
            self.assertRegex(said[0], r"lacks .+, which schedule\.json lists$")
            self.assertRegex(said[1], r"^N17 index\.html: with JavaScript off, \d{4}-\d\d-\d\d shows .+ · 4:44 [AP]M · .+, which schedule\.json does not list$")

    def test_a_show_only_the_feed_has(self):
        def add(s):
            d = json.loads(s)
            d["days"][1]["bravo"].append({"show": "TEST FIXTURE Show", "time": "11:00 PM", "title": "S1 E1 · Not real"})
            return json.dumps(d)
        with self.changed("schedule.json", add):
            self.assertRegex(output.js_off(self.site)[0], r"lacks TEST FIXTURE Show · 11:00 PM · S1 E1 · Not real, which schedule\.json lists$")

    def test_a_night_missing(self):
        def drop_last(s):
            a = s.rindex('<article class="day')
            return s[:a] + s[s.index("</article>", a) + len("</article>"):]
        with self.home(drop_last):
            self.says("N17", "the seventh night was taken out of the built HTML", output.js_off(self.site),
                      "N17 index.html: with JavaScript off the week holds 6 night(s), not 7", row="N17 nights")

    def test_nights_out_of_order(self):
        def swap_dates(s):
            dates = re.findall(r'<article class="day[^"]*" data-date="(\d{4}-\d\d-\d\d)"', s)
            return s.replace(f'data-date="{dates[5]}"', 'data-date="TMP"', 1).replace(f'data-date="{dates[6]}"', f'data-date="{dates[5]}"', 1).replace('data-date="TMP"', f'data-date="{dates[6]}"', 1)
        with self.home(swap_dates):
            self.assertRegex(output.js_off(self.site)[0], r"^N17 index\.html: the built week is not seven nights in a row: ")

    def test_the_noscript_style_that_opens_the_details(self):
        with self.home(self.swap(".panel{display:block}", "")):
            self.says("N17", "the <noscript> style was removed", output.js_off(self.site),
                      "N17 index.html: the <noscript> style that opens each row's details is gone, so with JavaScript off they could not be read", row="N17 noscript")

    def test_the_schedule_is_in_the_html_before_any_script_runs(self):
        """The acceptance line itself: with every <script> taken out of the page, the rule still finds the whole week."""
        with self.home(lambda s: re.sub(r"<script\b[^>]*>.*?</script>", "", s, flags=re.S)):
            self.assertNotIn("<script", read(self.p("index.html")))
            self.assertEqual(output.js_off(self.site), [])


class N22NoSnippet(Home):
    def test_the_footer_loses_data_nosnippet(self):
        with self.home(self.swap('<footer class="foot" data-nosnippet>', '<footer class="foot">')):
            self.says("N22", "data-nosnippet was taken off the homepage's footer", output.nosnippet(self.site),
                      "N22 index.html: the footer lost data-nosnippet, so a search engine may quote its links as the page's summary")

    def test_a_page_with_no_footer(self):
        with self.home(lambda s: re.sub(r"<footer\b.*?</footer>", "", s, flags=re.S)):
            self.assertEqual(output.nosnippet(self.site), ["N22 index.html: the page has no <footer>"])

    def test_the_show_pages_v1_still_builds_keep_theirs(self):
        """Not this rule's job until Phase 3A (those pages are byte for byte main's, which parity holds), but written
        down so the move cannot lose them: every show page has two data-nosnippet blocks today."""
        for name in json.loads(read(self.p("showpages.json"))):
            self.assertGreaterEqual(read(self.p(name + ".html")).count("data-nosnippet"), 2, name)


class NetlifyRules(unittest.TestCase):
    def test_the_small_reader_reads_netlify_toml_exactly_as_tomllib_does(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("this Python has no tomllib to compare with")
        text = read(os.path.join(ROOT, "netlify.toml"))
        self.assertEqual(nr.mini_toml(text), tomllib.loads(text))
        self.assertGreater(len(nr.mini_toml(text)["redirects"]), 40)

    def test_the_checks_work_on_a_python_without_tomllib(self):
        with mock.patch.object(nr, "tomllib", None):
            cfg = nr.load(ROOT)
        self.assertTrue(nr.blocked(cfg, "/build.py"))

    def test_a_line_the_small_reader_cannot_read_is_an_error_not_a_guess(self):
        with self.assertRaises(ValueError):
            nr.mini_toml('[[redirects]]\n  from = ["/a", "/b"]\n')

    def test_headers_and_icons_browsers_read_cleanly(self):
        """Audit, Dec 23, 2026: Chrome warned "Unrecognized feature: 'interest-cohort'" on every page (FLoC is gone), the
        Home Screen manifest went out as application/octet-stream, and /favicon.ico answered with the HTML 404 page."""
        cfg = nr.load(ROOT)
        pp = nr.headers_for(cfg, "/")["permissions-policy"]
        self.assertNotIn("interest-cohort", pp)
        self.assertEqual(pp, "camera=(), microphone=(), geolocation=(), payment=()")
        # Confessional (Dec 27, 2026): the one page that may use the camera and microphone, for itself only. Netlify adds
        # its rule to the one above; in a Permissions-Policy the later camera= and microphone= win.
        booth = nr.headers_for(cfg, "/extras/confessional/")["permissions-policy"]
        self.assertTrue(booth.endswith("camera=(self), microphone=(self), geolocation=(), payment=()"), booth)
        for other in ("/extras/", "/extras/spots/", "/about", "/extras/confessional-x/"):
            self.assertEqual(nr.headers_for(cfg, other)["permissions-policy"], pp, other)
        self.assertEqual(nr.headers_for(cfg, "/site.webmanifest")["content-type"], "application/manifest+json")
        for asked, icon in (("/favicon.ico", "/icon-192.png"), ("/apple-touch-icon-precomposed.png", "/apple-touch-icon.png")):
            self.assertEqual(nr.moved(cfg, asked), icon)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, icon.lstrip("/"))), icon)
            self.assertFalse(os.path.exists(os.path.join(ROOT, asked.lstrip("/"))), "a file there would win over the 301")

    def test_addresses_and_rules(self):
        cfg = nr.load(ROOT)
        self.assertEqual(nr.addresses("index.html"), ["/", "/index.html"])
        self.assertEqual(nr.addresses("about.html"), ["/about", "/about.html"])
        self.assertEqual(nr.addresses("extras/watch/index.html"), ["/extras/watch/", "/extras/watch/index.html", "/extras/watch"])
        self.assertEqual(nr.addresses("schedule.json"), ["/schedule.json"])
        self.assertTrue(nr.blocked(cfg, "/src/checks/output.py"))
        self.assertTrue(nr.blocked(cfg, "/template"))
        self.assertTrue(nr.blocked(cfg, "/template.html"))
        self.assertFalse(nr.blocked(cfg, "/schedule.json"))
        self.assertEqual(nr.moved(cfg, "/real-housewives-christmas-episodes"), "/extras/watch/christmas/")
        self.assertIn("noindex", nr.headers_for(cfg, "/schedule.json")["x-robots-tag"])
        self.assertEqual(nr.headers_for(cfg, "/calendar.ics")["content-type"], "text/calendar; charset=utf-8")


if __name__ == "__main__":
    unittest.main()
