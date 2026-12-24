/* Clubhouse Extras Watch guide: the planner, live (Phase 4B). Loaded by /extras/watch/ only, after plan.js (the
   math) and watch.js in src/render/ (the HTML), all three inside /assets/watch.js.

   The page arrives with the default plan already in it, with night numbers instead of dates. This script:
     1. reads the choices saved on this device (localStorage "hwg") and the ones in the page link
        (?f=&start=&pace=&nights=&time=), the same names main's page used, so a saved or shared plan still opens;
     2. loads /extras/data/watch.json and redraws the plan card, the itinerary, the city bars and the numbers on
        every change, turning night numbers into dates from today;
     3. makes the timeline work from the keyboard: one Tab stop; Up and Down move between franchises, Left and
        Right walk a franchise's seasons, Home and End jump to its first and last, Enter or Space plans it.
   It sends nothing anywhere and reports no event: none of the site's 19 names fits a planner control. It writes the
   address with History.prototype's own replaceState: the analytics script wraps history.replaceState to count a
   page view on every change, and a choice in the planner is not a new page (AN-02). A campaign tag in the address
   (utm_*, ref) is kept (AN-03). */
(function () {
  "use strict";
  var d = document, $ = function (id) { return d.getElementById(id); }, W = CTWatch, N = W.N, D, by = Object.create(null);   // no inherited names: ?f=constructor is not a franchise
  var REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var S = { f: "all", rec: true, pace: 2, nights: 5, st: true };
  try { var saved = JSON.parse(localStorage.getItem("hwg") || "{}"); ["f", "rec", "pace", "nights", "st"].forEach(function (k) { if (k in saved) S[k] = saved[k]; }); } catch (e) { }
  var Q = new URLSearchParams(location.search);
  var int = function (v, hi) { v = +v; return Number.isInteger(v) && v >= 1 && v <= hi ? v : 0; };   // the sliders' whole numbers only: 2.5 is no pace
  if (Q.has("start")) S.rec = Q.get("start") !== "s1";
  if (int(Q.get("pace"), 6)) S.pace = int(Q.get("pace"), 6);
  if (int(Q.get("nights"), 7)) S.nights = int(Q.get("nights"), 7);
  if (Q.has("time")) S.st = Q.get("time") !== "tv";
  S.rec = !!S.rec; S.st = !!S.st;
  S.pace = int(S.pace, 6) || 2;
  S.nights = int(S.nights, 7) || 5;

  // ---- dates: night numbers become days counted from today, on this device's own calendar ----
  var T0 = new Date(); T0.setHours(0, 0, 0, 0);
  var Y = T0.getFullYear(), MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function day(n) { var x = new Date(T0); x.setDate(x.getDate() + n); return x; }
  function fd(x, yr) { return MON[x.getMonth()] + " " + x.getDate() + (yr || x.getFullYear() !== Y ? ", " + x.getFullYear() : ""); }
  function span(a, b) { return a === b ? fd(day(a)) : fd(day(a)) + " – " + fd(day(b)); }
  function dates(root) {
    root.querySelectorAll("[data-d0]").forEach(function (t) { t.textContent = span(+t.dataset.d0, +t.dataset.d1); });
    root.querySelectorAll("[data-d]").forEach(function (t) { t.textContent = fd(day(+t.dataset.d), true); });
  }

  // ---- the plan ----
  function save() {
    try { localStorage.setItem("hwg", JSON.stringify(S)); } catch (e) { }
    var q = new URLSearchParams({ f: S.f, start: S.rec ? "rec" : "s1", pace: S.pace, nights: S.nights, time: S.st ? "stream" : "tv" });
    new URLSearchParams(location.search).forEach(function (v, k) { if (/^(utm_|ref$)/.test(k)) q.append(k, v); });   // a campaign tag stays (AN-03)
    try { History.prototype.replaceState.call(history, null, "", "?" + q + location.hash); } catch (e) { }
  }
  var sayT;
  function render(announce) {
    var p = XPlan.plan(D, S), o = { pace: S.pace, nights: S.nights, st: S.st };
    var t = $("ticket");
    t.className = "tkt card" + (S.f === "all" ? "" : " k-" + S.f);   // a franchise's plan is lit by its own colour
    t.innerHTML = W.ticket(D, S, p); $("itin").innerHTML = W.itinerary(D, p); dates(t); dates($("itin"));
    $("itin-note").textContent = W.note(S);
    d.querySelectorAll("#chips [data-k]").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.k === S.f); });
    d.querySelectorAll("#tl .tr").forEach(function (r) { r.classList.toggle("sel", r.dataset.k === S.f); });
    $("p-rec").setAttribute("aria-pressed", S.rec); $("p-one").setAttribute("aria-pressed", !S.rec);
    $("m-st").setAttribute("aria-pressed", S.st); $("m-tv").setAttribute("aria-pressed", !S.st);
    $("pace").value = S.pace; $("nights").value = S.nights; $("pace-v").textContent = S.pace; $("nights-v").textContent = S.nights;
    $("lb-sub").textContent = W.barsSub(S); $("bars").innerHTML = W.bars(D, S);
    $("facts").innerHTML = W.facts(D, S, XPlan.plan(D, Object.assign({}, o, { f: "all", rec: false })), XPlan.plan(D, Object.assign({}, o, { f: "all", rec: true })));
    save();
    if (announce) {
      clearTimeout(sayT);
      sayT = setTimeout(function () { $("say").textContent = (S.f === "all" ? "Every franchise" : by[S.f].n) + ": " + N(p.episodes) + " episodes, " + W.H(p.hours) + " hours. You'd finish " + fd(day(p.finishDay), true) + "."; }, 350);
    }
  }
  /* A franchise was picked. from: the list it was picked in ("#chips", "#bars", "#tl"); keep: the control to hold the focus on. */
  function pick(k, from, keep) {
    S.f = k; render(true);
    var b = keep && keep.isConnected ? keep : d.querySelector(from + ' [data-k="' + k + '"]' + (from === "#tl" ? " .tl-lab" : ""));
    if (b) b.focus({ preventScroll: true });
    if (from !== "#chips") $("plan").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
  }

  // ---- the timeline: today's line, and the keyboard ----
  function now() {
    var tl = d.querySelector("#tl .tl"), m = tl && tl.querySelector(".now"); if (!m) return;
    var y0 = +tl.dataset.y0, y1 = +tl.dataset.y1, ty = Y + (T0 - new Date(Y, 0, 1)) / 31557600000; if (ty < y0 || ty > y1) return;
    m.style.setProperty("--t", (ty - y0) / (y1 - y0)); m.hidden = false;
  }
  function keys() {
    var tl = d.querySelector("#tl .tl"); if (!tl) return;
    var rows = [].slice.call(tl.querySelectorAll(".tr")), tip = $("tl-say");
    var items = rows.map(function (r) { return [r.querySelector(".tl-lab")].concat([].slice.call(r.querySelectorAll(".b"))); });
    tl.setAttribute("role", "group");
    tl.setAttribute("aria-label", "Timeline of every season, one row per franchise. Up and Down arrows move between franchises, Left and Right between seasons, Home and End to the first and last season. Enter plans that franchise. The season table below has every number.");
    items.forEach(function (row, i) {
      row[0].tabIndex = i ? -1 : 0;   // one Tab stop for the whole timeline
      row.slice(1).forEach(function (b) { b.tabIndex = -1; b.setAttribute("role", "button"); b.setAttribute("aria-label", b.title.replace(/ S(\d+):/, " Season $1:")); });
    });
    var cur = items[0][0];
    function at(el) { if (el !== cur) { cur.tabIndex = -1; cur = el; el.tabIndex = 0; } tip.textContent = el.classList.contains("b") ? el.getAttribute("aria-label") : ""; }
    function mid(el) { var r = el.getBoundingClientRect(); return r.left + r.width / 2; }
    function nearest(row, el) { var x = mid(el), best = row[1]; row.slice(1).forEach(function (b) { if (Math.abs(mid(b) - x) < Math.abs(mid(best) - x)) best = b; }); return best; }
    tl.addEventListener("focusin", function (e) { var el = e.target.closest(".tl-lab,.b"); if (el) at(el); });
    tl.addEventListener("click", function (e) {
      var el = e.target.closest(".tl-lab,.b"); if (!el) return;
      if (el.classList.contains("b")) { el.focus({ preventScroll: true }); at(el); }   // a tap on a season says which one it is
      else if (D) pick(el.closest(".tr").dataset.k, "#tl", el);
    });
    tl.addEventListener("keydown", function (e) {
      var el = e.target.closest(".tl-lab,.b"); if (!el || e.altKey || e.ctrlKey || e.metaKey) return;
      var r = rows.indexOf(el.closest(".tr")), row = items[r], i = row.indexOf(el), k = e.key, to;
      if (k === "ArrowRight") to = row[Math.min(i + 1, row.length - 1)];
      else if (k === "ArrowLeft") to = row[Math.max(i - 1, 0)];
      else if (k === "Home") to = row[1];
      else if (k === "End") to = row[row.length - 1];
      else if (k === "ArrowDown" || k === "ArrowUp") { var n = items[r + (k === "ArrowDown" ? 1 : -1)]; to = n ? (i ? nearest(n, el) : n[0]) : el; }
      else if ((k === "Enter" || k === " ") && i) { e.preventDefault(); if (D) pick(rows[r].dataset.k, "#tl", el); return; }   // on a franchise's name the button's own click does it
      else return;
      e.preventDefault(); to.focus(); at(to);
    });
  }

  function start(data) {
    D = data;
    D.forEach(function (f) {
      by[f.k] = f;
      f.s.forEach(function (s) { if (s[5] && s[3]) { var p = s[3].split("-"); if (new Date(+p[0], p[1] - 1, +p[2]) < T0) s[5] = 0; } });   // a season whose finale has passed is no longer airing
      if (/^Airing now/.test(f.st) && !f.s.some(function (s) { return s[5]; })) f.st = "Between seasons";
    });
    var f = (Q.get("f") || "").toLowerCase();   // ?f=RHONY is RHONY
    if (f === "all" || by[f]) S.f = f;
    if (S.f !== "all" && !by[S.f]) S.f = "all";
    $("chips").addEventListener("click", function (e) { var b = e.target.closest("[data-k]"); if (b) pick(b.dataset.k, "#chips"); });
    $("bars").addEventListener("click", function (e) { var b = e.target.closest("[data-k]"); if (b) pick(b.dataset.k, "#bars"); });
    $("p-rec").onclick = function () { S.rec = true; render(true); }; $("p-one").onclick = function () { S.rec = false; render(true); };
    $("m-st").onclick = function () { S.st = true; render(true); }; $("m-tv").onclick = function () { S.st = false; render(true); };
    $("pace").oninput = function (e) { S.pace = +e.target.value; render(true); }; $("nights").oninput = function (e) { S.nights = +e.target.value; render(true); };
    render(false);
  }
  /* The planner's numbers did not arrive (UX-11): the plan in the page stays, its dates are filled in, and the controls,
     which would do nothing now, say why and are turned off. */
  function failed() {
    var c = d.querySelector(".ctl"), p = d.createElement("p");
    if (!c) return;
    p.className = "note off"; p.setAttribute("role", "status");
    p.textContent = navigator.onLine === false ? "You're offline. Open this page again when you're back online to change the plan." : "The planner couldn't load. Reload the page to try again.";
    c.insertBefore(p, c.firstChild);
    c.querySelectorAll("button,input").forEach(function (b) { b.disabled = true; });
  }
  function go() {
    keys(); now();
    fetch("/extras/data/watch.json").then(function (r) { return r.json(); }).then(start).catch(function (e) {
      if (window.console) console.error(e);   // a page error is said, never swallowed (UX-10)
      dates(d);
      if (!D) failed();
    });
  }
  if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", go); else go();
})();
