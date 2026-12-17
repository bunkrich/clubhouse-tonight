"use strict";
/* The service worker's handover rules, run in Node (docs/v2/PLAN.md section 7.3, check N13). No installs.
   A small stand-in plays the browser's cache, client and fetch APIs; the worker file runs in it unchanged.

   usage: node src/checks/sw_rules.js <v2 worker file> <v1 worker file>
          prints {"case name": {"ok": true|false, "why": "..."}, ...}
   The v2 file may be the built /sw.js or src/sw/sw.js (its placeholders are filled here, as build.py fills them).
   The v1 file is main's worker: src/checks/v1_sw.js is a frozen copy of main's sw.tpl.js (parity fails when it goes
   stale), and the parity script passes the sw.js main really built that day.
   Who runs it: every build (N13 in output.py, on the sw.js it just wrote), the parity script, and tests/test_sw.py,
   which also feeds it broken workers to prove each case can fail. */
const fs = require("fs"), vm = require("vm");
const ORIGIN = "https://clubhousetonight.com";
const V1_BUILD = "aaaaaaaaaaaa", V2_BUILD = "bbbbbbbbbbbb";
const PAGES = ["/", "/rhony", "/wwhl", "/about"];
const SHARED = ["/assets/home.js", "/assets/site.css", "/assets/site.js"].map(u => u + "?v=" + V2_BUILD);
const LATER = ["/extras/", "/extras/trips/"];                                       // Extras pages v2 builds
const LAZY = ["/assets/extras.css", "/assets/trips.js"].map(u => u + "?v=" + V2_BUILD);   // what only they load

/** One browser: its caches, its open tabs and its network. */
function world() {
  const stores = new Map();   // cache name -> Map(address -> response)
  const posted = [];          // messages posted to open tabs
  const net = { down: new Set(), status: new Map(), redirected: new Set(), asked: [] };
  const key = k => (typeof k === "string" ? k : k.url).replace(ORIGIN, "");
  class Res {
    constructor(body, init) {
      this.body = body; this.status = (init && init.status) || 200; this.ok = this.status >= 200 && this.status < 300;
      this.redirected = false; this.headers = (init && init.headers) || {};
    }
    clone() { const r = new Res(this.body, { status: this.status, headers: this.headers }); r.redirected = this.redirected; return r; }
  }
  const caches = {
    async open(name) {
      if (!stores.has(name)) stores.set(name, new Map());
      const m = stores.get(name);
      return { async put(k, r) { m.set(key(k), r); }, async match(k) { return m.get(key(k)); } };
    },
    async keys() { return [...stores.keys()]; },
    async delete(name) { return stores.delete(name); },
    async match(k) { for (const m of stores.values()) if (m.has(key(k))) return m.get(key(k)); },
  };
  const fetch = async req => {
    const u = key(req);
    net.asked.push(u);
    if (net.down === true || net.down.has(u)) throw new TypeError("network error: " + u);
    const r = new Res("network:" + u, { status: net.status.get(u) || 200 });
    r.redirected = net.redirected.has(u);
    return r;
  };
  const savedAnywhere = u => [...stores.values()].some(m => m.has(u));
  return { stores, posted, net, caches, fetch, Res, savedAnywhere };
}

/** A worker file running in that browser. */
function worker(w, file, build) {
  const src = fs.readFileSync(file, "utf8").split("__BUILD__").join(build).split("__PAGES__").join(JSON.stringify(PAGES))
    .split("__SHARED__").join(JSON.stringify(SHARED)).split("__LATER__").join(JSON.stringify(LATER)).split("__LAZY__").join(JSON.stringify(LAZY));
  const on = {}, state = { skipped: false, claimed: false };
  const self = {
    addEventListener: (t, f) => { on[t] = f; },
    skipWaiting: async () => { state.skipped = true; },
    clients: { claim: async () => { state.claimed = true; }, matchAll: async () => [{ postMessage: m => w.posted.push(m) }] },
  };
  vm.runInContext(src, vm.createContext({ self, caches: w.caches, fetch: w.fetch, Response: w.Res, URL, location: { origin: ORIGIN }, console }), { filename: file });
  const life = async type => { let p = Promise.resolve(); on[type]({ waitUntil: x => { p = x; } }); await p; };
  return {
    state, install: () => life("install"), activate: () => life("activate"),
    /** null = the worker left the request alone (it goes to the network as if there were no worker) */
    async fetch(path, mode) {
      let out;
      on.fetch({ request: { url: ORIGIN + path, method: "GET", mode: mode || "no-cors" }, respondWith: x => { out = x; } });
      return out === undefined ? null : await out;
    },
  };
}

/* a built worker carries its own build ID; a source file gets the stand-in one */
const builtFor = (file, standIn) => { const m = fs.readFileSync(file, "utf8").match(/const BUILD="([0-9a-f]{12})"/); return m ? m[1] : standIn; };
const listOf = (file, name, standIn) => { const m = fs.readFileSync(file, "utf8").match(new RegExp("const " + name + "=(\\[[^\\]]*\\])")); return m ? JSON.parse(m[1]) : standIn; };
const sharedOf = file => listOf(file, "SHARED", SHARED);

async function cases(v2file, v1file) {
  const B2 = builtFor(v2file, V2_BUILD), B1 = builtFor(v1file, V1_BUILD), mine = "ct-" + B2, theirs = "ct-" + B1, shared = sharedOf(v2file), out = {};
  const later = listOf(v2file, "LATER", LATER), lazy = listOf(v2file, "LAZY", LAZY);
  if (B1 === B2) return { "the two workers are different builds": { ok: false, why: "both carry build " + B1 + ", so their caches cannot be told apart" } };
  const check = async (name, f) => {
    try { const why = await f(); out[name] = { ok: !why, why: why || "" }; } catch (e) { out[name] = { ok: false, why: "threw: " + (e && e.message) }; }
  };
  const fresh = async () => { const w = world(), sw = worker(w, v2file, V2_BUILD); await sw.install(); await sw.activate(); return { w, sw }; };

  await check("activate with a v1-style cache present: the old cache is deleted and ct-build is posted", async () => {
    const w = world();
    const old = worker(w, v1file, V1_BUILD); await old.install(); await old.activate();
    if (!w.stores.has(theirs)) return "the stand-in v1 worker did not make its cache";
    const sw = worker(w, v2file, V2_BUILD); await sw.install(); await sw.activate();
    if (w.stores.has(theirs)) return "v1's cache is still there";
    if (!w.stores.has(mine)) return "v2's own cache is gone";
    if (!sw.state.claimed) return "open tabs were not taken over";
    const m = w.posted.filter(x => x && x.type === "ct-build");
    if (m.length !== 1 || m[0].build !== B2) return "expected one ct-build message carrying this build, got " + JSON.stringify(w.posted);
  });

  await check("activate with no older cache: no message", async () => {
    const { w, sw } = await fresh();
    if (w.posted.length) return "a message was posted: " + JSON.stringify(w.posted);
    if (!sw.state.claimed || !w.stores.has(mine)) return "the worker did not take over, or made no cache";
  });

  await check("install saves the shared CSS and JS with the pages", async () => {
    const { w } = await fresh();
    const c = w.stores.get(mine);
    const lost = shared.concat(PAGES).filter(u => !c.has(u));
    if (lost.length) return "not saved: " + lost.join(", ");
    if (!shared.every(u => /\?v=[0-9a-f]{12}$/.test(u))) return "a shared file is saved without the build ID in its address";
    if (shared.length < 2) return "the worker lists fewer than two shared files";
  });

  for (const how of ["is unreachable", "answers 404", "answers with a redirect"]) {
    await check(`install when a shared CSS or JS file ${how}: the install fails and the old worker stays`, async () => {
      for (const bad of shared) {
        const w = world();
        const old = worker(w, v1file, V1_BUILD); await old.install(); await old.activate();
        if (how === "is unreachable") w.net.down.add(bad); else if (how === "answers 404") w.net.status.set(bad, 404); else w.net.redirected.add(bad);
        const sw = worker(w, v2file, V2_BUILD);
        let failed = false;
        try { await sw.install(); } catch (e) { failed = true; }
        if (!failed) return `the install went through although ${bad} was not saved`;
        if (sw.state.skipped) return "the new worker asked to take over although its install failed";
        if (w.stores.has(mine)) return "a half-filled cache was left behind";
        if (!w.stores.has(theirs)) return "the old worker's cache was touched";
      }
    });
  }

  await check("install when a page fails: the install still goes through (pages are best-effort)", async () => {
    const w = world(); w.net.down.add("/rhony"); w.net.status.set("/about", 500);
    const sw = worker(w, v2file, V2_BUILD); await sw.install();
    const c = w.stores.get(mine);
    if (!sw.state.skipped) return "the install did not finish";
    if (c.has("/rhony") || c.has("/about")) return "a failed page was saved";
    if (!c.has("/") || !shared.every(u => c.has(u))) return "the rest was not saved";
  });

  await check("a request for /extras/data/world.json: not saved", async () => {
    const { w, sw } = await fresh();
    for (const u of ["/extras/data/world.json", "/extras/data/trips.json"]) {
      if (await sw.fetch(u) !== null) return `the worker answered ${u} itself; it must stay live from the network`;
      const r = await sw.fetch(u, "navigate");                    // someone opens the file in a tab
      if (!r || r.body !== "network:" + u) return `opening ${u} in a tab did not go to the network`;
      if (w.savedAnywhere(u)) return `${u} was saved`;
    }
  });

  /* Until Phase 4B this case also held the Extras pages v1 still built (the Watch guide). v2 builds them all now,
     so its place is taken by the data files those pages load, which must stay live (PLAN 2.7.6). */
  await check("version.txt, the feeds and the Extras data files: never saved", async () => {
    const { w, sw } = await fresh();
    for (const u of ["/version.txt", "/schedule.json", "/history.json", "/calendar.ics", "/tonight.txt", "/llms.txt", "/weekly.md", "/extras/data/watch.json", "/extras/data/trips.json", "/extras/data/world.json"]) {
      if (later.includes(u) || lazy.some(x => x.split("?")[0] === u)) return `${u} is on one of the worker's lists of things to save, and it must stay live`;
      if (await sw.fetch(u) !== null) return `the worker answered ${u} itself`;
      await sw.fetch(u, "navigate");
      if (w.savedAnywhere(u)) return `${u} was saved`;
    }
    if (await sw.fetch("/assets/site.css?v=" + V1_BUILD) !== null) return "another build's stylesheet was answered from this worker";
  });

  await check("an Extras page v2 builds: saved when visited, never at install", async () => {
    if (!later.length || !lazy.length) return "the worker lists no Extras pages, or none of the files only they load";
    if (!later.every(u => /^\/extras\/([a-z0-9-]+\/)*$/.test(u))) return "the list holds something that is not an Extras page: " + later.join(", ");
    if (!lazy.every(u => /^\/assets\/[a-z.]+\?v=[0-9a-f]{12}$/.test(u))) return "an Extras file is listed without the build ID in its address: " + lazy.join(", ");
    const both = lazy.filter(u => shared.includes(u));
    if (both.length) return "saved at install after all (it is on the shared list too): " + both.join(", ");
    const { w, sw } = await fresh();
    const c = w.stores.get(mine);
    const early = later.concat(lazy).filter(u => w.net.asked.includes(u) || c.has(u));
    if (early.length) return "asked for or saved at install, before anyone visited: " + early.join(", ");
    for (const u of later) {
      const first = await sw.fetch(u, "navigate");
      if (!first || first.body !== "network:" + u) return `the first visit to ${u} did not come from the network`;
      if (!c.has(u)) return `${u} was not saved when it was visited`;
      w.net.asked.length = 0;
      const again = await sw.fetch(u, "navigate");
      if (w.net.asked.length || !again || again.body !== "network:" + u) return `the second visit to ${u} did not come from this build's saved copy`;
    }
    for (const u of lazy) {
      const first = await sw.fetch(u);
      if (!first || first.body !== "network:" + u) return `the first request for ${u} did not come from the network`;
      if (!c.has(u)) return `${u} was not saved when it was first asked for`;
    }
    w.net.down = true;
    for (const u of later.concat(lazy)) {
      const r = await sw.fetch(u, later.includes(u) ? "navigate" : undefined);
      if (!r || r.status !== 200) return `${u} was visited but does not open offline`;
    }
    const w2 = world(), sw2 = worker(w2, v2file, V2_BUILD); await sw2.install(); await sw2.activate();
    w2.net.status.set(later[0], 404); w2.net.redirected.add(lazy[0]);
    await sw2.fetch(later[0], "navigate"); await sw2.fetch(lazy[0]);
    if (w2.savedAnywhere(later[0]) || w2.savedAnywhere(lazy[0])) return "a failed or redirected answer was saved";
    const other = lazy[0].replace(/[0-9a-f]{12}$/, B1);
    if (await sw2.fetch(other) !== null) return "another build's Extras file was answered from this worker";
  });

  await check("a page visit with ?v=<build>: goes to the network", async () => {
    const { w, sw } = await fresh();
    w.net.asked.length = 0;
    const r = await sw.fetch("/?v=" + V1_BUILD, "navigate");
    if (!w.net.asked.includes("/?v=" + V1_BUILD)) return "the network was not asked";
    if (!r || r.body !== "network:/?v=" + V1_BUILD) return "the answer was not the network's";
    w.net.asked.length = 0;
    const plain = await sw.fetch("/", "navigate");
    if (w.net.asked.length || !plain || plain.body !== "network:/") return "a plain visit to a saved page should come from this build's saved copy (it is how the test knows the two paths differ)";
  });

  await check("offline: a saved page still opens, and an unsaved one gets the offline page in the device's theme", async () => {
    const { w, sw } = await fresh();
    w.net.down = true;
    const home = await sw.fetch("/", "navigate");
    if (!home || home.body !== "network:/") return "the saved homepage did not open offline";
    const viaV = await sw.fetch("/?v=" + V1_BUILD, "navigate");
    if (!viaV || viaV.body !== "network:/") return "offline, a ?v= visit should fall back to the saved page";
    const css = await sw.fetch(shared.find(u => u.includes(".css")));
    if (!css || css.status !== 200) return "the saved stylesheet did not load offline";
    const off = await sw.fetch("/extras/", "navigate");
    if (!off || off.status !== 503) return "an unsaved page offline should get the offline page (503)";
    if (!/color-scheme" content="light dark"/.test(off.body) || !/prefers-color-scheme:\s*dark/.test(off.body)) return "the offline page does not follow the device theme";
  });

  await check("v1's worker (from main) activates over a v2 cache: the v2 cache is deleted (the rollback case)", async () => {
    const { w } = await fresh();
    const made = [...w.stores.keys()];   // whatever v2's worker really called its cache
    if (!made.length) return "the stand-in v2 worker did not make its cache";
    w.posted.length = 0;
    const old = worker(w, v1file, V1_BUILD); await old.install(); await old.activate();
    const left = made.filter(k => w.stores.has(k));
    if (left.length) return "v2's cache is still there after v1's worker took over: " + left.join(", ");
    if (!w.stores.has(theirs)) return "v1's cache is missing";
    if (!w.posted.some(x => x && x.type === "ct-build" && x.build === B1)) return "v1's worker did not post ct-build, so open v2 pages would not reload";
  });

  await check("the cache name keeps the ct- prefix and carries the build", async () => {
    const { w } = await fresh();
    const names = [...w.stores.keys()];
    if (names.length !== 1 || names[0] !== mine || !/^ct-[0-9a-f]{12}$/.test(mine)) return "caches after a clean install: " + names.join(", ");
  });
  return out;
}

if (require.main === module) {
  cases(process.argv[2], process.argv[3]).then(r => { process.stdout.write(JSON.stringify(r)); }, e => { console.error(e); process.exit(1); });
}
module.exports = { cases, world, worker };
