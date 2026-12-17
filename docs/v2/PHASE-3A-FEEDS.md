# Feeds, before and after

main `1322b88` (before) and v2 `9856dc2` on `v2-phase-3a` (after), built from the same data with the clock frozen. Made by `python3 tests/parity/run.py`; the pass or fail is in `report.md`. The first case lists every calendar event ID and every `schedule.json` field side by side; the other cases give the counts and each feed's fingerprint.

## today's main @ 3:00 PM ET on 2026-12-10 (frozen at `2026-12-10T15:00:00-05:00`)

- `calendar.ics` event IDs: main 40, v2 40: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 32,146 bytes · sha256 032e8929697cb724 | 32,146 bytes · sha256 032e8929697cb724 | ✅ identical |
| `history.json` | 19,008 bytes · sha256 90ef4ba97656766f | 19,008 bytes · sha256 90ef4ba97656766f | ✅ identical |
| `llms.txt` | 3,343 bytes · sha256 04e468291a0b57a2 | 3,343 bytes · sha256 04e468291a0b57a2 | ✅ identical |
| `schedule.json` | 8,486 bytes · sha256 3dd24223467f6da7 | 8,486 bytes · sha256 3dd24223467f6da7 | ✅ identical |
| `showpages.json` | 128 bytes · sha256 effdad25eac6f721 | 128 bytes · sha256 effdad25eac6f721 | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 2391ee1fcab2ea52 | 2,917 bytes · sha256 2391ee1fcab2ea52 | ✅ identical |
| `tonight.txt` | 3,195 bytes · sha256 e8856a2a3164396c | 3,195 bytes · sha256 e8856a2a3164396c | ✅ identical |
| `weekly-below-deck.md` | 417 bytes · sha256 9d0c1cc1903138fd | 417 bytes · sha256 9d0c1cc1903138fd | ✅ identical |
| `weekly-rhonj.md` | 314 bytes · sha256 a6927e6592de9814 | 314 bytes · sha256 a6927e6592de9814 | ✅ identical |
| `weekly-rhony.md` | 432 bytes · sha256 07f9198b723a33bf | 432 bytes · sha256 07f9198b723a33bf | ✅ identical |
| `weekly-rhop.md` | 423 bytes · sha256 b105e60cd479d268 | 423 bytes · sha256 b105e60cd479d268 | ✅ identical |
| `weekly-rhoslc.md` | 445 bytes · sha256 28357fca9ba80ce9 | 445 bytes · sha256 28357fca9ba80ce9 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 463 bytes · sha256 78cb47ce5d4edf11 | 463 bytes · sha256 78cb47ce5d4edf11 | ✅ identical |
| `weekly-southern-charm.md` | 431 bytes · sha256 beeb3207a9614253 | 431 bytes · sha256 beeb3207a9614253 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 334 bytes · sha256 776e30bd7293ee09 | 334 bytes · sha256 776e30bd7293ee09 | ✅ identical |
| `weekly-wwhl.md` | 871 bytes · sha256 7d29df45b192ec58 | 871 bytes · sha256 7d29df45b192ec58 | ✅ identical |
| `weekly.md` | 1,351 bytes · sha256 e2bbb97be254c7f7 | 1,351 bytes · sha256 e2bbb97be254c7f7 | ✅ identical |

### Every `schedule.json` field

| # | main (before) | v2 (after) |
|---|---|---|
| 1 | `attribution` | `attribution` |
| 2 | `days` | `days` |
| 3 | `days[].bravo` | `days[].bravo` |
| 4 | `days[].bravo[].code` | `days[].bravo[].code` |
| 5 | `days[].bravo[].color` | `days[].bravo[].color` |
| 6 | `days[].bravo[].mins` | `days[].bravo[].mins` |
| 7 | `days[].bravo[].show` | `days[].bravo[].show` |
| 8 | `days[].bravo[].start` | `days[].bravo[].start` |
| 9 | `days[].bravo[].status` | `days[].bravo[].status` |
| 10 | `days[].bravo[].time` | `days[].bravo[].time` |
| 11 | `days[].bravo[].title` | `days[].bravo[].title` |
| 12 | `days[].bravo[].url` | `days[].bravo[].url` |
| 13 | `days[].date` | `days[].date` |
| 14 | `days[].peacock` | `days[].peacock` |
| 15 | `days[].peacock[].code` | `days[].peacock[].code` |
| 16 | `days[].peacock[].color` | `days[].peacock[].color` |
| 17 | `days[].peacock[].show` | `days[].peacock[].show` |
| 18 | `days[].peacock[].time` | `days[].peacock[].time` |
| 19 | `days[].peacock[].title` | `days[].peacock[].title` |
| 20 | `days[].peacock[].url` | `days[].peacock[].url` |
| 21 | `docs` | `docs` |
| 22 | `note` | `note` |
| 23 | `site` | `site` |
| 24 | `source` | `source` |
| 25 | `text` | `text` |
| 26 | `timezone` | `timezone` |
| 27 | `updated` | `updated` |
| 28 | `version` | `version` |

### Every `calendar.ics` event ID

| # | main (before) | v2 (after) |
|---|---|---|
| 1 | `rhoslc-s7e12@clubhousetonight.com` | `rhoslc-s7e12@clubhousetonight.com` |
| 2 | `small-town-trouble-texas-s1e3@clubhousetonight.com` | `small-town-trouble-texas-s1e3@clubhousetonight.com` |
| 3 | `southern-charm-s12e4@clubhousetonight.com` | `southern-charm-s12e4@clubhousetonight.com` |
| 4 | `rhop-s11e9@clubhousetonight.com` | `rhop-s11e9@clubhousetonight.com` |
| 5 | `below-deck-s13e9@clubhousetonight.com` | `below-deck-s13e9@clubhousetonight.com` |
| 6 | `rhony-s16e13@clubhousetonight.com` | `rhony-s16e13@clubhousetonight.com` |
| 7 | `rhoslc-s7e13@clubhousetonight.com` | `rhoslc-s7e13@clubhousetonight.com` |
| 8 | `small-town-trouble-texas-s1e4@clubhousetonight.com` | `small-town-trouble-texas-s1e4@clubhousetonight.com` |
| 9 | `southern-charm-s12e5@clubhousetonight.com` | `southern-charm-s12e5@clubhousetonight.com` |
| 10 | `rhop-s11e10@clubhousetonight.com` | `rhop-s11e10@clubhousetonight.com` |
| 11 | `below-deck-s13e10@clubhousetonight.com` | `below-deck-s13e10@clubhousetonight.com` |
| 12 | `rhony-s16e14@clubhousetonight.com` | `rhony-s16e14@clubhousetonight.com` |
| 13 | `rhoslc-s7e14@clubhousetonight.com` | `rhoslc-s7e14@clubhousetonight.com` |
| 14 | `small-town-trouble-texas-s1e5@clubhousetonight.com` | `small-town-trouble-texas-s1e5@clubhousetonight.com` |
| 15 | `southern-charm-s12e6@clubhousetonight.com` | `southern-charm-s12e6@clubhousetonight.com` |
| 16 | `rhop-s11e11@clubhousetonight.com` | `rhop-s11e11@clubhousetonight.com` |
| 17 | `below-deck-s13e11@clubhousetonight.com` | `below-deck-s13e11@clubhousetonight.com` |
| 18 | `rhony-s16e15@clubhousetonight.com` | `rhony-s16e15@clubhousetonight.com` |
| 19 | `rhoslc-s7e15@clubhousetonight.com` | `rhoslc-s7e15@clubhousetonight.com` |
| 20 | `small-town-trouble-texas-s1e6@clubhousetonight.com` | `small-town-trouble-texas-s1e6@clubhousetonight.com` |
| 21 | `wife-swap-rh-edition-s2e1@clubhousetonight.com` | `wife-swap-rh-edition-s2e1@clubhousetonight.com` |
| 22 | `wife-swap-rh-edition-s2e3@clubhousetonight.com` | `wife-swap-rh-edition-s2e3@clubhousetonight.com` |
| 23 | `wife-swap-rh-edition-s2e4@clubhousetonight.com` | `wife-swap-rh-edition-s2e4@clubhousetonight.com` |
| 24 | `rhonj-20270119@clubhousetonight.com` | `rhonj-20270119@clubhousetonight.com` |
| 25 | `wife-swap-rh-edition-s2e5@clubhousetonight.com` | `wife-swap-rh-edition-s2e5@clubhousetonight.com` |
| 26 | `wife-swap-rh-edition-s2e6@clubhousetonight.com` | `wife-swap-rh-edition-s2e6@clubhousetonight.com` |
| 27 | `wwhl-195@clubhousetonight.com` | `wwhl-195@clubhousetonight.com` |
| 28 | `wwhl-196@clubhousetonight.com` | `wwhl-196@clubhousetonight.com` |
| 29 | `wwhl-197@clubhousetonight.com` | `wwhl-197@clubhousetonight.com` |
| 30 | `wwhl-198@clubhousetonight.com` | `wwhl-198@clubhousetonight.com` |
| 31 | `wwhl-199@clubhousetonight.com` | `wwhl-199@clubhousetonight.com` |
| 32 | `wwhl-200@clubhousetonight.com` | `wwhl-200@clubhousetonight.com` |
| 33 | `wwhl-201@clubhousetonight.com` | `wwhl-201@clubhousetonight.com` |
| 34 | `wwhl-202@clubhousetonight.com` | `wwhl-202@clubhousetonight.com` |
| 35 | `wwhl-203@clubhousetonight.com` | `wwhl-203@clubhousetonight.com` |
| 36 | `wwhl-204@clubhousetonight.com` | `wwhl-204@clubhousetonight.com` |
| 37 | `wwhl-205@clubhousetonight.com` | `wwhl-205@clubhousetonight.com` |
| 38 | `wwhl-206@clubhousetonight.com` | `wwhl-206@clubhousetonight.com` |
| 39 | `wwhl-207@clubhousetonight.com` | `wwhl-207@clubhousetonight.com` |
| 40 | `wwhl-208@clubhousetonight.com` | `wwhl-208@clubhousetonight.com` |

## today's main @ 5:59 AM ET on 2026-12-10 (before the TV day rolls over) (frozen at `2026-12-10T05:59:00-05:00`)

- `calendar.ics` event IDs: main 40, v2 40: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 32,146 bytes · sha256 032e8929697cb724 | 32,146 bytes · sha256 032e8929697cb724 | ✅ identical |
| `history.json` | 19,008 bytes · sha256 90ef4ba97656766f | 19,008 bytes · sha256 90ef4ba97656766f | ✅ identical |
| `llms.txt` | 3,343 bytes · sha256 04e468291a0b57a2 | 3,343 bytes · sha256 04e468291a0b57a2 | ✅ identical |
| `schedule.json` | 8,921 bytes · sha256 3b7f3f939b39c3b2 | 8,921 bytes · sha256 3b7f3f939b39c3b2 | ✅ identical |
| `showpages.json` | 128 bytes · sha256 effdad25eac6f721 | 128 bytes · sha256 effdad25eac6f721 | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 2391ee1fcab2ea52 | 2,917 bytes · sha256 2391ee1fcab2ea52 | ✅ identical |
| `tonight.txt` | 3,263 bytes · sha256 d788566f9a4005fd | 3,263 bytes · sha256 d788566f9a4005fd | ✅ identical |
| `weekly-below-deck.md` | 417 bytes · sha256 9d0c1cc1903138fd | 417 bytes · sha256 9d0c1cc1903138fd | ✅ identical |
| `weekly-rhonj.md` | 314 bytes · sha256 a6927e6592de9814 | 314 bytes · sha256 a6927e6592de9814 | ✅ identical |
| `weekly-rhony.md` | 432 bytes · sha256 07f9198b723a33bf | 432 bytes · sha256 07f9198b723a33bf | ✅ identical |
| `weekly-rhop.md` | 423 bytes · sha256 b105e60cd479d268 | 423 bytes · sha256 b105e60cd479d268 | ✅ identical |
| `weekly-rhoslc.md` | 445 bytes · sha256 28357fca9ba80ce9 | 445 bytes · sha256 28357fca9ba80ce9 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 463 bytes · sha256 78cb47ce5d4edf11 | 463 bytes · sha256 78cb47ce5d4edf11 | ✅ identical |
| `weekly-southern-charm.md` | 431 bytes · sha256 beeb3207a9614253 | 431 bytes · sha256 beeb3207a9614253 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 334 bytes · sha256 776e30bd7293ee09 | 334 bytes · sha256 776e30bd7293ee09 | ✅ identical |
| `weekly-wwhl.md` | 871 bytes · sha256 7d29df45b192ec58 | 871 bytes · sha256 7d29df45b192ec58 | ✅ identical |
| `weekly.md` | 1,351 bytes · sha256 e2bbb97be254c7f7 | 1,351 bytes · sha256 e2bbb97be254c7f7 | ✅ identical |

## today's main @ 6:00 AM ET on 2026-12-10 (the TV day rolls over) (frozen at `2026-12-10T06:00:00-05:00`)

- `calendar.ics` event IDs: main 40, v2 40: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 32,146 bytes · sha256 032e8929697cb724 | 32,146 bytes · sha256 032e8929697cb724 | ✅ identical |
| `history.json` | 19,008 bytes · sha256 90ef4ba97656766f | 19,008 bytes · sha256 90ef4ba97656766f | ✅ identical |
| `llms.txt` | 3,343 bytes · sha256 04e468291a0b57a2 | 3,343 bytes · sha256 04e468291a0b57a2 | ✅ identical |
| `schedule.json` | 8,486 bytes · sha256 3dd24223467f6da7 | 8,486 bytes · sha256 3dd24223467f6da7 | ✅ identical |
| `showpages.json` | 128 bytes · sha256 effdad25eac6f721 | 128 bytes · sha256 effdad25eac6f721 | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 2391ee1fcab2ea52 | 2,917 bytes · sha256 2391ee1fcab2ea52 | ✅ identical |
| `tonight.txt` | 3,195 bytes · sha256 e8856a2a3164396c | 3,195 bytes · sha256 e8856a2a3164396c | ✅ identical |
| `weekly-below-deck.md` | 417 bytes · sha256 9d0c1cc1903138fd | 417 bytes · sha256 9d0c1cc1903138fd | ✅ identical |
| `weekly-rhonj.md` | 314 bytes · sha256 a6927e6592de9814 | 314 bytes · sha256 a6927e6592de9814 | ✅ identical |
| `weekly-rhony.md` | 432 bytes · sha256 07f9198b723a33bf | 432 bytes · sha256 07f9198b723a33bf | ✅ identical |
| `weekly-rhop.md` | 423 bytes · sha256 b105e60cd479d268 | 423 bytes · sha256 b105e60cd479d268 | ✅ identical |
| `weekly-rhoslc.md` | 445 bytes · sha256 28357fca9ba80ce9 | 445 bytes · sha256 28357fca9ba80ce9 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 463 bytes · sha256 78cb47ce5d4edf11 | 463 bytes · sha256 78cb47ce5d4edf11 | ✅ identical |
| `weekly-southern-charm.md` | 431 bytes · sha256 beeb3207a9614253 | 431 bytes · sha256 beeb3207a9614253 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 334 bytes · sha256 776e30bd7293ee09 | 334 bytes · sha256 776e30bd7293ee09 | ✅ identical |
| `weekly-wwhl.md` | 871 bytes · sha256 7d29df45b192ec58 | 871 bytes · sha256 7d29df45b192ec58 | ✅ identical |
| `weekly.md` | 1,351 bytes · sha256 e2bbb97be254c7f7 | 1,351 bytes · sha256 e2bbb97be254c7f7 | ✅ identical |

## day-dec08 @ 3:00 PM ET (mid-afternoon) (frozen at `2026-12-08T15:00:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 8,701 bytes · sha256 558990b96b097a3c | 8,701 bytes · sha256 558990b96b097a3c | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 3,317 bytes · sha256 478916eec645e953 | 3,317 bytes · sha256 478916eec645e953 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |

## day-dec08 @ 5:59 AM ET (the TV day is still Mon, Dec 7) (frozen at `2026-12-08T05:59:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 7,896 bytes · sha256 ce8c5115991edca2 | 7,896 bytes · sha256 ce8c5115991edca2 | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 3,363 bytes · sha256 93b1b1b2a23c40f3 | 3,363 bytes · sha256 93b1b1b2a23c40f3 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |

## day-dec08 @ 6:00 AM ET (the TV day rolls over) (frozen at `2026-12-08T06:00:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 8,701 bytes · sha256 558990b96b097a3c | 8,701 bytes · sha256 558990b96b097a3c | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 3,317 bytes · sha256 478916eec645e953 | 3,317 bytes · sha256 478916eec645e953 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |

## day-dec08 @ 9:15 PM ET (tonight's episode is on) (frozen at `2026-12-08T21:15:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 8,701 bytes · sha256 558990b96b097a3c | 8,701 bytes · sha256 558990b96b097a3c | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 3,317 bytes · sha256 478916eec645e953 | 3,317 bytes · sha256 478916eec645e953 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |

## day-dec08-between @ 3:00 PM ET (frozen at `2026-12-08T15:00:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 18,548 bytes · sha256 081073d0e2998cc5 | 18,548 bytes · sha256 081073d0e2998cc5 | ✅ identical |
| `llms.txt` | 3,688 bytes · sha256 bdb1f2ef17150e02 | 3,688 bytes · sha256 bdb1f2ef17150e02 | ✅ identical |
| `schedule.json` | 8,701 bytes · sha256 558990b96b097a3c | 8,701 bytes · sha256 558990b96b097a3c | ✅ identical |
| `showpages.json` | 175 bytes · sha256 bb5054b61a24560e | 175 bytes · sha256 bb5054b61a24560e | ✅ identical |
| `sitemap.xml` | 3,282 bytes · sha256 00cde548d0e048a0 | 3,282 bytes · sha256 00cde548d0e048a0 | ✅ identical |
| `tonight.txt` | 3,451 bytes · sha256 2fe753a47080668b | 3,451 bytes · sha256 2fe753a47080668b | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-next-gen-nyc.md` | 299 bytes · sha256 32cd735bb79d4187 | 299 bytes · sha256 32cd735bb79d4187 | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhori.md` | 315 bytes · sha256 e00c802763addddc | 315 bytes · sha256 e00c802763addddc | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-still-flipping-out.md` | 311 bytes · sha256 053233823f48b623 | 311 bytes · sha256 053233823f48b623 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |

## day-dec08-cases @ 3:00 PM ET (frozen at `2026-12-08T15:00:00-05:00`)

- `calendar.ics` event IDs: main 41, v2 41: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 32,240 bytes · sha256 68c0c56c75852d1d | 32,240 bytes · sha256 68c0c56c75852d1d | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 7,425 bytes · sha256 48b8fce40feaad57 | 7,425 bytes · sha256 48b8fce40feaad57 | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 2,794 bytes · sha256 818da7333aaa7264 | 2,794 bytes · sha256 818da7333aaa7264 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 316 bytes · sha256 8d39bda40fd0f7a2 | 316 bytes · sha256 8d39bda40fd0f7a2 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 446 bytes · sha256 b884f0cd8331356f | 446 bytes · sha256 b884f0cd8331356f | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 525 bytes · sha256 2b85a4d6b545bfb4 | 525 bytes · sha256 2b85a4d6b545bfb4 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 c906c5a7497ee21d | 430 bytes · sha256 c906c5a7497ee21d | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 784 bytes · sha256 cf178744ea08db15 | 784 bytes · sha256 cf178744ea08db15 | ✅ identical |
| `weekly.md` | 1,193 bytes · sha256 3bf85f369d93a136 | 1,193 bytes · sha256 3bf85f369d93a136 | ✅ identical |

## day-dec08-cases @ 8:30 PM ET (prime time on the quiet night) (frozen at `2026-12-08T20:30:00-05:00`)

- `calendar.ics` event IDs: main 41, v2 41: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 32,240 bytes · sha256 68c0c56c75852d1d | 32,240 bytes · sha256 68c0c56c75852d1d | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 7,425 bytes · sha256 48b8fce40feaad57 | 7,425 bytes · sha256 48b8fce40feaad57 | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 2,794 bytes · sha256 818da7333aaa7264 | 2,794 bytes · sha256 818da7333aaa7264 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 316 bytes · sha256 8d39bda40fd0f7a2 | 316 bytes · sha256 8d39bda40fd0f7a2 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 446 bytes · sha256 b884f0cd8331356f | 446 bytes · sha256 b884f0cd8331356f | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 525 bytes · sha256 2b85a4d6b545bfb4 | 525 bytes · sha256 2b85a4d6b545bfb4 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 c906c5a7497ee21d | 430 bytes · sha256 c906c5a7497ee21d | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 784 bytes · sha256 cf178744ea08db15 | 784 bytes · sha256 cf178744ea08db15 | ✅ identical |
| `weekly.md` | 1,193 bytes · sha256 3bf85f369d93a136 | 1,193 bytes · sha256 3bf85f369d93a136 | ✅ identical |

## day-dec08-late @ 2:00 AM ET, Dec 9 (WWHL airs at 3:30 AM) (frozen at `2026-12-09T02:00:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 8,701 bytes · sha256 558990b96b097a3c | 8,701 bytes · sha256 558990b96b097a3c | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 3,317 bytes · sha256 478916eec645e953 | 3,317 bytes · sha256 478916eec645e953 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |

## day-dec08-late @ 4:15 AM ET, Dec 9 (WWHL has aired) (frozen at `2026-12-09T04:15:00-05:00`)

- `calendar.ics` event IDs: main 43, v2 43: **the same list, in the same order**
- `schedule.json` fields: main 28, v2 28: **the same list, in the same order**

| Feed | main (before) | v2 (after) | Byte for byte |
|---|---|---|---|
| `calendar.ics` | 33,619 bytes · sha256 0efda55dcb363b54 | 33,619 bytes · sha256 0efda55dcb363b54 | ✅ identical |
| `history.json` | 17,990 bytes · sha256 1e588f871a80c55b | 17,990 bytes · sha256 1e588f871a80c55b | ✅ identical |
| `llms.txt` | 3,342 bytes · sha256 c6549b64ee498181 | 3,342 bytes · sha256 c6549b64ee498181 | ✅ identical |
| `schedule.json` | 8,701 bytes · sha256 558990b96b097a3c | 8,701 bytes · sha256 558990b96b097a3c | ✅ identical |
| `showpages.json` | 128 bytes · sha256 ac94ad46991058db | 128 bytes · sha256 ac94ad46991058db | ✅ identical |
| `sitemap.xml` | 2,917 bytes · sha256 6e1cd9a3a6759e2e | 2,917 bytes · sha256 6e1cd9a3a6759e2e | ✅ identical |
| `tonight.txt` | 3,317 bytes · sha256 478916eec645e953 | 3,317 bytes · sha256 478916eec645e953 | ✅ identical |
| `weekly-below-deck.md` | 416 bytes · sha256 af11fefbb3ecbf9c | 416 bytes · sha256 af11fefbb3ecbf9c | ✅ identical |
| `weekly-rhonj.md` | 313 bytes · sha256 3999a890be913199 | 313 bytes · sha256 3999a890be913199 | ✅ identical |
| `weekly-rhony.md` | 431 bytes · sha256 7d72f36b7bb40917 | 431 bytes · sha256 7d72f36b7bb40917 | ✅ identical |
| `weekly-rhop.md` | 422 bytes · sha256 b8c36222c5ad895a | 422 bytes · sha256 b8c36222c5ad895a | ✅ identical |
| `weekly-rhoslc.md` | 444 bytes · sha256 0f95dc2d45c69472 | 444 bytes · sha256 0f95dc2d45c69472 | ✅ identical |
| `weekly-small-town-trouble-texas.md` | 462 bytes · sha256 78af27245d8bc608 | 462 bytes · sha256 78af27245d8bc608 | ✅ identical |
| `weekly-southern-charm.md` | 430 bytes · sha256 5391c26156339b63 | 430 bytes · sha256 5391c26156339b63 | ✅ identical |
| `weekly-wife-swap-rh-edition.md` | 333 bytes · sha256 06bfdcf2022290c6 | 333 bytes · sha256 06bfdcf2022290c6 | ✅ identical |
| `weekly-wwhl.md` | 874 bytes · sha256 9325c6f15f495754 | 874 bytes · sha256 9325c6f15f495754 | ✅ identical |
| `weekly.md` | 1,354 bytes · sha256 e4f3c901a75ca4e8 | 1,354 bytes · sha256 e4f3c901a75ca4e8 | ✅ identical |
