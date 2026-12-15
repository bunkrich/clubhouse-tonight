/* Clubhouse Tonight service worker: makes moving between pages instant, like an app.
   build.py fills in BUILD and PAGES and writes sw.js. Every build gets its own cache, so a cached page
   always matches one published build (never a mix). When a new build deploys, sw.js changes, the
   browser installs the new worker in the background, and open pages reload once onto the new build. */
const BUILD="5f44d3b162c9";
const CACHE="ct-"+BUILD;
const PAGES=["/", "/below-deck", "/rhony", "/rhoslc", "/small-town-trouble-texas", "/southern-charm", "/rhop", "/wife-swap-rh-edition", "/rhonj", "/wwhl", "/holiday-schedule", "/about", "/widget", "/developers"];           /* clean URLs of every page, e.g. "/", "/rhony" */
const ASSETS=["/icon.svg","/apple-touch-icon.png","/site.webmanifest"];
const OFFLINE=`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="dark"><title>Offline · Clubhouse Tonight</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#07041a;color:#f7f3ff;font:16px/1.5 system-ui,-apple-system,sans-serif;padding:24px}main{max-width:420px}h1{font-size:24px;margin:0 0 8px}p{color:#b9aed6;margin:0 0 18px}a{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:99px;background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);color:#f7f3ff;font-weight:700;text-decoration:none}</style></head>
<body><main><h1>You're offline</h1><p>This page isn't saved on this device yet. The schedule you last opened is.</p><a href="/">Open the saved schedule</a></main></body></html>`;

self.addEventListener("install",e=>{
  e.waitUntil(caches.open(CACHE).then(c=>Promise.all(PAGES.concat(ASSETS).map(u=>
    fetch(u,{cache:"reload"}).then(r=>{if(r.ok&&!r.redirected)return c.put(u,r)}).catch(()=>{})
  ))).then(()=>self.skipWaiting()));
});

self.addEventListener("activate",e=>{
  e.waitUntil((async()=>{
    const keys=await caches.keys();
    const hadOld=keys.some(k=>k.startsWith("ct-")&&k!==CACHE);
    await Promise.all(keys.filter(k=>k.startsWith("ct-")&&k!==CACHE).map(k=>caches.delete(k)));
    await self.clients.claim();
    if(hadOld)(await self.clients.matchAll({type:"window"})).forEach(c=>c.postMessage({type:"ct-build",build:BUILD}));
  })());
});

self.addEventListener("fetch",e=>{
  const req=e.request;
  if(req.method!=="GET")return;
  const url=new URL(req.url);
  if(url.origin!==location.origin)return;                       /* analytics etc. go straight to the network */

  if(req.mode==="navigate"){
    /* ?v=<build> is the page's own "a newer build is live" reload: always go to the network for it */
    if(url.searchParams.has("v")){e.respondWith(fetch(req).catch(()=>caches.match(url.pathname)));return}
    e.respondWith((async()=>{
      const c=await caches.open(CACHE);
      const hit=await c.match(url.pathname);
      if(hit)return hit;                                          /* instant: this build's copy */
      try{
        const r=await fetch(req);
        if(r.ok&&!r.redirected&&PAGES.includes(url.pathname))c.put(url.pathname,r.clone());
        return r;
      }catch(err){
        /* offline and this page isn't saved: say so plainly (never show the homepage under another page's address) */
        return new Response(OFFLINE,{status:503,headers:{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store"}});
      }
    })());
    return;
  }

  if(ASSETS.includes(url.pathname)){
    e.respondWith(caches.match(url.pathname).then(r=>r||fetch(req)));
  }
  /* everything else (version.txt, schedule.json, calendar.ics…) stays live from the network */
});
