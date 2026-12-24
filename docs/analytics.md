# Analytics: what we measure, where it lives, how to read it

Started Dec 8, 2026 (Analytics phase 1). Brent picked **Looker Studio** as the dashboard ("option C") and asked to learn how site
analytics work. The full plan is the Claude Project doc `claude/analytics-dashboard-plan.md`; this file is the working guide.

**Rules that don't change:** no cookies, no cookie banner, no Google Analytics, nothing that slows the page or breaks the
Lighthouse budget (zero third-party requests in the test). Honest numbers only: a blank beats a guess.

## The sources (what each one can and can't see)

| Source | What it sees | What it can't see | Status |
|---|---|---|---|
| **Google Search Console** | Searches you showed up for, impressions, clicks, CTR, average position, per page and query; indexing problems | Anything after the click | Live (bunkrich@gmail.com) |
| **Bing Webmaster Tools** | Same for Bing, which also feeds ChatGPT search and Copilot | Same | Live |
| **Umami** (main site) | People: visits, pages, referrers (incl. chatgpt.com, perplexity.ai), devices, countries, and the tap events below | Bots, the widget, calendar apps (they don't run JavaScript); visitors with blockers | Live |
| **Bot + feed counter** (Netlify Blobs) | AI crawlers and search bots on pages; every read of the feeds, tagged by client | People (on purpose) | Live from the PR that moved it to Blobs (Dec 8) |
| **Cloudflare Web Analytics** | Real-visitor speed (Core Web Vitals: LCP, INP, CLS) by page and device | Events | Live, not yet reviewed |
| **Repo logs** (`logs/`) | Every routine run, cost, accuracy, sources; `site-changes.csv` = chart markers | Traffic | Live |

### Tap events already sent to Umami (main site)
`nav`, `trailer`, `source`, `show_page`, `peacock` (show, area, night), `show_link`, `outbound`, `row_open`, `section_open`,
`seen` (section scrolled into view), `engaged` (time on page bucket), `calendar_add`, `past_toggle`, `view_switch`,
`widget_copy`, plus the show pages' own events. Brent's own visits are skipped once he opens `/me` and presses "Don't count this device" (or opens `/?me`), once in each browser and once inside any Home Screen copy (it keeps its own storage).

### The bot + feed counter (`netlify/edge-functions/hits.js` + `netlify/functions/hit-stats.mjs`)
- Runs on Netlify's edge for pages and feed files (not images, scripts or `version.txt`). Production only: previews never write.
- People on pages: does nothing. Known AI/search/social bots on pages: saves a `bot` hit (bot, kind, page).
- Feed files (`schedule.json`, `history.json`, `tonight.txt`, `llms.txt`, `weekly*.md`, `calendar.ics`, `sitemap.xml`,
  `robots.txt`): saves a `feed` hit (file, client: widget / google-calendar / apple-calendar / outlook / script / browser / bot name).
- Never changes or delays the response, stores no IPs or user agents (only the bot or client *name*), no cookies.
- **Where counts live:** Netlify Blobs, store `hits`, one empty blob per hit with the counts in its key. First tried a
  second Umami website (Dec 8), but Umami's free plan allows one website, and sending server hits into the main one
  would add fake visitors. Blobs is free and needs no new account.
- **Reading them:** `GET https://clubhousetonight.com/api/hit-stats?days=14` (add `&format=csv`). Open by default
  (only bot and feed counts, cached 5 minutes). To lock it, set `HIT_STATS_KEY` in Netlify; then add `&key=...`. Each call also rolls finished days
  into one `daily/<date>` summary and deletes that day's raw hits. Today's row is marked `partial`.

## Setup (done Dec 8, 2026)
- Nothing to set up for the counter: it starts counting on the first production deploy that includes it.
- Looker Studio: sign in with bunkrich@gmail.com and approve Google's one-time "Authorize Data Studio API" prompt.

## The Looker Studio report (v1)
Data sources, all free connectors:
- **Search Console → "Site Impression"** table (site totals) and **"URL Impression"** table (per page + query).
- **Google Sheet "Clubhouse Tonight · analytics"** with tabs filled weekly by the Sunday stats task: `umami_weekly`,
  `bots_feeds_weekly`, `web_vitals_weekly`, `ops_cost_weekly`, `site_changes` (a copy of `logs/site-changes.csv`).
  Until the task fills them, rows can be pasted by hand from each tool's export.

Pages:
1. **Overview:** clicks, impressions, CTR, position (28 days vs previous), people visits, AI referrals, bot reads, feed reads.
2. **Search:** clicks and impressions over time with `site_changes` markers; top queries; top pages; pages with high
   impressions and low CTR (the "rewrite this title" list).
3. **Pages:** per show page: search clicks, visits, Peacock taps.
4. **AI:** AI referrals by assistant; AI crawler reads by bot and page; `llms.txt` / `tonight.txt` reads.
5. **Feeds & widget:** reads per file and client per week.
6. **Speed:** LCP, INP, CLS by week, phone vs desktop.
7. **Ops & cost:** routine runs ok/partial/failed/missed, minutes, cost (measured rows only).

## Learning track: metric of the week
The Sunday stats task adds one "Metric of the week": what it means, our real number, what moves it, and one small experiment.
Each experiment gets a `site-changes.csv` row so its result shows on the charts. Suggested order: visits vs visitors vs
pageviews → referrers → impressions → CTR → average position → Core Web Vitals → events and funnels (home → show page →
Peacock tap) → returning visitors → bots vs people.
