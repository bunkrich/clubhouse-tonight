/* /me: says whether this device is left out of the site's stats, and switches it. The switch is the key Umami itself
   reads, umami.disabled; the site's own script reads the same key before it loads Cloudflare or Umami (check N07).
   This page loads no analytics at all. The words are v1's. */
(function () {
  "use strict";
  var K = "umami.disabled", d = document, c = d.getElementById("c");
  var get = function () { try { return !!localStorage.getItem(K); } catch (e) { return false; } };
  var draw = function () {
    var off = get();
    c.setAttribute("data-counted", off ? "no" : "yes");
    d.getElementById("dot").textContent = off ? "🙈" : "👀";
    d.getElementById("h").textContent = off ? "Not counted" : "Counted";
    d.getElementById("p").textContent = off ? "Your visits and taps on this device are left out of Umami and Cloudflare. Any stats you see are other people." : "Visits and taps on this device show up in your stats. Turn this off on every phone and laptop you use.";
    d.getElementById("b").textContent = off ? "Count this device again" : "Don't count this device";
  };
  d.getElementById("b").onclick = function () {
    try { get() ? localStorage.removeItem(K) : localStorage.setItem(K, "1"); }
    catch (e) { alert("This browser blocks storage (private mode?), so it can't be excluded."); }
    draw();
  };
  draw();
})();
