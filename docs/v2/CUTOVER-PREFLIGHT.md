# Cutover pre-flight

A dress rehearsal for Phase 5, run early so problems show up while there is still time to fix them. Re-run it before the cutover PR and once more on cutover morning. The 100s rule (D-37) is at the bottom.

## Run 1: Fri Dec 11, 2026, about 9:45 PM ET

**Setup.** `v2` at `7361c47` with today's `main` (`02329c5`) merged in locally. Only the two evening prefetch snapshots were new, and they merged cleanly. Nothing was pushed.

**Verdict: not ready to flip yet. The engine is ready; the new look isn't.** Everything built so far passes. Afterglow is at step 3 of 8, with nothing merged, and four gaps (below) have to close before Jan 4.

### What passed

| Check | Result |
|---|---|
| `python3 build.py` | Passes. No Chrome needed |
| `python3 -m unittest discover tests` | 841 tests pass, 1 skipped (6 min 46 s on this machine) |
| `python3 tests/parity/run.py` | **Pass, zero differences.** 13 frozen-clock cases, 377 files each. All 36 pages are now built by v2's code; none are left on v1's |
| Feeds | `sitemap.xml`, `robots.txt`, `calendar.ics`, `schedule.json`, `history.json`, `widget.js`, `llms.txt` and `tonight.txt` are byte-identical to `main`. Calendar subscribers and the widget won't notice the flip |
| Preview guard (N14) | `src/stage.json` = `preview`, the noindex header is on and `/v2-design/` is present. The build fails unless all three flip together |
| Service-worker handover | Covered by `tests/test_sw.py` (v1 to v2 and the rollback, each shown failing on purpose) |
| Analytics | Load only on the live hostname (`src/ui/site.js`); `/me`, the 404 page and the beta page load none |
| Redirects | The four old `/extras/ui/` addresses answer with 301s. `/src/*` and `/v2-design/src/*` answer with 404s |
| IndexNow | `netlify/functions/deploy-succeeded.js` is in place |
| Live v1 today | PageSpeed mobile on clubhousetonight.com gives 100 / 100 / 100 / 100 (Brent's report, 9:13 PM ET) |
| PR checks | PRs 94, 95 and 98 are green on `v2 checks`, Lighthouse and Netlify |

Only change from `main` outside the pages: `site.webmanifest` gets v2's darker background colour (`#07041a`), as designed.

### Gaps to close before cutover

| # | Gap | Why it matters | Fix | Who |
|---|---|---|---|---|
| G1 | **Afterglow is at step 3 of 8, and nothing is merged into `v2`.** Its 8-step plan lives in an artifact, not in this repo, and Phase 5's acceptance list doesn't mention it | Cutover could ship v2 without the look Brent picked, or ship it half-built | Add "Afterglow steps 1 to 8 merged into `v2` and phone-checked" to Phase 5's acceptance (done in this PR). Then keep building steps 4 to 8 | Claude builds; Brent approves each step |
| G2 | **Main's `Tests` workflow has outgrown its 10-minute limit.** PR 95 took 9 min 24 s; PR 98 hit 10 min 15 s and was cancelled. Every Afterglow step adds tests | The cutover PR into `main` would show a red Tests check, and so would every `main` PR after the flip. (`v2 checks`, with a 30-minute limit, did run every test on PR 98, and they passed) | Raise `timeout-minutes` in `.github/workflows/tests.yml` from 10 to 25. That's a PR to `main`, because `v2` never edits `main`'s workflows | Claude, once Brent says yes |
| G3 | **Lighthouse reports are never saved.** The workflow writes them to `.lighthouseci-reports`, and `upload-artifact@v4` skips hidden folders ("No files were found"). So CI only says "passed": scores of 90 or more, or 95 or more, never the real numbers | We can't see whether a PR is at 100 or at 91 | Add `include-hidden-files: true` to the upload step in `lighthouse.yml` (PR to `main`) | Claude, once Brent says yes |
| G4 | **Deploy previews can't prove 100s.** PageSpeed on PR 98's preview gave 98 / 100 / 96 / 66. Netlify adds its review drawer to previews (`/.netlify/scripts/cdp` and an `app.netlify.com` iframe), which costs Performance and Best Practices points. SEO is 66 only because of the preview's own noindex ("Page is blocked from indexing"), which is correct | The only fair 100s test is the live domain after the flip, or a preview with the drawer off | Brent turns off the Netlify Drawer for deploy previews (Netlify → bravo-watch → Site configuration → Build & deploy → Deploy Previews). Then preview scores mean something, apart from SEO | Brent |

### Planned for the cutover PR (already in Phase 5's scope; listed so they don't get lost)

- **Routines.** `docs/routines/daily.md` (steps 2 and 11) and `weekly.md` still name `template.html`, `prerender.py` and `prerendered.json`, which `v2` deleted. Walk both files against `v2` and give Brent the new text to approve.
- **`lighthouserc.json`.** It checks 7 pages; the sitemap has 60. Add `/about`, `/holiday-schedule`, `/extras/`, `/extras/trips/` and `/extras/watch/christmas/`. Raise the thresholds to 100 for accessibility and SEO and to 95 for performance, as the plan says, and make best practices an error, not a warning.
- **`README.md`** still describes v1 only.
- **Open PR #97 (incident, evening prefetch timeout).** Settle it before the Dec 20 freeze so the pipeline is quiet going into cutover.
- **Never tested so far:** a real iPhone, Safari and a screen reader on any v2 page.

## Run 2: Mon Dec 14, 2026, 12 to 2 AM ET

**Setup.** The whole cutover, done for practice in throwaway copies on a Mac: `v2` at `2816632`, `main` at `652baa4`, the stage flipped to live, the noindex header and `/v2-design/` gone, the seven approved routine edits in, and `lighthouserc.json` raised to 12 pages. Both sites were then served from one local address, and a real headless Chrome went from one to the other with the old site already saved. Nothing was pushed, and the live site was not touched.

**Verdict: one real bug, fixed in this PR. The cutover PR must also tell parity about five files it changes on purpose, with Brent's yes.** A real iPhone and Safari are still untested.

### What passed

| Check | Result |
|---|---|
| Cutover build | Passes every check, N14 included |
| Feeds | Byte-identical to `main`: `sitemap.xml`, `robots.txt`, `calendar.ics`, `schedule.json`, `history.json`, `widget.js`, `llms.txt`, `tonight.txt` |
| Addresses | No 404s in the rehearsal. The only public files that go away are the four old `/extras/ui/` ones, which answer 301 |
| Lighthouse, at the raised bar | 100 / 100 / 100 / 100 on all 12 pages, 3 runs each, on this Mac. This is not the live site, so D-37's check after the flip still decides |
| The routines | The seven replacements still match `main`'s text exactly, and the two new check commands run |
| Tests and parity on the cutover build | 40 of 41 test files pass (1,158 tests ran), before the fix below. The one that did not is `test_parity.py`: parity's list does not know the files the cutover changes on purpose. With the fix and the list below in place, that test's check of the two builds passes and parity has zero differences on that day's `main` (its 3 cases; the other 10 were not run again) |

### The bug: a returning visitor could get the old build again

When a new build is live, the service worker tells an open page, and the page loads itself again, once. v2 did that with a plain reload. Chrome had already loaded the page's own address ahead of time (the speculation rules; on a phone, v2's tab bar always shows a link home), and it answered the reload with that copy: the old build. The page had used up its one reload, so the old build stayed until the next visit or reload. A page opened from such a copy also never asked whether a newer worker exists.

It would have shown after the cutover, every morning, after the 6:13 AM refresh. It would also have slowed a rollback. `main` did not do it in the same tests.

**Fix (`src/ui/site.js`).** The page moves to its own address with `?v=<new build>`, which is what the `/version.txt` check already did, and a page that a worker already controls asks for a newer worker once it has loaded.

| Switch | Before | After |
|---|---|---|
| Daily update, v2 to v2 | Old page after the reload, or no switch | 12 of 12 on the new page, in 1.5 s or less |
| Cutover, v1 to v2 | Passed | 12 of 12, in 2.9 s or less |
| Rollback, v2 to v1 | Old page after the reload, or no switch | 12 of 12, in 1.3 s or less |
| No new build | No reload | No reload (3 of 3) |

Each was tried four ways: opening the homepage, opening a show page, tapping from one page to another, and coming back to a tab left open.

### Seen, and left alone

- **An Extras page opened within 5 minutes of the flip** can show the old one, from the browser's own 5-minute copy. That is by design.
- **v1's pages with no reload of their own** (`/about`, `/widget`, `/developers`, Extras, `/me`, the 404 page) can show the old page once after the flip.
- **After a rollback**, a v1 show page keeps `?v=<build>` in its address. It is the right page.

### For the cutover PR

1. **Parity's list.** Five files change on purpose and parity holds them to `main`'s bytes, so without this the cutover PR fails its own check. It loosens a check, so it needs Brent's yes in that PR. All five are blocked from the public. Tried in the practice copy, with all five changed:
   - In `tests/parity/manifest.json`, one `by-design` entry for `README.md` and `lighthouserc.json`, and one for `docs/routines/daily.md`, `weekly.md` and `CHANGES.md`.
   - Put them right after the `CLAUDE.md` and `DESIGN.md` entry. The first match wins, and the broad `*.json` and `*.md` entry further down takes the two root files if they come after it.
   - Add `README.md` and `lighthouserc.json` to the short `allowed` list in `test_facts_never_go_in_by_design` (`tests/test_parity.py`).
2. **`netlify.toml`** keeps a rule for `/v2-design/src/*`. It is marked "Deleted with /v2-design/ at cutover"; delete it.
3. **`README.md`** still describes v1.
4. **`tests.yml`** stops at 20 minutes and the tests take about 17 on GitHub.
5. **Timing.** Merge after the 6:13 AM refresh has landed. Between midnight and then, `build.py` rightly refuses, because tonight's rows have not been checked that day.
6. **Not covered:** Safari, a real iPhone, the Home Screen app, a screen reader.

## Run 3: Tue Dec 15, 2026, about 9:45 AM to 1 PM ET (the cutover PR, for Dec 16)

**Setup.** Brent brought the cutover forward to Wed Dec 16, conditional on the release gates. Small cosmetic flaws are no longer blockers (they get fixed after launch); broken function still is. No new features. The Dec 20 freeze is unchanged. `main` at `328fc21` (the Dec 15 refresh) was merged into `v2` (PR 139, `v2` now `dfe75f8`). The cutover branch `v2-cutover-dec16` is that `v2` plus the cutover changes below. Nothing went to `main`.

**Verdict: ready to merge on Dec 16 morning, once Brent has done three things: the iPhone pass, a yes on parity's by-design list, and his final approval of the PR.** Every automated gate passes on the cutover build.

### The cutover changes (this PR)

| Change | Where |
|---|---|
| Stage flipped to live; the preview's `X-Robots-Tag: noindex` header and the `/v2-design/src/*` rule removed; `/v2-design/` deleted (N14 checks all three together) | `src/stage.json`, `netlify.toml`, `v2-design/` |
| The seven routine lines Brent approved on Dec 13, applied word for word, with the `CHANGES.md` entry dated Dec 16. Each "Now" line still matched `main`'s text exactly on Dec 15 (daily line 110 had moved to 111; the text is the same) | `docs/routines/daily.md`, `weekly.md`, `CHANGES.md` |
| Lighthouse: 12 pages (adds `/about`, `/holiday-schedule`, `/extras/`, `/extras/trips/`, `/extras/watch/christmas/`); performance 0.95; accessibility and SEO 1.0; best practices an error, not a warning | `lighthouserc.json` |
| Parity's by-design list for the five files above that differ from `main` on purpose (Run 2, item 1). **This loosens a check, so it needs Brent's yes** | `tests/parity/manifest.json`, `tests/test_parity.py` |
| README and DESIGN.md describe v2 as live | `README.md`, `DESIGN.md` |

### What passed

| Gate | Result |
|---|---|
| `python3 build.py` (cutover build `531e891106ce`) | Passes, N14 included |
| `python3 -m unittest discover tests` (cutover build) | **1,258 tests pass**, 6 skipped (Playwright and shallow-clone skips). Run from a folder without a space in its path, with Chrome set to light (the two known Mac issues; see the build log) |
| `python3 tests/parity/run.py` (cutover build) | **Zero differences**, 13 frozen-clock cases, all 36 pages on v2's code, against `main` at `328fc21`. It passes with the by-design list above and only with it (Run 2). A first run, made while the test suite had Chrome busy, stopped on `main`'s side: v1's Chrome pre-render timed out after 120 s in one case. Run alone, every case passed |
| GitHub on PR 140 | Lighthouse **passes at the raised bar** (12 pages); `tests` and `check` green |
| The preview (`v2--bravo-watch.netlify.app`) | Serves `v2` `dfe75f8`, build `34051b11e2aa`. All 96 public files match the tested build (Netlify's own form and pretty-URL rewrites aside). The 33 sitemap pages, the manifest and the three Home Screen icons answer 200. No Netlify drawer is injected |
| PageSpeed Insights, mobile, on the preview (D-37, before the flip) | `/`, `/rhony`, `/wwhl`, `/widget`, `/about`, `/holiday-schedule`, `/extras/` and `/extras/watch/`: **100 / 100 / 100** in Performance, Accessibility and Best Practices on every page. SEO 66 on every page, from one audit only: "Page is blocked from indexing", the preview's own noindex. One run per page (Google's API refused keyless runs; these were run on pagespeed.web.dev). The 3-run median rule applies after the flip |
| Routines | Daily refresh `ok` on Dec 13, 14 and 15 (Dec 15: 06:14 to 06:18, no help needed); prefetch `ok`; Heartbeat, Site accuracy and Extras refresh green on Dec 15 |
| Uptime check (`netlify/functions/uptime.mjs`) | v2's homepage has the title and `dateModified` it reads, and `version.txt` is a 12-character build ID |
| SEO | Canonicals, titles, descriptions and share tags compared by parity; `sitemap.xml` and `robots.txt` byte-identical to `main`; after the merge, no noindex header (N14) and IndexNow pings on the production deploy |
| Caching | HTML `max-age=300, must-revalidate`; images 7 days; `assets/` asked for with `?v=<build>`; the service worker's handover (v1 to v2, v2 to v2, and rollback) held by `tests/test_sw.py` and the Run 2 fix in `src/ui/site.js` |
| Rollback | `main`'s v1 worker deletes every other `ct-` cache and posts `ct-build`; v2's `site.js` listens for it and reloads once. The data pipeline is the same on both sides |

### Not covered

- A real iPhone in Safari and the Home Screen app: Brent's pass on the rebuilt preview (Notion: "Test v2 in iPhone Safari").
- VoiceOver or any screen reader. Lighthouse accessibility is 100, but no one has listened to a page.
- Open PR 138 (the bot's Extras data refresh, draft, into `main`). If it merges before the cutover, the cutover branch needs one more catch-up. Leave it until after.

### Cutover morning, Wed Dec 16

1. Wait for the 6:13 AM refresh to land on `main`: a new `ok` row in `logs/ops-log.csv`, Heartbeat green. Before then `build.py` rightly refuses.
2. Merge that `main` into `v2-cutover-dec16` under the merge rule, rebuild, run the tests and parity, and push with `[skip netlify]` on the commit (no deploy-preview build).
3. GitHub checks green on PR 140. Brent says yes in chat.
4. Merge PR 140 with a merge commit whose message does **not** contain `[skip netlify]` (Netlify must build production). Netlify deploys `main`, and IndexNow pings.
5. Right after: `version.txt` shows the new build; `curl -I` shows no `X-Robots-Tag` on `/`; `/v2-design/` answers 404; `/sitemap.xml`, `/robots.txt`, `/calendar.ics`, `/schedule.json` and a show page answer; analytics load on clubhousetonight.com only.
6. D-37: PageSpeed mobile, 3 runs on each of the 8 pages; every median 100 in all four categories, one re-run of 3 allowed. Record every score in `BUILD-LOG.md`.
7. Any page still under 100, or anything broken: **roll back that morning** (approved in advance, D-37). Revert the cutover merge with a new commit (`git revert -m 1 <merge commit>` on a branch, PR into `main`, merge), never a force-push. Then fix on `v2` and cut over again.
8. Dec 17, 6:13 AM: the first refresh on v2's code must pass (the routine text above). Dec 18 and 19: two more supervised refreshes before the Dec 20 freeze.

## Run 4: Wed Dec 16, 2026 (the final candidate, after the 6:13 AM refresh)

**Setup.** Brent asked for PR 140 to be brought up to `main` and the approved v2 polish, with no new features and no other PR. PRs 145 and 146 (Christmas guide scores and sorting) stay out: the Christmas guide ships as it is on `v2`. Brent approved the five by-design parity files on Dec 15.

**What went in.** `v2` at `68edffd` (PR 142, the polish, D-44; PR 144, On the radar Option A, D-45; both approved by Brent on Dec 15), then `main` at `1c4970e` (the Dec 16 refresh, prefetch and accuracy score). The merge rule held: `main`'s `data.js`, `checked.json`, `history.json`, `logs/`, `prefetch/`, `reconcile.py`, `scripts/extras/` and Extras data are taken as they are (`v2` keeps its two `unconfirmed` trip stops, D-26); generated files were rebuilt with stage `live`; `prerendered.json` stays deleted. The only hand-resolved source file was `BUILD-LOG.md` (both entries kept). Every commit carries `[skip netlify]`.

### What passed

| Gate | Result |
|---|---|
| `python3 build.py` | Passes, N14 included. Cutover build **`a577b6ea9bb3`** |
| Parity, `main` `1c4970e` against the candidate | **Zero differences**, 13 cases, 393 files, all 36 pages on v2's code (by-design 26 files, 0 differences) |
| `python3 -m unittest discover tests` | 1,254 run, 2 skipped. Two fail, both in `test_accuracy.RealHistory`, which reads `data.js`'s git history; this cloud checkout is shallow. GitHub's `tests` run on PR 140 has the full history |
| Today's refresh | `logs/ops-log.csv` Dec 16: `ok`, 06:13 to 06:16, no help needed |
| Stage | `live`; no site-wide `X-Robots-Tag`; `/v2-design/` gone |
| Uptime check | The homepage title and `"dateModified":"2026-12-16"` are there; `version.txt` is a 12-character ID |

### The preview

Since PR 143 (Dec 15), `main`'s `netlify.toml` cancels pull-request and branch builds, and the candidate has to carry that rule, so Netlify will not build a preview of it from GitHub. The candidate's preview is a manual draft deploy of the built `_public/` folder (`netlify deploy --no-build`, never `--prod`): no build minutes, no IndexNow ping (that runs only on production builds). The PageSpeed run before the flip (D-37) waits for that preview.

### Not covered
- A real iPhone (Brent: navigation and Add to Home Screen on the draft deploy).
- VoiceOver or any screen reader.

### Run 4, second pass: the Christmas page (Dec 16, later)

Brent held the launch until the Christmas page was ready and approved the sequence: PR 145 (the Christmas data) merged into `main` (`ed44db4`; the one production build; the live Christmas page then matched `main` byte for byte), PR 146 (the scores and the Most Christmassy / Most good switch, D-46) caught up with that `main` (parity zero differences, GitHub green) and merged into `v2` (`b2d2266`), then `v2` merged into the cutover branch.

| Gate | Result |
|---|---|
| `python3 build.py` | Passes, N14 included. Cutover build **`07e65b2b6e7c`** (commit `c4baf7f`) |
| Parity, `main` `ed44db4` against the candidate | **Zero differences**, 13 cases |
| `python3 -m unittest discover tests` | 1,257 run, 2 skipped; the only failures are the two `test_accuracy.RealHistory` history tests (shallow checkout) |
| GitHub on `c4baf7f` | `tests`, `check` and `lighthouse` (12 pages, raised bar) pass |
| Data | `data.js`, `checked.json`, `history.json`, `logs/`, `prefetch/`, `scripts/extras/` byte-identical to `main`; `data/extras/` differs only by `v2`'s two `unconfirmed` trip stops (D-26) |

Brent is on his phone only, so the draft-deploy preview was not made. He chose to check the iPhone (navigation, Add to Home Screen) on the live site right after the merge, with the rollback ready (D-37). The PageSpeed run before the flip is skipped for the same reason; the three runs after the flip still apply.

## D-37. The 100s rule (Brent, Dec 11, 2026)

Brent wants all 100s on the live site after the flip, with a rollback if a page falls short.

**Before the flip.** With the Netlify Drawer off (G4), run PageSpeed mobile on the cutover PR's preview for the pages below. Everything must be 100 apart from SEO, which the preview's noindex holds down. Any other miss gets fixed before the merge.

**After the flip.** Once the cutover deploy is live and the old cache has handed over:

1. Run PageSpeed Insights (mobile) 3 times on each of these live pages: `/`, `/rhony`, `/wwhl`, `/widget`, `/about`, `/holiday-schedule`, `/extras/` and `/extras/watch/`.
2. Each page's median must be **100 in Performance, Accessibility, Best Practices and SEO**.
3. A page that misses gets one re-run of 3 more, because PageSpeed's mobile Performance score can move a point between runs.
4. Still under 100: **roll back that morning** using PLAN 7.4 (revert the cutover merge with a new commit, never a force-push). Then fix the cause on `v2` and cut over again. Brent approved the rollback in advance on Dec 11.
5. Record every score, including the misses, in `docs/v2/BUILD-LOG.md` (Phase 5).
