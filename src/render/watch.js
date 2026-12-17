/* Clubhouse Extras: what the Watch guide's planner says, as HTML (Phase 4B).
   One plain script with two homes, like schedule.js. The build runs it in Node to write the plan the page opens
   with (src/build/extras.js), and the browser loads the same file inside /assets/watch.js to redraw the plan when
   a choice changes. So the page a phone gets and the page its script draws are the same code.

   Rules it follows:
   - It never reads a clock and never touches the page. It takes the watch bundle (D, the rows of
     /extras/data/watch.json), the choices (S: {f, rec, pace, nights, st}) and a plan worked out by plan.js or by
     scripts/extras/plan.py (the two agree, tests/test_extras.py), and returns HTML as text.
   - The words and the sums are main's (extras/ui/watch.js and extras/make.py there). Only the markup is new.
   - A date is never written here. A plan's nights carry data-d0 / data-d1 / data-d (days from today); the browser
     turns those into dates. Until it does, the page says "Nights 1–5" and "in 5.9 years". */
(function (root, make) {
  if (typeof module === "object" && module.exports) module.exports = make();
  else root.CTWatch = make();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const N = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");                 // 3,057
  const H = h => (h >= 100 ? N(Math.round(h)) : h.toFixed(1));                    // hours: 221 or 36.5
  const CHEV = '<svg class="chev" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const STAR = '<span class="star">Iconic</span>';
  const dot = k => `<i class="dot k-${k}" aria-hidden="true"></i>`;               // the page's own stylesheet gives k-<show> its colours
  const nights = (a, b) => (a === b ? "Night " + a : "Nights " + N(a) + "–" + N(b));
  const when = r => `<time data-d0="${r.firstDay}" data-d1="${r.lastDay}">${nights(r.firstNight, r.lastNight)}</time>`;
  const index = D => { const by = {}; D.forEach(f => { by[f.k] = f; }); return by; };
  const cell = (k, v) => `<div><span>${k}</span>${v}</div>`;
  const big = v => `<strong>${v}</strong>`;

  /** The plan card. fin: the words for "You'd finish" until the browser knows today's date ("in 5.9 years"). */
  function ticket(D, S, p, fin) {
    const done = `<strong data-d="${p.finishDay}">${fin || ""}</strong>`;
    if (S.f === "all") {
      return `<h2 class="tk-name">The whole Housewives universe</h2><p class="tk-sub">${D.length} US franchises, in the order we’d watch them</p>` +
        `<div class="big">${cell("Episodes", big(N(p.episodes)))}${cell("Hours", big(H(p.hours)))}${cell("Watch nights", big(N(p.nights)))}${cell("You’d finish", done)}</div>` +
        `<p class="why">${S.rec ? "Start small with Rhode Island, take the fresh New York reboot next, then work through the big four. Save Ultimate Girls Trip until you know the casts." : "Every season of every franchise, in our suggested order. Pack snacks."}</p>`;
    }
    const f = index(D)[S.f], start = S.rec ? f.start : 1;
    const why = S.rec || f.start === 1 ? f.why : (f.alt && f.alt.season === 1 ? f.alt.reason : "Every season from the very first episode.");
    return `<h2 class="tk-name">${esc(f.n)}</h2><p class="tk-sub">${esc(f.st)} · streaming: ${esc(f.stream)}</p>` +
      `<div class="big">${cell("Start at", big("Season " + start))}${cell("Episodes", big(N(p.episodes)))}${cell("Hours", big(H(p.hours)))}${cell("You’d finish", done)}</div>` +
      `<p class="why">${esc(why)}</p>${S.rec && f.alt ? `<p class="alt">Other way in: Season ${f.alt.season}. ${esc(f.alt.reason)}</p>` : ""}` +
      `<a class="btn" href="/extras/watch/${f.k}/">${esc(f.a)} guide: every season, eras and trips</a>`;
  }

  /** The itinerary: one fold a franchise, one line a season. A plan of one franchise opens its fold. */
  function itinerary(D, p) {
    const by = index(D), seas = {};
    D.forEach(f => f.s.forEach(s => { seas[f.k + "-" + s[0]] = s; }));
    return p.keys.map(k => {
      const f = by[k], rows = p.rows.filter(r => r.k === k);
      if (!rows.length) return "";
      const lis = rows.map(r => {
        const s = seas[k + "-" + r.season];
        return `<li><b>S${s[0]}</b><span>${s[2].slice(0, 4)} · ${s[1]} eps${s[5] ? " · still airing" : ""}${f.ic.indexOf(s[0]) >= 0 ? " " + STAR : ""}</span>${when(r)}</li>`;
      }).join("");
      const a = rows[0], b = rows[rows.length - 1], eps = rows.reduce((x, r) => x + r.episodes, 0);
      return `<details class="it"${p.keys.length === 1 ? " open" : ""}><summary>${dot(k)}<b>${esc(f.n)}</b><span>${rows.length} season${rows.length !== 1 ? "s" : ""} · ${N(eps)} eps</span>` +
        `${when({ firstNight: a.firstNight, lastNight: b.lastNight, firstDay: a.firstDay, lastDay: b.lastDay })}${CHEV}</summary><ol class="stops">${lis}</ol></details>`;
    }).join("");
  }
  const note = S => `Plan shown: ${S.pace} episode${S.pace > 1 ? "s" : ""} a night, ${S.nights} night${S.nights > 1 ? "s" : ""} a week, starting tonight.`;

  /** The full binge, by city: every season of each franchise, longest first. A city is a button that plans it. */
  const hours = (f, st) => f.s.reduce((a, s) => a + s[1] * (st ? s[4] : s[6]), 0) / 60;
  function bars(D, S) {
    const all = D.map(f => ({ f, h: hours(f, S.st) })).sort((a, b) => b.h - a.h), mx = all[0].h;
    return all.map(x => `<button type="button" class="cb" data-k="${x.f.k}" aria-pressed="${S.f === x.f.k}"><span>${esc(x.f.n)}</span><span class="t"><i style="width:${(x.h / mx * 100).toFixed(1)}%"></i></span><b>${H(x.h)} h</b></button>`).join("");
  }
  const barsSub = S => `Every season, ${S.st ? "streaming time without ads" : "TV time slots with ads"}. Tap a city to plan it.`;

  /** The numbers. every: the plan of every season of every franchise at this pace; rec: the same from each start-here season. */
  function facts(D, S, every, rec) {
    let top = null, seasons = 0;
    D.forEach(f => f.s.forEach(s => { seasons++; if (!top || s[1] > top[1][1]) top = [f, s]; }));
    const live = D.filter(f => f.s.some(s => s[5])).map(f => f.a).join(", ");
    const F = [[N(every.episodes), `episodes across ${seasons} seasons and ${D.length} US franchises`],
      [(every.hours / 24).toFixed(0) + " days", `of nonstop viewing (${N(Math.round(every.hours))} hours) to see every one`],
      [((every.finishDay + 1) / 365.25).toFixed(1) + " years", `to watch it all at ${S.pace} a night, ${S.nights} nights a week`],
      [N(Math.round(rec.hours)) + " hours", "if you take every recommended start point instead"],
      [top[1][1] + " episodes", `in the longest single season: ${top[0].a} Season ${top[1][0]}`]];
    if (live) F.push([live, "are still airing, so those totals will grow"]);
    return F.map(x => `<div class="wf"><strong>${esc(x[0])}</strong><p>${esc(x[1])}</p></div>`).join("");
  }

  return { ticket, itinerary, note, bars, barsSub, facts, hours, esc, N, H, nights, dot, index, STAR, CHEV };
});
