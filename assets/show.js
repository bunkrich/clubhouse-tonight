(function () {
"use strict";
var d = document, cards = [].slice.call(d.querySelectorAll(".next[data-end]"));
if (!cards.length) return;
var at = function (el, name) { return Date.parse(el.getAttribute(name)); };
function roll() {
var now = Date.now(), cur = null;
cards.forEach(function (c) { if (!cur && at(c, "data-end") > now) cur = c; });
var aired = !cur;
if (aired) cur = cards[cards.length - 1];
cards.forEach(function (c) { c.hidden = c !== cur; });
var on = !aired && at(cur, "data-start") <= now, label = cur.querySelector('[data-fact="label"]');
if (label && aired) label.textContent = "Latest episode · aired";
else if (label && on) label.textContent = "On now";
var ans = d.getElementById("ans"), words = cur.getAttribute("data-ans");
if (ans && words) {
if (aired) ans.textContent = "No new episode listed yet. This page updates every morning.";
else ans.innerHTML = on ? words.replace(/^<b>(Next new episode|Season premiere|Next WWHL)/, "<b>On now") : words;
}
[].forEach.call(d.querySelectorAll(".ep[data-key]"), function (r) {
r.hidden = (r.hasAttribute("data-end") && at(r, "data-end") <= now) || r.getAttribute("data-key") === cur.getAttribute("data-key");
});
[].forEach.call(d.querySelectorAll(".roll"), function (s) {
s.hidden = ![].some.call(s.querySelectorAll(".ep[data-key]"), function (r) { return !r.hidden; });
});
}
roll();
d.addEventListener("visibilitychange", function () { if (d.visibilityState === "visible") roll(); });
setInterval(roll, 60000);
})();
