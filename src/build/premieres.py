"""What /premieres says: every Bravo premiere date the schedule knows, in one list (D-59, Dec 30, 2026).

It adds no fact of its own. Dated premieres are PREMIERES in data.js, seasons with no date are its RADAR rows that name a
season ("RHOBH S16"), and the ones that already started are HISTORY, plus any PREMIERES row whose day has passed. So a
morning run that keeps data.js right keeps this page right. Our guesses stay on the show pages (D-56): this is the list
of what has been announced or reported. src/build/pages.js draws it from src/pages/premieres.html."""
import datetime as dt
import re

SEASON = re.compile(r"^(.*\S) S(\d+)$")
D = dt.date.fromisoformat


def split(title):
    """("RHOBH", "Season 16") from "RHOBH S16"; None when it names no season (a radar line about holiday weeks)."""
    m = SEASON.match(title)
    return (m.group(1), f"Season {m.group(2)}") if m else None


def day(s, today):
    d = D(s)
    return f"{d:%a, %b} {d.day}" + (f", {d.year}" if d.year != today.year or d < today else "")


def model(c, today, slugs, t12):
    """slugs: {show's name in data.js: its page}. t12: "20:00" as "8:00 PM"."""
    full, tstr = c.get("FULL", {}), today.isoformat()
    by_full = {v: k for k, v in full.items()}

    def show(name):
        key = by_full.get(name, name)
        return {"name": full.get(key, name), "short": key if full.get(key, key) != key else "", "slug": slugs.get(key, "")}

    dated, recent, seen = [], [], set()
    for p in sorted(c["PREMIERES"], key=lambda p: p["date"]):
        what = split(p["title"])
        row = {**show(p.get("show") or (what or [p["title"]])[0]), "season": what[1] if what else "", "iso": p["date"], "date": day(p["date"], today)}
        seen.add((row["name"], row["season"]))
        if p["date"] >= tstr:
            dated.append({**row, "when": f"{t12(p['time'])} ET" if p.get("time") else "", "st": p["st"]})
        else:
            recent.append(row)
    waiting = []
    for r in c.get("RADAR", []):
        what = split(r[0])
        if what and (show(what[0])["name"], what[1]) not in seen:
            waiting.append({**show(what[0]), "season": what[1], "text": r[1], "st": r[2], "src": r[3]})
    for h in c.get("HISTORY", []):
        m = re.match(r"S(\d+)\b", h[2])
        row = {**show(h[1]), "season": f"Season {m.group(1)}" if m else "", "iso": h[0], "date": day(h[0], today)}
        if h[0] < tstr and (row["name"], row["season"]) not in seen:
            recent.append(row)
    recent.sort(key=lambda r: r["iso"], reverse=True)
    return {"updated": c["UPDATED"], "dated": dated, "waiting": waiting, "recent": recent, "year": max([int(r["iso"][:4]) for r in dated] + [today.year])}
