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
  var NAME = { RHOBH: "Beverly Hills", RHONY: "New York", RHOA: "Atlanta", RHOSLC: "Salt Lake City", RHOP: "Potomac", RHOC: "Orange County", RHOM: "Miami", RHONJ: "New Jersey", RHOD: "Dallas", RHODubai: "Dubai", RHUGT: "Ultimate Girls Trip", RHODC: "Washington, DC", RHORI: "Rhode Island" };
  var HOME = { RHOBH: [34.07, -118.4], RHONY: [40.71, -74.0], RHOA: [33.75, -84.39], RHOSLC: [40.76, -111.89], RHOP: [39.02, -77.2], RHOC: [33.64, -117.6], RHOM: [25.76, -80.19], RHONJ: [40.9, -74.2], RHOD: [32.78, -96.8], RHODubai: [25.2, 55.27], RHODC: [38.9, -77.04], RHORI: [41.82, -71.41] };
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

  /* ---------- the map: a globe (Dec 29, 2026, Brent: "update our cast trip map to the new map we made for Dallas") ----------
     An orthographic globe drawn as SVG from world.json, in a 1000 x 1000 space with the globe's centre at 500,500 and
     the same look as the Dallas rewatch's globe (the --g* colours in extras.css). Dragging turns the globe; zooming
     narrows the viewBox about its centre and turns the globe toward the pointer, so a pin is still an SVG circle whose
     cx and cy are in the viewBox's space. A pin on the far side is hidden (class bk) until the globe turns to it. */
  var WW = 1000, WH = 1000, G = 470, RAD = Math.PI / 180, WORLD = { w: WW * 1.06, h: WH * 1.06 };
  var rl = -45, rp = 28, M = null, landRings = [], gratRings = [], arcT = null;   // rl, rp: the place that faces the viewer
  function setM() { var l = rl * RAD, p = rp * RAD, cl = Math.cos(l), sl = Math.sin(l), cp = Math.cos(p), sp = Math.sin(p); M = [[-sl, cl, 0], [-sp * cl, -sp * sl, cp], [cp * cl, cp * sl, sp]]; }
  var vec = function (lat, lng) { var a = lng * RAD, b = lat * RAD; return [Math.cos(b) * Math.cos(a), Math.cos(b) * Math.sin(a), Math.sin(b)]; };
  var rot = function (v) { return [M[0][0] * v[0] + M[0][1] * v[1], M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2], M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2]]; };
  var scr = function (r) { return [WW / 2 + r[0] * G, WH / 2 - r[1] * G]; };
  var P = function (lat, lng) { return scr(rot(vec(lat, lng))); };
  var wrap = function (a) { return ((a + 540) % 360) - 180; };
  setM();
  var svg = $("map"), V = { x: 0, y: 0, w: WW, h: WH }, ASKED = WORLD;   // V is what shows; ASKED is the size asked for before it was fitted to the map's shape
  function fitAspect(v) { var r = svg.clientWidth / svg.clientHeight || 2, w = v.w, h = v.h; if (w / h > r) h = w / r; else w = h * r; return { w: w, h: h }; }
  function setV(v) {
    var f = fitAspect(v), w = Math.min(Math.max(f.w, WW / 40), WW * 2.6), k = w / f.w;
    ASKED = { w: v.w * k, h: v.h * k };
    V = { x: WW / 2 - w / 2, y: WH / 2 - f.h * k / 2, w: w, h: f.h * k };
    svg.setAttribute("viewBox", V.x.toFixed(2) + " " + V.y.toFixed(2) + " " + V.w.toFixed(2) + " " + V.h.toFixed(2)); sizePins();
  }
  function pinsOf(id) { return [].slice.call(d.querySelectorAll("#pins circle")).filter(function (c) { return id === undefined || c.getAttribute("data-id") === id; }); }
  var shown = function (c) { return !c.classList.contains("bk"); };
  /* one ring of land, clipped to the near side: where it goes behind, it follows the rim until it comes back */
  function ring(pts) {
    var n = pts.length, out = null, first = null, s = "", prev = rot(pts[n - 1]);
    var to = function (r) { var q = scr(r); s += (s ? "L" : "M") + q[0].toFixed(1) + "," + q[1].toFixed(1); };
    var edge = function (a, b) { var t = a[2] / (a[2] - b[2]), x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, m = Math.hypot(x, y) || 1; return [x / m, y / m, 0]; };
    var rim = function (a, b) { var a0 = Math.atan2(a[1], a[0]), da = wrap((Math.atan2(b[1], b[0]) - a0) / RAD) * RAD; for (var j = 1, m = Math.ceil(Math.abs(da) / .12); j <= m; j++) { var t = a0 + da * j / m; to([Math.cos(t), Math.sin(t), 0]); } };
    for (var i = 0; i < n; i++) {
      var c = rot(pts[i]);
      if (c[2] >= 0) { if (prev[2] < 0) { var e = edge(prev, c); if (out) rim(out, e); else { first = e; to(e); } out = null; } to(c); }
      else if (prev[2] >= 0) { out = edge(prev, c); to(out); }
      prev = c;
    }
    if (out && first) rim(out, first);
    return s ? s + "Z" : "";
  }
  function line(pts) { var s = "", pen = false; pts.forEach(function (v) { var r = rot(v); if (r[2] >= 0) { var q = scr(r); s += (pen ? "L" : "M") + q[0].toFixed(1) + "," + q[1].toFixed(1); pen = true; } else pen = false; }); return s; }
  function arcPts(a, b) {   // a great circle from a to b, lifted off the ground in the middle
    var dot = a[0] * b[0] + a[1] * b[1] + a[2] * b[2], w = Math.acos(Math.max(-1, Math.min(1, dot))), sn = Math.sin(w) || 1, out = [];
    for (var i = 0; i <= 32; i++) { var t = i / 32, f1 = Math.sin((1 - t) * w) / sn, f2 = Math.sin(t * w) / sn, h = 1 + Math.sin(Math.PI * t) * Math.min(.012 + w * .05, .08); out.push([(a[0] * f1 + b[0] * f2) * h, (a[1] * f1 + b[1] * f2) * h, (a[2] * f1 + b[2] * f2) * h]); }
    return out;
  }
  /* everything that moves when the globe turns or zooms: the land, the grid, the pins, the open trip's arcs, the ring */
  function sizePins() {
    var s = svg.clientWidth ? V.w / svg.clientWidth : 1, L = $("land");
    if (L.querySelector(".ld")) {
      L.querySelector(".ld").setAttribute("d", landRings.map(ring).join(""));
      L.querySelector(".grat").setAttribute("d", gratRings.map(line).join(""));
    }
    var f = d.activeElement, lost = false;
    pinsOf().forEach(function (c) {
      var r = rot(vec(+c.getAttribute("data-la"), +c.getAttribute("data-ln"))), q = scr(r), back = r[2] < .04;
      c.classList.toggle("bk", back);
      if (back) { if (c.getAttribute("tabindex") === "0" && c !== f) lost = true; return; }
      c.setAttribute("cx", q[0].toFixed(2)); c.setAttribute("cy", q[1].toFixed(2));
      c.setAttribute("r", (+c.getAttribute("data-r0") + (c.getAttribute("data-id") === cur ? 4 : 0)) * s);
    });
    if (lost) { var nv = inView(); if (nv) rove(nv); }   // the Tab stop went round the back: the first pin in view takes it
    var g = $("arcs"), t = arcT;
    if (!t || !HOME[t.franchise]) g.innerHTML = "";
    else {
      var hv = vec(HOME[t.franchise][0], HOME[t.franchise][1]), hr = rot(hv), hq = scr(hr);
      g.innerHTML = t.stops.filter(function (x) { return !sure || x.status === "confirmed"; }).map(function (x) {
        var sv = vec(x.lat, x.lng); if (Math.acos(Math.min(1, hv[0] * sv[0] + hv[1] * sv[1] + hv[2] * sv[2])) < .002) return "";
        var p = "", pen = false;
        arcPts(hv, sv).forEach(function (v) { var r = rot(v), q = scr(r); if (r[2] >= 0 || Math.hypot(r[0], r[1]) > 1) { p += (pen ? "L" : "M") + q[0].toFixed(1) + "," + q[1].toFixed(1); pen = true; } else pen = false; });
        return p ? '<path class="arc" d="' + p + '"/>' : "";
      }).join("") + (hr[2] >= .04 ? '<circle class="home" cx="' + hq[0].toFixed(2) + '" cy="' + hq[1].toFixed(2) + '" r="' + 4 * s + '"/>' : "");
    }
    if (halo && halo.classList.contains("on") && f && f.matches && f.matches("#pins circle")) haloOn(f);   // the ring follows a turn or a zoom
  }
  /* a flight: the globe turns to (lat, lng) while the view grows or shrinks to size; no flight with reduced motion */
  var flight = 0;
  function flyTo(lat, lng, size, ms) {
    var a = { l: rl, p: rp, w: ASKED.w, h: ASKED.h }, dl = lat === null ? 0 : wrap(lng - rl), dp = lat === null ? 0 : lat - rp, t0 = null, me = ++flight;
    var b = size ? { w: size.w, h: size.h } : { w: a.w, h: a.h };
    if (RM) { rl += dl; rp += dp; setM(); setV(b); return; }
    requestAnimationFrame(function step(n) {
      if (me !== flight) return;
      if (t0 === null) t0 = n;
      var p = Math.min(1, (n - t0) / (ms || 700)), e = p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      rl = wrap(a.l + dl * e); rp = a.p + dp * e; setM();
      setV({ w: Math.exp(Math.log(a.w) + (Math.log(b.w) - Math.log(a.w)) * e), h: Math.exp(Math.log(a.h) + (Math.log(b.h) - Math.log(a.h)) * e) });
      if (p < 1) requestAnimationFrame(step);
    });
  }
  function geoAt(px, py) {   // the place under a point on the screen, or null off the globe
    var r = svg.getBoundingClientRect(), x = (V.x + (px - r.left) / r.width * V.w - WW / 2) / G, y = (WH / 2 - (V.y + (py - r.top) / r.height * V.h)) / G, z2 = 1 - x * x - y * y;
    if (z2 < 0) return null;
    var z = Math.sqrt(z2), v = [M[0][0] * x + M[1][0] * y + M[2][0] * z, M[0][1] * x + M[1][1] * y + M[2][1] * z, M[0][2] * x + M[1][2] * y + M[2][2] * z];
    return [Math.asin(Math.max(-1, Math.min(1, v[2]))) / RAD, Math.atan2(v[1], v[0]) / RAD];
  }
  function zoomAt(f, px, py) {
    flight++;
    var g = px === undefined ? null : geoAt(px, py);
    if (g && f > 1) { rl = wrap(rl + wrap(g[1] - rl) * (1 - 1 / f)); rp = rp + (g[0] - rp) * (1 - 1 / f); setM(); }   // the pointed-at place comes toward the middle
    setV({ w: ASKED.w / f, h: ASKED.h / f });
  }
  function globe() { return WORLD; }
  function world() { return WORLD; }
  function land(geo) {
    landRings = [];
    geo.features.forEach(function (f) {
      var g = f.geometry; if (!g) return;
      var polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
      polys.forEach(function (p) { if (Math.max.apply(null, p[0].map(function (c) { return c[1]; })) < -55) return; p.forEach(function (r) { landRings.push(r.map(function (c) { return vec(c[1], c[0]); })); }); });
    });
    gratRings = [];
    for (var lo = -180; lo < 180; lo += 20) { var m = []; for (var la = -80; la <= 80; la += 5) m.push(vec(la, lo)); gratRings.push(m); }
    for (var pa = -60; pa <= 60; pa += 20) { var q = []; for (var l2 = -180; l2 <= 180; l2 += 5) q.push(vec(pa, l2)); gratRings.push(q); }
    var c = 'cx="500" cy="500"';
    $("land").innerHTML = '<defs><radialGradient id="gsea" cx=".36" cy=".3" r=".78"><stop offset="0" style="stop-color:var(--gs1)"/><stop offset="1" style="stop-color:var(--gs2)"/></radialGradient>' +
      '<radialGradient id="gglo" r=".5"><stop offset=".76" style="stop-color:var(--glow)"/><stop offset="1" style="stop-color:var(--glow0)"/></radialGradient>' +
      '<radialGradient id="gsh" cx=".28" cy=".22" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>' +
      '<circle class="glo" ' + c + ' r="' + G * 1.24 + '"/><circle class="sea" ' + c + ' r="' + G + '"/><path class="grat"/><path class="ld"/><circle class="shn" ' + c + ' r="' + G + '"/>';
    sizePins();
  }
  /* drag to turn, pinch to zoom */
  var pts = new Map(), moved = 0, startA = null, startMid = null, startDist = 0, startR = null;
  var two = function (a) { return [(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2]; };
  var vals = function () { var a = []; pts.forEach(function (v) { a.push(v); }); return a; };
  var begin = function () { var a = vals(); startA = { w: ASKED.w, h: ASKED.h }; startR = [rl, rp]; startMid = a.length > 1 ? two(a) : a[0]; startDist = a.length > 1 ? Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]) : 0; };
  svg.addEventListener("pointerdown", function (e) { flight++; try { svg.setPointerCapture(e.pointerId); } catch (x) { } pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; begin(); svg.classList.add("drag"); });
  svg.addEventListener("pointermove", function (e) {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    var a = vals(), r = svg.getBoundingClientRect(), mid = a.length > 1 ? two(a) : a[0];
    moved = Math.max(moved, Math.hypot(mid[0] - startMid[0], mid[1] - startMid[1]));
    if (a.length > 1 && startDist) { var f = Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]) / startDist; moved = 99; setV({ w: startA.w / f, h: startA.h / f }); return; }
    var Rpx = G * r.width / V.w;   // the globe's radius on the screen
    rl = wrap(startR[0] - (mid[0] - startMid[0]) / Rpx / RAD); rp = Math.max(-80, Math.min(80, startR[1] + (mid[1] - startMid[1]) / Rpx / RAD)); setM(); sizePins();
  });
  var up = function (e) { pts.delete(e.pointerId); svg.classList.remove("drag"); if (pts.size) begin(); };
  svg.addEventListener("pointerup", up); svg.addEventListener("pointercancel", up);
  svg.addEventListener("click", function (e) { if (moved > 6) return; var c = e.target.closest("circle[data-id]"); if (c) { rove(c); pick(c.getAttribute("data-id"), false); bring(); } });
  svg.addEventListener("wheel", function (e) { e.preventDefault(); zoomAt(Math.exp(-e.deltaY * .0018), e.clientX, e.clientY); }, { passive: false });
  svg.addEventListener("dblclick", function (e) { zoomAt(2, e.clientX, e.clientY); });
  var zin = function () { zoomAt(1.8); }, zout = function () { zoomAt(1 / 1.8); };
  $("zin").onclick = zin; $("zout").onclick = zout; $("zreset").onclick = function () { flyTo(null, null, globe(), 600); };
  if ("ResizeObserver" in window) new ResizeObserver(function () { setV(ASKED); }).observe(svg);

  /* ---------- the map from the keyboard ---------- */
  /* One pin is in the Tab order at a time (the others are reached with the arrow keys), so Tab does not have to
     walk through every pin to get past the map. */
  function rove(c) { pinsOf().forEach(function (x) { x.setAttribute("tabindex", x === c ? "0" : "-1"); }); }
  /* The first Tab stop on the map (A11Y-07): the pin furthest west of those in view that no pin drawn after it covers,
     so it is neither off the map nor hidden under another pin. */
  function inView() {
    var all = pinsOf().filter(shown), m = .04, s = svg.clientWidth ? V.w / svg.clientWidth : 1, at = function (c, k) { return +c.getAttribute(k); };
    var under = function (c, i) { return all.slice(i + 1).some(function (o) { return Math.hypot(at(o, "cx") - at(c, "cx"), at(o, "cy") - at(c, "cy")) <= at(o, "data-r0") * s + .01; }); };   // its middle is under a later pin
    var seen = all.filter(function (c, i) { var x = at(c, "cx"), y = at(c, "cy"); return x >= V.x + V.w * m && x <= V.x + V.w * (1 - m) && y >= V.y + V.h * m && y <= V.y + V.h * (1 - m) && !under(c, i); });
    return seen.sort(function (a, b) { return at(a, "cx") - at(b, "cx") || at(a, "cy") - at(b, "cy"); })[0] || all[0] || pinsOf()[0];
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
      if (o === c || !shown(o)) return;
      var dx = +o.getAttribute("cx") - x, dy = +o.getAttribute("cy") - y;
      var along = key === "ArrowRight" ? dx : key === "ArrowLeft" ? -dx : key === "ArrowDown" ? dy : -dy, across = Math.abs(key === "ArrowRight" || key === "ArrowLeft" ? dy : dx);
      if (along <= .01) return;
      var s = along + across * 2;
      if (s < score) { score = s; best = o; }
    });
    return best;
  }
  function reveal(c) {   // turn the globe to a focused pin if it is round the back or off the view (at once, so it can take the focus)
    var x = +c.getAttribute("cx"), y = +c.getAttribute("cy"), m = .06;
    if (!shown(c) || x < V.x + V.w * m || x > V.x + V.w * (1 - m) || y < V.y + V.h * m || y > V.y + V.h * (1 - m)) { flight++; rl = +c.getAttribute("data-ln"); rp = Math.max(-80, Math.min(80, +c.getAttribute("data-la"))); setM(); sizePins(); }
  }
  svg.addEventListener("keydown", function (e) {
    var c = e.target.closest && e.target.closest("circle[data-id]"), k = e.key;
    if (k === "+" || k === "=") { e.preventDefault(); zin(); return; }
    if (k === "-" || k === "_") { e.preventDefault(); zout(); return; }
    if (k === "0") { e.preventDefault(); flyTo(null, null, globe(), 600); return; }
    if (!c) return;
    if (k === "Enter" || k === " " || k === "Spacebar") { e.preventDefault(); pick(c.getAttribute("data-id"), false); return; }
    var all = pinsOf(), to = null;
    if (k === "ArrowRight" || k === "ArrowLeft" || k === "ArrowUp" || k === "ArrowDown") to = near(c, k);
    else if (k === "Home") to = all.slice().sort(function (a, b) { return a.getAttribute("data-lng") - b.getAttribute("data-lng"); })[0];   // furthest west, wherever the globe faces
    else if (k === "End") to = all.slice().sort(function (a, b) { return b.getAttribute("data-lng") - a.getAttribute("data-lng"); })[0];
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
  /* An open card's sentence and source are in a second file (Dec 31, 2026), asked for once, when a visitor reaches for
     the map or the list or a link opens a trip. The card keeps their room until they land. */
  var notes = null, asked = null, brought = 0;   // brought: when the page last moved to the card (bring)
  function ask() {
    return asked || (asked = fetch("/extras/data/trip-notes.json").then(function (r) { return r.json(); })
      .then(function (n) { notes = n; if (!cur) return; note(); if (Date.now() - brought < 1000) bring(); }, function () { asked = null; }));   // a lost connection: the next card asks again
  }
  function note() {
    var n = notes && notes[cur], s = $("sheet"); if (!n || !s.querySelector(".hook")) return;
    s.querySelector(".hook").textContent = n[0];
    s.querySelector(".src").innerHTML = '<a class="txt" href="' + esc(safeUrl(n[1])) + '" target="_blank" rel="noopener" data-track="source">Read the source ↗</a>';
  }
  function sheet(t) {
    if (!t) { $("sheet").innerHTML = PH; return; }
    var i = order.indexOf(t.id);
    $("sheet").innerHTML = "<div>" + badge(t.franchise) + '</div><h3 tabindex="-1">' + esc(t.destination) + '</h3><p class="meta">' + sLabel(t) + (t.year ? " · " + esc(t.year) : "") + " · " + esc(t.episodes) + '</p><p class="hook"></p><ul class="stops">' +
      t.stops.map(function (s) { return "<li><span>" + esc(s.name) + "</span>" + pill(s.status) + "</li>"; }).join("") +
      "</ul>" + (t.status === "confirmed" ? "" : '<p class="meta"><span>Trip status</span>' + pill(t.status) + "</p>") + '<p class="src"></p><div class="pn"><button class="btn" type="button" data-go="-1"' + (i <= 0 ? " disabled" : "") + '>‹ Previous</button><button class="btn p" type="button" data-go="1"' + (i < 0 || i >= order.length - 1 ? " disabled" : "") + ">Next ›</button></div>";
    if (notes) note(); else ask();
  }
  function arcs(t) { arcT = t; sizePins(); }   // drawn by sizePins, so they turn with the globe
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
    if (fly !== false && t.stops.length) {   // turn to the trip and zoom until its stops (and home) fill the globe's face
      var vs = t.stops.map(function (s) { return vec(s.lat, s.lng); });
      if (HOME[t.franchise]) vs.push(vec(HOME[t.franchise][0], HOME[t.franchise][1]));
      var c = [0, 0, 0]; vs.forEach(function (v) { c[0] += v[0]; c[1] += v[1]; c[2] += v[2]; });
      var cm = Math.hypot(c[0], c[1], c[2]) || 1; c = [c[0] / cm, c[1] / cm, c[2] / cm];
      var spread = Math.max.apply(null, vs.map(function (v) { return Math.acos(Math.max(-1, Math.min(1, v[0] * c[0] + v[1] * c[1] + v[2] * c[2]))); }));
      var size = Math.max(WW / 40, 2 * G * Math.sin(Math.min(spread * 1.3 + 2.5 * RAD, 80 * RAD)) * 1.25);
      flyTo(Math.asin(c[2]) / RAD, Math.atan2(c[1], c[0]) / RAD, size >= WORLD.w ? WORLD : { w: size, h: size }, 800);
    }
  }
  /* One column (a phone): the trip card sits under the map and the legend, below the screen. Bring it up, its foot at
     the screen's foot so the lower part of the map stays in view, or its top under the bar if it is taller than the
     screen (DES-03). Two columns: the card is beside the map and nothing moves. Says whether it moved the page. */
  function bring() {
    var s = $("sheet"), r = s.getBoundingClientRect(), m = d.querySelector(".atlas").getBoundingClientRect();
    if (r.top < m.bottom) return false;
    var top = parseFloat(getComputedStyle(d.documentElement).scrollPaddingTop) || 0;
    brought = Date.now();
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
        html += '<circle class="pin' + (ok ? "" : " un") + (t.id === cur ? " sel" : "") + '" role="button" tabindex="-1" data-id="' + esc(t.id) + '" data-r0="' + r0 + '" data-la="' + lat.toFixed(3) + '" data-ln="' + lng.toFixed(3) + '" data-lng="' + s.lng + '" cx="' + p[0].toFixed(2) + '" cy="' + p[1].toFixed(2) + '" r="' + r0 + '" style="--pf:' + (COL[t.franchise] || ["#beb4da"])[0] + ";--ps:" + (COL[t.franchise] || ["", "#574c78"])[1] + '" aria-label="' + esc(s.name + ": " + NAME[t.franchise] + ", " + (t.season ? "Season " + t.season : "Season TBC") + why.replace(" · ", ", ")) + '" data-t="' + esc(s.name) + '" data-u="' + esc(NAME[t.franchise] + " · " + (t.season ? "Season " + t.season : "Season TBC") + why) + '"/>';
      });
    });
    $("pins").innerHTML = html;
    sizePins();   // first, so the pins round the back are known before the Tab stop is chosen
    var first = (cur && pinsOf(cur).filter(shown)[0]) || inView(); if (first) first.setAttribute("tabindex", "0");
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
    ["pointerover", "focusin"].forEach(function (k) { d.querySelector("main").addEventListener(k, ask, { once: true }); });
  }
  Promise.all([fetch("/extras/data/world.json").then(function (r) { return r.json(); }), fetch("/extras/data/trips.json").then(function (r) { return r.json(); })])
    .then(function (got) { init(got[0], got[1]); })
    .catch(function (err) {
      if (window.console) console.error(err);
      $("sheet").innerHTML = navigator.onLine === false ? '<div class="ph"><b>You\'re offline.</b><p>Open this page again when you\'re back online.</p></div>'   // UX-11
        : '<div class="ph"><b>The map couldn\'t load.</b><p>Reload the page to try again.</p></div>';
    });
})();
