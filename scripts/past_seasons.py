"""Writes data/past-seasons.json: the seasons and the last season's episodes of the shows in RETURNING (data.js) that are not
Real Housewives. Their pages (/married-to-medicine and the like) take "Past Premieres" and "Season N Episodes" from it, as the
Housewives' pages take theirs from data/extras/. Titles and dates are TVmaze's (CC BY-SA 4.0, credited in the footer).

Run it by hand when a show joins SHOWS_ON below, or when one of them has finished a season:  python3 scripts/past_seasons.py
Nothing else on the site needs it to run, and no routine does."""
import datetime as dt
import json
import time
import urllib.request

SHOWS_ON = {"Below Deck Down Under": 57042, "Married to Medicine": 2883, "Top Chef": 295, "The Valley: Persian Style": 88427}   # by its name in data.js: its TVmaze id
OUT = "data/past-seasons.json"
KEEP = 6   # seasons: the page lists five, and our guess needs four


def get(path):
    time.sleep(.6)
    req = urllib.request.Request("https://api.tvmaze.com" + path, headers={"User-Agent": "schedule-site"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def main():
    today, shows = dt.date.today().isoformat(), {}
    for name, n in SHOWS_ON.items():
        eps = [e for e in get(f"/shows/{n}/episodes") if e.get("airdate") and e.get("number")]
        over = [s for s in sorted({e["season"] for e in eps}) if max(e["airdate"] for e in eps if e["season"] == s) < today]
        seasons = []
        for s in over[-KEEP:]:
            days = sorted(e["airdate"] for e in eps if e["season"] == s)
            seasons.append({"season": s, "premiere": days[0], "finale": days[-1]})
        shows[name] = {"tvmaze": n, "seasons": seasons,
                       "episodes": [{"season": e["season"], "number": e["number"], "title": e["name"], "aired": e["airdate"]} for e in eps if e["season"] == over[-1]]}
    about = "Written by scripts/past_seasons.py from TVmaze (CC BY-SA 4.0): past seasons of the returning shows that are not Real Housewives. Never edit by hand."
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"about": about, "shows": shows}, f, indent=1, ensure_ascii=False)
        f.write("\n")


if __name__ == "__main__":
    main()
