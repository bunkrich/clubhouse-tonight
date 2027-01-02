"use strict";
/* Draws every Extras page (PLAN 8, Phases 4A and 4B): the hub, the Iconic page, the Christmas guide, the RHOBH
   Season 1 episode guide, Trip Atlas, the Watch guide and one guide per franchise. Each is a template in
   src/pages/extras/ filled in here, on the shared bar, footer and stylesheet (src/build/page.js), plus
   /assets/extras.css. src/build/extras.py works out what each page says, from data/extras/ through
   scripts/extras/bundle.py (main's rules, unchanged), and hands it over as JSON.
   No browser is needed and no clock is read here. If anything throws, the build stops and nothing is published.

   From a shell:  node src/build/extras.js   with {"build": ..., "hub": {...}, "iconic": {...}, "christmas": {...},
                  "episodes": {...}, "trips": {...}, "watch": {...}, "franchises": [{...}, ...]} on stdin;
                  prints {"<file>": "<html>", ...}.

   Every page carries the share tags and the site's script, which loads the analytics on the live hostname (checks
   N06, N07). A Peacock link reports the event "peacock" and a source link "source", two of the site's 19 (N08). */
const fs = require("fs"), path = require("path");
const page = require("./page.js"), assets = require("./assets.js"), pages = require("./pages.js"), looks = require("./looks.js"), shows = require("./shows.js");
const W = require("../render/watch.js");   // the planner's words: the same code the Watch guide's script runs

const DIR = path.join(__dirname, "..", "pages", "extras");
const read = n => fs.readFileSync(path.join(DIR, n), "utf8");
const tpl = n => read(n).replace(/<!--[\s\S]*?-->\n?/g, "");
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const script = f => assets.js(read(f)).trim();
const SHOWS = JSON.parse(read("shows.json"));
const CHEV = '<svg class="chev" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const PLUS = '<svg class="plus" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 3v12M3 9h12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
const PLAY = '<svg width="10" height="10" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.8v8.4L10 6z" fill="currentColor"/></svg>';

/** A show's two colours as the custom properties every component reads. A show with no colours stops the build. */
function cv(key) {
  const s = SHOWS[key];
  if (!Array.isArray(s)) throw new Error(`src/pages/extras/shows.json has no colours for the show "${key}"`);
  return looks.vars(key, s[1], s[2]);
}
/** The same show's [bright, deep, neon or ""] (Afterglow, D-30: looks.json may give a neon colour, or another everyday pair). */
const col = key => { cv(key); return looks.colours(key, SHOWS[key][1], SHOWS[key][2]); };
/* the Watch guide names each franchise's colours once, in a class: the neon ones go in the same place, for dark mode */
const neonRules = keys => { const n = keys.filter(k => col(k)[2]).map(k => `.k-${k}{--c1:${col(k)[2]}}`).join(""); return n ? `@media (prefers-color-scheme:dark){${n}}` : ""; };
const dot = key => `<i class="dot" style="${cv(key)}" aria-hidden="true"></i>`;
const badge = key => { const c = SHOWS[key] && SHOWS[key][0]; cv(key); return `<span class="badge${c.length > 3 ? " b4" : ""}" style="${cv(key)}" aria-hidden="true">${esc(c)}</span>`; };

/* The Extras pages: their place in the site's menu (src/build/page.js), which marks the page you are on. */
const NAV = { hub: "/extras/", watch: "/extras/watch/", christmas: "/extras/watch/holidays/", holidays: "/extras/watch/holidays/",   /* the Christmas guide and the holiday guides: the menu's entry is Holiday episodes (Brent, Dec 26, 2026) */ trips: "/extras/trips/", spots: "/extras/spots/", confessional: "/extras/confessional/", wwhl: "/extras/wwhl-guests/",   /* no menu line of its own: /wwhl and the hub lead there */ dictionary: "/extras/dictionary/",   /* nor has this: the hub leads there */ rewatch: "/extras/rewatch/", iconic: "/extras/iconic/" };
const header = cur => page.header({ area: "extras", at: NAV[cur] });

/** The <head>: the shared one every public v2 page has (src/build/pages.js), then what an Extras page adds. */
function head(build, p) {
  const more = `<link rel="stylesheet" href="/assets/extras.css?v=${build}">\n${p.more || ""}`;
  return pages.head({ build, slug: p.slug, title: p.title, og: p.title, desc: p.desc, ogdesc: p.desc, topl: p.topl, topd: p.topd }).replace("</head>", more + "</head>");
}
const shell = (build, cur, p) => ({ head: head(build, p), header: header(cur), footer: page.footer({ at: `/${p.slug}` }) });

/* ------------------------------------------------------------------------------------------------- the hub */
function hub(o) {
  const h = o.hub;
  const tile = (k, v, s) => `<div class="tile card"><div class="k">${k}</div><div class="v">${v}</div><div class="s">${s}</div></div>`;
  const tool = (href, em, k, name, words, go) => `<a class="tool card" href="${href}"><span class="em" aria-hidden="true">${em}</span><span class="k">${esc(k)}</span><h3>${name}</h3><p>${words}</p><span class="go">${go}</span></a>`;
  const checked = h.checked
    ? `<p class="checked" data-checked="${esc(h.checked)}" data-stale="${h.stale_after}">Data checked ${esc(h.checked_long)}</p>`
    : '<p class="checked old">Weekly data check: not run yet</p>';
  const out = page.fill(tpl("hub.html"), Object.assign(shell(o.build, "hub", {
    slug: "extras/", title: "Clubhouse Extras: Real Housewives Watch Guide, Trip Map & More",
    desc: "Everything between episodes: where to start each Real Housewives franchise, every cast trip on a map, the Christmas episodes ranked, and episode-by-episode fun facts.",
  }), {
    tiles: tile("Episodes counted", h.episodes_fmt, `${h.franchises} US franchises`) + tile("Hours of Housewives", h.hours_fmt, "streaming, no ads") +
      tile("Cast trips mapped", h.trips_fmt, `${h.trips_confirmed} confirmed`) + tile("Holiday episodes", h.holiday, `${h.holiday_franchises} franchises`),
    checked, picks: h.picks,
    tools: tool("/extras/watch/", '<i class="ic" style="--i:8"></i>', `${h.franchises} franchises · ${h.episodes_fmt} episodes`, "Watch guide", "Where to start each city, how long it all takes, and the night you'd finish at your pace.", "Plan a binge →") +
      tool("/extras/watch/christmas/", '<i class="ic" style="--i:9"></i>', `${h.holiday} episodes · ${h.picks} to start with`, "Christmas episodes", `The ${h.picks_word} best holiday episodes, each with a Peacock link, plus all ${h.holiday} ranked.`, "See the picks →") +
      tool("/extras/trips/", '<i class="ic" style="--i:10"></i>', `${h.trips_fmt} trips · ${h.countries} countries`, "Trip Atlas", "Every cast trip on one map, from Scary Island to Santorini, each with its source.", "Open the map →") +
      tool("/extras/spots/", '<i class="ic" style="--i:11"></i>', `${h.spots} spots · ${h.spots_places} places`, "Bravo Spots", "The bars, restaurants and shops the cast own, and where the big scenes were filmed, on one map.", "Find a spot →") +
      tool("/extras/confessional/", '<i class="ic" style="--i:7"></i>', "A webcam booth · 20 seconds", "Confessional", "Rant to your camera and get a reality-show confessional back, with your name, a slow zoom and a producer's question.", "Step into the booth →") +
      tool("/extras/rewatch/", '<i class="ic" style="--i:13"></i>', `${o.rewatch.length} ${o.rewatch.length === 1 ? "show" : "shows"} · ${o.rewatch.reduce((a, R) => a + R.episodes.length, 0).toLocaleString("en-US")} episodes`, "Rewatch guides", "Tick off every episode with spoilers hidden, answer the trivia, earn season badges, then play bingo and take the quiz.", "Start a rewatch →") +
      tool("/extras/wwhl-guests/", '<i class="ic" style="--i:4"></i>', `${o.wwhl.guests} guests · since 2009`, "WWHL guests", "Look up anyone who has sat in the Clubhouse: each night they were on, and who was next to them.", "Find a guest →") +
      tool("/extras/dictionary/", '<i class="ic" style="--i:12"></i>', `${o.dictionary.n} words · ${o.dictionary.shows} shows`, "Housewives Dictionary", "The words they looked up, said wrong, made up or went to war over, with who said it and when.", "Look one up →"),
    rail: h.iconic.map(i => `<a class="mini card" href="${esc(i.href)}"><span class="k">${dot(i.key)}${esc(i.short)} · S${i.season} E${i.number} · ${i.year}</span><h3>${esc(i.title)}</h3><p>${esc(i.why)}</p><span class="star">Iconic</span></a>`).join(""),
    script: script("hub.js"),
  }));
  /* the words the banner changes to after Christmas Day ride along on the section, so the script holds no numbers */
  return out.replace('<section class="band" id="season">', `<section class="band" id="season" data-after="${h.holiday} holiday episodes, ranked, for the week between Christmas and New Year’s.">`);
}

/* ---------------------------------------------------------------------------------------------- Iconic episodes */
/** One iconic episode's card: the same on the Iconic page and on its franchise's guide. */
const icItem = i => `<li class="mini card"><p class="k">${esc(i.code)} · ${i.year} <span class="star">Iconic</span></p><h3>${esc(i.title)}</h3><p>${esc(i.why)}</p><p class="go">${i.links.map(l => `<a href="${esc(l[0])}">${esc(l[1])}</a>`).join(" · ")}</p></li>`;
function iconic(o) {
  const x = o.iconic, item = icItem;
  return page.fill(tpl("iconic.html"), Object.assign(shell(o.build, "iconic", {
    slug: "extras/iconic/", title: "Iconic Real Housewives Episodes, Every Franchise",
    desc: "The Real Housewives episodes fans still quote, grouped by franchise: what happens, why it matters, and where each one sits in the watch guide.",
  }), {
    count: x.count, franchises: x.franchises,
    groups: x.groups.map(g => `<section class="band" aria-labelledby="ic-${g.key}"><div class="wrap"><h2 class="sec" id="ic-${g.key}">${dot(g.key)}<a class="shl" href="/extras/watch/${g.key}/">${esc(g.short)}</a> <span class="cnt">${g.items.length}</span></h2><ul class="icgrid">${g.items.map(item).join("")}</ul></div></section>`).join("\n"),
  }));
}

/* -------------------------------------------------------------------------------------------- the Christmas guide */
function christmas(o) {
  const x = o.christmas;
  /* Brent, Dec 15 (D-46): every scored episode says its two scores, out of 10. A screen reader hears "out of 10"; the eye sees "/10".
     The New Year's Eve and Lunar New Year episodes have none. */
  const out10 = v => `<b>${v}</b><span class="sr"> out of 10</span><span aria-hidden="true">/10</span>`;
  const score = r => r.xs == null ? "" : `<p class="sc"><span>Christmas ${out10(r.xs)}</span> · <span>Drama ${out10(r.ds)}</span></p>`;
  const pick = r => {
    const act = r.watch ? `<div class="acts"><a class="pk pko" href="${esc(r.watch)}" aria-label="${esc(r.label)}" data-track="peacock">${PLAY}Watch on Peacock</a></div>` : "";
    /* data-facts and data-fact="show", as the homepage's rows: the site's script names the episode in a Peacock tap's
       event ("New Jersey · Season 3, Episode 11"), not the button's own words (AN-06) */
    return `<article class="pick card" id="pick-${r.rank}" data-facts="pick" style="${cv(r.key)}"><span class="no" aria-hidden="true">${String(r.rank).padStart(2, "0")}</span><div class="ph">${badge(r.key)}<p class="k"><span data-fact="show">${esc(r.short)} · Season ${r.season}, Episode ${r.number}</span><span>First aired ${esc(r.aired_long)}</span></p></div>` +
      `<h3>${esc(r.title)}</h3>${score(r)}<p class="blurb">${esc(r.blurb)}</p>${act}<p class="srcs">Sources: ${r.sources.map(s => `<a href="${esc(s[0])}" data-track="source">${esc(s[1])}</a>`).join(" · ")}</p></article>`;
  };
  const row = r => `<li data-r="${r.rank}" data-x="${r.xs == null ? "" : r.xs}" data-d="${r.ds == null ? "" : r.ds}"><b>${r.rank}</b><div><h3>${esc(r.title)}</h3><p class="k">${dot(r.key)}${esc(r.short)} · S${r.season} E${r.number} · ${esc(r.holiday)} · ${r.year}</p><p>${esc(r.hook)}</p>${score(r)}</div></li>`;
  const ld = { "@context": "https://schema.org", "@type": "FAQPage", mainEntity: x.faq.map(q => ({ "@type": "Question", name: q.q, acceptedAnswer: { "@type": "Answer", text: q.a } })) };
  return page.fill(tpl("christmas.html"), Object.assign(shell(o.build, "christmas", {
    slug: "extras/watch/christmas/", title: `Real Housewives Christmas Episodes: ${x.picks.length} to Watch, Plus All ${x.count}`,
    desc: `The eight best Real Housewives Christmas episodes, each with what happens and a link to watch it on Peacock, plus every holiday episode across ${x.franchises} franchises.`,
    more: `<style>${assets.css(read("christmas.css")).trim()}</style><script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>\n`,
  }), {
    picks: x.picks.map(pick).join("\n"), count: x.count, chev: CHEV, rows: x.rows.map(row).join(""), script: script("christmas.js"),
    faq: x.faq.map(q => `<details class="qa"><summary>${esc(q.q)}${PLUS}</summary><p>${esc(q.a)}</p></details>`).join(""),
  }));
}

/* ------------------------------------------------------------------------------- the other holidays (Dec 26, 2026) */
/* The index (/extras/watch/holidays/) and one page per holiday with a page key, from data/extras/editorial/holidays.json.
   A row is the Christmas list's (.rank) plus the season's place in the watch guide and the row's sources. */
const HOLS = "/extras/watch/holidays/";
const holRow = (r, i) => `<li><b>${i + 1}</b><div><h3>${esc(r.title)}</h3><p class="k">${dot(r.key)}${esc(r.short)} · S${r.season} E${r.number} · ${esc(r.aired_long)}</p><p>${esc(r.hook)}</p>` +
  `<p class="go"><a href="${esc(r.guide)}">Season ${r.season} in the watch guide</a><span aria-hidden="true">·</span>${r.sources.map(s => `<a href="${esc(s[0])}" data-track="source">${esc(s[1])}</a>`).join('<span aria-hidden="true">·</span>')}</p></div></li>`;
const holCred = "Episode titles, air dates and what happens come from each episode’s summary on <a href=\"https://www.tvmaze.com/\">TVmaze</a> (<a href=\"https://creativecommons.org/licenses/by-sa/4.0/\">CC BY-SA 4.0</a>) and the other sources linked on each row. An episode is listed only when a source says the holiday is in it; a title alone is not enough. The lines are our own words. Air dates are the original US Bravo dates.";
const holCss = () => `<style>${assets.css(read("holiday.css")).trim()}</style>\n`;
const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;
function holidayPage(o, h) {
  const x = o.holidays, n = h.rows.length;
  const chips = [`<a class="chip" href="/extras/watch/christmas/">Christmas</a>`]
    .concat(x.holidays.filter(y => y.page).map(y => `<a class="chip" href="/extras/watch/${y.page}/"${y.key === h.key ? ' aria-current="page"' : ""}>${esc(y.name)}</a>`))
    .concat([`<a class="chip" href="${HOLS}">Every holiday</a>`]).join("");
  return page.fill(tpl("holiday.html"), Object.assign(shell(o.build, "holidays", {
    slug: `extras/watch/${h.page}/`, title: `Real Housewives ${h.name} Episodes, Every Franchise`,
    desc: `Every Real Housewives ${h.name} episode we could source: ${plural(n, "episode", "episodes")} across ${plural(h.franchises, "franchise", "franchises")}, what happens in each and where it sits in the watch guide.`,
    more: holCss(),
  }), {
    name: esc(h.name), lede: esc(h.lede),
    count_line: `${plural(n, "episode", "episodes")} from ${plural(h.franchises, "franchise", "franchises")}, the most ${esc(h.name)} first.`,
    rows: h.rows.map(holRow).join(""), chips, cred: holCred,
  }));
}
function holidaysIndex(o) {
  const x = o.holidays;
  const card = (href, name, k, words) => `<a class="tool card" href="${href}"><span class="em" aria-hidden="true"><i class="ic" style="--i:9"></i></span><span class="k">${esc(k)}</span><h3>${esc(name)}</h3><p>${esc(words)}</p><span class="go">See the episodes →</span></a>`;
  const cards = [card("/extras/watch/christmas/", "Christmas", `${x.christmas} episodes`, "Christmas mornings, holiday parties and New Year’s, ranked, with the picks to start with.")]
    .concat(x.holidays.filter(h => h.page).map(h => card(`/extras/watch/${h.page}/`, h.name, plural(h.rows.length, "episode", "episodes"), h.lede))).join("");
  const small = x.holidays.filter(h => !h.page).map(h => `<div class="pad card hsm"><h3 id="h-${esc(h.key)}">${esc(h.name)}</h3><ol class="rank hol" aria-labelledby="h-${esc(h.key)}">${h.rows.map(holRow).join("")}</ol></div>`).join("");
  const total = x.count + x.christmas;
  return page.fill(tpl("holidays.html"), Object.assign(shell(o.build, "holidays", {
    slug: "extras/watch/holidays/", title: "Housewives Holiday Episodes: Halloween, Thanksgiving & More",
    desc: `Every Real Housewives holiday episode we could source, ${total} in all: Christmas, Halloween, Thanksgiving, the Fourth of July, Valentine’s Day, Easter and more.`,
    more: holCss(),
  }), {
    lede: `${total} holiday episodes across the franchises. Pick a holiday to see every episode it shows up in, the most festive first.`,
    cards, small, cred: holCred,
  }));
}

/* ----------------------------------------------------------------------------------------------------- Trip Atlas */
/* Trip Atlas names its franchises in its own script (main's words and order, NAME in src/ui/trips.js). The chips and
   the legend are drawn here from that same list, in the markup the script draws them with, so the page is laid out
   before the script runs and nothing moves when it draws them again (PERF-07). */
function tripNames() {
  const m = /var NAME = (\{[^{}]*\});/.exec(fs.readFileSync(path.join(__dirname, "..", "ui", "trips.js"), "utf8"));
  if (!m) throw new Error("src/ui/trips.js no longer says var NAME = {...}, so Trip Atlas's chips and legend cannot be drawn");
  return JSON.parse(m[1].replace(/([A-Za-z]+):/g, '"$1":'));
}
function trips(o) {
  const t = o.trips, NAME = tripNames(), KEYS = Object.keys(NAME);
  const COL = Object.fromEntries(t.keys.map(k => { const c = col(k[1]); return [k[0], c[2] ? c : c.slice(0, 2)]; }));
  const cvt = k => { const c = COL[k] || ["#beb4da", "#574c78"]; return "--c1:" + c[0] + ";--c2:" + c[1] + (c[2] ? ";--n1:" + c[2] : ""); };   // trips.js's cv()
  const tdot = k => `<i class="dot" style="${cvt(k)}" aria-hidden="true"></i>`;
  /* the view the page opens in: every show, confirmed trips only (trips.js: on = every key, sure = true) */
  const chips = `<button class="chip" type="button" data-k="*" aria-pressed="true">All shows</button>` +
    KEYS.map(k => `<button class="chip" type="button" data-k="${k}" aria-pressed="false">${tdot(k)}${NAME[k]}</button>`).join("");
  const legend = "<span>Each pin wears its show's colour:</span>" + KEYS.filter(k => t.seen.includes(k)).map(k => `<span>${tdot(k)}${esc(NAME[k])}</span>`).join("") +
    '<span><i class="lg" aria-hidden="true"></i>Town or region</span><span><i class="lg v" aria-hidden="true"></i>Named venue</span>';
  return page.fill(tpl("trips.html"), Object.assign(shell(o.build, "trips", {
    slug: "extras/trips/", title: "Real Housewives Trip Map: Every Cast Trip on One Map",
    desc: `Every Real Housewives cast trip we could pin, from Scary Island to Santorini: ${t.total} trips across ${t.shows} shows on one map, with sources, filters and charts.`,
  }), {
    trips: t.trips, shows: t.shows, countries: t.countries, pins: t.pins, venues: `${t.venues} named venues, the rest towns`,
    hidden: t.hidden ? `${t.hidden} unverified ${t.hidden === 1 ? "pin" : "pins"} hidden` : "",
    showsjson: JSON.stringify(COL).replace(/</g, "\\u003c"), chips, legend,
    build: o.build,
  }));
}

/* ---------------------------------------------------------------------------------------------------- Bravo Spots */
/* The show names Bravo Spots uses in its filters, its cards and its index (fan names, as DESIGN 7 asks). */
const SPOT_SHOW = { rhoc: "RHOC", rhony: "RHONY", rhoa: "RHOA", rhonj: "RHONJ", rhobh: "RHOBH", rhom: "RHOM", rhop: "RHOP", rhoslc: "RHOSLC",
  rhodubai: "RHODubai", rhori: "RHORI", rhod: "RHOD", rhodc: "RHODC", rhugt: "Ultimate Girls Trip", vpr: "Vanderpump Rules", vv: "Vanderpump Villa",
  valley: "The Valley", sh: "Summer House", wh: "Winter House", sc: "Southern Charm", shosp: "Southern Hospitality", m2m: "Married to Medicine",
  bd: "Below Deck", tc: "Top Chef" };
/* A show that is not a Real Housewives franchise has its colours in shows.json under its name in lower case, so
   looks.json dresses it the way the schedule does (Summer House's Afterglow pair, Southern Charm's neon). */
const spotCol = k => col(SPOT_SHOW[k] && !/^(rh|RH)/.test(k) ? SPOT_SHOW[k].toLowerCase().replace(/[^a-z0-9]/g, "") : k);
function spots(o) {
  const s = o.spots, keys = s.shows.map(x => x[0]);
  for (const k of keys) if (!SPOT_SHOW[k]) throw new Error(`Bravo Spots has no name for the show "${k}" (SPOT_SHOW in src/build/extras.js)`);
  const COL = Object.fromEntries(keys.map(k => { const c = spotCol(k); return [k, c[2] ? c : c.slice(0, 2)]; }));
  const st = x => x === "closed" ? '<em class="cl">Closed</em>' : x === "unknown" ? '<em>Check first</em>' : "";
  const row = x => `<li data-id="${esc(x.id)}" class="k-${x.show}"><button type="button"><b>${esc(x.name)}</b><small>${esc(x.kind)}${x.city === x.place ? "" : " · " + esc(x.city)}</small>${st(x.status)}</button></li>`;   // the city is left out where it is the place's own name
  const places = s.places.map(p => `<div class="pl card"><h3>${esc(p.name)} <span class="cnt">${p.n}</span></h3><ul class="sl">${p.spots.map(x => row(Object.assign({ place: p.name }, x))).join("")}</ul></div>`).join("");
  return page.fill(tpl("spots.html"), Object.assign(shell(o.build, "spots", {
    slug: "extras/spots/", title: "Bravo Spots: Cast-Owned Bars, Restaurants & Filming Spots",
    desc: `${s.total} real places from Bravo shows on one map: cast-owned restaurants, bars and shops, and where the big scenes were filmed, from SUR to Charleston. Each one sourced.`,
    more: `<style>${keys.map(k => `.k-${k}{${looks.style(COL[k].slice(0, 2))}}`).join("")}@media (prefers-color-scheme:dark){${keys.filter(k => COL[k][2]).map(k => `.k-${k}{--c1:${COL[k][2]}}`).join("")}}</style>\n`,
  }), {
    total: s.total, nshows: keys.length, owned: s.owned, filmed: s.filmed, open: s.open, closed: s.closed, cities: s.cities, countries: s.countries,
    showopts: s.shows.map(x => `<option value="${x[0]}">${esc(SPOT_SHOW[x[0]])} (${x[1]})</option>`).join(""),
    placechips: s.places.map(p => `<button class="chip" type="button" data-m="${p.key}" aria-pressed="false">${esc(p.name)} <i class="n">${p.n}</i></button>`).join(""),
    places, checked: esc(s.checked_long),
    showsjson: JSON.stringify({ col: COL, name: Object.fromEntries(keys.map(k => [k, SPOT_SHOW[k]])), box: s.box, kinds: s.kinds, groups: s.groups }).replace(/</g, "\\u003c"),
    build: o.build,
  }));
}

/* ------------------------------------------------------------------------------------------------ the Watch guide */
/* The plan the page opens with is drawn here by src/render/watch.js from plans scripts/extras/plan.py worked out;
   /assets/watch.js runs the same code when a choice changes. The timeline and the season table are plain HTML. */
function watch(o) {
  const w = o.watch, D = w.D, by = W.index(D), S = w.opts;
  const tl = w.timeline;
  const bar = b => `<i class="b${b[2] ? " st" : ""}${b[3] ? " pa" : ""}" style="left:${b[0]}%;width:${b[1]}%" title="${esc(b[4])}"></i>` + (b[5] ? `<b class="ts" style="left:${b[5]}%" aria-hidden="true">★</b>` : "");
  const timeline = `<div class="tl" data-y0="${tl.y0}" data-y1="${tl.y1}"><div class="tax" aria-hidden="true">${tl.ticks.map(t => `<span style="left:${t[0]}%">${t[1]}</span>`).join("")}</div>` +
    tl.rows.map(r => `<div class="tr k-${r.k}" data-k="${r.k}"><button type="button" class="tl-lab" aria-label="${esc(r.a)}: plan ${esc(r.n)}">${esc(r.a)}</button><div class="tt">${r.bars.map(bar).join("")}</div></div>`).join("") +
    '<i class="now" hidden aria-hidden="true"></i></div>';
  return page.fill(tpl("watch.html"), Object.assign(shell(o.build, "watch", {
    slug: "extras/watch/", title: "Real Housewives Watch Order & Binge Planner: Where to Start",
    desc: `Pick a city and a pace: the season to start on, how many hours every Real Housewives franchise takes, and the night you'd finish. ${D.length} US franchises.`,
    /* each franchise's two colours, once, as a class its dot, its timeline row and its plan card all wear; and the
       planner's controls, which do nothing without the script, are not shown when there is none */
    more: `<style>${w.order.map(k => `.k-${k}{${looks.style(col(k).slice(0, 2))}}`).join("")}${neonRules(w.order)}</style><noscript><style>.ctl{display:none}</style></noscript>\n`,
  }), {
    chips: '<button class="chip" type="button" data-k="all" aria-pressed="true">All of them</button>' +
      w.order.map(k => `<button class="chip" type="button" data-k="${k}" aria-pressed="false">${W.dot(k)}${esc(by[k].n)}</button>`).join(""),
    ticket: W.ticket(D, S, w.plan, w.finish), itin: W.itinerary(D, w.plan), itin_note: W.note(S),
    picks: w.picks, holiday: w.holiday, seasons: w.seasons, first_year: w.first_year, timeline,
    bars_sub: W.barsSub(S), bars: W.bars(D, Object.assign({}, S, { f: "" })), facts: W.facts(D, S, w.every, w.rec),
    franchise_links: w.order.map(k => `<a class="chip" href="/extras/watch/${k}/">${W.dot(k)}${esc(by[k].n)}</a>`).join(""),
    chev: CHEV,
    table: '<thead><tr><th scope="col">Franchise</th><th scope="col" class="n">Season</th><th scope="col" class="n">Episodes</th><th scope="col">Premiered</th><th scope="col" class="n">Hours</th></tr></thead><tbody>' +
      w.table.map(r => `<tr><td>${esc(r[0])}</td><td class="n">${r[1]}</td><td class="n">${r[2]}</td><td>${r[3]}</td><td class="n">${r[4]}</td></tr>`).join("") + "</tbody>",
    build: o.build,
  }));
}

/* ------------------------------------------------------------------------------------------- one franchise's guide */
const cityName = c => c === "D.C." ? "Washington, DC" : c;
const guideCard = (href, k, h, p, go) => `<a class="tool card" href="${href}"><span class="k">${k}</span><h2>${h}</h2><p>${p}</p><span class="go">${go}</span></a>`;
const band = x => x && `<section class="band"><div class="wrap">${x}</div></section>`;
function franchise(o, f) {
  const key = f.key;
  const tile = (k, v, s) => `<div class="tile card"><div class="k">${k}</div><div class="v">${v}</div>${s ? `<div class="s">${s}</div>` : ""}</div>`;
  const ld = { "@context": "https://schema.org", "@type": "TVSeries", name: f.name, alternateName: f.abbr, numberOfSeasons: f.seasons, numberOfEpisodes: f.episodes, url: `https://clubhousetonight.com/extras/watch/${key}/` };
  const row = s => `<tr id="season-${s.season}"><th scope="row">Season ${s.season}${s.start ? ' <span class="tag">Start here</span>' : ""}${s.star ? ' <span class="star">Iconic</span>' : ""}${s.partial ? ' <span class="tag">Still airing</span>' : ""}</th>` +
    `<td>${s.year}</td><td class="n">${s.episodes}</td><td class="n">${s.hours}</td></tr>`;
  const R = o.rewatch.find(r => r.key === key), city = R ? cityName(R.city) : f.short;
  const again = R ? guideCard(R.base, "Seen it before?", `Rewatching ${esc(city)}?`, "Every episode, with a checklist, trivia, the feuds, the cast's trips and the big episodes marked. What you haven't seen stays hidden.", "Open the rewatch guide →") : "";
  return page.fill(tpl("franchise.html"), Object.assign(shell(o.build, "watch", {
    slug: `extras/watch/${key}/`, title: f.title, desc: f.desc,
    more: `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, "\\u003c")}</script>\n`,
  }), {
    lit: cv(key) + `;--mesh1:${col(key)[0]};--mesh2:${col(key)[1]}`, abbr: esc(f.abbr), badge: badge(key), city: esc(city), name: esc(f.name), status: esc(f.status),
    tiles: tile("Seasons", f.seasons) + tile("Episodes", f.episodes_fmt) + tile("Hours, every season", f.hours_fmt, "streaming, no ads") + tile("From our start", f.rec_hours_fmt, `hours, ${f.rec_episodes_fmt} episodes`),
    start: `<div class="card box start"><p class="lab">Start here</p><h2>Season ${f.start}</h2><p>${esc(f.why)}</p><a class="btn p" href="/extras/watch/?f=${key}&amp;start=rec#plan">Plan it: pick your pace</a></div>`,
    other: f.other ? `<div class="card box"><p class="lab">The other way in</p><h2>Season ${f.other.season}</h2><p>${esc(f.other.reason)}</p>${f.other.plan ? `<a class="btn" href="/extras/watch/?f=${key}&amp;start=s1#plan">Plan it</a>` : ""}</div>` : again,   // no second way in: the link takes its place beside the start, so no half is empty
    /* the two guides about one show answer two questions, and each opens on a way to the other (Brent, Dec 31, 2026) */
    rewatch: f.other ? band(again) : "",
    eras: f.eras.map(e => `<li style="flex:${e.to - e.from + 1}"><b>${esc(e.name)}</b><span>S${e.from}${e.to !== e.from ? "–" + e.to : ""}</span></li>`).join(""),
    seasons_line: `${f.seasons} ${f.seasons === 1 ? "season" : "seasons"}, ${f.episodes_fmt} episodes. Hours are streaming time without ads.`,
    rows: f.rows.map(row).join(""), stream: esc(f.stream),
    next: f.next ? esc(f.next) : "Not announced",
    next_note: f.next ? `<p class="note">${esc(f.next_when)} · from the <a href="/">Clubhouse Tonight schedule</a></p>` : '<p class="note">Nothing dated on the <a href="/">Clubhouse Tonight schedule</a> yet</p>',
    /* the show's own schedule page, when the site has one: the two pages about one show link to each other (SEO-08) */
    schedule: f.show_page ? `<p><a class="txt" href="${esc(f.show_page)}">${esc(f.abbr)} schedule: next episode and Peacock</a></p>` : "",
  }));
}

/* ------------------------------------------------------------------------------------ Confessional (Dec 27, 2026) */
/* A webcam booth: the page is a form, a canvas and three steps; /assets/confessional.js does the rest in the browser.
   It has no menu line of its own, so the menu marks only the Extras side (All Extras, "true"). The producer's questions are our own words. */
const QUESTIONS = ["But did you say it to her face?", "And how did that make you feel?", "Do you think she'll apologize?",
  "Is this friendship over?", "Would you say that at the reunion?", "Who else knows about this?", "Are you the villain here?",
  "Did you really think she wouldn't find out?"];
function confessional(o) {
  return page.fill(tpl("confessional.html"), Object.assign(shell(o.build, "confessional", {
    slug: "extras/confessional/", title: "Confessional: Turn Your Webcam Into a Reality TV Confessional",
    desc: "Rant for 20 seconds and get a reality-show confessional back: a glam living room, a slow zoom, your name and title, a producer's question and a music sting. It all stays in your browser.",
    more: `<style>${assets.css(read("confessional.css")).trim()}</style>\n`,
  }), {
    questions: QUESTIONS.map(q => `<option>${esc(q)}</option>`).join(""),
    qjson: JSON.stringify(QUESTIONS).replace(/</g, "\\u003c"), build: o.build,
  }));
}


/* ------------------------------------------------------------------------- the rewatch guides (Dec 28 and 30, 2026) */
/* One model per franchise (rewatch() in src/build/extras.py) draws its hub, one page per season, the cast, the party
   kit and the tour; rewatchIndex() draws /extras/rewatch/. The words between tags are escaped as text needs (& < >)
   and no more, which keeps each page well inside its 12,000 bytes. */
const tx = x => String(x).replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
const SE = e => `S${e.s} E${e.e}`;
/* A guide's top is a show page's top (DESIGN 4.7): the band in the show's colour with its icon, and the same tinted bar. */
const RWI = { rhod: "star", rhom: "palm", rhoc: "umbrella", rhodubai: "crown", rhugt: "glass", rhodc: "star" };
const rwIcon = k => looks.look(k).icon || RWI[k] || "crown";
const RWB = [22, 20];   // how much of the show's colour its top wears, light and dark, unless looks.json says
/* Every Housewife has a colour of her own, the same on every page of a guide (rewatch_people in extras.py). */
const hueOf = (R, n) => `--h:var(--h${n in R.hue ? R.hue[n] : "x"})`;
/* her portrait on her colour, or two initials for anyone in that guide without one, or in a guide with no portraits one initial (DESIGN 4.8) */
const ini = (R, n) => (R.face[n] || [n[0]])[0];
const av = (R, n) => { const f = R.face[n]; return `<i class="av${f && f[1] ? " pt" : ""}" style="${hueOf(R, n)}" aria-hidden="true">${f && f[1] ? `<img src="${f[1]}" width="160" height="160" alt="">` : f ? `<b>${tx(f[0])}</b>` : tx(n[0])}</i>`; };
const rwShell = (o, R, slug, title, desc) => Object.assign(shell(o.build, "rewatch", Object.assign({ slug, title, desc }, shows.tops(col(R.key), looks.look(R.key).band || RWB))), { band: shows.band(rwIcon(R.key)).replace('class="band"', 'class="hb"'), build: o.build, key: R.key, city: tx(R.city), show: tx(R.show), years: R.years, base: R.base,
  lit: cv(R.key) + `;--bl:${(looks.look(R.key).band || RWB)[0]}%;--bk:${(looks.look(R.key).band || RWB)[1]}%;--mesh1:${col(R.key)[0]};--mesh2:${col(R.key)[1]}` });
/* The pages that belong to no one city (the list of guides, air order) wear the site's own purple and pink. */
const RWC = ["#c084fc", "#7c3aed"];
const rwTop = (o, p) => Object.assign(shell(o.build, "rewatch", Object.assign(p, shows.tops(RWC, RWB))), { band: shows.band("crown").replace('class="band"', 'class="hb"'), build: o.build,
  lit: `--c1:${RWC[0]};--c2:${RWC[1]};--bl:${RWB[0]}%;--bk:${RWB[1]}%;--mesh1:#ec4899;--mesh2:${RWC[1]}` });
const rwIco = k => `<svg class="rwim" viewBox="0 0 24 24" aria-hidden="true"><path d="${looks.icon(rwIcon(k))}"/></svg>`;
const rwFix = (R, s) => {   // episodes that share one correction share one sentence
  const by = new Map();
  R.fixes.filter(f => s == null || +f.label.slice(1, f.label.indexOf(" ")) === s).forEach(f => { const k = f.aired_fmt + "|" + f.why; by.set(k, (by.get(k) || []).concat(f)); });
  return [...by.values()].map(g => `${g.map(f => f.label).join(", ").replace(/, ([^,]*)$/, " and $1")} ${g.length > 1 ? "are" : "is"} dated ${esc(g[0].aired_fmt)}: ${tx(g[0].why)}`).join(" ");
};
const epLinks = ls => ls.map(l => `<a href="${l.href}">${l.label}</a>`).join(", ");
function rwMore(R) {
  const card = (href, k, h, p, go) => `<a class="tool card" href="${href}"><span class="k">${k}</span><h3>${h}</h3><p>${p}</p><span class="go">${go}</span></a>`;
  return card(`${R.base}cast/`, "The cast", "Where are they now", `Who was in which season, fun facts and the ${tx(R.city)} dictionary.`, "Meet the cast →") +
    card(`${R.base}party/`, "Watch party kit", "Bingo, a reunion ballot and a quiz", `Which ${tx(R.city)} Housewife are you?`, "Open the kit →") +
    (R.tour ? card(`${R.base}tour/`, tx(R.tour.title), tx(R.tour.card), tx(R.tour.sub), "Plan the day →") : "");
}
function rewatch(o, R) {
  const E = R.episodes, first = R.first;
  /* a season's tile: its number, who joined and where they went; the script adds how much of it you've watched */
  const was = new Set();
  const seasons = R.seasons.map((S, i) => {
    const code = "s" + String(S.season).padStart(2, "0"), who = S.cast.map(n => R.short[n]), neu = i ? who.filter(n => !was.has(n)) : [];
    who.forEach(n => was.add(n));
    const went = R.stamps.filter(t => t.eps.some(e => e.startsWith(code))).map(t => t.name.split(",")[0]);
    if (went.length > 4) went.splice(3, went.length, `${went.length - 3} more`);
    return `<li><a class="card rwsc" href="${S.href}" data-s="${S.season}" data-eps="${S.ids.join(" ")}"><b><span class="sr">Season </span><span class="no">${S.season}</span></b><span class="rwyr">${S.year}</span><span class="sn">${S.episodes} episodes</span>` + (Object.values(S.face || {}).some(f => f[1]) ? `<span class="rwlk" aria-hidden="true">${who.map(n => av({ hue: R.hue, face: S.face }, n)).join("")}</span>` : "") +
      (neu.length ? `<small><b>New</b> ${tx(andList(neu))}</small>` : "") + (went.length ? `<small><b>Trips</b> ${tx(andList(went))}</small>` : "") + `</a></li>`;
  }).join("");
  const main = R.timeline.filter(t => t.roles.includes("m") && R.short[t.name] in R.hue).map(t => R.short[t.name]);
  const stamps = R.stamps.map(t => `<li class="card" data-eps="${t.eps.join(" ")}"><b>${tx(t.name)}</b><small>${tx(t.label)}</small></li>`).join("");
  const passport = R.stamps.length ? `<section class="band" aria-labelledby="h-pass"><div class="wrap"><h2 class="sec" id="h-pass">Trip passport</h2><p class="sub">Every place they went, stamped once you've watched all of its episodes. <a class="txt" href="/extras/trips/#${R.key}">See the cast trips on Trip Atlas</a></p>\n<ul class="rwst">${stamps}</ul></div></section>` : "";
  const places = R.places.map(p => `<li><b>${tx(p.name)}</b> <small>${tx(p.labels.join(", "))}</small> <a class="txt" href="https://www.google.com/maps/search/?api=1&amp;query=${encodeURIComponent(p.maps)}">Map ↗</a>${p.src ? ` <a class="txt" href="${esc(p.src.url)}">${tx(p.src.by)} ↗</a>` : ""}${p.tag ? ` <span class="tag">${p.tag}</span>` : ""}</li>`).join("");
  const viewers = R.views ? `<section class="band" aria-labelledby="h-view"><div class="wrap"><div class="card chart"><p class="k">Viewers per episode</p><h2 id="h-view">From ${R.views.first}M at the premiere to ${R.views.last}M ${R.airing ? "so far" : "at the end"}</h2><div class="rwsvg rwv" id="views"></div><p class="k" id="viewR" aria-live="polite">Peak: ${R.peak.m}M viewers, ${R.peak.label}. Pick a bar to see its episode.</p></div></div></section>` : "";
  return page.fill(tpl("rewatch.html"), Object.assign(rwShell(o, R, R.base.slice(1), `${R.abbr} Rewatch Guide: Every ${R.city} Episode${R.abbr.length + R.city.length > 13 ? "" : ", With a Checklist"}`,
    `Rewatch all ${E.length} episodes of ${R.show}: a season-by-season checklist with a spoiler shield, who fought with whom, WWHL guests, viewers and every trip on a globe.`), {
    title: `Rewatching ${tx(cityName(R.city))}?`, start: band(guideCard(`/extras/watch/${R.key}/`, "Never seen it?", `New to ${tx(cityName(R.city))}? Start here`, "The season to begin with and why, how many hours it takes, and where to stream it.", "See where to start →")),
    n: E.length, sn: plural(R.seasons.length, "season", "seasons"), hours: Math.round(R.hours), lede: tx(R.lede), chev: CHEV, places_n: R.places.length, hues: esc(JSON.stringify(R.hue)), inis: Object.keys(R.face).length ? ` data-face="${esc(JSON.stringify(R.face))}" data-looks="${esc(JSON.stringify(Object.fromEntries(R.seasons.map(S => [S.season, Object.fromEntries(Object.entries(S.face).filter(([n, f]) => f[1] && f[1] !== R.face[n][1]).map(([n, f]) => [n, f[1]]))]))))}"` : "",
    faces: main.length ? `<ul class="rwfc rwfs" aria-label="The Housewives" tabindex="0">${main.map(n => `<li>${av(R, n)}${tx(n)}</li>`).join("")}</ul>` : "", first_href: first.href, first_title: tx(first.title), first_line: `${SE(first)} · ${esc(first.aired_fmt)}`, first_pk: esc(R.first_pk), play: PLAY,
    seasons, fix: (R.airing ? `Season ${R.airing} is airing now: each new episode joins this guide the morning after it airs. ` : "") + rwFix(R), passport, web_note: tx(R.web_note), chapters: R.web.map((c, i) => `<button type="button" aria-pressed="${i === 0}" data-c="${i}">${tx(c)}</button>`).join(""),
    viewers, places, more: rwMore(R), peacock: esc(R.peacock), tvmaze: esc(R.tvmaze), wiki: esc(R.wiki), checked: esc(R.checked_fmt),
    pod: R.podcast ? `<a class="btn" href="${esc(R.podcast.url)}">${tx(R.podcast.label || "After-show podcast")} ↗</a>` : "", web: "",
  })).replace("{{pod_note}}", "") + "";
}
/* What to know before a season, and before its reunion (Brent, Dec 30, 2026): written into the page. The script hides
   either one behind the spoiler shield until what it gives away has been watched (.rwbf, src/ui/rewatch.js). */
const src = (u, by) => `<a class="src" href="${esc(u)}">${tx(by)} ↗</a>`;
const bfItem = f => `<p>${tx(f.text)} ${src(f.url, f.by)}${f.tag ? ` <span class="tag">${tx(f.tag)}</span>` : ""}</p>`;
const bfBlock = (lead, html) => html ? `<div><h3>${lead}</h3>${html}</div>` : "";
const bfP = t => t ? `<p>${tx(t)}</p>` : "";
const bfAll = xs => (xs || []).map(bfItem).join("");
const andPair = p => p.join(" and ");
/* Who is close and who isn't as a season begins, drawn at build: two rows, friends next to each other, names outside the lines.
   A solid line is close and a dashed one is a feud, and the label says it in words. */
function rwSides(R, w) {
  const near = {}, order = [], all = w.close.concat(w.feud);
  for (const [a, b] of w.close) { (near[a] = near[a] || []).push(b); (near[b] = near[b] || []).push(a); }
  const walk = n => { if (order.includes(n)) return; order.push(n); (near[n] || []).forEach(walk); };
  Object.keys(near).sort((a, b) => near[a].length - near[b].length).forEach(walk); all.flat().forEach(walk);
  const up = Math.ceil(order.length / 2), at = {}, row = {}, H = 226, Y = [56, 170];
  order.forEach((n, i) => { const top = i < up, k = top ? i : order.length - 1 - i, m = top ? up : order.length - up; at[n] = [Math.round(360 * (k + .5) / m), Y[+!top]]; row[n] = [+!top, k]; });
  const line = c => ([a, b]) => { const A = at[a], B = at[b], far = row[a][0] === row[b][0] && Math.abs(row[a][1] - row[b][1]) > 1; return `<path${c} d="M${A}${far ? `Q${(A[0] + B[0]) / 2} ${row[a][0] ? 84 : 142} ${B}` : "L" + B}"/>`; };
  return `<svg class="rwsd" viewBox="0 0 360 ${H}" role="img" aria-label="${esc(`Close: ${w.close.map(andPair).join(", ") || "nobody"}. Feuding: ${w.feud.map(andPair).join(", ") || "nobody"}.`)}">${w.feud.map(line(' class="f"')).join("")}${w.close.map(line("")).join("")}` +
    order.map(n => `<circle style="${hueOf(R, n)}" cx="${at[n][0]}" cy="${at[n][1]}" r="24"/>${(R.face[n] || [])[1] ? `<image href="${R.face[n][1]}" x="${at[n][0] - 24}" y="${at[n][1] - 24}" width="48" height="48"/>` : `<text class="i" x="${at[n][0]}" y="${at[n][1] + 7}">${tx(ini(R, n))}</text>`}<text x="${at[n][0]}" y="${row[n][0] ? 216 : 20}">${tx(n)}</text>`).join("") + `</svg><p class="rwkey"><span><i></i>Close</span><span><i class="fd"></i>Feuding</span></p>`;
}
/* One tile per Housewife: where she is as it starts, and her tagline. */
function rwCastTiles(R, S) {
  const who = (S.before || {}).who || [], T = S.taglines || [], names = S.cast.length ? S.cast : T.map(t => t[0]);
  const tiles = names.map(n => {
    const w = who.find(x => n === x.name || n.startsWith(x.name + " ")), t = T.find(x => x[0] === n || x[0].startsWith(n + " ") || n.startsWith(x[0] + " "));
    const s = R.short[n] || n;
    return w || t ? `<li class="card${t && t[2] ? " wd" : w ? "" : " qo"}" style="${hueOf(R, s)}"><p class="nm">${av(R, s)}${tx(w ? w.name : n)}</p>${w ? `${w.hook ? `<h4>${tx(w.hook)}</h4>` : ""}<p>${tx(w.text)} ${src(w.url, w.by)}${w.tag ? ` <span class="tag">${tx(w.tag)}</span>` : ""}</p>` : ""}` +
      (t ? `<q>${tx(t[1])}</q>${t[2] ? `<p class="ck"><b>She said it. We checked.</b> ${tx(t[2])} ${src(t[3], t[4])}</p>` : ""}` : "") + "</li>" : "";
  }).join("");
  return tiles && `<ul class="rwct${who.some(w => w.hook) || !who.length ? "" : " one"}">${tiles}</ul>`;
}
/* The timeline's dates, short and in order: an item with no date in it ("Before it starts") comes first. */
const MO = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], PART = { Early: 1, Spring: 4, Summer: 7, Fall: 10, Autumn: 10 };
const shortAt = s => String(s || "").replace(/\b(January|February|March|April|June|July|August|September|October|November|December)\b/, m => m.slice(0, 3));
/* a month with no year is the last one before the season began (to: "Aug 15, 2018") */
const atKey = (x, to) => {
  const s = shortAt(x.at), y = /\b(?:19|20)\d\d\b/.exec(s), m = MO.findIndex(k => s.includes(k)) + 1 || PART[s.split(" ")[0]] || 0, d = / (\d{1,2})(?:,|$)/.exec(s);
  if (!y && !(m && to)) return 0;
  const yr = y ? +y[0] : +to.slice(-4) - (m > MO.findIndex(k => to.includes(k)) + 1 ? 1 : 0);
  return yr * 400 + (m || 6) * 32 + (d ? +d[1] : 15);
};
function rwBefore(R, S, prev) {
  const B = S.before, tiles = rwCastTiles(R, S);
  if (!B && !tiles) return "";
  const b = B || {}, g = S.gap || {}, when = (b.between || []).concat(b.then || []).sort((x, y) => atKey(x, g.to) - atKey(y, g.to));
  const gap = !when.length ? "" : `<div class="card rwtm"><h3>${prev ? "While you were away" : "How it began"}</h3><ol>` + (g.from ? `<li class="z"><b>${esc(g.from)}</b><p>Season ${prev.season} ends.</p></li>` : "") +
    when.map(x => `<li>${x.at ? `<b>${tx(shortAt(x.at))}</b>` : ""}${bfItem(x)}</li>`).join("") + (g.to ? `<li class="z"><b>${esc(g.to)}</b><p>Season ${S.season} begins.</p></li>` : "") + "</ol></div>";
  return `<section class="band" aria-labelledby="h-bf"><div class="wrap"><h2 class="sec" id="h-bf">Before you watch</h2>\n<p class="sub">${prev ? `It gives away Season ${prev.season}. From this one, only how everybody begins.` : "It only says how everybody begins."}</p>\n` +
    `<div class="rwbf"${prev ? ` data-p="${prev.season}" data-n="${prev.episodes}"` : ""}><div class="bl"><div class="rwtwo">` + (B ? `<div class="card rwsi"><h3>${S.web ? "Whose side is everyone on?" : prev ? "Where we left off" : "How it starts"}</h3>${bfP(b.left)}${S.web ? rwSides(R, S.web) : ""}${b.watch ? `<p class="eye"><b>Keep an eye on</b> ${tx(b.watch)}</p>` : ""}</div>` : "") + gap + `</div>${tiles}</div>` +
    (b.after && b.after.length ? `<details class="card rwtg rwdr"><summary>Spoilers: what happened next in real life${CHEV}</summary>${bfAll(b.after)}</details>` : "") + `</div></div></section>\n`;
}
/* Who sat on which side of Andy. The order within a side isn't claimed, so the words say sides only. */
const rwSeats = (R, x) => `<div class="rwse"><p class="k">Who sat with whom</p><div aria-hidden="true">${x.sides.map(s => `<ul>${s.map(n => `<li>${av(R, n)}${tx(n)}</li>`).join("")}</ul>`).join('<b class="an">Andy</b>')}</div><p class="sr">On one side of Andy: ${tx(andList(x.sides[0]))}. On the other: ${tx(andList(x.sides[1]))}.</p><p>${src(x.url, x.by)}</p></div>`;
/* What led to the reunion, a line at a time: whoever a line names first stands beside it. */
function rwLines(R, S, xs) {
  const all = Object.keys(R.hue), cast = S.cast.map(c => R.short[c] || c), first = n => n.split(" ")[0];
  const here = cast.concat(all.filter(n => !cast.some(c => first(c) === first(n))));   // this season's Angie before another season's
  return xs.length ? `<ol class="bs">${xs.map(([text, html]) => {
    const who = here.map(n => [n, new RegExp(`(^|[^A-Za-z'])${first(n)}(?![A-Za-z])`).exec(text)]).filter(x => x[1] && first(x[0]).length > 2 && !S.cast.some(c => (R.short[c] || c) !== x[0] && text.startsWith(c, x[1].index + x[1][1].length))).sort((a, b) => a[1].index - b[1].index).slice(0, 2).map(x => x[0]);
    return `<li><span class="fs${who.length > 1 ? " two" : ""}" aria-hidden="true">${who.map(n => av(R, n)).join("")}</span><p>${html}</p></li>`;
  }).join("")}</ol>` : "";
}
const lineSplit = s => (s || "").split(/(?<=[a-z\d)][.?!]"?) (?=["A-Z])/).reduce((o, x) => (o.length && o[o.length - 1].length < 45 ? o[o.length - 1] += " " + x : o.push(x), o), []);
function rwReunion(R, S) {
  const B = S.reunion, T = B && B.taped;
  if (!B) return "";
  return `<div class="card rwbf rwrn"><h2>Before the reunion</h2>${B.seats ? rwSeats(R, B.seats) : ""}<div class="bl">` + bfBlock("Walking in", rwLines(R, S, lineSplit(B.walk).map(x => [x, tx(x)]))) + bfBlock("Since the cameras stopped", rwLines(R, S, (B.since || []).map(f => [f.text, bfItem(f).slice(3, -4)]))) +
    bfBlock("When they filmed it", T ? bfItem(T) + (S.taped_seen ? `<p class="k">${tx(S.taped_seen)}</p>` : "") : "") + bfBlock("Keep an eye on", bfP(B.look)) + `</div></div>`;
}
/* The season in charts (Brent, Dec 30, 2026: "since we can't have PHOTOS, why not something to help explain the show"):
   drawn at build, one colour, sizes in the style attribute. Heights and labels carry it, never colour alone. */
const usd = n => "$" + (n >= 1e6 ? n / 1e6 + " million" : n.toLocaleString("en-US"));
/* Where they went: home and the season's trips on a piece of the globe, with the coastlines of extras/data/world.json
   simplified until the whole drawing is about 1 KB. Distances are great circles, worked out here. */
const RADN = Math.PI / 180, vec3 = (lng, lat) => [Math.cos(lat * RADN) * Math.cos(lng * RADN), Math.cos(lat * RADN) * Math.sin(lng * RADN), Math.sin(lat * RADN)];
const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const thin = (p, d) => {   // Douglas-Peucker: drop what a small drawing can't show
  if (p.length < 3) return p;
  const [a, b] = [p[0], p[p.length - 1]], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1e-9;
  let far = 0, at = 0;
  for (let i = 1; i < p.length - 1; i++) { const x = L < 1e-6 ? Math.hypot(p[i][0] - a[0], p[i][1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - p[i][1]) - (a[0] - p[i][0]) * (b[1] - a[1])) / L; if (x > far) { far = x; at = i; } }
  return far <= d ? [a, b] : thin(p.slice(0, at + 1), d).slice(0, -1).concat(thin(p.slice(at), d));
};
function rwMap(S) {
  const [home, ...go] = S.map, W = 360, H = 200, all = S.map.map(p => vec3(p.lng, p.lat));
  let c = all.reduce((a, v) => a.map((x, i) => x + v[i]), [0, 0, 0]); const n = Math.hypot(...c); c = c.map(x => x / n);
  const lng = Math.atan2(c[1], c[0]), sl = Math.sin(lng), cl = Math.cos(lng), sp = c[2], cp = Math.sqrt(1 - sp * sp), M = [[-sl, cl, 0], [-sp * cl, -sp * sl, cp]];
  const flat = v => [dot3(v, M[0]), dot3(v, M[1])], P = all.map(flat), xs = P.map(p => p[0]), ys = P.map(p => p[1]);
  const k = Math.min((W - 130) / Math.max(Math.max(...xs) - Math.min(...xs), .12), (H - 70) / Math.max(Math.max(...ys) - Math.min(...ys), .06)), ox = W / 2 - k * (Math.max(...xs) + Math.min(...xs)) / 2 - 12, oy = H / 2 + 8 + k * (Math.max(...ys) + Math.min(...ys)) / 2;
  const at = v => { const p = flat(v); return [ox + k * p[0], oy - k * p[1]]; }, r = Math.round;
  let land = "";
  for (const f of JSON.parse(fs.readFileSync(path.join(__dirname, "..", "..", "extras", "data", "world.json"), "utf8")).features)
    for (const poly of f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates) {
      const v = poly[0].map(q => vec3(q[0], q[1])).filter(q => dot3(q, c) > .02); if (v.length < 4) continue;
      const q = v.map(at), m = q.length >> 1, s = thin(q.slice(0, m + 1), 2.4).slice(0, -1).concat(thin(q.slice(m), 2.4)).map(x => [r(x[0]), r(x[1])]).filter((x, i, a) => !i || x[0] !== a[i - 1][0] || x[1] !== a[i - 1][1]);
      const X = s.map(x => x[0]), Y = s.map(x => x[1]);
      if (s.length < 4 || Math.max(...X) < 0 || Math.min(...X) > W || Math.max(...Y) < 0 || Math.min(...Y) > H || (Math.max(...X) - Math.min(...X)) * (Math.max(...Y) - Math.min(...Y)) < 160) continue;
      land += "M" + s[0] + s.slice(1).map((x, i) => "l" + (x[0] - s[i][0]) + (x[1] - s[i][1] < 0 ? "" : ",") + (x[1] - s[i][1])).join("") + "z";
    }
  const miles = p => r(Math.acos(Math.min(1, dot3(all[0], vec3(p.lng, p.lat)))) * 3958.8 / 50) * 50, h = at(all[0]).map(r);
  /* each name goes where it covers no dot and no other name: above, below, or beside its own dot */
  const dots = all.map(v => at(v).map(r)), put = [];
  const word = (i, name) => {
    const [x, y] = dots[i], w = name.length * 7.4, cx = Math.min(W - w / 2 - 4, Math.max(w / 2 + 4, x));
    const hit = b => put.concat(dots.filter((d, j) => j !== i).map(d => [d[0] - 6, d[1] - 6, 12, 12])).reduce((n, o) => n + Math.max(0, Math.min(b[0] + b[2], o[0] + o[2]) - Math.max(b[0], o[0])) * Math.max(0, Math.min(b[1] + b[3], o[1] + o[3]) - Math.max(b[1], o[1])), 0) + (b[0] < 2 || b[0] + b[2] > W - 2 || b[1] < 0 || b[1] + b[3] > H ? 500 : 0);
    const best = [[cx, y - 9], [cx, y + 19], [x + 9 + w / 2, y + 4], [x - 9 - w / 2, y + 4]].map(q => [q, hit([q[0] - w / 2, q[1] - 12, w, 16])]).sort((a, b) => a[1] - b[1])[0];
    if (best[1] > 8 && i) return "";   // no room: the dot stays, and the list under the map names it
    put.push([best[0][0] - w / 2, best[0][1] - 12, w, 16]);
    return `<text x="${r(best[0][0])}" y="${best[0][1]}">${tx(name)}</text>`;
  };
  const home1 = word(0, home.name.split(",")[0]), far = dots.map((d, i) => i).slice(1).sort((a, b) => Math.hypot(dots[b][0] - dots[0][0], dots[b][1] - dots[0][1]) - Math.hypot(dots[a][0] - dots[0][0], dots[a][1] - dots[0][1])), names = [];
  far.forEach(i => names[i] = word(i, S.map[i].name.split(",")[0]));   // the farthest trips are named first
  const pins = go.map((p, i) => {
    const e = at(vec3(p.lng, p.lat)).map(r), up = [r((h[0] + e[0]) / 2), r((h[1] + e[1]) / 2 - Math.max(14, Math.abs(e[0] - h[0]) / 4))];
    return `<path class="t" d="M${h}Q${up} ${e}"/><circle cx="${e[0]}" cy="${e[1]}" r="4"/>${names[i + 1]}`;
  }).join("");
  return `<h3>Where they went</h3><svg class="rwmp" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`A map from ${home.name} to ${go.map(p => p.name).join(" and ")}`)}"><path class="l" d="${land}"/>${pins}<circle cx="${h[0]}" cy="${h[1]}" r="4"/>${home1}</svg>` +
    `<ul class="rwmi">${go.map(p => `<li><b>${tx(p.name.split(",")[0])}</b><small>${tx(p.label.replace(/^S\d+ /, ""))}</small><i>${miles(p).toLocaleString("en-US")} mi</i></li>`).join("")}</ul><p class="k">Miles from ${tx(home.name.split(",")[0])}, as the crow flies.</p>`;
}
/* The season's feuds, each told in its own moments: solid until it turned, dashed after (DESIGN 4.8). */
const rwFeud = (R, S, f) => `<li class="card" style="${hueOf(R, f.who[0])};--k:var(--h${R.hue[f.who[1]]})">${f.art ? `<img class="fa" src="/extras/img/${esc(f.art.file)}.webp" alt="${esc(f.art.alt)}" width="840" height="560" loading="lazy" decoding="async">` : ""}<p class="vs">${f.art ? "" : f.who.map(n => av(R, n)).join('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 5 13h5l-1 9 9-12h-6z"/></svg>')}<b>${tx(andList(f.who))}</b></p><h3>${tx(f.title)}</h3><ol>${f.beats.map(b => `<li${b.e === f.turn ? ' class="t"' : b.e > f.turn ? ' class="a"' : ""}><a href="#e-${(S.mine.find(m => m.e === b.e) || {}).code}">E${b.e}</a><p>${b.e === f.turn ? "<b>The turning point.</b> " : ""}${tx(b.text)}</p></li>`).join("")}</ol><p class="en">${tx(f.end)}</p></li>`;
function rwCharts(R, S) {
  if (!S.feuds && !S.map && !(S.views || []).length) return "";
  const M = S.mine, ep = e => (e.reunion ? "the reunion, E" : "E") + e.e, top = Math.max(...S.views, 0), hi = M[S.views.indexOf(top)], lo = Math.min(...S.views), li = M[S.views.indexOf(lo)];
  const money = S.money && S.money.slice().sort((a, b) => a.usd - b.usd), lg = n => Math.log10(n) - 2, far = money && lg(money[money.length - 1].usd);
  return `<section class="band" aria-labelledby="${S.feuds ? "h-fd" : "h-ch"}"><div class="wrap">${S.feuds ? `<h2 class="sec" id="h-fd">How it all fell apart</h2>\n<p class="sub">The season's feuds, from the first dig to the last word. Spoilers from here down.</p>\n` : ""}<div class="rwbf rwch"><div class="bl">${S.feuds ? `<ul class="rwra">${S.feuds.map(f => rwFeud(R, S, f)).join("")}</ul>` : ""}` +
    `<h2 class="sec" id="h-ch">The season in numbers</h2><div class="rwtwo">` + (S.map ? `<div class="card">${rwMap(S)}</div>` : "") +
    (S.views.length ? `<div class="card"><h3>Who was watching</h3><p>${top}M people watched ${S.views.filter(x => x === top).length > 1 ? "each of " + andList(M.filter((e, i) => S.views[i] === top).map(ep)) : ep(hi)}, the most all season. ${(s => s[0].toUpperCase() + s.slice(1))(andList(M.filter((e, i) => S.views[i] === lo).map(ep)))} had the fewest, ${lo}M.</p><div class="rwcb" role="img" aria-label="${esc("Viewers per episode, in millions: " + S.views.map((x, i) => `E${M[i].e} ${x}`).join(", ") + ".")}">${S.views.map((x, i) => `<i${x === top || x === lo ? ' class="h"' : ""} title="E${M[i].e}: ${x}M" style="height:${Math.round(x / top * 100)}%"></i>`).join("")}</div><div class="rwcx" aria-hidden="true">${M.map((e, i) => `<i>${M.length < 16 || i % 5 === 4 || !i ? e.e : ""}</i>`).join("")}</div></div>` : "") +
    (money ? `<div class="card wd"><h3>What it all cost</h3><p>From ${usd(money[0].usd)} to ${usd(money[money.length - 1].usd)}, so the bars can't be to scale. Each step of the same length is ten times the money.</p><ul class="rwcm">${money.map(m => `<li><b>${usd(m.usd)}</b> <span>${tx(m.text)} <a href="${esc(m.url)}">E${m.ep} ↗</a></span><i aria-hidden="true" style="width:${Math.round(lg(m.usd) / far * 100)}%"></i></li>`).join("")}</ul></div>` : "") + `</div></div></div></div></section>\n`;
}
function rewatchSeason(o, R, S, i) {
  R = Object.assign({}, R, { face: S.face });   // the portraits of this season
  const mine = R.episodes.filter(e => e.s === S.season);
  /* a row's tick is a plain button here; the script gives it its state and its name ("S1 E4 watched") and its links (.x) */
  const row = e => `<li class="card" id="e-${e.code}"><button class="tk">${e.reunion ? "R" + e.e : e.e}</button>` +
    `<div class="w"><div class="hd"><b>${tx(e.title)}</b>${e.reunion ? ' <span class="tag">Reunion</span>' : ""}${e.iconic ? ' <span class="star">Iconic</span>' : e.key ? ' <span class="tag key">Key</span>' : e.auto ? ' <span class="tag key">New</span>' : ""}<small>${SE(e)} · ${esc(e.aired_fmt)}${e.places.length ? " · " + tx(e.places.join(", ")) : ""}</small></div>` +
    `<p>${e.note ? tx(e.note) : "Just aired. Our note is on its way."}</p>${e.iconic ? `<p class="iw">${tx(e.iconic)}</p>` : ""}</div></li>`;
  const prev = R.seasons[i - 1], next = R.seasons[i + 1];
  const nav = (prev ? `<a class="btn" href="${prev.href}">← Season ${prev.season}</a>` : "") + (next ? `<a class="btn p" href="${next.href}">Season ${next.season} →</a>` : `<a class="btn p" href="${R.base}party/">Done? The reunion ballot →</a>`);
  return page.fill(tpl("rewatch-season.html"), Object.assign(rwShell(o, R, `${R.base.slice(1)}season-${S.season}/`, `${R.abbr} Season ${S.season} Rewatch: Every Episode (${S.year})`,
    `Every episode of ${R.show} Season ${S.season} (${S.aired}): what happens, who fell out, the WWHL guests that night, viewers and a Peacock link, with a spoiler shield.`), {
    s: S.season, air: S.airing ? " data-air" : "", aired: tx(S.aired), count: S.episodes, hours: Math.round(S.hours), eyebrow: tx(R.show),
    facts: [S.trips ? `<b>Trips</b> ${tx(S.trips.replace(/\.$/, ""))}` : "", S.airing ? "<b>Airing now.</b> Each new episode joins this page the morning after it airs." : ""].filter(Boolean).map(x => `<p>${x}</p>`).join(""),
    faces: S.cast.length ? `<ul class="rwfc" aria-label="The cast">${S.cast.map(n => `<li>${av(R, R.short[n])}${tx(R.short[n])}</li>`).join("")}</ul>` : "",
    jump: (rwBefore(R, S, prev) ? '<a class="chip" href="#h-bf">Before you watch</a>' : "") + '<a class="chip" href="#h-eps">Episodes</a>' + (S.feuds ? '<a class="chip" href="#h-fd">The feuds</a>' : "") + (rwCharts(R, S) ? '<a class="chip" href="#h-ch">In numbers</a>' : ""),
    filmed: (S.filmed ? ` When it was filmed: ${tx(S.filmed)}` : "") + (S.cast.some(n => (R.face[R.short[n]] || [])[1]) ? " The portraits are illustrations." : ""), charts: rwCharts(R, S), rows: mine.map(e => (e.reunion && e === mine.find(x => x.reunion) && S.reunion ? `</ol>${rwReunion(R, S)}<ol class="rwl rwe">` : "") + row(e)).join("") + (S.reunion && !mine.some(e => e.reunion) ? `</ol>${rwReunion(R, S)}<ol class="rwl rwe">` : ""), before: rwBefore(R, S, prev), fix: rwFix(R, S.season), nav,
    peacock: esc(S.peacock || R.peacock), tvmaze: esc(R.tvmaze), wiki: esc(R.wiki), checked: esc(R.checked_fmt),
  }));
}
function rewatchCast(o, R) {
  const sh = R.seasons.slice(0, R.table).map(S => `<th scope="col">S${S.season}</th>`).join("");
  const RL = { m: '<i class="m" aria-hidden="true"></i>', f: '<i class="f" aria-hidden="true"></i>', g: '<i class="g" aria-hidden="true"></i>', "-": "" };   // drawn by CSS: a glyph like ◐ is missing from many fonts
  const tl = R.timeline.map(t => `<tr><th scope="row">${tx(t.name)}</th>${[...t.roles].map((r, i) => `<td>${r === "m" && ((R.seasons[i].face || {})[R.short[t.name]] || [])[1] ? av({ hue: R.hue, face: R.seasons[i].face }, R.short[t.name]) : RL[r]}<span class="sr">${{ m: "Housewife", f: "Friend", g: "Guest", "-": "Not in it" }[r]}</span></td>`).join("")}</tr>`).join("");
  const now = R.now.map(n => `<div class="card box rwwh" style="${hueOf(R, R.short[n.name])}"><div class="nm">${av(R, n.name in R.short ? R.short[n.name] : n.name)}<h3>${tx(n.name)}<small>${tx(n.years)}</small></h3></div><p>${tx(n.text)}</p><p class="srcs"><a href="${esc(n.source.url)}">${tx(n.source.label)}</a></p></div>`).join("");
  /* Homes a news story says were sold (Brent, Dec 30, 2026): the area only, never an address, never a home for sale or one they live in. */
  const homes = !(R.homes || []).length ? "" : `<section class="band" aria-labelledby="h-ho"><div class="wrap"><h2 class="sec" id="h-ho">Homes they've sold</h2><div class="rwgrid">${R.homes.map(h => `<div class="card box rwho">${h.price ? `<b class="pr">${tx(h.price)}</b>` : ""}<h3>${tx(h.name)}</h3><p class="lab">${tx(h.place)}. Sold in ${h.year}</p><p>${tx(h.text)}</p><p class="srcs"><a href="${esc(h.url)}">${tx(h.by)}</a></p></div>`).join("")}</div></div></section>`;
  const facts = R.facts.map(f => `<li><b>${tx(f.lead)}</b> ${tx(f.text)}</li>`).join("");
  const dict = R.dictionary.map(d => `<div><dt>${tx(d.term)}</dt><dd>${tx(d.means)} <span class="k">${epLinks(d.links)}</span></dd></div>`).join("");
  const srcs = R.sources.filter(s => !/tvmaze/i.test(s.label)).map(s => `<a href="${esc(s.url)}">${tx(s.label.split(":")[0])}</a>`);
  return page.fill(tpl("rewatch-cast.html"), Object.assign(rwShell(o, R, `${R.base.slice(1)}cast/`, `${R.abbr} Cast: Where Are They Now, Fun Facts and Lingo`,
    `Every ${R.show} Housewife and friend, season by season, where each one is now with a dated source, fun facts about the show and the ${R.city} dictionary of nicknames.`), {
    season_heads: sh, looks_note: Object.keys(R.face).length ? `\n<p class="sub">The portraits change with the season.</p>` : "", key_m: Object.keys(R.face).length ? "" : '<span><i class="m"></i>Housewife</span>', timeline: tl, now, homes, facts, dictionary: dict, checked: esc(R.checked_fmt),
    fact_sources: srcs.length > 1 ? srcs.slice(0, -1).join(", ") + " and " + srcs[srcs.length - 1] : srcs.join("") || "the sources named",
  }));
}
function rewatchParty(o, R) {
  const ppl = Object.keys(R.quiz.people);
  const bingo = R.bingo.slice(0, 24).map((b, i) => `<button type="button" aria-pressed="false" data-b="${i}">${tx(b)}</button>`);
  bingo.splice(12, 0, '<button type="button" aria-pressed="true" class="fr" disabled>Free square</button>');
  const opts = ["", ...R.cast].map(n => `<option${n ? "" : ' value=""'}>${n ? tx(n) : "Pick one"}</option>`).join("");
  const ballot = R.ballot.map((b, i) => `<label class="rwq">${tx(b)}<select class="inp" name="b${i}">${opts}</select></label>`).join("");
  /* each question's answers turn by three places, so no Housewife's answer is always first */
  const quiz = R.quiz.questions.map((q, i) => `<fieldset class="rwq"><legend>${i + 1}. ${tx(q.q)}</legend>${q.a.slice(i * 3 % q.a.length).concat(q.a.slice(0, i * 3 % q.a.length)).map(a => `<label class="chip"><input type="radio" name="q${i}" value="${ppl.indexOf(a[1])}">${tx(a[0])}</label>`).join("")}</fieldset>`).join("");
  const reunions = R.seasons.map(S => `<option>Season ${S.season}</option>`).join("");
  return page.fill(tpl("rewatch-party.html"), Object.assign(rwShell(o, R, `${R.base.slice(1)}party/`, `${R.abbr} Watch Party: Bingo, Reunion Ballot and Quiz`,
    `A ${R.show} watch party kit: a fresh bingo card for every guest, a reunion ballot to fill in before it starts and the quiz: which ${R.city} Housewife are you?`), {
    bingo: bingo.join(""), ballot, reunions, quiz, more: esc(JSON.stringify(R.bingo)), people: esc(JSON.stringify(ppl.map(k => R.quiz.people[k]))), pics: Object.keys(R.face).length ? ` data-pics="${esc(JSON.stringify(ppl.map(k => [R.hue[k], (R.face[k] || [])[1] || ""])))}"` : "", qn: WORDSC[R.quiz.questions.length] || R.quiz.questions.length,
    tour_link: R.tour ? `<a class="btn" href="${R.base}tour/">${tx(R.tour.title)}</a>` : "",
  }));
}
const WORDSC = ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"];
function rewatchTour(o, R) {
  const T = R.tour;
  const q = s => encodeURIComponent(s.name + ", " + s.where.split(",")[0]);
  const stops = T.stops.map((s, i) => `<li class="card"><div class="hd"><span class="em" aria-hidden="true">${i + 1}</span><div><h3>${tx(s.name)}</h3><p class="lab">${tx(s.when)} · ${tx(s.where)}</p></div></div><p>${tx(s.what)}</p>` +
    (s.links.length ? `<p class="k">Seen in ${epLinks(s.links)}</p>` : "") +
    `<p class="acts"><a class="btn" href="${esc(s.link)}">${tx(s.linkLabel)} ↗</a><a class="txt" href="https://www.google.com/maps/search/?api=1&amp;query=${q(s)}">Map ↗</a></p></li>`).join("");
  const route = "https://www.google.com/maps/dir/?api=1&amp;origin=" + q(T.stops[0]) + "&amp;destination=" + q(T.stops[T.stops.length - 1]) + "&amp;waypoints=" + T.stops.slice(1, -1).map(q).join("%7C");
  return page.fill(tpl("rewatch-tour.html"), Object.assign(rwShell(o, R, `${R.base.slice(1)}tour/`, `${R.abbr} Tour: ${T.title}, Places From the Show`,
    `A ${R.show} tour: ${T.stops.length} public places from the show, in driving order, with the episodes each one is in.`), {
    lede: tx(T.lede), stops, route, checked: esc(R.checked_fmt), tour_title: tx(T.title),
  }));
}
function rewatchIndex(o) {
  const X = o.rewatch_index, eps = X.reduce((a, x) => a + x.episodes, 0);
  const cards = X.map(x => `<li><a class="card rwic" href="/extras/rewatch/${x.key}/" data-rw="${x.key}" data-n="${x.episodes}" style="${cv(x.key)}">${rwIco(x.key)}<h3>${tx(cityName(x.city))}</h3><p>${tx(x.card)}</p><span class="k">${plural(x.seasons, "season", "seasons")}, ${x.years}</span><span class="rwbar" aria-hidden="true" hidden><i></i></span></a></li>`).join("");
  return page.fill(tpl("rewatch-index.html"), Object.assign(rwTop(o, { slug: "extras/rewatch/", title: "Real Housewives Rewatch Guides: Every Episode, Every City",
    desc: `Season-by-season rewatch checklists for ${X.length} Real Housewives franchises, ${eps.toLocaleString("en-US")} episodes: what happens, who fell out, where they went and a spoiler shield.` }), {
    build: o.build, n: X.length, eps: eps.toLocaleString("en-US"), cards, air_n: o.rewatch_order.n,
  }));
}
/* Every city's episodes in the order they aired (Brent, Dec 30, 2026): /extras/rewatch/air-order/ and a page per year. */
const AO = "/extras/rewatch/air-order/";
const andList = xs => xs.length < 2 ? xs.join("") : xs.slice(0, -1).join(", ") + " and " + xs[xs.length - 1];
function airOrder(o) {
  const X = o.rewatch_order, f = X.first, Y = X.years;
  return page.fill(tpl("rewatch-order.html"), Object.assign(rwTop(o, { slug: AO.slice(1), title: "Real Housewives in Air Order: Every Episode by Date",
    desc: `All ${X.n} Real Housewives episodes from ${X.cities.length} casts in the order they aired since ${X.since}: pick your cities, tick them off and see what's next.` }), {
    build: o.build, n: X.n, cities_n: X.cities.length, since: tx(X.since), last: tx(X.last), play: PLAY,
    first_href: f.href || `${AO}${f.year}/#${f.key}-${f.code}`, first_cv: cv(f.key), first_title: tx(f.title), first_line: `${tx(X.city[f.key])} · S${f.s} E${f.e} · ${f.date}`, first_pk: f.pk ? `href="${esc(f.pk)}"` : "hidden",
    cities: X.cities.map(c => `<button class="chip" type="button" aria-pressed="true" data-k="${c[0]}" style="${cv(c[0])}">${tx(c[1])}</button>`).join(""),
    from: Y.map(y => `<option>${y.year}</option>`).join(""),
    busy: `${X.busy[0]} was the busiest: ${X.busy[1]} episodes from ${X.busy[2]} casts. The longest wait was ${X.gap[0]} days, ${X.gap[1]} to ${X.gap[2]}.`,
    years: Y.map(y => `<li><a class="card rwsc" href="${AO}${y.year}/" data-y="${y.year}"><b class="no">${y.year}</b><span class="sn">${y.n} episodes</span><span class="ds" aria-hidden="true">${y.cities.map(dot).join("")}</span><small>${plural(y.cities.length, "cast", "casts")}</small>` +
      (y.new.length ? `<small><b>New</b> ${tx(andList(y.new.map(s => s.replace(/ \(.*\)$/, ""))))}</small>` : "") + `</a></li>`).join(""),
  }));
}
function airYear(o, Y, i) {
  const X = o.rewatch_order, prev = X.years[i - 1], next = X.years[i + 1];
  const row = e => `<li id="${e.key}-${e.code}" style="${cv(e.key)}"><button class="tk">${e.reunion ? "R" : ""}${e.e}</button><div class="w"><b>${e.href ? `<a href="${e.href}">${tx(e.title)}</a>` : tx(e.title)}</b>` +
    `${e.tag ? ` <span class="tag key">${e.tag}</span>` : e.reunion ? ' <span class="tag">Reunion</span>' : ""}<small>${dot(e.key).replace(/ style="[^"]*"/, "")}${tx(X.city[e.key])} · S${e.s} E${e.e} · ${e.day}</small></div></li>`;
  return page.fill(tpl("rewatch-order-year.html"), Object.assign(rwTop(o, { slug: `${AO.slice(1)}${Y.year}/`, title: `Real Housewives ${Y.year}: Every Episode in Air Order`,
    desc: `Every Real Housewives episode of ${Y.year} in the order it aired: ${Y.n} episodes from ${Y.cities.length === 1 ? "one cast" : `${Y.cities.length} casts`}, with dates and a checklist.` }), {
    build: o.build, year: Y.year, n: Y.n,
    lede: `${Y.n} episodes from ${tx(andList(Y.cities.map(k => X.city[k])))}, in the order they aired.${Y.new.length ? ` New that year: ${tx(andList(Y.new))}.` : ""}`,
    months: Y.months.map(m => `<section class="rwom"><h2 class="sec">${m[0]}</h2><div class="card rwlc"><ol class="rwl">${m[1].map(row).join("")}</ol></div></section>`).join(""),
    nav: (prev ? `<a class="btn" href="${AO}${prev.year}/">← ${prev.year}</a>` : "") + (next ? `<a class="btn p" href="${AO}${next.year}/">${next.year} →</a>` : ""),
  }));
}
function rewatchAll(o) {
  const out = { "extras/rewatch/index.html": rewatchIndex(o), "extras/rewatch/air-order/index.html": airOrder(o) };
  o.rewatch_order.years.forEach((Y, i) => { out[`extras/rewatch/air-order/${Y.year}/index.html`] = airYear(o, Y, i); });
  o.rewatch.forEach(R => {
    const b = R.base.slice(1);
    out[b + "index.html"] = rewatch(o, R);
    R.seasons.forEach((S, i) => { out[`${b}season-${S.season}/index.html`] = rewatchSeason(o, R, S, i); });
    out[b + "cast/index.html"] = rewatchCast(o, R);
    out[b + "party/index.html"] = rewatchParty(o, R);
    if (R.tour) out[b + "tour/index.html"] = rewatchTour(o, R);
  });
  return out;
}

/* ------------------------------------------------------------------------------ the WWHL guest archive (Dec 30, 2026) */
/* /extras/wwhl-guests/ is the search (/assets/wwhl.js, which loads the names on the first search), the guests on most
   often and the latest nights; then one page per year holds every name in plain HTML. src/build/extras.py's wwhl(). */
const WG = "/extras/wwhl-guests/";
const wgCss = () => `<style>${assets.css(read("wwhl-guests.css")).trim()}</style>\n`;
const wgFind = (q, note) => `<form class="find" action="${WG}" role="search"><label for="wq">${q}</label><div><input class="inp" id="wq" name="q" type="search" placeholder="Try Kandi Burruss" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="search" required><button class="btn p">Search</button></div>${note || ""}</form>`;
const wgYears = (x, at) => `<nav class="chips" aria-label="Guests by year">${x.years.map(y => `<a class="chip" href="${WG}${y.year}/"${y.year === at ? ' aria-current="page"' : ""}>${y.year}</a>`).join("")}</nav>`;
const wgCred = 'Nights since November 15, 2026 come from this site’s own daily log. Earlier ones come from the episode list the members of <a href="https://www.tvmaze.com/shows/2836/watch-what-happens-live">TVmaze</a> keep, licensed <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>, and this list is shared under the same license. We gave each guest one spelling, and checked the last 200 episodes against Bravo’s own podcast on December 30, 2026; nights before that have one source. A night with no guest list shows its title. See a mistake? <a href="/about#contact">Send a fix</a>.';
function wwhlGuests(o) {
  const x = o.wwhl;
  return page.fill(tpl("wwhl-guests.html"), Object.assign(shell(o.build, "wwhl", {
    slug: "extras/wwhl-guests/", title: "WWHL Guest List: Every Guest Since 2009, Searchable",
    desc: `Search ${x.guests} Watch What Happens Live guests across ${x.episodes} episodes: every night each one was on with Andy Cohen, and who sat next to them.`,
    more: wgCss(),
  }), {
    build: o.build, episodes: x.episodes, guests: x.guests, since: esc(x.since), find: wgFind("Guest’s name", '<noscript><p class="note">The search needs JavaScript. Every name is also on the year pages below.</p></noscript>'),
    top: x.top.map((g, i) => `<li><b>${i + 1}</b><div><h3><a class="shl" href="${WG}?q=${encodeURIComponent(g[0])}">${esc(g[0])}</a></h3><p class="k">${g[1]} nights · since ${g[2]} · last on ${esc(g[3])}</p></div></li>`).join(""),
    latest: x.latest.map(n => `<li><b>${esc(n[0])}</b><span>${esc(n[1])}</span></li>`).join(""), years: wgYears(x), cred: wgCred,
  }));
}
function wwhlYear(o, y) {
  const x = o.wwhl, i = x.years.indexOf(y), none = !y.episodes;
  return page.fill(tpl("wwhl-year.html"), Object.assign(shell(o.build, "wwhl", {
    slug: `extras/wwhl-guests/${y.year}/`, title: `WWHL Guests ${y.year}: Who Was on Every Night`,
    desc: none ? `Every Watch What Happens Live guest of ${y.year}, night by night, added the morning after each episode airs.`
      : `Every Watch What Happens Live guest of ${y.year}, night by night: ${y.episodes} episodes and ${y.guests} guests with Andy Cohen.`,
    more: wgCss(),
  }), {
    year: y.year, find: wgFind("Find a guest in any year"),
    lede: none ? `No episode has aired in ${y.year} yet. Each night’s guests are added here the morning after.` : `${plural(y.episodes, "episode", "episodes")} and ${plural(y.guests, "guest", "guests")}, the newest first.${y.often ? ` On most often: ${esc(y.often[0])}, ${y.often[1]} nights.` : ""}`,
    months: none ? '<div class="pad card"><p><a href="/wwhl" data-track="nav">See who’s on the next WWHL</a></p></div>'
      : `<div class="wgm">${y.months.map(m => `<section class="pad card"><h2>${m[0]}</h2><ol class="wgn">${m[1].map(r => `<li><b>${r[0]}</b><span>${esc(r[1])}</span></li>`).join("")}</ol></section>`).join("")}</div>`,
    years: wgYears(x, y.year), cred: wgCred,
  }));
}

/* -------------------------------------------------------------------------- the Housewives Dictionary (Jan 1, 2027) */
/* /extras/dictionary/ is the cover: the search and the quiz (/assets/dictionary.js), the word of the day and every word in a
   list; then a page per group of letters holds each word in full, in plain HTML. src/build/extras.py's words(). */
const DI = "/extras/dictionary/";
const diCss = (x, ...f) => `<style>${x.franchises.map(([k]) => `.k-${k}{${looks.style(col(k).slice(0, 2))}}`).join("")}${neonRules(x.franchises.map(f => f[0]))}${f.map(n => assets.css(read(n)).trim()).join("")}</style>\n`;
const diTabs = (x, at) => `<nav class="chips" aria-label="By letter">${x.groups.map(g => `<a class="chip" href="${DI}${g.slug}/"${g.slug === at ? ' aria-current="page"' : ""}>${g.name}</a>`).join("")}</nav>`;
const diCred = x => `Each word names the recap, interview or story it came from. Where outlets disagree, or we couldn’t pin down the episode, the entry says so. Spellings of made-up words are the recappers’ best guess. An inside joke comes from that show’s <a href="/extras/rewatch/">rewatch guide</a>, where the spoilers are. Missing a word, or see a mistake? <a href="/about#contact">Send it in</a>.`;
function diWord(w, link) {
  const how = [w.say, w.part].filter(Boolean).join(" · "), name = link ? `<a class="shl" href="${DI}${w.page}/#${w.id}">${tx(w.word)}</a>` : tx(w.word);
  const when = w.eps.length ? epLinks(w.eps) : w.when ? tx(w.when) : "Episode not pinned down";
  return `<article class="dw card k-${w.show}"${link ? "" : ` id="${w.id}"`}><p class="k"><i class="dot" aria-hidden="true"></i>${w.short} · ${w.kind}</p><h3>${name}</h3>` +
    (how ? `<p class="say">${tx(how)}</p>` : "") + `<p class="m">${tx(w.means)}</p>` + (w.story ? `<p class="w">${tx(w.story)}</p>` : "") +
    (w.origin ? `<p class="w">${tx(w.origin[0])} <a href="${esc(w.origin[1])}" data-track="source">${esc(w.origin[2])}</a></p>` : "") +
    `<p class="k">${w.who.map(n => tx(n) + " · ").join("")}${when}</p>` +
    (w.sources.length ? `<p class="srcs">${w.sources.length > 1 ? "Sources" : "Source"}: ${w.sources.map((s, i) => { const k = w.sources.slice(0, i).filter(t => t[1] === s[1]).length; return `<a href="${esc(s[0])}" data-track="source">${esc(s[1])}${k ? ` (${k + 1})` : ""}</a>`; }).join(" · ")}</p>` : "") + "</article>";
}
function dictionary(o) {
  const x = o.dictionary, most = x.top[0][1];
  const pick = (id, label, first, rows) => `<span><label class="vh" for="${id}">${label}</label><select class="inp" id="${id}"><option value="">${first}</option>${rows.map(r => `<option value="${r[0]}">${esc(r[1])}</option>`).join("")}</select></span>`;
  return page.fill(tpl("dictionary.html"), Object.assign(shell(o.build, "dictionary", {
    slug: "extras/dictionary/", title: "The Housewives Dictionary: Every Word They Fought Over",
    desc: `${x.n} words from the Real Housewives: the ones they looked up on camera, said wrong, mixed up, invented or fought over, with who said it and when.`,
    more: diCss(x, "dictionary.css", "dictionary-cover.css"),
  }), {
    build: o.build, n: x.n, shows: x.shows, cred: diCred(x), day: diWord(x.day, true),
    find: `<form class="find" action="${DI}" role="search"><label for="dq">Find a word</label><div><input class="inp" id="dq" name="q" type="search" placeholder="Try ingredientses, or Ramona" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">` +
      pick("ds", "Show", "Every show", x.franchises) + pick("dk", "Kind of word", "Every kind of word", x.kinds.map(k => [k[0], `${k[1]} (${k[2]})`])) + '</div><noscript><p class="note">The search and the quiz need JavaScript. Every word is also in the list below.</p></noscript></form>',
    index: x.groups.map(g => `<section class="pad card"><h3><a href="${DI}${g.slug}/">${g.name}<small>${g.n} words</small></a></h3><p>${g.letters.map(l => l[1].map(w => `<a href="${DI}${g.slug}/#${w.id}">${tx(w.word)}</a>`).join(" · ")).join(" · ")}</p></section>`).join(""),
    top: x.top.map(t => `<li><a href="${DI}?q=${encodeURIComponent(t[0])}"><span>${esc(t[0])}</span><i style="width:${Math.round(100 * t[1] / most)}%"></i><b>${t[1]}<span class="vh"> words</span></b></a></li>`).join(""),
  }));
}
function dictionaryLetters(o, g) {
  const x = o.dictionary, all = g.letters.flatMap(l => l[1]), a = all[0].word, z = all[all.length - 1].word;
  return page.fill(tpl("dictionary-letters.html"), Object.assign(shell(o.build, "dictionary", {
    slug: `extras/dictionary/${g.slug}/`, title: `Housewives Dictionary ${g.name}: ${g.n} Words, Explained`,
    desc: `${g.n} Real Housewives words, from “${a}” to “${z}”: what each one means, who said it, which episode it was in and where we checked.`,
    more: diCss(x, "dictionary.css"),
  }), {
    name: g.name, lede: `${g.n} words, from “${tx(a)}” to “${tx(z)}”.`, tabs: diTabs(x, g.slug), cred: diCred(x),
    words: g.letters.map(l => `<h2><span class="g">${l[0]}</span></h2>${l[1].map(w => diWord(w)).join("")}`).join(""),
  }));
}

const PAGES = {
  "extras/index.html": hub, "extras/iconic/index.html": iconic, "extras/watch/christmas/index.html": christmas,
  "extras/trips/index.html": trips, "extras/watch/index.html": watch,
  "extras/spots/index.html": spots, "extras/watch/holidays/index.html": holidaysIndex,
  "extras/confessional/index.html": confessional, "extras/wwhl-guests/index.html": wwhlGuests, "extras/dictionary/index.html": dictionary,
};

/** Every page, by file. A page that cannot be drawn throws, and the build stops. */
function render(o) {
  if (!/^[0-9a-f]{12}$/.test(o.build || "")) throw new Error("the Extras pages were given no build ID");
  const out = {};
  for (const f of Object.keys(PAGES)) out[f] = PAGES[f](o);
  for (const f of o.franchises || []) {
    if (!/^[a-z0-9]+$/.test(f.key || "")) throw new Error(`a franchise's key must be lower-case letters and digits, not ${JSON.stringify(f.key)}: it is the page's address`);
    out[`extras/watch/${f.key}/index.html`] = franchise(o, f);
  }
  for (const y of (o.wwhl || { years: [] }).years) out[`extras/wwhl-guests/${Number(y.year)}/index.html`] = wwhlYear(o, y);
  for (const g of (o.dictionary || { groups: [] }).groups) out[`extras/dictionary/${g.slug}/index.html`] = dictionaryLetters(o, g);
  for (const h of (o.holidays || { holidays: [] }).holidays) {
    if (!h.page) continue;
    if (!/^[a-z][a-z0-9-]*$/.test(h.page)) throw new Error(`a holiday's page must be lower-case letters, digits and dashes, not ${JSON.stringify(h.page)}: it is the page's address`);
    out[`extras/watch/${h.page}/index.html`] = holidayPage(o, h);
  }
  return Object.assign(out, rewatchAll(o));
}

if (require.main === module) process.stdout.write(JSON.stringify(render(JSON.parse(fs.readFileSync(0, "utf8")))));

module.exports = { render, PAGES, NAV, SHOWS };
