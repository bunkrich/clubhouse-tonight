"""The show pages' facts (/rhoslc, /wwhl ...) and the schedule.json builder, from data.js. Run by build.py.

v2, Phase 3A: this file no longer writes any HTML. For each page it works out what the page says (the answer line,
the next-up cards, the episode lists, Quick Answers, the title, the description and the JSON-LD) and puts it in MODELS.
src/build/shows.js draws the pages from those models with the templates in src/pages/. The facts and their rules are
v1's, line for line; only where the markup is made has moved. The schedule.json builder below is unchanged."""
import datetime as dt, json, re

SITE = "https://clubhousetonight.com"


def load():
    from src.data import loader  # the one loader (PLAN 4.2): the same reader check.js, validate.py and build.py use
    return loader.data()


def slug(s):
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))


def D(s):
    return dt.date.fromisoformat(s)


def guides():
    """The franchises with a Watch guide of their own, as {key: abbr}: every franchise in data/extras/franchises.json (which
    main owns; this only reads it) has one at /extras/watch/<key>/. A show's page whose address is one of those keys links
    to its guide, so the two pages about one series point at each other (audit SEO-08; the guide links back)."""
    try:
        with open("data/extras/franchises.json", encoding="utf-8") as f:
            return {x["key"]: x["abbr"] for x in json.load(f)["franchises"]}
    except FileNotFoundError:   # a build without Extras data links to no guide
        return {}


def last_seasons():
    """What the Extras data knows about each franchise that has aired: {"RHOBH": {"seasons": [...], "episodes": [...]}}, oldest
    first (data/extras/, refreshed from TVmaze every week; this only reads it). A show the schedule has never carried has no
    row in history.json, so its page takes the season that just ended from here."""
    out = {}
    try:
        with open("data/extras/seasons.json", encoding="utf-8") as f:
            seasons = json.load(f)["seasons"]
        for key, abbr in guides().items():
            mine = sorted((x for x in seasons if x["franchise"] == key and x.get("premiere") and not x.get("partial")), key=lambda x: x["season"])
            if mine:
                with open(f"data/extras/episodes/{key}.json", encoding="utf-8") as f:
                    out[abbr] = {"seasons": mine, "episodes": json.load(f)["episodes"],
                                 "starts": [x for x in seasons if x["franchise"] == key and x.get("premiere")]}   # the season on now too, for next_season.py
    except FileNotFoundError:   # a build without Extras data: those pages say less
        out = {}
    try:   # the returning shows that are not Real Housewives (scripts/past_seasons.py)
        with open("data/past-seasons.json", encoding="utf-8") as f:
            for show, x in json.load(f)["shows"].items():
                out[show] = {"seasons": x["seasons"], "episodes": x["episodes"], "starts": x["seasons"]}
    except FileNotFoundError:
        pass
    return out


def nice(s, year=False):
    d = D(s)
    out = d.strftime("%a, %b ") + str(d.day)
    return out + (f", {d.year}" if year else "")


def t12(t):
    if not t:
        return "TBA"
    h, m = map(int, t.split(":"))
    return f"{h % 12 or 12}:{m:02d} {'PM' if h >= 12 else 'AM'}"


from zoneinfo import ZoneInfo  # required: never fall back to the server's own date
from src.data import clock

NY = ZoneInfo("America/New_York")


def today_ny():
    """A TV day: rolls over at 6 AM New York time (same as the homepage and widget)."""
    return D(clock.tv_day())   # the one clock, so CT_NOW freezes these pages with the homepage (audit DATA-08)


def at_ny(date, hhmm, minutes=0):
    """ISO timestamp (with ET offset) for a date + HH:MM, plus optional minutes."""
    h, m = map(int, (hhmm or "20:00").split(":"))
    return (dt.datetime.combine(D(date), dt.time(h, m), NY) + dt.timedelta(minutes=minutes)).isoformat()


def runtime(ep):
    """Minutes, from Bravo's grid (9th field); default an hour."""
    try:
        return int(ep[8]) if len(ep) > 8 and ep[8] else 60
    except (TypeError, ValueError):
        return 60


def ep_window(ep):
    """(start, end) ISO timestamps with ET offset; untimed episodes run to the end of their day."""
    if not ep[1]:
        return at_ny(ep[0], "00:00"), at_ny(ep[0], "23:59")
    return at_ny(ep[0], ep[1]), at_ny(ep[0], ep[1], runtime(ep))


def tv_day_end(start):
    """When the TV night of an airing that starts at start (ISO, ET) is over: the next 6:00 AM ET, the hour the homepage's
    Tonight card rolls over and a new episode lands on Peacock. A 3:00 AM WWHL belongs to the night before, so its night ends
    at 6:00 AM the same morning. Until then a show page keeps an episode that has just aired on its card (src/ui/show.js)."""
    s = dt.datetime.fromisoformat(start).astimezone(NY)
    return at_ny((s.date() + dt.timedelta(days=0 if s.hour < 6 else 1)).isoformat(), "06:00")


def ww_window(a):
    mins = int(a[3]) if len(a) > 3 and a[3] else 30
    return at_ny(a[1][:10], a[1][11:]), at_ny(a[1][:10], a[1][11:], mins)


def wwhl_airing(w, night):
    """[ep, "YYYY-MM-DD HH:MM", st] or None for a WWHL viewing night."""
    return (w.get("airings") or {}).get(night)


def at_time(t):
    """' at 8:00 PM ET', or ', time TBA' for an episode Bravo hasn't timed yet."""
    return f" at {t12(t)} ET" if t else ", time TBA"


def ep_phrase(x):
    """Plain-English name of an EPISODES row: 'Season 11, Episode 8 (“Surprise Surprise”)' or 'the Season 15 premiere'."""
    head = [p.strip() for p in x[3].split(" · ")]
    m = re.match(r"S(\d+) E(\d+)(?:[–-](\d+))?$", head[0])
    if m:
        sn, a, b = m.groups()
        out = f"Season {sn}, Episodes {a}–{b}" if b else f"Season {sn}, Episode {a}"
        t = head[1] if len(head) > 1 else ""
        return out + (f" (“{t}”)" if t and not t[0].islower() and not b else "")
    m = re.match(r"S(\d+) premiere", head[0])
    return f"the Season {m.group(1)} premiere" if m else "the next episode"


def span(a, b):
    """Two dates as a reader says them: Jan 4 – 11, or Dec 22 – Jan 3. One date when they are the same."""
    a, b = D(a), D(b)
    end = "" if a == b else f" – {b.day}" if (a.year, a.month) == (b.year, b.month) else f" – {b:%b} {b.day}"
    return f"{a:%b} {a.day}{end}"


def wwhl_when(night, at):
    ad, t = at[:10], at[11:]
    if ad > night:
        return f"Late {D(night).strftime('%a')} · airs {D(ad).strftime('%a')} {t12(t)} ET"
    return f"{t12(t)} ET"


UNSURE = ("li", "rep", "chk")   # the statuses a page shows a pill for; a confirmed fact carries none (as on v1's pages)
TITLE_MAX = 62   # check N02's limit (src/checks/output.py); tests/test_shows.py holds the two together


def first_fit(titles):
    """The first title that fits N02's 62 characters, so a long-named show coming back (Below Deck Down Under,
    Ladies of London) never stops the morning build. When none fits it keeps the last, shortest one, and N02 still
    stops the build and says so."""
    return next((t for t in titles if len(t) <= TITLE_MAX), titles[-1])


def page_title(label, wrapped=""):
    """A show page's <title>, in the words people search (Search Console, Dec 14, 2026). It is the same every day and
    never says a new episode is on tonight: Google can show a title days after it read the page. The Housewives are
    looked up as "is RHONY on tonight", the other shows as "what night / what time is Southern Charm on".
    wrapped: the season number when the season has ended and nothing new is scheduled."""
    if wrapped:
        return first_fit([f"When Is {label} Back? Season {wrapped} Episodes & Peacock", f"{label} – Season {wrapped} Episodes & Peacock", f"{label} – Episodes & Peacock"])
    if label.startswith("RH"):
        return first_fit([f"Is {label} On Tonight? Next New Episode, Time & Peacock", f"{label} – Next Episode & Peacock"])
    return first_fit([f"What Night & Time Is {label} On? Next Episode & Peacock", f"{label} – Next Episode, Night & Time", f"{label} – Next Episode & Peacock",
                      f"{label} – Episodes & Peacock"])


def premiere_title(label, season):
    """The <title> of a show whose next season has not started: "when does RHOBH season 16 premiere" is what people search
    then (audit SEO-07). It never names a date: Google can show a title days after it read the page."""
    return first_fit([f"When Does {label} Season {season} Premiere? Date, News & Peacock", f"When Does {label} Season {season} Premiere? Date & Peacock",
                      f"{label} Season {season} Premiere Date & Peacock", f"{label} Season {season} Premiere Date", f"{label} – Episodes & Peacock"])


def next_day(d):
    """'Wednesday' from 'Tue'."""
    names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    return names[(next(i for i, n in enumerate(names) if n.startswith(d)) + 1) % 7]


def expected(row):
    """'February, after RHOSLC' from a RADAR row's text ("Expected February, after RHOSLC; ..."), or ''."""
    m = re.search(r"\bexpected ([^;.]+)", row[1], re.I) if row else None
    return m.group(1).strip() if m else ""


def wwhl_title(nights, today):
    """nights: the dates still to come. "Tonight" only on a day with a show, "This Week" only with one in the next 7 days."""
    days = [(D(d) - today).days for d in nights]
    if 0 in days:
        return "WWHL Guests Tonight & This Week: Watch What Happens Live"
    if any(0 < n < 7 for n in days):
        return "WWHL Guests This Week: Watch What Happens Live Schedule"
    return "WWHL Guests & Schedule: Watch What Happens Live"


def ld_episodes(rows):
    """The TVEpisode items of a show page's TVSeries JSON-LD, one per episode, for EPISODES rows in airing order."""
    out = []
    for x in rows:
        m = re.match(r"S(\d+) E(\d+)(?:[–-](\d+))?(?: · ([^·]+))?", x[3])
        if not m:
            continue
        first, last = sorted((int(m.group(2)), int(m.group(3) or m.group(2))))   # "S2 E2–1": Bravo aired them out of order (DATA-10)
        for num in range(first, last + 1):
            item = {"@type": "TVEpisode", "partOfSeason": {"@type": "TVSeason", "seasonNumber": int(m.group(1))}, "episodeNumber": num}
            t = (m.group(4) or "").strip()
            if t and not t[0].islower() and first == last:
                item["name"] = t  # a two-episode row has one combined title, so neither episode gets it
            if len(x) > 5 and x[5] and first == last:
                item["description"] = x[5]
            if num == first:  # date and time when confirmed, otherwise just the air date
                item["releasedEvent"] = {"@type": "PublicationEvent", "startDate": at_ny(x[0], x[1]) if x[1] else x[0], "publishedOn": {"@type": "BroadcastService", "name": "Bravo"}}
            if len(x) > 7 and x[7] and first == last:
                item["url"] = x[7]
            out.append(item)
    return out


SHORT = {}   # page slug -> data.js show name ("RHOP", "Below Deck"); filled by run(), used by weekly.py and build.py
PREMIERE = {}   # what /premieres says (src/build/premieres.py); filled by run(), drawn by src/build/pages.js
MODELS = []  # what each page says, one per page (the show pages, /wwhl, /holiday-schedule); filled by run(), drawn by src/build/shows.js


def run():
    c = load()
    today = today_ny()
    tstr = today.isoformat()
    import history
    arch = history.update(c, tstr)  # copies aired rows into history.json before data.js drops them
    full = c.get("FULL", {})
    shows_meta = c.get("SHOWS", {})
    fn = lambda s: full.get(s, s)
    del MODELS[:]
    GUIDES = guides()

    active = []
    for s in [x[2] for x in c["EPISODES"]] + [s[1] for g in c["GRID"] for s in g[1]] + [p.get("show") for p in c["PREMIERES"] if p.get("show")]:
        if s and s not in active:
            active.append(s)
    active.append("WWHL")
    # Shows on their way back (RETURNING in data.js): the page is up weeks before the premiere (audit SEO-07). It says what is
    # known until PREMIERES or EPISODES has a row for the season; from then on it is an ordinary show page.
    returning = c.get("RETURNING", {})
    FRANCHISES = last_seasons()
    from src.build import next_season   # "Where It Stands": data/next-season.json and our guess, kept apart from the schedule
    NEXT = next_season.load(shows_meta, today)
    # A show page is permanent once it exists (SEO, Dec 4): when a season wraps the page stays up in a
    # "between seasons" state instead of turning into a 404, so the ranking it built carries into next season.
    # Sources: every show in the episode archive, plus every page an earlier build published.
    onair = list(active)
    known = {slug(n): n for n in list(shows_meta) + list(full) + [r[2] for r in arch["episodes"]]}
    try:
        published = json.load(open("showpages.json"))
    except (OSError, ValueError):
        published = []
    for s in [r[2] for r in arch["episodes"]] + list(returning) + [known.get(p) for p in published]:
        if s and s not in active:
            active.append(s)
    page_names = {}

    def colours(s):
        m = shows_meta.get(s)
        return (m[0], m[1], m[2]) if m else (re.sub(r"[^A-Z]", "", s)[:3] or s[:2].upper(), "#7b6be0", "#3f2f9c")

    def chip(x, label=None):
        """A link to a show's page as the pages draw it: [slug, name, bright colour, deep colour]."""
        _, c1, c2 = colours(x)
        return [slug(x), label or (fn(x) if len(fn(x)) <= 28 else x), c1, c2]

    def peacock_url(s):
        if s == "WWHL":
            return c["WWHL"].get("peacock", "")
        m = shows_meta.get(s)
        return m[4] if m and len(m) > 4 else ""

    def streaming(ep):
        return len(ep) > 6 and ep[6] == "streaming"

    def drop_of(ep):
        if streaming(ep):
            return ep[0]
        return ep[6] if len(ep) > 6 and ep[6] else (D(ep[0]) + dt.timedelta(days=1)).isoformat()

    def is_live(drop):
        now = clock.now_ny()
        return drop < tstr or (drop == tstr and now.hour >= 6)

    def ep_row(ep, past, quiet=False):
        """One episode in a list: its date, time, title, source tag, synopsis and Peacock state."""
        drop = drop_of(ep)
        url = (ep[7] if len(ep) > 7 and ep[7] else "") or peacock_url(ep[2])
        live = is_live(drop)
        row = {"date": ep[0], "title": ep[3]}
        if quiet and off_air and D(ep[0]).year != today.year:   # a season that has wrapped: an earlier year is said, as on WWHL's page
            row["year"] = True
        if len(ep) > 5 and ep[5]:
            row["syn"] = ep[5]
        if quiet and url and (live or streaming(ep)):
            # season lists: every aired episode gets the same outline pill, same spot (design rule: one look per job)
            row["pk"] = {"k": "pko", "u": url, "aria": f"Watch on Peacock: {ep[3].split(' · ')[0]}"}   # the visible words first, as on the homepage (WCAG 2.5.3)
        elif url and streaming(ep):
            row["pk"] = {"k": "live", "u": url}
            row["already"] = True
        elif url:
            row["pk"] = {"k": "live", "u": url} if live else {"k": "soon", "u": url, "when": D(drop).strftime("%a") + " 6 AM ET"}
        if ep[4] in UNSURE and not past:
            row["st"] = ep[4]
        # an aired episode with no confirmed time just shows its date (never "TBA" for something that already aired)
        if ep[1] or not past:
            row["when"] = t12(ep[1]) + " ET" if ep[1] else "Time TBA"
        return row

    def plain(x):
        """An archived row as the season list shows it: 'S E · title' without dated notes ('back after a break')."""
        parts = x[3].split(" · ")
        keep = parts[:2] if len(parts) > 1 and parts[1][:1] and not parts[1][0].islower() else parts[:1]
        return list(x[:3]) + [" · ".join(keep)] + list(x[4:])

    def ep_list(rows, shown=4, what="episodes"):
        """The newest few rows, then the rest in a drawer (still in the HTML, so search engines read them)."""
        # every aired row uses the same outline pill; solid gold is kept for the single next-episode card
        out = {"rows": [ep_row(plain(x), True, True) for x in rows[:shown]]}
        if rows[shown:]:
            out["more"] = {"label": f"{len(rows) - shown} earlier {what}", "rows": [ep_row(plain(x), True, True) for x in rows[shown:]]}
        return out

    def cast_of(s, season):
        """(sentence, names, source URL) for the show's current season, from CAST in data.js; None if not listed."""
        cd = (c.get("CAST") or {}).get(s)
        if not cd or not season or str(cd.get("season")) != str(season):
            return None
        roles = cd.get("roles") or {}
        join = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
        main = [f"{roles[n]} {n}" if n in roles else n for n in cd["cast"]]
        new = cd.get("newcomer") or []
        main += [("newcomers " if len(new) > 1 else "newcomer ") + join(new)] if new else []
        line = join(main)
        fr = cd.get("friends") or []
        if fr:
            line += (", with friends " if len(fr) > 1 else ", with friend ") + join(fr)
        return line, cd["cast"] + new + fr, cd["src"]

    def skip_line(s):
        """('No new episode Sun, Dec 27 (holiday break) · back Sun, Jan 3.', link the holiday page?) from SKIPS in data.js."""
        soon = (today + dt.timedelta(days=21)).isoformat()
        out = []
        for k in sorted(x for x in (c.get("SKIPS") or []) if x[1] == s and tstr <= x[0] <= soon):
            nxt = next((x for x in sorted(c["EPISODES"], key=lambda x: x[0]) if x[2] == s and x[0] > k[0]), None)
            out.append(f"No new episode {'tonight' if k[0] == tstr else nice(k[0])} ({k[2]})"
                       + (f" · back {nice(nxt[0])}" if nxt else " · next episode not listed yet") + ".")
        return " ".join(out), dt.date(today.year, 12, 1) <= today or today <= dt.date(today.year, 1, 3)

    pages = []
    for s in active:
        sl = slug(s)
        name = fn(s)
        eps = [x for x in c["EPISODES"] if x[2] == s]
        now_iso = clock.now_ny().isoformat()
        is_up = lambda x: dt.datetime.fromisoformat(ep_window(x)[1]) > dt.datetime.fromisoformat(now_iso)
        up = sorted([x for x in eps if is_up(x)], key=lambda x: (x[0], x[1]))
        nowdt_ = dt.datetime.fromisoformat(now_iso)
        # three separate answers: what airs this TV night, the next broadcast still to come (up[0]), and the next Peacock drop
        tonight = sorted([x for x in eps if x[0] == tstr], key=lambda x: x[1] or "")
        drops = sorted([x for x in eps if not (len(x) > 6 and x[6] == "streaming")
                        and dt.datetime.fromisoformat(at_ny(x[6] if len(x) > 6 and x[6] else (D(x[0]) + dt.timedelta(days=1)).isoformat(), "06:00")) > nowdt_],
                       key=lambda x: (x[6] if len(x) > 6 and x[6] else (D(x[0]) + dt.timedelta(days=1)).isoformat(), x[0], x[1] or ""))
        past = sorted([x for x in eps if not is_up(x)], key=lambda x: (x[0], x[1]), reverse=True)
        season = ""
        for x in (up + past):
            m = re.search(r"\bS(\d+)\b", x[3])
            if m:
                season = m.group(1)
                break
        if not season:  # between seasons: the newest season in the archive
            seasons = [int(m.group(1)) for r in arch["episodes"] if r[2] == s for m in [re.match(r"S(\d+) E", r[3])] if m]
            season = str(max(seasons)) if seasons else ""
        off_air = s not in onair
        fr = FRANCHISES.get(s)
        if not season and fr and off_air:   # never on the schedule: the last season the franchise aired
            season = str(fr["seasons"][-1]["season"])
        # the season still to come, for a show whose page is about its premiere: a dated one (PREMIERES), or one with no date yet
        prem = [p for p in c["PREMIERES"] if p.get("show") == s and p["date"] >= tstr]
        dated = None if up or tonight or drops else next((p for p in prem if re.search(r" S\d+$", p["title"])), None)
        coming = re.search(r" S(\d+)$", dated["title"]).group(1) if dated else ""
        if not coming and off_air and s in returning and int(season or 0) < returning[s]["season"]:
            coming = str(returning[s]["season"])
        radar = next((r for r in c.get("RADAR", []) if r[0] in (f"{s} S{coming}", f"{name} S{coming}")), None) if coming else None
        slots =[(g[0], sl_[0]) for g in c["GRID"] for sl_ in g[1] if sl_[1] == s and "After Show" not in sl_[2]]
        days_full = {"Sun": "Sundays", "Mon": "Mondays", "Tue": "Tuesdays", "Wed": "Wednesdays", "Thu": "Thursdays", "Fri": "Fridays", "Sat": "Saturdays"}
        cards, sections = [], []   # the next-up cards (the first one shows; the rest wait their turn), then the sections under them
        skip_txt, hol, brk = "", False, None

        if s == "WWHL":
            w = c["WWHL"]
            since = (today - dt.timedelta(days=8)).isoformat()
            nights = sorted(set([d for d in w.get("guests", {}) if d >= since] + [d for d in (w.get("airings") or {}) if d >= since]))
            slot = "Bravo moves WWHL around night to night, sometimes past midnight, so every time here is copied from Bravo's own schedule."
            offs = [o for o in w.get("off", []) if o[1] >= tstr]
            nowdt = clock.now_ny()
            upn = [d for d in nights if wwhl_airing(w, d) and dt.datetime.fromisoformat(ww_window(wwhl_airing(w, d))[1]) > nowdt]

            def ww_when_txt(d):
                a = wwhl_airing(w, d)
                if a[1][:10] > d:
                    return f"late {D(d).strftime('%a')} night, {D(a[1][:10]).strftime('%a')} {t12(a[1][11:])} ET"
                return f"{'tonight' if d == tstr else nice(d)} at {t12(a[1][11:])} ET"

            def ww_ans(d):
                """The one-line answer at the top of the page for a WWHL night (rolls forward with the cards): [bold part, the rest]."""
                g = w.get("guests", {}).get(d)
                src = "" if not g or g[1] == "ok" else " (from TV listings)"
                return [f"Next WWHL: {ww_when_txt(d)}", " · " + (f"guests {g[0]}{src}." if g else "guests not announced yet.")]

            def card(d, label, hidden=False):
                a = wwhl_airing(w, d)
                g = w.get("guests", {}).get(d)
                start, end = ww_window(a)
                m = {"key": d, "start": start, "end": end, "day": tv_day_end(start), "ans": ww_ans(d), "label": label,
                     "when": nice(d) + " · " + wwhl_when(d, a[1]).replace("Late " + D(d).strftime("%a") + " · ", "late night, "),
                     "title": g[0] if g else "Guests not announced yet",
                     "meta": f"Episode {a[0]} · on Peacock {nice((D(d) + dt.timedelta(days=1)).isoformat())} at 6:00 AM ET."}
                if not g:
                    m["tba"] = True
                elif g[1] in UNSURE:
                    m["st"], m["stpre"] = g[1], "Guests: "
                if hidden:
                    m["hidden"] = True
                return m
            if upn:
                cards.append(card(upn[0], "Tonight's episode" if upn[0] == tstr else "Next episode"))
                for d2 in upn[1:]:
                    cards.append(card(d2, "Next episode", hidden=True))
            elif offs:
                cards.append({"label": "Next episode", "title": offs[0][2], "meta": f"Through {nice(offs[0][1])}."})
            # the break WWHL is on, or goes on this week, from Bravo's schedule (data.js): said at the top, with the source
            rest = next((o for o in offs if o[0] <= (today + dt.timedelta(days=6)).isoformat()), None)
            if rest:
                brk = {"on": rest[0] <= tstr, "span": span(rest[0], rest[1]), "text": rest[2].replace(" · ", ". ") + ".", "src": "https://www.bravotv.com/schedule"}
                if rest[3] in UNSURE:
                    brk["st"] = rest[3]
            if nights:
                def li(d):
                    a = wwhl_airing(w, d)
                    g = w.get("guests", {}).get(d)
                    row = {"date": d, "when": wwhl_when(d, a[1]) if a else "Time not tracked", "title": g[0] if g else "Guests not announced yet"}
                    if not g:
                        row["tba"] = True
                    if a:
                        row["meta"] = f"Episode {a[0]}"
                    live = is_live((D(d) + dt.timedelta(days=1)).isoformat())
                    if live and w.get("peacock"):
                        row["pk"] = {"k": "pko", "u": w.get("peacock"), "aria": "Watch on Peacock: the " + nice(d) + " WWHL"}
                    # the list never repeats the card above: tonight's row starts hidden, and the roll script swaps it as the card rolls on
                    if d in upn:
                        row["key"] = d
                        if d == upn[0]:
                            row["hidden"] = True
                    return row
                # who is on next, dated, each night with its time and its Peacock morning; the first is the card above until it has aired
                ahead = [x for x in nights if x >= tstr]
                if [x for x in ahead if x != (upn or [""])[0]]:   # with one night left, the card above says it all
                    soon = (D(ahead[0]) - today).days < 7 and not (rest and rest[0] <= tstr)
                    sections.append({"t": "list", "id": "nights", "roll": True, "h2": ("This Week’s WWHL Guests, " if soon else "The Next WWHL Guests, ") + span(ahead[0], ahead[-1]),
                                     "rows": [dict(li(d), key=d, drop=f"Peacock · {D(d) + dt.timedelta(days=1):%a} 6 AM") for d in ahead]})
            sections.append({"t": "find", "h2": "Who Was on WWHL?"})   # a search of the guest archive (/extras/wwhl-guests/)
            # the nights that have aired, newest first: the last 8 days from data.js, then the archive. The rest are in the guest archive
            older = [d for d in sorted(arch["wwhl"], reverse=True) if d < since and arch["wwhl"][d].get("guests")]
            aired = sorted([x for x in nights if x < tstr], reverse=True)
            if older or aired:
                def old_li(d):
                    n = arch["wwhl"][d]
                    row = {"date": d, "title": n["guests"]}
                    if D(d).year != today.year:
                        row["year"] = True
                    if n.get("at"):
                        row["when"] = wwhl_when(d, n["at"])
                    if n.get("ep"):
                        row["meta"] = f"Episode {n['ep']}"
                    if n.get("ep") and w.get("peacock"):   # v2 only (Brent, Dec 14; D-43): the same button the last 8 nights have. An aired, numbered night is on Peacock by now
                        row["pk"] = {"k": "pko", "u": w["peacock"], "aria": "Watch on Peacock: the " + nice(d) + " WWHL"}
                    return row
                rows = [li(d) for d in aired] + [old_li(d) for d in older]
                sec = {"t": "list", "id": "earlier", "h2": "Recent WWHL Guests", "rows": rows[:5]}
                if rows[5:]:
                    sec["more"] = {"label": f"{len(rows[5:20])} earlier nights", "rows": rows[5:20]}   # 20 in all, so the page keeps its size; every night is in the guest archive
                if w.get("peacock"):
                    sec["gap"] = ["Past episodes are", "streaming on Peacock", w.get("peacock")]
                sections.append(sec)
            later = [o for o in offs if o is not rest]   # the one at the top is not said twice
            if later:
                sections.append({"t": "off", "side": True, "h2": "Weeks Off", "items": [f"{nice(o[0])} – {nice(o[1])}: {o[2]}" for o in later]})
            ans0 = ww_ans(upn[0]) if upn else ["", "No new WWHL on the schedule right now."]
            qa = []
            if upn:
                g0 = w.get("guests", {}).get(upn[0])
                qa.append(("Who's on WWHL tonight?" if upn[0] == tstr else "Who's on the next WWHL?",
                           (f"{g0[0]}, on {nice(upn[0])}" + ("." if g0[1] == "ok" else ", per TV listings (Bravo hasn't confirmed yet).") if g0 else f"Bravo hasn't announced guests for {nice(upn[0])} yet. This page updates every morning.")))
            if upn:
                a0 = wwhl_airing(w, upn[0])
                qa.append(("What time is WWHL on tonight?" if upn[0] == tstr else "What time is the next WWHL?",
                           f"Episode {a0[0]} airs {ww_when_txt(upn[0])} on Bravo. The time changes night to night, and some episodes air after midnight; "
                           "every time here is copied from Bravo's own schedule."))
            else:
                qa.append(("What time is WWHL on tonight?", "It changes night to night, and some episodes air after midnight. Every time on this page is copied from Bravo's own schedule, in Eastern time."))
            if rest and rest[0] <= tstr and upn:
                qa.insert(0, ("When does WWHL come back?", f"New episodes return {nice(upn[0])}. WWHL is off {span(rest[0], rest[1])}, per Bravo's schedule."))
            qa.append(("When does WWHL come out on Peacock?", "Each episode streams on Peacock the next morning at 6:00 AM ET."))
            title = wwhl_title(upn, today)
            # this week's guests by name: the next 7 days, each night once, per Bravo or TV listings
            week = [(d, w["guests"][d]) for d in upn if d in w.get("guests", {}) and (D(d) - today).days < 7]
            if week:
                per = "Bravo" if all(g[1] == "ok" for _, g in week) else "TV listings" if all(g[1] != "ok" for _, g in week) else "Bravo and TV listings"
                qa.insert(1, ("Who are the WWHL guests this week?", "; ".join(f"{nice(d)}: {g[0]}" for d, g in week) + f". Guests are from {per}, and can change."))
            # The description stays true whenever Google shows it (it can be a week after it read the page): this week's
            # guests by name are on the page itself, in the answer above, not in the search result.
            if upn:
                desc = "Who's on Watch What Happens Live this week: every guest Bravo has announced, each air time and Peacock drop, checked every morning."
            else:
                desc = "No new WWHL on the schedule right now. Who's on Watch What Happens Live, every air time and Peacock drop, updated daily."
        else:
            when_bits = []
            if slots:
                when_bits.append(" and ".join(f"{days_full[d]} at {t12(t)}" for d, t in slots) + " on Bravo")
            slot = (f"Season {season}" + (" · " if when_bits else "") if season else "") + (when_bits[0].replace(" on Bravo", " ET") if when_bits else ("" if season else "On Bravo")) + "."
            if off_air or coming:
                slot = ""  # the answer line already names the season
            answers = []
            def next_card(n, label, hidden=False):
                drop = drop_of(n)
                url = (n[7] if len(n) > 7 and n[7] else "") or peacock_url(s)
                st, en = ep_window(n)
                if not n[1]:
                    st = en  # no confirmed clock: never show "On now" for it
                when_ = ("tonight" if n[0] == tstr else nice(n[0])) + at_time(n[1])
                what = "Season premiere" if ep_phrase(n).endswith("premiere") else "Next new episode"
                ans = [f"{what}: {when_}", " on Bravo · "
                       + ("already streaming on Peacock." if streaming(n) else f"streaming on Peacock {'tomorrow' if n[0] == tstr else nice(drop)} at 6 AM ET.")]
                answers.append(ans)
                m = {"key": n[0] + n[1], "start": st, "end": en, "day": tv_day_end(st), "ans": ans, "label": label,
                     "when": ("Tonight" if n[0] == tstr else nice(n[0])) + (f" · {t12(n[1])} ET" if n[1] else " · time TBA"), "title": n[3]}
                if n[4] in UNSURE:
                    m["st"] = n[4]
                if len(n) > 5 and n[5]:
                    m["syn"] = n[5]
                if streaming(n):
                    m["note"] = "Already streaming on Peacock."
                    if url:
                        m["pk"] = {"k": "live", "u": url}
                elif url:
                    # the answer line above and the button already say when it hits Peacock; spell it out only when there's no button
                    m["pk"] = {"k": "soon", "u": url, "when": D(drop).strftime("%a") + " 6 AM ET"}
                    m["drop"] = at_ny(drop, "06:00")   # when the pill turns into Watch on Peacock (src/ui/show.js)
                else:
                    m["note"] = f"On Peacock {nice(drop)} at 6:00 AM ET."
                if hidden:
                    m["hidden"] = True
                return m
            if up:
                cards.append(next_card(up[0], "Tonight's new episode" if up[0][0] == tstr else "Next new episode"))
                for n2 in up[1:]:
                    cards.append(next_card(n2, "Next new episode", hidden=True))
            if answers:
                ans0 = answers[0]
            elif drops:
                d0 = drops[0]
                ans0 = [f"Latest episode: {ep_phrase(d0)}",
                        f" aired {'tonight' if d0[0] == tstr else nice(d0[0])} · streaming on Peacock {nice(drop_of(d0))} at 6 AM ET."]
            elif dated:
                ans0 = [f"Season {coming} premiere: {nice(dated['date'])}{at_time(dated.get('time'))}",
                        " on Bravo" + ("." if dated["st"] == "ok" else ", per press reports. It isn't on Bravo's own schedule yet.")]
            elif coming:
                ans0 = [f"Season {coming} has no premiere date yet", (f" · expected {expected(radar)}, per press reports." if expected(radar) else " · Bravo hasn't announced one.")]
            elif off_air and season:
                last = max((r[0] for r in arch["episodes"] if r[2] == s and re.match(rf"S{season} E", r[3])), default="") or (fr["seasons"][-1]["finale"] if fr else "")
                ans0 = [f"Season {season} has wrapped", (f" · the last episode aired {nice(last, True)}" if last else "")
                        + ". No new season is on Bravo's schedule yet; this page updates the morning one is announced."]
            else:
                ans0 = ["", f"No new {s if s != name else name} episodes on the schedule right now."]
            skip_txt, hol = ("", False) if coming else skip_line(s)
            for p in prem:
                sections.append({"t": "prem", "h2": f"Premiere: {p['title']}", "date": nice(p["date"], True), "when": p.get("when", ""),
                                 "items": [[x[0], x[1]] for x in p.get("eps", [])]})
            if coming and not dated:   # what is known so far, each line with its own source and tag
                known_ = [{"text": f"Expected {expected(radar)}." if expected(radar) else radar[1] + ".", "st": radar[2], "src": radar[3]}] if radar else []
                known_ += [{"date": nice(n[0], True), "text": n[1], "st": n[2], "src": n[3]} for n in returning[s].get("news", []) if len(n) < 5 or tstr <= n[4]]
                if known_:
                    sections.append({"t": "news", "id": "known", "h2": f"Season {coming}: What We Know", "items": known_})
            # where the next season stands (next_season.py). While a season is on, it is about the one after, beside the episodes
            nxt = None
            opening = re.match(r"S(\d+) premiere", up[0][3]) if up else None   # the season's own first night is still to come
            if coming or season:
                n_ = int(coming or (opening.group(1) if opening else int(season) + 1))
                timing = next((r for r in c.get("RADAR", []) if r[0] in (f"{s} S{n_}", f"{name} S{n_}")), None)
                starts = next_season.premieres(NEXT, s, n_, today, fr["starts"] if fr else [], arch["episodes"]) if NEXT else []
                nxt = next_season.section(NEXT, s, n_, today, starts, dated=bool(dated or opening), timing=timing if expected(timing) else None)   # "no date yet" is not press timing
            if nxt:
                sections.append(dict(nxt, side=not (coming or off_air)))
            if off_air and (dated or not coming):  # what's known about the next season, from RADAR in data.js (same source tags as the homepage)
                for r in c.get("RADAR", []):
                    if r[0].startswith(s + " S") or r[0].startswith(name + " S"):
                        sections.append({"t": "radar", "h2": "Next Season", "title": r[0], "text": r[1], "st": r[2] if r[2] in ("rep", "chk") else "", "src": r[3]})
            if up[1:]:
                # the first item is the episode the card above rolls on to once tonight's airing ends; the roll script hides it then
                sections.append({"t": "list", "id": "coming", "h2": "Coming Up", "roll": True,
                                 "rows": [dict(ep_row(x, False), key=x[0] + x[1], end=ep_window(x)[1]) for x in up[1:]]})
            # every aired episode of this season: the archive (history.json) plus anything that aired since this morning's build
            seen = {}
            # a row whose number isn't posted yet ("S7 · new episode, number not posted yet") is this season's too (DATA-07)
            for x in [r for r in arch["episodes"] if r[2] == s and season and re.match(rf"S{season}(?!\d)", r[3])] + past:
                history.fold(seen, x)
            if not seen and off_air and fr:   # TVmaze's titles and dates (credited in the footer), for a season this site never tracked
                for e in fr["episodes"]:
                    if str(e["season"]) == season and e.get("number") and e.get("aired") and e["aired"] < tstr:
                        history.fold(seen, [e["aired"], "", s, f"S{season} E{e['number']}" + (f" · {e['title']}" if e.get("title") else ""), "ok"])
            aired = sorted(seen.values(), key=lambda x: (x[0], x[1] or ""), reverse=True)
            this_season = season and aired and all(re.match(rf"S{season}(?!\d)", x[3]) for x in aired)
            if aired:
                nums = [int(m.group(1)) for x in aired for m in [re.match(rf"S{season} E(\d+)", x[3])] if m]
                head = (f"Season {season} Episodes" if off_air else f"Season {season} So Far") if this_season else "Recent Episodes"
                sec = dict({"t": "list", "id": "season", "h2": head}, **ep_list(aired))
                if this_season and nums and min(nums) > 1 and peacock_url(s):
                    first = min(nums) - 1
                    sec["gap"] = [f'Episode{"s 1–" if first > 1 else " "}{first if first > 1 else 1} {"are" if first > 1 else "is"}',
                                  "streaming on Peacock", peacock_url(s)]
                sections.append(sec)
            cast = cast_of(s, season)
            if cast:
                sections.append({"t": "cast", "side": True, "h2": f"Season {season} Cast", "text": cast[0] + ".", "src": cast[2]})
            if coming and fr:
                sections.append({"t": "past", "id": "past", "side": True, "h2": f"Past {s} Premieres",
                                 "items": [[f"Season {x['season']}", nice(x["premiere"], True)] for x in fr["seasons"][:-6:-1]]})
            extras = []
            for a in c.get("AFTERSHOWS", []):
                if a.get("show") == s and a.get("on"):
                    extras.append({"title": a["title"], "text": f'{a.get("when", "")} · {a.get("where", "")}', "note": a.get("note", "")})
            for r in c.get("REUNIONS", []):
                if r[0] == s:
                    extras.append({"title": r[1], "text": r[2]})
            if extras:
                sections.append({"t": "extras", "side": True, "h2": "After Show & Reunion", "items": extras})
            label = s if s != name else name  # fans search the short name (RHONY), so titles lead with it
            first_night = re.match(r"S(\d+) premiere", up[0][3]) if up else None   # the premiere is on the schedule and hasn't aired
            title = premiere_title(label, coming or first_night.group(1)) if coming or first_night else page_title(label, season if off_air and season else "")
            slot_txt = " and ".join(f"{days_full[d]} at {t12(t)} ET" for d, t in slots)
            # meta description: the answer first (Google shows ~155 characters), then what the page is
            # the usual night leads ("what night is ... on"), but only when the next episode keeps to it
            usual = bool(up and len(slots) == 1 and up[0][1] == slots[0][1] and D(up[0][0]).strftime("%a") == slots[0][0])
            if up:
                n0 = up[0]
                pk_ = "already streaming on Peacock." if streaming(n0) else f"on Peacock {nice(drop_of(n0))} at 6 AM ET."
                # No dates in the description: Google showed one for days after it passed (Southern Charm, "Dec 3", seen
                # Dec 14, 2026). The usual night stays true all season; the next date is on the page itself.
                if usual:
                    who = f"{name} ({label})" if label != name and ":" not in label else label
                    desc = f"{who} airs {slot_txt} on Bravo. When the next new episode airs and when it hits Peacock."
                else:
                    desc = f"When the next new {label} episode airs on Bravo and when it hits Peacock."
            elif drops:
                desc = f"When the latest {label} episode hits Peacock, and the next new one once Bravo schedules it."
            elif coming:
                desc = f"When {label} Season {coming} premieres on Bravo, what's known so far, and when episodes hit Peacock."
            elif off_air and season:
                desc = f"{label} Season {season} has wrapped. Every episode, where to stream it on Peacock, and the next season's premiere date once Bravo announces it."
            else:
                desc = f"No new {label} episodes are on the schedule right now."
            if coming or not (off_air and season):
                # the longest ending that still fits, so Google doesn't cut the sentence
                tails = ([f" {name} schedule, updated every morning."] if label != name and not usual else []) + [" Updated every morning.", ""]
                desc += next(t for t in tails if len(desc + t) <= 158 or not t)
            qa = []
            cap = lambda t: t[0].upper() + t[1:]
            # "new or a rerun?" is what people ask, and Bravo's own schedule doesn't say (search audit, D-59)
            RERUN = f"Any {label} on Bravo tonight is a rerun."
            if tonight:
                t0 = tonight[0]
                ph = ep_phrase(t0)
                aired_ = not is_up(t0)
                pk_t = "already streaming on Peacock." if streaming(t0) else f"it streams on Peacock {nice(drop_of(t0))} at 6 AM ET."
                qa.append((f"Is {label} new tonight or a rerun?",
                           f"Yes, it's new, not a rerun. {cap(ph)} {'aired' if aired_ else 'airs'} tonight{at_time(t0[1])} on Bravo, and {pk_t}"))
            elif up:
                n0 = up[0]
                why = next((k[2] for k in (c.get("SKIPS") or []) if k[0] == tstr and k[1] == s), "")
                qa.append((f"Is {label} new tonight or a rerun?",
                           f"Not tonight{' (' + why + ')' if why else ''}. {RERUN} Next up is {ep_phrase(n0)}, {nice(n0[0])}{at_time(n0[1])} on Bravo."))
            elif coming:
                if dated:
                    per = "" if dated["st"] == "ok" else ", per press reports. It isn't on Bravo's own schedule yet"
                    when_ = f"{nice(dated['date'], True)}{at_time(dated.get('time'))} on Bravo{per}."
                    qa.append((f"When does {label} Season {coming} premiere?", when_))
                    qa.append((f"Is {label} new tonight or a rerun?", f"No. {RERUN} Season {coming} hasn't started yet; it premieres {nice(dated['date'])}."))
                else:
                    exp = expected(radar)
                    ours = "" if exp or not (nxt and nxt.get("guess")) else f" Our guess is {nxt['guess']['when']}. {nxt['guess']['why']} That is a pattern, not a date from Bravo."
                    qa.append((f"When does {label} Season {coming} premiere?", "Bravo hasn't announced a date." + (f" Press reports expect {exp}." if exp else "") + ours
                               + " This page is checked every morning and changes when a date is out."))
                    end = f"Season {season} ended {nice(fr['seasons'][-1]['finale'], True)}, and " if fr else ""
                    qa.append((f"Is {label} new tonight or a rerun?", f"No. {RERUN} {end}Season {coming} has no premiere date yet."))
                    if fr:
                        nights_ = [D(e["aired"]).strftime("%a") for e in fr["episodes"] if str(e["season"]) == season and e.get("aired")]
                        top = max(sorted(set(nights_)), key=nights_.count)
                        qa.append((f"What night is {label} on?", f"Season {coming} has no night yet. " + ("" if nights_.count(top) == len(nights_) else "Most of ")
                                   + f"Season {season} aired on {days_full[top]}."))
            elif season:
                qa.append((f"Is {label} new tonight or a rerun?", f"No new episode. {RERUN} Nothing new is on the schedule right now."))
            if not coming and next_season.answer(nxt, label):
                qa.append(next_season.answer(nxt, label))
            if slot_txt:
                qa.append((f"What night and time is {label} on?", f"{slot_txt}, on Bravo. Holidays and specials sometimes shift it, so this page follows Bravo's own schedule."))
            pk_next = drops[0] if drops else None
            qa.append((f"When does {label} come out on Peacock?",
                       "New episodes stream on Peacock the next morning at 6:00 AM ET"
                       + (f": {days_full[slots[0][0]][:-1]}'s episode lands on {next_day(slots[0][0])}." if len(slots) == 1 else ".")
                       + (f" The next one, {ep_phrase(pk_next)}, lands {nice(drop_of(pk_next))} at 6 AM ET." if pk_next else "")))
            if cast:
                qa.append((f"Who's in the {label} Season {season} cast?", f"{cast[0]}, per Bravo's official cast announcement."))

        # No productionCompany: Bravo airs these shows, it does not make them, and every episode below already says it was
        # published on Bravo (audit SEO-09). One @id per series, so another page can say it describes the same one.
        ld = {"@context": "https://schema.org", "@type": "TVSeries", "@id": f"{SITE}/{sl}#series", "name": name, "url": f"{SITE}/{sl}"}
        if season:
            ld["numberOfSeasons"] = int(season)   # the season the page is about, as check N05 holds it to the "Season N Cast" heading
        if s != "WWHL" and cast_of(s, season):
            ld["actor"] = [{"@type": "Person", "name": n} for n in cast_of(s, season)[1]]
        # The episodes shown on this page, so search engines can match "next episode of ..." to a dated airing
        since8 = (today - dt.timedelta(days=8)).isoformat()
        ld_eps = []
        if s == "WWHL":
            w = c["WWHL"]
            for night, a in sorted((w.get("airings") or {}).items()):
                if night < since8:
                    continue
                g = w.get("guests", {}).get(night)
                item = {"@type": "TVEpisode", "episodeNumber": a[0],
                        "releasedEvent": {"@type": "PublicationEvent", "startDate": at_ny(a[1][:10], a[1][11:]), "publishedOn": {"@type": "BroadcastService", "name": "Bravo"}}}
                if g:
                    item["description"] = f"Guests: {g[0]}"
                ld_eps.append(item)
            for night, n in sorted(arch["wwhl"].items(), reverse=True):  # archived nights the schedule no longer lists
                if night >= since8 or not n.get("guests"):
                    continue
                item = {"@type": "TVEpisode", "description": f"Guests: {n['guests']}"}
                if n.get("ep"):
                    item["episodeNumber"] = n["ep"]
                if n.get("at"):
                    item["releasedEvent"] = {"@type": "PublicationEvent", "startDate": at_ny(n["at"][:10], n["at"][11:]), "publishedOn": {"@type": "BroadcastService", "name": "Bravo"}}
                ld_eps.append(item)
        else:
            ld_rows = {}
            for x in [r for r in arch["episodes"] if r[2] == s and season and re.match(rf"S{season} E", r[3])] + [x for x in c["EPISODES"] if x[2] == s and x[0] >= since8]:
                history.fold(ld_rows, x)
            ld_eps = ld_episodes(sorted(ld_rows.values(), key=lambda x: (x[0], x[1] or "")))
        if ld_eps:
            ld["episode"] = ld_eps
        blocks = [json.dumps(ld), json.dumps({"@context": "https://schema.org", "@type": "WebPage", "url": f"{SITE}/{sl}", "name": title, "dateModified": c["UPDATED"],
                                               "isPartOf": {"@type": "WebSite", "name": "Clubhouse Tonight", "url": SITE + "/"}})]
        if qa:
            blocks.append(json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}))
        code, c1, c2 = colours(s)
        MODELS.append({"kind": "wwhl" if s == "WWHL" else "show", "slug": sl, "show": s, "name": name, "code": code, "c1": c1, "c2": c2,
                       "title": title, "desc": desc, "og": f"{name} schedule · Clubhouse Tonight", "ld": blocks,
                       "ans": ans0, "slot": slot, "skip": skip_txt, "hol": hol, "brk": brk, "cards": cards, "sections": sections, "qa": qa,
                       "nav": [chip(x) for x in onair + [x for x in returning if x not in onair] if x != s], "updated": c["UPDATED"],
                       "guide": [GUIDES[sl], f"/extras/watch/{sl}/"] if sl in GUIDES and s != "WWHL" else None})
        pages.append(sl)
        page_names[sl] = name
        SHORT[sl] = s
    # compact feed for the home-screen widget
    ET_TZ = ZoneInfo("America/New_York")
    def start_iso(d, t):  # real start instant with its ET offset, so the widget can show "on now"
        if not re.fullmatch(r"\d{2}:\d{2}", t or ""): return None
        return dt.datetime.fromisoformat(f"{d}T{t}").replace(tzinfo=ET_TZ).isoformat()
    def ep_mins(x):
        if len(x) > 8 and x[8]: return int(x[8])
        return 90 if re.search(r"90 min", x[3], re.I) else 120 if re.search(r"two.hour|2 hours", x[3], re.I) else 60
    days = []
    for i in range(-1, 9):
        dd = (today + dt.timedelta(days=i)).isoformat()
        bravo = []
        for x in sorted([x for x in c["EPISODES"] if x[0] == dd], key=lambda x: x[1]):
            m = shows_meta.get(x[2]) or [x[2][:3], "#7b6be0", "#3f2f9c"]
            bravo.append({"show": x[2], "code": m[0], "color": m[1], "time": t12(x[1]), "title": x[3], "url": f"{SITE}/{slug(x[2])}",
                          "start": start_iso(dd, x[1]), "mins": ep_mins(x), "status": x[4]})
        ww = c["WWHL"]
        a = wwhl_airing(ww, dd)
        if a:
            g = ww.get("guests", {}).get(dd)
            late = a[1][:10] > dd
            bravo.append({"show": "WWHL", "code": "WWHL", "color": (shows_meta.get("WWHL") or ["", "#22d3f0"])[1], "time": (D(a[1][:10]).strftime("%a ") if late else "") + t12(a[1][11:]),
                          "title": g[0] if g else "Guests TBA", "url": f"{SITE}/wwhl",
                          "start": start_iso(a[1][:10], a[1][11:16]), "mins": int(a[3]) if len(a) > 3 and a[3] else 30,
                          "status": a[2] if not g or g[1] == "ok" else g[1]})
        peacock = []
        for x in sorted([x for x in c["EPISODES"] if not streaming(x) and drop_of(x) == dd], key=lambda x: x[1]):
            m = shows_meta.get(x[2]) or [x[2][:3], "#7b6be0", "#3f2f9c"]
            peacock.append({"show": x[2], "code": m[0], "color": m[1], "time": "6:00 AM", "title": x[3], "url": (x[7] if len(x) > 7 and x[7] else "") or peacock_url(x[2])})
        prev = (D(dd) - dt.timedelta(days=1)).isoformat()
        for a_ in c.get("AFTERSHOWS", []):
            if a_.get("on") and a_.get("pk") and any(x[2] == a_["show"] and x[0] == prev for x in c["EPISODES"]):
                m = shows_meta.get(a_["show"]) or [a_["show"][:3], "#7b6be0"]
                peacock.append({"show": a_["show"], "code": m[0], "color": m[1], "time": "6:00 AM", "title": a_["title"], "url": a_.get("pkurl", "")})  # only a verified Peacock page; url is Bravo's how-to-watch article
        if wwhl_airing(ww, prev):
            g = ww.get("guests", {}).get(prev)
            peacock.append({"show": "WWHL", "code": "WWHL", "color": (shows_meta.get("WWHL") or ["", "#22d3f0"])[1], "time": "6:00 AM", "title": g[0] if g else "Guests TBA", "url": ww.get("peacock", "")})
        days.append({"date": dd, "bravo": bravo, "peacock": peacock})
    json.dump({"version": 1, "docs": f"{SITE}/developers", "updated": c["UPDATED"], "site": SITE, "source": "Clubhouse Tonight", "attribution": f"If you use this schedule, please link to {SITE}",
               "timezone": "America/New_York", "note": "Times are Eastern. TV days roll over at 6:00 AM ET. New Bravo episodes usually land on Peacock at 6:00 AM ET the next morning.",
               "text": f"{SITE}/tonight.txt", "days": days}, open("schedule.json", "w"), separators=(",", ":"))
    import holiday, sys as _sys
    MODELS.append(holiday.build(c, _sys.modules[__name__], onair, chip, arch))
    from src.build import premieres
    PREMIERE.update(premieres.model(c, today, {n: s for s, n in SHORT.items()}, t12))
    import aifiles
    aifiles.write(c, days, pages, page_names, today, fn, nice, t12)
    import weekly
    weekly.write(c, arch, pages, page_names, SHORT, today, t12, history)
    import calfeed
    calfeed.write(c, SHORT)
    calfeed.write(c, SHORT, "calendar-pt.ics", west=True)
    json.dump(pages, open("showpages.json", "w"))
    print(f"show pages: {len(pages)} ({', '.join(pages)})")
    return pages


def sitemap_dates(slugs, before, after, previous, today):
    """Each page's <lastmod>: the day it last changed what it says. before/after are its fingerprints from the last build
    and this one (scripts/indexnow.py), previous the dates in the last sitemap. New, changed or undated: today."""
    return {s: previous[s] if before.get(s) and before.get(s) == after.get(s) and previous.get(s) else today for s in slugs}


if __name__ == "__main__":
    run()

