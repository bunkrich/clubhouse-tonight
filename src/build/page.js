"use strict";
/* The parts every v2 page shares: the bar at the top and the footer (DESIGN 4.1). Build-time only; the browser never loads this.
   Phase 2 uses it for the homepage. Each later phase's pages take the same functions. */

/* The site's links (Afterglow step 4, D-32). One list, two looks: on a phone it is the tab bar that floats at the bottom
   (the five marked true; the stylesheet draws their icons, by their place in this list), on a wide screen it is the row
   of links in the bar (all but Tonight: the mark is the way home).
   [label, address, the area or page it stands for, true for a phone tab]. A jump down the homepage is "#week" on the
   homepage itself. Change the order here and the icons in src/ui/kit.css (.tabs a:nth-child) move with it. */
const TABS = [
  ["Tonight", "/", "tonight", true],
  ["<span><i>This </i>week</span>", "/#week", "", true],
  ["Coming up", "/#coming", "", true],
  ["WWHL", "/wwhl", "wwhl"], ["Holidays", "/holiday-schedule", "holiday"],
  ["Extras", "/extras/", "extras", true],
  ["More", "#menu", "", true],
];
const here = (href, home) => home && href.startsWith("/#") ? href.slice(1) : href;

/** The sticky bar: the mark, "Clubhouse Tonight", the site's links and, on the homepage, the Bravo / Peacock switch.
    o: {area: "tonight" | "extras", page: "wwhl" | "holiday" on those two pages, home: true on the homepage,
        end: HTML for the bar's right end (the homepage's switch), wide: true for the full-width pages}
    An Extras page has a small button at the bar's right end that names the Extras page you are on and opens a menu of them
    all (D-42): menu: [[label, address, true on the page itself], ...]. It is the browser's own popover (popovertarget), so
    it needs no script: Esc, a tap outside and a second tap on the button all close it. src/ui/extras.css has its look, and
    draws the list as plain links in a browser with no popover.
    More is a real link to the footer's links (#menu); the shared script lifts them into a sheet (src/ui/site.js). */
function header(o) {
  const at = (o.menu || []).find(j => j[2]);
  const menu = at ? `<button class="btn sm xb" popovertarget="xm" aria-label="${at[0]}: Extras menu">${at[0]}</button>` +
    `<nav id="xm" popover aria-label="Extras">${o.menu.map(j => `<a href="${j[1]}"${j[2] ? ' aria-current="page"' : ""} data-track="nav">${j[0]}</a>`).join("")}</nav>` : "";
  // the page itself is aria-current="page"; the side of the site a page belongs to (Tonight or Extras) is "true"
  const cur = t => t[2] && t[2] === o.page || o.home && t[1] === "/" ? ' aria-current="page"' : t[2] && t[2] === o.area ? ' aria-current="true"' : "";
  const tabs = TABS.map(t => `<a${t[3] ? "" : ' class="wd"'} href="${here(t[1], o.home)}"${cur(t)} data-track="nav">${t[0]}</a>`).join("");
  return `<header class="bar"><div class="wrap${o.wide ? " wide" : ""} bar-in"><a class="brand" href="/" aria-label="Clubhouse Tonight home" data-track="nav"><i aria-hidden="true"></i>Clubhouse <b>Tonight</b></a>` +
    `<nav class="tabs" aria-label="Site">${tabs}</nav>${o.end || ""}${menu}</div></header>`;
}

/* The footer's links, which are also the More sheet: what the sheet lists first, then the rest of the site's links.
   Tonight and Extras are not repeated here: every page's bar links to both. */
const LINKS = [
  ["Shows", "/#lineup"], ["Past 7 days", "/#past"], ["Holiday schedule", "/holiday-schedule"], ["WWHL", "/wwhl"], ["Calendar feed", "/calendar.ics"],
  ["iPhone widget", "/widget"], ["About", "/about"], ["Send a schedule fix", "/about#contact"], ["For developers", "/developers"],
  ["Christmas episodes", "/extras/watch/christmas/"], ["Privacy", "/about#privacy"],
];

/** The footer. data-nosnippet keeps it out of search snippets (check N22). o: {wide, home: true on the homepage, at: the
    page's own address, so the link to it is marked in the footer and in the More sheet}
    It is the one place that says the site is fan-made, whose trademarks these are, that times are Eastern and where the
    facts come from (D-42): three short lines, on every page, and no page says them a second time.
    Its links are the More sheet's links too (id="menu"): they stay in the footer, and the shared script lifts them
    into a sheet when More is tapped. With no script, or in a browser with no popover, More jumps down to them.
    No personal name, "vibe coded" or AI-tool credit here: who made the site and how is on /about (main's PR 84, the BUNKRICH Stack rule). */
function footer(o) {
  return `<footer class="foot" data-nosnippet><div class="wrap${o && o.wide ? " wide" : ""}"><nav id="menu" aria-label="More">${LINKS.map(f => `<a href="${here(f[1], o && o.home)}"${o && o.at === f[1] ? ' aria-current="page"' : ""}>${f[0]}</a>`).join("")}</nav>` +
    `<p><b>Fan-made. Not affiliated with Bravo, NBCUniversal or Peacock.</b> Show names and trademarks belong to their owners.</p>` +
    `<p>All times Eastern. Updated every morning. Bravo's own schedule comes first; anything not confirmed by Bravo is tagged.</p>` +
    `<p>Episode details are summarized in our own words, with links to official sources. Listings are cross-checked with data from <a href="https://www.tvmaze.com">TVmaze</a> (<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>).</p></div></footer>`;
}

/** The Source link every page uses. It names whose page it is (D-23): the name in front of the colon in the Sources
    list for that site ("Bravo: Winter 2026 schedule" gives Bravo), else the site's own address.
    sources is data.js's SOURCES; the function it returns takes (address, optional class). */
function sourceLink(sources) {
  const host = u => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch (e) { return ""; } };
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const names = {};
  sources.forEach(s => { const h = host(s[1]), i = s[0].indexOf(":"); if (h && i > 0 && !names[h]) names[h] = s[0].slice(0, i).trim(); });
  return (u, cls) => { const who = names[host(u)] || host(u); return `<a${cls ? ` class="${cls}"` : ""} href="${esc(u)}" data-fact="src" data-track="source">Source${who ? ": " + esc(who) : ""}</a>`; };
}

/** The trailer link (D-42): one look wherever a show has one. It says the site it opens, because some of Bravo's "trailer"
    pages are an article with the video in it. The site's name is drawn by the stylesheet from data-on, so the fact stays "Trailer".
    The icon is a strip of film, not the play triangle: that one is Watch on Peacock's alone (D-34). */
const FILM = '<svg class="si" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v14H4zM8.5 5v14M15.5 5v14M4 9.7h4.5M4 14.3h4.5M15.5 9.7H20M15.5 14.3H20"/></svg>';
function trailer(url) {
  const at = new URL(url).hostname.replace(/^www\./, "");
  return `<a class="trl" href="${url.replace(/&/g, "&amp;").replace(/"/g, "&quot;")}" data-on="${at}" data-fact="trailer" data-track="trailer">${FILM}Trailer</a>`;
}

/** Fill a template's {{slots}}. A slot the template names but the page did not supply stops the build. */
function fill(template, slots) {
  return template.replace(/\{\{(\w+)\}\}/g, (m, k) => {
    if (!(k in slots)) throw new Error(`the template has a {{${k}}} slot the page did not fill`);
    return slots[k];
  });
}

module.exports = { header, footer, fill, sourceLink, trailer, LINKS };
