#!/usr/bin/env python3
"""Makes the three edited fixture days from the real one (PLAN 6.5). Run it again to see exactly what was edited:

    python3 tests/fixtures/derive_days.py

day-dec08 is the live site's data on Dec 8, 2026, untouched. The live site has never had a skipped night, a
"sources disagree" tag, an early Peacock drop or a "streaming" row since the checks existed, so those are added here
by hand. They are test data: they are never published, and every added row says TEST FIXTURE or is listed in the
fixture's parity.json. Every edit must match exactly one place in the real file, or this script stops.
"""
import json
import os

FX = os.path.dirname(os.path.abspath(__file__))
base = os.path.join(FX, "day-dec08")
DECISIONS = {
    "EP|2026-12-08|RHONY|missing_episode": "TEST FIXTURE, not real: this fixture moves tonight's RHONY a week to make a quiet night with a SKIPS row.",
    "WWHL|2026-12-08|wwhl_missing": "TEST FIXTURE, not real: this fixture removes tonight's WWHL to make a quiet night.",
}

def once(s, old, new):
    assert s.count(old) == 1, (s.count(old), old[:70])
    return s.replace(old, new)

# ---- day-dec08-late: as if tomorrow's and the day after's rows had been re-checked just after midnight
ch = json.load(open(os.path.join(base, "checked.json")))
for k in ["EP|2026-12-09|RHOSLC", "EP|2026-12-09|Small Town Trouble: Texas", "EP|2026-12-10|Southern Charm", "WWHL|2026-12-09", "WWHL|2026-12-10"]:
    assert ch["facts"][k][1] == "2026-12-08", k
    ch["facts"][k][1] = "2026-12-09"
open(os.path.join(FX, "day-dec08-late", "checked.json"), "w").write(json.dumps(ch, indent=1, ensure_ascii=False) + "\n")

# ---- day-dec08-cases
d = open(os.path.join(base, "data.js"), encoding="utf-8").read()
T = "TEST FIXTURE, not real: "
# (a) a quiet night and a SKIPS row: tonight's RHONY moves a week, and tonight's WWHL goes
d = once(d, 'const SKIPS = [];', 'const SKIPS = [["2026-12-08","RHONY","%sheld a week"]];' % T)
d = once(d, '  ["2026-12-15","20:00","RHONY","S16 E14","ok","",null,"",90],\n', '')
d = once(d, '["2026-12-08","20:00","RHONY","S16 E13', '["2026-12-15","20:00","RHONY","S16 E13')
d = once(d, '"2026-12-08":[199,"2026-12-09 03:30","ok"],', '')
d = once(d, '"2026-12-08":["Jessel Taank & Devyn Simone","li"],', '')
# (b) sources disagree
d = once(d, '["2026-12-09","21:00","Small Town Trouble: Texas","S1 E4 \\u00b7 The Forbidden Apple","ok"', '["2026-12-09","21:00","Small Town Trouble: Texas","S1 E4 \\u00b7 The Forbidden Apple","chk"')
# (c) an early Peacock drop (the same day as the Bravo airing)
d = once(d, 'and Salley clears the air with Venita and Molly on a girls\' night."],', 'and Salley clears the air with Venita and Molly on a girls\' night.","2026-12-10"],')
# (d) already streaming on Peacock before the Bravo airing
d = once(d, 'and Angie\'s roast torches one friendship."],', 'and Angie\'s roast torches one friendship.","streaming"],')
# (e) an upcoming WWHL off week
d = once(d, '"Off for Thanksgiving week \\u00b7 Peacock goes from E191 (Nov 19) to E192 (Nov 29)","ok"]],', '"Off for Thanksgiving week \\u00b7 Peacock goes from E191 (Nov 19) to E192 (Nov 29)","ok"],["2026-12-22","2026-12-28","%sholiday break","li"]],' % T)
# (f) an air time that is still TBA
d = once(d, '["2026-12-13","20:00","RHOP","S11 E10', '["2026-12-13","","RHOP","S11 E10')
open(os.path.join(FX, "day-dec08-cases", "data.js"), "w", encoding="utf-8").write(d)
ch = json.load(open(os.path.join(base, "checked.json")))
ch["decisions"].update(DECISIONS)
open(os.path.join(FX, "day-dec08-cases", "checked.json"), "w").write(json.dumps(ch, indent=1, ensure_ascii=False) + "\n")

# ---- day-dec08-between: three shows whose seasons have ended, so their pages are in the "between seasons" state
# (showpages.py keeps a show's page for good once it exists). The live site has had no such page since the checks existed.
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(FX)))
import history  # noqa: E402  (its dump() writes the archive the way the build does)
h = json.load(open(os.path.join(base, "history.json"), encoding="utf-8"))
h["episodes"] += [
    # a season that has wrapped, with a next season in RADAR ("RHORI S2") and one episode with a Peacock link
    ["2026-05-31", "21:00", "RHORI", "S1 E8 \u00b7 TEST FIXTURE Part One", "ok", T + "an earlier episode of a season that has ended.", None,
     "https://www.peacocktv.com/watch-online/tv/the-real-housewives-of-rhode-island/test-fixture"],
    ["2026-06-07", "21:00", "RHORI", "S1 E9 \u00b7 TEST FIXTURE Finale", "ok", T + "the last episode of a season that has ended.", None, ""],
    # a season that has wrapped, with nothing known about another
    ["2026-11-16", "21:00", "Still Flipping Out", "S1 E8 \u00b7 TEST FIXTURE Finale", "ok", "", None, ""],
    # an archive row with no season code at all
    ["2026-08-26", "21:00", "Next Gen NYC", "TEST FIXTURE Reunion", "ok", "", None, ""],
]
h["episodes"].sort(key=lambda r: (r[0], r[1] or "", r[2]))
open(os.path.join(FX, "day-dec08-between", "history.json"), "w", encoding="utf-8").write(history.dump(h))
print("derived")
