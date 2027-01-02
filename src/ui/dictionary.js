/* The Housewives Dictionary's cover (/extras/dictionary/, Jan 1, 2027): the search, its two drop-downs and the quiz. No libraries.
   The words (/extras/data/dictionary.json, src/build/extras.py's dict_data) load once, when the search or the quiz is first
   used or the address brings a search (?q=). Every word typed has to start a word of the entry, of who said it or of its
   meaning; capitals and accents don't matter, and a match on the entry itself comes first. The address is left alone while
   typing: Umami counts each change of it as a page view (AN-02). */
(function () {
  "use strict";
  var d = document, $ = function (i) { return d.getElementById(i); };
  var box = $("dq"), show = $("ds"), kind = $("dk"), found = $("found"), say = $("say"), quiz = $("quiz"), ask = $("ask");
  var STEP = 24, max = STEP, data = null, asked = null;
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var words = function (s) { return s.normalize("NFD").replace(/[\u0300-\u036f'’.]/g, "").toLowerCase().split(/[^a-z0-9]+/).filter(Boolean); };
  var hit = function (q, w) { return q.every(function (t) { return w.some(function (x) { return x.indexOf(t) === 0; }); }); };
  var many = function (n) { return n + (n === 1 ? " word" : " words"); };
  var href = function (w) { return "/extras/dictionary/" + data.p[w[2]] + "/#w-" + w[1]; };
  var off = function () { asked = null; return navigator.onLine === false ? "You’re offline. Try again when you’re back online." : "The dictionary couldn’t load. Try again."; };

  function load() {
    asked = asked || fetch("/extras/data/dictionary.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (x) {
      x.own = x.w.map(function (w) { return words(w[0]); });
      x.all = x.w.map(function (w) { return words([w[0], w[6], x.s[w[4]][1]].concat(w[5].map(function (i) { return x.n[i]; })).join(" ")); });
      data = x;
    });
    return asked;
  }

  function draw() {
    if (!data) return;
    var q = words(box.value), s = show.value, k = kind.value;
    if (q.join("").length < 2) q = [];
    if (!q.length && !s && !k) { found.innerHTML = say.textContent = ""; return; }
    var at = [], more = [];
    data.w.forEach(function (w, i) {
      if (s && data.s[w[4]][0] !== s || k && w[3] !== +k) return;
      if (hit(q, data.own[i])) at.push(w); else if (hit(q, data.all[i])) more.push(w);
    });
    at = at.concat(more);
    found.innerHTML = at.length ? '<div class="pad card"><ul class="dl">' + at.slice(0, max).map(function (w) {
      return '<li><a class="k-' + data.s[w[4]][0] + '" href="' + href(w) + '"><b>' + esc(w[0]) + "</b><span>" + esc(w[6]) + '</span><small><i class="dot"></i>' + esc([data.s[w[4]][1], data.k[w[3]]].concat(w[5].map(function (i) { return data.n[i]; })).join(" · ")) + "</small></a></li>";
    }).join("") + "</ul>" + (at.length > max ? '<button class="btn" type="button" id="dmore">Show ' + Math.min(STEP, at.length - max) + " more</button>" : "") + "</div>" : "";
    say.textContent = at.length > max ? "The first " + max + " of " + many(at.length) + "." : at.length ? many(at.length) + " found." : "No word matches that. Try fewer letters, or look down the list below.";
  }
  function go() { max = STEP; load().then(draw, function () { say.textContent = off(); }); }
  var warm = function () { load().catch(function () { asked = null; }); };
  box.addEventListener("focus", warm);
  box.addEventListener("input", go);
  show.addEventListener("change", go);
  kind.addEventListener("change", go);
  box.form.addEventListener("submit", function (e) { e.preventDefault(); go(); box.blur(); });
  found.addEventListener("click", function (e) {
    if (e.target.id !== "dmore") return;
    var n = max;
    max += STEP; draw();
    found.querySelectorAll(".dl a")[n].focus();   /* the button is redrawn, so the keyboard moves to the first new word */
  });

  /* ---- the quiz: a word and three meanings. The two wrong ones belong to other words of the same kind. */
  var left = [], right = 0, done = 0;
  var mix = function (a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; };
  function next() {
    var pool = data.w.filter(function (w) { return w[7]; });
    if (!left.length) left = mix(pool.slice());
    var w = left.pop(), same = pool.filter(function (x) { return x[3] === w[3] && x !== w; });
    var opts = mix([w].concat(mix(same).slice(0, 2)));
    ask.innerHTML = '<h3 id="dw" tabindex="-1">' + esc(w[0]) + '</h3><div class="dopt" role="group" aria-labelledby="dw">' + opts.map(function (o) { return '<button type="button">' + esc(o[6]) + "</button>"; }).join("") + '</div><p class="k" id="dres" role="status"></p>';
    var b = [].slice.call(ask.querySelectorAll(".dopt button"));
    b.forEach(function (x, i) {
      x.addEventListener("click", function () {
        var ok = opts[i] === w;
        done++; if (ok) right++;
        b.forEach(function (y, j) { y.disabled = true; if (opts[j] === w) y.className = "yes"; else if (j === i) y.className = "no"; });
        $("dres").innerHTML = (ok ? "Right. " : "Not that one. ") + right + " of " + done + ' so far. <a href="' + href(w) + '">See who said it</a>';
        quiz.hidden = false; quiz.focus();
      });
    });
  }
  quiz.addEventListener("click", function () {
    load().then(function () { next(); quiz.hidden = true; quiz.textContent = "Next word"; $("dw").focus(); }, function () { ask.innerHTML = '<p class="k" role="status">' + off() + "</p>"; });
  });

  var q = new URLSearchParams(location.search).get("q");
  if (q) { box.value = q.slice(0, 80); go(); }
})();
