/* The WWHL guest archive's search (/extras/wwhl-guests/, Dec 30, 2026). No libraries.
   The names (/extras/data/wwhl-guests.json, src/build/extras.py's wwhl_data) load once, when the box is first used or the
   address brings a search (?q=, from /wwhl, a year page or a guest's link). Every word typed has to start a word of the
   guest's name, or of another name they have gone by; capitals and accents don't matter. A special with no guest list is
   found by its title. The address is left alone while typing: Umami counts each change of it as a page view (AN-02). */
(function () {
  "use strict";
  var d = document, box = d.getElementById("wq"), found = d.getElementById("found"), say = d.getElementById("say");
  var MAX = 20, data = null, asked = null, MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); };
  var words = function (s) { return s.normalize("NFD").replace(/[\u0300-\u036f'’.]/g, "").toLowerCase().split(/[^a-z0-9]+/).filter(Boolean); };
  var day = function (iso) { var p = iso.split("-"); return MON[p[1] - 1] + " " + +p[2] + ", " + p[0]; };
  var list = function (names) { return names.length < 3 ? names.join(" & ") : names.slice(0, -1).join(", ") + " & " + names[names.length - 1]; };
  var many = function (n, w) { return n + " " + w + (n === 1 ? "" : "s"); };
  var PLUS = '<svg class="plus" viewBox="0 0 18 18" aria-hidden="true"><path d="M9 3v12M3 9h12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';

  function load() {
    asked = asked || fetch("/extras/data/wwhl-guests.json").then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (x) {
      x.on = x.g.map(function () { return []; });
      x.n.forEach(function (n) { n[1].forEach(function (i) { x.on[i].push(n); }); });
      x.w = x.g.map(function (g, i) { return words(g + " " + (x.a[i] || "")); });
      data = x;
    });
    return asked;
  }
  var hit = function (q, w) { return q.every(function (t) { return w.some(function (x) { return x.indexOf(t) === 0; }); }); };
  var row = function (n, who) { return '<li><b>' + day(n[0]) + "</b><span>" + who + "</span></li>"; };
  var fold = function (name, n, rows, open) { return '<details class="qa"' + (open ? " open" : "") + "><summary><span>" + esc(name) + "<i>" + n + "</i></span>" + PLUS + '</summary><ol class="wgn wide">' + rows + "</ol></details>"; };

  function draw() {
    var q = words(box.value);
    if (!data || q.join("").length < 2) { found.innerHTML = say.textContent = ""; return; }
    var at = [];
    data.w.forEach(function (w, i) { if (hit(q, w)) at.push(i); });
    /* the name typed in full comes first; the rest stay in order of visits */
    var full = q.join(" "), one = at.filter(function (i) { return words(data.g[i]).join(" ") === full; });
    at = one.concat(at.filter(function (i) { return one.indexOf(i) < 0; }));
    var html = at.slice(0, MAX).map(function (i, k) {
      var nights = data.on[i].slice().reverse(), dates = {};
      nights.forEach(function (n) { dates[n[0]] = 1; });
      return fold(data.g[i], many(Object.keys(dates).length, "night"), nights.map(function (n) {
        var by = n[1].filter(function (j) { return j !== i; }).map(function (j) { return data.g[j]; });
        return row(n, esc((n[2] ? n[2] + (by.length ? ", " : "") : "") + (by.length ? "with " + list(by) : n[2] ? "" : "No other guest listed")));
      }).join(""), at.length === 1 || k === 0 && one.length === 1);
    }).join("");
    var shows = data.n.filter(function (n) { return n[2] && !n[1].length && hit(q, words(n[2])); }).reverse();
    if (shows.length) html += fold("Specials and cast nights", many(shows.length, "night"), shows.map(function (n) { return row(n, esc(n[2])); }).join(""), !at.length);
    found.innerHTML = html ? '<div class="pad card">' + html + "</div>" : "";
    say.textContent = at.length > MAX ? "The first " + MAX + " of " + at.length + " guests. Type more of the name to narrow it."
      : at.length ? many(at.length, "guest") + " found."
      : shows.length ? "No guest by that name, but these nights match." : "No guest matches “" + box.value.trim() + "”. Check the spelling, or look through a year below.";
  }
  function go() {
    load().then(draw, function () {
      asked = null;
      say.textContent = navigator.onLine === false ? "You’re offline. Search again when you’re back online." : "The guest list couldn’t load. Try the search again.";
    });
  }
  box.addEventListener("focus", function () { load().catch(function () { asked = null; }); });
  box.addEventListener("input", go);
  box.form.addEventListener("submit", function (e) { e.preventDefault(); go(); box.blur(); });
  var q = new URLSearchParams(location.search).get("q");
  if (q) { box.value = q.slice(0, 80); go(); }
})();
