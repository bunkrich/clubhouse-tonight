"""The facts readers (PLAN 6.3): how a homepage is turned into a list of facts, and each way that can go wrong.

Parity compares main's homepage with v2's as facts, not bytes. That is only as good as the readers, so each rule a
reader follows is held here with a tiny page, and v2's real page (the Dec 8 fixture day) is read from end to end.

    src/checks/dom.py          the small HTML tree both readers stand on
    src/checks/page_facts.py   tagged(): v2's facts by their data-fact tags.  say(): the one wording both sides use
    tests/parity/facts.py      differences(), the two audits, the links, and the <head>

v1's reader (facts.v1) knows main's markup. It is proven against a real build of main in tests/test_parity.py
(HomepageFacts), which needs main's code; this file needs nothing but v2's.
"""
import os
import re
import shutil
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import showpages  # noqa: E402

from parity import facts, fixture_home  # noqa: E402
from src.checks import dom, page_facts  # noqa: E402

tagged, say = page_facts.tagged, page_facts.say


def setUpModule():
    global FOLDER, PAGE
    FOLDER = fixture_home.build()
    with open(os.path.join(FOLDER, "index.html"), encoding="utf-8") as f:
        PAGE = f.read()


def tearDownModule():
    shutil.rmtree(FOLDER, ignore_errors=True)


class Tree(unittest.TestCase):
    def test_it_reads_what_a_browser_shows(self):
        root = dom.parse('<main><p>One <b>two</b></p><script>var x="no"</script><style>p{}</style><svg><text>no</text></svg>'
                         '<noscript>no</noscript><template>no</template><div hidden>no</div><p>three</p></main>')
        self.assertEqual(root.one("main").text, "One twothree")

    def test_a_tag_that_never_closes_does_not_swallow_what_follows(self):
        root = dom.parse('<p>a<br>b<img src="x">c<input value="v">d</p><p>e</p>')
        self.assertEqual([p.text for p in root.all("p")], ["abcd", "e"])

    def test_selectors(self):
        root = dom.parse('<div class="day now" data-date="2026-12-08"><div class="row" id="r1"><a href="/x">x</a></div></div><div class="day"></div>')
        self.assertEqual(len(root.all(".day")), 2)
        self.assertEqual(root.one("div.day.now[data-date]").get("data-date"), "2026-12-08")
        self.assertEqual(root.one('.day [href="/x"]').text, "x")
        self.assertIsNone(root.one(".day.none"))
        self.assertEqual(root.one("a").inside(".day").get("data-date"), "2026-12-08")

    def test_character_references_are_read_as_the_characters(self):
        self.assertEqual(dom.parse("<p>Jessel &amp; Devyn &middot; 9:00&nbsp;PM</p>").one("p").text, "Jessel & Devyn · 9:00 PM")


class Tagged(unittest.TestCase):
    def test_a_record_is_named_by_its_date_its_key_or_its_place(self):
        got = tagged('<section data-facts="week"><article data-facts="day" data-date="2026-12-09"><div data-facts="ep"><b data-fact="show">A</b></div>'
                     '<div data-facts="ep"><b data-fact="show">B</b></div></article>'
                     '<article data-facts="day" data-date="2026-12-10"><div data-facts="ep"><b data-fact="show">C</b></div></article>'
                     '<div data-facts="note" data-key="rhony"><i data-fact="v">D</i></div></section>')
        self.assertEqual(got, [("week[1]/day[2026-12-09]/ep[1]/show", "A"), ("week[1]/day[2026-12-09]/ep[2]/show", "B"),
                               ("week[1]/day[2026-12-10]/ep[1]/show", "C"), ("week[1]/note[rhony]/v", "D")])

    def test_a_link_gives_its_words_and_its_address(self):
        got = tagged('<div data-facts="ep"><a href="https://www.peacocktv.com/x" data-fact="pk">Peacock · Wed 6 AM</a><a href="/rhony" data-fact="page@">All episodes</a></div>')
        self.assertEqual(got, [("ep[1]/pk", "Wed 6 AM"), ("ep[1]/pk@", "https://www.peacocktv.com/x"), ("ep[1]/page@", "/rhony")])

    def test_what_is_hidden_is_not_on_the_page(self):
        got = tagged('<div data-facts="ep"><b data-fact="show">A</b><p hidden><span data-fact="syn">gone</span></p></div><div data-facts="ep" hidden><b data-fact="show">B</b></div>')
        self.assertEqual(got, [("ep[1]/show", "A")])

    def test_a_fact_inside_a_fact_is_read_once_each(self):
        got = tagged('<div data-facts="ep"><h4 data-fact="title">RHONY <span data-fact="status">Listing</span></h4></div>')
        self.assertEqual(got, [("ep[1]/title", "RHONY"), ("ep[1]/status", "Listing")])

    def test_words_with_no_tag_are_not_facts(self):
        self.assertEqual(tagged('<div data-facts="ep"><b>RHONY</b><span class="s">S16 E13</span></div>'), [])

    def test_the_real_page_states_every_night_and_every_row(self):
        got = tagged(PAGE)
        self.assertGreater(len(got), 300)
        nights = sorted({m.group(1) for p, _ in got for m in [re.match(r"week\[1\]/day\[([\d-]+)\]/", p)] if m})
        self.assertEqual(nights, ["2026-12-%02d" % n for n in range(8, 15)])
        self.assertIn(("week[1]/day[2026-12-08]/ep[1]/show", "RHONY"), got)
        self.assertIn(("week[1]/day[2026-12-08]/ep[1]/time", "8:00 PM"), got)
        self.assertIn(("week[1]/day[2026-12-08]/ep[1]/page@", "/rhony"), got)
        self.assertIn(("week[1]/day[2026-12-08]/ww[1]/guests", "Jessel Taank & Devyn Simone"), got)

    def test_the_real_page_shows_nothing_outside_a_tag_but_its_labels(self):
        self.assertEqual(facts.untagged(PAGE), [])


class OneWording(unittest.TestCase):
    """say() evens out wording, never a fact."""

    def test_a_different_time_show_or_date_is_still_different(self):
        self.assertNotEqual(say("week[1]/day[2026-12-09]/ep[1]/time", "9:00 PM"), say("week[1]/day[2026-12-09]/ep[1]/time", "8:00 PM"))
        self.assertNotEqual(say("x/show", "RHONY"), say("x/show", "RHOSLC"))
        self.assertNotEqual(say("week[1]/day[2026-12-09]/date", "Wed, Dec 9 · times ET"), say("week[1]/day[2026-12-09]/date", "Thu, Dec 10 · times ET"))

    def test_eastern_is_said_or_left_unsaid(self):
        self.assertEqual(say("x/at", "Tue, Dec 8 · 9:00 PM ET"), say("x/at", "Tue, Dec 8 · 9:00 PM"))
        self.assertEqual(say("x/time", "12:05 AM ET"), "12:05 AM")
        self.assertEqual(say("x/v", "MET Gala special"), "MET Gala special", "only a time's ET is dropped")

    def test_a_days_date_line_keeps_the_date_and_a_6_am_drop(self):
        self.assertEqual(say("week[1]/day[2026-12-09]/date", "Wed, Dec 9 · times ET"), "Dec 9")
        self.assertEqual(say("week[1]/day[2026-12-09]/date", "Dec 9 · ET"), "Dec 9")
        self.assertEqual(say("week[1]/day[2026-12-09]/date", "6:00 AM ET · Dec 9"), "Dec 9 · 6:00 AM")

    def test_the_tick_is_decoration(self):
        self.assertEqual(say("x/status", "✓ Confirmed"), "Confirmed")
        self.assertEqual(say("x/status", "Source: TV listing"), "TV listing")

    def test_a_source_link_may_name_its_publisher_and_its_address_is_still_compared(self):
        """D-23: v2 writes "Source: Bravo" where v1 wrote "Source". Only that wording is the same; the address never is touched."""
        self.assertEqual(say("coming[1]/radar[1]/src", "Source: Bravo"), "Source")
        self.assertEqual(say("coming[1]/radar[1]/src", "Source"), "Source")
        self.assertEqual(say("about[1]/source[1]/src", "Bravo: Winter 2026 schedule"), "Bravo: Winter 2026 schedule")
        self.assertEqual(say("coming[1]/radar[1]/text", "Source: Bravo"), "Source: Bravo")
        self.assertEqual(say("coming[1]/radar[1]/src@", "https://www.bravotv.com/a"), "https://www.bravotv.com/a")

    def test_each_rewording_is_listed_and_holds_for_its_own_field_only(self):
        for field, pairs in page_facts.SAME.items():
            for mine, theirs in pairs.items():
                for old in theirs:
                    with self.subTest(field=field, old=old):
                        self.assertEqual(say("x/" + field, old), say("x/" + field, mine))
        self.assertEqual(say("x/guests", "Guests TBA"), "Guests not announced yet")
        self.assertEqual(say("x/title", "Guests TBA"), "Guests TBA", "the same words in another field are left alone")
        self.assertEqual(say("x/guests", "Guests TBA soon"), "Guests TBA soon", "only a whole value is reworded")

    def test_when_a_peacock_drop_lands_reads_the_same_in_both_views(self):
        self.assertEqual(say("x/pk", "Peacock · Thu 6 AM"), say("x/pk", "Drops Thu 6 AM"))
        self.assertNotEqual(say("x/pk", "Peacock · Thu 6 AM"), say("x/pk", "Peacock · Fri 6 AM"))

    def test_an_address_is_never_reworded(self):
        for url in ("https://example.com/Guests TBA", "https://www.peacocktv.com/9:00 PM ET", "✓ /x"):
            self.assertEqual(say("x/pk@", url), url)

    def test_airs_and_aired(self):
        self.assertEqual(say("x/aired", "Airs on Bravo Dec 9"), say("x/aired", "Aired on Bravo Dec 9"))
        self.assertNotEqual(say("x/aired", "Airs on Bravo Dec 9"), say("x/aired", "Aired on Bravo Dec 10"))


class Differences(unittest.TestCase):
    A = [("d/ep[1]/show", "RHONY"), ("d/ep[1]/time", "9:00 PM"), ("d/ep[1]/pk@", "https://p/x")]

    def test_the_same_facts_in_another_order_are_the_same(self):
        self.assertEqual(facts.differences(self.A, list(reversed(self.A))), [])

    def test_a_wrong_time_is_named_from_both_sides(self):
        b = [(p, "8:00 PM" if p.endswith("time") else v) for p, v in self.A]
        self.assertEqual(facts.differences(self.A, b), ["only main says d/ep[1]/time = '9:00 PM'", "only v2 says d/ep[1]/time = '8:00 PM'"])

    def test_a_missing_fact_and_an_extra_one(self):
        self.assertEqual(facts.differences(self.A, self.A[:2]), ["only main says d/ep[1]/pk@ = 'https://p/x'"])
        self.assertEqual(facts.differences(self.A[:2], self.A), ["only v2 says d/ep[1]/pk@ = 'https://p/x'"])

    def test_a_fact_said_twice_is_not_the_same_as_once(self):
        self.assertEqual(facts.differences(self.A, self.A + self.A[:1]), ["only v2 says d/ep[1]/show = 'RHONY'"])

    def test_a_page_the_reader_cannot_read_is_a_failure_not_a_pass(self):
        got = facts.compare_pages("<main><p>nothing</p></main>", PAGE)
        self.assertEqual(len(got), 1)
        self.assertIn("main's page could not be read", got[0])
        self.assertIn("nothing was compared", got[0])

    def test_a_v2_page_that_states_almost_nothing_is_a_failure_not_a_pass(self):
        """Main's side needs a real build of main (tests/test_parity.py). Here: the count that guards both sides."""
        few = tagged('<div data-facts="ep"><b data-fact="show">RHONY</b></div>')
        self.assertLess(len(few), 40)
        self.assertGreater(len(tagged(PAGE)), 40)


class Audits(unittest.TestCase):
    def test_a_fact_v2_shows_without_a_tag_is_caught(self):
        # the season pill and the episode title are two looks of one fact (Afterglow step 2): without the tag, both are caught
        page = PAGE.replace('<span class="s" data-fact="desc"><span class="sp">S16 E13</span>', '<span class="s"><span class="sp">S16 E13</span>', 1)
        self.assertNotEqual(page, PAGE)
        got = facts.untagged(page)
        self.assertEqual(len(got), 2)
        self.assertIn("'S16 E13'", got[0])
        self.assertIn("'Good Vibes Only'", got[1])
        for line in got:
            self.assertIn("no data-fact tag", line)

    def test_new_words_on_the_page_are_caught(self):
        page = PAGE.replace('<div class="acts">', '<p>Moved to 10:00 PM</p><div class="acts">', 1)
        self.assertTrue(any("Moved to 10:00 PM" in x for x in facts.untagged(page)))

    def test_a_page_with_no_main_is_said_plainly(self):
        self.assertEqual(facts.untagged("<p>x</p>"), ["v2's page has no <main>"])

    def test_links_are_every_address_but_jumps_within_the_page(self):
        got = facts.links('<a href="/rhony">a</a><a href="#week">b</a><a href="https://x.test/">c</a><a>d</a>')
        self.assertEqual(got, {"/rhony", "https://x.test/"})

    def test_every_link_v2_adds_has_its_reason_written_down(self):
        for url, why in facts.V2_ONLY_LINKS.items():
            self.assertTrue(len(why) > 20, url)
        self.assertEqual(sorted(facts.V2_ONLY_LINKS), ["/", "/extras/iconic/", "https://creativecommons.org/licenses/by-sa/4.0/"])   # D-44 added the menu's Iconic link

    def test_only_the_three_kinds_of_card_may_add_a_link_and_only_to_the_sites_own_pages(self):
        """D-42. Everything else a card says, and a link main's card has as well, is still compared."""
        ok = [("coming[1]/radar[1]/title@", "/extras/watch/rhobh/"), ("coming[1]/reunion[2]/title@", "/rhoslc"), ("notes[1]/aftershow[1]/title@", "/southern-charm"), ("coming[1]/radar[6]/title@", "/holiday-schedule")]
        self.assertEqual(facts.card_links([], ok), ok)
        self.assertEqual(facts.card_links([("coming[1]/reunion[2]/title@", "/rhony")], ok[1:2]), [], "main has a link there: the two are compared")
        for other in (("coming[1]/radar[1]/title", "RHOBH S16"), ("coming[1]/radar[1]/source@", "/rhoslc"), ("coming[1]/premiere[1]/title@", "/rhoslc"), ("coming[1]/event[1]/title@", "/rhoslc"),
                      ("week[1]/day[2026-12-08]/ep[1]/title@", "/rhoslc"), ("coming[1]/radar[1]/title@", "https://example.com/"), ("coming[1]/radar[1]/title@", "/extras/watch/rhobh/season-16/"), ("coming[1]/radar[1]/title@", None)):
            self.assertEqual(facts.card_links([], [other]), [], other)

    def test_the_peacock_buttons_on_earlier_wwhl_nights(self):
        """D-43: main's earlier nights have no button. v2's is let through only there, with those words, to WWHL's own page."""
        home = "https://www.peacocktv.com/watch-online/tv/watch-what-happens-live-with-andy-cohen/1"
        theirs = [("earlier[1]/ep[1]/title", "Gail Simmons & Austen Kroll"), ("earlier[1]/gaplink@", home), ("nights[1]/ep[1]/title", "Someone")]
        ok = [("earlier[1]/ep[1]/pk", "Watch on Peacock"), ("earlier[1]/ep[1]/pk@", home)]
        self.assertEqual(facts.wwhl_links(theirs, theirs + ok), ok)
        for what, fact in (("another page", ("earlier[1]/ep[1]/pk@", home + "/seasons/9")), ("other words", ("earlier[1]/ep[1]/pk", "Peacock · Thu 6 AM")),
                           ("another list", ("nights[1]/ep[1]/pk@", home)), ("a night main does not list", ("earlier[1]/ep[2]/pk@", home)),
                           ("another show's season list", ("season[1]/ep[1]/pk@", home))):
            self.assertEqual(facts.wwhl_links(theirs, [fact]), [], what)
        self.assertEqual(facts.wwhl_links(theirs + ok, ok), [], "once main has the button too, the two are compared")
        self.assertEqual(facts.wwhl_links(theirs[:1], ok), [], "main gives no Peacock page to hold it to")


class TheHead(unittest.TestCase):
    def differs(self, change):
        other = change(PAGE)
        self.assertNotEqual(other, PAGE, "the change did not apply")
        return facts.head_differences(PAGE, other)

    def test_the_same_head_has_no_differences(self):
        self.assertEqual(facts.head_differences(PAGE, PAGE), [])

    def test_what_is_read(self):
        h = facts.head(PAGE)
        self.assertEqual(h["title"], ["Bravo TV Schedule Tonight & This Week · Clubhouse Tonight"])
        self.assertEqual(h["html lang"], ["en"])
        self.assertEqual(h["link canonical"], ["https://clubhousetonight.com/"])
        self.assertEqual(h["meta og:image"], ["https://clubhousetonight.com/og.jpg?v=3"])
        self.assertEqual(len(h["json-ld"]), 1)

    def test_a_changed_title(self):
        got = self.differs(lambda p: p.replace("<title>Bravo TV Schedule Tonight", "<title>Bravo Tonight", 1))
        self.assertEqual(len(got), 1)
        self.assertIn("<title> differs", got[0])

    def test_a_tag_that_went_missing(self):
        got = self.differs(lambda p: re.sub(r'<meta name="msvalidate\.01"[^>]*>', "", p, count=1))
        self.assertEqual(len(got), 1)
        self.assertIn("main has <meta msvalidate.01>", got[0])
        self.assertIn("v2 has none", got[0])

    def test_a_tag_nobody_agreed_to(self):
        got = self.differs(lambda p: p.replace("</head>", '<meta name="keywords" content="bravo"></head>', 1))
        self.assertEqual(len(got), 1)
        self.assertIn("v2 adds <meta keywords>", got[0])

    def test_structured_data_is_compared_as_data_not_as_text(self):
        spaced = PAGE.replace('{"@context":"https://schema.org",', '{ "@context" : "https://schema.org" ,', 1)
        self.assertNotEqual(spaced, PAGE)
        self.assertEqual(facts.head_differences(PAGE, spaced), [])
        got = self.differs(lambda p: p.replace('"alternateName":"ClubhouseTonight"', '"alternateName":"Clubhouse"', 1))
        self.assertEqual(len(got), 1)
        self.assertIn("<json-ld> differs", got[0])

    def test_only_three_kinds_of_tag_may_differ_by_design(self):
        self.assertEqual(sorted(facts.HEAD_BY_DESIGN), ["link stylesheet", "meta color-scheme", "meta theme-color"])
        self.assertEqual(self.differs(lambda p: p.replace('content="light dark"', 'content="dark"', 1)), [])

    def test_a_head_that_cannot_be_read_is_a_failure(self):
        self.assertEqual(facts.head_differences("<p>x</p>", PAGE), ["the page's <head> could not be read (no title found)"])



class LongTitles(unittest.TestCase):
    """Until PR 133 (Dec 14, 2026) main had no title limit and v2 had one (N02). Where main's show-page title in the old
    wording is too long, parity asks v2 for the short form, and for nothing else. Since PR 133 main keeps its titles to 62
    characters itself, so both sides build the same title."""
    PAGE = '<head><title>%s Next New Episode, Time &amp; Peacock</title><script type="application/ld+json">{"@type": "WebPage", "name": "%s Next New Episode, Time & Peacock"}</script></head>'

    def pages(self, lead, short):
        return self.PAGE % (lead, lead), (self.PAGE % (lead, lead)).replace(lead + " Next New Episode, Time &amp; Peacock", short.replace("&", "&amp;")) \
            .replace(lead + " Next New Episode, Time & Peacock", short)

    def test_an_old_long_title_gets_the_old_short_form(self):
        for show, lead, short in (("Below Deck Down Under", " Tonight:", "Below Deck Down Under Tonight: Next Episode, Time & Peacock"),
                                  ("Ladies of London: The New Reign", " –", "Ladies of London: The New Reign – Next Episode, Time & Peacock"),
                                  ("Vanderpump Rules: Lisa Las Vegas", " –", "Vanderpump Rules: Lisa Las Vegas – Next Episode & Peacock")):
            a, b = self.pages(show + lead, short)
            self.assertNotEqual(a, b)
            self.assertEqual(facts.head_differences(facts.with_short_title(a), b), [], show)
            self.assertEqual(len(facts.head_differences(facts.with_short_title(a), a)), 2, f"{show}: the long title on v2 must be reported, in the title and the JSON-LD")

    def test_main_and_v2_now_build_the_same_title(self):
        """PR 133: the show pages' titles fit on main too, so parity has nothing to shorten."""
        for show in ("Below Deck Down Under", "Ladies of London: The New Reign", "Vanderpump Rules: Lisa Las Vegas", "RHONY", "Southern Charm"):
            title = showpages.page_title(show)
            self.assertLessEqual(len(title), 62, show)
            page = '<head><title>%s</title><script type="application/ld+json">{"@type": "WebPage", "name": "%s"}</script></head>' % (title.replace("&", "&amp;"), title)
            self.assertEqual(facts.with_short_title(page), page, show)

    def test_a_title_that_fits_is_left_alone(self):
        for lead in ("RHONY Tonight:", "Southern Hospitality Tonight:"):   # 47 characters, and 62 exactly
            a = self.PAGE % (lead, lead)
            self.assertEqual(facts.with_short_title(a), a)
        self.assertEqual(facts.with_short_title(PAGE), PAGE)


if __name__ == "__main__":
    unittest.main()
