// Is the live site up, and is it today's site? (Dec 14, 2026; Brent approved the idea Dec 7.)
//
// The other alarms only know that a routine ran. This one opens the site every hour, the way a visitor does:
//   1. The home page answers and is our home page.
//   2. version.txt answers with a build id (open tabs and Home Screen apps depend on it).
//   3. The home page isn't stale: from noon ET it must carry today's date, before noon yesterday's is fine. This catches a
//      deploy that never went out (for example no Netlify build minutes left) although the morning run itself went well.
// The result goes to one Healthchecks check, which posts to Discord #health. If this job stops running, Healthchecks notices
// the silence too. Nothing is added to the page and no visitor is involved.
//
// OFF until the Netlify environment variable HEALTHCHECK_UPTIME_URL holds that check's ping address. Without it nothing is fetched.
//
// Why a Netlify timer and not GitHub Actions: GitHub has been starting this repo's timed runs 8 to 17 hours late, and the same
// check on Score Game Night set off false alarms there until it moved to Netlify on Dec 11. Netlify runs scheduled functions only
// on the published site, never on previews. They must finish in 30 seconds; the worst case here is about 25.
// The hit counter (netlify/edge-functions/hits.js) doesn't count these visits: it skips version.txt and unknown clients on pages.
// Tests: tests/test_uptime.py.

const SITE = "https://clubhousetonight.com";
const TIMEOUT_MS = 7000, PAUSE_MS = 3000;

export function nowET(d) {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" }).formatToParts(d).map((x) => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, hour: Number(p.hour) };
}

const dayBefore = (iso) => new Date(Date.parse(iso + "T12:00:00Z") - 864e5).toISOString().slice(0, 10);

async function open(path, fetcher, sleep) {
  let why;
  for (let i = 0; i < 2; i++) {
    if (i) await sleep(PAUSE_MS);
    try {
      const r = await fetcher(SITE + path, { headers: { "user-agent": "clubhouse-uptime/1.0" }, signal: AbortSignal.timeout(TIMEOUT_MS) });
      if (r.status === 200) return { text: await r.text() };
      why = `answered ${r.status}`;
    } catch (e) {
      why = (e && e.message) || String(e);
    }
  }
  return { problem: `${path} ${why}` };
}

// The list of things wrong with the live site. Empty = fine.
export async function problems({ fetcher, sleep, now }) {
  const [home, version] = await Promise.all([open("/", fetcher, sleep), open("/version.txt", fetcher, sleep)]);
  const out = [home.problem, version.problem].filter(Boolean);
  if (version.text !== undefined && !/^[0-9a-f]{12}$/.test(version.text.trim())) out.push("version.txt isn't a build id");
  if (home.text !== undefined) {
    const date = (home.text.match(/"dateModified":"(\d{4}-\d{2}-\d{2})"/) || [])[1];
    if (!/<title>[^<]*Clubhouse Tonight/.test(home.text) || !date) {
      out.push("the home page looks wrong (title or date missing)");
    } else {
      const { date: today, hour } = nowET(now);
      const oldest = hour < 12 ? dayBefore(today) : today;
      if (date < oldest) out.push(`the site is up but stale: it still shows ${date}`);
    }
  }
  return out;
}

export async function run({ url, fetcher = fetch, sleep = (ms) => new Promise((ok) => setTimeout(ok, ms)), now = new Date() }) {
  if (!url) return "off: HEALTHCHECK_UPTIME_URL is not set";
  const wrong = await problems({ fetcher, sleep, now });
  const detail = wrong.length ? `clubhousetonight.com: ${wrong.join("; ")}` : "clubhousetonight.com answered and is current";
  try {
    const r = await fetcher(url.trim().replace(/\/$/, "") + (wrong.length ? "/fail" : ""), { method: "POST", body: detail, signal: AbortSignal.timeout(TIMEOUT_MS) });
    if (!r.ok) console.log("uptime: Healthchecks answered", r.status);
  } catch (e) {
    console.log("uptime: Healthchecks could not be reached:", e && e.name); // never the address
  }
  return detail;
}

export default async () => {
  console.log("uptime:", await run({ url: process.env.HEALTHCHECK_UPTIME_URL }));
  return new Response("done");
};

export const config = { schedule: "41 * * * *" }; // every hour, clear of the 6:13 AM ET refresh
