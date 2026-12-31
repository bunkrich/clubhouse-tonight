"""IndexNow, build half: work out which public pages really changed since the last live deploy.

    python3 tools/indexnow.py dist example.com                  # every word on the page counts
    python3 tools/indexnow.py dist example.com --ignore-numbers # vote counts, ranks and scores don't

SHARED FILE. The same copy lives in Clubhouse Tonight, North Pole Picks, Iowa Game Today and Score Game Night (New Site
Playbook). Nothing in it is about one site, so fix a bug in one copy and paste it to the others.

IndexNow is a free way to tell Bing (and Yandex, Naver, Seznam, Yep) that a page changed. Google doesn't use it. It asks
sites to send only pages that were added, changed or removed, so this is how the list is kept honest:

1. Every address in the built sitemap.xml gets a fingerprint of what a reader and a search engine see: title,
   description and the words in <main>. Scripts, styles, menus and "Updated Dec 14, 2026" dates don't count, and neither
   does a block marked data-indexnow="skip" (a row of suggestions that reshuffles daily; no same-type tag inside it).
2. The live site's own /indexnow.json holds the fingerprints of the last deploy. The difference is the list.
3. The new fingerprints and the list are written to <folder>/indexnow.json. netlify/functions/deploy-succeeded.mjs reads
   it once the deploy is live and sends the list.

No database and no extra service: the live site is the memory. The same build twice sends nothing. A build that never
goes live sends nothing, and its changes are still there for the next one to find.

It only compares on Netlify's production builds (CONTEXT=production), so previews and laptops never send a page. The very
first run writes the fingerprints and sends nothing: an old page isn't news. Pages that aren't in the sitemap, say
noindex, or name another page as canonical are left out. Any problem is printed and the build carries on: this script
always exits 0. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

NAME = "indexnow.json"
MAX_URLS = 10_000          # IndexNow's limit for one request
MAX_BYTES = 5_000_000
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
# "Updated Dec 14, 2026", "Checked December 14", "Last checked: Dec 14, 2026 at 6:13 AM ET": a new stamp isn't a new page
STAMP = re.compile(rf"\b(?:last\s+)?(?:updated|checked|refreshed|as of)\b:?\s*(?:on\s+)?(?:\w+day,?\s+)?{MONTH}\s+\d{{1,2}}(?:,?\s+\d{{4}})?"
                   r"(?:,?\s*(?:at\s+)?\d{1,2}:\d{2}\s*[AP]M(?:\s*[A-Z]{2,3})?)?", re.I)


def attr(tag: str, name: str) -> str:
    m = re.search(rf'\b{name}\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', tag, re.I)
    return unescape((m.group(1) or m.group(2) or "") if m else "")


def meta(html: str, name: str) -> str:
    return next((attr(t, "content") for t in re.findall(r"<meta\b[^>]*>", html, re.I) if attr(t, "name").lower() == name), "")


def canonical(html: str) -> str:
    return next((attr(t, "href") for t in re.findall(r"<link\b[^>]*>", html, re.I) if attr(t, "rel").lower() == "canonical"), "")


NUMBER = re.compile(r"[#+]?\b\d[\d,.]*(?:st|nd|rd|th)?\b")


def words(html: str) -> str:
    """What the page says: the text in <main> (or the body), without scripts, styles, markup or date stamps."""
    part = re.search(r"<main\b.*</main>", html, re.S | re.I) or re.search(r"<body\b.*</body>", html, re.S | re.I)
    text = part.group(0) if part else html
    text = re.sub(r"<(section|div|aside)\b[^>]*\bdata-indexnow=\"skip\".*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"<(script|style|template|svg)\b.*?</\1>|<!--.*?-->", " ", text, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", text))).strip()
    return STAMP.sub("", text)


def fingerprint(html: str, numbers: bool = True) -> str:
    """numbers=False is for a site whose vote counts and ranks tick over every day on thousands of pages (measured on North
    Pole Picks, Dec 14, 2026: 2,875 of 3,116 pages in one day). A new streaming service or sentence still counts."""
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    seen = "\n".join([unescape(title.group(1)).strip() if title else "", STAMP.sub("", meta(html, "description")), words(html)])
    if not numbers:
        seen = re.sub(r"\s+", " ", NUMBER.sub("", seen))
    return hashlib.sha256(seen.encode()).hexdigest()[:12]


def file_for(folder: Path, path: str) -> Path | None:
    """The built file behind an address: /best/ is best/index.html, /about is about.html or about/index.html."""
    path = path.split("?")[0].split("#")[0].strip("/")
    for name in ([f"{path}/index.html", f"{path}.html", path] if path else ["index.html"]):
        f = folder / name
        if f.is_file() and f.suffix == ".html":
            return f
    return None


def pages(folder: Path, host: str, numbers: bool = True) -> dict[str, str]:
    """{address: fingerprint} for every page we want in search."""
    base, out = f"https://{host}", {}
    for url in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", (folder / "sitemap.xml").read_text(encoding="utf-8")):
        url = unescape(url)
        if url != base and not url.startswith(base + "/"):
            continue
        f = file_for(folder, url[len(base):])
        if not f:
            continue
        html = f.read_text(encoding="utf-8")
        if "noindex" in meta(html, "robots").lower() or canonical(html) not in ("", url):
            continue
        out[url] = fingerprint(html, numbers)
    return out


def key(folder: Path) -> str:
    """The site's IndexNow key: the name of the <key>.txt file at the root that holds its own name."""
    return next((f.stem for f in sorted(folder.glob("*.txt")) if re.fullmatch(r"[0-9a-f]{32}", f.stem)
                 and f.read_text(encoding="utf-8").strip() == f.stem), "")


def live(host: str, opener=urllib.request.urlopen) -> dict[str, str] | None:
    """The last deploy's fingerprints, or None if there are none yet. Raises when the live site can't be read."""
    return live_file(host, opener)[0]


def live_file(host: str, opener=urllib.request.urlopen) -> tuple[dict[str, str] | None, dict[str, str]]:
    """The last deploy's fingerprints and the day each page's words last changed ({} until this version has run once)."""
    req = urllib.request.Request(f"https://{host}/{NAME}", headers={"User-Agent": "indexnow-build", "Cache-Control": "no-cache"})
    try:
        with opener(req, timeout=10) as r:
            got = json.loads(r.read(MAX_BYTES))
            found, since = got.get("pages"), got.get("since")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, {}
        raise
    except ValueError:         # not JSON: an address that answers with the site's own page
        return None, {}
    return (found if isinstance(found, dict) else None), (since if isinstance(since, dict) else {})


def changed(old: dict[str, str], new: dict[str, str]) -> list[str]:
    """Added and changed pages, then removed ones (so they can drop out of the index)."""
    return [u for u in new if old.get(u) != new[u]] + [u for u in old if u not in new]


def dates(old: dict[str, str], since: dict[str, str], new: dict[str, str], today: str) -> dict[str, str]:
    """{address: the day its words last changed}. A page we have never seen change has no date: we don't make one up."""
    return {u: day for u in new if (day := today if old.get(u) != new[u] else since.get(u))}


def stamp_sitemap(folder: Path, since: dict[str, str]) -> None:
    """Write those days into sitemap.xml as <lastmod>. Google and Bing use it only while it stays true, so a page without
    a known date gets none."""
    f = folder / "sitemap.xml"
    f.write_text(re.sub(r"<loc>\s*([^<\s]+)\s*</loc>(?!\s*<lastmod>)",
                        lambda m: m[0] + (f"<lastmod>{since[unescape(m[1])]}</lastmod>" if unescape(m[1]) in since else ""),
                        f.read_text(encoding="utf-8")), encoding="utf-8")


def run(folder: Path, host: str, numbers: bool = True, env=os.environ, opener=urllib.request.urlopen, today: str = "") -> dict:
    new = pages(folder, host, numbers)
    today = today or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = {"host": host, "key": key(folder), "deploy": env.get("DEPLOY_ID", ""), "changed": [], "since": {}, "pages": new}
    if env.get("CONTEXT") != "production":
        note = "not a production build, nothing to send"
    else:
        try:
            old, since = live_file(host, opener)
            if old is None:
                note = "first run: fingerprints saved, nothing to send"
            else:
                out["changed"] = changed(old, new)[:MAX_URLS]
                out["since"] = dates(old, since, new, today)
                stamp_sitemap(folder, out["since"])
                note = f"{len(out['changed'])} added, changed or removed since the last deploy"
        except Exception as e:  # noqa: BLE001  the live site can't be read: send nothing rather than guess
            note = f"couldn't read the live fingerprints ({type(e).__name__}), nothing to send"
    (folder / NAME).write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"IndexNow: {len(new):,} public pages, {note}")
    return out


if __name__ == "__main__":
    try:
        run(Path(sys.argv[1]), sys.argv[2], "--ignore-numbers" not in sys.argv)
    except Exception as e:  # noqa: BLE001  telling search engines about a page is never worth a failed deploy
        print(f"IndexNow: skipped ({type(e).__name__}: {e})")
