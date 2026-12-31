/* The rewatch guides' one script (Dallas Dec 28, 2026; every franchise from Dec 30), built to /assets/rewatch.js.
   Every guide page loads it: /extras/rewatch/ (how far along you are in each guide), a guide's hub (progress, Up
   next, the season badges, the passport, the friendship web, the viewers chart and the globe, from
   /extras/data/rewatch-<key>.json), a season page (the ticks, the spoiler shield, each episode's scenes, its graphic,
   links and fun fact, and the season's quiz, from /extras/data/rewatch-<key>-s<N>.json) and the party kit (bingo, the ballot and the quiz). The globe's
   land comes from /extras/data/world.json and its states from us.json, asked for only when the map comes near the
   screen. Ticks and picks stay in this browser (localStorage, one set per guide); nothing is sent anywhere. Every
   control it needs is in the page, hidden until this runs, so nothing moves. */
(function () {
  "use strict";
  var d = document, $ = function (id) { return d.getElementById(id); };
  var esc = function (s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); };
  var load = function (k, dflt) { try { return JSON.parse(localStorage.getItem(k) || "null") || dflt; } catch (e) { return dflt; } };
  var keep = function (k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* full or private */ } };
  var get = function (u) { return fetch(u).then(function (r) { if (!r.ok) throw new Error(u); return r.json(); }); };
  var RM = matchMedia("(prefers-reduced-motion: reduce)").matches;
  var K = d.body.getAttribute("data-rw"), KS = K === "rhod" ? "" : "." + K;   // Dallas keeps the names it had on Dec 28
  var SKEY = function (k) { return "ctRw." + k; };
  /* One guide's ticks: { w: ["s01e04", ...], q: { "s01e04": answer }, sh: spoiler shield on }. Dallas's first
     version (Dec 28) kept episode numbers in "ctRwRhod"; they are moved over once, by the episode order in its data. */
  function state(k) { var s = load(SKEY(k), null) || { w: [], q: {}, sh: false }; if (!s.q) s.q = {}; return s; }
  function legacy(k, codes) {
    var old = k === "rhod" && load("ctRwRhod", null);
    if (!old || load(SKEY(k), null)) return false;
    var q = {}; Object.keys(old.q || {}).forEach(function (i) { if (codes[i]) q[codes[i]] = old.q[i]; });
    keep(SKEY(k), { w: (old.w || []).map(function (i) { return codes[i]; }).filter(Boolean), q: q, sh: !!old.sh });
    try { localStorage.removeItem("ctRwRhod"); } catch (e) { /* private */ }
    return true;
  }
  var lbl = function (c, r) { var s = +c.slice(1, 3), e = +c.slice(4); return "S" + s + " E" + e; };

  /* the extras' line glyphs (a bulb, an eye, two people, a question, a sparkle, a badge), drawn once */
  var GI = { f: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.8.6 1.1 1.4 1.1 2.2h5c0-.8.4-1.6 1.1-2.2A6 6 0 0 0 12 3z"/>',
    w: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    p: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0M16 4.6a3.5 3.5 0 0 1 0 6.8M18.5 20a6.5 6.5 0 0 0-2.5-5.1"/>',
    s: '<path d="M4 5h16v11H11l-5 4v-4H4z"/>', n: '<path d="M4 20l1-4L16.5 4.5l3 3L8 19zM14 7l3 3"/>',
    q: '<circle cx="12" cy="12" r="9"/><path d="M9.5 9.2a2.6 2.6 0 1 1 3.6 2.4c-.7.3-1.1.9-1.1 1.6v.6M12 17h.01"/>',
    h: '<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
    b: '<circle cx="12" cy="9" r="6"/><path d="M8.6 13.8 7 22l5-2.8 5 2.8-1.6-8.2M12 6.5l.8 1.6 1.7.2-1.2 1.2.3 1.7-1.6-.8-1.6.8.3-1.7-1.2-1.2 1.7-.2z"/>' };
  var ORDER = d.body.getAttribute("data-order");
  if (K || ORDER) {
    var sprite = d.createElement("div"); sprite.hidden = true;
    sprite.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg">' + Object.keys(GI).map(function (k) { return '<symbol id="gi-' + k + '" viewBox="0 0 24 24">' + GI[k] + "</symbol>"; }).join("") + "</svg>";
    d.body.appendChild(sprite);
  }
  var CV = '<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  var gi = function (k, lead, html) { return '<p class="gx gx-' + k + '"><svg aria-hidden="true"><use href="#gi-' + k + '"/></svg><span><b>' + lead + "</b> " + html + "</span></p>"; };

  /* ------------------------------------------------------------------------------------- /extras/rewatch/ */
  d.querySelectorAll(".rwic").forEach(function (a) {
    var s = state(a.getAttribute("data-rw")), n = +a.getAttribute("data-n"), c = s.w.length;
    if (!c) return;
    a.querySelector(".rwbar").hidden = false; a.querySelector(".rwbar i").style.width = Math.min(100, c / n * 100).toFixed(1) + "%";
    a.querySelector(".k").textContent = c >= n ? "Every episode watched" : c + " of " + n + " watched";
  });

  /* ------------------------------------------------------------------------------------------ a season page */
  var rows = [].slice.call(d.querySelectorAll(".rwl>li"));
  if (rows.length && K) season();
  function season() {
    var S = d.body.getAttribute("data-s"), AIR = d.body.hasAttribute("data-air"), st = state(K), D = null;
    var codeOf = function (li) { return li.id.slice(2); };   // e-s01e04 -> s01e04
    var label = function (li) { return li.querySelector(".w small").textContent.split(" · ")[0]; };   // "S1 E4"
    var on = function (li) { return st.w.indexOf(codeOf(li)) >= 0; };
    var save = function () { st.w.sort(); keep(SKEY(K), st); };
    var nextI = function () { for (var i = 0; i < rows.length; i++) if (!on(rows[i])) return i; return -1; };
    var jump = rows.map(function (li) { var a = d.createElement("a"); a.href = "#" + li.id; a.textContent = li.querySelector(".tk").textContent; a.setAttribute("aria-label", label(li)); $("jump").appendChild(a); return a; });
    rows.forEach(function (li, i) {
      var t = li.querySelector(".tk"); t.type = "button"; t.setAttribute("aria-label", label(li) + " watched");
      var x = d.createElement("div"); x.className = "x"; li.querySelector(".w").appendChild(x);
      t.addEventListener("click", function () { var c = codeOf(li), k = st.w.indexOf(c); if (k >= 0) st.w.splice(k, 1); else st.w.push(c); save(); paint(); });
      var b = li.querySelector(".w b"); b.setAttribute("data-fact", "title"); li.setAttribute("data-facts", "episode");
      var rv = d.createElement("button"); rv.type = "button"; rv.className = "txt rv"; rv.textContent = "Show what happens"; rv.hidden = true;
      rv.addEventListener("click", function () { li.classList.remove("sh"); li.classList.add("seen"); rv.hidden = true; });
      li.querySelector(".w>p").before(rv);
    });
    /* what to know before the season (it gives the one before away) and before its reunion (it gives this one away) */
    var bf = [].slice.call(d.querySelectorAll(".rwbf")).map(function (el) {
      var b = d.createElement("button"), p = el.getAttribute("data-p"), ol = el.nextElementSibling, first = ol && ol.querySelector("li") ? rows.indexOf(ol.querySelector("li")) : rows.length;
      b.type = "button"; b.className = "txt rv"; b.hidden = true;
      b.textContent = el.classList.contains("rwch") ? "Spoilers for the season hidden: show the feuds and the numbers" : p ? "Spoilers for Season " + p + " hidden: show where we left off" : "Spoiler hidden: show what led to the reunion";
      b.addEventListener("click", function () { el.classList.remove("sh"); el.classList.add("seen"); b.hidden = true; });
      el.querySelector(".bl").before(b);
      return { el: el, b: b, hide: function (n) {
        if (el.classList.contains("rwch")) return n >= 0;
        if (el.classList.contains("rwrn")) return n >= 0 && n < first;
        var pre = "s" + ("0" + p).slice(-2) + "e";
        return !!p && n === 0 && st.w.filter(function (c) { return c.indexOf(pre) === 0; }).length < +el.getAttribute("data-n");
      } };
    });
    $("opts").hidden = false;
    var sh = $("shield");
    sh.addEventListener("click", function () { st.sh = !st.sh; save(); paint(); });
    var reset = $("reset"), armed = false, word = reset.textContent;
    reset.addEventListener("click", function () {
      if (!armed) { armed = true; reset.textContent = "Tap again to clear this season's ticks"; return; }
      armed = false; reset.textContent = word;
      rows.forEach(function (li) { var c = codeOf(li), k = st.w.indexOf(c); if (k >= 0) st.w.splice(k, 1); });
      save(); paint();
    });
    reset.addEventListener("blur", function () { armed = false; reset.textContent = word; });

    function paint() {
      var n = nextI(), done = 0;
      rows.forEach(function (li, i) {
        var w = on(li); if (w) done++;
        li.querySelector(".tk").setAttribute("aria-pressed", w ? "true" : "false");
        li.classList.toggle("on", w); li.classList.toggle("nx", i === n);
        var hide = st.sh && !w && n >= 0 && i > n && !li.classList.contains("seen");
        li.classList.toggle("sh", hide); li.querySelector(".rv").hidden = !hide;
        jump[i].classList.toggle("on", w); jump[i].classList.toggle("nx", i === n);
      });
      bf.forEach(function (x) { var h = st.sh && !x.el.classList.contains("seen") && x.hide(n); x.el.classList.toggle("sh", h); x.b.hidden = !h; });
      $("meN").textContent = done + " of " + rows.length + " watched" + (done === rows.length ? (AIR ? ". All caught up." : ". Season " + S + " done: badge earned.") : "");
      $("meBar").style.width = (done / rows.length * 100).toFixed(1) + "%";
      sh.setAttribute("aria-pressed", st.sh ? "true" : "false");
    }
    /* one tap, no score and nothing to unlock: who said it, real or made up, whose side are you on */
    var ASK = { said: "Who said it?", real: "Real or made up?", side: "Whose side are you on?" };
    function game(x, g) {
      var el = d.createElement("div"); el.className = "gm gm-" + g.kind;
      el.innerHTML = '<p class="gq">' + ASK[g.kind] + "</p>" + (g.lead ? "<p>" + esc(g.lead) + "</p>" : "") + (g.kind === "said" ? "<blockquote>" + esc(g.q) + "</blockquote>" : "<h4>" + esc(g.q) + "</h4>") +
        '<div class="ga">' + g.a.map(function (o) { return '<button class="chip" type="button">' + esc(o) + "</button>"; }).join("") + '</div><p class="gr" role="status"></p>';
      var bs = el.querySelectorAll("button");
      bs.forEach(function (b, k) { b.addEventListener("click", function () {
        var side = g.kind === "side";
        bs.forEach(function (o, m) { o.classList.toggle("ok", side ? m === k : m === g.c); o.classList.toggle("no", !side && m === k && k !== g.c); if (side) o.setAttribute("aria-pressed", m === k ? "true" : "false"); else o.disabled = true; });
        el.querySelector(".gr").textContent = side ? g.after[k] : g.after;
        if (D.n.some(function (p) { return p[0] === g.a[side ? k : g.c]; })) el.style.cssText = hue(g.a[side ? k : g.c]);
        el.classList.add("done");
      }); });
      x.appendChild(el);
    }
    /* at the end of the season, for anyone who wants one: seven of its questions, one at a time */
    function quiz() {
      var el = $("rwqz"), all = D.e.map(function (e) { return e[12]; }).filter(Boolean);
      if (!el || all.length < 5) return;
      var intro = function () {
        el.innerHTML = '<h3>So you think you know Season ' + S + '?</h3><p>Seven quick ones, one at a time. Best after the last episode.</p><p class="acts"><button class="btn p" type="button">Try me</button></p>';
        el.querySelector("button").addEventListener("click", play);
      };
      var play = function () {
        var qs = all.slice().sort(function () { return Math.random() - .5; }).slice(0, 7), at = 0, ok = 0;
        var step = function () {
          var t = qs[at];
          if (!t) {
            el.innerHTML = '<h3 tabindex="-1">' + ok + " of " + qs.length + "</h3><p>" + (ok > 5 ? "You could host the reunion." : ok > 3 ? "Good enough for a friend-of." : "You were on your phone, weren't you?") + '</p><p class="acts"><button class="btn" type="button">Go again</button></p>';
            el.querySelector("button").addEventListener("click", play); el.querySelector("h3").focus(); return;
          }
          el.innerHTML = '<p class="k">' + (at + 1) + " of " + qs.length + '</p><h3 tabindex="-1">' + esc(t[0]) + '</h3><div class="ga">' + t[1].map(function (o) { return '<button class="chip" type="button">' + esc(o) + "</button>"; }).join("") + '</div><p class="acts" hidden><button class="btn" type="button">' + (at + 1 < qs.length ? "Next" : "How did I do?") + "</button></p>";
          el.querySelector("h3").focus({ preventScroll: true });
          var bs = el.querySelectorAll(".ga button"), nx = el.querySelector(".acts");
          bs.forEach(function (b, k) { b.addEventListener("click", function () { if (k === t[2]) ok++; bs.forEach(function (o, m) { o.disabled = true; o.classList.toggle("ok", m === t[2]); o.classList.toggle("no", m === k && k !== t[2]); }); nx.hidden = false; nx.firstChild.focus({ preventScroll: true }); }); });
          nx.firstChild.addEventListener("click", function () { at++; step(); });
        };
        step();
      };
      intro(); el.hidden = false;
    }
    var link = function (u, by) { return ' <a class="src" href="' + esc(u) + '">' + esc(by) + " ↗</a>"; };
    var fact = function (f) { return esc(f[0]) + link(f[1], f[2]) + (f[3] ? ' <span class="tag">' + esc(f[3]) + "</span>" : ""); };
    var part = function (name, html) { return html ? "<h4>" + name + "</h4>" + html : ""; };
    /* a long story in short paragraphs, broken between sentences */
    var paras = function (s) {
      var out = [""];
      s.split(/(?<=[.?!]"?) (?=["A-Z])/).forEach(function (x) { if (out[out.length - 1].length > 210) out.push(""); out[out.length - 1] += (out[out.length - 1] ? " " : "") + x; });
      if (out.length > 1 && out[out.length - 1].length < 90) { var z = out.pop(); out[out.length - 1] += " " + z; }
      return out.map(function (x) { return P(esc(x)); }).join("");
    };
    var P = function (h) { return "<p>" + h + "</p>"; };
    /* a face: her initial in her own colour, the same one everywhere in the guide */
    var hue = function (n) { var x = D.n.filter(function (p) { return p[0] === n; })[0]; return "--h:var(--h" + (x ? x[1] : "x") + ")"; };
    var face = function (n) { var p = D.n.filter(function (p) { return p[0] === n; })[0], f = p && p[3]; return '<i class="av' + (f && f[1] ? " pt" : "") + '" style="' + hue(n) + '">' + (f && f[1] ? '<img src="' + esc(f[1]) + '" width="160" height="160" alt="">' : f ? "<b>" + esc(f[0]) + "</b>" : esc(n.charAt(0))) + "</i>"; };

    var MOOD = { fight: ["a fight", '<path d="M13 2 5 13h5l-1 9 9-12h-6z"/>'], peace: ["on good terms", '<path d="M12 20S4 14.700 4 9.300A4.200 4.200 0 0 1 12 7.500a4.200 4.200 0 0 1 8 1.800C20 14.700 12 20 12 20z"/>'],
      tears: ["tears", '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11z"/>'], talk: ["talking behind somebody's back", '<path d="M4 5h16v11H11l-5 4v-4H4z"/>'],
      cold: ["frosty", '<path class="ln" d="M12 3v18M4.500 7.500l15 9M19.500 7.500l-15 9"/>'], laugh: ["a laugh", '<path class="ln" d="M5 12a7 7 0 0 0 14 0zM8 7v1M16 7v1"/>'], crown: ["a win", '<path d="M4 8l4 4 4-7 4 7 4-4-2 11H6z"/>'] };
    var comic = function () { return !!(D.n[0] && D.n[0][3]); };   // a guide with portraits tells a scene as a comic panel (Dec 31, 2026)
    var half = function (n) { var p = D.n.filter(function (p) { return p[0] === n; })[0], f = p ? p[3] : [n.charAt(0)]; return '<i style="' + hue(n) + '">' + (f[1] ? '<img src="' + esc(f[1].replace(".webp", "-l.webp")) + '" alt="" loading="lazy" decoding="async">' : "<b>" + esc(n) + "</b>") + "</i>"; };
    var beat = function (b) {
      var m = MOOD[b[1]];
      if (comic()) return "<li>" + (b[0].length ? '<span class="pn' + (b[0].length > 1 ? " two" : "") + '" aria-hidden="true">' + b[0].map(half).join("") + (m ? '<svg class="pi p-' + b[1] + '" viewBox="0 0 24 24">' + m[1] + "</svg>" : "") + "</span>" : "") + "<p>" + (b[0].length ? '<span class="sr">' + esc(b[0].join(" and ")) + (m ? ", " + m[0] : "") + ". </span>" : "") + esc(b[2]) + "</p></li>";
      return '<li><span class="fs' + (b[0].length > 1 ? " two" : "") + '" aria-hidden="true">' + b[0].map(face).join("") + (m ? '<svg class="md m-' + b[1] + '" viewBox="0 0 24 24">' + m[1] + "</svg>" : "") + "</span><p>" + (b[0].length ? '<span class="sr">' + esc(b[0].join(" and ")) + (m ? ", " + m[0] : "") + ". </span>" : "") + esc(b[2]) + "</p></li>";
    };
    /* an episode with no beats of its own gets them from its story: a sentence or two each, and whoever they name */
    var auto = function (s) {
      var out = [""];
      s.split(/(?<=[.?!]"?) (?=["A-Z])/).forEach(function (x) { if (out[out.length - 1].length > 75) out.push(""); out[out.length - 1] += (out[out.length - 1] ? " " : "") + x; });
      return out.map(function (x) {
        var who = D.n.map(function (p) { return [p[0], x.search(new RegExp("(^|[^A-Za-z'])" + p[2].replace(/[.]/g, "\\.") + "(?![A-Za-z])"))]; }).filter(function (p) { return p[1] >= 0; }).sort(function (a, b) { return a[1] - b[1]; }).slice(0, 2).map(function (p) { return p[0]; });
        return [who, "", x];
      });
    };
    /* the one small graphic an episode can have */
    var dots = function (n, on) { var h = ""; for (var i = 0; i < n; i++) h += "<i" + (i < on ? ' class="o"' : "") + "></i>"; return h; };
    var ART = {
      chat: function (a) { return "<h4>" + esc(a.title) + "</h4>" + a.lines.map(function (l, i) { return '<p class="bb' + (l[0] !== a.lines[0][0] ? " me" : "") + '" style="' + hue(l[0]) + '"><b>' + esc(l[0]) + "</b> <span>" + esc(l[1]) + "</span></p>"; }).join("") + "<p>" + link(a.url, a.by) + "</p>"; },
      quote: function (a) { return "<blockquote>" + esc(a.text) + "</blockquote><p>" + face(a.who) + "<b>" + esc(a.who) + "</b>" + link(a.url, a.by) + "</p>"; },
      price: function (a) { return '<p class="tg">' + esc(a.big) + "</p><p>" + esc(a.text) + link(a.url, a.by) + "</p>"; },
      trip: function (a) { return '<svg viewBox="0 0 320 92" aria-hidden="true"><path class="ln" d="M26 72Q160 -26 294 72"/><circle cx="26" cy="72" r="6"/><circle cx="294" cy="72" r="6"/><path d="M160 12l-3 9-17 8v4l17-3-1 8-5 4v3l9-2 9 2v-3l-5-4-1-8 17 3v-4l-17-8z" transform="rotate(90 160 28)"/></svg><p class="en"><b>' + esc(a.home) + "</b><b>" + esc(a.to.split(",")[0]) + '</b></p><p class="mi">' + a.miles.toLocaleString("en-US") + " miles</p>" + (a.text ? "<p>" + esc(a.text) + link(a.url, a.by) + "</p>" : ""); },
      count: function (a) { return "<h4>" + esc(a.title) + '</h4><div class="ds' + (a.n > 40 ? " sm" : "") + '" aria-hidden="true">' + dots(a.n, a.on) + "</div><p>" + esc(a.text) + link(a.url, a.by) + "</p>"; },
      num: function (a) { return "<h4>" + esc(a.title) + '</h4><p class="nm"><b>' + esc(a.big) + "</b>" + (a.unit === "%" ? "" : " ") + esc(a.unit) + "</p><p>" + esc(a.text) + link(a.url, a.by) + "</p>"; },
      temp: function (a) { return "<h4>" + esc(a.title) + '</h4><div class="th" aria-hidden="true"><i style="width:' + (a.f - 32) / .72 + '%"></i><b style="left:' + (a.f - 32) / .72 + '%">' + a.f + "°F</b></div><div class=\"ts\" aria-hidden=\"true\"><span>Freezing</span><span>A hot tub</span></div><p>" + esc(a.text) + link(a.url, a.by) + "</p>"; }
    };
    function fill() {
      rows.forEach(function (li, i) {
        var e = D.e[i]; if (!e) return; var x = li.querySelector(".x"), name = label(li), h = "", own = e[19].length, bs = own ? e[19] : e[13] ? auto(e[13]) : [];
        var lead = bs.map(function (b) { return b[0][0]; }).filter(Boolean)[0];
        if (lead) li.style.cssText = hue(lead);
        if (own) li.classList.add("bt");
        x.innerHTML = e[11] ? '<p class="hk">' + esc(e[11]) + "</p>" : "";
        x.insertAdjacentHTML("beforeend", (bs.length ? '<ol class="bs' + (comic() ? " cm" : "") + '">' + bs.map(beat).join("") + "</ol>" : "") + (e[20] ? '<div class="ar ar-' + e[20].kind + '"' + (e[20].who ? ' style="' + hue(e[20].who) + '"' : "") + ">" + ART[e[20].kind](e[20]) + "</div>" : ""));
        if (e[18]) game(x, e[18]);
        e[17].forEach(function (w) { h += '<div class="lk"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8.500V7.400c0-.7.5-1.100 1-1.500a2 2 0 1 0-3-1.800M12 8.500 2.800 15.600c-1 .8-.5 2.400.8 2.400h16.800c1.300 0 1.800-1.600.8-2.400z"/></svg><h4>' + esc(w[4]) + "</h4><p>" + fact(w) + "</p></div>"; });
        if (e[7].length && !e[20]) h += '<p class="fa"><b>Fun fact</b> ' + fact(e[7][0]) + "</p>";
        var more = (own && e[13] ? paras(e[13]) : "") + (e[10] ? P("<b>Watch for</b> " + esc(e[10])) : "") + e[16].map(function (a) { return P("<b>" + esc(a[0]) + ".</b> " + esc(a[1])); }).join("") +
          part("What they said afterwards", e[15].map(function (q) { return P("<b>" + esc(q[0]) + ".</b> " + esc(q[1]) + link(q[2], q[3])); }).join("")) +
          part(e[20] ? "Fun facts" : "More fun facts", e[7].slice(e[20] ? 0 : 1).map(function (f) { return P(fact(f)); }).join("")) +
          (e[14].length ? part("Cast blogs from the time", P(e[14].map(function (b) { return '<a href="' + esc(b[1]) + '">' + esc(b[0]) + " ↗</a>"; }).join(", "))) : "") + (e[9] ? P("<b>Also in it:</b> " + esc(e[9])) : "");
        if (more) h += '<details class="rwtg rwdr"><summary>' + (own ? "The whole story" : "More from this episode") + CV + "</summary>" + more + "</details>";
        var k = [e[2] != null ? e[2] + "M viewers" + (e[6] ? ", " + esc(e[6]) : "") : ""].filter(Boolean);
        if (e[3]) k.push('WWHL that night: <a href="' + esc(e[4]) + '">' + esc(e[3]) + "</a>");
        h += '<p class="acts"><a class="pk pko" href="' + esc(e[0]) + '" data-track="peacock" aria-label="Watch ' + esc(name) + ' on Peacock">Peacock ↗</a>';
        if (e[8]) h += '<a class="txt" href="' + esc(e[8][0]) + '" aria-label="' + esc(e[8][1]) + " recap of " + esc(name) + '">Recap ↗</a>';
        if (e[1]) h += '<a class="txt" href="' + esc(e[1]) + '" aria-label="After-show podcast for ' + esc(name) + '">Podcast ↗</a>';
        h += "</p>" + (k.length ? '<p class="k">' + k.join(" · ") + "</p>" : "");
        x.insertAdjacentHTML("beforeend", h);
      });
      quiz(); paint();
    }
    /* the strip of numbers stays in view and follows you down the page */
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (es) { es.forEach(function (x) {
        if (!x.isIntersecting) return;
        var a = jump[rows.indexOf(x.target)], s = $("jump");
        jump.forEach(function (j) { if (j === a) j.setAttribute("aria-current", "true"); else j.removeAttribute("aria-current"); });
        s.scrollLeft = a.offsetLeft - s.clientWidth / 2 + 22;
      }); }, { rootMargin: "-30% 0px -65% 0px" });
      rows.forEach(function (li) { io.observe(li); });
    }
    function go() {   // an address that names an episode (#e-s02e07, from the hub, the dictionary or the tour)
      var el = location.hash && d.getElementById(location.hash.slice(1));
      if (el) el.scrollIntoView({ block: "start" });
    }
    addEventListener("hashchange", go);
    var start = function () {
      paint(); go();
      get("/extras/data/rewatch-" + K + "-s" + S + ".json").then(function (data) { D = data; fill(); }).catch(function () { /* the notes are in the page already */ });
    };
    if (K === "rhod" && load("ctRwRhod", null) && !load(SKEY(K), null))
      get("/extras/data/rewatch-rhod.json").then(function (h) { legacy(K, h.c); st = state(K); start(); }, start);
    else start();
  }

  /* --------------------------------------------------------------- every city in air order: the hub and a year */
  /* It keeps no ticks of its own: each one is written where that city's guide keeps it. "ctRwOrder" holds only the
     cities left out and the year to start from. */
  if (ORDER) order();
  function order() {
    var O = load("ctRwOrder", {}), ST = {}; O.off = O.off || [];
    var of = function (k) { return ST[k] || (ST[k] = state(k)); };
    var on = function (k, c) { return of(k).w.indexOf(c) >= 0; };
    var set = function (k, c, yes) {
      var s = ST[k] = state(k), i = s.w.indexOf(c);   // read again first: a guide may be open in another tab
      if (yes && i < 0) s.w.push(c); else if (!yes && i >= 0) s.w.splice(i, 1);
      s.w.sort(); keep(SKEY(k), s);
    };
    var go = ORDER === "hub" ? all : year;
    addEventListener("pageshow", function (e) { if (e.persisted) location.reload(); });   // back from a guide: its ticks may have changed
    if (load("ctRwRhod", null) && !load(SKEY("rhod"), null)) get("/extras/data/rewatch-rhod.json").then(function (h) { legacy("rhod", h.c); go(); }, go);
    else go();

    function year() {
      var mine = rows.filter(function (li) {
        var p = li.id.split("-"), t = li.querySelector(".tk"), k = p[0], c = p[1];
        li.hidden = O.off.indexOf(k) >= 0;
        t.type = "button"; t.setAttribute("aria-label", li.querySelector("small").textContent.split(" · ").slice(0, 2).join(" ") + " watched");
        t.addEventListener("click", function () { set(k, c, !on(k, c)); paint(); });
        li.is = function () { return on(k, c); };
        return !li.hidden;
      });
      d.querySelectorAll(".rwom").forEach(function (s) { s.hidden = !s.querySelector(".rwl>li:not([hidden])"); });
      if (mine.length < rows.length) { $("less").hidden = false; $("less").innerHTML = (rows.length - mine.length) + ' episodes left out by <a href="/extras/rewatch/air-order/">your list</a>.'; }
      function paint() {
        var n = 0, first = true;
        mine.forEach(function (li) { var w = li.is(); if (w) n++; li.querySelector(".tk").setAttribute("aria-pressed", w ? "true" : "false"); li.classList.toggle("on", w); li.classList.toggle("nx", !w && first); if (!w) first = false; });
        $("meN").textContent = n + " of " + mine.length + " watched" + (mine.length && n === mine.length ? ". That's the whole year." : "");
        $("meBar").style.width = (mine.length ? n / mine.length * 100 : 0).toFixed(1) + "%";
      }
      paint();
      var at = location.hash && d.getElementById(location.hash.slice(1)); if (at) at.scrollIntoView({ block: "center" });
    }

    function all() {
      get("/extras/data/rewatch-order.json").then(function (D) {
        var E = [], Y = Object.keys(D.y).sort(), PG = {}, cur = null, pk = $("nextA").querySelector(".pk"), a = $("nextT").querySelector("a");
        Y.forEach(function (y) { D.y[y].split(" ").forEach(function (x) { var i = x.indexOf("s"); E.push({ y: y, i: +x.slice(0, i), k: D.k[+x.slice(0, i)], c: x.slice(i) }); }); });
        var mine = function (e) { return O.off.indexOf(e.k) < 0; };
        var save = function () { keep("ctRwOrder", O); paint(); };
        $("opts").hidden = false; $("from").value = O.from && D.y[O.from] ? O.from : Y[0];
        $("from").addEventListener("change", function () { O.from = this.value; save(); });
        $("cities").querySelectorAll("button").forEach(function (b) {
          var k = b.getAttribute("data-k"); b.setAttribute("aria-pressed", O.off.indexOf(k) < 0 ? "true" : "false");
          b.addEventListener("click", function () {
            var i = O.off.indexOf(k); if (i >= 0) O.off.splice(i, 1); else if (O.off.length < D.k.length - 1) O.off.push(k);   // one city always stays
            b.setAttribute("aria-pressed", O.off.indexOf(k) < 0 ? "true" : "false"); save();
          });
        });
        $("nextDone").addEventListener("click", function () { if (cur) { set(cur.k, cur.c, true); paint(); } });

        /* the title and the date come from that year's own page; the Peacock link and the hook from the city's guide */
        function show(e) {
          var s = +e.c.slice(1, 3), url = e.y + "/#" + e.k + "-" + e.c;
          a.textContent = D.n[e.i] + ", Season " + s + " Episode " + (+e.c.slice(4)); a.href = url;
          $("nextS").textContent = e.y; $("nextH").innerHTML = ""; pk.hidden = true; $("nextY").href = url; $("nextY").hidden = false;
          (PG[e.y] = PG[e.y] || fetch(e.y + "/").then(function (r) { if (!r.ok) throw new Error(e.y); return r.text(); }).then(function (t) { return new DOMParser().parseFromString(t, "text/html"); })).then(function (doc) {
            var li = doc.getElementById(e.k + "-" + e.c); if (cur !== e || !li) return;
            $("me").setAttribute("style", li.getAttribute("style"));   // the card takes that show's colours
            var l = li.querySelector(".w>b>a"); a.textContent = li.querySelector(".w>b").textContent; if (l) a.href = l.getAttribute("href");
            $("nextS").textContent = li.querySelector("small").textContent + ", " + e.y;
          }).catch(function () { delete PG[e.y]; });
          if (!D.g[e.i]) return;
          var nth = E.filter(function (x) { return x.k === e.k && +x.c.slice(1, 3) === s; }).map(function (x) { return x.c; }).sort().indexOf(e.c);
          get("/extras/data/rewatch-" + e.k + "-s" + s + ".json").then(function (f) {
            var x = f.e[nth]; if (cur !== e || !x) return;
            pk.href = x[0]; pk.hidden = false; $("nextH").innerHTML = x[11] ? gi("h", "The setup", esc(x[11])) : "";
          }).catch(function () { /* the title still links to the guide */ });
        }
        function paint() {
          var from = $("from").value, L = E.filter(function (e) { return mine(e) && e.y >= from; }), n = L.filter(function (e) { return on(e.k, e.c); }).length;
          var next = L.filter(function (e) { return !on(e.k, e.c); })[0];
          $("meN").textContent = n.toLocaleString("en-US") + " of " + L.length.toLocaleString("en-US") + " watched" + (from > Y[0] ? " since " + from : "");
          $("meBar").style.width = (L.length ? n / L.length * 100 : 0).toFixed(1) + "%";
          d.querySelectorAll("[data-y]").forEach(function (c) {
            var y = c.getAttribute("data-y"), m = E.filter(function (e) { return e.y === y && mine(e); }), w = m.filter(function (e) { return on(e.k, e.c); }).length;
            c.querySelector(".sn").textContent = !m.length ? "Nothing from your list" : m.length + (m.length === 1 ? " episode" : " episodes") + (w ? " · " + (w === m.length ? "all watched" : w + " watched") : "");
            c.classList.toggle("on", !!w && w === m.length);
          });
          $("nextDone").hidden = !next;
          if (!next) { cur = null; a.textContent = "You're all caught up"; a.href = "/"; $("nextS").textContent = "See what airs next on the schedule."; $("nextH").innerHTML = ""; pk.hidden = true; $("nextY").hidden = true; }
          else if (next !== cur) { cur = next; show(next); }
        }
        paint();
      }).catch(function () { /* the years are in the page already */ });
    }
  }

  /* -------------------------------------------------------------------------------------------- a guide's hub */
  var me = $("me");
  if (me && !rows.length && K) hub();
  function hub() {
    /* Dallas's first version kept every episode on this page: an old link to one (#e-s02e07) goes to its season */
    var m = /^#e-s(\d\d)e\d\d$/.exec(location.hash);
    if (m) { location.replace("season-" + (+m[1]) + "/" + location.hash); return; }
    var st = state(K), D = null, seasons = [].slice.call(d.querySelectorAll(".rwsc"));
    var on = function (c) { return st.w.indexOf(c) >= 0; };
    var labelOf = function (i) { return lbl(D.c[i]) + (/^R/.test(D.c[i]) ? "" : ""); };
    var nextI = function () { for (var i = 0; i < D.c.length; i++) if (!on(D.c[i])) return i; return -1; };
    $("nextDone").addEventListener("click", function () { var n = nextI(); if (n >= 0) { st.w.push(D.c[n]); st.w.sort(); keep(SKEY(K), st); paint(); } });

    /* the Up next card's Peacock link and hook come from that season's own file, so a guide of 300 episodes keeps a
       small file for its hub */
    var SF = {}, want = "";
    function setup(c, s) {
      var i = D.c.filter(function (x) { return +x.slice(1, 3) === s; }).indexOf(c), pk = $("nextA").querySelector(".pk");
      if (want === c) return;
      want = c;
      (SF[s] = SF[s] || get("/extras/data/rewatch-" + K + "-s" + s + ".json")).then(function (f) {
        if (want !== c) return;
        pk.href = f.e[i][0]; $("nextH").innerHTML = f.e[i][11] ? gi("h", "The setup", esc(f.e[i][11])) : "";
      }).catch(function () { delete SF[s]; if (want === c) { want = ""; pk.href = "season-" + s + "/#e-" + c; $("nextH").innerHTML = ""; } });
    }

    var had = null;
    function paint() {
      var n = nextI(), done = D.c.filter(on).length, now = [];
      $("meN").textContent = done + " of " + D.c.length + " watched" + (done === D.c.length ? ". That's every episode." : "");
      $("meBar").style.width = (done / D.c.length * 100).toFixed(1) + "%";
      seasons.forEach(function (a, j) {
        var ids = a.getAttribute("data-eps").split(" "), c = ids.filter(on).length, all = c === ids.length;
        /* a season's badge is its own tile: how far you are, and its name and a medal once you've seen all of it */
        var m = a.querySelector(".bg"); if (!m) { m = d.createElement("span"); m.className = "bg"; m.innerHTML = '<svg aria-hidden="true"><use href="#gi-b"/></svg>'; a.appendChild(m); }
        a.querySelector(".sn").textContent = all ? (D.s[j][3] ? "All caught up" : D.s[j][2] || "All watched") : c ? c + " of " + ids.length + " watched" : ids.length + " episodes";
        a.style.setProperty("--done", c / ids.length); a.classList.toggle("on", all); a.classList.toggle("new", !!(all && had && !had[j])); now.push(all);
      });
      had = now;
      if (n >= 0) {
        var c = D.c[n], s = +c.slice(1, 3), a = $("nextT").querySelector("a");
        a.textContent = D.t[n]; a.href = "season-" + s + "/#e-" + c;
        $("nextS").textContent = lbl(c) + (D.r[n] ? " · Reunion" : "");
        setup(c, s);
        $("nextDone").hidden = false;
      } else {
        $("nextT").querySelector("a").textContent = "You've watched it all"; $("nextS").textContent = "Fill in the reunion ballot or take the quiz next.";
        $("nextDone").hidden = true; $("nextH").innerHTML = ""; want = "";
      }
      d.querySelectorAll(".rwst>li").forEach(function (s) { s.classList.toggle("on", s.getAttribute("data-eps").split(" ").every(on)); });
      web(chapterFor(n));
    }

    get("/extras/data/rewatch-" + K + ".json").then(function (data) {
      D = data; if (legacy(K, D.c)) st = state(K);
      paint(); views(); webSetup(); maps();
    }).catch(function () { var r = $("viewR"); if (r) r.textContent = "The chart could not load. Try again later."; });

    /* --------------------------------------------------------------------------- the friendship web, by chapter */
    var chapters = [], pick = -1, hue = null;
    function chapterFor(n) {
      var at = n < 0 ? D.c.length : n, c = 0;
      D.w.forEach(function (ch, j) { if (D.c.indexOf(ch[1]) <= at) c = j; });
      return c;
    }
    function webSetup() {
      chapters = [].slice.call($("webC").querySelectorAll("button"));
      chapters.forEach(function (b, j) { b.addEventListener("click", function () { pick = j; web(j); }); });
      all = allSeasons(); web(chapterFor(nextI()));
    }
    /* "All seasons": every pair who were ever at odds, the line thicker the more stretches it lasted, with who fought
       longest and which friends fell out. Worked out from the chapters, so it can never disagree with them. */
    var all = null;
    function allSeasons() {
      var P = {}, L = {};
      D.w.forEach(function (c) {
        [2, 3].forEach(function (t) { c[t].forEach(function (p) {
          var k = p.slice().sort().join("|"), x = P[k] || (P[k] = { p: p, n: [0, 0], first: t });
          x.n[t - 2]++; if (t === 3) L[k] = 1;
        }); });
      });
      var fs = Object.keys(L).map(function (k) { return P[k]; }).sort(function (a, b) { return b.n[1] - a.n[1] || b.n[0] - a.n[0]; });
      return { f: fs, max: fs.length ? fs[0].n[1] : 1, turned: fs.filter(function (x) { return x.n[0]; }) };
    }
    function webAll(line) {
      var N = D.w.length, st = function (n) { return n + " of " + N + " stretches"; };
      var h = all.f.slice().reverse().map(function (x) { return line(x.p, "fd", 1.5 + 5 * x.n[1] / all.max); }).join("");
      var li = function (x) { return "<li><b>" + esc(x.p[0]) + " and " + esc(x.p[1]) + "</b> <small>" + st(x.n[1]) + (x.n[0] ? ", close in " + x.n[0] : "") + "</small></li>"; };
      $("webF").innerHTML = all.f.length ? '<h3 class="k">The longest feuds</h3><ol class="rwfl">' + all.f.slice(0, 6).map(li).join("") + "</ol>" +
        (all.turned.length ? '<p class="k">Close at one point and feuding at another: ' + all.turned.slice(0, 8).map(function (x) { return esc(x.p[0]) + " and " + esc(x.p[1]); }).join("; ") + "." + "</p>" : "") : "";
      return h;
    }
    function web(auto) {
      if (!D || !chapters.length) return;
      var j = pick >= 0 ? pick : auto, every = j === D.w.length, ch = every ? ["All seasons", "", [], all.f.map(function (x) { return x.p; })] : D.w[j], names = [];
      D.w.forEach(function (c) { c[2].concat(c[3]).forEach(function (p) { p.forEach(function (x) { if (names.indexOf(x) < 0) names.push(x); }); }); });
      chapters.forEach(function (b, k) { b.setAttribute("aria-pressed", k === j ? "true" : "false"); if (k === j) b.parentNode.scrollLeft = b.offsetLeft - 60; });
      var here = {}; ch[2].concat(ch[3]).forEach(function (p) { here[p[0]] = here[p[1]] = 1; });
      names = names.filter(function (x) { return here[x]; });   // only who is in it, each in her own colour
      var nw = $("web").clientWidth < 600, n = names.length, W = nw ? 380 : 640, H = nw ? 380 : 400, cx = W / 2, cy = H / 2, R = H / 2 - 46, wide = nw ? 1 : 1.5, r = n > 18 ? 11 : n > 12 ? 15 : 20, pos = {};
      hue = hue || JSON.parse($("web").getAttribute("data-hue") || "{}");
      var fc = JSON.parse($("web").getAttribute("data-face") || "{}"), lk = every ? {} : (JSON.parse($("web").getAttribute("data-looks") || "{}")[+ch[1].slice(1, 3)] || {});   // the looks of that season
      if (Object.keys(fc).length && n < 10) { r = 27; R = H / 2 - 53; }
      names.forEach(function (x, k) { var a = -Math.PI / 2 + 2 * Math.PI * k / names.length; pos[x] = [cx + R * wide * Math.cos(a), cy + R * Math.sin(a)]; });
      var line = function (p, cls, w) { var a = pos[p[0]], b = pos[p[1]]; return '<line class="' + cls + '" x1="' + a[0].toFixed(1) + '" y1="' + a[1].toFixed(1) + '" x2="' + b[0].toFixed(1) + '" y2="' + b[1].toFixed(1) + '"' + (w ? ' style="stroke-width:' + w.toFixed(1) + '"' : "") + "/>"; };
      var h = '<svg viewBox="0 0 ' + W + " " + H + '" aria-hidden="true">' + (every ? webAll(line) : ch[2].map(function (p) { return line(p, "cl"); }).join("") + ch[3].map(function (p) { return line(p, "fd"); }).join(""));
      if (!every) $("webF").innerHTML = "";
      names.forEach(function (x) { var p = pos[x], X = p[0].toFixed(1); h += '<g class="nd" style="--h:var(--h' + (x in hue ? hue[x] : "x") + ')"><circle cx="' + X + '" cy="' + p[1].toFixed(1) + '" r="' + r + '"/>' + (r > 11 && fc[x] && fc[x][1] ? '<image href="' + esc(lk[x] || fc[x][1]) + '" x="' + (p[0] - r).toFixed(1) + '" y="' + (p[1] - r).toFixed(1) + '" width="' + 2 * r + '" height="' + 2 * r + '"/>' : r > 11 ? '<text class="i" x="' + X + '" y="' + (p[1] + 6).toFixed(1) + '">' + esc(fc[x] ? fc[x][0] : x.charAt(0)) + "</text>" : "") + '<text x="' + Math.min(W - 6 - x.length * 3.9, Math.max(6 + x.length * 3.9, p[0])).toFixed(1) + '" y="' + (p[1] + (p[1] > cy ? r + 17 : -r - 8)).toFixed(1) + '">' + esc(x) + "</text></g>"; });
      $("web").innerHTML = h + "</svg>";
      var say = function (ps) { return ps.map(function (p) { return p[0] + " and " + p[1]; }).join(", "); };
      $("web").setAttribute("aria-label", ch[0] + (every ? "" : ". Close: " + (say(ch[2]) || "nobody")) + ". Feuding: " + (say(ch[3]) || "nobody") + ".");
    }

    /* ---------------------------------------------------------------------------------- viewers, one bar each */
    function views() {
      var box = $("views"); if (!box) return;
      var n = D.c.length, L = 34, W = Math.min(1100, box.clientWidth || 780), H = 200, mx = Math.max.apply(null, D.v.filter(function (v) { return v != null; })), top = Math.max(1, Math.ceil(mx * 5) / 5);
      var bw = (W - L) / n, base = H - 24, h = '<svg viewBox="0 0 ' + W + " " + H + '" tabindex="0" aria-label="Viewers per episode. Use the arrow keys to move between episodes.">';
      var grid = top > 2.4 ? [1, 2, 3, 4].filter(function (g) { return g < top; }) : [.5, 1, 1.5, 2].filter(function (g) { return g < top; });
      grid.forEach(function (g) { var y = base - g / top * (base - 10); h += '<line class="gl" x1="' + L + '" x2="' + W + '" y1="' + y + '" y2="' + y + '"/><text class="gt" x="0" y="' + (y + 4) + '">' + g + "M</text>"; });
      var lastS = "", every = n > 120 ? 2 : 1, sc = 0;
      D.c.forEach(function (c, i) {
        var v = D.v[i], s = c.slice(1, 3);
        if (s !== lastS) { if (sc++ % every === 0 || n <= 120) h += '<text class="gt" x="' + (L + i * bw + 1) + '" y="' + (H - 6) + '">S' + (+s) + "</text>"; if (i) h += '<line class="sep" x1="' + (L + i * bw) + '" x2="' + (L + i * bw) + '" y1="10" y2="' + base + '"/>'; lastS = s; }
        if (v == null) return;
        var bh = v / top * (base - 10);
        h += '<rect class="b' + (D.r[i] ? " re" : "") + '" data-i="' + i + '" x="' + (L + i * bw + (bw > 3 ? 1 : 0)).toFixed(1) + '" y="' + (base - bh).toFixed(1) + '" width="' + Math.max(bw - (bw > 3 ? 2 : 0.4), 0.6).toFixed(1) + '" height="' + bh.toFixed(1) + '" rx="' + (bw > 3 ? 2 : 0) + '"/>';
      });
      h += '<line class="axis" x1="' + L + '" x2="' + W + '" y1="' + base + '" y2="' + base + '"/></svg>';
      box.innerHTML = h;
      var svg = box.firstChild, cur = -1, bars = {};
      svg.querySelectorAll(".b").forEach(function (b) { bars[b.getAttribute("data-i")] = b; });
      var show = function (i) {
        if (i < 0 || i >= n) return; cur = i;
        Object.keys(bars).forEach(function (k) { bars[k].classList.toggle("hi", +k === i); });
        $("viewR").textContent = labelOf(i) + ", " + D.t[i] + ": " + (D.v[i] != null ? D.v[i] + "M viewers" : "no viewer figure published");
      };
      var at = function (ev) { var r = svg.getBoundingClientRect(); show(Math.floor(((ev.clientX - r.left) / r.width * W - L) / bw)); };
      svg.addEventListener("pointermove", at); svg.addEventListener("click", at);
      svg.addEventListener("keydown", function (ev) {
        if (ev.key === "ArrowRight" || ev.key === "ArrowLeft") { ev.preventDefault(); show(cur < 0 ? 0 : cur + (ev.key === "ArrowRight" ? 1 : -1)); }
      });
    }

    /* ------------------------------------------------------------------------------------------- the trip map */
    /* A globe drawn on a canvas (Dec 28, 2026, Brent: "make the map much better"): an orthographic projection of
       /extras/data/world.json, with the states from /extras/data/us.json once it is zoomed in, an arc from home to
       every trip and the pins as real buttons on top. "Near home" flies in over the home region (the data's "g"),
       "The world" pulls back to the whole globe, which turns slowly until someone touches it. Drag to turn it, + and
       − to zoom. Reduced motion: no flights, no turning, no moving dashes. Every frame is drawn from the rAF
       timestamp (no clock reads). */
    var RAD = Math.PI / 180, VIEWS = { na: [-95, 29, 3.1], w: [-45, 28, 1] };
    function maps() {
      VIEWS.na = D.g; VIEWS.w = [D.g[0] + 50, 28, 1];
      var H0 = Object.keys(D.p).filter(function (k) { return D.p[k][6]; })[0];   // the home pin: the place the data marks home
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
        /* the arcs from home: drawn where they are in front of the globe or off its edge */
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
        pins.slice().sort(function (a, b) { return (b.g === sel) - (a.g === sel) || (b.g === H0) - (a.g === H0); }).forEach(function (pn) {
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

      /* the places: home and everywhere marked "home" around it share the home pin */
      var groups = {};
      Object.keys(D.p).forEach(function (k) { var p = D.p[k], g = p[3] === "home" ? H0 : k; (groups[g] = groups[g] || []).push(k); });
      var epsOf = function (k) { var out = []; D.l.forEach(function (l, i) { if (l.indexOf(k) >= 0) out.push(labelOf(i)); }); return out; };
      var home = vec(D.p[H0][2], D.p[H0][1]);
      Object.keys(groups).forEach(function (g) {
        var p = D.p[g], ks = groups[g], name = g === H0 ? p[0] + " and around" : p[0], short = p[0].split(",")[0];
        var b = d.createElement("button"); b.type = "button"; b.className = "gp" + (g === H0 ? " home" : "");
        b.setAttribute("aria-label", name + (ks.length > 1 ? ", " + ks.length + " places" : ""));
        b.innerHTML = "<i></i><span>" + esc(short) + "</span>";
        b.addEventListener("click", function () { tell(g); });
        layer.appendChild(b);
        var v = vec(p[2], p[1]);
        pins.push({ g: g, v: v, b: b, near: p[3] !== "world", left: !!p[7], lw: short.length * 6.7 + 18, arc: g === H0 ? null : arcPts(home, v), lng: p[2], lat: p[1] });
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
    var BK = "ctRwBingo" + KS, bs = load(BK, null);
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

    var ballot = $("ballot"), VK = "ctRwBallot" + KS, bv = load(VK, {});
    [].slice.call(ballot.elements).forEach(function (el) {
      if (el.name && bv[el.name]) el.value = bv[el.name];
      el.addEventListener("change", function () { bv[el.name] = el.value; keep(VK, bv); });
    });
    ballot.addEventListener("submit", function (e) { e.preventDefault(); });
    $("copyB").hidden = false;
    $("copyB").addEventListener("click", function () {
      var lines = ["My " + ballot.getAttribute("data-show") + " " + ballot.elements.season.value + " reunion ballot"];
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
      var pic = (JSON.parse(quiz.getAttribute("data-pics") || "[]")[best >= 0 ? best : last]) || [];
      out.innerHTML = '<div class="card box start">' + (pic[1] ? '<span class="pn" aria-hidden="true"><i style="--h:var(--h' + pic[0] + ')"><img src="' + esc(pic[1].replace(".webp", "-l.webp")) + '" alt=""></i></span>' : "") + '<p class="lab">You are</p><h3>' + esc(t.slice(0, cut)) + "</h3><p>" + esc(t.charAt(cut + 2).toUpperCase() + t.slice(cut + 3)) + "</p></div>";
      out.scrollIntoView({ block: "nearest", behavior: RM ? "auto" : "smooth" });
    });
  }
})();
