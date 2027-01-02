// Bot + feed counter (Analytics phase 1, Dec 8, 2026).
//
// Why: AI crawlers, search bots, the iPhone widget and calendar apps never run JavaScript, so the page's Umami
// and Cloudflare scripts can't see them. This edge function counts them on the server instead.
//
// What it counts:
//   - "feed" events: every request for one of the site's own machine-readable files (FEEDS below: schedule.json,
//     history.json, tonight.txt, llms.txt, calendar.ics, sitemap.xml, robots.txt, the Extras data files, the IndexNow
//     files, and weekly*.md), tagged with which kind of client asked.
//   - "bot" events: the site's pages, but ONLY when the user agent is a known AI or search crawler. People are skipped.
//
//   (version.txt is skipped: open pages check it every few minutes, so it would only count people.)
//
// Only the site's own files and pages are ever written (Dec 23, 2026, audit SEC-01). The Sunday stats routine reads
// these counts, so an address anyone can type must never reach it as text. A feed counts only when it is one of
// FEEDS; a weekly file or a bot's page only when it has a plain lower-case shape AND the site answers it (2xx or
// 304: the file exists). Every part of the key is cut to a short, safe set of characters, and the user agent is
// never written, only the fixed bot or client name it matched.
//
// It runs on every page request because a crawler can only be told apart by its user agent, which only this function
// sees. For a person on a page it returns at once, before anything is read or written.
//
// Privacy and speed rules:
//   - No cookies, no IP addresses, nothing added to the page. The response is never changed: the count is sent
//     after the page is already on its way (context.waitUntil). A crawler's page and a weekly file pass through
//     this function (context.next) so it can see the site's answer; the answer goes back exactly as it came.
//   - Counts are saved in Netlify Blobs (store "hits"), not Umami: Umami's free plan has room for one website,
//     and mixing server hits into it would add fake visitors. Read them with the hit-stats function.
//     Only the production site writes counts.
//   - Any error is swallowed. This can never break the site.

import { getStore } from "@netlify/blobs";

const FEED = /\.(json|txt|md|ics|xml)$/i;
// The site's published feed files (tests/test_hits.py keeps this list equal to what public_folder.py publishes).
const FEEDS = new Set(["/schedule.json", "/history.json", "/tonight.txt", "/llms.txt", "/calendar.ics", "/calendar-pt.ics", "/sitemap.xml",
  "/robots.txt", "/indexnow.json", "/extras/data/trips.json", "/extras/data/trip-notes.json", "/extras/data/watch.json", "/extras/data/world.json",
  "/extras/data/spots.json", "/extras/data/us.json", "/extras/data/wwhl-guests.json", "/extras/data/dictionary.json"]);
// The rewatch guides' data (Dec 28 and 30, 2026): one file per guide and one per season, so a pattern, not a list.
const REWATCH = /^\/extras\/data\/rewatch-[a-z]+(?:-s\d{1,2})?\.json$/;
const KEY_FILE = /^\/[0-9a-f]{32}\.txt$/;        // IndexNow's key file (hex only)
const WEEKLY = /^\/weekly(?:-[a-z0-9]+){0,8}\.md$/; // weekly.md and one per show: counted only if the site has it
const PAGE = /^\/(?:[a-z0-9-]{1,40}\/){0,4}[a-z0-9-]{0,40}$/; // "/", "/rhony", "/extras/watch/christmas/"
const MAX = 80;                                      // the longest path that is looked at, and the longest key part

// Order matters: the first match wins. kind = ai (AI assistants and their crawlers), search, social, other.
const BOTS = [
  ["GPTBot", "ai"], ["OAI-SearchBot", "ai"], ["ChatGPT-User", "ai"],
  ["ClaudeBot", "ai"], ["Claude-User", "ai"], ["Claude-SearchBot", "ai"], ["anthropic-ai", "ai"],
  ["PerplexityBot", "ai"], ["Perplexity-User", "ai"],
  ["Google-CloudVertexBot", "ai"],
  ["Applebot-Extended", "ai"], ["Meta-ExternalAgent", "ai"], ["meta-externalfetcher", "ai"],
  ["MistralAI-User", "ai"], ["cohere-ai", "ai"], ["DuckAssistBot", "ai"], ["YouBot", "ai"],
  ["Bytespider", "ai"], ["CCBot", "ai"], ["Amazonbot", "ai"], ["Diffbot", "ai"],
  ["Googlebot", "search"], ["Google-InspectionTool", "search"], ["Storebot-Google", "search"],
  ["bingbot", "search"], ["Applebot", "search"], ["DuckDuckBot", "search"], ["YandexBot", "search"],
  ["Baiduspider", "search"], ["Yeti", "search"], ["SeznamBot", "search"],
  ["facebookexternalhit", "social"], ["Twitterbot", "social"], ["Slackbot", "social"], ["Discordbot", "social"],
  ["LinkedInBot", "social"], ["WhatsApp", "social"], ["TelegramBot", "social"], ["Pinterestbot", "social"],
  ["AhrefsBot", "other"], ["SemrushBot", "other"], ["MJ12bot", "other"], ["DotBot", "other"],
];
const BOTS_LC = BOTS.map(([name, kind]) => [name, kind, name.toLowerCase()]);

// Non-bot clients that read the feeds.
const CLIENTS = [
  [/Scriptable/i, "widget"],
  [/Google-Calendar-Importer|Google-Calendar/i, "google-calendar"],
  [/dataaccessd|iOS\/.*\bCalendar|CalendarAgent|macOS.*Calendar/i, "apple-calendar"],
  [/Microsoft Outlook|Outlook-iOS|Outlook-Android|MSOffice/i, "outlook"],
  [/Feedly|Inoreader|NewsBlur|Feedbin/i, "feed-reader"],
  [/curl|wget|python-requests|python-urllib|node-fetch|undici|axios|Go-http-client|okhttp|Deno/i, "script"],
  [/Mozilla\//, "browser"],
];

/** The page a path names, in the one form that is counted ("/", "/rhony", "/extras/watch/"), or null when it can't
 *  be one of the site's pages. Whether the page exists is decided later, by the site's own answer. */
export function pagePath(path) {
  let p = String(path || "").toLowerCase();
  if (p.length > MAX) return null;
  if (p.endsWith(".html")) p = p.slice(0, -5);
  if (p === "/index" || p.endsWith("/index")) p = p.slice(0, -5);
  return PAGE.test(p) ? p : null;
}

/** What a request counts as: { name, data, check } or null (not counted). check = true: count it only if the site
 *  answers it (the file or page exists). */
export function classify(path, ua) {
  ua = String(ua || "");
  const lua = ua.toLowerCase(), lc = String(path || "").toLowerCase();
  const bot = BOTS_LC.find(([, , name]) => lua.includes(name));
  if (FEED.test(lc)) {
    if (lc.length > MAX) return null;
    const known = FEEDS.has(lc) || REWATCH.test(lc) || KEY_FILE.test(lc);
    if (!known && !WEEKLY.test(lc)) return null; // not one of the site's feeds: never counted
    let client = bot ? bot[0] : "unknown";
    if (!bot) for (const [re, name] of CLIENTS) if (re.test(ua)) { client = name; break; }
    return { name: "feed", data: { file: lc.split("/").pop(), client, kind: bot ? bot[1] : "client" }, check: !known };
  }
  if (!bot) return null; // a person on a normal page: not counted here (the page's own Umami script handles people)
  const page = pagePath(lc);
  return page ? { name: "bot", data: { bot: bot[0], kind: bot[1], page }, check: true } : null;
}

/** Did the site answer with the file or page itself? (2xx, or 304 for a crawler whose copy is still current) */
export const answered = (res) => !!res && ((res.status >= 200 && res.status < 300) || res.status === 304);

function etDate(d) {
  // YYYY-MM-DD in New York time, like every other log in this repo
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(d).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}`;
}

// One blob per hit. Everything we count is in the KEY, so the stats function can tally a day with list() alone
// (no reads, no read-modify-write counters): hits/<date>/<event>|<name>|<kind>|<path>/<time>-<random>
// Each part keeps only letters, digits and . _ / - (at most 80 of them), so no part can carry a separator, a quote,
// a comma or markup into the key or the stats CSV, whatever reached this function.
const part = (x) => encodeURIComponent(String(x || "-").replace(/[^A-Za-z0-9._\/-]/g, "").slice(0, MAX) || "-");

export function hitKey(hit, now = new Date()) {
  const name = hit.name === "feed" ? hit.data.client : hit.data.bot;
  const parts = [hit.name, name, hit.data.kind, hit.name === "feed" ? hit.data.file : hit.data.page].map(part);
  return `hits/${etDate(now)}/${parts.join("|")}/${now.getTime()}-${Math.random().toString(36).slice(2, 8)}`;
}

function save(context, hit) {
  context.waitUntil(getStore("hits").set(hitKey(hit), "").catch((e) => console.log("hits: not saved", e && e.message)));
}

export default async (request, context) => {
  let hit;
  try {
    // Production only: Blobs stores are shared by every deploy, so previews must never write counts.
    if (!context || !context.deploy || context.deploy.context !== "production") return;
    hit = classify(new URL(request.url).pathname, request.headers.get("user-agent"));
    if (!hit) return; // a person on a page, or not one of the site's files: nothing is written
    if (!hit.check) { save(context, hit); return; }
  } catch (_) {
    return; // never break the site
  }
  // A crawler's page or a weekly file: counted only if the site answers it, so a made-up address is never written.
  let res;
  try {
    res = await context.next();
  } catch (_) {
    return; // the normal static file, unchanged
  }
  try {
    if (answered(res)) save(context, hit);
  } catch (_) {
    // never break the site
  }
  return res; // the site's own answer, unchanged
};

export const config = {
  path: "/*",
  excludedPath: ["/version.txt", "/*.png", "/*.jpg", "/*.jpeg", "/*.svg", "/*.ico", "/*.webp", "/*.js", "/*.css", "/*.webmanifest", "/*.woff2", "/logs/*", "/prefetch/*", "/tests/*", "/api/*", "/assets/*"],
};
