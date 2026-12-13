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

## D-37. The 100s rule (Brent, Dec 11, 2026)

Brent wants all 100s on the live site after the flip, with a rollback if a page falls short.

**Before the flip.** With the Netlify Drawer off (G4), run PageSpeed mobile on the cutover PR's preview for the pages below. Everything must be 100 apart from SEO, which the preview's noindex holds down. Any other miss gets fixed before the merge.

**After the flip.** Once the cutover deploy is live and the old cache has handed over:

1. Run PageSpeed Insights (mobile) 3 times on each of these live pages: `/`, `/rhony`, `/wwhl`, `/widget`, `/about`, `/holiday-schedule`, `/extras/` and `/extras/watch/`.
2. Each page's median must be **100 in Performance, Accessibility, Best Practices and SEO**.
3. A page that misses gets one re-run of 3 more, because PageSpeed's mobile Performance score can move a point between runs.
4. Still under 100: **roll back that morning** using PLAN 7.4 (revert the cutover merge with a new commit, never a force-push). Then fix the cause on `v2` and cut over again. Brent approved the rollback in advance on Dec 11.
5. Record every score, including the misses, in `docs/v2/BUILD-LOG.md` (Phase 5).
