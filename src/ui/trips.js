/* Trip Atlas (/extras/trips/): the map, the trip card, the charts and the list. Built to /assets/trips.js.
   Main's script (it sat inside extras/src/trips.html) moved out of the page, with three changes (PLAN, Phase 4):
     1. A stop we could not verify gets no pin until "+ Unverified" is picked; the Pins tile says how many are hidden.
     2. The map works from the keyboard: the pins are one stop in the Tab order, the arrow keys move from pin to pin,
        Enter or Space opens the trip, plus and minus zoom, 0 shows the whole world, Escape closes the trip.
     3. Pins wear each show's schedule colours, which the page hands over in its #shows block (src/pages/extras/shows.json).
   The numbers, the sentences and the saved choices (localStorage "ctmap3") are main's, unchanged.
   The map is a plain SVG drawn from /extras/data/world.json: no map library, no tiles, nothing from another site.
   The address names the open trip (#rhony-3-026), written with History.prototype's own replaceState: Umami wraps
   history.replaceState to count a page view, and opening a trip is not a new page (AN-02). */
(function () {
  "use strict";
  var d = document, $ = function (id) { return d.getElementById(id); };
  var NAME = { RHOBH: "Beverly Hills", RHONY: "New York", RHOA: "Atlanta", RHOSLC: "Salt Lake City", RHOP: "Potomac", RHOC: "Orange County", RHOM: "Miami", RHONJ: "New Jersey", RHOD: "Dallas", RHODubai: "Dubai", RHUGT: "Ultimate Girls Trip" };
  var HOME = { RHOBH: [34.07, -118.4], RHONY: [40.71, -74.0], RHOA: [33.75, -84.39], RHOSLC: [40.76, -111.89], RHOP: [39.02, -77.2], RHOC: [33.64, -117.6], RHOM: [25.76, -80.19], RHONJ: [40.9, -74.2], RHOD: [32.78, -96.8], RHODubai: [25.2, 55.27] };
  var KEYS = Object.keys(NAME), FIRST = 12;
  var COL = {};
  try { COL = JSON.parse($("shows").textContent); } catch (e) { }
  var cv = function (k) { var c = COL[k] || ["#beb4da", "#574c78"]; return "--c1:" + c[0] + ";--c2:" + c[1] + (c[2] ? ";--n1:" + c[2] : ""); };   // a third colour is the show's neon one, worn in dark mode
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var fmt = function (n) { return Number(n).toLocaleString("en-US"); };
  var RM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var safeUrl = function (u) { return /^https:\/\//.test(u) ? u : "#"; };
  var trips = [], on = new Set(KEYS), sure = true, cur = null, order = [], showAll = false, hiddenPins = 0;
  var st = (function () { try { return JSON.parse(localStorage.getItem("ctmap3") || "{}"); } catch (e) { return {}; } })();
  var save = function () { try { localStorage.setItem("ctmap3", JSON.stringify({ off: KEYS.filter(function (k) { return !on.has(k); }), season: $("season").value, sure: sure })); } catch (e) { } };
  var mi = function (a, b) { var R = 3958.8, r = Math.PI / 180, d1 = (b[0] - a[0]) * r, d2 = (b[1] - a[1]) * r, x = Math.pow(Math.sin(d1 / 2), 2) + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.pow(Math.sin(d2 / 2), 2); return 2 * R * Math.asin(Math.sqrt(x)); };

  /* ---------- the map: equirectangular, pan and zoom ---------- */
  var K = 1000 / 360, LATTOP = 84, LATBOT = -58, WW = 1000, WH = (LATTOP - LATBOT) * K;
  var P = function (lat, lng) { return [(lng + 180) * K, (LATTOP - lat) * K]; };
  var svg = $("map"), V = { x: 0, y: 0, w: WW, h: WH }, ASKED = V;   // V is what shows; ASKED is the view before it was fitted to the map's shape
  function fitAspect(v) { var r = svg.clientWidth / svg.clientHeight || 2, w = v.w, h = v.h, cx = v.x + w / 2, cy = v.y + h / 2; if (w / h > r) h = w / r; else w = h * r; return { x: cx - w / 2, y: cy - h / 2, w: w, h: h }; }
  function clampV(v) { var w = Math.min(Math.max(v.w, WW / 40), WW * 1.6), h = v.h * w / v.w; return { x: Math.min(Math.max(v.x, -w * .5), WW - w * .5), y: Math.min(Math.max(v.y, -h * .5), WH - h * .5), w: w, h: h }; }
  function setV(v) { ASKED = v; V = clampV(fitAspect(v)); svg.setAttribute("viewBox", V.x + " " + V.y + " " + V.w + " " + V.h); sizePins(); }
  function pinsOf(id) { return [].slice.call(d.querySelectorAll("#pins circle")).filter(function (c) { return id === undefined || c.getAttribute("data-id") === id; }); }
  function sizePins() {
    var s = svg.clientWidth ? V.w / svg.clientWidth : 1;
    pinsOf().forEach(function (c) { c.setAttribute("r", (+c.getAttribute("data-r0") + (c.getAttribute("data-id") === cur ? 4 : 0)) * s); });
    [].forEach.call(d.querySelectorAll("#arcs .home"), function (c) { c.setAttribute("r", 4 * s); });
    var f = d.activeElement; if (halo && halo.classList.contains("on") && f && f.matches && f.matches("#pins circle")) haloOn(f);   // the ring follows a zoom
  }
  function animateTo(t) {
    if (RM) { setV(t); return; }
    var a = { x: V.x, y: V.y, w: V.w, h: V.h }, b = clampV(fitAspect(t)), t0 = null, dur = 700;
    requestAnimationFrame(function step(n) {
      if (t0 === null) t0 = n;
      var p = Math.min(1, (n - t0) / dur), e = p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      setV({ x: a.x + (b.x - a.x) * e, y: a.y + (b.y - a.y) * e, w: a.w + (b.w - a.w) * e, h: a.h + (b.h - a.h) * e });
      if (p < 1) requestAnimationFrame(step); else ASKED = t;
    });
  }
  function zoomAt(f, px, py) { var r = svg.getBoundingClientRect(), mx = V.x + (px - r.left) / r.width * V.w, my = V.y + (py - r.top) / r.height * V.h; setV({ x: mx - (mx - V.x) / f, y: my - (my - V.y) / f, w: V.w / f, h: V.h / f }); }
  function globe() { return { x: 0, y: WH * .02, w: WW, h: WH * .85 }; }
  function world() { var r = svg.clientWidth / svg.clientHeight || 2; if (r < .9) { var a = P(56, -128), b = P(12, -58); return { x: a[0], y: a[1], w: b[0] - a[0], h: b[1] - a[1] }; } return globe(); }
  function land(geo) {
    var out = "";
    var ring = function (r) { var s = "", prev = null; r.forEach(function (c) { var p = P(Math.max(LATBOT - 5, Math.min(LATTOP + 5, c[1])), c[0]); s += (prev === null || Math.abs(c[0] - prev) > 180 ? "M" : "L") + p[0].toFixed(1) + "," + p[1].toFixed(1); prev = c[0]; }); return s + "Z"; };
    geo.features.forEach(function (f) {
      var g = f.geometry; if (!g) return;
      var polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
      polys.forEach(function (p) { if (Math.max.apply(null, p[0].map(function (c) { return c[1]; })) < -55) return; p.forEach(function (r) { out += ring(r); }); });
    });
    $("land").innerHTML = '<path d="' + out + '"/>';
  }
  /* drag to move, pinch to zoom */
  var pts = new Map(), moved = 0, startV = null, startMid = null, startDist = 0;
  var two = function (a) { return [(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2]; };
  var vals = function () { var a = []; pts.forEach(function (v) { a.push(v); }); return a; };
  svg.addEventListener("pointerdown", function (e) { try { svg.setPointerCapture(e.pointerId); } catch (x) { } pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; startV = { x: V.x, y: V.y, w: V.w, h: V.h }; var a = vals(); startMid = a.length > 1 ? two(a) : a[0]; startDist = a.length > 1 ? Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]) : 0; svg.classList.add("drag"); });
  svg.addEventListener("pointermove", function (e) {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    var a = vals(), r = svg.getBoundingClientRect(), mid = a.length > 1 ? two(a) : a[0], f = 1;
    moved = Math.max(moved, Math.hypot(mid[0] - startMid[0], mid[1] - startMid[1]));
    if (a.length > 1 && startDist) { f = Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]) / startDist; moved = 99; }
    var w = startV.w / f, h = startV.h / f, ax = startV.x + (startMid[0] - r.left) / r.width * startV.w, ay = startV.y + (startMid[1] - r.top) / r.height * startV.h;
    setV({ x: ax - (mid[0] - r.left) / r.width * w, y: ay - (mid[1] - r.top) / r.height * h, w: w, h: h });
  });
  var up = function (e) { pts.delete(e.pointerId); svg.classList.remove("drag"); if (pts.size) { var a = vals(); startV = { x: V.x, y: V.y, w: V.w, h: V.h }; startMid = a[0]; startDist = 0; } };
  svg.addEventListener("pointerup", up); svg.addEventListener("pointercancel", up);
  svg.addEventListener("click", function (e) { if (moved > 6) return; var c = e.target.closest("circle[data-id]"); if (c) { rove(c); pick(c.getAttribute("data-id"), false); bring(); } });
  svg.addEventListener("wheel", function (e) { e.preventDefault(); zoomAt(Math.exp(-e.deltaY * .0018), e.clientX, e.clientY); }, { passive: false });
  svg.addEventListener("dblclick", function (e) { zoomAt(2, e.clientX, e.clientY); });
  var mid = function () { var r = svg.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  var zin = function () { var m = mid(); zoomAt(1.8, m[0], m[1]); }, zout = function () { var m = mid(); zoomAt(1 / 1.8, m[0], m[1]); };
  $("zin").onclick = zin; $("zout").onclick = zout; $("zreset").onclick = function () { animateTo(globe()); };
  if ("ResizeObserver" in window) new ResizeObserver(function () { setV(ASKED); }).observe(svg);

  /* ---------- the map from the keyboard ---------- */
  /* One pin is in the Tab order at a time (the others are reached with the arrow keys), so Tab does not have to
     walk through every pin to get past the map. */
  function rove(c) { pinsOf().forEach(function (x) { x.setAttribute("tabindex", x === c ? "0" : "-1"); }); }
  /* The first Tab stop on the map (A11Y-07): the pin furthest west of those in view that no pin drawn after it covers,
     so it is neither off the map nor hidden under another pin. */
  function inView() {
    var all = pinsOf(), m = .04, s = svg.clientWidth ? V.w / svg.clientWidth : 1, at = function (c, k) { return +c.getAttribute(k); };
    var under = function (c, i) { return all.slice(i + 1).some(function (o) { return Math.hypot(at(o, "cx") - at(c, "cx"), at(o, "cy") - at(c, "cy")) + at(c, "data-r0") * s <= at(o, "data-r0") * s + .01; }); };
    var seen = all.filter(function (c, i) { var x = at(c, "cx"), y = at(c, "cy"); return x >= V.x + V.w * m && x <= V.x + V.w * (1 - m) && y >= V.y + V.h * m && y <= V.y + V.h * (1 - m) && !under(c, i); });
    return seen.sort(function (a, b) { return at(a, "cx") - at(b, "cx") || at(a, "cy") - at(b, "cy"); })[0] || all[0];
  }
  /* The focus ring (A11Y-07): one circle drawn after every pin (#halo), so a pin under another still shows it, in the
     focus colour. A pin's own colours are custom properties, so the picked look in extras.css wins over them too. */
  var halo = $("halo");
  function haloOn(c) {
    var vis = true; try { vis = c.matches(":focus-visible"); } catch (e) { }
    if (!halo) return;
    if (!vis) { halo.classList.remove("on"); return; }
    halo.setAttribute("cx", c.getAttribute("cx")); halo.setAttribute("cy", c.getAttribute("cy"));
    halo.setAttribute("r", +c.getAttribute("r") + 4 * (svg.clientWidth ? V.w / svg.clientWidth : 1)); halo.classList.add("on");
  }
  svg.addEventListener("focusin", function (e) { var c = e.target.closest && e.target.closest("circle[data-id]"); if (c) haloOn(c); });
  svg.addEventListener("focusout", function () { halo.classList.remove("on"); });
  function near(c, key) {
    var x = +c.getAttribute("cx"), y = +c.getAttribute("cy"), best = null, score = Infinity;
    pinsOf().forEach(function (o) {
      if (o === c) return;
      var dx = +o.getAttribute("cx") - x, dy = +o.getAttribute("cy") - y;
      var along = key === "ArrowRight" ? dx : key === "ArrowLeft" ? -dx : key === "ArrowDown" ? dy : -dy, across = Math.abs(key === "ArrowRight" || key === "ArrowLeft" ? dy : dx);
      if (along <= .01) return;
      var s = along + across * 2;
      if (s < score) { score = s; best = o; }
    });
    return best;
  }
  function reveal(c) {   // bring a focused pin onto the map if the view has moved away from it
    var x = +c.getAttribute("cx"), y = +c.getAttribute("cy"), m = .06;
    if (x < V.x + V.w * m || x > V.x + V.w * (1 - m) || y < V.y + V.h * m || y > V.y + V.h * (1 - m)) setV({ x: x - V.w / 2, y: y - V.h / 2, w: V.w, h: V.h });
  }
  svg.addEventListener("keydown", function (e) {
    var c = e.target.closest && e.target.closest("circle[data-id]"), k = e.key;
    if (k === "+" || k === "=") { e.preventDefault(); zin(); return; }
    if (k === "-" || k === "_") { e.preventDefault(); zout(); return; }
    if (k === "0") { e.preventDefault(); animateTo(globe()); return; }
    if (!c) return;
    if (k === "Enter" || k === " " || k === "Spacebar") { e.preventDefault(); pick(c.getAttribute("data-id"), false); return; }
    var all = pinsOf(), to = null;
    if (k === "ArrowRight" || k === "ArrowLeft" || k === "ArrowUp" || k === "ArrowDown") to = near(c, k);
    else if (k === "Home") to = all.slice().sort(function (a, b) { return a.getAttribute("cx") - b.getAttribute("cx"); })[0];
    else if (k === "End") to = all.slice().sort(function (a, b) { return b.getAttribute("cx") - a.getAttribute("cx"); })[0];
    else return;
    e.preventDefault();
    if (to) { rove(to); reveal(to); to.focus(); }
  });

  /* ---------- the small label that follows the pointer or the focus ---------- */
  var tip = $("tip");
  function showTip(x, y, el) { tip.textContent = ""; var b = d.createElement("b"); b.textContent = el.getAttribute("data-t"); tip.appendChild(b); tip.appendChild(d.createTextNode(el.getAttribute("data-u") || "")); tip.classList.add("shown"); tip.style.left = Math.max(10, Math.min(x + 14, innerWidth - tip.offsetWidth - 10)) + "px"; tip.style.top = Math.max(10, y - tip.offsetHeight - 12) + "px"; }
  var hideTip = function () { tip.classList.remove("shown"); };
  d.addEventListener("pointermove", function (e) { if (e.pointerType === "touch") return; var el = e.target.closest && e.target.closest("[data-t]"); if (el && !pts.size) showTip(e.clientX, e.clientY, el); else hideTip(); });
  d.addEventListener("focusin", function (e) { var el = e.target.closest && e.target.closest("[data-t]"); if (el) { var r = el.getBoundingClientRect(); showTip(r.left, r.top, el); } });
  d.addEventListener("focusout", hideTip);

  /* ---------- what is in view ---------- */
  function chips() {
    $("chips").innerHTML = '<button class="chip" type="button" data-k="*" aria-pressed="' + (on.size === KEYS.length) + '">All shows</button>' +
      KEYS.map(function (k) { return '<button class="chip" type="button" data-k="' + k + '" aria-pressed="' + (on.size < KEYS.length && on.has(k)) + '"><i class="dot" style="' + cv(k) + '" aria-hidden="true"></i>' + NAME[k] + "</button>"; }).join("");
  }
  function visible() {
    var se = $("season").value, q = $("q").value.trim().toLowerCase();
    return trips.filter(function (t) { return on.has(t.franchise) && (!se || String(t.season) === se) && (!sure || t.status === "confirmed") && (!q || (t.destination + " " + t.country + " " + t.stops.map(function (s) { return s.name; }).join(" ") + " " + NAME[t.franchise]).toLowerCase().indexOf(q) >= 0); });
  }
  var badge = function (f) { return '<span class="fr"><i class="dot" style="' + cv(f) + '" aria-hidden="true"></i>' + esc(NAME[f]) + "</span>"; };
  /* Brent, Dec 16: a visitor is told only what is not confirmed. A confirmed trip or stop wears no status, and a stop
     no longer says how exactly it is pinned (the line under the page says how pins are placed). */
  var PILL = { confirmed: ["ok", "Confirmed"], "title-only": ["", "Title only"], unconfirmed: ["chk", "Unconfirmed"] };
  var pill = function (s) { if (s === "confirmed") return ""; var p = PILL[s] || PILL.unconfirmed; return '<span class="st' + (p[0] ? " " + p[0] : "") + '">' + p[1] + "</span>"; };
  var sLabel = function (t) { return t.season ? "Season " + esc(t.season) : "Season TBC"; };
  var PH = '<div class="ph"><b>Pick a pin.</b><p>Or tap a trip card below. The details, stops and source show up here.</p></div>';
  function sheet(t) {
    if (!t) { $("sheet").innerHTML = PH; return; }
    var i = order.indexOf(t.id);
    $("sheet").innerHTML = "<div>" + badge(t.franchise) + '</div><h3 tabindex="-1">' + esc(t.destination) + '</h3><p class="meta">' + sLabel(t) + (t.year ? " · " + esc(t.year) : "") + " · " + esc(t.episodes) + '</p><p class="hook">' + esc(t.hook) + '</p><ul class="stops">' +
      t.stops.map(function (s) { return "<li><span>" + esc(s.name) + "</span>" + pill(s.status) + "</li>"; }).join("") +
      "</ul>" + (t.status === "confirmed" ? "" : '<p class="meta"><span>Trip status</span>' + pill(t.status) + "</p>") + '<p><a class="txt" href="' + esc(safeUrl(t.source)) + '" target="_blank" rel="noopener" data-track="source">Read the source ↗</a></p><div class="pn"><button class="btn" type="button" data-go="-1"' + (i <= 0 ? " disabled" : "") + '>‹ Previous</button><button class="btn p" type="button" data-go="1"' + (i < 0 || i >= order.length - 1 ? " disabled" : "") + ">Next ›</button></div>";
  }
  function arcs(t) {
    var g = $("arcs");
    if (!t || !HOME[t.franchise]) { g.innerHTML = ""; return; }
    var h = P(HOME[t.franchise][0], HOME[t.franchise][1]);
    g.innerHTML = t.stops.filter(function (s) { return !sure || s.status === "confirmed"; }).map(function (s) { var p = P(s.lat, s.lng), dx = p[0] - h[0], dy = p[1] - h[1], dist = Math.hypot(dx, dy); if (dist < 2) return ""; return '<path class="arc" d="M' + h[0] + "," + h[1] + "Q" + ((h[0] + p[0]) / 2 - dy * .2) + "," + ((h[1] + p[1]) / 2 - dist * .25) + " " + p[0] + "," + p[1] + '"/>'; }).join("") + '<circle class="home" cx="' + h[0] + '" cy="' + h[1] + '" r="3"/>';
  }
  function pick(id, fly) {
    var t = trips.filter(function (x) { return x.id === id; })[0]; if (!t) return;
    var had = d.activeElement && d.activeElement.closest && d.activeElement.closest("#pins circle");
    cur = id; sheet(t); arcs(t);
    pinsOf().forEach(function (c) { c.classList.toggle("sel", c.getAttribute("data-id") === id); });
    pinsOf(id).forEach(function (c) { c.parentNode.appendChild(c); });   // the picked trip's pins go on top
    if (had) had.focus();                                                // moving a pin drops its focus: give it back
    sizePins();
    [].forEach.call(d.querySelectorAll("button.trip"), function (b) { b.setAttribute("aria-current", String(b.getAttribute("data-id") === id)); });
    try { History.prototype.replaceState.call(history, null, "", "#" + id); } catch (e) { }
    if (fly !== false && t.stops.length) {
      var ps = t.stops.map(function (s) { return P(s.lat, s.lng); });
      if (HOME[t.franchise]) ps.push(P(HOME[t.franchise][0], HOME[t.franchise][1]));
      var xs = ps.map(function (p) { return p[0]; }), ys = ps.map(function (p) { return p[1]; });
      var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), y0 = Math.min.apply(null, ys), y1 = Math.max.apply(null, ys), w = Math.max(x1 - x0, 30), h = Math.max(y1 - y0, 20), pad = .35;
      animateTo({ x: (x0 + x1) / 2 - w * (.5 + pad), y: (y0 + y1) / 2 - h * (.5 + pad), w: w * (1 + 2 * pad), h: h * (1 + 2 * pad) });
    }
  }
  /* One column (a phone): the trip card sits under the map and the legend, below the screen. Bring it up, its foot at
     the screen's foot so the lower part of the map stays in view, or its top under the bar if it is taller than the
     screen (DES-03). Two columns: the card is beside the map and nothing moves. Says whether it moved the page. */
  function bring() {
    var s = $("sheet"), r = s.getBoundingClientRect(), m = d.querySelector(".atlas").getBoundingClientRect();
    if (r.top < m.bottom) return false;
    var top = parseFloat(getComputedStyle(d.documentElement).scrollPaddingTop) || 0;
    s.scrollIntoView({ block: r.height <= innerHeight - top ? "end" : "start", behavior: RM ? "auto" : "smooth" });
    return true;
  }
  function clear() {
    var inSheet = d.activeElement && $("sheet").contains(d.activeElement), was = cur;
    var onPin = d.activeElement && d.activeElement.closest && d.activeElement.closest("#pins circle"), at = onPin && onPin.getAttribute("data-t");
    cur = null; sheet(null); arcs(null); draw();
    try { History.prototype.replaceState.call(history, null, "", location.pathname + location.search); } catch (e) { }   // a campaign tag stays
    if (inSheet) { var b = d.querySelector('button.trip[data-id="' + was + '"]') || d.querySelector("#pins circle[tabindex='0']"); if (b) b.focus(); }
    if (onPin) {   // the map was drawn again: put the focus back on the pin it was on
      var same = pinsOf(was).filter(function (c) { return c.getAttribute("data-t") === at; })[0] || pinsOf(was)[0] || d.querySelector("#pins circle[tabindex='0']");
      if (same) { rove(same); same.focus(); }
    }
  }
  function draw() {
    var v = visible(), groups = {}, nS = 0, nV = 0, html = "";
    hiddenPins = 0;
    v.forEach(function (t) { t.stops.forEach(function (s) {
      if (sure && s.status !== "confirmed") { hiddenPins++; return; }   // a stop we could not verify: no pin until "+ Unverified" (R-12)
      var k = s.lat.toFixed(2) + "," + s.lng.toFixed(2); (groups[k] = groups[k] || []).push([t, s]);
    }); });
    Object.keys(groups).forEach(function (gk) {
      var g = groups[gk], n = g.length;
      g.forEach(function (ts, j) {
        var t = ts[0], s = ts[1], lat = s.lat, lng = s.lng;
        nS++; if (s.precision === "venue") nV++;
        if (n > 1) { var a = 2 * Math.PI * j / n, r = .18 * Math.sqrt(n); lat += r * Math.sin(a); lng += r * Math.cos(a) / Math.cos(lat * Math.PI / 180); }
        var p = P(lat, lng), r0 = s.precision === "venue" ? 5 : 7, ok = s.status === "confirmed" && t.status === "confirmed";
        var why = ok ? "" : t.status === "confirmed" ? " · this stop unverified" : " · unverified";
        html += '<circle class="pin' + (ok ? "" : " un") + (t.id === cur ? " sel" : "") + '" role="button" tabindex="-1" data-id="' + esc(t.id) + '" data-r0="' + r0 + '" cx="' + p[0].toFixed(2) + '" cy="' + p[1].toFixed(2) + '" r="' + r0 + '" style="--pf:' + (COL[t.franchise] || ["#beb4da"])[0] + ";--ps:" + (COL[t.franchise] || ["", "#574c78"])[1] + '" aria-label="' + esc(s.name + ": " + NAME[t.franchise] + ", " + (t.season ? "Season " + t.season : "Season TBC") + why.replace(" · ", ", ")) + '" data-t="' + esc(s.name) + '" data-u="' + esc(NAME[t.franchise] + " · " + (t.season ? "Season " + t.season : "Season TBC") + why) + '"/>';
      });
    });
    $("pins").innerHTML = html;
    var first = (cur && pinsOf(cur)[0]) || inView(); if (first) first.setAttribute("tabindex", "0");
    sizePins();
    order = v.slice().sort(function (a, b) { return (b.year || 0) - (a.year || 0) || a.franchise.localeCompare(b.franchise); }).map(function (t) { return t.id; });
    var cs = new Set(v.map(function (t) { return t.country; })), conf = v.filter(function (t) { return t.status === "confirmed"; }).length;
    $("nT").textContent = fmt(v.length); $("nC").textContent = fmt(cs.size); $("nS").textContent = fmt(nS); $("nP").textContent = (v.length ? Math.round(conf / v.length * 100) : 0) + "%";
    $("nV").textContent = nV + " named venues, the rest towns";
    $("nH").textContent = hiddenPins ? hiddenPins + " unverified " + (hiddenPins === 1 ? "pin" : "pins") + " hidden" : "";
    var byId = {}; v.forEach(function (t) { byId[t.id] = t; });
    var shown = showAll ? order : order.slice(0, FIRST);
    $("list").innerHTML = order.length ? shown.map(function (id) { var t = byId[id]; return '<button class="trip card" type="button" data-id="' + esc(t.id) + '" aria-current="' + (t.id === cur) + '">' + badge(t.franchise) + "<b>" + esc(t.destination) + '</b><span class="r"><span>' + sLabel(t) + (t.year ? " · " + esc(t.year) : "") + "</span>" + pill(t.status) + "</span></button>"; }).join("") : '<div class="empty card" style="grid-column:1/-1"><p>No trips match these filters. Try another show or clear the search.</p></div>';
    $("moreP").hidden = showAll || order.length <= FIRST;
    $("more").textContent = "Show all " + fmt(order.length) + " trips";
    $("listHead").textContent = fmt(v.length) + " trip" + (v.length === 1 ? "" : "s") + ", newest first. Tap one to see it on the map." + (sure ? " Showing confirmed trips; tap + Unverified for the rest." : "");
    if (cur && !byId[cur]) { cur = null; sheet(null); arcs(null); } else if (cur) { sheet(byId[cur]); arcs(byId[cur]); }
    legend(v); charts(v); save();
  }
  function legend(v) {
    var seen = KEYS.filter(function (k) { return v.some(function (t) { return t.franchise === k; }); });
    $("legend").innerHTML = "<span>Each pin wears its show's colour:</span>" + seen.map(function (k) { return '<span><i class="dot" style="' + cv(k) + '" aria-hidden="true"></i>' + esc(NAME[k]) + "</span>"; }).join("") +
      '<span><i class="lg" aria-hidden="true"></i>Town or region</span><span><i class="lg v" aria-hidden="true"></i>Named venue</span>' + (sure ? "" : '<span><i class="lg d" aria-hidden="true"></i>Unverified</span>');
  }
  function bars(el, rows, max) {
    el.innerHTML = rows.map(function (r) { return '<li tabindex="0" data-t="' + esc(r.t) + '" data-u="' + esc(r.u) + '"><span>' + (r.k ? '<i class="dot" style="' + cv(r.k) + '" aria-hidden="true"></i>' : "") + esc(r.label) + '</span><i class="bar" style="--w:' + (max ? r.n / max * 100 : 0) + '%"></i><b>' + r.n + "</b></li>"; }).join("") || '<li class="empty" style="display:block">Nothing to chart.</li>';
  }
  function charts(v) {
    var conf = function (t) { return t.status === "confirmed"; }, plural = function (n) { return n === 1 ? "" : "s"; };
    var fr = KEYS.map(function (k) { var a = v.filter(function (t) { return t.franchise === k; }); return { k: k, label: NAME[k], n: a.length, t: NAME[k], u: a.length + " trips · " + a.filter(conf).length + " confirmed" }; }).filter(function (r) { return r.n; }).sort(function (a, b) { return b.n - a.n; });
    bars($("fBars"), fr, fr[0] ? fr[0].n : 0);
    $("fHead").textContent = fr.length ? fr[0].label + " travels the most, with " + fr[0].n + " trip" + plural(fr[0].n) + "." : "No trips in view.";
    var cc = {}; v.forEach(function (t) { if (t.country !== "USA") cc[t.country] = (cc[t.country] || 0) + 1; });
    var cr = Object.keys(cc).map(function (c) { return [c, cc[c]]; }).sort(function (a, b) { return b[1] - a[1]; }).slice(0, 8).map(function (x) { var who = []; v.forEach(function (t) { if (t.country === x[0] && who.indexOf(t.franchise) < 0) who.push(t.franchise); }); return { label: x[0], n: x[1], t: x[0], u: x[1] + " trip" + (x[1] > 1 ? "s" : "") + ": " + who.join(", ") }; });
    bars($("cBars"), cr, cr[0] ? cr[0].n : 0);
    $("cHead").textContent = cr.length ? cr[0].label + " wins, with " + cr[0].n + " trip" + (cr[0].n > 1 ? "s" : "") + "." : "No trips abroad in view.";
    var us = v.filter(function (t) { return t.country === "USA"; }).length, ab = v.length - us, tot = v.length || 1, C = 2 * Math.PI * 48, ua = us / tot * C, gap = v.length && us && ab ? 3 : 0;
    $("donut").setAttribute("aria-label", us + " trips in the US, " + ab + " abroad");
    $("donut").innerHTML = '<defs><linearGradient id="dg" x1="0" x2="1"><stop offset="0" stop-color="var(--accent)"/><stop offset="1" stop-color="var(--accent2)"/></linearGradient></defs><circle cx="66" cy="66" r="48" fill="none" stroke="var(--track)" stroke-width="16"/>' +
      '<circle cx="66" cy="66" r="48" fill="none" stroke="var(--mute)" stroke-width="16" stroke-dasharray="' + Math.max(0, ua - gap) + " " + C + '" transform="rotate(-90 66 66)"/>' +
      '<circle cx="66" cy="66" r="48" fill="none" stroke="url(#dg)" stroke-width="16" stroke-dasharray="' + Math.max(0, C - ua - gap) + " " + C + '" stroke-dashoffset="' + (-ua) + '" transform="rotate(-90 66 66)"/>' +
      '<text x="66" y="64" text-anchor="middle" font-size="26" font-weight="700" fill="var(--ink)">' + (v.length ? Math.round(ab / tot * 100) : 0) + '%</text><text x="66" y="84" text-anchor="middle" font-size="12" fill="var(--mute)">abroad</text>';
    $("dl").innerHTML = '<span><i class="sw-us"></i>Stateside: ' + us + '</span><span><i class="sw-ab"></i>Abroad: ' + ab + "</span>";
    $("dHead").textContent = v.length ? (ab > us ? "Passports out: most trips leave the US." : "Most trips stay in the US.") : "No trips in view.";
    var ys = v.map(function (t) { return t.year; }).filter(Boolean), cols = $("cols"), xl = $("xl"), tb = $("yrTable");
    if (!ys.length) { cols.innerHTML = ""; xl.innerHTML = ""; tb.innerHTML = ""; $("yrHead").textContent = "No dated trips in view."; }
    else {
      var y0 = Math.min.apply(null, ys.concat(2008)), y1 = Math.max.apply(null, ys.concat(new Date().getFullYear())), rows = [], y;   // the axis runs to this year (ENG-21)
      for (y = y0; y <= y1; y++) rows.push({ y: y, a: v.filter(function (t) { return t.year === y; }) });
      var mx = Math.max.apply(null, rows.map(function (r) { return r.a.length; })), pks = rows.filter(function (r) { return r.a.length === mx; }), top = Math.max(4, Math.ceil(mx / 4) * 4);
      cols.innerHTML = [top / 2, top].map(function (g) { return '<div class="gl" style="bottom:' + g / top * 100 + '%"><span>' + g + "</span></div>"; }).join("") + rows.map(function (r) {
        var by = {}; r.a.forEach(function (t) { by[t.franchise] = (by[t.franchise] || 0) + 1; });
        var det = Object.keys(by).map(function (f) { return [f, by[f]]; }).sort(function (a, b) { return b[1] - a[1]; }).map(function (x) { return x[0] + " " + x[1]; }).join(", ") || "No trips", head = r.y + ": " + r.a.length + " trip" + plural(r.a.length);
        return '<div class="yr' + (pks.indexOf(r) >= 0 ? " busiest" : "") + '" tabindex="0" role="img" aria-label="' + esc(head + ". " + det) + '" data-t="' + esc(head) + '" data-u="' + esc(det) + '"><i style="height:' + r.a.length / top * 100 + '%"></i></div>';
      }).join("");
      xl.innerHTML = rows.map(function (r) { return "<span>" + (r.y % 4 === 0 || r.y === y1 ? "’" + String(r.y).slice(2) : "") + "</span>"; }).join("");
      $("yrHead").textContent = pks.length > 1 ? pks.map(function (r) { return r.y; }).join(", ").replace(/, ([^,]*)$/, " and $1") + " tie as the busiest years, with " + mx + " trip" + plural(mx) + " each." : pks[0].y + " was the busiest year, with " + mx + " trip" + plural(mx) + ".";
      tb.innerHTML = '<tr><th scope="col">Year</th><th scope="col">Trips</th></tr>' + rows.filter(function (r) { return r.a.length; }).map(function (r) { return "<tr><td>" + r.y + "</td><td>" + r.a.length + "</td></tr>"; }).join("");
    }
    var n = { confirmed: v.filter(conf).length, "title-only": v.filter(function (t) { return t.status === "title-only"; }).length, unconfirmed: v.filter(function (t) { return t.status === "unconfirmed"; }).length };
    var sw = { confirmed: "sw-ok", "title-only": "sw-ti", unconfirmed: "sw-un" }, lab = { confirmed: "Confirmed by a guide or article", "title-only": "Only an episode title points to it", unconfirmed: "Still needs a check" };
    $("meter").innerHTML = Object.keys(n).filter(function (k) { return n[k]; }).map(function (k) { return '<div class="' + sw[k] + '" style="flex-grow:' + n[k] + '" data-t="' + n[k] + " " + k + '" data-u="' + lab[k] + '"></div>'; }).join("");
    $("ml").innerHTML = Object.keys(n).map(function (k) { return '<span><i class="' + sw[k] + '"></i>' + lab[k] + ": <b>" + n[k] + "</b></span>"; }).join("");
    $("mHead").textContent = sure ? "Showing " + (n.confirmed === 1 ? "the 1 confirmed trip" : "the " + n.confirmed + " confirmed trips") + ". Tap + Unverified to see the rest." : n.confirmed + " of " + v.length + " trip" + (v.length === 1 ? " is" : "s are") + " confirmed.";
    facts(v);
  }
  function facts(v) {
    var far = v.filter(function (t) { return HOME[t.franchise]; }).map(function (t) { return { t: t, d: Math.max.apply(null, t.stops.map(function (s) { return mi(HOME[t.franchise], [s.lat, s.lng]); })) }; }).sort(function (a, b) { return b.d - a.d; })[0];
    var spots = {}; v.forEach(function (t) { var k = t.destination.replace(/^The /, ""); spots[k] = (spots[k] || 0) + 1; });
    var top = Object.keys(spots).map(function (k) { return [k, spots[k]]; }).sort(function (a, b) { return b[1] - a[1]; })[0];
    var ss = {}; v.forEach(function (t) { if (t.season) { var k = t.franchise + " S" + t.season; ss[k] = (ss[k] || 0) + 1; } });
    var busy = Object.keys(ss).map(function (k) { return [k, ss[k]]; }).sort(function (a, b) { return b[1] - a[1]; })[0];
    $("facts").innerHTML = [
      far && { b: far.t.destination + ", " + fmt(Math.round(far.d / 100) * 100) + " miles", p: "The farthest trip from home: " + NAME[far.t.franchise] + ", " + (far.t.season ? "Season " + far.t.season : "Season TBC") + ".", id: far.t.id },
      top && { b: top[0] + ", " + top[1] + " visit" + (top[1] > 1 ? "s" : ""), p: "The most-returned-to destination in this view." },
      busy && { b: busy[0] + ", " + busy[1] + " trip" + (busy[1] === 1 ? "" : "s"), p: "The season with the most time away from home." }
    ].filter(Boolean).map(function (f) { var inner = "<b>" + esc(f.b) + "</b><p>" + esc(f.p) + "</p>";   /* words only, like the Watch guide's numbers: Extras draws no emoji (D-44, DES-07) */ return f.id ? '<button type="button" class="fact card" data-id="' + esc(f.id) + '">' + inner + "</button>" : '<div class="fact card">' + inner + "</div>"; }).join("");
  }
  function seasons() {
    var ss = [], c = $("season").value;
    trips.forEach(function (t) { if (on.has(t.franchise) && t.season && ss.indexOf(t.season) < 0) ss.push(t.season); });
    ss.sort(function (a, b) { return a - b; });
    $("season").innerHTML = '<option value="">All seasons</option>' + ss.map(function (s) { return '<option value="' + s + '">Season ' + s + "</option>"; }).join("");
    if (ss.indexOf(+c) >= 0) $("season").value = c;
  }
  function segs() { [].forEach.call(d.querySelectorAll("#filters .seg button"), function (b) { b.setAttribute("aria-pressed", String((b.getAttribute("data-s") === "sure") === sure)); }); }
  function fromHash() {
    var h; try { h = decodeURIComponent(location.hash.slice(1)).toLowerCase(); } catch (e) { return null; }   // #%E0%A4%A names no trip (SEC-15)
    if (!h) return null;
    if (trips.some(function (t) { return t.id === h; })) return { id: h };
    var m = h.match(/^([a-z]+)(?:-s(\d+))?$/), k = m && KEYS.filter(function (c) { return c.toLowerCase() === m[1]; })[0];
    return k ? { k: k, season: m[2] || "" } : null;
  }
  function init(w, data) {
    (st.off || []).forEach(function (k) { on.delete(k); }); if (!on.size) on = new Set(KEYS);
    if (typeof st.sure === "boolean") sure = st.sure;
    trips = data.trips; land(w); setV(world()); chips(); seasons(); if (st.season) $("season").value = st.season;
    var hx = fromHash();
    if (hx && hx.k) { on = new Set([hx.k]); chips(); seasons(); $("season").value = hx.season; }
    if (hx && hx.id) { var t = trips.filter(function (x) { return x.id === hx.id; })[0]; if (t) { if (t.status !== "confirmed") sure = false; on.add(t.franchise); $("season").value = ""; } }
    segs(); draw(); if (hx && hx.id) setTimeout(function () { pick(hx.id); }, 120);
    $("chips").addEventListener("click", function (e) {
      var b = e.target.closest(".chip"); if (!b) return; var k = b.getAttribute("data-k");
      if (k === "*") on = new Set(KEYS); else if (on.size === KEYS.length) on = new Set([k]); else { if (on.has(k)) on.delete(k); else on.add(k); if (!on.size) on = new Set(KEYS); }
      showAll = false; chips(); seasons(); draw(); $("chips").querySelector('[data-k="' + k + '"]').focus();
    });
    d.querySelector("#filters .seg").addEventListener("click", function (e) { var b = e.target.closest("button"); if (!b) return; sure = b.getAttribute("data-s") === "sure"; showAll = false; segs(); draw(); });
    $("season").addEventListener("change", function () { showAll = false; draw(); });
    var qt; $("q").addEventListener("input", function () { clearTimeout(qt); qt = setTimeout(function () { showAll = false; draw(); }, 160); });
    var open = function (id) { pick(id); if (!bring()) $("atlas").scrollIntoView({ behavior: RM ? "auto" : "smooth", block: "start" }); var h = $("sheet").querySelector("h3"); if (h) h.focus({ preventScroll: true }); };
    $("list").addEventListener("click", function (e) { var b = e.target.closest("button.trip"); if (b) open(b.getAttribute("data-id")); });
    $("facts").addEventListener("click", function (e) { var b = e.target.closest("[data-id]"); if (b) open(b.getAttribute("data-id")); });
    $("more").addEventListener("click", function () { showAll = true; draw(); var b = d.querySelectorAll("button.trip")[FIRST]; if (b) b.focus(); });
    $("sheet").addEventListener("click", function (e) {
      var b = e.target.closest("[data-go]"); if (!b) return; var dir = b.getAttribute("data-go"), i = order.indexOf(cur) + (+dir);
      if (order[i]) { pick(order[i]); var again = $("sheet").querySelector('[data-go="' + dir + '"]:not([disabled])') || $("sheet").querySelector("[data-go]:not([disabled])"); if (again) again.focus(); }
    });
    d.addEventListener("keydown", function (e) { if (e.key === "Escape" && cur) clear(); });
  }
  Promise.all([fetch("/extras/data/world.json").then(function (r) { return r.json(); }), fetch("/extras/data/trips.json").then(function (r) { return r.json(); })])
    .then(function (got) { init(got[0], got[1]); })
    .catch(function (err) {
      if (window.console) console.error(err);
      $("sheet").innerHTML = navigator.onLine === false ? '<div class="ph"><b>You\'re offline.</b><p>Open this page again when you\'re back online.</p></div>'   // UX-11
        : '<div class="ph"><b>The map couldn\'t load.</b><p>Reload the page to try again.</p></div>';
    });
})();
