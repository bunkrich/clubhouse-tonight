"""The build gates (B1 to B5) and the archive gates (H1 to H7), each shown failing on purpose (PLAN 5.3, Phase 1).

v2 keeps B1 to B3 and the H gates exactly as v1 has them: build.py's staging and history.py are unchanged. What was
missing is a test for each one, so a later phase cannot weaken a gate without a test going red.

B4 and B5 existed only because v1 drew the homepage in headless Chrome. Phase 2 retired that (D-02): the build draws
the page itself, in Node. PLAN 5.3 replaces the two gates instead of dropping them, and the replacements are here:
  B4  a render that fails, or leaves a section empty, stops the build and changes nothing
  B5  the build needs no browser, and there is no saved copy of an older page for it to fall back on

B gates: real builds, in a throwaway copy of this working tree holding the Dec 8 fixture day, with the clock frozen.
         After every stopped build the copy must be byte for byte what it was (B1: a failed build changes nothing).
H gates: history.py's own guards, called directly on small broken archives. Rows are TEST FIXTURE rows, not real.
"""
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
import warnings
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))

import history  # noqa: E402
import run as parity  # noqa: E402

DAY = os.path.join(ROOT, "tests", "fixtures", "day-dec08")
NOW = "2026-12-08T15:00:00-05:00"
FACT = "EP|2026-12-08|RHONY"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class BuildGates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="ct-gates-")
        cls.copy = os.path.join(cls.tmp, "copy")
        parity.clone("HEAD", cls.copy)
        parity.overlay_working_tree(cls.copy)
        parity.apply_fixture(DAY, cls.copy)
        parity.commit_copy(cls.copy)
        cls.sha = parity.sh(["git", "rev-parse", "HEAD"], cwd=cls.copy).stdout.strip()
        # a PATH with node, git and python3 but no browser (B5), and one whose "Chrome" renders nothing (v1's B4 case)
        cls.no_chrome = os.path.join(cls.tmp, "bin-no-chrome")
        cls.bad_chrome = os.path.join(cls.tmp, "bin-bad-chrome")
        for d in (cls.no_chrome, cls.bad_chrome):
            os.makedirs(d)
            for tool in ("node", "git", "python3"):
                os.symlink(shutil.which(tool), os.path.join(d, tool))
        fake = os.path.join(cls.bad_chrome, "google-chrome")
        write(fake, "#!/bin/sh\necho '<html><head></head><body>TEST FIXTURE: a browser that rendered nothing</body></html>'\n")
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setUp(self):
        parity.reset_copy(self.copy, self.sha)

    def snapshot(self):
        return {p: parity.read(full) for p, full in parity.walk(self.copy).items()}

    def edit(self, name, change):
        full = os.path.join(self.copy, name)
        before = read(full)
        after = change(before)
        self.assertNotEqual(before, after)
        write(full, after)

    def stopped(self, path=None):
        """Build the copy as it stands. It must stop, and it must leave every file exactly as it was (B1)."""
        before = self.snapshot()
        b = parity.run_build(self.copy, NOW, "v2", path=path)
        self.assertFalse(b["ok"], "the build should have stopped:\n" + b["out"][-800:])
        after = self.snapshot()
        changed = sorted(p for p in set(before) | set(after) if before.get(p) != after.get(p))
        self.assertEqual(changed, [], "a stopped build changed these files")
        return b["out"]

    def build_id(self):
        b = parity.run_build(self.copy, NOW, "v2")
        self.assertTrue(b["ok"], b["out"][-800:])
        bid = read(os.path.join(self.copy, "version.txt")).strip()
        self.assertRegex(bid, r"^[0-9a-f]{12}$")
        self.assertIn(bid, read(os.path.join(self.copy, "sw.js")), "the service worker's cache is named after the build ID")
        return bid

    def test_B6_the_build_id_covers_v2s_sources(self):
        """Phase 1 item 8: a change under src/ must reach returning visitors, so it must change the build ID."""
        first = self.build_id()
        self.assertEqual(self.build_id(), first, "same files, same ID")
        self.edit("src/ui/base.css", lambda s: s + "/* TEST FIXTURE: one more line */\n")
        styled = self.build_id()
        self.assertNotEqual(styled, first, "a change to a v2 stylesheet did not change the build ID")
        self.edit("src/checks/day_one.py", lambda s: s + "# TEST FIXTURE\n")
        self.assertNotEqual(self.build_id(), styled, "a change to a v2 check did not change the build ID")
        # a file that only moves keeps its bytes, so the ID has to count names too
        write(os.path.join(self.copy, "src", "ui", "note.txt"), "TEST FIXTURE: a source file the build does not read by name\n")
        before = self.build_id()
        os.replace(os.path.join(self.copy, "src", "ui", "note.txt"), os.path.join(self.copy, "src", "ui", "moved.txt"))
        self.assertNotEqual(self.build_id(), before, "renaming a v2 source file did not change the build ID")

    def test_B6_the_build_id_covers_everything_the_homepage_is_made_from(self):
        """Phase 2: the template, the render code, the page script and the worker's source each change the ID, so a
        fix to any of them reaches a visitor who has the old build saved (the ID names the cache and the ?v= on the CSS and JS)."""
        seen = [self.build_id()]
        for name in ("src/pages/home.html", "src/render/schedule.js", "src/ui/home.js", "src/sw/sw.js", "src/build/home.js",
                     "src/pages/show.html", "src/pages/holiday.html", "src/ui/show.js", "src/build/shows.js",   # Phase 3A: the show pages' sources
                     "src/pages/extras/hub.html", "src/ui/extras.css", "src/ui/trips.js", "src/build/extras.js",   # Phase 4A: the Extras pages' sources
                     "src/pages/extras/watch.html", "src/pages/extras/franchise.html", "src/render/plan.js", "src/render/watch.js", "src/ui/watch.js",   # Phase 4B: the Watch guide's
                     "src/build/looks.js",   # Afterglow: the show colours and icons
                     "src/ui/showpage.css",   # Afterglow step 6: the show pages' own stylesheet
                     "src/ui/episodes.js",   # Dec 16: the episode guide's script, moved out of its page
                     "src/ui/confessional.js",   # Dec 27: Confessional's script
                     "src/ui/rewatch.js", "src/pages/extras/rewatch.html", "src/ui/wwhl.js", "src/pages/extras/wwhl-guests.html"):   # Dec 28: the Dallas rewatch companion's script and page
            self.edit(name, lambda s: s + ("<!-- TEST FIXTURE -->\n" if name.endswith(".html") else "/* TEST FIXTURE */\n"))
            bid = self.build_id()
            self.assertNotIn(bid, seen, f"a change to {name} did not change the build ID")
            seen.append(bid)
        home, show = read(os.path.join(self.copy, "index.html")), read(os.path.join(self.copy, "wwhl.html"))
        trips, watch = read(os.path.join(self.copy, "extras", "trips", "index.html")), read(os.path.join(self.copy, "extras", "watch", "index.html"))
        guide = read(os.path.join(self.copy, "extras", "episodes", "rhobh", "season-1", "index.html"))
        spots = read(os.path.join(self.copy, "extras", "spots", "index.html"))   # Bravo Spots' own script (Dec 25, 2026)
        booth = read(os.path.join(self.copy, "extras", "confessional", "index.html"))   # Confessional's own script (Dec 27, 2026)
        rewatch = read(os.path.join(self.copy, "extras", "rewatch", "rhod", "index.html"))   # the Dallas rewatch companion's (Dec 28, 2026)
        guests = read(os.path.join(self.copy, "extras", "wwhl-guests", "index.html"))   # the WWHL guest archive's (Dec 30, 2026)
        for f in sorted(os.listdir(os.path.join(self.copy, "assets"))):
            if f == "west.js":   # no page has a tag for it: site.js asks for it by the page's build ID (tests/test_west.py)
                self.assertIn('"/assets/west.js?v=" + BUILD', read(os.path.join(self.copy, "assets", "site.js")))
                continue
            # show.js is the show pages' own script; extras.css and trips.js are the Extras pages' own (Phase 4A) and
            # watch.js is the Watch guide's (Phase 4B); showpage.css is the show pages' own (Afterglow step 6). The homepage loads none of them
            # episodes.js is the RHOBH S1 episode guide's own (Dec 16, moved out of the page for its 12,000-byte budget)
            page = show if f in ("show.js", "showpage.css") else trips if f in ("extras.css", "trips.js") else spots if f == "spots.js" else booth if f == "confessional.js" else rewatch if f == "rewatch.js" else guests if f == "wwhl.js" else watch if f == "watch.js" else guide if f == "episodes.js" else home
            self.assertIn(f'/assets/{f}?v={seen[-1]}"', page, "the page asks for its shared files by this build's ID")
        self.assertIn(f'data-build="{seen[-1]}"', trips, "an Extras page carries this build's ID")
        self.assertIn(f'data-build="{seen[-1]}"', read(os.path.join(self.copy, "extras", "watch", "rhony", "index.html")), "a franchise guide carries this build's ID")
        self.assertIn(f'/assets/site.css?v={seen[-1]}"', show, "a show page asks for the shared stylesheet by this build's ID")

    def test_B6_leftover_python_caches_do_not_change_the_build_id(self):
        first = self.build_id()
        cache = os.path.join(self.copy, "src", "ui", "__pycache__")
        os.makedirs(cache)
        write(os.path.join(cache, "x.cpython-313.pyc"), "TEST FIXTURE")
        self.assertEqual(self.build_id(), first)

    def test_review_screenshots_are_not_copied_into_the_staged_build(self):
        """A link that points nowhere cannot be copied, so the build would stop if it tried to stage this folder."""
        shots = os.path.join(self.copy, ".screenshots")
        os.makedirs(shots, exist_ok=True)
        os.symlink(os.path.join(self.tmp, "nothing-here.png"), os.path.join(shots, "home-430-dark.png"))
        b = parity.run_build(self.copy, NOW, "v2")
        self.assertTrue(b["ok"], "the build tried to copy .screenshots/:\n" + b["out"][-600:])
        os.symlink(os.path.join(self.tmp, "nothing-here.png"), os.path.join(self.copy, "home-430-dark.png"))
        b = parity.run_build(self.copy, NOW, "v2")
        self.assertFalse(b["ok"], "control: the same link outside .screenshots/ should stop the copy")

    def test_B0_control_a_good_build_publishes_and_does_change_files(self):
        """The control for B1: 'nothing changed' only means something if a good build does change the tree."""
        os.remove(os.path.join(self.copy, "tonight.txt"))
        before = self.snapshot()
        b = parity.run_build(self.copy, NOW, "v2")
        self.assertTrue(b["ok"], b["out"][-800:])
        self.assertIn("published the checked build", b["out"])
        after = self.snapshot()
        self.assertNotIn("tonight.txt", before)
        self.assertIn("tonight.txt", after, "a good build writes its outputs back into the tree")

    def test_B1_B2_a_failed_freshness_check_stops_the_build_and_changes_nothing(self):
        self.edit("data.js", lambda s: s.replace('const UPDATED = "2026-12-08"', 'const UPDATED = "2026-12-01"', 1))
        out = self.stopped()
        self.assertIn("FRESHNESS CHECK FAILED:\n- UPDATED is 2026-12-01; bump it", out)
        self.assertIn("build stopped: fix the freshness errors above", out)
        self.assertIn("build stopped: nothing was changed (see the errors above)", out)
        PROOF.append(("B2", "UPDATED in data.js is a week old", "build stopped: fix the freshness errors above"))

    def test_B1_a_build_that_does_not_hang_together_changes_nothing(self):
        import random
        r = random.Random(1)
        write(os.path.join(self.copy, "big.html"), "<!doctype html><title>TEST FIXTURE</title><!-- "
              + "".join(r.choice("0123456789abcdef") for _ in range(40_000)) + " -->")
        out = self.stopped()
        self.assertIn("build stopped: the new build doesn't hang together, so nothing was changed:", out)
        self.assertRegex(out, r"- big\.html is \d\d,\d{3} bytes compressed, over the 12,000 page budget")
        PROOF.append(("B1", "a page far over its size budget was added, so the finished build fails its bundle check",
                      "build stopped: the new build doesn't hang together, so nothing was changed (and every file in the tree was byte for byte what it was)"))

    def test_B3_check_dates_are_stamped_from_the_grid_before_the_checks_run(self):
        def forget(s):
            c = json.loads(s)
            del c["facts"][FACT]
            return json.dumps(c, indent=1)
        # with Bravo's grid at hand: the build stamps tonight's row from it first, so the check passes
        self.edit("checked.json", forget)
        b = parity.run_build(self.copy, NOW, "v2")
        self.assertTrue(b["ok"], b["out"][-800:])
        stamped = json.loads(read(os.path.join(self.copy, "checked.json")))["facts"].get(FACT)
        self.assertEqual(stamped, ["bravo_schedule", "2026-12-08"])
        # the control: the same data with no grid file has nothing to stamp from, so the check stops the build
        parity.reset_copy(self.copy, self.sha)
        self.edit("checked.json", forget)
        os.remove(os.path.join(self.copy, "prefetch", "bravo-grid.json"))
        out = self.stopped()
        self.assertIn(f'- checked.json has no check date for {FACT}: re-check it against its source and record ["source","2026-12-08"], or set it to "chk"', out)
        PROOF.append(("B3", "tonight's check date was removed. With Bravo's grid the build stamps it first and passes; with the grid file gone",
                      f"checked.json has no check date for {FACT}: re-check it against its source ..."))

    def test_B4_a_render_error_stops_the_build_and_changes_nothing(self):
        """B4 was: the Chrome pre-render came back incomplete. The build now draws the page itself, so the gate is that
        a render which throws stops the build before anything is published."""
        self.edit("src/render/schedule.js", lambda s: s.replace("  function schedule(D, pages) {", '  function schedule(D, pages) {\n    throw new Error("TEST FIXTURE: the render code is broken");', 1))
        out = self.stopped()
        self.assertIn("TEST FIXTURE: the render code is broken", out)
        self.assertIn("build stopped: the homepage could not be drawn, so nothing was changed. Fix the render code (the error is above) and rebuild.", out)
        self.assertIn("build stopped: nothing was changed (see the errors above)", out)
        PROOF.append(("B4", "the render code throws an error", "build stopped: the homepage could not be drawn, so nothing was changed. Fix the render code (the error is above) and rebuild."))

    def test_B4_a_template_slot_nobody_fills_stops_the_build(self):
        self.edit("src/pages/home.html", lambda s: s.replace("</main>", "{{nobody}}</main>", 1))
        out = self.stopped()
        self.assertIn("the template has a {{nobody}} slot the page did not fill", out)
        self.assertIn("build stopped: the homepage could not be drawn", out)

    def test_B4_a_section_that_comes_out_empty_stops_the_build(self):
        """The other half of the old gate: the page was drawn, but a section is empty. V01 holds that now (PLAN 5.3),
        and N17 says what it means for a reader with JavaScript off."""
        self.edit("src/pages/home.html", lambda s: s.replace("{{days}}", "", 1))
        out = self.stopped()
        self.assertIn("build stopped: the new build doesn't hang together, so nothing was changed:", out)
        self.assertIn('- index.html: pre-rendered section "days" is empty', out)
        self.assertIn("- N17 index.html: with JavaScript off the week holds 0 night(s), not 7", out)
        PROOF.append(("B4", "the template's 7-day slot was removed, so that section comes out empty",
                      'build stopped: the new build doesn\'t hang together, so nothing was changed: index.html: pre-rendered section "days" is empty'))

    def test_B4_a_browser_that_renders_nothing_no_longer_matters(self):
        """v1's own B4 case, kept as the control: with a "Chrome" on PATH that prints an empty page, v1 stopped. v2 never
        calls a browser, so the build passes and the page is the same one."""
        good = parity.run_build(self.copy, NOW, "v2")
        self.assertTrue(good["ok"], good["out"][-800:])
        page = read(os.path.join(self.copy, "index.html"))
        parity.reset_copy(self.copy, self.sha)
        b = parity.run_build(self.copy, NOW, "v2", path=self.bad_chrome)
        self.assertTrue(b["ok"], b["out"][-800:])
        self.assertEqual(read(os.path.join(self.copy, "index.html")), page)
        self.assertEqual(b["frozen"]["chrome"], 0, "the build started a browser")

    def test_B5_the_build_needs_no_browser_only_python_and_node(self):
        """B5 was: no Chrome and no saved pre-render stops the build. Now a machine with only Python and Node builds the
        whole site, and builds the same homepage as a machine that has a browser."""
        with_browser = parity.run_build(self.copy, NOW, "v2")
        self.assertTrue(with_browser["ok"], with_browser["out"][-800:])
        page = read(os.path.join(self.copy, "index.html"))
        parity.reset_copy(self.copy, self.sha)
        b = parity.run_build(self.copy, NOW, "v2", path=self.no_chrome)
        self.assertTrue(b["ok"], b["out"][-800:])
        self.assertIn("published the checked build", b["out"])
        self.assertNotIn("Chrome", b["out"])
        self.assertEqual(b["frozen"]["chrome"], 0)
        self.assertEqual(read(os.path.join(self.copy, "index.html")), page, "the homepage differs without a browser on the machine")
        for section in ("upd", "days", "lu", "prem", "stack", "covered"):
            self.assertRegex(page, r'<(\w+)\b[^>]*\bid="%s"[^>]*>\s*(?!</\1>)\S' % section)
        PROOF.append(("B5", "no browser on the machine (only python3, node and git on PATH)", "published the checked build (the same homepage, byte for byte, as with a browser)"))

    def test_B5_there_is_no_saved_page_to_fall_back_on(self):
        """v1 could reuse yesterday's baked HTML when Chrome was missing ("the baked HTML is out of date until a build
        with Chrome runs"). That path is gone: the page that is already there is never reused."""
        for gone in ("prerender.py", "prerendered.json", "template.html", "sw.tpl.js"):
            self.assertFalse(os.path.exists(os.path.join(self.copy, gone)), gone + " was retired in Phase 2 (D-02)")
        build = read(os.path.join(self.copy, "build.py"))
        self.assertNotIn("import prerender", build)
        self.assertNotIn("prerendered.json", build)
        write(os.path.join(self.copy, "index.html"), "<!doctype html><title>TEST FIXTURE: a stale page from an older build</title>")
        b = parity.run_build(self.copy, NOW, "v2", path=self.no_chrome)
        self.assertTrue(b["ok"], b["out"][-800:])
        self.assertNotIn("TEST FIXTURE", read(os.path.join(self.copy, "index.html")))


PROOF = []   # (gate, what was broken, what the build said), for the table in the pull request

ROW = ["2026-01-06", "20:00", "TEST FIXTURE Show", "S1 E1 · Not real", "ok", ""]
ROW2 = ["2026-01-13", "20:00", "TEST FIXTURE Show", "S1 E2 · Not real either", "ok", "A summary"]
NIGHT = {"ep": 1, "at": "2026-01-06 22:00", "st": "ok", "guests": "TEST FIXTURE guest", "gst": "ok"}


class ArchiveGates(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ct-archive-")
        self.file = os.path.join(self.tmp, "history.json")
        patch = mock.patch.object(history, "PATH", self.file)
        patch.start()
        self.addCleanup(patch.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("HISTORY_INIT", None)
        quiet = warnings.catch_warnings()   # history.py (v1, kept as is) opens the archive without closing it
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)
        warnings.simplefilter("ignore", ResourceWarning)

    def put(self, value):
        write(self.file, value if isinstance(value, str) else json.dumps(value))

    def stops(self, rule, what, want):
        with self.assertRaises(history.ArchiveError) as cm:
            history.load()
        self.assertEqual(str(cm.exception), want)
        PROOF.append((rule, what, want))

    def test_H0_a_good_archive_loads(self):
        self.put({"episodes": [ROW, ROW2], "wwhl": {"2026-01-06": NIGHT}})
        h = history.load()
        self.assertEqual(h["episodes"], [ROW, ROW2])
        self.assertEqual(h["wwhl"], {"2026-01-06": NIGHT})

    def test_H1_missing(self):
        self.stops("H1", "history.json is missing",
                   "build stopped: history.json is missing. Restore it from git (git checkout -- history.json); "
                   "only for a brand-new archive run HISTORY_INIT=1 python3 build.py")

    def test_H1_a_new_archive_needs_the_explicit_switch(self):
        os.environ["HISTORY_INIT"] = "1"
        self.assertEqual(history.load()["episodes"], [])

    def test_H2_not_json(self):
        self.put("{ not json")
        self.stops("H2", "history.json is not JSON",
                   "build stopped: history.json is not valid JSON (Expecting property name enclosed in double quotes: line 1 column 3 (char 2)). Restore it from git.")

    def test_H3_wrong_shape(self):
        for bad in ([], {"episodes": {}}, {"episodes": [], "wwhl": []}):
            self.put(bad)
            self.stops("H3", f"history.json is {json.dumps(bad)}",
                       "build stopped: history.json has the wrong shape (needs an episodes list and a wwhl object). Restore it from git.")

    def test_H4_empty(self):
        for empty in ({}, {"episodes": [], "wwhl": {}}):
            self.put(empty)
            self.stops("H4", f"history.json is {json.dumps(empty)}",
                       "build stopped: history.json is empty. Restore it from git (an empty archive would wipe the episode history).")

    def test_H5_malformed_rows(self):
        short = ["2026-01-06", "20:00", "TEST FIXTURE Show"]
        self.put({"episodes": [ROW, short], "wwhl": {}})
        self.stops("H5", "an archive row has only three fields",
                   f"build stopped: history.json has 1 malformed episode row(s), e.g. {short!r}")

    def test_H6_same_episode_twice(self):
        self.put({"episodes": [ROW, list(ROW)], "wwhl": {}})
        self.stops("H6", "the archive lists one episode twice",
                   "build stopped: history.json lists the same episode twice: TEST FIXTURE Show|S1E1. Merge those rows by hand.")

    def test_H7_lost_names_everything_that_would_go_missing(self):
        old = {"episodes": [ROW, ROW2], "wwhl": {"2026-01-06": NIGHT, "2026-01-07": NIGHT}}
        blanked = list(ROW2)
        blanked[5] = ""
        new = {"episodes": [blanked], "wwhl": {"2026-01-06": {**NIGHT, "guests": ""}}}
        self.assertEqual(history.lost(old, new), ["episode TEST FIXTURE Show|S1E1", "TEST FIXTURE Show|S1E2 field 5",
                                                  "WWHL 2026-01-06 guests", "WWHL night 2026-01-07"])
        self.assertEqual(history.lost(old, old), [])

    def test_H7_an_update_that_would_lose_a_row_stops_and_leaves_the_file_alone(self):
        self.put({"episodes": [ROW, ROW2], "wwhl": {"2026-01-06": NIGHT}})
        before = read(self.file)
        def careless(h, c, today):   # stands in for a future bug in the step that folds data.js into the archive
            h["episodes"] = h["episodes"][1:]
            return h
        with mock.patch.object(history, "add", careless):
            with self.assertRaises(history.ArchiveError) as cm:
                history.update({}, "2026-12-08")
        self.assertEqual(str(cm.exception), "build stopped: the archive would lose episode TEST FIXTURE Show|S1E1")
        self.assertEqual(read(self.file), before)
        PROOF.append(("H7", "the archive step would drop a row", str(cm.exception)))


def tearDownModule():
    want = {"B%d" % i for i in range(1, 6)} | {"H%d" % i for i in range(1, 8)}
    if {r for r, _, _ in PROOF} != want:
        return   # only write the table from a full, passing run
    os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
    seen, rows = set(), []
    for rule, what, said in sorted(PROOF):
        if rule not in seen:
            seen.add(rule)
            rows.append(f"| {rule} | {what.replace('|', '¦')} | `{said.replace('|', '¦')}` |")
    write(os.path.join(ROOT, ".parity", "proof-gates.md"),
          "# Build gates B1 to B5 and archive gates H1 to H7, each failing on purpose\n\n"
          "| Gate | What was broken on purpose | What the build said |\n|---|---|---|\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    unittest.main()
