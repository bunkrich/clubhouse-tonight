"use strict";
/* The widget preview on /widget (D-25, the mock-up's "widget preview"): the Large and Medium iPhone widgets, drawn in
   HTML from this build's schedule.json, which is the feed the real widget reads. It follows widget.js's own rules, so the
   picture is what a phone shows this morning: the TV day rolls over at 6 AM ET, empty nights after the first are
   skipped, a size stops at the row it has no room for, and the titles, times and labels are shortened the same way.
   Two things differ on purpose: nothing here is live (no "LIVE", no dimmed aired rows, since a built page cannot
   know the time it is read), and no word is smaller than 11 px or fails contrast (DESIGN.md 3 and 8), so a show
   colour too dark for the widget's night sky is lifted toward white until it passes 4.5:1.
   The picture is one role="img" with a label that reads the same rows in words. It adds no request: no image, no
   font, no script. Its look is src/pages/widget.css, written into the page. */

const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

// widget.js: ROOM (points for the list), ROW_H, DAY_H
const ROOM = { large: 292, medium: 92 }, ROW_H = 21, DAY_H = 22;
const SKY = "#1d0d33";    // the top of the widget's gradient: the lighter end, so a colour that passes here passes lower down

const noon = iso => new Date(iso + "T12:00:00Z");
const shortDate = iso => noon(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
function label(iso, today) {
  const diff = Math.round((noon(iso) - noon(today)) / 864e5);
  if (diff === 0) return "Tonight";
  if (diff === 1) return "Tomorrow";
  return noon(iso).toLocaleDateString("en-US", { weekday: "long", timeZone: "UTC" });
}
function cleanTitle(it) {
  const parts = it.title.split(" · ");
  if (it.show === "WWHL") return parts[0];
  return (/^S\d+(?: E\d+(?:[–-]\d+)?)?$/.test(parts[0]) ? parts[1] : parts[0]) || it.title;   // "S7", "S16 E12", "S2 E2–1"
}
const shortTime = t => { t = t.replace("~", ""); const m = t.match(/^([A-Z][a-z]{2}) (\d+:\d+) AM$/); return m ? `${m[1]} ${m[2]}` : t.replace(":00 ", " "); };

// contrast, WCAG 2
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const lum = h => { const c = rgb(h).map(v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const hex = c => "#" + c.map(v => Math.round(v).toString(16).padStart(2, "0")).join("");
/** The pill's tint over the sky: the show's colour at 18%, as widget.js paints it. */
const tint = c => hex(rgb(c).map((v, i) => v * 0.18 + rgb(SKY)[i] * 0.82));
/** The show's colour, lifted toward white just enough to pass 4.5:1 on its own pill. Most shows pass as they are. */
function readable(c) {
  c = /^#[0-9a-f]{6}$/i.test(c || "") ? c.toLowerCase() : "#ff4fae";
  for (let k = 0; k <= 1.0001; k += 0.05) {
    const t = hex(rgb(c).map(v => v + (255 - v) * k));
    if (ratio(t, tint(c)) >= 4.5) return t;
  }
  return "#ffffff";
}

/** The days and rows one size shows, by widget.js's rules. */
function plan(sj, size) {
  const today = sj.days[1] && sj.days[1].date, out = [];   // days[0] is last night, days[1] the TV day the feed was built for
  let room = ROOM[size];
  for (const d of sj.days) {
    if (d.date < today) continue;
    const items = d.bravo || [];
    if (!items.length && out.length) continue;
    if (room < DAY_H + ROW_H) break;
    room -= DAY_H;
    const day = { date: d.date, label: label(d.date, today), rows: [] };
    out.push(day);
    if (!items.length) { room -= ROW_H; continue; }
    for (const it of items) { if (room < ROW_H) break; room -= ROW_H; day.rows.push(it); }
  }
  return out;
}

function draw(sj, size) {
  const days = plan(sj, size), words = [];
  const body = days.map((d, i) => {
    words.push(`${d.label}, ${shortDate(d.date)}: ` + (d.rows.length ? d.rows.map(r => `${r.show} at ${shortTime(r.time)}, ${cleanTitle(r)}`).join("; ") : "nothing new on Bravo"));
    const rows = d.rows.length ? d.rows.map(r => {
      const c = readable(r.color);
      return `<p class="wr"><span class="wt">${esc(shortTime(r.time))}</span><span class="cd" style="--c:${c};--t:${tint(r.color || "#ff4fae")}">${esc(r.code)}</span><span class="wn">${esc(cleanTitle(r))}</span></p>`;
    }).join("") : '<p class="wq">Nothing new on Bravo</p>';
    return `<p class="dl${i ? "" : " t"}">${esc(d.label.toUpperCase())}<span>${esc(shortDate(d.date))}</span></p>${rows}`;
  }).join("");
  const name = size === "large" ? "Large" : "Medium";
  return `<div class="wdg ${size === "large" ? "lg" : "md"}" role="img" aria-label="${esc(`${name} widget preview. ${words.join(". ")}. Updated ${shortDate(sj.updated)}, times ET.`)}">` +
    `<p class="hd"><i></i>Clubhouse <em>Tonight</em><span>On Bravo</span></p>${body}<p class="ft">Updated ${esc(shortDate(sj.updated))} · times ET</p></div>`;
}

/** The preview's HTML, from schedule.json's parsed contents. */
function preview(sj) {
  return `<figure class="wpv">${draw(sj, "large")}${draw(sj, "medium")}<figcaption class="note">Large and Medium, drawn from this morning's schedule. The widget is always dark.</figcaption></figure>`;
}

module.exports = { preview, plan, readable, tint, ratio, SKY };
