/* Clubhouse Tonight service worker (v2): makes moving between pages instant, like an app.
   build.py fills in BUILD, PAGES and SHARED and writes /sw.js. The rules are in docs/v2/PLAN.md, section 7,
   and tests/test_sw.py runs every one of them (check N13).
   Every build gets its own cache, named ct-<build>, so a saved page always matches one published build.
   The shared CSS and JS are saved with the pages and they are required: if one can't be saved the install
   fails, the worker that was already there stays in charge, and no page is shown with another build's styles.
   Extras is saved when visited, never ahead of time (PLAN 7.2.6): its pages (LATER) and the files only they
   load (LAZY) go into this build's cache the first time a visitor asks for them.
   Never saved: /extras/data/*.json, version.txt, the feeds and analytics. They stay live from the network. */
const BUILD="60270c5ccd98";
const CACHE="ct-"+BUILD;
const PAGES=["/", "/below-deck", "/rhony", "/wife-swap-rh-edition", "/rhop", "/rhoslc", "/southern-charm", "/rhonj", "/summer-house", "/wwhl", "/small-town-trouble-texas", "/rhobh", "/rhoa", "/rhori", "/married-to-medicine", "/below-deck-down-under", "/top-chef", "/the-valley-persian-style", "/holiday-schedule", "/premieres", "/about", "/widget", "/developers"];           /* clean URLs of every page, e.g. "/", "/rhony". Saved best-effort */
const SHARED=["/assets/home.css?v=60270c5ccd98", "/assets/home.js?v=60270c5ccd98", "/assets/show.js?v=60270c5ccd98", "/assets/showpage.css?v=60270c5ccd98", "/assets/site.css?v=60270c5ccd98", "/assets/site.js?v=60270c5ccd98"];         /* the shared CSS and JS, with this build's ?v= in the address. Required */
const LATER=["/extras/", "/extras/iconic/", "/extras/watch/christmas/", "/extras/trips/", "/extras/watch/", "/extras/watch/rhoc/", "/extras/watch/rhony/", "/extras/watch/rhoa/", "/extras/watch/rhonj/", "/extras/watch/rhobh/", "/extras/watch/rhom/", "/extras/watch/rhop/", "/extras/watch/rhoslc/", "/extras/watch/rhodubai/", "/extras/watch/rhori/", "/extras/watch/rhugt/", "/extras/watch/rhod/", "/extras/watch/rhodc/", "/extras/spots/", "/extras/watch/holidays/", "/extras/watch/halloween/", "/extras/watch/thanksgiving/", "/extras/watch/fourth-of-july/", "/extras/watch/valentines-day/", "/extras/watch/easter/", "/extras/watch/mothers-day/", "/extras/confessional/", "/extras/rewatch/", "/extras/rewatch/rhoc/", "/extras/rewatch/rhoc/season-1/", "/extras/rewatch/rhoc/season-2/", "/extras/rewatch/rhoc/season-3/", "/extras/rewatch/rhoc/season-4/", "/extras/rewatch/rhoc/season-5/", "/extras/rewatch/rhoc/season-6/", "/extras/rewatch/rhoc/season-7/", "/extras/rewatch/rhoc/season-8/", "/extras/rewatch/rhoc/season-9/", "/extras/rewatch/rhoc/season-10/", "/extras/rewatch/rhoc/season-11/", "/extras/rewatch/rhoc/season-12/", "/extras/rewatch/rhoc/season-13/", "/extras/rewatch/rhoc/season-14/", "/extras/rewatch/rhoc/season-15/", "/extras/rewatch/rhoc/season-16/", "/extras/rewatch/rhoc/season-17/", "/extras/rewatch/rhoc/season-18/", "/extras/rewatch/rhoc/season-19/", "/extras/rewatch/rhoc/season-20/", "/extras/rewatch/rhoc/cast/", "/extras/rewatch/rhoc/party/", "/extras/rewatch/rhoc/tour/", "/extras/rewatch/rhony/", "/extras/rewatch/rhony/season-1/", "/extras/rewatch/rhony/season-2/", "/extras/rewatch/rhony/season-3/", "/extras/rewatch/rhony/season-4/", "/extras/rewatch/rhony/season-5/", "/extras/rewatch/rhony/season-6/", "/extras/rewatch/rhony/season-7/", "/extras/rewatch/rhony/season-8/", "/extras/rewatch/rhony/season-9/", "/extras/rewatch/rhony/season-10/", "/extras/rewatch/rhony/season-11/", "/extras/rewatch/rhony/season-12/", "/extras/rewatch/rhony/season-13/", "/extras/rewatch/rhony/season-14/", "/extras/rewatch/rhony/season-15/", "/extras/rewatch/rhony/season-16/", "/extras/rewatch/rhony/cast/", "/extras/rewatch/rhony/party/", "/extras/rewatch/rhony/tour/", "/extras/rewatch/rhoa/", "/extras/rewatch/rhoa/season-1/", "/extras/rewatch/rhoa/season-2/", "/extras/rewatch/rhoa/season-3/", "/extras/rewatch/rhoa/season-4/", "/extras/rewatch/rhoa/season-5/", "/extras/rewatch/rhoa/season-6/", "/extras/rewatch/rhoa/season-7/", "/extras/rewatch/rhoa/season-8/", "/extras/rewatch/rhoa/season-9/", "/extras/rewatch/rhoa/season-10/", "/extras/rewatch/rhoa/season-11/", "/extras/rewatch/rhoa/season-12/", "/extras/rewatch/rhoa/season-13/", "/extras/rewatch/rhoa/season-14/", "/extras/rewatch/rhoa/season-15/", "/extras/rewatch/rhoa/season-16/", "/extras/rewatch/rhoa/season-17/", "/extras/rewatch/rhoa/cast/", "/extras/rewatch/rhoa/party/", "/extras/rewatch/rhoa/tour/", "/extras/rewatch/rhonj/", "/extras/rewatch/rhonj/season-1/", "/extras/rewatch/rhonj/season-2/", "/extras/rewatch/rhonj/season-3/", "/extras/rewatch/rhonj/season-4/", "/extras/rewatch/rhonj/season-5/", "/extras/rewatch/rhonj/season-6/", "/extras/rewatch/rhonj/season-7/", "/extras/rewatch/rhonj/season-8/", "/extras/rewatch/rhonj/season-9/", "/extras/rewatch/rhonj/season-10/", "/extras/rewatch/rhonj/season-11/", "/extras/rewatch/rhonj/season-12/", "/extras/rewatch/rhonj/season-13/", "/extras/rewatch/rhonj/season-14/", "/extras/rewatch/rhonj/cast/", "/extras/rewatch/rhonj/party/", "/extras/rewatch/rhonj/tour/", "/extras/rewatch/rhobh/", "/extras/rewatch/rhobh/season-1/", "/extras/rewatch/rhobh/season-2/", "/extras/rewatch/rhobh/season-3/", "/extras/rewatch/rhobh/season-4/", "/extras/rewatch/rhobh/season-5/", "/extras/rewatch/rhobh/season-6/", "/extras/rewatch/rhobh/season-7/", "/extras/rewatch/rhobh/season-8/", "/extras/rewatch/rhobh/season-9/", "/extras/rewatch/rhobh/season-10/", "/extras/rewatch/rhobh/season-11/", "/extras/rewatch/rhobh/season-12/", "/extras/rewatch/rhobh/season-13/", "/extras/rewatch/rhobh/season-14/", "/extras/rewatch/rhobh/season-15/", "/extras/rewatch/rhobh/cast/", "/extras/rewatch/rhobh/party/", "/extras/rewatch/rhobh/tour/", "/extras/rewatch/rhom/", "/extras/rewatch/rhom/season-1/", "/extras/rewatch/rhom/season-2/", "/extras/rewatch/rhom/season-3/", "/extras/rewatch/rhom/season-4/", "/extras/rewatch/rhom/season-5/", "/extras/rewatch/rhom/season-6/", "/extras/rewatch/rhom/season-7/", "/extras/rewatch/rhom/cast/", "/extras/rewatch/rhom/party/", "/extras/rewatch/rhom/tour/", "/extras/rewatch/rhop/", "/extras/rewatch/rhop/season-1/", "/extras/rewatch/rhop/season-2/", "/extras/rewatch/rhop/season-3/", "/extras/rewatch/rhop/season-4/", "/extras/rewatch/rhop/season-5/", "/extras/rewatch/rhop/season-6/", "/extras/rewatch/rhop/season-7/", "/extras/rewatch/rhop/season-8/", "/extras/rewatch/rhop/season-9/", "/extras/rewatch/rhop/season-10/", "/extras/rewatch/rhop/season-11/", "/extras/rewatch/rhop/cast/", "/extras/rewatch/rhop/party/", "/extras/rewatch/rhop/tour/", "/extras/rewatch/rhoslc/", "/extras/rewatch/rhoslc/season-1/", "/extras/rewatch/rhoslc/season-2/", "/extras/rewatch/rhoslc/season-3/", "/extras/rewatch/rhoslc/season-4/", "/extras/rewatch/rhoslc/season-5/", "/extras/rewatch/rhoslc/season-6/", "/extras/rewatch/rhoslc/season-7/", "/extras/rewatch/rhoslc/cast/", "/extras/rewatch/rhoslc/party/", "/extras/rewatch/rhoslc/tour/", "/extras/rewatch/rhodubai/", "/extras/rewatch/rhodubai/season-1/", "/extras/rewatch/rhodubai/season-2/", "/extras/rewatch/rhodubai/cast/", "/extras/rewatch/rhodubai/party/", "/extras/rewatch/rhodubai/tour/", "/extras/rewatch/rhori/", "/extras/rewatch/rhori/season-1/", "/extras/rewatch/rhori/cast/", "/extras/rewatch/rhori/party/", "/extras/rewatch/rhori/tour/", "/extras/rewatch/rhugt/", "/extras/rewatch/rhugt/season-1/", "/extras/rewatch/rhugt/season-2/", "/extras/rewatch/rhugt/season-3/", "/extras/rewatch/rhugt/season-4/", "/extras/rewatch/rhugt/season-5/", "/extras/rewatch/rhugt/cast/", "/extras/rewatch/rhugt/party/", "/extras/rewatch/rhugt/tour/", "/extras/rewatch/rhod/", "/extras/rewatch/rhod/season-1/", "/extras/rewatch/rhod/season-2/", "/extras/rewatch/rhod/season-3/", "/extras/rewatch/rhod/season-4/", "/extras/rewatch/rhod/season-5/", "/extras/rewatch/rhod/cast/", "/extras/rewatch/rhod/party/", "/extras/rewatch/rhod/tour/", "/extras/rewatch/rhodc/", "/extras/rewatch/rhodc/season-1/", "/extras/rewatch/rhodc/cast/", "/extras/rewatch/rhodc/party/", "/extras/rewatch/rhodc/tour/", "/extras/rewatch/air-order/", "/extras/rewatch/air-order/2006/", "/extras/rewatch/air-order/2007/", "/extras/rewatch/air-order/2008/", "/extras/rewatch/air-order/2009/", "/extras/rewatch/air-order/2010/", "/extras/rewatch/air-order/2011/", "/extras/rewatch/air-order/2012/", "/extras/rewatch/air-order/2013/", "/extras/rewatch/air-order/2014/", "/extras/rewatch/air-order/2015/", "/extras/rewatch/air-order/2016/", "/extras/rewatch/air-order/2017/", "/extras/rewatch/air-order/2018/", "/extras/rewatch/air-order/2019/", "/extras/rewatch/air-order/2020/", "/extras/rewatch/air-order/2021/", "/extras/rewatch/air-order/2022/", "/extras/rewatch/air-order/2023/", "/extras/rewatch/air-order/2024/", "/extras/rewatch/air-order/2025/", "/extras/rewatch/air-order/2026/", "/extras/wwhl-guests/", "/extras/wwhl-guests/2027/", "/extras/wwhl-guests/2026/", "/extras/wwhl-guests/2025/", "/extras/wwhl-guests/2024/", "/extras/wwhl-guests/2023/", "/extras/wwhl-guests/2022/", "/extras/wwhl-guests/2021/", "/extras/wwhl-guests/2020/", "/extras/wwhl-guests/2019/", "/extras/wwhl-guests/2018/", "/extras/wwhl-guests/2017/", "/extras/wwhl-guests/2016/", "/extras/wwhl-guests/2015/", "/extras/wwhl-guests/2014/", "/extras/wwhl-guests/2013/", "/extras/wwhl-guests/2012/", "/extras/wwhl-guests/2011/", "/extras/wwhl-guests/2010/", "/extras/wwhl-guests/2009/", "/extras/dictionary/", "/extras/dictionary/a-b/", "/extras/dictionary/c-d/", "/extras/dictionary/e-g/", "/extras/dictionary/h-k/", "/extras/dictionary/l-n/", "/extras/dictionary/o-r/", "/extras/dictionary/s/", "/extras/dictionary/t-z/"];           /* the Extras pages, e.g. "/extras/trips/". Saved when visited, never at install */
const LAZY=["/assets/extras.css?v=60270c5ccd98", "/assets/trips.js?v=60270c5ccd98", "/assets/watch.js?v=60270c5ccd98", "/assets/spots.js?v=60270c5ccd98", "/assets/confessional.js?v=60270c5ccd98", "/assets/rewatch.js?v=60270c5ccd98", "/assets/wwhl.js?v=60270c5ccd98", "/assets/dictionary.js?v=60270c5ccd98", "/assets/west.js?v=60270c5ccd98"];             /* the CSS and JS only Extras pages load, with this build's ?v=. Saved when first asked for */
const ASSETS=["/icon.svg","/apple-touch-icon.png","/site.webmanifest"];
const OFFLINE=`<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><title>Offline · Clubhouse Tonight</title>
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;background:#f1ecff;color:#1a1033;font:16px/1.5 system-ui,-apple-system,sans-serif;padding:24px}main{max-width:420px}h1{font-size:24px;margin:0 0 8px}p{color:#574c78;margin:0 0 18px}a{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;border-radius:99px;background:rgba(74,40,150,.08);border:1px solid rgba(52,28,110,.22);color:#1a1033;font-weight:700;text-decoration:none}
@media (prefers-color-scheme:dark){body{background:#08051c;color:#f8f5ff}p{color:#d6cfea}a{background:rgba(255,255,255,.1);border-color:rgba(255,255,255,.2);color:#f8f5ff}}</style></head>
<body><main><h1>You're offline</h1><p>This page isn't saved on this device yet. The schedule you last opened is.</p><a href="/">Open the saved schedule</a></main></body></html>`;
const offline=()=>new Response(OFFLINE,{status:503,headers:{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store"}});
/* only this build's cache is ever read, so a page never gets another build's copy of anything */
const saved=key=>caches.open(CACHE).then(c=>c.match(key));

self.addEventListener("install",e=>{
  e.waitUntil((async()=>{
    const c=await caches.open(CACHE);
    try{
      await Promise.all(SHARED.map(async u=>{
        const r=await fetch(u,{cache:"reload"});
        if(!r.ok||r.redirected)throw new Error("shared file not saved: "+u);
        await c.put(u,r);
      }));
    }catch(err){
      await caches.delete(CACHE);                                 /* leave no half-filled cache behind */
      throw err;                                                  /* the install fails; the old worker stays */
    }
    await Promise.all(PAGES.concat(ASSETS).map(u=>
      fetch(u,{cache:"reload"}).then(r=>{if(r.ok&&!r.redirected)return c.put(u,r)}).catch(()=>{})
    ));
    await self.skipWaiting();
  })());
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
    if(url.searchParams.has("v")){e.respondWith(fetch(req).catch(()=>saved(url.pathname).then(r=>r||offline())));return}
    e.respondWith((async()=>{
      const hit=await saved(url.pathname);
      if(hit)return hit;                                          /* instant: this build's copy */
      try{
        const r=await fetch(req);
        /* only the site's own pages are kept: the schedule pages and, once visited, the Extras pages.
           /extras/data/*.json, version.txt and the feeds are in neither list */
        if(r.ok&&!r.redirected&&(PAGES.includes(url.pathname)||LATER.includes(url.pathname)))(await caches.open(CACHE)).put(url.pathname,r.clone());
        return r;
      }catch(err){
        /* offline and this page isn't saved: say so plainly (never show the homepage under another page's address) */
        return offline();
      }
    })());
    return;
  }

  /* the shared CSS and JS: this build's saved copy, matched by the whole address (the ?v= is part of it) */
  const full=url.pathname+url.search;
  if(SHARED.includes(full)){e.respondWith(saved(full).then(r=>r||fetch(req)));return}
  /* the Extras CSS and JS: this build's saved copy, or the network's, kept for next time */
  if(LAZY.includes(full)){
    e.respondWith(saved(full).then(hit=>hit||fetch(req).then(async r=>{
      if(r.ok&&!r.redirected)(await caches.open(CACHE)).put(full,r.clone());
      return r;
    })));
    return;
  }
  if(ASSETS.includes(url.pathname)){e.respondWith(saved(url.pathname).then(r=>r||fetch(req)))}
  /* everything else (version.txt, schedule.json, calendar.ics, /extras/data/*.json…) stays live from the network */
});
