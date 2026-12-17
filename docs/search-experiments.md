# Search experiments

One row per change made to be found more easily in search: what it said before, why we changed it, and when to judge it.
This repo is public, so no traffic numbers here. They are in Brent's private search archive and the Sunday report.

**Judging.** Day 0 is the day it goes live (fill it in on merge). Compare equal windows before and after: 7, 14 and 28 days.
Search Console settles about 3 days late, so look on day 10, 17 and 31. Bravo searches move with the schedule: a show in its
season, a holiday week off or a reunion changes demand by itself, so compare with the other shows over the same days. Read
impressions, position, clicks and Peacock taps together. A description that gives the answer can be seen more and clicked less.
Then keep, revise or put back.

| # | Live on | Pages | Before | Now | Why we think it helps |
|---|---|---|---|---|---|
| 1 | | `/southern-charm`, `/below-deck` and other non-Housewives | Southern Charm Tonight: Next New Episode, Time & Peacock | What Night & Time Is Southern Charm On? Next Episode & Peacock | These shows are searched as "what night / what time does it come on". The old title said "Tonight" on every day of the week |
| 1 | | `/rhony`, `/rhoslc`, `/rhop`, `/rhonj` | RHONY Tonight: Next New Episode, Time & Peacock | Is RHONY On Tonight? Next New Episode, Time & Peacock | The Housewives are searched as "is RHONY on tonight". A question is honest on an off night, and the page answers it first |
| 2 | | `/wwhl` | WWHL Guests Tonight: Watch What Happens Live Schedule | WWHL Guests Tonight & This Week: Watch What Happens Live (shorter when there's no show tonight or this week) | "Guests this week" is searched as much as "tonight". The description names this week's guests, and Quick Answers has the question |
| 3 | | `/` | Bravo Schedule Tonight & WWHL Guests · Clubhouse Tonight | Bravo TV Schedule Tonight & This Week · Clubhouse Tonight | "Bravo TV schedule" is how people ask. WWHL has its own page, so the two stop competing |

Descriptions lead with the usual night and time and fit without being cut off. **They name no day, date or guest** (changed
Dec 14, 2026, after an outside review): Google showed Southern Charm's "Dec 3" episode in its result on Dec 14, because it
last read the page on Dec 2. The dated next episode and this week's WWHL guests are on the page itself. A test checks it.

**Sitemap dates (Dec 14, 2026).** Before, every show page and the holiday page said "changed today" every morning, so the date
told search engines nothing. Now a page's `<lastmod>` moves only when what it says changed, by the same fingerprint that decides
what Bing hears about (`scripts/indexnow.py`). Over Dec 7–14 the show pages really changed on 3 to 6 of 7 days; WWHL and the
holiday page on all 7. The home page keeps today's date: its lineup changes every day.

**Feeds stay out of search results.** The `.md`, `.json`, `.txt` and `.ics` feeds have sent `X-Robots-Tag: noindex` since Nov 29
(`netlify.toml`), and they still work. Google indexed `/weekly-wwhl.md` before that (last read Nov 30), so it drops out when Google
reads it again. `llms.txt` is left readable on purpose: it is the guide for AI tools and isn't in the sitemap.

**Control pages (not changed):** `/holiday-schedule`, `/extras/` and everything under it.

**v2:** the same wording and the sitemap dates (`sitemap_dates` in `showpages.py`, its use in `build.py`) have to go into v2's `showpages.py` (`page_title`, the WWHL branch, the description block),
`src/pages/home.html` and the title checks in `tests/test_facts.py` and `tests/test_home.py`, in the next "v2 catches up with the live
site" merge. Until then v2's parity test will name these titles as differences.
