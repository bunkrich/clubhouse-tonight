# v2 release candidate: Afterglow complete (Dec 12, 2026)

The report Brent asked for in the Afterglow Completion Sprint. Honest, measured, never rounded up. The detail behind each line is in `BUILD-LOG.md` (steps 6, 7 and 8) and `CUTOVER-PREFLIGHT.md` (PR #100).

**Verdict: feature-complete and passing every automated check. It is not yet release-approved.** Four things stood between this and cutover, and all four needed Brent: his yes on three draft PRs, a real-iPhone pass, the routine wording, and the cutover date.

**Update, Dec 13 (Brent's answers):** yes to steps 7 and 8 (merged into `v2` in order, after step 6), yes to G3 (#110, merged into `main`) and to #100 (merged into `v2`; its decision is now D-37), and **keep Jan 4**. Still open: his one polish pass (D-35), the real-iPhone pass, and his word-by-word yes on the routine wording (#111).

## 1. What is finished

| Step | What | PR | State |
|---|---|---|---|
| 1 to 5 | Colours and icons, the show row, the Tonight card and day strip, the tab bar and More sheet, the Peacock view | #94, #95, #98, #103, #105 | Merged into `v2` |
| Audit | Dec 12 audit fixes | #106 | Merged into `v2` |
| 6 | Show pages and WWHL: open top, 66 px date tile, one tile build | #107 | Draft, waits for Brent |
| 7 | States: On now, Aired, the timeline's tick, quiet and holiday cards, sources in words, the page's light, reduced transparency | #108 (stacked on #107) | Draft, waits for Brent |
| 8 | DESIGN.md rewritten to Afterglow; Coming up cards; the Tonight rows' drift; a data trim for the budget | #109 (stacked on #108) | Draft, waits for Brent |

Every screen Afterglow's rules and canvas draw is now built. Nothing outside the approved design was added. The URLs, the feeds (`schedule.json`, `calendar.ics`, `sitemap.xml`, `widget.js`, `llms.txt`, `tonight.txt`) and the data pipeline are unchanged: parity holds the feeds byte for byte to `main`.

## 2. Test results and evidence

Run on `afterglow-8-design` (steps 1 to 8, the audit fixes and today's data), Dec 12, 2026, evening ET.

| Check | Result |
|---|---|
| `python3 build.py` | Passes |
| `python3 -m unittest discover tests` | **1,095 tests pass**, 1 skipped (11 min 10 s). CI (tests, `v2 checks`, Lighthouse, Netlify) is green on #108 |
| `python3 tests/parity/run.py` | **Zero differences**, 13 frozen-clock cases, 394 files; all 36 pages are on v2's code |
| Homepage weight (N01, gzip) | **41,609 of 42,000 bytes** (391 to spare). After step 5 it was 39,409 |
| Lighthouse, the repo's own config (7 pages, 3 runs, local headless Chromium) | **100 / 100 / 100 / 100 on all 7 pages** (median of 3, default mobile settings), no layout shift, homepage 46 KB transferred (budget 250 KB), no third-party requests |
| Contrast | Every pair the build measures passes (N20). New on Coming up: lowest 4.84 to 1 light, 6.0 to 1 dark |
| Widths | 430, 1180 and 1920 px, light and dark: no sideways scrolling, no page errors, on the homepage at 5 frozen moments (two shows, a busy night on air, a quiet night, Christmas Eve, a press report) and on 9 other pages |
| Reduced motion / reduced transparency | One switch stops every animation (held by a test); reduced transparency makes rows, pills and controls solid |
| Feeds and calendar | Byte-identical to `main` (parity) |
| SEO and redirects | Titles, descriptions, canonical and share tags compared by parity; `noindex` stays on while `src/stage.json` says preview (N14); the four old `/extras/ui/` addresses answer 301 (N12) |
| Contact form | `main`'s bytes, unchanged (N15) |
| Monitoring | Healthchecks, Discord and the incident responder are on `main` and untouched by v2 |

**Not tested, and can't be from here:** a real iPhone, Safari or WebKit (only Chromium is in this container), a screen reader, and the deploy previews' own scores (the Netlify drawer lowers them; G4).

## 3. Genuine launch blockers

1. **Brent's yes on #107, #108 and step 8** (D-33), and his one polish pass (D-35). Merge order 6, 7, 8. *Dec 13: all three approved and merged in that order (D-38). The polish pass is still open.*
2. **A real iPhone pass in Safari** (Notion task "Real iPhone Safari pass"). The plan requires it for steps 3 and 4 (the ring's mask, glass blur, the tab bar beside Safari's toolbar), and nothing has been seen in Safari yet.
3. **The daily routine's text.** `docs/routines/daily.md` step 11 tells the refresh to commit `prerendered.json`, and step 2 names `template.html` and `prerender.py`. v2 deletes all three. Left as is, the first refresh after the flip could fail. The new wording goes through a PR that lists it in `docs/routines/CHANGES.md`, and Brent approves the words. *Dec 13: drafted in #111 as `docs/v2/ROUTINES-AT-CUTOVER.md` (`main` owns `docs/routines/` and parity holds `v2` to its bytes, so the cutover PR applies it). Waiting for Brent's words.*
4. **The homepage budget is nearly full** (391 bytes). The build is safe (an over-budget build publishes nothing), but a busy January week could make a daily refresh fail its build and fire the alarm. Not a blocker for the flip itself; it is a watch item, and the next homepage feature needs a trim or Brent's call first.

**Not blockers, but should close before the flip:** G3 (Lighthouse reports never saved; *done Dec 13, #110 merged into `main`*), G4 (turn off the Netlify drawer, Brent), PR #100 (*done Dec 13: merged into `v2`, its D-32 renumbered D-37*), and the cutover PR's own list (Lighthouse pages and thresholds, README, the service-worker rehearsal).

## 4. Needs Brent's approval

- ✅ The three draft PRs, each with its "Claude's calls" list (yes, Dec 13).
- ✅ G3: a one-line PR to `main`'s `lighthouse.yml` (yes, Dec 13; #110).
- ✅ PR #100, renumbering its D-32 (yes, Dec 13; now D-37).
- 💜 The routine wording for `daily.md` and `weekly.md` (#111, word by word).
- ✅ The cutover date (below): Brent kept Jan 4 on Dec 13.
- 💜 His polish pass (D-35) and the real-iPhone pass.

## 5. The earliest responsible cutover date

The rules: no cutover in the holiday freeze, Dec 20 to Jan 3 (D-07); a weekday morning after the 6:13 AM run (PLAN, Phase 5); a few quiet days on the preview first (D-08). **Jan 4 remains in force until Brent changes it.** *Dec 13: Brent chose to keep Jan 4.*

**Challenging Jan 4: the earliest responsible date is Thu Dec 17**, with a go/no-go on Wed Dec 16. It works only if all of this happens:

| By | What |
|---|---|
| Sun Dec 13 / Mon Dec 14 | Brent reviews and merges #107, #108 and step 8, after his polish pass |
| Tue Dec 15 | Brent's iPhone pass in Safari, and the polish fixes it finds |
| Tue Dec 15 | Brent approves the routine wording, G3 and #100 |
| Mon to Wed | Two or three quiet days on the preview with the real daily data |
| Wed Dec 16 | Go/no-go: build, every test, parity, the service-worker rehearsal, preview PageSpeed with the drawer off |
| Thu Dec 17, after 6:13 AM ET | The cutover PR merges; PageSpeed 3 times on the 8 pages (the 100s rule); roll back that morning if any page misses |
| Fri Dec 18, Sat Dec 19 | Two supervised daily refreshes on v2 before the freeze |

**The case for Dec 17:** the engine has passed parity for days, every Afterglow screen is built, rollback is one revert that v1's service worker cleans up after, and two supervised refreshes come before the freeze.
**The case for Jan 4:** v2 would carry the holidays (Christmas Eve and New Year's grids are exactly where the new states are untested on real data), the schedule is very tight for a first iPhone pass, any problem during the freeze lands when Brent is least available, and D-08 chose "v1 carries the holidays" on purpose.

**Claude's recommendation: keep Jan 4,** unless Brent can do the iPhone pass by Tue Dec 15 and be around Dec 17 to 19. Then Dec 17 is responsible.

## 6. Deployment and rollback

**Deploy** (PLAN 7.4, Phase 5): one PR from `v2` into `main`, on a weekday morning after the 6:13 AM run. Before it: merge `main` into `v2` under the merge rule; flip `src/stage.json` to live, which removes the `noindex` header and `/v2-design/` (N14 checks all three move together); update the routines (approved words); widen `lighthouserc.json` to the pages and thresholds the pre-flight lists; record the service-worker rehearsal (serve `main`'s build, swap in v2's, check the old cache is gone, one reload, no mixed styles). Netlify deploys `main`, and IndexNow pings on success.

**After:** run PageSpeed mobile 3 times on `/`, `/rhony`, `/wwhl`, `/widget`, `/about`, `/holiday-schedule`, `/extras/` and `/extras/watch/`. Each median must be 100 in all four categories (one re-run allowed). Record every score in the build log.

**Rollback** (approved in advance, D-37): revert the cutover merge with a new commit, never a force-push. v1's service worker returns, deletes v2's caches and posts `ct-build`, and v2 pages listening for it reload onto v1 (tested in `tests/test_sw.py`). The data pipeline never changes, so the next refresh works on either side. Then fix on `v2` and cut over again.
