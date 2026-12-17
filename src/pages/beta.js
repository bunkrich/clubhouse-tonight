/* /beta/slc-receipts/: the timeline stops at the broadcast the reader picked, so nothing later is spoiled.
   The built page holds every entry, with the ones after the season premiere hidden; this shows and hides them.
   The pick lives in the address (?through=premiere | finale | reunion2 | reunion3 | all), so a link opens at the
   same point and Back goes to the pick before. An unknown value means the premiere. v1's behaviour, unchanged. */
(function () {
  "use strict";
  var d = document, cut = d.getElementById("cut"), link = d.getElementById("link"), status = d.getElementById("status");
  var render = function () {
    var o = cut.options[cut.selectedIndex], end = o.getAttribute("data-end");
    d.getElementById("summary").textContent = o.getAttribute("data-sum");
    link.hidden = true;
    status.textContent = "";
    d.querySelectorAll("#timeline article").forEach(function (a) { a.hidden = a.getAttribute("data-date") > end; });
  };
  var here = function () { var u = new URL(location.href); u.searchParams.set("through", cut.value); return u; };
  var restore = function () {
    var want = new URL(location.href).searchParams.get("through"), known = false;
    for (var i = 0; i < cut.options.length; i++) if (cut.options[i].value === want) known = true;
    cut.value = known ? want : cut.options[0].value;
    render();
  };
  cut.onchange = function () { history.pushState(null, "", here()); render(); };
  addEventListener("popstate", restore);
  restore();
  d.getElementById("share").onclick = function () {
    var url = here().href;
    var byHand = function () { link.value = url; link.hidden = false; link.select(); status.textContent = "Copy the selected link."; };
    try { navigator.clipboard.writeText(url).then(function () { status.textContent = "Link copied with episode cutoff."; }, byHand); } catch (e) { byHand(); }
  };
})();
