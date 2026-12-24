// Bot + feed counts, read back (Analytics phase 1b, Dec 8, 2026).
//
// The edge function netlify/edge-functions/hits.js saves one empty blob per bot or feed hit in the "hits" store,
// with everything counted written into the key: hits/<date ET>/<event>|<name>|<kind>|<path>/<time>-<random>
//
// This function:
//   1. Rolls up finished days: tallies each past day's keys into one summary blob (daily/<date>, written once)
//      and then deletes that day's raw keys, so the store stays small.
//   2. Returns counts for the last N days (summaries + today's live tally) as JSON or CSV.
//
// Open by default: the output is only counts of bots and feed reads (no IPs, no people), and the repo is public anyway.
// Answers are cached at Netlify's CDN for 5 minutes, so repeated calls don't run the function again.
// To lock it, set the Netlify environment variable HIT_STATS_KEY; then requests need ?key=... (or header x-stats-key).
//
//   GET /api/hit-stats?days=14            -> JSON
//   GET /api/hit-stats?days=14&format=csv -> date,partial,event,name,kind,path,count

import { getStore } from "@netlify/blobs";

const MAX_DELETES = 3000; // per call, so one call never runs long; the next call carries on

function etDate(d) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(d).map((x) => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}`;
}

// Every field that leaves this function keeps only letters, digits and . _ / - (at most 80), the same rule the counter
// writes by since Dec 23, 2026 (audit SEC-01). Keys and summaries saved before then could hold any address anyone
// typed; cleaned here, they can't put a quote, a comma, markup or a formula into what the Sunday stats routine reads.
export const safe = (x) => String(x ?? "").replace(/[^A-Za-z0-9._\/-]/g, "").slice(0, 80) || "-";
const clean = (r) => ({ event: safe(r.event), name: safe(r.name), kind: safe(r.kind), path: safe(r.path), count: Number(r.count) || 0 });

export function tally(keys) {
  const counts = new Map();
  for (const k of keys) {
    const combo = k.split("/")[2];
    if (!combo) continue;
    const [event, name, kind, path] = combo.split("|").map((x) => { try { return safe(decodeURIComponent(x)); } catch (_) { return safe(x); } });
    const id = [event, name, kind, path].join("|");
    const row = counts.get(id);
    if (row) row.count++;
    else counts.set(id, { event, name, kind, path, count: 1 });
  }
  return [...counts.values()].sort((a, b) => b.count - a.count);
}

const allKeys = async (store, prefix) => (await store.list({ prefix })).blobs.map((b) => b.key);

export default async (req) => {
  const url = new URL(req.url);
  const want = Netlify.env.get("HIT_STATS_KEY");
  const given = req.headers.get("x-stats-key") || url.searchParams.get("key");
  if (want && given !== want) return new Response("Not found", { status: 404 });

  const store = getStore({ name: "hits", consistency: "strong" });
  const today = etDate(new Date());
  const days = Math.min(Math.max(parseInt(url.searchParams.get("days") || "14", 10) || 14, 1), 400);
  const notes = [];

  // 1) Roll up finished days
  let deletes = 0;
  const { directories } = await store.list({ prefix: "hits/", directories: true });
  for (const dir of directories.sort()) {
    const date = dir.split("/")[1];
    if (!date || date >= today) continue;
    const keys = await allKeys(store, `${dir}/`);
    if (!keys.length) continue;
    // A summary that already exists means an earlier call counted these keys and stopped partway through deleting
    // them (the delete cap). Then the leftovers are only deleted, never counted twice.
    const existing = await store.getMetadata(`daily/${date}`);
    if (!existing) {
      await store.setJSON(`daily/${date}`, { date, rows: tally(keys), raw_keys: keys.length, rolled_up_at: new Date().toISOString() }, { onlyIfNew: true });
    }
    for (const k of keys) {
      if (deletes >= MAX_DELETES) break;
      await store.delete(k);
      deletes++;
    }
    if (deletes >= MAX_DELETES) { notes.push(`delete cap reached on ${date}; the next call finishes it`); break; }
  }

  // 2) Read the window: finished-day summaries + today's live tally
  const from = etDate(new Date(Date.now() - (days - 1) * 86400000));
  const out = new Map();
  for (const k of await allKeys(store, "daily/")) {
    const date = k.slice(6, 16);
    if (date < from || date >= today) continue;
    const s = await store.get(k, { type: "json" });
    if (s) out.set(date, { date, partial: false, rows: (s.rows || []).map(clean) });
  }
  out.set(today, { date: today, partial: true, rows: tally(await allKeys(store, `hits/${today}/`)) });

  const list = [...out.values()].sort((a, b) => (a.date < b.date ? 1 : -1)).map((d) => ({ ...d, total: d.rows.reduce((n, r) => n + r.count, 0) }));
  const headers = { "cache-control": "public, max-age=0, must-revalidate", "netlify-cdn-cache-control": want ? "no-store" : "public, s-maxage=300", "x-robots-tag": "noindex" };

  if (url.searchParams.get("format") === "csv") {
    const q = (v) => (/[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : String(v));
    const lines = ["date,partial,event,name,kind,path,count"];
    for (const d of list) for (const r of d.rows) lines.push([d.date, d.partial ? "yes" : "no", r.event, r.name, r.kind, r.path, r.count].map(q).join(","));
    return new Response(lines.join("\n") + "\n", { headers: { ...headers, "content-type": "text/csv; charset=utf-8" } });
  }
  return Response.json({ generated_at: new Date().toISOString(), timezone: "America/New_York", days: list, rolled_up_deletes: deletes, notes }, { headers });
};

export const config = { path: "/api/hit-stats" };
