(function (g) {
var ORDER = ["rhori", "rhony", "rhobh", "rhoa", "rhonj", "rhoc", "rhop", "rhoslc", "rhom", "rhod", "rhodubai", "rhugt", "rhodc"];
function dayOffset(night, n) { return night <= 1 ? 0 : Math.floor((night - 1) * 7 / n); }
function plan(D, o) {
var by = {}, i, keys, rows = [], run = 0, min = 0;
for (i = 0; i < D.length; i++) by[D[i].k] = D[i];
keys = o.f === "all" ? ORDER.filter(function (k) { return by[k]; }) : [o.f];
keys.forEach(function (k) {
var f = by[k], st = o.rec ? f.start : 1;
f.s.forEach(function (s) {
if (s[0] < st) return;
var first = Math.floor(run / o.pace) + 1; run += s[1]; min += s[1] * (o.st ? s[4] : s[6]);
var last = Math.ceil(run / o.pace);
rows.push({ k: k, season: s[0], episodes: s[1], partial: !!s[5], firstNight: first, lastNight: last, firstDay: dayOffset(first, o.nights), lastDay: dayOffset(last, o.nights) });
});
});
var nights = run ? Math.ceil(run / o.pace) : 0;
return { keys: keys, episodes: run, minutes: min, hours: min / 60, nights: nights, finishDay: nights ? dayOffset(nights, o.nights) : 0, rows: rows };
}
var P = { ORDER: ORDER, dayOffset: dayOffset, plan: plan };
if (typeof module !== "undefined" && module.exports) module.exports = P; else g.XPlan = P;
})(typeof self !== "undefined" ? self : this);
(function (root, make) {
if (typeof module === "object" && module.exports) module.exports = make();
else root.CTWatch = make();
})(typeof self !== "undefined" ? self : this, function () {
"use strict";
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const N = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");                 // 3,057
const H = h => (h >= 100 ? N(Math.round(h)) : h.toFixed(1));                    // hours: 221 or 36.5
const CHEV = '<svg class="chev" viewBox="0 0 20 20" aria-hidden="true"><path d="M5 7.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
const STAR = '<span class="star">Iconic</span>';
const dot = k => `<i class="dot k-${k}" aria-hidden="true"></i>`;               // the page's own stylesheet gives k-<show> its colours
const nights = (a, b) => (a === b ? "Night " + a : "Nights " + N(a) + "–" + N(b));
const when = r => `<time data-d0="${r.firstDay}" data-d1="${r.lastDay}">${nights(r.firstNight, r.lastNight)}</time>`;
const index = D => { const by = {}; D.forEach(f => { by[f.k] = f; }); return by; };
const cell = (k, v) => `<div><span>${k}</span>${v}</div>`;
const big = v => `<strong>${v}</strong>`;
function ticket(D, S, p, fin) {
const done = `<strong data-d="${p.finishDay}">${fin || ""}</strong>`;
if (S.f === "all") {
return `<h2 class="tk-name">The whole Housewives universe</h2><p class="tk-sub">${D.length} US franchises, in the order we’d watch them</p>` +
`<div class="big">${cell("Episodes", big(N(p.episodes)))}${cell("Hours", big(H(p.hours)))}${cell("Watch nights", big(N(p.nights)))}${cell("You’d finish", done)}</div>` +
`<p class="why">${S.rec ? "Start small with Rhode Island, take the fresh New York reboot next, then work through the big four. Save Ultimate Girls Trip until you know the casts." : "Every season of every franchise, in our suggested order. Pack snacks."}</p>`;
}
const f = index(D)[S.f], start = S.rec ? f.start : 1;
const why = S.rec || f.start === 1 ? f.why : (f.alt && f.alt.season === 1 ? f.alt.reason : "Every season from the very first episode.");
return `<h2 class="tk-name">${esc(f.n)}</h2><p class="tk-sub">${esc(f.st)} · streaming: ${esc(f.stream)}</p>` +
`<div class="big">${cell("Start at", big("Season " + start))}${cell("Episodes", big(N(p.episodes)))}${cell("Hours", big(H(p.hours)))}${cell("You’d finish", done)}</div>` +
`<p class="why">${esc(why)}</p>${S.rec && f.alt ? `<p class="alt">Other way in: Season ${f.alt.season}. ${esc(f.alt.reason)}</p>` : ""}` +
`<a class="btn" href="/extras/watch/${f.k}/">${esc(f.a)} guide: every season, eras and trips</a>`;
}
function itinerary(D, p) {
const by = index(D), seas = {};
D.forEach(f => f.s.forEach(s => { seas[f.k + "-" + s[0]] = s; }));
return p.keys.map(k => {
const f = by[k], rows = p.rows.filter(r => r.k === k);
if (!rows.length) return "";
const lis = rows.map(r => {
const s = seas[k + "-" + r.season];
return `<li><b>S${s[0]}</b><span>${s[2].slice(0, 4)} · ${s[1]} eps${s[5] ? " · still airing" : ""}${f.ic.indexOf(s[0]) >= 0 ? " " + STAR : ""}</span>${when(r)}</li>`;
}).join("");
const a = rows[0], b = rows[rows.length - 1], eps = rows.reduce((x, r) => x + r.episodes, 0);
return `<details class="it"${p.keys.length === 1 ? " open" : ""}><summary>${dot(k)}<b>${esc(f.n)}</b><span>${rows.length} season${rows.length !== 1 ? "s" : ""} · ${N(eps)} eps</span>` +
`${when({ firstNight: a.firstNight, lastNight: b.lastNight, firstDay: a.firstDay, lastDay: b.lastDay })}${CHEV}</summary><ol class="stops">${lis}</ol></details>`;
}).join("");
}
const note = S => `Plan shown: ${S.pace} episode${S.pace > 1 ? "s" : ""} a night, ${S.nights} night${S.nights > 1 ? "s" : ""} a week, starting tonight.`;
const hours = (f, st) => f.s.reduce((a, s) => a + s[1] * (st ? s[4] : s[6]), 0) / 60;
function bars(D, S) {
const all = D.map(f => ({ f, h: hours(f, S.st) })).sort((a, b) => b.h - a.h), mx = all[0].h;
return all.map(x => `<button type="button" class="cb" data-k="${x.f.k}" aria-pressed="${S.f === x.f.k}"><span>${esc(x.f.n)}</span><span class="t"><i style="width:${(x.h / mx * 100).toFixed(1)}%"></i></span><b>${H(x.h)} h</b></button>`).join("");
}
const barsSub = S => `Every season, ${S.st ? "streaming time without ads" : "TV time slots with ads"}. Tap a city to plan it.`;
function facts(D, S, every, rec) {
let top = null, seasons = 0;
D.forEach(f => f.s.forEach(s => { seasons++; if (!top || s[1] > top[1][1]) top = [f, s]; }));
const live = D.filter(f => f.s.some(s => s[5])).map(f => f.a).join(", ");
const F = [[N(every.episodes), `episodes across ${seasons} seasons and ${D.length} US franchises`],
[(every.hours / 24).toFixed(0) + " days", `of nonstop viewing (${N(Math.round(every.hours))} hours) to see every one`],
[((every.finishDay + 1) / 365.25).toFixed(1) + " years", `to watch it all at ${S.pace} a night, ${S.nights} nights a week`],
[N(Math.round(rec.hours)) + " hours", "if you take every recommended start point instead"],
[top[1][1] + " episodes", `in the longest single season: ${top[0].a} Season ${top[1][0]}`]];
if (live) F.push([live, "are still airing, so those totals will grow"]);
return F.map(x => `<div class="wf"><strong>${esc(x[0])}</strong><p>${esc(x[1])}</p></div>`).join("");
}
return { ticket, itinerary, note, bars, barsSub, facts, hours, esc, N, H, nights, dot, index, STAR, CHEV };
});
(function () {
"use strict";
var d = document, $ = function (id) { return d.getElementById(id); }, W = CTWatch, N = W.N, D, by = Object.create(null);   // no inherited names: ?f=constructor is not a franchise
var REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
var S = { f: "all", rec: true, pace: 2, nights: 5, st: true };
try { var saved = JSON.parse(localStorage.getItem("hwg") || "{}"); ["f", "rec", "pace", "nights", "st"].forEach(function (k) { if (k in saved) S[k] = saved[k]; }); } catch (e) { }
var Q = new URLSearchParams(location.search);
var int = function (v, hi) { v = +v; return Number.isInteger(v) && v >= 1 && v <= hi ? v : 0; };   // the sliders' whole numbers only: 2.5 is no pace
if (Q.has("start")) S.rec = Q.get("start") !== "s1";
if (int(Q.get("pace"), 6)) S.pace = int(Q.get("pace"), 6);
if (int(Q.get("nights"), 7)) S.nights = int(Q.get("nights"), 7);
if (Q.has("time")) S.st = Q.get("time") !== "tv";
S.rec = !!S.rec; S.st = !!S.st;
S.pace = int(S.pace, 6) || 2;
S.nights = int(S.nights, 7) || 5;
var T0 = new Date(); T0.setHours(0, 0, 0, 0);
var Y = T0.getFullYear(), MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
function day(n) { var x = new Date(T0); x.setDate(x.getDate() + n); return x; }
function fd(x, yr) { return MON[x.getMonth()] + " " + x.getDate() + (yr || x.getFullYear() !== Y ? ", " + x.getFullYear() : ""); }
function span(a, b) { return a === b ? fd(day(a)) : fd(day(a)) + " – " + fd(day(b)); }
function dates(root) {
root.querySelectorAll("[data-d0]").forEach(function (t) { t.textContent = span(+t.dataset.d0, +t.dataset.d1); });
root.querySelectorAll("[data-d]").forEach(function (t) { t.textContent = fd(day(+t.dataset.d), true); });
}
function save() {
try { localStorage.setItem("hwg", JSON.stringify(S)); } catch (e) { }
var q = new URLSearchParams({ f: S.f, start: S.rec ? "rec" : "s1", pace: S.pace, nights: S.nights, time: S.st ? "stream" : "tv" });
new URLSearchParams(location.search).forEach(function (v, k) { if (/^(utm_|ref$)/.test(k)) q.append(k, v); });   // a campaign tag stays (AN-03)
try { History.prototype.replaceState.call(history, null, "", "?" + q + location.hash); } catch (e) { }
}
var sayT;
function render(announce) {
var p = XPlan.plan(D, S), o = { pace: S.pace, nights: S.nights, st: S.st };
var t = $("ticket");
t.className = "tkt card" + (S.f === "all" ? "" : " k-" + S.f);   // a franchise's plan is lit by its own colour
t.innerHTML = W.ticket(D, S, p); $("itin").innerHTML = W.itinerary(D, p); dates(t); dates($("itin"));
$("itin-note").textContent = W.note(S);
d.querySelectorAll("#chips [data-k]").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.k === S.f); });
d.querySelectorAll("#tl .tr").forEach(function (r) { r.classList.toggle("sel", r.dataset.k === S.f); });
$("p-rec").setAttribute("aria-pressed", S.rec); $("p-one").setAttribute("aria-pressed", !S.rec);
$("m-st").setAttribute("aria-pressed", S.st); $("m-tv").setAttribute("aria-pressed", !S.st);
$("pace").value = S.pace; $("nights").value = S.nights; $("pace-v").textContent = S.pace; $("nights-v").textContent = S.nights;
$("lb-sub").textContent = W.barsSub(S); $("bars").innerHTML = W.bars(D, S);
$("facts").innerHTML = W.facts(D, S, XPlan.plan(D, Object.assign({}, o, { f: "all", rec: false })), XPlan.plan(D, Object.assign({}, o, { f: "all", rec: true })));
save();
if (announce) {
clearTimeout(sayT);
sayT = setTimeout(function () { $("say").textContent = (S.f === "all" ? "Every franchise" : by[S.f].n) + ": " + N(p.episodes) + " episodes, " + W.H(p.hours) + " hours. You'd finish " + fd(day(p.finishDay), true) + "."; }, 350);
}
}
function pick(k, from, keep) {
S.f = k; render(true);
var b = keep && keep.isConnected ? keep : d.querySelector(from + ' [data-k="' + k + '"]' + (from === "#tl" ? " .tl-lab" : ""));
if (b) b.focus({ preventScroll: true });
if (from !== "#chips") $("plan").scrollIntoView({ behavior: REDUCED ? "auto" : "smooth", block: "start" });
}
function now() {
var tl = d.querySelector("#tl .tl"), m = tl && tl.querySelector(".now"); if (!m) return;
var y0 = +tl.dataset.y0, y1 = +tl.dataset.y1, ty = Y + (T0 - new Date(Y, 0, 1)) / 31557600000; if (ty < y0 || ty > y1) return;
m.style.setProperty("--t", (ty - y0) / (y1 - y0)); m.hidden = false;
}
function keys() {
var tl = d.querySelector("#tl .tl"); if (!tl) return;
var rows = [].slice.call(tl.querySelectorAll(".tr")), tip = $("tl-say");
var items = rows.map(function (r) { return [r.querySelector(".tl-lab")].concat([].slice.call(r.querySelectorAll(".b"))); });
tl.setAttribute("role", "group");
tl.setAttribute("aria-label", "Timeline of every season, one row per franchise. Up and Down arrows move between franchises, Left and Right between seasons, Home and End to the first and last season. Enter plans that franchise. The season table below has every number.");
items.forEach(function (row, i) {
row[0].tabIndex = i ? -1 : 0;   // one Tab stop for the whole timeline
row.slice(1).forEach(function (b) { b.tabIndex = -1; b.setAttribute("role", "button"); b.setAttribute("aria-label", b.title.replace(/ S(\d+):/, " Season $1:")); });
});
var cur = items[0][0];
function at(el) { if (el !== cur) { cur.tabIndex = -1; cur = el; el.tabIndex = 0; } tip.textContent = el.classList.contains("b") ? el.getAttribute("aria-label") : ""; }
function mid(el) { var r = el.getBoundingClientRect(); return r.left + r.width / 2; }
function nearest(row, el) { var x = mid(el), best = row[1]; row.slice(1).forEach(function (b) { if (Math.abs(mid(b) - x) < Math.abs(mid(best) - x)) best = b; }); return best; }
tl.addEventListener("focusin", function (e) { var el = e.target.closest(".tl-lab,.b"); if (el) at(el); });
tl.addEventListener("click", function (e) {
var el = e.target.closest(".tl-lab,.b"); if (!el) return;
if (el.classList.contains("b")) { el.focus({ preventScroll: true }); at(el); }   // a tap on a season says which one it is
else if (D) pick(el.closest(".tr").dataset.k, "#tl", el);
});
tl.addEventListener("keydown", function (e) {
var el = e.target.closest(".tl-lab,.b"); if (!el || e.altKey || e.ctrlKey || e.metaKey) return;
var r = rows.indexOf(el.closest(".tr")), row = items[r], i = row.indexOf(el), k = e.key, to;
if (k === "ArrowRight") to = row[Math.min(i + 1, row.length - 1)];
else if (k === "ArrowLeft") to = row[Math.max(i - 1, 0)];
else if (k === "Home") to = row[1];
else if (k === "End") to = row[row.length - 1];
else if (k === "ArrowDown" || k === "ArrowUp") { var n = items[r + (k === "ArrowDown" ? 1 : -1)]; to = n ? (i ? nearest(n, el) : n[0]) : el; }
else if ((k === "Enter" || k === " ") && i) { e.preventDefault(); if (D) pick(rows[r].dataset.k, "#tl", el); return; }   // on a franchise's name the button's own click does it
else return;
e.preventDefault(); to.focus(); at(to);
});
}
function start(data) {
D = data;
D.forEach(function (f) {
by[f.k] = f;
f.s.forEach(function (s) { if (s[5] && s[3]) { var p = s[3].split("-"); if (new Date(+p[0], p[1] - 1, +p[2]) < T0) s[5] = 0; } });   // a season whose finale has passed is no longer airing
if (/^Airing now/.test(f.st) && !f.s.some(function (s) { return s[5]; })) f.st = "Between seasons";
});
var f = (Q.get("f") || "").toLowerCase();   // ?f=RHONY is RHONY
if (f === "all" || by[f]) S.f = f;
if (S.f !== "all" && !by[S.f]) S.f = "all";
$("chips").addEventListener("click", function (e) { var b = e.target.closest("[data-k]"); if (b) pick(b.dataset.k, "#chips"); });
$("bars").addEventListener("click", function (e) { var b = e.target.closest("[data-k]"); if (b) pick(b.dataset.k, "#bars"); });
$("p-rec").onclick = function () { S.rec = true; render(true); }; $("p-one").onclick = function () { S.rec = false; render(true); };
$("m-st").onclick = function () { S.st = true; render(true); }; $("m-tv").onclick = function () { S.st = false; render(true); };
$("pace").oninput = function (e) { S.pace = +e.target.value; render(true); }; $("nights").oninput = function (e) { S.nights = +e.target.value; render(true); };
render(false);
}
function failed() {
var c = d.querySelector(".ctl"), p = d.createElement("p");
if (!c) return;
p.className = "note off"; p.setAttribute("role", "status");
p.textContent = navigator.onLine === false ? "You're offline. Open this page again when you're back online to change the plan." : "The planner couldn't load. Reload the page to try again.";
c.insertBefore(p, c.firstChild);
c.querySelectorAll("button,input").forEach(function (b) { b.disabled = true; });
}
function go() {
keys(); now();
fetch("/extras/data/watch.json").then(function (r) { return r.json(); }).then(start).catch(function (e) {
if (window.console) console.error(e);   // a page error is said, never swallowed (UX-10)
dates(d);
if (!D) failed();
});
}
if (d.readyState === "loading") d.addEventListener("DOMContentLoaded", go); else go();
})();
