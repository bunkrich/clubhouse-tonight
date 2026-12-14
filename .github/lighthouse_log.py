#!/usr/bin/env python3
"""Speed history: add one row per page to logs/lighthouse-log.csv from the reports Lighthouse CI just wrote.

Reads .lighthouseci-reports/manifest.json (lighthouserc.json's "filesystem" upload) and keeps the median run of each page, the same
one the budget check uses. Run by .github/workflows/lighthouse-log.yml once a week. The columns are explained in logs/README.md.
  python3 .github/lighthouse_log.py --commit abc1234 [--reports .lighthouseci-reports] [--log logs/lighthouse-log.csv]
"""
import argparse, csv, datetime as dt, json, os, sys
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

HEADER = ["date", "commit", "page", "performance", "accessibility", "best_practices", "seo", "lcp_ms", "cls", "tbt_ms", "total_kb",
          "html_kb", "requests", "lighthouse"]


def page_row(entry, report):
    audits = report["audits"]
    value = lambda k: audits[k].get("numericValue") or 0
    size = {i["resourceType"]: i for i in audits["resource-summary"]["details"]["items"]}
    score = lambda k: round(100 * entry["summary"][k]) if entry["summary"].get(k) is not None else ""
    path = urlparse(entry["url"]).path
    return {"page": "/" if path == "/index.html" else path.replace("/index.html", "/").replace(".html", ""),
            "performance": score("performance"), "accessibility": score("accessibility"), "best_practices": score("best-practices"),
            "seo": score("seo"), "lcp_ms": round(value("largest-contentful-paint")), "cls": round(value("cumulative-layout-shift"), 3),
            "tbt_ms": round(value("total-blocking-time")), "total_kb": round(size["total"]["transferSize"] / 1000, 1),
            "html_kb": round(size["document"]["transferSize"] / 1000, 1), "requests": size["total"]["requestCount"],
            "lighthouse": report.get("lighthouseVersion", "")}


def rows(reports, date, commit):
    with open(os.path.join(reports, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    out = []
    for entry in manifest:
        if entry.get("isRepresentativeRun"):
            with open(os.path.join(reports, os.path.basename(entry["jsonPath"])), encoding="utf-8") as f:
                out.append({"date": date, "commit": commit, **page_row(entry, json.load(f))})
    return out


def append(path, new):
    """Adds the rows that aren't in the log yet (the same commit and page is never logged twice)."""
    have, fresh = set(), not os.path.exists(path)
    if not fresh:
        with open(path, encoding="utf-8", newline="") as f:
            have = {(r["commit"], r["page"]) for r in csv.DictReader(f)}
    new = [r for r in new if (r["commit"], r["page"]) not in have]
    if new:
        with open(path, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=HEADER, lineterminator="\n")
            if fresh:
                w.writeheader()
            w.writerows(new)
    return new


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--reports", default=".lighthouseci-reports")
    ap.add_argument("--log", default="logs/lighthouse-log.csv")
    ap.add_argument("--commit", required=True)
    ap.add_argument("--date", default=dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat())
    a = ap.parse_args(argv)
    for r in append(a.log, rows(a.reports, a.date, a.commit)):
        print(f"{r['page']}: performance {r['performance']}, {r['total_kb']} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
