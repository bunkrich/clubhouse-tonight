"""Writes /calendar.ics, a subscribable calendar of every new Bravo episode and WWHL night in data.js, and /calendar-pt.ics,
the same nights on Bravo's Pacific feed, which airs them 3 hours later at the same clock time.
Run by showpages.run() on every build, so the feed is exactly as fresh (and as checked) as the homepage.

Rules (same as the site):
- Times are Bravo's, in America/New_York. An episode with no confirmed time becomes an all-day "time TBA" event.
- End times come only from the runtime field (Bravo's grid); otherwise 60 min for episodes, 30 for WWHL.
- Overnight WWHL sits at its real airtime (e.g. 3:30 AM Wed) and is titled with its viewing night ("Tue night").
- Anything not confirmed by Bravo (status li / rep / chk) says so in the event notes.
- The Pacific calendar: the same clock times in America/Los_Angeles, Peacock at 3:00 AM PT, and "-pt" on every UID, since
  each event is a different moment from its Eastern one.
- Peacock drop times go in the notes, not as separate events. Peacock episode links appear only once stored in data.js.
- UIDs are the show and its air date (WWHL: its viewing night), so an event keeps its ID when an episode number, a time or
  a guest is filled in, and WWHL's episode numbers can restart each season (D-50). A second new episode of one show on one
  date gets "-2".
"""
import datetime as dt, re

SITE = "https://clubhousetonight.com"
CAL_NAME = "Clubhouse Tonight · Bravo"
NOTE = {"li": "Time from TV listings; Bravo hasn't confirmed it yet.",
        "rep": "From press reports; Bravo hasn't confirmed it yet.",
        "chk": "Sources disagree on this one; check back before it airs."}
GUEST_NOTE = {"li": "Guests from TV listings; Bravo hasn't confirmed them yet.",
              "rep": "Guests from press reports; Bravo hasn't confirmed them yet.",
              "chk": "Sources disagree on the guests; check back before it airs."}

PT = "America/Los_Angeles"
VTZ = """BEGIN:VTIMEZONE
TZID:America/New_York
X-LIC-LOCATION:America/New_York
BEGIN:DAYLIGHT
TZOFFSETFROM:-0500
TZOFFSETTO:-0400
TZNAME:EDT
DTSTART:19700308T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=2SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:-0400
TZOFFSETTO:-0500
TZNAME:EST
DTSTART:19701101T020000
RRULE:FREQ=YEARLY;BYMONTH=11;BYDAY=1SU
END:STANDARD
END:VTIMEZONE"""
VTZ_PT = VTZ.replace("America/New_York", PT).replace("-0500", "-0800").replace("-0400", "-0700").replace("EDT", "PDT").replace("EST", "PST")


def esc(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def fold(line):
    """RFC 5545: lines over 75 octets continue on the next line after a single space (never splitting a UTF-8 character)."""
    out, cur, n = [], "", 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        if n + b > (75 if not out else 74):
            out.append(cur); cur, n = "", 0
        cur += ch; n += b
    out.append(cur)
    return "\r\n ".join(out)


def slug(s):
    return re.sub(r"(^-|-$)", "", re.sub(r"[^a-z0-9]+", "-", s.lower()))


def local(date, hhmm):
    return date.replace("-", "") + "T" + hhmm.replace(":", "") + "00"


def plus(date, hhmm, minutes):
    t = dt.datetime.combine(dt.date.fromisoformat(date), dt.time(*map(int, hhmm.split(":")))) + dt.timedelta(minutes=minutes)
    return t.strftime("%Y%m%dT%H%M%S")


def day_name(d):
    return dt.date.fromisoformat(d).strftime("%a")


def nice(d):
    x = dt.date.fromisoformat(d)
    return x.strftime("%a, %b ") + str(x.day)


def write(c, short, out="calendar.ics", west=False):
    """short: page slug -> data.js show name (showpages.SHORT). west: Bravo's Pacific feed."""
    tz, tag, six, zone = (PT, "-pt", "3:00 AM PT", "PT") if west else ("America/New_York", "", "6:00 AM ET", "ET")
    full = c.get("FULL", {})
    shows = c.get("SHOWS", {})
    stamp = c["UPDATED"].replace("-", "") + "T110000Z"  # deterministic: same data, same file
    page_of = {v: k for k, v in short.items()}
    ev = []
    seen = {}  # (show, date) -> how many of its new episodes are written so far

    def page_url(show):
        p = page_of.get(show)
        return f"{SITE}/{p}" if p else SITE + "/"

    def event(uid, summary, desc, url, start=None, end=None, allday=None):
        lines = ["BEGIN:VEVENT", f"UID:{uid.replace('@', tag + '@')}", f"DTSTAMP:{stamp}"]
        if allday:
            nxt = (dt.date.fromisoformat(allday) + dt.timedelta(days=1)).strftime("%Y%m%d")
            lines += [f"DTSTART;VALUE=DATE:{allday.replace('-', '')}", f"DTEND;VALUE=DATE:{nxt}", "TRANSP:TRANSPARENT"]
        else:
            lines += [f"DTSTART;TZID={tz}:{start}", f"DTEND;TZID={tz}:{end}"]
        lines += [f"SUMMARY:{esc(summary)}", f"DESCRIPTION:{esc(desc)}", f"URL:{url}", "END:VEVENT"]
        ev.append("\r\n".join(fold(x) for x in lines))

    for x in c["EPISODES"]:
        date, time, show, what = x[0], x[1], x[2], x[3]
        st = x[4] if len(x) > 4 else "ok"
        syn = x[5] if len(x) > 5 and x[5] else ""
        pk = x[6] if len(x) > 6 else None
        pkurl = x[7] if len(x) > 7 and x[7] else ""
        mins = int(x[8]) if len(x) > 8 and x[8] else 60
        key = date.replace("-", "")
        seen[show, date] = nth = seen.get((show, date), 0) + 1
        if nth > 1:
            key += f"-{nth}"
        uid = f"{slug(show)}-{key}@clubhousetonight.com"
        name = full.get(show, show)
        if pk == "streaming":
            pkline = "Already streaming on Peacock."
        else:
            drop = pk or (dt.date.fromisoformat(date) + dt.timedelta(days=1)).isoformat()
            pkline = f"On Peacock {nice(drop)} at {six}."
        link = pkurl or (shows[show][4] if len(shows.get(show, [])) > 4 else "")
        desc = [name + " · " + what, ""]
        if syn:
            desc += [syn, ""]
        desc.append(pkline + ((f"\nWatch: {pkurl}" if pkurl else f"\nPeacock: {link}") if link else ""))
        if st in NOTE:
            desc.append(NOTE[st])
        desc += ["", f"Full schedule: {page_url(show)}", "Clubhouse Tonight · fan-made, not affiliated with Bravo or Peacock."]
        parts = [y.strip() for y in what.split(" · ")]
        # calendar title = show · episode · episode name; the site's little notes ("an hour early", "8:00 PM again") stay in the details
        keep = parts[:1] + [y for y in parts[1:2] if y and not y[0].islower() and not re.match(r"\d{1,2}:\d{2}", y)]
        summary = f"{show} · " + " · ".join(keep)
        if time:
            event(uid, summary, "\n".join(desc), page_url(show), local(date, time), plus(date, time, mins))
        else:
            event(uid, summary + " (time TBA)", "\n".join(desc), page_url(show), allday=date)

    w = c.get("WWHL", {})
    guests = w.get("guests", {})
    for night, a in sorted((w.get("airings") or {}).items()):
        num, at = a[0], a[1]
        mins = int(a[3]) if len(a) > 3 and a[3] else 30
        ad, t = at[:10], at[11:]
        g = guests.get(night)
        late = ad > night
        summary = f"WWHL #{num} · " + (g[0] if g else "Guests TBA") + (f" · {day_name(night)} night" if late else "")
        drop = (dt.date.fromisoformat(night) + dt.timedelta(days=1)).isoformat()
        desc = [f"Watch What Happens Live with Andy Cohen · Episode {num}"]
        desc.append(f"Guests: {g[0]}" if g else "Guests not announced yet. This calendar updates every morning.")
        if g and g[1] in GUEST_NOTE:
            desc.append(GUEST_NOTE[g[1]])
        if late:
            desc.append(f"Airs after midnight: this is the {day_name(night)} night episode, on Bravo {day_name(ad)} at {int(t[:2]) % 12 or 12}:{t[3:]} AM {zone}.")
        if a[2] in NOTE:
            desc.append(NOTE[a[2]])
        desc += ["", f"On Peacock {nice(drop)} at {six}." + (f"\nWatch: {w['peacock']}" if w.get("peacock") else ""),
                 "", f"Full schedule: {SITE}/wwhl", "Clubhouse Tonight · fan-made, not affiliated with Bravo or Peacock."]
        event(f"wwhl-{night.replace('-', '')}@clubhousetonight.com", summary, "\n".join(desc), f"{SITE}/wwhl", local(ad, t), plus(ad, t, mins))

    head = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Clubhouse Tonight//Bravo schedule//EN", "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH", f"X-WR-CALNAME:{esc(CAL_NAME + (" (Pacific)" if west else ""))}",
            "X-WR-CALDESC:" + esc("Every new Bravo episode and Watch What Happens Live night, with Peacock drop times. Fan-made at clubhousetonight.com; updates every morning."),
            f"X-WR-TIMEZONE:{tz}", "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H",
            f"URL:{SITE}/", f"SOURCE;VALUE=URI:{SITE}/calendar{tag}.ics"]
    body = "\r\n".join(fold(x) for x in head) + "\r\n" + (VTZ_PT if west else VTZ).replace("\n", "\r\n") + "\r\n" + "\r\n".join(ev) + "\r\nEND:VCALENDAR\r\n"
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(body)
    return len(ev)
