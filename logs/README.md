# The run logs: what each one is and what each column means

These files are Clubhouse Tonight's honest record of every run. They are kept in the repo but blocked from the site
(`/logs/*` and `/prefetch/*` answer 404). This guide was written in Track P1 (Dec 7, 2026).

## Rules for every log

1. **Append-only.** New rows go at the bottom. No row is ever edited, moved or deleted, and a blank cell is never filled in later.
   If a row was wrong, add a new row that says so. `logcheck.py` enforces this in every build (`python3 build.py` stops if a
   committed row changed), and you can run it by hand: `python3 logcheck.py`.
   - The one exception is `source-scores.csv`, which is rebuilt from `source-grades.csv` every week.
   - Three rewrites happened before the check existed (Dec 1 and Dec 6, 2026). They are listed, not hidden, in `tests/test_logcheck.py`.
2. **Adding a column.** Put the new name at the end of the header. Old rows stay as they are (shorter), or get blank cells at the
   end. Never rename, remove or reorder a column. Which columns can retire is decided later, in Track P3.
3. **Exact numbers only.** Never rounded up, never invented. A number that wasn't measured stays blank and the note says why.
4. **Text cells** that contain a comma are wrapped in double quotes; a double quote inside is doubled.
5. **Times** are America/New_York (ET), 24-hour `HH:MM`, unless a column says otherwise. Dates are `YYYY-MM-DD`.

## The failure alert (who gets woken up)

Pushing a new row to `ops-log.csv` or `deep-dive-log.csv` runs `.github/workflows/heartbeat.yml`. The decision is made by a
small tested script, `.github/heartbeat.py`:

| What the newest row says | Daily refresh | Weekly deep dive |
|---|---|---|
| `outcome` = `ok` or `partial`, no help needed, and (daily) `UPDATED` in `data.js` is today | success ping | success ping |
| `outcome` = `failed`, or anything else that isn't `ok`/`partial` (`missed`, blank) | **alert** | **alert** |
| `manual_help_needed` = `yes` (any outcome) | **alert** | not a column in the weekly log |
| `UPDATED` in `data.js` isn't today's date (New York) | **alert** | not checked |
| The run never pushes a row at all | **alert** (Healthchecks' own schedule notices the missing ping) | **alert** (same) |

`partial` never alerts on its own. That is why a routine must always push its log row, even on a failed run.

### The schedule prefetch

`prefetch.yml` pings its own Healthchecks check at the end of every run. Since Dec 14, 2026 `.github/prefetch_alert.py` decides how:

| What happened | Healthchecks | Discord | Incident routine |
|---|---|---|---|
| Bravo's grid was read (TVmaze complete or not) | success | #run-logs | no |
| Grid not read, but an earlier run already read it today (ET) | `/log`: written down, status unchanged | #run-logs, as `partial` | no |
| Grid not read today at all, or the job itself failed | **alert** | #run-logs and **#alerts** | yes |

Before that, every run that couldn't read the grid alerted, so a failed evening re-read set off the alarm on a day whose
morning read was fine (Dec 9 and Dec 11, 2026). A failed grid read is now tried once more before the run gives up.

## What `ok`, `partial` and `failed` mean (changed on the first run after P1 was switched on)

The `outcome` column in `ops-log.csv` and `deep-dive-log.csv` changed meaning when Brent switched the scheduled tasks to
`docs/routines/` (Track P1, decision D-05; the PR merged in December 2026). Old rows are never rewritten, so read them by date.

| Outcome | Rows written by the old prompts (through Dec 7, 2026, and until the tasks are switched) | Rows written by `docs/routines/` (from P1) |
|---|---|---|
| `ok` | everything verified and shipped | shipped, **and** nothing is left TBA that should be known, no stale fact, no open conflict, no help needed |
| `partial` | shipped, but some sources were unreadable or items were left unconfirmed | shipped, but **something on the site is weaker than it should be** (a TBA that should be known, a stale fact, an open conflict, rows on `li` because the grid wasn't read today, help needed) |
| `failed` | nothing shipped | nothing shipped |
| `missed` | a day with no run, added by a later run's gap check | the same |

The practical difference: before P1 almost every row was `partial`, because one unreadable web page was enough. From P1 an
unreadable page does not change the outcome by itself. It is recorded in `fail-log.csv`, and the outcome only drops to `partial`
if the site ended up weaker because of it. How to tell which meaning a row uses: a row whose `notes` start with
`P1 routine` was written by `docs/routines/`.

## `ops-log.csv`: one row per daily refresh

Written by the daily refresh (`docs/routines/daily.md`, step 10). 33 columns.

| Column | Meaning |
|---|---|
| `date` | The day of the run (New York) |
| `started_et`, `finished_et`, `minutes` | When the run started and ended, and the difference |
| `outcome` | `ok`, `partial`, `failed` or `missed` (see above) |
| `web_searches`, `pages_opened` | The run's own count of searches run and pages opened or fetched. A best count, used to spot heavy steps, not for billing |
| `ledger_rows` | Rows this run added to `source-ledger.csv` |
| `episodes_added`, `episodes_changed` | Episode rows added to or changed in `data.js` |
| `titles_or_synopses_added` | Episode titles or synopses filled in |
| `wwhl_nights_added`, `wwhl_guests_added` | WWHL airings added; WWHL nights that got guests |
| `peacock_links_added` | Peacock episode links added |
| `radar_changes` | Radar items added, moved or removed |
| `schedule_changes_logged` | Entries added to `CHANGES` (the public "what changed" list) |
| `self_corrections` | Mistakes the run caught in its own draft during the fact-check pass |
| `check_errors_fixed` | `check.js` errors the run had to fix before the build passed |
| `tba_remaining` | Things still TBA after the TBA sweep |
| `sources_unreadable` | Through the last run of the old prompt: short names of sources that couldn't be read, separated by `;`. **Left empty from P1** (decision D-05): an unreadable page is recorded only in `fail-log.csv`. The column stays in the file |
| `manual_help_needed` | `yes` only if something needs Brent. **`yes` raises the alert** |
| `heaviest_step` | The step that used the most searches or pages: `bravo_schedule`, `wwhl_guests`, `peacock_links`, `radar`, `news_sweep`, `tba_sweep`, `fact_check` or `build_fixes` |
| `notes` | One short sentence. From P1 it starts with `P1 routine` and no longer carries exact error messages (those go in `fail-log.csv`) |
| `grid_source` | `today` (Bravo's grid was read today), `earlier` (read within 36 hours, not today) or `none`. Added Dec 6, 2026 |
| `grid_age_hours` | The grid's age when the run started, one decimal. Added Dec 6, 2026 |
| `diff_items`, `diff_applied` | Differences `reconcile.py` found between the site and Bravo's grid, and how many the run applied. Added Dec 6, 2026 |
| `facts_changed` | Every episode, WWHL airing, guest, reunion, premiere or radar row added or changed. Added Dec 6, 2026 |
| `conflicts_found`, `conflicts_open` | Times two sources disagreed on a fact; how many are still unresolved (`chk`). Added Dec 6, 2026 |
| `stale_facts` | Facts dropped to `chk` or kept on listings because they couldn't be re-checked in time. Added Dec 6, 2026 |
| `news_checked`, `news_changes` | Stories opened in the news sweep; rows changed because of them. Added Dec 6, 2026 |

Rows from before Dec 6, 2026 are shorter (the last ten columns didn't exist yet). Rows for Nov 24 and 25 were added on Dec 1 as `missed`.

## `fail-log.csv`: one row per failure

Written by both routines. From P1 this is **the only place** the details of an unreadable page are recorded.
No failures on a run means no new rows.

| Column | Meaning |
|---|---|
| `date` | The day it happened |
| `run` | `daily`, `weekly` or `prefetch` |
| `source` | The source's short name (the same names as the source ledger), or `prefetch_dispatch`, `prefetch_stale`, `build`, `cost_log` |
| `error` | The exact message, in double quotes |
| `impact` | What it cost that day, in a few words |
| `resolved` | `no`, or how it was covered (for example `yes: second listing`). No commas |

Rows marked "(backfilled)" were reconstructed on Dec 5, 2026 from the ops-log notes of earlier days.

## `source-ledger.csv`: where each shipped fact came from

Written by the daily refresh: one row for every fact it added or changed that shipped (two rows if two sources confirmed it).

Since Dec 14, 2026 the daily refresh checks itself before it commits: `python3 logcheck.py --ledger` compares `data.js` with the
last commit and lists every changed fact that has no row dated today. It is not part of the build and not part of plain
`python3 logcheck.py`: the build runs before the ledger is written, and the weekly deep dive changes facts but doesn't write here.
So facts changed by the weekly deep dive or by a build session still have no ledger rows.

| Column | Meaning |
|---|---|
| `date_logged` | The day the fact went on the site |
| `fact_type` | `episode_time`, `episode_number`, `episode_title`, `episode_added`, `episode_removed`, `runtime`, `wwhl_airtime`, `wwhl_episode_number`, `wwhl_guests`, `peacock_link`, `peacock_early_drop`, `premiere_date`, `aftershow`, `reunion` or `radar_item` |
| `show` | The show code from `data.js` (`WWHL` for WWHL rows) |
| `air_date` | The viewing night the fact applies to; blank for undated radar items |
| `value` | What went on the site |
| `source_name` | A short stable name: `bravo_schedule` (Bravo's grid, read by the GitHub Action), `peacock`, `nbcumv`, `tvmaze`, `interbridge`, `latenighter`, `seat42f`, `tvbuzzdaily`, `tvguide`, `whenitsout`, `zap2it`, `futon_critic`, `deadline`, `variety`, `thr`, `people`, `usweekly`, `bravo_wwhl_x`, or another short lowercase name. `bravo_wwhl_page`, `bravo_schedule_page`, `bravo_daily_dish` and `bravotv` appear only in rows from before P1: the routines no longer open bravotv.com (D-04) |
| `source_url` | The exact page |
| `status` | The status the fact got: `ok` (confirmed), `li` (TV listing), `rep` (press report), `chk` (sources disagree) |

## `source-grades.csv`: was each source right?

Written by the weekly deep dive: one row per ledger row it could judge.

| Column | Meaning |
|---|---|
| `date_graded` | The day of the deep dive |
| `date_logged`, `fact_type`, `show`, `air_date`, `value`, `source_name` | Copied from the ledger row being graded |
| `verdict` | `correct`, `wrong` (the source had it wrong at the time), `changed_at_source` (right when logged, changed later; not the source's fault) or `unverifiable` |
| `correct_value` | The right value when the verdict is `wrong` |

## `source-scores.csv`: each source's track record (rebuilt weekly, not append-only)

Rebuilt from all of `source-grades.csv` by the weekly deep dive: one row per source, and one per source and fact type.

| Column | Meaning |
|---|---|
| `source_name`, `fact_type` | The source; `all` on its overall row |
| `graded`, `correct`, `wrong`, `changed_at_source`, `unverifiable` | Counts of verdicts |
| `accuracy_pct` | `correct / (correct + wrong) × 100`, one decimal; blank when there is nothing to divide |
| `first_graded`, `last_graded` | Dates of the first and latest grade |

## `deep-dive-log.csv`: one row per weekly deep dive

Written by the weekly deep dive (`docs/routines/weekly.md`). 28 columns.

| Column | Meaning |
|---|---|
| `date`, `started_et`, `finished_et`, `minutes` | When it ran |
| `outcome` | `ok`, `partial` or `failed` (see above) |
| `web_searches`, `pages_opened` | The run's own counts |
| `rows_checked` | Every episode row, WWHL airing and guest night compared against Bravo |
| `daily_errors_found` | Errors the daily refresh had made: the sum of the six `err_` columns. This is the site's accuracy measurement |
| `err_time`, `err_title`, `err_guest`, `err_missing_row`, `err_extra_row`, `err_link` | Those errors by type: wrong date or time; wrong episode number or title; wrong or missing guest; missing episode; a row that shouldn't be there; bad or missing Peacock link |
| `bravo_changes_since_daily` | Things that simply changed at Bravo after the daily ran (not errors) |
| `archive_rows_checked`, `archive_fixes` | Rows of `history.json` checked, and corrected |
| `peacock_links_added`, `premieres_added`, `radar_added`, `radar_removed` | What the deep dive added or removed |
| `ledger_rows_graded` | Rows added to `source-grades.csv` |
| `sources_unreadable` | In the Dec 5, 2026 row this is a count. **Left empty from P1** (D-05): unreadable pages are recorded only in `fail-log.csv` |
| `notes` | One short sentence; from P1 it starts with `P1 routine` |
| `conflicts_open` | Source conflicts still unresolved after the audit. Added Dec 6, 2026; the header was completed in P1, so the Dec 5 row is blank here |
| `stale_facts` | Facts found too old to stand. Added the same way |
| `days_with_fresh_grid` | How many of the last 7 daily runs used a grid read that day. Added the same way |

## `cost-log.csv`: what each run cost, measured

New in P1 (decision D-10). One row per run: every daily refresh, every weekly deep dive, and each build session (a chat
session that changed the repo). **These are API list prices as the platform reports them, not Brent's bill.** The runs are on
a subscription; the list price is the common yardstick for "how much work was this".

Numbers come from the platform's own measurements, added up by `costlog.py`, never typed and never estimated. From Dec 9, 2026
the daily and weekly runs measure themselves: `costlog.py self` reads the run's own transcript near the end of the run, adds up
every API call's measured token counts and prices them at API list prices (the price table is in `costlog.py`; its Opus 5.5 row
reproduces the platform's own totals to the cent). The commit and push after that step are not in the row. Before Dec 9 each
run recorded the run before it through the `list_events` tool, which scheduled runs turned out not to have, so the Dec 8 row is
blank. Cloud build sessions are still recorded after the fact (`costlog.py add --kind build`). If a record can't be read, the row
is still added with the number cells blank and a note that starts `not measured:`.

From Dec 14, 2026 a build session can measure itself too: `costlog.py self --kind build --date <day of its first commit>`, as its
last step. A session in the Claude desktop app has to, because it has no claude.ai/code link: nothing can find it or read its
record afterwards. If it can't be measured, no row is added.

Brent also keeps one Google Sheet with the cost of all his scheduled tasks. For a daily or weekly run, `costlog.py add` prints
the same row in that sheet's shape (`cost sheet row: [...]`: date, start time, task, then the columns below from `minutes` on),
and the routine appends it there unchanged. This file stays the record; the sheet is a copy. The sheet's id is kept in the
scheduled task's prompt, not in this public repo.

| Column | Meaning |
|---|---|
| `date` | The day the run happened (New York). For a build session: the day of its first commit |
| `kind` | `daily`, `weekly` or `build` |
| `minutes` | How long the run's turn took, start to finish. Blank for build sessions (not in their record, or mostly time spent waiting for Brent) |
| `model` | The model that cost the most in the run. For build sessions recorded after the fact: the model the session last ran on |
| `steps` | The number of steps (model turns) in the run. Blank for build sessions recorded after the fact |
| `tokens_new` | Input the model read for the first time at full price (`inputTokens`) |
| `tokens_reread` | Input re-read from the cache at the cheap rate (`cacheReadInputTokens`). Usually the biggest number: the whole conversation so far is re-read on every step |
| `tokens_written` | Input saved to the cache (`cacheCreationInputTokens`) |
| `tokens_out` | What the model wrote, thinking included (`outputTokens`) |
| `cost_usd_list` | Total at API list prices, US dollars, four decimals |
| `cost_by_model` | The split when helpers ran on another model, for example `claude-opus-5-5=2.1425;claude-haiku-5-5=0.0332`. Blank for build sessions recorded after the fact |
| `session` | The link to the session. `desktop_<id>` for a session in the Claude desktop app, which has no link |
| `note` | Anything a reader needs to know about the row |

How to read the rows:

- **Daily and weekly rows count only the run itself:** the turn the schedule started. If someone asked follow-up questions in
  the same session later, those turns are left out and the note says how many. If the scheduled turn stopped before doing any
  work (Nov 30, 2026: a usage limit) the turn that did the run is counted, and the note says so. Two turns started by the
  schedule in one session are added together (Dec 1, 2026, run 2).
- **Build rows are whole-session totals** as they stood on the day in the note, or at the step where the session measured
  itself. A session that was continued after that cost more than its row says; rows are not updated.
- **Backfill.** Rows dated Nov 25 to Dec 7, 2026 were backfilled on Dec 7, 2026 from the session records, which all still
  existed. One build session (Nov 26) could not be read: the session link in its commit is one character short. Sessions that
  never pushed a commit with a session link (questions, reviews, the Claude Project chats) can't be found this way and are
  not in the log. So the build rows are a floor, not the full cost of building the site.
- **Not yet proven:** that a scheduled run can read the previous run's record by itself. If it can't, it adds a
  `not measured:` row and a `fail-log.csv` row, and a later build session fills nothing in (rows are never edited); the fix
  would be a new row added by a session that can read the record.

## `prefetch/run-log.csv`: one row per Schedule prefetch run (GitHub Action)

Written by `.github/workflows/prefetch.yml`, not by a routine. It lives in `prefetch/` next to the files that Action saves.

| Column | Meaning |
|---|---|
| `date_et`, `started_et`, `finished_et` | When the Action ran (New York) |
| `outcome` | `ok`, `partial` or `failed` for the whole run |
| `bravo_grid` | `ok` or the failure for the read of Bravo's schedule |
| `bravo_rows`, `bravo_premieres` | Rows read from Bravo's grid; how many are new episodes (NETWORK PREMIERE) |
| `bravo_changed` | Grid rows that differ from the copy saved before |
| `tvmaze` | `ok` or the failure for the TVmaze listing |
| `tvmaze_days_ok`, `tvmaze_rows`, `tvmaze_wwhl_rows` | Days of TVmaze listings read; rows; WWHL rows |
| `tvmaze_changed` | TVmaze rows that differ from the copy saved before |
| `needs_brent` | `yes` if the Action thinks a person has to look |
| `errors` | Exact error text, if any |
| `diff_items`, `diff_tonight_tomorrow` | Differences `reconcile.py` found between the site and the grid; how many are for tonight or tomorrow. Added Dec 6, 2026 |

## `accuracy-log.csv`: was the site right? One row per night

Added Dec 14, 2026. This grades the site itself; `source-grades.csv` grades its sources. After each night has aired,
`.github/accuracy.py` compares two things from this repo's history: `data.js` as it stood at 8:00 PM ET that night (what a visitor
saw before the shows), and the first saved Bravo grid that was read after the night ended at 6:00 AM ET. Code only, no AI. It runs
in `.github/workflows/accuracy.yml` when the daily refresh pushes its log row. Totals so far: `python3 .github/accuracy.py --summary`.

| Column | Meaning |
|---|---|
| `night` | The viewing night (an airing before 6 AM belongs to the night before) |
| `site_commit`, `site_updated_et` | The version of `data.js` that was scored, and when it went up |
| `grid_read_et` | When the Bravo grid it was compared with was read |
| `outcome` | `scored`; `quiet` (nothing new on either side, so no percentage); `not_scored` (no grid read after the night still listed it; the note says so, and it is never guessed) |
| `airings`, `right`, `pct_right` | New episodes and WWHL that night, on the site or on Bravo's grid; how many had everything right; the percentage |
| `missing`, `extra` | On Bravo's grid but not on the site; on the site but not on Bravo's grid |
| `wrong_time`, `wrong_episode`, `wrong_title`, `wrong_runtime` | Airings that were listed with that fact wrong. One airing can count in several |
| `changed_late` | How many of the differences are Bravo changing its grid after the site's last comparison with it. They still count as misses |
| `left_off` | Programs left off on purpose, with the reason in `checked.json`. Not counted as misses |
| `misses` | Every difference in words: what the site said, what Bravo listed |
| `note` | Anything else a reader needs to know |

What it can't tell you: the grid is Bravo's schedule, not a recording of what went out, so a last-minute change Bravo never wrote
into its schedule doesn't show. WWHL guests and Peacock links aren't on the grid and aren't scored. The rows for Dec 3 to 13, 2026
were backfilled on Dec 14 from the saved grids. Earlier nights have no saved grid, so they have no row.

## `site-changes.csv`: what changed on the site, and when (the chart annotations)

Added Dec 8, 2026 (Analytics phase 1). One row for every change that could move traffic or search numbers: a page title or
description rewrite, a new page, a design launch, a new feed, a tracking change, a big content push. The Looker Studio
report reads this file so each change shows up as a marker on the Search Console and visitor charts. That is how an SEO
experiment gets read: change one thing, log it here, look again two weeks later. Append-only, like the others.

| Column | Meaning |
|---|---|
| `date`, `time_et` | When the change went live (New York). Time is blank if not known exactly |
| `change` | What changed, in plain words |
| `type` | `title`, `description`, `content`, `new_page`, `design`, `feed`, `tracking`, `speed`, `other` |
| `pages` | Which pages (`/rhony`, `/`, `all`) |
| `pr` | The PR number or branch that shipped it |
| `note` | What we expect it to move, or anything else worth knowing |

## `extras-log.csv`: one row per weekly Extras data refresh (GitHub Action)

Written by `.github/workflows/extras-refresh.yml` (code in `scripts/extras/refresh.py`), which pulls TVmaze seasons and
episodes for the 13 Real Housewives franchises every Monday. It is separate from the daily, weekly and stats routines and
never touches their logs. Append-only: `scripts/extras/validate.py` checks it against `main` in the Extras CI. Added Dec 9, 2026
(Extras Phase 2). The Extras hub shows "Data checked [date]" from the newest `ok` row, in amber once that row is over 8 days old.
Since Dec 14, 2026 each run also posts a Discord card to #run-logs, and to #alerts when it failed or `needs_brent` isn't blank.

| Column | Meaning |
|---|---|
| `run_at` | ISO time, Eastern (`2026-12-14T10:17-05:00`). A `missed` row uses the expected date at `T00:00` |
| `outcome` | `ok` (all 13 read, validator passed), `partial` (some franchises unread or validator errors), `failed` (nothing written), `missed` (written by the next run when a week has no row) |
| `franchises_checked` | Franchises read from TVmaze, of 13 |
| `seasons_added`, `episodes_added`, `counts_changed` | What changed in the script-owned data (`seasons.json`, `episodes/*.json`) |
| `partial_cleared` | Seasons that finished airing since the last run |
| `stale_peacock_links` | Exact Peacock links in the editorial files not rechecked in 30 days (for a person to recheck) |
| `broken_refs` | Episode ids in editorial files that no longer resolve |
| `conflicts_found` | Disagreements found this run (TVmaze no longer lists a season or episode we have; schedule vs TVmaze premiere dates) |
| `conflicts_open` | Facts stored as `conflict` in the editorial data (both values shown on the site) |
| `validation_errors` | Schema or cross-file failures after the refresh |
| `needs_brent` | Short plain-English list, or blank |
| `pr` | Link to the draft PR with the data diff, or blank when nothing changed |

## `lighthouse-log.csv`: speed and page weight, one row per page each week

Added Dec 14, 2026. Every Saturday, when the weekly deep dive pushes its log row, `.github/workflows/lighthouse-log.yml` runs the same
Lighthouse check the pull requests get (the pages in `lighthouserc.json`, phone settings, 3 runs each) on `main` and
`.github/lighthouse_log.py` logs the median run of each page. It only measures; the budgets are enforced on pull requests.

| Column | Meaning |
|---|---|
| `date`, `commit` | The day (New York) and the version of the repo that was measured |
| `page` | `/`, `/rhony`, `/extras/watch/` and so on |
| `performance`, `accessibility`, `best_practices`, `seo` | Lighthouse scores, 0 to 100 |
| `lcp_ms`, `cls`, `tbt_ms` | Main content shown (ms), layout shift, time the page was blocked (ms). These and `performance` move a little from run to run with the test machine |
| `total_kb`, `html_kb`, `requests` | What the page downloads, compressed (1 KB = 1,000 bytes). These don't depend on the machine, so they are the ones to watch for creep |
| `lighthouse` | Lighthouse version. A jump in scores on the day this changes is the tool, not the site |

The pages are served from the repo's own files, not from the live site, so analytics scripts and Netlify's own speed are not in here.

## Coming later

- `logs/grid-apply-log.csv` (Track P2, from Dec 8, 2026): one row for every grid difference `apply_grid.py` looked at each morning. Append-only.
  - `date`: the morning (ET). `item`: the reconcile key (`EP|<night>|<show>`, `WWHL|<night>`, or `grid` for a whole-run note).
  - `kind`: the reconcile kind (time, runtime, episode_number, title, wwhl_number, wwhl_time, wwhl_runtime, missing_episode, wwhl_missing, extra_episode, wwhl_extra).
  - `from` / `to`: the site's value and Bravo's grid value, in short text.
  - `result`: `applied` (code changed data.js and the check passed), `undone` (code tried, the check failed, the file was put back), `handed_over` (left for the AI: a delete, an unknown show, an old grid, or an edit it couldn't make safely), `left` (already decided in checked.json, or nothing to do).
  - `reason`: why, in a few words. A reason that starts with `same-day update HH:MM ET` was applied by `.github/same_day.py` after the morning refresh (from Jan 1, 2027), and the site was republished then.
- Track P3 decides which columns can retire, after reading what the Sunday "weekly stats" task uses. Nothing is trimmed before then.
