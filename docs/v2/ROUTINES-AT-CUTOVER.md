# The routines at cutover (approved Dec 13, 2026)

**Status: approved.** Brent, Dec 13, 2026, in a pop-up: "Approve all 7 as drafted" (the 7 line changes below). This is the routine check from PLAN.md Phase 5: walk `docs/routines/daily.md` and `weekly.md` against v2.

Why it lives here: `main` owns `docs/routines/` (PLAN 2.4), and parity holds those files on `v2` to `main`'s bytes (manifest rule 31). So nothing below changes the routines yet. The cutover PR applies these exact replacements to `docs/routines/daily.md` and `weekly.md` and adds the entry at the end to `docs/routines/CHANGES.md`. After the merge, `v2` becomes `main` and the routines read the new text from their next run.

Only lines that name files or steps v2 removed change. Every other word stays.

## 1. `daily.md`, line 14

Now:

```text
2. Only edit data.js, checked.json (step 6b), logs/source-ledger.csv (step 9), logs/ops-log.csv (step 10), logs/fail-log.csv (step 10b), logs/cost-log.csv (step 10c, through costlog.py only), `[D-03]` logs/grid-apply-log.csv (through apply_grid.py only) and prefetch/request.txt (step 2a, one appended line only). Never change template.html, netlify.toml, check.js, validate.py, logcheck.py, costlog.py, apply_grid.py, prerender.py, bravo_grid.js, reconcile.py, me.html, about.html, anything else in prefetch/, .github/ or docs/, or the analytics/tracking code unless something is broken. Never hand-edit history.json (the build keeps it).
```

At cutover:

```text
2. Only edit data.js, checked.json (step 6b), logs/source-ledger.csv (step 9), logs/ops-log.csv (step 10), logs/fail-log.csv (step 10b), logs/cost-log.csv (step 10c, through costlog.py only), `[D-03]` logs/grid-apply-log.csv (through apply_grid.py only) and prefetch/request.txt (step 2a, one appended line only). Never change anything in src/, build.py, netlify.toml, check.js, validate.py, logcheck.py, costlog.py, apply_grid.py, bravo_grid.js, reconcile.py, anything else in prefetch/, .github/ or docs/, or the analytics/tracking code unless something is broken. Never hand-edit history.json or any file the build writes (the pages, including about.html and me.html, assets/, sw.js, version.txt and the feeds): the build keeps them.
```

## 2. `daily.md`, line 73

Now:

```text
7. Run `python3 build.py`. It runs check.js first and stops if anything is stale, incomplete or malformed (radar item unverified 7+ days or naming an aired show/season, past premiere in PREMIERES, stale/future UPDATED, LISTED_THROUGH short of today+6, an empty week without QUIET_THROUGH, show missing from FULL, bad date/time/status/runtime, duplicate episode, bad WWHL airing, bad or orphaned WWHL guest row, a past row not settled, anything still TBA without today's TBA_CHECK, a fact whose check date in checked.json is too old or missing, an "ok" fact not checked against its owner, or a tonight/tomorrow difference from Bravo's grid with no decision). `[N21]` It also stops if a run log lost or changed a row. Fix every error it reports, then rebuild until it passes, counting how many check.js errors you had to fix. Never bypass or edit check.js to get past an error. The build pre-renders the schedule with headless Chrome; if Chrome is missing it reuses the last saved render (fine), but if Chrome is present and the pre-render is incomplete the build stops on purpose: that means the page script is throwing, usually because of malformed data in data.js. Find and fix the data, then rebuild.
```

At cutover:

```text
7. Run `python3 build.py`. It runs check.js first and stops if anything is stale, incomplete or malformed (radar item unverified 7+ days or naming an aired show/season, past premiere in PREMIERES, stale/future UPDATED, LISTED_THROUGH short of today+6, an empty week without QUIET_THROUGH, show missing from FULL, bad date/time/status/runtime, duplicate episode, bad WWHL airing, bad or orphaned WWHL guest row, a past row not settled, anything still TBA without today's TBA_CHECK, a fact whose check date in checked.json is too old or missing, an "ok" fact not checked against its owner, or a tonight/tomorrow difference from Bravo's grid with no decision). `[N21]` It also stops if a run log lost or changed a row. Fix every error it reports, then rebuild until it passes, counting how many check.js errors you had to fix. Never bypass or edit check.js to get past an error. The build draws every page in Node, with no browser. If a page fails to draw, the build stops on purpose: that almost always means malformed data in data.js. Find and fix the data, then rebuild.
```

## 3. `daily.md`, line 75

Now:

```text
8. Syntax-check the page scripts: `node -e "const h=require('fs').readFileSync('index.html','utf8');[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].forEach(x=>new Function(x[1]));console.log('ok')"`
```

At cutover:

```text
8. Check the page's data and scripts: `node -e "const fs=require('fs'),vm=require('vm');const h=fs.readFileSync('index.html','utf8');JSON.parse(h.match(/<script type=\"application\/json\" id=\"ct-data\">([\s\S]*?)<\/script>/)[1]);fs.readdirSync('assets').filter(f=>f.endsWith('.js')).forEach(f=>new vm.Script(fs.readFileSync('assets/'+f,'utf8'),{filename:f}));console.log('ok')"`. It must print "ok".
```

## 4. `daily.md`, line 110

Now:

```text
11. `[N21]` Run `python3 logcheck.py`. It must print "logs ok". If it reports a changed or lost row, restore that log from git (`git checkout -- <log>`) and append your rows again at the bottom. Then commit everything the build changed (including checked.json, prerendered.json, version.txt, history.json, the four log files and logs/grid-apply-log.csv). `[D-10]` The commit message's first line must start with "Daily refresh YYYY-MM-DD:" (today's date, then a short list of what changed), because the cost log and build sessions find this run by that line and by the session link below it. End the message with the session's attribution lines (they include the Claude-Session link). Then push to main: `git -c push.negotiate=true push origin main` (if the push is rejected because the prefetch Action committed meanwhile, `git pull --rebase` and push again).
```

At cutover:

```text
11. `[N21]` Run `python3 logcheck.py`. It must print "logs ok". If it reports a changed or lost row, restore that log from git (`git checkout -- <log>`) and append your rows again at the bottom. Then commit everything the build changed (including checked.json, version.txt, sw.js, history.json, the four log files and logs/grid-apply-log.csv). `[D-10]` The commit message's first line must start with "Daily refresh YYYY-MM-DD:" (today's date, then a short list of what changed), because the cost log and build sessions find this run by that line and by the session link below it. End the message with the session's attribution lines (they include the Claude-Session link). Then push to main: `git -c push.negotiate=true push origin main` (if the push is rejected because the prefetch Action committed meanwhile, `git pull --rebase` and push again).
```

## 5. `weekly.md`, line 11

Now:

```text
1. Note the current time (America/New_York) for the log, and keep a running count of web searches and pages opened, plus a list of every failure you hit (for the fail log). `[P1]` You are already inside the repo: the scheduled task's prompt attached and cloned it. Run `git checkout main && git pull`. Read data.js (its comments explain every list), the docstring at the top of history.py, check.js, and the "Fact freshness" paragraph in README.md, so you know the formats and rules. Edit ONLY data.js, history.json, checked.json and these log files: logs/deep-dive-log.csv, logs/source-grades.csv, logs/source-scores.csv, logs/fail-log.csv, logs/cost-log.csv (through costlog.py only), and prefetch/request.txt (one appended line, for the fresh read below). Never edit logs/ops-log.csv or logs/source-ledger.csv (the daily run owns them; you only read them). Never change template.html, showpages.py, build.py, check.js, validate.py, logcheck.py, costlog.py, reconcile.py, prerender.py, bravo_grid.js, netlify.toml, about.html, me.html, anything else in prefetch/, .github/ or docs/, or analytics code.
```

At cutover:

```text
1. Note the current time (America/New_York) for the log, and keep a running count of web searches and pages opened, plus a list of every failure you hit (for the fail log). `[P1]` You are already inside the repo: the scheduled task's prompt attached and cloned it. Run `git checkout main && git pull`. Read data.js (its comments explain every list), the docstring at the top of history.py, check.js and the rules it runs (src/checks/data_rules.js), and the "Fact freshness" paragraph in README.md, so you know the formats and rules. Edit ONLY data.js, history.json, checked.json and these log files: logs/deep-dive-log.csv, logs/source-grades.csv, logs/source-scores.csv, logs/fail-log.csv, logs/cost-log.csv (through costlog.py only), and prefetch/request.txt (one appended line, for the fresh read below). Never edit logs/ops-log.csv or logs/source-ledger.csv (the daily run owns them; you only read them). Never change anything in src/, showpages.py, build.py, check.js, validate.py, logcheck.py, costlog.py, reconcile.py, bravo_grid.js, netlify.toml, anything else in prefetch/, .github/ or docs/, or analytics code. Never hand-edit a file the build writes (the pages, including about.html and me.html, assets/, sw.js, version.txt and the feeds).
```

## 6. `weekly.md`, line 87

Now:

```text
- Syntax-check: `node -e "const h=require('fs').readFileSync('index.html','utf8');[...h.matchAll(/<script>([\s\S]*?)<\/script>/g)].forEach(x=>new Function(x[1]));console.log('ok')"`
```

At cutover:

```text
- Check the page's data and scripts: `node -e "const fs=require('fs'),vm=require('vm');const h=fs.readFileSync('index.html','utf8');JSON.parse(h.match(/<script type=\"application\/json\" id=\"ct-data\">([\s\S]*?)<\/script>/)[1]);fs.readdirSync('assets').filter(f=>f.endsWith('.js')).forEach(f=>new vm.Script(fs.readFileSync('assets/'+f,'utf8'),{filename:f}));console.log('ok')"`. It must print "ok".
```

## 7. `weekly.md`, line 89

Now:

```text
- Commit with the message "Weekly deep dive YYYY-MM-DD: <what changed>" (`[D-10]` next week's cost step finds this run by that first line and by the session link), ending with the session's attribution lines, and push: `git -c push.negotiate=true push origin main`. Include checked.json and the log files. The log row always gets committed, so there is always a commit. If the push is rejected because main moved, rebase, take origin's generated files (index.html, version.txt, prerendered.json), re-run build.py, and push again. Never push a data.js that fails check.js; in that case commit only the log files.
```

At cutover:

```text
- Commit with the message "Weekly deep dive YYYY-MM-DD: <what changed>" (`[D-10]` next week's cost step finds this run by that first line and by the session link), ending with the session's attribution lines, and push: `git -c push.negotiate=true push origin main`. Include checked.json and the log files. The log row always gets committed, so there is always a commit. If the push is rejected because main moved, rebase, take origin's generated files (the pages, assets/, sw.js, version.txt and the feeds), re-run build.py, and push again. Never push a data.js that fails check.js; in that case commit only the log files.
```

## The entry for `docs/routines/CHANGES.md`

Added at the end, with the cutover date filled in:

```markdown
## The routines on v2 (cutover, <date>; Brent, Dec 13, 2026: "Approve all 7 as drafted")

Applied by the cutover PR, which makes `v2` the new `main`. It changes
only lines that name files or steps v2 removed; every other word of `daily.md` and `weekly.md` stays.

| Step | Was | Now | Why |
|---|---|---|---|
| Daily 2, weekly 1 (never change) | template.html, prerender.py, about.html, me.html | anything in src/ and build.py; about.html and me.html move to a new "never hand-edit a file the build writes" sentence | v2 deletes template.html and prerender.py; its code lives in src/; on v2 the build writes about.html and me.html (and stamps every page with the build ID), so "never change" would clash with daily step 11's "commit everything the build changed" |
| Daily 7 (build) | The pre-render with headless Chrome, and what to do when it is incomplete | The build draws every page in Node with no browser; a page that fails to draw stops the build, which almost always means bad data | v2 has no pre-render and no Chrome in the build |
| Daily 8, weekly BUILD AND SHIP (check) | Compile every inline `<script>` in index.html | Parse the page's data block (`ct-data`) and compile every script in assets/; must print "ok" | v2's homepage has no inline `<script>`, so the old check would print "ok" while checking nothing |
| Daily 11 (commit) | including prerendered.json | including sw.js (prerendered.json removed) | v2 has no prerendered.json; the build rewrites sw.js |
| Weekly 1 (read first) | check.js | check.js and the rules it runs (src/checks/data_rules.js) | On v2 check.js is a thin entry point; the 69 rules live in src/checks/data_rules.js (found by the Dec 12 audit) |
| Weekly BUILD AND SHIP (rebase) | take origin's index.html, version.txt, prerendered.json | take origin's generated files (the pages, assets/, sw.js, version.txt and the feeds) | Same reason, and v2 writes more generated files |

Tested on Dec 13 against a v2 build: the new check command, copied from `daily.md` exactly, prints "ok", and a page with a
broken data block makes it fail. The scheduled-task prompts don't change.
```
