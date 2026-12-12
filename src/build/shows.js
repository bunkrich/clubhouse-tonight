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
let dress = (c1, c2) => [c1, c2, ""];
const vars = (c1, c2) => looks.style(dress(c1, c2));
const attr = (name, v) => v ? ` ${name}="${esc(v)}"` : "";
/** "<b>Next new episode: tonight at 9:00 PM ET</b> on Bravo · ..." from [bold part, the rest]. */
const answer = a => (a[0] ? `<b>${esc(a[0])}</b>` : "") + esc(a[1]);
/** A time in the time colour, wherever it sits in the words: "Tonight · 9:00 PM ET", "Late Tue · airs Wed 3:30 AM ET". */
const timed = s => esc(s).replace(CLOCK, '<span class="tm">$1</span>');
/** The date rail: the weekday over the date. A night from another year carries its year. */
const rail = r => `<p class="d" data-fact="date"><b>${dow(r.date)}</b> ${md(r.date)}${r.year ? ", " + r.date.slice(0, 4) : ""}</p>`;

/** A Peacock action (DESIGN 4.2): when it lands, the one gold button on a next-up card, or the outline button in a list. */
function peacock(p) {
  if (!p) return "";
  if (p.k === "soon") return `<a class="pk" href="${esc(p.u)}" data-fact="pk" data-track="peacock">${ICO.play}Peacock · ${esc(p.when)}</a>`;
  return `<a class="pk ${p.k === "pko" ? "pko" : "live"}" href="${esc(p.u)}" data-fact="pk" data-track="peacock"${attr("aria-label", p.aria)}>${PLAY}Watch on Peacock</a>`;
}
const acts = h => h ? `<div class="acts">${h}</div>` : "";

/** A next-up card, lit in the show's two colours. Only the first is shown; src/ui/show.js rolls on to the next. */
function card(c, m) {
  const roll = c.key ? ` data-key="${esc(c.key)}" data-start="${esc(c.start)}" data-end="${esc(c.end)}" data-ans="${esc(answer(c.ans))}"` : "";
  return `<article class="next card" style="${vars(m.c1, m.c2)}" data-facts="next"${roll}${c.hidden ? " hidden" : ""}>` +
    `<p class="k"><span data-fact="label">${esc(c.label)}</span>${pill(c.st, c.stpre)}</p>` +
    (c.when ? `<p class="big" data-fact="when">${timed(c.when)}</p>` : "") +
    `<h2${c.tba ? ' class="tba"' : ""} data-fact="title">${esc(c.title)}</h2>` +
    (c.syn ? `<p data-fact="syn">${esc(c.syn)}</p>` : "") + (c.note ? `<p data-fact="note">${esc(c.note)}</p>` : "") +
    (c.meta ? `<p class="meta" data-fact="meta">${esc(c.meta)}</p>` : "") + acts(peacock(c.pk)) + "</article>";
}

/** One row of a list: the date in its rail, then the time, the title, and what goes with it. */
function row(r) {
  const roll = (r.key ? ` data-key="${esc(r.key)}"` : "") + attr("data-end", r.end) + (r.hidden ? " hidden" : "");
  const when = r.when ? `<p class="when"><span data-fact="time">${timed(r.when)}</span>${pill(r.st)}</p>` : r.st ? `<p class="when">${pill(r.st)}</p>` : "";
  return `<div class="ep dr" data-facts="ep"${roll}>${rail(r)}<div>${when}<h3${r.tba ? ' class="tba"' : ""} data-fact="title">${esc(r.title)}</h3>` +
    (r.syn ? `<p data-fact="syn">${esc(r.syn)}</p>` : "") + (r.meta ? `<p class="meta" data-fact="meta">${esc(r.meta)}</p>` : "") +
    acts((r.already ? '<span class="nolink" data-fact="already">Already on Peacock</span>' : "") + peacock(r.pk)) + "</div></div>";
}

const qa = list => list.length ? `<section class="pad card" data-facts="answers"><h2 data-fact="h2">Quick Answers</h2>` +
  list.map(x => `<details class="qa" data-facts="qa"><summary><span data-fact="q">${esc(x[0])}</span>${PLUS}</summary><p data-fact="a">${esc(x[1])}</p></details>`).join("") + "</section>" : "";
/** The other shows' pages. data-nosnippet keeps a row of links out of search snippets (check N22). */
const more = (title, nav) => `<section class="more" data-nosnippet data-facts="more"><h2 class="sec">${title}</h2><div class="chips">` +
  nav.map(n => `<a class="chip" href="/${esc(n[0])}" data-fact="show" data-track="show_page_nav"><i class="dot" style="${vars(n[2], n[3])}" aria-hidden="true"></i>${esc(n[1])}</a>`).join("") +
  `</div><p><a class="btn" href="/" data-track="nav">Tonight's full Bravo lineup</a></p></section>`;
const updated = m => `<span class="st ok" data-fact="updated">✓ Updated ${md(m.updated)}</span>`;
const head = (m, build) => ({
  build, slug: m.slug, title: esc(m.title), desc: esc(m.desc), og: esc(m.og),
  ld: m.ld.map(b => `<script type="application/ld+json">${b}</script>`).join("\n"),
  header: page.header({ area: "tonight", page: m.slug === "holiday-schedule" ? "holiday" : m.slug }), footer: page.footer(), updated: updated(m), answer: answer(m.ans),
});

/** A show's page, or the WWHL page. */
function show(m, o, srcA) {
  const section = s => {
    const open = `<section class="pad card${s.roll ? " roll" : ""}${s.t === "list" || s.t === "prem" ? "" : " prose"}" data-facts="${s.id || s.t}"><h2 data-fact="h2">${esc(s.h2)}</h2>`;
    if (s.t === "list") return open + s.rows.map(row).join("") +
      (s.more ? `<details class="drawer"><summary><span data-fact="more">${esc(s.more.label)}</span>${PLUS}</summary>${s.more.rows.map(row).join("")}</details>` : "") +
      (s.gap ? `<p class="note gap"><span data-fact="gap">${esc(s.gap[0])}</span> <a href="${esc(s.gap[2])}" data-fact="gaplink">${esc(s.gap[1])}</a>.</p>` : "") + "</section>";
    if (s.t === "prem") return open + `<p class="lead"><b data-fact="date">${esc(s.date)}</b>${s.when ? ` · <span data-fact="when">${esc(s.when)}</span>` : ""}</p>` +
      (s.items.length ? `<ul class="kv dated">${s.items.map(x => `<li data-facts="item"><b data-fact="k">${esc(x[0])}</b><span data-fact="v">${esc(x[1])}</span></li>`).join("")}</ul>` : "") + "</section>";
    if (s.t === "radar") return open + `<p><b data-fact="title">${esc(s.title)}</b>: <span data-fact="text">${esc(s.text)}</span> ${pill(s.st)}</p><p class="note">${srcA(s.src)}</p></section>`;
    if (s.t === "cast") return open + `<p data-fact="text">${esc(s.text)}</p><p class="note">From <a href="${esc(s.src)}" data-fact="src@" data-track="source">Bravo's official cast announcement</a>.</p></section>`;
    if (s.t === "extras") return open + s.items.map(x => `<div data-facts="item"><p><b data-fact="title">${esc(x.title)}</b>: <span data-fact="text">${esc(x.text)}</span></p>${x.note ? `<p class="soft" data-fact="note">${esc(x.note)}</p>` : ""}</div>`).join("") + "</section>";
    if (s.t === "off") return open + s.items.map(x => `<p data-fact="text">${esc(x)}</p>`).join("") + "</section>";
    throw new Error(`the ${m.slug} page has a section of a kind this builder does not know: ${s.t}`);
  };
  const main = m.cards.map(c => card(c, m)).join("") + m.sections.filter(s => !s.side).map(section).join("");
  return page.fill(o.templates.show, Object.assign(head(m, o.build), {
    show: esc(m.show), body: `--mesh1:${dress(m.c1, m.c2)[0]};--mesh2:${dress(m.c1, m.c2)[1]};${vars(m.c1, m.c2)}`,
    top: `<div class="showtop"><span class="badge lg${m.code.length > 3 ? " b4" : ""}" aria-hidden="true">${esc(m.code)}</span><div><h1 class="title" data-fact="h1">${esc(m.show)}</h1>` +
      (m.name !== m.show ? `<p class="full" data-fact="full">${esc(m.name)}</p>` : "") + "</div></div>",
    notes: (m.slot ? `<p class="note" data-fact="slot">${esc(m.slot)}</p>` : "") +
      (m.skip || m.hol ? `<p class="note">${m.skip ? `<span data-fact="skip">${esc(m.skip)}</span> ` : ""}${m.hol ? `<a href="/holiday-schedule" data-fact="hol">Christmas &amp; New Year's schedule</a>` : ""}</p>` : ""),
    main: main || `<section class="pad card prose"><p data-fact="none">No new episodes on the schedule right now.</p></section>`,
    side: m.sections.filter(s => s.side).map(section).join("") + qa(m.qa) + more("More Bravo Schedules", m.nav),
  }));
}

/** /holiday-schedule: one card a night, in the holiday colours. */
function holiday(m, o, srcA) {
  const chip = (n, track) => `<a class="shl" href="/${esc(n[0])}" style="${vars(n[2], n[3])}" data-fact="show" data-track="${track}"><i class="dot" aria-hidden="true"></i>${esc(n[1])}</a>`;
  const hol = h => h ? ` <span class="st hol" data-fact="hol">${esc(h)}</span>` : "";
  const day = c => c.t === "wait"
    ? `<section class="pad card" data-facts="wait"><h2>Not listed yet <span class="soft">· <span data-fact="span">${esc(c.span)}</span></span></h2>` +
      c.rows.map(w => `<div class="ep hrow" id="${w.id}" data-facts="night" data-date="${w.id}"><p class="hs"><b data-fact="date">${esc(w.date)}</b>${hol(w.hol)}</p><p class="hw" data-fact="what">` +
        (w.slots.length ? "Usual: " + w.slots.map(s => `<a class="shl" href="/${esc(s[0][0])}" style="${vars(s[0][2], s[0][3])}" data-track="show_link">${esc(s[0][1])}</a> ${esc(s[1])}`).join(" · ") : "No regular shows") + "</p></div>").join("") + "</section>"
    : `<article class="pad card" id="${c.id}" data-facts="day" data-date="${c.id}"><h2><span data-fact="date">${esc(c.date)}</span>${hol(c.hol)}</h2>` +
      (c.none ? `<p class="ep" data-fact="none">${esc(c.none)}</p>` : "") +
      c.rows.map(r => `<div class="ep hrow ${r.state}" data-facts="line"><p class="hs">${chip(r.show, "show_link")}</p><p class="hw"><span data-fact="what">${answer(r.what)}</span> ${pill(r.st)}</p></div>`).join("") + "</article>";
  const last = m.last.length ? `<section class="pad card prose" data-facts="last"><h2 data-fact="h2">Last Year, for Reference</h2><ul>` +
    m.last.map(x => `<li data-facts="ly"><span data-fact="text">${esc(x[0])}</span> ${srcA(x[1])}</li>`).join("") + `</ul><p class="note" data-fact="note">${esc(m.last_note)}</p></section>` : "";
  return page.fill(o.templates.holiday, Object.assign(head(m, o.build), {
    h1: esc(m.h1), slot: esc(m.slot), main: m.days.map(day).join(""), side: qa(m.qa) + last + more("Show Schedules", m.nav),
  }));
}

/** Every page, as {"<slug>.html": text}. o: {root, build, models} */
function render(o) {
  const all = loader.data(o.root);
  dress = looks.byPair(all.SHOWS);
  const tpl = n => fs.readFileSync(path.join(__dirname, "..", "pages", n), "utf8");
  const ctx = { build: o.build, templates: { show: tpl("show.html"), holiday: tpl("holiday.html") } };
  const srcA = page.sourceLink(all.SOURCES);
  const out = {};
  for (const m of o.models) out[m.slug + ".html"] = m.kind === "holiday" ? holiday(m, ctx, srcA) : show(m, ctx, srcA);
  return out;
}

module.exports = { render };

if (require.main === module) {
  const o = JSON.parse(fs.readFileSync(0, "utf8")), pages = render(o);
  for (const f of Object.keys(pages)) {
    if (!/^[a-z0-9-]+\.html$/.test(f) || !pages[f].includes("</html>")) throw new Error(`the page ${f} could not be drawn`);
    fs.writeFileSync(path.join(o.root || ".", f), pages[f]);
  }
  process.stdout.write(`drew ${Object.keys(pages).length} pages\n`);
}
