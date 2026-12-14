/* Clubhouse Tonight v2: the small script every v2 page shares. No libraries, no cookies. DESIGN.md sections 4, 6 and 9.
   What it does, in order:
     1. rows open and close; the bar's real height feeds every jump (--barH); a mouse lights a card's edge
     2. tap tracking: cookie-free, no personal data. An element says which event it is with data-track="<name>";
        this file fills in the details and hands them to Umami. /?me turns the owner's own visits off.
     3. a newer build: /version.txt is read every few minutes and the page reloads once onto it (/?v=<build>)
     4. the service worker (/sw.js) is registered and asked for a newer one; its "ct-build" message loads the page again, once
     5. More: the footer's links rise as a sheet from the tab bar
   The only requests it makes: /version.txt and /sw.js on this site, and the two analytics scripts on the live hostname. */
(function () {
  "use strict";
  var d = document, root = d.documentElement, loc = location, BUILD = root.getAttribute("data-build") || "";
  var txt = function (el) { return el ? el.textContent.trim().replace(/\s+/g, " ").slice(0, 60) : ""; };

  // ---- 2. tap tracking ----
  var UMAMI_ID = "cfb9dce1-a6ac-41b5-8f97-0c982d277fe9", CF_TOKEN = "e327c2f1f9b24f13bec12fed2dfbdeb0", DOMAINS = "clubhousetonight.com,www.clubhousetonight.com";
  var LIVE = DOMAINS.split(",").indexOf(loc.hostname) >= 0, me = false;
  try {
    if (new URLSearchParams(loc.search).has("me")) { localStorage.setItem("umami.disabled", "1"); loc.replace("/me"); return; }
    me = !!localStorage.getItem("umami.disabled");
  } catch (e) { }
  // a pre-rendered page counts only once it is shown
  var later = function (f) { d.prerendering ? d.addEventListener("prerenderingchange", f, { once: true }) : f(); };
  /* Each address is written out where it is loaded, on purpose: check N18 reads ".src = <address>" to prove the page
     loads from nowhere but this site and these two hosts. A helper that took the address as an argument would hide it. */
  if (!me && LIVE) later(function () {
    var c = d.createElement("script"); c.defer = true; c.src = "https://static.cloudflareinsights.com/beacon.min.js"; c.dataset.cfBeacon = JSON.stringify({ token: CF_TOKEN }); d.head.appendChild(c);
    var s = d.createElement("script"); s.defer = true; s.src = "https://cloud.umami.is/script.js"; s.dataset.websiteId = UMAMI_ID; s.dataset.domains = DOMAINS; d.head.appendChild(s);
  });
  var queue = [];
  var track = function (name, data) {
    try {
      if (window.umami && umami.track) { while (queue.length) { var x = queue.shift(); umami.track(x[0], x[1]); } umami.track(name, data); }
      else if (queue.length < 50) queue.push([name, data]);
    } catch (e) { }
  };
  window.ctTrack = track;
  var area = function (el) { var s = el.closest("details[id],section[id]"); return s ? s.id : "page"; };
  var night = function (el) { var c = el.closest("[data-date]"); return c ? c.getAttribute("data-date") : ""; };
  var host = function (el) { try { return new URL(el.href).hostname.replace(/^www\./, ""); } catch (e) { return ""; } };
  // a link's own words, without a small tag inside it
  var own = function (el) { return txt(el.firstChild && el.firstChild.nodeType === 3 ? el.firstChild : el); };
  var showOf = function (el) { var c = el.closest("[data-facts]"); return txt(c && c.querySelector('[data-fact="show"],[data-fact="title"]')) || own(el); };
  // a show's own page (also /wwhl and "holiday"): its taps are counted as v1's show pages counted them
  var show = d.body.getAttribute("data-show");
  var PROPS = {
    calendar_add: function (el) { return { app: el.getAttribute("data-app") }; },
    nav: function (el, h) { return { to: h.replace("#", "") || "top" }; },
    trailer: function (el) { return { show: showOf(el) }; },
    source: function (el) { return { host: host(el), area: area(el) }; },
    show_page: function (el, h) { return { to: h, area: area(el) }; },
    peacock: function (el) { return show ? { show: show, area: "show_page" } : { show: showOf(el), area: area(el), night: night(el) }; },
    show_page_nav: function (el) { return { from: show, to: txt(el) }; },
    show_link: function (el) { return { show: own(el), area: area(el) }; },
    // /about: v1 sent the name alone
    tiktok_click: function () { },
    // /developers: which feed file
    feed_click: function (el, h) { return { file: h }; },
  };
  d.addEventListener("click", function (e) {
    var el = e.target.closest && e.target.closest("[data-track],a");
    if (!el) return;
    var name = el.getAttribute("data-track"), h = el.getAttribute("href") || "";
    // 1. rows: tap anywhere on the row to open or close it
    if (name === "row_open") {
      var open = el.getAttribute("aria-expanded") !== "true";
      el.setAttribute("aria-expanded", String(open));
      if (open) track(name, { show: showOf(el), night: night(el), tonight: night(el) === window.ctToday });
      return;
    }
    if (PROPS[name]) return track(name, PROPS[name](el, h));
    if (!name && h && h.charAt(0) !== "#") track("outbound", { host: host(el), area: area(el) });
    /* view_switch, past_toggle and section_open are reported by the code that makes the change, once it is real */
  });
  // toggle does not bubble, so it is caught on the way down
  d.addEventListener("toggle", function (e) {
    var t = e.target;
    if (t.open && t.getAttribute && t.getAttribute("data-track") === "section_open") track("section_open", { id: t.id });
  }, true);
  if ("IntersectionObserver" in window) {
    var seen = {}, io = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting && !seen[en.target.id]) { seen[en.target.id] = 1; track("seen", { section: en.target.id }); io.unobserve(en.target); } });
    }, { threshold: .25 });
    d.querySelectorAll("section[id]").forEach(function (s) { io.observe(s); });
  }
  var gone = 0, t0 = Date.now();
  d.addEventListener("visibilitychange", function () {
    if (d.visibilityState === "hidden" && !gone) { gone = 1; var s = Math.round((Date.now() - t0) / 1000); track("engaged", { secs: s, bucket: s < 10 ? "<10s" : s < 30 ? "10-30s" : s < 120 ? "30s-2m" : "2m+" }); }
  });

  // ---- 1. the bar's height, and the light on a card's edge ----
  var bar = d.querySelector(".bar");
  var setBar = function () { if (bar) root.style.setProperty("--barH", bar.offsetHeight + "px"); };
  setBar();
  if (bar && "ResizeObserver" in window) new ResizeObserver(setBar).observe(bar); else addEventListener("resize", setBar);
  d.addEventListener("pointermove", function (e) {
    var c = e.pointerType === "mouse" && e.target.closest && e.target.closest(".card");
    if (c) { var r = c.getBoundingClientRect(); c.style.setProperty("--mx", e.clientX - r.left + "px"); c.style.setProperty("--my", e.clientY - r.top + "px"); }
  }, { passive: true });

  // ---- 3. a newer build went live (a schedule fix or a design update): reload once ----
  /* Matters most for a page saved to the Home Screen, which can stay open for days with no pull-to-refresh.
     The ?v= on the reload skips any saved copy of the old page, and is taken off the address again on arrival. */
  try { var u = new URL(loc.href); if (u.searchParams.has("v")) { u.searchParams.delete("v"); history.replaceState(null, "", u.pathname + u.search + u.hash); } } catch (e) { }
  /* Never a plain reload: Chrome may answer one with the copy of this page it loaded ahead of time (the speculation
     rules), which is the old build again. An address with the new ?v= has no such copy. */
  var fresh = function (v) { var n = new URL(loc.href); n.searchParams.set("v", v); loc.replace(n.pathname + n.search + n.hash); };
  var last = 0;
  var checkBuild = function () {
    if (!BUILD || Date.now() - last < 60000 || loc.protocol === "file:") return;
    last = Date.now();
    fetch("/version.txt", { cache: "no-store" }).then(function (r) { return r.ok ? r.text() : ""; }).then(function (v) {
      v = v.trim();
      if (!/^[0-9a-f]{12}$/.test(v) || v === BUILD) return;
      // no storage: never reload by itself
      try { if (sessionStorage.getItem("ctReloadFor") === v) return; sessionStorage.setItem("ctReloadFor", v); } catch (e) { return; }
      fresh(v);
    }).catch(function () { });
  };
  window.ctCheckBuild = checkBuild;
  setInterval(checkBuild, 3 * 60000);
  d.addEventListener("visibilitychange", function () { if (d.visibilityState === "visible") checkBuild(); });
  addEventListener("pageshow", function (e) { if (e.persisted) checkBuild(); });

  // ---- 4. the service worker: pages open at once from this build's saved copy ----
  if ("serviceWorker" in navigator && (loc.protocol === "https:" || loc.hostname === "localhost" || loc.hostname === "127.0.0.1")) {
    var had = !!navigator.serviceWorker.controller;
    navigator.serviceWorker.addEventListener("message", function (e) {
      if (e.data && e.data.type === "ct-build" && had) {
        try { if (sessionStorage.getItem("ctSwFor") === e.data.build) return; sessionStorage.setItem("ctSwFor", e.data.build); } catch (x) { return; }
        fresh(e.data.build);
      }
    });
    // a page Chrome loaded ahead of time never passed through the worker, so nothing looked for a newer one: ask here
    var go = function () { navigator.serviceWorker.register("/sw.js").then(function (r) { if (had) return r.update(); }).catch(function () { }); };
    d.readyState === "complete" ? go() : addEventListener("load", go, { once: true });
  }

  // ---- 5. More: the footer's links, lifted into a sheet ----
  /* More is a real link to the footer's links (#menu). Where the browser has popovers, a tap lifts that same list
     into a sheet instead: Esc or a tap outside closes it, and the list goes back to the footer. Nothing is copied.
     Where the focus goes follows the hand that opened it (D-42). From the keyboard: the first link, and back to More at the
     end, each with its ring. From a finger or a mouse: the sheet itself, and back to More, neither with a ring (data-tap,
     until the next key is pressed). Safari rings whatever a script focuses, even after a tap: that drew the blue outline on "Shows". */
  var more = d.getElementById("menu"), mb = d.querySelector('.tabs [href="#menu"]'), shut = 0, went, keys = 1;
  if (more && mb && more.showPopover) {
    d.addEventListener("pointerdown", function () { keys = 0; }, true);
    d.addEventListener("keydown", function () { keys = 1; mb.removeAttribute("data-tap"); }, true);
    mb.addEventListener("click", function (e) {
      e.preventDefault();
      // A tap on More while the sheet is open is a tap outside the sheet, so the browser has just closed it: leave it closed.
      if (more.popover || e.timeStamp - shut < 60) { if (more.matches(":popover-open")) more.hidePopover(); return; }
      more.style.setProperty("--mr", innerWidth - mb.getBoundingClientRect().right + "px");
      more.popover = "auto"; more.showPopover();
    });
    more.addEventListener("toggle", function (e) {
      var open = e.newState === "open";
      mb.setAttribute("aria-expanded", String(open));
      if (open) { if (!keys) more.tabIndex = -1; return (keys ? more.querySelector("a") : more).focus({ preventScroll: true }); }
      // closed: the list is plain footer links again. The keyboard goes back to More, unless a link in the sheet was followed.
      shut = e.timeStamp; more.removeAttribute("popover");
      if (!went && more.contains(d.activeElement)) { if (!keys) mb.setAttribute("data-tap", ""); mb.focus({ preventScroll: true }); }
      more.removeAttribute("tabindex");
      went = 0;
    });
    more.addEventListener("click", function () { if (more.popover) { went = 1; more.hidePopover(); } });
  }
})();
