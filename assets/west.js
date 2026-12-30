(function () {
"use strict";
var d = document, HOURS = 3 * 36e5, et = false, main = d.getElementById("main"), menu = d.querySelector("#nav ul:last-child");
try {
var u = new URL(location.href), q = u.searchParams.get("tz");
if (q) {
localStorage.setItem("ctTz", q); u.searchParams.delete("tz");
History.prototype.replaceState.call(history, history.state, "", u.pathname + u.search + u.hash);
}
et = (q || localStorage.getItem("ctTz")) === "et";
} catch (e) { }
if (menu) menu.insertAdjacentHTML("beforeend", '<li><a href="?tz=' + (et ? "pt" : "et") + '" style="--i:3">' + (et ? "Pacific times" : "Eastern times") + "</a></li>");
if (et) return;
var say = function (s) {
return s.replace(/\b6(:00)? AM( ET)?\b(?! PT)/g, "3$1 AM PT").replace(/([AP]M|times) ET\b/g, "$1 PT").replace("All times Eastern", "Bravo times are Pacific (Eastern times are in the menu)").replace(/^ET$/, "PT");
};
var words = function (el) {
if (el.nodeType === 3) { var p = el.parentNode; if (!p || p.closest("script,#s-events")) return; var t = say(el.nodeValue); if (t !== el.nodeValue) el.nodeValue = t; return; }
if (el.nodeType !== 1 || el.localName === "script") return;
var a = el.getAttribute("aria-label"); if (a && say(a) !== a) el.setAttribute("aria-label", say(a));
[].slice.call(el.childNodes).forEach(words);
};
["data-start", "data-end", "data-day"].forEach(function (k) {
main.querySelectorAll("[" + k + "]").forEach(function (el) { var t = Date.parse(el.getAttribute(k)); if (t) el.setAttribute(k, new Date(t + HOURS).toISOString()); });
});
if (window.ctRoll) window.ctRoll();
if (window.ctFeed) window.ctFeed(HOURS);
main.querySelectorAll('.cal a[href*="calendar.ics"]').forEach(function (a) { a.href = a.getAttribute("href").replace("calendar.ics", "calendar-pt.ics"); });
words(main);
var foot = d.querySelector(".foot"); if (foot) words(foot);
new MutationObserver(function (list) { list.forEach(function (m) { m.addedNodes.forEach(words); }); }).observe(main, { childList: true, subtree: true });
})();
