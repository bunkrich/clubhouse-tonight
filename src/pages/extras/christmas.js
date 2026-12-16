/* The Christmas guide's one touch (D-46, Brent, Dec 15): the full list's switch, "Most Christmassy" or "Most good".
   The built list is in its Christmas order (playlistRank). "Most good" orders it by the drama score, ties by the
   Christmas score, then by the Christmas order; the New Year's Eve and Lunar New Year episodes have no scores and stay
   last. The rows are moved, not hidden, so a screen reader reads them in the order shown, and each row's number is
   its place in that order. Without JavaScript the switch stays hidden and the list stays in its Christmas order. */
(function () {
  var d = document, g = d.querySelector(".sort"), ol = d.querySelector("ol.rank");
  if (!g || !ol) return;
  var rows = [].slice.call(ol.children), bs = [].slice.call(g.querySelectorAll("button"));
  var n = function (li, k) { var v = li.getAttribute("data-" + k); return v === "" ? -1 : +v; };
  var orders = {
    x: function (a, b) { return n(a, "r") - n(b, "r"); },
    d: function (a, b) { return n(b, "d") - n(a, "d") || n(b, "x") - n(a, "x") || n(a, "r") - n(b, "r"); }
  };
  function show(k) {
    rows.slice().sort(orders[k]).forEach(function (li, i) { li.querySelector("b").textContent = i + 1; ol.appendChild(li); });
    bs.forEach(function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-k") === k)); });
  }
  bs.forEach(function (b) { b.addEventListener("click", function () { show(b.getAttribute("data-k")); }); });
  g.hidden = false;
})();
