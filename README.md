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

**Afterglow** (v2, live since Dec 16, 2026): the glow after a night out. A dark sky lit by tonight's shows, neon in dark mode and soft in light, frosted glass cards. The full rulebook is [`DESIGN.md`](DESIGN.md).

- **Each show has its own colours and icon** (`src/render/looks.json`), from its row on the homepage to the band at the top of its page.
- **Gold means Peacock.** Peacock drops, buttons and the Peacock view are the only gold on the site.
- **Phone first.** Tuned for the newest iPhone: one menu button at the top right on every screen (D-44), a strip behind the status bar that follows the page, safe-area padding and 44 px tap targets. The theme follows the device; there is no switch.
- **Works everywhere.** System fonts, nothing to download, and every newer CSS feature behind `@supports` or simply skipped by older browsers. `prefers-reduced-motion` and `prefers-reduced-transparency` are respected.

## How it works

```
data.js ──► build.py ─► check.js (freshness + data checks; the build stops on any error)
                      ├─► src/build/ (Node) ─► index.html, the show pages, /about, /widget, Extras, assets/
                      │     └─ src/render/ is the same render code the browser loads
                      ├─► showpages.py ─► sitemap.xml · schedule.json
                      │     └─► history.py ─► history.json (episode archive, never trimmed)
                      └─► calendar.ics · calendar-pt.ics · tonight.txt · llms.txt · version.txt · sw.js
```

- **One data file.** `data.js` holds every episode, airing, premiere and source. A scheduled job researches Bravo's schedule each morning, edits only `data.js`, runs the build, and pushes. Netlify deploys `main` automatically.
- **An archive that builds itself.** `data.js` only keeps a week of past episodes, so every build copies aired episodes and WWHL guests into `history.json` before they drop off. Show pages turn it into a "Season N So Far" list.
- **Reads Bravo's real grid.** Bravo's schedule builds its date tabs with JavaScript, so `bravo_grid.js` opens the page in headless Chromium, clicks every tab (about 16 days) and prints each NETWORK PREMIERE row as JSON: airtime, viewing night, runtime, season/episode and title (`--all` for every row). The daily refresh uses it first and falls back to web pages and TV listings if it can't run.
- **Guard rails.** `check.js` fails the build if listings don't cover the next 7 nights, a date is malformed or in the future, a WWHL airtime is impossible, a radar item hasn't been re-verified in a week, or a show is missing its full name. The build runs in a staged copy and only publishes if every check passes, so a failed build changes nothing.
- **Schedule prefetch (GitHub Actions).** The daily refresh's web tools are often blocked, so `.github/workflows/prefetch.yml` runs at 0:37, 2:17, 7:47, 10:37 and 13:23 UTC (backups, because GitHub's scheduler starts runs hours late: the two evening times are aimed at landing between midnight and the morning refresh, Eastern time), and the 6:13 AM ET daily refresh also starts it on demand (workflow_dispatch) and waits about a minute for a fresh read. A snapshot counts as Bravo's schedule while its `read_at` is under 36 hours old; tonight's rows are re-checked on Bravo's live schedule page. It runs `bravo_grid.js --all` in GitHub's open network and pulls TVmaze's Bravo listings for the next 16 days, then commits `prefetch/bravo-grid.json`, `prefetch/tvmaze-bravo.json`, `prefetch/status.json` and a row in `prefetch/run-log.csv` (ok / partial / failed, rows read, rows changed, errors). Right after, `reconcile.py` compares that grid with `data.js` and writes `prefetch/diff.json`: one item per mismatch (missing or extra episode, time, runtime, title, episode number, missing/extra WWHL airing, WWHL time/number/runtime), each with the exact edit. Bravo's grid owns those fields, so the daily refresh applies every item or records why not. **Fact freshness (Dec 6, 2026):** `checked.json` records when each upcoming fact was last checked and against what (`EP|night|show`, `WWHL|night`, `WG|night` for guests, `REUNION|show`, `PREMIERE|date|show` → `[source, "YYYY-MM-DD"]`). `build.py` stamps every row that matches Bravo's grid automatically (`reconcile.py --stamp`, dated by the day the grid was read, never by today), and whoever checks guests, reunions, premieres or tonight's live page stamps those. `check.js` then refuses stale facts: tonight and tomorrow checked today (guests: within a day), 2–7 nights within 2 days, 8–30 within 7, later within 14, reunions and premieres within 7. `ok` needs the fact's owner source (Bravo's schedule/pages/Daily Dish; listings can only back `li`/`rep`), `chk` rows are exempt, and any grid difference still left for tonight or tomorrow fails the build unless `checked.json` `decisions` gives a reason. Tests: `python3 -m unittest discover tests` (fixtures from the Dec 5 snapshot). The prefetch never edits `data.js`, its commits skip Netlify deploys, and `/prefetch/*` returns 404 on the live site. Run it by hand from the Actions tab (Schedule prefetch → Run workflow). TVmaze data is CC BY-SA 4.0 and credited in the footer and About page.
- **Same-day updates.** When a daytime read finds that Bravo changed tonight's or tomorrow's schedule after the morning refresh, `.github/same_day.py` applies it with the morning's own code and checks, rebuilds and publishes, at most twice a day. A change code may not make alone (a show Bravo pulled, for example) publishes nothing and alerts instead.
- **An honest operating log.** Every daily run appends a row to [`logs/ops-log.csv`](logs/ops-log.csv): ok / partial / failed (or missed if it never ran), what it changed, the errors `check.js` caught, effort, and whether it needed a human. Each fact it adds goes in a source ledger, and the Saturday deep dive re-derives the schedule from scratch, measures the site's accuracy and grades each source's track record (`logs/source-scores.csv`). [`logs/README.md`](logs/README.md) explains every log and column, and [`logs/cost-log.csv`](logs/cost-log.csv) records what each run cost at API list prices (measured, not my bill). The two routines' instructions live in [`docs/routines/`](docs/routines/).
- **Only the public files are published.** Netlify serves `_public/`, a copy of the repo that `public_folder.py` makes on every deploy with the private files (sources, scripts, logs, docs, tests) left out. What is private is decided by the 404 rules in `netlify.toml`. Blocking addresses was not enough on its own: Netlify finds a file in any letter case but matches a rule exactly, so `/Build.py` served `build.py` until Dec 9, 2026. A file that isn't published can't be served at any address. Nothing is compiled; the built pages are still committed.
- **No framework, no bundler, no installs.** Every page is drawn in Node at build time from `src/pages/` and `src/render/`, using only the Python and Node standard libraries. The shared CSS and JavaScript are built into `assets/`, and the homepage stays under a 43,000-byte compressed budget.
- **Privacy.** No cookies, no ads, no cookie banner. Analytics are cookie-free (Cloudflare Web Analytics + Umami), live site only, and `/me` opts the owner out.
- **Site check.** `netlify/functions/uptime.mjs` opens the home page and `version.txt` every hour and reports to its own Healthchecks check when the site is down, or still shows an old date after noon ET. It is off until the Netlify environment variable `HEALTHCHECK_UPTIME_URL` holds that check's ping address.

### Run it locally

```bash
python3 build.py          # needs node; no browser needed
python3 -m http.server    # then open http://localhost:8000
```

## Credits

Designed and built by **Brent Unkrich** ([@bunkrich](https://github.com/bunkrich)) · vibe coded with Claude.
Not affiliated with Bravo, NBCUniversal or Peacock. Show names and trademarks belong to their owners; episode details are summarized in our own words with links to official sources.

## Form submissions → Discord

Every verified Netlify Forms submission triggers `netlify/functions/submission-created.js`, which posts the fields to the private **Brent HQ Alerts** Discord server, `#forms` channel. The webhook URL lives only in the Netlify environment variable `DISCORD_FORMS_WEBHOOK` (secret, never in the repo). If it is missing or Discord fails, the function logs it and returns 200, so a submission is never affected. The function only runs on production deploys.

## Run logs → Discord

Every routine run posts one card to `#run-logs` on the same server: the daily refresh and weekly deep dive (via `heartbeat.yml`, when their log row is pushed) and the schedule prefetch. A run that failed or flags "manual help needed" also posts to `#alerts`. Healthchecks.io stays the alarm for a run that never happens and posts to `#health` itself. The cards come from `.github/scripts/discord_notify.py` (the same file in every project repo, so every message looks the same). The webhook URLs live only in the GitHub Actions secrets `DISCORD_RUNLOGS_WEBHOOK` and `DISCORD_ALERTS_WEBHOOK`; a missing secret skips that channel and never fails a workflow.
