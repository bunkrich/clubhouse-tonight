# Clubhouse Tonight

**What's new on Bravo tonight, this week, and when it hits Peacock.**
A free, fan-made TV guide for Bravo fans, live at **[clubhousetonight.com](https://clubhousetonight.com)** and refreshed every morning.

![Clubhouse Tonight on iPhone: Bravo view, Peacock view and a show page](docs/phones.jpg)

## What it does

- **Next 7 nights** of new Bravo episodes with air times, titles and short synopses. Flip to the **Peacock view** to see the same week as streaming drops (6:00 AM ET the next morning).
- **Watch What Happens Live**: every night Bravo actually lists, at Bravo's real airtime (it moves nightly, sometimes past midnight), plus guests once they're announced.
- **Premieres** with live countdowns, the weekly lineup, After Shows, reunions, events, an "On the Radar" list of announced-but-undated seasons, and premiere history.
- **A page for every show** (`/rhony`, `/wwhl`, ...), each lit in that show's colours, built for "when is the next episode of ..." searches.
- **An iPhone home-screen widget** ([/widget](https://clubhousetonight.com/widget), via Scriptable) fed by a public [`schedule.json`](https://clubhousetonight.com/schedule.json).
- **Every date is sourced.** Bravo's own schedule comes first; anything else is tagged as a TV listing, a press report, or "sources disagree".

## Design

![Desktop: seven nights side by side](docs/desktop.jpg)

A neon night-time TV guide: frosted "liquid glass" cards over a dark colour wash.

- **Each show glows in its own colours**, sampled from its current Bravo key art and logo: RHONY crimson, RHOSLC ice blue, RHOP blossom pink, Below Deck gold, Southern Charm green.
- **Each view wears its network.** The Bravo view uses Bravo's cyan-to-violet logo gradient, and the Peacock view uses Peacock's gold.
- **Phone first.** It's tuned for the 440 px-wide iPhone Pro Max: a solid strip behind the Dynamic Island, safe-area padding, 44 px tap targets, a top bar that tucks away while you scroll, and rounded SF numerals for times.

### Built to shine on new browsers and work everywhere

The base layer is plain flexbox, grid and hex colours with system fonts (no web fonts, nothing to download), so it renders well on any browser from the last several years. Newer browsers get extra polish, each piece behind `@supports` or simply ignored where unsupported:

| Enhancement | What you see |
|---|---|
| `oklch()` relative colours + `@media (color-gamut: p3)` | Show colours pushed past sRGB on Display-P3 screens |
| `@property` + conic gradient + `mask-composite` | A slowly turning neon ring around "Tonight" |
| `animation-timeline: view()` / `scroll()` | Cards rise in as you scroll; a progress line runs under the top bar (no JavaScript) |
| `:has()` | The Bravo/Peacock switch's glowing thumb slides between options |
| View Transitions (same-page and cross-document) | Switching views and opening a show page cross-fade |
| `interpolate-size` + `::details-content` | "More" drawers open smoothly |
| `grid-template-rows: 0fr → 1fr` | Episode details expand smoothly |
| `@starting-style`, `text-wrap: balance / pretty` | Softer first paint, tidier headlines |

Everything respects `prefers-reduced-motion`.

## How it works

```
data.js ──┐
          ├─ build.py ─► check.js (freshness + data checks; the build stops on any error)
template ─┘            ├─► index.html (+ headless-Chrome pre-render for SEO and no-JS readers)
                       ├─► showpages.py ─► /rhony, /wwhl ... · sitemap.xml · schedule.json
                       │     └─► history.py ─► history.json (episode archive, never trimmed)
                       └─► widget.html
```

- **One data file.** `data.js` holds every episode, airing, premiere and source. A scheduled job researches Bravo's schedule each morning, edits only `data.js`, runs the build, and pushes. Netlify deploys `main` automatically.
- **An archive that builds itself.** `data.js` only keeps a week of past episodes, so every build copies aired episodes and WWHL guests into `history.json` before they drop off. Show pages turn it into a "Season N So Far" list.
- **Reads Bravo's real grid.** Bravo's schedule builds its date tabs with JavaScript, so `bravo_grid.js` opens the page in headless Chromium, clicks every tab (about 16 days) and prints each NETWORK PREMIERE row as JSON: airtime, viewing night, runtime, season/episode and title (`--all` for every row). The daily refresh uses it first and falls back to web pages and TV listings if it can't run.
- **Guard rails.** `check.js` fails the build if listings don't cover the next 7 nights, a date is malformed or in the future, a WWHL airtime is impossible, a radar item hasn't been re-verified in a week, or a show is missing its full name. The pre-render runs on a candidate file and only replaces the live page if every section rendered.
- **Morning prefetch (GitHub Actions).** The daily refresh's web tools are often blocked, so `.github/workflows/prefetch.yml` runs at 7:47, 8:47, 9:47 and 10:37 UTC (backups, because GitHub's scheduler can start runs hours late), and the 6:13 AM ET daily refresh also starts it on demand (workflow_dispatch) and waits about a minute for a fresh read. A snapshot counts as Bravo's schedule while its `read_at` is under 36 hours old; tonight's rows are re-checked on Bravo's live schedule page. It runs `bravo_grid.js --all` in GitHub's open network and pulls TVmaze's Bravo listings for the next 16 days, then commits `prefetch/bravo-grid.json`, `prefetch/tvmaze-bravo.json`, `prefetch/status.json` and a row in `prefetch/run-log.csv` (ok / partial / failed, rows read, rows changed, errors). Right after, `reconcile.py` compares that grid with `data.js` and writes `prefetch/diff.json`: one item per mismatch (missing or extra episode, time, runtime, title, episode number, missing/extra WWHL airing, WWHL time/number/runtime), each with the exact edit. Bravo's grid owns those fields, so the daily refresh applies every item or records why not. **Fact freshness (Dec 6, 2026):** `checked.json` records when each upcoming fact was last checked and against what (`EP|night|show`, `WWHL|night`, `WG|night` for guests, `REUNION|show`, `PREMIERE|date|show` → `[source, "YYYY-MM-DD"]`). `build.py` stamps every row that matches Bravo's grid automatically (`reconcile.py --stamp`, dated by the day the grid was read, never by today), and whoever checks guests, reunions, premieres or tonight's live page stamps those. `check.js` then refuses stale facts: tonight and tomorrow checked today (guests: within a day), 2–7 nights within 2 days, 8–30 within 7, later within 14, reunions and premieres within 7. `ok` needs the fact's owner source (Bravo's schedule/pages/Daily Dish; listings can only back `li`/`rep`), `chk` rows are exempt, and any grid difference still left for tonight or tomorrow fails the build unless `checked.json` `decisions` gives a reason. Tests: `python3 -m unittest discover tests` (fixtures from the Dec 5 snapshot). The prefetch never edits `data.js`, its commits skip Netlify deploys, and `/prefetch/*` returns 404 on the live site. Run it by hand from the Actions tab (Morning prefetch → Run workflow). TVmaze data is CC BY-SA 4.0 and credited in the footer and About page.
- **An honest operating log.** Every daily run appends a row to [`logs/ops-log.csv`](logs/ops-log.csv): ok / partial / failed (or missed if it never ran), what it changed, the errors `check.js` caught, effort, and whether it needed a human. Each fact it adds goes in a source ledger, and the Saturday deep dive re-derives the schedule from scratch, measures the site's accuracy and grades each source's track record (`logs/source-scores.csv`). [`logs/README.md`](logs/README.md) explains every log and column, and [`logs/cost-log.csv`](logs/cost-log.csv) records what each run cost at API list prices (measured, not my bill). The two routines' instructions live in [`docs/routines/`](docs/routines/).
- **Only the public files are published.** Netlify serves `_public/`, a copy of the repo that `public_folder.py` makes on every deploy with the private files (sources, scripts, logs, docs, tests) left out. What is private is decided by the 404 rules in `netlify.toml`. Blocking addresses was not enough on its own: Netlify finds a file in any letter case but matches a rule exactly, so `/Build.py` served `build.py` until Dec 9, 2026. A file that isn't published can't be served at any address. Nothing is compiled; the built pages are still committed.
- **No framework, no bundler.** A single HTML page with inline CSS and about 25 KB of vanilla JavaScript (gzipped page about 30 KB), plus Python for the build.
- **Privacy.** No cookies, no ads, no cookie banner. Analytics are cookie-free (Cloudflare Web Analytics + Umami), live site only, and `/me` opts the owner out.

### Run it locally

```bash
python3 build.py          # needs node; Chrome optional (for the pre-render)
python3 -m http.server    # then open http://localhost:8000
```

## Credits

Designed and built by **Brent Unkrich** ([@bunkrich](https://github.com/bunkrich)) · vibe coded with Claude.
Not affiliated with Bravo, NBCUniversal or Peacock. Show names and trademarks belong to their owners; episode details are summarized in our own words with links to official sources.

## Form submissions → Discord

Every verified Netlify Forms submission triggers `netlify/functions/submission-created.js`, which posts the fields to the private **Brent HQ Alerts** Discord server, `#forms` channel. The webhook URL lives only in the Netlify environment variable `DISCORD_FORMS_WEBHOOK` (secret, never in the repo). If it is missing or Discord fails, the function logs it and returns 200, so a submission is never affected. The function only runs on production deploys.

## Run logs → Discord

The live site is checked too: `netlify/functions/uptime.mjs` opens the home page and `version.txt` every hour and reports to its own
Healthchecks check when the site is down, or still shows an old date after noon ET. It is off until the Netlify environment variable
`HEALTHCHECK_UPTIME_URL` holds that check's ping address.

Every routine run posts one card to `#run-logs` on the same server: the daily refresh and weekly deep dive (via `heartbeat.yml`, when their log row is pushed) and the morning prefetch. A run that failed or flags "manual help needed" also posts to `#alerts`. Healthchecks.io stays the alarm for a run that never happens and posts to `#health` itself. The cards come from `.github/scripts/discord_notify.py` (the same file in every project repo, so every message looks the same). The webhook URLs live only in the GitHub Actions secrets `DISCORD_RUNLOGS_WEBHOOK` and `DISCORD_ALERTS_WEBHOOK`; a missing secret skips that channel and never fails a workflow.
