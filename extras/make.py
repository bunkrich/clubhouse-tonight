"""Builds the Clubhouse Extras pages and data files. The one entry point for Extras, on v2 as on main.

Run: python3 extras/make.py            build
     python3 extras/make.py --check    exit 1 if any built file is out of date with its source or data

Since v2's Phase 4B (docs/v2/PLAN.md) every Extras page is v2's: the hub, the Iconic page, the Christmas guide, the
RHOBH Season 1 episode guide, Trip Atlas, the Watch guide and one guide per franchise. src/build/extras.py works out
what they say and src/build/extras.js draws them from the templates in src/pages/extras/, on the shared bar, footer
and stylesheet. This file only asks for them. v1's own page code, its sources in extras/src/ and its stylesheet and
scripts in extras/ui/ are gone.

It also writes extras/data/trips.json (from data/extras/editorial/trips.json), extras/data/spots.json (from
editorial/spots.json) and extras/data/watch.json, the bundle
the Watch guide's planner loads. Edit the data, never the built pages.

python3 build.py runs this on every build, with its build ID. Run on its own (main's two Extras workflows do:
extras.yml with --check, extras-refresh.yml after the weekly data check) it stamps the pages with the build ID in
version.txt, so what it writes matches what the last full build published. The date comes from the site's one
clock (New York's date; EXTRAS_TODAY=YYYY-MM-DD overrides it for a test).
"""
import datetime, os, re, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts", "extras"))
import bundle  # noqa: E402
sys.path.insert(0, ROOT)
from src.build import extras as v2  # noqa: E402  (every Extras page)
from src.data import clock  # noqa: E402  (the site's one clock)


def today_is():
    """Today's date for every Extras page: New York's, from the site's one clock. EXTRAS_TODAY overrides it for a test."""
    return datetime.date.fromisoformat(os.environ.get("EXTRAS_TODAY") or clock.today())


def published_build():
    """This build's ID: build.py hands it over (CT_BUILD); a run on its own uses the last full build's (version.txt)."""
    if os.environ.get("CT_BUILD"):
        return os.environ["CT_BUILD"]
    try:
        v = open(os.path.join(ROOT, "version.txt"), encoding="utf-8").read().strip()
    except OSError:
        v = ""
    if not re.match(r"^[0-9a-f]{12}$", v):
        raise SystemExit("extras/make.py: version.txt holds no build ID, so the Extras pages cannot be stamped. Run python3 build.py first.")
    return v


def build(today=None, build_id=None):
    """Return {path relative to the repo root: content} for every generated Extras file."""
    today = today or today_is()
    data = bundle.load_all()
    out = {"extras/data/trips.json": json.dumps(bundle.trips_legacy(data), ensure_ascii=False, separators=(",", ":")),
           "extras/data/trip-notes.json": json.dumps(bundle.trip_notes(data), ensure_ascii=False, separators=(",", ":")),
           # the Watch guide's planner loads this; written exactly as main writes it, so the two files are the same bytes
           "extras/data/watch.json": json.dumps(bundle.watch(data), ensure_ascii=False, separators=(",", ":")),
           # Bravo Spots' map and cards load this (from data/extras/editorial/spots.json, with each spot's place worked out)
           "extras/data/spots.json": json.dumps(v2.spots_data(), ensure_ascii=False, separators=(",", ":")),
           # the WWHL guest archive's search loads this (Dec 30, 2026): every guest and every night
           v2.WWHL_DATA: json.dumps(v2.wwhl_data(), ensure_ascii=False, separators=(",", ":")),
           # the Housewives Dictionary's search and quiz load this (Jan 1, 2027): every word and what it means
           v2.DICT_DATA: json.dumps(v2.dict_data(), ensure_ascii=False, separators=(",", ":"))}
    # the rewatch guides' scripts load these (Dallas Dec 28, 2026; every franchise from Dec 30): a hub's viewers, places,
    # friendship web and hooks, and each season's links, WWHL nights, facts and trivia
    for k in v2.rewatch_keys():
        out.update({rel: json.dumps(x, ensure_ascii=False, separators=(",", ":")) for rel, x in v2.rewatch_data(k).items()})
    out[v2.ORDER_DATA] = json.dumps(v2.rewatch_order_data(), ensure_ascii=False, separators=(",", ":"))   # every city, by air date
    back = sorted(os.path.join("extras", d, f) for d in ("src", "ui") if os.path.isdir(os.path.join(HERE, d)) for f in os.listdir(os.path.join(HERE, d)))
    if back:   # a merge from main brought one of its Extras sources back
        raise SystemExit(f"extras/make.py: {', '.join(back)} is back. v2 builds every Extras page from src/pages/extras/ and src/ui/ "
                         "(Phase 4B); if main changed one of its Extras sources, port the change there and delete the file.")
    try:
        out.update(v2.pages(build_id or published_build(), today, data))
    except RuntimeError as ex:
        raise SystemExit(f"extras/make.py: {ex}")
    return out, data, today


def main():
    root = ROOT
    files, data, today = build()
    stale = bundle.stale_peacock(data, today)
    if stale:
        print(f"note: {len(stale)} Peacock episode link(s) not rechecked in {bundle.PEACOCK_FRESH_DAYS} days, so their buttons are hidden: {', '.join(stale)}")
    if "--check" in sys.argv:
        bad = [rel for rel, text in files.items()
               if not os.path.exists(os.path.join(root, rel)) or open(os.path.join(root, rel), encoding="utf-8").read() != text]
        for rel in bad:
            print(f"out of date: {rel} (run python3 extras/make.py)")
        if not bad:
            print(f"extras pages up to date ({len(files)} files)")
        return 1 if bad else 0
    for rel, text in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.exists(p) and open(p, encoding="utf-8").read() == text:
            continue
        open(p, "w", encoding="utf-8").write(text)
        print("wrote", rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
