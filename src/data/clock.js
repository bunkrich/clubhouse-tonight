"use strict";
/* The one clock, Node face (PLAN 4.2). New v2 code asks this for the time and never reads the system clock itself.
   Set CT_NOW to an instant with a UTC offset (2026-12-08T15:00:00-05:00) to freeze it for a test or a parity run.
   clock.py is the Python face and follows the same rules. */
const NY = "America/New_York";

/** The current instant, as a Date. */
function now() {
  const raw = process.env.CT_NOW;
  if (!raw) return new Date();
  const ms = /(Z|[+-]\d\d:\d\d)$/.test(raw) ? Date.parse(raw) : NaN;
  if (Number.isNaN(ms)) throw new Error(`CT_NOW="${raw}" is not an instant with a UTC offset (like 2026-12-08T15:00:00-05:00)`);
  return new Date(ms);
}

function wall(d) {
  const p = {};
  for (const x of new Intl.DateTimeFormat("en-CA", { timeZone: NY, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" }).formatToParts(d)) p[x.type] = x.value;
  return { date: `${p.year}-${p.month}-${p.day}`, hour: +p.hour };
}

/** Today's calendar date in New York, "YYYY-MM-DD". */
function today() {
  return wall(now()).date;
}

/** The TV day in New York: it rolls over at 6:00 AM, so 1:00 AM still belongs to the night before. */
function tvDay() {
  const w = wall(now());
  if (w.hour >= 6) return w.date;
  return new Date(new Date(w.date + "T00:00:00Z").getTime() - 864e5).toISOString().slice(0, 10);
}

module.exports = { now, today, tvDay };
