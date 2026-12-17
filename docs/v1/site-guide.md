# Clubhouse Tonight — Site Guide

Live: https://clubhousetonight.com (old bravo.bunkrich.com and bravo-watch.netlify.app redirect here)
Repo: github.com/bunkrich/clubhouse-tonight (public; renamed from bravo-watch on Dec 7, 2026, GitHub redirects the old name; never create a new repo called bravo-watch or the redirect breaks). The Netlify site is still named bravo-watch (bravo-watch.netlify.app), on purpose. `main` auto-deploys to Netlify. Netlify also hosts DNS; domain bought on Namecheap (Nov 2026).
Owner: Brent (@bunkrich). About page has a contact form (Netlify Forms) so his email stays private.
Related docs: **accounts.md** (where every service lives; all under bunkrich@gmail.com) · **daily-task.md** (daily refresh instructions) · **weekly-deep-dive.md** (Saturday audit + long-range news instructions) · **audit-log.md** (QA passes and fixes) · **ai-seo-plan.md** (AI/SEO files, IndexNow, ideas) · **growth-plan.md** (goals, phases, status). **Design rules live in the repo: `DESIGN.md`** (added Dec 3, PR #27).

**Goals (Nov 29):** the fastest, most trusted answer to "when is it on, and when is it on Peacock?"; side goal: #1 in search and the most-cited source in AI answers for when/where Bravo shows air. **Standard: 100% accuracy at all times. Every fact needs a source; a blank beats a guess.**

## What the site is
A free fan-made Bravo schedule: every new episode for the next 7 nights, WWHL airings and guests, Peacock drops (6:00 AM ET the morning after), premieres with countdowns, After Shows, reunions, events, a radar of announced-but-undated shows, per-show pages (/rhoslc, /wwhl, …) with each current season's full episode list and cast, an iPhone widget (/widget, Scriptable), a JSON feed (/schedule.json), an episode archive (/history.json), and plain-text files for AI tools (/tonight.txt, /llms.txt). Launched November 2026 (said on the About page and in llms.txt).

Design goals Brent set: clean, liquid-glass look, lightweight and fast, lines up on every screen, no bloat, times written "8:00 PM" (never "p.m."), no cookie pop-up, no repeated buttons. Nov 26 direction: "THIS LOOKS AMAZING" on the newest iPhones (Pro Max first, 440 px wide) using the latest CSS, and "works fine" on older devices. It's a portfolio piece, so keep it polished. **Dec 3: "one look per job" — the same kind of thing always looks the same (DESIGN.md rule #1).**

## Time model
Everything uses a **TV day that rolls over at 6 AM ET** (homepage, show pages, widget, tonight.txt, archive): a 3 AM WWHL airing stays under the previous night, and the Peacock day starts with the 6 AM drops. Times are converted to real instants (`etMs`) so daylight saving is handled.

## Design system (Nov 26 redesign; full rulebook in DESIGN.md)
- **Show colours**: `SHOWS[show][1..2]` in data.js = [bright, deep], sampled from each show's current Bravo key art/logo: RHONY #ff2d55/#a3001f · RHOSLC #5ab0ff/#1f31a8 · RHOP #ff8ccc/#c2307a · RHONJ #ffa451/#6d2fb0 · Below Deck #ffc53d/#1e3a8a · Southern Charm #b4e06c/#3d6b1d · STT #ff7a3d/#8c2a12 · Wife Swap #ffe14a/#ff8a00 · WWHL #22d3f0/#c40e26 · MAFS #ff6b8b/#a10f40. New show → pick from its Bravo key art. Badges pick dark or white text, whichever has more contrast at the middle of the gradient.
- **View accents**: Bravo view = Bravo logo gradient #4dc9ff→#a67aff; Peacock view = Peacock gold #ffe000→#ffa800 (from peacocktv.com's CSS).
- **Show pages** are lit in their show's colours (`--c1/--c2` on `<body>`).
- **Progressive enhancement**: the base CSS works everywhere; enhancements (P3 oklch, @property ring on Tonight, scroll-driven reveals/progress line, :has() sliding switch, view transitions, interpolate-size drawers) each sit behind @supports. Keep that pattern, and respect prefers-reduced-motion.
- **Rows**: one `row()` builder in template.html; each row is a real `<button aria-expanded>` plus a panel. "On now" pulse uses the episode's runtime field (default 60; WWHL 30).
- **Peacock buttons (Dec 3, PRs #27 + #28, Brent approved — replaces the Nov 29 "gold first, play icons after" rule):** four states, one look each. Coming = neutral pill "Peacock · Fri 6 AM". Main action = solid gold "▶ Watch on Peacock" (the single next-episode card / open homepage row). In a list = gold outline pill `.pk.pko` "▶ Watch on Peacock" on **every** aired row (Season So Far, drawers, WWHL nights). Compact = `.pk.pko.lpk` "▶ Peacock" (homepage Weekly Lineup only). The round icon-only `.pli` is retired everywhere. Every button has an aria-label naming the episode/show.
- **Gold restraint + open-row order (Dec 2, PR #20, Brent approved):** in Peacock view the gold "Watch on Peacock" button is the one bright thing. No gold "Streaming" pill per row; the live day gets one quiet "● Streaming now" label in its header (`.nn.lvn`), and the switch glow is softer. Every open row uses the same order: line 1 = facts (`.mi`: aired time + source pill such as ✓ Bravo / Listing), line 2 = actions, primary button first on the left, then the text link.
- **Section jumps (Dec 3, PR #27):** the top-menu links (This week / Lineup / Coming up / More) measure the real top bar (`--barH`), keep the bar shown during the jump and re-check the landing spot when scrolling stops, so headings land just under the bar on iPhone. Also handles `/#coming`-style links on load. Never hard-code header heights.

## Show pages (Nov 29: PRs #3, #4, #5, #6)
- Title leads with the fan name ("RHONY Tonight: Next New Episode, Time & Peacock"; names with a colon use a dash). Meta description leads with the next air date + Peacock date (~150 chars).
- One-line answer under the H1 (`<span id="ans">`), rolled forward by the ROLL script from each next-card's `data-ans`; says "On now" while airing and "No new episode listed yet" if the schedule runs out. WWHL works the same way.
- Quick Answers: `<details>` + FAQPage JSON-LD (a 4th one, "Who's in the RHOP Season 11 cast?", when the show has a current CAST entry). Google stopped showing FAQ rich results in May 2026; they're for readers, Bing and AI assistants.
- "Season N So Far" from history.json (newest 4, the rest in a drawer). If the archive doesn't start at Episode 1, a line says "Episodes 1–N are streaming on Peacock". An aired episode with no confirmed time shows only its date (never "TBA"). WWHL has "Earlier WWHL Guests".
- **"Season N Cast" card** (PR #6, live Nov 29, e5222f6): one sentence from data.js `CAST` ("…, newcomer X, with friends Y and Z."), linked to Bravo's cast announcement; TVSeries JSON-LD gets an `actor` list. Shown only while CAST's season = the show's current season, so a stale cast never appears under a new season.
- Footers and the "More Bravo Schedules" nav are `data-nosnippet`, so Google doesn't use them as the search snippet (it did for the homepage footer before Nov 29).

## Files
| File | What it is | Edit? |
|---|---|---|
| `data.js` | All schedule data (the daily task and weekly deep dive edit it) | ✅ |
| `template.html` | Homepage markup, styles and render script (`__UPDATED__` in its JSON-LD is filled by build.py) | ✅ code changes only |
| `DESIGN.md` | Design guidelines (tokens, components, Peacock states, motion, a11y); hidden on the live site | ✅ update with any design change |
| `check.js` | Freshness + data-shape guard, run first by build.py | ✅ never bypass |
| `build.py` | Builds everything (see below) | ✅ |
| `showpages.py` | Show pages, sitemap.xml, schedule.json; calls history.py and aifiles.py | ✅ |
| `history.py` | Episode archive: copies aired episodes + WWHL nights from data.js into history.json on every build; never deletes | ✅ |
| `history.json` | The archive (public at /history.json), with a `sources` section. Updated by the build; hand edits only for sourced backfill or corrections (the weekly deep dive may; the daily task never does) | careful |
| `aifiles.py` | Writes tonight.txt and llms.txt from data.js | ✅ |
| `prerender.py` | Headless Chrome bakes the rendered schedule into index.html for SEO / no-JS | ✅ |
| `scripts/indexnow.py` + `netlify/functions/deploy-succeeded.mjs` | IndexNow: the build lists the pages that really changed, the function sends only those after a production deploy (shared by all four sites, Dec 14, 2026) | careful |
| `f96a2476a2e3ad8e9d79ae4c5d028d2c.txt` | IndexNow key file (public by design) | ❌ don't change or delete |
| `widget.js` / `widget.tpl.html` | iPhone widget code / its setup page | ✅ |
| `README.md`, `docs/` | Portfolio README + screenshots (hidden on the live site) | ✅ |
| `index.html`, `*.html` show pages, `widget.html`, `schedule.json`, `sitemap.xml`, `showpages.json`, `tonight.txt`, `llms.txt` | Generated | ❌ never hand-edit |
| `netlify.toml` | Headers (CSP, .txt as UTF-8 etc.), redirects, hides source files (incl. history.py, DESIGN.md) | careful |
| `about.html`, `me.html` | About/contact (incl. launch note); /me turns off tracking of Brent's own visits | careful |

## Build
`python3 build.py` (also stamps a build id into the page and `/version.txt`; open tabs and Home Screen installs reload once when a newer build is live):
1. `node check.js`. Any error stops the build.
2. Writes `.index.build.html` (template + data), then updates history.json (archive), show pages, sitemap, schedule.json, tonight.txt, llms.txt, widget page.
3. Pre-renders the candidate with Chrome. Only if all 6 sections render does it replace `index.html`. If Chrome is installed but the render is incomplete, the build fails and the old index.html stays. If Chrome is missing, it reuses the last good render saved in `prerendered.json` (committed), so the page is never shipped empty.
Then syntax-check scripts: `node -e "const h=require('fs').readFileSync('index.html','utf8');[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].forEach(x=>new Function(x[1]));console.log('ok')"`
If a push is rejected because main moved, rebase, take origin's generated files (index.html, version.txt, prerendered.json, sw.js), re-run build.py, then push. Same for open PR branches after the 6:13 AM refresh (merge main in; keep the branch's history.json rows).
**PRs:** open them with `gh api repos/bunkrich/clubhouse-tonight/pulls -f title=… -f head=… -f base=main -F body=@file` (GraphQL `gh pr` commands are blocked in Claude sessions). Netlify posts a deploy preview link on every PR (deploy-preview-N--bravo-watch.netlify.app). Merge once Brent agrees in chat and the preview + checks pass (CLAUDE.md, Dec 3).
**Repo access in a chat:** a fresh chat can clone the public repo but can't push until the repo is attached (add_repo). If that is refused, ask Brent to OK it.

## data.js cheat sheet
- `UPDATED` today (NY date). Can't be in the future.
- `LISTED_THROUGH` last date episodes are filled in. Must be ≥ today + 6 (target ~14 days ahead).
- `EPISODES` rows: `[date, "HH:MM", show, "S E · title · note", status, synopsis, peacock, peacockEpisodeUrl, runtime]`
  - `runtime` (9th, optional): minutes from Bravo's grid, set when not 60 (e.g. 90). Drives "On now" and show-page roll-forward.
  - `peacock` (7th): `null` = next day 6 AM · an ISO date = early drop · `"streaming"` = already on Peacock before the Bravo airing (e.g. Married at First Sight S20). Streaming rows never show a dated drop.
  - Peacock URLs: only ones actually found on Peacock. Never construct one.
  - Once a row airs, the next build copies it into history.json, so the daily task can drop it after 8 days without losing it.
- `WWHL`:
  - `airings`: `{"<viewing night>": [episodeNo, "YYYY-MM-DD HH:MM", status, runtime?]}` (runtime defaults to 30). Copy each airtime from https://www.bravotv.com/schedule/watch-what-happens-live (NETWORK PREMIERE rows). A 3:00 AM airing goes under the night before ("Late Sun · airs Mon 3:00 AM ET"). There is NO default time. A night not listed shows nothing.
  - `guests`: `{"<viewing night>": ["Guest & Guest", status]}`. Guests are confirmed separately from airtimes.
  - `off`: off weeks `[start, end, text, status]`.
- `QUIET_THROUGH` (optional): set only for a real week with no new episodes; otherwise check.js treats an empty week as missing data.
- `AFTERSHOWS[].pk:true`: Bravo says that After Show also lands on Peacock next morning (shown in Peacock view + widget, no guessed link).
- `PREMIERES`: `time:""` when Bravo hasn't announced an hour (countdown shows days only). Move to `HISTORY` once past.
- `RADAR`: re-verify every item daily (5th field = last verified). check.js fails at 7+ days or if an item names a show/season that already aired.
- `CAST` (added Nov 29): `"<show>": {season, cast: [names in Bravo's order], roles?: {name: "Captain"}, newcomer?: [names], friends?: [names], src: "<Bravo cast post URL>", checked: "YYYY-MM-DD"}`. Only from Bravo's official cast page; spelling checked against Bravo's profile pages (profile wins, e.g. RHONJ "Vanessa Barrera", not the cast post's "Barerra"). Update it when a new season's cast is announced (the card hides itself until then). check.js: show in FULL, numeric season, names present and unique, roles match listed names, https source, checked date not in the future. Covered now: RHONY S16, RHOSLC S7, RHOP S11, Below Deck S13, Southern Charm S12, STT S1, RHONJ S15.
- `FULL`: official full name for every show used anywhere (check.js enforces).
- `SHOWS`: code, colours [bright, deep], icon, Peacock show URL. Add one for any new show.
- Status codes: `ok` = Bravo/official · `li` = TV listing · `rep` = press report · `chk` = sources disagree.

## history.json (archive)
`{"about", "episodes": [EPISODES rows], "wwhl": {"<night>": {"ep", "at", "guests", "st", "mins?"}}, "sources": {"<show season>": "where it was verified"}}`, one row per line. Rows are keyed by show + season/episode (a corrected date replaces the row). Newer data wins; an empty field never wipes a filled one.
- Seeded Nov 29 from the 13 earlier versions of data.js in git (Nov 17 on), then backfilled (PR #5) with every current season from Episode 1: RHONY S16, RHOSLC S7, RHOP S11, Below Deck S13, Southern Charm S12.
- **Backfill rules:** two sources per row (Peacock episode page + TVmaze, plus Wikipedia/DirecTV where useful); Peacock links only if confirmed by a search result or by opening the page; times only when confirmed for that exact episode (in practice, premieres announced by Bravo). Log each season's sources in `sources`. When sources disagree, the official one wins and the row is `chk` (e.g. Southern Charm S12 E1 "Grey Area Gardens" per Peacock vs "Before We Move On" per TVmaze).
- The weekly deep dive checks the last 21 days of the archive, adds verified Peacock links, and backfills new seasons/shows with the same rules.

## Scope
Bravo series that are new on Bravo and new to fans. Left off: movies, non-Bravo specials (e.g. NBC's Heal special), and acquired series whose season is already fully on Peacock (Married at First Sight S20). Decided Nov 26.

## Contact form
Netlify Forms (`contact`), honeypot field `company`. Netlify emails every submission to bunkrich@gmail.com, from formresponses@netlify.com with the subject "Clubhouse Tonight: new message". Tested end to end Nov 26 ✅.

## Sources, in priority order
1. bravotv.com/schedule. Click each date tab; "NETWORK PREMIERE" = new. Also the WWHL schedule page, Daily Dish posts, "Who's on WWHL this week."
2. Peacock show/episode pages
3. TV listings (whenitsout, TV Weekly / iwantmytvmagazine, TV Guide, TVmaze, Seat42F for WWHL guests)
4. Reputable press (tag `rep`)
Synopses: short paraphrase in our own words, never copied.

## Automation
- **"Bravo calendar daily refresh"**, every day at 6:13 AM ET (cloud, auto-approve). Edits only data.js, fact-checks everything it added or changed, runs build.py, pushes to main. tonight.txt, llms.txt, history.json and the IndexNow ping refresh with it. Instructions last updated Nov 29. **Full text: daily-task.md.**
- **"Clubhouse Tonight weekly deep dive"**, Saturdays at 1:37 PM ET (cloud, auto-approve, push report). Independent audit of the next 14 days re-derived from Bravo, archive check, long-range news (premiere dates, returns, reunions, renewals up to ~6 months) into PREMIERES/RADAR. Edits data.js and history.json, pushes to main. Created Nov 29, first run Dec 5. **Full text: weekly-deep-dive.md.** Proposed (waiting on Brent's OK; an auto-mode check blocked the edit): a step to keep `CAST` current.
- **"Clubhouse Tonight weekly stats"**, Sundays 12:58 PM ET (read-only report; needs Brent's MacBook + Chrome).
- Whenever data.js fields, check.js rules or scope change, update the scheduled tasks AND their copies together. Two older reminder tasks (daily/weekly, Mac-bound) are disabled.

## Rules
- 100% accuracy: verify every fact against a source; never invent a time, title or link; a blank beats a guess.
- No cookies, no ads, no new trackers. Analytics: Cloudflare Web Analytics + Umami, both cookie-free; only on the live hostname; off for Brent via /me.
- Brent creates his own accounts and types his own passwords; confirm before any purchase.
- Work goes through branches + PRs with a Netlify preview; merge once Brent agrees and the preview + checks pass.
- Search: Google Search Console + Bing Webmaster set up, sitemap submitted. IndexNow pings Bing on every deploy (Nov 27). All accounts under bunkrich@gmail.com (see accounts.md).

## Ideas backlog
- Growth phases: see growth-plan.md (next: .ics calendar — mockup ready for Brent, then outreach, measure; day-of-week pages dropped Nov 29)
- AI/SEO ideas: see ai-seo-plan.md
- Follow-my-shows (stored locally, no account)
- "Changed since your last visit" strip (new WWHL guests, time changes, new Peacock links)
- "Listings pending" vs "Nothing new" per day (record when each day was checked)
- Per-page sitemap lastmod
- Publish an allowlisted output folder instead of the repo root; tighten CSP script-src (report-only first)
- /about?sent=1 shouldn't count a submission without a POST
- Desktop: short "Nothing new" day cards leave empty space under them in the 3-column grid (spotted Dec 2, not fixed)
- Done Nov 26: disclosure-button rows, H1 fix, badge contrast, 44 px targets, lineup links to show pages, show-colour theme, softer glows, new OG image (og.jpg?v=3), TVEpisode JSON-LD, auto-reload on new builds, credit "Designed and built by Brent Unkrich · Vibe coded with Claude"
- Done Nov 27: tonight.txt, llms.txt, dateModified/WebPage JSON-LD, schedule.json attribution, IndexNow deploy function
- Done Nov 29 (PRs #3, #4, #5, #6, all live): answer-first show pages, Quick Answers, footer nosnippet, episode archive + "Season N So Far", fact-checked season backfill, launch note, cast line; daily fact-check step; weekly deep dive task
- Done Dec 3 (PRs #27, #28): iPhone section-jump fix, uniform Peacock pills everywhere (play icons retired), DESIGN.md
- Archived idea (not built): "Tonight on Bravo / On Peacock now" card. Mockup + markup in docs/archive/tonight-peacock-card/ in the repo. Skipped Nov 26 because it duplicates the Tonight card; revisit if the Peacock view gets most use.
