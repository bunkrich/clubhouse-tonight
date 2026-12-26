// Clubhouse Tonight · home-screen widget for the free Scriptable app (iOS)
// Shows the next new Bravo episodes (or Peacock drops) from clubhousetonight.com.
// Widget Parameter: leave blank for Bravo air times, or type "peacock" for Peacock drops.

const FEED = "https://clubhousetonight.com/schedule.json";
const MODE = String(args.widgetParameter || "").toLowerCase().includes("peacock") ? "peacock" : "bravo";
const PK = MODE === "peacock";
const FAMILY = config.widgetFamily || "large";
const SMALL = FAMILY === "small";
// vertical room for the list, in points (header + footer already taken out)
const ROOM = { small: 100, medium: 92, large: 292, extraLarge: 292 }[FAMILY] || 292;
const ROW_H = 21, DAY_H = 22; // a row incl. its gap · a day label incl. gaps

const INK = new Color("#f5f1ff"), MUT = new Color("#aea3c8"), DIM = new Color("#7d7299");
const PINK = new Color("#ff4fae");
const ACCENT = PK ? new Color("#ffe000") : new Color("#4dc9ff"); // Peacock gold · Bravo cyan, like the site

// the site's TV icon for the header, cached so it still shows offline
async function loadLogo() {
  const fm = FileManager.local();
  const path = fm.joinPath(fm.cacheDirectory(), "clubhouse-tonight-icon.png");
  try {
    const r = new Request("https://clubhousetonight.com/icon-192.png");
    r.timeoutInterval = 6;
    const img = await r.loadImage();
    fm.writeImage(path, img);
    return img;
  } catch (e) {
    try { return fm.fileExists(path) ? fm.readImage(path) : null; } catch (e2) { return null; }
  }
}

async function load() {
  const fm = FileManager.local();
  const cache = fm.joinPath(fm.cacheDirectory(), "clubhouse-tonight.json");
  try {
    const r = new Request(FEED);
    r.timeoutInterval = 10;
    const data = await r.loadJSON();
    if (!data || !data.updated || !Array.isArray(data.days)) throw new Error("bad feed"); // never cache a broken feed
    fm.writeString(cache, JSON.stringify(data));
    return data;
  } catch (e) {
    try { return fm.fileExists(cache) ? JSON.parse(fm.readString(cache)) : null; } // offline: last good copy
    catch (e2) { return null; }
  }
}

function todayNY() {
  // a TV day: rolls over at 6 AM New York time, like the site, so a 3 AM WWHL airing still counts as last night
  // New York calendar date and hour first, then step back one calendar day before 6 AM (safe across DST changes)
  const f = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" }).formatToParts(new Date());
  const g = t => f.find(x => x.type === t).value;
  const d = `${g("year")}-${g("month")}-${g("day")}`;
  if (+g("hour") >= 6) return d;
  const y = new Date(d + "T12:00:00Z"); y.setUTCDate(y.getUTCDate() - 1);
  return y.toISOString().slice(0, 10);
}
const noon = iso => new Date(iso + "T12:00:00Z");
function label(iso, today) {
  const diff = Math.round((noon(iso) - noon(today)) / 864e5);
  if (diff === 0) return PK ? "Today" : "Tonight";
  if (diff === 1) return "Tomorrow";
  return noon(iso).toLocaleDateString("en-US", { weekday: "long", timeZone: "UTC" });
}
const shortDate = iso => noon(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
// "S16 E12 · Echoes of the Past · back after a break" → "Echoes of the Past" (the notes live on the site)
function cleanTitle(it) {
  const parts = it.title.split(" · ");
  if (it.show === "WWHL") return parts[0];
  return (/^S\d+(?: E\d+(?:[–-]\d+)?)?$/.test(parts[0]) ? parts[1] : parts[0]) || it.title;   // "S7", "S16 E12", "S2 E2–1"
}
// "8:00 PM" → "8 PM", "~9:30 PM" → "9:30 PM"; after-midnight airings keep their weekday so they aren't read a day early: "Wed 3:30 AM" → "Wed 3:30"
const shortTime = t => { t = t.replace("~", ""); const m = t.match(/^([A-Z][a-z]{2}) (\d+:\d+) AM$/); return m ? `${m[1]} ${m[2]}` : t.replace(":00 ", " "); };

const [data, logo] = await Promise.all([load(), loadLogo()]);
const NOW = Date.now();
// on now / already over, from the airing's real start + runtime (Bravo view only)
const startMs = it => (it.start ? new Date(it.start).getTime() : NaN);
const isLive = it => { const s = startMs(it); return s <= NOW && NOW < s + (it.mins || 60) * 6e4; };
const isOver = it => { const s = startMs(it); return NOW >= s + (it.mins || 60) * 6e4; };
const LIVE = new Color("#ff2d55");
const w = new ListWidget();
const g = new LinearGradient();
g.colors = [new Color("#1d0d33"), new Color("#0b0718")];
g.locations = [0, 1];
w.backgroundGradient = g;
w.setPadding(SMALL ? 14 : 16, 16, 14, 16);
w.url = "https://clubhousetonight.com/" + (PK ? "?view=peacock" : "");
// refresh hourly, or sooner when a show starts or ends (iOS may still wait a bit longer)
let nextChange = NOW + 60 * 60 * 1000;
if (data && !PK) for (const d of data.days) for (const it of d.bravo || []) {
  const s = startMs(it); if (isNaN(s)) continue;
  for (const t of [s, s + (it.mins || 60) * 6e4]) if (t > NOW && t < nextChange) nextChange = t + 30e3;
}
w.refreshAfterDate = new Date(nextChange);

// header: Clubhouse Tonight ............ On Peacock · 6 AM
const head = w.addStack();
head.centerAlignContent();
if (logo) {
  const li = head.addImage(logo);
  const sz = SMALL ? 16 : 20;
  li.imageSize = new Size(sz, sz);
  li.cornerRadius = sz * 0.22;
  head.addSpacer(SMALL ? 5 : 7);
}
const t1 = head.addText(SMALL && logo ? "" : "Clubhouse ");
t1.font = Font.heavySystemFont(SMALL ? 13 : 16); t1.textColor = INK;
const t2 = head.addText("Tonight");
t2.font = Font.heavySystemFont(SMALL ? 13 : 16); t2.textColor = PINK;
if (!SMALL) {
  head.addSpacer();
  const m = head.addText(PK ? "Peacock · 6 AM" : "On Bravo");
  m.font = Font.semiboldSystemFont(11); m.textColor = ACCENT;
}
w.addSpacer(SMALL ? 8 : 12);

function pill(parent, it) {
  const c = it.color || "#ff4fae";
  const p = parent.addStack();
  p.size = new Size(SMALL ? 38 : 42, 17);
  p.cornerRadius = 5;
  p.backgroundColor = new Color(c, 0.18);
  p.centerAlignContent();
  const t = p.addText(it.code);
  t.font = Font.heavySystemFont(10); t.textColor = new Color(c); t.lineLimit = 1; t.minimumScaleFactor = 0.7;
}

if (!data) {
  const t = w.addText("Can't load the schedule right now.");
  t.font = Font.systemFont(13); t.textColor = MUT;
} else {
  const today = todayNY();
  let room = ROOM, daysShown = 0;
  for (const d of data.days) {
    if (d.date < today) continue;
    const items = d[MODE] || [];
    if (!items.length && daysShown > 0) continue;   // skip empty days after the first
    if (room < DAY_H + ROW_H) break;                // don't start a day we can't show a row of
    if (daysShown > 0) w.addSpacer(8);
    daysShown++;
    room -= DAY_H;

    const dh = w.addStack();
    dh.centerAlignContent();
    const dl = dh.addText(label(d.date, today).toUpperCase());
    dl.font = Font.heavySystemFont(10); dl.textColor = daysShown === 1 ? ACCENT : MUT;
    if (!SMALL) {
      const dd = dh.addText("  " + shortDate(d.date));
      dd.font = Font.semiboldSystemFont(10); dd.textColor = DIM;
    }
    w.addSpacer(5);

    if (!items.length) {
      const q = w.addText(PK ? "Nothing new on Peacock" : "Nothing new on Bravo");
      q.font = Font.systemFont(12); q.textColor = MUT;
      room -= ROW_H;
      continue;
    }
    items.forEach((it, i) => {
      if (room < ROW_H) return;
      if (i > 0) w.addSpacer(4);
      room -= ROW_H;
      const r = w.addStack();
      r.centerAlignContent();
      if (!PK) {                                     // Peacock drops are all 6 AM, so no time column there
        const tc = r.addStack();
        tc.size = new Size(/^[A-Z][a-z]{2} /.test(shortTime(it.time)) ? (SMALL ? 48 : 54) : (SMALL ? 36 : 40), 17);  // overnight rows carry a weekday
        tc.centerAlignContent();
        if (isLive(it)) {
          const dot = tc.addText("●");
          dot.font = Font.systemFont(8); dot.textColor = LIVE;
          tc.addSpacer(3);
          const lv = tc.addText("LIVE");
          lv.font = Font.heavySystemFont(10); lv.textColor = LIVE; lv.lineLimit = 1;
        } else {
          const tm = tc.addText(shortTime(it.time));
          tm.font = Font.semiboldMonospacedSystemFont(11); tm.textColor = isOver(it) ? DIM : INK; tm.lineLimit = 1; tm.minimumScaleFactor = 0.75;
        }
        tc.addSpacer();
        r.addSpacer(4);
      }
      pill(r, it);
      if (!SMALL || PK) {                            // small Bravo has no room for titles; small Peacock does
        r.addSpacer(SMALL ? 7 : 10);
        const tba = /TBA/i.test(it.title);
        const ti = r.addText(cleanTitle(it));
        ti.font = tba ? Font.systemFont(13) : Font.mediumSystemFont(13);
        ti.textColor = tba || (!PK && isOver(it)) ? DIM : INK; ti.lineLimit = 1;
      }
      r.addSpacer();
    });
    if (SMALL) break;                                // small: just the first day
  }
  w.addSpacer();
  const f = w.addText("Updated " + shortDate(data.updated) + " · times ET");
  f.font = Font.systemFont(9); f.textColor = DIM;
}

Script.setWidget(w);
if (!config.runsInWidget) await w.presentLarge();
Script.complete();
