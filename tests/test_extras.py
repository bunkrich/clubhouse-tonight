"""Clubhouse Extras data layer: schemas, cross-file rules, page generation (stdlib only).

Run: python3 -m unittest tests.test_extras
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
sys.path.insert(0, os.path.join(ROOT, "extras"))

import bundle  # noqa: E402
import common  # noqa: E402
import plan  # noqa: E402
import refresh  # noqa: E402
import validate  # noqa: E402

NODE = shutil.which("node")


class BrokenData(unittest.TestCase):
    """Each test breaks one thing in a copy of data/extras/ and expects the validator to catch it."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.d = os.path.join(self.tmp, "extras")
        shutil.copytree(common.DATA, self.d)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, rel, fn):
        p = os.path.join(self.d, rel)
        obj = json.load(open(p, encoding="utf-8"))
        fn(obj)
        open(p, "w", encoding="utf-8").write(json.dumps(obj, ensure_ascii=False, indent=1))

    def errors(self):
        errs, _, _ = validate.validate(self.d)
        return "\n".join(errs)

    def test_real_data_is_clean(self):
        self.assertEqual(self.errors(), "")

    def test_bad_confidence_word(self):
        self.edit("editorial/holiday.json", lambda o: o["episodes"][0].update(confidence="ok"))
        self.assertIn("is not one of", self.errors())

    def test_unknown_source(self):
        self.edit("editorial/holiday.json", lambda o: o["episodes"][3]["sources"].append("made-up-source"))
        self.assertIn("unknown source 'made-up-source'", self.errors())

    def test_missing_required_field(self):
        self.edit("editorial/trips.json", lambda o: o["trips"][0].pop("hook"))
        self.assertIn("missing 'hook'", self.errors())

    def test_unknown_field(self):
        self.edit("seasons.json", lambda o: o["seasons"][0].update(colour="red"))
        self.assertIn("unknown field 'colour'", self.errors())

    def test_rank_gap(self):
        self.edit("editorial/holiday.json", lambda o: o["episodes"][-1].update(playlistRank=99))
        self.assertIn("playlistRank must run", self.errors())

    def test_dangling_episode(self):
        self.edit("editorial/holiday.json", lambda o: o["episodes"][0].update(episodeId="rhonj-s07e40"))
        self.assertIn("not in episodes/*.json", self.errors())

    def test_trip_episode_outside_season(self):
        self.edit("editorial/trips.json", lambda o: o["trips"][0].update(episodeIds=["rhobh-s02e99"]))
        self.assertIn("outside its season", self.errors())

    def test_no_home_pins(self):
        self.edit("editorial/trips.json", lambda o: o["trips"][0]["stops"][0].update(type="home"))
        self.assertIn("is not allowed", self.errors())

    def test_no_venue_at_a_residence(self):
        self.edit("editorial/trips.json", lambda o: o["trips"][0]["stops"][0].update(name="Kyle's house", precision="venue"))
        self.assertIn("looks like a private home", self.errors())

    def test_conflict_needs_both_sources(self):
        def f(o):
            fact = next(x for c in o["episodes"] for x in c["facts"] if x["confidence"] == "conflict")
            fact["sources"] = fact["sources"][:1]
        self.edit("editorial/cards/rhobh-s01.json", f)
        self.assertIn("a conflict needs both sources", self.errors())

    def test_shown_iconic_needs_episode(self):
        idea = {"episodeId": None, "franchise": "rhony", "label": "A test idea", "why": "Test.", "kind": "moment",
                "confidence": "confirmed", "sources": [], "checked": "2026-12-09"}
        self.edit("editorial/iconic.json", lambda o: o["iconic"].append(idea))
        self.assertIn("needs its episode and a source", self.errors())

    def test_faq_count_must_match(self):
        self.edit("editorial/holiday.json", lambda o: o["faq"][-1].update(a="Holiday episodes turn up in 9 franchises."))
        self.assertIn("FAQ says 9 franchises", self.errors())

    def test_not_json(self):
        open(os.path.join(self.d, "seasons.json"), "w").write("{oops")
        self.assertIn("not valid JSON", self.errors())

    def test_cli_exit_code(self):
        self.edit("editorial/holiday.json", lambda o: o["episodes"][0].update(confidence="ok"))
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "extras", "validate.py"), "--data", self.d, "--quiet"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)


class TripsAgree(unittest.TestCase):
    """Brent, Dec 31, 2026: Trip Atlas and the rewatch guides said different things about the same trips."""

    def test_the_line_is_read_as_trips(self):
        line = "Mexico (E3 to E5), St. Tropez, France (E7, E9 to E10), and Miami and Key West (E12 and E14). Also Eddie in Bora Bora (E18)."
        cast = [("Mexico", [3, 4, 5]), ("St. Tropez, France", [7, 9, 10]), ("Miami and Key West", [12, 14])]
        self.assertEqual(common.trip_items(line), cast)
        self.assertEqual(common.trip_items(line, also=True), cast + [("Eddie in Bora Bora", [18])])
        self.assertEqual(common.trip_items(None), [])

    def errors(self, line, eps):
        docs = {"editorial/trips.json": {"trips": [{"id": "t1", "franchise": "rhod", "season": 4, "episodeIds": [f"rhod-s04e{n:02}" for n in eps]}]},
                "editorial/rewatch-rhod.json": {"franchise": "rhod", "seasons": [{"season": 4, "trips": line}]}}
        errs = []
        validate.trips_agree(docs, errs)
        return errs

    def test_a_trip_only_one_of_them_has_or_with_other_episodes_stops_the_build(self):
        self.assertEqual(self.errors("Careyes, Mexico (E3 to E5).", [3, 4, 5]), [])
        self.assertEqual(self.errors("Careyes, Mexico (E3 to E5). Also Kary in Aspen (E8).", [3, 4, 5]), [], "one woman's own trip needs no pin")
        self.assertEqual(len(self.errors("Careyes, Mexico (E3 to E5).", [3, 4])), 2, "both sides are named")
        self.assertEqual(len(self.errors("Careyes, Mexico (E3 to E5), Thailand (E13 to E15).", [3, 4, 5])), 1, "a cast trip with no pin")


class PremiereDates(unittest.TestCase):
    def test_a_sneak_peek_is_not_the_premiere(self):
        """Dallas Season 5: TVmaze has Bravo's Dec 31, 2020 sneak peek; the premiere was Jan 5, 2021, as the rewatch guide says."""
        s = next(x for x in bundle.load_all()["seasons"] if (x["franchise"], x["season"]) == ("rhod", 5))
        self.assertEqual((s["premiere"], s["year"]), ("2021-01-05", 2021))
        with open(os.path.join(ROOT, "extras", "watch", "rhod", "index.html"), encoding="utf-8") as f:
            self.assertRegex(f.read(), r'(?s)id="season-5".*?<td>2021</td>')


class Pages(unittest.TestCase):
    def test_built_pages_up_to_date(self):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "extras", "make.py"), "--check"], capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_peacock_rule(self):
        p = {"url": "https://www.peacocktv.com/x", "exact": True, "checked": "2026-12-07"}
        self.assertTrue(bundle.peacock_ok(p, datetime.date(2027, 1, 6)))   # 30 days
        self.assertFalse(bundle.peacock_ok(p, datetime.date(2027, 1, 7)))  # 31 days: hide until rechecked
        self.assertFalse(bundle.peacock_ok(dict(p, exact=False), datetime.date(2026, 12, 8)))
        self.assertFalse(bundle.peacock_ok(None, datetime.date(2026, 12, 8)))

    def test_christmas_counts_follow_data(self):
        data = bundle.load_all()
        x = bundle.christmas(data, datetime.date(2026, 12, 16))   # every pick's Peacock link was checked Dec 7 or Dec 15
        self.assertEqual(x["count"], 30)
        self.assertEqual(len(x["picks"]), 8)
        self.assertEqual(x["franchises"], 8)
        self.assertEqual([r["playlistRank"] for r in x["picks"]], list(range(1, 9)))
        self.assertTrue(all(r["watch"] for r in x["picks"]))
        self.assertFalse(any(r["watch"] for r in bundle.christmas(data, datetime.date(2027, 2, 1))["picks"]))

    def test_hub_stats_follow_data(self):
        data = bundle.load_all()
        h = bundle.hub(data)
        eps = sum(s["episodeCount"] for s in data["seasons"])   # the refresh moves these counts week to week
        hours = round(sum(s["episodeCount"] * s["streamMinEst"] for s in data["seasons"]) / 60)
        self.assertEqual((h["episodes"], h["hours"], h["franchises"]), (eps, hours, 13))
        self.assertGreaterEqual(eps, 2222)                       # never shrinks below the Phase 1 library
        self.assertEqual((h["trips"], h["trips_confirmed"], h["countries"]), (291, 291, 39))
        self.assertGreaterEqual(len(h["iconic"]), 9)
        page = open(os.path.join(ROOT, "extras", "index.html"), encoding="utf-8").read()
        self.assertIn(f'<div class="k">Episodes counted</div><div class="v">{eps:,}</div>', page)   # v2's tile (Phase 4A); v1's counted up from data-to
        self.assertIn("30 episodes · 8 to start with", page)

    def test_unconfirmed_iconic_ideas_stay_hidden(self):
        data = bundle.load_all()
        data["iconic"] = data["iconic"] + [
            {"episodeId": None, "franchise": "rhony", "label": "An unpinned idea", "why": "Test.", "kind": "moment",
             "confidence": "unconfirmed", "sources": [], "checked": "2026-12-09"},
            {"episodeId": "rhony-s03e11", "why": "Test.", "kind": "moment", "confidence": "unconfirmed",
             "sources": ["tvmaze"], "checked": "2026-12-09"}]
        shown = bundle.iconic_shown(data)
        self.assertNotIn("rhony-s03e11", [x["episodeId"] for x in shown])
        self.assertTrue(all(x["episodeId"] for x in shown))
        self.assertEqual(len(shown), len([x for x in data["iconic"] if x["confidence"] in common.PUBLIC]))

    def test_migration_maps_everything(self):
        for rev in ("65feae5", "8a386fc"):
            if subprocess.run(["git", "cat-file", "-e", rev], cwd=ROOT, capture_output=True).returncode:
                self.skipTest(f"shallow clone: the migration reads the prototype from commit {rev}")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "extras", "migrate.py"), "--dry-run"],
                           capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("unmapped values: 0", r.stdout)


class FinishDateMath(unittest.TestCase):
    """SPEC section 4: 2,222 episodes; Recommended vs Season 1; 1 a night; 7 nights a week.

    The math runs on a frozen copy of the watch bundle (tests/fixtures/extras-watch-2222.json, the
    2,222-episode library of 2026-12-08), so the weekly data refresh can change real counts without
    breaking these exact-number checks. LiveWatchData below checks the live bundle the same way."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ROOT, "tests", "fixtures", "extras-watch-2222.json"), encoding="utf-8") as f:
            cls.D = json.load(f)

    def p(self, **o):
        return plan.plan(self.D, o)

    def test_every_episode_one_a_night_every_night(self):
        x = self.p(f="all", rec=False, pace=1, nights=7)
        self.assertEqual(x["episodes"], 2222)
        self.assertEqual(x["nights"], 2222)
        self.assertEqual(x["finishDay"], 2221)  # night 1 is today, so the last night is 2,221 days out

    def test_one_night_a_week(self):
        x = self.p(f="all", rec=False, pace=1, nights=1)
        self.assertEqual(x["finishDay"], 2221 * 7)

    def test_recommended_vs_season_one(self):
        rec, s1 = self.p(f="all", rec=True), self.p(f="all", rec=False)
        self.assertEqual(rec["episodes"], 1923)
        self.assertEqual(s1["episodes"], 2222)
        self.assertEqual(rec["nights"], 962)                 # ceil(1923 / 2)
        self.assertEqual(rec["finishDay"], 961 * 7 // 5)     # 1,345 days at 5 nights a week
        self.assertLess(rec["finishDay"], s1["finishDay"])

    def test_single_franchise_and_paces(self):
        bh = self.p(f="rhobh", rec=False, pace=6, nights=7)
        self.assertEqual(bh["episodes"], sum(r[1] for fr in self.D if fr["k"] == "rhobh" for r in fr["s"]))
        self.assertEqual(bh["nights"], -(-bh["episodes"] // 6))
        ri = self.p(f="rhori", pace=1, nights=7)
        self.assertEqual(ri["finishDay"], ri["episodes"] - 1)  # one a night, every night: the last night is episodes - 1 days out

    def test_night_spacing(self):
        self.assertEqual([plan.day_offset(k, 5) for k in range(1, 8)], [0, 1, 2, 4, 5, 7, 8])
        self.assertEqual([plan.day_offset(k, 7) for k in range(1, 4)], [0, 1, 2])
        self.assertEqual([plan.day_offset(k, 1) for k in range(1, 4)], [0, 7, 14])

    def test_itinerary_is_continuous(self):
        x = self.p(f="all", rec=True, pace=3, nights=4)
        for a, b in zip(x["rows"], x["rows"][1:]):
            self.assertIn(b["firstNight"], (a["lastNight"], a["lastNight"] + 1))
        self.assertEqual(x["rows"][-1]["lastNight"], x["nights"])
        self.assertEqual(sum(r["episodes"] for r in x["rows"]), x["episodes"])

    def test_tv_slot_time(self):
        self.assertEqual(self.p(f="all", rec=False, st=False)["minutes"], 2222 * 60)

    @unittest.skipUnless(NODE, "node not installed")
    def test_browser_math_matches(self):
        """src/render/plan.js (what visitors run, inside /assets/watch.js; v1's extras/ui/plan.js, moved in Phase 4B) gives the same plans as plan.py."""
        cases = [dict(f=f, rec=r, pace=p, nights=n, st=st) for f in ("all", "rhony", "rhodc") for r in (True, False)
                 for p in (1, 2, 6) for n in (1, 5, 7) for st in (True, False)]
        js = ("const P=require(process.argv[1]);const [D,C]=JSON.parse(require('fs').readFileSync(0,'utf8'));"
              "process.stdout.write(JSON.stringify(C.map(o=>P.plan(D,o))))")
        out = subprocess.run([NODE, "-e", js, os.path.join(ROOT, "src", "render", "plan.js")], input=json.dumps([self.D, cases]),
                             capture_output=True, text=True, check=True).stdout
        for o, got in zip(cases, json.loads(out)):
            want = plan.plan(self.D, o)
            for k in ("episodes", "minutes", "nights", "finishDay", "rows", "keys"):
                self.assertEqual(got[k], want[k], f"{k} differs for {o}")


class LiveWatchData(unittest.TestCase):
    """The live bundle (whatever the refresh last wrote) plans every episode in seasons.json."""

    def test_live_totals_match_seasons(self):
        data = bundle.load_all()
        total = sum(s["episodeCount"] for s in data["seasons"])
        x = plan.plan(bundle.watch(data), {"f": "all", "rec": False, "pace": 1, "nights": 7})
        self.assertEqual(x["episodes"], total)
        self.assertEqual(x["finishDay"], total - 1)


class WatchPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bundle.load_all()
        cls.read = staticmethod(lambda rel: open(os.path.join(ROOT, rel), encoding="utf-8").read())

    def test_thirteen_franchise_pages_with_unique_titles(self):
        titles, descs = set(), set()
        for f in self.data["franchises"]:
            page = self.read(f"extras/watch/{f['key']}/index.html")
            titles.add(re.search(r"<title>(.*?)</title>", page).group(1))
            descs.add(re.search(r'<meta name="description" content="(.*?)">', page).group(1))
            self.assertIn(f'<link rel="canonical" href="https://clubhousetonight.com/extras/watch/{f["key"]}/">', page)
        self.assertEqual(len(titles), 13)
        self.assertEqual(len(descs), 13)
        self.assertTrue(all(len(html_unescape(t)) <= 62 for t in titles), titles)

    def test_season_tables_match_seasons_json(self):
        for f in self.data["franchises"]:
            page = self.read(f"extras/watch/{f['key']}/index.html")
            got = [(int(a), int(b)) for a, b in re.findall(r'<tr id="season-(\d+)">.*?<td class="n">(\d+)</td>', page)]
            want = [(s["season"], s["episodeCount"]) for s in self.data["seasons"] if s["franchise"] == f["key"]]
            self.assertEqual(got, want, f["key"])

    def test_next_premiere_is_the_schedules(self):
        prem = bundle.schedule_premieres(datetime.date(2026, 12, 9))
        self.assertEqual(prem["rhonj"]["date"], "2027-01-19")
        x = bundle.franchise(self.data, "rhonj", prem)
        self.assertEqual(x["next"]["date"], "2027-01-19")
        self.assertIsNone(bundle.franchise(self.data, "rhoc", prem)["next"])
        self.assertIn("Not announced", self.read("extras/watch/rhoc/index.html"))

    def test_iconic_page_shows_only_confirmed(self):
        page = self.read("extras/iconic/index.html")
        shown = [x for x in self.data["iconic"] if x["confidence"] in common.PUBLIC]
        self.assertEqual(page.count('<li class="mini card"'), len(shown))   # v2's card (Phase 4A); v1's was li.ic.glass
        for x in self.data["iconic"]:
            if x["confidence"] not in common.PUBLIC:
                self.assertNotIn(x.get("label", "§"), page)
        self.assertIn('href="/extras/rewatch/rhobh/season-1/#e-s01e09">Rewatch guide', page)
        self.assertIn('href="/extras/watch/rhobh/#season-1">Season 1 in the watch guide', page)

    def test_watch_page_is_prerendered(self):
        page = self.read("extras/watch/index.html")
        data = bundle.load_all()
        x = plan.plan(bundle.watch(data), dict(plan.DEFAULT))
        self.assertIn(f"<strong>{x['episodes']:,}</strong>", page)    # default plan: Recommended, every franchise
        self.assertIn(f'data-d="{x["finishDay"]}"', page)            # its finish day, turned into a date by watch.js
        self.assertEqual(page.count('<i class="b'), len(data["seasons"]))  # one timeline bar per season
        self.assertIn('class="b st"', page)
        self.assertIn('class="ts"', page)                       # a star for a season with an iconic episode
        self.assertEqual(json.loads(self.read("extras/data/watch.json")), bundle.watch(self.data))

    def test_sitemap_lists_every_extras_page(self):
        src = self.read("build.py")
        sm = self.read("sitemap.xml")
        for u in ["/extras/iconic/"] + [f"/extras/watch/{f['key']}/" for f in self.data["franchises"]]:
            self.assertIn(f"<loc>https://clubhousetonight.com{u}</loc>", sm)
        self.assertIn("data/extras/franchises.json", src)

    def test_pages_stay_lean(self):
        import gzip
        for rel in ["extras/watch/index.html", "extras/iconic/index.html", "extras/index.html"] + [f"extras/watch/{f['key']}/index.html" for f in self.data["franchises"]]:
            size = len(gzip.compress(open(os.path.join(ROOT, rel), "rb").read(), 9))
            self.assertLessEqual(size, 12000, f"{rel} is {size} bytes gzipped (budget 12,000)")


def html_unescape(s):
    import html
    return html.unescape(s)


class FakeTVmaze:
    """Stands in for TVmaze: only RHOBH (745) answers; every other show is unreachable."""

    def __init__(self, today="2026-12-09"):
        s1 = [{"season": 1, "number": n, "name": f"Episode {n}" if n != 9 else "The Dinner Party From Hell", "airdate": f"2010-{10 + (n > 11) * 0:02d}-14" if n == 1 else "2010-12-01",
               "runtime": 60, "url": f"https://www.tvmaze.com/episodes/{65690 + n}/x", "type": "regular"} for n in range(1, 18)]
        s2 = [{"season": 2, "number": n, "name": "Reunion Part 1" if n == 24 else f"S2 E{n}", "airdate": "2011-09-05", "runtime": 60,
               "url": f"https://www.tvmaze.com/episodes/{70000 + n}/x"} for n in range(1, 25)]
        future = [{"season": 17, "number": 1, "name": "TBA", "airdate": "2027-03-01", "runtime": 60, "url": None}]
        special = [{"season": 1, "number": None, "name": "Secrets Revealed", "airdate": "2011-01-27"}]
        self.data = {
            "/shows/745/seasons": [{"number": 1, "premiereDate": "2010-10-14", "endDate": "2011-01-20", "episodeOrder": 17},
                                   {"number": 2, "premiereDate": "2011-09-05", "endDate": "2012-02-20", "episodeOrder": 24},
                                   {"number": 17, "premiereDate": "2027-03-01", "endDate": None, "episodeOrder": None}],
            "/shows/745/episodes": s1 + s2 + future + special,
        }

    def get(self, path):
        import urllib.error
        if path in self.data:
            return json.loads(json.dumps(self.data[path]))
        raise urllib.error.HTTPError(path, 404, "not found", None, None)


class Refresh(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.d = os.path.join(self.tmp, "extras")
        shutil.copytree(common.DATA, self.d)
        self.today = datetime.date(2026, 12, 9)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def snapshot(self, sub):
        out = {}
        for root, _, files in os.walk(os.path.join(self.d, sub)):
            for n in files:
                out[os.path.join(root, n)] = open(os.path.join(root, n), encoding="utf-8").read()
        return out

    def test_rewrites_only_script_owned_files(self):
        before = self.snapshot("editorial"), open(os.path.join(self.d, "sources.json")).read()
        s = refresh.run(self.d, FakeTVmaze(), self.today, premieres={})
        self.assertEqual((self.snapshot("editorial"), open(os.path.join(self.d, "sources.json")).read()), before)
        self.assertEqual(s["outcome"], "partial")          # 12 franchises unreachable
        self.assertEqual(s["franchises_checked"], 1)
        self.assertTrue(s["changed"])

    def test_counts_and_never_shrinks(self):
        old = {(x["franchise"], x["season"]): x for x in json.load(open(os.path.join(self.d, "seasons.json")))["seasons"]}
        s = refresh.run(self.d, FakeTVmaze(), self.today, premieres={})
        new = {(x["franchise"], x["season"]): x for x in json.load(open(os.path.join(self.d, "seasons.json")))["seasons"]}
        self.assertEqual(new[("rhobh", 1)]["episodeCount"], 17)
        self.assertEqual(new[("rhobh", 2)]["episodeCount"], 24)
        self.assertNotIn(("rhobh", 17), new)                # future season: not counted, not a failure
        self.assertEqual(set(old), set(new))                # every old season is still there
        order = [(x["franchise"], x["season"]) for x in json.load(open(os.path.join(self.d, "seasons.json")))["seasons"]]
        self.assertEqual(order, list(old))                  # same order as before, so the PR diff stays small
        self.assertEqual(new[("rhobh", 3)], old[("rhobh", 3)])
        self.assertEqual(new[("rhony", 16)], old[("rhony", 16)])  # unreachable franchise kept as it was
        self.assertGreater(s["conflicts_found"], 0)         # RHOBH S3..S15 missing on the fake TVmaze
        eps = {e["id"]: e for e in json.load(open(os.path.join(self.d, "episodes", "rhobh.json")))["episodes"]}
        self.assertEqual(eps["rhobh-s02e24"]["type"], "reunion")
        self.assertEqual(s["broken_refs"], 0)
        self.assertEqual(s["validation_errors"], 0)

    def test_never_raises_a_confidence(self):
        p = os.path.join(self.d, "franchises.json")
        doc = json.load(open(p))
        bh = next(f for f in doc["franchises"] if f["key"] == "rhobh")
        bh["nextPremiere"] = {"value": "2027-02-10", "sources": ["ct-schedule"], "checked": "2026-12-01", "confidence": "listed"}
        open(p, "w").write(json.dumps(doc))
        refresh.run(self.d, FakeTVmaze(), self.today, premieres={"rhobh": {"date": "2027-02-10", "season": 16, "when": "", "status": "ok"}})
        bh = next(f for f in json.load(open(p))["franchises"] if f["key"] == "rhobh")
        self.assertEqual(bh["nextPremiere"]["confidence"], "listed")   # schedule says ok, but a refresh never promotes
        self.assertEqual(bh["statusLabel"], "Season 16 premieres Feb 10, 2027")

    def test_nothing_written_when_tvmaze_is_down(self):
        class Down:
            def get(self, path):
                raise OSError("network unreachable")
        before = self.snapshot("")
        s = refresh.run(self.d, Down(), self.today, premieres={})
        self.assertEqual(s["outcome"], "failed")
        self.assertEqual(self.snapshot(""), before)

    def test_log_rows_and_missed_weeks(self):
        log = os.path.join(self.tmp, "extras-log.csv")
        refresh.append_log(log, {"outcome": "ok", "franchises_checked": 13, "needs_brent": []}, run_at="2026-12-01T10:17-05:00")
        refresh.append_log(log, {"outcome": "partial", "franchises_checked": 12, "needs_brent": ["RHOM: TVmaze read failed"]},
                           pr="https://github.com/x/y/pull/9", run_at="2026-12-22T10:17-05:00")
        rows = bundle.log_rows(log)
        self.assertEqual([r["outcome"] for r in rows], ["ok", "missed", "missed", "partial"])
        self.assertEqual(rows[1]["run_at"], "2026-12-08T00:00")
        self.assertEqual(rows[-1]["pr"], "https://github.com/x/y/pull/9")
        self.assertEqual(bundle.data_checked(log), "2026-12-01")
        self.assertEqual(list(rows[0].keys()), bundle.LOG_COLUMNS)

    def test_log_file_has_the_spec_columns(self):
        with open(bundle.LOG, encoding="utf-8") as f:
            self.assertEqual(f.readline().strip().split(","), bundle.LOG_COLUMNS)


if __name__ == "__main__":
    unittest.main()
