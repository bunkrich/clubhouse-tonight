"""Holiday schedule page (/holiday-schedule): what it says, from data.js on every build. Run by showpages.run().

v2, Phase 3A: this file no longer writes any HTML. build() returns the page as a model (each night's lines, the answers,
the title, the JSON-LD) and src/build/shows.js draws it with src/pages/holiday.html. The logic below is v1's.

Answers "is <show> new on Christmas / New Year's?" for the two weeks around the holidays. Every line comes from data.js:
EPISODES (new episodes), SKIPS (nights Bravo really skips), WWHL.airings / WWHL.off, GRID (regular slots) and LISTED_THROUGH.
Nothing is guessed: a regular slot past LISTED_THROUGH with no row says "not announced yet", and fills in by itself as the
daily refresh adds listings. No new data fields; to mark a skipped night, add it to SKIPS in data.js as usual.
"""
import datetime as dt, json, re

SLUG = "holiday-schedule"
NAMES = {(12, 24): "Christmas Eve", (12, 25): "Christmas Day", (12, 31): "New Year's Eve", (1, 1): "New Year's Day"}
# Last year's pattern, shown as history only (never used to fill this year's nights). Each line needs a source.
LAST_YEAR = [
    ("RHOP had no new episode on Sun, Dec 28, 2025 and returned Sun, Jan 4, 2026 with Season 10, Episode 13.",
     "https://www.bravotv.com/index%2ephp/the-daily-dish/whats-new-on-bravo-tonight-december-28-2005-rhop-married-to-medicine"),
]


def window(today):
    """Dec 20 – Jan 3 of this holiday season (the coming one until Jan 10, then next year's)."""
    y = today.year - 1 if (today.month == 1 and today.day <= 10) else today.year
    start = dt.date(y, 12, 20)
    return [start + dt.timedelta(days=i) for i in range(15)]


def has_nights(c, days):
    """True once data.js holds anything for these nights: an episode, a skipped night, a WWHL night or a WWHL break."""
    first, last = days[0].isoformat(), days[-1].isoformat()
    w = c.get("WWHL") or {}
    return (any(first <= x[0] <= last for x in c.get("EPISODES", [])) or any(first <= k[0] <= last for k in c.get("SKIPS") or [])
            or any(first <= n <= last for n in (w.get("airings") or {})) or any(o[0] <= last and o[1] >= first for o in w.get("off", [])))


def season(today, c, arch=None):
    """(the nights the page shows, past?). The coming or current season, as window() says, while it is on and until Jan 10.
    From Jan 11 the season that just ended stays, in the past tense, until data.js lists something for next season's
    nights (audit SEO-03): before, the page turned into an empty "not listed yet" card for next December and dropped the
    record of what aired. Only a season the archive or data.js holds nights for: tracking began in November 2026."""
    days = window(today)
    if today >= days[0] or (today.month == 1 and today.day <= 10) or has_nights(c, days):
        return days, False
    start = dt.date(days[0].year - 1, 12, 20)
    gone = [start + dt.timedelta(days=i) for i in range(15)]
    first, last = gone[0].isoformat(), gone[-1].isoformat()
    a = arch or {}
    kept = has_nights(c, gone) or any(first <= r[0] <= last for r in a.get("episodes", [])) or any(first <= n <= last for n in a.get("wwhl") or {})
    return (gone, True) if kept else (days, False)


def build(c, sp, active, chip, arch=None):
    """The page's model. sp = the showpages module (its date helpers); chip(show) = a link to that show's page.
    arch = the episode archive (history.json), which holds a past season's nights once data.js has dropped them."""
    nice, t12, D = sp.nice, sp.t12, sp.D
    today = sp.today_ny()
    days, past = season(today, c, arch)
    first, last = days[0].isoformat(), days[-1].isoformat()
    year = days[0].year
    arch = arch or {"episodes": [], "wwhl": {}}
    listed = c.get("LISTED_THROUGH") or ""
    full = c.get("FULL", {})
    fn = lambda s: full.get(s, s)
    skips = c.get("SKIPS") or []
    w = c["WWHL"]
    tag = lambda st: st if st in sp.UNSURE else ""
    dow = lambda d: d.strftime("%a")
    # data.js keeps only the last 8 days of aired nights, so from Dec 29 on the season's first nights live in the archive
    # alone: without it the page said "No new episode listed" for a show that aired (audit SEO-03). data.js wins a field.
    import history
    eps = {}
    for x in [r for r in arch.get("episodes", []) if first <= r[0] <= last] + [x for x in c["EPISODES"] if first <= x[0] <= last]:
        k = history.key(x)
        eps[k] = history.merge_row(eps[k], x) if k in eps else list(x)
    eps = list(eps.values())
    airings, guests = dict(w.get("airings") or {}), dict(w.get("guests") or {})
    for night, n in (arch.get("wwhl") or {}).items():
        if first <= night <= last and n.get("ep") and n.get("at") and night not in airings:
            airings[night] = [n["ep"], n["at"], n.get("st", "ok")]
            if n.get("guests"):
                guests.setdefault(night, [n["guests"], n.get("gst", "ok")])

    def wwhl_row(ds):
        a, g = airings.get(ds), guests.get(ds)
        return ("97", "WWHL", "new", f"Episode {a[0]}" + (f" · {g[0]}" if g else "" if past else " · guests not announced yet"),
                a[2] if not g or g[1] == "ok" else g[1], None, a[1], ds) if a else None

    def past_rows(d):
        """A night of a season that has ended: what aired, the nights Bravo skipped and WWHL's break. Never the weekly
        grid: it is this season's lineup, not that one's."""
        ds = d.isoformat()
        out = [(x[1] or "99", x[2], "new", x[3], x[4], x[1]) for x in eps if x[0] == ds]
        slot = lambda show: next((sl[0] for g in c["GRID"] if g[0] == dow(d) for sl in g[1] if sl[1] == show), "98")
        for k in skips:
            if k[0] == ds and not any(r[1] == k[1] for r in out):
                out.append((slot(k[1]), k[1], "skip", k[2], "ok", ""))
        out += [r for r in [wwhl_row(ds)] if r]
        off = next((o for o in w.get("off", []) if o[0] <= ds <= o[1]), None)
        if off:
            out.append(("97", "WWHL", "off", off[2], off[3] if len(off) > 3 else "ok", None))
        return sorted(out, key=lambda r: r[0])

    def rows_for(d):
        """[(time sort key, show, state, text, status)] for one night. state: new | skip | tba | off."""
        if past:
            return past_rows(d)
        ds = d.isoformat()
        out, used = [], set()
        for x in sorted([x for x in eps if x[0] == ds], key=lambda x: x[1] or "99"):
            out.append((x[1] or "99", x[2], "new", x[3], x[4], x[1]))
            used.add((x[2], x[1]))
        airs = {x[2] for x in eps if x[0] == ds}  # shows with a new episode that night, whatever the time
        times = {x[1] for x in eps if x[0] == ds}
        for g in c["GRID"]:
            if g[0] != dow(d):
                continue
            for sl in g[1]:
                if "After Show" in sl[2] or (sl[1], sl[0]) in used:
                    continue
                if sl[0] in times:  # another show's episode takes this slot that night (e.g. a new season moving in)
                    continue
                sk = next((k for k in skips if k[0] == ds and k[1] == sl[1]), None)
                if sk:
                    out.append((sl[0], sl[1], "skip", sk[2], "ok", sl[0]))
                elif sl[1] in airs:  # it airs at another time that night (9:15 PM, not its usual 9:00 PM), so it isn't off
                    continue
                elif ds > listed:
                    out.append((sl[0], sl[1], "tba", "", "", sl[0]))
                else:
                    out.append((sl[0], sl[1], "skip", "No new episode listed", "ok", sl[0]))
        for k in skips:  # a skip for a show with no GRID slot that night still gets a line
            if k[0] == ds and not any(r[1] == k[1] for r in out):
                out.append(("98", k[1], "skip", k[2], "ok", ""))
        out += [r for r in [wwhl_row(ds)] if r]
        off = next((o for o in w.get("off", []) if o[0] <= ds <= o[1]), None)
        if off:
            out.append(("97", "WWHL", "off", off[2], off[3] if len(off) > 3 else "ok", None))
        return sorted(out, key=lambda r: r[0])

    plan = [(d, rows_for(d)) for d in days]
    tba_any = any(r[2] == "tba" for _, rs in plan for r in rs)
    ww_last = max([n for n in airings] + [o[1] for o in w.get("off", [])] or [""])

    def li(r):
        """One show's line on a night: {"show": link, "what": [bold word, the rest], "st": source tag}."""
        _, show, state, text, st, tm = r[:6]
        link = chip(show)
        if show == "WWHL" and state == "new":
            when = sp.wwhl_when(r[7], r[6])  # "Late Sun · airs Mon 3:00 AM ET" when it runs past midnight
            return {"show": link, "state": "new", "what": ["New", f" · {when} · {text}"], "st": tag(st)}
        if state == "new":
            return {"show": link, "state": "new", "what": ["New", f" · {t12(tm) + ' ET' if tm else 'time TBA'} · {text}"], "st": tag(st)}
        if state == "tba":
            return {"show": link, "state": "tba", "what": ["", f"Usual {t12(tm)} slot · not announced yet"]}
        if state == "off":
            return {"show": link, "state": "skip", "what": ["", f"Off · {text}"], "st": tag(st)}
        # a reason that says so already ("..., no new episode", "No new episode listed") stands alone: never twice (DES-19)
        return {"show": link, "state": "skip", "what": ["", text if re.search(r"\bno new\b", text, re.I) else f"No new episode · {text}"]}

    def empty(d):
        """A night with nothing on it: definite only once listings cover it."""
        if past:
            return "No new Bravo episodes."
        if d.isoformat() <= listed:
            return "No new Bravo episodes listed."
        return f"No regular Bravo shows on {d.strftime('%A')}s, and nothing extra is listed yet."

    def pending(d, rs):
        """Nothing known yet: only usual slots awaiting listings, or an empty night past LISTED_THROUGH."""
        return not past and all(r[2] == "tba" for r in rs) and (rs or d.isoformat() > listed)

    def wait_li(d, rs):
        return {"id": d.isoformat(), "date": nice(d.isoformat()), "hol": NAMES.get((d.month, d.day), ""),
                "slots": [[chip(r[1], r[1]), t12(r[5]) + " ET"] for r in rs]}

    # Chronological. Nights with something confirmed get a full card; runs of nights still waiting on listings
    # share one compact card, so the page isn't a long stack of empty boxes.
    cards, run_ = [], []
    def flush():
        if run_:
            # one night alone has no span: its own line under the heading already gives the date (DES-19)
            span = f"{nice(run_[0][0].isoformat())} – {nice(run_[-1][0].isoformat())}" if len(run_) > 1 else ""
            cards.append({"t": "wait", "span": span, "rows": [wait_li(d, rs) for d, rs in run_]})
            run_.clear()
    for d, rs in plan:
        if pending(d, rs):
            run_.append((d, rs))
            continue
        flush()
        card = {"t": "day", "id": d.isoformat(), "date": nice(d.isoformat()), "hol": NAMES.get((d.month, d.day), ""), "rows": [li(r) for r in rs]}
        if not rs:
            card["none"] = empty(d)
        cards.append(card)
    flush()
    def answer(d):
        rs = dict(plan)[d]
        new = [r for r in rs if r[2] == "new"]
        nm = lambda r: (r[1] if r[1] != "WWHL" else "WWHL")
        if past:
            return ("Yes: " + "; ".join(nm(r) + (f" at {t12(r[5])} ET" if r[5] else "") for r in new) + "." if new
                    else f"No. Bravo aired no new episodes on {nice(d.isoformat(), True)}.")
        if any(r[2] == "tba" for r in rs):
            got = (" So far listed: " + ", ".join(nm(r) for r in new) + ".") if new else ""
            return f"Not announced yet. Bravo hasn't posted listings for {nice(d.isoformat())}.{got} This page updates every morning."
        if new:
            return "Yes: " + "; ".join(f"{nm(r)}" + (f" at {t12(r[5])} ET" if r[5] else "") for r in new) + "."
        if d.isoformat() > listed:
            return f"Nothing is listed for {nice(d.isoformat())} yet. Bravo has no regular new shows on {d.strftime('%A')}s; if a special is added, it shows up here."
        return f"No new Bravo episodes are listed for {nice(d.isoformat())}."

    qa = []
    for d in days:
        hol = NAMES.get((d.month, d.day))
        if hol:
            qa.append((f"{'Was' if past else 'Is'} there new Bravo on {hol} {d.year}?", answer(d)))
    offs = [o for o in w.get("off", []) if o[1] >= first and o[0] <= last]
    if offs and past:
        qa.append(("Was WWHL off for the holidays?", " ".join(f"WWHL was off {nice(o[0], True)} – {nice(o[1], True)}: {o[2]}." for o in offs)))
    elif offs:
        qa.append(("Is WWHL off for the holidays?", " ".join(f"WWHL is off {nice(o[0])} – {nice(o[1])}: {o[2]}." for o in offs)))
    elif ww_last < last and not past:
        qa.append(("Is WWHL off for the holidays?",
                   "Bravo hasn't announced WWHL's holiday nights yet" + (f"; the latest night listed is {nice(ww_last)}" if ww_last else "") + ". This page updates every morning."))

    if past:
        lead = ["What aired on Bravo over the holidays", f", {nice(first, True)} – {nice(last, True)}: every new episode, skipped night "
                f"and WWHL break, from Bravo's schedule and TV listings. The {year + 1} holiday nights fill in here once Bravo lists them."]
    elif tba_any and listed < first:
        lead = ["Bravo hasn't announced its holiday schedule yet.", f" Listings don't reach {nice(first)} – {nice(last)} yet; "
                "every night below fills in by itself as Bravo and TV listings post them."]
    elif tba_any:
        lead = ["Bravo hasn't announced its full holiday schedule yet.", f" Listings run through {nice(listed)}; "
                "every night below fills in by itself as Bravo and TV listings post them."]
    else:
        lead = ["Every new episode, skipped night and WWHL break", " from Dec 20 to Jan 3, from Bravo's schedule and TV listings."]
    title = f"Bravo Holiday Schedule {year}: Christmas & New Year's"
    desc = (f"Is your Bravo show new on Christmas or New Year's? Every new episode and skipped night, Dec 20 – Jan 3"
            + (", updated as Bravo announces them." if tba_any else ", from Bravo's schedule."))
    blocks = [json.dumps({"@context": "https://schema.org", "@type": "WebPage", "url": f"{sp.SITE}/{SLUG}", "name": title, "dateModified": c["UPDATED"],
                          "isPartOf": {"@type": "WebSite", "name": "Clubhouse Tonight", "url": sp.SITE + "/"}})]
    if qa:
        blocks.append(json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}))
    return {"kind": "holiday", "slug": SLUG, "show": "holiday", "h1": f"Bravo Holiday Schedule {year}", "title": title, "desc": desc, "og": title, "ld": blocks,
            "ans": lead, "slot": "All times Eastern. New episodes stream on Peacock the next morning at 6 AM.",
            "days": cards, "last": [[t, u] for t, u in LAST_YEAR],
            "last_note": "History only." if past else "History only. This year's nights above come from this year's listings.",
            "qa": qa, "nav": [chip(x) for x in active], "updated": c["UPDATED"]}
