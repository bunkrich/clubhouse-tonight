# Clubhouse Tonight v2: the plan

Phase 0 output, written Dec 7, 2026, and approved by Brent the same day. This is a plan only. No product code exists yet.

Read with `docs/v2/DECISIONS.md`, which records every decision with its date. Items marked **(R-nn)** are Claude's recommendations, listed in DECISIONS.md section D. Brent agreed to R-01 and R-02 by name; the others are part of the approved plan and he can change any of them.

**Contents**

0. Summary in plain words
1. Where things stand
2. Hard rules (apply to every phase)
3. Inventory: every v1 page, feed, script, check and data list
4. Target architecture
5. Checks: every v1 rule and the v2 test that replaces it
6. Parity script
7. Service worker handover
8. Phases D and 1 to 5
9. Pipeline review and Track P
10. Track P prompts (P1, P2, P3)
11. Risks
12. Not tested and not known yet

---

## 0. Summary in plain words

**What v2 is.** The same site with the same facts, the same addresses and the same feeds, rebuilt on one design system (the Extras look) and one set of tested build code. The daily data pipeline gets a targeted upgrade (Track P) and the data format does not change.

**What "done" means.**

1. Every fact v1 shows, v2 shows with the same value and the same source tag. A parity script proves it against that day's `main`, built from the same `data.js`.
2. Every public address, feed field and calendar ID still works and means the same.
3. One design system covers the schedule pages and Extras.
4. Every v1 safety check exists in v2 as a test that fails the build.
5. The daily refresh and weekly deep dive run against v2 with no change, or the cutover PR delivers the rewritten instructions.
6. It looks right on an iPhone Pro Max first (430 px), then iPad (1180 px) and desktop (1920 px), in light and dark, inside the size budgets.

**Order of work (Brent, Dec 7).**

| Step | What | Lands on | Target |
|---|---|---|---|
| Phase 0 | This plan | `v2` | Dec 7 to 8 |
| P1 | Routine instructions in the repo, failure alert, cost log | `main` | merged by about Dec 9, then 1 to 2 live mornings |
| Phase D | Design mockups at `/v2-design/` | `v2` | alongside P1's live mornings |
| P2 | Code applies Bravo's grid | `main` | after P1 is proven; proven itself by Fri Dec 18 |
| Phase 1 | Foundation: loader, tests, parity, design tokens | `v2` | once P1 and P2 are merged and the mockups are approved |
| Phases 2, 3A, 3B, 4 | Homepage; feeds and show pages; utility pages; Extras | `v2` | through the holidays |
| Phase 5 | Cutover | `main` | on or after Mon Jan 4, 2027 |
| P3 | Leaner logs, shorter daily routine | `main` | after cutover |

**Holiday freeze, Dec 20 to Jan 3.** No new pipeline step goes live and nothing cuts over. If P1 or P2 is not proven by Fri Dec 18 it waits until Mon Jan 4. Work on the `v2` branch continues. v1 carries the holidays.

**What Brent does, and when.**

- After P1 merges: switch both scheduled tasks to the one-line prompts in the P1 PR, and remove the connectors they don't need.
- Phase D: flip through the mockups on his phone and say "approved" or give changes.
- Each phase: open the preview link in the PR on his phone, then approve or give fixes.
- Before P3: share the text of the Sunday "weekly stats" task.

---

## 1. Where things stand (Dec 7, 2026)

- `main` is at `82e1f35` (the Christmas page redesign merged today). `v2` was fast-forwarded to the same commit and has no commits of its own yet.
- `v1-prototype` exists at `28008a3` and was not touched. There is no git tag (the session proxy refused one); do not create a tag or move that branch.
- Parity always compares against that day's `main`, never `v1-prototype`, because `main` changes every morning.
- The daily refresh runs at about 6:13 AM ET and the weekly deep dive on Saturdays at about 1:37 PM ET. Both are scheduled Claude sessions. The prefetch GitHub Action reads Bravo's grid and TVmaze.
- A Healthchecks alarm and a Lighthouse speed check on PRs were added to `main` today.
- Measured compressed sizes: homepage 35,458 bytes (budget 36,000); show pages 6.8 to 8.9 KB; Trip Atlas page 12,634; RHOBH season 1 page 15,139; `extras.css` 4,551; `extras.js` 1,758; `world.json` 52,970; `trips.json` 12,513.

---

## 2. Hard rules (apply to every phase)

Phase prompts say "the hard rules in PLAN.md apply". These are those rules.

### 2.1 Accuracy

1. Never invent a time, title, guest, date or link. Every fact needs a source. A blank beats a guess.
2. A Peacock link is used only when it was found on Peacock.
3. Bravo's own schedule is the top source. Anything else is tagged: `li` (TV listing), `rep` (reported) or `chk` (sources disagree).
4. Never lose archive history. `history.json` never drops an episode, a WWHL night or a filled field. Settling a status in place and adding a Peacock link are allowed. `history.lost()` enforces this.
5. These logs are strictly append-only: `logs/ops-log.csv`, `logs/source-ledger.csv`, `logs/source-grades.csv`, `logs/fail-log.csv`, `logs/deep-dive-log.csv`, `prefetch/run-log.csv`, and the two new ones, `logs/cost-log.csv` and `logs/grid-apply-log.csv`. `logs/source-scores.csv` is rebuilt from `source-grades.csv`.
6. Never forge a check date in `checked.json`.
7. Never hand-edit `prefetch/*.json`. Only the prefetch Action writes there.
8. Never weaken, skip or delete a check to make a build pass.
9. Tightening an accuracy, legal or privacy rule needs no permission. Loosening one always needs Brent's yes first.

### 2.2 Legal and privacy

1. No Bravo or Peacock logos, key art or cast photos.
2. Synopses are written in our own words.
3. No scraping of episodes or transcripts. No copies or mirrors as sources.
4. TVmaze is credited (CC BY-SA 4.0) and used as a cross-check only.
5. Lean first (Brent, Dec 6; replaces "no cookies ever"). v2 ships with no cookies, no ads and no new trackers. Analytics stay Cloudflare Web Analytics and Umami, cookie-free, on the live hostname only, and `/me` turns off Brent's own visits. Any later addition needs a measured weight and speed cost and a note on whether it needs a consent banner; Brent decides.
6. No new third-party request at page load unless Brent approves.
7. Never add an account, an API key or a paid service. Brent creates his own accounts.

### 2.3 Platform

1. Netlify publishes the repo root with no build command (`publish = "."`, `command = ""`). Built files are committed.
2. The daily refresh runs in a cloud session with no shell network and no package installs. The build must run on the Python 3 and Node standard libraries only. No `npm install`, no `pip install`, no framework that needs one.
3. Only the GitHub Action reads Bravo's grid. Bravo's `robots.txt` blocks AI crawlers by name, so nothing may fetch bravotv.com from an AI run. From P1 on the AI never opens bravotv.com at all (D-04).
4. The daily refresh pushes to `main` at about 6:13 AM ET (`data.js`, `checked.json`, logs and the built files).
5. Claude never changes the scheduled tasks or the Action's schedule. New routine text goes into `docs/routines/` and Brent turns it on.

### 2.4 Merge-from-main rule

Whenever work starts on `v2` (never a blanket "keep ours"):

1. Always take `main`'s `data.js`, `checked.json`, `history.json`, `logs/`, `prefetch/`, `.github/`, `reconcile.py`, and any commits `main` made to `extras/` before Phase 4. Since Phase 4A: take `main`'s `data/extras/` and `scripts/extras/` (keeping `v2`'s two `unconfirmed` stops in `editorial/trips.json`, D-26), and `main`'s `extras/src/` and `extras/ui/` only for the pages `v2` does not build yet. Since Phase 4B `v2` builds every Extras page and both folders are gone: if `main` changed a file in either, port the change to `src/pages/extras/`, `src/render/` or `src/ui/` and delete the file again (`extras/make.py` stops the build while one is there).
2. Keep `v2`'s templates, styles and build modules only for pages already migrated.
3. Merge the shared scripts (`check.js`, `build.py`, `tests/`) line by line so no Track P commit is dropped.
4. Then run `python3 build.py` (and `python3 extras/make.py` until Phase 4; since Phase 4A `build.py` runs it), run every test, and push.
5. Never keep `main`'s generated files over `v2`'s.

`v2` may add new files under `.github/` (R-03); it never edits a workflow that exists on `main`.

### 2.5 Data contract

1. The `data.js` format is frozen until cutover.
2. All v2 site code reads data through one loader module (section 4.2).

### 2.6 Public contract

1. Keep every URL, or add a 301 in `netlify.toml`.
2. Keep every `schedule.json` field, every `calendar.ics` UID, the IndexNow key file and function, the contact form (Netlify Forms with honeypot), the hidden-path rules, the redirects from `bravo.bunkrich.com`, and sitemap and robots coverage.
3. SEO and analytics parity: canonical, og tags (`og.jpg?v=3`), JSON-LD (`WebSite`, `TVSeries`, `WebPage`, `FAQPage`) always matching the page; the exact Cloudflare beacon token, Umami website ID and `data-domains`; `umami.disabled` on `/me`; every `umami.track` event name.
4. The two holiday pages stay separate: `/holiday-schedule` (`holiday.py`) and `/extras/watch/christmas/`.
5. v2 cleanly replaces v1's `sw.js` (section 7).

### 2.7 Contracts from the Dec 7 review

1. `history.py`, `calfeed.py`, `weekly.py`, `aifiles.py` and the `schedule.json` builder in `showpages.py` keep working as they are, wired to the one loader. v2 restyles around them.
2. `calendar.ics` UIDs come only from `calfeed.py`'s rule, including double episodes ("E1–2") and untimed premieres. A test proves the UID set equals v1's on fixtures.
3. `check.js` stays the entry point for checks (it may call the v2 test suite). `build.py` syntax-checks every JS bundle. No ES module syntax in a bare `<script>` tag.
4. Widget: `SHOWS[show][1..2]` and `color` in `schedule.json` stay bright 6-digit `#RRGGBB` hex. Light-mode colours are derived in v2 CSS. Keep `icon-192.png`, the "S16 E12 · Title" title format and the "Wed 3:30 AM" overnight format. Parity checks `schedule.json` field formats.
5. URLs with meaning: `/?view=peacock`, `/?view=bravo`, `/?me`, `/about?sent=1#contact`, `/?v=<build>`, `/beta/slc-receipts/?through=<stage>`.
6. Service worker: `/sw.js` stays no-cache, deletes old `ct-*` caches on activate, keeps the `{type:"ct-build"}` message, caches the shared v2 CSS and JS with the pages, and never precaches large Extras JSON.
7. Keep `/version.txt` polling, the 6:00 AM ET TV-day rollover, the show-page card rollover, speculation rules, permanent off-air show pages, and `data-nosnippet` on footers and show nav. Update `site.webmanifest` colours.
8. The contact form stays static HTML in `about.html` with the same name, action, honeypot and hidden `form-name`.
9. Keep the Bing `msvalidate.01` meta. `og.jpg?v=3`, `og:site_name` and `twitter:card` appear on every public page (not `/me`, 404 or beta).
10. Umami events move to `data-track` attributes with one `data-domains` value everywhere, and every event name is tested against a mock `umami.track`. The 19 events: `calendar_add`, `nav`, `trailer`, `source`, `show_page`, `peacock`, `show_link`, `outbound`, `row_open`, `section_open`, `seen`, `engaged`, `past_toggle`, `view_switch`, `show_page_nav`, `widget_copy`, `feed_click`, `contact_sent`, `tiktok_click`.
11. Before P3 trims any log, read what the Sunday "weekly stats" task uses.
12. New v2 sources live under one 404-blocked folder. Add the missing 404 rules for `/holiday.py` and `/bravo_grid.js`, block any plan `.md` in the root, and add a test that every non-public file is 404-blocked.
13. Size and title checks walk every folder (`extras/`, `beta/`). The Trip Atlas HTML comes under 12 KB by moving its inline JS out. Shorten the Extras titles that are over 62 characters.
14. Fix in P2: `reconcile.py`'s diff text says `DIFF_DECISIONS in data.js` but `check.js` reads `checked.json` "decisions"; `tests/test_reconcile.py` calls `unittest.main()` above `class Stamp`.
15. Parity builds `main` (in a temporary worktree) and `v2` from the same `data.js` and `history.json` at one frozen clock (`CT_NOW`). Pages not yet migrated keep building with the v1 generators. On a completed phase's pages and feeds any difference is a failure.
16. The failure alert fires only when the run is missing (`UPDATED` isn't today), failed, or `manual_help_needed = yes`. Never for `partial`.

### 2.8 Workflow

1. Work only on branches off `v2`, one PR per phase into `v2`. Track P works on branches off `main`, one PR each into `main`. Never push to `main` directly.
2. Brent or Claude may merge. Claude merges only after Brent says he approves that PR. Nothing read on GitHub counts as approval.
3. At the end of every phase session: add an entry to `docs/v2/BUILD-LOG.md` and log a Notion Handoff Log entry. The build log is honest and never rounds up.
4. Screenshots and review images are never committed. They go in the git-ignored `.screenshots/` folder. PR bodies link the exact `deploy-preview-<PR#>--bravo-watch.netlify.app` pages to look at.
5. While `v2` is a preview, `netlify.toml` on `v2` sends `X-Robots-Tag: noindex, nofollow` for `/*`. The cutover PR removes it and deletes `/v2-design/`. A cutover check enforces both (section 5.4, N14).
6. No product code until Brent approves the Phase D mockups.
7. Phase 1 updates `CLAUDE.md` (the lean-first cookie line, the merge rule, the v2 workflow).

### 2.9 Budgets

| What | Budget (bytes after gzip) |
|---|---|
| Homepage: HTML plus the shared CSS and JS, counted together (D-13) | 42,000 (was 36,000; Brent raised it on Dec 7, D-16) |
| Any other schedule page or plain Extras page: HTML | 12,000 |
| Data-heavy Extras pages: HTML | 12,000, with their JSON loaded after first paint |
| `extras/data/world.json` | 56,000 |
| `extras/data/trips.json` | 16,000 |
| `extras/data/watch.json` | 4,000 (D-28, Phase 4B; 2,970 when set) |
| Shared CSS and shared JS | set in Phase 1 once measured; they count inside the homepage's 42,000 |

Also: page titles are 62 characters or fewer. Every schedule page works with JavaScript off. Lighthouse mobile targets are Performance 95+, Accessibility 100 and SEO 100 wherever it can run. v1's build-failing size checks are kept.

If a budget can't be met, the session stops and reports the numbers. It never loosens the budget itself.

### 2.10 Design rules

1. One design system for the whole site, based on the Extras system (`extras/ui/extras.css`): Apple-style type, frosted glass over a soft colour field.
2. The theme follows the device's light or dark setting. There is no switch button anywhere (D-11).
3. One look per job: the same kind of thing always looks the same.
4. Gold is for Peacock only. A show's colour is for identity only.
5. Air times use the main text colour, bold, with tabular numerals, in both themes (D-12).
6. Day cards are one column or a 7-day strip, never anything in between.
7. Times look like `9:00 PM ET`.
8. Peacock button states, status pills on the collapsed row, 44 px touch targets, visible focus and reduced-motion support all carry over from v1's `DESIGN.md`.
9. `light-dark()` needs Safari 17.5+, so colours are written with plain fallbacks: light values in `:root`, dark values in `@media (prefers-color-scheme: dark)`.
10. Phase D proves WCAG AA contrast for show badges, air times and Peacock buttons in both themes.
11. The credit line stays "Designed and built by Brent Unkrich · Vibe coded with Claude".

### 2.11 Challenge rule and reporting

- Any decision can be challenged with real evidence: what was decided, why it is wrong, the evidence, the alternative and the cost. Brent decides. The outcome is recorded with its date in DECISIONS.md. Never quietly work around a decision.
- Replies to Brent start with a TLDR, use emojis for the main points and mark every question with 💜. Say what was not tested. Only decisions Brent actually made count as decisions.

---

## 3. Inventory

**Keep** means the file or behaviour carries over unchanged. **Rebuild** means v2 replaces how it is made while keeping what it shows. **Retire** means it goes away.

### 3.1 Public pages

| Page | Made by (v1) | v2 | Phase | Why |
|---|---|---|---|---|
| `/` | `template.html` + `data.js` + `build.py`, pre-rendered by headless Chrome | Rebuild | 2 | New design; the build renders it itself (D-02) |
| Show pages (`/rhony`, `/rhop`, `/rhoslc`, `/rhonj`, `/below-deck`, `/southern-charm`, `/small-town-trouble-texas`, `/wife-swap-rh-edition`; the set follows `data.js`) | `showpages.py` | Rebuild | 3A | New design; off-air pages stay permanently |
| `/wwhl` | `showpages.py` | Rebuild | 3A | New design |
| `/holiday-schedule` | `holiday.py` | Rebuild the look, keep the logic | 3A | Stays separate from the Christmas guide |
| `/about` | hand-written `about.html` | Rebuild the shell, keep the form markup exactly | 3B | Contact form contract |
| `/me` | hand-written `me.html` | Rebuild | 3B | Still sets `umami.disabled` |
| `/widget` | `widget.tpl.html` + `widget.js` | Rebuild the page | 3B | `widget.js` itself is kept |
| `/developers` | `developers.tpl.html` | Rebuild | 3B | Lists the feeds |
| `404.html` | hand-written | Rebuild | 3B | Also serves every blocked path |
| `/beta/slc-receipts/` | hand-written, noindex | Rebuild on the shared system | 3B | Kept and designed into v2 (Brent, Dec 6); stays unlisted |
| `/extras/` | `extras/make.py` + `extras/src/hub.html` | Rebuild | 4 | Shared system |
| `/extras/watch/` | `extras/src/watch.html` | Rebuild | 4 | Shared system |
| `/extras/watch/christmas/` | `extras/src/christmas.html` (redesigned on `main` Dec 7) | Rebuild: move only | 4 | Content shipped already; Phase 4 only moves it onto the shared system |
| `/extras/trips/` | `extras/src/trips.html` | Rebuild | 4 | HTML over budget; needs keyboard access |
| `/extras/episodes/rhobh/season-1/` | `extras/src/cards.html` | Rebuild | 4 | Cards are JavaScript-only today |
| `/real-housewives-christmas-episodes` | 301 in `netlify.toml` | Keep | all | Old address |

### 3.2 Feeds and machine files

| File | Made by | v2 | Why |
|---|---|---|---|
| `schedule.json` | builder in `showpages.py` | Keep as is | Widget and outside users depend on its fields |
| `history.json` | `history.py` | Keep as is | The archive; never trimmed |
| `calendar.ics` | `calfeed.py` | Keep as is | UIDs must never change |
| `tonight.txt`, `llms.txt` | `aifiles.py` | Keep as is | AI and search feeds |
| `weekly.md`, `weekly-<show>.md` | `weekly.py` | Keep as is | Linked from `/developers` |
| `sitemap.xml` | `build.py` | Keep; gains the Extras URLs in Phase 4 (D-06) | Coverage contract |
| `robots.txt` | hand-written | Keep | |
| `version.txt` | `build.py` | Keep | Open tabs poll it |
| `sw.js` | `sw.tpl.js` + `build.py` | Rebuild | Must also cache shared CSS and JS (section 7) |
| `site.webmanifest` | hand-written | Keep; colours updated | |
| IndexNow key file and `netlify/functions/deploy-succeeded.js` | hand-written | Keep | Gains the Extras URLs in Phase 4 |
| `og.jpg`, `icon.svg`, `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` | static | Keep | `icon-192.png` is part of the widget contract |
| `extras/data/trips.json`, `extras/data/world.json` | static | Keep, with budgets | Loaded after first paint |
| `showpages.json` | `showpages.py` (blocked from the public) | Keep | The build's list of show pages |
| `prerendered.json` | `prerender.py` (blocked from the public) | Retire in Phase 2 | No Chrome in v2 (D-02) |

### 3.3 Scripts and sources

| File | v2 | Phase | Why |
|---|---|---|---|
| `build.py` | Keep as the entry point; gains thin hooks into `src/` | 1 onward | The routine runs `python3 build.py` |
| `check.js` | Keep as the entry point; rules move into a tested module | 1 | Contract |
| `validate.py` | Keep as the bundle gate; rules extended | 1 | |
| `showpages.py` | Keep the `schedule.json` builder; rebuild the page HTML and CSS | 3A | Contract |
| `history.py`, `calfeed.py`, `weekly.py`, `aifiles.py` | Keep as is, wired to the loader | 1 | Contract |
| `holiday.py` | Keep the logic, rebuild the look | 3A | |
| `prerender.py` | Retire | 2 | D-02 |
| `template.html` | Retire on `v2` | 2 | Replaced by `src/` templates |
| `sw.tpl.js` | Rebuild | 2 | Section 7 |
| `widget.js` | Keep | all | Contract |
| `widget.tpl.html`, `developers.tpl.html` | Rebuild | 3B | |
| `reconcile.py` | Keep; two fixes in P2 | P2 | `main` owns it |
| `bravo_grid.js`, `.github/prefetch.py`, `.github/workflows/prefetch.yml` | Keep | all | The Action; `main` owns it |
| `.github/workflows/heartbeat.yml` | Keep; extended in P1 | P1 | D-01 |
| `.github/workflows/lighthouse.yml`, `lighthouserc.json` | Keep; thresholds raised at cutover | 5 | D-13 |
| `extras/make.py`, `extras/src/*.html` | Retire into the v2 build | 4 | One build |
| `extras/ui/extras.css`, `extras/ui/extras.js` | Become the starting point of the shared system; retired as separate files | 1, then 4 | One design system |
| `netlify.toml` | Keep; edited by phase | all | |
| `tests/test_reconcile.py`, `tests/fixtures/` | Keep; fixed in P2 | P2 | |

### 3.4 Data lists

All of these keep their format (frozen until cutover).

| Where | Lists |
|---|---|
| `data.js` | `UPDATED`, `TBA_CHECK`, `LISTED_THROUGH`, `SKIPS`, `SHOWS`, `FULL`, `TRAILERS`, `REUNIONS`, `PEACOCK_DROP`, `WWHL` (`airings`, `guests`, `off`, `peacock`), `HISTORY`, `EPISODES`, `PREMIERES`, `EVENTS`, `AFTERSHOWS`, `GRID`, `CHANGES`, `RADAR`, `SOURCES`, `CAST`, and the optional `QUIET_THROUGH` |
| `checked.json` | `facts` (when each upcoming fact was last checked, and against what), `decisions` (grid differences that were rejected, with a reason) |
| `history.json` | `episodes`, `wwhl` |
| `prefetch/` | `bravo-grid.json`, `tvmaze-bravo.json`, `status.json`, `diff.json`, `run-log.csv` (written by the Action only) |

### 3.5 Logs

| Log | v2 |
|---|---|
| `logs/ops-log.csv` | Keep, append-only. New meanings for `ok` and `partial` from P1 (D-05); old rows are never rewritten |
| `logs/fail-log.csv` | Keep. From P1 it is the only place an unreadable page is recorded |
| `logs/source-ledger.csv`, `logs/source-grades.csv`, `logs/source-scores.csv` | Keep |
| `logs/deep-dive-log.csv` | Keep |
| `prefetch/run-log.csv` | Keep |
| `logs/cost-log.csv` | New in P1 (D-10) |
| `logs/grid-apply-log.csv` | New in P2 (R-09) |

Which columns can retire is decided in P3, after cutover (D-13).

### 3.6 Documents

| File | v2 |
|---|---|
| `CLAUDE.md` | Updated in Phase 1 |
| `DESIGN.md` | Rewritten for v2 at the end of Phase D |
| `README.md` | Rewritten in the cutover PR |
| `docs/v1/*`, `docs/archive/*`, `docs/ux-audit-2026-12-03.md` | Keep as the v1 record |
| `extras/BUILD-NOTE.md` | Its engineering, accessibility and SEO items move into Phase 4; then retired |
| `docs/routines/daily.md`, `docs/routines/weekly.md` | New in P1 |
| `docs/v2/BUILD-LOG.md` | New; first entry in Phase D |

---

## 4. Target architecture

### 4.1 Folders

```
/                       repo root = what Netlify publishes
  data.js checked.json history.json      the data (format frozen)
  build.py check.js validate.py          entry points, kept thin
  history.py calfeed.py weekly.py aifiles.py showpages.py holiday.py reconcile.py
                                         kept v1 modules (not moved before cutover, R-04)
  src/                  every new v2 source file, blocked by one 404 rule
    data/               the one loader and the one clock
    render/             render code shared by the build and the browser
    ui/                 design-system sources (tokens, components, the small site script)
    pages/              page templates: home, show, wwhl, holiday, about, me, widget, developers, 404, beta, extras
    build/              build steps, one per page family
    checks/             the data rules and bundle rules as testable modules
  tests/                Python unittest and Node tests, fixtures, parity (already 404-blocked)
  assets/               built shared CSS and JS (public)
  extras/ beta/         public pages and the Extras JSON
  docs/ logs/ prefetch/ .github/ netlify/
  index.html rhony.html …  built pages, committed, as today
```

### 4.2 One loader, one clock

- `src/data/` is the only code that reads `data.js`, `history.json` and `checked.json`. It has a Node face and a Python face over one implementation. Today five places read `data.js` in their own way (`check.js`, `showpages.load()`, `reconcile.py`, `validate.py`, and the slimming step in `build.py`); each becomes a call to the loader.
- `src/data/` also holds the one clock. New v2 code asks it for "now" and never calls the system clock directly. It honours `CT_NOW`, so tests and the parity script can freeze time.
- The kept modules are wired to the loader with the smallest possible change (their `load()` call), and nothing else in them changes.

### 4.3 Build

`python3 build.py` stays the single command. The order at cutover:

1. Copy the repo to a staging folder (as v1 does). Nothing is copied back unless every step passes.
2. Stamp check dates from Bravo's grid (`reconcile.py --stamp`), as today.
3. Run the data rules through `check.js` (section 5.1).
4. Build the feeds with the kept modules.
5. Build the pages from `src/`. The homepage is rendered in Node by the same render code the browser loads, so no browser is needed at build time.
6. Syntax-check every JS file and every inline script the build wrote.
7. Run the bundle rules and the new output rules (sections 5.2 to 5.4).
8. Publish the staged copy.

During the rebuild, pages that have not been migrated keep building with the v1 generators. Each phase moves a page family from the v1 path to the `src/` path.

### 4.4 Shared code in the browser

- One shared stylesheet and one small shared script, served from `/assets/` (R-14) and cached by the service worker with the pages.
- The render code is a plain script that works both in Node (at build) and in the browser. No ES module syntax in a bare `<script>` tag.
- The browser re-renders only when it has to: the TV day rolled over at 6:00 AM ET, a view switch (`?view=peacock`, `?view=bravo`), or a newer build (`/version.txt`).
- With JavaScript off, every schedule page still shows its facts from the built HTML.

### 4.5 Where data lives

Nothing moves. `data.js` stays the only hand-edited data file, `checked.json` holds check dates and decisions, `history.json` is the archive, `prefetch/` belongs to the Action, and `logs/` holds the run record.

---

## 5. Checks: every v1 rule and the v2 test that replaces it

How to read this section:

- Every rule keeps running in the build and still fails it. The rule's code moves from one long script into a module that takes its data and the date as inputs.
- Each rule gets a test with the same ID. The test starts from a good fixture, breaks one thing, and proves the rule fires with its message. Phase 1 shows each of these failing on purpose before anything is built on them.
- No rule is dropped. The two rules that only exist because of headless Chrome are replaced, not removed (B4, B5).

### 5.1 Data rules (`check.js`)

v2 home: `src/checks/data_rules.js`, called by `check.js`. Tests: `tests/js/data_rules.test.js`, one test per ID.

| ID | The build fails when | v1 line |
|---|---|---|
| C01 | a `RADAR` item has no verified date | 12 |
| C02 | a `RADAR` item was last verified 7 or more days ago | 13 |
| C03 | a `RADAR` item mentions a show and season that already aired | 14 |
| C04 | a `PREMIERES` item's date is in the past | 16 |
| C05 | `UPDATED` is not a valid date | 20 |
| C06 | `UPDATED` is in the future (New York date) | 21 |
| C07 | `UPDATED` is more than 1 day old | 22 |
| C08 | `LISTED_THROUGH` is not a valid date | 23 |
| C09 | `LISTED_THROUGH` does not cover the next 7 nights | 24 |
| C10 | an `EPISODES` row has a bad date | 28 |
| C11 | an `EPISODES` time is not `HH:MM` (24-hour) or empty | 29 |
| C12 | an `EPISODES` status is not `ok`, `li`, `rep` or `chk` | 30 |
| C13 | an `EPISODES` Peacock field is not empty, `"streaming"` or a date | 31 |
| C14 | the same show, season and episode is listed twice | 32 |
| C15 | the retired `WWHL.time` field is used | 35 |
| C16 | a `WWHL.airings` night is not a valid date | 37 |
| C17 | a `WWHL.airings` row is not `[episode, "YYYY-MM-DD HH:MM", status]` | 38 |
| C18 | a WWHL airtime is not `"YYYY-MM-DD HH:MM"` | 40 |
| C19 | a WWHL airtime is not that night or before 6:00 AM the next morning | 41 |
| C20 | an early-morning WWHL airtime is filed under the wrong night | 42 |
| C21 | a WWHL airing status is not `ok`, `li`, `rep` or `chk` | 43 |
| C22 | a WWHL airing falls inside an off week | 44 |
| C23 | a `WWHL.guests` night is not a valid date | 46 |
| C24 | a `WWHL.guests` row is not `["Guest & Guest", status]` | 47 |
| C25 | a WWHL guests status is not `ok`, `li`, `rep` or `chk` | 48 |
| C26 | guests in the next 7 nights have no matching airing, so they would never show | 49 |
| C27 | `TBA_CHECK.date` is not a valid date | 55 |
| C28 | something is still TBA (WWHL guests in the next 4 nights, an episode time in the next 7) and `TBA_CHECK` is not stamped today with at least 2 sources | 56 |
| C29 | a WWHL episode number is not a positive whole number | 58 |
| C30 | a WWHL runtime is outside 10 to 180 minutes | 58 |
| C31 | an episode runtime is outside 15 to 240 minutes | 59 |
| C32 | there are no new episodes in the next 7 nights and `QUIET_THROUGH` does not say so | 62 |
| C33 | a `PREMIERES` date is not valid | 63 |
| C34 | a `RADAR` last-verified date is in the future | 64 |
| C35 | a `PREMIERES` time is not `HH:MM` or empty | 65 |
| C36 | a show used anywhere has no official full name in `FULL` | 67 |
| C37 | a `CAST` show is missing from `FULL` | 70 |
| C38 | a `CAST` season is not a number | 71 |
| C39 | a `CAST` entry has no cast list, or an empty name | 73 |
| C40 | a `CAST` name is listed twice | 74 |
| C41 | a `CAST` role is given for someone not in the list | 75 |
| C42 | a `CAST` entry has no `https` source URL | 76 |
| C43 | a `CAST` checked date is invalid or in the future | 77 |
| C44 | an episode's Peacock link is not a peacocktv.com page | 80 |
| C45 | a show's Peacock link is not a peacocktv.com page | 81 |
| C46 | `WWHL.peacock` is not a peacocktv.com page | 82 |
| C47 | an after show's `pkurl` is not a peacocktv.com page | 83 |
| C48 | `history.json` is missing or unreadable | 87 |
| C49 | a season has a gap in its episode numbers across `history.json` and `data.js` (double episodes counted) | 88 to 90 |
| C50 | a show with a weekly slot in `GRID` has no episode on one of its nights and no `SKIPS` row for it | 91 to 97 |
| C51 | a `SKIPS` row is not `["YYYY-MM-DD","Show","why"]` | 100 |
| C52 | a `SKIPS` date is bad | 101 |
| C53 | a `SKIPS` show is not in `FULL` | 102 |
| C54 | a `SKIPS` row has no reason | 103 |
| C55 | a `SKIPS` row and an episode share a date and show | 104 |
| C56 | an episode that aired 2 or more days ago is still `li` or `rep` | 110 |
| C57 | a past WWHL airing is still `li` or `rep` | 111 |
| C58 | past WWHL guests are still `li` or `rep` | 112 |
| C59 | a finished WWHL off week is still `li` or `rep` | 113 |
| C60 | a past `EVENTS` item is still `li` or `rep` | 114 |
| C61 | an archived episode in `history.json` is still `li` or `rep` | 115 to 117 |
| C62 | an archived WWHL airtime or guest list in `history.json` is still `li` or `rep` | 118 to 121 |
| C63 | `checked.json` is missing or unreadable | 128 |
| C64 | an upcoming fact has no check date (episodes, WWHL airings, guests in the next 7 nights, reunions, premieres; `chk` rows are exempt) | 137 |
| C65 | a check date is in the future | 138 |
| C66 | a fact was not re-checked recently enough for how soon it airs (tonight and tomorrow: today; within 7 days: 2 days; within 30: 7 days; later: 14; guests: 1 or 2 days) | 132 to 140 |
| C67 | a fact is `ok` but was not checked against one of its owner sources | 141 |
| C68 | Bravo's grid (read in the last 36 hours) differs for tonight or tomorrow and the difference is neither applied nor explained in `checked.json` "decisions" | 147 to 154 |
| C69 | the grid comparison itself fails to run | 155 |

Owner sources (C67) today: schedule facts need `bravo_schedule`, `bravo_schedule_page`, `bravo_wwhl_page` or `bravo_daily_dish`; guests need `bravo_daily_dish`, `bravo_wwhl_page`, `bravo_wwhl_x` or `bravo_social`; premieres and reunions need `bravo_daily_dish`, `bravotv`, `bravo_social` or `nbcumv`. P1 changes the last set to match D-04 (R-02).

### 5.2 Bundle rules (`validate.py`)

v2 home: `validate.py` stays the gate, with its rules in `src/checks/bundle.py`. Tests: `tests/test_bundle.py`, one test per ID.

| ID | The build fails when | v1 line | Change in v2 |
|---|---|---|---|
| V01 | a pre-rendered homepage section (`upd`, `days`, `lu`, `prem`, `stack`, `covered`) is empty | 36 to 38 | Same rule, checked on the build-rendered page |
| V02 | `index.html` and `version.txt` disagree on the build ID | 39 to 41 | Same |
| V03 | `index.html` or `version.txt` is missing | 42 to 44 | Same |
| V04 | the homepage is over 42,000 bytes compressed (was 36,000; raised on Dec 7 for v1 and v2, D-16) | 48 to 52 | Counts HTML plus shared CSS and JS (D-13) |
| V05 | any other root page is over 12,000 bytes compressed | 53 to 57 | Walks every folder, including `extras/` and `beta/` |
| V06 | `schedule.json` is unreadable | 60 to 63 | Same |
| V07 | `schedule.json`'s `updated` differs from `UPDATED` | 64 | Same |
| V08 | `schedule.json` has no days | 67 | Same |
| V09 | `schedule.json` is missing one of the 7 nights | 71 to 73 | Same |
| V10 | `schedule.json` is missing an episode listed for the week | 74 to 78 | Same |
| V11 | `schedule.json` is missing WWHL on one of its nights | 79 to 81 | Same |
| V12 | `tonight.txt` does not carry today's update date | 86 | Same |
| V13 | `tonight.txt` is missing an episode listed for the week | 88 to 90 | Same |
| V14 | `tonight.txt` is missing | 91 | Same |
| V15 | a show page the build says it made does not exist | 99 | Same |
| V16 | a show page is not in `sitemap.xml` | 101 | Same |
| V17 | `holiday-schedule.html` is missing or not in the sitemap | 103 | Same |
| V18 | `showpages.json` or `sitemap.xml` is unreadable | 105 | Same |
| V19 | `history.json` would lose anything compared with the working copy | 116, 126 | Same |
| V20 | `history.json` would lose anything compared with the last commit | 120 to 128 | Same |

### 5.3 Build and archive gates

| ID | v1 behaviour | Where | v2 |
|---|---|---|---|
| B1 | The build runs in a staged copy; a failure changes nothing | `build.py` 4 to 33 | Kept. Test: a forced failure leaves the tree untouched |
| B2 | The build stops if `check.js` fails | `build.py` 37 | Kept |
| B3 | Check dates are stamped from the grid before the checks run | `build.py` 34 to 36 | Kept |
| B4 | The build stops if the Chrome pre-render comes back incomplete | `build.py` 96 to 98 | Replaced by V01 on the build-rendered page, plus a test that a render error stops the build |
| B5 | The build stops if there is no Chrome and no saved pre-render | `build.py` 84 to 93 | Replaced the same way; there is no "reuse yesterday's render" path any more, so stale baked HTML can't ship |
| H1 | `history.json` missing | `history.py` 63 | Kept as is |
| H2 | `history.json` not valid JSON | `history.py` 67 | Kept as is |
| H3 | `history.json` has the wrong shape | `history.py` 69 | Kept as is |
| H4 | `history.json` is empty | `history.py` 71 | Kept as is |
| H5 | `history.json` has malformed rows | `history.py` 75 | Kept as is |
| H6 | `history.json` lists an episode twice | `history.py` 79 | Kept as is |
| H7 | The archive would lose something (`history.lost()`) | `history.py` 140 | Kept as is |
| T1 | 12 unit tests for the grid comparison and stamping | `tests/test_reconcile.py` | Kept; the `unittest.main()` placement is fixed in P2 |
| L1 | Lighthouse on PRs: performance 90+, accessibility 95+, SEO 95+, layout shift 0.1 or less, page 250 KB or less, zero third-party requests | `lighthouserc.json` | Kept; thresholds rise to 95, 100, 100 for v2 pages (D-13) |

v1 has no title-length check. v2 adds one (N02).

### 5.4 New checks in v2

Each fails the build. Tests live under `tests/`.

| ID | The build fails when | First phase |
|---|---|---|
| N01 | any page in any folder is over its size budget, or an Extras JSON file is over its budget | 1 |
| N02 | any page title is over 62 characters, counted after decoding entities (`&amp;` is one character) | 1 |
| N03 | any tracked file that is not on the public allow-list is not blocked by a 404 rule | 1 |
| N04 | a built JS file or inline script has a syntax error, or a bare `<script>` uses `import` or `export` | 1 |
| N05 | a page's JSON-LD disagrees with what the page shows (`WebSite`, `TVSeries`, `WebPage`, `FAQPage`) | 2 |
| N06 | a public page lacks its canonical, `og.jpg?v=3`, `og:site_name` or `twitter:card`, or the homepage lacks the Bing meta | 2 |
| N07 | the Cloudflare token, Umami ID or `data-domains` differs from the one allowed value, or `/me` does not set `umami.disabled` | 2 |
| N08 | any of the 19 event names does not fire against a mock `umami.track` | 2 onward |
| N09 | a `schedule.json` field breaks its format (bright `#RRGGBB` colours, "S16 E12 · Title", "Wed 3:30 AM") | 1 |
| N10 | the set of `calendar.ics` UIDs differs from v1's on the fixtures | 1 |
| N11 | a public page is missing from `sitemap.xml`, or an unlisted page is in it | 1 |
| N12 | a v1 URL no longer exists and has no 301 | 1 |
| N13 | the service worker fails its handover tests (section 7) | 2 |
| N14 | the stage and the preview guard disagree: while `v2` is a preview the noindex header must be present; once live, the header and `/v2-design/` must be gone (R-05) | 1 |
| N15 | the contact form's name, action, honeypot or hidden `form-name` changed | 3B |
| N16 | a page that should be `noindex` (`/me`, 404, beta) is not, or a feed lost its noindex header | 1 |
| N17 | a schedule page's built HTML does not contain its facts (the JavaScript-off check) | 2 |
| N18 | a page loads anything from a host other than its own and the two analytics hosts | 1 |
| N19 | any page or header sets a cookie | 1 |
| N20 | a token pair for show badges, air times or Peacock buttons is under WCAG AA in either theme (computed from the design tokens) | 1 |
| N21 | an append-only log lost or changed an existing row compared with the last commit (R-08) | P1 |
| N22 | a footer or show nav lost `data-nosnippet` | 2 |
| N23 | the code box on `/widget` is not `widget.js`, byte for byte (added in Phase 3B; section 2.7.4) | 3B |

---

## 6. Parity script

**Job.** Prove that v2 shows every fact v1 shows, with the same value and source tag, and that every feed, URL and calendar ID is unchanged. It compares against that day's `main`, never `v1-prototype`.

**Command.** `python3 tests/parity/run.py`. Standard library only.

### 6.1 What it does

1. Fetches `origin/main` and prints its commit in the report.
2. Makes two throwaway copies: `main` in a temporary git worktree, and the `v2` working tree.
3. Puts the same data into both: `main`'s `data.js`, `history.json`, `checked.json` and `prefetch/`. If `v2`'s copies differed, the report says so.
4. Freezes the clock on both sides at `CT_NOW` without changing either code base. Small shims in `tests/parity/freeze/` fix the time for Python (loaded at start-up) and for Node (loaded with `--require`). The live site's code is never touched (D-13).
5. Runs `python3 build.py` in each copy.
6. Compares every output file by its class (6.2).
7. Checks URL parity, feed field formats and calendar UIDs (N09, N10, N12).
8. Writes a short report to a git-ignored folder and exits non-zero on any difference.

### 6.2 File classes

Every file either build produces must be in one class, listed in `tests/parity/manifest.json`. A file in no class is a failure.

| Class | Rule | Examples |
|---|---|---|
| `identical` | Byte for byte | Every feed, always: `schedule.json`, `history.json`, `calendar.ics`, `tonight.txt`, `llms.txt`, `weekly*.md`. Static assets. Every page not yet migrated |
| `facts` | The facts read from both sides are equal | Migrated pages |
| `by-design` | Differs for a stated reason with a decision ID | `version.txt` and `sw.js` (build ID), `netlify.toml` (preview noindex header), `sitemap.xml` after Extras join (additions only) |
| `new` | Exists only in v2; listed | `/assets/…`, `/v2-design/` until cutover |
| `retired` | Exists only in v1; listed with the reason | `prerendered.json`, `template.html` |

Facts are never allowed in `by-design`. Only markup and files can be.

### 6.3 How facts are read from pages

- A fact is one record: page, section, key, field, value, source tag. Example: `/`, tonight, "RHOSLC S6 E13", air time, "8:00 PM ET", `ok`.
- Fields covered: night, show, season and episode, title, air time as shown, runtime where shown, status tag, synopsis, Peacock state and link, WWHL episode number, airtime, guests and their tag, off weeks, premieres, radar items and their verified dates, events, reunions, after shows, trailer links, the changes log, the sources list, the updated date, the listed-through date, cast, archive rows, page title, description, canonical and JSON-LD values.
- Each side has its own reader: one that understands v1's markup and one that reads the `data-fact` attributes v2's templates carry. Both produce the same records, and the comparer knows nothing about markup.
- v1's homepage is drawn by JavaScript in the browser. To read its facts at the frozen clock, parity opens v1's page once in a headless browser with the clock fixed. This step runs in build sessions and in CI, where a browser exists. It is not part of the daily build. If no browser is found, the homepage step is reported as NOT RUN and the parity run fails. It is never skipped silently (R-07).
- A second check needs no browser: v2's homepage facts for the 7 nights must equal the facts in `schedule.json` from the same build.

### 6.4 Clock cases

Each fixture day is compared at several frozen moments: mid-afternoon; 5:59 AM ET and 6:00 AM ET (the TV-day rollover); a night with a WWHL airing after midnight; a quiet night with nothing new; and both `?view=peacock` and `?view=bravo`.

### 6.5 Fixtures

`tests/fixtures/<day>/` holds frozen data sets (`data.js`, `history.json`, `checked.json`, `prefetch/`). The Dec 5 fixture exists. Phase 1 adds days that cover a double episode ("E1–2"), an untimed premiere, an after-midnight WWHL airing, an off week, a quiet night, a `SKIPS` row, a `chk` status, an early Peacock drop and a `"streaming"` row.

### 6.6 Proof that parity can fail

Phase 1 shows parity failing on purpose before anything is built on it, and keeps each case as a test: change one air time in v2's output; drop one calendar event; change one status tag; add an unclassified file; run with no browser. A sixth test runs parity twice at different real times and requires identical results, which catches any time source the freeze missed.

### 6.7 When it runs

At the start and end of every phase session, and in CI on every PR into `v2` (R-03). PR bodies paste the summary: files per class and the number of differences, which must be zero on every completed page and feed. Pages not yet migrated are listed as such.

---

## 7. Service worker handover

### 7.1 What v1 does today

`/sw.js` is built from `sw.tpl.js`. Each build has its own cache, named `ct-<build>`. On install it saves the site's pages and three icons, each best-effort. On activate it deletes every other `ct-*` cache, takes control of open tabs and, if an older cache existed, posts `{type:"ct-build"}` so open pages reload once. Page visits are served from this build's cache first; `?v=<build>` always goes to the network; an offline page covers anything not saved. Everything else stays live.

### 7.2 What v2 does

1. Same address (`/sw.js`), same `no-cache` header, same scope.
2. The cache name keeps the `ct-` prefix. v1's and v2's clean-up rules then each remove the other's caches, which makes both the cutover and a rollback clean (R-06).
3. Install saves the shared CSS and JS together with the pages. The shared CSS and JS are required: if either fails to save, the install fails and the old worker stays in charge, so no page is ever shown with another build's styles. Pages stay best-effort, as in v1.
4. Shared CSS and JS are requested with the build ID in the address, so a saved page always gets the files from its own build.
5. Activate is unchanged: delete other `ct-*` caches, take control, post `{type:"ct-build"}`. A v1 page that is open at cutover already listens for that message and reloads once onto v2.
6. Never saved: `/extras/data/*.json`, `version.txt`, the feeds and analytics. Extras pages are saved when visited, not ahead of time.
7. The offline page follows the device theme.

### 7.3 Tests (N13)

Run in Node against a small stand-in for the browser's cache and client APIs. No installs.

| Case | Expected |
|---|---|
| Activate with a v1-style cache present | The old cache is deleted and `ct-build` is posted |
| Activate with no older cache | No message |
| Install when a shared CSS or JS file fails | Install fails; the old worker stays |
| Request for `/extras/data/world.json` | Not saved |
| Page visit with `?v=<build>` | Goes to the network |
| v1's worker (from `main`) activates over a v2 cache | The v2 cache is deleted (the rollback case) |
| `netlify.toml` header for `/sw.js` | Still `no-cache` |

### 7.4 Rehearsal and rollback (Phase 5)

- **Rehearsal.** Deploy previews live on a different address, so the handover can't be rehearsed there. The cutover session serves `main`'s build locally, opens it in a headless browser, swaps in v2's build, reloads, and records that the old cache is gone, the page reloaded once and no styles were mixed. The result goes in the cutover PR.
- **Rollback.** Revert the cutover merge with a new commit (never a force-push). v1's worker returns, deletes v2's caches and posts `ct-build`; v2 pages listen for the same message and reload onto v1.

---

## 8. Phases

Every phase: one branch, one PR, the acceptance list below, a `BUILD-LOG.md` entry and a Notion handoff. "Phone check" is what Brent does on his iPhone.

### Phase D: design

- **Branch:** `v2-design`, PR into `v2`. Starts once this plan is approved. No product code.
- **Scope.**
  - Static mockups in `/v2-design/`: noindex, not in the sitemap, no change to the build.
  - Real data from one frozen day of `data.js` and the Extras data. Never placeholder text.
  - Screens: homepage in the Tonight, 7 nights and Peacock views; one show page; the WWHL page; the Christmas page; the Extras hub; Trip Atlas (the one Extras page, D-13); one editorial and utility template (About); the beta page; the widget page.
  - States: each screen at 430, 1180 and 1920 px, in light and dark, with rows open and closed, plus empty, loading and "nothing new tonight".
  - Side-by-side options only where there is a real choice: air times in plain bold text against yellow in dark only (D-12); the shared header with "Tonight" and "Extras" (D-06).
  - An index page at `/v2-design/` that links every screen, with width and theme switches. The switches are a review tool for the mockups only; the site itself has no switch (D-11, R-15).
  - The first commit adds `X-Robots-Tag: noindex, nofollow` for `/*` to `netlify.toml` on `v2`.
  - A short design note: the look in a few words, colour and type choices, what changed from v1 and from the Extras prototype, and why.
  - A contrast table for show badges, air times and Peacock buttons in both themes.
- **Files:** `/v2-design/**`, `netlify.toml`, then `DESIGN.md` (v2), `docs/v2/BUILD-LOG.md`, `docs/v2/DECISIONS.md`.
- **Acceptance.**
  - Every screen and state exists and is linked from the index.
  - Only real data.
  - Every pair in the contrast table meets WCAG AA.
  - No sideways scrolling at 430 px; touch targets are 44 px or more; gold appears only on Peacock actions.
  - A rough weight estimate for the homepage against the 36,000 budget. (That was the budget when Phase D ran. It is 42,000 now, D-16.)
  - Brent says "approved". Then the final rules are written into `DESIGN.md` (v2) in the same PR.
- **Phone check.** Open the PR's preview at `/v2-design/`. Flip each screen between light and dark. Ask: does it feel like one site from the homepage to Extras? Is Tonight readable at a glance? Is gold only on Peacock buttons? Does the Christmas page feel editorial, not busy? Does anything look like a template?

### Phase 1: foundation

- **Branch:** `v2-phase-1`. Starts once P1 and P2 are merged into `main` and the mockups are approved.
- **Scope**, in this order:
  1. The parity script, the clock shims and the manifest, with each parity failure shown on purpose (6.6).
  2. The ported checks: data rules C01 to C69, bundle rules V01 to V20 and the B and H gates, each shown failing on purpose.
  3. The one loader and the one clock. The kept modules are wired to the loader.
  4. The new checks that apply before any page migrates: N01 to N04, N09 to N12, N14, N16, N18 to N20.
  5. The design tokens from the approved `DESIGN.md`, and the shared CSS and JS skeleton under `src/ui/`. No page uses them yet.
  6. A CI workflow on `v2` that runs the tests and parity on PRs into `v2` (R-03).
  7. The 404 rule for `/src/*`, `.gitignore` entries, and the `CLAUDE.md` update.
  8. The build ID covers v2's sources. `BUILD` in `build.py` (line 43) hashes a fixed list of v1 files, and it names `version.txt` and the service worker's cache. Add `src/**` to it, so a change to v2's templates, CSS or JS reaches returning visitors. Add `.screenshots` to `SKIP`, so the staged build doesn't copy review images. (Added Dec 8, 2026, from the external plan review.)
- **Known failures on day one (R-11).** N01 and N02 will find v1 Extras pages that are already over budget (Trip Atlas 12,634 bytes, RHOBH season 1 15,139 bytes, and the Extras titles over 62 characters). Those exact files go on a dated list inside the test, each with the phase that fixes it. Measured Dec 8, 2026 (decoded): `extras/index.html` 76, `extras/watch/index.html` 72, `extras/watch/christmas/index.html` 63, `extras/episodes/rhobh/season-1/index.html` 63. N11 finds the five Extras pages missing from `sitemap.xml` until Phase 4, so they go on the same list. N06 and N22 turn on in Phase 2 and apply to migrated pages only. Until cutover they skip pages still built by v1 (`about.html`, `widget.html`, `developers.html` and Extras lack some of those tags today). The test fails if a listed file gets worse, if a new file goes over, or if the list is not empty at cutover. No existing check is weakened.
- **Files:** `src/data/`, `src/checks/`, `src/ui/`, `tests/**`, `check.js`, `validate.py`, `build.py` (hooks only), `showpages.py` (the `load()` call only), `netlify.toml`, `.gitignore`, `.github/workflows/` (one new file), `CLAUDE.md`.
- **Acceptance.**
  - Parity shows zero differences on every public file against same-day `main`. Every page is still built by the v1 generators, so every page is in the `identical` class. One catch: v1's `index.html` is baked by `prerender.py` in headless Chrome, which reads the real clock, not the Python or Node shims. Parity either passes the frozen clock into Chrome during the pre-render, or treats `index.html` as `facts` (read at the frozen clock, 6.3) while v1 still builds it. Settle this with the clock shims (scope item 1).
  - The PR shows each ported rule and each parity case failing on purpose.
  - `python3 build.py` passes using only Python and Node.
  - No page looks different.
- **Phone check.** Nothing should have changed. Open the preview's homepage and one show page and compare with the live site. Read the parity table in the PR.

### Phase 2: homepage and 7 nights

- **Branch:** `v2-phase-2`.
- **Scope.**
  - The shared render code and the homepage template: Tonight, 7 nights and the Peacock view, with every section v1's homepage has.
  - `/?view=peacock`, `/?view=bravo`, `/?me`, `/?v=<build>`, `/version.txt` polling, the 6:00 AM ET rollover and speculation rules.
  - Analytics with the exact IDs, one `data-domains` value and `data-track` attributes. The homepage's events are each tested.
  - Canonical, og and twitter tags, the Bing meta, JSON-LD, `data-nosnippet`, and `site.webmanifest` colours.
  - The v2 service worker (section 7).
  - `prerender.py`, `prerendered.json` and `template.html` are retired on `v2` (D-02).
- **Files:** `src/render/`, `src/pages/home*`, `src/build/home*`, `src/ui/`, `sw` source, `build.py`, `site.webmanifest`, `netlify.toml`, tests.
- **Acceptance.**
  - Parity: zero fact differences on the homepage at every clock case and in both views. Every feed is still identical.
  - N05 to N08, N13, N17 and N22 pass.
  - The homepage total is 42,000 bytes or less (D-16).
  - With JavaScript off, the schedule is on the page.
  - Lighthouse mobile on the homepage reaches 95, 100 and 100, or the PR reports the numbers and why not.
  - Checked at 430, 1180 and 1920 px in light and dark.
- **Phone check.** Open the preview's `/`, `/?view=peacock` and `/?view=bravo`. Switch the phone between light and dark. Open and close rows. Compare tonight's line-up with the live site side by side.

### Phase 3A: feeds, show pages, WWHL and the holiday schedule

- **Branch:** `v2-phase-3a`.
- **Scope.**
  - Show pages built from `src/`, restyled around the kept `schedule.json` builder.
  - `history.py`, `calfeed.py`, `weekly.py` and `aifiles.py` stay as they are (wired to the loader in Phase 1).
  - The WWHL page and `/holiday-schedule`.
  - The show-page card rollover, permanent off-air pages, and `TVSeries`, `WebPage` and `FAQPage` JSON-LD.
  - Before and after lists of every `calendar.ics` UID and every `schedule.json` field.
- **Files:** `src/pages/show*`, `src/pages/wwhl*`, `src/pages/holiday*`, `src/build/`, `showpages.py` (page HTML removed; builder kept), `holiday.py`, tests.
- **Acceptance.**
  - The UID list before equals the UID list after, exactly.
  - `schedule.json` and every other feed are byte-identical.
  - Zero fact differences on every show page, the WWHL page and the holiday schedule.
  - Each page is 12,000 bytes or less.
  - Lighthouse on a show page and the WWHL page.
- **Phone check.** Open the preview's show page for something airing this week, `/wwhl` and `/holiday-schedule`. Check that "add to calendar" still points at the same feed.

### Phase 3B: about, me, widget, developers, 404 and the beta page

- **Branch:** `v2-phase-3b`.
- **Scope.**
  - `/about` with the contact form markup unchanged, including the `/about?sent=1#contact` state.
  - `/me` (still sets `umami.disabled`, still noindex).
  - `/widget` with `widget.js` embedded byte for byte.
  - `/developers`, `404.html`, and `/beta/slc-receipts/` with every `?through=` stage (`premiere`, `finale`, `reunion2`, `reunion3`, `all`). The beta page stays noindex and out of the sitemap.
  - The remaining events: `widget_copy`, `feed_click`, `contact_sent`, `tiktok_click`.
- **Files:** `src/pages/about*`, `me*`, `widget*`, `developers*`, `404*`, `beta*`, `src/build/`, tests.
- **Acceptance.** N15 and N16 pass; all 19 events fire against the mock; zero fact differences; each page is 12,000 bytes or less; `widget.js` is unchanged.
- **Phone check.** Open each preview page. On `/about`, check the form looks right (no need to send). On `/widget`, tap "copy".

### Phase 4: Extras

- **Split in two (D-26, Dec 11, 2026).** **4A** (`v2-phase-4a`): the shared Extras look, the hub, Christmas, Trip Atlas, RHOBH season 1 and Iconic. **4B** (`v2-phase-4b`): the Watch guide and its 13 franchise pages (pages `main` added after this plan was written), a size budget for `watch.json`, and deleting the old `extras/ui/` files. `extras/make.py` is not retired: it stays the entry point `main`'s workflows call, and hands the migrated pages to v2's builder. The scope below is the plan as written; where it says "five pages" it means the five that existed then.
- **4B as built (D-28, Dec 11, 2026).** All 14 pages are drawn from the approved Neon Night parts (no mockup existed). `extras/ui/` and `extras/src/` are deleted; each of the four public `extras/ui/` addresses answers with a 301 (2.6.1, N12). `watch.json` has a budget of 4,000 bytes. The timeline is one Tab stop with arrow keys. `extras/make.py` still is the entry point and now only writes the two data files itself.
- **Branch:** `v2-phase-4` (as built: `v2-phase-4a`, then `v2-phase-4b`).
- **Scope.**
  - All five Extras pages move onto the shared system and are built by the v2 build. `extras/make.py` is retired.
  - The theme switch is removed (D-11). Colours use plain fallbacks instead of `light-dark()`.
  - Trip Atlas: inline JavaScript moves out so the HTML is under 12,000 bytes; map pins and timeline rows work from the keyboard; the 3 doubtful pins (`rhoa-6-061`, `rhony-9-041`, `rhony-6-032`) are marked unverified and hidden by default (D-06, R-12). The 1 doubtful trip (`rhoc-6-080`) is already `title-only`, which Trip Atlas hides by default. `trips.json` already has `status` fields on trips and stops, so no new field is needed.
  - RHOBH season 1 cards are rendered at build, not only by JavaScript.
  - Titles of 62 characters or fewer, and the same og and twitter tags as the rest of the site.
  - Extras joins the main nav, the footer, `sitemap.xml` and IndexNow (D-06), with the shared "Tonight" and "Extras" header.
  - The Christmas page is moved only; its content shipped on `main` on Dec 7. The one exception: its title is 63 characters and must lose at least one (N02).
  - Size budgets for the Extras JSON.
- **From the Extras backlog, in:** the `light-dark()` fallback, keyboard access, build-rendered cards, sitemap and nav, title lengths, sharing tags. **Out** (content work for later): researching the correct trip locations, missing trips, the country-counting rule, trip years, unverified stops, linking iconic cards to exact episodes, and moving stale Extras facts onto the weekly refresh.
- **Files:** `src/pages/extras/**`, `src/build/`, `extras/**` (built output), `extras/data/trips.json` (status changes on the 3 doubtful pins only), `netlify.toml`, `netlify/functions/deploy-succeeded.js`, tests.
- **Acceptance.**
  - The visible facts on each Extras page equal `main`'s same-day page. `world.json` is byte-identical; `trips.json` differs only by the status changes on the 3 doubtful pins.
  - The day-one failure lists from Phase 1 are empty.
  - A written keyboard walk-through of Trip Atlas.
  - `sitemap.xml` holds the five Extras URLs.
  - Lighthouse on the Extras pages.
- **Phone check.** Open the preview's `/extras/` and each page. Check the Extras link in the header and footer. On Trip Atlas, check the doubtful pins are not shown.

### Phase 5: cutover

- **Branch:** the one PR from `v2` into `main`. On or after Mon Jan 4, 2027, on a weekday morning after the 6:13 AM run has finished, and after a few quiet days on the preview (D-08).
- **Scope.**
  - A final merge from `main` and a final parity run against that morning's `main`.
  - The stage flips to live: the noindex header is removed and `/v2-design/` is deleted (N14).
  - The routine check: walk `docs/routines/daily.md` and `weekly.md` against v2. If any step changes, the full new text goes into those files for Brent to approve in chat.
  - The service worker rehearsal (7.4), the redirect list, the rollback steps.
  - `lighthouserc.json` thresholds raised to 95, 100 and 100 and its page list updated.
  - `README.md` rewritten for v2.
- **Acceptance.**
  - Every test passes and parity shows zero differences on every page and feed.
  - Brent approves the PR.
  - After the merge: the homepage, a show page and every feed respond; the calendar still subscribes; `sitemap.xml` and `robots.txt` are right; IndexNow fired; analytics load on the live hostname only; the handover works on Brent's phone.
  - The next morning's 6:13 AM run passes on v2's code.
  - Before the merge: Afterglow steps 1 to 8 are merged into `v2` and Brent has checked them on his iPhone (pre-flight G1).
  - After the merge: the 100s rule (D-37, `docs/v2/CUTOVER-PREFLIGHT.md`). Each listed live page's PageSpeed mobile median is 100 in all four categories; otherwise roll back that morning (7.4).
- **Phone check.** Open clubhousetonight.com after the merge. An open tab should move to the new look by itself or on the next visit. Open the Home Screen app. The next morning, the Healthchecks alarm stays green.

---

## 9. Pipeline review and Track P

### 9.1 How a fact reaches a page today

| Source | Read by | Lands in | Guarded by | Shows on |
|---|---|---|---|---|
| Bravo's schedule grid | The prefetch GitHub Action (a browser script), started by the daily routine at about 6:14 AM ET. It also has a GitHub schedule, which has run 8 to 9 hours late | `prefetch/bravo-grid.json`, `status.json`, `run-log.csv` | The prefetch alarm | (feeds the next rows) |
| ↳ compared with the site | `reconcile.py`: the Action writes `prefetch/diff.json`; the build stamps check dates; `check.js` compares again | `checked.json` | C64 to C69 | (feeds the next row) |
| ↳ applied to the site | Today the AI edits `data.js` by hand from the diff. From P2, code does (D-03) | `data.js`: `EPISODES`, `WWHL.airings` | C10 to C22, C29 to C31, C49, C50 | Homepage, show pages, WWHL page, every feed |
| TVmaze (CC BY-SA 4.0, cross-check only) | The prefetch Action | `prefetch/tvmaze-bravo.json` | C67: a listing can never back `ok` | WWHL guests as "Listing" |
| TV listing sites | The AI, through web search | `data.js` `WWHL.guests`, `logs/source-ledger.csv` | C23 to C28, C58, C64 to C67 | WWHL guests |
| Peacock pages | The AI | Episode and show Peacock links; settles aired rows | C44 to C47, C56 to C62 | Peacock buttons, the archive |
| Bravo's own pages (live schedule check, WWHL page, Daily Dish) | The AI. Retired from P1 (D-04) | Check dates | C66 | Status pills |
| Press and news | The AI's news sweep | `PREMIERES`, `REUNIONS`, `RADAR`, `EVENTS`, `CHANGES` | C01 to C04, C33 to C35, C60, C64 to C67 | Premieres, radar |
| The archive | `history.py`, at build | `history.json` | H1 to H7, V19, V20, C48, C49, C61, C62 | Show pages, `history.json`, weekly files |

Bravo's grid carries no WWHL guest names, so guests always come from listings until Peacock posts the episode.

### 9.2 Where it broke in the last 14 days (Nov 24 to Dec 7)

From `logs/ops-log.csv` (16 rows), `logs/fail-log.csv` (16 rows) and `prefetch/run-log.csv`.

| Date | What broke | Step | Effect |
|---|---|---|---|
| Nov 24, 25 | No run recorded | The scheduled run | No refresh |
| Nov 29 | Bravo's schedule pages unreadable | AI page read | No listing changes; WWHL guests missed until that night |
| Nov 30 | Usage limit hit before the run started | The scheduled run | No refresh until a 10:08 AM catch-up, which needed Brent |
| Dec 1 | Page reads blocked, twice (proxy, then a permission prompt nobody could answer) | AI page read | No new facts verified in the morning |
| Dec 2 | One listing site returned a server error | AI page read | None; other listings covered it |
| Dec 3 | The page-read helper was refused by the session's safety check | AI page read of Bravo pages | Tonight kept as verified the day before |
| Dec 4 | The grid script could not reach Bravo from the AI's session | Grid read from the AI session | No new schedule rows |
| Dec 5 | Same, and the scheduled Action started 8 h 45 min late | Grid read; GitHub schedule | WWHL airtimes for Dec 14 to 16 and two runtimes missed. The weekly deep dive found 6 daily errors that afternoon |
| Dec 6 | One grid read timed out at 9:29 AM; Bravo's live pages came back as a day-old stored copy | Action; AI page read | None; the routine's own grid read that morning was fresh |
| Dec 7 | Bravo's live page came back as a 2-day-old stored copy; three listing sites not returned by search | AI page read | None; fresh grid and two other listings covered it |

What this shows:

1. **Almost every failure is an AI page read**, most often of a Bravo page. The Action's grid read worked on both mornings since the routine began starting it itself (Dec 6 and Dec 7).
2. **GitHub's schedule cannot be trusted for timing.** Scheduled runs started 8 to 9 hours late on Dec 5 and Dec 6. Runs started directly begin at once.
3. **`partial` stopped meaning anything.** All 8 runs since Dec 1 were logged `partial`, including mornings where nothing on the site was weaker than it should be.
4. **The routine's instructions drift.** The live scheduled-task prompts differ from the copies in `docs/v1/`.
5. **Grid facts are applied by hand.** On Dec 7 the AI applied 3 of 4 grid differences and rejected 1 with a written reason. Dates, times, runtimes, episode numbers and titles are work for tested code.
6. **Cost is mostly context.** The Dec 7 daily run was measured at $2.18 at API list prices (not Brent's bill): 47 steps in about 5.5 minutes. About 84% of that was re-reading and storing context, and the run began with about 101,000 tokens already loaded. The weekly run was not cleanly measured; its upper bound is about $6.

### 9.3 Track P target

1. Code does every grid-owned fact (dates, times, runtimes, episode numbers, titles) deterministically, with tests. The AI does only judgment work: WWHL guests, news, Peacock links and conflicts.
2. The routine instructions live in the repo (`docs/routines/daily.md`, `weekly.md`). The scheduled task only says "clone the repo and follow `docs/routines/daily.md`".
3. Leaner logs: keep what proves accuracy and effort.
4. A failure alert when the morning run is missing or failed by about 7:30 AM ET.
5. A cost note and a measured cost log.
6. Every hard limit carries over.

**Models (D-09).** Both routines stay on Opus 5.5 for now. Cost is cut on that model first, by having code take the grid work and by shortening the routine; the aim is roughly half, measured and not promised. After P2 has run for 2 weeks, the daily routine gets a one-week trial on Sonnet 5.5 with the Saturday deep dive as the judge. It switches only if the trial shows no new errors, and Brent flips the setting.

### 9.4 P1: routine in the repo, failure alert, cost log

- **Branch:** `p1-routines-alert` off `main`, one PR into `main`.
- **Scope.**
  1. `docs/routines/daily.md` and `docs/routines/weekly.md` hold the full instructions. They start from the live scheduled-task prompts, not the drifted `docs/v1/` copies.
  2. Changes to the routine text, each tagged with its decision:
     - **D-04.** The AI never opens bravotv.com. The tonight live check and every Bravo page read are removed, in both routines (R-16). Tonight's schedule comes from the Action's grid read that morning. WWHL guests stay `li` until the episode airs, then settle to `ok` from Peacock's episode page. Premieres and reunions are `ok` only from NBCUniversal's press site, Peacock or Bravo's grid; otherwise `rep`. Existing `ok` rows last checked against a Bravo page are re-checked as their check dates run out and drop to `rep` if no allowed source confirms them.
     - **R-01.** What to do on a morning with no fresh grid (see below).
     - **D-05.** New outcome meanings, with a dated note. An unreadable page goes only in `fail-log.csv`.
     - **D-10.** A step that records the measured cost of the run before this one.
  3. The two one-line prompts for the scheduled tasks, given to Brent in the PR. Claude does not change the tasks.
  4. `check.js`: the owner sources for premieres and reunions are updated to match D-04 (R-02), with tests.
  5. The alert (D-01): the decision moves out of the workflow's shell into a small tested script. `manual_help_needed = yes` sends a failure ping. A daily row whose `UPDATED` isn't today sends a failure ping. `partial` never alerts. A missing run is caught by Healthchecks' own schedule. The script is replayed against the last 7 days of real rows.
  6. `netlify.toml`: 404 rules for `/holiday.py` and `/bravo_grid.js`.
  7. `logs/cost-log.csv` with a column guide, backfilled as far as session records still exist. Never estimated; blank with a note where a record is unreadable.
  8. `logs/README.md`: a plain guide to every log and column, including the dated change to `ok` and `partial`.
  9. A build check that no append-only log lost or changed a row (N21).
- **No fresh grid (R-01).** If the grid read fails: start it again, up to 3 times. If there is still no grid read today and a TV listing agrees with tonight's and tomorrow's rows, tag those rows `li` with today's check date and log the run `partial`. If nothing can be checked, change nothing for those rows, set `manual_help_needed = yes` (which raises the alert) and say what is needed.
- **Outcome meanings from P1 (D-05).** `ok`: shipped, nothing left TBA that should be known, no stale fact, no open conflict, no help needed. `partial`: shipped, but something on the site is weaker than it should be. `failed`: nothing shipped.
- **Cost log columns (D-10, R-13).** `date`, `kind` (daily, weekly or build), `minutes`, `model`, `steps`, `tokens_new`, `tokens_reread`, `tokens_written`, `tokens_out`, `cost_usd_list`, `cost_by_model`, `session`, `note`. Each run records the run before it, found through the session link in the previous commit. The numbers are public and labelled "API list prices, not my bill". `/logs/` is blocked from the site, so the later dashboard needs a small public summary built from this file.
- **Acceptance.**
  - `python3 build.py` and every test pass.
  - The PR lists every step that changed from the live prompts, and why.
  - The PR shows the alert's result for each of the last 7 days of rows.
  - Nothing in the scheduled tasks or the Action's schedule was changed by Claude.
  - Proven on 1 to 2 live mornings after Brent switches the tasks: the run followed the repo file, a cost row appeared for the run before, the alarm received its ping, and the site updated.
- **Brent's part.** Paste the two one-line prompts into the scheduled tasks; remove the connectors the tasks don't need, keeping the one that attaches the repo (D-09); confirm the weekly Healthchecks check is set to its schedule.
- **Phone check.** The morning after switching: the site's updated date is today and the Healthchecks page shows a green daily ping after 6:13 AM ET.

### 9.5 P2: code applies Bravo's grid

- **Branch:** `p2-grid-apply` off `main`, one PR into `main`. Starts once P1 is proven. Must be proven itself by Fri Dec 18, or it waits until Mon Jan 4 (D-07).
- **Scope.**
  1. `apply_grid.py`, run as the first step of the morning routine (D-03). It is not run by the GitHub Action.
  2. It may apply on its own: `time`, `runtime`, `episode_number`, `title`, `wwhl_number`, `wwhl_time`, `wwhl_runtime`, and adding a missing episode or WWHL airing for a show already on the site.
  3. It never deletes a row and never adds a show the site doesn't know. Those go to the AI with a flag and a written reason.
  4. After each fix it reloads the data and confirms only the intended field changed, then runs the comparison again. If the difference is still there, it undoes the fix and hands the item to the AI.
  5. A new row gets its title from the grid and no synopsis: synopses are written in our own words by the AI. It never touches guests, Peacock links, news or wording.
  6. Differences already rejected in `checked.json` "decisions" are left alone.
  7. Every action is recorded in `logs/grid-apply-log.csv`: date, item, kind, from, to, result (applied, undone or handed over) and reason (R-09).
  8. The two fixes from the Dec 7 review: the `DIFF_DECISIONS` wording in `reconcile.py`, and the `unittest.main()` placement in `tests/test_reconcile.py`.
  9. `docs/routines/daily.md` is updated: the script runs first and the AI handles only what it hands over.
- **Acceptance.**
  - Unit tests for every kind, for the undo rule and for the "never" list.
  - A replay against the last 7 real mornings: for each, the script runs on that morning's starting `data.js` and grid, and its result is compared with what was actually committed. Every difference is explained in the PR.
  - `python3 build.py` and every test pass.
  - Proven on 1 to 2 live mornings.
- **Phone check.** Nothing to look at on the site. The PR's replay table and the next morning's green alarm are the proof.

### 9.6 P3: leaner logs and a shorter routine

- **Branch:** `p3-lean-logs` off `main`, after cutover.
- **Before starting:** read the Sunday "weekly stats" task so nothing it uses is removed.
- **Scope.**
  1. Recommend which log columns to keep. The starting position: keep the slimmed `ops-log`, `source-ledger`, `fail-log`, `deep-dive-log`, `source-grades` and `source-scores`, `prefetch/run-log`, `cost-log` and `grid-apply-log`; retire the AI's self-counted search and page columns in favour of the measured `cost-log`. Brent decides.
  2. Old rows are never rewritten. Retired columns are left blank from then on, or the old file is frozen and a new one started. Which one is decided in P3.
  3. A shorter daily routine, measured against the cost log before and after.
  4. The written plan for the Sonnet 5.5 trial (D-09).
  5. A recommendation on the two parked ideas: letting the Action apply grid fixes itself, and letting the Action read WWHL guests.
- **Acceptance.** Every test passes; the weekly stats task still works; the cost log shows the before and after; Brent approves each retired column.

---

## 10. Track P prompts

Same format as the phase prompts. One fresh session each. The plan lives on the `v2` branch, so each prompt reads it from there. Track P sessions write their build-log entry in the PR body, and the next `v2` session copies it into `BUILD-LOG.md` (R-10).

### P1

```
TRACK P1 of the Clubhouse Tonight pipeline upgrade.
1. git checkout main && git pull, and check for open PRs. Then git fetch origin v2 and read the plan from that branch: git show origin/v2:docs/v2/PLAN.md and git show origin/v2:docs/v2/DECISIONS.md.
2. Read CLAUDE.md and docs/v1/daily-task.md. The hard rules in PLAN.md apply. If the plan and this message disagree, ask me. If you think a decision in PLAN.md or DECISIONS.md is wrong, tell me why, with evidence, before you build on it.
3. Create branch p1-routines-alert off main and build Track P1 exactly as PLAN.md section 9.4 scopes it. Nothing from P2 or P3. Don't change the scheduled tasks or the Action's schedule yourself.
4. Before opening the PR:
   - python3 build.py passes
   - every test passes
   - the alert logic is replayed against the last 7 days of real log rows, and the PR shows the result for each row
   - docs/routines/daily.md and docs/routines/weekly.md are complete, and the PR lists every step that changed from the live prompts and why
5. Open one PR into main with: what changed, the replay result, what you tested, what you didn't, and what I need to do (the two one-line prompts for the scheduled tasks, the connectors to remove, the Healthchecks settings).
6. Put a "Build log" section in the PR body and log a Notion handoff, then stop and report. When I say I approve, merge the PR. When I ask later, check the next 1 or 2 morning runs against the acceptance list and tell me honestly how they went.
```

### P2

```
TRACK P2 of the Clubhouse Tonight pipeline upgrade.
1. git checkout main && git pull, and check for open PRs. Then git fetch origin v2 and read the plan from that branch: git show origin/v2:docs/v2/PLAN.md and git show origin/v2:docs/v2/DECISIONS.md.
2. Read CLAUDE.md, docs/routines/daily.md and reconcile.py. The hard rules in PLAN.md apply. If the plan and this message disagree, ask me. If you think a decision in PLAN.md or DECISIONS.md is wrong, tell me why, with evidence, before you build on it. Confirm P1 has run cleanly on at least 1 live morning; if it hasn't, stop and tell me.
3. Create branch p2-grid-apply off main and build Track P2 exactly as PLAN.md section 9.5 scopes it. Nothing from P3. Don't change the scheduled tasks or the Action's schedule yourself.
4. Before opening the PR:
   - python3 build.py passes
   - every test passes, including one for each kind of fix, the undo rule and the "never" list
   - the script is replayed against the last 7 real mornings, and the PR explains every difference from what was actually committed
5. Open one PR into main with: what changed, the replay result, what you tested, what you didn't, and anything that needs me. If today is after Dec 18 and before Jan 4, open the PR but tell me it waits for Jan 4.
6. Put a "Build log" section in the PR body and log a Notion handoff, then stop and report. When I say I approve, merge the PR. When I ask later, check the next 1 or 2 morning runs against the acceptance list and tell me honestly how they went.
```

### P3

```
TRACK P3 of the Clubhouse Tonight pipeline upgrade. Only after the v2 cutover.
1. git checkout main && git pull, and check for open PRs.
2. Read CLAUDE.md, docs/v2/PLAN.md, docs/v2/DECISIONS.md, docs/v2/BUILD-LOG.md, docs/routines/ and logs/README.md. The hard rules in PLAN.md apply. If the plan and this message disagree, ask me. If you think a decision in PLAN.md or DECISIONS.md is wrong, tell me why, with evidence, before you build on it.
3. Ask me for the text of the Sunday "weekly stats" task and read it before you propose any change to a log. Then show me, in chat, which log columns you recommend keeping and retiring, and wait for my answer.
4. Create branch p3-lean-logs off main and build Track P3 exactly as PLAN.md section 9.6 scopes it, using only the columns I agreed to retire. Never rewrite an old log row. Don't change the scheduled tasks or the Action's schedule yourself.
5. Before opening the PR:
   - python3 build.py passes
   - every test passes
   - the cost log shows the routine's measured cost before and after
6. Open one PR into main with: what changed, the before and after cost, what you tested, what you didn't, and anything that needs me. Add the work to docs/v2/BUILD-LOG.md and log a Notion handoff, then stop and report. When I say I approve, merge the PR.
```

---

## 11. Risks

| # | Risk | How it is handled |
|---|---|---|
| 1 | `main` changes every morning underneath `v2` | The merge-from-main rule at the start of every session; parity always against same-day `main` |
| 2 | Parity passes when it shouldn't | It is shown failing on purpose first (6.6); an unclassified file fails; the browser step is never skipped silently |
| 3 | The frozen clock misses a time source in v1 | The two-run test in 6.6; this is the first task of Phase 1 |
| 4 | The 36,000-byte homepage budget is too tight once CSS is shared (v1 is at 35,458) | Measured in Phase D and Phase 1. If it can't fit, the session reports numbers and Brent decides. The budget is never loosened quietly. **Dec 7:** Phase D's rough estimate was about 38,100 if v1's script carried over unchanged. Brent raised the budget to 42,000 (D-16). Still an estimate until Phase 1 and 2 measure it |
| 5 | A calendar ID changes and subscribers get duplicates | `calfeed.py` is not changed; the UID-set test (N10); before and after lists in Phase 3A |
| 6 | The service worker shows a page with another build's styles | One cache per build, required shared files, the tests in 7.3, the rehearsal in 7.4 |
| 7 | P1 or P2 is not proven by Dec 18 | It waits until Jan 4 (D-07). If P2 slips, Phase 1 would be blocked by the "P1 and P2 merged first" rule; that is put to Brent at the time, not decided here (R-17) |
| 8 | The routine text drifts again | After P1 the scheduled task is one line that points at the repo |
| 9 | A morning with no fresh grid | The ladder in 9.4 (R-01): retry, then a "Listing" tag, then ask for help, which raises the alert |
| 10 | GitHub's schedule runs late | Nothing depends on it for timing. The routine starts the grid read itself and Healthchecks watches the clock |
| 11 | Routine cost creeps up | The measured cost log (D-10) |
| 12 | Two themes double the design work | Phase D shows both; Brent can still drop light there (D-11) |
| 13 | A session weakens a check to get a build through | Hard rule 2.1.8; every ported rule has a test that pins its message; any change to a check must be listed in the PR |
| 14 | The preview gets indexed | The noindex header on `v2` and the stage check (N14); canonicals point at the live site |
| 15 | Something is missing from the inventory | The allow-list test (N03) and parity's unclassified-file failure catch any file nobody listed |
| 16 | Wrong trip pins reach search | They are hidden before Trip Atlas joins the sitemap (D-06) |
| 17 | The plan is on `v2` but Track P works on `main` | The Track P prompts read the plan from `origin/v2` |
| 18 | A session runs out of room mid-phase | Phases are sized for one session (3A and 3B are split); the build log and the Notion handoff carry the state |
| 19 | Fewer green "Confirmed" pills after D-04 | Accepted by Brent on Dec 7. An honest "Listing" or "Reported" beats a confirmation nobody could re-check |
| 20 | The cutover goes wrong | Done on a weekday morning after the 6:13 AM run; rollback is one revert, and v1's worker cleans up v2's caches (7.4) |

---

## 12. Not tested and not known yet

1. The clock shims have not been prototyped. Whether one start-up shim catches every time source in v1's Python and Node code is the first thing Phase 1 proves.
2. Whether a headless browser is found in every build session for the homepage parity step. If not, that step fails loudly (R-07).
3. Whether the homepage fits its budget with shared CSS and JS. Not measurable until the design exists. (Dec 7: the budget is now 42,000, D-16. Phase D's rough estimate was about 38,100. Phase 1 and 2 still have to measure it.)
4. Whether Lighthouse reaches 95, 100 and 100 on v2 pages. Not measurable until the pages exist.
5. How far back the cost log can be backfilled. Only the Dec 7 daily run has been read so far.
6. The weekly deep dive's cost. Its session included human turns, so only an upper bound is known.
7. Whether NBCUniversal's press site is readable by the AI. If it is not, more premieres and reunions will show "Reported".
8. Whether the `v2` branch preview is already sent with a noindex header by Netlify. It could not be reached from the planning session. Phase D adds the header either way.
9. What the Sunday "weekly stats" task reads. Needed before P3.
10. Whether the weekly Healthchecks check has been switched to its schedule.
11. The Extras analytics: Extras pages fire no custom events today. Which of the 19 events they should fire is settled in Phase 4.
12. Whether `prerender.py`'s headless Chrome can be given the frozen clock. If not, `index.html` is compared as facts until v2 builds it (Phase 1 acceptance).
