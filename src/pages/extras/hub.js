/* The hub's two small touches, as on main. Without JavaScript the banner simply stays and the date stays plain.
   1. The Christmas banner shows from Thanksgiving to New Year's Day, and changes its words after Christmas Day.
   2. The "Data checked" line turns red once the weekly check is more than STALE days old. */
(function () {
  var d = document, s = d.getElementById("season"), t = new Date(), y = t.getFullYear(), nov = new Date(y, 10, 1);
  var thx = new Date(y, 10, 1 + ((11 - nov.getDay()) % 7) + 21);
  if (s) {
    if (!(t >= thx || (t.getMonth() === 0 && t.getDate() <= 1))) s.hidden = true;
    else if ((t.getMonth() === 11 && t.getDate() > 25) || t.getMonth() === 0) {
      s.querySelector("h2").lastChild.textContent = "Still in a holiday mood? Keep the Christmas episodes going.";   // after the icon
      s.querySelector("p").textContent = s.getAttribute("data-after");
    }
  }
  var c = d.querySelector(".checked[data-checked]");
  if (c) {
    var p = c.getAttribute("data-checked").split("-").map(Number), t0 = new Date(); t0.setHours(0, 0, 0, 0);
    if ((t0 - new Date(p[0], p[1] - 1, p[2])) / 864e5 > +c.getAttribute("data-stale")) c.classList.add("old");
  }
})();
