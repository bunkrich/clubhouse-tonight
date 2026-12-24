/* /widget: "Copy widget code" puts the code on the clipboard, says so, and reports widget_copy, as v1 did.
   If the browser will not copy, the code is selected and the page says to copy it by hand. */
(function () {
  "use strict";
  var d = document;
  d.getElementById("copy").addEventListener("click", function () {
    var t = d.getElementById("src");
    /* the status is emptied first and filled a moment later, so a screen reader announces a second copy too (audit A11Y-22) */
    var done = function (ok) {
      var s = d.getElementById("copyStatus");
      s.textContent = "";
      setTimeout(function () { s.textContent = ok ? "Copied ✓" : "Select the widget code below and copy it manually."; }, 100);
      if (ok && window.ctTrack) window.ctTrack("widget_copy");
    };
    var byHand = function () { var ok = false; t.select(); try { ok = d.execCommand("copy"); } catch (e) { } done(ok); };
    try { navigator.clipboard.writeText(t.value).then(function () { done(true); }, byHand); } catch (e) { byHand(); }
  });
})();
