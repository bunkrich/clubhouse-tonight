"""Copy-paste Markdown for Reddit weekly episode threads.
Run by showpages.run() on every build, so the files are always current:
  /weekly.md          every new Bravo episode, WWHL night and Peacock drop this week (Sun–Sat)
  /weekly-<slug>.md   the same for one show (e.g. /weekly-below-deck.md for r/belowdeck)
The week runs Sunday to Saturday in TV days (6 AM ET rollover), so the 6:13 AM Sunday build starts the new week.
Episodes come from data.js plus history.json (so days earlier in the week never drop off).
Unconfirmed rows (TV listing / press report / sources disagree) are marked with † and explained in the footnote.
Peacock links are only the ones stored in the data (found on Peacock), never built here."""
import datetime as dt, re

SITE = "https://clubhousetonight.com"


def week_of(today):
    """Sunday..Saturday of the TV week containing today."""
    start = today - dt.timedelta(days=(today.weekday() + 1) % 7)
    return start, start + dt.timedelta(days=6)


def esc(s):
    """Keep table cells intact and stop Reddit treating titles as formatting."""
    return re.sub(r"([\\|*_~^`\[\]])", r"\\\1", str(s or "")).strip()


def short(d):
    d = dt.date.fromisoformat(d)
    return f"{d.strftime('%a')} {d.month}/{d.day}"


def write(c, arch, pages, page_names, short_names, today, t12, history):
    start, end = week_of(today)
    s0, s1 = start.isoformat(), end.isoformat()
    upd = dt.date.fromisoformat(c["UPDATED"])

    # episodes this week: archive first, then data.js (newer data wins, blanks never wipe)
    rows = {}
    for x in arch.get("episodes", []) + c.get("EPISODES", []):
        if s0 <= x[0] <= s1:
            history.fold(rows, x)
    eps = sorted(rows.values(), key=lambda x: (x[0], x[1] or "99:99", x[2]))

    # WWHL nights this week (archive + data.js airings and guests)
    ww = c.get("WWHL", {})
    nights = {}
    for night, n in arch.get("wwhl", {}).items():
        if s0 <= night <= s1 and n.get("at"):
            nights[night] = {"at": n["at"], "st": n.get("st", "ok"), "guests": n.get("guests", "")}
    for night, a in (ww.get("airings") or {}).items():
        if s0 <= night <= s1:
            nights.setdefault(night, {}).update({"at": a[1], "st": a[2]})
    for night, g in (ww.get("guests") or {}).items():
        if night in nights and g and g[0]:
            nights[night]["guests"] = g[0]
            if g[1] != "ok":
                nights[night]["gst"] = g[1]

    def peacock(x):
        if len(x) > 6 and x[6] == "streaming":
            return "Already streaming"
        d = x[6] if len(x) > 6 and x[6] else (dt.date.fromisoformat(x[0]) + dt.timedelta(days=1)).isoformat()
        when = f"{short(d)}, 6 AM"
        url = x[7] if len(x) > 7 and x[7] else ""
        return f"[{when}]({url})" if url else when

    dag = lambda st: "" if st == "ok" else " †"

    def ep_line(x):
        parts = [p.strip() for p in x[3].split(" · ")]
        title = " · ".join(parts[:2])
        return [short(x[0]), t12(x[1]) if x[1] else "TBA", esc(x[2]), esc(title) + dag(x[4]), peacock(x)]

    def ww_line(night, n):
        at = n["at"]
        time = (short(at[:10]) + " " if at[:10] > night else "") + t12(at[11:16])
        g = n.get("guests") or "Guests TBA"
        nxt = (dt.date.fromisoformat(night) + dt.timedelta(days=1)).isoformat()
        return [short(night), time, "WWHL", esc(g) + dag(n.get("gst", n.get("st", "ok"))), f"{short(nxt)}, 6 AM"]

    def table(lines):
        out = ["| Day | Time (ET) | Show | Episode | On Peacock |", "|:--|:--|:--|:--|:--|"]
        return out + ["| " + " | ".join(l) + " |" for l in lines]

    def doc(title, lines, link, has_dag):
        span = f"{short(s0)} – {short(s1)}"
        out = [f"**{title} · {span}**", ""]
        if lines:
            out += table(lines)
        else:
            out.append("No new episodes listed this week.")
        out.append("")
        notes = ["All times Eastern. New episodes usually hit Peacock at 6 AM ET the morning after."]
        if has_dag:
            notes.append("† From TV listings or press; not yet confirmed by Bravo.")
        out += notes
        out += ["", f"^(Schedule via) [^(Clubhouse Tonight)]({link}) ^(· free, fan-made, updated daily · {upd.strftime('%b')} {upd.day})", ""]
        return "\n".join(out)

    def lines_for(show=None):
        L = []
        for x in eps:
            if show is None or x[2] == show:
                L.append((x[0], x[1] or "99:99", ep_line(x), x[4] != "ok"))
        if show in (None, "WWHL"):
            for night, n in nights.items():
                if n.get("at"):
                    sk = n["at"][11:16] if n["at"][:10] == night else "24:00"
                    L.append((night, sk, ww_line(night, n), n.get("gst", n.get("st", "ok")) != "ok"))
        L.sort(key=lambda t: (t[0], t[1]))
        return [t[2] for t in L], any(t[3] for t in L)

    lines, d = lines_for()
    open("weekly.md", "w").write(doc("New on Bravo this week", lines, SITE, d))
    files = ["weekly.md"]
    for p in pages:
        show = short_names.get(p)
        if not show:
            continue
        lines, d = lines_for(show)
        open(f"weekly-{p}.md", "w").write(doc(f"{page_names.get(p, show)} this week", lines, f"{SITE}/{p}", d))
        files.append(f"weekly-{p}.md")
    print("weekly markdown:", ", ".join(files))
    return files
