/* Clubhouse Tonight v2: the homepage's own script. The build puts it in /assets/home.js right after the render code
   (src/render/schedule.js), and the page loads the shared script (/assets/site.js) first.
   The built page already shows tonight and the 7 nights on Bravo, so this file redraws only when it has to (PLAN 4.4):
     - the page was opened with /?view=peacock, or the Peacock view was picked last time
     - the TV day rolled over at 6:00 AM ET since the build, or something just went on the air
     - the Bravo / Peacock switch or "Past 7 days" was tapped, or a tile for an earlier day in the day strip
   It fills the Tonight card's pill ("Starts in 20 min") every minute; the built page leaves it empty, so a page with no
   script never shows a count that has gone stale.
   It also keeps the countdowns ticking, drops premieres and events once their day has passed, remembers which
   folds were open, says when the page is offline or out of date, and copies the calendar link. */
(function () {
  "use strict";
  var d = document, R = window.CTRender, box = d.getElementById("ct-data"), $ = function (id) { return d.getElementById(id); };
  if (!R || !box) return;
  var C = JSON.parse(box.textContent), S = R.schedule(C.D, C.pages), track = window.ctTrack || function () { };
  // the time by the viewer's Bravo feed: 3 hours back on the West Coast (src/ui/west.js)
  var clock = function () { return Date.now() - R.lag; };
  // drawn: what the page shows right now
  var view = "bravo", past = false, drawn = { day: C.day, view: "bravo", past: false, sig: C.sig };
  try { var q = new URLSearchParams(location.search).get("view"); view = q === "peacock" || q === "bravo" ? q : localStorage.getItem("ctView") === "peacock" ? "peacock" : "bravo"; } catch (e) { }
  var reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* a view transition where the browser has them; the change always happens, even if a transition stalls */
  var vt = function (f) {
    if (!d.startViewTransition || reduce) return f();
    var done = false, run = function () { if (!done) { done = true; f(); } };
    try { d.startViewTransition(run); } catch (e) { run(); }
    setTimeout(run, 350);
  };

  /* premieres and events leave the page once their day has passed; a countdown shows what is left */
  function tidy(day) {
    d.querySelectorAll("[data-until]").forEach(function (el) { el.hidden = el.getAttribute("data-until") < day; });
    var none = $("noprem"), ev = $("s-events");
    if (none) none.hidden = !!d.querySelector("#prem .prem:not([hidden])");
    if (ev) ev.hidden = !ev.querySelector(".ep:not([hidden])");
  }
  /* the Tonight card's pill, and the day strip opening with today's tile in the middle */
  function pill() { var el = $("tp"), s = el && view === "bravo" ? S.soon(clock()) : ""; if (el) { el.textContent = s; el.hidden = !s; el.classList.toggle("live", s.indexOf("On now") === 0); } }
  /* Afterglow step 7: the page's light in tonight's show colours (a quiet night: pink and purple, by CSS) */
  function light() {
    var c = d.querySelector(".day.now.glow"), b = d.body, g = function (k) { return c ? c.style.getPropertyValue(k) : ""; };
    b.classList.toggle("tn", !!c);
    b.style.setProperty("--lt1", g("--a1")); b.style.setProperty("--lt2", g("--a2"));
    b.style.setProperty("--dk1", g("--b1")); b.style.setProperty("--dk2", g("--b2"));
  }
  /* the strip's current tile, or the one the keyboard has just reached, in the middle (a browser leaves a tile alone that is only partly off the screen; audit A11Y-10) */
  function centre(t) { var s = d.querySelector(".strip"), c = t || s && s.querySelector("[aria-current]"); if (c) s.scrollLeft = c.offsetLeft - (s.clientWidth - c.offsetWidth) / 2; }
  d.addEventListener("focusin", function (e) { if (e.target.matches(".dt:focus-visible")) centre(e.target); });
  function tick() {
    var now = clock();
    pill();
    d.querySelectorAll(".count").forEach(function (el) {
      var t = R.count(el.getAttribute("data-date"), el.getAttribute("data-time"), now), tm = el.getAttribute("data-time");
      el.innerHTML = R.countHtml(t); el.classList.toggle("c2", t.length === 2);
      // once it has started, the tiles go (they read "0 hrs 0 min" until 6 AM otherwise; audit UX-06)
      el.hidden = !!tm && now >= R.etMs(el.getAttribute("data-date"), tm);
    });
  }
  /* stale or offline: say so, with the date of the copy on screen */
  function stale() {
    var off = navigator.onLine === false, old = R.diff(C.D.UPDATED, R.today(clock())) > 2, el = $("stale");
    el.textContent = off ? "Offline · saved " + R.md(C.D.UPDATED) : old ? "Refresh overdue" : ""; el.hidden = !(off || old);
  }

  function draw(keep) {
    var now = clock(), pk7 = view === "peacock", day = R.today(now, pk7), w = R.words(view, past), days = $("days");
    var open = keep ? [].map.call(days.querySelectorAll('[aria-expanded="true"]'), function (b) { return b.getAttribute("aria-controls"); }) : null;
    days.innerHTML = S.days(now, view, past);
    if (open) days.querySelectorAll("[aria-controls]").forEach(function (b) { b.setAttribute("aria-expanded", String(open.indexOf(b.getAttribute("aria-controls")) >= 0)); });
    if (day !== drawn.day || view !== drawn.view) $("lu").innerHTML = S.lineup(now, view);
    $("wkH").textContent = w.h1; $("lede").textContent = w.lede; $("luT").textContent = w.lineup; $("week").setAttribute("aria-label", w.label);
    $("today").textContent = R.dmd(day);
    d.body.classList.toggle("pkview", pk7); days.classList.toggle("nopk", pk7);
    d.querySelectorAll(".seg button").forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-v") === view)); });
    $("pastB").innerHTML = past ? R.ICO.back + "<span>Back to tonight</span>" : R.ICO.clock + "<span>Past 7 days</span>";
    drawn = { day: day, view: view, past: past, sig: S.sig(now) };
    window.ctToday = day;
    tidy(day); stale(); pill(); centre(); light();
  }
  /* keep an open tab current: redraw when the TV day changes, or when "On now" changes in the Bravo view */
  function freshen() {
    var now = clock();
    if (R.today(now, view !== "bravo") !== drawn.day) return draw(false);
    if (view !== "bravo" || past || S.sig(now) === drawn.sig) return;
    var f = d.activeElement, key = f && f.closest && f.closest("#days") ? (f.getAttribute("aria-controls") || f.getAttribute("href")) : null;
    draw(true);
    if (key) { var el = [].filter.call(d.querySelectorAll("#days [aria-controls],#days a[href]"), function (x) { return (x.getAttribute("aria-controls") || x.getAttribute("href")) === key; })[0]; if (el) el.focus({ preventScroll: true }); }
  }
  /* right at the next 6:00 AM, not up to a few minutes late */
  function atSix() {
    var n = R.ny(clock()), next = R.etMs(n.h < 6 ? n.d : R.addDays(n.d, 1), "06:00");
    setTimeout(function () { freshen(); atSix(); }, Math.max(1000, next - clock() + 1500));
  }

  window.ctToday = C.day;
  if (view !== "bravo" || R.today(clock()) !== C.day || S.sig(clock()) !== C.sig) draw(false); else { tidy(C.day); stale(); centre(); light(); }
  tick(); setInterval(tick, 60000);
  atSix(); setInterval(freshen, 3 * 60000);
  /* back on screen: a phone stops the timers of a tab it is not showing, so the pill and the countdowns are redone too */
  var back = function () { freshen(); tick(); };
  d.addEventListener("visibilitychange", function () { if (d.visibilityState === "visible") back(); });
  addEventListener("pageshow", function (e) { if (e.persisted) back(); });
  // src/ui/west.js turns the page to the Pacific feed
  window.ctFeed = function (ms) { R.lag = ms; draw(false); tick(); };
  addEventListener("offline", stale); addEventListener("online", stale);

  d.querySelectorAll(".seg button").forEach(function (b) {
    b.addEventListener("click", function () {
      var v = b.getAttribute("data-v");
      if (view === v) return;
      view = v; try { localStorage.setItem("ctView", view); } catch (e) { }
      vt(function () { draw(false); });
      track(b.getAttribute("data-track"), { to: view });
    });
  });
  $("pastB").addEventListener("click", function () {
    past = !past;
    vt(function () {
      draw(false);
      /* on: start at the oldest past night. off ("Back to tonight"): bring Tonight back into view */
      var to = d.querySelector(past ? "#days .day" : "#days .day.now");
      if (to && (past || to.getBoundingClientRect().top < 0)) to.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: past ? "nearest" : "start" });
    });
    track(this.getAttribute("data-track"), { on: past, view: view });
  });

  /* Go to one night's card, by its id ("n-2026-12-14"). An earlier day has no card yet, so Past 7 days is turned on first.
     Everything that moves between nights calls this: the day strip, Past 7 days in the More sheet, and one day a swipe
     (a later feature, D-32: it only has to work out which night is next and call goNight). */
  var goNight = function (id) {
    var go = function () {
      var to = $(id);
      if (to) { to.tabIndex = -1; to.focus({ preventScroll: true }); to.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" }); }
    };
    if ($(id)) return go();
    past = true; vt(function () { draw(false); go(); });
  };
  /* the day strip: a tile jumps to its day's card */
  $("days").addEventListener("click", function (e) {
    var a = e.target.closest ? e.target.closest(".dt") : null;
    if (!a) return;
    e.preventDefault();
    goNight(a.getAttribute("href").slice(1));
  });
  /* Past 7 days in the More sheet (#past, from any page): the earlier nights come on and the page goes to the oldest one.
     #past then leaves the address: a second tap on the same address would change nothing, so the browser would not say a word. */
  var toPast = function () {
    if (location.hash === "#past") {
      var o = d.querySelector(".strip .dt"); if (o) goNight(o.getAttribute("href").slice(1));
      // the prototype's own replaceState: Umami wraps history.replaceState and would count this as a page view (audit AN-02)
      try { History.prototype.replaceState.call(history, history.state, "", location.pathname + location.search); } catch (e) { }
    }
  };
  addEventListener("hashchange", toPast); toPast();
  /* a link to a fold ("Sources" in an open row) opens it */
  var unfold = function () { var f = location.hash.length > 1 && d.getElementById(location.hash.slice(1)); if (f && f.tagName === "DETAILS") f.open = true; };
  addEventListener("hashchange", unfold); unfold();

  /* folds stay open between visits */
  var openIds = []; try { openIds = JSON.parse(localStorage.getItem("bravoOpen") || "[]"); } catch (e) { }
  if (!Array.isArray(openIds)) openIds = [];
  d.querySelectorAll("details.fold").forEach(function (f) {
    if (openIds.indexOf(f.id) >= 0) f.open = true;
    f.addEventListener("toggle", function () { try { localStorage.setItem("bravoOpen", JSON.stringify([].map.call(d.querySelectorAll("details.fold[open]"), function (x) { return x.id; }))); } catch (e) { } });
  });

  /* the calendar card's "Copy link": a failed copy shows the link to select instead (DESIGN 4.9) */
  var cb = $("calCopy"), st = $("calSt"), timer = 0;
  cb.addEventListener("click", function () {
    var u = d.querySelector(".cal a").href.replace("webcal", "https");
    var done = function (ok) {
      clearTimeout(timer);
      if (ok) { cb.textContent = "Link copied ✓"; st.textContent = "Calendar link copied."; timer = setTimeout(function () { cb.textContent = "Copy link"; st.textContent = ""; }, 2500); }
      else { cb.textContent = "Copy link"; st.innerHTML = 'Couldn\'t copy. Select the link and copy it:<input class="inp" readonly aria-label="Calendar link" value="' + u + '">'; var i = st.querySelector("input"); i.addEventListener("focus", function () { i.select(); }); i.focus(); }
    };
    try { navigator.clipboard.writeText(u).then(function () { done(true); }, function () { done(false); }); } catch (e) { done(false); }
  });
})();
