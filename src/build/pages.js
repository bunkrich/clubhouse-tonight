"use strict";
/* Builds the utility pages (PLAN 8, Phase 3B): /about, /me, /widget, /developers, /premieres, the 404 page and the
   unlisted beta page /beta/slc-receipts/. Each is a template in src/pages/ filled in here, with the shared bar and footer
   (src/build/page.js) and the shared stylesheet. The words are v1's, unchanged. No browser is needed and no clock is
   read. If anything here throws, the build stops and nothing is published.

   From a shell:  node src/build/pages.js   with {"root": ..., "build": ..., "weekly": [[file, name], ...]} on stdin
                  writes the seven pages into root and prints how many it wrote.

   What only one page needs (the contact form's look, the code boxes, the timeline) is in src/pages/<name>.css and
   <name>.js and goes into that page itself, so the stylesheet every page loads stays small (check N01). It counts
   toward the page's own 12,000 bytes.

   Three of the six are public and carry the share tags and the site's script, which loads the analytics on the live
   hostname (checks N06, N07). /me, the 404 page and the beta page are noindex and load no analytics at all, as in v1
   (check N16); their head says so in a robots tag, word for word v1's. */
const fs = require("fs"), path = require("path");
const page = require("./page.js"), assets = require("./assets.js"), wpreview = require("./wpreview.js");

const DIR = path.join(__dirname, "..", "pages");
const read = n => fs.readFileSync(path.join(DIR, n), "utf8");
/** A template without the notes written for whoever edits it. */
const tpl = n => read(n).replace(/<!--[\s\S]*?-->\n?/g, "");
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const style = files => `<style>${files.map(f => assets.css(read(f))).join("").trim()}</style>`;
const script = f => assets.js(read(f)).trim();
const CARDS = "../ui/show.css";   // sections in cards: shared with the show pages and Extras, and kept off the homepage (src/build/assets.js)
const SITE = "https://clubhousetonight.com";
const SPEC = '<script type="speculationrules">{"prerender":[{"where":{"and":[{"href_matches":"/*"},{"not":{"href_matches":"/me"}},{"not":{"href_matches":"/*\\\\.*"}}]},"eagerness":"moderate"}]}</script>';
const PLUS = '<svg class="plus" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 3v12M3 9h12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

/** The <head> of a page, down to <body>. p: {build, title, robots | (slug, desc, og, ogdesc), css: [files]}
    A page with `robots` is one of the three kept out of search: no description, no canonical, no share tags, no site script. */
function head(p) {
  const open = `<!DOCTYPE html>
<html lang="en" data-build="${p.build}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
${p.robots ? `<meta name="robots" content="${p.robots}">\n` : ""}<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="${p.topl || "#f1ecff"}" media="(prefers-color-scheme: light)"><meta name="theme-color" content="${p.topd || "#08051c"}" media="(prefers-color-scheme: dark)">
<title>${esc(p.title)}</title>
`;
  const share = p.robots ? `<link rel="icon" href="/icon.svg" type="image/svg+xml">
` : `<meta name="description" content="${esc(p.desc)}">
<link rel="canonical" href="${SITE}/${p.slug}">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="icon" href="/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:site_name" content="Clubhouse Tonight">
<meta property="og:title" content="${esc(p.og)}"><meta property="og:description" content="${esc(p.ogdesc)}">
<meta property="og:url" content="${SITE}/${p.slug}"><meta property="og:image" content="${SITE}/og.jpg?v=3"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
`;
  return open + share + `<link rel="stylesheet" href="/assets/site.css?v=${p.build}">
${p.css && p.css.length ? style(p.css) + "\n" : ""}${p.robots ? "" : `<script src="/assets/site.js?v=${p.build}" defer></script>\n`}</head>`;
}

const shell = at => ({ header: page.header({ area: "tonight", at }), footer: page.footer({ at }), spec: SPEC });

function about(o) {
  return page.fill(tpl("about.html"), Object.assign(shell("/about"), {
    head: head({ build: o.build, slug: "about", title: "About & Contact · Clubhouse Tonight", og: "About Clubhouse Tonight", css: [CARDS, "about.css"],
      desc: "Clubhouse Tonight is a free, fan-made guide to what's new on Bravo each night, checked every morning against official sources. Send a schedule fix or an idea.",
      ogdesc: "About Clubhouse Tonight, a free fan-made guide to new Bravo episodes, WWHL guests and Peacock drops. Send a schedule fix or say hello." }),
    script: script("about.js"),
  }));
}

/** /widget. The code in the box is widget.js itself, every byte (PLAN 2.7.4): only the five characters HTML needs
    escaped are, and a browser hands the same text back. The build's check N23 and the parity script both compare it.
    The preview above the steps is drawn from this build's schedule.json, the widget's own feed (src/build/wpreview.js). */
function widget(o) {
  return page.fill(tpl("widget.html"), Object.assign(shell("/widget"), {
    head: head({ build: o.build, slug: "widget", title: "Bravo Schedule iPhone Widget · Clubhouse Tonight", og: "Clubhouse Tonight iPhone widget", css: [CARDS, "docs.css", "widget.css"],
      desc: "Put tonight's Bravo lineup, WWHL guests or Peacock drops on your iPhone home screen with a free widget. Setup takes two minutes.",
      ogdesc: "A free iPhone home-screen widget that shows the next new Bravo episodes or Peacock drops at a glance." }),
    code: esc(fs.readFileSync(path.join(o.root || ".", "widget.js"), "utf8")), script: script("widget.js"),
    preview: wpreview.preview(JSON.parse(fs.readFileSync(path.join(o.root || ".", "schedule.json"), "utf8"))),
  }));
}

/** /developers. o.weekly is the build's list of the weekly Markdown files that exist: [[file, name], ...]. */
function developers(o) {
  if (!o.weekly || !o.weekly.length) throw new Error("the developers page was given no weekly Markdown files to list");
  return page.fill(tpl("developers.html"), Object.assign(shell("/developers"), {
    head: head({ build: o.build, slug: "developers", title: "Free Bravo Schedule API (JSON) · Clubhouse Tonight", og: "Free Bravo schedule data · Clubhouse Tonight", css: [CARDS, "docs.css"],
      desc: "Free Bravo schedule API: JSON feed of new episodes, WWHL guests and Peacock drops, an episode archive, and weekly Markdown for subreddit mods. CORS on, no key.",
      ogdesc: "A free, CORS-enabled JSON feed of new Bravo episodes, WWHL guests and Peacock drops, plus copy-paste Markdown for Reddit weekly threads." }),
    weekly: o.weekly.map(w => `<a class="chip" href="/${esc(w[0])}" data-track="feed_click">${esc(w[1])}</a>`).join(""),
  }));
}

function me(o) {
  return page.fill(tpl("me.html"), Object.assign(shell(), {
    head: head({ build: o.build, robots: "noindex, nofollow", title: "Is this me? · Clubhouse Tonight", css: ["me.css"] }), script: script("me.js"),
  }));
}

function notFound(o) {
  return page.fill(tpl("404.html"), Object.assign(shell(), {
    head: head({ build: o.build, robots: "noindex", title: "Not found · Clubhouse Tonight", css: ["404.css"] }),
  }));
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
/** "2023-09-05" as "Sep 5, 2023". */
const longDate = iso => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(iso); if (!m) throw new Error(`the beta page has a date that is not a date: ${iso}`); return `${MONTHS[+m[2] - 1]} ${+m[3]}, ${m[1]}`; };

/** /beta/slc-receipts/. Every entry is in the built page; the ones after the first stage (the season premiere) are
    hidden until the reader picks a later one, so a page opened with JavaScript off spoils nothing. */
function beta(o) {
  const b = JSON.parse(read("beta.json")), first = b.stages[0];
  if (!first || b.stages.some(s => !s.key || !s.label || !s.through || !s.summary)) throw new Error("src/pages/beta.json: every stage needs a key, a label, a through date and a summary");
  const row = r => `<article class="card" data-date="${esc(r.date)}"${r.date > first.through ? " hidden" : ""}><p class="rowk"><time datetime="${esc(r.date)}">${longDate(r.date)}</time><span class="st">${esc(r.kind)}</span></p>` +
    `<h3>${esc(r.title)}</h3><p>${esc(r.body)}</p><details><summary>${PLUS}Check the receipt</summary><p>${esc(r.detail)}</p>` +
    `<a href="${esc(r.link)}" target="_blank" rel="noopener noreferrer">${esc(r.source)}</a></details></article>`;
  return page.fill(tpl("beta.html"), {
    head: head({ build: o.build, robots: "noindex,nofollow,noarchive", title: "The Receipts · Salt Lake City | Clubhouse Tonight", css: [CARDS, "beta.css"] }),
    body: `--mesh1:${b.colors[0]};--mesh2:${b.colors[1]};` + require("./looks.js").vars(b.show, b.colors[0], b.colors[1]),
    header: page.header({ area: "extras" }), footer: page.footer(),
    options: b.stages.map(s => `<option value="${esc(s.key)}" data-end="${esc(s.through)}" data-sum="${esc(s.summary)}">${esc(s.label)}</option>`).join(""),
    summary: esc(first.summary), timeline: b.receipts.map(row).join(""), script: script("beta.js"),
  });
}

const MON = iso => `${MONTHS[+iso.slice(5, 7) - 1]} ${+iso.slice(8)}`;
/** /premieres (D-59). o.premieres is src/build/premieres.py's model: what has a date, what doesn't yet, what already started. */
function premieres(o) {
  const m = o.premieres, src = page.sourceLink(require("../data/loader.js").data(o.root || ".").SOURCES), pill = require("../render/schedule.js").pill;
  const name = r => '<span class="nm">' + (r.slug ? `<a href="/${esc(r.slug)}" data-track="nav">${esc(r.name)}</a>` : `<b>${esc(r.name)}</b>`) + "</span>";
  const sub = r => [r.short, r.season, r.when ? `${r.when} on Bravo` : ""].filter(Boolean).map(esc).join(" · ");
  const line = r => sub(r) ? `<span class="pl">${sub(r)}</span>` : "";
  const box = (h, cls, rows, note) => rows.length ? `<section class="pad card prose"><h2>${h}</h2>${note ? `<p class="soft">${note}</p>` : ""}<ul class="kv dated pd${cls}">${rows.join("")}</ul></section>` : "";
  const next = m.dated[0], full = r => esc(r.name) + (r.season ? ` ${r.season}` : "");
  const lede = next ? `Next up: ${full(next)}, ${esc(next.date)}${next.when ? ` at ${next.when}` : ""} on Bravo${next.st === "ok" ? "" : ", per press reports"}.` : "No new season has a date right now. The ones on the way are below.";
  return page.fill(tpl("premieres.html"), Object.assign(shell("/premieres"), {
    head: head({ build: o.build, slug: "premieres", title: `Bravo Premiere Dates ${m.year}: Every New Season`, og: "Bravo premiere dates", css: [CARDS, "premieres.css"],
      desc: "When does each Bravo show come back? Every premiere date that's out, the seasons still waiting for one, and what already started. Checked every morning.",
      ogdesc: "Every Bravo premiere date that's out, and the seasons still waiting for one." }),
    updated: `<span class="st ok" data-upd="${esc(m.updated)}" role="status">✓ Updated ${MON(m.updated)}</span>`, lede,
    main: box("Dates that are out", "", m.dated.map(r => `<li><b>${longDate(r.iso)}</b><div>${name(r)}${line({ ...r, when: r.when ? r.date.slice(0, 3) + " " + r.when : "" })}${pill(r.st)}</div></li>`)) +
      box("Coming, no date yet", " w", m.waiting.map(r => `<li><div>${name(r)}${line(r)}<span class="nm">${esc(r.text)}</span>${pill(r.st)}<span class="so">${src(r.src)}</span></div></li>`), "Bravo hasn't announced a premiere date for these.") +
      box("Already started", "", m.recent.map(r => `<li><b>${longDate(r.iso)}</b><div>${name(r)}${line(r)}</div></li>`)) +
      '<section class="pad card prose"><h2>When do premieres reach Peacock?</h2><p>New Bravo episodes stream on Peacock the next morning at 6:00 AM ET, premieres included. A show\'s own page has the exact morning.</p></section>',
  }));
}

const PAGES = { "about.html": about, "me.html": me, "widget.html": widget, "developers.html": developers, "404.html": notFound, "beta/slc-receipts/index.html": beta, "premieres.html": premieres };

/** Every page, as {"<file>": text}. o: {root, build, weekly} */
function render(o) {
  const out = {};
  for (const f of Object.keys(PAGES)) out[f] = PAGES[f](o);
  return out;
}

module.exports = { render, PAGES, head };

if (require.main === module) {
  const o = JSON.parse(fs.readFileSync(0, "utf8")), pages = render(o);
  for (const f of Object.keys(pages)) {
    if (!pages[f].includes("</html>")) throw new Error(`the page ${f} could not be drawn`);
    const to = path.join(o.root || ".", f);
    fs.mkdirSync(path.dirname(to), { recursive: true });
    fs.writeFileSync(to, pages[f]);
  }
  process.stdout.write(`drew ${Object.keys(pages).length} pages\n`);
}
