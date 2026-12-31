"""What a page tells a visitor, read off the HTML as a flat list of facts (PLAN 6.3): the homepage (Phase 2) and,
since Phase 3A, every show page, /wwhl and /holiday-schedule (v1_show, v1_holiday, compare_show_pages, further down).
Since Phase 3B the six utility pages too (/about, /me, /widget, /developers, the 404 page and the beta page): they
state no schedule facts, so they are compared as what they say, block of words for block of words (the last part).

Two readers, one vocabulary:

  v2(html)   reads the tags v2's render code puts on every fact: data-facts="<kind>" starts a record (a day, a row, a
             premiere card ...) and data-fact="<field>" marks one fact inside it. Nothing about v2's layout is known here,
             so a restyle cannot break the reader, and a fact that loses its tag goes missing and fails the comparison.
  v1(html)   reads the same facts off v1's markup (main's template.html), by its class names, and says them in v2's
             vocabulary. It is the only place that knows v1's layout. It goes away at cutover.

Both return [(path, value), ...], for example ("week/day[2026-12-09]/ep[1]/time", "8:00 PM").
differences(a, b) lists what one side says and the other does not.

Two audits close the gaps a reader could leave:
  unread(html)     words v1's page shows that the v1 reader did not read and that are not a known label. Without it,
                   a fact both readers miss (v1 shows it, v2 dropped it) would pass.
  untagged(html)   words v2's page shows outside any tagged fact that are not a known label. Without it, v2 could show
                   a fact v1 never had, untagged, and nothing would compare it.

What is NOT a fact (PLAN 6.3: order of sections, class names, wording of labels):
  - where on a row a status pill sits (v1: in the open panel; v2: on the collapsed row when the fact is not confirmed)
  - labels and headings v2 reworded on purpose. Each one is in SAME (src/checks/page_facts.py), both wordings side by side
  - "ET" after a time (v2 writes it everywhere; v1 only in some places). A time without it reads the same
"""
import datetime as dt
import html as html_lib
import os
import json
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.checks import dom, page_facts  # noqa: E402

say, v2 = page_facts.say, page_facts.tagged


# ------------------------------------------------------------------------------------------------------------- v1
class _Facts(list):
    """A list of facts that also remembers the raw strings its reader took off the page."""


class _Read(list):
    pass


def _dmd(iso):
    d = dt.date.fromisoformat(iso)
    return d.strftime("%a, %b ") + str(d.day)          # Wed, Dec 9


def v1(html):
    """The same facts off v1's homepage (main's template.html), said in v2's vocabulary.
    Every class name v1's script writes into a row, a card or a drawer is read here; a fact v1 shows in a place this
    reader does not know would be missing from the list, and v2 stating it would then fail the comparison."""
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    out = _Facts()
    read = out.read = _Read()   # every string the reader took off the page, for the unread() audit

    def add(path, value):
        read.append(value or "")
        v = say(path, value) if value is not None else ""
        if v:
            out.append((path, v))

    def link(path, a):
        if a is not None:
            add(path, a.text)
            if a.get("href"):
                out.append((path + "@", a.get("href")))

    def pills(node):
        got = [p.text for p in node.all(".pill")]
        read.extend(got)
        return got

    not_pill = lambda n: "pill" in n.classes

    top = root.one("#upd")
    add("updated", top.text if top else "")
    h = root.one("#wkH")
    add("h1", h.text if h else "")
    pressed = root.one(".seg button[aria-pressed=true]")
    bravo = pressed is None or pressed.get("data-v") != "peacock"
    # v2 prints the TV day above the heading and repeats each row's day and time inside its open panel. v1 states both
    # once (the Tonight card's date; the card's date and the row's time), so the same facts are said here from those.
    tonight = root.one("#days article.day.now")
    if tonight is not None:
        out.append(("today", _dmd(tonight.get("data-date"))))

    # ---- the week ----
    for day in root.all("#days article.day"):
        base = f"week[1]/day[{day.get('data-date')}]"
        head = day.one(".dh")
        add(base + "/label", head.one("b").text)
        q = head.one(".nn")
        add(base + "/quiet", q.text if q else "")
        add(base + "/date", head.one(".dd").text)
        n = {"ep": 0, "ww": 0, "as": 0, "off": 0}
        for row in day.children():
            if "wwq" in row.classes:   # a week WWHL is off the air
                n["off"] += 1
                r = f"{base}/off[{n['off']}]"
                line = row.one("div div")
                add(r + "/text", re.sub(r"^WWHL · ", "", line.text))
                for st in pills(row):
                    add(r + "/status", st)
                continue
            if "row" not in row.classes:
                continue
            nm = row.one(".nm")
            vh = [x.text for x in nm.all(".vh")]
            name = nm.text_of(skip=lambda x: "vh" in x.classes)
            kind = "ww" if any(x.startswith("WWHL") for x in vh) else "as" if name.endswith(" After Show") else "ep"
            n[kind] += 1
            r = f"{base}/{kind}[{n[kind]}]"
            tm = row.one(".tm")
            clock = tm.text_of(skip=lambda x: "ovn" in x.classes or "onair" in x.classes)
            read.append(tm.text)
            add(r + "/time", clock)
            on = row.one(".onair")
            add(r + "/onnow", on.text if on else "")
            ds = row.one(".ds").children("span")
            desc = ds[0].text_of(skip=not_pill) if ds else ""
            at = _dmd(day.get("data-date"))
            if kind == "ww":
                out.append((r + "/show", "WWHL"))
                add(r + "/guests", name)
                if desc.startswith("Late "):      # an after-midnight airing: "Late Wed · airs Thu 3:00 AM ET"
                    add(r + "/when", desc)
                elif bravo:
                    out.append((r + "/at", at + (" · " + clock if clock else "")))
            else:
                add(r + "/show", name)
                if kind == "ep":
                    add(r + "/desc", desc)
                    if bravo:
                        out.append((r + "/at", at + " · " + ("time TBA" if clock in ("", "TBA") else clock)))
            for st in pills(row):
                add(r + "/status", st)
            more = row.one(".more")
            if kind == "ep":
                fn = more.one(".fn")
                add(r + "/full", fn.text if fn else "")
                syn = more.one(".syn")
                add(r + "/syn", syn.text if syn else "")
            aired = more.one(".aired")
            add(r + "/aired", aired.text if aired else "")
            for a in more.all(".pk"):
                words = a.text
                if words in ("Watch online", "Where to watch"):
                    link(r + "/online", a)
                    continue
                link(r + "/pk", a)
                if words == "Peacock · already streaming":
                    add(r + "/already", "Already on Peacock")
            link(r + "/page", more.one("a.intl"))

    # ---- the weekly lineup ----
    lu = root.one("#lu")
    add("lineup[1]/h2", root.one("#luT").text)
    for lr in lu.all(".lr"):
        dn = lr.one(".dn").text
        base = f"lineup[1]/lu[{dn}]"
        read.append(dn)   # the day's name is read: it names every fact of this row (a night with nothing new says its name nowhere else)
        if "now" in lr.classes:
            add(base + "/today", dn)
        none = lr.one(".none")
        add(base + "/none", none.text if none else "")
        for i, sl in enumerate(lr.all(".sl"), 1):
            r = f"{base}/slot[{i}]"
            add(r + "/time", sl.one(".tm").text)
            who = sl.one(".who")
            a = who.one("a.pl")
            if a is not None:
                link(r + "/name", a)
            else:
                add(r + "/name", who.one("b").text)
            add(r + "/season", who.one(".ss").text)
            em = who.one("em")
            add(r + "/note", em.text if em else "")
            link(r + "/pk", sl.one("a.pk"))
    add("lineup[1]/note", lu.one("p.note").text)

    # ---- Coming Up: premiere cards ----
    cards = root.all("#prem article.prem")
    for i, c in enumerate(cards, 1):
        r = f"coming[1]/prem[{i}]"
        add(r + "/title", c.one("h3").text)
        add(r + "/when", c.one(".ph .ds").text)
        add(r + "/count", c.one(".cd").text)
        for j, li in enumerate(c.all("ul.list li"), 1):
            add(f"{r}/item[{j}]/k", li.one("b").text)
            add(f"{r}/item[{j}]/v", li.one("span").text)
        for st in pills(c):
            add(r + "/status", st)
        for x in c.all(".metaln .pk"):
            if "trl" in x.classes:
                link(r + "/trailer", x)
            else:
                add(r + "/early", x.text)
    if not cards:
        none = root.one("#prem p.sub")
        add("coming[1]/none", none.text if none else "")

    # ---- the drawers ----
    def source(path, node):
        link(path + "/src", node.one("a.srcl"))

    reunions = events = 0
    for ru in root.all("#s-reunion .ru"):
        is_event = bool(ru.one(".badge").children("svg"))
        ds = ru.one(".ds")
        if is_event:
            events += 1
            r = f"coming[1]/event[{events}]"
            when = ds.children("b")
            add(r + "/date", when[0].text if when else "")
            add(r + "/text", re.sub(r"^· ", "", ds.text_of(skip=lambda x: x.tag == "b")))
            read.append(ds.text_of(skip=lambda x: x.tag == "b"))
        else:
            reunions += 1
            r = f"coming[1]/reunion[{reunions}]"
            add(r + "/text", ds.text)
        add(r + "/title", ru.one(".nm").text)
        for st in pills(ru):
            add(r + "/status", st)
        source(r, ru)
    for i, li in enumerate(root.all("#s-radar .feed li"), 1):
        r = f"coming[1]/radar[{i}]"
        add(r + "/title", li.one(".v").text)
        read.append(li.one(".k").text)
        text, _, st = li.one(".k").text.rpartition(" · ")
        add(r + "/text", text)
        add(r + "/status", st)
        source(r, li)
    for i, li in enumerate(root.all("#s-changes .feed li"), 1):
        r = f"notes[1]/change[{i}]"
        read.append(li.one(".k").text)
        when, _, st = li.one(".k").text.rpartition(" · ")
        add(r + "/when", when)
        add(r + "/status", st)
        add(r + "/text", li.one(".v").text)
        source(r, li)
    for i, a in enumerate(root.all("#s-after article.as"), 1):
        r = f"notes[1]/aftershow[{i}]"
        add(r + "/title", a.one("h3").text)
        add(r + "/state", a.one(".st").text)
        dd = a.all("dl.kv dd")
        for name, cell in zip(("when", "where", "next"), dd):
            add(f"{r}/{name}", cell.text)
        add(r + "/note", a.one("p.note").text)
        for st in pills(a):
            add(r + "/status", st)
    for i, li in enumerate(root.all("#s-history .hist li"), 1):
        r = f"notes[1]/hist[{i}]"
        add(r + "/date", li.one(".hd").text)
        hn = li.one(".hn")
        a = hn.one("a")
        if a is not None:
            link(r + "/name", a)
        else:
            add(r + "/name", hn.text)
        add(r + "/what", li.one(".hs").text)
    for i, sp in enumerate(root.one("#s-src .legend").children("span"), 1):
        r = f"about[1]/legend[{i}]"
        for st in pills(sp):
            add(r + "/status", st)
        add(r + "/means", sp.text_of(skip=not_pill))
    for i, a in enumerate(root.all("#s-src .src a"), 1):
        link(f"about[1]/source[{i}]/src", a)
    for a in root.all("#covered a"):
        out.append(("about[1]/show@", a.get("href")))
    for p in root.all("footer p.fine"):
        b = p.children("b")
        if b and b[0].text.startswith("What's listed"):
            add("about[1]/rule", p.text_of(skip=lambda x: x.tag == "b"))
    return out


# ---------------------------------------------------------------------------------------------------------- audits
def _words(node, skip, hidden=False):
    for k in node.kids:
        if isinstance(k, str):
            t = " ".join(k.split())
            if t:
                yield t, node
        elif k.tag in dom.UNSEEN or (k.hidden and not hidden) or skip(k):
            continue
        else:
            yield from _words(k, skip, hidden)


# Words that are labels on v1's page, not facts: headings, buttons, and the fixed lines v1 wrote into every row.
V1_LABEL_PARTS = lambda k: (k.tag in ("summary", "h2", "dt") or k.get("id") in ("cal", "s-extras") or "badge" in k.classes or "vh" in k.classes
                            or "seg" in k.classes or "wkc" in k.classes)
V1_LABELS = {"·", "WWHL", "Watch What Happens Live", "Watch What Happens Live · guests not announced yet", "Online only · BravoTV.com + YouTube"}
V1_LABEL_RX = re.compile(r"^On Peacock the morning after .+$")


def unread(html, facts_list=None, parts=None, labels=None, hidden=False):
    """Words v1's <main> shows that the v1 reader did not read and that are not a known label.
    parts and labels default to the homepage's; a show page passes its own, and hidden=True to look under hidden parts too."""
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    got = facts_list if facts_list is not None else v1(root)
    blob = "\n".join(" ".join(x.split()) for x in got.read)
    main = root.one("main")
    if main is None:
        return ["v1's page has no <main>"]
    out = []
    for t, node in _words(main, parts or V1_LABEL_PARTS, hidden):
        if (t in labels if labels is not None else t in V1_LABELS or V1_LABEL_RX.match(t)) or t in blob:
            continue
        out.append(f"main shows {t[:80]!r} (in <{node.tag} class=\"{' '.join(node.classes)}\">) and no reader reads it")
    return out


# Words that are labels on v2's page, not facts.
def _v2_label(k):
    if k.get("data-fact") is not None:
        return True                                   # a tagged fact: the comparison has it
    if k.tag == "summary" or k.get("id") in ("s-extras", "pastB", "calSt") or {"badge", "seg", "cal", "lede"} & set(k.classes):
        return True
    if k.tag == "h2" and "sec" in k.classes:          # a section's heading. A day's name is an <h2> too, and every word in it must be tagged
        return True
    if k.tag == "p" and "full" in k.classes:          # "Watch What Happens Live with Andy Cohen" in a WWHL row (an episode's full name is tagged)
        return True
    if k.tag == "b" and k.parent is not None and "lu-day" in k.parent.classes:   # a lineup day's name; the record's key carries it
        return True
    # Afterglow step 3 (D-31): the Tonight card's pill ("Starts in 20 min") and Peacock line, and the day
    # strip's tiles. main has none of them, and each is worked out from facts that are tagged and compared in the rows and
    # the day cards (air times, runtimes, Peacock drops, which shows are on which night). tests/test_tonight.py holds them to those facts.
    if {"tp", "pkl", "strip"} & set(k.classes):
        return True
    # Afterglow step 7: "Aired" in the time's place, the sentence about a row's source in an open row, a quiet card's next
    # new episode, a night a show is off ("Off this week") and the holiday link. Each is worked out from facts tagged and
    # compared elsewhere: the row's air time and status, that episode's own row, SKIPS (on the show pages) and WWHL.off,
    # whose words stay tagged inside the row. tests/test_states.py holds them to those facts.
    if {"ai", "why", "nx", "nxt", "off", "hl"} & set(k.classes):
        return True
    # The day-of card (D-48): on a phone the Tonight card's closed row shows the episode's summary ("pv"), a copy of the row's own
    # summary, which stays tagged in its panel (data-fact="syn"). tests/test_dayof.py holds it to that text.
    if "pv" in k.classes:
        return True
    # "Last night, now on Peacock" (D-55): a line per episode that aired last night, over the Tonight card. Each is a copy of that
    # episode's own facts (its show, title, air time, status and Peacock link). tests/test_last_night.py holds it to them.
    if "last" in k.classes:
        return True
    return False


V2_LABELS = {"·", "All premiere dates", "When", "Where", "Next", "WWHL", "late night", "online", "Online only · BravoTV.com + YouTube",
             "What this page covers, and where every fact comes from."}
V2_LABEL_RX = re.compile(r"^On Peacock the morning after .+$")


def untagged(html, labels=None, hidden=False):
    """Words v2's <main> shows outside any tagged fact that are not a known label.
    labels defaults to the homepage's; a show page passes its own, and hidden=True to look under hidden parts too."""
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    main = root.one("main")
    if main is None:
        return ["v2's page has no <main>"]
    out = []
    for t, node in _words(main, _v2_label, hidden):
        if t in labels if labels is not None else t in V2_LABELS or V2_LABEL_RX.match(t):
            continue
        out.append(f"v2 shows {t[:80]!r} (in <{node.tag} class=\"{' '.join(node.classes)}\">) with no data-fact tag, so nothing compares it with main")
    return out


def links(html, hidden=False):
    """Every address the page links to (not the jumps inside the page), as a set. hidden=True counts links under hidden parts too."""
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    return {a.get("href") for a in root.walk(not hidden) if a.tag == "a" and a.get("href") and not a.get("href").startswith("#")}


V2_ONLY_LINKS = {
    "/": "v2's bar and footer link home; v1's brand link jumped to the top of the same page",
    "https://creativecommons.org/licenses/by-sa/4.0/": "the footer's TVmaze credit links the licence it names (D-42); v1 wrote its name without a link",
    "/extras/iconic/": "the site's one menu (D-44) links every Extras page from every page; main's homepage reaches Iconic episodes only through the Extras pages",
}
# D-42 (Brent's feedback of Dec 13): a card on On the radar, Reunions or After shows opens the page the site has for its show. Main's
# cards state the same title with no link, so the address is v2's own. Only these three kinds of card, only where main's card has no
# link of its own, and only these kinds of address; that the page is there is tests/test_coming.py's to hold.
V2_CARD_LINK = re.compile(r"(?:coming\[1\]/(?:radar|reunion)|notes\[1\]/aftershow)\[\d+\]/title@")
V2_CARD_PAGE = re.compile(r"/(?:[a-z]+(?:-[a-z]+)*|extras/watch/[a-z]+/)")


def card_links(main_facts, v2_facts):
    """The card links v2 adds, as (path, address). A link main's card has too is compared like any other fact."""
    theirs = {p for p, _ in main_facts}
    return [(p, u) for p, u in v2_facts if V2_CARD_LINK.fullmatch(p) and p not in theirs and V2_CARD_PAGE.fullmatch(u or "")]


def differences(a, b, a_name="main", b_name="v2"):
    """Facts one side states and the other does not. Order inside a record does not matter; how many times does."""
    from collections import Counter
    ca, cb = Counter(a), Counter(b)
    out = [f"only {a_name} says {p} = {v!r}" for (p, v), n in sorted((ca - cb).items()) for _ in range(n)]
    out += [f"only {b_name} says {p} = {v!r}" for (p, v), n in sorted((cb - ca).items()) for _ in range(n)]
    return out


def compare_pages(main_html, v2_html):
    """Everything that differs between main's homepage and v2's, as a list of sentences. Empty = the same facts."""
    A, B = dom.parse(main_html), dom.parse(v2_html)
    try:
        fa = v1(A)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:
        # a part of main's page the reader expects is not there: a failure to report, never a crash and never a pass
        return [f"main's page could not be read ({type(e).__name__}: {e}): a part the v1 reader expects is missing, so nothing was compared"]
    fb = v2(B)
    if len(fa) < 40 or len(fb) < 40:
        return [f"too few facts were read to compare anything (main {len(fa)}, v2 {len(fb)}): a reader has lost the page"]
    added = card_links(fa, fb)
    out = differences(fa, [f for f in fb if f not in added])
    out += unread(A, fa)
    out += untagged(B)
    la, lb = links(A), links(B)
    out += [f"main links to {u} and v2 does not" for u in sorted(la - lb)]
    out += [f"v2 links to {u} and main does not (a link v2 adds must be listed in V2_ONLY_LINKS with its reason)" for u in sorted(lb - la - set(V2_ONLY_LINKS) - {u for _, u in added})]
    return out


# ------------------------------------------------------------------------------------------------------- the head
# What a search engine, a share card or a phone's Home Screen reads is in <head>, not on the page. v2's must say what
# main's says, tag for tag, except for these three, which the new look changes on purpose (PLAN 2.7.7, DESIGN.md):
HEAD_BY_DESIGN = {
    "link stylesheet": "v2's styles are a shared file; v1's were inside the page",
    "meta color-scheme": "v2 follows the device's light or dark theme; v1 was dark only",
    "meta theme-color": "one colour per theme, each the page's own background",
}


def head(html):
    """The <head> as {kind: [values]}: the title, every <meta> by its name or property, every <link> by its rel, the
    JSON-LD blocks (parsed, so spacing does not count), and the page's language."""
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    every = lambda tag: [n for n in root.walk(False) if n.tag == tag]
    inner = lambda n: "".join(k for k in n.kids if isinstance(k, str))
    out = {"title": [" ".join(inner(n).split()) for n in every("title")], "html lang": [n.get("lang") for n in every("html")]}
    for n in every("meta"):
        key = n.get("name") or n.get("property") or n.get("http-equiv") or ("charset" if n.get("charset") else "?")
        out.setdefault("meta " + key, []).append(n.get("content", n.get("charset")))
    for n in every("link"):
        out.setdefault("link " + (n.get("rel") or "?"), []).append(n.get("href"))
    for n in every("script"):
        if (n.get("type") or "").lower() == "application/ld+json":
            try:
                out.setdefault("json-ld", []).append(json.dumps(json.loads(inner(n)), sort_keys=True, ensure_ascii=False))
            except ValueError:
                out.setdefault("json-ld", []).append("not valid JSON: " + inner(n)[:80])
    return out


def head_differences(main_html, v2_html):
    a, b = head(main_html), head(v2_html)
    if not a["title"] or not b["title"]:
        return ["the page's <head> could not be read (no title found)"]
    out = []
    for kind in sorted(set(a) | set(b)):
        if kind in HEAD_BY_DESIGN or a.get(kind) == b.get(kind):
            continue
        if kind not in b:
            out.append(f"head: main has <{kind}> {a[kind]} and v2 has none")
        elif kind not in a:
            out.append(f"head: v2 adds <{kind}> {b[kind]}, which main does not have (a tag v2 adds on purpose goes in HEAD_BY_DESIGN with its reason)")
        else:
            out.append(f"head: <{kind}> differs: main {a[kind]}, v2 {b[kind]}")
    return out


# Until Dec 14, 2026 main had no title limit, while v2's N02 stops a title over 62 characters. So where main's show-page
# title was too long, and only there, v2 had to say the first of these shorter endings that fits, in the title and in the
# JSON-LD. Since PR 133 main keeps its own titles to 62 characters (showpages.first_fit), so main and v2 build the same
# title and this rule only ever meets a title in the old wording. Written out here rather than imported, on purpose.
_LONG_TITLE = re.compile(r"^(.+?)( Tonight:| –) Next New Episode, Time &amp; Peacock$")


def with_short_title(main_html):
    m = re.search(r"<title>([^<]*)</title>", main_html)
    t = _LONG_TITLE.match(m.group(1)) if m else None
    n = lambda x: len(x.replace("&amp;", "&"))
    if not t or n(m.group(1)) <= 62:
        return main_html
    for end in (t.group(2) + " Next Episode, Time &amp; Peacock", " – Next Episode &amp; Peacock", " – Episodes &amp; Peacock"):
        new = t.group(1) + end
        if n(new) <= 62:
            break
    out = main_html.replace(m.group(0), f"<title>{new}</title>")
    for ascii_only in (True, False):   # the dash, written as \\u2013 or as itself
        old_ld, new_ld = (json.dumps(x.replace("&amp;", "&"), ensure_ascii=ascii_only) for x in (m.group(1), new))
        out = out.replace('"name": ' + old_ld, '"name": ' + new_ld)
    return out


def homepage(path, main_bytes, v2_bytes):
    """The manifest's "homepage" reader: main's baked page against v2's built page (the Bravo view at the build's
    moment), and the two pages' <head> tag for tag."""
    a, b = main_bytes.decode("utf-8", "replace"), v2_bytes.decode("utf-8", "replace")
    return compare_pages(a, b) + head_differences(a, b)


# ============================================================================================================
# Phase 3A: the show pages, /wwhl and /holiday-schedule
# ============================================================================================================
# v1's pages (showpages.py and holiday.py on main) are plain HTML with a few class names. The readers below say what
# they show in the vocabulary v2's pages are tagged with (src/build/shows.js). What is evened out, and nothing else:
#   - a list's date: v1 "Wed, Dec 16" beside the time, v2 a rail with "Wed" over "Dec 16". Both are said "Wed Dec 16"
#   - an episode Bravo has not timed: v1 "TBA", v2 "Time TBA"
#   - a Peacock button: v1 drew "▶ " as text, v2 draws an icon. v1's "▶ Already on Peacock" is v2's "Already on
#     Peacock" beside a "Watch on Peacock" button (the homepage's wording, page_facts.SAME)
#   - WWHL guests on the next-up card: v1 "Guests: A & B" with a "Listing" tag, v2 "A & B" with a "Guests: Listing" pill
#   - the updated date: v1's footer says "Updated Thu, Dec 10, 2026.", v2's pill says "Updated Dec 10" (as the homepage's does)
# Hidden parts are read too: a show page carries the cards it will roll on to later in the day (rolling() below).
_NOTE = re.compile(r"^(?:Already streaming on Peacock\.|On Peacock .+ at 6:00 AM ET\.)$")
_is_tag = lambda n: "tag" in n.classes


def _every(node, compound):
    """Elements under node that match, hidden ones included."""
    return [n for n in node.walk(False) if n.matches(compound)]


def _key(node, kind, counts):
    """A record's key, worked out as page_facts.tagged works it out: its data-key, else its place among the unkeyed."""
    k = node.get("data-key")
    if not k:
        counts[kind] = counts.get(kind, 0) + 1
        k = str(counts[kind])
    return f"{kind}[{k}]"


def _v1_page(html):
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    out = _Facts()
    read = out.read = _Read()

    def add(path, value):
        read.append(value or "")
        v = say(path, value) if value is not None else ""
        if v:
            out.append((path, v))

    def link(path, a, words=True):
        if a is not None:
            if words:
                add(path, a.text)
            else:
                read.append(a.text)
            if a.get("href"):
                out.append((path + "@", a.get("href")))

    def pk(r, a):
        if a is None:
            return
        read.append(a.text)
        words = re.sub(r"^▶ ", "", a.text)
        if words == "Already on Peacock":
            out.append((r + "/already", words))
            words = "Watch on Peacock"
        out.append((r + "/pk", say(r + "/pk", words)))
        out.append((r + "/pk@", a.get("href")))

    def top(main):
        """The page top both kinds share: the heading, the answer line and the lines under it, and the updated date."""
        h1 = main.one(".hero h1")
        add("h1", h1.text_of(skip=lambda n: "fnm" in n.classes))
        fnm = h1.one(".fnm")
        add("full", fnm.text if fnm else "")
        lead = main.one("p.lead")
        ans = lead.one("#ans")
        add("answer", ans.text if ans else lead.text_of(skip=lambda n: "slot" in n.classes))
        for sl in lead.all(".slot"):
            a = sl.one("a")
            if a is not None or sl.text.startswith("No new episode"):
                add("skip", sl.text_of(skip=lambda n: n.tag == "a"))
                link("hol", a)
            else:
                add("slot", sl.text)
        foot = root.one("footer")
        m = re.search(r"Updated \w{3}, (\w{3} \d{1,2}), \d{4}\.", foot.text if foot else "")
        if m:
            out.append(("updated", "Updated " + m.group(1)))

    def answers_and_nav(main):
        faq = main.one("section.faq")
        if faq is not None:
            add("answers[1]/h2", faq.one("h2").text)
            for i, d in enumerate(faq.all("details"), 1):
                add(f"answers[1]/qa[{i}]/q", d.one("summary").text)
                add(f"answers[1]/qa[{i}]/a", d.one("p").text)
        for a in main.all(".shows a"):
            link("more[1]/show", a)

    return root, out, add, link, pk, top, answers_and_nav


def v1_show(html, hidden=True):
    """A show page or the WWHL page on main, in v2's vocabulary. hidden=False reads only what is on show (a drawn page)."""
    root, out, add, link, pk, top, answers_and_nav = _v1_page(html)
    read = out.read
    main = root.one("main")
    every = _every if hidden else (lambda node, compound: node.all(compound))
    wwhl = root.one("body").get("data-show") == "WWHL"
    top(main)

    counts = {}
    for card in every(main, "section.card.next"):
        r = _key(card, "next", counts)
        add(r + "/label", card.one(".k").text)
        w = card.one(".when")
        add(r + "/when", w.text if w else "")
        ttl = card.one(".ttl")
        read.append(ttl.text)
        title = ttl.text_of(skip=_is_tag)
        tag = ttl.one(".tag")
        out.append((r + "/title", re.sub(r"^Guests: ", "", title) if wwhl else title))
        if tag is not None:
            add(r + "/status", ("Guests: " if wwhl else "") + tag.text)
            read.append(tag.text)
        for p in card.children("p"):
            add(r + ("/meta" if wwhl else "/note" if _NOTE.match(p.text) else "/syn"), p.text)
        pk(r, card.one("a.pk"))

    def rows(sec, r0):
        n = {}
        for li in every(sec, "li"):
            r = r0 + "/" + _key(li, "ep", n)
            dtn = li.one(".dt")
            read.append(dtn.text_of(skip=lambda x: x.tag == "span"))
            out.append((r + "/date", dtn.text_of(skip=lambda x: x.tag == "span").replace(",", "", 1)))
            clock = dtn.one("span")
            if clock is not None and clock.text:
                read.append(clock.text)
                out.append((r + "/time", say(r + "/time", "Time TBA" if clock.text == "TBA" else clock.text)))
            ep = li.one(".ep")
            b = ep.one("b")
            read.append(b.text)
            add(r + "/title", b.text_of(skip=_is_tag))
            tag = b.one(".tag")
            add(r + "/status", tag.text if tag else "")
            syn = ep.one(".syn")
            add(r + ("/meta" if wwhl else "/syn"), syn.text if syn else "")
            pk(r, ep.one("a.pk"))
        more = sec.one(".drawer summary")
        add(r0 + "/more", more.text if more else "")
        gap = sec.one("p.gap")
        if gap is not None:
            read.append(gap.text)
            out.append((r0 + "/gap", re.sub(r"\s*\.$", "", gap.text_of(skip=lambda x: x.tag == "a"))))
            link(r0 + "/gaplink", gap.one("a"))

    n = {}
    for sec in main.all("section.card"):
        if {"next", "faq", "foot"} & set(sec.classes):
            continue
        h2 = sec.one("h2")
        if h2 is None:
            add("none", sec.text)
            continue
        head = h2.text
        kind = ("prem" if head.startswith("Premiere: ") else "radar" if head == "Next Season" else "coming" if head == "Coming Up"
                else "nights" if head == "WWHL Nights & Guests" else "earlier" if head == "Earlier WWHL Guests" else "off" if head == "Weeks Off"
                else "extras" if head == "After Show & Reunion" else "cast" if re.match(r"^Season \d+ Cast$", head)
                else "season" if re.match(r"^(?:Season \d+ (?:So Far|Episodes)|Recent Episodes)$", head) else None)
        if kind is None:
            out.append(("unknown section", head))    # a section this reader does not know: v2 has no such fact, so the comparison fails
            continue
        n[kind] = n.get(kind, 0) + 1
        r = f"{kind}[{n[kind]}]"
        add(r + "/h2", head)
        ps = sec.children("p")
        if kind in ("coming", "season", "nights", "earlier"):
            rows(sec, r)
        elif kind == "prem":
            b = ps[0].one("b")
            read.append(ps[0].text)
            add(r + "/date", b.text)
            out.append((r + "/when", re.sub(r"^· ?", "", ps[0].text_of(skip=lambda x: x.tag == "b"))))
            if not out[-1][1]:
                out.pop()
            for j, li in enumerate(sec.all("ul.eps li"), 1):
                add(f"{r}/item[{j}]/k", li.one(".dt").text)
                add(f"{r}/item[{j}]/v", li.one(".ep b").text)
        elif kind == "radar":
            read.append(ps[0].text)
            add(r + "/title", ps[0].one("b").text)
            out.append((r + "/text", re.sub(r"^: ", "", ps[0].text_of(skip=lambda x: x.tag == "b" or _is_tag(x)))))
            tag = ps[0].one(".tag")
            add(r + "/status", tag.text if tag else "")
            link(r + "/src", sec.one(".src a"))
        elif kind == "cast":
            add(r + "/text", ps[0].text)
            link(r + "/src", sec.one(".src a"), words=False)
        elif kind == "extras":
            i = 0
            for p in ps:
                b = p.one("b")
                if b is not None:
                    i += 1
                    read.append(p.text)
                    add(f"{r}/item[{i}]/title", b.text)
                    out.append((f"{r}/item[{i}]/text", re.sub(r"^: ", "", p.text_of(skip=lambda x: x.tag == "b"))))
                else:
                    add(f"{r}/item[{i}]/note", p.text)
        elif kind == "off":
            for p in ps:
                add(r + "/text", p.text)
    answers_and_nav(main)
    return out


def v1_holiday(html):
    """/holiday-schedule on main, in v2's vocabulary."""
    root, out, add, link, pk, top, answers_and_nav = _v1_page(html)
    read = out.read
    main = root.one("main")
    top(main)
    waits = 0
    for sec in main.children("section"):
        if "day" in sec.classes:
            r = f"day[{sec.get('id')}]"
            h2 = sec.one("h2")
            add(r + "/date", h2.text_of(skip=lambda x: "hol" in x.classes))
            hol = h2.one(".hol")
            add(r + "/hol", hol.text if hol else "")
            i = 0
            for li in sec.all("ul.hl li"):
                hs, hw = li.one(".hs"), li.one(".hw")
                if hs is None:
                    add(r + "/none", hw.text)
                    continue
                i += 1
                link(f"{r}/line[{i}]/show", hs.one("a"))
                read.append(hw.text)
                add(f"{r}/line[{i}]/what", hw.text_of(skip=_is_tag))
                tag = hw.one(".tag")
                add(f"{r}/line[{i}]/status", tag.text if tag else "")
        elif "wait" in sec.classes:
            waits += 1
            r = f"wait[{waits}]"
            span = sec.one("h2 .mut")
            read.append(span.text)
            out.append((r + "/span", re.sub(r"^· ", "", span.text)))
            for li in sec.all("ul.wl li"):
                rr = f"{r}/night[{li.get('id')}]"
                add(rr + "/date", li.one("b").text)
                hol = li.one(".hol")
                add(rr + "/hol", hol.text if hol else "")
                add(rr + "/what", li.one(".hw").text)
        elif sec.one("ul.ly") is not None:
            add("last[1]/h2", sec.one("h2").text)
            for j, li in enumerate(sec.all("ul.ly li"), 1):
                read.append(li.text)
                out.append((f"last[1]/ly[{j}]/text", li.text_of(skip=lambda x: x.tag == "a")))
                link(f"last[1]/ly[{j}]/src", li.one("a"))
            add("last[1]/note", sec.one("p.src").text)
        elif not {"faq", "foot"} & set(sec.classes):
            out.append(("unknown section", sec.text[:60]))
    answers_and_nav(main)
    return out


def rolling(html):
    """What the roll script will act on later in the day (v1's inline script; src/ui/show.js on v2), read the same way
    off either side, because both keep it in the same attributes: every card and list row with a data-key, its start
    and end, the answer line it brings with it, and whether it starts hidden. Plus which lists go when they empty."""
    root = html if isinstance(html, dom.Node) else dom.parse(html)
    out = []
    for n in root.walk(False):
        if n.get("data-key") is None and n.get("data-end") is None:
            continue
        base = f"roll/{'card' if n.get('data-ans') is not None or n.get('data-start') is not None else 'row'}[{n.get('data-key')}]"
        for name in ("start", "end"):
            if n.get("data-" + name):
                out.append((f"{base}/{name}", n.get("data-" + name)))
        if n.get("data-ans"):
            out.append((base + "/ans", say("roll/answer", dom.parse(n.get("data-ans")).text)))
        out.append((base + "/hidden", "yes" if n.hidden else "no"))
    for n in root.walk(False):
        if "roll" in n.classes:
            sec = n if n.tag == "section" else n.inside("section")
            h2 = sec.one("h2") if sec is not None else None
            out.append(("roll/list", h2.text if h2 is not None else "?"))
    return out


# Words that are labels on a v1 show page, not facts (everything else in <main> must be read by the reader above).
V1_SHOW_PARTS = lambda k: "badge" in k.classes or "cta" in k.classes
V1_SHOW_LABELS = {"·", ":", ".", "From", "Bravo's official cast announcement", "More Bravo Schedules", "Show Schedules", "Not listed yet", "Usual:", "Guests:"}
# Words that are labels on a v2 show page. A show page's back link lost its "←" in Afterglow step 6 (its chevron is an
# svg, aria-hidden); the holiday page's still has it.
V2_SHOW_LABELS = {"·", ":", ".", "From", "Tonight's schedule", "← Tonight's schedule", "Tonight's full Bravo lineup", "Not listed yet"}
V2_SHOW_LINKS = {
    "/": "v2's bar and footer link home, and so does the line above the show's name; v1 linked home from its bar and its lineup button",
}

# D-43 (Brent, Dec 14): the nights under Earlier WWHL Guests carry the Watch on Peacock button the last 8 nights have. Main's rows state
# the same night with no button, so the button is v2's own. Only in that one list, only on a row where main has none, only with those
# words, and only to WWHL's own Peacock page: the address main's page gives under the same list ("Past episodes are streaming on Peacock").
V2_WWHL_PK = re.compile(r"(earlier\[1\]/ep\[[^\]]+\])/pk(@?)")


def wwhl_links(main_facts, v2_facts):
    """The Peacock buttons v2 adds to the earlier WWHL nights, as facts. Anything else about them is compared like any other fact."""
    theirs, home = {p for p, _ in main_facts}, dict(main_facts).get("earlier[1]/gaplink@")
    return [(p, v) for p, v in v2_facts for m in [V2_WWHL_PK.fullmatch(p)]
            if m and home and p not in theirs and m.group(1) + "/title" in theirs and v == (home if m.group(2) else "Watch on Peacock")]


def compare_show_pages(main_html, v2_html, holiday=False, hidden=True, least=6):
    """Everything that differs between main's show page (or /wwhl, or /holiday-schedule) and v2's. Empty = the same facts.
    hidden=True (a built page) also compares the cards waiting their turn and what the roll script will do with them;
    hidden=False (a page a browser has drawn) compares what is on show."""
    A, B = dom.parse(main_html), dom.parse(v2_html)
    try:
        fa = v1_holiday(A) if holiday else v1_show(A, hidden)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as e:
        return [f"main's page could not be read ({type(e).__name__}: {e}): a part the v1 reader expects is missing, so nothing was compared"]
    fb = v2(B, hidden)
    if len(fa) < least or len(fb) < least:
        return [f"too few facts were read to compare anything (main {len(fa)}, v2 {len(fb)}): a reader has lost the page"]
    added = [] if holiday else wwhl_links(fa, fb)
    out = differences(fa, [f for f in fb if f not in added])
    if hidden and not holiday:
        out += differences(rolling(A), rolling(B))
    out += unread(A, fa, V1_SHOW_PARTS, V1_SHOW_LABELS, hidden)
    out += untagged(B, V2_SHOW_LABELS, hidden)
    am, bm = A.one("main"), B.one("main")
    la, lb = links(am, hidden), links(bm, hidden)
    out += [f"main's page links to {u} and v2's does not" for u in sorted(la - lb)]
    out += [f"v2's page links to {u} and main's does not (a link v2 adds must be listed in V2_SHOW_LINKS with its reason)" for u in sorted(lb - la - set(V2_SHOW_LINKS))]
    out += [f"main links to {u} somewhere on the page and v2 links to it nowhere" for u in sorted(links(A, True) - links(B, True))]
    return out


def showpage(path, main_bytes, v2_bytes):
    """The manifest's "showpage" reader: a show page, /wwhl or /holiday-schedule as main built it against v2's, fact for
    fact (the cards waiting their turn included), and the two pages' <head> tag for tag."""
    a, b = main_bytes.decode("utf-8", "replace"), v2_bytes.decode("utf-8", "replace")
    return compare_show_pages(a, b, holiday=path == "holiday-schedule.html") + head_differences(with_short_title(a), b)


# ============================================================================================================
# Phase 3B: /about, /me, /widget, /developers, the 404 page and /beta/slc-receipts/
# ============================================================================================================
# These pages hold no schedule: they are words, links, a form, a box of code. v2 rebuilds their look and keeps what they
# say, so nothing on them is tagged; they are compared whole. A page is read as its blocks of words: every element that
# holds words of its own gives one block, the words of everything inside it included ("Created by Brent Unkrich, an
# independent ..." is one block; so is a button's label, a table cell, an <option>). Main's side is its whole <body>
# (v1's small bar and footer were written into each page); v2's side is its <main>, because the bar and footer around
# it are the shared ones every v2 page has. The two lists of blocks must be equal, counting repeats, except for the
# blocks listed per page below, each with its reason. A listed block that is no longer there fails too, so the lists
# cannot go stale.
#
# What is compared besides the words:
#   - links: every address main's page links to, v2's page links to; every link in v2's <main> is one main had, with the
#     same rel and target
#   - anchors: every id main's page has (#contact, #privacy, #schedule-json, #copy ...), v2's page has
#   - the contact form and its thank-you note: the same bytes (PLAN 2.7.8)
#   - the code box on /widget: the same characters (and check N23 holds it to widget.js)
#   - the <head>, tag for tag, except the tags listed per page
# /me and the beta page draw their words in the browser, so their built HTML is only half the story: parity opens both
# on both sides in headless Chrome and compares what is on show in each state (tests/parity/run.py, check_utility_views).
_BAR = "v1's own small bar; v2 has the shared bar, whose mark links home"
_HOME = "v1's footer was one link home; v2 has the shared footer, and its bar links home"
_SITE_NAME = "v2 adds the site's name to the share tags of every public page (PLAN 2.7.9, check N06); v1 had none here"
_NOTCH = "the beta page takes the shared <head>: the viewport and Home Screen tags every other page has"
_BACK = "the back link home: v1 drew its arrow as a character; v2's polish pass (D-40) draws it as an icon (hidden from screen readers), the show pages' one back link, so the words are the same less the arrow"
_FOOT = "said once, in the footer every page has (D-42): a page no longer repeats it above the footer. tests/test_home.py holds the footer to it"
UTILITY = {
    "about.html": {
        "main_only": {"Clubhouse Tonight": _BAR, "clubhousetonight.com": _HOME, "← Tonight's schedule": _BACK,
                      "Not affiliated with Bravo, NBCUniversal or Peacock. Show names and trademarks belong to their owners. Episode details are summarized in our own words, with links to official sources. Listings are cross-checked with data from TVmaze, licensed CC BY-SA 4.0.": _FOOT},
        "v2_only": {"Tonight's schedule": _BACK},
        "head": {"meta og:site_name": _SITE_NAME},
    },
    "widget.html": {
        "main_only": {"Clubhouse Tonight": _BAR,
                      "Times are Eastern. Not affiliated with Bravo, NBCUniversal, Peacock or Scriptable. · About & contact":
                          "v1's footer line. The shared footer says the times are Eastern, that the site is not affiliated with Bravo, NBCUniversal or Peacock, and links About; Scriptable is named on this page alone (below)",
                      "← Tonight's schedule": _BACK},
        "v2_only": {"Not affiliated with Scriptable.": "the part of v1's footer sentence the shared footer does not say, now the last line of the page (D-42)",
                    "Tonight's schedule": _BACK},
        "head": {"meta og:site_name": _SITE_NAME},
    },
    "developers.html": {
        "main_only": {"Clubhouse Tonight": _BAR, "clubhousetonight.com · About & contact": "v1's footer: a link home and a link to About. Both are in v2's shared bar and footer",
                      "Not affiliated with Bravo, NBCUniversal or Peacock. Show names and trademarks belong to their owners.": _FOOT,
                      "← Tonight's schedule": _BACK},
        "v2_only": {"Tonight's schedule": _BACK},
        "head": {"meta og:site_name": _SITE_NAME},
    },
    "404.html": {},
    "me.html": {},
    "beta/slc-receipts/index.html": {
        "main_only": {"Clubhouse Tonight": _BAR, "❄": "v1's decoration above the title (a snowflake, hidden from screen readers). v2's page is lit in the show's colours"},
        # v1's built page is empty until its script runs. v2's holds the first stage (the season premiere) in its HTML,
        # so the page reads with JavaScript off and nothing later is spoiled. Built, v2 may say more than main; drawn
        # in a browser, each stage must say exactly what main's says (check_utility_views).
        "built_more": True,
        "head": {"meta viewport": _NOTCH, "meta apple-mobile-web-app-capable": _NOTCH, "meta mobile-web-app-capable": _NOTCH, "meta apple-mobile-web-app-status-bar-style": _NOTCH},
    },
}


def blocks(node, hidden=False):
    """The blocks of words under node, in page order: one for every element that holds words of its own."""
    out = []
    for k in node.kids:
        if isinstance(k, str) or k.tag in dom.UNSEEN or (k.hidden and not hidden):
            continue
        if any(isinstance(x, str) and x.strip() for x in k.kids):
            t = k.text
            if t:
                out.append(t)
        else:
            out += blocks(k, hidden)
    return out


def _anchors(node, seen=True):
    """Every link under node as (address, rel, target). seen=True leaves out links under a hidden part, as blocks() does."""
    return {(a.get("href"), " ".join(sorted((a.get("rel") or "").split())), a.get("target") or "")
            for a in node.walk(seen) if a.tag == "a" and a.get("href") and not a.get("href").startswith("#")}


_FORM = re.compile(r"<form\b.*?</form\s*>", re.S | re.I)
_SENT_NOTE = re.compile(r"""<div\b[^>]*\brole\s*=\s*["']status["'][^>]*>.*?</div\s*>""", re.S | re.I)
_CODE_BOX = re.compile(r"<textarea\b[^>]*>(.*?)</textarea\s*>", re.S | re.I)


def compare_utility(page, main_html, v2_html, drawn=False):
    """Everything that differs between main's utility page and v2's. Empty = they say the same.
    drawn=True is for a page a browser has drawn (both sides' <body>, as it then reads): the built-page allowance
    ("built_more") does not apply, and the head and the raw bytes are not looked at again."""
    rules = UTILITY.get(page)
    if rules is None:
        return [f"no rules for the utility page {page} (tests/parity/facts.py, UTILITY), so it cannot be compared"]
    A, B = dom.parse(main_html), dom.parse(v2_html)
    a_body, b_main = A.one("body") or A, B.one("main")
    if b_main is None:
        return ["v2's page has no <main>"]
    from collections import Counter
    fa, fb = Counter(blocks(a_body)), Counter(blocks(b_main))
    if sum(fa.values()) < 3 or sum(fb.values()) < 3:
        return [f"too few words were read to compare anything (main {sum(fa.values())} blocks, v2 {sum(fb.values())}): a reader has lost the page"]
    out = []
    for side, got, key in (("main", fa, "main_only"), ("v2", fb, "v2_only")):
        for text in rules.get(key, {}):
            if got[text] < 1:
                out.append(f"{side}'s page no longer says {text[:70]!r}, which is listed as a difference made on purpose: take it off the list (UTILITY in tests/parity/facts.py)")
            else:
                got[text] -= 1
    more_ok = rules.get("built_more") and not drawn
    out += [f"only main says {t[:110]!r}" for t, n in sorted((fa - fb).items()) for _ in range(n)]
    if not more_ok:
        out += [f"only v2 says {t[:110]!r}" for t, n in sorted((fb - fa).items()) for _ in range(n)]
    la, lb_main, lb_all = _anchors(a_body), _anchors(b_main), {x[0] for x in _anchors(B, seen=False)}
    out += [f"main's page links to {u} and v2's page links to it nowhere" for u in sorted({x[0] for x in la} - lb_all)]
    extra = set() if more_ok else lb_main - la
    out += [f"v2's page links to {u} (rel {r or 'none'}, target {t or 'none'}) and main's has no such link" for u, r, t in sorted(extra)]
    ids = lambda root: {n.get("id") for n in root.walk(False) if n.get("id")}
    out += [f"main's page has the anchor #{i} and v2's has none: a link to it would land at the top" for i in sorted(ids(a_body) - ids(B))]
    if drawn:
        return out
    fa_, fb_ = _FORM.findall(main_html), _FORM.findall(v2_html)
    if fa_ != fb_:
        out.append(f"the form's markup differs (main has {len(fa_)} form(s), v2 {len(fb_)}): it must be the same byte for byte (PLAN 2.7.8)")
    if fa_ and _SENT_NOTE.findall(main_html) != _SENT_NOTE.findall(v2_html):
        out.append("the thank-you note shown after the form is sent differs: it must be the same byte for byte")
    ca, cb = _CODE_BOX.findall(main_html), _CODE_BOX.findall(v2_html)
    unesc = lambda boxes: [html_lib.unescape(x) for x in boxes]   # the two builds escape an apostrophe differently; a browser reads the same character
    if unesc(ca) != unesc(cb):
        out.append("the code in the box differs between main's page and v2's")
    return out


def head_differences_but(main_html, v2_html, allowed, where="UTILITY"):
    """head_differences, less the tags a page changes on purpose: {kind: reason}. One that no longer differs fails."""
    diffs = head_differences(main_html, v2_html)
    out = []
    for kind, _ in allowed.items():
        hit = [d for d in diffs if f"<{kind}>" in d]
        if not hit:
            out.append(f"head: <{kind}> is listed as a difference made on purpose and no longer differs: take it off the list ({where} in tests/parity/facts.py)")
        diffs = [d for d in diffs if d not in hit]
    return diffs + out


def utility(path, main_bytes, v2_bytes):
    """The manifest's "utility" reader: /about, /me, /widget, /developers, the 404 page or the beta page as main has
    it against v2's built page: every block of words, the links, the anchors, the form and the code box, and the
    two pages' <head> tag for tag."""
    a, b = main_bytes.decode("utf-8", "replace"), v2_bytes.decode("utf-8", "replace")
    return compare_utility(path, a, b) + head_differences_but(a, b, UTILITY.get(path, {}).get("head", {}))


# ------------------------------------------------------------------------------------------- Extras pages (Phase 4A)
# The hub, the Iconic page, the Christmas guide, the RHOBH Season 1 episode guide and Trip Atlas. v2 rebuilt their
# layout on the shared system, so they are compared as what they say. A page is read as its blocks of words (blocks,
# above), and each block is cut at every " · " into the facts it lists, because the two layouts group the same facts
# on different lines ("New Jersey · S7 E1 · 2016" against "New Jersey" and "S7 E1 · 2016"). Capital letters and a
# closing full stop do not count; every word and every number does, as often as it is said.
#   - A decoration a screen reader is told to skip (aria-hidden="true": a show's badge beside its name, an emoji)
#     is not read, on either side.
#   - main's own bar and footer menu (<nav>) are not read as words: v2 has the shared bar and footer. Every address
#     they link to must still be linked from v2's page, and that is checked.
#   - Anything else that differs is listed here with its reason. A listed difference that is no longer there fails.
_X_SKIP = "v1's skip link; v2's is in the shared bar, outside <main>"
_X_FOOT = "v1's Extras footer; v2 has the shared footer, with the same not-affiliated line"
_X_PROTO = "v1's footer called Extras a prototype; on v2 it is part of the site"
_X_HEAD = "the shared <head>: the viewport and Home Screen tags every other v2 page has"
_X_SHARE = "v2 gives Extras the share tags every public page has (PLAN Phase 4: 'the same og and twitter tags as the rest of the site'; check N06)"
_X_TITLE = "over 62 characters on main; shortened (PLAN Phase 4, check N02)"
_X_ONE = "v1 showed one episode at a time, with links to the one before, the one after and back to the season. v2 lists every episode on one page, so those links have nothing to do"
_X_COMMON = {
    "main_only": {"skip to content": _X_SKIP,
                  "re:fan-made, not affiliated with bravo, nbcuniversal or peacock\\. no network logos, key art or cast photos; .+": _X_FOOT,
                  "re:clubhouse extras is a v1 prototype \\(dec 2026\\)\\. part of clubhouse tonight, the free bravo schedule": _X_PROTO},
    "head": {"meta viewport": _X_HEAD, "meta apple-mobile-web-app-capable": _X_HEAD, "meta mobile-web-app-capable": _X_HEAD,
             "meta apple-mobile-web-app-status-bar-style": _X_HEAD, "meta og:site_name": _X_SHARE, "meta og:image": _X_SHARE,
             "meta og:image:width": _X_SHARE, "meta og:image:height": _X_SHARE, "meta twitter:card": _X_SHARE},
}
_X_TREE = ("D-44 (Brent's Dec 15 review: no emoji on Extras): the Christmas banner's heading starts with a line icon a screen reader skips, "
           "where main's starts with the 🎄 emoji, which a screen reader reads out")
EXTRAS = {
    "extras/index.html": {
        "main_only": {"the ones fans still quote. gold star means iconic, everywhere in extras": "v2's Iconic chip is the brand pink, not gold: gold is Peacock's alone (DESIGN.md)",
                      "🎄 the housewives christmas episodes": _X_TREE},
        "v2_only": {"the ones fans still quote. a star means iconic, everywhere in extras": "the same line without the colour",
                    "the housewives christmas episodes": _X_TREE},
        "head": {"title": _X_TITLE, "meta og:title": _X_TITLE},
    },
    "extras/iconic/index.html": {},
    "extras/watch/christmas/index.html": {
        "main_only": {"re:all \\d+ holiday episodesevery christmas, holiday party and new year’s episode, ranked": "the fold's two lines, which v1's markup ran together"},
        "v2_only": {"re:all \\d+ holiday episodes": "the fold's first line", "every christmas, holiday party and new year’s episode, ranked": "the fold's second line",
                    # D-46 (Brent, Dec 15): two scores out of 10 on every scored episode ("10" and its screen-reader "out of 10" are read
                    # here as one line). main has the same scores in data/extras/ but its v1 page shows none. The list's switch is not read:
                    # it is hidden until its script runs. tests/test_extras_pages.py holds the scores and the switch
                    "re:christmas \\d+(\\.5)? ?out of 10": "D-46: the Christmas score", "re:drama \\d+(\\.5)? ?out of 10": "D-46: the drama score"},
        "head": {"title": _X_TITLE, "meta og:title": _X_TITLE},
    },
    "extras/episodes/rhobh/season-1/index.html": {
        # main draws this page with a script, one view at a time: the season, then one view per episode. v2's page holds
        # every episode, each in a fold. So main's views are read one after the other and compared with v2's page as
        # "is it said" (a line main repeats in 18 views is on v2's page once).
        "main_only": {"re:‹ \\d+\\. .+": _X_ONE, "re:\\d+\\. .+ ›": _X_ONE, "back to season 1 ›": _X_ONE, "‹ season 1": _X_ONE,
                      "re:episode \\d+ of \\d+": _X_ONE, "rhobh season 1": "v1's label above one episode's view; v2's page says it in its trail (Extras, Beverly Hills, Season 1) and its heading"},
        "joined": "v1's season list ran an episode's title and its tag together in one line (\"Reunion: Part 1Reunion\"); v2 says the title and the tag, each on its own",
        "head": {"title": _X_TITLE, "meta og:title": _X_TITLE},
    },
    "extras/trips/index.html": {
        # Both sides draw this page with a script, so it is compared as a browser draws it, view by view
        # (check_extras_views in run.py), with main's trips.json given to both pages.
        # v2's legend under the map (which show each pin colour is, what the ring styles mean) is from the approved
        # Trip Atlas mockup (D-20) and main has none, so the parity script lifts it out before the pages are read;
        # tests/test_extras_pages.py holds what it says.
        "v2_only": {"search places": "the search box's name, as a label; v1 gave it as a placeholder, which this reader reads on neither side"},
        "joined": "v1 ran two lines together in one block (\"Pick a pin.Or tap a trip card below\", \"Trip status Confirmed\"); v2 says each on its own",
    },
}
EXTRAS["extras/watch/index.html"] = {"main_only": {"🎄 christmas episodes": _X_TREE}, "v2_only": {"christmas episodes": _X_TREE}}
EXTRAS_FRANCHISE = {}
_X_PLAN = ("main's other-way-in card offers \"Plan it\" for a season the planner cannot start at (it starts at Season 1 or at the recommended season), "
           "so the button opened a Season 1 plan. v2 keeps the card and its advice and leaves that button out")
for _k in ("rhoc", "rhoa", "rhonj", "rhobh"):   # the guides whose other way in is not Season 1 (altStart in data/extras/)
    EXTRAS[f"extras/watch/{_k}/index.html"] = {"main_only": {"plan it": _X_PLAN}}


def said(node, hidden=False):
    """What a page says under node, as a Counter of facts: its blocks of words, cut at every " · "."""
    from collections import Counter

    def words(n):
        out = []
        for k in n.kids:
            if isinstance(k, str) or k.tag in dom.UNSEEN or (k.hidden and not hidden) or k.get("aria-hidden") == "true" or (n is node and k.tag == "nav"):
                continue
            if k.tag == "nav" and k.inside("main") is None:
                continue
            if any(isinstance(x, str) and x.strip() for x in k.kids):
                t = _spoken(k, hidden)
                if t:
                    out.append(t)
            else:
                out += words(k)
        return out
    got = Counter()
    for block in words(node):
        for part in re.split(r"\s*·\s*", block):
            part = part.strip().rstrip(".").strip().lower()
            if part:
                got[part] += 1
    return got


def _spoken(node, hidden=False):
    """A block's words without the decorations inside it."""
    out = []
    for k in node.kids:
        if isinstance(k, str):
            out.append(k)
        elif k.tag in dom.UNSEEN or (k.hidden and not hidden) or k.get("aria-hidden") == "true":
            continue
        else:
            out.append(_spoken(k, hidden))
    return " ".join("".join(out).split())


def _take(got, listed, side, where):
    """Take each listed difference out of got (a Counter). Returns the problems: a listed one that is not there."""
    out = []
    for text in listed:
        if text.startswith("re:"):
            rx = re.compile(text[3:])
            hits = [t for t in got if got[t] > 0 and rx.fullmatch(t)]
        elif got[text] > 0:   # a line listed by its words is taken off once: the page may say the same words elsewhere
            got[text] -= 1
            continue
        else:
            hits = []
        if not hits:
            out.append(f"{side}'s page no longer says {text[:70]!r}, which is listed as a difference made on purpose: take it off the list ({where} in tests/parity/facts.py)")
        for t in hits:
            del got[t]
    return out


FRANCHISE_PAGE = re.compile(r"extras/watch/(?!christmas/)[a-z0-9]+/index\.html")   # one guide per franchise (Phase 4B)


def extras_rules(page):
    r = EXTRAS.get(page)
    if r is None and FRANCHISE_PAGE.fullmatch(page):
        r = EXTRAS_FRANCHISE
    if r is None:
        return None
    return {k: {**_X_COMMON.get(k, {}), **r.get(k, {})} for k in ("main_only", "v2_only", "head")} | {x: r[x] for x in r if x not in ("main_only", "v2_only", "head")}


def compare_extras(page, main_said, v2_said, as_sets=False, more_ok=False, listed=True):
    """The differences between what main's Extras page says and what v2's says (two Counters from said()).
    as_sets: main's page was read in several views that repeat the same lines, so only "is it said" is compared.
    more_ok: v2's built page may say more than main's (main's is empty until its script runs), never less.
    listed=False: the differences made on purpose were taken out already."""
    from collections import Counter
    rules = extras_rules(page)
    if rules is None:
        return [f"no rules for the Extras page {page} (EXTRAS in tests/parity/facts.py), so it cannot be compared"]
    fa, fb = Counter(main_said), Counter(v2_said)
    if sum(fa.values()) < 3 or sum(fb.values()) < 3:
        return [f"too few words were read to compare anything (main {sum(fa.values())} facts, v2 {sum(fb.values())}): a reader has lost the page"]
    out = []
    if as_sets:
        fa, fb = Counter(set(fa)), Counter(set(fb))
    if listed:
        out += _take(fa, rules["main_only"], "main", "EXTRAS") + _take(fb, rules["v2_only"], "v2", "EXTRAS")
    if rules.get("joined"):   # a line of main's that is two of v2's lines run together says nothing v2 does not
        bare = lambda t: t.strip().rstrip(".").strip()
        found = 0
        for t in [t for t in fa if fa[t] > fb[t]]:
            for i in range(1, len(t)):
                x, y = bare(t[:i]), bare(t[i:])
                if fb[x] > 0 and fb[y] > (1 if x == y else 0):
                    found += 1
                    n = 1 if as_sets else min(fa[t] - fb[t], fb[x], fb[y])
                    fa[t] -= n
                    if not as_sets:            # counted: the two lines of v2's are that one line of main's
                        fb[x] -= n
                        fb[y] -= n
                    break
        if not found:
            out.append("main's page no longer runs two of v2's lines together, which is listed as a difference made on purpose: take \"joined\" off the list (EXTRAS in tests/parity/facts.py)")
    out += [f"only main says {t[:110]!r}" for t, n in sorted((fa - fb).items()) for _ in range(n)]
    if not more_ok:
        out += [f"only v2 says {t[:110]!r}" for t, n in sorted((fb - fa).items()) for _ in range(n)]
    return out


def extras_links(main_root, v2_root, more_ok=False):
    """Links and anchors: every address main's page links to is linked from v2's page; inside <main>, v2 adds none."""
    a_body, b_main = main_root.one("body") or main_root, v2_root.one("main")
    la, lb_main, lb_all = _anchors(a_body), _anchors(b_main), {x[0] for x in _anchors(v2_root, seen=False)}
    out = [f"main's page links to {u} and v2's page links to it nowhere" for u in sorted({x[0] for x in la} - lb_all)]
    if not more_ok:
        out += [f"v2's page links to {u} and main's has no such link" for u in sorted({x[0] for x in lb_main} - {x[0] for x in la})]
    return out


def extras(path, main_bytes, v2_bytes):
    """The manifest's "extras" reader: one of the five Extras pages v2 builds, as main built it against v2's built page.
    The hub, the Iconic page and the Christmas guide are whole in their HTML on both sides and are compared in full.
    The episode guide and Trip Atlas are drawn by a script on main, so here v2's page may say more than main's built
    page; what a browser draws on each side is compared by the parity script (check_extras_views)."""
    a, b = main_bytes.decode("utf-8", "replace"), v2_bytes.decode("utf-8", "replace")
    A, B = dom.parse(a), dom.parse(b)
    if B.one("main") is None:
        return ["v2's page has no <main>"]
    rules = extras_rules(path)
    if rules is None:
        return [f"no rules for the Extras page {path} (EXTRAS in tests/parity/facts.py), so it cannot be compared"]
    drawn = path in EXTRAS_DRAWN   # main's built page is a shell with a "loading" line: its words are compared once drawn
    out = [] if drawn else compare_extras(path, said(A.one("body") or A), said(B.one("main")))
    out += extras_links(A, B, more_ok=drawn)
    ids = lambda root: {n.get("id") for n in root.walk(False) if n.get("id")}
    if not drawn:
        out += [f"main's page has the anchor #{i} and v2's has none: a link to it would land at the top" for i in sorted(ids(A.one("main") or A) - ids(B))]
    return out + head_differences_but(a, b, rules["head"], "EXTRAS")


EXTRAS_DRAWN = ("extras/episodes/rhobh/season-1/index.html", "extras/trips/index.html")   # main draws these with a script

READERS = {"homepage": homepage, "showpage": showpage, "utility": utility, "extras": extras}


if __name__ == "__main__":
    text = open(sys.argv[2], encoding="utf-8").read()
    for p, v in {"v2": v2, "v1": v1, "v1show": v1_show, "v1holiday": v1_holiday, "v2show": lambda t: v2(t, True)}[sys.argv[1]](text):
        print(f"{p} = {v}")
