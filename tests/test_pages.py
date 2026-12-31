"""The utility pages as v2 builds them: /about, /me, /widget, /developers, the 404 page and /beta/slc-receipts/
(PLAN section 8, Phase 3B).

Three things are held here, all against one real v2 build of the Dec 8 fixture day at 3:00 PM ET (never today's data):

1. The rules. N15 (the contact form) and N23 (the code on /widget is widget.js) are new in this phase; N06, N07, N08
   and N16 were extended to these pages. Each is made to fail on purpose, once per thing it guards, and the message it
   gives is checked by pattern.
2. The builder. src/build/pages.js fills six templates: it escapes what it is given, hides every beta entry after the
   first stage, and stops when a page cannot be drawn.
3. The browser. Each page is opened in headless Chrome. The last four of the site's 19 events fire, with v1's
   details: tiktok_click and contact_sent on /about, widget_copy on /widget, feed_click on /developers. /about shows
   its "sent" state at /about?sent=1#contact; /me switches the stored opt-out and sends nothing; the beta page shows
   the right entries at every ?through= stage. Umami is never loaded: a stand-in collects the calls, and every host
   name answers from this machine.

That v2's pages say what main's say is parity's job (tests/parity/run.py, proved in tests/test_parity.py).
The browser tests need headless Chrome; without one they are skipped (the CI workflow has one).
"""
import contextlib
import gzip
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
from src.checks import dom, output  # noqa: E402

DAY = os.path.join(ROOT, "tests", "fixtures", "day-dec08")
NOW = "2026-12-08T15:00:00-05:00"
HAVE_CHROME = draw.browser() is not None
PUBLIC = ["premieres.html", "about.html", "widget.html", "developers.html"]
UNLISTED = ["me.html", "404.html", "beta/slc-receipts/index.html"]
PREMIERE = {"updated": "2026-12-08", "dated": [], "waiting": [], "recent": [], "year": 2027}   # an empty /premieres (tests/test_premieres.py tests the full one)
BETA = "beta/slc-receipts/index.html"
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
    S["tmp"] = tempfile.mkdtemp(prefix="ct-pages-")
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
    if len(PROOF) < 25:
        return   # only write the table from a full run
    os.makedirs(os.path.join(ROOT, ".parity"), exist_ok=True)
    cell = lambda x: str(x).replace("|", "¦")
    with open(os.path.join(ROOT, ".parity", "proof-utility-pages.md"), "w", encoding="utf-8") as f:
        f.write("# /about, /me, /widget, /developers, 404 and the beta page: each rule failing on purpose (Phase 3B)\n\n"
                "The Dec 8 fixture day at 3:00 PM ET. Made by tests/test_pages.py.\n\n| Rule | What was broken on purpose | What the check said |\n|---|---|---|\n"
                + "\n".join(f"| {r} | {cell(w)} | `{cell(s)}` |" for r, w, s in PROOF) + "\n")
        if TAPPED:
            f.write("\n## What the pages sent, in a browser (check N08)\n\n| Page | What was done | What the page sent |\n|---|---|---|\n" + "\n".join(TAPPED) + "\n")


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


# ------------------------------------------------------------------------------------------------------ as built
class Starting(Site):
    def test_the_seven_pages_are_v2s_and_the_checks_know_which_are_kept_out_of_search(self):
        self.assertEqual(output.MIGRATED[3:7], PUBLIC)   # the Extras pages follow them since Phase 4A
        self.assertEqual(output.UNLISTED, UNLISTED)
        self.assertEqual(sorted(output.UTILITY), sorted(PUBLIC + UNLISTED))
        mine = output.migrated(self.site)
        for f in PUBLIC + UNLISTED:
            self.assertIn(f, mine)
            self.assertTrue(os.path.isfile(os.path.join(self.site, f)), f)
            self.assertNotIn(f, dict(output.show_pages(self.site)), f"{f} is not a show's schedule")

    def test_v1s_two_templates_are_gone_and_their_addresses_still_answer_404(self):
        for f in ("widget.tpl.html", "developers.tpl.html"):
            self.assertFalse(os.path.exists(os.path.join(self.site, f)), f)
            self.assertIn(f'from = "/{f}"', self.page("netlify.toml"))

    def test_every_rule_passes_to_begin_with(self):
        for rule in (output.share_tags, output.analytics, output.events, output.contact_form, output.widget_code, output.noindex, output.nosnippet,
                     output.sw_handover, output.own_hosts_only, output.no_cookies, output.js_syntax):
            self.assertEqual(rule(self.site), [], rule.__name__)

    def test_each_page_is_under_12000_bytes_and_its_title_is_v1s(self):
        titles = {"premieres.html": "Bravo Premiere Dates 2027: Every New Season", "about.html": "About & Contact · Clubhouse Tonight", "widget.html": "Bravo Schedule iPhone Widget · Clubhouse Tonight",
                  "developers.html": "Free Bravo Schedule API (JSON) · Clubhouse Tonight", "me.html": "Is this me? · Clubhouse Tonight",
                  "404.html": "Not found · Clubhouse Tonight", BETA: "The Receipts · Salt Lake City | Clubhouse Tonight"}
        self.assertEqual([m[-1] for m in output.sizes(self.site) + output.titles(self.site) if m[1] in titles], [])
        for f, title in titles.items():
            raw = self.page(f)
            size = len(gzip.compress(raw.encode(), 9))
            self.assertLessEqual(size, output.PAGE_BUDGET, f)
            # /widget grew by its preview of the two widgets on Dec 26, 2026 (D-51): about 1,200 bytes on this fixture day
            self.assertLess(size, 10000 if f == "widget.html" else 8000, f"{f} is {size} bytes compressed: well inside its budget when this was written, so look at what grew")
            self.assertEqual(output.TITLE.search(raw).group(1).replace("&amp;", "&"), title, f)
            self.assertEqual(raw.count("<title>"), 1, f)
            self.assertLessEqual(len(title), output.TITLE_MAX, f)

    def test_each_page_is_one_h1_and_its_headings_never_skip_a_level(self):
        for f in PUBLIC + UNLISTED:
            levels = [int(n) for n in re.findall(r"<h([1-6])\b", self.page(f))]
            self.assertEqual(levels.count(1), 1, f)
            self.assertEqual(levels[0], 1, f)
            for a, b in zip(levels, levels[1:]):
                self.assertLessEqual(b, a + 1, f"{f}: an h{b} follows an h{a}")

    def test_every_page_has_the_shared_bar_footer_and_stylesheet(self):
        build = self.page("version.txt").strip()
        for f in PUBLIC + UNLISTED:
            raw = self.page(f)
            self.assertIn(f'<html lang="en" data-build="{build}">', raw, f)
            self.assertEqual(raw.count(f'<link rel="stylesheet" href="/assets/site.css?v={build}">'), 1, f)
            self.assertEqual(raw.count('<header class="bar">'), 1, f)
            self.assertEqual(raw.count('<footer class="foot" data-nosnippet>'), 1, f)
            self.assertIn('<a class="skip" href="#main">Skip to content</a>', raw, f)
            self.assertIn('<main id="main">', raw, f)
            self.assertNotIn("{{", raw, f"{f}: every slot of the template is filled")
            self.assertNotIn("<!--", raw, f"{f}: the template's notes stay in the source")
            self.assertNotIn("Brent Unkrich", raw.split("<footer", 1)[1], f"{f}: no personal credit in the footer (CLAUDE.md, attribution)")
        # Afterglow step 4, in the one menu since D-44: the side of the site a page belongs to is marked "true"; "page" is the page itself
        self.assertIn('<a href="/extras/" style="--i:7" aria-current="true">All Extras</a>', self.page(BETA), "the beta page sits under Extras")
        self.assertIn('<a href="/" style="--i:0" aria-current="true">Tonight</a>', self.page("about.html"))
        self.assertIn('<a href="/about" style="--i:16" aria-current="page">About</a>', self.page("about.html"))

    def test_the_public_three_load_the_site_script_and_the_other_three_load_no_script_file(self):
        build = self.page("version.txt").strip()
        for f in PUBLIC:
            self.assertEqual(re.findall(r'<script[^>]*\bsrc="([^"]+)"', self.page(f)), [f"/assets/site.js?v={build}"], f)
        for f in UNLISTED:
            raw = self.page(f)
            self.assertEqual(re.findall(r"<script[^>]*\bsrc=", raw), [], f)
            for word in ("cloudflareinsights", "cloud.umami.is/script", output.CF_TOKEN, output.UMAMI_ID, "ctTrack", "data-website-id", "speculationrules"):
                self.assertNotIn(word, raw, f)

    def test_the_404_page_works_from_any_folder(self):
        """Netlify serves it for a missing page at any depth, so nothing in it may be a relative address."""
        raw = self.page("404.html")
        for u in re.findall(r'(?:href|src)="([^"]*)"', raw):
            self.assertRegex(u, r"^(?:/|#|https://)", u)
        self.assertEqual(output.loads(raw) and [u for u in output.loads(raw) if not u.startswith("/")], [])

    def test_the_sitemap_and_the_worker_list_the_public_three_only(self):
        sitemap, sw = self.page("sitemap.xml"), self.page("sw.js")
        for slug in ("about", "widget", "developers"):
            self.assertIn(f"<loc>https://clubhousetonight.com/{slug}</loc>", sitemap)
            self.assertIn(f'"/{slug}"', sw)
        for word in ("/me<", "404", "beta", "slc-receipts"):
            self.assertNotIn(word, sitemap)
        for word in ('"/me"', "beta", "404.html"):
            self.assertNotIn(word, sw)
        self.assertEqual(output.sitemap(self.site), [])

    def test_the_words_brent_has_not_ruled_on_are_still_v1s(self):
        """DESIGN.md section 10 leaves the thank-you note's wording to Brent. Until he says, it is v1's."""
        self.assertIn('<div class="ok" role="status">Thanks, your message was sent! 💌</div>', self.page("about.html"))

    def test_the_privacy_list_says_where_a_message_goes(self):
        """Main's PR 123 (Dec 14, 2026): a message is stored by Netlify and copied to Discord, so "only to Brent" was not true."""
        about = self.page("about.html")
        self.assertIn("<li>Messages sent through the form are stored by the site's host, Netlify, and copied to a private Discord channel that only "
                      "the site's creator can see. They are used only to reply or fix the site. Messages are kept until you ask us to delete them. "
                      "To delete yours, send a request through the same form.</li>", about)
        self.assertNotIn("go only to Brent", about)


    def test_every_page_in_the_sitemap_links_the_png_icon(self):
        """Main's PR 123: the 192 px PNG stands next to the SVG, for anything that cannot read an SVG icon."""
        pages = re.findall(r"<loc>https://clubhousetonight\.com(/[^<]*)</loc>", read(os.path.join(self.site, "sitemap.xml")))
        pages = [p for p in pages if not p.endswith(".md")]
        self.assertGreater(len(pages), 30)
        for p in pages:
            f = "index.html" if p == "/" else p[1:] + "index.html" if p.endswith("/") else p[1:] + ".html"
            self.assertEqual(self.page(f).count('<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">'), 1, f)
        with open(os.path.join(ROOT, "icon-192.png"), "rb") as png:
            self.assertEqual(png.read(24)[16:], bytes([0, 0, 0, 192, 0, 0, 0, 192]), "icon-192.png is not 192 x 192")


# ------------------------------------------------------------------------------------------------ N15 the contact form
FORM_OPEN = '<form name="contact" method="POST" action="/about?sent=1#contact" data-netlify="true" netlify-honeypot="company">'


class N15ContactForm(Site):
    def n15(self, what, change, want):
        with self.changed("about.html", change):
            self.says("N15", what, output.contact_form(self.site), want)

    def test_the_form_is_v1s_markup_byte_for_byte(self):
        """The frozen copy is the form as main's about.html had it when Phase 3B was built. Parity compares the live two."""
        form = re.search(r"<form\b.*?</form>", self.page("about.html"), re.S).group(0)
        self.assertEqual(form, FORM_OPEN + """
      <input type="hidden" name="form-name" value="contact">
      <p class="hp"><label>Don't fill this in <input name="company" tabindex="-1" autocomplete="off"></label></p>
      <div class="row">
        <label>Name (optional)<input name="name" autocomplete="name"></label>
        <label>Email (optional, for a reply)<input name="email" type="email" autocomplete="email"></label>
      </div>
      <label>What's it about?
        <select name="topic"><option>Schedule fix</option><option>Show or feature request</option><option>Idea or feedback</option><option>Something else</option></select>
      </label>
      <label>Message<textarea name="message" required maxlength="3000"></textarea></label>
      <button type="submit">Send</button>
    </form>""")
        self.assertEqual(read(os.path.join(ROOT, "src", "pages", "about.html")).count(form), 1, "the form is plain markup in the template, where Netlify finds it")

    def test_its_name(self):
        self.n15("The form was renamed", self.swap('<form name="contact"', '<form name="feedback"'), r"^N15 about\.html: the form's name must be 'contact', found 'feedback'$")

    def test_its_action(self):
        self.n15("The form's action lost ?sent=1", self.swap('action="/about?sent=1#contact"', 'action="/about#contact"'),
                 r"^N15 about\.html: the form's action must be '/about\?sent=1#contact', found '/about#contact'$")

    def test_its_method(self):
        self.n15("The form is sent with GET", self.swap('method="POST"', 'method="GET"'), r"^N15 about\.html: the form must be sent with POST, found method='GET'$")

    def test_data_netlify(self):
        self.n15("The form lost data-netlify", self.swap(' data-netlify="true"', ""), r"^N15 about\.html: the form lost data-netlify=\"true\", so Netlify no longer collects it$")

    def test_the_honeypot_attribute(self):
        self.n15("The form lost netlify-honeypot", self.swap(' netlify-honeypot="company"', ""), r"^N15 about\.html: the form's honeypot must be the field 'company' \(netlify-honeypot\), found None$")

    def test_the_honeypot_field(self):
        self.n15("The honeypot field was renamed", self.swap('<input name="company"', '<input name="website"'), r"^N15 about\.html: the form must hold one <input name=\"company\">, found none$")
        self.n15("The honeypot field can be reached with Tab", self.swap(' tabindex="-1"', ""), r"^N15 about\.html: the honeypot field must keep tabindex=\"-1\"")
        self.n15("The honeypot's wrapper lost its class", self.swap('<p class="hp">', "<p>"), r"^N15 about\.html: the honeypot field left its hidden wrapper")
        self.n15("No style hides the honeypot", self.swap(".hp{position:absolute;left:-9999px;visibility:hidden}", ""), r"^N15 about\.html: no style hides the honeypot's wrapper \(\.hp\)")

    def test_the_hidden_form_name(self):
        self.n15("The hidden form-name field is gone", self.swap('<input type="hidden" name="form-name" value="contact">', ""), r"^N15 about\.html: the form must hold one <input name=\"form-name\">, found none$")
        self.n15("The hidden form-name names another form", self.swap('name="form-name" value="contact"', 'name="form-name" value="hello"'),
                 r"^N15 about\.html: the hidden form-name field must be type=\"hidden\" value=\"contact\", found type='hidden' value='hello'$")
        self.n15("The form-name field is no longer hidden", self.swap('<input type="hidden" name="form-name"', '<input type="text" name="form-name"'), r"^N15 about\.html: the hidden form-name field must be type=\"hidden\"")

    def test_its_fields(self):
        self.n15("The message box was renamed", self.swap('<textarea name="message"', '<textarea name="body"'), r"^N15 about\.html: the form must hold one <textarea name=\"message\">, found none$")
        self.n15("The topic became a text box", self.swap('<select name="topic">', '<input name="topic"><select>'), r"^N15 about\.html: the form must hold one <select name=\"topic\">, found \['input'\]$")
        self.n15("A field Netlify never heard of", self.swap('<button type="submit">', '<input name="phone"><button type="submit">'), r"^N15 about\.html: the form has a field Netlify was never told about: 'phone'$")
        self.n15("The message is no longer required", self.swap(' required maxlength="3000"', ' maxlength="3000"'), r"^N15 about\.html: the message box is no longer required")
        self.n15("The Send button is gone", self.swap('<button type="submit">Send</button>', ""), r"^N15 about\.html: the form has no Send button$")

    def test_one_form_and_only_one(self):
        self.n15("The form is gone", lambda s: re.sub(r"<form\b.*?</form>", "", s, flags=re.S), r"^N15 about\.html: the page must hold exactly one form, the contact form; found 0$")
        self.n15("A second form", self.swap("</main>", '<form name="x"></form></main>'), r"^N15 about\.html: the page must hold exactly one form, the contact form; found 2$")

    def test_the_sent_state(self):
        self.n15("The Contact section lost its id", self.swap('<section class="pad card prose" id="contact">', '<section class="pad card prose">'),
                 r"^N15 about\.html: the form must sit in the section with id=\"contact\", where /about\?sent=1#contact lands$")
        self.n15("The thank-you note is gone", lambda s: re.sub(r'\s*<div class="ok" role="status">.*?</div>', "", s), r"^N15 about\.html: the thank-you note shown after sending .* is gone or empty$")
        self.n15("No script shows the sent state", self.swap('classList.add("sent")', 'classList.add("done")'), r"^N15 about\.html: no script shows the 'sent' state for /about\?sent=1#contact any more$")
        self.n15("No style shows the note once sent", self.swap(".sent #contact .ok{display:block}", ""), r"^N15 about\.html: the styles for the 'sent' state \(show the note, hide the form\) are gone$")

    def test_a_missing_page(self):
        full = os.path.join(self.site, "about.html")
        os.rename(full, full + ".away")
        try:
            self.says("N15", "about.html is missing", output.contact_form(self.site), r"^N15 about\.html: the page with the contact form is missing$")
        finally:
            os.rename(full + ".away", full)

    def test_the_build_runs_it(self):
        with self.changed("about.html", self.swap('<form name="contact"', '<form name="feedback"')):
            self.assertIn("N15 about.html: the form's name must be 'contact', found 'feedback'", output.run(self.site, self.site))


# -------------------------------------------------------------------------------------- N23 the code on /widget
class N23WidgetCode(Site):
    def test_the_box_holds_widget_js_and_widget_js_is_the_repos(self):
        code = read(os.path.join(ROOT, "widget.js"))
        self.assertEqual(self.page("widget.js"), code)
        box = output.WIDGET_BOX.findall(self.page("widget.html"))
        self.assertEqual(len(box), 1)
        import html
        self.assertEqual(html.unescape(box[0]), code)
        self.assertGreater(len(code), 5000)

    def test_one_character_off(self):
        with self.changed("widget.html", self.swap("const FEED = ", "const  FEED = ")):
            self.says("N23", "One space added to the code in the box on /widget", output.widget_code(self.site),
                      r"^N23 widget\.html: the code in the box is not widget\.js \(the box holds [\d,]+ characters, the file [\d,]+; they part at character \d+")

    def test_widget_js_changed_and_the_page_did_not(self):
        with self.changed("widget.js", lambda s: s + "\n// new line\n"):
            self.says("N23", "widget.js changed and the page was not rebuilt", output.widget_code(self.site), r"^N23 widget\.html: the code in the box is not widget\.js")

    def test_no_box_or_two(self):
        with self.changed("widget.html", lambda s: re.sub(r"<textarea\b.*?</textarea>", "", s, flags=re.S)):
            self.says("N23", "The code box is gone", output.widget_code(self.site), r"^N23 widget\.html: the page must hold one code box \(<textarea id=\"src\">\), found 0$")

    def test_a_box_that_can_be_typed_in(self):
        with self.changed("widget.html", self.swap('aria-label="Scriptable widget code" readonly>', 'aria-label="Scriptable widget code">')):
            self.says("N23", "The code box is no longer read-only", output.widget_code(self.site), r"^N23 widget\.html: the code box is no longer read-only")

    def test_the_build_runs_it(self):
        with self.changed("widget.html", self.swap("const FEED = ", "const  FEED = ")):
            self.assertTrue([m for m in output.run(self.site, self.site) if m.startswith("N23 widget.html")])


# ------------------------------------------------------------------------------------- N06, N07, N08, N16 on these pages
class N06ShareTags(Site):
    def test_each_share_tag_on_the_public_three(self):
        for f, slug in (("about.html", "about"), ("widget.html", "widget"), ("developers.html", "developers")):
            for what, old, want in (
                    ("lost og:site_name", '<meta property="og:site_name" content="Clubhouse Tonight">', r"og:site_name must be 'Clubhouse Tonight' \(once\), found none$"),
                    ("shares another picture", "og.jpg?v=3", r"og:image must be 'https://clubhousetonight\.com/og\.jpg\?v=3' \(once\), found \['https://clubhousetonight\.com/og\.jpg\?v=4'\]$"),
                    ("lost twitter:card", '<meta name="twitter:card" content="summary_large_image">', r"the page has no twitter:card tag"),
                    ("gives another canonical", f'<link rel="canonical" href="https://clubhousetonight.com/{slug}">', r"the canonical address must be https://clubhousetonight\.com/%s \(once\), found none$" % slug)):
                with self.changed(f, self.swap(old, "og.jpg?v=4" if old == "og.jpg?v=3" else "")):
                    self.says("N06", f"/{slug} {what}", output.share_tags(self.site), r"^N06 %s: %s" % (re.escape(f), want))

    def test_the_other_three_carry_no_share_tags_and_n06_leaves_them_be(self):
        for f in UNLISTED:
            raw = self.page(f)
            for word in ("og:", "twitter:card", 'rel="canonical"', 'name="description"'):
                self.assertNotIn(word, raw, f)
        self.assertEqual(output.share_tags(self.site), [])
        self.assertTrue(output.share_tags(self.site, only=["me.html"]), "asked about /me directly, N06 would complain: it is left out on purpose (PLAN 2.7.9)")


class N07Analytics(Site):
    def test_a_public_page_that_no_longer_loads_the_shared_script(self):
        for f in PUBLIC:
            with self.changed(f, lambda s: re.sub(r'<script src="/assets/site\.js\?v=[0-9a-f]+" defer></script>\n', "", s, count=1)):
                said = output.analytics(self.site)
                self.says("N07", f"/{f[:-5]} no longer loads the shared script that adds the two analytics", said, r"^N07 %s: the page's scripts no longer load Cloudflare Web Analytics$" % re.escape(f))
                self.assertIn(f"N07 {f}: the page's scripts no longer load Umami", said)

    def test_a_page_kept_out_of_the_stats_that_starts_loading_them(self):
        build = self.page("version.txt").strip()
        for f in UNLISTED:
            with self.changed(f, self.swap("</head>", f'<script src="/assets/site.js?v={build}" defer></script></head>')):
                said = output.analytics(self.site)
                self.says("N07", f"{f} loads the shared script, and with it the analytics", said, r"^N07 %s: this page is kept out of the stats on purpose, and its scripts now load Cloudflare Web Analytics$" % re.escape(f))
                self.assertIn(f"N07 {f}: this page is kept out of the stats on purpose, and its scripts now load Umami", said)

    def test_me_must_still_set_the_opt_out(self):
        self.assertIn('var K = "umami.disabled"', self.page("me.html"))
        with self.changed("me.html", self.swap("localStorage.setItem(K", "localStorage.set(K")):
            self.says("N07", "/me no longer stores the opt-out", output.analytics(self.site), r"^N07 me\.html: /me no longer sets umami\.disabled, so it cannot turn the owner's own visits off$")
        with self.changed("me.html", self.swap('"umami.disabled"', '"ct.disabled"')):
            self.says("N07", "/me stores its switch under another name", output.analytics(self.site), r"^N07 me\.html: /me no longer sets umami\.disabled")

    def test_the_public_three_hold_no_analytics_code_of_their_own(self):
        for f in PUBLIC:
            for word in (output.CF_TOKEN, output.UMAMI_ID, "cloudflareinsights", "umami"):
                self.assertNotIn(word, self.page(f), f)


class N08Events(Site):
    def test_the_tiktok_link(self):
        """Dec 28, 2026: the TikTok link is off /about for now. One put back without data-track is still caught."""
        with self.changed("about.html", self.swap("<h2>Who made it</h2>", '<h2>Who made it</h2><a href="https://www.tiktok.com/@example">TikTok</a>')):
            self.says("N08", "A TikTok link on /about without data-track", output.events(self.site), r"^N08 about\.html: a TikTok link no longer reports the event tiktok_click$")

    def test_a_feed_link(self):
        with self.changed("developers.html", self.swap('<a href="/history.json" data-track="feed_click">', '<a href="/history.json">')):
            self.says("N08", "The link to /history.json on /developers lost data-track", output.events(self.site), r"^N08 developers\.html: the link to /history\.json no longer reports the event feed_click$")
        with self.changed("developers.html", self.swap('.md" data-track="feed_click">', '.md">')):
            self.says("N08", "A weekly Markdown link on /developers lost data-track", output.events(self.site), r"^N08 developers\.html: the link to /weekly\S*\.md no longer reports the event feed_click$")

    def test_scripts_that_no_longer_report_the_four(self):
        with self.changed("about.html", self.swap('"contact_sent"', '"sent"')):
            self.says("N08", "/about's script no longer reports contact_sent", output.events(self.site), r"^N08 about\.html: no script the page runs reports the event contact_sent$")
        with self.changed("widget.html", self.swap('"widget_copy"', '"copy"')):
            self.says("N08", "/widget's script no longer reports widget_copy", output.events(self.site), r"^N08 widget\.html: no script the page runs reports the event widget_copy$")
        with self.changed("assets/site.js", self.swap("tiktok_click:", "tiktok:")):
            self.says("N08", "The shared script no longer knows tiktok_click", output.events(self.site), r"^N08 about\.html: no script the page runs reports the event tiktok_click$")
        with self.changed("assets/site.js", self.swap("feed_click:", "feed:")):
            self.says("N08", "The shared script no longer knows feed_click", output.events(self.site), r"^N08 developers\.html: no script the page runs reports the event feed_click$")

    def test_an_event_name_nobody_reads(self):
        with self.changed("about.html", self.swap('<a class="back" href="/" data-track="nav">', '<a class="back" href="/" data-track="tiktok_tap">')):
            self.says("N08", "/about names an event that is not one of the 19", output.events(self.site), r'^N08 about\.html: data-track="tiktok_tap" is not one of the site\'s 19 event names')

    def test_the_19_are_all_accounted_for(self):
        """14 on the homepage (tests/test_events.py), show_page_nav on the show pages (tests/test_shows.py), four here."""
        self.assertEqual(len(output.EVENTS), 19)
        self.assertEqual(set(output.EVENTS), set(output.HOME_EVENTS) | {"show_page_nav"} | {"tiktok_click", "contact_sent", "widget_copy", "feed_click"})


class N16Noindex(Site):
    def test_each_of_the_three_keeps_v1s_robots_tag_word_for_word(self):
        for f, tag in (("me.html", '<meta name="robots" content="noindex, nofollow">'), ("404.html", '<meta name="robots" content="noindex">'),
                       (BETA, '<meta name="robots" content="noindex,nofollow,noarchive">')):
            self.assertEqual(self.page(f).count(tag), 1, f)
            with self.changed(f, self.swap(tag, "")):
                self.says("N16", f"{f} lost its robots tag", output.noindex(self.site), r'^N16 %s: it must carry <meta name="robots" content="noindex">' % re.escape(f))

    def test_the_public_four_are_not_noindexed_by_their_own_tags(self):
        for f in PUBLIC:
            self.assertNotIn('name="robots"', self.page(f), f)


class N01Size(Site):
    def test_a_utility_page_over_12000_bytes(self):
        r = random.Random(1)
        pad = "<p hidden>" + "".join(r.choice("0123456789abcdef") for _ in range(24000)) + "</p>"
        with self.changed("developers.html", self.swap("</main>", pad + "</main>")):
            self.says("N01", "/developers padded past the page budget", [m[-1] for m in output.sizes(self.site)], r"^N01 developers\.html: [\d,]+ bytes compressed, over the 12,000 page budget$")


# ----------------------------------------------------------------------------------------------------- the builder
def render(o):
    r = subprocess.run(["node", "-e", "const s=require(process.argv[1]);process.stdout.write(JSON.stringify(s.render(JSON.parse(require('fs').readFileSync(0,'utf8')))))",
                        os.path.join(ROOT, "src", "build", "pages.js")], input=json.dumps(o), capture_output=True, text=True, timeout=60)
    return (json.loads(r.stdout) if r.returncode == 0 else None), r.stderr


class Builder(Site):
    def test_it_draws_the_seven_and_nothing_else(self):
        pages, err = render({"root": self.site, "build": "abcdefabcdef", "weekly": [["weekly.md", "All shows"]], "premieres": PREMIERE})
        self.assertEqual(sorted(pages), sorted(PUBLIC + UNLISTED), err)

    def test_what_the_build_hands_it_is_escaped(self):
        pages, err = render({"root": self.site, "build": "abcdefabcdef", "weekly": [["weekly.md", "All shows"], ["weekly-x.md", 'A <b>"show"</b> & more']], "premieres": PREMIERE})
        self.assertIn('<a class="chip" href="/weekly-x.md" data-track="feed_click">A &lt;b&gt;&quot;show&quot;&lt;/b&gt; &amp; more</a>', pages["developers.html"], err)

    def test_the_developers_page_lists_every_weekly_file_the_build_made(self):
        made = sorted(f for f in os.listdir(self.site) if re.match(r"^weekly(-[a-z0-9-]+)?\.md$", f))
        listed = sorted(u.lstrip("/") for u in re.findall(r'<a class="chip" href="(/weekly[^"]*)"', self.page("developers.html")))
        self.assertEqual(listed, made)
        self.assertGreater(len(made), 3)

    def test_no_weekly_files_stops_it(self):
        pages, err = render({"root": self.site, "build": "abcdefabcdef", "weekly": []})
        self.assertIsNone(pages)
        self.assertIn("the developers page was given no weekly Markdown files to list", err)

    def test_the_beta_page_hides_every_entry_after_the_first_stage(self):
        """With JavaScript off the page shows the season premiere's entries and nothing later: no spoilers."""
        data = json.loads(read(os.path.join(ROOT, "src", "pages", "beta.json")))
        first = data["stages"][0]
        self.assertEqual([s["key"] for s in data["stages"]], parity.BETA_STAGES)
        cards = re.findall(r'<article class="card" data-date="(\d{4}-\d\d-\d\d)"( hidden)?>', self.page(BETA))
        self.assertEqual([d for d, _ in cards], [r["date"] for r in data["receipts"]])
        self.assertEqual([bool(h) for _, h in cards], [r["date"] > first["through"] for r in data["receipts"]])
        self.assertEqual(sum(1 for _, h in cards if not h), 1)
        self.assertIn(f'<p class="sub" id="summary">{first["summary"]}</p>', self.page(BETA))
        self.assertIn("<noscript><p class=\"note\">Enable JavaScript to explore the episode timeline.</p></noscript>", self.page(BETA))
        options = re.findall(r'<option value="(\w+)" data-end="([^"]+)" data-sum="([^"]+)">', self.page(BETA))
        self.assertEqual([(k, e) for k, e, _ in options], [(s["key"], s["through"]) for s in data["stages"]])

    def test_the_build_stops_when_the_pages_cannot_be_drawn(self):
        """build.py runs this step and stops on a non-zero exit; a failed build publishes nothing."""
        r = subprocess.run(["node", os.path.join(ROOT, "src", "build", "pages.js")], input=json.dumps({"root": os.path.join(self.site, "no-such-folder"), "build": "x", "weekly": [["weekly.md", "All shows"]]}),
                           capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("widget.js", r.stderr)
        src = read(os.path.join(ROOT, "build.py"))
        self.assertRegex(src, r"src/build/pages\.js")
        self.assertIn("the utility pages (about, me, widget, developers, 404, beta, premieres) could not be drawn", src)
        self.assertNotIn("tpl.html", src)

    def test_a_template_slot_nobody_fills_stops_it(self):
        r = subprocess.run(["node", "-e", "const p=require(process.argv[1]);p.fill('<p>{{nope}}</p>',{})", os.path.join(ROOT, "src", "build", "page.js")], capture_output=True, text=True, timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("{{nope}}", r.stderr)


# ------------------------------------------------------------------------------------------------------ the browser
VISITS = {}
UMAMI = 'window.umami={track:function(n,p){got.push([n,p===undefined?null:p])}};'
# "seen" comes when a section scrolls into view, whenever the browser gets to it: it is counted apart from the taps
SENT = 'function sent(){return got.some(function(e){return e[0]!=="seen"})}'
CLIP_OK = 'window.__clip=[];Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:function(t){__clip.push(t);return Promise.resolve()}}});'
CLIP_NO = ('Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:function(){return Promise.reject(new Error("no"))}}});'
           'd.execCommand=function(){return false};')


def visit(page, plan, before="", start="/", real=True):
    """One visit to one built page, with the stand-in for Umami. Returns {step name: step}. The same visit is made once."""
    key = (page, plan, before, start, real)
    if key in VISITS:
        return VISITS[key]
    kw = dict(wait=400, real=True) if real else {}
    got = draw.draw_file(S["site"], page, NOW, start=start, taps=draw.steps(plan, before=UMAMI + "\n  " + SENT + "\n  " + before, **kw),
                         **(dict(flags=("--window-size=1280,9000",), real=30) if real else dict(budget=12000)))
    for s in got["steps"]:
        sent = "; ".join(n + " " + json.dumps(p, sort_keys=True) for n, p in s["events"] if n != "seen") or "nothing"
        TAPPED.append("| %s%s | %s | `%s` |" % (page, start if start != "/" else "", s["name"], sent.replace("|", "\\|")))
    VISITS[key] = {s["name"]: s for s in got["steps"]}
    return VISITS[key]


def taps(step):
    return [e for e in step["events"] if e[0] != "seen"]


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class About(Site):
    STATE = ('function(){return JSON.stringify({sent:d.body.classList.contains("sent"),form:getComputedStyle(q("form")).display,'
             'note:getComputedStyle(q("#contact .ok")).display,trap:q(".hp").getBoundingClientRect().right<0})}')

    @classmethod
    def setUpClass(cls):
        cls.plain = visit("about.html", """[
          ["load", function(){}, %s],
          ["the TikTok link", function(){var w=q("#main section"),a=d.createElement("a");a.className="btn";a.href="https://www.tiktok.com/@example";
            a.target="_blank";a.rel="me noopener";a.setAttribute("data-track","tiktok_click");a.textContent="TikTok";w.appendChild(a);tap('#main a[href*="tiktok.com"]')}, null, sent],
          ["an outside link", function(){var a=d.createElement("a");a.href="https://www.bravotv.com/schedule";a.textContent="Bravo";
            q("#main section").appendChild(a);tap('#main a[href="https://www.bravotv.com/schedule"]')}, null, sent],
          ["back to tonight's schedule", function(){tap('.eyebrow a')}, null, sent],
          ["two seconds after the page opened", function(){}, null, function(){return performance.now()>2200}]
        ]""" % cls.STATE)
        cls.sent = visit("about.html", """[
          ["load", function(){}, %s],
          ["a second and a half later", function(){}, null, function(){return got.some(function(e){return e[0]==="contact_sent"})}]
        ]""" % cls.STATE, start="/?sent=1#contact")

    def test_the_tiktok_link_sends_tiktok_click_alone_as_v1_did(self):
        """The page has no TikTok link since Dec 28, 2026; the step puts one back, to prove the shared script still counts it."""
        self.assertEqual(taps(self.plain["the TikTok link"]), [["tiktok_click", None]])

    def test_the_other_links_report_as_on_every_v2_page(self):
        self.assertEqual(taps(self.plain["an outside link"]), [["outbound", {"host": "bravotv.com", "area": "page"}]])
        self.assertEqual(taps(self.plain["back to tonight's schedule"]), [["nav", {"to": "/"}]])

    def test_the_page_does_not_link_to_the_code_repository(self):
        """The repo is going private (Brent, Dec 20, 2026): a link to it would be a dead end for visitors."""
        self.assertNotIn("github.com", self.page("about.html"))

    def test_a_plain_visit_shows_the_form_and_never_sends_contact_sent(self):
        self.assertEqual(json.loads(self.plain["load"]["note"]), {"sent": False, "form": "grid", "note": "none", "trap": True})
        self.assertNotIn("contact_sent", [n for s in self.plain.values() for n, _ in s["events"]])
        self.assertEqual(taps(self.plain["load"]), [])

    def test_after_sending_the_note_replaces_the_form_and_contact_sent_goes_out_once(self):
        """/about?sent=1#contact is where Netlify sends the reader back to (PLAN 2.7.5)."""
        # the form is not drawn at all now, so its hidden field has no place on the page to measure
        self.assertEqual(json.loads(self.sent["load"]["note"]), {"sent": True, "form": "none", "note": "block", "trap": False})
        names = [e for s in self.sent.values() for e in taps(s)]
        self.assertEqual(names, [["contact_sent", None]])

    def test_sections_coming_into_view_are_the_only_other_thing_sent(self):
        seen = [p["section"] for s in self.plain.values() for n, p in s["events"] if n == "seen"]
        self.assertLessEqual(set(seen), {"how", "contact", "privacy"})
        self.assertEqual(len(seen), len(set(seen)), "each section is reported once")


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Widget(Site):
    @classmethod
    def setUpClass(cls):
        cls.ok = visit("widget.html", """[
          ["load", function(){}],
          ["Copy widget code", function(){tap("#copy")}, function(){return JSON.stringify({status:q("#copyStatus").textContent,copied:__clip})}, sent],
          ["Copy again", function(){window.__said=[];new MutationObserver(function(){window.__said.push(q("#copyStatus").textContent)}).observe(q("#copyStatus"),{childList:true,characterData:true,subtree:true});tap("#copy")},
           function(){return JSON.stringify(window.__said)}, function(){return (window.__said||[]).indexOf("Copied ✓")>=0}]
        ]""", before=CLIP_OK)
        cls.no = visit("widget.html", """[
          ["load", function(){}],
          ["Copy widget code, in a browser that will not copy", function(){tap("#copy")},
           function(){var t=q("#src");return JSON.stringify({status:q("#copyStatus").textContent,selected:t.selectionEnd-t.selectionStart===t.value.length&&t.value.length>5000})},
           function(){return q("#copyStatus").textContent!==""}]
        ]""", before=CLIP_NO)

    def test_copy_puts_widget_js_on_the_clipboard_says_so_and_sends_widget_copy(self):
        note = json.loads(self.ok["Copy widget code"]["note"])
        self.assertEqual(note["status"], "Copied ✓")
        self.assertEqual(note["copied"], [read(os.path.join(ROOT, "widget.js"))], "what is copied is widget.js, every character")
        self.assertEqual(taps(self.ok["Copy widget code"]), [["widget_copy", None]])
        self.assertEqual(taps(self.ok["load"]), [])

    def test_a_second_copy_is_announced_again(self):
        """Audit A11Y-22: the status said "Copied ✓" again, the same text, so a screen reader stayed quiet on a second copy.
        It is emptied first and filled a moment later, which a live region announces."""
        said = json.loads(self.ok["Copy again"]["note"])
        self.assertEqual(said[0], "", said)
        self.assertEqual(said[-1], "Copied ✓", said)

    def test_when_the_browser_will_not_copy_the_code_is_selected_and_nothing_is_sent(self):
        step = self.no["Copy widget code, in a browser that will not copy"]
        self.assertEqual(json.loads(step["note"]), {"status": "Select the widget code below and copy it manually.", "selected": True})
        self.assertEqual(taps(step), [])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Developers(Site):
    @classmethod
    def setUpClass(cls):
        cls.steps = visit("developers.html", """[
          ["load", function(){}],
          ["/schedule.json", function(){tap('#main a[href="/schedule.json"]')}, null, sent],
          ["/history.json", function(){tap('#main a[href="/history.json"]')}, null, sent],
          ["/weekly.md in the table", function(){tap('table a[href="/weekly.md"]')}, null, sent],
          ["a show's weekly file", function(){tap('#reddit a.chip:nth-child(2)')}, function(){return q('#reddit a.chip:nth-child(2)').getAttribute("href")}, sent],
          ["/calendar.ics", function(){tap('#main a[href="/calendar.ics"]')}, null, sent],
          ["/tonight.txt", function(){tap('#main a[href="/tonight.txt"]')}, null, sent],
          ["Send a fix", function(){tap('#terms a[href="/about#contact"]')}, null, sent]
        ]""")

    def test_a_json_or_markdown_feed_sends_feed_click_with_the_file(self):
        for step, file in (("/schedule.json", "/schedule.json"), ("/history.json", "/history.json"), ("/weekly.md in the table", "/weekly.md")):
            self.assertEqual(taps(self.steps[step]), [["feed_click", {"file": file}]], step)
        own = self.steps["a show's weekly file"]
        self.assertRegex(own["note"], r"^/weekly-[a-z0-9-]+\.md$")
        self.assertEqual(taps(own), [["feed_click", {"file": own["note"]}]])

    def test_the_other_links_are_not_feed_clicks(self):
        """v1 counted .json and .md only. The calendar and the text file report as any other link does on a v2 page."""
        for step in ("/calendar.ics", "/tonight.txt", "Send a fix"):
            got = taps(self.steps[step])
            self.assertEqual([n for n, _ in got], ["outbound"], step)
        self.assertEqual(taps(self.steps["load"]), [])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Me(Site):
    @classmethod
    def setUpClass(cls):
        snap = ('function snap(){return JSON.stringify({stored:localStorage.getItem("umami.disabled"),icon:q("#dot").textContent,h:q("#h").textContent,p:q("#p").textContent,'
                'b:q("#b").textContent,shared:typeof window.ctTrack,scripts:[].map.call(d.scripts,function(s){return s.src}).filter(Boolean).length})}')
        cls.steps = visit("me.html", parity.ME_PLAN, before=snap, real=False)

    def test_it_opens_as_counted_and_the_button_switches_the_stored_opt_out(self):
        a, b, c = (json.loads(self.steps[n]["note"]) for n in ("as it opens", "after its button", "after its button again"))
        self.assertEqual(a, {"stored": None, "icon": "👀", "h": "Counted", "p": "Visits and taps on this device show up in your stats. Turn this off on every phone and laptop you use.",
                             "b": "Don't count this device", "shared": "undefined", "scripts": 0})
        self.assertEqual(b, {"stored": "1", "icon": "🙈", "h": "Not counted", "p": "Your visits and taps on this device are left out of Umami and Cloudflare. Any stats you see are other people.",
                             "b": "Count this device again", "shared": "undefined", "scripts": 0})
        self.assertEqual(c, a)

    def test_it_sends_nothing_at_all(self):
        self.assertEqual([e for s in self.steps.values() for e in s["events"]], [])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Beta(Site):
    @classmethod
    def setUpClass(cls):
        snap = parity.BETA_SNAP.replace("picked:q(", 'summary:q("#summary").textContent,picked:q(')
        cls.data = json.loads(read(os.path.join(ROOT, "src", "pages", "beta.json")))
        cls.ok = visit(BETA, parity.BETA_PLAN, before=snap, start="/?through=reunion2", real=False)   # the steps parity runs on both sides

    def note(self, name, run=None):
        return json.loads((run or self.ok)[name]["note"])

    def want(self, key):
        stage = next(s for s in self.data["stages"] if s["key"] == key)
        return sum(1 for r in self.data["receipts"] if r["date"] <= stage["through"]), stage["summary"]

    def test_it_opens_at_the_stage_in_the_address(self):
        n = self.note("opened at ?through=reunion2")
        self.assertEqual((n["picked"], n["address"], n["entries"], n["summary"]), ("reunion2", "?through=reunion2") + self.want("reunion2"))

    def test_every_stage_shows_its_entries_its_summary_and_its_address(self):
        for key in parity.BETA_STAGES:
            n = self.note(f"{key} picked")
            self.assertEqual((n["picked"], n["address"], n["entries"], n["summary"]), (key, f"?through={key}") + self.want(key), key)
        self.assertEqual([self.note(f"{k} picked")["entries"] for k in parity.BETA_STAGES], [1, 2, 2, 5, 5])

    def test_back_returns_to_the_stage_before(self):
        n = self.note("Back")
        self.assertEqual((n["picked"], n["address"], n["entries"]), ("reunion3", "?through=reunion3", self.want("reunion3")[0]))

    def test_an_unknown_stage_or_none_means_the_premiere(self):
        for step, address in (("an address with a stage nobody knows", "?through=nonsense"), ("an address with no stage", "")):
            n = self.note(step)
            self.assertEqual((n["picked"], n["address"], n["entries"], n["summary"]), ("premiere", address) + self.want("premiere"), step)

    def test_copy_this_timeline_copies_the_address_with_the_stage(self):
        n = self.note("Copy this timeline")
        self.assertEqual(n["status"], "Link copied with episode cutoff.")
        self.assertEqual(n["copied"], ["/?through=finale"])
        self.assertIsNone(n["link"], "the link field stays hidden when the copy worked")

    def test_when_the_browser_will_not_copy_the_link_is_shown_selected(self):
        n = self.note("Copy this timeline, in a browser that will not copy")
        self.assertEqual((n["status"], n["link"], n["picked"]), ("Copy the selected link.", "/?through=reunion3", "reunion3"))

    def test_it_sends_nothing_at_all(self):
        self.assertEqual([e for s in self.ok.values() for e in s["events"]], [])


@unittest.skipUnless(HAVE_CHROME, "no headless Chrome on this machine")
class Sent(Site):
    @classmethod
    def setUpClass(cls):
        for page in (About, Widget, Developers, Me, Beta):   # each visit is made once, whichever class asks first
            page.setUpClass()

    def test_the_four_fired_and_no_name_is_outside_the_sites_19(self):
        names = {n for run in VISITS.values() for s in run.values() for n, _ in s["events"]}
        four = {"tiktok_click", "contact_sent", "widget_copy", "feed_click"}
        self.assertLessEqual(four, names)
        self.assertLessEqual(names, set(output.EVENTS))
        # the 19 (PLAN 2.7.10): the homepage's 14 fire in tests/test_events.py, show_page_nav in tests/test_shows.py, and these four here
        self.assertEqual(len(output.EVENTS), 19)
        self.assertEqual(set(output.EVENTS) - set(output.HOME_EVENTS) - {"show_page_nav"}, four)


if __name__ == "__main__":
    unittest.main()
