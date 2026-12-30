(function () {
"use strict";
var d = document, cards = [].slice.call(d.querySelectorAll(".next[data-end]"));
if (!cards.length) return;
var at = function (el, name) { return Date.parse(el.getAttribute(name)); };
var day = function (c) { return at(c, c.hasAttribute("data-day") ? "data-day" : "data-end"); };
var built = cards.map(function (c) { var l = c.querySelector('[data-fact="label"]'); return l ? l.textContent : ""; });
var PLAY = '<svg width="10" height="10" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.8v8.4L10 6z" fill="currentColor"/></svg>';
function roll() {
var now = Date.now(), i = 0;
while (i < cards.length && at(cards[i], "data-end") <= now) i++;
var next = cards[i], last = cards[i - 1];
var cur = last && now < day(last) && !(next && at(next, "data-start") <= now) ? last : next || last;
cards.forEach(function (c) { c.hidden = c !== cur; });
var aired = at(cur, "data-end") <= now, tonight = aired && now < day(cur), on = !aired && at(cur, "data-start") <= now;
var label = cur.querySelector('[data-fact="label"]');
var was = built[cards.indexOf(cur)];
if (label) label.textContent = on ? "On now" : !aired ? was : !tonight ? "Latest episode · aired" : /^Tonight's/.test(was) ? was : "Aired tonight";
var ans = d.getElementById("ans"), words = cur.getAttribute("data-ans");
if (ans && words) {
if (aired && !tonight) ans.textContent = "No new episode listed yet. This page updates every morning.";
else ans.innerHTML = on ? words.replace(/^<b>(Next new episode|Season premiere|Next WWHL)/, "<b>On now")
: aired ? words.replace(/^<b>(Next new episode|Season premiere|Next WWHL): /, function (m, w) { return "<b>" + (w === "Next new episode" ? "New episode" : w === "Next WWHL" ? "WWHL" : w) + " aired "; }) : words;
}
var when = cur.querySelector('[data-fact="when"]'), t = cur.querySelector(".dt"), w = when && when.firstChild;
if (aired && !tonight && t && w && w.nodeType === 3 && /^Tonight · /.test(w.nodeValue)) {
var sr = d.createElement("span");
sr.className = "sr";
sr.textContent = t.getAttribute("data-w") + ", " + t.getAttribute("data-m") + " " + t.firstChild.getAttribute("data-d") + " · ";
w.nodeValue = w.nodeValue.replace(/^Tonight · /, "");
when.insertBefore(sr, w);
}
var pk = cur.querySelector("a.pk:not(.live)");
if (pk && cur.hasAttribute("data-drop") && at(cur, "data-drop") <= now) {
pk.className = "pk live";
pk.innerHTML = PLAY + "Watch on Peacock";
}
[].forEach.call(d.querySelectorAll(".ep[data-key]"), function (r) {
r.hidden = (r.hasAttribute("data-end") && at(r, "data-end") <= now) || r.getAttribute("data-key") === cur.getAttribute("data-key");
});
[].forEach.call(d.querySelectorAll(".roll"), function (s) {
s.hidden = ![].some.call(s.querySelectorAll(".ep[data-key]"), function (r) { return !r.hidden; });
});
}
roll();
window.ctRoll = roll;   // src/ui/west.js asks again once the times are the Pacific feed's
d.addEventListener("visibilitychange", function () { if (d.visibilityState === "visible") roll(); });
setInterval(roll, 60000);
})();
