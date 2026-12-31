/* The episode guide's one job for a script: an address that names an episode (#e9, from the Iconic page or the
   chart) opens that episode's fold and brings it into view. Everything else on the page is plain HTML. */
(function () {
  var d = document;
  function go() {
    var m = /^#e(\d+)$/.exec(location.hash), el = m && d.getElementById("e" + m[1]);
    if (!el) return;
    el.open = true;
    el.scrollIntoView();
    var s = el.querySelector("summary");
    if (s) s.focus({ preventScroll: true });
  }
  addEventListener("hashchange", go);
  go();
  /* once the page has loaded, the browser goes to the address's own target and, as a fold is not focusable, drops
     the focus: put it back on the fold's summary */
  addEventListener("load", function () { setTimeout(go, 0); });
})();
