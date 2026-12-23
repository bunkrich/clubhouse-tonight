"""Tests for reconcile.py, built from the Dec 5, 2026 snapshot (spec item 7).

Fixtures in tests/fixtures/dec5/: bravo-grid.json and tvmaze-bravo.json from commit 03b2772 (grid read Dec 5, 1:05 PM ET),
and data.js from the commit before it (the site as it stood when the daily run missed things).
Run: python3 -m unittest discover tests
"""
import copy, json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import reconcile  # noqa: E402

FX = os.path.join(HERE, "fixtures", "dec5")


class Dec5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(FX, "bravo-grid.json")) as f:
            cls.grid = json.load(f)
        cls.data = reconcile.load_data(os.path.join(FX, "data.js"))
        cls.diff = reconcile.reconcile(cls.grid, cls.data, "2026-12-05")
        cls.by_key = {}
        for it in cls.diff["items"]:
            cls.by_key.setdefault(it["key"], []).append(it)

    def kinds(self, key):
        return {it["kind"] for it in self.by_key.get(key, [])}

    def test_southern_charm_stays_8pm(self):
        self.assertNotIn("time", self.kinds("EP|2026-12-10|Southern Charm"))
        sc17 = self.by_key["EP|2026-12-17|Southern Charm"][0]
        self.assertEqual(sc17["kind"], "missing_episode")
        self.assertEqual(sc17["grid"]["time"], "20:00")

    def test_wwhl_dec_14_to_16_in_diff(self):
        for night in ("2026-12-14", "2026-12-15", "2026-12-16"):
            self.assertIn("wwhl_missing", self.kinds(f"WWHL|{night}"), night)
        self.assertEqual(self.by_key["WWHL|2026-12-15"][0]["grid"]["airtime"], "2026-12-16 03:30")

    def test_runtimes(self):
        rh = [i for i in self.by_key["EP|2026-12-15|RHONY"] if i["kind"] == "runtime"][0]
        st = [i for i in self.by_key["EP|2026-12-16|Small Town Trouble: Texas"] if i["kind"] == "runtime"][0]
        self.assertEqual((rh["site"], rh["grid"]), (60, 90))
        self.assertEqual((st["site"], st["grid"]), (60, 75))

    def test_tvmaze_never_becomes_an_edit(self):
        # TVmaze listed a placeholder RHONJ S15 E1 on Dec 17 and WWHL numbers one behind Bravo's.
        self.assertFalse(any("RHONJ" in it["key"] for it in self.diff["items"]))
        for it in self.diff["items"]:
            if it["kind"] == "wwhl_missing":
                self.assertEqual(it["grid"]["episode"], {"2026-12-14": 203, "2026-12-15": 204, "2026-12-16": 205, "2026-12-17": 206}[it["night"]])

    def test_movies_and_out_of_scope_ignored(self):
        self.assertGreater(self.diff["skipped_grid_rows"]["movie"], 0)
        self.assertGreater(self.diff["skipped_grid_rows"]["out_of_scope"], 0)
        self.assertFalse(any("Married" in it["key"] for it in self.diff["items"]))

    def test_placeholder_title_dot_ignored(self):
        self.assertNotIn("title", self.kinds("EP|2026-12-15|RHONY"))

    def test_exact_count(self):
        self.assertEqual(self.diff["counts"], {"runtime": 2, "missing_episode": 1, "wwhl_missing": 4})


class Synthetic(unittest.TestCase):
    """Mismatches the Dec 5 snapshot didn't happen to contain."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(FX, "bravo-grid.json")) as f:
            cls.grid = json.load(f)
        cls.base = reconcile.load_data(os.path.join(FX, "data.js"))

    def run_with(self, mutate):
        d = copy.deepcopy(self.base)
        mutate(d)
        return reconcile.reconcile(self.grid, d, "2026-12-05")["items"]

    def ep(self, d, night, show):
        return next(e for e in d["EPISODES"] if e[0] == night and e[2] == show)

    def test_time_number_title(self):
        def m(d):
            e = self.ep(d, "2026-12-07", "Below Deck")
            e[1] = "21:00"
            e[3] = "S13 E8 · Wrong Title"
        items = {i["kind"]: i for i in self.run_with(m) if i["key"] == "EP|2026-12-07|Below Deck"}
        self.assertEqual(items["time"]["grid"], "20:00")
        self.assertEqual(items["episode_number"]["grid"], "S13 E9")
        self.assertEqual(items["title"]["grid"].lower(), "smoke and mirrors")

    def test_title_case_only_is_not_a_change(self):
        def m(d):
            e = self.ep(d, "2026-12-07", "Below Deck")
            e[3] = "S13 E9 · SMOKE AND MIRRORS"
        self.assertFalse(any(i["kind"] == "title" and i["night"] == "2026-12-07" for i in self.run_with(m)))

    def test_extra_episode_and_wwhl(self):
        def m(d):
            d["EPISODES"].append(["2026-12-11", "20:00", "Southern Charm", "S12 E9", "li", ""])
            d["WWHL"]["airings"]["2026-12-07"][0] = 999
            d["WWHL"]["airings"]["2026-12-12"] = [300, "2026-12-12 23:00", "li"]
        kinds = {(i["kind"], i["night"]) for i in self.run_with(m)}
        self.assertIn(("extra_episode", "2026-12-11"), kinds)
        self.assertIn(("wwhl_number", "2026-12-07"), kinds)
        self.assertIn(("wwhl_extra", "2026-12-12"), kinds)

    def test_skips_silence_extra(self):
        def m(d):
            d["EPISODES"].append(["2026-12-11", "20:00", "Southern Charm", "S12 E9", "li", ""])
            d["SKIPS"].append(["2026-12-11", "Southern Charm", "test"])
        self.assertFalse(any(i["kind"] == "extra_episode" for i in self.run_with(m)))



class GridGaps(unittest.TestCase):
    """A row with no end time on Bravo's grid has no runtime; it used to stop the whole comparison."""

    def setUp(self):
        with open(os.path.join(FX, "bravo-grid.json")) as f:
            self.grid = json.load(f)
        self.data = reconcile.load_data(os.path.join(FX, "data.js"))

    def blank(self, night, show, field):
        hits = [r for r in self.grid["rows"] if r["night"] == night and show in r["show"] and r.get("premiere")]
        self.assertTrue(hits)
        for r in hits:
            r[field] = None

    def items(self):
        return reconcile.reconcile(self.grid, self.data, "2026-12-05")["items"]

    def test_missing_runtime_is_not_a_difference(self):
        before = {(i["key"], i["kind"]) for i in self.items()}
        self.assertIn(("EP|2026-12-15|RHONY", "runtime"), before)
        self.blank("2026-12-15", "New York", "runtime")
        self.blank("2026-12-07", reconcile.WWHL, "runtime")
        after = {(i["key"], i["kind"]) for i in self.items()}
        self.assertEqual(before - after, {("EP|2026-12-15|RHONY", "runtime")})  # everything else is still compared
        self.assertEqual(after - before, set())

    def put(self, night, show, field, value):
        hits = [r for r in self.grid["rows"] if r["night"] == night and show in r["show"] and r.get("premiere")]
        self.assertTrue(hits)
        for r in hits:
            r[field] = value

    def test_a_runtime_that_cant_be_right_is_unknown(self):
        """DATA-01 (Dec 23, 2026): Bravo's page dated the end of a slot that crossed midnight 24 hours early, so the
        saved grid held negative runtimes (-1410 for a 23:45 WWHL), and applying one stopped the morning build.
        A grid runtime outside 10-300 minutes is treated like a missing one: not compared, carried as None."""
        before = {(i["key"], i["kind"]) for i in self.items()}
        self.put("2026-12-15", "New York", "runtime", -1365)       # RHONY: the site says 60, the grid said 90
        self.put("2026-12-07", reconcile.WWHL, "runtime", -1410)   # an airing the site has
        self.put("2026-12-15", reconcile.WWHL, "runtime", -1410)   # an airing the site lacks
        self.put("2026-12-17", "Southern Charm", "runtime", 1440)  # an episode the site lacks
        items = self.items()
        after = {(i["key"], i["kind"]) for i in items}
        self.assertEqual(before - after, {("EP|2026-12-15|RHONY", "runtime")})
        self.assertEqual(after - before, set())
        self.assertNotIn(("WWHL|2026-12-07", "wwhl_runtime"), after)
        new = {i["key"]: i for i in items if i["kind"] in ("wwhl_missing", "missing_episode")}
        self.assertIsNone(new["WWHL|2026-12-15"]["grid"]["runtime"])
        self.assertIsNone(new["EP|2026-12-17|Southern Charm"]["grid"]["runtime"])
        for key in ("WWHL|2026-12-15", "EP|2026-12-17|Southern Charm"):
            self.assertNotIn("-1410", new[key]["edit"])
            self.assertNotIn("1440", new[key]["edit"])

    def test_believable_runtimes_are_kept(self):
        for value, want in ((9, None), (10, 10), (75, 75), (300, 300), (301, None), (-1365, None), (0, None),
                            (None, None), (True, None), ("60", None), (60.0, None)):
            self.assertEqual(reconcile.grid_runtime({"runtime": value}), want, value)
        self.assertIsNone(reconcile.grid_runtime({}))

    def test_an_unbelievable_runtime_is_not_stamped_as_checked(self):
        import tempfile
        self.put("2026-12-10", "Southern Charm", "runtime", -1380)
        self.put("2026-12-07", reconcile.WWHL, "runtime", -1410)
        path = os.path.join(tempfile.mkdtemp(), "checked.json")
        reconcile.stamp(self.grid, self.data, "2026-12-05", path)
        with open(path) as f:
            facts = json.load(f)["facts"]
        self.assertNotIn("EP|2026-12-10|Southern Charm", facts)
        self.assertNotIn("WWHL|2026-12-07", facts)
        self.assertIn("EP|2026-12-07|Below Deck", facts)

    def test_missing_wwhl_number_is_not_a_difference(self):
        self.blank("2026-12-07", reconcile.WWHL, "episode")
        self.assertFalse(any(i["key"] == "WWHL|2026-12-07" for i in self.items()))

    def test_suggested_edits_never_say_none(self):
        self.blank("2026-12-17", "Southern Charm", "runtime")
        self.blank("2026-12-15", reconcile.WWHL, "runtime")
        self.blank("2026-12-15", reconcile.WWHL, "episode")
        edits = [i["edit"] for i in self.items() if i["key"] in ("EP|2026-12-17|Southern Charm", "WWHL|2026-12-15")]
        self.assertEqual(len(edits), 2)
        for e in edits:
            self.assertNotIn("None", e)

    def test_rows_with_a_gap_are_not_stamped_as_checked(self):
        import tempfile
        self.blank("2026-12-10", "Southern Charm", "runtime")
        self.blank("2026-12-07", reconcile.WWHL, "episode")
        path = os.path.join(tempfile.mkdtemp(), "checked.json")
        reconcile.stamp(self.grid, self.data, "2026-12-05", path)
        with open(path) as f:
            facts = json.load(f)["facts"]
        self.assertNotIn("EP|2026-12-10|Southern Charm", facts)
        self.assertNotIn("WWHL|2026-12-07", facts)
        self.assertIn("EP|2026-12-07|Below Deck", facts)


class Stamp(unittest.TestCase):
    """reconcile.py --stamp: only rows that match the grid get a check date, dated by the grid's read day."""

    def test_stamp_dec5(self):
        import tempfile
        with open(os.path.join(FX, "bravo-grid.json")) as f:
            grid = json.load(f)
        data = reconcile.load_data(os.path.join(FX, "data.js"))
        path = os.path.join(tempfile.mkdtemp(), "checked.json")
        with open(path, "w") as f:
            json.dump({"facts": {"EP|2026-12-01|RHONY": ["bravo_schedule", "2026-11-30"],
                                 "REUNION|RHONY": ["bravo_daily_dish", "2026-12-04"]}, "decisions": {}}, f)
        stamped, pruned = reconcile.stamp(grid, data, "2026-12-05", path)
        with open(path) as f:
            facts = json.load(f)["facts"]
        self.assertEqual(facts["EP|2026-12-10|Southern Charm"], ["bravo_schedule", "2026-12-05"])  # read 1:05 PM ET Dec 5
        self.assertNotIn("EP|2026-12-15|RHONY", facts)          # runtime mismatch: not stamped
        self.assertNotIn("WWHL|2026-12-14", facts)              # missing on the site: nothing to stamp
        self.assertIn("WWHL|2026-12-07", facts)
        self.assertNotIn("EP|2026-12-01|RHONY", facts)          # past key pruned
        self.assertEqual(facts["REUNION|RHONY"], ["bravo_daily_dish", "2026-12-04"])  # untouched
        self.assertEqual(pruned, 1)
        self.assertGreater(stamped, 5)



class EasternTime(unittest.TestCase):
    """Without the time-zone database reconcile.py stops: the old UTC-5 guess gave the wrong date for an hour every summer
    night (audit DATA-17), which would stamp checked.json with the wrong day and judge "read today" wrongly."""

    def run_without(self, setup, call):
        import subprocess
        code = "import sys\n" + setup + "\nsys.path.insert(0, sys.argv[1])\nimport reconcile\n" + call
        return subprocess.run([sys.executable, "-c", code, os.path.dirname(HERE)], capture_output=True, text=True, timeout=60)

    def test_no_zoneinfo_module_stops_loudly(self):
        for call in ("reconcile.today_et()", "reconcile.read_date_et('2026-07-01T04:30:00Z')"):
            r = self.run_without("sys.modules['zoneinfo'] = None", call)
            self.assertNotEqual(r.returncode, 0, call)
            self.assertIn("RuntimeError: reconcile.py needs the time-zone database for Eastern time", r.stderr)

    def test_no_time_zone_data_stops_loudly(self):
        setup = ("import zoneinfo\n"
                 "def missing(key): raise zoneinfo.ZoneInfoNotFoundError(f'No time zone found with key {key}')\n"
                 "zoneinfo.ZoneInfo = missing")
        r = self.run_without(setup, "reconcile.read_date_et('2026-07-01T04:30:00Z')")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ZoneInfoNotFoundError", r.stderr)

    def test_summer_and_winter_dates_are_eastern(self):
        self.assertEqual(reconcile.read_date_et("2026-07-01T04:30:00Z"), "2026-07-01")   # 00:30 EDT: UTC-5 said Jun 30
        self.assertEqual(reconcile.read_date_et("2026-12-24T04:30:00Z"), "2026-12-23")   # 23:30 EST
        self.assertEqual(reconcile.read_date_et("2026-12-24T05:00:00Z"), "2026-12-24")


if __name__ == "__main__":
    unittest.main()
