/* Clubhouse Tonight: West Coast times. Only a browser on Pacific time loads this (src/ui/site.js), on the homepage, the show
   pages, /wwhl and /holiday-schedule. The built pages are Eastern; this turns them to the viewer's own.
   The two kinds of time move differently:
     - Bravo runs an Eastern and a Pacific feed, and a show starts at the same clock time on both (Bravo's own FAQ). So
       "8:00 PM ET" becomes "8:00 PM PT", which is 3 hours later: "On now", "Aired" and the countdowns wait for it.
     - A Peacock drop is one moment everywhere: 6:00 AM ET becomes 3:00 AM PT.
   Some satellite and cable services carry the Eastern feed out West. Those viewers pick "Eastern times" in the menu, and the
   page is left exactly as built. The pick is kept in localStorage (ctTz).
   Mountain time stays Eastern: which feed a viewer there gets depends on the provider. */
(function () {
  "use strict";
  var d = document, HOURS = 3 * 36e5, et = false, main = d.getElementById("main"), menu = d.querySelector("#nav ul:last-child");
  try {
    var u = new URL(location.href), q = u.searchParams.get("tz");
    if (q) {
      localStorage.setItem("ctTz", q); u.searchParams.delete("tz");
      // the prototype's own replaceState: Umami wraps history.replaceState and would count this as a page view (audit AN-02)
      History.prototype.replaceState.call(history, history.state, "", u.pathname + u.search + u.hash);
    }
    et = (q || localStorage.getItem("ctTz")) === "et";
  } catch (e) { }
  if (menu) menu.insertAdjacentHTML("beforeend", '<li><a href="?tz=' + (et ? "pt" : "et") + '" style="--i:3">' + (et ? "Pacific times" : "Eastern times") + "</a></li>");
  if (et) return;

  /* The words. A time with no zone is left alone, except a 6 AM, which is always a Peacock drop. Pacific words never match, so
     running this twice changes nothing. */
  var say = function (s) {
    return s.replace(/\b6(:00)? AM( ET)?\b(?! PT)/g, "3$1 AM PT").replace(/([AP]M|times) ET\b/g, "$1 PT").replace("All times Eastern", "Bravo times are Pacific (Eastern times are in the menu)").replace(/^ET$/, "PT");
  };
  var words = function (el) {
    if (el.nodeType === 3) { var p = el.parentNode; if (!p || p.closest("script,#s-events")) return; var t = say(el.nodeValue); if (t !== el.nodeValue) el.nodeValue = t; return; }
    if (el.nodeType !== 1 || el.localName === "script") return;
    var a = el.getAttribute("aria-label"); if (a && say(a) !== a) el.setAttribute("aria-label", say(a));
    [].slice.call(el.childNodes).forEach(words);
  };

  /* a show page's cards and rows: when a Bravo airing starts and ends, and when its TV night is over, are 3 hours later (data-drop,
     the Peacock drop, stays) */
  ["data-start", "data-end", "data-day"].forEach(function (k) {
    main.querySelectorAll("[" + k + "]").forEach(function (el) { var t = Date.parse(el.getAttribute(k)); if (t) el.setAttribute(k, new Date(t + HOURS).toISOString()); });
  });
  if (window.ctRoll) window.ctRoll();
  if (window.ctFeed) window.ctFeed(HOURS);
  // the calendar card: the Pacific feed's own calendar
  main.querySelectorAll('.cal a[href*="calendar.ics"]').forEach(function (a) { a.href = a.getAttribute("href").replace("calendar.ics", "calendar-pt.ics"); });
  words(main);
  var foot = d.querySelector(".foot"); if (foot) words(foot);
  /* whatever the page's own script writes from here on (a redraw, a countdown, a card rolling on) is put right before it is painted */
  new MutationObserver(function (list) { list.forEach(function (m) { m.addedNodes.forEach(words); }); }).observe(main, { childList: true, subtree: true });
})();
