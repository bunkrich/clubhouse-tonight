/* Clubhouse Tonight v2: the schedule render code (PLAN 4.4).
   One plain script with two homes. The build runs it in Node to write the homepage's HTML (src/build/home.js),
   and the browser loads the same file to redraw the week when it has to: the TV day rolled over at 6:00 AM ET,
   the Bravo / Peacock switch, Past 7 days, or something going on the air. No browser is needed at build time.

   Rules it follows:
   - It never reads a clock. Every function takes "now" (milliseconds since 1970), so a build and a test can pick the moment.
   - It never touches the page. It returns HTML as text.
   - The facts and their rules are v1's (template.html on main), line for line. Only the markup is new (DESIGN.md).
   - Each fact carries data-fact="<field>" and each record data-facts="<kind>": the parity script reads those (PLAN 6.3). */
(function (root, make) {
  if (typeof module === "object" && module.exports) module.exports = make();
  else root.CTRender = make();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";
  const DOW = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const DOWL = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  // ---- dates and times (all America/New_York) ----
  const dt = s => new Date(s + "T12:00:00Z");
  const addDays = (s, n) => { const d = dt(s); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const dow = s => DOW[dt(s).getUTCDay()], dowl = s => DOWL[dt(s).getUTCDay()];
  const md = s => MON[dt(s).getUTCMonth()] + " " + dt(s).getUTCDate();           // Dec 9
  const dmd = s => dow(s) + ", " + md(s);                                         // Wed, Dec 9
  const mdy = s => md(s) + ", " + dt(s).getUTCFullYear();                         // Dec 9, 2026
  const diff = (a, b) => Math.round((dt(b) - dt(a)) / 864e5);
  const parts = t => { let [h, m] = t.split(":").map(Number); const p = h >= 12 ? "PM" : "AM"; h = h % 12 || 12; return [h + ":" + String(m).padStart(2, "0"), p]; };
  const t12 = t => t ? parts(t).join(" ") : "time TBA";                           // 9:00 PM
  const NY = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
  /** The New York wall clock at an instant: {d: "2026-12-09", h: 20, m: 15}. */
  const ny = ms => { const f = NY.formatToParts(new Date(ms)), g = t => f.find(x => x.type === t).value; return { d: g("year") + "-" + g("month") + "-" + g("day"), h: +g("hour") % 24, m: +g("minute") }; };
  /** The instant of a New York date and time (handles daylight saving). */
  const etMs = (d, t) => {
    const [y, mo, da] = d.split("-").map(Number), [h, mi] = (t || "00:00").split(":").map(Number), want = Date.UTC(y, mo - 1, da, h, mi);
    let g = want + 5 * 36e5;
    for (let k = 0; k < 2; k++) { const n = ny(g), [a, b, c] = n.d.split("-").map(Number); g += want - Date.UTC(a, b - 1, c, n.h, n.m); }
    return g;
  };
  /** "Today" is a TV day: it rolls over at 6:00 AM ET, so a 3 AM WWHL still sits under last night and the Peacock day starts with the 6 AM drops. */
  const tvDay = n => n.h < 6 ? addDays(n.d, -1) : n.d;
  const today = now => tvDay(ny(now));
  const isLive = (d, now) => now >= etMs(d, "06:00");                             // has that morning's 6:00 AM Peacock drop happened?

  // ---- drawing bits ----
  const CHEV = '<svg class="chev" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const PLAY = '<svg width="10" height="10" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.8v8.4L10 6z" fill="currentColor"/></svg>';
  const ic = d => '<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">' + d + "</svg>";
  const ICO = { play: ic('<path d="M7.5 4.5v15l12-7.5z"/>'), list: ic('<path d="M8.5 6h12M8.5 12h12M8.5 18h12M3.6 6h.01M3.6 12h.01M3.6 18h.01"/>'), clock: ic('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/>') };
  const ST = { ok: "Confirmed", li: "Listing", rep: "Reported", chk: "Unconfirmed" };
  const unsure = k => k === "li" || k === "rep" || k === "chk";
  /** A status pill. Same four words on every page (DESIGN 4.4). */
  const pill = (k, pre) => ST[k] ? `<span class="st${k === "ok" ? " ok" : k === "chk" ? " chk" : ""}" data-fact="status">${k === "ok" ? "✓ " : ""}${pre || ""}${ST[k]}</span>` : "";
  /* The open panel shows the pill only for Confirmed; anything else is named in words on the closed row (tag, below). */
  const okPill = k => unsure(k) ? "" : pill(k);
  /* Afterglow step 7: on a schedule row a source is named in words on the second line, with no badge and no colour.
     A confirmed row carries no tag. The open row says it in full. The words are the same fact as the pill's (parity, page_facts.say). */
  const SAY = { li: "per TV listings", rep: "per press reports", chk: "sources disagree" };
  const tag = (k, pre) => unsure(k) ? `<span class="src" data-fact="status">${!pre ? SAY[k] : k === "chk" ? "Guest sources disagree" : "Guests " + SAY[k]}</span>` : "";
  const WHY = { li: "Bravo's own schedule doesn't list this yet. It comes from TV listings.", rep: "Bravo hasn't confirmed this yet. It comes from a press report.", chk: "Sources disagree on this one, so it may change." };
  const why = k => unsure(k) ? `<p class="why">${WHY[k]} <a href="#s-src">Sources</a></p>` : "";
  /** The countdown tiles for a premiere, as [[number, word], ...]. */
  const count = (date, time, now) => {
    const unit = (v, s, p) => [v, v === 1 ? s : p];
    if (!time) { const dd = Math.max(0, diff(ny(now).d, date)), wk = Math.floor(dd / 7); return (wk ? [unit(wk, "week", "weeks"), unit(dd % 7, "day", "days")] : [unit(dd, "day", "days")]).concat([["TBA", "time"]]); }
    const m = Math.max(0, Math.round((etMs(date, time) - now) / 6e4)), dd = Math.floor(m / 1440), wk = Math.floor(dd / 7), hr = Math.floor(m % 1440 / 60), mi = m % 60;
    return wk ? [unit(wk, "week", "weeks"), unit(dd % 7, "day", "days"), unit(hr, "hr", "hrs")] : dd ? [unit(dd, "day", "days"), unit(hr, "hr", "hrs"), unit(mi, "min", "min")] : [unit(hr, "hr", "hrs"), unit(mi, "min", "min"), ["ET", t12(time)]];
  };
  const countHtml = t => t.map(x => `<div><b>${x[0]}</b><span>${x[1]}</span></div>`).join("");
  /** The words that change with the view: the page heading and the line under it. */
  const words = (view, past) => {
    const pk7 = view === "peacock";
    return {
      h1: (past ? "Two Weeks" : pk7 ? "Next 7 Days" : "Next 7 Nights") + " on " + (pk7 ? "Peacock" : "Bravo"),
      lede: pk7 ? "Every new Bravo episode lands on Peacock the next morning at 6:00 AM ET. Here is what you can watch, and when." : "Every new Bravo episode, WWHL guest and Peacock drop. Updated daily.",
      lineup: pk7 ? "Weekly Peacock Drops" : "Current Weekly Lineup",
      label: pk7 ? "The next 7 days on Peacock" : "The next 7 nights on Bravo",
    };
  };

  /** The schedule for one set of data. D holds data.js's lists by name; pages is the list of show-page slugs the build made. */
  function schedule(D, pages) {
    const P = new Set(pages || []), E = D.EPISODES, W = D.WWHL;
    const sh = n => D.SHOWS[n] || [n.replace(/[^A-Z]/g, "").slice(0, 3) || n.slice(0, 2).toUpperCase(), "#7b6be0", "#3f2f9c", "tv", ""];
    const fn = n => (D.FULL && D.FULL[n]) || n;
    const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
    const hasPage = s => P.has(slug(s));                 // only shows that have their own page get linked
    /* a show's colours for a component: its everyday pair, and its neon colour for dark mode when the build gave it one (the sixth field; src/build/looks.js) */
    const vars = n => { const s = sh(n); return `--c1:${s[1]};--c2:${s[2]}` + (s[5] ? `;--n1:${s[5]}` : ""); };
    const badge = (n, own) => { const c = sh(n)[0]; return `<span class="badge${c.length > 3 ? " b4" : ""}"${own ? ` style="${vars(n)}"` : ""} aria-hidden="true">${esc(c)}</span>`; };
    const full = n => fn(n) !== n ? `<p class="full" data-fact="full">${esc(fn(n))}</p>` : "";
    const showLink = n => hasPage(n) ? `<a class="txt" href="/${slug(n)}" data-fact="page" data-track="show_page">Show page</a>` : "";
    const guestsLink = `<a class="txt" href="/wwhl" data-fact="page" data-track="show_page">Show page</a>`;
    const acts = h => h ? `<div class="acts">${h}</div>` : "";
    const facts = h => h ? `<p class="facts">${h}</p>` : "";
    const gd = h => `<p class="facts gd">${h}</p>`;      // a Peacock row's line, marked with the small gold dot (Afterglow step 5)

    // ---- Peacock (DESIGN 4.2: three states, one look each). Only real links from the data; no link, no button. ----
    const peacockUrl = (show, ep) => ep || sh(show)[4] || "";
    const dropOf = e => e[6] && e[6] !== "streaming" ? e[6] : addDays(e[0], 1);
    const pkLive = (u, name, plain) => u ? `<a class="pk live" href="${esc(u)}" data-fact="pk" data-track="peacock" aria-label="Watch on Peacock: ${esc(name)}">${PLAY}Watch on Peacock</a>` : plain ? `<span class="nolink" data-fact="pk">On Peacock now</span>` : "";
    const pkSoon = (u, when, plain) => u ? `<a class="pk" href="${esc(u)}" data-fact="pk" data-track="peacock">Peacock · ${esc(when)}</a>` : plain ? `<span class="nolink" data-fact="pk">Peacock · ${esc(when)}</span>` : "";
    /* Bravo view: when does this land on Peacock? early is the row's own Peacock field: "", a date, or "streaming". */
    const pk = (d, show, early, ep, name, now) => {
      const u = peacockUrl(show, ep);
      if (early === "streaming") return pkLive(u, name, 1);
      const drop = early || addDays(d, 1);
      return isLive(drop, now) ? pkLive(u, name, 1) : pkSoon(u, (early ? "early · " : "") + dow(drop) + " 6 AM", 1);
    };
    /* Peacock view: watch it now, or the morning it drops. */
    const pkStatus = (live, u, drop, name) => live ? pkLive(u, name) : pkSoon(u, dow(drop) + " 6 AM");

    // ---- one row builder for every kind of row: a real button plus a panel (DESIGN 4.5). Every row starts closed (D-23) ----
    let rid = 0;
    /* Afterglow step 7: while a show is on the air "On now" takes the time's place, and once it has aired tonight "Aired" does.
       The time stays in the page for screen readers and parity (the stylesheet hides it, .row.onair / .row.aired). */
    const tm = (t, small, live, done) => `<span data-fact="time">${t ? parts(t)[0] + `<span class="ap"> ${parts(t)[1]}</span>` : "TBA"}</span>${small ? `<small>${small}</small>` : ""}${live ? '<small class="on" data-fact="onnow">On now</small>' : done ? '<small class="ai">Aired</small>' : ""}`;
    /* The Afterglow row (D-30, step 2): time, a colour bar (drawn by the stylesheet), the name with its season pill, the
       episode title, an arrow. The whole row wears a wash of the show's colour, and the panel opens inside it.
       - The show's icon sits in the time column. The stylesheet shows it on the Tonight card and in an open row.
       - A name over 20 characters is set a size smaller ("ln"), so it fits on two lines.
       - A word in place of a time ("TBA") is centred in the time column ("w"). */
    const icon = n => `<svg class="si" aria-hidden="true"><use href="#i-${esc(sh(n)[3])}"/></svg>`;
    const line = h => `<span class="et">${h}</span>`;
    /* "S11 E10 · Proud Mother" is one fact. It is drawn as a season pill and a title; the dot between them is not shown. */
    const epLine = s => {
      const i = s.indexOf(" · "), a = i < 0 ? s : s.slice(0, i);
      return /^S\d+ /.test(a) ? `<span class="sp">${esc(a)}</span>` + (i < 0 ? "" : `<span class="dot"> · </span>` + line(esc(s.slice(i + 3)))) : line(esc(s));
    };
    const row = o => {
      const id = "p" + (++rid), long = o.title.replace(/&[^;]+;/g, "x").length > 20;
      return `<div class="row${o.state ? " " + o.state : ""}" style="${vars(o.show)}" data-facts="${o.kind}"><button type="button" aria-expanded="false" aria-controls="${id}" data-track="row_open">` +
        (o.tm == null ? icon(o.show) : `<span class="tm${o.word ? " w" : ""}">${icon(o.show)}${o.tm}</span>`) +
        `<span class="what"><b${long ? ' class="ln"' : ""} data-fact="show">${o.title}</b> <span class="s"${o.sub2 ? ` data-fact="${o.sub2}"` : ""}>${o.sub}</span>${o.pill || ""}</span>${CHEV}</button>` +
        `<div class="panel" id="${id}">${o.panel}</div></div>`;
    };

    /* Is it on the air right now? Runtime from the data, else from the note (90 minutes / two hours), else an hour. */
    const runtime = e => +e[8] || (/90 min/i.test(e[3]) ? 90 : /two.hour|2 hours/i.test(e[3]) ? 120 : 60);
    const airing = (d, t, mins, now) => { if (!t) return false; const st = etMs(d, t); return now >= st && now < st + mins * 6e4; };
    const onNow = (e, now) => airing(e[0], e[1], runtime(e), now);
    const aired = (e, now) => !!e[1] && now >= etMs(e[0], e[1]) + runtime(e) * 6e4;
    /* the row's state on the Tonight card: "on" while it airs, "aired" once it has (Afterglow step 7). Other nights have neither. */
    const state = (live, done) => live ? "onair" : done ? "aired" : "";
    const code = e => e[2] + " " + e[3].split(" · ")[0];
    const syn = e => e[5] ? `<p data-fact="syn">${esc(e[5])}</p>` : "";

    // ---- Bravo view rows ----
    const epRow = (e, now, tonight) => { const live = onNow(e, now), done = tonight && aired(e, now); return row({
      kind: "ep", show: e[2], tm: tm(e[1], "", live, done), word: !e[1] || live || done, state: state(live, done), title: esc(e[2]), sub: epLine(e[3]), sub2: "desc", pill: tag(e[4]),
      panel: full(e[2]) + syn(e) + why(e[4]) +
        facts(`<span data-fact="at">${dmd(e[0])} · ${e[1] ? t12(e[1]) + " ET" : "time TBA"}</span>${e[6] === "streaming" ? '<span data-fact="already">Already on Peacock</span>' : ""}${okPill(e[4])}`) +
        acts(pk(e[0], e[2], e[6], e[7], code(e), now) + showLink(e[2])),
    }); };
    /* WWHL: only nights Bravo actually lists (WWHL.airings), at Bravo's real airtime. An after-midnight airing stays under the night before. */
    const wwFor = (d, now) => {
      const a = (W.airings || {})[d], g = (W.guests || {})[d], off = (W.off || []).find(o => d >= o[0] && d <= o[1]);
      if (!a && off) { const wd = dt(d).getUTCDay(); return wd === 5 || wd === 6 ? null : { off: 1, ds: off[2].split(" · ")[0], st: off[3] }; }
      if (!a && !g) return null;
      const at = a ? a[1] : "", ad = at.slice(0, 10), t = at.slice(11), late = !!at && ad > d;
      return {
        nm: g ? g[0] : "", t, late, ad, mins: +(a && a[3]) || 30, live: !!at && airing(ad, t, +(a && a[3]) || 30, now),
        when: late ? `Late ${dow(d)} · airs ${dow(ad)} ${t12(t)} ET` : "",   // a primetime airing already shows its time; only after-midnight nights need the line
        st: g ? g[1] : a ? a[2] : null,
        /* guests and airtime have their own sources: an unconfirmed guest pair reads "Guests: Listing", an unconfirmed time just "Listing" */
        gq: g && unsure(g[1]) ? [g[1], "Guests: "] : a && unsure(a[2]) ? [a[2], ""] : null,
      };
    };
    const wwName = esc(fn("WWHL") !== "WWHL" ? fn("WWHL") : "Watch What Happens Live with Andy Cohen");
    const guests = w => w.nm ? esc(w.nm) : "Guests not announced yet";
    const wwDone = (w, now) => !!w.t && now >= etMs(w.ad, w.t) + w.mins * 6e4;
    /* A show that is off this night: a dimmed row with "Off this week" in the time column and no panel (Afterglow step 7).
       WWHL's break (WWHL.off) keeps its facts; a skipped night from SKIPS is a v2-only line, so it carries no tag. */
    const offRow = (show, what, facts, st) => `<div class="row off" style="${vars(show)}"${facts ? ' data-facts="off"' : ""}><div class="rb"><span class="tm w"><small>Off this week</small></span>` +
      `<span class="what"><b>${esc(show)}</b> <span class="et"${facts ? ' data-fact="text"' : ""}>${esc(what)}</span>${st ? (unsure(st) ? tag(st) : `<span class="sr" data-fact="status">${ST[st]}</span>`) : ""}</span></div></div>`;
    const wwRow = (w, d, now, tonight) => w.off
      ? offRow("WWHL", w.ds, 1, w.st)
      : row({
        kind: "ww", show: "WWHL", tm: w.t ? tm(w.t, w.late ? "late night" : "", w.live, tonight && wwDone(w, now)) : "", word: w.live || (tonight && wwDone(w, now)), state: state(w.live, tonight && wwDone(w, now)), title: "WWHL", sub: line(guests(w)), sub2: "guests", pill: w.gq ? tag(w.gq[0], w.gq[1]) : "",
        panel: `<p class="full">${wwName}</p>` + (w.gq ? why(w.gq[0]) : "") + (w.when ? `<p data-fact="when">${esc(w.when)}</p>` : "") +
          facts((w.when ? "" : `<span data-fact="at">${dmd(d)}${w.t ? " · " + t12(w.t) + " ET" : ""}</span>`) + (w.st && !w.gq ? pill(w.st) : "")) +
          acts(pk(d, "WWHL", "", "", "WWHL, " + dmd(d), now) + guestsLink),
      });
    /* After Show rows: the same night as a new episode of that show */
    const asFor = (d, eps, now) => D.AFTERSHOWS.filter(a => a.on && a.time && eps.some(e => e[2] === a.show)).map(a => ({
      t: a.time, html: row({
        kind: "as", show: a.show, tm: tm(a.time, "online"), title: esc(a.show) + " After Show", sub: line("Online only · BravoTV.com + YouTube"), pill: tag(a.st),
        panel: facts(okPill(a.st)) + acts((a.pk && a.pkurl ? pk(d, a.show, null, a.pkurl, a.show + " After Show", now) : "") + `<a class="txt" href="${esc(a.url)}" data-fact="online">Watch online</a>`),
      }),
    }));

    // ---- Peacock view rows: no time column, because every drop is 6:00 AM ----
    const pkRow = (e, now) => {
      const drop = dropOf(e), live = isLive(drop, now), aired = !e[1] || now >= etMs(e[0], e[1]);
      return row({
        kind: "ep", show: e[2], title: esc(e[2]), sub: epLine(e[3]), sub2: "desc", pill: tag(e[4]),
        panel: full(e[2]) + syn(e) + why(e[4]) +
          gd(`<span data-fact="aired">${e[6] ? "Early drop · airs on Bravo" : aired ? "Aired on Bravo" : "Airs on Bravo"} ${dow(e[0])} ${t12(e[1])}${e[1] ? " ET" : ""}</span>`) +
          acts(pkStatus(live, peacockUrl(e[2], e[7]), drop, code(e)) + showLink(e[2])),
      });
    };
    const wwPkRow = (w, d, now) => {
      const live = isLive(d, now);
      return row({
        kind: "ww", show: "WWHL", title: "WWHL", sub: line(guests(w)), sub2: "guests", pill: w.gq ? tag(w.gq[0], w.gq[1]) : "",
        panel: `<p class="full">${wwName}</p>` + (w.gq ? why(w.gq[0]) : "") + facts(w.st && !w.gq ? pill(w.st) : "") + acts(pkStatus(live, W.peacock, d, "WWHL, " + dmd(addDays(d, -1))) + guestsLink),
      });
    };
    const asPkRows = (d, now) => D.AFTERSHOWS.filter(a => a.on && a.pk && E.some(e => e[2] === a.show && e[0] === addDays(d, -1))).map(a => {
      const live = isLive(d, now);
      return row({
        kind: "as", show: a.show, title: esc(a.show) + " After Show", sub: line("On Peacock the morning after " + esc(a.show)), pill: tag(a.st),
        panel: gd(`<span data-fact="aired">Online ${dow(addDays(d, -1))} ${t12(a.time)}${a.time ? " ET" : ""}</span>${okPill(a.st)}`) +
          acts(a.pkurl ? pkStatus(live, a.pkurl, d, a.show + " After Show") : `<a class="txt" href="${esc(a.url)}" data-fact="online">Where to watch</a>`),
      });
    });

    // ---- the Tonight card (Afterglow step 3, D-31) ----
    const byTime = (a, b) => a[1].localeCompare(b[1]);
    const first = D.FIRST || E.map(e => e[0]).sort()[0];   // the night tracking began: the build sends it, since it trims older nights (step 8)
    /* What a night says when it has nothing: v1's three lines. night is the Bravo night (in the Peacock view, the night before the drop). */
    const none = (night, t0) => night < (first || t0) ? "Not tracked yet" : night <= D.LISTED_THROUGH ? "Nothing new" : "Not listed yet";
    /** The shows on one day's card, in the card's order, each once. No HTML: the day strip and the card's colours read it. */
    const showsOn = (d, pk7, now) => {
      const eps = (pk7 ? E.filter(e => e[6] !== "streaming" && dropOf(e) === d) : E.filter(e => e[0] === d)).sort(byTime), w = wwFor(pk7 ? addDays(d, -1) : d, now);
      const names = eps.map(e => e[2]);
      if (pk7) D.AFTERSHOWS.forEach(a => { if (a.on && a.pk && E.some(e => e[2] === a.show && e[0] === addDays(d, -1))) names.push(a.show); });
      if (w && !w.off) names.push("WWHL");
      return names.filter((n, k) => names.indexOf(n) === k);
    };
    /* The card's colours, as custom properties: the first and the last show's colour for light (--a1, --a2) and for dark
       (--b1, --b2: the neon colour where the show has one), and every show's dark colour for the ring. One show: the ring
       runs from its bright colour to its deep one, so it still turns. No shows: nothing, and the card stays plain. */
    const tone = names => {
      if (!names.length) return "";
      const dk = n => sh(n)[5] || sh(n)[1], a = names[0], b = names[names.length - 1];
      const ring = names.length > 1 ? names.map(dk).concat(dk(a)) : [dk(a), sh(a)[2], dk(a)];
      return `--a1:${sh(a)[1]};--a2:${sh(b)[1]};--b1:${dk(a)};--b2:${dk(b)};--ring:${ring.join(",")}`;
    };
    const mins = t => +t.slice(0, 2) * 60 + +t.slice(3);
    /* The timeline: one bar per show that starts before midnight, as long as its runtime (the "On now" rule), and its start
       time under it. A drawing of facts the rows already state, so it is hidden from screen readers. An after-midnight WWHL stays in its row. */
    const timeline = (d, eps, w, now) => {
      const it = eps.filter(e => e[1]).map(e => ({ n: e[2], t: e[1], a: mins(e[1]), z: mins(e[1]) + runtime(e) }));
      if (w && !w.off && w.t && !w.late) it.push({ n: "WWHL", t: w.t, a: mins(w.t), z: mins(w.t) + w.mins });
      if (!it.length) return "";
      it.sort((x, y) => x.a - y.a);
      it.forEach((x, k) => { if (it[k + 1]) x.z = Math.min(x.z, it[k + 1].a); });
      const a0 = it[0].a, len = Math.max(...it.map(x => x.z)) - a0, pc = v => +((v - a0) / len * 100).toFixed(2);
      /* Afterglow step 7: what has aired dims, and a thin white tick marks the time now. The page's script moves it each minute (data-s, data-z). */
      const s0 = etMs(d, String(Math.floor(a0 / 60)).padStart(2, "0") + ":" + String(a0 % 60).padStart(2, "0")), z0 = s0 + len * 6e4, at = Math.min(100, Math.max(0, +((now - s0) / (z0 - s0) * 100).toFixed(2)));
      let bars = "", lbls = "", last = -99, ap = "";
      it.forEach(x => {
        const l = pc(x.a), p = parts(x.t);
        if (x.z > x.a) bars += `<i style="${vars(x.n)};left:${l}%;width:${+(pc(x.z) - l).toFixed(2)}%"></i>`;
        if (l - last < 14) return;                                   // too close to the label before it: the bar alone
        lbls += `<span style="${l > 82 ? "right:0" : `left:${l}%`}">${p[0].replace(":00", "")}${p[1] === ap ? "" : " " + p[1]}</span>`;
        last = l; ap = p[1];
      });
      return `<div class="tl${at > 0 && at < 100 ? " go" : ""}" aria-hidden="true" data-s="${s0}" data-z="${z0}" style="--now:${at}%"><div class="tb">${bars}</div><div class="tx">${lbls}</div></div>`;
    };
    /* The Peacock line: said only when every row on the card lands on Peacock the next morning at 6:00 AM, which is what each
       row's own Peacock pill says. One early drop, one season already streaming, one row with no Peacock fact, one row with
       no air time, or one a press report or disagreeing sources stand behind, and the line is left out (a blank beats a guess). */
    const lands = (d, eps, w, now) => {
      const as = D.AFTERSHOWS.filter(a => a.on && a.time && eps.some(e => e[2] === a.show));
      const n = eps.length + as.length + (w && !w.off ? 1 : 0);
      if (!n || eps.some(e => e[6] || !e[1] || e[4] === "rep" || e[4] === "chk") || as.some(a => !(a.pk && a.pkurl)) || isLive(addDays(d, 1), now)) return "";
      return `<p class="pkl">${n === 1 ? "Lands" : n === 2 ? "Both land" : `All ${n} land`} on Peacock ${ny(now).d > d ? "this morning" : "tomorrow"} at 6 AM</p>`;
    };
    /** The Tonight card's pill, as words: "Starts in 20 min" before the first show, "On now" while one is on the air,
        "Next in 40 min" between two, nothing once the last one has started and ended. Bravo airings only (no After Shows). */
    const soon = now => {
      const d = today(now), w = wwFor(d, now), it = E.filter(e => e[0] === d && e[1]).map(e => [etMs(d, e[1]), onNow(e, now), etMs(d, e[1]) + runtime(e) * 6e4]);
      if (w && !w.off && w.t) it.push([etMs(w.ad, w.t), w.live, etMs(w.ad, w.t) + w.mins * 6e4]);
      /* "On now · until 9:30 PM": the end of what is on the air now (the latest, if two overlap) */
      const on = it.filter(x => x[1]);
      if (on.length) { const n = ny(Math.max(...on.map(x => x[2]))); return "On now · until " + parts(String(n.h).padStart(2, "0") + ":" + String(n.m).padStart(2, "0")).join(" "); }
      const next = it.map(x => x[0]).filter(t => t > now).sort((x, y) => x - y)[0];
      if (!next) return "";
      const m = Math.ceil((next - now) / 6e4), h = Math.floor(m / 60);
      return (it.some(x => x[0] <= now) ? "Next in " : "Starts in ") + (h ? h + " hr" + (m % 60 ? " " + m % 60 + " min" : "") : m + " min");
    };
    /* The day strip: one small tile per day, 7 back and 6 ahead, the same days the cards cover. A dot per show in its
       colour, a dash for "Nothing new", a dashed tile for a day not listed (or not tracked) yet. Each tile is a link to
       that day's card; the page's script turns on Past 7 days for an earlier day. Today's tile wears the Tonight card's colours. */
    const strip = (t0, pk7, now, look) => {
      let h = "";
      for (let i = -7; i < 7; i++) {
        const d = addDays(t0, i), names = showsOn(d, pk7, now), q = names.length ? "" : none(pk7 ? addDays(d, -1) : d, t0);
        const say = (i ? "" : pk7 ? ", today" : ", tonight") + ", " + (names.length ? names.length + (names.length === 1 ? " show" : " shows") : q.toLowerCase());
        h += `<a class="dt${i < 0 ? " old" : ""}${q && q !== "Nothing new" ? " nl" : ""}" href="#n-${d}"${i ? "" : ` aria-current="date"${look ? ` style="${look.split(";--ring")[0]}"` : ""}`}>` +
          `<span>${dow(d)}</span><b>${dt(d).getUTCDate()}</b><span class="ds" aria-hidden="true">${names.length ? names.slice(0, 5).map(n => `<i style="${vars(n)}"></i>`).join("") : q === "Nothing new" ? '<i class="no"></i>' : ""}</span><span class="sr">${say}</span></a>`;
      }
      return `<nav class="strip" aria-label="${pk7 ? "Jump to a day" : "Jump to a night"}">${h}</nav>`;
    };

    /* Afterglow step 7: the nights a pill beside "Tonight" names (holiday.py's NAMES) */
    const HOL = { "12-24": "Christmas Eve", "12-25": "Christmas Day", "12-31": "New Year's Eve", "01-01": "New Year's Day" };
    /* A quiet Tonight card shows the next new episode as one compact row, then when it lands on Peacock (Afterglow step 7).
       Both are v2-only lines worked out from that episode's own facts, so they carry no tags (the row's own card has them). */
    const next = (d, now) => {
      const e = E.filter(x => x[0] > d).sort((a, b) => (a[0] + a[1]).localeCompare(b[0] + b[1]))[0];
      if (!e) return "";
      const r = row({ kind: "next", show: e[2], tm: tm(e[1], dow(e[0])), word: !e[1], title: esc(e[2]), sub: epLine(e[3]), pill: tag(e[4]),
        panel: full(e[2]) + syn(e) + facts(`<span>${dmd(e[0])} · ${e[1] ? t12(e[1]) + " ET" : "time TBA"}</span>`) + acts(showLink(e[2])) }).replace(/ data-facts?="[^"]*"/g, "");
      const pl = e[6] || !e[1] || e[4] === "rep" || e[4] === "chk" ? "" : `<p class="pkl">Lands on Peacock ${dow(addDays(e[0], 1))} at 6 AM</p>`;
      return `<p class="nx">Next new episode</p>` + r.replace('class="row', 'class="row nxt') + pl;
    };

    /** The day cards: the next 7 nights on Bravo (air dates) or the next 7 days on Peacock (drop dates). past adds the 7 before.
        The Tonight card comes with its ring, glow, pill, timeline and Peacock line, and the day strip sits right under it. */
    const days = (now, view, past) => {
      rid = 0;
      const t0 = today(now), pk7 = view === "peacock";
      let out = "";
      for (let i = past ? -7 : 0; i < 7; i++) {
        const d = addDays(t0, i);
        const lbl = i === 0 ? (pk7 ? "Today" : "Tonight") : i === 1 ? "Tomorrow" : i === -1 ? (pk7 ? "Yesterday" : "Last night") : dowl(d);
        const quiet = night => { const q = none(night, t0); return q === "Nothing new" ? q + (i ? "" : pk7 ? " today" : " tonight") : q; };
        let body, q = "", ltag = "", extra = "", hol = "";
        if (pk7) {
          const eps = E.filter(e => e[6] !== "streaming" && dropOf(e) === d).sort(byTime), w = wwFor(addDays(d, -1), now);
          const rows = eps.map(e => pkRow(e, now)).concat(asPkRows(d, now));
          if (w && !w.off) rows.push(wwPkRow(w, d, now));
          body = rows.join("");
          if (rows.length && isLive(d, now)) ltag = "On Peacock now";
          if (!rows.length) q = quiet(addDays(d, -1));
        } else {
          const eps = E.filter(e => e[0] === d).sort(byTime), w = wwFor(d, now), off = (D.SKIPS || []).filter(k => k[0] === d);
          body = (eps.length ? eps.map(e => ({ t: e[1], html: epRow(e, now, !i) })).concat(asFor(d, eps, now)).sort((x, y) => x.t.localeCompare(y.t)).map(x => x.html).join("") : "") + (w ? wwRow(w, d, now, !i) : "") +
            off.map(k => offRow(k[1], k[2].replace(/^[^:]*: */, ""))).join("");
          if (!eps.length && (!w || w.off)) q = quiet(d);
          if (!i) extra = q === "Nothing new tonight" ? (q = "Nothing new on Bravo tonight", next(d, now)) : timeline(d, eps, w, now) + lands(d, eps, w, now);
          if (!i && HOL[d.slice(5)]) { hol = HOL[d.slice(5)]; extra += `<div class="acts hl"><a class="txt" href="/holiday-schedule">Holiday schedule</a></div>`; }
        }
        const big = !i && body && (body.match(/class="row"/g) || []).length < 4;   // the Tonight card's tall rows; a night with 4 or more shows keeps the short ones
        const look = i ? "" : tone(showsOn(d, pk7, now));
        out += `<article class="day card${i ? "" : " now"}${look ? " glow" : ""}${big ? " big" : ""}${i < 0 ? " past" : ""}${body ? "" : " none"}" data-date="${d}" id="n-${d}"${look ? ` style="${look}"` : ""} data-facts="day"><header><h2><span class="dn" data-fact="label">${lbl}</span>` +
          (q ? `<span class="quiet" data-fact="quiet">${q}</span>` : "") + (ltag ? `<span class="live-tag" data-fact="quiet">${ltag}</span>` : "") +
          `</h2><span class="date" data-fact="date">${i ? md(d) : dmd(d)}${pk7 ? (body ? " · 6:00 AM ET" : "") : i ? "" : " · times ET"}</span>${!i && !pk7 && look ? '<span class="tp" id="tp" hidden></span>' : hol ? `<span class="tp hol">${hol}</span>` : ""}</header>${body}${extra}` +
          (look ? '<span class="tg" aria-hidden="true"></span>' : "") + `</article>` + (i ? "" : strip(t0, pk7, now, look));
      }
      return out;
    };
    /** What is on the air right now, as one short text. When it changes, the Bravo view is redrawn. */
    const sig = now => E.filter(e => onNow(e, now)).map(e => e[0] + e[2]).join() + "|" + Object.keys(W.airings || {}).filter(k => { const w = wwFor(k, now); return w && w.live; }).join() + (ny(now).d > today(now) ? "|am" : "");

    /** The weekly lineup. The Peacock view shifts every slot to the next morning and drops After Shows and seasons already streaming. */
    const lineup = (now, view) => {
      const pk7 = view === "peacock", wd = dt(today(now)).getUTCDay(), G = D.GRID;
      const already = s => { const r = E.filter(e => e[2] === s); return r.length > 0 && r.every(e => e[6] === "streaming"); };
      const rows = pk7 ? G.map((g, i) => [g[0], G[(i + 6) % 7][1].filter(s => !/After Show/.test(s[2]) && !already(s[1])).map(s => ["06:00", s[1], s[2], ""])]) : G;
      const slot = s => {
        const after = /After Show/.test(s[2]), u = sh(s[1])[4], f = esc(fn(s[1])), nm = `${f} <small data-fact="season">${esc(s[2])}</small>`;
        return `<div class="lu-it" data-facts="slot">${pk7 ? "" : `<span class="tm" data-fact="time">${t12(s[0])}</span>`}` +
          (hasPage(s[1]) ? `<a class="nm" href="/${slug(s[1])}" data-fact="name" data-track="show_link">${nm}</a>` : `<span class="nm" data-fact="name">${nm}</span>`) +
          (s[3] ? `<span class="nt" data-fact="note">${esc(s[3])}</span>` : "") +
          (u && !after ? `<a class="pk pko lpk" href="${esc(u)}" data-fact="pk" data-track="peacock" aria-label="Watch ${f} on Peacock">${PLAY}Peacock</a>` : "") + "</div>";
      };
      return `<div class="lu card">${rows.map((g, i) => `<div class="lu-day${i === wd ? " today" : ""}" data-facts="lu" data-key="${g[0]}"><b${i === wd ? ' data-fact="today"' : ""}>${g[0]}</b><div>${g[1].length ? g[1].map(slot).join("") : '<p class="lu-none" data-fact="none">No new originals</p>'}</div></div>`).join("")}</div>` +
        `<p class="note" data-fact="note">${pk7 ? "New episodes hit Peacock at 6:00 AM the morning after they air. WWHL lands the next morning too." : "WWHL airs Sunday to Thursday nights, but Bravo moves its time night to night (some nights after midnight), so check each night above."}</p>`;
    };
    return { days, lineup, sig, soon, wwFor, onNow, sh, fn, slug, hasPage, vars, badge };
  }

  return { schedule, esc, dt, addDays, dow, dowl, md, dmd, mdy, diff, parts, t12, ny, etMs, tvDay, today, isLive, pill, ST, unsure, count, countHtml, words, CHEV, PLAY, ICO, ic };
});
