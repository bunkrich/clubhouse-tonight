"use strict";
/* The parts every v2 page shares: the bar at the top and the footer (DESIGN 4.1). Build-time only; the browser never loads this.
   Phase 2 uses it for the homepage. Each later phase's pages take the same functions. */

/* The site's menu (final polish, Dec 15, 2026: Brent replaced the phone's tab bar, the wide screen's row of links and the
   Extras menu with one menu at the bar's right end, the same on every screen). It is the browser's own popover
   (popovertarget), so it needs no script: Esc, a tap outside and a second tap on the button close it. Every address the
   tab bar, the bar's links, the More sheet and the Extras menu had is in it.
   [group, [[label, address, icon, the area or page it stands for], ...]]. A jump down the homepage is "#week" on the
   homepage itself. The icon is a place in the one drawing src/ui/kit.css holds (.mn a::before), so change the two together. */
const MENU = [
  ["Schedule", [["Tonight", "/", 0, "tonight"], ["This week", "/#week", 1], ["Coming up", "/#coming", 2], ["Past 7 days", "/#past", 3],
    ["WWHL", "/wwhl", 4, "wwhl"], ["Holidays", "/holiday-schedule", 5, "holiday"], ["Shows", "/#lineup", 6]]],
  ["Extras", [["All Extras", "/extras/", 7, "extras"], ["Watch guide", "/extras/watch/", 8], ["Christmas episodes", "/extras/watch/christmas/", 9],
    ["Trip Atlas", "/extras/trips/", 10], ["Iconic episodes", "/extras/iconic/", 11], ["Season 1 episodes", "/extras/episodes/rhobh/season-1/", 12]]],
  ["Site", [["Calendar feed", "/calendar.ics", 13], ["iPhone widget", "/widget", 14], ["About", "/about", 15], ["Send a schedule fix", "/about#contact", 16],
    ["For developers", "/developers", 17], ["Privacy", "/about#privacy", 18]]],
];
const here = (href, home) => home && href.startsWith("/#") ? href.slice(1) : href;
const BARS = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';

/** The sticky bar: the mark, "Clubhouse Tonight", on the homepage the Bravo / Peacock switch, then the menu button.
    o: {area: "tonight" | "extras", page: "wwhl" | "holiday" on those two pages, home: true on the homepage,
        end: HTML before the menu button (the homepage's switch, which stays in sight: Brent, Dec 15), wide: true for the full-width pages,
        at: the page's own address, so its line in the menu is marked}
    In the menu the page itself is aria-current="page"; the side of the site it belongs to (Tonight or All Extras) is "true".
    The menu's links report the nav event with no data-track of their own: the site's script counts every link in .mn as one. */
function header(o) {
  const cur = t => o.at === t[1] || t[3] && t[3] === o.page || o.home && t[1] === "/" ? ' aria-current="page"' : t[3] && t[3] === o.area ? ' aria-current="true"' : "";
  const list = MENU.map(g => `<p>${g[0]}</p><ul>${g[1].map(t => `<li><a href="${here(t[1], o.home)}" style="--i:${t[2]}"${cur(t)}>${t[0]}</a></li>`).join("")}</ul>`).join("");
  return `<header class="bar"><div class="wrap${o.wide ? " wide" : ""} bar-in"><a class="brand" href="/" aria-label="Clubhouse Tonight home" data-track="nav"><i aria-hidden="true"></i>Clubhouse <b>Tonight</b></a>` +
    `${o.end || ""}<button class="mb" popovertarget="nav" aria-label="Menu">${BARS}<span>Menu</span></button><nav class="mn" id="nav" popover aria-label="Site">${list}</nav></div></header>`;
}

/** The footer. data-nosnippet keeps it out of search snippets (check N22). o is accepted for the callers' sake (wide: the
    full-width pages).
    It is the one place that says the site is fan-made, whose trademarks these are, that times are Eastern and where the
    facts come from (D-42): three short lines, on every page, and no page says them a second time.
    Its list of links was the More sheet's; since the menu (Dec 15, 2026) holds every one of them, it is gone, so no page
    carries the same links twice.
    No personal name, "vibe coded" or AI-tool credit here: who made the site and how is on /about (main's PR 84, the BUNKRICH Stack rule). */
function footer(o) {
  return `<footer class="foot" data-nosnippet><div class="wrap${o && o.wide ? " wide" : ""}">` +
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

module.exports = { header, footer, fill, sourceLink, trailer, MENU };
