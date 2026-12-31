# Clubhouse Tonight v2: decisions

Started Dec 7, 2026 (Phase 0). Read with `docs/v2/PLAN.md`.

**The rule for this file.** Only decisions Brent actually made count as decisions. Sections A, A2 and B hold those. Section D holds Claude's recommendations; each one says whether Brent agreed to it by name. New decisions are added at the bottom of their section with a date. Old entries are never rewritten; a changed decision gets a new entry that names the one it replaces.

**Contents**

- A. Decisions Brent made in Phase 0
- A2. Decisions Brent made after Phase 0
- B. Decisions carried in from before Phase 0
- C. Challenges raised under the "challenge us" rule
- D. Claude's recommendations
- E. Parked ideas and open items
- F. Phase 0 record

---

## A. Decisions Brent made in Phase 0 (Dec 7, 2026)

Each was asked as one question with Claude's recommendation. Brent agreed with the recommendation in every case.

### D-01. The failure alert uses the Healthchecks alarm

- **Decision.** P1 builds the alert on the Healthchecks alarm that went onto `main` on Dec 7. The earlier idea of 2 or 3 staggered GitHub checks is dropped.
- **Why.** GitHub's scheduled runs start hours late, so a GitHub schedule can't raise an alarm by 7:30 AM ET (see challenge Ch-1).
- **What P1 adds.** `manual_help_needed = yes` sends a failure ping. A daily row whose `UPDATED` isn't today sends a failure ping. `partial` never alerts. The logic is replayed against the last 7 days of real rows.
- **Brent's settings (his account).** Daily check on the schedule `13 6 * * *`, America/New_York, 75 minutes' grace (Brent confirmed this is done). Weekly check on `37 13 * * 6`, America/New_York, 2 hours' grace (not confirmed). The prefetch check stays as it is. Alerts must reach his phone.
- **Checked.** The three alarm secrets are set, and Brent's manual runs at 12:38 PM ET on Dec 7 pinged all three alarms.

### D-02. No headless Chrome in v2

- **Decision.** v2 drops headless Chrome and the saved-render fallback (`prerendered.json`). The build draws the homepage itself with the same code the browser uses. Homepage parity compares the facts on the page, not raw HTML.
- **Why.** The daily session has no Chrome, so v1 often ships a day-old baked page. Rendering in the build removes that path.

### D-03. Code applies Bravo's grid, as the first step of the morning routine

- **Decision.** A script runs first each morning. It is not run by the GitHub Action.
- **It may apply on its own:** times, runtimes, episode numbers, titles, and adding a missing episode or WWHL airing for a show already on the site.
- **It never does on its own:** delete a row, or add a show the site doesn't know. Those go to the AI with a flag and a written reason.
- **Undo rule.** After each fix it runs the comparison again. If the difference is still there, it undoes the fix and hands the item to the AI.
- **Proof.** A replay against the last 7 real mornings, then 1 to 2 live mornings.
- **Parked.** Letting the 2 PM prefetch apply fixes by itself waits until after cutover and needs its own decision.

### D-04. The AI never opens bravotv.com

- **Decision.** From P1 on, neither routine opens any bravotv.com page.
- **Tonight's schedule** comes from the Action's grid read that morning.
- **WWHL guests** stay "Listing" until the episode airs (TVmaze from the prefetch plus one more listing), then settle to "Confirmed" from Peacock's episode page.
- **Premieres and reunions** are "Confirmed" only from NBCUniversal's press site, Peacock or Bravo's grid. Otherwise they are "Reported".
- **Cost Brent accepted.** Fewer green "Confirmed" pills.
- **Why.** Bravo's `robots.txt` blocks AI crawlers by name, and nearly every pipeline failure in the last 14 days was an AI read of a Bravo page (PLAN 9.2).
- **Not checked.** Whether NBCUniversal's press site is readable by the AI.

### D-05. New meanings for `ok`, `partial` and `failed`

- **Decision.** From P1, with a dated note in the log guide. Old rows are never rewritten.
- **`ok`:** shipped; nothing left TBA that should be known; no stale fact; no open conflict; no help needed.
- **`partial`:** shipped, but something on the site is weaker than it should be.
- **`failed`:** nothing shipped.
- **An unreadable page** goes only in `fail-log.csv` and no longer changes the outcome by itself.
- **Why.** All 8 runs since Dec 1 were logged `partial`, so the word had stopped telling Brent anything.

### D-06. Extras joins the site's navigation in Phase 4

- **Decision.** Extras joins the main nav, the footer, `sitemap.xml` and IndexNow in Phase 4, with a shared header showing "Tonight" and "Extras". The header's look is settled in Phase D.
- **Condition.** The 3 doubtful trip pins and the 1 doubtful trip are marked unverified and hidden by default before Trip Atlas goes in the sitemap. (Count corrected Dec 8, 2026: `extras/BUILD-NOTE.md` lists 3 wrong pins and 1 doubtful trip, not 4 and 1. The doubtful trip, `rhoc-6-080`, is already `title-only` and hidden.) Researching the correct locations stays a separate content task.

### D-07. Order of work and the holiday freeze

- **Order.** Phase 0 PR → P1 into `main` (Brent then switches both scheduled tasks to the repo files; 1 to 2 live mornings) → Phase D mockups alongside P1's live mornings → P2 once P1 is proven (7-morning replay, then 1 to 2 live mornings) → Phase 1 once P1 and P2 are merged and the mockups are approved → Phases 2, 3A, 3B, 4, 5 → P3 after cutover.
- **Holiday freeze, Dec 20 to Jan 3.** No new pipeline step goes live: P1 and P2 are merged and proven by Fri Dec 18, or they wait until Mon Jan 4. No cutover before Jan 4. Work on the `v2` branch continues.

### D-08. v1 carries the holidays; v2 cuts over in early January

- **Decision.** P1, P2 and the Christmas page are live before Dec 18. v2 cuts over in early January after a few quiet days on the preview.

### D-09. Model and cost for the routines

1. Both routines stay on Opus 5.5 for now.
2. Cut cost on that model first: code takes the grid work, the routine text gets shorter, and there are fewer steps. The aim is roughly half, measured and not promised.
3. Trial Sonnet 5.5 on the daily routine for one week, after P2 has run for 2 weeks, with the Saturday deep dive as the judge. Switch only if there are no new errors. Brent flips the setting.
4. Log the measured cost of every run.
5. Brent removes the connectors both scheduled tasks don't need, keeping only the one that attaches the repo.

- **Measured.** The Dec 7 daily run cost $2.18 at API list prices (not Brent's bill): 47 steps in about 5.5 minutes, and about 84% of it was context.

### D-10. A public, measured cost log

- **Decision.** A new append-only `logs/cost-log.csv`, one row per run, covering both the routine runs and the build sessions.
- **Rules.** Each run records the measured numbers of the run before it. Never estimated; blank with a note if a record is unreadable. P1 backfills as far as records still exist.
- **Public.** The numbers are public in the repo and labelled "API list prices, not my bill".
- **Later.** `/logs/` is blocked from the site, so the dashboard Brent plans to build later will need a small public summary made from this file. After cutover it replaces the AI's self-counted search and page columns.

### D-11. The theme follows the device, with no switch button

- **Decision.** The site has a light and a dark theme and follows the device's setting. There is no switch button anywhere. The Extras toggle goes away in Phase 4.
- **How it came up.** Brent asked whether a light mode was needed and said he did not want a button.
- **Why automatic over dark-only.** The light theme already exists in the Extras styles; following the device is standard practice; and light text on dark is harder to read in daylight. Phase D shows both themes, and Brent can still drop light there.
- **Cost.** Every screen is designed and checked in both themes, and show colours need a darker version for light mode.

### D-12. Air times use the main text colour

- **Decision.** Air times are in the main text colour, bold, with tabular numerals, in both themes. Gold is for Peacock only. Phase D mocks one alternative beside it: yellow times in dark mode only.
- **Replaces.** v1's rule that air times are warm yellow (see challenge Ch-2).
- **Open again (Dec 8).** The look Brent picked on Dec 8 (D-17) shows the alternative: yellow in dark, plain in light. He has not said whether that replaces this decision. It is his call.
- **Replaced (Dec 8, later).** Brent picked the alternative: yellow in dark, plain in light. See D-18.

### D-13. Nine defaults adopted in one go

Claude recommended these; Brent agreed to all nine.

1. **Parity** builds a throwaway copy of that day's live site with the clock frozen and compares v2 against it. The live site's code is never touched.
2. **Source files.** New v2 sources live in one folder the public can't open. P1 also blocks two v1 files that anyone can download today (`holiday.py`, `bravo_grid.js`).
3. **Analytics.** Same two tools, same IDs. Every page reports under one `data-domains` value (`clubhousetonight.com,www.clubhousetonight.com`); today the homepage also lists the old `bravo.bunkrich.com` address.
4. **Speed check.** v2 pages must reach Lighthouse 95, 100 and 100 as each one moves over. The live site keeps today's thresholds until cutover.
5. **Homepage size.** The 36,000-byte limit counts the page plus its shared CSS and JS together. If the design can't fit, Claude reports numbers and does not loosen it.
6. **Extras data files.** Each gets its own build-failing limit: `world.json` 56,000 bytes, `trips.json` 16,000 bytes, both loaded after the page shows.
7. **Tests** use only what Python and Node ship with. `check.js` stays the one entry point.
8. **Logs.** Nothing is trimmed until after cutover, and only after Claude has read the Sunday "weekly stats" task. Old rows are never rewritten.
9. **Phase D starting points.** One design direction, real data from one frozen day, and Trip Atlas as the Extras mockup.

### D-14. The plan is settled

- **Decision.** Brent said the plan is settled. Claude then wrote `PLAN.md` and this file and opened one PR into `v2`.

### D-15. The plan is approved

- **Decision.** Brent approved the plan PR on Dec 7, 2026, and agreed to R-01 and R-02 by name. Claude then merged it into `v2`.
- **What this covers.** Sections A and B are decisions. R-01 and R-02 are now decisions too. R-03 to R-17 are part of the approved plan, but Brent was not asked about each one by name (see section D).

---

## A2. Decisions Brent made after Phase 0

### D-16. The homepage size limit is 42,000 bytes (Dec 7, 2026, during Phase D)

- **Decision.** The homepage limit goes from 36,000 to 42,000 bytes after gzip. It still counts the page plus its shared CSS and JS together. Claude asked one question and recommended raising it; Brent answered "yes raise it" in chat.
- **Replaces.** The number in D-13 item 5. The rest of item 5 stands: if a page can't fit, Claude reports the numbers and never loosens a limit itself.
- **Why.** 36,000 was a guard against creep, set on Dec 3 a few KB above where the homepage then sat. It was never a speed threshold. The live homepage was at 35,437 on Dec 7, with 563 bytes of room. Phase D's rough estimate put the v2 homepage near 38,100 if v1's script carried over unchanged, so fitting 36,000 would have meant rewriting working code to save about 2,000 bytes. 42,000 still arrives in the first two bursts of a fresh connection (about 43 KB). That last point is a networking rule of thumb; it was not measured on this site or on a real phone.
- **Not changed.** 12,000 for every other page, the Extras data limits, the Lighthouse targets and zero third-party requests.
- **Where it applies.** v2: PLAN 2.9 and check V04, built in Phase 1. The live site's `validate.py` still stops the build at 36,000. Changing that line is a change to the live build on `main`, so it was not done in the Phase D PR. Whether to change it before cutover was put to Brent as its own question.
- **Follow-up (Dec 7, same evening).** Brent's answer: the raise covers the live site too ("didn't we just agree to raise it to 42000?", then "push merge it"). The live check moved to 42,000 in its own one-line PR into `main`: [bunkrich/clubhouse-tonight#58](https://github.com/bunkrich/clubhouse-tonight/pull/58), merged on Dec 7 at 8:21 PM ET after its preview and checks passed. `v2` picks that line up when Phase 1 merges `main` in.

### D-17. The look is Neon Night (Dec 8, 2026, during Phase D)

- **Decision.** The v2 site's look is Neon Night: the live site's night sky, glow, gradients, glossy show tiles, rounded number face and line icons, on the v2 layout, with a light theme. Brent's words in chat on Dec 8: "I like the NEON NIGHT the best".
- **How it came up.** The first mockups (Dec 7) followed B-02, "the Extras look". Brent said he liked the live site's colours, gradients, glow and icon style better, and that he thought the rebuild would look better. He asked for options. Four looks went up on Dec 8: Neon Night, Liquid Glass, Marquee, and the first one, called Quiet.
- **Replaces.** The words "the Extras look" in B-02. There is still one design system for the whole site, but it is Neon Night, and Extras takes it. It also settles D-13 item 9 ("one design direction").
- **Not decided by this.** Brent picked the look as a whole. He has not ruled on these, so they stay open:
  1. **Air times (D-12).** Neon Night shows yellow times in dark and plain times in light. That is the alternative D-12 turned down. Until Brent says which he wants, the mockups show yellow in dark and D-12 is open.
  2. **The logo mark** is pink to amber again, as on the live site. Its amber end sits near Peacock gold.
  3. The other Phase D questions on the PR: header A or B, gold in the Peacock view beyond buttons, yellow show tiles near the gold rule, and the two-pane layout from 900 to 1439 px.
  4. **Approval.** Brent has not said "approved". He asked for a design board to comment on.
- **Cost.** The shared stylesheet grew from 8,783 to 10,160 bytes after gzip. The rough homepage estimate moved from about 38,300 to about 39,700, which is about 2,300 under the 42,000 limit (D-16). Cards blur what is behind them again, as on the live site; that costs more to draw than the plain cards in the first mockups and was not timed on a phone.
- **Where it applies.** `v2-design/ui.css` now holds one look. The other three were taken out of the mockups on Dec 8 and are still in the branch history (commits `086ed05` to `a4aaf25`). The final rules go into `DESIGN.md` (v2) once Brent says "approved".

### D-18. Six Phase D answers: yellow times in dark, header A, and four things kept (Dec 8, 2026, during Phase D)

- **Decision.** Brent answered the open Phase D questions one by one on a private answer page, with pictures of each option. The page sent his answers to the build session on Dec 8. His picks, with the label he chose in quotes:
  1. **Air times** are yellow in dark mode and the main text colour in light. ("Yellow in dark mode")
  2. **The logo mark** stays pink to amber. ("Pink to amber")
  3. **The shared header** is option A: the word "Clubhouse" plus a Tonight / Extras switch. ("A")
  4. **Gold in the Peacock view** stays on the ring around today's card, the Today heading and its "On Peacock now" tag, and the glow behind the page, as well as on the buttons. ("Keep them gold")
  5. **Yellow show tiles** (Below Deck, Wife Swap, Vanderpump Rules, RHUGT) stay yellow. ("Leave them yellow")
  6. **The iPad-size layout** is good as shown: from 900 to 1439 px the day cards stay in one column with the calendar and premieres beside them, and the 7-day strip starts at 1440 px. ("Good as shown")
- **Replaces.** D-12's rule for dark mode. D-12 said plain times in both themes; times are now yellow in dark only. The evidence in Ch-2 still holds for light mode (yellow on a light background is unreadable), so light stays plain. This entry also settles the header look that D-06 left to Phase D, and items 1 to 3 under "Not decided by this" in D-17.
- **What it does to "gold is Peacock only" (Claude's wording of the consequence, not Brent's words).** Gold on a button, a switch or a tag still means Peacock and nothing else. Three warm yellows that are not Peacock are now allowed, each seen next to the gold and kept by Brent: air times in dark mode, the amber end of the logo mark, and a show tile whose own colour is yellow. `DESIGN.md` (v2) should state the rule this way.
- **Also said, and not decisions.** The design board looked right on his device. On "anything else" he wrote: "it's looking good my guy! loving it". That is not "approved"; the answer page says on its send screen that it approves nothing.
- **Two notes that asked for something. Each is Claude's reading of a note, built into the mockups, and open until Brent answers its follow-up question.**
  1. On air times he added: "I also like the dark mode's "confirmed" can we have the same colors for light mode with the more fun bright color?" Bright mint words on a light card measure about 1.6 to 1, and readable text needs 4.5 to 1. So in light mode the dark theme's mint (`#4be8a0`) is now the pill itself, with dark green words (7.86 to 1). Unconfirmed follows: the dark theme's rose (`#ffa3b6`) as the pill, with dark red words (7.25 to 1). Listing and Reported stay grey. The other way to read the note, the dark-mode pill unchanged on a light card, is shown beside it in the follow-up.
  2. On the logo mark he asked: "should this have our logo in it? or is it too small?" It is not too small: the site icon is the same drawing at 16 px in a browser tab, and the mark is 22 px. The mockups now draw the icon's TV and play button on the pink-to-amber tile in dark ink. The full site icon (dark tile, neon TV) and the plain tile are shown beside it in the follow-up.
- **Cost.** The shared stylesheet grew from 10,167 to 10,513 bytes after gzip, almost all of it the drawing in the mark. The rough homepage estimate moved from about 39,700 to about 40,050, which is about 1,950 under the 42,000 limit (D-16).
- **Still open.** The two follow-ups above, and approval. Brent has not said "approved".
- **Where it applies.** `v2-design/ui.css` and the mockups (commit `138b1fd`). The options page now marks picks 1 and 3. The final rules go into `DESIGN.md` (v2) once Brent says "approved".

### D-19. Bright status pills in light mode, and the TV in the mark (Dec 8, 2026, during Phase D)

- **Decision.** Brent answered the two follow-up questions on the answer page on Dec 8, each with pictures of three versions. His picks, with the label he chose in quotes:
  1. **"Confirmed" in light mode** is a bright mint pill with dark words. ("Bright mint pill, dark words") The question said Unconfirmed would follow whichever he picked, so Unconfirmed in light is a rose pill with dark words. Listing and Reported stay grey. Dark mode does not change.
  2. **The mark** is the site icon's TV and play button, drawn in dark on the pink-to-amber tile. ("The TV on the pink-to-amber tile")
- **Turned down.** For the pill: the dark-mode pill unchanged on a light card, and the pale pill it had before. For the mark: the full site icon (dark tile, neon TV), and the plain tile.
- **Settles.** The two notes D-18 left open. They were Claude's reading of a note until this answer.
- **No change to the screens.** Both picks are what the mockups have shown since commit `138b1fd`. The cost is the one already given in D-18.
- **Still open.** Approval. Brent has not said "approved".

### D-20. The Phase D mockups are approved (Dec 8, 2026, end of Phase D)

- **Decision.** Brent approved the mockups as they stood after Revision 4 (commit `1716be6`). His words in chat on Dec 8, about 6:45 PM ET, with the rebuilt design board open: "let's go with this. it looks good!"
- **How it was read (Claude's reading, said back to Brent the same hour).** The message before his listed three open questions and asked him to say "approved" if nothing else looked off. He did not use that word and did not answer the three one by one. "Let's go with this" is taken as approval of what the mockups show, which answers the three as "keep it as shown":
  1. Everything v1's homepage shows stays on the v2 homepage, regrouped under Coming Up, Schedule Notes and About This Schedule. No plan change.
  2. The hover and motion set stays as built.
  3. Nothing is trimmed for size now. The estimate stays close to the 42,000 limit (D-16) and Phase 1 and 2 still have to measure the real page.
- **What it covers.** The look, layout, colours, type and motion on the 16 mockup pages, in light and dark. That includes the items listed as "Claude's calls" in `docs/v2/BUILD-LOG.md`: Brent saw each on the screens and approved the screens. He did not discuss them one at a time, and any of them can still be reopened with a comment.
- **What it does not cover.** Product code (none exists yet), the real homepage weight, anything not mocked (Past 7 days, the Watch guide, Episode cards), and behaviour on a real iPhone, Safari or Firefox. Claude's checks all ran in desktop Chromium, and there was no step-by-step phone check.
- **What follows.** The final rules are written into `DESIGN.md` (v2) in the same PR, the mockup stylesheet is cleaned of rules that later rules override, and PR #57 merges into `v2`. Phase 1 can start once P1 and P2 are merged into `main` (PLAN, Phase 1).

### D-21. Two known-failure sizes measured again after Extras Phase 2 (Dec 9, 2026, after Phase 1)

- **Decision.** The two page-size rows on v2's known-failures list (`src/checks/day_one.py`) are measured again: the RHOBH season 1 guide goes from 15,174 to 15,201 bytes after gzip and the Trip Atlas from 12,613 to 12,633. Claude asked one question with three options and recommended this one. Brent picked it: "Re-measure the 2 rows".
- **Why it came up.** `main`'s Extras Phase 2 ([bunkrich/clubhouse-tonight#74](https://github.com/bunkrich/clubhouse-tonight/pull/74)) added an "Iconic" link to the Extras menu and footer and a label on the brand link. Both pages were already over the 12,000 budget and on the list. The list says a listed page may not get worse, so merging `main` into `v2` stopped the build. `v2` takes `main`'s Extras pages as they are until Phase 4 (PLAN 2.4), so the pages could not be made lighter on `v2`.
- **Turned down.** Making the two pages lighter on `main` first. Leaving `v2` unmerged until the Phase 2 session.
- **Not changed.** The 12,000 limit. The rule itself: a listed page may not get worse than its recorded number. Both pages stay on the list as over budget, with Phase 4 as the fix.
- **Covers these two numbers only.** It is not a standing permission. If Extras work on `main` makes a listed page heavier again, the merge stops again and the question goes back to Brent.
- **Done in the same merge, no decision needed.** The Watch guide's title row came off the list, because `main` shortened that title to 62 characters and the list only shrinks.

### D-22. Three answers after Phase 1 (Dec 9, 2026)

- **Decision.** After the merge from `main`, Claude put three questions to Brent, each with a suggestion. His answer in chat on Dec 9, about 2:20 PM ET: "1. Yrs 2. Sure 3. Yes tighten". "Yrs" is read as yes.
  1. **`reconcile.py` stays as `main` has it until cutover.** It does not move to the one loader before then.
  2. **The size budget for the shared CSS and JS is set in Phase 2,** when a real page uses them.
  3. **Check N03 is tightened to cover capital letters,** once `main` has its fix for the capital-letter gap.
- **Replaces.** For 1: the line in PLAN 4.2 that lists `reconcile.py` among the readers that move to the loader. The merge rule (PLAN 2.4, always take `main`'s `reconcile.py`) stands, and the two no longer disagree. For 2: the plan's "set in Phase 1 once measured".
- **Why.**
  1. `main` owns `reconcile.py` and the daily refresh runs it. A `v2` copy that reads the data another way would conflict at every merge.
  2. Phase 1 measured only the tokens and the skeleton: 3,135 bytes of CSS and 722 of JS after gzip. The components are not written yet, so a number now would be a guess.
  3. Real requests on Dec 9 showed that `/Data/extras/franchises.json`, `/Scripts/extras/validate.py` and `/Build.py` open on the live site while their lowercase addresses answer 404. Netlify matches a rule by exact case and then finds the file in any case. N03 reads the rules by exact case, so it passes anyway.
- **Not decided by this.** How `main` closes the gap. That question is with Brent in another session, and N03 follows whatever is chosen there.
- **Where it applies.** 2 is Phase 2's to do. 3 is done at the first merge from `main` after the fix lands.

### D-23. Brent's phone check of Phase 2 (Dec 10, 2026)

- **Decision.** Brent opened the Phase 2 preview on his iPhone on Dec 10 at about 9:30 AM ET and answered in chat with three screenshots. Four things change on the homepage:
  1. **Every row starts closed.** His words: "I don't like the episodes being open on load. I think they should start closed." The Peacock view used to open today's rows once they were on Peacock (Claude's call 8 in the Phase 2 entry of the build log, taken from the mockup `home-peacock.html`). The live site starts them closed too.
  2. **The top bar reaches the top of the screen.** His words: "The top bar doesn't go to the top." On his phone the area behind the clock was the flat page colour and the bar under it showed the purple glow, with a hard line between them. The bar now starts in the page colour and turns to glass on the way down.
  3. **The countdown numbers glow again.** His words: "I also missed the glow on, like, the numbers for the countdown for the new shows. I kind of missed that." In dark the numbers wear the show's colour with a soft glow, as on the live site. Light keeps plain numbers: the live site has no light theme, and a bright colour on a pale cell fails contrast.
  4. **A Source link names its source and sits higher.** His words: "The source, I feel like it should say the name of the source for the link, and it should be kind of up a little higher."
- **Replaces.** For 1: the two open rows in the approved mockup `v2-design/home-peacock.html`, and Claude's call 8. For 3: the plain white numbers in the approved mockups. `DESIGN.md` sections 4.1, 4.5 and 5 carry the new rules.
- **Claude's readings, for Brent to overrule.**
  - 2 is read as the colour seam. A web page cannot draw behind a phone's status bar in Safari. It can only match the colour the phone paints there.
  - 3 is done as the show's colour plus a glow, because that is what the live site does. For a yellow show (Wife Swap) the numbers are yellow, which widens D-18's "a show tile whose own colour is yellow" by one use. White numbers with a coloured glow are the other way to do it.
  - 4 uses the name in front of the colon in the Sources list ("Bravo: Winter 2026 schedule" gives Bravo), else the site's address (epguides.com). The link reads "Source: Bravo".
- **Not decided.** His third note ("Cooking up" and "so far", whose "hierarchy seems off, like it's part of the card") came through voice typing and Claude could not tell which two headings he meant, so nothing was changed and the question went back to him. His note that text-heavy pages are hard to read is for a later phase (those pages are not migrated yet); it is a task in Notion. His note about one icon per site on the Discord form messages is a change on `main`, outside this phase.
- **With it, no decision needed.** The styles had no `env(safe-area-inset-*)` at all, though the page asks for the whole screen (`viewport-fit=cover`) and `DESIGN.md` section 3 says the side padding is safe-area aware. The bar, the page's sides, the footer and the skip link now keep clear of the notch and the home bar, as the live site does.

### D-24. Brent approves Phase 3A as shown (Dec 10, 2026)

- **Decision.** Claude's report on PR #89 ended with five questions. Brent answered in chat at about 5:40 PM ET: "looks good, approve all". PR #89 is approved and was merged into `v2`.
- **How it was read.** These three are approved as the PR shows them:
  1. **`/holiday-schedule` keeps the look it was built with.** It had no approved mockup: one card a night in the holiday colours, two columns on wide screens.
  2. **The updated date is the pill at the top** ("✓ Updated Dec 10"), as on the homepage. The weekday and the year are no longer shown on these pages.
  3. **Show pages have no "✓ Confirmed" pills and no trailer link,** as on v1. The approved mockup `v2-design/show.html` shows both; on this point the built pages replace it.
- **Not decided.**
  - Whether the pills or the trailer link should be added later. The question was "want them added later?" and "approve all" does not say yes to new work. Nothing is planned.
  - Which pages his "text-heavy" note meant. No pages were named, so the Notion task stays open.
- **Not seen by Claude.** Whether he opened the preview on his phone before answering. He did not say.

### D-25. Brent approves Phase 3B; the thank-you line stays for now (Dec 10, 2026)

- **Decision.** Claude's report on PR #91 ended with three questions. Brent answered in chat at about 7:05 PM ET: "1. approved 2. that is fine for now... 3. let's do that later or now". PR #91 is approved and was merged into `v2`.
- **How it was read.**
  1. **PR #91 is approved** as shown.
  2. **The contact form's thank-you line stays as it is for now:** "Thanks, your message was sent! 💌". DESIGN.md left it to Brent to keep or rewrite; "for now" means it may be rewritten later.
- **Not decided.** When to add the two mockup-only extras (the widget preview picture on `/widget`, the status-tag key on `/about`). He wants them and left the timing open ("later or now"). Claude's call: later, as a small PR of their own, so the PR he approved was merged as he saw it. Each one adds something v1's page does not show, so that PR lists it as a difference made on purpose.
- **Not seen by Claude.** Whether he opened the preview on his phone before answering. He did not say.

### D-26. Phase 4 is split in two; the doubtful trip pins change on v2 only (Dec 11, 2026)

- **What was asked.** Before building Phase 4, Claude stopped and asked four things: how to split the phase, what to do with `extras/make.py`, where to mark the doubtful trip pins, and what to do with Extras pages that have no approved mockup.
- **Decision.** Brent answered in chat on Dec 11 ("1. 2", "2. What ever you think is best's for our project", "3. Sure", "4. Perfect. We can perfect later") and then picked two options in a follow-up question.
  1. **Two phases: 4A, then 4B.** 4A is the shared Extras look plus five pages: the hub (`/extras/`), Christmas, Trip Atlas, RHOBH season 1 and Iconic. 4B is the watch guide and its 13 franchise pages; the old `extras/ui/` files are deleted there, not before.
  2. **The doubtful trip pins are marked on v2 only.** The stops are marked unverified in `data/extras/editorial/trips.json` on the `v2` branch. The live site keeps showing them until cutover.
  3. **Pages with no approved mockup are built from the approved Neon Night parts** (Iconic, RHOBH season 1). He judges them on the preview and they can be polished later.
- **Left to Claude: `extras/make.py`.** He said to do what is best for the project. Claude's call: keep it as the one entry point for Extras. Two of `main`'s workflows call it, and `v2` may not edit a workflow `main` has. It still builds the 14 watch pages with v1's code, and hands the five migrated pages to v2's builder.
- **What "the 3 doubtful pins" came to.** `extras/BUILD-NOTE.md` names three: RHOA S6 Mexico (pinned inland), RHONY S9 Mexico (pinned only at Tequila) and RHONY S6 Montana (pinned at the Missoula airport). The RHOA stop was already marked unverified on `main`. So the data changes in two places only: the stops of `rhony-9-041` and `rhony-6-032` now say `unconfirmed`.
- **A side effect he has not ruled on.** v2 hides a pin when its stop is unverified. `main` only hid whole unverified trips. Seven confirmed trips already had an unverified stop on `main` (listed in `extras/BUILD-NOTE.md`), so v2 hides 9 pins by default, not 3. The page says "9 unverified pins hidden" and "+ Unverified" shows them all, dashed. Claude built it this way because a pin we cannot stand behind should not look confirmed; Brent can ask for only the 3.
- **Claude's calls under this decision, not Brent's.**
  - **Events on the Extras pages** use the 19 names that already exist: `nav` on the header links, `peacock` on the Peacock buttons, `source` on the Christmas source links and the trip card's source link, `section_open` on the folds. No new name was added. N08 holds it: a Peacock button that reports nothing fails the build.
  - **The service worker saves an Extras page when it is visited,** never at install (PLAN 7.2.6), and saves `extras.css` and `trips.js` the first time a page asks for them.
  - **`extras.css` and `trips.js` are separate files,** loaded only by Extras pages, so the two shared files stay inside their budget.

### D-27. Brent approves Phase 4A; 9 pins stay hidden, the titles and colours stay (Dec 11, 2026)

- **How it was asked.** Brent asked for questions to come as pop-up windows from now on ("Please start asking me questions like that with pop-up windows"). Claude asked four in one pop-up at about 12:40 PM ET, after GitHub's checks on PR #92 were green. He picked one option for each.
- **Decision.**
  1. **PR #92 is approved** ("Approve, merge it"). Claude merged it into `v2`.
  2. **Trip Atlas keeps 9 pins hidden by default** ("Keep 9 hidden"): any pin whose stop is unverified, not only the 3 the plan named.
  3. **The three shortened titles stay** ("Keep all three"): the hub's, the Christmas page's and RHOBH season 1's.
  4. **The five proposed show colours stay for now** ("Keep for now"): RHOBH, RHOA, RHOC, RHOM and RHOD. He can change any of them later. They were still not compared with Bravo's key art.
- **Standing preference.** Questions and decisions for Brent go in a pop-up when the session has one. `CLAUDE.md` now says so.
- **Not decided.** The two test changes listed in the PR (the day-one list tests use a made-up row; the token test accepts the map's three colours). They were in the PR he approved, but he was not asked about them one by one.
- **Not seen by Claude.** Whether he opened the preview on his phone before answering. He did not say.

### D-28. Phase 4B: all 14 pages from the approved parts; `extras/ui/` deleted with 301s; `watch.json` capped at 4,000 bytes; arrow keys on the timeline (Dec 11, 2026)

- **How it was asked.** Before building Phase 4B, Claude stopped, as asked, and put four questions in one pop-up. Brent picked the recommended option for each.
- **Decision.**
  1. **The look: "Build all 14".** The Watch guide and its 13 franchise pages have no approved mockup. They are built from the approved Neon Night parts, he judges them on the PR preview, and they can be polished later (the same rule as D-26).
  2. **The old `extras/ui/` files: "Delete + 301s".** The four files are deleted. Each of their addresses was public on v1, so each answers with a 301 to the v2 file that took over its job. Check N12 is not loosened and no line leaves `src/checks/v1_addresses.txt`.
  3. **`watch.json`'s budget: 4,000 bytes** after gzip. The file is 2,970 today.
  4. **Timeline keys: "Arrows, like Trip Atlas".** One Tab stop for the whole timeline. Up and Down move between franchises. Left and Right walk a franchise's seasons and show and speak each one. Home and End go to the first and last season. Enter plans that franchise.
- **Where the plan and his message disagreed.** His message said to delete the old `extras/ui/` files. PLAN 2.6.1 and check N12 say every address v1 served keeps answering, and four of those files are on that list. Claude said so before building; answer 2 settles it.
- **Claude's calls under this decision, not Brent's.**
  - **Where each 301 goes:** `extras.css` to `/assets/extras.css`, `extras.js` to `/assets/site.js`, `plan.js` and `watch.js` to `/assets/watch.js`. Nothing links to the old addresses; a 301 to a working file of the same kind was the closest honest answer.
  - **The controls come first on a phone.** On `main` the plan card is above the controls. On v2 the controls are first in the page, so on a phone you pick a city and a pace and the answer is right under your thumb. On a wide screen the two sit side by side, as on `main`.
  - **The plan card is a glass card lit by the franchise's colour,** not v1's solid gradient ticket (DESIGN.md: a show's colour means that show).
  - **The planner reports no event.** N08 allows 19 names and none fits a planner control; a new name needs Brent. The season table's fold reports `section_open`, like every fold.
  - **Two new show colours and one code:** Dubai `#c8e66a` / `#55741a` with the tile code `DXB`, and D.C. `#b4c7e0` / `#3d5578`. Neither show is on the schedule, so there was no colour to reuse. They pass the contrast rule (N20) and are proposals, like the five in D-27.
  - **A tap on a season bar says which season it is** in a line under the timeline (a phone has no hover, and `main` only had a tooltip). The tap plans nothing; the franchise's name does that.
  - **The planner's code:** the math (`plan.js`) moved unchanged to `src/render/plan.js`; the HTML it draws is `src/render/watch.js`, used by the build and the browser alike; the page script is `src/ui/watch.js`. All three are built into `/assets/watch.js`, which only the Watch guide loads.
  - **`extras/make.py` refuses to build if a file is back in `extras/src/` or `extras/ui/`.** A merge from `main` that changed one of them must be ported to `src/`, not ignored.
- **Not decided.** How far to slim RHOBH season 1 (see the build log: markup alone saved 33 bytes; more means saying less).
### D-29. Phase 4B approved; the "D.C.." headline is fixed on v2; RHOBH season 1 is left as it is (Dec 11, 2026)

- **How it was asked.** With PR #93 open, Claude put three questions in one pop-up. Brent picked one option for each.
- **Decision.**
  1. **PR #93: "Approve, merge it".** Claude merges it into `v2` once GitHub's checks are green.
  2. **The D.C. guide's headline: "Fix it in this PR".** `main` prints "Where to start D.C.." with two full stops. v2 prints one. Parity needs no entry for it: it reads a line without its closing full stops, so the two headlines are the same fact. `main` keeps its typo until cutover.
  3. **RHOBH season 1: "Leave it for now".** It is 11,812 bytes, 188 under the budget. Nothing more is cut. If a later change pushes it over, the build stops and says so.
- **Not decided.** The look of the 14 pages beyond approving the PR, the two new show colours, and whether the planner should report an event: he approved the PR that holds them and said nothing more about them.

### D-30. Afterglow replaces Neon Night, built in 8 steps of stacked draft PRs; the answers for steps 1 and 2 (Dec 11, 2026)

- **How it was asked.** Brent sent the build message "Afterglow build, steps 1 and 2 of 8" with his Afterglow rules and build plan (a Claude Doc) and its design canvas. Before building, Claude put eight questions in two pop-ups. Brent picked the first option for each.
- **Decision.**
  1. **The look: Afterglow.** It replaces Neon Night (D-17) one step at a time: colours and icons, the show row, then steps 3 to 8. Until a step lands, that part keeps its Neon Night rule.
  2. **Scope of steps 1 and 2: "Yes, build this".** Step 1 is colour tokens, show colours and show icons, with no layout change. Step 2 is the show row. Nothing from steps 3 to 8 or from Phase 5. Feeds, `schedule.json`, the sitemap and every page address stay as they are.
  3. **PRs: "Stack, all into v2".** One draft PR per step, each branch built on the one before, every PR aimed at `v2`. Nothing merges before the cutover, and nothing merges without Brent's yes.
  4. **Show colours: "Afterglow + fix clashes".** Afterglow's 14 colours win in dark mode. A show it does not list (Dubai, D.C., RHOC, RHOM, RHOD, RHUGT and the 8 schedule-only shows) keeps today's colour and the icon the data names. Where one sits too close to another (RHOD, RHOC), Claude proposes a new colour and Brent judges it on the PR.
  5. **Token tests: "DESIGN.md's table".** Step 1 rewrites DESIGN.md's token table. The test that held the tokens to the Phase D mockups is retired with a note. `/v2-design/` stays as history. The contrast check gets stricter, never looser.
  6. **Budgets: "Trim, then report".** If a step goes over a size budget, first remove the Neon Night styles that step makes dead. If it is still over, stop before the PR and report. No budget is loosened.
  7. **Tokens: "Everything on canvas".** The page background, the text greys, the show colours, white air times in dark mode (D-18's warm yellow is retired), the softer Peacock gold, and the switch and brand colours move to the canvas's values in step 1.
  8. **The row in the meantime: "New row, both views".** Step 2's row is drawn in the Bravo view and the Peacock view. The Peacock view's own changes wait for step 5; status pills stay as today's pills until step 7.
  9. **Icons: "Added, seen in step 2".** The icon set, the show-to-icon list and their tests land in step 1. The first place they are drawn is step 2's row.
- **Not decided.** The light-mode colours Claude picked for RHOBH, RHORI, Summer House and Married to Medicine; the new RHOC and RHOD colours; the three drawn icons (crown, tv, glass); and anything in steps 3 to 8. They are listed under "Claude's calls" in the build log for Brent to judge on the PR.


### D-31. Afterglow step 3: the Tonight card and the day strip, on today's layout (Dec 11, 2026)

- **How it was asked.** After steps 1 and 2, Brent wrote "I thought the menu was going to be hidden". Claude answered that the phone menu is replaced by the tab bar in step 4, and asked in a pop-up which step to build next. Brent picked "Step 3, as planned". Before building, Claude put four more questions in a pop-up. Brent picked the first option for each.
- **Decision.**
  1. **Next step: step 3.** The Tonight card (ring, glow, timeline, alignment) and the day strip, as a third draft PR built on step 2 and aimed at `v2`.
  2. **Layout: "Keep today's layout".** The Tonight card is redrawn at the top and the other nights stay in a column under it, 7 cards across on wide screens. No sideways swipe. The swipe and the separate Week screen wait for step 4, with the tab bar. PLAN 2.10.6 stands: day cards are one column or a 7-day strip, never anything in between.
  3. **Day strip: "Tap jumps to that night".** A tap on a tile scrolls to that night's card; an earlier day turns on Past 7 days first. Shown on phones and tablets, hidden on wide screens where the 7 cards already are a strip.
  4. **New words: "All three".** The pill ("Starts in 20 min"), the timeline and the Peacock line ("Both land on Peacock tomorrow at 6 AM"). Parity lists them as new v2-only lines. The pill counts down each minute. The timeline covers shows that start before midnight; a 3:00 AM WWHL stays in its row.
  5. **Quiet night: "Plain card now, rest in step 7".** Step 3: no ring, no glow, "Tonight" in plain text, and today's "Nothing new tonight" line. The next-episode row and the new sentences wait for step 7.
- **Not decided.** Everything listed under "Claude's calls" in the build log's step 3 entry: the pill's other wordings ("On now" with no end time, "Next in…"), "this morning" after midnight, the card tint held to 12% by the contrast check, 11 px as the smallest text, 14 tiles in place of the canvas's 15, and the Peacock view's Today card wearing its shows' colours. Steps 3 and 4 need a real iPhone before they merge (the build plan's own note).

### D-32. Afterglow step 4: the tab bar jumps down the page, on every page; the swipe is a later feature (Dec 11, 2026)

- **How it was asked.** After step 3, Claude asked in a pop-up what to build next. Brent picked "Build step 4". Before building, Claude put three more questions in a pop-up. Brent picked the first option for two and wrote his own answer for the third.
- **Decision.**
  1. **Next step: step 4.** The Bravo / Peacock switch in the top bar, the bottom tab bar and the More sheet, as a fourth draft PR built on step 3 and aimed at `v2`.
  2. **Tabs: "Jump down the page".** The homepage stays one long page. The Week and Coming up tabs scroll to those sections. Every tab is a real link and works with JavaScript off. No separate Week or Coming up screen, so no page address changes.
  3. **Where: "Every page".** The homepage, the show pages, WWHL, Extras, About and the rest get the same tab bar on phones. Desktop gets no tab bar: the header carries the links, with a labelled More.
  4. **The swipe between nights: a later feature.** Brent's words: "can we mark it as a feature for later, so build it for that feature to be added later cleanly". Step 4 does not build it. What it leaves ready: one function, `goNight(id)` in `src/ui/home.js`, is the only place that moves the page to a night. The day strip and the Past 7 days link both go through it, so a swipe only has to call it. It is logged in Notion as an idea.
- **Not decided.** Everything listed under "Claude's calls" in the build log's step 4 entry: the Bravo / Peacock switch showing in the top bar on the homepage only; which links the More sheet holds and their words; no header link for Sources or Lineup; the tab bar turning into header links at 900 px; 11 px tab labels; the logo's second word in colour; moving the homepage-only styles into their own file to stay inside the size budgets. Steps 3 and 4 need a real iPhone before they merge (the build plan's own note).

### D-33. Afterglow steps 1 to 4 merge into `v2` (Dec 12, 2026)

- **How it was asked.** Brent told Claude to merge the four Afterglow draft PRs.
- **Decision.** PRs 94, 95, 98 and 103 were merged into `v2` in stack order on Dec 12 (v2 at `b2dfd20`). This replaces "nothing merges before the cutover" (D-30) for Afterglow: a step's PR merges into `v2` once Brent says yes to that PR. Nothing Afterglow goes to `main` before the cutover. By merging, Claude's calls on PR 103 went in as built; Brent can still ask for any of them to change.
- **Not decided.** The real-iPhone look at the tab bar, the More sheet and the ring is still Brent's to do.

### D-34. Afterglow step 5: the Peacock view (Dec 12, 2026)

- **How it was asked.** Brent's message starting step 5, with his decisions already made.
- **Decision.**
  1. **Peacock rows** use the same build as the show row, with no time and no colour bar. The icon sits at the left.
  2. **Every Peacock row starts closed.**
  3. **An open row** has the arrow flipped up, the summary, the Peacock line with a small gold dot (secondary text colour, for contrast), and small pills: Show page and Watch on Peacock (30 px tall, 44 px tap area). No calendar pill.
  4. **Gold only ever means Peacock.** The main Peacock button keeps its soft gold glow; no other new glows.
  5. Work as a draft PR (`afterglow-5-peacock`) into `v2`, inside every size budget, merged only with Brent's yes.
  6. **Answered in the pop-up after the PR opened (Dec 12):** the Peacock line keeps the row's own words ("Aired on Bravo Sun 8:00 PM ET") with the gold dot in front; the small Watch on Peacock pill in an open row keeps the soft gold glow; the row's link pill says "Show page" everywhere, WWHL and the Bravo view included.
  7. **Answered one at a time in pop-ups (Dec 12), all as built:** the small pills are used in the Bravo view's open rows too; the coming pill (`Peacock · Mon 6 AM`) has no play triangle, which is only for Watch; the icon is 24 px in a Peacock row and 20 px in the 7-day strip; Today's card in the Peacock view keeps its gold "Today" and its shows' colour ring; a WWHL row has no gold-dot line; and CLAUDE.md's merge rule stands (take `main`'s data, never its generated files over `v2`'s).
  8. **Brent approved merging PR 105 into `v2`** once its checks pass (pop-up, Dec 12).
  9. **Asked for while the PR's checks ran (Dec 12):** a card's edge light comes in softer under the mouse (now 0.7 s on a gentle ease-in-out; it leaves at 0.35 s); an open row gets more room around it (18 px below it, 16 px at the bottom of its panel); and opening a row animates its icon in a "cooler" way; and a quiet Today card (nothing new) gets more room at its bottom (16 px under its heading, was 12 px). How it looks is Claude's call. Brent's first look (Dec 13): the row jumped and moved down on a tap, and the animations needed work. So the row you tap never moves (the extra room is below it only), the panel grows open and shrinks closed, the time glides instead of hopping, and the icon's spin lost its overshoot. The edge light's 0.7 s fade-in is the one stated exception to DESIGN section 6's 0.2 to 0.35 s.
- **Not decided.** Nothing left from step 5.

### D-35. Polish in one pass after step 8 (Dec 13, 2026)

- **How it was asked.** Brent, in chat during step 5's checks: "i think it would be better to finish all the steps then do a singel pass of everything".
- **Decision.** Afterglow steps 6 to 8 are built as planned, without stopping to fine-tune looks and motion. Once step 8 is in `v2`, one polish pass goes over the whole site (spacing, motion, small looks), before the cutover.
- **What stays from step 5's tweaks.** The four Dec 12 asks are in (D-34 point 9), with the opening made smooth so a tapped row no longer jumps. Anything more Brent noticed goes to the polish pass.

---

### D-36. Afterglow step 6: the show pages (Dec 13, 2026)

- **How it was asked.** Brent, after step 5 merged: "start step 6". The step's rules are the Afterglow plan's, written before Brent picked the look (D-30), and the approved Show and WWHL mockups.
- **Decision.**
  1. **The top of a show page is open, with no bubble.** A band of the show's colour and its icon pattern runs behind the header. The top bar has a dark fade behind it in dark mode and the logo word uses a lighter pink to lilac (`#ffb6e0` to `#dccbff`).
  2. **The next-episode date sits in a 66 px square tile.** Coming Up and the season so far use one tile build.
  3. **WWHL is the show page build in cyan.** A late-night airing reads "Late night · airs Mon 3:00 AM ET".
  4. **Section headings are plain text** with no colour bar.
  5. **Watch on an aired tile** is 22 px tall with 10.5 px words and a 44 px tap area, inside the row height. The day and date are centred in their column.
  6. Work as a draft PR (`afterglow-6-shows`) into `v2`, inside every size budget, merged only with Brent's yes (D-33). No fine-tuning before step 8 (D-35).
  7. **Answered one at a time in pop-ups after PR 107 opened (Dec 13), all as built:** the two changed wordings ("Late night · airs", a capital on the card's line) stay, and parity reads v1's words as the same; the site's words stay ("Coming Up", "Season 7 So Far", "Tonight's schedule", "Watch on Peacock"), with no "Season 7" or "Airing now" pills; the card's Peacock drop stays the small coming pill, not a gold-dot line; the light-mode date tile is a pale tint of the show's colour (the bright tile is dark mode's); the "Updated" pill sits on a solid backing on show pages; the holiday page stays as it is; "Tonight" stays visible on a card whose line starts with it.
  8. **Brent approved merging PR 107 into `v2`** once its checks pass (pop-up, Dec 13).
- **Not decided.** Nothing left from step 6.

### D-37. All 100s on the live site after cutover, or roll back (Dec 11, 2026)

Brent, in chat: yes to making "100s on the live domain" an official cutover rule, with a PageSpeed run right after the switch and a rollback if any page falls below 100. Claude's additions, not yet decided by Brent: the median of 3 runs per page, one re-run before a rollback, and the eight-page list. All three are in `docs/v2/CUTOVER-PREFLIGHT.md`. (Written as D-32 in PR 100 on Dec 11; `v2` had already given D-32 to Afterglow step 4, so it was renumbered on Dec 12 with Brent's yes.)

### D-38. Afterglow is complete; the cutover stays on Jan 4 (Dec 12, 2026)

- **How it was asked.** At the end of the Afterglow Completion Sprint, Claude asked Brent three questions in pop-ups, with the release-candidate report (`docs/v2/RELEASE-CANDIDATE.md`).
- **Decisions (Brent, Dec 12, 2026, evening ET).**
  1. **The cutover stays on Mon Jan 4, 2027.** Claude had set out Thu Dec 17 as the earliest responsible date and recommended keeping Jan 4; Brent kept Jan 4. v1 carries the holidays (D-08).
  2. **Yes to Afterglow steps 7 and 8** (PRs 108 and 109), merged into `v2` in order once step 6 (PR 107) was in and their checks passed, with Claude's calls as listed in each PR.
  3. **Yes to three pre-flight items:** G3 (a PR to `main` so Lighthouse keeps its reports), renumbering and merging this pre-flight PR (D-37), and a draft of the routines' new wording for him to approve word by word.
- **Still open.** Brent's single polish pass (D-35) and the real-iPhone Safari pass, both before the cutover.

### D-39. Step 8's five calls, as built (Dec 13, 2026)

- **How it was asked.** PR 109 listed five calls Claude made while building step 8 and marked them "Needs Brent". Brent went through them in pop-ups in the step 6 session on Dec 13, 2026, which passed his answers to the step 7/8 session; he then had PR 109 merged.
- **Decisions (Brent, Dec 13, 2026). Yes to all five, as built:**
  1. **The wash drift stays on the Tonight card's rows only**, not every row.
  2. **A show's neon marks keep their faint light in dark mode** (icon, countdown numbers, tile, bar). The glow rule still limits glow to the Tonight card, the switch and the main Peacock button; DESIGN.md calls these marks the show's neon colour, not a glow.
  3. **Listing shares Reported's solid outline** on Coming up.
  4. **Links on a colour wash are ink and underlined.**
  5. **Keep the 9-day data trim** on the homepage's data, with `FIRST` saying when tracking began.
- **Held by** `tests/test_coming.py` (1, 3, 4 and 5). Point 2 changed nothing: it keeps the look steps 2 to 6 built, whose colours check N20 measures.

### D-40. The polish pass (Dec 13, 2026)

- **How it was asked.** Brent, after step 8 merged and PR 111 was in: "do both" (the routines wording and the polish pass, D-35). PR 111 had already merged with his yes in the other session, so this is the polish pass. Claude went over every page kind (17) at 430, 1180 and 1920 px, dark and light, and asked Brent the calls in pop-ups, one at a time.
- **Decisions (Brent, Dec 13, 2026).**
  1. **Use Claude's list.** Brent had nothing of his own to add ("Nothing, use your list").
  2. **A quiet Tonight card fits what it holds.** It kept a two-show card's height (398 px below 1440 px) so the day strip stayed put night to night, which left an empty patch at its foot. Brent: "Shrink to fit".
  3. **Every page top is left-aligned.** The Extras hub, Iconic, Christmas and the Watch guide had a centred top; the rest of the site is left-aligned. Brent: "All left-aligned". The Extras hero keeps its size.
  4. **The holiday page gets the show pages' open top, and only the top.** A festive red band (`--c1:#e8263f`) with a tree drawn in it (a new line icon, `tree`, in `src/render/looks.json`), and the title with no badge. Its night cards stay as they were, so its facts and words do not change. Brent: "Top only".
  5. **Brent approved merging PR 113 into `v2`** once its checks passed (pop-up, Dec 13: "Yes, merge it").
- **Claude's fixes under rule #1, with no call to make:**
  1. **One back link.** About, `/widget`, `/developers` and the holiday page had a teal "← Tonight's schedule"; the show pages have "‹ Tonight's schedule" in ink. All use the show pages' one now (`.back`, in `src/ui/kit.css`).
  2. **The Extras row in the bar fades at its right edge** on a phone, so a name it cuts off reads as "more this way"; end padding lets the last name scroll clear. Its rules moved from `src/ui/kit.css` (which the homepage loads) to `src/ui/extras.css` (only Extras pages have the row).
- **Weight.** The homepage went from 41,626 to 41,510 bytes compressed (490 left of 42,000): the Extras row's rules and the holiday page's old badge top left the shared stylesheet, and the back link joined it.
- **Not changed.** Headings keep `main`'s words and case ("Put it in your calendar" next to "Coming Up"): words are `main`'s until the cutover. The real-iPhone Safari pass (D-38) is still open.

### D-41. Brent's iPhone findings (Dec 13 to 14, 2026)

- **How it was asked.** Brent looked at the `v2` preview in Safari on his iPhone on Dec 13 and logged three findings and a question about a dark default in Notion (the task "Afterglow iPhone polish: top strip, headings and Tomorrow card spacing"). Claude asked in a pop-up what to do; Brent chose **"Just the 3 fixes"**.
- **Decisions (Brent, Dec 13, 2026).**
  1. **Fix the three findings now** (branch `afterglow-iphone`, a draft PR into `v2`).
  2. **The theme keeps following the phone (D-11).** No dark default and no theme switch for now; it can come back later as its own decision.
- **The three fixes.**
  1. **The strip behind the status bar.** In light mode it was navy on his iPhone, under a white-lilac bar. Every page now has a fixed strip in the page colour (`--bg`: `#f1ecff` light, `#08051c` dark) behind the status bar, the height of the safe area, above the top bar (`body::after` in `src/ui/kit.css`). It is `main`'s own fix (`template.html` has the same strip), in both themes' colours. Safari on iPhone tints the very top from a fixed element there. Not reproducible here: this container has no Safari, and a desktop browser has no notch, so Brent checks it on his iPhone.
  2. **"Put it in your calendar" and "Coming Up" start where the words in their card do**: 19 px in (the card's 18 px padding and its 1 px edge), at every width. Only these two headings changed, as Brent asked.
  3. **On a phone (under 600 px) the other nights' cards come out to a 10 px gutter** (6 px wider each side), **and their rows get the Tonight card's inner padding** (14 px above and below, at least 64 px tall). The Tonight card is unchanged, so it now sits 6 px further in than the cards under it.
- **Weight.** The homepage went from 41,523 to 41,609 bytes compressed (391 left of 42,000).
- **Still open.** Brent's check on his iPhone, in light and dark, after which the Notion task can be ticked. The real-iPhone Safari pass (D-38) as a whole is still open.

### D-42. The consistency pass: one set of spacing, statuses and surfaces (Dec 13, 2026)

Brent used the Afterglow preview on his iPhone and handed over one list of findings ("Afterglow Final Design Consistency Pass", written up from his notes by ChatGPT and pasted by him). It asks for a consistent site, "not another redesign". This entry says what the list settles, what it replaces, and which details are Claude's and still his to judge.

**What the list asks for, in short.** Shared spacing and component tokens; section headings that line up with the words in their cards; more room inside cards; a full-width day strip; a quieter Peacock line for what is coming; a gentle gradient when a row opens; one trailer component; no blue outline or flash on More; an Extras menu like More in place of the sideways row; coloured Confirmed and Reported pills; cards that open their show's page; a guest-first WWHL page; one footer. It keeps the Tonight card, the More sheet's look, the show pages' direction, the data, and the glow rule (D-30).

**What it replaces.**

| Before | Now |
|---|---|
| The coming pill: neutral grey glass (D-36, DESIGN 4.2) | Plain words beside an empty gold ring. The gold dot fills in when the episode is out |
| On Coming up a status is a shape, not a colour (Brent, Dec 11; D-39) | One set of coloured pills on every page: mint Confirmed, sky Reported, rose Unconfirmed, grey Listing. The word is always there |
| "Holiday weeks" on the radar stays plain (step 8) | It wears the holiday page's red and tree, so its words line up with the others |
| The other nights' rows have the Tonight card's padding (D-41) | More: 18 px at the side, 17 px above and below, 12 px apart |
| Two headings are inset by hand (D-41) | Every section heading is, by one rule |
| The Extras pages' row of links that scrolls sideways (phase 4A; polished in D-40) | A button that names the page, and a menu |
| The non-affiliation line repeated above the footer on /about, /developers and /widget | Said once, in the footer. /widget still names Scriptable, which the footer does not |

**Claude's choices inside the list, for Brent to judge on the preview.** None of these was asked for by name:

1. Sky blue for Reported (`--rep`). Amber was free but too close to Peacock gold.
2. The empty gold ring as the sign for "coming to Peacock".
3. Opening a row slides its own colour across to the far edge (0.7 s) instead of adding a new gradient.
4. The trailer tile names the site it opens, because the Wife Swap "trailer" is an article on bravotv.com with the video in it. It has a film strip, not a play triangle: the triangle is Watch on Peacock's alone (D-34).
5. A radar card for a show with no page of its own opens its Watch guide in Extras. Summer House and Married to Medicine have neither, so those cards open nothing.
6. The Extras menu button sits at the right end of the top bar.
7. The top of a show page is one flat tint (22% of the show's colour in light, 32% in dark) from the status bar to the foot of the top bar, with no line under it.

**Not done, on purpose.** Recaps stay a separate proposal: nothing new is fetched, written by AI or loaded from another service. Headings keep `main`'s capitals until cutover, because parity compares the words.

**Merged.** Brent said "Yes, merge it" in chat on Dec 13, 2026, and PR 116 went into `v2` with every check passed. Claude's own choices above stay open for Brent to change.

### D-43. Brent's second iPhone round (Dec 14, 2026)

Brent looked at the `v2` preview on his iPhone on Dec 14 and wrote eight notes in chat, and a ninth while the work was under way. His words are quoted; what each one replaced is beside it. The PR into `v2` is for him to approve.

| Brent's note | Before | Now |
|---|---|---|
| "let's cut the little TIMELINE on the bottom of TODAY", "it's just too much" | The Tonight card's timeline (D-31) and its tick (step 7) | Gone, with its script and styles |
| In light mode the navy bar at the top "is there" | D-41's fixed strip, which Safari does not read | The top bar has a colour of its own. Cause: Safari paints that strip from the bar and only re-reads it on a change of theme if the bar itself has a colour. Reproduced in Safari's engine on a Mac: opened in dark, switched to light, the strip stayed `#08051d` |
| "why don't EARLIER episodes have Peacock links?" (WWHL) | Only the last 8 nights had a button, here and on `main` | Every earlier night with an episode number has the same button, to the same page |
| Small Town Trouble is "TOO BROWN", "more NEON orange" | 32% of its orange in navy | Its own neon orange (`#ff5f1f` in dark, `#ff7a1a` in light) and its own strength at the top of its page |
| The text at the top of the show pages should be as "wide as the bubbles" | Inset to the words in the cards (D-36) | From the cards' left edge, and on a phone to their right edge |
| "more space between that blurb and first CARD" | 16 px | A section's space, 36 px |
| "THE GRADIENT cards with the SHOW info, need to be a little transparent", "too saturated" | 20 to 24% of the show's colour on near-solid glass | 13% in light and 17% in dark (`--lit`), on glass you can see the page through |
| "old styling on the CARDS for 'season 1' of RHORI" | Flat colour blocks and a glowing line on the left edge | The show pages' glass |
| "the today bubbles go out further than the lower bubbles" | The other nights were 6 px wider each side on a phone (D-41) | Every card has the same edges. 13 more pages were measured: all even already |

**Claude's choices inside the notes, for Brent to judge.** The two orange values and their strength. The neon-sign stars at the top of the Small Town Trouble page in dark, and only there. The same card cleanup on the Christmas picks and the Watch guide's plan card, which wore the same glowing line. The homepage's own rows keep their stronger wash: the note was about the show pages.

**A narrow exception in parity.** `main` has no Peacock button on WWHL's earlier nights, so parity lets `v2` add one there and nowhere else: those words, to the one address `main`'s own page gives for WWHL on Peacock (`V2_WWHL_PK` in `tests/parity/facts.py`, held by `tests/test_facts.py` and `tests/test_parity.py`). It follows D-42's card links. Brent's yes to the PR is the yes to this.

### D-44. The final polish pass: one menu, a wider strip, steady Peacock cards (Dec 15, 2026)

Brent's Dec 15 visual review (the approved brief in Brent HQ, "Recover Dec 15 visual review") asked for one pass over every public page. The PR into `v2` is a draft for him to approve; nothing here is on `main` or live.

| Brent's ask | Before | Now |
|---|---|---|
| Remove the bottom tab bar and the desktop row of links; "the same top-right Liquid Glass dropdown on every screen", consistent line icons, every route reachable | A tab bar under 900 px, links in the bar from 900 px, a More sheet, and a separate Extras menu (D-32, D-42) | One round glass button at the bar's top-right on every page and width, opening one sheet in three groups (Schedule, Extras, Site), each link with a line icon. The Bravo / Peacock switch stays in the bar, beside the button |
| Raise the seven-column breakpoint; a readable minimum card width | The 7-day strip from 1440 px, where a day card was 179 px | Two panes up to 1839 px; the strip from 1840 px, where a card is 241 px (253 px at 1920) |
| Section headings at the outer left edge of the card | Inset to the card's words (D-42) | At the card's edge, on every page |
| Remove the dots under the day tiles | One dot per show | No dots. The count is still said to screen readers |
| Peacock cards jump when they open and close | Three causes, measured frame by frame: the title went from one line to wrapped, the panel's padding changed at the end of the close, and a margin collapsed through the panel | In the Peacock view a title shows up to two lines whether the row is open or shut (Bravo rows keep their one line, which opens to the full title as before); the padding is the same at both ends; the panel is its own block (`flow-root`). The close now shrinks in one smooth run |
| "Put it in your calendar" to the bottom | In the side pane, under the week | The last section of the page, before the footer |
| Earlier episodes: even gaps | The drawer's cards touched (the `::details-content` slot ate the grid gap) | The drawer's cards sit in their own grid, the same gap as every list |
| Watch guide: awkward pill wrapping; the toggles' words off centre | A ragged wrap; words at the left of each half | The franchise pills on an even grid, two columns on a phone; each toggle's words centred in equal halves |
| Cast trips: separate Season and Episode columns | "S2 Lanai, Hawaii … S2 E17" in loose lines | One card, three columns (Season, Destination, Episodes); a screen reader still hears each line as before |
| Extras: no emoji | 🗓️ 🎄 ✈️ 🃏 | The menu's line icons |
| Every season table: no scrollbars | The table scrolled both ways inside its card | The franchise table fits with no scroller; the Watch guide's wide table scrolls sideways only, and only under 375 px |
| Season One: tidy the organisation | "2010–2011" broke over two lines; the badge key was loose lines | Tile numbers are sized by their tile; the badge key is a card, one badge a line |

**Claude's choices, for Brent to judge.** The footer's list of links is gone: the menu has every link, and the Season 1 guide was 6 bytes from its 12,000-byte budget with both. The menu's groups and words. The 1840 px breakpoint (1,600 to 1,839 px keeps two panes, 860 px of cards and a wide side pane). In the Peacock view, an episode title in a shut row shows two lines at most (it was one, then wrapped in full on opening); a title longer than two lines still opens to its full length, so only those rows grow. Bravo rows are unchanged. Giving every row two lines is Brent's call.

**Left for Brent to decide.** On the radar: three options are in the PR, with the current cards kept until he picks one.

### D-45. On the radar: Option A, and Brent keeps Claude's D-44 choices (Dec 15, 2026)

Brent approved PR 142 (D-44) in chat on Dec 15 ("looks good!", then "Yes, merge #142" in the question pop-up). In the same pop-up he picked **Option A** for On the radar and kept all four of Claude's D-44 choices: the footer list gone, the menu's groups and words, seven columns from 1,840 px, and two-line titles in the Peacock view only.

- **Option A:** a plain card (no wash) led by the show's icon, white, on a 52 px tile in its two colours; the status at the right; the line in `--mute`; the source a 13 px underlined link in `--mute`. B (poster cards) and C (a timeline by month, which needed a new field in the frozen `data.js`) were not chosen.
- **Reunions get it too** (Claude's call, by rule #1): a Reunions card is the same card as an On the radar card. Events and After shows keep their look.
- `tests/test_coming.py` holds it.


### D-46. The Christmas guide: ranked by how Christmassy, with a second order by drama (Dec 15, 2026)

Brent watched the guide's #1 (RHONJ S7 E1, "Jingle Bells and Prison Cells") and said it wasn't very Christmas. The list was ranked by fame (the Dec 6 "iconic" picks), not by how much Christmas is on screen. In chat on Dec 15 he asked for the most Christmassy order with a reason for each place, then: "the page should have filters like by most Christmassy or most good", picked a 0-10 Drama Meter for "most good" in the question pop-up, and said "update the website with all that changes".

- **Data (on `main` and `v2`, identical):** `holiday.json` re-ranked; `playlistRank` is the Christmas order. Two optional fields, `christmasScore` (setting 3, screen time 3, sparkle 2, heart 2) and `dramaScore` (iconic moment 4, fight heat 3, rewatch fun 3), 0-10 in halves. The New Year's Eve and Lunar New Year rows have none and sit last. The top 8 picks follow the new order, with new blurbs in our own words and Peacock links checked Dec 15. RHOBH S12 E11 added (Diana's Christmas party starts there): 30 episodes.
- **Page (`v2` only):** every scored episode says both scores; the full list has a `.seg` switch, "Most Christmassy" (the built order) and "Most good" (drama, ties by Christmas, then the Christmas order). The script moves the rows and renumbers them, so a screen reader reads them as shown. Without JavaScript the switch stays hidden. No new event is counted.
- **Claude's calls, for Brent to judge:** both rubrics and every score (editorial, from Bravo's and Peacock's episode pages and published recaps, not from watching); the tie rules; Christmas as the default order; the switch inside the "All 30" fold, not above the picks (the picks are the Christmas top 8 either way); the styles written into the page, because the Season 1 guide has 11 bytes of room left under its budget and every Extras page loads the shared `extras.css`. No public rating fits "most good": TVmaze shows no votes on these episodes, and IMDb's data is for non-commercial use only.
- **Left for Brent:** NYC S13 E12 scores 1/10 (it is only Luann pitching her song); keep it or cut it.

## B. Decisions carried in from before Phase 0 (Dec 6 to 7, 2026)

These came with the master prompt and the run guide. Phase 0 did not reopen them except where section C says so.

| ID | Decision | Date |
|---|---|---|
| B-01 | Rebuild the whole site on the same data, with a design phase first | Dec 6 |
| B-02 | One design system for the whole site: the Extras look (the look became Neon Night, D-17, and is becoming Afterglow, D-30) | Dec 6 |
| B-03 | A targeted pipeline upgrade: P1 and P2 alongside the site work, P3 after cutover. The data format stays | Dec 6 |
| B-04 | Lean first replaces "no cookies ever" (PLAN 2.2) | Dec 6 |
| B-05 | The Christmas page leads with the top episodes and sourced blurbs, has no planner, and ships to `main` on its own before v2. Shipped Dec 7 | Dec 6 |
| B-06 | The unlisted beta page (`beta/slc-receipts`) is kept and designed into v2 | Dec 6 |
| B-07 | Brent or Claude may merge. Claude merges only once Brent says he approves that PR | Dec 6 |
| B-08 | The run guide sets which model and effort each build session uses | Dec 6 to 7 |
| B-09 | Claude Code runs in cloud sessions, not on Brent's Mac | Dec 7 |
| B-10 | v1 is frozen as the branch `v1-prototype` at `28008a3`. No tag; the branch is never moved | Dec 6 |
| B-11 | Content: RHONY S13E13 "Ho Ho Holidays" counts as "sort-of Christmas"; RHOBH S12E12 is a holiday episode; RHODC S1 is not | Dec 6 to 7 |
| B-12 | Christmas page Peacock links: the exact episode page when found on Peacock, otherwise the show's verified Peacock page. Never a guessed link | Dec 7 |
| B-13 | The contracts from the Dec 7 review are hard rules (PLAN 2.7) | Dec 7 |
| B-14 | No product code until Brent approves the Phase D mockups | Dec 6 |

---

## C. Challenges raised under the "challenge us" rule

### Ch-1. The failure alert should not depend on GitHub's schedule

- **What was decided.** A failure alert by about 7:30 AM ET, to be built from 2 or 3 staggered GitHub checks.
- **Why it is wrong.** GitHub starts scheduled runs hours late on this repo, so a scheduled check cannot raise an alarm on time.
- **Evidence.** Scheduled prefetch runs, planned time against actual start: Dec 5, 4:20 AM ET → 1:05 PM ET. Dec 6, 2:47, 3:47, 4:47 and 5:37 AM ET → 11:38 AM, 12:29 PM, 1:18 PM and 1:50 PM ET. Dec 7, none had started by 12:34 PM ET. Runs started by a push or by hand began at once.
- **Alternative.** A dead man's switch outside GitHub: the routine's own push pings Healthchecks, and Healthchecks raises the alarm when a ping is late or reports failure.
- **Cost.** One free account in Brent's name, which he had already created.
- **Outcome.** Accepted by Brent on Dec 7, 2026 (D-01).

### Ch-2. Air times cannot stay warm yellow

- **What was decided.** v1's `DESIGN.md`: air times are warm yellow (`#ffd25a`), and gold is for Peacock only.
- **Why it is wrong.** v2 has a light theme and one design system, and the two rules can't both hold there.
- **Evidence.** Yellow `#ffd25a` on the light background `#f5f5f7` has a contrast of 1.32 to 1 (1.44 to 1 on white); readable text needs 4.5 to 1. A readable dark amber (`#9a6a00`, 4.35 to 1 on `#f5f5f7`) is the Extras system's light-mode Peacock gold. In dark mode the Extras Peacock gold is `#ffd25a`, the same value as v1's time yellow.
- **Alternative.** Times in the main text colour, bold, in both themes; gold stays Peacock-only. One alternative mocked beside it in Phase D: yellow in dark mode only.
- **Cost.** The dark theme loses some of v1's neon warmth.
- **Outcome.** Accepted by Brent on Dec 7, 2026 (D-12).

---

## D. Claude's recommendations

These are Claude's calls on things the documents did not settle. R-01 and R-02 change what the site can show, so Brent was asked about them by name and agreed on Dec 7, 2026 (D-15). The rest are part of the plan Brent approved, but he was not asked about each one by name. Phases follow them, each phase PR lists the ones it relied on, and Brent can change any of them at any time.

| ID | Recommendation | Why | Status |
|---|---|---|---|
| R-01 | **A morning with no fresh grid.** Start the grid read again, up to 3 times. If there is still no grid read today and a TV listing agrees with tonight's and tomorrow's rows, tag those rows "Listing" with today's check date and log `partial`. If nothing can be checked, change nothing, set `manual_help_needed = yes` (which raises the alert) and say what is needed | D-04 removes the AI's live check of Bravo's page, which was the fallback. Without a ladder, a failed grid read would block the whole morning's update. This tightens the rule: a row is never shown as confirmed today unless Bravo's grid was read today | Agreed by Brent, Dec 7, 2026 |
| R-02 | **Owner sources for premieres and reunions.** Add Peacock and Bravo's grid to the sources that can back "Confirmed", to match D-04's wording. Keep the old Bravo-page sources in the list only until every existing check date has run out (at most 14 days), then remove them in P3 | D-04 named these sources in words; this is the exact change to `check.js`. Adding a source loosens a rule, so it is listed here for an explicit yes | Agreed by Brent, Dec 7, 2026 |
| R-03 | **Checks on every PR into `v2`.** One new workflow file on `v2` that runs the tests and parity when a PR opens. No schedule, no secrets, nothing installed beyond what GitHub's runner has. `v2` never edits a workflow that exists on `main` | Proof on every PR instead of only in the session that wrote it | In the approved plan; not asked by name |
| R-04 | **No files move before cutover.** New code goes in `src/`. `build.py`, `check.js` and the kept v1 modules stay where they are | File moves would collide with the daily refresh and Track P on `main` | In the approved plan; not asked by name |
| R-05 | **A stage flag** (preview or live) that one check reads: while preview, the noindex header must be present; once live, the header and `/v2-design/` must be gone | Makes the cutover check enforceable in both directions | In the approved plan; not asked by name |
| R-06 | **The service worker cache name keeps the `ct-` prefix** | v1's and v2's workers then clean up each other's caches, so cutover and rollback are both clean | In the approved plan; not asked by name |
| R-07 | **Homepage parity uses a headless browser** in build sessions and CI only, never in the daily build. If no browser is found, parity fails loudly | v1's homepage is drawn by JavaScript, so its facts can only be read by running it | In the approved plan; not asked by name |
| R-08 | **A build check that append-only logs never lose or change a row** | Turns a written rule into an enforced one. It tightens a rule, so Claude can add it without asking; listed for the record | No answer needed |
| R-09 | **A new append-only `logs/grid-apply-log.csv`** recording every fix the P2 script applies, undoes or hands over | Proof of what code changed and why | In the approved plan; not asked by name |
| R-10 | **Track P sessions write their build-log entry in the PR body.** The next `v2` session copies it into `BUILD-LOG.md` with the PR link | `BUILD-LOG.md` lives on `v2`; Track P works on `main` | In the approved plan; not asked by name |
| R-11 | **Day-one failure lists.** When the size and title checks first walk `extras/`, the v1 Extras pages already over budget go on a dated list with the phase that fixes each. The check fails if a listed page gets worse, a new page goes over, or the list is not empty at cutover | The alternative is switching the check on late, which would hide new regressions | In the approved plan; not asked by name |
| R-12 | **Doubtful trip pins are marked unverified with the `status` fields `trips.json` already has** and are hidden by default | The smallest change that meets D-06's condition (no new field needed; corrected Dec 8, 2026) | In the approved plan; not asked by name |
| R-13 | **Cost-log columns:** `date`, `kind`, `minutes`, `model`, `steps`, `tokens_new`, `tokens_reread`, `tokens_written`, `tokens_out`, `cost_usd_list`, `cost_by_model`, `session`, `note` | Plain names, as Brent asked, and enough for the later dashboard | In the approved plan; not asked by name |
| R-14 | **Shared CSS and JS are served from `/assets/`** with the build ID in the address | A saved page always gets its own build's files | In the approved plan; not asked by name |
| R-15 | **The mockup index has theme and width switches.** They are a review tool for Phase D only | Lets Brent flip through both themes on one phone without changing its settings. The site itself still has no switch (D-11) | In the approved plan; not asked by name |
| R-16 | **D-04 applies to the weekly deep dive too** | The decision said "the AI", and both routines are AI runs | In the approved plan; not asked by name |
| R-17 | **If P2 is not proven by Dec 18,** whether Phase 1 may start before P2 merges is put to Brent at that time | The rule says P1 and P2 merge before Phase 1; the freeze could make that cost two weeks | Not needed unless P2 slips |

---

## E. Parked ideas and open items

**Parked (each needs its own decision later).**

- Letting the 2 PM prefetch Action apply grid fixes by itself. After cutover (D-03).
- Letting the Action read WWHL guests from Bravo's WWHL page, so guests could be confirmed before airing. Not checked whether that page lists them.
- The cost dashboard. Brent plans to build it later; the cost log is designed to feed it (D-10).
- Researching the correct locations for the doubtful trip pins, and the rest of the Extras content backlog (PLAN, Phase 4, "out").
- Map tiles for Trip Atlas, My Shows, per-show calendars and next-season predictions. Left out on purpose until after cutover.

**Open items for Brent.**

- Confirm the weekly Healthchecks check is on its schedule (D-01).
- After P1 merges: switch both scheduled tasks to the one-line prompts and remove the unneeded connectors (D-09).
- Before P3: share the text of the Sunday "weekly stats" task (D-13).
- Tell Claude if any recommendation from R-03 to R-17 in section D should change.

---

## F. Phase 0 record (Dec 7, 2026)

**Read.** Every build script, generator and check (`build.py`, `check.js`, `validate.py`, `reconcile.py`, `history.py`, `calfeed.py`, `showpages.py`, `aifiles.py`, `weekly.py`, `holiday.py`, `prerender.py`); `data.js`, `checked.json`, `history.json` and the prefetch files; `template.html`, the service worker, the widget, the hand-written pages and the beta page; `netlify.toml`, the IndexNow function, `robots.txt` and the manifest; the three workflows; every Extras source, style, script and data file and `extras/BUILD-NOTE.md`; `DESIGN.md`, `README.md`, `CLAUDE.md` and everything in `docs/v1/`; all six logs and the prefetch run log; the live text of both scheduled tasks; and the run guide and phase prompts.

**Measured.** Page and file sizes (PLAN 1). The Dec 7 daily run's cost (D-09). Contrast ratios for the time colours (Ch-2). GitHub's scheduled-run delays (Ch-1).

**Done.**

- Confirmed `v1-prototype` exists at `28008a3`. It was not recreated or moved.
- Fast-forwarded `v2` to `main` at `82e1f35`. `v2` had no commits of its own, so this was a plain fast-forward and nothing was rebuilt. The existing tests passed (12 of 12) and `check.js` passed.
- At Brent's instruction, merged the Christmas page PR into `main` once its preview, Netlify checks and speed check had passed.
- Wrote `docs/v2/PLAN.md` and this file. No product code was written.

**Not tested.** See PLAN section 12. The main ones: the frozen-clock shims are a design, not a prototype; the 36,000-byte homepage budget and the Lighthouse targets can't be measured until pages exist; the cost-log backfill has only been tried on one run; and whether NBCUniversal's press site is readable by the AI is unknown.

### D-45. The menu moves, and its button becomes an X (Dec 16, 2026)
Brent asked for motion when the menu opens and for the three lines to turn into an X. The sheet's layout moved from `.mn:popover-open` to `.mn` (inside `@supports selector(:popover-open)`) so it can animate out without jumping; only `display` still turns on with `:popover-open`. The button's drawing is now one `<i>` and its two ends instead of an SVG (78 bytes less on every page). Open and close motion is in DESIGN.md section 6; `tests/test_tabs.py` holds it. Not testable here: how Safari on an iPhone draws the exit (it may close the sheet at once); the preview is the check.

### D-47. Quieter Tonight rows, honest past nights, glyph-only radar icons, a wordless menu button (Dec 20, 2026)
Brent, from the live site: the On now row's coloured outline and stronger wash made one row look unlike every other, so On now is now only the word, its pulsing dot and the icon's pulse. A row that has aired, on any night, says "Aired on Bravo <day> <time> ET" and drops the Confirmed pill (it happened); a WWHL row in the Peacock view says when it aired or airs on Bravo, like an episode's. On the radar and Reunions lose D-45's 52 px gradient tile and its glow: the show's icon alone, 28 px, in its colour. The menu button is the three lines at every width (the word "Menu" from 900 px is gone; its `aria-label` stays). DESIGN.md sections 4 and 5 and `tests/test_tabs.py`, `tests/test_coming.py`, `tests/test_states.py` moved with it.

### D-48. The day-of Tonight card on phones (Dec 21, 2026)
Brent asked what someone opening the site on the day wants: what's on tonight. After a mock-up (a big countdown, then a timeline under the rows, both turned down; filled icon tiles swapped for bare glyphs) he picked a card where the shows lead, with the countdown kept as the small pill, and chose phones and small tablets only (under 900 px). On the Tonight card's tall rows the glyph sits at the left, the time is a small line over a 21 px name, the colour bar goes, and the episode's summary shows under the title until the row opens. The summary is the data's own `syn` text, copied into the closed row and hidden from screen readers (the panel keeps the fact). Desktop and iPad landscape are unchanged. DESIGN.md 4.5.

### D-49. Bravo's own social posts confirm premiere and reunion dates (Dec 18, 2026)

The Dec 12 deep dive asked whether a post on Bravo's Instagram or X should count as confirmation for premiere dates (Wife Swap S2 and RHONJ S15 sat on "reported" though Bravo itself had announced them). Brent, Dec 18: "we could take that as confirmed too". A post from @bravotv / @BravoTV, read on the account or quoted word for word with a link in a story read that day, is now an owner source (`bravo_social`) for premieres and reunions, beside NBCUniversal's press site, Peacock and Bravo's grid. Fan accounts and paraphrases still only back "rep". Episodes, WWHL airings and guests keep their owners. Logged in `docs/routines/CHANGES.md`.

### D-50. Calendar events keep one ID for good (Dec 24, 2026)
The Dec 23 audit (DATA-11, UX-15) found that `calendar.ics` named an event by its episode number, or by its date and time when it had none. Filling in a number or a time changed the ID, and WWHL's numbers restart at 1 each season, so `wwhl-1` would name a different episode every year. Brent said yes on his to-do page ("if you agree? i don't really get it"), to Claude's advice to switch before WWHL returns. An event is now named by its show and its Bravo date (WWHL: its viewing night); a second new episode of one show on one date gets `-2`. The cost: every event is replaced once in a subscriber's calendar, and an episode that moves to another date becomes a new event. This replaces PLAN 2.2 item 2's "UIDs must never change" for this one switch; N10 holds the new IDs. `tests/test_output_rules.py`; the fixture lists were re-recorded.

### D-51. The two mock-up extras are built: widget preview and status-tag key (Dec 26, 2026)
D-25 left the timing open; Brent asked for them in chat on Dec 26 ("do it all! ... push and merge the changes if it passes the tests"). `/widget` now opens with the Large and Medium widgets drawn in HTML from the build's `schedule.json`, the feed the real widget reads, by widget.js's own rules (`src/build/wpreview.js`, look in `src/pages/widget.css`). `/about`'s "How it stays accurate" carries the key: the four status pills with what each means and the words a row uses in their place. Claude's calls, not Brent's: the preview is never live (no LIVE, no dimmed aired rows) since a built page cannot know when it is read; words are at least 11 px and the dim grey and any too-dark show colour are lifted to pass 4.5:1, so it differs from the phone in those two ways; the preview showed that widget.js kept "S7" and "S2 E2–1" as a title, so its `cleanTitle` now skips those too (anyone who copies the code again gets the fix). `tests/test_widget_preview.py` holds all of it, including that the preview's helpers are widget.js's, byte for byte.

### D-52. Two panes start at 1440 px, so an iPad gets one column (Dec 29, 2026)
Brent, on his iPad from the Home Screen: "the whole right is a long skinny column, can we fix that". From 900 px the homepage put Coming Up and Schedule Notes in a side pane next to the 860 px nights; on every iPad (1024 to 1376 px wide) that pane came out 300 to 384 px wide and about 2,000 px tall, and at 1024 px it squeezed the nights to 620 px. The side pane now starts at 1440 px (443 px wide there); under that the page is one column with everything stacked, as on a phone. D-18's two panes and D-44's seven columns from 1840 px are otherwise unchanged. **Claude's choice, for Brent to judge:** premiere cards stay one per row in the stacked layout; two per row left a gap beside the tall first card.

### D-53. A late refresh says so (Dec 30, 2026)
The Dec 23 audit (DATA-02, EXP-09, UX-08, DES-20) found that when the morning refresh stopped, "✓ Updated" stayed green for two days, then sat beside a red "Refresh overdue" on the homepage only. Brent asked for the late-refresh warning on Dec 30 ("do number 3"). Claude's calls, not Brent's: the change comes at 9:00 AM ET (the refresh lands at about 6:18, and the later catch-up runs so far landed before 10:00), the one pill changes instead of a second one appearing, the words, and the line under it with Bravo's own schedule. The uptime alarm to Brent still waits until noon. To pay for it the homepage's data no longer carries what its script never reads (`UPDATED`, after shows that are off, long names equal to the short one).

### D-54. The homepage size limit is 43,000 bytes (Dec 30, 2026)
Brent picked "Raise it to 43,000" on a card. The homepage was at 41,508 bytes; drawn with Dec 11's data (the busiest day from Dec 8 to 29) it sat right at the old 42,000, where one more line stops the morning update, and the late-refresh line (D-53) takes that day to about 42,240. It still counts the page with its shared CSS and JS after gzip. The room is for busy weeks, not for new parts: a new part still trims first. `v1_validate.py` moves with it.

### D-55. "Last night, now on Peacock" on the homepage (Dec 30, 2026)
Brent asked for number 1 on the Dec 30 list: a morning spot on the homepage for the episodes you just missed (the audit's UX-17). DESIGN.md 4.5 has the rule. Claude's calls, not Brent's: it sits over the Tonight card, it leaves when tonight's first show starts so the evening page is unchanged, After Shows are not on it, and a line needs a real Peacock link. **Paying for it:** with Dec 11's data (the busiest day) the homepage would have passed 43,000 bytes, so the homepage's own script now ships without the spaces the language doesn't need (`squeeze` in `src/build/assets.js`); `tests/test_ui.py` parses what ships and what was written and holds them to the same program. With that the busiest day measures 42,655. The homepage's script also has `blocking="render"`: the page is built once in the morning, and without it an evening visitor saw the card and then a jump.

### D-56. "Where It Stands" and our guess on the show pages (Dec 30, 2026)
Brent OK'd clearly labeled guesses on Dec 8 and asked for them on Dec 30: "build it into the show pages, and keep everything very organized". Every show's page now says how far its next season has got, in five steps (Renewed, Filming, Filmed, Trailer, Date), with the newest report and its source. The facts are in `data/next-season.json`, the rules in `src/build/next_season.py`, the drawing in `src/build/shows.js`. Claude's calls, not Brent's: the guess is the last premiere plus the shortest and longest of the last three gaps between premieres; it needs three seasons in a row; **it is not shown once a date is out or the press has named a month** (RADAR), so the page never argues with itself; it sits in a dashed box marked "Our guess"; and it is on the show pages only (the section and one Quick Answer), never on the homepage or in a feed. `tests/test_next_season.py` holds all of it.

### D-57. A show page's main heading holds the full name too (Dec 30, 2026)
From the search audit; Brent said yes to it on a card. The big title on a show's page was only the short name ("RHONJ"), with "The Real Housewives of New Jersey" in a plain line under it. That line now sits inside the `<h1>`, so the heading reads "RHONJ The Real Housewives of New Jersey" to a search engine or a screen reader. Nothing looks different: the fan name still leads, at the same size, and the full name keeps its 15 px line. Pages whose two names are the same (Summer House) don't change.

### D-58. Changes to tonight and tomorrow go up the same day (Dec 30, 2026)
The Dec 23 audit (DATA-04, EXP-03) found that a Bravo change made after the 6:13 AM refresh waited until the next morning, even for tonight. Brent asked for this on Dec 30. After each timed read of Bravo's grid, `.github/same_day.py` applies differences for tonight and tomorrow with the morning's code (`apply_grid.py`, its checks and guards), rebuilds and pushes a commit that goes live. **Claude's choices:** only tonight and tomorrow (a change further out waits, because the morning run also writes its synopsis and "what changed" line); all or nothing (if one of those differences needs a person, such as a row Bravo pulled, nothing is published and `#alerts` gets a card); at most two a day; nothing before Jan 1, 2027 (the build freeze); a fifth timed read aimed at 1:20 to 5:50 PM ET, since GitHub starts runs 5 to 9.5 hours late.

What the record showed when it was built: replaying every saved grid from Dec 4 to 30, no change after a morning refresh was for that night or the next. Changes further out were first seen after the refresh on several days (Dec 9, 16, 23 and 25 among them). So this is a safety net and should rarely publish.

### D-59. The questions Bravo answers badly (Dec 30, 2026)
From the search audit. Brent asked for it in chat: "Aim at questions Bravo answers badly: new or rerun, when it reaches Peacock, premiere dates, past WWHL guests, and smaller shows". **New or rerun:** every show page's Quick Answers now ask "Is RHOP new tonight or a rerun?" and say it in those words. **Peacock:** a show with one usual night says which morning its episode lands ("Tuesday's episode lands on Wednesday"). **Premiere dates:** `/premieres` lists every date that is out, every season waiting for one, and what already started, straight from PREMIERES, RADAR and HISTORY (`src/build/premieres.py`); it holds no fact of its own. **Smaller shows:** Married to Medicine, Below Deck Down Under, Top Chef and The Valley: Persian Style have pages through RETURNING; their past seasons are in `data/past-seasons.json`, written by hand with `scripts/past_seasons.py`. **Past WWHL guests** already had the archive, so nothing changed. Claude's calls, not Brent's: our guesses stay off `/premieres` (D-56); a RADAR row with no timing in it no longer hides the guess on a show's page; a season reported to be running late (`late` in `data/next-season.json`, Top Chef now) gets no guess; the page is linked from Coming Up and from every show's page but is not in the menu.
