"""Tests for apply_grid.py (Track P2): every kind of fix, the undo rule, the "never" list, decisions, grid age.

Built on the Dec 5, 2026 snapshot in tests/fixtures/dec5/ (the morning the daily run missed 7 grid facts).
Run: python3 -m unittest discover -s tests -t .
"""
import copy, csv, datetime as dt, json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import apply_grid, reconcile  # noqa: E402

FX = os.path.join(HERE, "fixtures", "dec5")
TODAY = "2026-12-05"
NOW = dt.datetime(2026, 12, 5, 18, 10, tzinfo=dt.timezone.utc)  # grid read 18:05 UTC (1:05 PM ET)


def load_grid():
    with open(os.path.join(FX, "bravo-grid.json")) as f:
        return json.load(f)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.data = os.path.join(self.tmp, "data.js")
        shutil.copy(os.path.join(FX, "data.js"), self.data)
        self.grid = load_grid()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, checked=None, now=NOW, today=TODAY, grid=None, dry_run=False):
        return apply_grid.run(grid or self.grid, self.data, checked or {}, today, now, dry_run=dry_run)

    def by(self, results):
        return {(r["item"], r["kind"]): r for r in results}

    def mutate_text(self, old, new):
        with open(self.data) as f:
            t = f.read()
        self.assertEqual(t.count(old), 1, old)
        with open(self.data, "w") as f:
            f.write(t.replace(old, new))

    def site(self):
        return reconcile.load_data(self.data)

    def ep(self, night, show):
        return next(e for e in self.site()["EPISODES"] if e[0] == night and e[2] == show)


class Dec5Morning(Base):
    """The real Dec 5 morning: 2 runtimes, 1 missing episode, 4 missing WWHL airings."""

    def test_applies_all_seven_and_leaves_no_diff(self):
        results, _ = self.run_it()
        r = self.by(results)
        self.assertEqual({x["result"] for x in results}, {"applied"})
        self.assertEqual(len(results), 7)
        self.assertEqual(r[("EP|2026-12-15|RHONY", "runtime")]["to"], "90")
        self.assertEqual(reconcile.reconcile(self.grid, self.site(), TODAY)["total"], 0)

    def test_new_rows_are_right(self):
        self.run_it()
        d = self.site()
        self.assertEqual(d["WWHL"]["airings"]["2026-12-15"], [204, "2026-12-16 03:30", "ok"])
        sc = self.ep("2026-12-17", "Southern Charm")
        self.assertEqual(sc[:6], ["2026-12-17", "20:00", "Southern Charm", "S12 E6", "ok", ""])
        self.assertEqual(len(sc), 6)  # 60 minutes: no runtime field, no synopsis written
        self.assertEqual(self.ep("2026-12-16", "Small Town Trouble: Texas")[8], 75)

    def test_nothing_else_in_the_file_changed(self):
        with open(self.data) as f:
            before = f.read().split("\n")
        self.run_it()
        with open(self.data) as f:
            after = f.read().split("\n")
        self.assertEqual(len(after) - len(before), 1)  # one new EPISODES line; airings go on existing lines
        changed = [l for l in after if l not in before]
        self.assertLessEqual(len(changed), 6)
        for l in changed:
            self.assertTrue(l.strip().startswith('["2026-12-1') or '"2026-12-1' in l, l)

    def test_rows_stay_in_date_order(self):
        self.run_it()
        eps = self.site()["EPISODES"]
        keys = [(e[0], e[1] or "99:99") for e in eps]
        self.assertEqual(keys, sorted(keys))

    def test_dry_run_changes_nothing(self):
        with open(self.data) as f:
            before = f.read()
        results, _ = self.run_it(dry_run=True)
        with open(self.data) as f:
            self.assertEqual(f.read(), before)
        self.assertEqual(len(results), 7)

    def test_second_run_is_a_no_op(self):
        self.run_it()
        results, _ = self.run_it()
        self.assertEqual([(r["item"], r["result"]) for r in results], [("grid", "left")])


class EachKind(Base):
    """One test per kind the script may apply, using a deliberately broken copy of an existing row."""

    def test_time(self):
        self.mutate_text('["2026-12-07","20:00","Below Deck"', '["2026-12-07","21:00","Below Deck"')
        r = self.by(self.run_it()[0])[("EP|2026-12-07|Below Deck", "time")]
        self.assertEqual((r["from"], r["to"], r["result"]), ("21:00", "20:00", "applied"))
        self.assertEqual(self.ep("2026-12-07", "Below Deck")[1], "20:00")

    def test_episode_number_keeps_title(self):
        e = self.ep("2026-12-07", "Below Deck")
        old = json.dumps(e[3], ensure_ascii=True)
        self.mutate_text(old, old.replace("E9", "E8"))
        r = self.by(self.run_it()[0])[("EP|2026-12-07|Below Deck", "episode_number")]
        self.assertEqual(r["result"], "applied")
        self.assertEqual(self.ep("2026-12-07", "Below Deck")[3], e[3])

    def test_title_replaced_and_added(self):
        e = self.ep("2026-12-07", "Below Deck")
        old = json.dumps(e[3], ensure_ascii=True)
        self.mutate_text(old, json.dumps(e[3].split(" · ")[0], ensure_ascii=True))  # title removed
        r = self.by(self.run_it()[0])[("EP|2026-12-07|Below Deck", "title")]
        self.assertEqual(r["result"], "applied")
        self.assertEqual(reconcile.norm(self.ep("2026-12-07", "Below Deck")[3].split(" · ")[1]), "smoke and mirrors")

    def test_title_keeps_note(self):
        e = self.ep("2026-12-07", "Below Deck")
        old = json.dumps(e[3], ensure_ascii=True)
        self.mutate_text(old, json.dumps("S13 E9 · Wrong · a note", ensure_ascii=True))
        self.run_it()
        parts = self.ep("2026-12-07", "Below Deck")[3].split(" · ")
        self.assertEqual(parts[2], "a note")

    def test_runtime_back_to_60_drops_the_field(self):
        self.run_it()  # gives RHONY Dec 15 a 90
        g = copy.deepcopy(self.grid)
        for row in g["rows"]:
            if row["night"] == "2026-12-15" and "New York" in row["show"] and row.get("premiere"):
                row["runtime"] = 60
        self.run_it(grid=g)
        self.assertEqual(len(self.ep("2026-12-15", "RHONY")), 8)

    def test_wwhl_number_time_runtime(self):
        self.mutate_text('"2026-12-07":[198,', '"2026-12-07":[197,')
        r = self.by(self.run_it()[0])
        self.assertEqual(r[("WWHL|2026-12-07", "wwhl_number")]["result"], "applied")
        g = copy.deepcopy(self.grid)
        for row in g["rows"]:
            if row["night"] == "2026-12-07" and row["show"] == reconcile.WWHL and row.get("premiere"):
                row["runtime"], row["time"] = 45, "03:45"
        r = self.by(self.run_it(grid=g)[0])
        self.assertEqual(r[("WWHL|2026-12-07", "wwhl_time")]["result"], "applied")
        self.assertEqual(r[("WWHL|2026-12-07", "wwhl_runtime")]["result"], "applied")
        a = self.site()["WWHL"]["airings"]["2026-12-07"]
        self.assertEqual((a[0], a[1][-5:], a[3]), (198, "03:45", 45))


class GridGaps(Base):
    """Bravo's grid sometimes leaves out a WWHL episode number or an end time (the reader saves null)."""

    def gap(self, night, show, field):
        g = copy.deepcopy(self.grid)
        hits = [r for r in g["rows"] if r["night"] == night and show in r["show"] and r.get("premiere")]
        self.assertTrue(hits)
        for r in hits:
            r[field] = None
        return g

    def test_new_wwhl_without_a_number_is_handed_over(self):
        r = self.by(self.run_it(grid=self.gap("2026-12-15", reconcile.WWHL, "episode"))[0])
        got = r[("WWHL|2026-12-15", "wwhl_missing")]
        self.assertEqual(got["result"], "handed_over")
        self.assertIn("no WWHL episode number", got["reason"])
        self.assertIn("no number", got["to"])
        self.assertNotIn("2026-12-15", self.site()["WWHL"]["airings"])
        self.assertEqual(r[("WWHL|2026-12-14", "wwhl_missing")]["result"], "applied")  # the other nights still go in

    def test_existing_wwhl_number_is_kept(self):
        self.run_it(grid=self.gap("2026-12-07", reconcile.WWHL, "episode"))
        self.assertEqual(self.site()["WWHL"]["airings"]["2026-12-07"][0], 198)

    def test_edit_airing_never_writes_an_empty_number(self):
        with open(self.data) as f:
            lines = f.read().split("\n")
        item = {"key": "WWHL|2026-12-07", "night": "2026-12-07", "kind": "wwhl_number", "site": 198, "grid": None}
        with self.assertRaises(apply_grid.Skip):
            apply_grid.edit_airing(lines, item, self.site())

    def test_new_rows_without_a_runtime_leave_the_field_out(self):
        g = self.gap("2026-12-17", "Southern Charm", "runtime")
        for r in g["rows"]:
            if r["night"] == "2026-12-15" and r["show"] == reconcile.WWHL and r.get("premiere"):
                r["runtime"] = None
        r = self.by(self.run_it(grid=g)[0])
        self.assertEqual(r[("EP|2026-12-17|Southern Charm", "missing_episode")]["result"], "applied")
        self.assertEqual(r[("WWHL|2026-12-15", "wwhl_missing")]["result"], "applied")
        self.assertEqual(len(self.ep("2026-12-17", "Southern Charm")), 6)
        self.assertEqual(len(self.site()["WWHL"]["airings"]["2026-12-15"]), 3)


    def test_a_runtime_that_cant_be_right_is_never_written(self):
        """DATA-01 (Dec 23, 2026): a WWHL that ran 23:45 to 00:15 came through as -1410 minutes, apply_grid wrote it
        into data.js, and the build stopped on C30. Now such a row goes in without the runtime field."""
        g = copy.deepcopy(self.grid)
        for r in g["rows"]:
            if r["night"] == "2026-12-15" and r["show"] == reconcile.WWHL and r.get("premiere"):
                r["runtime"] = -1410
            if r["night"] == "2026-12-17" and "Southern Charm" in r["show"] and r.get("premiere"):
                r["runtime"] = -1345
            if r["night"] == "2026-12-15" and "New York" in r["show"] and r.get("premiere"):
                r["runtime"] = -1290   # the site's RHONY row keeps its runtime: nothing to apply
        r = self.by(self.run_it(grid=g)[0])
        self.assertEqual(r[("WWHL|2026-12-15", "wwhl_missing")]["result"], "applied")
        self.assertEqual(r[("EP|2026-12-17|Southern Charm", "missing_episode")]["result"], "applied")
        self.assertNotIn(("EP|2026-12-15|RHONY", "runtime"), r)
        self.assertEqual(self.site()["WWHL"]["airings"]["2026-12-15"], [204, "2026-12-16 03:30", "ok"])
        self.assertEqual(len(self.ep("2026-12-17", "Southern Charm")), 6)
        self.assertEqual(len(self.ep("2026-12-15", "RHONY")), 6)
        with open(self.data) as f:
            self.assertNotRegex(f.read(), r",-\d+\]")   # no negative number closes any row or airing

    def test_a_runtime_check_js_would_stop_on_is_handed_over(self):
        """Believable on the grid (10-300) but outside what check.js accepts: C31 allows 15-240 for an episode,
        C30 10-180 for WWHL. Writing it would stop the build, so the item goes to the AI instead."""
        with open(self.data) as f:
            lines = f.read().split("\n")
        ep = {"key": "EP|2026-12-15|RHONY", "night": "2026-12-15", "kind": "runtime", "site": 60, "grid": 250}
        with self.assertRaisesRegex(apply_grid.Skip, r"runtime 250 is outside the 15-240 minutes check\.js accepts \(C31\)"):
            apply_grid.edit_episode(lines, ep, self.site())
        ww = {"key": "WWHL|2026-12-07", "night": "2026-12-07", "kind": "wwhl_runtime", "site": 30, "grid": 200}
        with self.assertRaisesRegex(apply_grid.Skip, r"runtime 200 is outside the 10-180 minutes check\.js accepts \(C30\)"):
            apply_grid.edit_airing(lines, ww, self.site())
        for g in (-1410, 0, 9, None):
            ww["grid"] = g
            with self.assertRaises(apply_grid.Skip):
                apply_grid.edit_airing(lines, ww, self.site())
        self.assertIsNone(apply_grid._runtime_field(250, reconcile.DEFAULT_RUNTIME, "EP"))
        self.assertIsNone(apply_grid._runtime_field(-1410, reconcile.WWHL_DEFAULT_RUNTIME, "WWHL"))
        self.assertEqual(apply_grid._runtime_field(75, reconcile.DEFAULT_RUNTIME, "EP"), 75)
        g = copy.deepcopy(self.grid)
        for row in g["rows"]:
            if row["night"] == "2026-12-15" and "New York" in row["show"] and row.get("premiere"):
                row["runtime"] = 250
        r = self.by(self.run_it(grid=g)[0])
        self.assertEqual(r[("EP|2026-12-15|RHONY", "runtime")]["result"], "handed_over")
        self.assertEqual(len(self.ep("2026-12-15", "RHONY")), 6)

    def test_the_runtime_limits_are_check_js_limits(self):
        with open(os.path.join(os.path.dirname(HERE), "src", "checks", "data_rules.js"), encoding="utf-8") as f:
            rules = f.read()
        import re
        ww = re.search(r"a\[3\] >= (\d+) && a\[3\] <= (\d+)\)\)\s*err\(\"C30\"", rules)
        ep = re.search(r"e\[8\] >= (\d+) && e\[8\] <= (\d+)\)\)\s*err\(\"C31\"", rules)
        self.assertTrue(ww and ep, "C30/C31 changed shape: update apply_grid.RUNTIME_RULE and this test together")
        self.assertEqual(apply_grid.RUNTIME_RULE, {"EP": (int(ep[1]), int(ep[2])), "WWHL": (int(ww[1]), int(ww[2]))})


class Plausibility(Base):
    """Two guards (audit, Dec 23, 2026): a made-up episode number that check.js's C49 would stop on is handed over, and so
    is every time change when the grid's times all moved together (DATA-03: a 3-hour shift was applied and published)."""

    def grid_with(self, change):
        g = copy.deepcopy(self.grid)
        for row in g["rows"]:
            if row.get("premiere"):
                change(row)
        return g

    def shifted(self, minutes_by_night, shows=None):
        """The grid with these nights' new episodes (all, or only `shows`) moved by so many minutes; WWHL too if listed."""
        def change(row):
            m = minutes_by_night.get(row["night"])
            if m is None or (shows and not any(s in row["show"] for s in shows)):
                return
            t = dt.datetime.fromisoformat(f'{row["date"]}T{row["time"]}') + dt.timedelta(minutes=m)
            row["date"], row["time"] = t.date().isoformat(), t.strftime("%H:%M")
        return self.grid_with(change)

    def times(self, results):
        return [r for r in results if r["kind"] in ("time", "wwhl_time")]

    def test_a_made_up_number_is_never_added(self):
        g = self.grid_with(lambda r: r.update(episode=50) if r["night"] == "2026-12-17" and r["show"] == "Southern Charm" else None)
        r = self.by(self.run_it(grid=g)[0])[("EP|2026-12-17|Southern Charm", "missing_episode")]
        self.assertEqual(r["result"], "handed_over")
        self.assertIn("S12 E6–E49 missing", r["reason"])
        self.assertIn("C49", r["reason"])
        self.assertFalse(any(e[0] == "2026-12-17" and e[2] == "Southern Charm" for e in self.site()["EPISODES"]))

    def test_a_made_up_number_never_replaces_a_real_one(self):
        before = self.ep("2026-12-07", "Below Deck")[3]
        g = self.grid_with(lambda r: r.update(episode=50) if r["night"] == "2026-12-07" and r["show"] == "Below Deck" else None)
        r = self.by(self.run_it(grid=g)[0])[("EP|2026-12-07|Below Deck", "episode_number")]
        self.assertEqual(r["result"], "handed_over")
        self.assertIn("C49", r["reason"])
        self.assertEqual(self.ep("2026-12-07", "Below Deck")[3], before)

    def test_the_next_number_and_a_gap_it_fills_still_apply(self):
        results, _ = self.run_it()   # SC S12 E6 after E5: the real Dec 5 morning
        self.assertEqual(self.by(results)[("EP|2026-12-17|Southern Charm", "missing_episode")]["result"], "applied")
        self.assertEqual(apply_grid.new_gaps([], [["d", "t", "X", "S1 E1"], ["d", "t", "X", "S1 E3"]],
                                             [["d", "t", "X", "S1 E1"], ["d", "t", "X", "S1 E3"], ["d", "t", "X", "S1 E2"]], "X"), [])
        self.assertEqual(apply_grid.new_gaps([], [["d", "t", "X", "S1 E1"]], [["d", "t", "X", "S1 E1"], ["d", "t", "X", "S1 E3–4"]], "X"),
                         [(1, 2, 2)])
        # a gap that was already there is check.js's to report, not a reason to refuse the next episode
        self.assertEqual(apply_grid.new_gaps([], [["d", "t", "X", "S1 E1"], ["d", "t", "X", "S1 E3"]],
                                             [["d", "t", "X", "S1 E1"], ["d", "t", "X", "S1 E3"], ["d", "t", "X", "S1 E4"]], "X"), [])

    def test_history_json_counts_like_c49(self):
        """history.json's episodes count, as they do in C49: with E1-E4 there and E5 in data.js, E7 leaves E6 missing."""
        with open(os.path.join(self.tmp, "history.json"), "w", encoding="utf-8") as f:
            json.dump({"episodes": [["2026-11-26", "20:00", "Southern Charm", f"S12 E{n}", "ok", ""] for n in (1, 2, 3, 4)]}, f)
        g = self.grid_with(lambda r: r.update(episode=7) if r["night"] == "2026-12-17" and r["show"] == "Southern Charm" else None)
        r = self.by(self.run_it(grid=g)[0])[("EP|2026-12-17|Southern Charm", "missing_episode")]
        self.assertEqual(r["result"], "handed_over")   # E1-E5 known, E7 leaves E6 missing
        self.assertIn("S12 E6 missing", r["reason"])
        self.assertEqual([x[3] for x in apply_grid.load_archive(self.data)], [f"S12 E{n}" for n in (1, 2, 3, 4)])

    def test_times_that_all_moved_together_are_handed_over(self):
        g = self.shifted({"2026-12-07": -180, "2026-12-08": -180, "2026-12-09": -180}, shows=("Below Deck", "New York", "Salt Lake"))
        results, _ = self.run_it(grid=g)
        t = self.times(results)
        self.assertEqual(len(t), 3)
        self.assertEqual({r["result"] for r in t}, {"handed_over"})
        self.assertIn("all moved -3:00", t[0]["reason"])
        self.assertEqual(self.ep("2026-12-07", "Below Deck")[1], "20:00")
        self.assertEqual(self.by(results)[("EP|2026-12-17|Southern Charm", "missing_episode")]["result"], "applied")   # the rest still applies

    def test_a_whole_grid_moved_three_hours_writes_no_time(self):
        nights = sorted({r["night"] for r in self.grid["rows"] if r["night"] >= TODAY})
        results, _ = self.run_it(grid=self.shifted({n: -180 for n in nights}))
        t = self.times(results)
        self.assertGreater(len(t), 4)
        self.assertEqual({r["result"] for r in t}, {"handed_over"})
        self.assertEqual(self.ep("2026-12-08", "RHONY")[1], "20:00")

    def test_more_than_four_time_changes_are_handed_over(self):
        moves = {"2026-12-06": 15, "2026-12-07": 30, "2026-12-08": 45, "2026-12-09": 60, "2026-12-10": 75}
        results, _ = self.run_it(grid=self.shifted(moves, shows=("Potomac", "Below Deck", "New York", "Salt Lake", "Southern Charm")))
        t = self.times(results)
        self.assertEqual(len(t), 5)
        self.assertEqual({r["result"] for r in t}, {"handed_over"})
        self.assertIn("5 time changes in one grid", t[0]["reason"])

    def test_one_night_moved_still_applies(self):
        """Bravo moving one night's lineup (two shows by the same amount) is a real change, and so is one show."""
        results, _ = self.run_it(grid=self.shifted({"2026-12-09": 30}, shows=("Salt Lake", "Small Town")))
        t = self.times(results)
        self.assertEqual(len(t), 2)
        self.assertEqual({r["result"] for r in t}, {"applied"})
        self.assertEqual(self.ep("2026-12-09", "RHOSLC")[1], "20:30")

    def test_one_show_moved_on_three_nights_still_applies(self):
        """Bravo moving one show's slot for a week moves it by the same amount every night it airs. That is a schedule
        change; a grid whose times moved together moves several shows (review of the audit branch)."""
        g = self.shifted({"2026-12-07": 30, "2026-12-08": 30, "2026-12-09": 30}, shows=("Watch What Happens",))
        results, _ = self.run_it(grid=g)
        t = self.times(results)
        self.assertEqual(len(t), 3)
        self.assertEqual({r["result"] for r in t}, {"applied"}, [r.get("reason") for r in t])
        self.assertIsNotNone(apply_grid.moved_together(
            [{"kind": "time", "key": "EP|2026-12-0%d|%s" % (n, s), "night": "2026-12-0%d" % n, "site": "20:00", "grid": "20:30"}
             for n, s in ((7, "A"), (8, "B"), (9, "A"))]), "two shows moved alike on three nights still count as together")

    def test_a_decided_item_does_not_count(self):
        g = self.shifted({"2026-12-07": -180, "2026-12-08": -180, "2026-12-09": -180}, shows=("Below Deck", "New York", "Salt Lake"))
        results, _ = self.run_it(grid=g, checked={"decisions": {"EP|2026-12-09|RHOSLC|time": "TEST FIXTURE: checked by hand"}})
        r = self.by(results)
        self.assertEqual(r[("EP|2026-12-09|RHOSLC", "time")]["result"], "left")
        self.assertEqual(r[("EP|2026-12-07|Below Deck", "time")]["result"], "applied")   # two left, on two nights: not "together"


class Never(Base):
    def test_never_deletes_an_episode(self):
        self.mutate_text('["2026-12-07","20:00","Below Deck"', '["2026-12-11","20:00","Southern Charm","S12 E9","li",""],\n  ["2026-12-07","20:00","Below Deck"')
        r = self.by(self.run_it()[0])[("EP|2026-12-11|Southern Charm", "extra_episode")]
        self.assertEqual(r["result"], "handed_over")
        self.assertIn("never deletes", r["reason"])
        self.ep("2026-12-11", "Southern Charm")  # still there

    def test_never_deletes_a_wwhl_airing(self):
        self.mutate_text('"2026-12-07":[198,', '"2026-12-12":[300,"2026-12-12 23:00","li"],"2026-12-07":[198,')
        r = self.by(self.run_it()[0])[("WWHL|2026-12-12", "wwhl_extra")]
        self.assertEqual(r["result"], "handed_over")
        self.assertIn("2026-12-12", self.site()["WWHL"]["airings"])

    def test_never_adds_an_unknown_show(self):
        g = copy.deepcopy(self.grid)
        g["rows"].append({"night": "2026-12-12", "date": "2026-12-12", "time": "22:00", "runtime": 60, "show": "Brand New Show",
                          "season": 1, "episode": 1, "title": "Pilot", "premiere": True, "synopsis": ""})
        r = self.by(self.run_it(grid=g)[0])[("EP|2026-12-12|Brand New Show", "missing_episode")]
        self.assertEqual(r["result"], "handed_over")
        self.assertFalse(any(e[2] == "Brand New Show" for e in self.site()["EPISODES"]))

    def test_never_touches_status_guests_or_links(self):
        before = self.site()
        self.run_it()
        after = self.site()
        self.assertEqual(before["WWHL"].get("guests"), after["WWHL"].get("guests"))
        old = {(e[0], e[2]): e for e in before["EPISODES"]}
        for e in after["EPISODES"]:
            if (e[0], e[2]) in old:
                o = old[(e[0], e[2])]
                self.assertEqual(e[4], o[4])                           # status
                pad = lambda r: (list(r[5:8]) + ["", None, ""][len(r[5:8]):])  # a runtime fills empty defaults
                self.assertEqual(pad(e), pad(o))                       # synopsis, peacock, link


class Rules(Base):
    def test_decision_is_left_alone(self):
        checked = {"decisions": {"EP|2026-12-17|Southern Charm|missing_episode": "test reason"}}
        r = self.by(self.run_it(checked)[0])[("EP|2026-12-17|Southern Charm", "missing_episode")]
        self.assertEqual(r["result"], "left")
        self.assertFalse(any(e[0] == "2026-12-17" and e[2] == "Southern Charm" for e in self.site()["EPISODES"]))

    def test_grid_over_36_hours_applies_nothing(self):
        with open(self.data) as f:
            before = f.read()
        results, _ = self.run_it(now=NOW + dt.timedelta(hours=37))
        self.assertEqual(len(results), 1)
        self.assertIn("cross-check only", results[0]["reason"])
        with open(self.data) as f:
            self.assertEqual(f.read(), before)

    def test_old_grid_skips_tonight_and_tomorrow(self):
        # Next morning (Dec 6) with the Dec 5 grid: 16 h old, so later nights apply but tonight/tomorrow are handed over.
        self.mutate_text('"2026-12-07":[198,', '"2026-12-07":[197,')
        results, _ = self.run_it(today="2026-12-06", now=NOW + dt.timedelta(hours=16))
        r = self.by(results)
        self.assertEqual(r[("WWHL|2026-12-07", "wwhl_number")]["result"], "handed_over")
        self.assertEqual(r[("WWHL|2026-12-14", "wwhl_missing")]["result"], "applied")

    def test_no_grid(self):
        results, _ = self.run_it(grid={"rows": []})
        self.assertEqual(results[0]["result"], "handed_over")


class Undo(Base):
    def test_undone_when_another_field_changes(self):
        real = apply_grid.EDITORS["time"]

        def sloppy(lines, item, data):
            out = real(lines, item, data)
            return [l.replace('"Southern Charm","S12 E4', '"Southern Charm","S12 E40') for l in out]
        self.mutate_text('["2026-12-07","20:00","Below Deck"', '["2026-12-07","21:00","Below Deck"')
        apply_grid.EDITORS["time"] = sloppy
        try:
            results, _ = self.run_it()
        finally:
            apply_grid.EDITORS["time"] = real
        r = self.by(results)[("EP|2026-12-07|Below Deck", "time")]
        self.assertEqual(r["result"], "undone")
        self.assertIn("more than the intended field", r["reason"])
        self.assertEqual(self.ep("2026-12-07", "Below Deck")[1], "21:00")      # put back
        self.assertFalse(any("E40" in e[3] for e in self.site()["EPISODES"]))
        self.assertEqual(self.by(results)[("WWHL|2026-12-14", "wwhl_missing")]["result"], "applied")  # the rest carries on

    def test_undone_when_difference_remains(self):
        real = apply_grid.EDITORS["wwhl_missing"]
        apply_grid.EDITORS["wwhl_missing"] = lambda lines, item, data: list(lines)
        orig_expected = apply_grid.expected_change
        apply_grid.expected_change = lambda before, item: before if item["kind"] == "wwhl_missing" else orig_expected(before, item)
        try:
            results, _ = self.run_it()
        finally:
            apply_grid.EDITORS["wwhl_missing"] = real
            apply_grid.expected_change = orig_expected
        r = self.by(results)[("WWHL|2026-12-14", "wwhl_missing")]
        self.assertEqual(r["result"], "undone")
        self.assertIn("still there", r["reason"])

    def test_undone_when_file_breaks(self):
        real = apply_grid.EDITORS["runtime"]
        apply_grid.EDITORS["runtime"] = lambda lines, item, data: [l.replace("const EPISODES = [", "const EPISODES = [[") for l in real(lines, item, data)]
        try:
            results, _ = self.run_it()
        finally:
            apply_grid.EDITORS["runtime"] = real
        self.assertTrue(all(r["result"] == "undone" for r in results if r["kind"] == "runtime"))
        reconcile.load_data(self.data)  # file still loads


class Log(Base):
    def test_log_rows(self):
        path = os.path.join(self.tmp, "grid-apply-log.csv")
        results, _ = self.run_it()
        apply_grid.append_log(path, results)
        apply_grid.append_log(path, results)
        with open(path) as f:
            rows = list(csv.reader(f))
        self.assertEqual(rows[0], apply_grid.LOG_HEADER)
        self.assertEqual(len(rows), 1 + 14)
        self.assertTrue(all(r[5] in ("applied", "undone", "handed_over", "left") for r in rows[1:]))


if __name__ == "__main__":
    unittest.main()
