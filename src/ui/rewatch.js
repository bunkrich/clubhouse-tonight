/* The Dallas rewatch companion's one script (Dec 28, 2026), built to /assets/rewatch.js. All three pages load it:
   /extras/rewatch/rhod/ (the checklist, the stars, the spoiler shield, the passport, the friendship web, the viewers
   chart and the map), /party/ (bingo, the reunion ballot and the quiz) and /tour/ (nothing yet: it is plain HTML).
   What only this script draws comes from /extras/data/rewatch-rhod.json; the map's land from /extras/data/world.json,
   asked for only when the map comes near the screen. Ticks, stars and picks stay in this browser (localStorage);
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
    var KEY = "ctRwRhod", st = load(KEY, { w: [], r: {}, sh: false }), D = null;
    var w = {}; st.w.forEach(function (i) { w[i] = 1; });
    var save = function () { st.w = Object.keys(w).map(Number).sort(function (a, b) { return a - b; }); keep(KEY, st); };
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
      armed = false; reset.textContent = "Start over"; w = {}; st.r = {}; save(); paint(); stars();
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
      $("meN").textContent = done + " of " + rows.length + " watched" + (done === rows.length ? ". That's every episode." : "");
      $("meBar").style.width = (done / rows.length * 100).toFixed(1) + "%";
      sh.setAttribute("aria-pressed", st.sh ? "true" : "false");
      if (n >= 0) {
        var li = rows[n], a = $("nextT").querySelector("a");
        a.textContent = li.querySelector(".w>b").textContent; a.href = "#" + li.id;
        $("nextS").textContent = li.querySelector(".w>small").textContent;
        if (D) $("nextA").querySelector(".pk").href = D.e[n][0];
        $("nextDone").hidden = false;
      } else {
        $("nextT").querySelector("a").textContent = "You've watched it all"; $("nextS").textContent = "Fill in the reunion ballot or take the quiz next.";
        $("nextDone").hidden = true;
      }
      d.querySelectorAll(".rwst>li").forEach(function (s) {
        var all = s.getAttribute("data-eps").split(" ").every(function (id) { return w[idx[id]]; });
        s.classList.toggle("on", all);
      });
      web(chapterFor(n));
    }

    /* the stars: one to five, kept per episode. Drawn once the data is in, with the episode's links. */
    function stars() {
      rows.forEach(function (li, i) {
        li.querySelectorAll(".rs button").forEach(function (b) { b.setAttribute("aria-pressed", +b.getAttribute("data-s") <= (st.r[i] || 0) ? "true" : "false"); });
      });
    }
    function fill() {
      rows.forEach(function (li, i) {
        var e = D.e[i], x = li.querySelector(".x"), name = label(li), h = '<p class="acts"><a class="pk pko" href="' + esc(e[0]) + '" data-track="peacock" aria-label="Watch ' + esc(name) + ' on Peacock">Peacock ↗</a>';
        if (e[1]) h += '<a class="txt" href="' + esc(e[1]) + '" aria-label="After-show podcast for ' + esc(name) + '">Podcast ↗</a>';
        if (e[8]) h += '<a class="txt" href="' + esc(e[8]) + '" aria-label="' + esc(OUT[e[8].split("/")[2]]) + ' recap of ' + esc(name) + '">Recap ↗</a>';
        h += '<span class="rs" role="group" aria-label="Your rating for ' + esc(name) + '">';
        for (var s = 1; s <= 5; s++) h += '<button type="button" data-s="' + s + '" aria-pressed="false" aria-label="' + s + (s === 1 ? " star" : " stars") + '">★</button>';
        h += "</span></p><p class=\"k\">" + e[2] + "M viewers, " + esc(e[6]) + (e[3] ? ' · WWHL that night: <a href="' + esc(e[4]) + '">' + esc(e[3]) + "</a>" : "") + "</p>";
        if (e[7]) h += '<p class="k rf"><b>Fun fact</b> ' + esc(e[7][0]) + ' <a href="' + esc(e[7][1]) + '">' + esc(e[7][2]) + " ↗</a></p>";
        if (e[10]) h += '<p class="k rf"><b>Watch for</b> ' + esc(e[10]) + "</p>";
        if (e[9]) h += '<p class="k rf"><b>Also in it</b> ' + esc(e[9]) + "</p>";
        x.innerHTML = h;
        x.querySelectorAll(".rs button").forEach(function (b) {
          b.addEventListener("click", function () { var v = +b.getAttribute("data-s"); if (st.r[i] === v) delete st.r[i]; else st.r[i] = v; save(); stars(); });
        });
      });
      stars(); paint();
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
    var VIEWS = { na: [-122, -58, 12, 50], w: [-130, 120, -12, 66] }, K = 4, P = function (lat, lng) { return [(lng + 180) * K, (90 - lat) * K]; };
    function maps() {
      var svg = $("map"), seg = svg.closest(".rwmap").querySelectorAll(".seg button"), land = null, view = "na";
      var setV = function (v) {
        view = v; var b = VIEWS[v], a = P(b[3], b[0]), z = P(b[2], b[1]);
        svg.setAttribute("viewBox", a[0] + " " + a[1] + " " + (z[0] - a[0]) + " " + (z[1] - a[1]));
        seg.forEach(function (s) { s.setAttribute("aria-pressed", s.getAttribute("data-v") === v ? "true" : "false"); });
        pins();
      };
      seg.forEach(function (s) { s.addEventListener("click", function () { setV(s.getAttribute("data-v")); }); });
      var groups = {};
      Object.keys(D.p).forEach(function (k) {
        var p = D.p[k], g = p[3] === "dfw" ? "dal" : k;
        (groups[g] = groups[g] || []).push(k);
      });
      var epsOf = function (k) { var out = []; D.e.forEach(function (e, i) { if (e[5].indexOf(k) >= 0) out.push(label(rows[i])); }); return out; };
      function pins() {
        var vb = svg.viewBox.baseVal, r = vb.width / Math.max(svg.clientWidth || 600, 300) * 11, h = "";
        Object.keys(groups).forEach(function (g) {
          var p = D.p[g], xy = P(p[1], p[2]), ks = groups[g], name = g === "dal" ? "Dallas and around" : p[0];
          h += '<circle class="pin' + (g === "dal" ? " home" : "") + '" tabindex="0" role="button" data-g="' + g + '" cx="' + xy[0].toFixed(1) + '" cy="' + xy[1].toFixed(1) + '" r="' + r.toFixed(2) + '" aria-label="' + esc(name + (ks.length > 1 ? ", " + ks.length + " places" : "")) + '"/>';
        });
        svg.querySelector("#pins").innerHTML = h;
      }
      function tell(g) {
        var ks = groups[g];
        $("mapR").innerHTML = ks.map(function (k) {
          var p = D.p[k], e = epsOf(k);
          return "<b>" + esc(p[0]) + "</b>" + (e.length ? " · " + esc(e.join(", ")) : p[6] ? " · every season" : "") + ". " + esc(p[4]) + ' <a class="txt" href="https://www.google.com/maps/search/?api=1&amp;query=' + encodeURIComponent(p[5]) + '">Map ↗</a>';
        }).join("<br>");
        svg.querySelectorAll(".pin").forEach(function (c) { c.classList.toggle("sel", c.getAttribute("data-g") === g); });
      }
      svg.addEventListener("click", function (ev) { var c = ev.target.closest && ev.target.closest(".pin"); if (c) tell(c.getAttribute("data-g")); });
      svg.addEventListener("keydown", function (ev) { var c = ev.target.closest && ev.target.closest(".pin"); if (c && (ev.key === "Enter" || ev.key === " ")) { ev.preventDefault(); tell(c.getAttribute("data-g")); } });
      var draw = function () {
        if (land) return; land = 1;
        get("/extras/data/world.json").then(function (geo) {
          var path = function (rings) { return rings.map(function (r) { return "M" + r.map(function (c) { var p = P(c[1], c[0]); return p[0].toFixed(1) + " " + p[1].toFixed(1); }).join("L") + "Z"; }).join(""); };
          var h = '<g class="land">' + geo.features.map(function (f) { var g = f.geometry, polys = g.type === "Polygon" ? [g.coordinates] : g.coordinates; return '<path d="' + polys.map(path).join("") + '"/>'; }).join("") + '</g><g id="pins"></g>';
          svg.innerHTML = h; setV(view);
        }).catch(function () { $("mapR").textContent = "The map could not load. The places are listed below."; });
      };
      svg.innerHTML = '<g id="pins"></g>'; setV("na");
      if ("IntersectionObserver" in window) { var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); draw(); } }, { rootMargin: "400px" }); io.observe(svg); } else draw();
      addEventListener("resize", function () { pins(); });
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
