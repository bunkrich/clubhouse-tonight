/* Bravo Spots (/extras/spots/): the map, the spot card and the filters. Built to /assets/spots.js.
   The page arrives with every spot listed by place (plain HTML, drawn at build by src/build/extras.js). This script
   loads /extras/data/spots.json and the shapes (/extras/data/us.json for the US, /extras/data/world.json for the rest)
   after first paint, draws the pins, opens a spot in the card beside the map and hides the rows the filters leave out.
   It never draws the list again, so nothing on the page moves when it runs.
   The map works the way Trip Atlas's does (src/ui/trips.js): a plain SVG with no tiles and nothing from another site,
   drag and pinch to move, one pin at a time in the Tab order, the arrow keys move from pin to pin, Enter opens a spot,
   plus and minus zoom, 0 shows every spot, Escape closes the card. Its projection squeezes longitude by cos 38°, so
   the US keeps its shape, and it zooms far enough in to tell one West Hollywood bar from the next.
   The address names the open spot (#sur-restaurant-and-lounge), written with History.prototype's own replaceState:
   Umami wraps history.replaceState to count a page view, and opening a spot is not a new page (AN-02).
   Choices are kept in localStorage ("ctspots1"). */
(function () {
  "use strict";
  var d = document, $ = function (id) { return d.getElementById(id); };
  var CFG = {}; try { CFG = JSON.parse($("shows").textContent); } catch (e) { }
  var COL = CFG.col || {}, NAME = CFG.name || {}, BOX = CFG.box || {}, KINDS = CFG.kinds || {}, GROUPS = CFG.groups || {};
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var fmt = function (n) { return Number(n).toLocaleString("en-US"); };
  var RM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var safeUrl = function (u) { return /^https:\/\//.test(u) ? u : "#"; };
  var host = function (u) { try { return new URL(u).hostname.replace(/^www\./, ""); } catch (e) { return "source"; } };
  var cv = function (k) { var c = COL[k] || ["#beb4da", "#574c78"]; return "--c1:" + c[0] + ";--c2:" + c[1] + (c[2] ? ";--n1:" + c[2] : ""); };
  var spots = [], byId = {}, cur = null, order = [];
  var F = { l: "", c: true, show: "", kind: "", q: "", m: "" };   // link (own / filmed), closed shown, show, kind group, search, place
  var st = (function () { try { return JSON.parse(localStorage.getItem("ctspots1") || "{}"); } catch (e) { return {}; } })();
  var save = function () { try { localStorage.setItem("ctspots1", JSON.stringify({ l: F.l, c: F.c, show: F.show, kind: F.kind })); } catch (e) { } };

  /* ---------- the map ---------- */
  var SQ = Math.cos(38 * Math.PI / 180), K = 1000 / 360, LATTOP = 84, LATBOT = -58, WW = 1000 * SQ, WH = (LATTOP - LATBOT) * K;
  var P = function (lat, lng) { return [(lng + 180) * K * SQ, (LATTOP - lat) * K]; };
  var svg = $("map"), V = { x: 0, y: 0, w: WW, h: WH }, ASKED = V;
  var boxV = function (b, pad) {   // [lat0, lng0, lat1, lng1] to a view, with room around it
    var a = P(b[2], b[1]), c = P(b[0], b[3]), w = Math.max(c[0] - a[0], .5), h = Math.max(c[1] - a[1], .4); pad = pad === undefined ? .25 : pad;
    return { x: a[0] - w * pad, y: a[1] - h * pad, w: w * (1 + 2 * pad), h: h * (1 + 2 * pad) };
  };
  var USA = [24.5, -124.8, 49.4, -66.9];
  function fitAspect(v) { var r = svg.clientWidth / svg.clientHeight || 2, w = v.w, h = v.h, cx = v.x + w / 2, cy = v.y + h / 2; if (w / h > r) h = w / r; else w = h * r; return { x: cx - w / 2, y: cy - h / 2, w: w, h: h }; }
  function clampV(v) { var w = Math.min(Math.max(v.w, WW / 3000), WW * 1.4), h = v.h * w / v.w; return { x: Math.min(Math.max(v.x, -w * .5), WW - w * .5), y: Math.min(Math.max(v.y, -h * .5), WH - h * .5), w: w, h: h }; }
  function setV(v) { ASKED = v; V = clampV(fitAspect(v)); svg.setAttribute("viewBox", V.x + " " + V.y + " " + V.w + " " + V.h); sizePins(); }
  function pinsOf(id) { return [].slice.call(d.querySelectorAll("#pins circle")).filter(function (c) { return id === undefined || c.getAttribute("data-id") === id; }); }
  function sizePins() {
    var s = svg.clientWidth ? V.w / svg.clientWidth : 1;
    pinsOf().forEach(function (c) { c.setAttribute("r", (+c.getAttribute("data-r0") + (c.getAttribute("data-id") === cur ? 3 : 0)) * s); });
    labels(s);
    var f = d.activeElement; if (halo.classList.contains("on") && f && f.matches && f.matches("#pins circle")) haloOn(f);
  }
  /* Town names, so a zoomed-in map is not a blank sheet: one per town with spots, shown once the view is a few degrees
     wide, the towns with the most spots first and any that would overlap one already shown left out. */
  var labs = [];
  function labels(s) {
    var g = $("labs"); if (!g || !labs.length) return;
    var show = V.w < 9, fs = 12 * s, taken = [];
    g.style.fontSize = fs.toFixed(5) + "px"; g.style.strokeWidth = (3.5 * s).toFixed(5) + "px";   // a style, so the page's own font-size can't win
    labs.forEach(function (l) {
      var on = show && l.x > V.x && l.x < V.x + V.w && l.y > V.y && l.y < V.y + V.h;
      if (on) {
        var w = l.name.length * fs * .58, b = [l.x - w / 2, l.y + 9 * s, l.x + w / 2, l.y + 9 * s + fs * 1.2];
        on = !taken.some(function (t) { return b[0] < t[2] && b[2] > t[0] && b[1] < t[3] && b[3] > t[1]; });
        if (on) taken.push(b);
      }
      l.el.setAttribute("y", (l.y + 9 * s + fs).toFixed(5)); l.el.style.display = on ? "" : "none";
    });
  }
  function makeLabels() {
    var by = {};
    spots.forEach(function (s) { var k = s.city + "|" + (s.region || "") + "|" + s.country, c = by[k] = by[k] || { name: s.city, la: 0, ln: 0, n: 0 }; c.la += s.lat; c.ln += s.lng; c.n++; });
    labs = Object.keys(by).map(function (k) { var c = by[k], p = P(c.la / c.n, c.ln / c.n); return { name: c.name, x: p[0], y: p[1], n: c.n }; }).sort(function (a, b) { return b.n - a.n; });
    var ns = "http://www.w3.org/2000/svg";
    labs.forEach(function (l) { var t = d.createElementNS(ns, "text"); t.setAttribute("x", l.x.toFixed(5)); t.setAttribute("y", l.y.toFixed(5)); t.textContent = l.name; $("labs").appendChild(t); l.el = t; });
  }
  function animateTo(t) {
    if (RM) { setV(t); return; }
    var a = { x: V.x, y: V.y, w: V.w, h: V.h }, b = clampV(fitAspect(t)), t0 = null, dur = 800;
    requestAnimationFrame(function step(n) {
      if (t0 === null) t0 = n;
      var p = Math.min(1, (n - t0) / dur), e = p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      /* zoom in proportion (by the log of the width), so a flight from the whole US into one city does not race */
      var lw = Math.log(a.w) + (Math.log(b.w) - Math.log(a.w)) * e, w = Math.exp(lw), k = (a.w === b.w) ? e : (w - a.w) / (b.w - a.w);
      setV({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, w: w, h: a.h + (b.h - a.h) * k });
      if (p < 1) requestAnimationFrame(step); else ASKED = t;
    });
  }
  function zoomAt(f, px, py) { var r = svg.getBoundingClientRect(), mx = V.x + (px - r.left) / r.width * V.w, my = V.y + (py - r.top) / r.height * V.h; setV({ x: mx - (mx - V.x) / f, y: my - (my - V.y) / f, w: V.w / f, h: V.h / f }); }
  function home() {   // the view a place chip or the reset button asks for: the place's spots, or the US, or all of them
    if (F.m && BOX[F.m]) return boxV(BOX[F.m]);
    var v = visible().filter(function (s) { return !F.m || s.m === F.m; });
    if (F.m && v.length) { var la = v.map(function (s) { return s.lat; }), ln = v.map(function (s) { return s.lng; }); return boxV([Math.min.apply(null, la), Math.min.apply(null, ln), Math.max.apply(null, la), Math.max.apply(null, ln)], .12); }
    return boxV(USA, .04);
  }
  function land(world, us) {
    var ring = function (r) { var s = "", prev = null; r.forEach(function (c) { var p = P(Math.max(LATBOT - 5, Math.min(LATTOP + 5, c[1])), c[0]); s += (prev === null || Math.abs(c[0] - prev) > 180 ? "M" : "L") + p[0].toFixed(3) + "," + p[1].toFixed(3); prev = c[0]; }); return s + "Z"; };
    var paths = function (geo, skip) {
      var out = "";
      geo.features.forEach(function (f) {
        var g = f.geometry; if (!g || (skip && f.properties && f.properties.n === skip)) return;
        var polys = g.type === "Polygon" ? [g.coordinates] : g.type === "MultiPolygon" ? g.coordinates : [];
        polys.forEach(function (p) { if (Math.max.apply(null, p[0].map(function (c) { return c[1]; })) < -55) return; p.forEach(function (r) { out += ring(r); }); });
      });
      return out;
    };
    $("land").innerHTML = '<path d="' + paths(world, "United States of America") + '"/><path class="us" d="' + paths(us) + '"/>';
  }
  /* drag to move, pinch to zoom */
  var pts = new Map(), moved = 0, startV = null, startMid = null, startDist = 0;
  var vals = function () { var a = []; pts.forEach(function (v) { a.push(v); }); return a; };
  svg.addEventListener("pointerdown", function (e) { try { svg.setPointerCapture(e.pointerId); } catch (x) { } pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; startV = { x: V.x, y: V.y, w: V.w, h: V.h }; var a = vals(); startMid = a.length > 1 ? [(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2] : a[0]; startDist = a.length > 1 ? Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]) : 0; svg.classList.add("drag"); });
  svg.addEventListener("pointermove", function (e) {
    if (!pts.has(e.pointerId)) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    var a = vals(), r = svg.getBoundingClientRect(), mid = a.length > 1 ? [(a[0][0] + a[1][0]) / 2, (a[0][1] + a[1][1]) / 2] : a[0], f = 1;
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
  $("zin").onclick = zin; $("zout").onclick = zout; $("zreset").onclick = function () { animateTo(home()); };
  if ("ResizeObserver" in window) new ResizeObserver(function () { setV(ASKED); }).observe(svg);

  /* ---------- the map from the keyboard (Trip Atlas's rules, A11Y-07) ---------- */
  function rove(c) { pinsOf().forEach(function (x) { x.setAttribute("tabindex", x === c ? "0" : "-1"); }); }
  function inView() {
    var all = pinsOf(), m = .04, at = function (c, k) { return +c.getAttribute(k); };
    var seen = all.filter(function (c) { var x = at(c, "cx"), y = at(c, "cy"); return x >= V.x + V.w * m && x <= V.x + V.w * (1 - m) && y >= V.y + V.h * m && y <= V.y + V.h * (1 - m); });
    return seen.sort(function (a, b) { return at(a, "cx") - at(b, "cx") || at(a, "cy") - at(b, "cy"); })[0] || all[0];
  }
  var halo = $("halo");
  function haloOn(c) {
    var vis = true; try { vis = c.matches(":focus-visible"); } catch (e) { }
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
      if (along <= 1e-6) return;
      var s = along + across * 2;
      if (s < score) { score = s; best = o; }
    });
    return best;
  }
  function reveal(c) {
    var x = +c.getAttribute("cx"), y = +c.getAttribute("cy"), m = .06;
    if (x < V.x + V.w * m || x > V.x + V.w * (1 - m) || y < V.y + V.h * m || y > V.y + V.h * (1 - m)) setV({ x: x - V.w / 2, y: y - V.h / 2, w: V.w, h: V.h });
  }
  svg.addEventListener("keydown", function (e) {
    var c = e.target.closest && e.target.closest("circle[data-id]"), k = e.key;
    if (k === "+" || k === "=") { e.preventDefault(); zin(); return; }
    if (k === "-" || k === "_") { e.preventDefault(); zout(); return; }
    if (k === "0") { e.preventDefault(); animateTo(home()); return; }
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
  d.addEventListener("pointermove", function (e) { if (e.pointerType === "touch") return; var el = e.target.closest && e.target.closest("#pins [data-t]"); if (el && !pts.size) showTip(e.clientX, e.clientY, el); else hideTip(); });
  svg.addEventListener("focusin", function (e) { var el = e.target.closest && e.target.closest("[data-t]"); if (el) { var r = el.getBoundingClientRect(); showTip(r.left, r.top, el); } });
  svg.addEventListener("focusout", hideTip);

  /* ---------- what is in view ---------- */
  var owned = function (s) { return s.link !== "filmed"; };
  var words = function (s) { return [s.name, s.city, s.region || "", s.country, s.neighborhood || "", (s.people || []).join(" "), s.shows.map(function (k) { return NAME[k] || k; }).join(" "), KINDS[s.kind] || ""].join(" ").toLowerCase(); };
  function visible(ignorePlace) {
    var q = F.q.trim().toLowerCase();
    return spots.filter(function (s) {
      return (F.c || s.status !== "closed") && (!F.l || (F.l === "own") === owned(s)) && (!F.show || s.shows.indexOf(F.show) >= 0) &&
        (!F.kind || GROUPS[s.kind] === F.kind) && (ignorePlace || !F.m || s.m === F.m) && (!q || s._w.indexOf(q) >= 0);
    });
  }
  var place = function (s) { return [s.city, s.country === "USA" ? s.region : s.country].filter(Boolean).join(", "); };
  var LINK = { owned: "Owned by", "co-owned": "Co-owned by", founded: "Founded by", staff: "Run by", filmed: "Seen with" };
  var PH = '<div class="ph"><b>Pick a pin.</b><p>Or tap a spot in the list below. Who owns it, what happened there and how to get there show up here.</p></div>';
  function status(s) {
    if (s.status === "closed") return "Closed" + (s.closed ? " in " + s.closed : "");
    if (s.status === "unknown") return "Couldn't confirm it's open: check before you go";
    return "Open" + (s.opened ? " · since " + s.opened : "");
  }
  function sheet(s) {
    if (!s) { $("sheet").innerHTML = PH; return; }
    var i = order.indexOf(s.id);
    var q = encodeURIComponent(s.precision === "town" ? place(s) + (s.country === "USA" ? "" : ", " + s.country) : [s.name, s.address || "", s.city, s.region || "", s.country].filter(Boolean).join(", "));
    var who = (s.people || []).length ? '<p class="meta"><span>' + LINK[s.link] + " " + esc(s.people.join(", ")) + "</span></p>" : "";
    $("sheet").innerHTML = '<div class="frs">' + s.shows.map(function (k) { return '<span class="fr"><i class="dot" style="' + cv(k) + '" aria-hidden="true"></i>' + esc(NAME[k] || k) + "</span>"; }).join("") + "</div>" +
      '<h3 tabindex="-1">' + esc(s.name) + '</h3><p class="meta"><span>' + esc(KINDS[s.kind] || "Spot") + "</span><span>" + esc(place(s)) + (s.neighborhood ? " · " + esc(s.neighborhood) : "") + "</span>" +
      (s.confidence === "reported" ? '<span class="st rep">Reported</span>' : "") + '</p><p class="open ' + s.status + '">' + esc(status(s)) + "</p>" +
      '<p class="hook">' + esc(s.hook) + "</p>" + (s.scene ? '<p class="scene"><b>On the show</b> ' + esc(s.scene) + "</p>" : "") + who +
      (s.address ? '<p class="meta"><span>' + esc(s.address) + "</span></p>" : "") +
      '<p class="acts"><a class="btn" href="https://www.google.com/maps/search/?api=1&amp;query=' + q + '" target="_blank" rel="noopener">' + (s.precision === "town" ? "Find the town" : "Directions") + " ↗</a></p>" +
      '<p class="srcs">Sources: ' + s.sources.map(function (u) { return '<a class="txt" href="' + esc(safeUrl(u)) + '" target="_blank" rel="noopener" data-track="source">' + esc(host(u)) + " ↗</a>"; }).join(" ") + "</p>" +
      '<div class="pn"><button class="btn" type="button" data-go="-1"' + (i <= 0 ? " disabled" : "") + '>‹ Previous</button><button class="btn p" type="button" data-go="1"' + (i < 0 || i >= order.length - 1 ? " disabled" : "") + ">Next ›</button></div>";
  }
  function pick(id, fly) {
    var s = byId[id]; if (!s) return;
    var had = d.activeElement && d.activeElement.closest && d.activeElement.closest("#pins circle");
    cur = id; sheet(s);
    pinsOf().forEach(function (c) { c.classList.toggle("sel", c.getAttribute("data-id") === id); });
    pinsOf(id).forEach(function (c) { c.parentNode.appendChild(c); });
    if (had) had.focus();
    sizePins();
    [].forEach.call(d.querySelectorAll("#list li[data-id]"), function (li) { li.firstChild.setAttribute("aria-current", String(li.getAttribute("data-id") === id)); });
    try { History.prototype.replaceState.call(history, null, "", "#" + id); } catch (e) { }
    if (fly !== false) {
      var p = P(s.lat, s.lng), w = s.precision === "town" ? 1.6 : .3;
      if (V.w < w * 1.2 && p[0] > V.x && p[0] < V.x + V.w && p[1] > V.y && p[1] < V.y + V.h) return;   // already close and in view
      animateTo({ x: p[0] - w / 2, y: p[1] - w * .3, w: w, h: w * .6 });
    }
  }
  function bring() {   // one column: the card is under the map, so bring it up (Trip Atlas's DES-03)
    var s = $("sheet"), r = s.getBoundingClientRect(), m = d.querySelector(".atlas").getBoundingClientRect();
    if (r.top < m.bottom) return false;
    var top = parseFloat(getComputedStyle(d.documentElement).scrollPaddingTop) || 0;
    s.scrollIntoView({ block: r.height <= innerHeight - top ? "end" : "start", behavior: RM ? "auto" : "smooth" });
    return true;
  }
  function clear() {
    var was = cur, inSheet = d.activeElement && $("sheet").contains(d.activeElement);
    cur = null; sheet(null); draw();
    try { History.prototype.replaceState.call(history, null, "", location.pathname + location.search); } catch (e) { }
    if (inSheet) { var b = d.querySelector('#list li[data-id="' + was + '"] button'); if (b) b.focus(); }
  }
  function draw() {
    var v = visible(), all = visible(true), html = "", groups = {};
    v.forEach(function (s) { var k = s.lat.toFixed(3) + "," + s.lng.toFixed(3); (groups[k] = groups[k] || []).push(s); });
    Object.keys(groups).forEach(function (gk) {
      var g = groups[gk], n = g.length;
      g.forEach(function (s, j) {
        var lat = s.lat, lng = s.lng;
        if (n > 1) { var a = 2 * Math.PI * j / n, r = (s.precision === "town" ? .03 : .0012) * Math.sqrt(n); lat += r * Math.sin(a); lng += r * Math.cos(a) / Math.cos(lat * Math.PI / 180); }
        var p = P(lat, lng), r0 = s.precision === "venue" ? 6 : 8, c = COL[s.shows[0]] || ["#beb4da", "#574c78"];
        var u = " · " + (NAME[s.shows[0]] || "") + " · " + (KINDS[s.kind] || "") + (s.status === "closed" ? " · closed" : "");
        html += '<circle class="pin' + (s.status === "closed" ? " un" : "") + (s.id === cur ? " sel" : "") + '" role="button" tabindex="-1" data-id="' + esc(s.id) + '" data-r0="' + r0 + '" cx="' + p[0].toFixed(4) + '" cy="' + p[1].toFixed(4) + '" r="' + r0 + '" style="--pf:' + c[0] + ";--ps:" + c[1] + '" aria-label="' + esc(s.name + ", " + place(s) + u.replace(/ · /g, ", ")) + '" data-t="' + esc(s.name) + '" data-u="' + esc(u) + '"/>';
      });
    });
    $("pins").innerHTML = html;
    var first = (cur && pinsOf(cur)[0]) || inView(); if (first) first.setAttribute("tabindex", "0");
    sizePins();
    /* the list: hide what the filters leave out, and any place with nothing left */
    var on = {}; v.forEach(function (s) { on[s.id] = 1; });
    order = [];
    [].forEach.call(d.querySelectorAll("#list .pl"), function (pl) {
      var n = 0;
      [].forEach.call(pl.querySelectorAll("li"), function (li) { var id = li.getAttribute("data-id"), show = !!on[id]; li.hidden = !show; if (show) { n++; order.push(id); } });
      pl.hidden = !n; var c = pl.querySelector(".cnt"); if (c) c.textContent = n;
    });
    $("none").hidden = v.length > 0;
    /* the place chips say how many spots each holds under the other filters */
    [].forEach.call(d.querySelectorAll("#places .chip"), function (b) {
      var m = b.getAttribute("data-m"), n = m ? all.filter(function (s) { return s.m === m; }).length : all.length;
      b.setAttribute("aria-pressed", String(m === F.m)); b.hidden = !!m && !n;
      var i = b.querySelector("i.n"); if (i) i.textContent = n;
    });
    var shows = {}, cities = {}, countries = {};
    v.forEach(function (s) { s.shows.forEach(function (k) { shows[k] = 1; }); cities[s.city + "|" + (s.region || "") + "|" + s.country] = 1; countries[s.country] = 1; });
    $("nT").textContent = fmt(v.length); $("nO").textContent = fmt(v.filter(owned).length); $("nF").textContent = fmt(v.filter(function (s) { return !owned(s); }).length) + " filmed-here spots";
    $("nP").textContent = fmt(v.filter(function (s) { return s.status === "open"; }).length);
    var closed = spots.filter(function (s) { return s.status === "closed"; }).length;
    $("nX").textContent = F.c ? v.filter(function (s) { return s.status === "closed"; }).length + " closed, kept for history" : closed + " closed spots hidden";
    $("nC").textContent = fmt(Object.keys(cities).length);
    $("listHead").textContent = fmt(v.length) + " spot" + (v.length === 1 ? "" : "s") + ", open ones first in each place. Tap one to see it on the map." + (F.c ? "" : " Closed spots are hidden; tap With closed for the history.");
    if (cur && !on[cur]) { cur = null; sheet(null); } else if (cur) sheet(byId[cur]);
    save();
  }
  function segs() {
    [].forEach.call(d.querySelectorAll("#filters [data-l]"), function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-l") === F.l)); });
    [].forEach.call(d.querySelectorAll("#filters [data-c]"), function (b) { b.setAttribute("aria-pressed", String((b.getAttribute("data-c") === "1") === F.c)); });
    $("show").value = F.show; $("kind").value = F.kind;
  }
  function init(world, us, data) {
    spots = data.spots; spots.forEach(function (s) { byId[s.id] = s; s._w = words(s); });
    if (st.l === "own" || st.l === "filmed") F.l = st.l;
    if (typeof st.c === "boolean") F.c = st.c;
    if (st.show && NAME[st.show]) F.show = st.show;
    if (st.kind === "eat" || st.kind === "shop" || st.kind === "see") F.kind = st.kind;
    var h = ""; try { h = decodeURIComponent(location.hash.slice(1)).toLowerCase(); } catch (e) { }
    var hs = byId[h];
    if (hs) { F = { l: "", c: F.c || hs.status === "closed", show: "", kind: "", q: "", m: "" }; }
    land(world, us); makeLabels(); setV(home()); segs(); draw();
    if (hs) setTimeout(function () { pick(hs.id); }, 150);
    d.querySelector("#filters").addEventListener("click", function (e) {
      var b = e.target.closest("button"); if (!b) return;
      if (b.hasAttribute("data-l")) F.l = b.getAttribute("data-l");
      else if (b.hasAttribute("data-c")) F.c = b.getAttribute("data-c") === "1";
      else if (b.hasAttribute("data-m")) { F.m = b.getAttribute("data-m"); segs(); draw(); animateTo(home()); return; }
      else return;
      segs(); draw();
    });
    $("show").addEventListener("change", function () { F.show = this.value; draw(); });
    $("kind").addEventListener("change", function () { F.kind = this.value; draw(); });
    var qt; $("q").addEventListener("input", function () { var me = this; clearTimeout(qt); qt = setTimeout(function () { F.q = me.value; draw(); }, 160); });
    $("clear").addEventListener("click", function () { F = { l: "", c: true, show: "", kind: "", q: "", m: "" }; $("q").value = ""; segs(); draw(); animateTo(home()); });
    var open = function (id) { pick(id); if (!bring()) $("map-band").scrollIntoView({ behavior: RM ? "auto" : "smooth", block: "start" }); var hh = $("sheet").querySelector("h3"); if (hh) hh.focus({ preventScroll: true }); };
    $("list").addEventListener("click", function (e) { var b = e.target.closest("li[data-id] button"); if (b) open(b.parentNode.getAttribute("data-id")); });
    $("sheet").addEventListener("click", function (e) {
      var b = e.target.closest("[data-go]"); if (!b) return; var dir = b.getAttribute("data-go"), i = order.indexOf(cur) + (+dir);
      if (order[i]) { pick(order[i]); var again = $("sheet").querySelector('[data-go="' + dir + '"]:not([disabled])') || $("sheet").querySelector("[data-go]:not([disabled])"); if (again) again.focus(); }
    });
    d.addEventListener("keydown", function (e) { if (e.key === "Escape" && cur) clear(); });
    addEventListener("hashchange", function () {   // a link to another spot on this page (#the-brownstone)
      var id = ""; try { id = decodeURIComponent(location.hash.slice(1)).toLowerCase(); } catch (e) { }
      var s = byId[id]; if (!s || id === cur) return;
      if (!visible().some(function (x) { return x.id === id; })) { F = { l: "", c: true, show: "", kind: "", q: "", m: "" }; $("q").value = ""; segs(); draw(); }
      pick(id);
    });
  }
  var get = function (u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u + " " + r.status); return r.json(); }); };
  Promise.all([get("/extras/data/world.json"), get("/extras/data/us.json"), get("/extras/data/spots.json")])
    .then(function (g) { init(g[0], g[1], g[2]); })
    .catch(function (err) {
      if (window.console) console.error(err);
      $("sheet").innerHTML = navigator.onLine === false ? '<div class="ph"><b>You\'re offline.</b><p>Open this page again when you\'re back online. The list below still works.</p></div>'
        : '<div class="ph"><b>The map couldn\'t load.</b><p>Reload the page to try again. The list below still works.</p></div>';
    });
})();
