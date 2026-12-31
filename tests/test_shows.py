"""The show pages, /wwhl and /holiday-schedule as v2 builds them (PLAN section 8, Phase 3A).

Three things are held here, all against one real v2 build of the Dec 8 fixture day at 3:00 PM ET (never today's data):

1. The rules. Each rule Phase 3A extended to these pages (N01, N05, N06, N07, N08, N13, N17, N22) is made to fail
   on purpose, once per thing it guards, and the message it gives is checked word for word or by pattern.
2. The builder. src/build/shows.js is handed small models: it escapes what it is given, hides every card but the
   first, and stops on a section it does not know.
3. The browser. A show page is opened in headless Chrome and tapped: the links to the other shows send
   show_page_nav {from, to} and a Peacock button sends peacock {show, area: "show_page"}, exactly what v1's show
   pages sent. Then the page is opened at four moments, and the next-up card, the answer line and the lists roll on
   by v1's rules. Umami is never loaded: a stand-in collects the calls, and every host name answers from this machine.

That v2's pages say what main's say is parity's job (tests/parity/run.py, proved in tests/test_parity.py).
The browser tests need headless Chrome; without one they are skipped (the CI workflow has one).
"""
import contextlib
import datetime as dt
import gzip
import html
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
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, os.path.join(ROOT, "tests", "parity"))

import run as parity  # noqa: E402
from parity import draw  # noqa: E402
import showpages  # noqa: E402
from src.checks import output  # noqa: E402
from src.data import loader  # noqa: E402

DAY = os.path.join(ROOT, "tests", "fixtures", "day-dec08")
NOW = "2026-12-08T15:00:00-05:00"
HAVE_CHROME = draw.browser() is not None
PROOF, TAPPED = [], []
S = {}


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def setUpModule():
    """One v2 build of the fixture day, from this working tree, with the clock frozen."""
    S["tmp"] = tempfile.mkdtemp(prefix="ct-shows-")
    site = os.path.join(S["tmp"], "site")
    parity.clone("HEAD", site)
    parity.overlay_working_tree(site)
    parity.apply_fixture(DAY, site)
    parity.commit_copy(site)
    b = parity.run_build(site, NOW, "v2")
    if not b["ok"]:
        raise RuntimeError("the fixture day did not build:\n" + b["out"][-1500:])
    S["site"] = site


def tearDownModule():
    shutil.rmtree(S.get("tmp", ""), ignore_errors=True)
    if len(PROOF) < 20:
        return   # only write the table from a full run
    os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
    cell = lambda x: str(x).replace("|", "¦")
    with open(os.path.join(ROOT, ".parity", "proof-show-pages.md"), "w", encoding="utf-8") as f:
        f.write("# Show pages, /wwhl and /holiday-schedule: each rule failing on purpose (Phase 3A)\n\n"
                "The Dec 8 fixture day at 3:00 PM ET. Made by tests/test_shows.py.\n\n| Rule | What was broken on purpose | What the check said |\n|---|---|---|\n"
                + "\n".join(f"| {r} | {cell(w)} | `{cell(s)}` |" for r, w, s in PROOF) + "\n")
        if TAPPED:
            f.write("\n## What a show page sent, in a browser (check N08)\n\n| What was tapped | What the page sent |\n|---|---|\n" + "\n".join(TAPPED) + "\n")


class Site(unittest.TestCase):
    @property
    def site(self):
        return S["site"]

    def page(self, name):
        return read(os.path.join(self.site, name))

    @contextlib.contextmanager
    def changed(self, name, change):
        """Change one built file, then put it back."""
        full = os.path.join(self.site, name)
        before = read(full)
        after = change(before)
        self.assertNotEqual(before, after, f"the change did not alter {name}")
        write(full, after)
        try:
            yield
        finally:
            write(full, before)

    def swap(self, old, new, count=1):
        def change(s):
            self.assertGreaterEqual(s.count(old), 1, f"the built page does not hold {old!r}")
            return s.replace(old, new, count)
        return change

    def says(self, rule, what, problems, want):
        hit = [m for m in problems if re.search(want, m)]
        self.assertTrue(hit, f"{rule} did not say it. It said: {problems}")
        self.assertTrue(all(m.startswith(rule + " ") for m in hit), hit)
        PROOF.append((rule, what, hit[0][:260]))


class Starting(Site):
    def test_the_fixture_day_builds_fourteen_show_pages_and_the_holiday_schedule(self):
        got = output.show_pages(self.site)
        self.assertEqual(sorted(k for _, k in got), ["holiday"] + ["show"] * 13 + ["wwhl"])
        self.assertEqual(output.migrated(self.site)[:3], ["index.html", "wwhl.html", "holiday-schedule.html"])
        for f, _ in got:
            self.assertTrue(os.path.isfile(os.path.join(self.site, f)), f)

    def test_every_rule_passes_to_begin_with(self):
        for rule in (output.json_ld, output.share_tags, output.analytics, output.events, output.sw_handover, output.js_off, output.nosnippet):
            self.assertEqual(rule(self.site), [], rule.__name__)
        self.assertEqual([m[-1] for m in output.sizes(self.site) if not m[1].startswith("extras/")], [])

    def test_each_page_is_one_h1_and_its_headings_never_skip_a_level(self):
        for f, _ in output.show_pages(self.site):
            levels = [int(n) for n in re.findall(r"<h([1-6])\b", self.page(f))]
            self.assertEqual(levels.count(1), 1, f)
            for a, b in zip(levels, levels[1:]):
                self.assertLessEqual(b, a + 1, f"{f}: an h{b} follows an h{a}")

    def test_each_page_is_well_under_its_budget_and_loads_only_the_shared_files(self):
        for f, kind in output.show_pages(self.site):
            raw = self.page(f)
            self.assertLess(len(gzip.compress(raw.encode(), 9)), 8000, f)
            loads = sorted(set(re.findall(r'(?:src|href)="(/assets/[^"?]+)\?v=[0-9a-f]{12}"', raw)))
            self.assertEqual(loads, ["/assets/showpage.css", "/assets/site.css", "/assets/site.js"] if kind == "holiday" else ["/assets/show.js", "/assets/showpage.css", "/assets/site.css", "/assets/site.js"], f)   # showpage.css: Afterglow step 6; the holiday page's open top, D-40
            self.assertNotIn("<style", raw, f"{f}: its look comes from the shared stylesheet")
            self.assertEqual(re.findall(r"<script(?![^>]*(?:src=|ld\+json|speculationrules))[^>]*>", raw), [], f"{f}: no inline script")

    def test_the_heads_give_the_share_image_and_the_home_screen_name_as_the_homepage_does(self):
        """SEO-12, AN-13, AN-09: the share image's size and alt, large image previews, and "Clubhouse" as the Home Screen
        name (a show page used to offer its whole <title>). The same tags, word for word, as the homepage's head."""
        home = self.page("index.html")
        alt = re.search(r'<meta property="og:image:alt" content="[^"]+">', home).group(0)
        for tag in ('<meta property="og:image:width" content="1200">', '<meta property="og:image:height" content="630">', alt,
                    '<meta name="robots" content="max-image-preview:large">', '<meta name="apple-mobile-web-app-title" content="Clubhouse">'):
            self.assertIn(tag, home)
            for f, _ in output.show_pages(self.site):
                head = self.page(f).split("</head>")[0]
                self.assertEqual(head.count(tag), 1, f"{f}: {tag}")
                self.assertNotIn("noindex", head, f)

    def test_llms_txt_names_the_usual_nights_the_holiday_page_and_extras(self):
        """SEO-14: llms.txt listed the show pages with no usual night, and left out /holiday-schedule and every Extras page.
        Everything it adds is already on the site: the weekly lineup, and pages the sitemap lists."""
        txt = self.page("llms.txt")
        self.assertIn("- [The Real Housewives of New York City](https://clubhousetonight.com/rhony): usually Tuesdays at 8:00 PM ET on Bravo; air times, Peacock drops and episode details", txt)
        self.assertIn("- [Watch What Happens Live with Andy Cohen](https://clubhousetonight.com/wwhl): air times, Peacock drops and episode details", txt, "no usual night where the lineup has none")
        self.assertIn("](https://clubhousetonight.com/holiday-schedule): Christmas and New Year's on Bravo, Dec 20 to Jan 3", txt)
        self.assertIn("\n## Clubhouse Extras\n", txt)
        pages = set(re.findall(r"<loc>https://clubhousetonight\.com(/[^<]*)</loc>", self.page("sitemap.xml")))
        linked = {p for p in re.findall(r"\]\(https://clubhousetonight\.com(/[^)]*)\)", txt) if not re.search(r"\.[a-z]+$", p)}
        self.assertEqual(linked - pages, set(), "every page llms.txt links to is a page in the sitemap")
        self.assertEqual({p for p in pages if p.startswith("/extras/")} - linked, set(), "and every Extras page is there")

    def test_tonight_txt_says_a_premiere_s_time_once(self):
        """Audit P2-06: "9:00 PM ET  Wife Swap ... S2 · 9:00 PM · two-episode premiere" said the time twice, the second
        time without ET. The line's own date and time come first, so the "when" words drop a leading time."""
        txt = self.page("tonight.txt")
        lines = txt.split("UPCOMING PREMIERES\n", 1)[1].split("\n\n", 1)[0].splitlines()
        self.assertTrue(lines, "the fixture day has upcoming premieres")
        for line in lines:
            m = re.match(r"^  .*?, (\d{1,2}:\d{2} [AP]M) ET  ", line)
            if m:
                self.assertNotIn(" · " + m.group(1), line, line)
        self.assertTrue(any("two-episode premiere" in x for x in lines), "the rest of the words stay")

    def test_the_holiday_page_s_usual_times_say_et_and_the_developers_chips_do_not_move_its_date(self):
        """Times are written "8:00 PM ET" (CLAUDE.md); the holiday page's waiting nights said "Usual: RHONY 8:00 PM". And the
        weekly chips on /developers reshuffle like a show page's (SEO-04), so they are skipped for the sitemap date and IndexNow."""
        usual = re.findall(r"Usual: (.*?)</p>", self.page("holiday-schedule.html"))
        for line in usual:
            for t12 in re.findall(r"\d{1,2}:\d{2} [AP]M(?: ET)?", line):
                self.assertTrue(t12.endswith(" ET"), line)
        self.assertIn('<div class="chips" data-indexnow="skip">', self.page("developers.html"))

    def test_the_developers_quick_start_runs_against_the_feed(self):
        """Audit P2-04: the Quick start looked up the fixed date "2026-11-30" and threw once the feed moved on. It now
        works out tonight's TV night in New York (6 AM rollover) and finds it in schedule.json."""
        page = self.page("developers.html")
        code = html.unescape(re.search(r'id="example">.*?<pre[^>]*><code>(.*?)</code></pre>', page, re.S).group(1))
        feed = self.page("schedule.json")
        for clock in ("15:00", "23:30"):   # the fixture day, Tue Dec 8: afternoon, and late in the same TV night
            ms = int(subprocess.run(["node", "-e", "process.stdout.write(String(Date.parse(process.argv[1])))", "2026-12-08T%s:00-05:00" % clock],
                                    capture_output=True, text=True).stdout)
            run = ("Date.now = () => %d; globalThis.fetch = async () => ({ json: async () => (%s) });\n(async () => {\n%s\n})()"
                   ".catch(e => { console.error(String(e)); process.exit(1); });") % (ms, feed, code)
            r = subprocess.run(["node", "-"], input=run, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr[-400:])
            self.assertIn("RHONY", r.stdout, clock)

    def test_a_show_page_links_to_its_franchise_s_watch_guide(self):
        """SEO-08: /rhony and /extras/watch/rhony/ are about one series but did not link to each other. A show's page whose
        address is a franchise in data/extras/franchises.json links to that franchise's guide, once, as a plain note link
        in the top notes; WWHL and the shows with no guide link to none."""
        with open(os.path.join(self.site, "data", "extras", "franchises.json"), encoding="utf-8") as f:
            abbr = {x["key"]: x["abbr"] for x in json.load(f)["franchises"]}
        linked = []
        for f, kind in output.show_pages(self.site):
            raw, sl = self.page(f), f[:-len(".html")]
            guides = re.findall(r'href="(/extras/watch/[^"]*)"', raw.split('<div class="wrap cols">')[0].split('<main id="main">')[1])
            if kind == "show" and sl in abbr:
                linked.append(sl)
                self.assertEqual(guides, [f"/extras/watch/{sl}/"], f)
                self.assertIn(f'<p class="note">New to {abbr[sl]}? <a href="/extras/watch/{sl}/" data-fact="guide" data-track="nav">Where to start</a></p>', raw)
                self.assertTrue(os.path.isfile(os.path.join(self.site, "extras", "watch", sl, "index.html")), f"{f}: the guide it links to is built")
            else:
                self.assertEqual(guides, [], f)
        self.assertEqual(sorted(linked), ["rhoa", "rhobh", "rhonj", "rhony", "rhop", "rhori", "rhoslc"])

    def test_the_calendar_link_and_the_feeds_are_untouched(self):
        """Phase 3A changes pages only. main's feeds for this day are byte for byte what parity compares; here, the plain facts."""
        feed = json.loads(self.page("schedule.json"))
        self.assertEqual(sorted(feed), sorted(output.TOP_KEYS))
        self.assertEqual(output.calendar_ids(self.site), [], "N10: every calendar event ID is still made the way main makes it")
        self.assertIn('href="webcal://clubhousetonight.com/calendar.ics"', self.page("index.html"))


class N01Size(Site):
    def test_a_show_page_over_12000_bytes(self):
        r = random.Random(1)
        pad = "<!-- TEST FIXTURE " + "".join(r.choice("0123456789abcdef") for _ in range(20000)) + " -->"
        with self.changed("rhony.html", self.swap("</main>", pad + "</main>")):
            self.says("N01", "/rhony padded past the page budget", [m[-1] for m in output.sizes(self.site)], r"^N01 rhony\.html: [\d,]+ bytes compressed, over the 12,000 page budget$")


class N02Titles(Site):
    def test_every_show_in_the_data_gets_a_title_that_fits(self):
        """A long-named show coming back (Below Deck Down Under was 63 characters) used to stop the whole build."""
        self.assertEqual(showpages.TITLE_MAX, output.TITLE_MAX, "the builder and the check must use one limit")
        for show in loader.data(ROOT)["SHOWS"]:
            self.assertLessEqual(len(showpages.page_title(show)), output.TITLE_MAX, show)

    def test_a_title_that_already_fits_keeps_its_words(self):
        self.assertEqual(showpages.page_title("RHONY"), "Is RHONY On Tonight? Next New Episode, Time & Peacock")
        self.assertEqual(showpages.page_title("Southern Charm"), "What Night & Time Is Southern Charm On? Next Episode & Peacock")
        self.assertEqual(showpages.page_title("Small Town Trouble: Texas"), "Small Town Trouble: Texas – Next Episode, Night & Time")
        self.assertEqual(showpages.page_title("Below Deck Down Under"), "Below Deck Down Under – Next Episode, Night & Time")

    def test_a_name_too_long_for_every_ending_still_stops_the_build(self):
        self.assertGreater(len(showpages.page_title("X" * 60)), output.TITLE_MAX)


class N05JsonLd(Site):
    def test_the_tvseries_block_names_another_show(self):
        with self.changed("rhony.html", self.swap('"name": "The Real Housewives of New York City"', '"name": "TEST FIXTURE"')):
            self.says("N05", "/rhony's TVSeries JSON-LD was given another show's name", output.json_ld(self.site),
                      r"^N05 rhony\.html: the TVSeries JSON-LD names the show 'TEST FIXTURE', the page's heading says 'The Real Housewives of New York City'$")

    def test_the_tvseries_block_lists_someone_the_page_does_not(self):
        with self.changed("rhony.html", self.swap('{"@type": "Person", "name": "Sai De Silva"}', '{"@type": "Person", "name": "Test Fixture"}')):
            self.says("N05", "/rhony's TVSeries JSON-LD lists a cast member the page never names", output.json_ld(self.site),
                      r"^N05 rhony\.html: the TVSeries JSON-LD lists 'Test Fixture' in the cast, and the page's cast line does not name them$")

    def test_the_tvseries_block_is_gone(self):
        with self.changed("rhony.html", self.swap('"@type": "TVSeries"', '"@type": "Thing"')):
            self.says("N05", "/rhony lost its TVSeries JSON-LD", output.json_ld(self.site), r"^N05 rhony\.html: a show's page must carry one TVSeries JSON-LD block, found 0$")

    def test_the_holiday_schedule_is_not_a_show(self):
        block = '<script type="application/ld+json">{"@context": "https://schema.org", "@type": "TVSeries", "name": "TEST FIXTURE"}</script>'
        with self.changed("holiday-schedule.html", self.swap("</head>", block + "</head>")):
            self.says("N05", "/holiday-schedule was given a TVSeries block", output.json_ld(self.site),
                      r"^N05 holiday-schedule\.html: the holiday schedule is not one show's page, but it carries a TVSeries JSON-LD block$")

    def test_the_webpage_block_gives_another_date_than_the_page(self):
        with self.changed("wwhl.html", self.swap('"dateModified": "2026-12-08"', '"dateModified": "2026-01-01"')):
            said = output.json_ld(self.site)
            self.says("N05", "/wwhl's WebPage JSON-LD was given a different date than the page shows", said,
                      r"^N05 wwhl\.html: the JSON-LD says the page changed on 2026-01-01, schedule\.json says it was updated 2026-12-08$")
            self.assertIn("N05 wwhl.html: the JSON-LD says the page changed on Jan 1, the page itself says 'Updated Dec 8'", said)

    def test_the_page_says_another_day_than_its_json_ld(self):
        with self.changed("wwhl.html", self.swap("✓ Updated Dec 8<", "✓ Updated Dec 7<")):
            self.assertEqual(output.json_ld(self.site), ["N05 wwhl.html: the JSON-LD says the page changed on Dec 8, the page itself says 'Updated Dec 7'"])

    def test_the_webpage_block_names_another_address_or_title(self):
        with self.changed("wwhl.html", self.swap('"url": "https://clubhousetonight.com/wwhl"', '"url": "https://clubhousetonight.com/rhony"', 9)):
            self.says("N05", "/wwhl's JSON-LD says the page lives at another address", output.json_ld(self.site),
                      r"^N05 wwhl\.html: the WebPage JSON-LD says the page is at 'https://clubhousetonight\.com/rhony', its canonical says 'https://clubhousetonight\.com/wwhl'$")
        with self.changed("wwhl.html", lambda s: re.sub(r"<title>[^<]*</title>", "<title>TEST FIXTURE</title>", s, count=1)):
            self.says("N05", "/wwhl's <title> no longer matches its JSON-LD", output.json_ld(self.site), r"^N05 wwhl\.html: the WebPage JSON-LD names the page .*, its <title> says 'TEST FIXTURE'$")

    def test_quick_answers_and_the_faq_block_must_say_the_same(self):
        page = self.page("rhony.html")
        q, a = re.search(r'data-fact="q">([^<]+)</span>.*?data-fact="a">([^<]+)</p>', page).groups()
        with self.changed("rhony.html", self.swap(f'data-fact="a">{a}<', 'data-fact="a">TEST FIXTURE<')):
            said = output.json_ld(self.site)
            self.says("N05", "One Quick Answer on /rhony was changed on the page and not in the FAQPage JSON-LD", said,
                      r"^N05 rhony\.html: the FAQPage JSON-LD answers .*, and the page's Quick Answers do not say that$")
            self.says("N05", "(the same change, seen from the page's side)", said, r"^N05 rhony\.html: Quick Answers asks .* and the FAQPage JSON-LD does not carry that question with that answer$")
            self.assertEqual(len(said), 2)

    def test_the_tvseries_block_claims_only_what_the_data_says(self):
        """SEO-09: every show page called Bravo the production company. Bravo airs these shows; it does not make them, and
        each episode already says it was published on Bravo. One @id per series lets another page name the same one."""
        seen = 0
        for f, kind in output.show_pages(self.site):
            for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page(f), re.S):
                d = json.loads(b)
                if d.get("@type") == "TVSeries":
                    self.assertNotIn("productionCompany", d, f)
                    self.assertEqual(d["@id"], d["url"] + "#series", f)
                    seen += 1
        self.assertEqual(seen, 14)   # 12 until Below Deck Down Under and The Valley: Persian Style got pages (D-59)

    def test_episodes_aired_out_of_order_are_both_in_the_json_ld(self):
        """DATA-10: Bravo aired Wife Swap S2's premiere as "S2 E2–1"; range(2, 2) dropped both episodes from the JSON-LD."""
        got = showpages.ld_episodes([["2026-12-30", "21:00", "Wife Swap: RH Edition", "S2 E2–1 · Mommy Cheerest / Nine Kids", "ok", "TEST FIXTURE"]])
        self.assertEqual([(e["partOfSeason"]["seasonNumber"], e["episodeNumber"]) for e in got], [(2, 1), (2, 2)])
        self.assertEqual(got[0]["releasedEvent"]["startDate"], "2026-12-30T21:00:00-05:00")
        self.assertNotIn("name", got[0], "a two-episode row has one combined title, so neither episode gets it")
        one = showpages.ld_episodes([["2026-12-16", "20:00", "RHONY", "S16 E14 · A Title", "ok", "Words."]])
        self.assertEqual((one[0]["episodeNumber"], one[0]["name"], one[0]["description"]), (14, "A Title", "Words."))

    def test_no_json_ld_block_holds_a_raw_lt(self):
        """SEC-04: every JSON-LD block the build writes is safe inside <script> and still valid JSON."""
        seen = 0
        for f, _ in output.show_pages(self.site):
            for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page(f), re.S):
                self.assertNotIn("<", b, f)
                json.loads(b)
                seen += 1
        self.assertGreater(seen, 20)

    def test_json_ld_that_is_not_json(self):
        with self.changed("rhoslc.html", self.swap('<script type="application/ld+json">{', '<script type="application/ld+json">{,')):
            self.says("N05", "One JSON-LD block on /rhoslc is not valid JSON", output.json_ld(self.site), r"^N05 rhoslc\.html: .*not valid JSON")


class N06ShareTags(Site):
    def test_each_share_tag_on_a_show_page(self):
        for what, old, new, want in (
                ("the share image", "og.jpg?v=3", "og.jpg?v=2", r"^N06 rhony\.html: .*og:image"),
                ("og:site_name", 'property="og:site_name" content="Clubhouse Tonight"', 'property="og:site_name" content="TEST"', r"^N06 rhony\.html: .*og:site_name"),
                ("twitter:card", 'name="twitter:card"', 'name="x-twitter:card"', r"^N06 rhony\.html: .*twitter:card"),
                ("the canonical address", '<link rel="canonical" href="https://clubhousetonight.com/rhony"', '<link rel="canonical" href="https://clubhousetonight.com/rhony.html"', r"^N06 rhony\.html: .*canonical")):
            with self.changed("rhony.html", self.swap(old, new, 9)):
                self.says("N06", f"/rhony: {what} changed", output.share_tags(self.site), want)


class N07Analytics(Site):
    def test_a_show_page_that_no_longer_loads_the_shared_script(self):
        with self.changed("wwhl.html", lambda s: re.sub(r'<script src="/assets/site\.js\?v=[0-9a-f]+" defer></script>', "", s, count=1)):
            said = output.analytics(self.site)
            self.says("N07", "/wwhl no longer loads the shared script that adds the two analytics", said, r"^N07 wwhl\.html: the page's scripts no longer load Cloudflare Web Analytics$")
            self.assertIn("N07 wwhl.html: the page's scripts no longer load Umami", said)

    def test_a_show_page_holds_no_analytics_code_of_its_own(self):
        """v1 pasted the loader into every page. v2's pages load /assets/site.js, where the token and the ID live once."""
        for f, _ in output.show_pages(self.site):
            page = self.page(f)
            for word in (output.CF_TOKEN, output.UMAMI_ID, "cloudflareinsights", "umami"):
                self.assertNotIn(word, page, f)


class N08Events(Site):
    def test_a_link_to_another_show_that_lost_its_name(self):
        with self.changed("rhony.html", self.swap(' data-track="show_page_nav"', "")):
            self.says("N08", "One of /rhony's links to the other shows lost data-track", output.events(self.site),
                      r"^N08 rhony\.html: the link to /[a-z-]+ among the other shows no longer reports show_page_nav$")

    def test_a_peacock_button_that_lost_its_name(self):
        with self.changed("rhony.html", self.swap(' data-fact="pk" data-track="peacock"', ' data-fact="pk"')):
            self.says("N08", "One Peacock button on /rhony lost data-track", output.events(self.site),
                      r"^N08 rhony\.html: the Peacock button to https://www\.peacocktv\.com/\S+ no longer reports the event peacock$")

    def test_an_event_name_nobody_reads(self):
        with self.changed("holiday-schedule.html", self.swap('data-track="show_link"', 'data-track="holiday_tap"')):
            self.says("N08", "/holiday-schedule names an event that is not one of the 19", output.events(self.site),
                      r'^N08 holiday-schedule\.html: data-track="holiday_tap" is not one of the site\'s 19 event names')

    def test_a_shared_script_that_no_longer_reports_the_show_page_events(self):
        with self.changed("assets/site.js", self.swap("show_page_nav:", "show_nav:")):
            said = output.events(self.site)
            self.says("N08", "The shared script no longer reports show_page_nav", said, r"^N08 wwhl\.html: no script the page runs reports the event show_page_nav$")
            self.assertEqual(len([m for m in said if "show_page_nav" in m]), 15, "one line per show page, /wwhl and /holiday-schedule")


class N13Assets(Site):
    def test_a_show_page_asks_for_a_file_the_worker_does_not_keep(self):
        with self.changed("wwhl.html", self.swap("/assets/show.js?v=", "/assets/shows.js?v=")):
            self.says("N13", "/wwhl asks for a script that is not in the service worker's list", output.sw_handover(self.site), r"^N13 .*wwhl\.html.*/assets/shows\.js")

    def test_the_worker_keeps_the_show_script(self):
        self.assertIn('"/assets/show.js?v=', self.page("sw.js"))


class N17JsOff(Site):
    """What the page says before any script runs: the answer, one card, and no list repeating it."""

    def test_the_first_card_starts_hidden(self):
        with self.changed("rhony.html", lambda s: re.sub(r'(<article class="next card"[^>]*)>', r"\1 hidden>", s, count=1)):
            self.says("N17", "/rhony's first next-up card starts hidden", output.js_off(self.site),
                      r"^N17 rhony\.html: with JavaScript off the page must show its first next-up card and only that one; it shows 0 of 2$")

    def test_two_cards_on_show(self):
        with self.changed("rhony.html", lambda s: re.sub(r'(data-key="2026-12-1520:00"[^>]*?) hidden>', r"\1>", s, count=1)):
            self.says("N17", "/rhony shows next week's card as well as tonight's", output.js_off(self.site),
                      r"^N17 rhony\.html: with JavaScript off the page must show its first next-up card and only that one; it shows 2 of 2$")

    def test_a_list_that_repeats_the_card(self):
        page = self.page("wwhl.html")
        self.assertRegex(page, r'<div class="ep dr gf" data-facts="ep" data-key="2026-12-08"[^>]* hidden>')
        with self.changed("wwhl.html", lambda s: re.sub(r'(<div class="ep dr gf" data-facts="ep" data-key="2026-12-08"[^>]*) hidden>', r"\1>", s, count=1)):
            self.says("N17", "/wwhl's list repeats tonight's card", output.js_off(self.site),
                      r"^N17 wwhl\.html: a list repeats the next-up card \(2026-12-08\); the row must start hidden \(DESIGN 4\.7\)$")

    def test_cards_that_roll_but_no_script_to_roll_them(self):
        with self.changed("rhony.html", lambda s: re.sub(r'<script src="/assets/show\.js\?v=[0-9a-f]+" defer></script>', "", s, count=1)):
            self.says("N17", "/rhony no longer loads the script that rolls its card forward", output.js_off(self.site),
                      r"^N17 rhony\.html: the page has next-up cards that roll forward but does not load /assets/show\.js, so it would show an aired episode as next all day$")

    def test_a_card_missing_what_the_script_reads(self):
        with self.changed("rhony.html", lambda s: re.sub(r' data-ans="[^"]*"', "", s, count=1)):
            self.says("N17", "/rhony's card lost data-ans, the answer line the script writes when it rolls", output.js_off(self.site),
                      r"^N17 rhony\.html: a next-up card lacks data-ans, which the roll script reads$")

    def test_no_answer_line_and_no_heading(self):
        with self.changed("rhony.html", lambda s: re.sub(r'<p class="answer" id="ans" data-fact="answer">.*?</p>', '<p class="answer" id="ans" data-fact="answer"></p>', s, count=1)):
            self.says("N17", "/rhony's answer line is empty until a script fills it", output.js_off(self.site), r"^N17 rhony\.html: with JavaScript off the page does not state the answer line$")
        with self.changed("rhony.html", lambda s: re.sub(r'(<h1 class="title"><span data-fact="h1">)[^<]*', r"\1", s, count=1)):
            self.says("N17", "/rhony's heading is empty", output.js_off(self.site), r"^N17 rhony\.html: with JavaScript off the page does not state the show's name$")


class N22NoSnippet(Site):
    def test_the_links_to_the_other_shows_lost_data_nosnippet(self):
        with self.changed("rhony.html", self.swap('<section class="more" data-nosnippet ', '<section class="more" ')):
            self.says("N22", "/rhony's row of links to the other shows lost data-nosnippet", output.nosnippet(self.site),
                      r"^N22 rhony\.html: the links to the other shows lost data-nosnippet, so a search engine may quote them as the page's summary$")

    def test_the_footer_lost_data_nosnippet(self):
        with self.changed("holiday-schedule.html", lambda s: re.sub(r"(<footer\b[^>]*?) data-nosnippet", r"\1", s, count=1)):
            self.says("N22", "/holiday-schedule's footer lost data-nosnippet", output.nosnippet(self.site), r"^N22 holiday-schedule\.html: the footer lost data-nosnippet")


# ------------------------------------------------------------------------------------------------------ the builder
def model(**over):
    card = lambda key, **kw: dict({"key": key, "start": key + "T20:00:00-05:00", "end": key + "T21:00:00-05:00", "ans": ["Next new episode: " + key, " on Bravo."],
                                   "label": "Next new episode", "when": "Tue, Dec 15 · 8:00 PM ET", "title": "S1 E2", "st": "", "stpre": "", "syn": "", "note": "",
                                   "meta": "", "pk": None, "tba": False, "hidden": False}, **kw)
    m = {"kind": "show", "slug": "test-show", "show": "Test <Show>", "name": "The Test & \"Show\"", "code": "TST", "c1": "#ff2d55", "c2": "#a3001f",
         "title": "Test <title> & more", "desc": 'A "test" page.', "og": "Test", "ld": ['{"@context": "https://schema.org", "@type": "WebPage"}'],
         "ans": ["Next: <b>tonight</b>", " & more."], "slot": "Tuesdays at 8:00 PM.", "skip": "", "hol": False,
         "cards": [card("2026-12-15", title="S1 E2 · <script>alert(1)</script>"), card("2026-12-22", hidden=True)],
         "sections": [{"t": "list", "id": "coming", "h2": "Coming Up", "roll": True, "rows": [
             {"date": "2026-12-15", "title": "S1 E2", "syn": "", "pk": None, "already": False, "st": "", "when": "8:00 PM ET", "meta": "", "tba": False,
              "key": "2026-12-15", "end": "2026-12-15T21:00:00-05:00", "hidden": True, "year": False}]}],
         "qa": [["When is it on?", "Tuesdays & Wednesdays."]], "nav": [["rhony", "RHONY", "#ff2d55", "#a3001f"]], "updated": "2026-12-08"}
    m.update(over)
    return m


def render(models):
    r = subprocess.run(["node", "-e", "const s=require(process.argv[1]);process.stdout.write(JSON.stringify(s.render(JSON.parse(require('fs').readFileSync(0,'utf8')))))",
                        os.path.join(ROOT, "src", "build", "shows.js")], input=json.dumps({"root": S["site"], "build": "abcdefabcdef", "models": models}),
                       capture_output=True, text=True, timeout=60)
    return (json.loads(r.stdout) if r.returncode == 0 else None), r.stderr


class Builder(Site):
    def test_everything_a_model_says_is_escaped(self):
        pages, err = render([model()])
        self.assertEqual(list(pages), ["test-show.html"], err)
        page = pages["test-show.html"]
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn('<span class="spl">S1 E2</span><span class="sr"> · </span><span>&lt;script&gt;alert(1)&lt;/script&gt;</span>', page)   # the number wears a season pill (Afterglow step 6)
        self.assertIn("<title>Test &lt;title&gt; &amp; more</title>", page)
        self.assertIn('<h1 class="title"><span data-fact="h1">Test &lt;Show&gt;</span> <span class="full" data-fact="full">The Test &amp; &quot;Show&quot;</span></h1>', page)
        self.assertIn('<p class="answer" id="ans" data-fact="answer"><b>Next: &lt;b&gt;tonight&lt;/b&gt;</b> &amp; more.</p>', page)
        self.assertIn('data-fact="a">Tuesdays &amp; Wednesdays.</p>', page)
        self.assertNotIn("{{", page, "every slot of the template is filled")

    def test_only_the_first_card_is_shown_and_the_list_never_repeats_it(self):
        page = render([model()])[0]["test-show.html"]
        cards = re.findall(r'<article class="next card"[^>]*>', page)
        self.assertEqual([c.endswith(" hidden>") for c in cards], [False, True])
        self.assertRegex(page, r'<div class="ep dr" data-facts="ep" data-key="2026-12-15" data-end="2026-12-15T21:00:00-05:00" hidden>')
        self.assertIn('<section class="blk roll" data-facts="coming"><h2 class="sh" data-fact="h2">', page)   # a plain heading over the tiles (Afterglow step 6)

    def test_json_ld_cannot_end_its_script_block_early(self):
        """SEC-04: a synopsis holding "</script>" ended the block early, and "<!--<script>" swallowed the rest of the page
        (no main, no heading, no footer) while the build passed. Every "<" in a JSON-LD block is now written as \\u003c,
        and the block still reads back as exactly the same JSON."""
        hostile = {"@context": "https://schema.org", "@type": "TVSeries", "name": "Test", "episode": [
            {"@type": "TVEpisode", "description": "</script><!--<script> & \u2028 \u2029 <img src=x onerror=alert(1)>"}]}
        for block in (json.dumps(hostile), json.dumps(hostile, ensure_ascii=False)):   # as showpages.py and holiday.py write it, and the worst case
            page = render([model(ld=[block])])[0]["test-show.html"]
            found = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
            self.assertEqual(len(found), 1)
            self.assertNotIn("<", found[0])
            self.assertNotIn("\u2028", found[0])
            self.assertEqual(json.loads(found[0]), hostile)
            head = page[:page.index("</head>")]
            self.assertNotIn("<!--", head)
            self.assertEqual(head.count("<script"), head.count("</script>"), "every script in the head is closed by its own end tag")
            self.assertLess(page.index("</head>"), page.index('<main id="main">'))

    def test_the_chip_row_does_not_count_as_a_change(self):
        """SEO-04: the other shows' chips follow the week's airing order, which reshuffles daily. A page whose words did not
        change keeps its fingerprint (scripts/indexnow.py), so its sitemap <lastmod> and its IndexNow ping stay put."""
        sys.path.insert(0, os.path.join(ROOT, "scripts"))
        import indexnow
        nav = [["rhony", "RHONY", "#ff2d55", "#a3001f"], ["rhoslc", "RHOSLC", "#ff2d55", "#a3001f"], ["wwhl", "WWHL", "#ff2d55", "#a3001f"]]
        a, b = (render([model(nav=n)])[0]["test-show.html"] for n in (nav, nav[::-1]))
        self.assertNotEqual(a, b)
        self.assertEqual(indexnow.fingerprint(a), indexnow.fingerprint(b))
        c = render([model(nav=nav, ans=["Next new episode: Tue, Dec 22", " on Bravo."])])[0]["test-show.html"]
        self.assertNotEqual(indexnow.fingerprint(a), indexnow.fingerprint(c), "a real change still counts")
        for f, _ in output.show_pages(self.site):
            self.assertIn('<section class="more" data-nosnippet data-indexnow="skip" ', self.page(f), f)

    def test_a_holiday_night_waiting_alone_is_not_dated_twice(self):
        """DES-19: the holiday page's card for one night still waiting on listings read "Not listed yet · Sun, Jan 3" over a
        line that said "Sun, Jan 3" again. A run of nights keeps its span in the heading; one night alone has none."""
        import holiday, showpages
        from unittest import mock
        grid = [["Wed", [["20:00", "Early", "S1", ""]]]]
        chip = lambda show, *words: [show.lower(), show, "#ff2d55", "#a3001f"]
        def page(listed):
            c = {"EPISODES": [["2026-12-23", "20:00", "Early", "S1 E2", "ok", ""]], "GRID": grid, "SKIPS": [], "LISTED_THROUGH": listed,
                 "FULL": {}, "UPDATED": "2026-12-13", "WWHL": {"airings": {}, "off": [], "guests": {}}}
            with mock.patch.object(showpages, "today_ny", lambda: dt.date(2026, 12, 13)):
                m = holiday.build(c, showpages, [], chip)
            pages, err = render([m])
            self.assertIsNotNone(pages, err)
            return re.findall(r'<section class="pad card" data-facts="wait"><h2>(.*?)</h2>', pages["holiday-schedule.html"])
        self.assertEqual(page("2026-12-31"), ['Not listed yet <span class="soft">· <span data-fact="span">Fri, Jan 1 – Sun, Jan 3</span></span>'])
        self.assertEqual(page("2027-01-02"), ["Not listed yet"])

    def test_a_list_row_s_heading_comes_before_its_date_and_time(self):
        """A11Y-23: a row wrote its date and time before its <h3>, so moving by heading landed after them. The title leads
        now. Each part has its own grid area in showpage.css, so the tile looks the same (a screenshot of /rhony, /rhoslc and
        /southern-charm at 390 and 1180 px matched the old one pixel for pixel, apart from the glass's own noise)."""
        page = render([model()])[0]["test-show.html"]
        row = re.search(r'<div class="ep dr" data-facts="ep"[^>]*>(.*?)</div></div>', page).group(1)
        self.assertTrue(row.startswith('<h3 data-fact="title">'), row)
        self.assertLess(row.index('<p class="d" data-fact="date">'), row.index('<p class="when">'))
        css = read(os.path.join(ROOT, "src", "ui", "showpage.css"))
        for sel, area in ((".ep .d", "1/1/3/2"), (".ep .when", "1/3/2/4"), (".ep.dr h3", "2/3/3/5"), (".ep.dr .acts", "1/4/2/5")):
            self.assertRegex(css, r"(?:^|[}\s])" + re.escape(sel) + r"\{grid-area:" + re.escape(area), f"{sel} keeps its own grid area, so the order in the page cannot move it")
        wwhl = render([model(slug="wwhl")])[0]["wwhl.html"]
        self.assertRegex(wwhl, r'<div class="ep dr gf" data-facts="ep"[^>]*><p class="d" data-fact="date">.*?</p><div class="bd"><h3 ', "WWHL's tiles are one block beside the date, as before")

    def test_a_page_with_no_cards_says_so_and_needs_no_rollover(self):
        page = render([model(cards=[], sections=[])])[0]["test-show.html"]
        self.assertIn('data-fact="none">No new episodes on the schedule right now.</p>', page)
        self.assertNotIn("data-end=", page)

    def test_the_time_is_set_apart_and_the_date_sits_in_a_tile(self):
        """Afterglow step 6: the date is in a 66px tile drawn from attributes, and said in full for screen readers only."""
        page = render([model(code="WWHL")])[0]["test-show.html"]
        self.assertIn('data-fact="when"><span class="sr">Tue, Dec 15 · </span><span class="tm">8:00 PM ET</span></p>', page)
        self.assertIn('<i class="dt" aria-hidden="true" data-w="Tue" data-m="Dec"><b data-d="15"></b></i>', page)
        self.assertNotIn("badge", page.split('<main id="main">')[1].split('<div class="wrap cols">')[0], "the top has no show tile any more")

    def test_a_section_the_builder_does_not_know_stops_the_build(self):
        pages, err = render([model(sections=[{"t": "mystery", "h2": "?"}])])
        self.assertIsNone(pages)
        self.assertIn("the test-show page has a section of a kind this builder does not know: mystery", err)

    def test_the_build_stops_when_the_pages_cannot_be_drawn(self):
        """build.py runs this step and stops on a non-zero exit; a failed build publishes nothing."""
        r = subprocess.run(["node", os.path.join(ROOT, "src", "build", "shows.js")], input=json.dumps({"root": self.site, "build": "x", "models": [model(slug="../up")]}),
                           capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("could not be drawn", r.stderr)
        src = read(os.path.join(ROOT, "build.py"))
        self.assertRegex(src, r"src/build/shows\.js")
        self.assertIn("the show pages could not be drawn", src)


# ------------------------------------------------------------------------------------------------------ the browser
UMAMI = 'window.umami={track:function(n,p){got.push([n,p===undefined?null:p])}};'
PLAN = r"""[
  ["load", function(){}],
  ["a link to another show", function(){tap('.more a.chip[href="/rhoslc"]')}, null, sent],
  ["the Peacock button on the next-up card", function(){tap('.next:not([hidden]) a.pk')}, null, sent],
  ["a Peacock button in a list", function(){tap('.ep a.pk')}, null, sent],
  ["Tonight's full Bravo lineup", function(){tap('.more a.btn')}, null, sent],
  ["the Clubhouse mark", function(){tap('a.brand')}, null, sent],
  ["the cast's source", function(){tap('[data-facts="cast"] a')}, null, sent],
  ["a Quick Answer", function(){tap('details.qa summary')}, function(){return q('details.qa').open}],
  ["the skip link", function(){tap('a.skip')}]
]"""
SENT = "function sent(){return got.length>=1}"


def as_home(site, page):
    """A folder that serves one show page at "/": draw.draw() freezes and taps the page it serves there."""
    folder = tempfile.mkdtemp(prefix="ct-show-")
    shutil.copytree(os.path.join(site, "assets"), os.path.join(folder, "assets"))
    shutil.copy(os.path.join(site, page), os.path.join(folder, "index.html"))
    return folder


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class LeftOpen(Site):
    """/rhony opened at 9:15 PM, while RHONY is on, and left open until 10:00 PM. It reads as the page opened at 10:00 PM
    does (Rollover): a page left open said "Aired tonight" and a fresh one "Tonight's new episode" (review of the audit)."""

    def test_after_on_now_the_card_goes_back_to_its_own_label(self):
        at = (dt.datetime.fromisoformat(NOW) + dt.timedelta(minutes=375)).isoformat()
        label = "function label(){return d.querySelector('.next:not([hidden]) [data-fact=\"label\"]').textContent}"
        plan = """[
  ["on", function(){}, function(){return label()}],
  ["later", function(){var t=Date.now()+45*6e4;Date.now=function(){return t};d.dispatchEvent(new Event("visibilitychange"))}, function(){return label()+" | "+d.getElementById("ans").textContent}]
]"""
        folder = as_home(S["site"], "rhony.html")
        try:
            got = draw.notes(draw.draw(folder, at, start="/", taps=draw.steps(plan, before=label, real=True), real=30))
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        self.assertEqual(got["on"], "On now")
        self.assertEqual(got["later"], "Tonight's new episode | New episode aired tonight at 8:00 PM ET on Bravo · streaming on Peacock tomorrow at 6 AM ET.")


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Taps(Site):
    """One visit to /rhony, one tap of each kind."""

    @classmethod
    def setUpClass(cls):
        folder = as_home(S["site"], "rhony.html")
        try:
            got = draw.draw(folder, NOW, start="/", taps=draw.steps(PLAN, before=UMAMI + "\n  " + SENT, wait=400, real=True), flags=("--window-size=1280,9000",), real=30)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        cls.steps = {s["name"]: s for s in got["steps"]}
        for s in got["steps"]:
            sent = "; ".join(n + " " + json.dumps(p, sort_keys=True) for n, p in s["events"]) or "nothing"
            TAPPED.append("| %s | `%s` |" % (s["name"], sent.replace("|", "\\|")))

    def one(self, step, name, props):
        self.assertEqual(self.steps[step]["events"], [[name, props]], step)

    def test_every_step_ran(self):
        self.assertEqual(len(self.steps), 9)

    def test_a_link_to_another_show_sends_show_page_nav_with_from_and_to(self):
        self.one("a link to another show", "show_page_nav", {"from": "RHONY", "to": "RHOSLC"})

    def test_a_peacock_button_sends_the_show_and_the_show_page_area(self):
        self.one("the Peacock button on the next-up card", "peacock", {"show": "RHONY", "area": "show_page"})
        self.one("a Peacock button in a list", "peacock", {"show": "RHONY", "area": "show_page"})

    def test_the_shared_links_report_as_they_do_on_the_homepage(self):
        self.one("Tonight's full Bravo lineup", "nav", {"to": "/"})
        self.one("the Clubhouse mark", "nav", {"to": "/"})
        (name, props), = self.steps["the cast's source"]["events"]
        self.assertEqual((name, props["host"]), ("source", "bravotv.com"))

    def test_opening_the_page_a_quick_answer_or_the_skip_link_sends_nothing(self):
        for step in ("load", "a Quick Answer", "the skip link"):
            self.assertEqual(self.steps[step]["events"], [], step)
        self.assertEqual(self.steps["a Quick Answer"]["note"], "true")

    def test_no_name_outside_the_sites_19(self):
        names = {n for s in self.steps.values() for n, _ in s["events"]}
        self.assertEqual(names, {"show_page_nav", "peacock", "nav", "source"})
        self.assertLessEqual(names, set(output.EVENTS))


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Rollover(Site):
    """/rhony and /wwhl opened at four moments. RHONY airs Tue Dec 8, 8:00 to 9:30 PM ET; its next episode is Dec 15."""
    AT = {"3:00 PM": 0, "9:15 PM": 375, "10:00 PM": 420, "4:30 AM": 810, "the next evening": 30 * 60, "60 days on": 60 * 24 * 60}

    @classmethod
    def setUpClass(cls):
        cls.seen = {}
        for name, mins in cls.AT.items():
            at = (dt.datetime.fromisoformat(NOW) + dt.timedelta(minutes=mins)).isoformat()
            got = draw.draw_pages(S["site"], at, ["rhony", "wwhl"])
            cls.seen[name] = {p: parity.facts.v2(h) for p, h in got.items()}

    def facts(self, when, page="rhony"):
        return self.seen[when][page]

    def get(self, when, path, page="rhony"):
        return [v for k, v in self.facts(when, page) if re.fullmatch(path, k)]

    def test_before_it_airs_the_page_is_as_built(self):
        self.assertEqual(self.get("3:00 PM", r"next\[[^\]]+\]/label"), ["Tonight's new episode"])
        self.assertEqual(self.get("3:00 PM", "answer"), ["Next new episode: tonight at 8:00 PM on Bravo · streaming on Peacock tomorrow at 6 AM ET."])
        self.assertEqual(self.get("3:00 PM", r"coming\[1\]/ep\[[^\]]+\]/title"), ["S16 E14"])

    def test_while_it_is_on_the_card_and_the_answer_say_on_now(self):
        self.assertEqual(self.get("9:15 PM", r"next\[[^\]]+\]/label"), ["On now"])
        self.assertEqual(self.get("9:15 PM", r"next\[[^\]]+\]/title"), ["S16 E13 · Good Vibes Only"])
        self.assertEqual(self.get("9:15 PM", "answer"), ["On now: tonight at 8:00 PM on Bravo · streaming on Peacock tomorrow at 6 AM ET."])

    def test_once_it_has_aired_it_keeps_the_card_until_its_night_is_over(self):
        """Audit UX-01 and EXP-06 (Dec 23, 2026): the episode that had just aired vanished at the end of the airing (it is on
        no list until the next morning's build), so from 9:30 PM to 6:15 AM the page never named it or its Peacock time.
        It now keeps the card until 6:00 AM ET. "Tonight's new episode" stays true; the answer says it aired, in words as
        long as before, so the page does not move (PERF-02); Coming Up still shows the next one."""
        for when in ("10:00 PM", "4:30 AM"):
            self.assertEqual(self.get(when, r"next\[[^\]]+\]/title"), ["S16 E13 · Good Vibes Only"], when)
            self.assertEqual(self.get(when, r"next\[[^\]]+\]/label"), ["Tonight's new episode"], when)
            self.assertEqual(self.get(when, r"next\[[^\]]+\]/pk"), ["Wed 6 AM ET"], when)
            self.assertEqual(self.get(when, "answer"), ["New episode aired tonight at 8:00 PM on Bravo · streaming on Peacock tomorrow at 6 AM ET."], when)
            self.assertEqual(self.get(when, r"coming\[1\]/ep\[[^\]]+\]/title"), ["S16 E14"], when)

    def test_wwhl_keeps_the_night_that_just_aired_until_6_am(self):
        """The Tue Dec 8 WWHL airs Wed 3:30 to 4:00 AM: at 4:30 AM it is still the card, and the list does not repeat it."""
        self.assertEqual(self.get("4:30 AM", r"next\[[^\]]+\]/title", "wwhl"), ["Jessel Taank & Devyn Simone"])
        self.assertEqual(self.get("4:30 AM", r"next\[[^\]]+\]/label", "wwhl"), ["Tonight's episode"])
        self.assertTrue(self.get("4:30 AM", "answer", "wwhl")[0].startswith("WWHL aired late Tue night, Wed 3:30 AM · guests Jessel Taank & Devyn Simone"))
        self.assertNotIn("Jessel Taank & Devyn Simone", self.get("4:30 AM", r"nights\[1\]/ep\[[^\]]+\]/title", "wwhl"))

    def test_once_it_has_aired_the_next_episode_is_the_card_and_the_list_does_not_repeat_it(self):
        self.assertEqual(self.get("the next evening", r"next\[[^\]]+\]/label"), ["Next new episode"])
        self.assertEqual(self.get("the next evening", r"next\[[^\]]+\]/title"), ["S16 E14"])
        self.assertEqual(self.get("the next evening", r"coming\[1\]/.*"), [], "Coming Up held only that episode, so the whole section goes")
        self.assertTrue(self.get("the next evening", "answer")[0].startswith("Next new episode: Tue, Dec 15"))

    def test_when_every_airing_is_over_the_last_card_stays_as_the_latest_episode(self):
        self.assertEqual(self.get("60 days on", r"next\[[^\]]+\]/label"), ["Latest episode · aired"])
        self.assertEqual(self.get("60 days on", r"next\[[^\]]+\]/title"), ["S16 E14"])
        self.assertEqual(self.get("60 days on", "answer"), ["No new episode listed yet. This page updates every morning."])
        self.assertEqual(self.get("60 days on", r"next\[[^\]]+\]/pk"), ["Watch on Peacock"], "on Peacock since Wed, Dec 16 (UX-07)")

    def test_wwhl_rolls_night_by_night(self):
        self.assertEqual(self.get("3:00 PM", r"next\[[^\]]+\]/title", "wwhl"), ["Jessel Taank & Devyn Simone"])
        self.assertEqual(self.get("the next evening", r"next\[[^\]]+\]/title", "wwhl"), ["Gabby Hernandez Huffman & Whitney Rose"])
        self.assertEqual(self.get("60 days on", r"next\[[^\]]+\]/label", "wwhl"), ["Latest episode · aired"])
        nights = lambda when: self.get(when, r"nights\[1\]/ep\[[^\]]+\]/title", "wwhl")
        self.assertNotIn("Jessel Taank & Devyn Simone", nights("3:00 PM"), "tonight is the card, so the list starts at tomorrow")
        self.assertIn("Gabby Hernandez Huffman & Whitney Rose", nights("3:00 PM"))
        self.assertNotIn("Gabby Hernandez Huffman & Whitney Rose", nights("the next evening"))

    def test_one_card_is_on_show_at_every_moment(self):
        for when in self.AT:
            for page in ("rhony", "wwhl"):
                self.assertEqual(len(self.get(when, r"next\[[^\]]+\]/label", page)), 1, f"{page} at {when}")


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class AiredCard(Site):
    """Audit UX-07: a card built as "Tonight · 8:00 PM ET" with "Peacock · Wed 6 AM ET" kept both the next morning, after the
    night and the drop had passed. A page with one card, drawn from a model, opened that night and the next morning."""
    NIGHT, MORNING = "2026-12-15T22:00:00-05:00", "2026-12-16T07:00:00-05:00"

    @classmethod
    def setUpClass(cls):
        card = {"key": "2026-12-1520:00", "start": "2026-12-15T20:00:00-05:00", "end": "2026-12-15T21:00:00-05:00",
                "day": "2026-12-16T06:00:00-05:00", "drop": "2026-12-16T06:00:00-05:00",
                "ans": ["Next new episode: tonight at 8:00 PM ET", " on Bravo · streaming on Peacock tomorrow at 6 AM ET."],
                "label": "Tonight's new episode", "when": "Tonight · 8:00 PM ET", "title": "S1 E2 · Test",
                "pk": {"k": "soon", "u": "https://www.peacocktv.com/test", "when": "Wed 6 AM ET"}}
        pages, err = render([model(cards=[card], sections=[])])
        if not pages:
            raise RuntimeError(err)
        folder = tempfile.mkdtemp(prefix="ct-aired-")
        try:
            shutil.copytree(os.path.join(S["site"], "assets"), os.path.join(folder, "assets"))
            write(os.path.join(folder, "test-show.html"), pages["test-show.html"])
            cls.seen = {at: draw.draw_pages(folder, at, ["test-show"])["test-show"] for at in (cls.NIGHT, cls.MORNING)}
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def card(self, at):
        return re.search(r'<article class="next card[^>]*>.*?</article>', self.seen[at], re.S).group(0)

    def answer(self, at):
        return re.search(r'<p class="answer" id="ans"[^>]*>(.*?)</p>', self.seen[at], re.S).group(1)

    def test_that_night_it_is_tonights_and_not_on_peacock_yet(self):
        c = self.card(self.NIGHT)
        self.assertIn('data-fact="label">Tonight\'s new episode<', c)
        self.assertIn('data-fact="when">Tonight · <span class="tm">8:00 PM ET</span>', c)
        self.assertRegex(c, r'<a class="pk" [^>]*>Peacock · Wed 6 AM ET</a>')
        self.assertEqual(self.answer(self.NIGHT), "<b>New episode aired tonight at 8:00 PM ET</b> on Bravo · streaming on Peacock tomorrow at 6 AM ET.")

    def test_the_next_morning_it_names_its_day_and_is_on_peacock(self):
        c = self.card(self.MORNING)
        self.assertIn('data-fact="label">Latest episode · aired<', c)
        self.assertIn('data-fact="when"><span class="sr">Tue, Dec 15 · </span><span class="tm">8:00 PM ET</span>', c)
        self.assertNotIn("Tonight", re.sub(r"<[^>]+>", "", c))
        self.assertRegex(c, r'<a class="pk live" [^>]*><svg [^>]*><path [^>]*></path></svg>Watch on Peacock</a>')
        self.assertEqual(self.answer(self.MORNING), "No new episode listed yet. This page updates every morning.")


HAVE_PLAYWRIGHT = subprocess.run(["node", "-e", "require.resolve('playwright')"], capture_output=True).returncode == 0


@unittest.skipUnless(HAVE_PLAYWRIGHT, "Playwright for Node is not on this machine")
class Shift(Site):
    """Audit PERF-02: a show page opened after its episode had aired jumped (CLS 0.111 on /rhoslc at 1 AM) when its script
    swapped the card a quarter second after the first paint. tests/js/shift.js measures it, with the script late on purpose."""

    def shift(self, page, at):
        r = subprocess.run(["node", os.path.join(ROOT, "tests", "js", "shift.js"), self.site, page, at], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        return json.loads(r.stdout)

    def test_nothing_moves_while_the_episode_that_just_aired_keeps_the_card(self):
        for page, at in (("rhony", "2026-12-08T23:00:00-05:00"), ("rhony", "2026-12-09T01:00:00-05:00"), ("wwhl", "2026-12-09T04:30:00-05:00")):
            got = self.shift(page, at)
            self.assertIn(" aired ", got["ans"], f"{page} at {at}: {got}")
            self.assertEqual(got["cls"], 0, f"{page} at {at}: {got}")

    def test_the_probe_sees_a_shift(self):
        """At 6:00 AM the card still rolls on to the next episode, minutes before the morning build replaces the page, and
        that moves the page: the probe must see it, or the test above proves nothing."""
        self.assertGreater(self.shift("rhony", "2026-12-09T06:05:00-05:00")["cls"], 0.05)


if __name__ == "__main__":
    unittest.main()
