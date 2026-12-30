"use strict";
/* The data rules, C01 to C71 (PLAN 5.1). v1 kept these in one long script (check.js). They are the same rules here,
   in the same order, with the same messages, as a function that takes its data and the date as inputs so each rule
   can be tested by itself (tests/js/data_rules.test.js breaks one thing per rule and proves the rule fires).
   C70 is new in v2 (Dec 23, 2026, audit SEC-02); v1 had no rule for it, so it comes after every v1 message. C71 (Dec 30, 2026) holds RETURNING.

   check.js is still the entry point the build runs. It gathers the inputs and prints what this returns.

   check(input) -> [{id: "C07", msg: "UPDATED is 2026-12-06; bump it"}, ...]   in the order v1 printed them
   run(input)   -> just the messages

   input:
     data      every list in data.js, by name (from the loader)
     today     today's date in New York, "YYYY-MM-DD"
     nowMs     the current instant in milliseconds (only used for "was Bravo's grid read in the last 36 hours?")
     history   () => history.json, parsed. Throws if the file is missing or unreadable.
     checked   () => checked.json, parsed. Throws if the file is missing or unreadable.
     grid      () => prefetch/bravo-grid.json, parsed. Throws with code "ENOENT" when there is no grid file.
     gridDiff  () => what reconcile.py printed for today (a JSON string). Only called when the grid is fresh.

   No rule may be dropped, loosened or skipped to get a build through (PLAN 2.1.8). A change to a rule is listed in the PR. */

const IDS = Array.from({ length: 71 }, (_, i) => "C" + String(i + 1).padStart(2, "0"));

function check(input) {
  const ctx = input.data, today = input.today;
  const out = [];
  const err = (id, msg) => { out.push({ id, msg }); };

  const days = (a, b) => Math.round((new Date(b) - new Date(a)) / 864e5);
  const key = (show, s) => { const m = /\bS(\d+)\b/.exec(s || ""); return m ? `${show} S${m[1]}` : show; }; // same show + same season = already aired
  const aired = new Set([...ctx.HISTORY.map(h => key(h[1], h[2])), ...ctx.EPISODES.filter(e => e[0] <= today).map(e => key(e[2], e[3]))]);
  const norm = s => " " + s.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim() + " ";

  /* On the radar: verified in the last week, and not about something that already aired */
  ctx.RADAR.forEach(r => {
    if (!r[4]) err("C01", `RADAR "${r[0]}" has no verified date`);
    else if (days(r[4], today) >= 7) err("C02", `RADAR "${r[0]}" last verified ${r[4]}; re-check it`);
    aired.forEach(s => { if (norm(r[0] + " " + r[1]).includes(norm(s))) err("C03", `RADAR "${r[0]}" mentions "${s}", which already aired; move it to HISTORY`); });
  });
  ctx.PREMIERES.forEach(p => { if (p.date < today) err("C04", `PREMIERES "${p.title}" (${p.date}) is past; move it to HISTORY`); });

  const isDate = s => typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s) && !isNaN(new Date(s + "T00:00:00Z")) && new Date(s + "T00:00:00Z").toISOString().slice(0, 10) === s;
  const isTime = s => typeof s === "string" && /^([01]\d|2[0-3]):[0-5]\d$/.test(s);
  const plus = (d, n) => new Date(new Date(d + "T00:00:00Z").getTime() + n * 864e5).toISOString().slice(0, 10);

  if (!isDate(ctx.UPDATED)) err("C05", `UPDATED "${ctx.UPDATED}" is not a valid YYYY-MM-DD date`);
  else if (ctx.UPDATED > today) err("C06", `UPDATED ${ctx.UPDATED} is in the future (today is ${today} in New York)`);
  else if (days(ctx.UPDATED, today) > 1) err("C07", `UPDATED is ${ctx.UPDATED}; bump it`);
  if (!isDate(ctx.LISTED_THROUGH)) err("C08", `LISTED_THROUGH "${ctx.LISTED_THROUGH}" is not a valid YYYY-MM-DD date`);
  else if (ctx.LISTED_THROUGH < plus(today, 6)) err("C09", `LISTED_THROUGH ${ctx.LISTED_THROUGH} doesn't cover the next 7 nights (needs ${plus(today, 6)} or later); add episodes`);

  /* row shapes: a typo here silently drops an episode from the page */
  const ST = new Set(["ok", "li", "rep", "chk"]), seen = new Set();
  ctx.EPISODES.forEach((e, i) => {
    const id = `EPISODES[${i}] ${e[2]} ${e[0]}`;
    if (!isDate(e[0])) err("C10", `${id}: bad date`);
    if (e[1] !== "" && !isTime(e[1])) err("C11", `${id}: time "${e[1]}" must be HH:MM (24h) or ""`);
    if (!ST.has(e[4])) err("C12", `${id}: status "${e[4]}" must be ok, li, rep or chk`);
    if (e[6] != null && e[6] !== "" && e[6] !== "streaming" && !isDate(e[6])) err("C13", `${id}: 7th field must be null, "streaming" or an early-drop date`);
    const m = /\bS(\d+) E(\d+)/.exec(e[3] || "");
    if (m) { const k = `${e[2]} S${m[1]}E${m[2]}`; if (seen.has(k)) err("C14", `${id}: duplicate episode ${k}`); seen.add(k); }
  });

  /* WWHL: every listed night needs a real Bravo airtime, on that date or after midnight */
  const W = ctx.WWHL || {};
  if (W.time) err("C15", `WWHL.time is no longer used: list each night in WWHL.airings with Bravo's exact airtime`);
  Object.entries(W.airings || {}).forEach(([n, a]) => {
    const id = `WWHL.airings["${n}"]`;
    if (!isDate(n)) return err("C16", `${id}: bad night date`);
    if (!Array.isArray(a) || a.length < 3) return err("C17", `${id}: must be [episode, "YYYY-MM-DD HH:MM", status]`);
    const [ad, at] = String(a[1]).split(" ");
    if (!isDate(ad) || !isTime(at)) err("C18", `${id}: airtime "${a[1]}" must be "YYYY-MM-DD HH:MM"`);
    else if (ad !== n && !(ad === plus(n, 1) && at < "06:00")) err("C19", `${id}: airtime ${a[1]} must be that night or before 6 AM the next morning`);
    else if (ad === n && at < "12:00") err("C20", `${id}: airtime ${a[1]} is early morning, so it belongs to the night before ("${plus(n, -1)}"), not "${n}"`);
    if (!ST.has(a[2])) err("C21", `${id}: status "${a[2]}" must be ok, li, rep or chk`);
    if ((W.off || []).some(o => n >= o[0] && n <= o[1])) err("C22", `${id}: falls inside an off week; remove one or the other`);
  });
  Object.entries(W.guests || {}).forEach(([n, g]) => {
    const id = `WWHL.guests["${n}"]`;
    if (!isDate(n)) return err("C23", `${id}: bad date`);
    if (!Array.isArray(g) || typeof g[0] !== "string" || !g[0].trim()) err("C24", `${id}: must be ["Guest & Guest", status]`);
    else if (!ST.has(g[1])) err("C25", `${id}: status "${g[1]}" must be ok, li, rep or chk`);
    if (n >= today && n <= plus(today, 6) && !(W.airings || {})[n]) err("C26", `${id}: no matching night in WWHL.airings, so these guests would never show`);
  });

  /* Nothing stays TBA without a search. Anything still unconfirmed in the next few nights (WWHL guests in the next 4 nights,
     an episode time in the next 7) needs TBA_CHECK stamped today with the sources searched (see the daily task's guest/TBA step). */
  {
    const pend = [...Object.keys(W.airings || {}).filter(n => n >= today && n <= plus(today, 3) && !(W.guests || {})[n]).map(n => `WWHL ${n} guests`),
      ...ctx.EPISODES.filter(e => e[0] >= today && e[0] <= plus(today, 6) && e[1] === "").map(e => `${e[2]} ${e[0]} time`)];
    const T = ctx.TBA_CHECK || {};
    if (T.date != null && !isDate(T.date)) err("C27", `TBA_CHECK.date "${T.date}" is not a valid YYYY-MM-DD date`);
    if (pend.length && !(T.date === today && Array.isArray(T.sources) && T.sources.filter(s => String(s).trim()).length >= 2))
      err("C28", `still TBA: ${pend.join(", ")}. Search at least 2 sources (Bravo, Interbridge, LateNighter, Seat42F, Peacock...), fill in anything found, then set TBA_CHECK = {date:"${today}", sources:[...], note:"..."} in data.js`);
  }
  Object.entries(W.airings || {}).forEach(([n, a]) => {
    if (Array.isArray(a) && !(Number.isInteger(a[0]) && a[0] > 0)) err("C29", `WWHL.airings["${n}"]: episode number must be a positive whole number`);
    if (Array.isArray(a) && a[3] != null && !(Number.isInteger(a[3]) && a[3] >= 10 && a[3] <= 180)) err("C30", `WWHL.airings["${n}"]: runtime must be 10-180 minutes`);
  });
  ctx.EPISODES.forEach((e, i) => { if (e[8] != null && e[8] !== "" && !(Number.isInteger(e[8]) && e[8] >= 15 && e[8] <= 240)) err("C31", `EPISODES[${i}] ${e[2]} ${e[0]}: runtime "${e[8]}" must be 15-240 minutes`); });

  /* an emptied or truncated EPISODES list must never pass as "nothing new this week" */
  {
    const wk = ctx.EPISODES.filter(e => e[0] >= today && e[0] <= plus(today, 6)).length;
    if (!wk && !(isDate(ctx.QUIET_THROUGH || "") && ctx.QUIET_THROUGH >= plus(today, 6))) err("C32", `no new episodes in the next 7 nights. If Bravo really has none, set QUIET_THROUGH = "YYYY-MM-DD" in data.js; otherwise episodes are missing`);
  }
  (ctx.PREMIERES || []).forEach(p => { if (!isDate(p.date)) err("C33", `PREMIERES "${p.title}": bad date "${p.date}"`); });
  (ctx.RADAR || []).forEach(r => { if (r[4] && isDate(r[4]) && r[4] > today) err("C34", `RADAR "${r[0]}": last-verified date ${r[4]} is in the future`); });
  (ctx.PREMIERES || []).forEach(p => { if (p.time && !isTime(p.time)) err("C35", `PREMIERES "${p.title}": time must be HH:MM or "" when not announced`); });
  const used = new Set([...ctx.EPISODES.map(e => e[2]), ...ctx.HISTORY.map(h => h[1]), ...ctx.PREMIERES.map(p => p.show).filter(Boolean), ...ctx.GRID.flatMap(g => g[1].map(s => s[1])), ...(ctx.AFTERSHOWS || []).map(a => a.show), ...(ctx.REUNIONS || []).map(r => r[0]), "WWHL"]);
  used.forEach(s => { if (!ctx.FULL || !ctx.FULL[s]) err("C36", `FULL is missing the official full name for "${s}"`); });

  // CAST: every entry is sourced, dated and spelled out (shown on show pages only while its season is current)
  Object.entries(ctx.CAST || {}).forEach(([show, c]) => {
    const id = `CAST["${show}"]`;
    if (!ctx.FULL || !ctx.FULL[show]) err("C37", `${id}: show missing from FULL`);
    if (!Number.isInteger(c.season) || c.season < 1) err("C38", `${id}: season must be a number`);
    const names = [...(c.cast || []), ...(c.newcomer || []), ...(c.friends || [])];
    if (!(c.cast || []).length || names.some(n => typeof n !== "string" || !n.trim())) err("C39", `${id}: needs a cast list of names`);
    if (new Set(names).size !== names.length) err("C40", `${id}: a name is listed twice`);
    Object.keys(c.roles || {}).forEach(n => { if (!names.includes(n)) err("C41", `${id}: role given for "${n}", who isn't in the list`); });
    if (!/^https:\/\//.test(c.src || "")) err("C42", `${id}: needs a source URL`);
    if (!isDate(c.checked) || c.checked > today) err("C43", `${id}: checked must be a past or present YYYY-MM-DD date`);
  });

  /* Peacock links: only real peacocktv.com pages (an article or a guessed link must never sit in a "Watch on Peacock" slot) */
  const PK = /^https:\/\/www\.peacocktv\.com\//;
  ctx.EPISODES.forEach((e, i) => { if (e[7] && !PK.test(e[7])) err("C44", `EPISODES[${i}] ${e[2]} ${e[0]}: Peacock link "${e[7]}" isn't a peacocktv.com page`); });
  Object.entries(ctx.SHOWS || {}).forEach(([s, m]) => { if (m[4] && !PK.test(m[4])) err("C45", `SHOWS["${s}"]: Peacock link isn't a peacocktv.com page`); });
  if (W.peacock && !PK.test(W.peacock)) err("C46", `WWHL.peacock isn't a peacocktv.com page`);
  (ctx.AFTERSHOWS || []).forEach(a => { if (a.pkurl && !PK.test(a.pkurl)) err("C47", `AFTERSHOWS "${a.title}": pkurl must be a peacocktv.com page (url is for the Bravo page)`); });

  /* Missing episodes: the archive (history.json) + data.js must number each season without gaps, and a show with a weekly
     slot in GRID needs a row on every one of its nights through LISTED_THROUGH while it's in GRID (remove the GRID slot when a season ends).
     A real skip (holiday, special) goes in SKIPS = [["YYYY-MM-DD","Show","why"], ...] in data.js. */
  let arch = [];
  try { arch = input.history().episodes || []; } catch (e) { err("C48", "history.json is missing or unreadable"); }
  {
    const nums = {};
    [...arch, ...ctx.EPISODES].forEach(e => {
      const m = /^S(\d+) E(\d+)(?:[–-](\d+))?/.exec(e[3] || "");
      if (!m) return;
      const k = `${e[2]} S${m[1]}`;
      (nums[k] = nums[k] || new Set());
      for (let n = +m[2]; n <= +(m[3] || m[2]); n++) nums[k].add(n);
    });
    Object.entries(nums).forEach(([k, set]) => {
      const a = [...set].sort((x, y) => x - y);
      const miss = [];
      for (let n = a[0]; n < a[a.length - 1]; n++) if (!set.has(n)) miss.push(n);
      if (miss.length) err("C49", `${k}: episode${miss.length > 1 ? "s" : ""} ${miss.join(", ")} missing between E${a[0]} and E${a[a.length - 1]} (in neither data.js nor history.json)`);
    });
  }
  {
    const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], skips = ctx.SKIPS || [];
    const all = [...arch, ...ctx.EPISODES];
    (ctx.GRID || []).forEach(([day, slots]) => slots.filter(sl => !/After Show/.test(sl[2])).forEach(sl => {
      const end = isDate(ctx.LISTED_THROUGH || "") ? ctx.LISTED_THROUGH : plus(today, 6);
      for (let i = 0; plus(today, i) <= end; i++) {
        const d = plus(today, i);
        if (DOW[new Date(d + "T12:00:00Z").getUTCDay()] !== day) continue;
        const before = all.some(e => e[2] === sl[1] && e[0] < d);
        if (before && !ctx.EPISODES.some(e => e[2] === sl[1] && e[0] === d) && !skips.some(x => x[0] === d && x[1] === sl[1]))
          err("C50", `${sl[1]} has no episode on ${day} ${d}, but it has a weekly slot in GRID and listings run through ${end}. Add the episode, remove the GRID slot if the season ended,, or if Bravo really skips that night add ["${d}","${sl[1]}","reason"] to SKIPS in data.js`);
      }
    }));
  }

  /* SKIPS rows feed the holiday page and show pages, so a typo must fail loudly */
  (ctx.SKIPS || []).forEach((k, i) => {
    const id = `SKIPS[${i}]`;
    if (!Array.isArray(k) || k.length < 3) return err("C51", `${id}: must be ["YYYY-MM-DD","Show","why"]`);
    if (!isDate(k[0])) err("C52", `${id}: bad date "${k[0]}"`);
    if (!ctx.FULL || !ctx.FULL[k[1]]) err("C53", `${id}: show "${k[1]}" isn't in FULL`);
    if (typeof k[2] !== "string" || !k[2].trim()) err("C54", `${id}: needs a reason (e.g. "Christmas break")`);
    if (ctx.EPISODES.some(e => e[0] === k[0] && e[2] === k[1])) err("C55", `${id}: ${k[1]} also has an episode on ${k[0]}; remove one or the other`);
  });

  /* Settle the past: once something has aired, "TV listing" or "Reported" is no longer true. Peacock posts each episode the
     next morning, so by the second morning after a date every past row must be settled: "ok" (confirmed by Bravo or Peacock),
     "chk" (sources still disagree; say so), or removed / moved to SKIPS if it never aired. Covers EPISODES, WWHL airings,
     guests and off weeks, EVENTS, and archived rows in history.json that data.js no longer refreshes. */
  {
    const cut = plus(today, -2), open = s => s === "li" || s === "rep", fix = `settle it against Peacock/Bravo: "ok", "chk", or remove it`;
    ctx.EPISODES.forEach(e => { if (e[0] <= cut && open(e[4])) err("C56", `EPISODES ${e[2]} ${e[0]} aired but is still "${e[4]}"; ${fix}`); });
    Object.entries(W.airings || {}).forEach(([n, a]) => { if (n <= cut && open(a[2])) err("C57", `WWHL.airings["${n}"] aired but is still "${a[2]}"; ${fix}`); });
    Object.entries(W.guests || {}).forEach(([n, g]) => { if (n <= cut && open(g[1])) err("C58", `WWHL.guests["${n}"] aired but is still "${g[1]}"; ${fix}`); });
    (W.off || []).forEach(o => { if (o[1] <= cut && open(o[3])) err("C59", `WWHL.off ${o[0]}..${o[1]} is over but still "${o[3]}"; ${fix}`); });
    (ctx.EVENTS || []).forEach(e => { if (isDate(e[0]) && e[0] <= cut && open(e[3])) err("C60", `EVENTS "${e[1]}" (${e[0]}) is past but still "${e[3]}"; ${fix}`); });
    const live = new Set(ctx.EPISODES.map(e => { const m = /^S(\d+) E(\d+(?:[–-]\d+)?)/.exec(e[3] || ""); return m ? `${e[2]}|S${m[1]}E${m[2]}` : `${e[2]}|${e[0]}`; }));
    arch.forEach(e => {
      const m = /^S(\d+) E(\d+(?:[–-]\d+)?)/.exec(e[3] || "");
      const k = m ? `${e[2]}|S${m[1]}E${m[2]}` : `${e[2]}|${e[0]}`;
      if (!live.has(k) && e[0] <= cut && open(e[4])) err("C61", `history.json ${e[2]} ${e[0]} is still "${e[4]}"; settle it in history.json`);
    });
    let hw = {};
    try { hw = input.history().wwhl || {}; } catch (e) { /* already reported as C48 */ }
    Object.entries(hw).forEach(([n, v]) => {
      if (n > cut || (W.airings || {})[n] || (W.guests || {})[n]) return;
      if (open(v.st)) err("C62", `history.json WWHL ${n} airtime is still "${v.st}"; settle it in history.json`);
      if (open(v.gst)) err("C62", `history.json WWHL ${n} guests are still "${v.gst}"; settle it in history.json`);
    });
  }

  /* FACT FRESHNESS (smart-pulls spec items 4-5, Dec 6, 2026). A confirmed tag never stops the clock: every upcoming fact has an
     entry in checked.json ([source, "YYYY-MM-DD"]) and must have been re-checked recently enough for how soon it airs.
     build.py stamps rows that match Bravo's grid automatically (dated by the day the grid was read); guests, reunions, premieres
     and anything else are stamped by whoever checks them. Status "chk" rows are exempt (the page
     already tags them "sources disagree"). Status "ok" needs the fact's owner source; listings can only back li/rep. */
  {
    let CH = { facts: {}, decisions: {} };
    try { CH = input.checked(); CH.facts = CH.facts || {}; CH.decisions = CH.decisions || {}; } catch (e) { err("C63", "checked.json is missing or unreadable"); }
    const SCHED = new Set(["bravo_schedule", "bravo_schedule_page", "bravo_wwhl_page", "bravo_daily_dish"]);
    /* Premieres and reunions (D-04 + R-02, Track P1): "ok" only from NBCUniversal's press site (nbcumv), Peacock (peacock), Bravo's grid
       (bravo_schedule) or, since D-49 (Brent, Dec 18, 2026), a post from Bravo's own Instagram or X account (bravo_social), which stays
       for good. bravo_daily_dish and bravotv stay ONLY so check dates stamped before P1 can run out (14 days at most);
       the routines no longer open bravotv.com, so nothing new is stamped with them. P3 removes those two. */
    const NEWS = new Set(["nbcumv", "peacock", "bravo_schedule", "bravo_daily_dish", "bravotv", "bravo_social"]);
    const GUEST = new Set(["bravo_daily_dish", "bravo_wwhl_page", "bravo_wwhl_x", "bravo_social"]);
    const maxAge = (night, kind) => {
      const d = days(today, night);
      if (kind === "WG") return d <= 1 ? 1 : 2;          // guests: checked within a day for tonight/tomorrow, 2 days for later this week
      if (d <= 1) return 0;                               // tonight and tomorrow: checked today
      if (d <= 7) return 2; if (d <= 30) return 7; return 14;
    };
    const need = (key, night, st, owners, status_row) => {
      if (st === "chk") return;
      const c = CH.facts[key];
      if (!Array.isArray(c) || c.length < 2 || !isDate(c[1])) return err("C64", `checked.json has no check date for ${key}: re-check it against its source and record ["source","${today}"], or set it to "chk"`);
      if (c[1] > today) return err("C65", `checked.json ${key}: check date ${c[1]} is in the future`);
      const lim = status_row ? Math.min(7, maxAge(night)) : maxAge(night, key.split("|")[0]);
      if (days(c[1], today) > lim) err("C66", `${key} was last checked ${c[1]} (${c[0]}); it must be re-checked ${lim === 0 ? "today" : `within ${lim} day${lim === 1 ? "" : "s"}`} when it airs this soon. Re-check it, or drop it to "chk"`);
      if (st === "ok" && !String(c[0]).split("+").some(s => owners.has(s))) err("C67", `${key} is "ok" but was last checked against ${c[0]}, which isn't an owner source for it (${[...owners].join(", ")}). Confirm it with the owner or use li/rep`);
    };
    ctx.EPISODES.forEach(e => { if (e[0] >= today) need(`EP|${e[0]}|${e[2]}`, e[0], e[4], SCHED); });
    Object.entries(W.airings || {}).forEach(([n, a]) => { if (n >= today) need(`WWHL|${n}`, n, a[2], SCHED); });
    Object.entries(W.guests || {}).forEach(([n, g]) => { if (n >= today && n <= plus(today, 6)) need(`WG|${n}`, n, g[1], GUEST); });
    (ctx.REUNIONS || []).forEach(r => need(`REUNION|${r[0]}`, plus(today, 30), r[3], NEWS, true));
    (ctx.PREMIERES || []).forEach(p => need(`PREMIERE|${p.date}|${p.show}`, p.date, p.st, NEWS, true));

    /* Bravo's grid owns tonight's and tomorrow's schedule: any difference reconcile.py still finds for those nights must be
       applied, or explained in checked.json "decisions" ("key|kind": "reason"). Only runs with a grid read in the last 36 hours. */
    try {
      const g = input.grid();
      if (g.read_at && (input.nowMs - new Date(g.read_at).getTime()) < 36 * 3600e3) {
        const diff = input.gridDiff();
        JSON.parse(diff).items.filter(it => it.tonight_or_tomorrow && !CH.decisions[`${it.key}|${it.kind}`]).forEach(it =>
          err("C68", `Bravo's grid (read ${g.read_at}) differs for ${it.key}: ${it.edit}. Apply it, or add "${it.key}|${it.kind}": "reason" to checked.json decisions`));
      }
    } catch (e) { if (e.code !== "ENOENT") err("C69", `grid comparison (reconcile.py) failed: ${String(e.message).split("\n")[0]}`); }
  }

  /* Links: every link the pages draw from data.js is a plain web address (Dec 23, 2026, audit SEC-02). A "javascript:" or
     "data:" link would ship as a clickable link on the homepage and run on a tap. The Peacock links and the cast source
     already have stricter rules (C42, C44 to C47); these are the others. Empty means no link. */
  {
    const WEB = /^https?:\/\/[^\s"'<>]+$/;
    const link = (u, id) => { if (u != null && u !== "" && !(typeof u === "string" && WEB.test(u))) err("C70", `${id}: link "${String(u).slice(0, 80)}" must be a web address starting with https:// or http://`); };
    Object.entries(ctx.TRAILERS || {}).forEach(([s, u]) => link(u, `TRAILERS["${s}"]`));
    (ctx.REUNIONS || []).forEach((r, i) => link(r[4], `REUNIONS[${i}] ${r[0]}`));
    (ctx.EVENTS || []).forEach((e, i) => link(e[4], `EVENTS[${i}] "${e[1]}"`));
    (ctx.RADAR || []).forEach((r, i) => link(r[3], `RADAR[${i}] "${r[0]}"`));
    (ctx.CHANGES || []).forEach((c, i) => link(c[3], `CHANGES[${i}] (${c[0]})`));
    (ctx.SOURCES || []).forEach((x, i) => link(x[1], `SOURCES[${i}] "${x[0]}"`));
    (ctx.AFTERSHOWS || []).forEach(a => link(a.url, `AFTERSHOWS "${a.title}": url`));
  }

  /* RETURNING gives a show a page before its premiere date is out (/rhobh; audit SEO-07), so a typo must fail loudly, and
     every line of news needs a date, a tag and a source. New Dec 30, 2026. */
  Object.entries(ctx.RETURNING || {}).forEach(([show, r]) => {
    const id = `RETURNING["${show}"]`;
    if (!ctx.FULL || !ctx.FULL[show] || !ctx.SHOWS || !ctx.SHOWS[show]) err("C71", `${id}: show missing from FULL or SHOWS`);
    if (!r || !Number.isInteger(r.season) || r.season < 1 || !Array.isArray(r.news)) return err("C71", `${id}: must be {season: <number>, news: [...]}`);
    r.news.forEach((n, i) => {
      const ok = Array.isArray(n) && isDate(n[0]) && n[0] <= today && typeof n[1] === "string" && n[1].trim() && ["ok", "li", "rep", "chk"].includes(n[2]) && /^https?:\/\/[^\s"'<>]+$/.test(n[3]) && (n[4] == null || isDate(n[4]));
      if (!ok) err("C71", `${id} news[${i}]: must be [date reported, text, status, source URL, last day to show it (optional)]`);
    });
  });
  return out;
}

function run(input) {
  return check(input).map(e => e.msg);
}

module.exports = { check, run, IDS };
