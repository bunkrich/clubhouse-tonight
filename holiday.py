"""Holiday schedule page (/holiday-schedule), built from data.js on every build. Run by showpages.run().

Answers "is <show> new on Christmas / New Year's?" for the two weeks around the holidays. Every line comes from data.js:
EPISODES (new episodes), SKIPS (nights Bravo really skips), WWHL.airings / WWHL.off, GRID (regular slots) and LISTED_THROUGH.
Nothing is guessed: a regular slot past LISTED_THROUGH with no row says "not announced yet", and fills in by itself as the
daily refresh adds listings. No new data fields; to mark a skipped night, add it to SKIPS in data.js as usual.
"""
import datetime as dt, json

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


def build(c, sp, active, cvars):
    """Write holiday-schedule.html. sp = the showpages module (shared CSS, helpers, tracking)."""
    e, nice, t12, D = sp.e, sp.nice, sp.t12, sp.D
    today = sp.today_ny()
    days = window(today)
    first, last = days[0].isoformat(), days[-1].isoformat()
    year = days[0].year
    listed = c.get("LISTED_THROUGH") or ""
    full = c.get("FULL", {})
    fn = lambda s: full.get(s, s)
    skips = c.get("SKIPS") or []
    w = c["WWHL"]
    airings = w.get("airings") or {}
    tag = lambda st: {"li": "Listing", "rep": "Reported", "chk": "Unconfirmed"}.get(st, "")
    dow = lambda d: d.strftime("%a")

    def rows_for(d):
        """[(time sort key, show, state, text, status)] for one night. state: new | skip | tba | off."""
        ds = d.isoformat()
        out, used = [], set()
        for x in sorted([x for x in c["EPISODES"] if x[0] == ds], key=lambda x: x[1] or "99"):
            out.append((x[1] or "99", x[2], "new", x[3], x[4], x[1]))
            used.add((x[2], x[1]))
        airs = {x[2] for x in c["EPISODES"] if x[0] == ds}  # shows with a new episode that night, whatever the time
        times = {x[1] for x in c["EPISODES"] if x[0] == ds}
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
        a = airings.get(ds)
        if a:
            g = (w.get("guests") or {}).get(ds)
            out.append(("97", "WWHL", "new", f"Episode {a[0]}" + (f" · {g[0]}" if g else " · guests not announced yet"),
                        a[2] if not g or g[1] == "ok" else g[1], None, a[1], ds))
        off = next((o for o in w.get("off", []) if o[0] <= ds <= o[1]), None)
        if off:
            out.append(("97", "WWHL", "off", off[2], off[3] if len(off) > 3 else "ok", None))
        return sorted(out, key=lambda r: r[0])

    plan = [(d, rows_for(d)) for d in days]
    tba_any = any(r[2] == "tba" for _, rs in plan for r in rs)
    ww_last = max([n for n in airings] + [o[1] for o in w.get("off", [])] or [""])

    def li(r):
        _, show, state, text, st, tm = r[:6]
        name = fn(show) if len(fn(show)) <= 28 else show
        link = f'<a href="/{sp.slug(show)}" style="{cvars(show)}">{e(name)}</a>'
        t = tag(st)
        tg = f'<span class="tag">{t}</span>' if t else ""
        if show == "WWHL" and state == "new":
            when = sp.wwhl_when(r[7], r[6])  # "Late Sun · airs Mon 3:00 AM ET" when it runs past midnight
            return f'<li class="new"><span class="hs">{link}</span><span class="hw"><b>New</b> · {e(when)} · {e(text)}{tg}</span></li>'
        if state == "new":
            return f'<li class="new"><span class="hs">{link}</span><span class="hw"><b>New</b> · {e(t12(tm) + " ET" if tm else "time TBA")} · {e(text)}{tg}</span></li>'
        if state == "tba":
            return f'<li class="tba"><span class="hs">{link}</span><span class="hw">Usual {e(t12(tm))} slot · not announced yet</span></li>'
        if state == "off":
            return f'<li class="skip"><span class="hs">{link}</span><span class="hw">Off · {e(text)}{tg}</span></li>'
        return f'<li class="skip"><span class="hs">{link}</span><span class="hw">No new episode · {e(text)}</span></li>'

    def empty(d):
        """A night with nothing on it: definite only once listings cover it."""
        if d.isoformat() <= listed:
            return "No new Bravo episodes listed."
        return f"No regular Bravo shows on {d.strftime('%A')}s, and nothing extra is listed yet."

    def pending(d, rs):
        """Nothing known yet: only usual slots awaiting listings, or an empty night past LISTED_THROUGH."""
        return all(r[2] == "tba" for r in rs) and (rs or d.isoformat() > listed)

    def wait_li(d, rs):
        hol = NAMES.get((d.month, d.day))
        slots = " · ".join(f'<a href="/{sp.slug(r[1])}" style="{cvars(r[1])}">{e(r[1])}</a> {e(t12(r[5]))}' for r in rs)
        what = f'<span class="hw">Usual: {slots}</span>' if rs else '<span class="hw">No regular shows</span>'
        return (f'<li id="{d.isoformat()}"><b>{e(nice(d.isoformat()))}</b>' + (f' <span class="hol">{e(hol)}</span>' if hol else "") + what + '</li>')

    # Chronological. Nights with something confirmed get a full card; runs of nights still waiting on listings
    # share one compact card, so the page isn't a long stack of empty boxes.
    cards, run_ = [], []
    def flush():
        if run_:
            span = nice(run_[0][0].isoformat()) + (f" – {nice(run_[-1][0].isoformat())}" if len(run_) > 1 else "")
            cards.append(f'<section class="card wait"><h2>Not listed yet <span class="mut">· {e(span)}</span></h2><ul class="wl">{"".join(wait_li(d, rs) for d, rs in run_)}</ul></section>')
            run_.clear()
    for d, rs in plan:
        if pending(d, rs):
            run_.append((d, rs))
            continue
        flush()
        hol = NAMES.get((d.month, d.day))
        head = f'{e(nice(d.isoformat()))}' + (f' <span class="hol">{e(hol)}</span>' if hol else "")
        body = "".join(li(r) for r in rs) or f'<li class="skip"><span class="hw">{e(empty(d))}</span></li>'
        cards.append(f'<section class="card day{" holi" if hol else ""}" id="{d.isoformat()}"><h2>{head}</h2><ul class="hl">{body}</ul></section>')
    flush()

    def answer(d):
        rs = dict(plan)[d]
        new = [r for r in rs if r[2] == "new"]
        nm = lambda r: (r[1] if r[1] != "WWHL" else "WWHL")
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
            qa.append((f"Is there new Bravo on {hol} {d.year}?", answer(d)))
    offs = [o for o in w.get("off", []) if o[1] >= first and o[0] <= last]
    if offs:
        qa.append(("Is WWHL off for the holidays?", " ".join(f"WWHL is off {nice(o[0])} – {nice(o[1])}: {o[2]}." for o in offs)))
    elif ww_last < last:
        qa.append(("Is WWHL off for the holidays?",
                   "Bravo hasn't announced WWHL's holiday nights yet" + (f"; the latest night listed is {nice(ww_last)}" if ww_last else "") + ". This page updates every morning."))

    if tba_any:
        lead = (f"<b>Bravo hasn't announced its full holiday schedule yet.</b> Listings run through {e(nice(listed))}; "
                "every night below fills in by itself as Bravo and TV listings post them.")
    else:
        lead = "<b>Every new episode, skipped night and WWHL break</b> from Dec 20 to Jan 3, from Bravo's schedule and TV listings."
    lead += '<span class="slot">All times Eastern. New episodes stream on Peacock the next morning at 6 AM.</span>'
    past = "".join(f'<li>{e(t)} <a href="{e(u)}">Source</a></li>' for t, u in LAST_YEAR)
    sections = "".join(cards) + (f'<section class="card"><h2>Last Year, for Reference</h2><ul class="ly">{past}</ul>'
                                 '<p class="mut src">History only. This year\'s nights above come from this year\'s listings.</p></section>' if past else "")
    faq = ('<section class="card faq"><h2>Quick Answers</h2>'
           + "".join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in qa) + '</section>') if qa else ""
    faq_ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}) + '</script>') if qa else ""
    title = f"Bravo Holiday Schedule {year}: Christmas & New Year's"
    desc = (f"Is your Bravo show new on Christmas or New Year's? Every new episode and skipped night, Dec 20 – Jan 3"
            + (", updated as Bravo announces them." if tba_any else ", from Bravo's schedule."))
    nav = "".join(f'<a href="/{sp.slug(x)}" style="{cvars(x)}">{e(fn(x) if len(fn(x)) <= 28 else x)}</a>' for x in active)
    css = sp.CSS + """
.hl{list-style:none;margin:0;padding:0}.hl li{display:grid;grid-template-columns:minmax(120px,190px) 1fr;gap:2px 14px;padding:10px 0;border-top:1px solid var(--line)}.hl li:first-child{border-top:0}
.hs a{position:relative;font-weight:750;text-decoration:none;display:inline-flex;align-items:center;gap:7px}.hs a::after{content:"";position:absolute;inset:-10px -2px}.hs a::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--c1);box-shadow:0 0 5px -1px var(--c1)}
.hs a:hover{text-decoration:underline;text-underline-offset:3px}.hw{color:var(--mut);font-size:15px}.new .hw b{color:var(--ink)}.new .hw{color:var(--ink)}.tba .hw{color:var(--dim);font-style:italic}
.hol{display:inline-block;margin-left:8px;padding:2px 10px;border-radius:99px;font-size:12.5px;font-weight:800;color:#1a0d00;background:linear-gradient(90deg,#ffd25a,#ff9d4f);vertical-align:2px}
.card.holi{border-color:rgba(255,210,90,.45)}.ly{margin:0;padding-left:18px;color:var(--mut)}.ly a{color:var(--ink)}
.wl{list-style:none;margin:0;padding:0}.wl li{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;padding:8px 0;border-top:1px solid var(--line);font-size:14.5px}.wl li:first-child{border-top:0}
.wl b{min-width:118px}.wl .hw{font-size:14px;color:var(--dim)}.wl a{color:var(--mut);text-decoration:none;font-weight:700;display:inline-flex;align-items:center;min-height:32px;position:relative}.wl a::after{content:"";position:absolute;inset:-6px -2px}.wl a:hover{text-decoration:underline}
.wait h2 .mut{font-weight:600;font-size:15px}
@media(max-width:560px){.hl li{grid-template-columns:1fr}}"""
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#0b0718">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{sp.SITE}/{SLUG}">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:site_name" content="Clubhouse Tonight">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{sp.SITE}/{SLUG}"><meta property="og:image" content="{sp.SITE}/og.jpg?v=3"><meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebPage", "url": f"{sp.SITE}/{SLUG}", "name": title, "dateModified": c["UPDATED"], "isPartOf": {"@type": "WebSite", "name": "Clubhouse Tonight", "url": sp.SITE + "/"}})}</script>
{faq_ld}
<style>html{{background:#0b0718;padding-top:env(safe-area-inset-top)}}{css}</style>
</head>
<body data-show="holiday" style="--c1:#ffd25a;--c2:#ff4fae">
<div class="bar"><div class="wrap"><a class="brand" href="/">Clubhouse <span>Tonight</span></a><a class="back" href="/">← Tonight's schedule</a></div></div>
<main class="wrap">
  <div class="hero"><span class="badge ink" aria-hidden="true">🎄</span><h1>Bravo Holiday Schedule {year}</h1></div>
  <p class="lead">{lead}</p>
  {sections}
  {faq}
  <section class="card foot" data-nosnippet><h2>Show Schedules</h2><div class="shows">{nav}</div><a class="cta" href="/">Tonight's full Bravo lineup</a></section>
</main>
<footer><div class="wrap" data-nosnippet>Updated {e(nice(c["UPDATED"], True))}. All times Eastern. Not affiliated with Bravo, NBCUniversal or Peacock. · <a href="/about">About &amp; contact</a></div></footer>
{sp.TRACK}
</body>
</html>
"""
    open(f"{SLUG}.html", "w").write(page)
    return {"days": [(d.isoformat(), rs) for d, rs in plan], "tba": tba_any}
