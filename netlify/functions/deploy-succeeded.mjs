// IndexNow, send half. Netlify runs a function with this name by itself after every successful deploy.
// The build (indexnow.py) left /indexnow.json on the site: which public pages were added, changed or removed since
// the last deploy. This sends that list to IndexNow, which passes it to Bing and the other engines that take part.
// Google isn't one of them.
//
// SHARED FILE. The same copy lives in Clubhouse Tonight, North Pole Picks, Iowa Game Today and Score Game Night (New
// Site Playbook). Nothing in it is about one site: the address, key and list all come from /indexnow.json.
//
// Live site only, never previews. Nothing changed = nothing sent. The result is one line in this function's log on
// Netlify. A failure is logged and ignored, so it can never break a deploy.
// The key is public by design: the file /<key>.txt on the site is how IndexNow knows the request is ours.

const API = "https://api.indexnow.org/indexnow";
const MEANS = {
  200: "accepted", 202: "accepted, key check pending", 400: "bad request", 403: "key not valid",
  422: "addresses don't match the site or the key", 429: "too many requests",
};
const MAX_WAIT = 5000; // a function has 10 seconds in all
// Each request gives up after this long, so a host that never answers can't use up the 10 seconds: the list read, two
// tries and the pause between them stay under 10 s (2.5 + 2.5 + 2 + 2.5). Dec 23, 2026 (audit SEC-16).
const TIMEOUT_MS = 2500;

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

/** What to send, or why not. */
export function plan(deploy, found) {
  if (deploy.context && deploy.context !== "production") return { skip: `${deploy.context}, not the live site` };
  // A newer deploy may already be live: its own run sends its own list.
  if (deploy.id && found.deploy && deploy.id !== found.deploy) return { skip: "another deploy is live" };
  if (!found.key) return { skip: "no key file on the site" };
  const urls = [...new Set(found.changed || [])].filter((u) => u.startsWith(`https://${found.host}/`)).slice(0, 10000);
  return urls.length ? { urls } : { skip: "no page changed" };
}

/** Send the list. Waits and tries once more when IndexNow is busy, down or silent; any other refusal is final. */
export async function send(host, key, urls, fetcher = fetch, wait = sleep, timeout = TIMEOUT_MS) {
  const body = JSON.stringify({ host, key, keyLocation: `https://${host}/${key}.txt`, urlList: urls });
  for (let attempt = 1; ; attempt++) {
    let status = 0, after = 0;
    try {
      const res = await fetcher(API, { method: "POST", headers: { "content-type": "application/json; charset=utf-8" }, body, signal: AbortSignal.timeout(timeout) });
      status = res.status;
      after = Number(res.headers?.get("retry-after")) * 1000 || 2000;
    } catch { after = 2000; }
    const again = status === 0 || status === 429 || status >= 500;
    if (!again || attempt === 2 || after > MAX_WAIT) return status;
    await wait(after);
  }
}

export const handler = async (event) => {
  let said;
  try {
    const deploy = JSON.parse(event.body || "{}").payload || {};
    const site = (process.env.URL || deploy.ssl_url || "").replace(/\/$/, "");
    const res = await fetch(`${site}/indexnow.json?d=${encodeURIComponent(deploy.id || Date.now())}`, { signal: AbortSignal.timeout(TIMEOUT_MS) });
    if (!res.ok) throw new Error(`/indexnow.json answered ${res.status}`);
    const found = await res.json();
    const { skip, urls } = plan(deploy, found);
    if (skip) said = `nothing sent: ${skip}`;
    else {
      const status = await send(found.host, found.key, urls);
      said = `${urls.length} pages, ${status || "no answer"} ${MEANS[status] || ""}: ${urls.slice(0, 5).join(" ")}${urls.length > 5 ? " …" : ""}`;
    }
  } catch (err) {
    said = `failed, ignored: ${err && err.message}`;
  }
  console.log("IndexNow:", said);
  return { statusCode: 200, body: said };
};
