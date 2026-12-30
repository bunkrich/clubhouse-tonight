"use strict";
/* The data rules, C01 to C71: each one shown failing on purpose (PLAN 5.1, Phase 1).

   Every case below starts from a real day (tests/fixtures/day-dec08, the site's data on Dec 8, 2026, which passes),
   breaks ONE thing, and then requires three things:
     1. the rule under test fires, with exactly the message v1 printed for it;
     2. no other rule fires, except the ones listed in "also" (a broken row can honestly trip a second rule);
     3. v1's check.js (tests/js/v1_check.js, a frozen copy of main's file from Dec 8, 2026) and the new check.js print
        the same bytes and exit the same way on that broken data, as two real processes under the same frozen clock.

   Rows a case invents are named "TEST FIXTURE" and never reach the site.
   C70 is new in v2 (audit SEC-02, Dec 23, 2026): v1 had no such rule, so for its cases v1 must pass the same data and
   the new check.js must print C70's message after everything v1 would print (NEW_IN_V2 below).

   Run:  node --test tests/js/        (tests/test_data_rules.py runs the same thing inside the Python test run)
   It also writes .parity/proof-data-rules.md, the table that goes in the pull request. */
const test = require("node:test"), assert = require("node:assert/strict");
const fs = require("fs"), os = require("os"), path = require("path"), cp = require("child_process"), util = require("util");

const ROOT = path.resolve(__dirname, "..", "..");
const FX = path.join(ROOT, "tests", "fixtures", "day-dec08");
const loader = require(path.join(ROOT, "src", "data", "loader.js"));
const rules = require(path.join(ROOT, "src", "checks", "data_rules.js"));
const execFile = util.promisify(cp.execFile);

const TODAY = "2026-12-08", NOW = "2026-12-08T15:00:00-05:00";
const FIX = `settle it against Peacock/Bravo: "ok", "chk", or remove it`;
const T = "TEST FIXTURE";

/* ---------- the day every case starts from ---------- */
const NAMES = loader.names(FX);
const BASE = JSON.stringify({
  data: Object.fromEntries(NAMES.map(k => [k, loader.data(FX)[k]])),
  history: loader.history(FX),
  checked: loader.checked(FX),
  grid: JSON.parse(fs.readFileSync(path.join(FX, "prefetch", "bravo-grid.json"), "utf8")),
});
/* A case may also set:  now (another moment), diff (what reconcile.py "printed"), diffFails (reconcile.py crashes),
   and history / checked / grid = null (file missing) or a string (file holds that text, e.g. broken JSON). */
const fresh = () => Object.assign(JSON.parse(BASE), { now: NOW });
const ep = (s, show, date) => s.data.EPISODES.find(e => e[2] === show && e[0] === date);
const drop = (s, show, date) => { s.data.EPISODES = s.data.EPISODES.filter(e => !(e[2] === show && e[0] === date)); };
const item = (more) => JSON.stringify({ items: [Object.assign({ key: "EP|2026-12-08|RHONY", kind: "time", edit: `${T}: change the time to 21:00`, tonight_or_tomorrow: true }, more)] });

/* ---------- the cases: [rule, what was broken, how, the exact message(s), other rules that honestly fire too] ---------- */
const CASES = [
  ["C01", "a RADAR row lost its last-verified date", s => { s.data.RADAR[0][4] = ""; },
    [`RADAR "RHOBH S16" has no verified date`]],
  ["C02", "a RADAR row was last verified 7 days ago", s => { s.data.RADAR[0][4] = "2026-12-01"; },
    [`RADAR "RHOBH S16" last verified 2026-12-01; re-check it`]],
  ["C03", "a RADAR row talks about a season that is already airing", s => { s.data.RADAR[0][1] = "Follows RHONY S16 on Tuesdays"; },
    [`RADAR "RHOBH S16" mentions "RHONY S16", which already aired; move it to HISTORY`]],
  ["C04", "a premiere date is in the past", s => { s.data.PREMIERES[0].date = "2026-12-07"; },
    [`PREMIERES "Wife Swap: The Real Housewives Edition S2" (2026-12-07) is past; move it to HISTORY`], ["C64"]],
  ["C05", "UPDATED is not a date", s => { s.data.UPDATED = "12/08/2026"; },
    [`UPDATED "12/08/2026" is not a valid YYYY-MM-DD date`]],
  ["C06", "UPDATED is tomorrow", s => { s.data.UPDATED = "2026-12-09"; },
    [`UPDATED 2026-12-09 is in the future (today is 2026-12-08 in New York)`]],
  ["C07", "UPDATED is two days old", s => { s.data.UPDATED = "2026-12-06"; },
    [`UPDATED is 2026-12-06; bump it`]],
  ["C08", "LISTED_THROUGH is not a date", s => { s.data.LISTED_THROUGH = "soon"; },
    [`LISTED_THROUGH "soon" is not a valid YYYY-MM-DD date`]],
  ["C09", "LISTED_THROUGH stops one night short of 7 nights", s => { s.data.LISTED_THROUGH = "2026-12-13"; },
    [`LISTED_THROUGH 2026-12-13 doesn't cover the next 7 nights (needs 2026-12-14 or later); add episodes`]],
  ["C10", "an episode has a date that doesn't exist (Nov 31)", s => { s.data.EPISODES[0][0] = "2026-11-31"; },
    [`EPISODES[0] RHOP 2026-11-31: bad date`]],
  ["C11", "an episode time is written \"8:00 PM\"", s => { s.data.EPISODES[0][1] = "8:00 PM"; },
    [`EPISODES[0] RHOP 2026-11-29: time "8:00 PM" must be HH:MM (24h) or ""`]],
  ["C12", "an episode has a made-up status", s => { s.data.EPISODES[0][4] = "confirmed"; },
    [`EPISODES[0] RHOP 2026-11-29: status "confirmed" must be ok, li, rep or chk`]],
  ["C13", "an episode's early-drop field says \"tomorrow\"", s => { s.data.EPISODES[0][6] = "tomorrow"; },
    [`EPISODES[0] RHOP 2026-11-29: 7th field must be null, "streaming" or an early-drop date`]],
  ["C14", "two rows carry the same episode number", s => { ep(s, "RHOP", "2026-12-06")[3] = "S11 E8 · Sorori-Tea! Fun"; },
    [`EPISODES[6] RHOP 2026-12-06: duplicate episode RHOP S11E8`]],
  ["C15", "the old WWHL.time field came back", s => { s.data.WWHL.time = "22:00"; },
    [`WWHL.time is no longer used: list each night in WWHL.airings with Bravo's exact airtime`]],
  ["C16", "a WWHL night is keyed by a date that doesn't exist (Feb 30)", s => { s.data.WWHL.airings["2026-02-30"] = [150, "2026-03-01 03:00", "ok"]; },
    [`WWHL.airings["2026-02-30"]: bad night date`]],
  ["C17", "a WWHL night lost its status field", s => { s.data.WWHL.airings["2026-12-07"] = [198, "2026-12-08 03:30"]; },
    [`WWHL.airings["2026-12-07"]: must be [episode, "YYYY-MM-DD HH:MM", status]`]],
  ["C18", "a WWHL airtime is written \"3:30 AM\"", s => { s.data.WWHL.airings["2026-12-07"][1] = "2026-12-08 3:30 AM"; },
    [`WWHL.airings["2026-12-07"]: airtime "2026-12-08 3:30 AM" must be "YYYY-MM-DD HH:MM"`]],
  ["C19", "a WWHL airtime is two days after its night", s => { s.data.WWHL.airings["2026-12-07"][1] = "2026-12-09 03:30"; },
    [`WWHL.airings["2026-12-07"]: airtime 2026-12-09 03:30 must be that night or before 6 AM the next morning`]],
  ["C20", "a 3:30 AM WWHL airing is filed under its own date instead of the night before", s => { s.data.WWHL.airings["2026-12-07"][1] = "2026-12-07 03:30"; },
    [`WWHL.airings["2026-12-07"]: airtime 2026-12-07 03:30 is early morning, so it belongs to the night before ("2026-12-06"), not "2026-12-07"`]],
  ["C21", "a WWHL night has a made-up status", s => { s.data.WWHL.airings["2026-12-07"][2] = "done"; },
    [`WWHL.airings["2026-12-07"]: status "done" must be ok, li, rep or chk`]],
  ["C22", "a WWHL night sits inside an off week", s => { s.data.WWHL.off.push(["2026-12-03", "2026-12-05", `${T} off week`, "ok"]); },
    [`WWHL.airings["2026-12-03"]: falls inside an off week; remove one or the other`]],
  ["C23", "WWHL guests are keyed \"Dec 7\"", s => { s.data.WWHL.guests["Dec 7"] = [`${T} guest`, "ok"]; },
    [`WWHL.guests["Dec 7"]: bad date`]],
  ["C24", "a WWHL guest name is empty", s => { s.data.WWHL.guests["2026-12-07"] = ["", "ok"]; },
    [`WWHL.guests["2026-12-07"]: must be ["Guest & Guest", status]`]],
  ["C25", "WWHL guests have a made-up status", s => { s.data.WWHL.guests["2026-12-07"][1] = "yes"; },
    [`WWHL.guests["2026-12-07"]: status "yes" must be ok, li, rep or chk`]],
  ["C26", "guests are listed for a night WWHL doesn't air", s => { s.data.WWHL.guests["2026-12-11"] = [`${T} guest`, "chk"]; },
    [`WWHL.guests["2026-12-11"]: no matching night in WWHL.airings, so these guests would never show`]],
  ["C27", "TBA_CHECK.date is not a date", s => { s.data.TBA_CHECK.date = "today"; },
    [`TBA_CHECK.date "today" is not a valid YYYY-MM-DD date`]],
  ["C28", "tomorrow's WWHL guests are unknown and nobody searched today", s => { delete s.data.WWHL.guests["2026-12-09"]; s.data.TBA_CHECK.date = "2026-12-07"; },
    [`still TBA: WWHL 2026-12-09 guests. Search at least 2 sources (Bravo, Interbridge, LateNighter, Seat42F, Peacock...), fill in anything found, then set TBA_CHECK = {date:"2026-12-08", sources:[...], note:"..."} in data.js`]],
  ["C28", "an episode time is TBA this week and only one source was searched", s => { ep(s, "RHOP", "2026-12-13")[1] = ""; s.data.TBA_CHECK.sources = ["Bravo schedule"]; },
    [`still TBA: RHOP 2026-12-13 time. Search at least 2 sources (Bravo, Interbridge, LateNighter, Seat42F, Peacock...), fill in anything found, then set TBA_CHECK = {date:"2026-12-08", sources:[...], note:"..."} in data.js`]],
  ["C29", "a WWHL episode number is text", s => { s.data.WWHL.airings["2026-12-07"][0] = "198"; },
    [`WWHL.airings["2026-12-07"]: episode number must be a positive whole number`]],
  ["C30", "a WWHL runtime is 5 minutes", s => { s.data.WWHL.airings["2026-12-07"][3] = 5; },
    [`WWHL.airings["2026-12-07"]: runtime must be 10-180 minutes`]],
  ["C31", "an episode runtime is 500 minutes", s => { s.data.EPISODES[0][8] = 500; },
    [`EPISODES[0] RHOP 2026-11-29: runtime "500" must be 15-240 minutes`]],
  ["C32", "every upcoming episode is gone and QUIET_THROUGH isn't set", s => { s.data.EPISODES = s.data.EPISODES.filter(e => e[0] < TODAY); s.data.GRID.forEach(g => { g[1] = []; }); },
    [`no new episodes in the next 7 nights. If Bravo really has none, set QUIET_THROUGH = "YYYY-MM-DD" in data.js; otherwise episodes are missing`]],
  ["C33", "a premiere date is written \"January 19\"", s => { s.data.PREMIERES[1].date = "January 19"; },
    [`PREMIERES "The Real Housewives of New Jersey S15": bad date "January 19"`], ["C64"]],
  ["C34", "a RADAR row was verified tomorrow", s => { s.data.RADAR[0][4] = "2026-12-09"; },
    [`RADAR "RHOBH S16": last-verified date 2026-12-09 is in the future`]],
  ["C35", "a premiere time is written \"9 PM\"", s => { s.data.PREMIERES[0].time = "9 PM"; },
    [`PREMIERES "Wife Swap: The Real Housewives Edition S2": time must be HH:MM or "" when not announced`]],
  ["C36", "a show is used that has no full name in FULL", s => { s.data.HISTORY.push(["2026-01-01", `${T} Show`, "S1", "not real"]); },
    [`FULL is missing the official full name for "${T} Show"`]],
  ["C37", "a cast list is filed under a show that isn't in FULL", s => { s.data.CAST[`${T} Show`] = { season: 1, cast: [`${T} Name`], src: "https://example.com/", checked: TODAY }; },
    [`CAST["${T} Show"]: show missing from FULL`]],
  ["C38", "a cast season is text", s => { s.data.CAST.RHONY.season = "16"; },
    [`CAST["RHONY"]: season must be a number`]],
  ["C39", "a cast list is empty", s => { s.data.CAST.RHONY.cast = []; },
    [`CAST["RHONY"]: needs a cast list of names`]],
  ["C40", "a cast member is listed twice", s => { s.data.CAST.RHONY.cast.push(s.data.CAST.RHONY.cast[0]); },
    [`CAST["RHONY"]: a name is listed twice`]],
  ["C41", "a role is given to someone who isn't in the cast list", s => { s.data.CAST.RHONY.roles = { [`${T} Name`]: "Friend" }; },
    [`CAST["RHONY"]: role given for "${T} Name", who isn't in the list`]],
  ["C42", "a cast list has no https source", s => { s.data.CAST.RHONY.src = "bravotv.com"; },
    [`CAST["RHONY"]: needs a source URL`]],
  ["C43", "a cast list was checked tomorrow", s => { s.data.CAST.RHONY.checked = "2026-12-09"; },
    [`CAST["RHONY"]: checked must be a past or present YYYY-MM-DD date`]],
  ["C44", "an episode's Peacock link points at bravotv.com", s => { s.data.EPISODES[0][7] = "https://www.bravotv.com/rhop"; },
    [`EPISODES[0] RHOP 2026-11-29: Peacock link "https://www.bravotv.com/rhop" isn't a peacocktv.com page`]],
  ["C45", "a show's Peacock link is missing the www host", s => { s.data.SHOWS.RHONY[4] = "https://peacocktv.com/rhony"; },
    [`SHOWS["RHONY"]: Peacock link isn't a peacocktv.com page`]],
  ["C46", "the WWHL Peacock link points at bravotv.com", s => { s.data.WWHL.peacock = "https://www.bravotv.com/wwhl"; },
    [`WWHL.peacock isn't a peacocktv.com page`]],
  ["C47", "an after show's Peacock slot holds its Bravo link", s => { s.data.AFTERSHOWS[0].pkurl = s.data.AFTERSHOWS[0].url; },
    [`AFTERSHOWS "RHONY After Show S16": pkurl must be a peacocktv.com page (url is for the Bravo page)`]],
  ["C48", "history.json is missing", s => { s.history = null; },
    [`history.json is missing or unreadable`]],
  ["C48", "history.json is not JSON", s => { s.history = "{ not json"; },
    [`history.json is missing or unreadable`]],
  ["C49", "tonight's RHONY E13 was renumbered E15, leaving a hole", s => { ep(s, "RHONY", "2026-12-08")[3] = "S16 E15 · Good Vibes Only"; },
    [`RHONY S16: episode 13 missing between E1 and E15 (in neither data.js nor history.json)`]],
  ["C50", "next Tuesday's RHONY row is gone but its weekly slot is still in GRID", s => { drop(s, "RHONY", "2026-12-15"); },
    [`RHONY has no episode on Tue 2026-12-15, but it has a weekly slot in GRID and listings run through 2026-12-21. Add the episode, remove the GRID slot if the season ended,, or if Bravo really skips that night add ["2026-12-15","RHONY","reason"] to SKIPS in data.js`]],
  ["C51", "a SKIPS row has no reason field", s => { s.data.SKIPS.push(["2026-12-25", "RHOP"]); },
    [`SKIPS[0]: must be ["YYYY-MM-DD","Show","why"]`]],
  ["C52", "a SKIPS row is dated \"Dec 25\"", s => { s.data.SKIPS.push(["Dec 25", "RHOP", `${T} break`]); },
    [`SKIPS[0]: bad date "Dec 25"`]],
  ["C53", "a SKIPS row names a show that isn't in FULL", s => { s.data.SKIPS.push(["2026-12-25", `${T} Show`, `${T} break`]); },
    [`SKIPS[0]: show "${T} Show" isn't in FULL`]],
  ["C54", "a SKIPS row has an empty reason", s => { s.data.SKIPS.push(["2026-12-25", "RHOP", " "]); },
    [`SKIPS[0]: needs a reason (e.g. "Christmas break")`]],
  ["C55", "a show is both skipped and airing on the same night", s => { s.data.SKIPS.push(["2026-12-13", "RHOP", `${T} break`]); },
    [`SKIPS[0]: RHOP also has an episode on 2026-12-13; remove one or the other`]],
  ["C56", "an episode that aired 9 days ago is still tagged TV listing", s => { s.data.EPISODES[0][4] = "li"; },
    [`EPISODES RHOP 2026-11-29 aired but is still "li"; ${FIX}`]],
  ["C57", "a WWHL airing from last week is still tagged Reported", s => { s.data.WWHL.airings["2026-12-03"][2] = "rep"; },
    [`WWHL.airings["2026-12-03"] aired but is still "rep"; ${FIX}`]],
  ["C58", "WWHL guests from last week are still tagged TV listing", s => { s.data.WWHL.guests["2026-12-03"][1] = "li"; },
    [`WWHL.guests["2026-12-03"] aired but is still "li"; ${FIX}`]],
  ["C59", "a finished WWHL off week is still tagged Reported", s => { s.data.WWHL.off[0][3] = "rep"; },
    [`WWHL.off 2026-11-22..2026-11-28 is over but still "rep"; ${FIX}`]],
  ["C60", "a past event is still tagged TV listing", s => { s.data.EVENTS.push(["2026-12-01", `${T} event`, "not real", "li", ""]); },
    [`EVENTS "${T} event" (2026-12-01) is past but still "li"; ${FIX}`]],
  ["C61", "an old archive row is still tagged TV listing", s => { s.history.episodes[0][4] = "li"; },
    [`history.json RHONY 2026-09-08 is still "li"; settle it in history.json`]],
  ["C62", "an archived WWHL airtime is still tagged TV listing", s => { s.history.wwhl["2026-11-19"].st = "li"; },
    [`history.json WWHL 2026-11-19 airtime is still "li"; settle it in history.json`]],
  ["C62", "archived WWHL guests are still tagged Reported", s => { s.history.wwhl["2026-11-19"].gst = "rep"; },
    [`history.json WWHL 2026-11-19 guests are still "rep"; settle it in history.json`]],
  ["C63", "checked.json is missing", s => { s.checked = null; },
    [`checked.json is missing or unreadable`], ["C64"]],
  ["C63", "checked.json is not JSON", s => { s.checked = "{ not json"; },
    [`checked.json is missing or unreadable`], ["C64"]],
  ["C64", "an upcoming episode has no check date", s => { delete s.checked.facts["EP|2026-12-13|RHOP"]; },
    [`checked.json has no check date for EP|2026-12-13|RHOP: re-check it against its source and record ["source","2026-12-08"], or set it to "chk"`]],
  ["C64", "upcoming WWHL guests have no check date", s => { delete s.checked.facts["WG|2026-12-09"]; },
    [`checked.json has no check date for WG|2026-12-09: re-check it against its source and record ["source","2026-12-08"], or set it to "chk"`]],
  ["C65", "a check date is tomorrow", s => { s.checked.facts["EP|2026-12-13|RHOP"][1] = "2026-12-09"; },
    [`checked.json EP|2026-12-13|RHOP: check date 2026-12-09 is in the future`]],
  ["C66", "tonight's episode was last checked yesterday", s => { s.checked.facts["EP|2026-12-08|RHONY"][1] = "2026-12-07"; },
    [`EP|2026-12-08|RHONY was last checked 2026-12-07 (bravo_schedule); it must be re-checked today when it airs this soon. Re-check it, or drop it to "chk"`]],
  ["C66", "an episode five nights out was last checked three days ago", s => { s.checked.facts["EP|2026-12-13|RHOP"][1] = "2026-12-05"; },
    [`EP|2026-12-13|RHOP was last checked 2026-12-05 (bravo_schedule); it must be re-checked within 2 days when it airs this soon. Re-check it, or drop it to "chk"`]],
  ["C66", "tonight's WWHL guests were last checked two days ago", s => { s.checked.facts["WG|2026-12-08"][1] = "2026-12-06"; },
    [`WG|2026-12-08 was last checked 2026-12-06 (${JSON.parse(BASE).checked.facts["WG|2026-12-08"][0]}); it must be re-checked within 1 day when it airs this soon. Re-check it, or drop it to "chk"`]],
  ["C67", "a Confirmed episode was only checked against a TV listing", s => { s.checked.facts["EP|2026-12-13|RHOP"][0] = "tv_passport"; },
    [`EP|2026-12-13|RHOP is "ok" but was last checked against tv_passport, which isn't an owner source for it (bravo_schedule, bravo_schedule_page, bravo_wwhl_page, bravo_daily_dish). Confirm it with the owner or use li/rep`]],
  ["C67", "Confirmed WWHL guests were only checked against a fan site", s => { s.data.WWHL.guests["2026-12-09"][1] = "ok"; },
    [`WG|2026-12-09 is "ok" but was last checked against ${JSON.parse(BASE).checked.facts["WG|2026-12-09"][0]}, which isn't an owner source for it (bravo_daily_dish, bravo_wwhl_page, bravo_wwhl_x, bravo_social). Confirm it with the owner or use li/rep`]],
  ["C68", "Bravo's grid disagrees about tonight and no decision is recorded", s => { s.diff = item(); },
    [`Bravo's grid (read 2026-12-08T22:02:50.837Z) differs for EP|2026-12-08|RHONY: ${T}: change the time to 21:00. Apply it, or add "EP|2026-12-08|RHONY|time": "reason" to checked.json decisions`]],
  ["C69", "reconcile.py crashes", s => { s.diffFails = true; },
    null /* the message carries the folder the check ran in; the test below checks its shape */],
  ["C69", "reconcile.py prints something that isn't JSON", s => { s.diff = "Traceback (most recent call last):"; },
    null],
  ["C69", "Bravo's grid file is not JSON", s => { s.grid = "{ not json"; },
    null],
  ["C70", "a RADAR source link is a javascript: address (it would run on a tap)", s => { s.data.RADAR[0][3] = "javascript:alert(document.domain)"; },
    [`RADAR[0] "RHOBH S16": link "javascript:alert(document.domain)" must be a web address starting with https:// or http://`]],
  ["C70", "a trailer link is a data: address", s => { s.data.TRAILERS.RHONY = "data:text/html,<script>alert(1)</script>"; },
    [`TRAILERS["RHONY"]: link "data:text/html,<script>alert(1)</script>" must be a web address starting with https:// or http://`]],
  ["C70", "a reunion source link hides javascript: behind a space and capitals", s => { s.data.REUNIONS[0][4] = " JaVaScRiPt:alert(1)"; },
    [`REUNIONS[0] RHONY: link " JaVaScRiPt:alert(1)" must be a web address starting with https:// or http://`]],
  ["C70", "an event, a change and a source each carry a bad link", s => { s.data.EVENTS[0][4] = "vbscript:msgbox(1)"; s.data.CHANGES[0][3] = "//evil.example/x"; s.data.SOURCES[0][1] = 'https://www.bravotv.com/" onclick="alert(1)'; },
    [`EVENTS[0] "Watch Party by Bravo, NYC": link "vbscript:msgbox(1)" must be a web address starting with https:// or http://`,
     `CHANGES[0] (Dec 7): link "//evil.example/x" must be a web address starting with https:// or http://`,
     `SOURCES[0] "Bravo: Winter 2026 schedule": link "https://www.bravotv.com/" onclick="alert(1)" must be a web address starting with https:// or http://`]],
  ["C70", "an After Show's watch link is a javascript: address", s => { s.data.AFTERSHOWS[0].url = "javascript:void(0)"; },
    [`AFTERSHOWS "RHONY After Show S16": url: link "javascript:void(0)" must be a web address starting with https:// or http://`]],
  ["C71", "a returning show has no full name or colours", s => { s.data.RETURNING = { "RHOXX": { season: 2, news: [] } }; },
    [`RETURNING["RHOXX"]: show missing from FULL or SHOWS`]],
  ["C71", "a returning show's season is text", s => { s.data.RETURNING = { "RHOP": { season: "12", news: [] } }; },
    [`RETURNING["RHOP"]: must be {season: <number>, news: [...]}`]],
  ["C71", "a line of news has no source, a javascript: source, or a date to come", s => { s.data.RETURNING = { "RHOP": { season: 12, news: [["2026-12-01", "Renewed.", "rep"], ["2026-12-01", "Renewed.", "rep", "javascript:alert(1)"], ["2027-12-01", "Renewed.", "rep", "https://example.com/"]] } }; },
    [0, 1, 2].map(i => `RETURNING["RHOP"] news[${i}]: must be [date reported, text, status, source URL, last day to show it (optional)]`)],
];
/* Rules v1 never had: v1 passes their cases, and the new check.js adds their messages last. */
const NEW_IN_V2 = new Set(["C70", "C71"]);

/* Cases that must PASS: the other side of a rule, so a port that became stricter than v1 is caught too. */
const QUIET = [
  ["C68", "the grid disagrees, but a decision explains it", s => { s.diff = item(); s.checked.decisions["EP|2026-12-08|RHONY|time"] = `${T} reason`; }],
  ["C68", "the grid disagrees about a night later this week (not tonight or tomorrow)", s => { s.diff = item({ tonight_or_tomorrow: false }); }],
  ["C68", "the grid was read more than 36 hours ago, so reconcile.py is not even run", s => { s.grid.read_at = "2026-12-06T12:00:00.000Z"; s.diffFails = true; }],
  ["C69", "there is no grid file at all", s => { s.grid = null; s.diffFails = true; }],
  ["C64", "a row tagged \"sources disagree\" needs no check date", s => { ep(s, "RHOP", "2026-12-13")[4] = "chk"; delete s.checked.facts["EP|2026-12-13|RHOP"]; }],
  ["C32", "an empty week is fine when QUIET_THROUGH covers it", s => { s.data.EPISODES = s.data.EPISODES.filter(e => e[0] < TODAY); s.data.GRID.forEach(g => { g[1] = []; }); s.data.QUIET_THROUGH = "2026-12-14"; s.grid = null; }],
  ["C50", "a missing weekly night is fine when SKIPS explains it", s => { drop(s, "RHONY", "2026-12-15"); s.data.SKIPS.push(["2026-12-15", "RHONY", `${T} break`]); }],
  ["C28", "something is still TBA, but two sources were searched today", s => { delete s.data.WWHL.guests["2026-12-09"]; }],
  ["C07", "UPDATED is yesterday (allowed until the morning run)", s => { s.data.UPDATED = "2026-12-07"; }],
  ["C09", "LISTED_THROUGH covers exactly 7 nights", s => { s.data.LISTED_THROUGH = "2026-12-14"; drop(s, "RHONY", "2026-12-15"); s.data.EPISODES = s.data.EPISODES.filter(e => e[0] <= "2026-12-14" || e[0] > "2026-12-21"); }],
  ["C19", "a WWHL airing at 3:30 AM the next morning belongs to its night", s => { s.data.WWHL.airings["2026-12-07"][1] = "2026-12-08 05:59"; }],
  ["C70", "plain http links and empty links are fine", s => { s.data.SOURCES[0][1] = "http://www.bravotv.com/schedule"; s.data.REUNIONS[0][4] = ""; s.data.AFTERSHOWS[0].url = null; }],
  ["C71", "a returning show with sourced news is fine", s => { s.data.RETURNING = { "RHOP": { season: 12, news: [["2026-12-01", "Renewed.", "rep", "https://example.com/"], ["2026-12-01", "Not Jan 7.", "ok", "https://example.com/", "2027-01-07"]] } }; }],
];

/* ---------- running a case inside this process ---------- */
function build(c) { const s = fresh(); c[2](s); return s; }
function parsed(v, name) {
  if (v === null) { const e = new Error(`ENOENT: no such file or directory, open '${name}'`); e.code = "ENOENT"; throw e; }
  return typeof v === "string" ? JSON.parse(v) : v;
}
function fire(s) {
  return rules.check({
    data: s.data, today: s.now.slice(0, 10), nowMs: Date.parse(s.now),
    history: () => parsed(s.history, "history.json"),
    checked: () => parsed(s.checked, "checked.json"),
    grid: () => parsed(s.grid, "prefetch/bravo-grid.json"),
    gridDiff: () => { if (s.diffFails) throw new Error("Command failed: python3 reconcile.py\nTraceback (most recent call last):"); return s.diff === undefined ? '{"items":[]}' : s.diff; },
  });
}

/* ---------- running a case as two real processes: v1's check.js and the new one ---------- */
const FREEZE = path.join(ROOT, "tests", "parity", "freeze");
const tmpDirs = [];
function put(dir, name, v) {
  if (v === null) return;
  fs.mkdirSync(path.dirname(path.join(dir, name)), { recursive: true });
  fs.writeFileSync(path.join(dir, name), typeof v === "string" ? v : JSON.stringify(v));
}
function lay(s) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "ct-rules-"));
  tmpDirs.push(dir);
  put(dir, "data.js", Object.keys(s.data).map(k => `const ${k} = ${JSON.stringify(s.data[k])};`).join("\n") + "\n");
  put(dir, "history.json", s.history);
  put(dir, "checked.json", s.checked);
  put(dir, "prefetch/bravo-grid.json", s.grid);
  for (const f of ["check.js", "src/data/loader.js", "src/data/clock.js", "src/checks/data_rules.js"]) put(dir, f, fs.readFileSync(path.join(ROOT, f), "utf8"));
  put(dir, "check_v1.js", fs.readFileSync(path.join(__dirname, "v1_check.js"), "utf8"));
  /* reconcile.py: the real one, unless the case says what it prints (then a stand-in that prints exactly that) */
  put(dir, "reconcile.py", s.diffFails ? "import sys\nsys.stderr.write('TEST FIXTURE: reconcile.py crashed on purpose\\n')\nsys.exit(1)\n"
    : s.diff !== undefined ? `import sys\nsys.stdout.write(${JSON.stringify(s.diff)})\n`
    : fs.readFileSync(path.join(ROOT, "reconcile.py"), "utf8"));
  return dir;
}
async function proc(dir, file, s, frozenByShim) {
  const env = Object.assign({}, process.env, { CT_NOW: s.now, PYTHONPATH: FREEZE });
  delete env.CT_ROOT; delete env.NODE_OPTIONS; delete env.CT_FREEZE_LOG;
  if (frozenByShim) env.NODE_OPTIONS = `--require ${path.join(FREEZE, "freeze.js")}`;   // v1 reads the system clock, so it needs the shim
  try {
    const r = await execFile("node", [path.join(dir, file)], { env, cwd: dir, maxBuffer: 16e6 });
    return { code: 0, out: r.stdout, err: r.stderr };
  } catch (e) { return { code: e.code, out: e.stdout, err: e.stderr }; }
}
async function both(s) {
  const dir = lay(s);
  const [v1, v2] = await Promise.all([proc(dir, "check_v1.js", s, true), proc(dir, "check.js", s, false)]);
  return { dir, v1, v2 };
}

/* ---------- the tests ---------- */
const proof = [];

test("the starting day passes every rule, in v1 and in v2", async () => {
  const s = fresh();
  assert.deepEqual(fire(s), []);
  const { v1, v2 } = await both(s);
  assert.deepEqual(v2, { code: 0, out: "freshness check ok\n", err: "" });
  assert.deepEqual(v1, v2);
});

test("every rule C01 to C71 has a failing-on-purpose case, and no case names an unknown rule", () => {
  const have = new Set(CASES.map(c => c[0]));
  assert.deepEqual(rules.IDS.filter(id => !have.has(id)), [], "rules with no test");
  assert.deepEqual([...have].filter(id => !rules.IDS.includes(id)), [], "tests for rules that don't exist");
  assert.equal(rules.IDS.length, 70);
});

test("each rule fails on purpose with v1's exact message", { concurrency: 8 }, async (t) => {
  await Promise.all(CASES.map(([id, what, , want, also = []], i) => t.test(`${id}: ${what}`, async () => {
    const s = build(CASES[i]);
    const got = fire(s);
    const mine = got.filter(e => e.id === id).map(e => e.msg);
    assert.ok(mine.length, `${id} did not fire`);
    if (want) assert.deepEqual(mine, want);
    else {
      assert.equal(mine.length, 1);
      assert.match(mine[0], /^grid comparison \(reconcile\.py\) failed: \S/);
      assert.ok(!mine[0].includes("\n"), "only the first line of the failure is printed");
    }
    assert.deepEqual([...new Set(got.map(e => e.id))].sort(), [id, ...also].sort(), "rules that fired");

    const { v1, v2 } = await both(s);
    assert.equal(v2.code, 1, "check.js must exit 1");
    assert.equal(v2.out, "");
    assert.ok(v2.err.includes("FRESHNESS CHECK FAILED:\n- "), v2.err.slice(0, 80));   // a crashing reconcile.py writes its own line first
    if (want) for (const m of want) assert.ok(v2.err.split("\n").includes("- " + m), `check.js did not print: ${m}`);
    else assert.match(v2.err, /^- grid comparison \(reconcile\.py\) failed: \S/m);
    if (NEW_IN_V2.has(id)) {
      assert.deepEqual(v1, { code: 0, out: "freshness check ok\n", err: "" }, "v1 had no such rule, so it let this through");
      assert.deepEqual(v2.err.trim().split("\n").slice(1), want.map(m => "- " + m), "only the new rule's messages");
    } else assert.deepEqual(v2, v1, "v1's check.js and the new check.js must print the same thing");
    proof[i] = [id, what, mine[0], also];
  })));
});

test("each rule stays quiet when it should, same as v1", { concurrency: 8 }, async (t) => {
  await Promise.all(QUIET.map((c) => t.test(`${c[0]}: ${c[1]}`, async () => {
    const s = build(c);
    assert.deepEqual(fire(s), []);
    const { v1, v2 } = await both(s);
    assert.deepEqual(v2, { code: 0, out: "freshness check ok\n", err: "" });
    assert.deepEqual(v2, v1);
  })));
});

test("the same day at other moments: v1 and v2 agree message for message", { concurrency: 4 }, async (t) => {
  const moments = ["2026-12-08T05:59:00-05:00", "2026-12-08T23:59:00-05:00", "2026-12-09T00:30:00-05:00", "2026-12-10T12:00:00-05:00", "2026-12-16T09:00:00-05:00", "2027-01-20T09:00:00-05:00"];
  await Promise.all(moments.map(now => t.test(now, async () => {
    const s = Object.assign(fresh(), { now });
    const { v1, v2 } = await both(s);
    assert.deepEqual(v2, v1);
    const lines = v2.code ? v2.err.trim().split("\n").slice(1).map(l => l.slice(2)) : [];
    assert.deepEqual(rules.run({ data: loader.data(FX), today: now.slice(0, 10), nowMs: Date.parse(now), history: () => loader.history(FX), checked: () => loader.checked(FX), grid: () => parsed(s.grid), gridDiff: () => '{"items":[]}' }).filter(m => !m.startsWith("Bravo's grid")), lines.filter(m => !m.startsWith("Bravo's grid")));
  })));
});

test("messages come out in v1's order when several rules fail at once", async () => {
  const s = fresh();
  s.data.UPDATED = "2026-12-06"; s.data.RADAR[0][4] = ""; s.data.SKIPS.push(["Dec 25", "RHOP", `${T} break`]); s.data.EPISODES[0][4] = "li"; delete s.checked.facts["EP|2026-12-13|RHOP"];
  assert.deepEqual(fire(s).map(e => e.id), ["C01", "C07", "C52", "C56", "C64"]);
  const { v1, v2 } = await both(s);
  assert.deepEqual(v2, v1);
});

test.after(() => {
  for (const d of tmpDirs) fs.rmSync(d, { recursive: true, force: true });
  if (proof.filter(Boolean).length !== CASES.length) return;   // only write the table from a full, passing run
  const cell = x => String(x).replace(/\|/g, "\\|");
  const rows = proof.map(([id, what, msg, also]) => `| ${id} | ${cell(what)} | \`${cell(msg.replace(/\/[^\s:]*ct-rules-[^\s/]*\//g, "<folder>/"))}\`${also.length ? ` (also trips ${also.join(", ")})` : ""} |`);
  const text = `# Data rules C01 to C71, each failing on purpose\n\nStarting day: the site's data on Dec 8, 2026 (it passes). Each row breaks one thing. v1's check.js and the new check.js printed the same bytes for every row, except the rules new in v2 (${[...NEW_IN_V2].join(", ")}), which v1 let through.\n\n| Rule | What was broken on purpose | What the check said |\n|---|---|---|\n${rows.join("\n")}\n\n${QUIET.length} more cases check the other side (the rule stays quiet when it should), also identical to v1.\n`;
  fs.mkdirSync(path.join(ROOT, ".parity"), { recursive: true });
  fs.writeFileSync(path.join(ROOT, ".parity", "proof-data-rules.md"), text);
});
