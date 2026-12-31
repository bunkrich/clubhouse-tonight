"use strict";
/* Builds the show pages, /wwhl and /holiday-schedule (PLAN 8, Phase 3A): src/pages/show.html and src/pages/holiday.html
   filled in from the models showpages.py and holiday.py work out. The facts are theirs (v1's rules, unchanged); the
   markup is made here, in the look DESIGN.md section 4.7 sets. No browser is needed and no clock is read: a model
   already says everything the page shows. If anything here throws, the build stops and nothing is published.

   From a shell:  node src/build/shows.js   with {"root": ..., "build": ..., "models": [...]} on stdin
                  writes <slug>.html for each model into root and prints how many it wrote.

   What a page shows later in the day (the next-up card rolling on once an episode has aired) is the browser's job:
   src/ui/show.js, the same rules v1's show pages ran.

   Every fact carries data-fact, inside a data-facts record: the parity script and the build's checks read those. */
const fs = require("fs"), path = require("path");
const R = require("../render/schedule.js"), page = require("./page.js");
const loader = require("../data/loader.js"), looks = require("./looks.js");
const { esc, md, dow, pill, PLAY, ICO } = R;

const PLUS = '<svg class="plus" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 3v12M3 9h12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
const CLOCK = /((?:1[0-2]|[1-9]):[0-5]\d [AP]M ET)/;
/* A model hands over a show's everyday pair (showpages.py, v1's rules). looks.js finds the show and adds its neon colour (D-30). */
let dress = (c1, c2) => [c1, c2, ""], icons = {};
const vars = (c1, c2) => looks.style(dress(c1, c2));
const attr = (name, v) => v ? ` ${name}="${esc(v)}"` : "";
/** "<b>Next new episode: tonight at 9:00 PM ET</b> on Bravo · ..." from [bold part, the rest]. */
const answer = a => (a[0] ? `<b>${esc(a[0])}</b>` : "") + esc(a[1]);
/** A time in the time colour, wherever it sits in the words: "Tonight · 9:00 PM ET", "Late night · airs Wed 3:30 AM ET".
    A late-night airing reads "Late night · airs ..." (Afterglow step 6, the plan's WWHL rule): the date rail beside it
    already names the night, so v1's "Late Tue" says it twice. Parity reads both wordings as one (say() in page_facts.py). */
const timed = s => esc(String(s).replace(/^Late [A-Z][a-z]{2} · airs /, "Late night · airs ")).replace(CLOCK, '<span class="tm">$1</span>');
/** A title that starts with its episode number ("S7 E14 · Roast Redux") wears the number as a season pill after the
    words (Afterglow step 6, as the show rows do). The words are unchanged: the " · " is kept for readers and parity. */
const SE = /^((?:S\d+ )?E\d+) · (.+)$/;
const titled = t => { const m = SE.exec(t); return m ? `<span class="spl">${esc(m[1])}</span><span class="sr"> · </span><span>${esc(m[2])}</span>` : esc(t); };
/** The date tile on a next-up card, drawn by CSS from three attributes, so it adds no words: the card's own "when"
    line says the date in full. A card without a date (nothing listed yet) has no tile. */
const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const tile = iso => /^\d{4}-\d\d-\d\d/.test(iso || "") ? `<i class="dt" aria-hidden="true" data-w="${dow(iso.slice(0, 10))}" data-m="${MON[+iso.slice(5, 7) - 1]}"><b data-d="${+iso.slice(8, 10)}"></b></i>` : "";
/** WWHL's episode number in the same pill as a season's ("Episode 203 · on Peacock ..."). The words are unchanged (D-42). */
const epPill = s => { const m = /^(Episode \d+)(?: · (.+))?$/.exec(s); return m ? `<span class="spl">${m[1]}</span>` + (m[2] ? `<span class="sr"> · </span><span>${esc(m[2])}</span>` : "") : esc(s); };
/** The card's "when" line: with a tile beside it, the date part is said for readers but not drawn twice, and what is
    left starts with a capital: "Late night · airs Mon 3:00 AM ET" (the plan's WWHL rule), "Time TBA". Parity reads
    v1's "late night, airs" and "time TBA" as the same words (say() in page_facts.py). */
const whenOn = (w, t) => {
  const i = w.indexOf(" · ");
  if (!t || !/^[A-Z][a-z]{2}, [A-Z][a-z]{2} \d{1,2} · /.test(w)) return timed(w);   // "Tonight · 9:00 PM ET" keeps its word
  const rest = w.slice(i + 3).replace(/^late night, airs /, "Late night · airs ").replace(/^time TBA$/, "Time TBA");
  return `<span class="sr">${esc(w.slice(0, i + 3))}</span>${timed(rest)}`;
};
/** The date rail: the weekday over the date. A night from another year carries its year. */
const rail = r => `<p class="d" data-fact="date"><b>${dow(r.date)}</b> ${md(r.date)}${r.year ? ", " + r.date.slice(0, 4) : ""}</p>`;

/** A Peacock action (DESIGN 4.2): when it lands, the one gold button on a next-up card, or the outline button in a list. */
function peacock(p) {
  if (!p) return "";
  if (p.k === "soon") return `<a class="pk" href="${esc(p.u)}" data-fact="pk" data-track="peacock">Peacock · ${esc(p.when)}</a>`;   // the play triangle is Watch's alone (D-34)
  return `<a class="pk ${p.k === "pko" ? "pko" : "live"}" href="${esc(p.u)}" data-fact="pk" data-track="peacock"${attr("aria-label", p.aria)}>${PLAY}Watch on Peacock</a>`;
}
const acts = h => h ? `<div class="acts">${h}</div>` : "";

/** A next-up card, lit in the show's two colours. Only the first is shown; src/ui/show.js rolls on to the next.
    On /wwhl the guests come before the time (gf, guest first): who is on is what people open that page for (D-42). */
function card(c, m) {
  /* data-day: when the card's TV night is over (6:00 AM ET), so an episode that has just aired stays on the card until then;
     data-drop: when its "Peacock · Thu 6 AM" turns into Watch on Peacock. src/ui/show.js reads both. */
  const roll = c.key ? ` data-key="${esc(c.key)}" data-start="${esc(c.start)}" data-end="${esc(c.end)}"${attr("data-day", c.day)}${attr("data-drop", c.drop)} data-ans="${esc(answer(c.ans))}"` : "";
  const t = c.when ? tile(c.key || c.start) : "", gf = m.slug === "wwhl";
  const when = c.when ? `<p class="big" data-fact="when">${whenOn(c.when, t)}</p>` : "", title = `<h2${c.tba ? ' class="tba"' : ""} data-fact="title">${titled(c.title)}</h2>`;
  return `<article class="next card${gf ? " gf" : ""}" style="${vars(m.c1, m.c2)}" data-facts="next"${roll}${c.hidden ? " hidden" : ""}>` +
    `<div class="nt${t ? "" : " nd"}">${t}<div><p class="k"><span data-fact="label">${esc(c.label)}</span>${pill(c.st, c.stpre)}</p>` +
    (gf ? title + when : when + title) + "</div></div>" +
    (c.syn ? `<p data-fact="syn">${esc(c.syn)}</p>` : "") + (c.note ? `<p data-fact="note">${esc(c.note)}</p>` : "") +
    (c.meta ? `<p class="meta" data-fact="meta">${gf ? epPill(c.meta) : esc(c.meta)}</p>` : "") + acts(peacock(c.pk)) + "</article>";
}

/** One row of a list: the date in its rail, then the time, the title, and what goes with it. gf: /wwhl's guests come first. */
function row(r, gf) {
  const roll = (r.key ? ` data-key="${esc(r.key)}"` : "") + attr("data-end", r.end) + (r.hidden ? " hidden" : "");
  const when = r.when ? `<p class="when"><span data-fact="time">${timed(r.when)}</span>${pill(r.st)}</p>` : r.st ? `<p class="when">${pill(r.st)}</p>` : "";
  const title = `<h3${r.tba ? ' class="tba"' : ""} data-fact="title">${titled(r.title)}</h3>`, pk = (r.already ? '<span class="nolink" data-fact="already">Already on Peacock</span>' : "") + peacock(r.pk);
  const start = `<div class="ep dr${r.tba ? " un" : ""}${gf ? " gf" : ""}" data-facts="ep"${roll}>`;
  if (gf) return start + rail(r) + `<div class="bd">` + title + when + (r.syn ? `<p data-fact="syn">${esc(r.syn)}</p>` : "") +
    (r.meta || pk || r.drop ? `<div class="ft"><span${r.meta ? ' data-fact="meta"' : ""}>${r.meta ? epPill(r.meta) : ""}</span>${r.drop && !pk ? `<span class="nolink" data-fact="drop">${esc(r.drop)}</span>` : ""}${acts(pk)}</div>` : "") + "</div></div>";
  /* The title leads, so moving by heading lands before the date and the time, not after them (audit A11Y-23). Each part
     has its own grid area in showpage.css (.d, .when, h3, .acts), so the tile looks exactly as before. */
  return start + title + rail(r) + `<div class="bd">` + when +
    (r.syn ? `<p data-fact="syn">${esc(r.syn)}</p>` : "") + (r.meta ? `<p class="meta" data-fact="meta">${esc(r.meta)}</p>` : "") +
    acts(pk) + "</div></div>";
}

/** Quick Answers. A show page puts the heading outside the card (Afterglow step 6, out = true); the holiday page keeps it inside. */
const qa = (list, out) => list.length ? (out ? `<section class="blk" data-facts="answers"><h2 class="sh" data-fact="h2">Quick Answers</h2><div class="pad card">` : `<section class="pad card" data-facts="answers"><h2 data-fact="h2">Quick Answers</h2>`) +
  list.map(x => `<details class="qa" data-facts="qa"><summary><span data-fact="q">${esc(x[0])}</span>${PLUS}</summary><p data-fact="a">${esc(x[1])}</p></details>`).join("") + (out ? "</div>" : "") + "</section>" : "";
/* The band behind a show page's top (Afterglow step 6): the show's colour, and its icon scattered in faint white.
   The icon is drawn once (a symbol) and used seven times; showpage.css places, sizes and turns each one. */
const band = name => `<div class="band" aria-hidden="true"><svg class="spr"><symbol id="pi" viewBox="0 0 24 24"><path d="${looks.icon(name)}"/></symbol></svg>` +
  '<svg><use href="#pi"/></svg>'.repeat(7) + "</div>";
/** The other shows' pages, in the homepage's show chips: the icon and the colour on the edge. The icons are drawn once, here,
    and used by name. data-nosnippet keeps a row of links out of search snippets (check N22). The chips follow the week's
    airing order, which reshuffles daily, so data-indexnow="skip" keeps them out of the page's fingerprint: a page's
    sitemap date and its IndexNow ping move only when what it says changed (scripts/indexnow.py; audit SEO-04). */
const iconOf = n => icons[n[1]] || "tv";
const more = (title, nav) => `<section class="more" data-nosnippet data-indexnow="skip" data-facts="more"><svg class="spr" aria-hidden="true">${[...new Set(nav.map(iconOf))].map(i => `<symbol id="i-${i}" viewBox="0 0 24 24"><path d="${looks.icon(i)}"/></symbol>`).join("")}</svg><h2 class="sec">${title}</h2><div class="chips">` +
  nav.map(n => `<a class="chip" href="/${esc(n[0])}" data-fact="show" data-track="show_page_nav" style="${vars(n[2], n[3])}"><svg aria-hidden="true"><use href="#i-${iconOf(n)}"/></svg>${esc(n[1])}</a>`).join("") +
  `</div><p><a class="btn" href="/" data-track="nav">Tonight's full Bravo lineup</a> <a class="btn" href="/premieres" data-track="nav">All premiere dates</a></p></section>`;
const updated = m => `<span class="st ok" data-fact="updated" data-upd="${esc(m.updated)}" role="status">✓ Updated ${md(m.updated)}</span>`;
/** The colour of the very top of a page (--top in showpage.css), for its theme-color tags: the page colour with this much of the
    show's colour in it. A browser mixes it the same way (color-mix in srgb); tests/test_show_tiles.py holds the two together. */
const TOP = { light: ["#f1ecff", .22], dark: ["#08051c", .32] };
const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
const mix = (c, [bg, p]) => "#" + hex(c).map((v, i) => Math.round(v * p + hex(bg)[i] * (1 - p)).toString(16).padStart(2, "0")).join("");
/* own: a show's own [light, dark] percents ("band" in looks.json); the page gets them as --bl and --bk */
const tops = (c, own) => ({ topl: mix(c[0], [TOP.light[0], own ? own[0] / 100 : TOP.light[1]]), topd: mix(c[2] || c[0], [TOP.dark[0], own ? own[1] / 100 : TOP.dark[1]]) });
/** A JSON-LD block, safe inside <script>: every "<" becomes \u003c (as home.js and extras.js do), so a synopsis or a guest
    name holding "</script>" or "<!--" can never end the block early or swallow the page. In JSON a "<", a U+2028 and a
    U+2029 can only sit inside a string, where the escape reads back as the same character. */
const ldScript = b => `<script type="application/ld+json">${String(b).replace(/</g, "\\u003c").replace(/\u2028/g, "\\u2028").replace(/\u2029/g, "\\u2029")}</script>`;
const head = (m, build) => ({
  build, slug: m.slug, title: esc(m.title), desc: esc(m.desc), og: esc(m.og),
  ld: m.ld.map(ldScript).join("\n"),
  header: page.header({ area: "tonight", page: m.slug === "holiday-schedule" ? "holiday" : m.slug }), footer: page.footer({ at: "/" + m.slug }), updated: updated(m), answer: answer(m.ans),
});

/** A show's page, or the WWHL page. */
function show(m, o, srcA) {
  /* Afterglow step 6: a section's heading is plain text outside its card, lined up with the text inside the cards. A list
     is one tile per episode (the same tile in Coming Up and in the season so far); any other section is one card. */
  const section = s => {
    const head = `<section class="blk${s.roll ? " roll" : ""}" data-facts="${s.id || s.t}"><h2 class="sh" data-fact="h2">${esc(s.h2)}</h2>`;
    const open = head + `<div class="pad card${s.t === "prem" ? "" : " prose"}">`;
    const tile = r => row(r, m.slug === "wwhl");
    if (s.t === "list") return head + s.rows.map(tile).join("") +
      (s.more ? `<details class="drawer"><summary><span data-fact="more">${esc(s.more.label)}</span>${PLUS}</summary><div class="dw">${s.more.rows.map(tile).join("")}</div></details>` : "") +
      (s.gap ? `<p class="note gap"><span data-fact="gap">${esc(s.gap[0])}</span> <a href="${esc(s.gap[2])}" data-fact="gaplink">${esc(s.gap[1])}</a>.</p>` : "") + "</section>";
    if (s.t === "prem") return open + `<p class="lead"><b data-fact="date">${esc(s.date)}</b>${s.when ? ` · <span data-fact="when">${esc(s.when)}</span>` : ""}</p>` +
      (s.items.length ? `<ul class="kv dated">${s.items.map(x => `<li data-facts="item"><b data-fact="k">${esc(x[0])}</b><span data-fact="v">${esc(x[1])}</span></li>`).join("")}</ul>` : "") + "</div></section>";
    if (s.t === "radar") return open + `<p><b data-fact="title">${esc(s.title)}</b>: <span data-fact="text">${esc(s.text)}</span> ${pill(s.st)}</p><p class="note">${srcA(s.src)}</p></div></section>`;
    /* a season with no date yet: one line per thing known, each with its date, its tag and its source */
    if (s.t === "news") return open + s.items.map(x => `<div data-facts="item"><p>${x.date ? `<b data-fact="date">${esc(x.date)}</b>: ` : ""}<span data-fact="text">${esc(x.text)}</span> ${pill(x.st)}</p><p class="note">${srcA(x.src)}</p></div>`).join("") + "</div></section>";
    /* where the next season stands (src/build/next_season.py): five steps, the newest report, then our guess in a dashed box
       of its own, so it never looks like a date from Bravo */
    if (s.t === "next") return open + (s.ended ? "" : `<ol class="steps">${s.steps.map(x => `<li${x[1] ? ' class="on"' : ""}><span data-fact="step">${esc(x[0])}</span>${x[1] ? '<span class="sr"> (done)</span>' : ""}</li>`).join("")}</ol>`) +
      (s.news ? `<p><b data-fact="date">${esc(s.news.date)}</b>: <span data-fact="text">${esc(s.news.text)}</span> ${pill(s.news.st)}</p><p class="note">${srcA(s.news.src)}</p>` : "") +
      (s.none ? `<p data-fact="text">${esc(s.none)}</p>` : "") +
      (s.guess ? `<div class="guess"><p><span class="st" data-fact="label">Our guess</span></p><p class="gw" data-fact="guess">${esc(s.guess.when)}</p><p class="note" data-fact="why">${esc(s.guess.why)} That is a pattern, not a date from Bravo.</p></div>` : "") +
      (s.checked ? `<p class="note">Last checked <span data-fact="checked">${md(s.checked)}</span></p>` : "") + "</div></section>";
    if (s.t === "past") return head + `<div class="pad card"><ul class="kv dated">${s.items.map(x => `<li data-facts="item"><b data-fact="k">${esc(x[0])}</b><span data-fact="v">${esc(x[1])}</span></li>`).join("")}</ul></div></section>`;
    if (s.t === "cast") return open + `<p data-fact="text">${esc(s.text)}</p><p class="note">From <a href="${esc(s.src)}" data-fact="src@" data-track="source">Bravo's official cast announcement</a>.</p></div></section>`;
    if (s.t === "extras") return open + s.items.map(x => `<div data-facts="item"><p><b data-fact="title">${esc(x.title)}</b>: <span data-fact="text">${esc(x.text)}</span></p>${x.note ? `<p class="soft" data-fact="note">${esc(x.note)}</p>` : ""}</div>`).join("") + "</div></section>";
    /* WWHL only: the search of the guest archive (/extras/wwhl-guests/, Dec 30, 2026). A plain GET form, so it works before any script */
    if (s.t === "find") return open + `<form class="find" action="/extras/wwhl-guests/" role="search"><label for="wq">Search every guest since 2009</label><div><input class="inp" id="wq" name="q" type="search" placeholder="Try Kandi Burruss" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="search" required><button class="btn p">Search</button></div></form>` +
      `<p><a href="/extras/wwhl-guests/" data-track="nav">See the guests by year</a></p></div></section>`;
    if (s.t === "off") return open + s.items.map(x => `<p data-fact="text">${esc(x)}</p>`).join("") + "</div></section>";
    throw new Error(`the ${m.slug} page has a section of a kind this builder does not know: ${s.t}`);
  };
  const main = m.cards.map(c => card(c, m)).join("") + m.sections.filter(s => !s.side).map(section).join("");
  const own = looks.look(m.show).band;
  return page.fill(o.templates.show, Object.assign(head(m, o.build), tops(dress(m.c1, m.c2), own), {
    show: esc(m.show), body: `--mesh1:${dress(m.c1, m.c2)[0]};--mesh2:${dress(m.c1, m.c2)[1]};${vars(m.c1, m.c2)}${own ? `;--bl:${own[0]}%;--bk:${own[1]}%` : ""}`, band: band(icons[m.show] || "tv"),
    top: `<div class="hero">${m.name !== m.show ? `<h1 class="title"><span data-fact="h1">${esc(m.show)}</span> <span class="full" data-fact="full">${esc(m.name)}</span></h1>` : `<h1 class="title" data-fact="h1">${esc(m.show)}</h1>`}</div>`,
    /* WWHL only: the break it is on, or goes on this week, with where that is from (audit, Dec 23, 2026) */
    notes: (m.brk ? `<p class="note brk" data-facts="break"><b data-fact="when">${m.brk.on ? "On a break" : "Break coming up"}, ${esc(m.brk.span)}.</b> <span data-fact="text">${esc(m.brk.text)}</span> ${pill(m.brk.st)}${srcA(m.brk.src)}</p>` : "") +
      (m.slot ? `<p class="note" data-fact="slot">${esc(m.slot)}</p>` : "") +
      (m.skip || m.hol ? `<p class="note">${m.skip ? `<span data-fact="skip">${esc(m.skip)}</span> ` : ""}${m.hol ? `<a href="/holiday-schedule" data-fact="hol">Christmas &amp; New Year's schedule</a>` : ""}</p>` : "") +
      /* the franchise's Watch guide, when it has one (audit SEO-08): a plain note link, like the holiday one */
      (m.guide ? `<p class="note">New to ${esc(m.guide[0])}? <a href="${esc(m.guide[1])}" data-fact="guide" data-track="nav">Where to start</a></p>` : ""),
    main: main || `<section class="blk"><div class="pad card prose"><p data-fact="none">No new episodes on the schedule right now.</p></div></section>`,
    side: m.sections.filter(s => s.side).map(section).join("") + qa(m.qa, true) + more("More Bravo Schedules", m.nav),
  }));
}

/** /holiday-schedule: one card a night, in the holiday colours. Since the polish pass (D-40) its top is the show pages'
    open top: a festive red band with a tree drawn in it, and the title with no badge. */
function holiday(m, o, srcA) {
  const chip = (n, track) => `<a class="shl" href="/${esc(n[0])}" style="${vars(n[2], n[3])}" data-fact="show" data-track="${track}"><i class="dot" aria-hidden="true"></i>${esc(n[1])}</a>`;
  const hol = h => h ? ` <span class="st hol" data-fact="hol">${esc(h)}</span>` : "";
  const day = c => c.t === "wait"
    ? `<section class="pad card" data-facts="wait"><h2>Not listed yet${c.span ? ` <span class="soft">· <span data-fact="span">${esc(c.span)}</span></span>` : ""}</h2>` +
      c.rows.map(w => `<div class="ep hrow" id="${w.id}" data-facts="night" data-date="${w.id}"><p class="hs"><b data-fact="date">${esc(w.date)}</b>${hol(w.hol)}</p><p class="hw" data-fact="what">` +
        (w.slots.length ? "Usual: " + w.slots.map(s => `<a class="shl" href="/${esc(s[0][0])}" style="${vars(s[0][2], s[0][3])}" data-track="show_link">${esc(s[0][1])}</a> ${esc(s[1])}`).join(" · ") : "No regular shows") + "</p></div>").join("") + "</section>"
    : `<article class="pad card" id="${c.id}" data-facts="day" data-date="${c.id}"><h2><span data-fact="date">${esc(c.date)}</span>${hol(c.hol)}</h2>` +
      (c.none ? `<p class="ep" data-fact="none">${esc(c.none)}</p>` : "") +
      c.rows.map(r => `<div class="ep hrow ${r.state}" data-facts="line"><p class="hs">${chip(r.show, "show_link")}</p><p class="hw"><span data-fact="what">${answer(r.what)}</span> ${pill(r.st)}</p></div>`).join("") + "</article>";
  const last = m.last.length ? `<section class="pad card prose" data-facts="last"><h2 data-fact="h2">Last Year, for Reference</h2><ul>` +
    m.last.map(x => `<li data-facts="ly"><span data-fact="text">${esc(x[0])}</span> ${srcA(x[1])}</li>`).join("") + `</ul><p class="note" data-fact="note">${esc(m.last_note)}</p></section>` : "";
  return page.fill(o.templates.holiday, Object.assign(head(m, o.build), tops(/--c1:(#[0-9a-f]{6})/.exec(o.templates.holiday).slice(1)), {
    band: band("tree"), h1: esc(m.h1), slot: esc(m.slot), main: m.days.map(day).join(""), side: qa(m.qa) + last + more("Show Schedules", m.nav),
  }));
}

/** Every page, as {"<slug>.html": text}. o: {root, build, models} */
function render(o) {
  const all = loader.data(o.root);
  dress = looks.byPair(all.SHOWS);
  icons = Object.fromEntries(Object.entries(looks.shows(all.SHOWS)).map(([n, r]) => [n, r[3]]));   // each show's icon name, for its page's band
  const tpl = n => fs.readFileSync(path.join(__dirname, "..", "pages", n), "utf8");
  const ctx = { build: o.build, templates: { show: tpl("show.html"), holiday: tpl("holiday.html") } };
  const srcA = page.sourceLink(all.SOURCES);
  const out = {};
  for (const m of o.models) out[m.slug + ".html"] = m.kind === "holiday" ? holiday(m, ctx, srcA) : show(m, ctx, srcA);
  return out;
}

module.exports = { render, band, tops };

if (require.main === module) {
  const o = JSON.parse(fs.readFileSync(0, "utf8")), pages = render(o);
  for (const f of Object.keys(pages)) {
    if (!/^[a-z0-9-]+\.html$/.test(f) || !pages[f].includes("</html>")) throw new Error(`the page ${f} could not be drawn`);
    fs.writeFileSync(path.join(o.root || ".", f), pages[f]);
  }
  process.stdout.write(`drew ${Object.keys(pages).length} pages\n`);
}
