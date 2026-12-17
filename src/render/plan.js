/* Clubhouse Extras planner math (the Watch guide). Same rules as scripts/extras/plan.py, which main owns;
   tests/test_extras.py checks the two agree on every case. One plain script with two homes, like schedule.js:
   the build runs it in Node's tests, and the browser loads it inside /assets/watch.js.
   Night 1 is today; night k falls floor((k-1)*7/nights) days later. Watch nights = ceil(episodes/pace).
   It never reads a clock and never touches the page. (On main this file was extras/ui/plan.js; the math is unchanged.) */
(function (g) {
  var ORDER = ["rhori", "rhony", "rhobh", "rhoa", "rhonj", "rhoc", "rhop", "rhoslc", "rhom", "rhod", "rhodubai", "rhugt", "rhodc"];
  function dayOffset(night, n) { return night <= 1 ? 0 : Math.floor((night - 1) * 7 / n); }
  function plan(D, o) {
    var by = {}, i, keys, rows = [], run = 0, min = 0;
    for (i = 0; i < D.length; i++) by[D[i].k] = D[i];
    keys = o.f === "all" ? ORDER.filter(function (k) { return by[k]; }) : [o.f];
    keys.forEach(function (k) {
      var f = by[k], st = o.rec ? f.start : 1;
      f.s.forEach(function (s) {
        if (s[0] < st) return;
        var first = Math.floor(run / o.pace) + 1; run += s[1]; min += s[1] * (o.st ? s[4] : s[6]);
        var last = Math.ceil(run / o.pace);
        rows.push({ k: k, season: s[0], episodes: s[1], partial: !!s[5], firstNight: first, lastNight: last, firstDay: dayOffset(first, o.nights), lastDay: dayOffset(last, o.nights) });
      });
    });
    var nights = run ? Math.ceil(run / o.pace) : 0;
    return { keys: keys, episodes: run, minutes: min, hours: min / 60, nights: nights, finishDay: nights ? dayOffset(nights, o.nights) : 0, rows: rows };
  }
  var P = { ORDER: ORDER, dayOffset: dayOffset, plan: plan };
  if (typeof module !== "undefined" && module.exports) module.exports = P; else g.XPlan = P;
})(typeof self !== "undefined" ? self : this);
