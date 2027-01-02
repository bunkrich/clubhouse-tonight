"""Output rules new in v2 (PLAN 5.4). Each function looks at a built site folder and returns a list of problems.
An empty list means the rule holds. validate.py runs them inside every build; the parity script runs the two that
need both sides. Each rule has a test with the same ID that breaks one thing and proves the rule fires.

Phase 2 switched on N05 to N08, N13, N17 and N22 for the homepage; Phase 3A extends them to the show pages, /wwhl and
/holiday-schedule (migrated() lists the pages v2 builds). Phase 3B adds /about, /widget and /developers to them, holds
/me, the 404 page and the beta page as v2's too (UNLISTED: no share tags and no analytics, on purpose), and switches on
N15 (the contact form) and N23 (the code on /widget is widget.js). N24 (no link or source runs script) and N25 (the
homepage and the feeds name the same night) came with the audit of Dec 23, 2026.
N10 (calendar IDs match v1's) needs v1 at hand: the parity script compares the two builds, and tests/test_output_rules.py
compares v2's calendar with the ID lists recorded from v1 for each fixture day. Inside a build this file checks only that
no ID is listed twice.

run(stage, root) is what validate.py calls: every rule below, with the dated day-one list applied (R-11).
"""
import functools
import datetime as dt
import gzip
import html as html_lib
import json
import os
import re
import subprocess
import sys

from . import day_one
from . import dom
from . import netlify_rules as nr
from . import page_facts

# Folders and files that are never part of the published site (git-ignored, or build leftovers).
NOT_SITE = {".git", "node_modules", "__pycache__", ".netlify", ".screenshots", ".parity", ".pytest_cache",
            ".lighthouseci", ".lighthouseci-reports", ".prerender.html", ".index.build.html",
            "_public"}   # _public/ is the folder Netlify serves: public_folder.py makes it on every deploy, from these files
HERE = os.path.dirname(os.path.abspath(__file__))


def site_files(base):
    """Every file in the folder Netlify would publish, as paths with forward slashes."""
    out = []
    for d, dirs, names in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in NOT_SITE)
        for n in sorted(names):
            if n not in NOT_SITE and not n.endswith(".tmp"):
                out.append(os.path.relpath(os.path.join(d, n), base).replace(os.sep, "/"))
    return out


def _read(base, path):
    with open(os.path.join(base, path), encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------------------------------------- N09 feed formats
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
CLOCK = r"(?:1[0-2]|[1-9]):[0-5]\d (?:AM|PM)"
TIME = re.compile(r"^(?:TBA|(?:(Sun|Mon|Tue|Wed|Thu|Fri|Sat) )?(%s))$" % CLOCK)
CODED = re.compile(r"S\d+\s*E\d+")                       # an episode code anywhere in a title
CODE_FIRST = re.compile(r"^S\d+ E\d+(?:[–-]\d+)?(?: · .+)?$")   # "S16 E12 · Title", "S16 E12", "S2 E1–2 · Title"
BRAVO_KEYS = {"show", "code", "color", "time", "title", "url", "start", "mins", "status"}
PEACOCK_KEYS = {"show", "code", "color", "time", "title", "url"}
TOP_KEYS = {"version", "docs", "updated", "site", "source", "attribution", "timezone", "note", "text", "days"}


def _lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def feed_formats(base, data=None):
    """N09: schedule.json keeps the field formats the widget and outside users read (PLAN 2.7.4).

    - every row keeps its fields; colours are bright six-digit #RRGGBB (the first colour of the show's pair in data.js);
    - an episode title keeps the "S16 E12 · Title" shape;
    - a time reads "9:00 PM", and an airing after midnight carries its weekday, "Wed 3:30 AM".
    """
    p = []
    try:
        sj = json.loads(_read(base, "schedule.json"))
    except (OSError, ValueError) as ex:
        return [f"N09 schedule.json: unreadable ({ex})"]
    if data is None:
        from src.data import loader
        data = loader.data(base)
    shows = data.get("SHOWS") or {}
    for s, m in shows.items():
        pair = m[1:3] if isinstance(m, list) else []
        if len(pair) < 2 or not all(isinstance(c, str) and HEX.match(c) for c in pair):
            p.append(f'N09 data.js SHOWS["{s}"]: the colour pair must be two six-digit #RRGGBB colours (the widget reads them as they are)')
        elif _lum(pair[0]) <= _lum(pair[1]):
            p.append(f'N09 data.js SHOWS["{s}"]: the first colour ({pair[0]}) must be the bright one and the second ({pair[1]}) the deep one')
    miss = TOP_KEYS - set(sj)
    if miss:
        p.append(f"N09 schedule.json: lost its field(s) {', '.join(sorted(miss))}")
    for day in sj.get("days", []):
        d = day.get("date")
        for kind, keys in (("bravo", BRAVO_KEYS), ("peacock", PEACOCK_KEYS)):
            if kind not in day:
                p.append(f"N09 schedule.json {d}: lost its {kind} list")
                continue
            for row in day[kind]:
                at = f"N09 schedule.json {d} {kind} {row.get('show', '?')}"
                miss = keys - set(row)
                if miss:
                    p.append(f"{at}: lost its field(s) {', '.join(sorted(miss))}")
                c = row.get("color", "")
                if not (isinstance(c, str) and HEX.match(c)):
                    p.append(f'{at}: colour "{c}" must be a six-digit #RRGGBB colour')
                elif row.get("show") in shows and isinstance(shows[row["show"]], list) and len(shows[row["show"]]) > 1 and c != shows[row["show"]][1]:
                    p.append(f'{at}: colour {c} is not the show\'s bright colour in data.js ({shows[row["show"]][1]})')
                title = row.get("title", "")
                if not isinstance(title, str) or not title.strip():
                    p.append(f"{at}: empty title")
                elif row.get("show") != "WWHL" and CODED.search(title) and not CODE_FIRST.match(title):
                    p.append(f'{at}: title "{title}" must keep the "S16 E12 · Title" shape')
                t = row.get("time", "")
                m = TIME.match(t) if isinstance(t, str) else None
                if not m:
                    p.append(f'{at}: time "{t}" must read like "9:00 PM", or "Wed 3:30 AM" after midnight')
                    continue
                if kind == "bravo" and t != "TBA" and isinstance(row.get("start"), str):
                    try:
                        st = dt.datetime.fromisoformat(row["start"])
                    except ValueError:
                        p.append(f'{at}: start "{row["start"]}" is not a timestamp')
                        continue
                    clock = f"{st.hour % 12 or 12}:{st.minute:02d} {'PM' if st.hour >= 12 else 'AM'}"
                    if m.group(2) != clock:
                        p.append(f'{at}: time "{t}" and start {row["start"]} disagree')
                    late = st.date().isoformat() > (d or "")
                    if late and m.group(1) != st.strftime("%a"):
                        p.append(f'{at}: it airs after midnight, so its time must carry the weekday ("{st.strftime("%a")} {clock}"), not "{t}"')
                    if not late and m.group(1):
                        p.append(f'{at}: time "{t}" carries a weekday but the airing is on {d} itself')
    return p


# ---------------------------------------------------------------------------------------------- N12 old addresses
def _serves(base, cfg, url, files):
    """Does this build answer the address: with a file, or with a 301?"""
    if nr.moved(cfg, url):
        return True
    if nr.blocked(cfg, url):
        return False
    return any(url in nr.addresses(f) for f in files)


def public_addresses(base):
    """The address people use for every file the public can open."""
    cfg = nr.load(base)
    return sorted({nr.open_addresses(cfg, f)[0] for f in site_files(base) if nr.is_public(cfg, f)})


# Addresses v1 answers by accident. v2 closes them on purpose (N03), so N12 does not ask for them back.
CLOSED_ON_PURPOSE = {
    "/template": "the homepage's build template; v1 blocks /template.html but Netlify also serves it at /template",
    "/widget.tpl": "the widget page's build template, same gap",
    "/developers.tpl": "the developers page's build template, same gap",
}


def old_addresses(main_dir, v2_dir):
    """N12, with the live site at hand: every address main serves, v2 serves too, or v2 sends on with a 301."""
    cfg, files = nr.load(v2_dir), site_files(v2_dir)
    gone = [u for u in public_addresses(main_dir) if u not in CLOSED_ON_PURPOSE and not _serves(v2_dir, cfg, u, files)]
    out = [f"N12 {u}: main serves this address; v2 neither serves it nor sends it on with a 301" for u in gone]
    listed = set(_v1_list())
    fresh = [u for u in public_addresses(main_dir) if u not in listed and u not in CLOSED_ON_PURPOSE and not V1_FOLLOWS_DATA.match(u)]
    if fresh:
        out.append("N12 src/checks/v1_addresses.txt is out of date: main now also serves " + ", ".join(fresh[:6]) + (" …" if len(fresh) > 6 else "")
                   + ". Add them, so the build keeps guarding them")
    return out


V1_FOLLOWS_DATA = re.compile(r"^/(?:weekly-)?[a-z0-9-]+(?:\.md)?$")   # show pages and their weekly files come and go with data.js


def _v1_list():
    with open(os.path.join(HERE, "v1_addresses.txt"), encoding="utf-8") as f:
        return [x.strip() for x in f if x.strip() and not x.startswith("#")]


def v1_addresses_kept(base):
    """N12, inside a build (no copy of main at hand): every address on the recorded v1 list is still served or sent on."""
    cfg, files = nr.load(base), site_files(base)
    return [f"N12 {u}: v1 served this address (src/checks/v1_addresses.txt); this build neither serves it nor sends it on with a 301"
            for u in _v1_list() if not _serves(base, cfg, u, files)]


# ------------------------------------------------------------------------------------------------ shared helpers
MOCKUPS = "v2-design/"   # the Phase D review pages. Not site pages: noindex, and deleted at cutover (N14)
SITE = "https://clubhousetonight.com"


def _bytes(base, path):
    with open(os.path.join(base, path), "rb") as f:
        return f.read()


def _gz(raw):
    return len(gzip.compress(raw, 9))


def _glob(pat):
    """'*' stays inside one folder, '**' crosses folders (the parity manifest's rule)."""
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pat.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pat[i] == "*":
            out, i = out + "[^/]*", i + 1
        else:
            out, i = out + re.escape(pat[i]), i + 1
    return re.compile("^" + out + "$")


def public_files(base, cfg=None):
    cfg = cfg or nr.load(base)
    return [f for f in site_files(base) if nr.is_public(cfg, f)]


def pages(base, cfg=None):
    """The site's pages: every HTML file the public can open, in any folder, minus the mockups."""
    return [f for f in public_files(base, cfg) if f.endswith(".html") and not f.startswith(MOCKUPS)]


ROBOTS = re.compile(r"""<meta\b[^>]*\bname\s*=\s*["']robots["'][^>]*>""", re.I)


def _noindex(page_html):
    return any("noindex" in m.group(0).lower() for m in ROBOTS.finditer(page_html))


# ------------------------------------------------------------------------------------------------------ N01 sizes
HOME_BUDGET = 43_000    # the homepage: its HTML plus the shared CSS and JS it links, counted together (D-13, D-16, D-54)
HOME_HEADS_UP = HOME_BUDGET - 500   # from here the build still ships and says how little is left (audit P2-02): the first sign used to be a stopped morning build
PAGE_BUDGET = 12_000    # every other page, HTML only
DATA_BUDGET = {"extras/data/world.json": 56_000, "extras/data/trips.json": 16_000,   # D-13 item 6
               # an open trip card's sentence and source (Dec 31, 2026): 291 trips, loaded when a visitor reaches for the map
               "extras/data/trip-notes.json": 16_000,
               "extras/data/watch.json": 4_000,   # the Watch guide's planner data: 2,970 bytes when Brent set this (D-28, Dec 11, 2026)
               # Bravo Spots (Dec 25, 2026): its 213 spots, 36,624 bytes, and the US state shapes, 41,372 bytes, when Claude set these
               "extras/data/spots.json": 40_000, "extras/data/us.json": 44_000,
               # the WWHL guest archive (Dec 30, 2026): 3,262 episodes, loaded on the first search. A year adds about 2,500 bytes
               "extras/data/wwhl-guests.json": 50_000,
               # the Housewives Dictionary (Jan 1, 2027): 253 words, loaded on the first search or quiz
               "extras/data/dictionary.json": 16_000}
SHARED = re.compile(r"""<link\b(?=[^>]*\brel\s*=\s*["']?stylesheet)[^>]*\bhref\s*=\s*["']?(/[^"'\s>?#]+)|<script\b[^>]*\bsrc\s*=\s*["']?(/[^"'\s>?#]+)""", re.I)


SHARED_FILES = ["assets/site.css", "assets/site.js"]   # the two files every v2 page loads
SHARED_BUDGET = 12_000  # those two together. Set in Phase 2 (D-22 item 2), when they measured 6,478 + 2,633 = 9,111 bytes


def home_weight(base):
    """What a phone downloads to show the homepage: (total, [(file, bytes)]) after gzip, the HTML first, then each
    stylesheet and script of the site's own that the page links. V04 and N01 both use this one count (D-13)."""
    raw = _bytes(base, "index.html")
    parts = [("index.html", _gz(raw))]
    for m in SHARED.finditer(raw.decode("utf-8", "replace")):
        ref = (m.group(1) or m.group(2)).lstrip("/")
        if not ref.startswith("/") and os.path.isfile(os.path.join(base, ref)) and ref not in [x for x, _ in parts]:
            parts.append((ref, _gz(_bytes(base, ref))))
    return sum(n for _, n in parts), parts


def sizes(base):
    """N01: any page in any folder over its size budget, an Extras data file over its own, or the shared CSS and JS
    over theirs. Returns findings: (rule, file, measured, limit, message)."""
    out = []
    for f in pages(base):
        if f == "index.html":
            total, parts = home_weight(base)
            if total > HOME_BUDGET:
                more = " with its shared files (" + ", ".join(f"{x} {n:,}" for x, n in parts[1:]) + ")" if parts[1:] else ""
                out.append(("N01", f, total, HOME_BUDGET, f"N01 index.html: the homepage is {total:,} bytes compressed{more}, over its {HOME_BUDGET:,} budget"))
            continue
        gz = _gz(_bytes(base, f))
        if gz > PAGE_BUDGET:
            out.append(("N01", f, gz, PAGE_BUDGET, f"N01 {f}: {gz:,} bytes compressed, over the {PAGE_BUDGET:,} page budget"))
    for f, cap in DATA_BUDGET.items():
        if os.path.isfile(os.path.join(base, f)):
            gz = _gz(_bytes(base, f))
            if gz > cap:
                out.append(("N01", f, gz, cap, f"N01 {f}: {gz:,} bytes compressed, over its {cap:,} budget"))
    shared = [(f, _gz(_bytes(base, f))) for f in SHARED_FILES if os.path.isfile(os.path.join(base, f))]
    total = sum(n for _, n in shared)
    if total > SHARED_BUDGET:
        out.append(("N01", "assets/", total, SHARED_BUDGET, "N01 assets/: the CSS and JS every page loads (" + ", ".join(f"{x} {n:,}" for x, n in shared)
                    + f") are {total:,} bytes compressed together, over their {SHARED_BUDGET:,} budget"))
    return out


def heads_up(base):
    """What is about to go wrong but has not: lines validate.py prints during the build. Never a reason to stop."""
    total, _ = home_weight(base)
    if total < HOME_HEADS_UP or total > HOME_BUDGET:   # over it, N01 stops the build and says so itself
        return []
    return [f"HEADS UP: the homepage is {total:,} of its {HOME_BUDGET:,} bytes, {HOME_BUDGET - total:,} left. This build still ships, but one over "
            "the limit stops. Tell Brent in today's summary, while there is still room to trim"]


# ----------------------------------------------------------------------------------------------------- N02 titles
TITLE_MAX = 62
TITLE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.S | re.I)


def titles(base):
    """N02: a page title over 62 characters, counted the way a reader sees it (&amp; is one character).
    Returns findings: (rule, file, measured, limit, message)."""
    out = []
    for f in pages(base):
        m = TITLE.search(_read(base, f))
        text = " ".join(html_lib.unescape(m.group(1)).split()) if m else ""
        if not text:
            out.append(("N02", f, 0, TITLE_MAX, f"N02 {f}: the page has no title"))
        elif len(text) > TITLE_MAX:
            out.append(("N02", f, len(text), TITLE_MAX, f'N02 {f}: the title is {len(text)} characters, over {TITLE_MAX} ("{text}")'))
    return out


def apply_day_one(findings, live=False):
    """R-11: findings on the dated day-one list are let through, but only as long as they are no worse than recorded."""
    known = {(k[0], k[1]): k for k in day_one.KNOWN}
    seen, p = set(), []
    for rule, f, value, limit, msg in findings:
        k = known.get((rule, f))
        if k is None:
            p.append(msg)
            continue
        seen.add((rule, f))
        if value > k[2]:
            p.append(f"{rule} {f}: it is on the day-one list at {k[2]:,} (measured {day_one.MEASURED}) and is now {value:,}. A listed page may not get worse (R-11)")
    for key, k in known.items():
        if key not in seen:
            p.append(f"{k[0]} {k[1]}: it is on the day-one list (src/checks/day_one.py) but passes now. Take it off the list, so the list only shrinks")
    if live and known:
        p.append(f"R-11 the day-one list still has {len(known)} entr{'y' if len(known) == 1 else 'ies'}; it must be empty before the site goes live (src/stage.json)")
    return p


# ------------------------------------------------------------------------------ N03 private files stay private
# Files the public may open. Anything else in the repo must be blocked by a 404 rule at every address Netlify would
# serve it at. Adding a line here makes a file public, so it is a decision, not a fix.
PUBLIC = [
    ("*.html", "the pages in the site's root (build templates are taken out just below)"),
    ("weekly.md", "the weekly Markdown feed"), ("weekly-*.md", "one weekly Markdown file per show"),
    ("schedule.json", "feed"), ("history.json", "feed"), ("calendar.ics", "feed"), ("calendar-pt.ics", "the same calendar for Bravo's Pacific feed"), ("tonight.txt", "feed"), ("llms.txt", "feed"),
    ("version.txt", "the build ID that open tabs compare"), ("robots.txt", ""), ("sitemap.xml", ""), ("site.webmanifest", ""),
    ("sw.js", "the service worker"), ("widget.js", "the iPhone widget script"),
    ("data.js", "v1 serves the raw data file; it holds nothing the pages don't show. Whether it stays public is Brent's call"),
    ("*.png", "icons"), ("og.jpg", "the share image"), ("icon.svg", ""),
    ("beta/**", "the beta page"),
    ("extras/index.html", "Extras"), ("extras/**/index.html", "Extras"), ("extras/data/*.json", "Extras data"),
    ("extras/img/**", "the rewatch guides' portraits (Dec 31, 2026)"),
    ("assets/**", "v2's built shared CSS and JS"),
    ("v2-design/*", "the Phase D mockups, until the cutover PR deletes them (N14)"),
]
PUBLIC_RE = [_glob(pat) for pat, _ in PUBLIC] + [re.compile(r"^[0-9a-f]{32}\.txt$")]   # + the IndexNow key file (public by design)
NEVER_PUBLIC = [_glob(pat) for pat in ("template.html", "*.tpl.html", "*.tpl.js")]     # build templates, whatever they end in


def public_by_design(path):
    return not any(r.match(path) for r in NEVER_PUBLIC) and any(r.match(path) for r in PUBLIC_RE)


def _tracked(root):
    try:
        r = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, text=True)
        if r.returncode == 0 and r.stdout:
            return [x for x in r.stdout.split("\0") if x]
    except OSError:
        pass
    return site_files(root)


# main's fix for the capital-letter gap (PR #82). Since PR 133 (Dec 14, 2026) the IndexNow list is written after it: "&&" means a
# folder public_folder.py refuses to make still stops the deploy, and indexnow.py only adds one file to _public/.
PUBLISH = {"publish": "_public", "command": "python3 public_folder.py && python3 scripts/indexnow.py _public clubhousetonight.com"}


def published_folder(base, cfg=None):
    """N03, tightened Dec 9, 2026 (D-22 item 3): the 404 rules alone do not keep a file private. Netlify matches a rule
    by exact letter case and then finds the file in any case, so /Build.py opened build.py on the live site. main's fix
    is to publish _public/, a copy that public_folder.py makes without the files a rule covers (in any letter case).
    The rules below are only as good as that step, so the step itself is checked: it must be the deploy's command and
    its folder the one published, and the script must be in the build."""
    build = (cfg if cfg is not None else nr.load(base)).get("build") or {}
    p = []
    for key, want in PUBLISH.items():
        if build.get(key) != want:
            p.append(f'N03 netlify.toml: [build] {key} must be "{want}", not {json.dumps(build.get(key))}: the site is served from _public/, '
                     "which leaves the private files out. Served from the repo's own folder, /Build.py opens build.py (a 404 rule matches by exact letter case)")
    if not os.path.isfile(os.path.join(base, "public_folder.py")):
        p.append("N03 public_folder.py is missing: it makes _public/, the only folder Netlify may serve")
    return p


def private_files_blocked(base, root=None):
    """N03: every file that is not on the public list is blocked at every address it could be opened at, and the site
    is served from the folder that leaves those files out (published_folder, above).
    base is the build; root (the repo) adds the folders a staged build leaves out (tests/, prefetch/, .github/)."""
    cfg = nr.load(base)
    files = set(site_files(base)) | (set(_tracked(root)) if root else set())
    p = published_folder(base, cfg)
    for f in sorted(files):
        if nr.never_served(f) or public_by_design(f):
            continue
        gaps = nr.open_addresses(cfg, f)
        if gaps:
            p.append(f"N03 {f}: it is not on the public list, but {' and '.join(gaps)} {'is' if len(gaps) == 1 else 'are'} not blocked by a 404 rule in netlify.toml")
    return p


# -------------------------------------------------------------------------------------------- N04 JavaScript syntax
SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)
ATTR = lambda name: re.compile(r"""\b%s\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""" % name, re.I)
TYPE, SRC = ATTR("type"), ATTR("src")
JS_TYPES = {"", "text/javascript", "application/javascript", "module"}
ASYNC_BODY = {"widget.js"}   # Scriptable runs the widget as the body of an async function, so "await" at the top is right


def _attr(rx, text):
    m = rx.search(text)
    return next((g for g in m.groups() if g is not None), "") if m else None


def scripts(base):
    """Every piece of JavaScript the public can load: the .js files and the inline scripts of every page, plus v2's own build code."""
    items = []
    public = public_files(base)
    for f in public + [x for x in site_files(base) if x.startswith("src/") and x not in public]:
        if f.endswith(".js"):
            items.append({"name": f, "code": _read(base, f), "kind": "async-body" if f in ASYNC_BODY else "script"})
        elif f.endswith(".html") and f in public:
            n = 0
            for m in SCRIPT.finditer(_read(base, f)):
                kind = (_attr(TYPE, m.group(1)) or "").strip().lower()
                if _attr(SRC, m.group(1)) is not None or kind not in JS_TYPES:
                    continue   # loaded from a file (checked as a file), or a data block such as JSON-LD
                n += 1
                items.append({"name": f"{f} inline script {n}", "code": m.group(2), "kind": "module" if kind == "module" else "script"})
    return items


def js_syntax(base):
    """N04: a built JS file or an inline script that does not parse, or a plain <script> that uses import or export."""
    items = scripts(base)
    helper = os.path.join(HERE, "js_syntax.js")
    try:
        r = subprocess.run(["node", "--experimental-vm-modules", "--no-warnings", helper], input=json.dumps(items),
                           capture_output=True, text=True)
    except OSError as ex:
        return [f"N04 could not run Node to check the JavaScript ({ex})"]
    if r.returncode:
        return [f"N04 the JavaScript check itself failed: {r.stderr.strip()[-300:]}"]
    p = []
    for bad in json.loads(r.stdout):
        if bad.get("moduleOnly"):
            p.append(f"N04 {bad['name']}: a plain script uses import or export, which only works in a module ({bad['error']})")
        else:
            p.append(f"N04 {bad['name']}: JavaScript syntax error: {bad['error']}")
    return p


# ---------------------------------------------------------------------------------------- N10 calendar IDs (in a build)
def calendar_ids(base):
    """N10, the part a single build can see: no event ID twice. (That the set equals v1's is held by parity and the tests.)"""
    try:
        ids = re.findall(r"^UID:(.+?)\s*$", _read(base, "calendar.ics"), re.M)
    except OSError:
        return ["N10 calendar.ics is missing"]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    return [f"N10 calendar.ics lists the event ID {i} twice, so subscribers would see a duplicate" for i in twice]


def calendar_ids_match(v1_ids, v2_ids, where):
    """N10: the calendar's event IDs are exactly v1's. A changed ID gives every subscriber a duplicate event.
    v1_ids is the list v1 made from the same data (parity builds it; tests/fixtures/<day>/calendar-uids.txt records it)."""
    out = []
    lost, extra = sorted(set(v1_ids) - set(v2_ids)), sorted(set(v2_ids) - set(v1_ids))
    more = lambda ids: ", ".join(ids[:3]) + (" and %d more" % (len(ids) - 3) if len(ids) > 3 else "")
    if lost:
        out.append("N10 calendar.ics (%s): %d event ID(s) v1 makes are gone: %s" % (where, len(lost), more(lost)))
    if extra:
        out.append("N10 calendar.ics (%s): %d event ID(s) v1 never made: %s" % (where, len(extra), more(extra)))
    if not out and len(set(v2_ids)) != len(v2_ids):
        out.append("N10 calendar.ics (%s): an event ID is listed twice" % where)
    return out


# ---------------------------------------------------------------------------------------------------- N11 sitemap
def sitemap(base):
    """N11: every page meant for search is in sitemap.xml, and the sitemap lists nothing else."""
    try:
        listed = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", _read(base, "sitemap.xml"))
    except OSError:
        return ["N11 sitemap.xml is missing"]
    want = {SITE + nr.addresses(f)[0]: f for f in pages(base) if not _noindex(_read(base, f))}
    p = [f"N11 {f}: a public page that is not in sitemap.xml (expected {u})" for u, f in sorted(want.items()) if u not in listed]
    for u in sorted(set(listed)):
        if listed.count(u) > 1:
            p.append(f"N11 sitemap.xml lists {u} twice")
        if u not in want:
            p.append(f"N11 sitemap.xml lists {u}, which is not a public, indexable page of this build")
    return p


# ------------------------------------------------------------------------------------------- N14 stage and guard
def stage(base):
    with open(os.path.join(base, "src", "stage.json"), encoding="utf-8") as f:
        return json.load(f)["stage"]


def _preview_guard(cfg):
    return any(h.get("for") == "/*" and "noindex" in str((h.get("values") or {}).get("X-Robots-Tag", "")).lower() for h in cfg.get("headers", []))


def stage_guard(base):
    """N14: the stage marker, the preview's noindex header and the mockups folder always move together (R-05)."""
    try:
        now = stage(base)
    except (OSError, ValueError, KeyError) as ex:
        return [f"N14 src/stage.json is missing or unreadable ({ex}), so nothing says whether this build is a preview or the live site"]
    guard, mockups = _preview_guard(nr.load(base)), os.path.isdir(os.path.join(base, MOCKUPS.rstrip("/")))
    if now == "preview":
        return [] if guard else ["N14 this build is marked preview (src/stage.json), but netlify.toml no longer sends X-Robots-Tag: noindex on /*, so search engines could index the preview"]
    if now == "live":
        p = []
        if guard:
            p.append("N14 this build is marked live (src/stage.json), but netlify.toml still sends X-Robots-Tag: noindex on /*, which would take the site out of search")
        if mockups:
            p.append("N14 this build is marked live (src/stage.json), but the /v2-design/ mockups are still here; the cutover deletes them")
        return p
    return [f'N14 src/stage.json: stage must be "preview" or "live", not {now!r}']


# ---------------------------------------------------------------------------------------------------- N16 noindex
NOINDEX_PAGES = [_glob(x) for x in ("me.html", "404.html", "beta/**/*.html", "v2-design/*.html")]
NOINDEX_FEEDS = [_glob(x) for x in ("schedule.json", "history.json", "tonight.txt", "version.txt", "calendar.ics", "calendar-pt.ics", "weekly.md", "weekly-*.md")]


def noindex(base):
    """N16: pages that must stay out of search carry the robots tag, and the feeds keep their noindex header."""
    cfg = nr.load(base)
    own = dict(cfg, headers=[h for h in cfg.get("headers", []) if h.get("for") != "/*"])   # not counting the preview-wide guard
    p = []
    for f in public_files(base, cfg):
        if (any(r.match(f) for r in NOINDEX_PAGES) or not rewatch.in_search(f)) and not _noindex(_read(base, f)):
            p.append(f'N16 {f}: it must carry <meta name="robots" content="noindex">; this page is not meant for search results')
        if any(r.match(f) for r in NOINDEX_FEEDS) and "noindex" not in nr.headers_for(own, "/" + f).get("x-robots-tag", "").lower():
            p.append(f"N16 /{f}: the feed lost its X-Robots-Tag: noindex header in netlify.toml (the pages are what should rank, not the raw feeds)")
    return p


# ------------------------------------------------------------------------------------------- N18 own hosts only
OWN_HOSTS = {"clubhousetonight.com", "www.clubhousetonight.com"}
ANALYTICS_HOSTS = {"static.cloudflareinsights.com", "cloud.umami.is"}   # the two cookie-free analytics scripts (CLAUDE.md)
LOADING_RELS = {"stylesheet", "preload", "modulepreload", "prefetch", "prerender", "preconnect", "dns-prefetch", "icon",
                "apple-touch-icon", "apple-touch-startup-image", "mask-icon", "manifest"}
Q = r"""["'`]"""
LOADS = [   # the ways a page, a stylesheet or a script pulls something in; each captures the address
    re.compile(r"""<(?:script|img|iframe|source|video|audio|embed|track|input)\b[^>]*?\s(?:src|poster)\s*=\s*["']?([^"'\s>]+)""", re.I),
    re.compile(r"""<object\b[^>]*?\sdata\s*=\s*["']?([^"'\s>]+)""", re.I),
    re.compile(r"""url\(\s*["']?([^"')\s]+)""", re.I),
    re.compile(r"""@import\s+["']([^"']+)""", re.I),
    re.compile(r"""\.src\s*=\s*%s([^"'`]+)""" % Q),
    re.compile(r"""\b(?:fetch|importScripts|import|sendBeacon)\(\s*%s([^"'`]+)""" % Q),
    re.compile(r"""\bnew\s+(?:Worker|SharedWorker|EventSource|WebSocket|Request|Image|Audio)\(\s*%s([^"'`]+)""" % Q),
    re.compile(r"""\.open\(\s*["'][A-Za-z]+["']\s*,\s*%s([^"'`]+)""" % Q),
]
LINK = re.compile(r"<link\b[^>]*>", re.I)
SRCSET = re.compile(r"""\ssrcset\s*=\s*["']([^"']+)""", re.I)
HOSTED = re.compile(r"^(?:(?:https?|wss?):)?//([^/?#:]+)", re.I)


def loads(text):
    out = [m.group(1) for rx in LOADS for m in rx.finditer(text)]
    for m in LINK.finditer(text):
        rel, href = _attr(ATTR("rel"), m.group(0)), _attr(ATTR("href"), m.group(0))
        if href and rel and set(rel.lower().split()) & LOADING_RELS:
            out.append(href)
    for m in SRCSET.finditer(text):
        out += [part.split()[0] for part in m.group(1).split(",") if part.split()]
    return out


def own_hosts_only(base):
    """N18: a page loads nothing from a host other than this site and the two analytics hosts.
    This reads the files; the Lighthouse check on every PR counts the real requests (zero third-party)."""
    p = []
    for f in public_files(base):
        if not f.endswith((".html", ".js", ".css")):
            continue
        for u in loads(_read(base, f)):
            m = HOSTED.match(u)
            if m and m.group(1).lower() not in OWN_HOSTS | ANALYTICS_HOSTS:
                p.append(f"N18 {f}: loads {u[:90]} from {m.group(1).lower()}; pages may load only from this site and the two analytics hosts")
    return sorted(set(p))


# ---------------------------------------------------------------------------------------------------- N19 cookies
COOKIE_CODE = re.compile(r"document\s*\.\s*cookie|\bcookieStore\b|http-equiv\s*=\s*[\"']?set-cookie", re.I)


def no_cookies(base):
    """N19: no page, script, header or function sets a cookie."""
    p = []
    public = set(public_files(base))   # listed once: asking again for every page made the check grow with the square of the site
    for f in site_files(base):
        if f.endswith((".html", ".js", ".mjs")) and (f.startswith("netlify/") or f in public):
            text = _read(base, f)
            if COOKIE_CODE.search(text):
                p.append(f"N19 {f}: it reads or sets a cookie; this site uses none (no cookies, no cookie banner)")
            if f.startswith("netlify/") and re.search(r"set-cookie", text, re.I):
                p.append(f"N19 {f}: a function sends a Set-Cookie header; this site uses no cookies")
    for h in nr.load(base).get("headers", []):
        if any(k.lower() == "set-cookie" for k in (h.get("values") or {})):
            p.append(f'N19 netlify.toml: the header block for {h.get("for")} sets a cookie; this site uses none')
    return sorted(set(p))


# ------------------------------------------------------------------------------------------------- the whole set
# ---------- N20: every colour pair passes WCAG AA in both themes, worked out from the design tokens ----------
# The plan names show badges, air times and Peacock buttons. DESIGN.md (section 5) holds every text and control pair to AA,
# so every pair the tokens can answer is checked here. Cards are see-through, so text on a card can sit over the brightest
# part of the glow: each pair is measured over the plain page and over every glow colour at full strength (the default
# glow, the Peacock view, the Christmas page, each show's two colours on its own page) and the lowest ratio is the one judged.
# The maths is the Phase D mockups' (v2-design/src/contrast.js); tests/test_output_rules.py checks the two agree.
# Colours that are not tokens yet (the Christmas banner, the beta page's fourth light) join when their page migrates.
# Afterglow (D-30): in dark mode a show can wear a neon colour (src/render/looks.json). Dark is then measured with the
# colours dark really draws: the tile's letters on the neon colour, the neon glow behind a show's own page, the countdown
# number, and the neon colour as a graphic (the row's colour bar, the show's icon) on a card.
TOKENS = "src/ui/tokens.css"
LOOKS = "src/render/looks.json"
AA_GRAPHIC = 3.0                               # WCAG 1.4.11: a graphic that carries meaning, against what it sits on
ICON_PATH = re.compile(r"[MmLlHhVvCcSsQqTtAaZz0-9 .,\-]+\Z")   # an icon is path data and nothing else: it is written into the page as it stands
AA_TEXT, AA_LARGE = 4.5, 3.0


def tokens(base):
    """The design tokens as four dicts: light, dark, and the Christmas page's light and dark overrides."""
    css = re.sub(r"/\*.*?\*/", "", _read(base, TOKENS), flags=re.S)

    def block(body):
        out = {}
        for part in body.split(";"):
            part = part.strip()
            if part.startswith("--") and ":" in part:
                out[part[2:part.index(":")].strip()] = part[part.index(":") + 1:].strip()
        return out
    light = re.match(r"\s*:root\{([^}]*)\}", css)
    dark = re.search(r"@media \(prefers-color-scheme:dark\)\{\s*:root\{([^}]*)\}", css)     # by what it is, not by its place: a width's block is not a theme
    hol = [block(m) for m in re.findall(r"\.holiday\{([^}]*)\}", css)]
    if not light or not dark:
        raise ValueError("%s needs a light :root block and a dark one" % TOKENS)
    light = block(light.group(1))
    return light, {**light, **block(dark.group(1))}, hol[0] if hol else {}, hol[1] if len(hol) > 1 else {}


@functools.lru_cache(maxsize=None)
def _parse(c):
    if re.fullmatch(r"#[0-9a-fA-F]{3}", c):
        c = "#" + "".join(ch * 2 for ch in c[1:])
    if re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (1.0,)
    m = re.fullmatch(r"rgba?\(([^()]+)\)", c)
    if not m:
        raise ValueError("not a plain colour: %s" % c)
    n = [float(x) for x in m.group(1).split(",")]
    return tuple(n[:3]) + (n[3] if len(n) > 3 else 1.0,)


def _rgba(c):
    return c if isinstance(c, list) else list(_parse(str(c).strip()))


def _over(top, bot):
    a = top[3]
    return [top[i] * a + bot[i] * (1 - a) for i in range(3)] + [1.0]


def _luma(c):
    v = [x / 255 for x in c[:3]]
    v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
    return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]


def ratio(a, b):
    """WCAG 2.x contrast between two opaque colours."""
    x, y = _luma(a), _luma(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


class _Theme:
    """One theme's surfaces. t: its tokens. shows: [(code, bright, deep)]. hol: the Christmas page's two headline colours."""

    def __init__(self, t, shows, hol, more_glows=()):
        self.t, self.hol, self.shows = t, hol, shows
        bg = _rgba(t["bg"])
        pct = lambda s: float(str(s).rstrip("%")) / 100

        def washes(pairs):
            return [bg] + [_over(_rgba(c)[:3] + [pct(w)], bg) for c, w in pairs if c and w]
        glows = [(t["mesh1"], t["w1"]), (t["mesh2"], t["w2"]), (t["mesh3"], t["w3"]),
                 (t["pkm1"], t["pkw"]), (t["pkm2"], t["pkw"]), (t["pkm3"], t["pkw"]), (t["hm1"], t["hw"]), (t["hm2"], t["hw"])]
        for _, c1, c2 in shows:
            glows += [(c1, t["lw1"]), (c2, t["lw2"])]
        glows += [(c, t["lw2"]) for c in more_glows]
        self.all = washes(glows)
        self.xmas = washes([(t["hm1"], t["hw"]), (t["hm2"], t["hw"])])
        self._card = _rgba(t["card"])
        # The Tonight card (Afterglow step 3) wears a tint of the first and the last show on it, --nw strong. Which shows
        # those are changes every night, so every show's colour is tried, and the card with no tint (a quiet night, and the
        # middle of the card, where both tints have faded out).
        nw = pct(t["nw"])
        self.tonight = [self.on_card] + [(lambda b, c=_rgba(c1)[:3] + [nw]: _over(c, self.on_card(b))) for c1 in dict.fromkeys(c for _, c, _ in shows)]

    def page(self, b):
        return b

    def on_card(self, b):
        return _over(self._card, b)

    def now(self, fg, over=None):
        """The lowest ratio of fg on the Tonight card, whichever shows tint it. over: a see-through fill between the words and the card."""
        fill = _rgba(over) if over else None
        return min(self.low(fg, (lambda b, s=s: _over(fill, s(b))) if fill else s) for s in self.tonight)

    def pill(self, fg, col):                   # a pill sits on a card; the Tonight card is the one with a tint, so it is the one measured
        return self.now(fg, col)

    def today(self, c1):                       # today's tile in the day strip: a show's colour, --tt strong, over the tile's card colour
        c = _rgba(c1)[:3] + [float(str(self.t["tt"]).rstrip("%")) / 100]
        return lambda b: _over(c, self.on_card(b))

    def tint(self, col, a):
        return lambda b: _over(_rgba(col)[:3] + [a], self.on_card(b))

    def wash(self, c1, base=None):
        """A show row (Afterglow step 2) at the strong end of its wash: the show's colour at full strength, over the
        row's own base (a dark or a white veil that keeps the page's glow from showing through), on a card or the Tonight card."""
        a = float(str(self.t["ws"]).rstrip("%")) / 100
        return lambda b: _over(_rgba(c1)[:3] + [a], _over(_rgba(self.t["rbase"]), (base or self.on_card)(b)))

    def on_rows(self, fg, over=None):
        """The lowest ratio of fg on any show's row, at the strong end of its wash, on a day card and on the Tonight card.
        over: a see-through fill between the words and the wash (a pill), as a colour."""
        out = []
        for c1 in dict.fromkeys(c for _, c, _ in self.shows):
            for base in self.tonight:              # a day card, and the Tonight card in every tint
                w = self.wash(c1, base)
                out.append(self.low(fg, (lambda b, w=w: _over(_rgba(over), w(b))) if over else w))
        return min(out)

    def icon(self, c1):                        # a show's icon: its colour mixed towards black by --icm (100% in dark: the colour itself)
        k = float(str(self.t["icm"]).rstrip("%")) / 100
        return "#%02x%02x%02x" % tuple(round(v * k) for v in _rgba(c1)[:3])

    def tabs(self, fg, over=None):
        """The lowest ratio of fg on the tab bar: the solid surface, --tb strong, over black and over white. over: the picked tab's fill."""
        out = []
        for back in ([0, 0, 0, 1], [255, 255, 255, 1]):
            s = _over(_rgba(self.t["solid"])[:3] + [float(str(self.t["tb"]).rstrip("%")) / 100], back)
            s = _over(_rgba(over), s) if over else s
            out.append(ratio(_over(_rgba(fg), s), s))
        return min(out)

    def solid(self, fg, tint):                 # words on a tint over the theme's solid surface: nothing behind shows through
        s = _over(_rgba(tint), _rgba(self.t["solid"]))
        return ratio(_over(_rgba(fg), s), s)

    def low(self, fg, surface, backs=None):
        """The lowest ratio of fg on that surface, over the plain page and every glow colour."""
        out, fg = [], _rgba(fg)
        for b in (backs or self.all):
            s = surface(b)
            out.append(ratio(_over(fg, s), s))
        return min(out)

    def flat(self, fg, bg):
        return ratio(_rgba(fg), _rgba(bg))


def contrast_pairs(*args, **kw):
    """_pairs(), worked out once for the same colours: a million small sums, and a test run asks for them many times."""
    key = repr((args, kw))
    if key not in _PAIRS:
        _PAIRS[key] = _pairs(*args, **kw)
    return [dict(r) for r in _PAIRS[key]]


_PAIRS = {}


def _pairs(light, dark, shows, hol_light=None, hol_dark=None, more_glows=(), dark_shows=None):
    """Every pair as {group, what, need, light, dark}. group: badge, time, peacock (the three the plan names) or other.
    dark_shows: the shows as dark mode draws them (a neon colour in place of the bright one); left out, the same as light."""
    A = _Theme(light, shows, {**light, **(hol_light or {})}, more_glows)
    B = _Theme(dark, dark_shows or shows, {**dark, **(hol_light or {}), **(hol_dark or {})}, more_glows)
    rows = []

    def add(group, what, need, f):
        rows.append({"group": group, "what": what, "need": need, "light": f(A), "dark": f(B)})
    add("other", "Main text on the page", AA_TEXT, lambda x: x.low(x.t["ink"], x.page))
    add("other", "Second-line text on the page", AA_TEXT, lambda x: x.low(x.t["mute"], x.page))
    add("other", "Fine print on the page", AA_TEXT, lambda x: x.low(x.t["faint"], x.page))
    add("other", "Main text on a card", AA_TEXT, lambda x: x.low(x.t["ink"], x.on_card))
    add("other", "Second-line text on a card", AA_TEXT, lambda x: x.low(x.t["mute"], x.on_card))
    add("other", "Fine print on a card", AA_TEXT, lambda x: x.low(x.t["faint"], x.on_card))
    add("time", "Air time on a day card", AA_TEXT, lambda x: x.low(x.t["time"], x.on_card))
    add("time", "Air time on the Tonight card", AA_TEXT, lambda x: x.now(x.t["time"]))
    add("other", "Second-line text on the Tonight card", AA_TEXT, lambda x: x.now(x.t["mute"]))
    add("other", "Text link on a card", AA_TEXT, lambda x: x.low(x.t["link"], x.on_card))
    add("other", "Text link on the Tonight card", AA_TEXT, lambda x: x.now(x.t["link"]))
    add("other", "Day name on a card (large text)", AA_LARGE, lambda x: x.low(x.t["dn"], x.on_card))
    # Afterglow step 3: in light the Tonight heading stays pink to violet; in dark it wears the card's show colours, and plain text on a quiet night
    add("other", "Tonight heading (large text): the pink end in light, the lowest show colour in dark", AA_LARGE,
        lambda x: min([x.now(c1) for _, c1, _ in x.shows] or [x.now(x.t["ink"])]) if x is B else x.now(x.t["accent"]))
    add("other", "Tonight heading (large text): the violet end in light, plain on a quiet night in dark", AA_LARGE,
        lambda x: x.low(x.t["ink"], x.on_card) if x is B else x.now(x.t["accent2"]))
    add("other", "Gradient headline word, pink end (large text)", AA_LARGE, lambda x: x.low(x.t["accent"], x.page))
    add("other", "Gradient headline word, violet end (large text)", AA_LARGE, lambda x: x.low(x.t["accent2"], x.page))
    add("other", "Status: Confirmed", AA_TEXT, lambda x: x.pill(x.t["ok"], x.t["ok-bg"]))
    # the consistency pass (D-42): a pill's tint sits on a solid fill on every page, and Reported has a colour of its own.
    # Both are measured: the tint on the card behind it (the harder one), and on its own fill.
    add("other", "Status: Listing", AA_TEXT, lambda x: min(x.pill(x.t["mute"], x.t["track"]), x.solid(x.t["mute"], x.t["track"])))
    add("other", "Status: Reported", AA_TEXT, lambda x: min(x.pill(x.t["rep"], x.t["rep-bg"]), x.solid(x.t["rep"], x.t["rep-bg"])))
    add("other", "Status: Unconfirmed", AA_TEXT, lambda x: x.pill(x.t["bad"], x.t["bad-bg"]))
    add("peacock", "Peacock: Watch on Peacock and the Peacock switch, gold start", AA_TEXT, lambda x: x.flat(x.t["on-gold"], x.t["g1"]))
    add("peacock", "Peacock: Watch on Peacock and the Peacock switch, gold end", AA_TEXT, lambda x: x.flat(x.t["on-gold"], x.t["g2"]))
    add("peacock", "Peacock: Watch in a list (tinted gold)", AA_TEXT, lambda x: x.pill(x.t["gold-text"], x.t["gold-tint"]))
    add("peacock", "Peacock: the coming line, on the page or a card", AA_TEXT, lambda x: min(x.low(x.t["pkc"], x.page), x.now(x.t["pkc"])))
    add("peacock", "Peacock: the On Peacock now tag", AA_TEXT, lambda x: x.now(x.t["gold-text"]))
    add("other", "Switch, main button and picked chip, cyan end", AA_TEXT, lambda x: x.flat(x.t["on-fill"], x.t["fill1"]))
    add("other", "Switch, main button and picked chip, violet end", AA_TEXT, lambda x: x.flat(x.t["on-fill"], x.t["fill2"]))
    add("other", "Iconic chip", AA_TEXT, lambda x: x.low(x.t["accent"], x.tint(x.t["accent"], .08)))
    if hol_light:
        add("other", "Christmas page: red headline end (large text)", AA_LARGE, lambda x: x.low(x.hol["accent"], x.page, x.xmas))
        add("other", "Christmas page: pink headline end (large text)", AA_LARGE, lambda x: x.low(x.hol["accent2"], x.page, x.xmas))
    if shows:
        add("other", "Christmas pick: second-line text over the show's colour wash (lowest show)", AA_TEXT,
            lambda x: min(x.low(x.t["mute"], x.tint(c1, float(x.t["lit"].rstrip("%")) / 100), x.xmas) for _, c1, _ in x.shows))
    if shows:                                  # a countdown cell is the track colour on a premiere card; in dark its number wears the show's colour (D-23)
        cell = lambda x: (lambda b: _over(_rgba(x.t["track"]), x.on_card(b)))
        add("other", "Countdown number on a premiere card (large text; in dark, the lowest show colour)", AA_LARGE,
            lambda x: min(x.low(c1, cell(x)) for _, c1, _ in x.shows) if x is B else x.low(x.t["ink"], cell(x)))
    if shows:                                  # Afterglow step 2: everything a show row writes sits on a wash of the show's colour
        add("time", "Air time and show name on a show row's wash (lowest show)", AA_TEXT, lambda x: min(x.on_rows(x.t["time"]), x.on_rows(x.t["ink"])))
        add("other", "Episode title, summary and the arrow on a show row's wash (lowest show)", AA_TEXT, lambda x: x.on_rows(x.t["mute"]))
        add("other", "Season pill on a show row's wash (lowest show)", AA_TEXT, lambda x: x.on_rows(x.t["mute"], x.t["pill"]))
        # in a row a pill has a solid fill under its tint, so the wash does not reach it
        add("other", "Status in a show row: Listing", AA_TEXT, lambda x: x.solid(x.t["mute"], x.t["track"]))
        add("other", "Status in a show row: Reported", AA_TEXT, lambda x: x.solid(x.t["rep"], x.t["rep-bg"]))
        add("other", "Status in a show row: Unconfirmed", AA_TEXT, lambda x: x.solid(x.t["bad"], x.t["bad-bg"]))
        add("other", "Status in a show row: Confirmed", AA_TEXT, lambda x: x.solid(x.t["ok"], x.t["ok-bg"]))
        # with no fill of its own since D-42, the coming line is measured on the wash itself
        add("peacock", "Peacock: the coming line in an open show row (lowest show)", AA_TEXT, lambda x: x.on_rows(x.t["pkc"]))
        add("other", "Trailer link: the site's name on its tile", AA_TEXT, lambda x: x.low(x.t["mute"], cell(x)))
        add("other", "Trailer link: the film strip on its tile (a graphic; lowest show)", AA_GRAPHIC, lambda x: min(x.low(x.icon(c1), cell(x)) for _, c1, _ in x.shows))
        add("other", "A show's icon on its chip (a graphic; lowest show)", AA_GRAPHIC, lambda x: min(x.low(x.icon(c1), lambda b, s=s: _over(_rgba(x.t["rbase"]), s(b))) for s in (x.page, x.on_card) for _, c1, _ in x.shows))
        add("other", "Pill link in an open show row (lowest show)", AA_TEXT,
            lambda x: min(min(x.low(x.t["ink"], (lambda b, w=x.wash(c1, base), c=_rgba(c1)[:3] + [.14]: _over(c, w(b)))) for base in x.tonight) for _, c1, _ in x.shows))
        add("other", "A show's icon on its own row's wash (a graphic; lowest show)", AA_GRAPHIC,
            lambda x: min(min(x.low(x.icon(c1), x.wash(c1, base)) for base in x.tonight) for _, c1, _ in x.shows))
        # Afterglow step 3: the Tonight card's own parts, and the day strip under it
        add("other", "Tonight card: the pill (Starts in 20 min)", AA_TEXT, lambda x: x.now(x.t["ink"], x.t["card2"]))
        # a tile is the card colour on the page, so its words are the "on a card" pairs above
        add("other", "Day strip: a show's dot on a tile (a graphic; lowest show)", AA_GRAPHIC, lambda x: min(x.low(x.icon(c1), x.on_card) for _, c1, _ in x.shows))
        add("other", "Day strip: the weekday, the number and the dots on today's tile, in tonight's colours (lowest show)", AA_TEXT,
            lambda x: min(x.low(x.t["ink"], x.today(c1)) for _, c1, _ in x.shows))
    if hol_light:
        add("other", "Christmas page: Iconic chip, red", AA_TEXT,
            lambda x: x.low(x.hol["accent"], lambda b: _over(_rgba(x.hol["accent"])[:3] + [.08], x.on_card(b)), x.xmas))
    # Afterglow step 4: the tab bar floats over whatever the page scrolls under it, and its glass lets --tb's rest of that
    # through. So its words are measured over the two ends of what can be there: black and white.
    add("other", "Tab bar: a tab's words and icon, over the darkest and the brightest a page can put under it", AA_TEXT, lambda x: x.tabs(x.t["mute"]))
    add("other", "Tab bar: the picked tab", AA_TEXT, lambda x: x.tabs(x.t["ink"], x.t["track"]))
    add("other", "More sheet: a link", AA_TEXT, lambda x: x.flat(x.t["ink"], x.t["solid"]))
    bar = lambda x: (lambda b: _over(_rgba(x.t["bar"]), b))
    add("other", "The logo's second word on the top bar, pink end", AA_TEXT, lambda x: x.low(x.t["accent"], bar(x)))
    add("other", "The logo's second word on the top bar, violet end", AA_TEXT, lambda x: x.low(x.t["accent2"], bar(x)))
    add("other", "Keyboard focus ring against the page", AA_LARGE, lambda x: x.low(x.t["focus"], x.page))
    return rows


def tile_pairs(shows, ink):
    """Show tiles: dark letters on a glossy tile that runs from the show's bright colour to it with about 10% of its deep colour."""
    INK, out = _rgba(ink), []
    for code, c1h, c2h in shows:
        c1, c2 = _rgba(c1h), _rgba(c2h)
        mix = [c1[i] * .9 + c2[i] * .1 for i in range(3)] + [1.0]
        out.append({"code": code, "c1": c1h, "c2": c2h, "ratio": min(ratio(INK, c1), ratio(INK, mix))})
    return sorted(out, key=lambda r: r["ratio"])


def show_colours(base):
    """[(code, bright, deep)] for every show in data.js, each colour pair once."""
    from src.data import loader
    seen, out = set(), []
    for row in loader.data(base)["SHOWS"].values():
        key = (row[0], row[1], row[2])
        if key not in seen:
            seen.add(key)
            out.append(key)
    return out


def extras_colours(base):
    """[(code, bright, deep)] for every franchise the Extras pages draw (src/pages/extras/shows.json), each pair once.
    The same badge, tile and page-glow rules apply to them as to the shows in data.js."""
    seen, out = set(), []
    for key, row in json.loads(_read(base, EXTRAS_SHOWS)).items():
        if key.startswith("_"):
            continue
        if not (isinstance(row, list) and len(row) == 3 and all(isinstance(x, str) for x in row) and HEX.match(row[1]) and HEX.match(row[2])):
            raise ValueError("%s: %s must be [code, bright colour, deep colour] with #rrggbb colours" % (EXTRAS_SHOWS, key))
        if tuple(row) not in seen:
            seen.add(tuple(row))
            out.append(tuple(row))
    return out


def looks(base):
    """src/render/looks.json, checked: {"shows": {name: {neon, icon, light, band}}, "icons": {name: path data}}.
    A wrong shape raises ValueError, because the builders write these values into every page as they stand."""
    d = json.loads(_read(base, LOOKS))
    if not (isinstance(d, dict) and isinstance(d.get("shows"), dict) and isinstance(d.get("icons"), dict)):
        raise ValueError("%s needs a shows list and an icons list" % LOOKS)
    for name, path in d["icons"].items():
        if not (re.fullmatch(r"[a-z]+", name) and isinstance(path, str) and path and ICON_PATH.match(path)):
            raise ValueError("%s: the icon %s must be plain path data (letters M L H V C S Q T A Z, numbers, spaces, commas, dots and minus signs)" % (LOOKS, name))
    seen = set()
    for name, v in d["shows"].items():
        if not isinstance(v, dict) or not v or set(v) - {"neon", "icon", "light", "band"}:
            raise ValueError("%s: %s may hold neon, icon, light and band, and nothing else" % (LOOKS, name))
        if "neon" in v and not (isinstance(v["neon"], str) and HEX.match(v["neon"])):
            raise ValueError("%s: %s's neon colour must be #rrggbb" % (LOOKS, name))
        if "light" in v and not (isinstance(v["light"], list) and len(v["light"]) == 2 and all(isinstance(x, str) and HEX.match(x) for x in v["light"])):
            raise ValueError("%s: %s's light pair must be [bright colour, deep colour], both #rrggbb" % (LOOKS, name))
        if "band" in v and not (isinstance(v["band"], list) and len(v["band"]) == 2 and all(type(x) is int and 10 <= x <= 70 for x in v["band"])):
            raise ValueError("%s: %s's band must be [light, dark], two whole percents from 10 to 70" % (LOOKS, name))
        if "icon" in v and v["icon"] not in d["icons"]:
            raise ValueError("%s: %s asks for the icon %s, which the icons list does not have" % (LOOKS, name, v["icon"]))
        if _look_key(name) in seen:
            raise ValueError("%s lists %s twice" % (LOOKS, name))
        seen.add(_look_key(name))
    return d


def _look_key(name):
    return re.sub(r"[^a-z0-9]", "", str(name).lower())   # "RHOSLC" in data.js and "rhoslc" in Extras are one show (the same rule as src/build/looks.js)


def dressed(base):
    """The shows as the pages draw them (D-30): two lists of (code, bright, deep), for light and for dark.
    Each show in data.js and each Extras franchise, with looks.json on top: its light pair when it gives one, and in dark
    its neon colour in place of the bright one. A show only looks.json has (it is off the schedule) joins with its light pair."""
    from src.data import loader
    L = {_look_key(k): v for k, v in looks(base)["shows"].items()}
    named = [(name, row[0], row[1], row[2]) for name, row in loader.data(base)["SHOWS"].items()]
    named += [(key, row[0], row[1], row[2]) for key, row in json.loads(_read(base, EXTRAS_SHOWS)).items() if not key.startswith("_")]
    extras_colours(base)                       # the shape check for the Extras colours
    met = {_look_key(n[0]) for n in named}
    named += [(name, name, v["light"][0], v["light"][1]) for name, v in looks(base)["shows"].items() if _look_key(name) not in met and "light" in v]
    light, dark = [], []
    for name, code, c1, c2 in named:
        v = L.get(_look_key(name), {})
        c1, c2 = v.get("light", [c1, c2])
        row = (code, c1, c2)
        if row not in light:
            light.append(row)
            dark.append((code, v.get("neon", c1), c2))
    return light, dark


def graphic_pairs(dark, dark_shows, hol=None):
    """Dark mode: each show's colour as a graphic on a card (the colour bar, the icon), over the page and every glow."""
    B = _Theme(dark, dark_shows, hol or dark)
    return sorted(({"code": code, "c1": c1, "ratio": B.low(c1, B.on_card)} for code, c1, _ in dark_shows), key=lambda r: r["ratio"])


def contrast(base):
    """N20: a colour pair for show badges, air times, Peacock buttons or any other token pair is under WCAG AA in either theme."""
    try:
        light, dark, hol_l, hol_d = tokens(base)
    except OSError:
        return ["N20 %s is missing, so the contrast of the design tokens cannot be checked" % TOKENS]
    except ValueError as e:
        return ["N20 %s" % e]
    try:
        _read(base, EXTRAS_SHOWS)              # Phase 4A: the colours Extras draws its franchises with are held to the same rules
    except OSError:
        return ["N20 %s is missing, so the contrast of the Extras franchise colours cannot be checked" % EXTRAS_SHOWS]
    try:
        _read(base, LOOKS)                     # Afterglow: the neon colours dark mode draws are held to them too
    except OSError:
        return ["N20 %s is missing, so the contrast of the neon show colours cannot be checked" % LOOKS]
    try:
        shows, neon = dressed(base)
    except ValueError as e:                    # (a JSON error is a ValueError too)
        return ["N20 %s" % e if str(e).startswith("src/") else "N20 %s: %s" % (LOOKS, e)]
    try:
        rows, tiles = contrast_pairs(light, dark, shows, hol_l, hol_d, dark_shows=neon), tile_pairs(shows, light["badge-ink"])
        night = [t for t in tile_pairs(neon, dark["badge-ink"]) if (t["code"], t["c1"], t["c2"]) not in shows]
        lines = graphic_pairs(dark, neon, {**dark, **hol_l, **hol_d})
    except KeyError as e:
        return ["N20 %s has no --%s token, and the contrast check needs it" % (TOKENS, e.args[0])]
    except ValueError as e:
        return ["N20 %s: %s" % (TOKENS, e)]
    p = []
    for r in rows:
        for theme in ("light", "dark"):
            if r[theme] < r["need"]:
                p.append("N20 contrast: %s is %.2f to 1 in %s (WCAG AA needs %s)" % (r["what"], r[theme], theme, ("%g" % r["need"])))
    for t in tiles:
        if t["ratio"] < AA_TEXT:
            p.append("N20 contrast: the %s show tile's dark letters on %s are %.2f to 1 (WCAG AA needs 4.5)" % (t["code"], t["c1"], t["ratio"]))
    for t in night:
        if t["ratio"] < AA_TEXT:
            p.append("N20 contrast: the %s show tile's dark letters on its neon colour %s are %.2f to 1 in dark (WCAG AA needs 4.5)" % (t["code"], t["c1"], t["ratio"]))
    for t in lines:
        if t["ratio"] < AA_GRAPHIC:
            p.append("N20 contrast: the %s show's colour %s as a bar or an icon on a card is %.2f to 1 in dark (WCAG needs 3)" % (t["code"], t["c1"], t["ratio"]))
    return p


# ================================================================================================================
# Phase 2: the checks that hold a page v2's own build makes
# ================================================================================================================
MIGRATED = ["index.html", "wwhl.html", "holiday-schedule.html", "premieres.html", "about.html", "widget.html", "developers.html"]   # the pages v2 builds whatever the data says. Each phase adds its pages; at cutover it is every page (PLAN 5.4, R-11)
# Phase 3B: three more pages v2 builds, which are kept out of search and out of the stats on purpose, as they were in v1.
# N16 holds their robots tag. They carry no share tags (PLAN 2.7.9: "every public page, not /me, 404 or beta") and load
# no analytics, so N06 does not apply to them and N07 holds the opposite: they must not load either script.
# Phase 4A: the five Extras pages v2 builds. Phase 4B: the Watch guide and one guide per franchise, so every Extras
# page is v2's. The franchise guides follow data/extras/franchises.json, which main owns: a franchise added there gets
# a page, and that page is held to every rule here. src/build/extras.py lists the same pages;
# tests/test_extras_pages.py holds the two lists together.
EXTRAS_FIVE = ["extras/index.html", "extras/iconic/index.html", "extras/watch/christmas/index.html",
               "extras/trips/index.html"]   # the RHOBH Season 1 guide was the fifth until Dec 30, 2026: it is part of the Beverly Hills rewatch guide now
EXTRAS_WATCH = "extras/watch/index.html"


def _franchise_pages():
    with open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "extras", "franchises.json"), encoding="utf-8") as f:
        return ["extras/watch/%s/index.html" % x["key"] for x in json.load(f)["franchises"]]


EXTRAS_FRANCHISES = _franchise_pages()
EXTRAS_SPOTS = "extras/spots/index.html"   # Bravo Spots (Dec 25, 2026)
def _holiday_pages():
    """The holiday guides (Dec 26, 2026): the index, then one page per holiday with a page key."""
    with open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "extras", "editorial", "holidays.json"), encoding="utf-8") as f:
        return ["extras/watch/holidays/index.html"] + ["extras/watch/%s/index.html" % h["page"] for h in json.load(f)["holidays"] if h["page"]]


EXTRAS_HOLIDAYS = _holiday_pages()
EXTRAS_CONFESSIONAL = "extras/confessional/index.html"   # the webcam booth (Dec 27, 2026)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts", "extras"))
import rewatch  # noqa: E402  (which rewatch pages there are, and IN_SEARCH, which of them search engines may list)


def _rewatch_pages():
    """The rewatch guides (Dallas Dec 28, 2026; every franchise from Dec 30): /extras/rewatch/, then each guide's hub,
    one page per season, its cast and party pages and, when it has one, its tour, in franchises.json's order."""
    # a season that starts airing gets its page from here too, before anyone has written it up
    return ["extras/rewatch/index.html"] + [p for k in rewatch.keys() for p in rewatch.pages(k)] + rewatch.order_pages()   # every city in one list, by air date


EXTRAS_REWATCH = _rewatch_pages()
EXTRAS_WWHL = ["extras/wwhl-guests/index.html"] + ["extras/wwhl-guests/%d/index.html" % y for y in range(2027, 2008, -1)]   # the WWHL guest archive (Dec 30, 2026): the search, then a page a year
EXTRAS_DICT = ["extras/dictionary/index.html"] + [f"extras/dictionary/{g}/index.html" for g in ("a-b", "c-d", "e-g", "h-k", "l-n", "o-r", "s", "t-z")]   # the Housewives Dictionary (Jan 1, 2027): the cover, then its pages by letter
EXTRAS = EXTRAS_FIVE + [EXTRAS_WATCH] + EXTRAS_FRANCHISES + [EXTRAS_SPOTS] + EXTRAS_HOLIDAYS + [EXTRAS_CONFESSIONAL] + EXTRAS_REWATCH + EXTRAS_WWHL + EXTRAS_DICT
EXTRAS_ONLY = ["assets/extras.css", "assets/trips.js", "assets/watch.js", "assets/spots.js", "assets/confessional.js", "assets/rewatch.js", "assets/wwhl.js", "assets/dictionary.js"]   # what only Extras pages load: the worker saves these when asked, not at install
WEST = "assets/west.js"   # West Coast times: loaded by site.js for a browser on Pacific time, never by a tag in a page
EXTRAS_SHOWS = "src/pages/extras/shows.json"             # the franchise colours Extras pages draw with
MIGRATED += EXTRAS
UNLISTED = ["me.html", "404.html", "beta/slc-receipts/index.html"]
UTILITY = ["premieres.html", "about.html", "widget.html", "developers.html"] + UNLISTED   # v2's pages that are not a schedule (Phase 3B)
SHOW_KINDS = {"wwhl.html": "wwhl", "holiday-schedule.html": "holiday"}


def migrated(base):
    """Every page v2's own code built in this folder: MIGRATED and UNLISTED, plus the show pages, whose set follows
    data.js (showpages.json is the build's own list of them; Phase 3A)."""
    out = MIGRATED + UNLISTED
    try:
        out += [p + ".html" for p in json.loads(_read(base, "showpages.json")) if isinstance(p, str) and p + ".html" not in out]
    except (OSError, ValueError):
        pass
    return out


def show_pages(base):
    """The migrated pages a show's schedule lives on, as [(file, kind)]: kind is "show", "wwhl" or "holiday"."""
    return [(f, SHOW_KINDS.get(f, "show")) for f in migrated(base) if f != "index.html" and f not in UTILITY and f not in EXTRAS]
SITE_NAME = "Clubhouse Tonight"
OG_IMAGE = SITE + "/og.jpg?v=3"
BING = "7765178C1DBE782AD28A32F0FE0C4DCD"


def _els(root, tag):
    """Every <tag> in the document, the head included (dom's own search only looks at what a reader sees)."""
    return [n for n in _every(root) if n.tag == tag]


@functools.lru_cache(maxsize=400)
def _every(root):
    return tuple(root.walk(False))


def _inner(node):
    return "".join(k for k in node.kids if isinstance(k, str))


def _meta(root, key):
    """The content of every <meta name=key> or <meta property=key>."""
    return [n.get("content", "") for n in _els(root, "meta") if key in (n.get("name"), n.get("property"))]


def _canonical(root):
    return [n.get("href", "") for n in _els(root, "link") if (n.get("rel") or "").lower() == "canonical"]


def _own_scripts(base, root):
    """The text of every script a page runs: its inline scripts and the site's own files it links."""
    out = []
    for n in _els(root, "script"):
        src = n.get("src")
        if src is None:
            if (n.get("type") or "").strip().lower() in JS_TYPES:
                out.append(_inner(n))
        elif src.startswith("/") and not src.startswith("//"):
            ref = src.split("?", 1)[0].split("#", 1)[0].lstrip("/")
            if os.path.isfile(os.path.join(base, ref)):
                out.append(_read(base, ref))
    return out


# ------------------------------------------------------------------------------- N05 JSON-LD matches the page
LD = "application/ld+json"


def _show_ld(f, kind, root, blocks, fed):
    """N05 on a show page, /wwhl or /holiday-schedule (Phase 3A): the TVSeries, WebPage and FAQPage blocks against the page."""
    p = []
    facts = page_facts.tagged(root, hidden=True)
    first = lambda path: next((v for k, v in facts if k == path), None)
    same = lambda v: page_facts.say("x/text", v or "")
    by = lambda t: [b for b in blocks if isinstance(b, dict) and b.get("@type") == t]
    canon = _canonical(root)
    title = same(" ".join(_inner(t) for t in _els(root, "title")))
    web = by("WebPage")
    if len(web) != 1:
        p.append(f"N05 {f}: the page must carry one WebPage JSON-LD block, found {len(web)}")
    else:
        ld = web[0]
        if [ld.get("url")] != canon:
            p.append(f"N05 {f}: the WebPage JSON-LD says the page is at {ld.get('url')!r}, its canonical says {canon[0] if canon else 'nothing'!r}")
        if same(ld.get("name")) != title:
            p.append(f"N05 {f}: the WebPage JSON-LD names the page {ld.get('name')!r}, its <title> says {title!r}")
        try:
            day = dt.date.fromisoformat(str(ld.get("dateModified")))
        except ValueError:
            day = None
            p.append(f"N05 {f}: the WebPage JSON-LD's dateModified {ld.get('dateModified')!r} is not a date")
        if day:
            if fed != day.isoformat():
                p.append(f"N05 {f}: the JSON-LD says the page changed on {day.isoformat()}, schedule.json says it was updated {fed}")
            said, shown = "%s %d" % (day.strftime("%b"), day.day), first("updated")
            if not shown or not re.search(r"\b%s\b" % re.escape(said), shown):
                p.append(f"N05 {f}: the JSON-LD says the page changed on {said}, the page itself says {shown or 'nothing'!r}")
    series = by("TVSeries")
    if kind == "holiday":
        if series:
            p.append(f"N05 {f}: the holiday schedule is not one show's page, but it carries a TVSeries JSON-LD block")
    elif len(series) != 1:
        p.append(f"N05 {f}: a show's page must carry one TVSeries JSON-LD block, found {len(series)}")
    else:
        ld, name = series[0], first("full") or first("h1")
        if [ld.get("url")] != canon:
            p.append(f"N05 {f}: the TVSeries JSON-LD says the show's page is at {ld.get('url')!r}, the canonical says {canon[0] if canon else 'nothing'!r}")
        if same(ld.get("name")) != name:
            p.append(f"N05 {f}: the TVSeries JSON-LD names the show {ld.get('name')!r}, the page's heading says {name!r}")
        cast = first("cast[1]/text") or ""
        for a in ld.get("actor") or []:
            if same(a.get("name")) not in cast:
                p.append(f"N05 {f}: the TVSeries JSON-LD lists {a.get('name')!r} in the cast, and the page's cast line does not name them")
        m = re.match(r"^Season (\d+) Cast$", first("cast[1]/h2") or "")
        if m and ld.get("numberOfSeasons") != int(m.group(1)):
            p.append(f"N05 {f}: the TVSeries JSON-LD says {ld.get('numberOfSeasons')} seasons, the page shows the Season {m.group(1)} cast")
    shown = [(v, next((a for k, a in facts if k == path[:-1] + "a"), "")) for path, v in facts if re.match(r"^answers\[1\]/qa\[\d+\]/q$", path)]
    faq = by("FAQPage")
    said = [(same(q.get("name")), same((q.get("acceptedAnswer") or {}).get("text"))) for b in faq for q in b.get("mainEntity") or []]
    if len(faq) > 1:
        p.append(f"N05 {f}: the page carries {len(faq)} FAQPage JSON-LD blocks; a search engine reads one")
    for q, a in said:
        if (q, a) not in shown:
            p.append(f"N05 {f}: the FAQPage JSON-LD answers {q!r} with {a[:70]!r}, and the page's Quick Answers do not say that")
    for q, a in shown:
        if (q, a) not in said:
            p.append(f"N05 {f}: Quick Answers asks {q!r} and the FAQPage JSON-LD does not carry that question with that answer")
    return p


def json_ld(base):
    """N05: a page's JSON-LD must say what the page says. Every block on every page must at least parse; a search
    engine drops one that does not. On the homepage the WebSite block is held to the page: its address is the
    canonical, its name is the site name the share tags give, and dateModified is the day the page says it was updated.
    On a show page, /wwhl and /holiday-schedule (Phase 3A): the WebPage block is the page (address, title, the day it
    was updated), the TVSeries block is the show the heading names, with the cast the page lists, and the FAQPage block
    is the page's Quick Answers, question for question."""
    p = []
    shows = dict(show_pages(base))
    try:
        fed = json.loads(_read(base, "schedule.json")).get("updated")
    except (OSError, ValueError):
        fed = None
    for f in pages(base):
        text = _read(base, f)
        if LD not in text and f not in MIGRATED and f not in shows:
            continue
        root = dom.parse(text)
        blocks = []
        for n in _els(root, "script"):
            if (n.get("type") or "").strip().lower() == LD:
                try:
                    blocks.append(json.loads(_inner(n)))
                except ValueError as ex:
                    p.append(f"N05 {f}: a JSON-LD block is not valid JSON ({ex}), so search engines drop it")
        if f in shows:
            p += _show_ld(f, shows[f], root, blocks, fed)
        if f != "index.html" or f not in MIGRATED:
            continue
        sites = [b for b in blocks if isinstance(b, dict) and b.get("@type") == "WebSite"]
        if len(sites) != 1:
            p.append(f"N05 {f}: the homepage must carry one WebSite JSON-LD block, found {len(sites)}")
            continue
        ld, canon, names = sites[0], _canonical(root), _meta(root, "og:site_name")
        if [ld.get("url")] != canon:
            p.append(f"N05 {f}: the JSON-LD says the site is at {ld.get('url')!r}, the page's canonical says {canon[0] if canon else 'nothing'!r}")
        if [ld.get("name")] != names:
            p.append(f"N05 {f}: the JSON-LD names the site {ld.get('name')!r}, the share tags say {names[0] if names else 'nothing'!r}")
        pub = ld.get("publisher") or {}
        if pub and pub.get("url") != ld.get("url"):
            p.append(f"N05 {f}: the JSON-LD's publisher address {pub.get('url')!r} is not the site's {ld.get('url')!r}")
        try:
            day = dt.date.fromisoformat(str(ld.get("dateModified")))
        except ValueError:
            p.append(f"N05 {f}: the JSON-LD's dateModified {ld.get('dateModified')!r} is not a date")
            continue
        if fed != day.isoformat():
            p.append(f"N05 {f}: the JSON-LD says the page changed on {day.isoformat()}, schedule.json says it was updated {fed}")
        shown = [v for path, v in page_facts.tagged(root) if path == "updated"]
        said = "%s %d" % (day.strftime("%b"), day.day)
        if not shown or not re.search(r"\b%s\b" % re.escape(said), shown[0]):
            p.append(f"N05 {f}: the JSON-LD says the page changed on {said}, the page itself says {shown[0] if shown else 'nothing'!r}")
    return p


# ---------------------------------------------------------------------------------------------- N06 share tags
def share_tags(base, only=None):
    """N06: a public page v2 builds (the homepage; since Phase 3A the show pages, /wwhl and /holiday-schedule; since
    Phase 3B /about, /widget and /developers) carries its canonical address, the share image at og.jpg?v=3, the site
    name and a twitter:card; the homepage also carries Bing's ownership tag. /me, the 404 page and the beta page are
    not public pages and carry none of it (PLAN 2.7.9). A page v1 still built was skipped until it moved (PLAN 5.4);
    since Phase 4B, which moved the Watch guide and the franchise guides, there is none."""
    p = []
    for f in (only if only is not None else [x for x in migrated(base) if x not in UNLISTED]):
        if not os.path.isfile(os.path.join(base, f)):
            p.append(f"N06 {f}: the page is missing")
            continue
        root = dom.parse(_read(base, f))
        want = SITE + nr.addresses(f)[0]
        canon = _canonical(root)
        if canon != [want]:
            p.append(f"N06 {f}: the canonical address must be {want} (once), found {canon or 'none'}")
        for key, need in (("og:image", OG_IMAGE), ("og:site_name", SITE_NAME), ("og:url", want)):
            got = _meta(root, key)
            if got != [need]:
                p.append(f"N06 {f}: {key} must be {need!r} (once), found {got or 'none'}")
        if not [c for c in _meta(root, "twitter:card") if c]:
            p.append(f"N06 {f}: the page has no twitter:card tag, so a shared link shows no picture")
        if f == "index.html" and _meta(root, "msvalidate.01") != [BING]:
            p.append(f"N06 {f}: Bing's ownership tag (msvalidate.01) must be {BING}, found {_meta(root, 'msvalidate.01') or 'none'}")
    return p


# ------------------------------------------------------------------------------------------------ N07 analytics
CF_TOKEN = "e327c2f1f9b24f13bec12fed2dfbdeb0"
UMAMI_ID = "cfb9dce1-a6ac-41b5-8f97-0c982d277fe9"
DOMAINS = "clubhousetonight.com,www.clubhousetonight.com"
OLD_HOST = "bravo.bunkrich.com"     # the address before Dec 2026; counting it would report visits to a site that is gone
OPT_OUT = "umami.disabled"
CF_HOST, UMAMI_SCRIPT = "static.cloudflareinsights.com", "cloud.umami.is/script.js"
_CF = re.compile(r"""token\\?["']?\s*[:=]\s*\\?["']([^"'\\]*)""", re.I)                       # {"token":"x"}, token:"x", CF_TOKEN = "x"
_UM = re.compile(r"""(?:website-?id|UMAMI_ID)["']?\s*[:=]\s*["']([^"']*)""", re.I)             # data-website-id="x", websiteId="x", UMAMI_ID = "x"
_DM = re.compile(r"""(?:data-domains|dataset\.domains|\bDOMAINS|(?<![\w.-])domains)\s*[:=]\s*["']([^"']*)""")   # the same three ways


def analytics(base):
    """N07: every file that loads the two analytics scripts uses the one Cloudflare token, the one Umami ID and the
    one data-domains value, and reads the owner's opt-out first. /me sets the opt-out, and so does /?me on the homepage."""
    p = []
    files = [f for f in public_files(base) if f.endswith((".html", ".js")) and not f.startswith(MOCKUPS)]
    for f in files:
        text = _read(base, f)
        if OLD_HOST in text:
            p.append(f"N07 {f}: it still names {OLD_HOST}, the site's old address")
        cf, um = CF_HOST in text, UMAMI_SCRIPT in text
        if not (cf or um):
            continue
        for label, rx, want, on in (("Cloudflare token", _CF, CF_TOKEN, cf), ("Umami website ID", _UM, UMAMI_ID, um), ("data-domains value", _DM, DOMAINS, um)):
            got = sorted(set(rx.findall(text)))
            if on and not got:
                p.append(f"N07 {f}: it loads the analytics script but its {label} could not be found")
            for g in got:
                if g != want:
                    p.append(f"N07 {f}: the {label} is {g!r}, and the only one allowed is {want!r}")
        if OPT_OUT not in text:
            p.append(f"N07 {f}: it loads analytics without reading {OPT_OUT} first, so /me would no longer keep the owner's own visits out")
    if os.path.isfile(os.path.join(base, "me.html")):
        me = _read(base, "me.html")
        if OPT_OUT not in me or "localStorage.setItem(" not in me:
            p.append(f"N07 me.html: /me no longer sets {OPT_OUT}, so it cannot turn the owner's own visits off")
    else:
        p.append("N07 me.html: the /me page is missing")
    for f in migrated(base):
        if not os.path.isfile(os.path.join(base, f)):
            continue
        ran = "\n".join(_own_scripts(base, dom.parse(_read(base, f))))
        if f in UNLISTED:   # /me, the 404 page and the beta page were never counted, and /me must not count the visit that turns counting off
            for host, name in ((CF_HOST, "Cloudflare Web Analytics"), (UMAMI_SCRIPT, "Umami")):
                if host in ran:
                    p.append(f"N07 {f}: this page is kept out of the stats on purpose, and its scripts now load {name}")
            continue
        for host, name in ((CF_HOST, "Cloudflare Web Analytics"), (UMAMI_SCRIPT, "Umami")):
            if host not in ran:
                p.append(f"N07 {f}: the {'homepage' if f == 'index.html' else 'page'}'s scripts no longer load {name}")
        if f == "index.html" and not re.search(r"""localStorage\.setItem\(\s*["']%s["']""" % re.escape(OPT_OUT), ran):
            p.append(f"N07 {f}: /?me no longer sets {OPT_OUT} on the homepage")
    return p


# --------------------------------------------------------------------------------------------------- N08 events
HOME_EVENTS = ["calendar_add", "nav", "trailer", "source", "show_page", "peacock", "show_link", "outbound", "row_open",
               "section_open", "seen", "engaged", "past_toggle", "view_switch"]
EVENTS = HOME_EVENTS + ["show_page_nav", "widget_copy", "feed_click", "contact_sent", "tiktok_click"]   # PLAN 2.7.10: the 19 names
SHOW_EVENTS = ["show_page_nav", "peacock"]   # what v1's show pages reported
_TRACK = re.compile(r"""data-track\s*=\s*\\?["']([^"'\\]*)""")


def events(base):
    """N08, the part every build can run: an element may only name one of the 19 events, and each of the homepage's 14
    is wired into the page or the scripts it runs. That each one really fires, with its details, is proved in a
    browser against a stand-in umami.track (tests/test_events.py)."""
    p = []
    for f in public_files(base):
        if f.startswith(MOCKUPS) or not f.endswith((".html", ".js")):
            continue
        for name in sorted(set(_TRACK.findall(_read(base, f))) - set(EVENTS)):
            p.append(f"N08 {f}: data-track=\"{name}\" is not one of the site's {len(EVENTS)} event names, so that tap would be counted under a name nobody reads")
    if "index.html" in MIGRATED and os.path.isfile(os.path.join(base, "index.html")):
        page = _read(base, "index.html")
        ran = "\n".join(_own_scripts(base, dom.parse(page)))
        named = set(_TRACK.findall(page)) | set(_TRACK.findall(ran))
        for name in HOME_EVENTS:
            if name not in named and not re.search(r"""(?:["']%s["']|\b%s\s*:\s*function)""" % (name, name), ran):
                p.append(f"N08 index.html: the event {name} is not wired up: no element names it and no script reports it")
    # A show's page, /wwhl and /holiday-schedule (Phase 3A): the links to the other shows report show_page_nav, and a
    # Peacock button reports peacock, as v1's show pages did. tests/test_shows.py proves both fire, with v1's details.
    for f, _ in show_pages(base):
        if not os.path.isfile(os.path.join(base, f)):
            continue
        page = _read(base, f)
        root = dom.parse(page)
        ran = "\n".join(_own_scripts(base, root))
        for name in SHOW_EVENTS:
            if not re.search(r"""(?:["']%s["']|\b%s\s*:\s*function)""" % (name, name), ran):
                p.append(f"N08 {f}: no script the page runs reports the event {name}")
        for a in [n for n in root.walk(False) if n.tag == "a" and "chip" in n.classes]:
            if a.get("data-track") != "show_page_nav":
                p.append(f"N08 {f}: the link to {a.get('href')} among the other shows no longer reports show_page_nav")
        for a in [n for n in root.walk(False) if n.tag == "a" and "pk" in n.classes]:
            if a.get("data-track") != "peacock":
                p.append(f"N08 {f}: the Peacock button to {a.get('href')} no longer reports the event peacock")
    # Extras (Phase 4A; PLAN section 11 item 11 left the choice to this phase, DECISIONS D-26): a Peacock link reports
    # peacock, and a section that folds open reports section_open, by the shared script's own rules. Nothing new is counted.
    for f in EXTRAS:
        if not os.path.isfile(os.path.join(base, f)):
            continue
        root = dom.parse(_read(base, f))
        for a in [n for n in root.walk(False) if n.tag == "a" and n.inside("main") is not None]:
            to_peacock = "peacocktv.com" in (a.get("href") or "")
            if "pk" in a.classes and a.get("data-track") != "peacock":
                p.append(f"N08 {f}: the Peacock button to {a.get('href')} does not report the event peacock")
            elif to_peacock and a.get("data-track") not in ("peacock", "source"):   # a Peacock page given as a fact's source is a source link
                p.append(f"N08 {f}: the link to {a.get('href')} goes to Peacock but reports neither peacock (a button) nor source (where a fact came from)")
        for d in [n for n in root.walk(False) if n.tag == "details" and n.get("data-track") == "section_open" and not n.get("id")]:
            p.append(f"N08 {f}: a section that reports section_open has no id, so the report could not say which section was opened")
    # The last four of the 19 (Phase 3B). tests/test_pages.py proves each one fires in a browser, with v1's details.
    #   /about       a TikTok link, if the page has one again, reports tiktok_click; coming back from a sent form reports contact_sent
    #   /widget      a copy that worked reports widget_copy
    #   /developers  every link to a feed file v1 counted (.json and .md) reports feed_click
    wired = lambda name, ran: re.search(r"""(?:["']%s["']|\b%s\s*:\s*function)""" % (name, name), ran)
    for f, names in (("about.html", ("tiktok_click", "contact_sent")), ("widget.html", ("widget_copy",)), ("developers.html", ("feed_click",))):
        if f not in MIGRATED or not os.path.isfile(os.path.join(base, f)):
            continue
        root = dom.parse(_read(base, f))
        ran = "\n".join(_own_scripts(base, root))
        for name in names:
            if not wired(name, ran):
                p.append(f"N08 {f}: no script the page runs reports the event {name}")
        links = [n for n in root.walk(False) if n.tag == "a" and n.get("href")]
        if f == "about.html":
            # Since Dec 28, 2026 the page carries no TikTok link (Brent took his name and links off the site "for now"), so a
            # link is no longer required. One put back must still report tiktok_click, which stays one of the 19.
            tiktok = [a for a in links if "tiktok.com" in a.get("href")]
            if any(a.get("data-track") != "tiktok_click" for a in tiktok):
                p.append(f"N08 {f}: a TikTok link no longer reports the event tiktok_click")
        if f == "developers.html":
            feeds = [a for a in links if a.get("href").endswith((".json", ".md")) and a.inside("main") is not None]
            if not feeds:
                p.append(f"N08 {f}: the page links to no feed file, so feed_click has nothing to report")
            for a in feeds:
                if a.get("data-track") != "feed_click":
                    p.append(f"N08 {f}: the link to {a.get('href')} no longer reports the event feed_click")
    return p


# --------------------------------------------------------------------------------------------- N15 the contact form
CONTACT_PAGE = "about.html"
CONTACT_ACTION = "/about?sent=1#contact"          # where Netlify sends the reader back to: the page's "sent" state (PLAN 2.7.5)
CONTACT_FIELDS = {"form-name": "input", "company": "input", "name": "input", "email": "input", "topic": "select", "message": "textarea"}


def contact_form(base):
    """N15: the contact form on /about is the form Netlify Forms knows. Netlify reads it out of the built HTML at
    deploy time, so it must be plain markup in the page, with the same name, the same address to come back to, the
    honeypot, and the hidden form-name field (PLAN 2.7.8). The page must also still show the "sent" state that
    address asks for. A change to any of these and messages stop arriving, or arrive under a form name nothing reads."""
    f = CONTACT_PAGE
    if not os.path.isfile(os.path.join(base, f)):
        return [f"N15 {f}: the page with the contact form is missing"]
    text = _read(base, f)
    root = dom.parse(text)
    forms = _els(root, "form")
    if len(forms) != 1:
        return [f"N15 {f}: the page must hold exactly one form, the contact form; found {len(forms)}"]
    form, p = forms[0], []
    for attr, want in (("name", "contact"), ("action", CONTACT_ACTION)):
        if form.get(attr) != want:
            p.append(f"N15 {f}: the form's {attr} must be {want!r}, found {form.get(attr)!r}")
    if (form.get("method") or "").upper() != "POST":
        p.append(f"N15 {f}: the form must be sent with POST, found method={form.get('method')!r}")
    if "data-netlify" not in form.attrs or form.get("data-netlify") not in ("true", ""):
        p.append(f"N15 {f}: the form lost data-netlify=\"true\", so Netlify no longer collects it")
    if form.get("netlify-honeypot") != "company":
        p.append(f"N15 {f}: the form's honeypot must be the field 'company' (netlify-honeypot), found {form.get('netlify-honeypot')!r}")
    fields = {}
    for n in form.walk(False):
        if n.tag in ("input", "select", "textarea", "button") and n.get("name"):
            fields.setdefault(n.get("name"), []).append(n)
    for name, tag in CONTACT_FIELDS.items():
        got = fields.get(name, [])
        if len(got) != 1 or got[0].tag != tag:
            p.append(f"N15 {f}: the form must hold one <{tag} name=\"{name}\">, found {[n.tag for n in got] or 'none'}")
    for name in sorted(set(fields) - set(CONTACT_FIELDS)):
        p.append(f"N15 {f}: the form has a field Netlify was never told about: {name!r}")
    hidden = fields.get("form-name", [None])[0]
    if hidden is not None and (hidden.get("type") != "hidden" or hidden.get("value") != "contact"):
        p.append(f"N15 {f}: the hidden form-name field must be type=\"hidden\" value=\"contact\", found type={hidden.get('type')!r} value={hidden.get('value')!r}")
    trap = fields.get("company", [None])[0]
    if trap is not None:
        if trap.get("tabindex") != "-1":
            p.append(f"N15 {f}: the honeypot field must keep tabindex=\"-1\", so a keyboard never lands in it")
        if "hp" not in (trap.inside("p").classes if trap.inside("p") is not None else []):
            p.append(f"N15 {f}: the honeypot field left its hidden wrapper (<p class=\"hp\">), so a reader would see it")
        elif not re.search(r"\.hp\s*\{[^}]*(?:left\s*:\s*-\d{3,}|display\s*:\s*none)", text):
            p.append(f"N15 {f}: no style hides the honeypot's wrapper (.hp), so a reader would see it and a filled-in honeypot drops the message")
    msg = fields.get("message", [None])[0]
    if msg is not None and "required" not in msg.attrs:
        p.append(f"N15 {f}: the message box is no longer required, so empty messages could be sent")
    if not [n for n in form.walk(False) if n.tag == "button" and (n.get("type") or "submit") == "submit"]:
        p.append(f"N15 {f}: the form has no Send button")
    # the state the action's address asks for: ?sent shows the thank-you note in place of the form, in the #contact section
    sec = form.inside("section")
    if sec is None or sec.get("id") != "contact":
        p.append(f"N15 {f}: the form must sit in the section with id=\"contact\", where {CONTACT_ACTION} lands")
    else:
        note = [n for n in sec.walk(False) if n.get("role") == "status" and "ok" in n.classes]
        if len(note) != 1 or not "".join(note[0].texts()).strip():
            p.append(f"N15 {f}: the thank-you note shown after sending (role=\"status\" class=\"ok\") is gone or empty")
    ran = "\n".join(_own_scripts(base, root))
    if not re.search(r"""has\(\s*["']sent["']\s*\)""", ran) or not re.search(r"""classList\.add\(\s*["']sent["']\s*\)""", ran):
        p.append(f"N15 {f}: no script shows the 'sent' state for {CONTACT_ACTION} any more")
    if not re.search(r"\.sent\s[^{]*\.ok\s*\{[^}]*display\s*:\s*block", text) or not re.search(r"\.sent\s[^{]*form[^{]*\{[^}]*display\s*:\s*none", text):
        p.append(f"N15 {f}: the styles for the 'sent' state (show the note, hide the form) are gone")
    return p


# ----------------------------------------------------------------------------- N23 the code on /widget is widget.js
WIDGET_BOX = re.compile(r"""<textarea\b(?=[^>]*\bid\s*=\s*["']src["'])[^>]*>(.*?)</textarea\s*>""", re.S | re.I)


def widget_code(base):
    """N23: the code box on /widget holds widget.js itself, every byte (PLAN 2.7.4, Phase 3B). A reader copies that
    box into Scriptable, so a box that drifted from the file would hand out a widget nobody tested."""
    f = "widget.html"
    if not (os.path.isfile(os.path.join(base, f)) and os.path.isfile(os.path.join(base, "widget.js"))):
        return [f"N23 {f}: the widget page or widget.js is missing"]
    page = _bytes(base, f).decode("utf-8", "replace")
    box = WIDGET_BOX.findall(page)
    if len(box) != 1:
        return [f"N23 {f}: the page must hold one code box (<textarea id=\"src\">), found {len(box)}"]
    shown, code = html_lib.unescape(box[0]), _bytes(base, "widget.js").decode("utf-8", "replace")
    if shown != code:
        at = next((i for i, (x, y) in enumerate(zip(shown, code)) if x != y), min(len(shown), len(code)))
        return [f"N23 {f}: the code in the box is not widget.js (the box holds {len(shown):,} characters, the file {len(code):,}; "
                f"they part at character {at}: {shown[at:at + 40]!r} against {code[at:at + 40]!r})"]
    if "readonly" not in re.search(r"<textarea\b[^>]*\bid\s*=\s*[\"']src[\"'][^>]*>", page, re.I).group(0):
        return [f"N23 {f}: the code box is no longer read-only, so a stray key could change the code before it is copied"]
    return []


# ------------------------------------------------------------------------------- N13 the service worker's handover
def sw_handover(base):
    """N13: the worker the build wrote passes every handover case (PLAN 7.3) against main's worker, and saves at
    install every shared file the homepage loads. The cases run in Node against a stand-in for the browser's cache
    and fetch APIs (sw_rules.js); tests/test_sw.py shows each one failing on purpose."""
    built = os.path.join(base, "sw.js")
    if not os.path.isfile(built):
        return ["N13 sw.js: the build wrote no service worker"]
    try:
        r = subprocess.run(["node", os.path.join(HERE, "sw_rules.js"), built, os.path.join(HERE, "v1_sw.js")], capture_output=True, text=True, timeout=120)
        got = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired) as ex:
        return [f"N13 sw.js: the handover cases could not be run ({ex})"]
    if got is None:
        return ["N13 sw.js: the handover cases could not be run: " + " ".join((r.stderr or r.stdout).split())[-300:]]
    p = [f"N13 sw.js: {name}: {res.get('why')}" for name, res in got.items() if not res.get("ok")]
    def listed(name):
        m = re.search(r"const %s=(\[.*?\]);" % name, _read(base, "sw.js"))
        try:
            return set(json.loads(m.group(1))) if m else set()
        except ValueError:
            return set()
    saved, later, lazy = listed("SHARED"), listed("LATER"), listed("LAZY")
    for f in migrated(base):   # the homepage, and since Phase 3A every page v2 builds
        if not os.path.isfile(os.path.join(base, f)):
            continue
        extra = f in EXTRAS    # Extras is saved when visited (PLAN 7.2.6): its pages and the files only they load
        if extra and nr.addresses(f)[0] not in later:
            p.append(f"N13 sw.js: {f} is an Extras page v2 builds, but the worker does not save it when it is visited (PLAN 7.2.6)")
        for u in re.findall(r"""(?:href|src)\s*=\s*["'](/assets/[^"']+)""", _read(base, f)):
            if u in saved or (extra and u in lazy):
                continue
            if u in lazy:
                p.append(f"N13 sw.js: {'the homepage' if f == 'index.html' else f} loads {u}, an Extras file the worker only saves once someone asks for it, so an offline visit would open without it (PLAN 7.2)")
            else:
                p.append(f"N13 sw.js: {'the homepage' if f == 'index.html' else f} loads {u}, which the worker does not save" + (" at install or when asked" if extra else " at install") + ", so an offline visit would open without it (PLAN 7.2)")
    for u in sorted(later - {nr.addresses(f)[0] for f in EXTRAS}):
        p.append(f"N13 sw.js: the worker saves {u} when it is visited, but it is not an Extras page v2 builds: only a page v2's builder makes carries the build ID the worker matches (PLAN 7.2.6)")
    for u in sorted(lazy):
        if u.split("?")[0].lstrip("/") not in [*EXTRAS_ONLY, WEST]:
            p.append(f"N13 sw.js: {u} is on the worker's saved-when-asked list, but it is not one of the files only Extras pages load")
    for f in EXTRAS_ONLY:
        if os.path.isfile(os.path.join(base, f)) and not [u for u in lazy if u.split("?")[0] == "/" + f]:
            p.append(f"N13 sw.js: /{f} is not on the worker's saved-when-asked list, so a visited Extras page would open offline without it")
    if os.path.isfile(os.path.join(base, WEST)) and not [u for u in lazy if u.split("?")[0] == "/" + WEST]:
        p.append(f"N13 sw.js: /{WEST} is not on the worker's saved-when-asked list, so a Pacific viewer's page would show Eastern times offline")
    return p


def sw_headers(toml_text):
    """N13, PLAN 7.3's last row: /sw.js itself must never come from a browser's cache."""
    try:
        cfg = nr.tomllib.loads(toml_text) if nr.tomllib else nr.mini_toml(toml_text)
    except ValueError as ex:
        return [f"N13 netlify.toml could not be read ({ex})"]
    if "no-cache" not in nr.headers_for(cfg, "/sw.js").get("cache-control", ""):
        return ["N13 netlify.toml: /sw.js must be served with Cache-Control no-cache, or a browser could keep an old worker (PLAN 7.2)"]
    return []


# ------------------------------------------------------------------------------ N17 the schedule with JavaScript off
WEEKDAY = re.compile(r"^(?:Sun|Mon|Tue|Wed|Thu|Fri|Sat) ")
NOSCRIPT_OPENS = re.compile(r"\.panel\s*\{[^}]*display\s*:\s*block")


def show_js_off(base):
    """N17 on a show page and /wwhl (Phase 3A): the built HTML answers the page's question before any script runs. It
    carries the heading and the answer line, shows its first next-up card and only that one, and no list repeats that
    card (DESIGN 4.7). The cards waiting their turn need the roll script, so a page that has them must load it."""
    p = []
    for f, kind in show_pages(base):
        if kind == "holiday" or not os.path.isfile(os.path.join(base, f)):
            continue
        root = dom.parse(_read(base, f))
        said = dict(page_facts.tagged(root))
        for field, what in (("h1", "the show's name"), ("answer", "the answer line")):
            if not said.get(field):
                p.append(f"N17 {f}: with JavaScript off the page does not state {what}")
        every = [n for n in root.walk(False) if n.tag not in dom.UNSEEN]
        cards = [n for n in every if n.get("data-facts") == "next"]
        shown = [c for c in cards if not c.hidden]
        if cards and (len(shown) != 1 or shown[0] is not cards[0]):
            p.append(f"N17 {f}: with JavaScript off the page must show its first next-up card and only that one; it shows {len(shown)} of {len(cards)}")
        for c in shown:
            for r in every:
                if r is not c and c.get("data-key") and r.get("data-key") == c.get("data-key") and r.get("data-facts") != "next" and not r.hidden:
                    p.append(f"N17 {f}: a list repeats the next-up card ({c.get('data-key')}); the row must start hidden (DESIGN 4.7)")
        waiting = [c for c in cards if c.get("data-end")]
        loads = [n.get("src") or "" for n in _els(root, "script")]
        if waiting and not any(u.split("?")[0] == "/assets/show.js" for u in loads):
            p.append(f"N17 {f}: the page has next-up cards that roll forward but does not load /assets/show.js, so it would show an aired episode as next all day")
        for c in waiting:
            for name in ("data-key", "data-start", "data-end", "data-ans"):
                if not c.get(name):
                    p.append(f"N17 {f}: a next-up card lacks {name}, which the roll script reads")
    return p


def js_off(base):
    """N17: the homepage's built HTML holds the schedule before any script runs: seven nights in a row, and on each
    night the same shows, times and titles schedule.json lists for Bravo. A <noscript> style opens every row's
    details, which a tap would otherwise open. (That the built page states every fact the browser draws is compared
    fact by fact in the parity script, PLAN 6.3.)"""
    f = "index.html"
    more = show_js_off(base)
    if f not in MIGRATED or not os.path.isfile(os.path.join(base, f)):
        return more
    text = _read(base, f)
    try:
        feed = {d["date"]: d for d in json.loads(_read(base, "schedule.json")).get("days", [])}
    except (OSError, ValueError, KeyError, TypeError):
        return more + [f"N17 {f}: schedule.json could not be read, so the built page's schedule has nothing to be held to"]
    root = dom.parse(text)
    rows, days = {}, []
    for path, value in page_facts.tagged(root):
        m = re.match(r"^week\[1\]/day\[(\d{4}-\d\d-\d\d)\](?:/(ep|ww)\[(\d+)\]/(time|show|desc|guests))?", path)
        if not m:
            continue
        if m.group(1) not in days:
            days.append(m.group(1))
        if m.group(2) and not path.endswith("@"):
            rows.setdefault((m.group(1), m.group(2), m.group(3)), {})[m.group(4)] = value
    p = []
    if len(days) != 7:
        p.append(f"N17 {f}: with JavaScript off the week holds {len(days)} night(s), not 7")
    elif [dt.date.fromisoformat(d) for d in days] != [dt.date.fromisoformat(days[0]) + dt.timedelta(days=i) for i in range(7)]:
        p.append(f"N17 {f}: the built week is not seven nights in a row: {', '.join(days)}")
    for d in days:
        if d not in feed:
            p.append(f"N17 {f}: the built page shows {d}, a night schedule.json does not have")
            continue
        same = lambda field, v: page_facts.say("x/" + field, v)
        want = sorted(("WWHL", WEEKDAY.sub("", x.get("time", "")), same("guests", x.get("title", ""))) if x.get("show") == "WWHL"
                      else (x.get("show", ""), x.get("time", ""), x.get("title", "")) for x in feed[d].get("bravo", []))
        have = sorted(("WWHL", r.get("time", ""), same("guests", r.get("guests", ""))) if kind == "ww" else (r.get("show", ""), r.get("time", ""), r.get("desc", ""))
                      for (day, kind, _), r in rows.items() if day == d)
        for x in want:
            if want.count(x) > have.count(x):
                p.append(f"N17 {f}: with JavaScript off, {d} lacks {' · '.join(x)}, which schedule.json lists")
        for x in have:
            if have.count(x) > want.count(x):
                p.append(f"N17 {f}: with JavaScript off, {d} shows {' · '.join(x)}, which schedule.json does not list")
    styles = "".join(_inner(st) for ns in _els(root, "noscript") for st in ns.walk(False) if st.tag == "style")
    if not NOSCRIPT_OPENS.search(styles):
        p.append(f"N17 {f}: the <noscript> style that opens each row's details is gone, so with JavaScript off they could not be read")
    return sorted(set(p), key=p.index) + more


# ------------------------------------------------------------------------------------------- N22 data-nosnippet
def nosnippet(base):
    """N22: the footer of a page v2 builds keeps data-nosnippet, so its links never become the page's search snippet.
    Since Phase 3A the same holds for the row of links to the other shows on a show page, /wwhl and /holiday-schedule."""
    p = []
    shows = dict(show_pages(base))
    for f in migrated(base):
        if not os.path.isfile(os.path.join(base, f)):
            continue
        root = dom.parse(_read(base, f))
        if f in shows:
            for a in [n for n in root.walk(False) if n.tag == "a" and "chip" in n.classes]:
                up = a
                while up is not None and "data-nosnippet" not in up.attrs:
                    up = up.parent
                if up is None:
                    p.append(f"N22 {f}: the links to the other shows lost data-nosnippet, so a search engine may quote them as the page's summary")
                    break
        feet = _els(root, "footer")
        if not feet:
            p.append(f"N22 {f}: the page has no <footer>")
        for n in feet:
            if "data-nosnippet" not in n.attrs:
                p.append(f"N22 {f}: the footer lost data-nosnippet, so a search engine may quote its links as the page's summary")
    return p


# ---------------------------------------------------------------------------------------- N24 no script in a link
# Dec 23, 2026 (audit SEC-02): a "javascript:" link in data.js shipped as a clickable link on the homepage, and every
# check passed. C70 holds data.js; this holds every published page, whatever wrote the link. A browser drops tabs and
# line breaks inside an address and spaces around it, and reads &#106; as "j", so the value is read the same way.
SCRIPT_SCHEME = re.compile(r"(javascript|vbscript|data):", re.I)
URL_ATTRS = {"href", "src", "action", "formaction", "xlink:href", "poster", "background", "cite", "ping"}


@functools.lru_cache(maxsize=400)
def _addresses(page_html):
    """(tag, attribute, address) for every address a page's tags hold, with entities decoded."""
    from html.parser import HTMLParser
    found = []

    class Read(HTMLParser):
        def handle_starttag(self, tag, attrs):
            for k, v in attrs:
                if v is None:
                    continue
                if k in URL_ATTRS or (k == "data" and tag in ("object", "embed")):
                    found.append((tag, k, v))
                elif k in ("srcset", "imagesrcset"):
                    found.extend((tag, k, part.split()[0]) for part in v.split(",") if part.split())
        handle_startendtag = handle_starttag

    Read(convert_charrefs=True).feed(page_html)
    return found


def safe_links(base):
    """N24: no link or source in any published page starts with javascript:, vbscript: or data:."""
    p = []
    for f in pages(base):
        for tag, attr, v in _addresses(_read(base, f)):
            clean = re.sub(r"[\t\n\r]", "", v).strip("\x00\x01\x02\x03\x04\x05\x06\x07\x08\x0b\x0c\x0e\x0f\x10\x11\x12\x13\x14\x15\x16\x17\x18\x19\x1a\x1b\x1c\x1d\x1e\x1f ")
            m = SCRIPT_SCHEME.match(clean)
            if m:
                p.append(f'N24 {f}: <{tag} {attr}> starts with "{m.group(1).lower()}:", so it would run code on this site '
                         f"when it is tapped or loaded; every link and source must be a web address")
    return sorted(set(p))


# ---------------------------------------------------------------------------------------- N25 one night everywhere
# Dec 30, 2026 (audit DATA-08): the homepage is drawn in Node and the feeds in Python, each from its own look at the clock,
# and nothing compared them. V07 to V13 hold what the feeds say to data.js; this holds which night they all call tonight.
def one_day(base):
    """N25: the homepage, schedule.json and tonight.txt name the same night as tonight."""
    m = re.search(r'id="ct-data">\s*(\{.*?)</script>', _read(base, "index.html"), re.S)
    home = json.loads(m.group(1))["day"] if m else None
    feed = json.loads(_read(base, "schedule.json"))["days"][1]["date"]   # last night comes first
    d, p = dt.date.fromisoformat(feed), []
    if home != feed:
        p.append(f"N25 the homepage is drawn for {home}, but schedule.json's tonight is {feed}: they come from one build and must be about the same night. Build again")
    if not os.path.exists(os.path.join(base, "tonight.txt")):
        return p   # V14 says it is missing
    line = re.search(r"(?m)^TONIGHT · .*$", _read(base, "tonight.txt"))
    want = f"TONIGHT · {d:%a}, {d:%b} {d.day}".upper()
    if line and line.group(0).strip() != want:
        p.append(f'N25 tonight.txt says "{line.group(0).strip()}", but schedule.json\'s tonight is {feed}: they come from one build and must be about the same night. Build again')
    return p


def run(build, root=None):
    """Every output rule on one build. Empty list = safe to publish."""
    try:
        live = stage(build) == "live"
    except (OSError, ValueError, KeyError):
        live = False   # N14 reports the unreadable marker
    p = apply_day_one(sizes(build) + titles(build), live)
    for rule in (lambda: private_files_blocked(build, root), js_syntax, feed_formats, calendar_ids, sitemap, v1_addresses_kept,
                 stage_guard, noindex, own_hosts_only, no_cookies, contrast,
                 json_ld, share_tags, analytics, events, contact_form, widget_code, sw_handover, lambda: sw_headers(_read(build, "netlify.toml")), js_off, nosnippet,
                 safe_links, one_day):
        p += rule() if rule.__name__ == "<lambda>" else rule(build)
    return p
