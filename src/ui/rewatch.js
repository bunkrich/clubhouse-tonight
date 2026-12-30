/* The Dallas rewatch companion's one script (Dec 28, 2026), built to /assets/rewatch.js. All three pages load it:
   /extras/rewatch/rhod/ (the checklist, the spoiler shield, the passport, the friendship web, the viewers
   chart and the map), /party/ (bingo, the reunion ballot and the quiz) and /tour/ (nothing yet: it is plain HTML).
   What only this script draws comes from /extras/data/rewatch-rhod.json; the globe's land from /extras/data/world.json and its states from us.json,
   asked for only when the map comes near the screen. Ticks and picks stay in this browser (localStorage);
   nothing is sent anywhere. Every control it needs is in the page, hidden until this runs, so nothing moves. */
(function () {
  "use strict";
  var d = document, $ = function (id) { return d.getElementById(id); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var load = function (k, dflt) { try { return JSON.parse(localStorage.getItem(k) || "null") || dflt; } catch (e) { return dflt; } };
  var keep = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* full or private */ } };
  var get = function (u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u); return r.json(); }); };
  var RM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var OUT = { "www.dmagazine.com": "D Magazine", "www.dallasobserver.com": "Dallas Observer", "www.bravotv.com": "Bravo" };

  /* ------------------------------------------------------------------------------------------------ the companion */
  var rows = [].slice.call(d.querySelectorAll(".rwl>li"));
  if (rows.length) companion();
  function companion() {
    var KEY = "ctRwRhod", st = load(KEY, { w: [], sh: false }), D = null;
    if (!st.q) st.q = {};   // trivia answers, episode index -> the answer picked
    var w = {}; st.w.forEach(function (i) { w[i] = 1; });
    var save = function () { delete st.r; st.w = Object.keys(w).map(Number).sort(function (a, b) { return a - b; }); keep(KEY, st); };
    var idOf = function (li) { return "rhod-" + li.id.slice(2); };   // e-s01e04 -> rhod-s01e04
    var idx = {}; rows.forEach(function (li, i) { idx[idOf(li)] = i; });
    var label = function (li) { return li.querySelector(".w>small").textContent.split(" · ")[0]; };   // "S1 E4"
    var nextI = function () { for (var i = 0; i < rows.length; i++) if (!w[i]) return i; return -1; };

    rows.forEach(function (li, i) {
      var t = li.querySelector(".tk"); t.type = "button"; t.setAttribute("aria-label", label(li) + " watched");
      var x = d.createElement("div"); x.className = "x"; li.querySelector(".w").appendChild(x);
      t.addEventListener("click", function () { if (w[i]) delete w[i]; else w[i] = 1; save(); paint(); });
      var b = li.querySelector(".w>b"); b.setAttribute("data-fact", "title"); li.setAttribute("data-facts", "episode");
      var rv = d.createElement("button"); rv.type = "button"; rv.className = "txt rv"; rv.textContent = "Spoiler hidden: show the notes"; rv.hidden = true;
      rv.addEventListener("click", function () { li.classList.remove("sh"); li.classList.add("seen"); rv.hidden = true; });
      li.querySelector(".w>p").before(rv);
    });
    $("opts").hidden = false; $("nextDone").hidden = false;
    $("nextDone").addEventListener("click", function () { var n = nextI(); if (n >= 0) { w[n] = 1; save(); paint(); } });
    var sh = $("shield");
    sh.addEventListener("click", function () { st.sh = !st.sh; save(); paint(); });
    var reset = $("reset"), armed = false;
    reset.addEventListener("click", function () {
      if (!armed) { armed = true; reset.textContent = "Tap again to clear every tick"; return; }
      armed = false; reset.textContent = "Start over"; w = {}; st.q = {}; save(); paint();
    });
    reset.addEventListener("blur", function () { armed = false; reset.textContent = "Start over"; });

    function paint() {
      var n = nextI(), done = Object.keys(w).length;
      rows.forEach(function (li, i) {
        var t = li.querySelector(".tk"); t.setAttribute("aria-pressed", w[i] ? "true" : "false");
        li.classList.toggle("on", !!w[i]); li.classList.toggle("nx", i === n);
        var hide = st.sh && !w[i] && i !== n && (n < 0 ? false : i > n) && !li.classList.contains("seen");
        li.classList.toggle("sh", hide); li.querySelector(".rv").hidden = !hide;
      });
      d.querySelectorAll(".rws").forEach(function (f) {
        var mine = f.querySelectorAll(".rwl>li"), c = 0; mine.forEach(function (li) { if (w[rows.indexOf(li)]) c++; });
        var s = f.querySelector(".sn"); s.textContent = mine.length + " episodes" + (c ? " · " + (c === mine.length ? "all watched" : c + " watched") : "");
      });
      var asked = 0, right = 0;
      Object.keys(st.q).forEach(function (i) { if (D && D.e[i]) { asked++; if (st.q[i] === D.e[i][12][2]) right++; } });
      $("meN").textContent = done + " of " + rows.length + " watched" + (done === rows.length ? ". That's every episode." : "") + (asked ? " · Trivia: " + right + " of " + asked + " right" : "");
      badges();
      if (D) rows.forEach(function (li, i) { quiz(i); });
      $("meBar").style.width = (done / rows.length * 100).toFixed(1) + "%";
      sh.setAttribute("aria-pressed", st.sh ? "true" : "false");
      if (n >= 0) {
        var li = rows[n], a = $("nextT").querySelector("a");
        a.textContent = li.querySelector(".w>b").textContent; a.href = "#" + li.id;
        $("nextS").textContent = li.querySelector(".w>small").textContent;
        if (D) { $("nextA").querySelector(".pk").href = D.e[n][0]; $("nextH").innerHTML = gi("h", "The setup", esc(D.e[n][11])); }
        $("nextDone").hidden = false;
      } else {
        $("nextT").querySelector("a").textContent = "You've watched it all"; $("nextS").textContent = "Fill in the reunion ballot or take the quiz next.";
        $("nextDone").hidden = true; $("nextH").innerHTML = "";
      }
      d.querySelectorAll(".rwst>li").forEach(function (s) {
        var all = s.getAttribute("data-eps").split(" ").every(function (id) { return w[idx[id]]; });
        s.classList.toggle("on", all);
      });
      web(chapterFor(n));
    }

    /* the extras' line glyphs (a bulb, an eye, two people), drawn once and used by every episode */
    var GI = { f: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.8.6 1.1 1.4 1.1 2.2h5c0-.8.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"/>',
      w: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
      p: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18.5 20a6.5 6.5 0 0 0-2.5-5.1"/>',
      q: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.2a2.6 2.6 0 1 1 3.6 2.4c-.7.3-1.1.9-1.1 1.6v.6M12 17h.01"/>',
      h: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
      b: '<circle cx="12" cy="9" r="6"/><path d="M8.6 13.8 7 22l5-2.8 5 2.8-1.6-8.2M12 6.5l.8 1.6 1.7.2-1.2 1.2.3 1.7-1.6-.8-1.6.8.3-1.7-1.2-1.2 1.7-.2z"/>' };
    var sprite = d.createElement("div"); sprite.hidden = true;
    sprite.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg">' + Object.keys(GI).map(function (k) { return '<symbol id="gi-' + k + '" viewBox="0 0 24 24">' + GI[k] + "</symbol>"; }).join("") + "</svg>";
    d.body.appendChild(sprite);
    var gi = function (k, lead, html) { return '<p class="gx gx-' + k + '"><svg aria-hidden="true"><use href="#gi-' + k + '"/></svg><span><b>' + lead + "</b> " + html + "</span></p>"; };
    /* one trivia question per episode, asked only once it is ticked off; the answer stays on this device */
    function quiz(i) {
      var el = $("q" + i), t = D.e[i][12], a = st.q[i], h = "";
      if (!el) return;
      var key = (w[i] ? 1 : 0) + "|" + (a === undefined ? "" : a);
      if (el.getAttribute("data-k") === key) return;   // unchanged: keep the buttons (and the focus) as they are
      el.setAttribute("data-k", key);
      if (!w[i]) h = "Tick this episode off to unlock its question.";
      else {
        h = esc(t[0]) + '<span class="rqa">' + t[1].map(function (o, k) {
          var c = a === undefined ? "" : k === t[2] ? " ok" : k === a ? " no" : "";
          return '<button class="chip' + c + '" type="button" data-a="' + k + '"' + (a === undefined ? "" : " disabled") + ">" + esc(o) + "</button>";
        }).join("") + "</span>";
        if (a !== undefined) h += '<span class="rqr" role="status">' + (a === t[2] ? "Right!" : "Not quite. It's " + esc(t[1][t[2]]) + ".") + "</span>";
      }
      el.innerHTML = '<svg aria-hidden="true"><use href="#gi-q"/></svg><span><b>Trivia</b> ' + h + "</span>";
      el.querySelectorAll("button").forEach(function (b) {
        b.addEventListener("click", function () { st.q[i] = +b.getAttribute("data-a"); save(); paint(); var r = el.querySelector(".rqr"); if (r) { r.setAttribute("tabindex", "-1"); r.focus(); } });
      });
    }
    /* a badge for every season watched to the end, named once it is earned */
    var BADGE = ["Mad Hatter", "Two-Face", "Queen", "L'Infinity", "Who Shot Brandi?"], had = null;
    function badges() {
      var box = $("bd"), now = [];
      if (!box) { box = d.createElement("ul"); box.className = "rwbd"; box.id = "bd"; box.setAttribute("aria-label", "Season badges"); d.querySelector(".rwp").appendChild(box); }
      var h = "";
      d.querySelectorAll(".rws").forEach(function (f, j) {
        var mine = f.querySelectorAll(".rwl>li"), c = 0; mine.forEach(function (li) { if (w[rows.indexOf(li)]) c++; });
        var on = c === mine.length; now.push(on);
        h += '<li class="' + (on ? "on" : "") + (on && had && !had[j] ? " new" : "") + '"><svg aria-hidden="true"><use href="#gi-b"/></svg><b>Season ' + (j + 1) + "</b><small>" +
          (on ? esc(BADGE[j] || "Done") : c + " of " + mine.length) + "</small></li>";
      });
      box.innerHTML = h; had = now;
    }
    function fill() {
      rows.forEach(function (li, i) {
        var e = D.e[i], x = li.querySelector(".x"), name = label(li), h = '<p class="acts"><a class="pk pko" href="' + esc(e[0]) + '" data-track="peacock" aria-label="Watch ' + esc(name) + ' on Peacock">Peacock ↗</a>';
        if (e[1]) h += '<a class="txt" href="' + esc(e[1]) + '" aria-label="After-show podcast for ' + esc(name) + '">Podcast ↗</a>';
        if (e[8]) h += '<a class="txt" href="' + esc(e[8]) + '" aria-label="' + esc(OUT[e[8].split("/")[2]]) + ' recap of ' + esc(name) + '">Recap ↗</a>';
        h += "</p><p class=\"k\">" + e[2] + "M viewers, " + esc(e[6]) + (e[3] ? ' · WWHL that night: <a href="' + esc(e[4]) + '">' + esc(e[3]) + "</a>" : "") + "</p>";
        var more = (e[7] ? gi("f", "Fun fact", esc(e[7][0]) + ' <a href="' + esc(e[7][1]) + '">' + esc(e[7][2]) + " ↗</a>") : "") +
          (e[10] ? gi("w", "Watch for", esc(e[10])) : "") + (e[9] ? gi("p", "Also in it", esc(e[9])) : "");
        h += '<div class="rwx">' + more + '<div class="gx gx-q" id="q' + i + '"></div></div>';
        x.innerHTML = h;
      });
      paint();
    }

    /* an address that names an episode (#e-s02e07, from the dictionary or the tour) opens its season */
    function go() {
      var el = location.hash && d.getElementById(location.hash.slice(1));
      if (!el || !el.closest) return;
      var f = el.closest("details"); if (f) f.open = true;
      el.scrollIntoView({ block: "start" });
    }
    addEventListener("hashchange", go);
    var n0 = nextI(); if (n0 > 0) { var f0 = rows[n0].closest("details"); if (f0) f0.open = true; }
    paint(); go();

    get("/extras/data/rewatch-rhod.json").then(function (data) { D = data; fill(); views(); webSetup(); maps(); })
      .catch(function () { $("viewR").textContent = "The chart could not load. Try again later."; });

    /* --------------------------------------------------------------------------- the friendship web, by chapter */
    var NS = "http://www.w3.org/2000/svg", chapters = [], pick = -1;
    function chapterFor(n) {
      if (!D) return -1;
      var at = n < 0 ? rows.length : n, c = 0;
      D.w.forEach(function (ch, j) { if (idx[ch[1]] <= at) c = j; });
      return c;
    }
    function webSetup() {
      chapters = [].slice.call($("webC").querySelectorAll("button"));
      chapters.forEach(function (b, j) { b.addEventListener("click", function () { pick = j; web(j); }); });
      web(chapterFor(nextI()));
    }
    function web(auto) {
      if (!D || !chapters.length) return;
      var j = pick >= 0 ? pick : auto, ch = D.w[j], names = [];
      D.w.forEach(function (c) { c[2].concat(c[3]).forEach(function (p) { p.forEach(function (x) { if (names.indexOf(x) < 0) names.push(x); }); }); });
      chapters.forEach(function (b, k) { b.setAttribute("aria-pressed", k === j ? "true" : "false"); });
      var here = {}; ch[2].concat(ch[3]).forEach(function (p) { here[p[0]] = here[p[1]] = 1; });
      var W = 600, H = 400, cx = W / 2, cy = H / 2, R = 150, pos = {};
      names.forEach(function (x, k) { var a = -Math.PI / 2 + 2 * Math.PI * k / names.length; pos[x] = [cx + R * 1.45 * Math.cos(a), cy + R * Math.sin(a)]; });
      var line = function (p, cls) { var a = pos[p[0]], b = pos[p[1]]; return '<line class="' + cls + '" x1="' + a[0].toFixed(1) + '" y1="' + a[1].toFixed(1) + '" x2="' + b[0].toFixed(1) + '" y2="' + b[1].toFixed(1) + '"/>'; };
      var h = '<svg viewBox="0 0 ' + W + " " + H + '" aria-hidden="true">' + ch[2].map(function (p) { return line(p, "cl"); }).join("") + ch[3].map(function (p) { return line(p, "fd"); }).join("");
      names.forEach(function (x) { var p = pos[x], on = here[x]; h += '<g class="nd' + (on ? "" : " off") + '"><circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="7"/><text x="' + p[0].toFixed(1) + '" y="' + (p[1] + (p[1] > cy ? 26 : -16)).toFixed(1) + '">' + esc(x) + "</text></g>"; });
      $("web").innerHTML = h + "</svg>";
      var say = function (ps) { return ps.map(function (p) { return p[0] + " and " + p[1]; }).join(", "); };
      $("web").setAttribute("aria-label", ch[0] + ". Close: " + (say(ch[2]) || "nobody") + ". Feuding: " + (say(ch[3]) || "nobody") + ".");
    }

    /* ----------------------------------------------------------------------------------- viewers, one bar each */
    function views() {
      var n = D.e.length, L = 34, W = 780, H = 220, top = 1.2, bw = (W - L) / n, base = H - 24, h = '<svg viewBox="0 0 ' + W + " " + H + '" tabindex="0" aria-label="Viewers per episode. Use the arrow keys to move between episodes.">';
      [.5, 1].forEach(function (g) { var y = base - g / top * (base - 10); h += '<line class="gl" x1="' + L + '" x2="' + W + '" y1="' + y + '" y2="' + y + '"/><text class="gt" x="0" y="' + (y + 4) + '">' + g + "M</text>"; });
      var lastS = "";
      rows.forEach(function (li, i) {
        var v = D.e[i][2], bh = v / top * (base - 10), s = li.id.slice(3, 5);
        if (s !== lastS) { h += '<text class="gt" x="' + (L + i * bw + 1) + '" y="' + (H - 6) + '">S' + (+s) + "</text>"; if (i) h += '<line class="sep" x1="' + (L + i * bw) + '" x2="' + (L + i * bw) + '" y1="10" y2="' + base + '"/>'; lastS = s; }
        h += '<rect class="b' + (/^R/.test(li.querySelector(".tk").textContent) ? " re" : "") + '" data-i="' + i + '" x="' + (L + i * bw + 1).toFixed(1) + '" y="' + (base - bh).toFixed(1) + '" width="' + (bw - 2).toFixed(1) + '" height="' + bh.toFixed(1) + '" rx="2"/>';
      });
      h += '<line class="axis" x1="' + L + '" x2="' + W + '" y1="' + base + '" y2="' + base + '"/></svg>';
      var box = $("views"); box.innerHTML = h;
      var svg = box.firstChild, cur = -1, bars = svg.querySelectorAll(".b");
      var show = function (i) {
        if (i < 0 || i >= n) return; cur = i;
        bars.forEach(function (b, k) { b.classList.toggle("hi", k === i); });
        $("viewR").textContent = label(rows[i]) + ", " + rows[i].querySelector(".w>b").textContent + ": " + D.e[i][2] + "M viewers";
      };
      svg.addEventListener("pointermove", function (ev) { var r = svg.getBoundingClientRect(); show(Math.floor(((ev.clientX - r.left) / r.width * W - L) / bw)); });
      svg.addEventListener("click", function (ev) { var r = svg.getBoundingClientRect(); show(Math.floor(((ev.clientX - r.left) / r.width * W - L) / bw)); });
      svg.addEventListener("keydown", function (ev) {
        if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") { ev.preventDefault(); show(cur < 0 ? 0 : cur + (ev.key === "ArrowRight" ? 1 : -1)); }
      });
    }

    /* ------------------------------------------------------------------------------------------- the trip map */
    /* A globe drawn on a canvas (Dec 28, 2026, Brent: "make the map much better"): an orthographic projection of
       /extras/data/world.json, with the states from /extras/data/us.json once it is zoomed in, an arc from Dallas to
       every trip and the pins as real buttons on top. "Near home" flies in over Texas, "The world" pulls back to the
       whole globe, which turns slowly until someone touches it. Drag to turn it, + and − to zoom. Reduced motion:
       no flights, no turning, no moving dashes. Every frame is drawn from the rAF timestamp (no clock reads). */
    var RAD = Math.PI / 180, VIEWS = { na: [-95, 29, 3.1], w: [-45, 28, 1] };
    function maps() {
      var cv = $("map"), box = cv.parentNode, ctx = cv.getContext("2d"), seg = box.closest(".rwmap").querySelectorAll(".seg button");
      var layer = d.createElement("div"); layer.className = "gpins"; box.appendChild(layer);
      var zoom = d.createElement("div"); zoom.className = "zoom";
      zoom.innerHTML = '<button type="button" aria-label="Zoom in">+</button><button type="button" aria-label="Zoom out">−</button>';
      box.appendChild(zoom);
      var st = { l: VIEWS.na[0], p: VIEWS.na[1], k: VIEWS.na[2] }, view = "na", fly = null, spin = false, sel = "", W = 0, H = 0, R = 0, dpr = 1;
      var land = [], states = [], col = {}, pins = [], shown = false, raf = 0, last = 0, flow = 0;
      var vec = function (lng, lat) { var a = lng * RAD, b = lat * RAD; return [Math.cos(b) * Math.cos(a), Math.cos(b) * Math.sin(a), Math.sin(b)]; };
      var rings = function (geo) {
        var out = [];
        geo.features.forEach(function (f) {
          var g = f.geometry, polys = g.type === "Polygon" ? [g.coordinates] : g.coordinates;
          polys.forEach(function (poly) { poly.forEach(function (r) { if (r[0][1] > -60) out.push(r.map(function (c) { return vec(c[0], c[1]); })); }); });
        });
        return out;
      };
      /* the rotation: turn the globe so (st.l, st.p) faces the viewer; x right, y up, z towards the viewer */
      var M;
      var setM = function () {
        var l = st.l * RAD, p = st.p * RAD, cl = Math.cos(l), sl = Math.sin(l), cp = Math.cos(p), sp = Math.sin(p);
        M = [[-sl, cl, 0], [-sp * cl, -sp * sl, cp], [cp * cl, cp * sl, sp]];
      };
      var rot = function (v) { return [M[0][0] * v[0] + M[0][1] * v[1], M[1][0] * v[0] + M[1][1] * v[1] + M[1][2] * v[2], M[2][0] * v[0] + M[2][1] * v[1] + M[2][2] * v[2]]; };
      var scr = function (r) { return [W / 2 + r[0] * R, H / 2 - r[1] * R]; };
      /* one ring, clipped to the near side: where it goes behind, it follows the rim until it comes back */
      function ring(pts) {
        var n = pts.length, out = null, first = null, started = false, prev = rot(pts[n - 1]);
        var edge = function (a, b) { var t = a[2] / (a[2] - b[2]), x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, m = Math.hypot(x, y) || 1; return [x / m, y / m, 0]; };
        var rim = function (a, b) {   // along the rim from a to b, the short way
          var a0 = Math.atan2(a[1], a[0]), a1 = Math.atan2(b[1], b[0]), da = a1 - a0;
          if (da > Math.PI) da -= 2 * Math.PI; if (da < -Math.PI) da += 2 * Math.PI;
          for (var s = 1, m = Math.ceil(Math.abs(da) / 0.15); s <= m; s++) { var t = a0 + da * s / m; to([Math.cos(t), Math.sin(t), 0]); }
        };
        var to = function (r) { var q = scr(r); if (!started) { ctx.moveTo(q[0], q[1]); started = true; } else ctx.lineTo(q[0], q[1]); };
        var vis = 0;
        for (var i = 0; i < n; i++) {
          var c = rot(pts[i]);
          if (c[2] >= 0) {
            vis++;
            if (prev[2] < 0) { var e = edge(prev, c); if (out) rim(out, e); else { first = e; to(e); } out = null; }
            to(c);
          } else if (prev[2] >= 0) { out = edge(prev, c); to(out); }
          prev = c;
        }
        if (out && first) rim(out, first);
        return vis;
      }
      function readCol() {
        var cs = getComputedStyle(box), g = function (n) { return cs.getPropertyValue(n).trim(); };
        col = { sea1: g("--gs1"), sea2: g("--gs2"), land: g("--gl"), coast: g("--gc"), state: g("--gst"), glow: g("--glow"), glow0: g("--glow0"), arc: g("--garc"), grid: g("--ggr") };
      }
      function size() {
        var first = !W; dpr = Math.min(devicePixelRatio || 1, 2); W = box.clientWidth; H = box.clientHeight;
        if (first && view === "na" && !fly) st.k = kFor("na");
        cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + "px"; cv.style.height = H + "px";
        draw();
      }
      function arcPts(a, b) {   // a great circle from a to b, lifted off the ground in the middle
        var dot = a[0] * b[0] + a[1] * b[1] + a[2] * b[2], w = Math.acos(Math.max(-1, Math.min(1, dot))), s = Math.sin(w) || 1, out = [];
        for (var i = 0; i <= 40; i++) {
          var t = i / 40, f1 = Math.sin((1 - t) * w) / s, f2 = Math.sin(t * w) / s, h = 1 + Math.sin(Math.PI * t) * Math.min(0.015 + w * 0.05, 0.08);
          out.push([(a[0] * f1 + b[0] * f2) * h, (a[1] * f1 + b[1] * f2) * h, (a[2] * f1 + b[2] * f2) * h]);
        }
        return out;
      }
      function draw() {
        if (!W || !M) return;
        R = Math.min(W, H) / 2 * 0.9 * st.k;
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
        var cx = W / 2, cy = H / 2;
        /* the glow around the globe, then the sea */
        var gl = ctx.createRadialGradient(cx, cy, R * 0.92, cx, cy, R * 1.22);
        gl.addColorStop(0, col.glow); gl.addColorStop(1, col.glow0);
        ctx.fillStyle = gl; ctx.beginPath(); ctx.arc(cx, cy, R * 1.22, 0, 7); ctx.fill();
        var sea = ctx.createRadialGradient(cx - R * 0.35, cy - R * 0.4, R * 0.1, cx, cy, R);
        sea.addColorStop(0, col.sea1); sea.addColorStop(1, col.sea2);
        ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.fillStyle = sea; ctx.fill(); ctx.clip();
        /* lines of latitude and longitude, every 15 degrees */
        ctx.beginPath(); ctx.strokeStyle = col.grid; ctx.lineWidth = 1;
        for (var g = -165; g <= 180; g += 15) { var mer = []; for (var la = -90; la <= 90; la += 5) mer.push(vec(g, la)); line(mer); }
        for (var p = -75; p <= 75; p += 15) { var par = []; for (var lo = -180; lo <= 180; lo += 5) par.push(vec(lo, p)); line(par); }
        ctx.stroke();
        ctx.beginPath(); land.forEach(function (r) { ring(r); }); ctx.fillStyle = col.land; ctx.fill();
        ctx.strokeStyle = col.coast; ctx.lineWidth = 0.8; ctx.stroke();
        if (st.k > 1.8 && states.length) { ctx.beginPath(); states.forEach(function (r) { ring(r); }); ctx.strokeStyle = col.state; ctx.lineWidth = 0.7; ctx.stroke(); }
        ctx.restore();
        /* a soft shine on the near side */
        var sh = ctx.createRadialGradient(cx - R * 0.5, cy - R * 0.55, 0, cx - R * 0.5, cy - R * 0.55, R * 1.1);
        sh.addColorStop(0, "rgba(255,255,255,.10)"); sh.addColorStop(1, "rgba(255,255,255,0)");
        ctx.fillStyle = sh; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.fill();
        /* the arcs from Dallas: drawn where they are in front of the globe or off its edge */
        ctx.lineCap = "round";
        var close = st.k > 1.8, h0 = scr(rot(home));
        pins.forEach(function (pn) {
          if (!pn.arc || (close && !pn.near)) return;
          var on = pn.g === sel;
          ctx.beginPath(); ctx.strokeStyle = col.arc; ctx.globalAlpha = sel && !on ? 0.35 : 0.9; ctx.lineWidth = on ? 2.6 : 1.6;
          ctx.setLineDash(RM ? [] : [6, 6]); ctx.lineDashOffset = -flow;
          if (close) {   // zoomed in, the globe is nearly flat: a curve drawn on the screen, bowed to one side
            var q = scr(rot(pn.v)), dx = q[0] - h0[0], dy = q[1] - h0[1];
            ctx.moveTo(h0[0], h0[1]); ctx.quadraticCurveTo((h0[0] + q[0]) / 2 + dy * 0.22, (h0[1] + q[1]) / 2 - dx * 0.22, q[0], q[1]);
          } else {
            var pen = false;
            pn.arc.forEach(function (v) {
              var r = rot(v), q = scr(r), seen = r[2] >= 0 || Math.hypot(r[0], r[1]) > 1;
              if (seen) { if (pen) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); pen = true; } else pen = false;
            });
          }
          ctx.stroke();
        });
        ctx.setLineDash([]); ctx.globalAlpha = 1;
        /* the pins: buttons, moved to where their place is now; hidden on the far side. Labels go right of the pin,
           or left when that side is taken or off the map; a label with no room is left out until its pin is picked. */
        var taken = [], fits = function (x, y, w) {
          if (x < 4 || x + w > W - 4 || y < 4 || y + 24 > H - 4) return false;
          for (var j = 0; j < taken.length; j++) { var t = taken[j]; if (x < t[0] + t[2] + 4 && x + w + 4 > t[0] && y < t[1] + 24 && y + 24 > t[1]) return false; }
          return true;
        };
        pins.slice().sort(function (a, b) { return (b.g === sel) - (a.g === sel) || (b.g === "dal") - (a.g === "dal"); }).forEach(function (pn) {
          var r = rot(pn.v), q = scr(r), hid = r[2] < 0.02 || q[0] < -20 || q[1] < -20 || q[0] > W + 20 || q[1] > H + 20;
          pn.b.hidden = hid; pn.b.tabIndex = hid ? -1 : 0;
          if (hid) return;
          pn.b.style.transform = "translate(" + q[0].toFixed(1) + "px," + q[1].toFixed(1) + "px)";
          var want = close || pn.g === sel || !pn.near, side = "";
          if (want) {
            var w = pn.lw, y = q[1] - 12;
            if (!pn.left && fits(q[0] + 12, y, w)) side = "r"; else if (fits(q[0] - 12 - w, y, w)) side = "l"; else if (fits(q[0] + 12, y, w)) side = "r";
            else if (pn.g === sel) side = q[0] > W / 2 ? "l" : "r";
            if (side) taken.push(side === "r" ? [q[0] + 12, y, w] : [q[0] - 12 - w, y, w]);
          }
          taken.push([q[0] - 9, q[1] - 12, 18]);   // its own dot, which later labels keep clear of
          pn.b.classList.toggle("lab", !!side); pn.b.classList.toggle("left", side === "l");
        });
      }
      function line(pts) {
        var pen = false;
        pts.forEach(function (v) { var r = rot(v); if (r[2] >= 0) { var q = scr(r); if (pen) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); pen = true; } else pen = false; });
      }
      /* the loop runs only while the map is on screen and something moves */
      function tick(ts) {
        raf = 0;
        var dt = last ? Math.min(ts - last, 64) : 16; last = ts;
        var moving = false;
        if (fly) {
          var t = Math.min(1, (ts - (fly.t0 || (fly.t0 = ts))) / fly.ms), e = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
          var dl = fly.l - fly.a.l; dl = ((dl + 540) % 360) - 180;
          st.l = fly.a.l + dl * e; st.p = fly.a.p + (fly.p - fly.a.p) * e;
          st.k = Math.exp(Math.log(fly.a.k) + (Math.log(fly.k) - Math.log(fly.a.k)) * e) * (1 - Math.sin(Math.PI * e) * fly.dip);
          if (t >= 1) fly = null; moving = true;
        } else if (spin) { st.l += dt * 0.004; moving = true; }
        if (!RM) { flow = (flow + dt * 0.02) % 12; moving = true; }
        setM(); draw();
        if (moving && shown) raf = requestAnimationFrame(tick); else last = 0;
      }
      var go = function () { if (!raf && shown) raf = requestAnimationFrame(tick); else if (!shown) { setM(); draw(); } };
      function flyTo(l, p, k) {
        if (RM) { st.l = l; st.p = p; st.k = k; fly = null; go(); return; }
        var far = Math.abs(((l - st.l + 540) % 360) - 180) + Math.abs(p - st.p);
        fly = { a: { l: st.l, p: st.p, k: st.k }, l: l, p: p, k: k, ms: 700 + Math.min(far, 180) * 5, dip: far > 40 && k > 1.5 && st.k > 1.5 ? 0.35 : 0 };
        go();
      }
      var kFor = function (v) { return VIEWS[v][2] * (v === "na" && W && H > W ? Math.min(H / W, 1.25) : 1); };   // a tall phone map can come closer
      var setV = function (v) {
        view = v; spin = v === "w" && !RM;
        seg.forEach(function (s) { s.setAttribute("aria-pressed", s.getAttribute("data-v") === v ? "true" : "false"); });
        flyTo(VIEWS[v][0], VIEWS[v][1], kFor(v));
      };
      seg.forEach(function (s) { s.addEventListener("click", function () { setV(s.getAttribute("data-v")); }); });
      zoom.children[0].addEventListener("click", function () { spin = false; flyTo(st.l, st.p, Math.min(st.k * 1.6, 9)); });
      zoom.children[1].addEventListener("click", function () { spin = false; flyTo(st.l, st.p, Math.max(st.k / 1.6, 0.8)); });

      /* the places: Dallas and its suburbs share the home pin */
      var groups = {};
      Object.keys(D.p).forEach(function (k) { var p = D.p[k], g = p[3] === "dfw" ? "dal" : k; (groups[g] = groups[g] || []).push(k); });
      var epsOf = function (k) { var out = []; D.e.forEach(function (e, i) { if (e[5].indexOf(k) >= 0) out.push(label(rows[i])); }); return out; };
      var home = vec(D.p.dal[2], D.p.dal[1]);
      Object.keys(groups).forEach(function (g) {
        var p = D.p[g], ks = groups[g], name = g === "dal" ? "Dallas and around" : p[0], short = g === "dal" ? "Dallas" : p[0].split(",")[0];
        var b = d.createElement("button"); b.type = "button"; b.className = "gp" + (g === "dal" ? " home" : "");
        b.setAttribute("aria-label", name + (ks.length > 1 ? ", " + ks.length + " places" : ""));
        b.innerHTML = "<i></i><span>" + esc(short) + "</span>";
        b.addEventListener("click", function () { tell(g); });
        layer.appendChild(b);
        var v = vec(p[2], p[1]);
        pins.push({ g: g, v: v, b: b, near: p[3] !== "world", left: g === "dal" || g === "car" || g === "cow", lw: short.length * 6.7 + 18, arc: g === "dal" ? null : arcPts(home, v), lng: p[2], lat: p[1] });
      });
      function tell(g) {
        sel = g; spin = false;
        $("mapR").innerHTML = groups[g].map(function (k) {
          var p = D.p[k], e = epsOf(k);
          return "<b>" + esc(p[0]) + "</b>" + (e.length ? " · " + esc(e.join(", ")) : p[6] ? " · every season" : "") + ". " + esc(p[4]) + ' <a class="txt" href="https://www.google.com/maps/search/?api=1&amp;query=' + encodeURIComponent(p[5]) + '">Map ↗</a>';
        }).join("<br>");
        pins.forEach(function (pn) { pn.b.classList.toggle("sel", pn.g === g); pn.b.setAttribute("aria-pressed", pn.g === g ? "true" : "false"); });
        var pn = pins.filter(function (x) { return x.g === g; })[0];
        flyTo(pn.lng, Math.max(-60, Math.min(60, pn.lat)), Math.max(st.k, pn.near ? 3.1 : 1.6));
      }

      /* dragging turns the globe; on a phone only sideways, so the page still scrolls */
      var drag = null;
      cv.addEventListener("pointerdown", function (ev) { drag = { x: ev.clientX, y: ev.clientY, l: st.l, p: st.p }; spin = false; fly = null; cv.setPointerCapture(ev.pointerId); box.classList.add("drag"); });
      cv.addEventListener("pointermove", function (ev) {
        if (!drag) return;
        var f = 180 / Math.PI / R;
        st.l = drag.l - (ev.clientX - drag.x) * f;
        if (ev.pointerType !== "touch") st.p = Math.max(-70, Math.min(75, drag.p + (ev.clientY - drag.y) * f));
        setM(); draw();
      });
      var up = function () { drag = null; box.classList.remove("drag"); };
      cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
      cv.addEventListener("wheel", function (ev) {   // a pinch on a trackpad, or ctrl + wheel; a plain wheel scrolls the page
        if (!ev.ctrlKey) return; ev.preventDefault(); spin = false; fly = null;
        st.k = Math.max(0.8, Math.min(9, st.k * Math.exp(-ev.deltaY * 0.01))); setM(); draw();
      }, { passive: false });

      readCol(); setM();
      matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () { readCol(); draw(); });
      if ("ResizeObserver" in window) new ResizeObserver(size).observe(box); else { addEventListener("resize", size); size(); }
      var loaded = false;
      var geo = function () {
        if (loaded) return; loaded = true;
        get("/extras/data/world.json").then(function (w) { land = rings(w); draw(); return get("/extras/data/us.json"); })
          .then(function (us) { states = rings(us); draw(); })
          .catch(function () { if (!land.length) $("mapR").textContent = "The map could not load. The places are listed below."; });
      };
      if ("IntersectionObserver" in window) {
        new IntersectionObserver(function (es) { shown = es[es.length - 1].isIntersecting; if (shown) { geo(); go(); } }, { rootMargin: "200px" }).observe(box);
      } else { shown = true; geo(); go(); }
    }
  }

  /* --------------------------------------------------------------------------------------------- the party kit */
  var bingo = $("bingo");
  if (bingo) {
    var ALL = JSON.parse(bingo.getAttribute("data-all")), sq = [].slice.call(bingo.querySelectorAll("button:not(.fr)"));
    var BK = "ctRwBingo", bs = load(BK, null);
    var deal = function () {
      var pool = ALL.map(function (_, i) { return i; });
      for (var i = pool.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = pool[i]; pool[i] = pool[j]; pool[j] = t; }
      bs = { c: pool.slice(0, sq.length), m: [] }; keep(BK, bs); lay();
    };
    var lay = function () {
      sq.forEach(function (b, i) { b.textContent = ALL[bs.c[i]]; b.setAttribute("aria-pressed", bs.m.indexOf(i) >= 0 ? "true" : "false"); });
      check();
    };
    var check = function () {
      var on = [].slice.call(bingo.children).map(function (b) { return b.getAttribute("aria-pressed") === "true"; }), lines = 0;
      for (var r = 0; r < 5; r++) { var row = true, col = true; for (var c = 0; c < 5; c++) { row = row && on[r * 5 + c]; col = col && on[c * 5 + r]; } lines += row + col; }
      var d1 = true, d2 = true; for (var k = 0; k < 5; k++) { d1 = d1 && on[k * 6]; d2 = d2 && on[(k + 1) * 4]; } lines += d1 + d2;
      $("bingoR").textContent = lines ? "Bingo! " + (lines > 1 ? lines + " lines." : "") : "";
      bingo.classList.toggle("won", lines > 0);
    };
    sq.forEach(function (b, i) {
      b.addEventListener("click", function () {
        var k = bs.m.indexOf(i); if (k >= 0) bs.m.splice(k, 1); else bs.m.push(i);
        keep(BK, bs); b.setAttribute("aria-pressed", k >= 0 ? "false" : "true"); check();
      });
    });
    $("deal").hidden = false; $("deal").addEventListener("click", deal);
    if (bs && bs.c && bs.c.length === sq.length && Math.max.apply(null, bs.c) < ALL.length) lay(); else deal();

    var ballot = $("ballot"), VK = "ctRwBallot", bv = load(VK, {});
    [].slice.call(ballot.elements).forEach(function (el) {
      if (el.name && bv[el.name]) el.value = bv[el.name];
      el.addEventListener("change", function () { bv[el.name] = el.value; keep(VK, bv); });
    });
    ballot.addEventListener("submit", function (e) { e.preventDefault(); });
    $("copyB").hidden = false;
    $("copyB").addEventListener("click", function () {
      var lines = ["My Real Housewives of Dallas " + ballot.elements.season.value + " reunion ballot"];
      ballot.querySelectorAll("label.rwq").forEach(function (l, i) { if (!i) return; var s = l.querySelector("select"); lines.push(l.firstChild.textContent + ": " + (s.value || "–")); });
      var t = lines.join("\n"), r = $("ballotR");
      (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { r.textContent = "Copied. Paste it in the group chat."; }, function () { r.textContent = t; });
    });

    var quiz = $("quiz"), PEOPLE = JSON.parse(quiz.getAttribute("data-p")), qs = quiz.querySelectorAll("fieldset");
    $("quizGo").hidden = false;
    quiz.addEventListener("submit", function (e) {
      e.preventDefault();
      var score = PEOPLE.map(function () { return 0; }), last = -1, all = true;
      qs.forEach(function (f, i) { var c = f.querySelector("input:checked"); if (!c) { all = false; return; } score[+c.value] += 1 + i / 100; last = +c.value; });
      var out = $("quizR");
      if (!all) { out.innerHTML = '<p class="k">Answer all ' + qs.length + " questions first.</p>"; return; }
      var best = score.indexOf(Math.max.apply(null, score)), t = PEOPLE[best >= 0 ? best : last], cut = t.indexOf(": ");
      out.innerHTML = '<div class="card box start"><p class="lab">You are</p><h3>' + esc(t.slice(0, cut)) + "</h3><p>" + esc(t.charAt(cut + 2).toUpperCase() + t.slice(cut + 3)) + "</p></div>";
      out.scrollIntoView({ block: "nearest", behavior: RM ? "auto" : "smooth" });
    });
  }
})();
