"use strict";
/* Builds the homepage (PLAN 4.3 step 5): src/pages/home.html filled in with the week, drawn by the same render code
   the browser loads (src/render/schedule.js). No browser is needed, so there is no pre-render step and no saved copy
   of yesterday's page to fall back on: if anything here throws, the build stops and nothing is published.

   From a shell:  node src/build/home.js   with {"root": ..., "build": ..., "pages": [...], "desc": ..., "seo": ...} on stdin
                  prints the page. The moment is the one clock's (src/data/clock.js, which honours CT_NOW).

   What the week shows at any later moment is the browser's job (src/ui/home.js). The sections under it are drawn
   once, here: they change only when the data does. */
const fs = require("fs"), path = require("path");
const R = require("../render/schedule.js"), page = require("./page.js");
const loader = require("../data/loader.js"), clock = require("../data/clock.js"), looks = require("./looks.js");
const { esc, md, dmd, mdy, pill, CHEV, ICO, t12 } = R;

/* what the browser needs to redraw the week: nothing the homepage never reads */
const PAGE_LISTS = ["LISTED_THROUGH", "SHOWS", "FULL", "WWHL", "EPISODES", "AFTERSHOWS", "GRID", "SKIPS"];   // SKIPS: a skipped night's "Off this week" row (Afterglow step 7)

const svg = d => `<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const IC = {
  changed: svg('<path d="M3.2 9a5.8 5.8 0 1 0 1.9-4.3M3 2.6v3.2h3.2"/>'), radar: svg('<circle cx="9" cy="9" r="6.2"/><circle cx="9" cy="9" r="2"/>'),
  after: svg('<path d="M3 4.5h12v7.5H8.5L5 15v-3H3z"/>'), reunion: svg('<circle cx="6.3" cy="6.5" r="2.3"/><circle cx="12.2" cy="7.2" r="1.9"/><path d="M2.2 14.5c.5-2.4 2-3.6 4.1-3.6s3.6 1.2 4.1 3.6M11.6 11c2 0 3.4 1 4 3.2"/>'),
  events: svg('<rect x="2.8" y="3.8" width="12.4" height="11.2" rx="2.2"/><path d="M2.8 7.4h12.4M6.2 2.4v2.6M11.8 2.4v2.6"/>'), history: svg('<path d="M9 2.6l1.9 4 4.3.6-3.1 3 .8 4.3L9 12.4l-3.9 2.1.8-4.3-3.1-3 4.3-.6z"/>'),
  sources: svg('<path d="M7.6 10.4a3 3 0 0 0 4.2 0l2.4-2.4a3 3 0 0 0-4.2-4.2l-.9.9M10.4 7.6a3 3 0 0 0-4.2 0L3.8 10a3 3 0 0 0 4.2 4.2l.9-.9"/>'),
  covered: svg('<rect x="2.8" y="2.8" width="5" height="5" rx="1.2"/><rect x="10.2" y="2.8" width="5" height="5" rx="1.2"/><rect x="2.8" y="10.2" width="5" height="5" rx="1.2"/><rect x="10.2" y="10.2" width="5" height="5" rx="1.2"/>'),
  extras: svg('<path d="M9 2.4l1.5 4.6L15 8.6l-4.5 1.6L9 14.8l-1.5-4.6L3 8.6l4.5-1.6z"/>'),
};
const EXTRAS = [   // v1's "Clubhouse Extras" drawer, link for link
  ["/extras/watch/christmas/", "Christmas episodes: the 8 to watch"], ["/extras/watch/", "Where to start watching"], ["/extras/trips/", "Housewives trip map"],
  ["/extras/episodes/rhobh/season-1/", "RHOBH Season 1 episode guide"], ["/extras/", "All Extras"],
];
/* The Bravo / Peacock switch. It sits in the bar (Afterglow step 4); src/ui/home.js finds it by its class. */
const SWITCH = '<div class="seg" role="group" aria-label="Where you watch"><button type="button" data-v="bravo" aria-pressed="true" data-track="view_switch">Bravo</button>' +
  '<button type="button" class="pkopt" data-v="peacock" aria-pressed="false" data-track="view_switch">Peacock</button></div>';
const LEGEND = { ok: "confirmed by Bravo or Peacock", li: "TV listing", rep: "press or fan report", chk: "sources disagree" };
const strip = s => s.replace(/<\/?b>/g, "");
/* Extras' colours for a Real Housewives show the schedule does not carry (a Coming up card about it) */
const XSHOWS = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "pages", "extras", "shows.json"), "utf8"));
/* The show page's date tile (src/build/shows.js, Afterglow step 6) on a premiere card: its words are in attributes the
   stylesheet draws, so the date is said once, in the card's own line. */
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const tile = iso => `<i class="pt" aria-hidden="true" data-w="${R.dow(iso)}" data-m="${MON[+iso.slice(5, 7) - 1]}"><b data-d="${+iso.slice(8, 10)}"></b></i>`;
/* the shows that have a Watch guide in Extras (the pages src/build/extras.js draws, one per line of this file) */
const GUIDES = new Set(JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "data", "extras", "franchises.json"), "utf8")).franchises.map(f => f.key));
const HOLIDAY = "--c1:#e8263f;--c2:#1c9a52";   // the holiday page's own pair (src/pages/holiday.html)
const safeB = s => esc(s).replace(/&lt;(\/?)b&gt;/g, "<$1b>");   // the changes log may bold a show's name, and nothing else

/** The whole homepage as text. o: {root, build, pages, desc (the social line), seo (the search line), now (ms; optional, for tests)} */
function render(o) {
  if (!o.desc || !o.seo) throw new Error("the homepage needs both descriptions: desc (the social line) and seo (the search line)");
  const now = o.now == null ? clock.now().getTime() : o.now;
  /* every show in its Afterglow colours (D-30): data.js is not touched, the rows are dressed on their way to the page */
  const raw = loader.data(o.root), all = Object.assign({}, raw, { SHOWS: looks.shows(raw.SHOWS) });
  const D = {};
  for (const k of PAGE_LISTS) D[k] = all[k];
  /* The browser gets no nights it can never draw again: the page reaches 7 nights back (Past 7 days, and Peacock's drops a day after
     air), and its window only moves forward, so anything older than 9 days is left out (Afterglow step 8: a trim for
     the homepage budget, N01). data.js keeps them. */
  const from = R.addDays(R.today(now), -9), recent = o => Object.fromEntries(Object.entries(o || {}).filter(([k]) => k >= from));
  D.FIRST = all.EPISODES.map(e => e[0]).sort()[0];   // the night tracking began, so an earlier night still reads "Not tracked yet"
  D.EPISODES = all.EPISODES.filter(e => e[0] >= from);
  if (all.WWHL) D.WWHL = Object.assign({}, all.WWHL, { airings: recent(all.WWHL.airings), guests: recent(all.WWHL.guests),
    off: (all.WWHL.off || []).filter(o => o[1] >= from) });   // a break that ended before the window can never be drawn either
  /* the browser gets only the shows the week can draw, not every show the site has ever listed, and only
     the After Shows that are running */
  const used = new Set(["WWHL", ...D.EPISODES.map(e => e[2]), ...all.GRID.flatMap(g => g[1].map(s => s[1])), ...all.AFTERSHOWS.map(a => a.show)]);
  const only = src => Object.fromEntries(Object.entries(src || {}).filter(([k]) => used.has(k)));
  D.SHOWS = only(all.SHOWS);
  D.FULL = Object.fromEntries(Object.entries(only(all.FULL)).filter(([k, v]) => k !== v));   // a show with no longer name is drawn by its own (fn in schedule.js)
  D.SKIPS = (all.SKIPS || []).filter(k => k[0] >= from);
  D.AFTERSHOWS = all.AFTERSHOWS.filter(a => a.on).map(a => ({ show: a.show, on: a.on, time: a.time, pk: a.pk, url: a.url, pkurl: a.pkurl, st: a.st }));

  const S = R.schedule(all, o.pages), day = R.today(now), w = R.words("bravo", false);
  const srcA = page.sourceLink(all.SOURCES);   // names whose page it is (D-23)
  const src = u => u ? `<div class="acts">${srcA(u, "txt")}</div>` : "";
  const fold = (id, icon, title, sub, inner) => `<details class="fold card" id="${id}" data-track="section_open"><summary><span class="fi">${IC[icon]}</span><span><b>${title}</b><span>${esc(sub)}</span></span>${CHEV}</summary><div class="in">${inner}</div></details>`;
  /* A card about a show on Coming up wears its colours and its icon (Afterglow, Brent, Dec 11): the show by its
     data.js name, or a radar line's name before its season ("RHOBH S16"), dressed as everywhere else (looks.js), with
     Extras' colours for a show the schedule does not carry. "Holiday weeks" wears the holiday page's red and its tree (D-42).
     to: the page the whole card opens, and only one the site has: the show's own page, else its Watch guide in Extras,
     else nothing, and the card stays a card. There is no page for a single season of a show that is off the air, so none is made up. */
  const icons2 = new Set();
  const who = t => {
    const n = String(t).replace(/ S\d+$/, "");
    if (n === "Holiday weeks") { icons2.add("tree"); return { style: HOLIDAY, icon: "tree", to: "/holiday-schedule" }; }
    const to = S.hasPage(n) ? "/" + S.slug(n) : GUIDES.has(S.slug(n)) ? `/extras/watch/${S.slug(n)}/` : "", r = all.SHOWS[n], x = XSHOWS[n.toLowerCase().replace(/[^a-z0-9]/g, "")], k = looks.look(n);
    const c = r ? [r[1], r[2], r[5]] : x ? looks.colours(n, x[1], x[2]) : k.light ? looks.colours(n) : null, ic = k.icon || (r && r[3]);
    if (!c || !ic) return null;
    icons2.add(ic);
    return { style: looks.style(c), icon: ic, to };
  };
  const use = n => `<svg class="si" aria-hidden="true"><use href="#i-${n}"/></svg>`;
  const item = (kind, title, st, body, links, attrs, w) => `<div class="ep${w ? " sc" + (w.cls || "") : ""}" data-facts="${kind}"${w ? ` style="${w.style}"` : ""}${attrs || ""}>` +
    `${w ? use(w.icon) : ""}<h3>${w && w.to ? `<a class="go" href="${w.to}" data-fact="title" data-track="show_link">${esc(title)}</a>` : `<span data-fact="title">${esc(title)}</span>`} ${pill(st)}</h3>${body}${links || ""}</div>`;
  const name = (s, label) => S.hasPage(s) ? `<a class="shl" href="/${S.slug(s)}" data-fact="name" data-track="show_link">${esc(label)}</a>` : `<span data-fact="name">${esc(label)}</span>`;

  // ---- Coming Up: premiere cards with a countdown ----
  const prem = all.PREMIERES.filter(p => p.date >= day);
  const premieres = prem.map(p => {
    const t = R.count(p.date, p.time, now), trailer = all.TRAILERS[p.show];
    return `<article class="prem card" style="${S.vars(p.show)}" data-facts="prem" data-until="${p.date}"><header>${tile(p.date)}<div><h3 data-fact="title">${S.hasPage(p.show) ? `<a class="shl" href="/${S.slug(p.show)}" data-track="show_link">${esc(p.title)}</a>` : esc(p.title)}</h3>` +
      `<p class="when"><span data-fact="when">${dmd(p.date)} · ${esc(p.time ? p.when.replace(/^(\d+:\d\d [AP]M)(?! ET)/, "$1 ET") : p.when)}</span> ${pill(p.st)}</p></div></header>` +
      `<div class="count${t.length === 2 ? " c2" : ""}" role="timer" aria-label="Countdown to ${esc(p.title)}" data-date="${p.date}" data-time="${p.time || ""}" data-fact="count">${R.countHtml(t)}</div>` +
      `<ul class="kv">${p.eps.map(x => `<li data-facts="item"><b data-fact="k">${esc(x[0])}</b><span data-fact="v">${esc(x[1])}</span></li>`).join("")}</ul>` +
      (p.early || trailer ? `<div class="acts">${p.early ? `<span class="nolink" data-fact="early">Early on Peacock ${md(p.early)}</span>` : ""}${trailer ? page.trailer(trailer) : ""}</div>` : "") + "</article>";
  }).join("") + `<p class="sub" id="noprem" data-fact="none"${prem.length ? " hidden" : ""}>No dated premieres right now.</p>`;

  // ---- the folds: every section v1's "More" drawers had ----
  const radar = fold("s-radar", "radar", "On the radar", `${all.RADAR.length} shows and events waiting on dates`,
    all.RADAR.map(c => item("radar", c[0], c[2], `<p data-fact="text">${esc(c[1])}</p>`, src(c[3]), "", who(c[0]))).join(""));
  const reunion = fold("s-reunion", "reunion", "Reunions", all.REUNIONS.map(r => r[1]).join(" · ") || "None announced",
    all.REUNIONS.map(r => item("reunion", r[1], r[3], `<p data-fact="text">${esc(r[2])}</p>`, src(r[4]), "", who(r[0]))).join(""));
  const evs = all.EVENTS.filter(e => e[0] >= day || !/^\d/.test(e[0]));
  const events = evs.length ? fold("s-events", "events", "Events", evs.map(e => e[1]).join(" · "),
    evs.map(e => { const dated = /^\d/.test(e[0]); return item("event", e[1], e[3], `<p>${dated ? `<b data-fact="date">${dmd(e[0])}</b> · ` : ""}<span data-fact="text">${esc(e[2])}</span></p>`, src(e[4]), dated ? ` data-until="${e[0]}"` : ""); }).join("")) : "";
  const C = all.CHANGES;
  const changed = fold("s-changes", "changed", "What changed", C[0] ? C[0][0] + " · " + strip(C[0][1]) : "No recent changes",
    `<ul class="log">${C.map(c => `<li data-facts="change"><b data-fact="when">${esc(c[0])}</b><span><span data-fact="text">${safeB(c[1])}</span> ${pill(c[2])}${c[3] ? " " + srcA(c[3]) : ""}</span></li>`).join("")}</ul>`);
  /* An After Show's "next" that starts with a date already gone ("Dec 15, after RHONY E14" on Dec 23) is not drawn at all:
     the morning routine has not moved it on yet, and a past date beside a Confirmed pill reads as wrong (audit DATA-09).
     The year is the one that puts the date nearest the build's day, so "Jan 5" read on Dec 30 is next week. */
  const gone = t => {
    const m = /^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (\d{1,2})\b/.exec(t || ""), y = +day.slice(0, 4);
    if (!m) return false;
    const mmdd = "-" + String("JanFebMarAprMayJunJulAugSepOctNovDec".indexOf(m[1]) / 3 + 1).padStart(2, "0") + "-" + m[2].padStart(2, "0");
    const away = v => Math.abs(Date.parse(v) - Date.parse(day));
    return [y - 1, y, y + 1].map(v => v + mmdd).sort((a, b) => away(a) - away(b))[0] < day;
  };
  const on = all.AFTERSHOWS.filter(a => a.on);
  const after = fold("s-after", "after", "After shows", on.length ? on.map(a => `${a.title.replace(" After Show", "")} · ${a.when}`).join(" · ") : "None running right now",
    /* one card per After Show: whose it is and whether it is running, then when, where and what is next, then the note.
       One that is not running steps back (.idle); a "next" with nothing in it ("—") is kept for readers and not drawn,
       and one whose date has passed is left out (gone, above). */
    all.AFTERSHOWS.map(a => [a, who(a.show)]).map(([a, w]) => item("aftershow", a.title, a.st,
      `<p class="meta${a.on ? " run" : ""}" data-fact="state">${a.on ? "Running now" : "Not running"}</p><ul class="kv"><li><b>When</b><span data-fact="when">${esc(a.when)}</span></li><li><b>Where</b><span data-fact="where">${esc(a.where)}</span></li>${gone(a.next) ? "" : `<li${a.next === "—" ? ' class="sr"' : ""}><b>Next</b><span data-fact="next">${esc(a.next)}</span></li>`}</ul><p data-fact="note">${esc(a.note)}</p>`,
      "", "", w && Object.assign(w, { cls: a.on ? "" : " idle" }))).join(""));
  const history = fold("s-history", "history", "Recent premieres", `${all.HISTORY.length} premieres, newest first`,
    /* a show with a look of its own wears its icon; any other gets the plain TV, so every name starts in one line */
    `<ul class="pl">${all.HISTORY.map(x => { const w = who(x[1]); return `<li data-facts="hist"${w ? ` style="${w.style}"` : ""}>${use(w ? w.icon : "tv")}<span>${name(x[1], S.fn(x[1]))}<small data-fact="what">${esc(x[2])} · ${esc(x[3])}</small></span><b data-fact="date">${mdy(x[0])}</b></li>`; }).join("")}</ul>`);
  const coveredShows = [...new Set([...all.EPISODES.map(e => e[2]), ...all.GRID.flatMap(g => g[1].map(s => s[1])), ...all.PREMIERES.map(p => p.show).filter(Boolean), "WWHL"])]
    .sort((a, b) => S.fn(a).localeCompare(S.fn(b))).filter(S.hasPage);
  const covered = fold("s-covered", "covered", "What's covered", `${coveredShows.length} show schedules`,
    `<div class="chips" id="covered">${coveredShows.map(s => `<a class="chip" href="/${S.slug(s)}" data-fact="show@" data-track="show_link" style="${S.vars(s)}"><svg aria-hidden="true"><use href="#i-${(icons2.add(S.sh(s)[3]), S.sh(s)[3])}"/></svg>${esc(s)}</a>`).join("")}</div>` +
    `<p class="note" data-fact="rule">Only new episodes that premiere on Bravo are listed. Shows that stream on Peacock first and get a later Bravo run (like Married at First Sight), reruns and NBC News specials aren't included.</p>`);
  const sources = fold("s-src", "sources", "Sources", "Where every date comes from",
    `<ul class="legend">${Object.keys(LEGEND).map(k => `<li data-facts="legend">${pill(k)} <span data-fact="means">${LEGEND[k]}</span></li>`).join("")}</ul>` +
    `<ul class="links" id="src">${all.SOURCES.map(s => `<li data-facts="source"><a href="${esc(s[1])}" data-fact="src" data-track="source">${esc(s[0])}</a></li>`).join("")}</ul>`);
  const extras = fold("s-extras", "extras", "Clubhouse Extras", "Christmas episodes, watch guide, trip map",
    `<ul class="links">${EXTRAS.map(x => `<li><a href="${x[0]}">${x[1]}</a></li>`).join("")}</ul>`);

  /* The page writes this right after the day cards, not after the footer: the rows' Peacock links, names and summaries
     are then within gzip's 32 KB reach of their second copy here, which saves about 450 bytes on the wire (audit P2-02).
     The script reads it after the whole page is parsed, so where it sits changes nothing else. */
  const data = JSON.stringify({ day, sig: S.sig(now), pages: o.pages, D }).replace(/</g, "\\u003c");
  /* The show icons, once a page: a row draws its icon with <use href="#i-name">, so a redraw in the browser needs no
     drawing of its own. Only the icons this page's shows use, plus "tv" for a show the data does not list. */
  const names = [...new Set(Object.values(D.SHOWS).map(r => r[3]).concat("tv", ...icons2))].sort();
  const icons = `<svg class="spr" aria-hidden="true">${names.map(n => `<symbol id="i-${n}" viewBox="0 0 24 24"><path d="${looks.icon(n)}"/></symbol>`).join("")}</svg>`;
  return page.fill(fs.readFileSync(path.join(__dirname, "..", "pages", "home.html"), "utf8"), {
    build: o.build, desc: o.desc, seo: o.seo, updated: all.UPDATED, updatedShort: md(all.UPDATED), today: dmd(day),
    header: page.header({ area: "tonight", wide: true, home: true, end: SWITCH }),
    h1: w.h1, lede: w.lede, weekLabel: w.label, clock: ICO.clock, days: S.days(now, "bravo", false),
    premieres, comingFolds: radar + reunion + events, noteFolds: changed + after + history,
    lineupTitle: w.lineup, lineup: S.lineup(now, "bravo"), aboutFolds: covered + sources + extras,
    footer: page.footer({ wide: true, home: true }), data, icons,
  });
}

if (require.main === module) {
  let input = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", d => { input += d; });
  process.stdin.on("end", () => { process.stdout.write(render(JSON.parse(input))); });
}

module.exports = { render, PAGE_LISTS };
