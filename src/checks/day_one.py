"""Known failures on day one (R-11).

When the size and title checks first walked every folder (Phase 1), a few v1 Extras pages were already over. They
are listed here, with what was measured and the phase that fixes each, so the checks can be switched on now without
hiding anything. The checks still fail when:
  - a listed page gets worse than the number recorded here;
  - any page that is not listed goes over;
  - a listed page passes again but is still on the list (take it off, so the list only ever shrinks);
  - the site goes live (src/stage.json) while this list is not empty.

Adding a row here, or raising a number, loosens a check, so it needs Brent's yes (PLAN 2.1.8). Removing a row or
lowering a number never does.

Changes since day one:
  - Dec 9, 2026: the two N01 rows were measured again, with Brent's yes (DECISIONS D-21). main's Extras Phase 2 added an
    "Iconic" link to the Extras menu and footer, which made both pages a little heavier: RHOBH season 1 from 15,174
    to 15,201 and Trip Atlas from 12,613 to 12,633. The 12,000 limit did not change.
  - Dec 9, 2026: the Watch guide's title row came off. main shortened that title to 62 characters.
  - Dec 11, 2026 (Phase 4A): the last five rows came off. v2 now builds those pages: RHOBH season 1 is about 11,870 bytes
    (was 15,201), Trip Atlas about 3,030 (was 12,633, its script moved to /assets/trips.js), and the three titles are 62, 59
    and 62 characters. The list is empty.
"""
MEASURED = "2026-12-09"   # sizes are bytes after gzip -9; titles are characters after decoding entities

KNOWN = [
    # rule, file, measured, limit, fixed in, what it is
]   # empty since Phase 4A (Dec 11, 2026): the five rows were all for pages that phase rebuilt, and each now passes
