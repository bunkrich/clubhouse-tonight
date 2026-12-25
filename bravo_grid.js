// Reads Bravo's own schedule (https://www.bravotv.com/schedule) in headless Chromium, one date tab at a time,
// and prints the rows as JSON. The date tabs are built by JavaScript, so a plain page fetch only ever sees today.
//
//   node bravo_grid.js            -> NETWORK PREMIERE rows for every date tab Bravo shows (about 16 days)
//   node bravo_grid.js --all      -> every row, reruns included
//   node bravo_grid.js --days 3   -> only the first 3 date tabs
//
// Each row: {night, date, time, end, runtime, show, season, episode, title, premiere, synopsis}
//   date/time = Bravo's listed airtime in ET (24h). night = the viewing night it belongs to
//   (an airing before 6 AM counts as the previous night, the same rule data.js uses for WWHL).
//   runtime = minutes until the row's end time on Bravo's grid.
// Read-only: it only reads bravotv.com. Needs Playwright with Chromium (preinstalled in Claude's cloud sessions)
// and network access to www.bravotv.com. Exits 1 with a message if the page can't be read.
const { chromium } = require('playwright');

const args = process.argv.slice(2);
const ALL = args.includes('--all');
const di = args.indexOf('--days');
const DAYS = di >= 0 ? parseInt(args[di + 1], 10) : Infinity;
// The newest tabs Bravo shows can have no listings yet; see the loop below.
const LAST_TABS_MAY_BE_EMPTY = 2;
const TAB_WAIT_MS = +(process.env.BRAVO_TAB_WAIT_MS || 20000); // the tests shorten it
// --url lets the tests point it at a local copy of the page (tests/test_bravo_grid.py).
const ui = args.indexOf('--url');
const SCHEDULE_URL = ui >= 0 ? args[ui + 1] : 'https://www.bravotv.com/schedule';

const et = ts => {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
    timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
  }).formatToParts(new Date(ts * 1000)).map(x => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour}:${p.minute}` };
};
const prevDay = d => {
  const x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() - 1);
  return x.toISOString().slice(0, 10);
};

(async () => {
  const browser = await chromium.launch();
  try {
    // Read the page on Eastern time, like a viewer in New York. GitHub's runners use UTC, and after 7 PM ET
    // (already the next day in UTC) Bravo's page hides the ET-today tab's shows, so the reader timed out on
    // tab 1 every evening (Dec 9 and Dec 11, 2026; seen on the Dec 11 9:49 PM test run).
    const context = await browser.newContext({ timezoneId: 'America/New_York', locale: 'en-US' });
    const page = await context.newPage();
    const res = await page.goto(SCHEDULE_URL, { waitUntil: 'domcontentloaded', timeout: 45000 });
    if (!res || res.status() >= 400) throw new Error(`${SCHEDULE_URL} returned HTTP ${res ? res.status() : 'none'}`);
    // Bravo's servers can hand out a saved copy of the page, so "read now" isn't always "written now". These headers say how
    // old the copy is (age in seconds); they are only recorded, nothing decides on them.
    const head = res.headers();
    const pageCopy = { age: head['age'] || null, cache: head['x-cache'] || null, last_modified: head['last-modified'] || null };
    await page.waitForSelector('a.schedule-nav__item[data-date]', { timeout: 30000 });
    const dates = (await page.$$eval('a.schedule-nav__item[data-date]', els => els.map(e => e.dataset.date))).slice(0, DAYS);
    const rows = [];
    const seen = new Set();
    const notListedYet = [];
    for (const [i, d] of dates.entries()) {
      await page.click(`a.schedule-nav__item[data-date="${d}"]`);
      try {
        // Wait for the day's rows to be in the page, not for them to be on screen. Since Dec 24, 2026 (9:31 PM ET)
        // Bravo's page opens with the first tab's rows already loaded but hidden under an "is-loading" box that only
        // clears after a later tab loads, and clicking the tab that's already open loads nothing. Waiting for
        // "visible" timed out on tab 1 on every run from Dec 25 at 1:52 AM ET. The rows are read from the page,
        // so whether they're on screen doesn't matter, and the selector names the day, so they're that day's rows.
        await page.waitForSelector(`.schedule__date[data-date="${d}"] li.schedule__item`, { state: 'attached', timeout: TAB_WAIT_MS });
      } catch (err) {
        // Around 7 PM ET (midnight UTC) Bravo adds a new last day to its tabs, and that day can stay empty for a
        // while. An empty tab at the far end is "not listed yet", not a broken page (Dec 9 and Dec 11 evening
        // failures). An empty tab anywhere else still fails the read, and says which date.
        if (i >= dates.length - LAST_TABS_MAY_BE_EMPTY) { notListedYet.push(d); continue; }
        throw new Error(`no shows on the ${d} tab (tab ${i + 1} of ${dates.length}): ${err.message}`);
      }
      const items = await page.$$eval(`.schedule__date[data-date="${d}"] li.schedule__item`, lis => lis.map(li => {
        const q = s => (li.querySelector(s)?.textContent || '').replace(/\s+/g, ' ').trim();
        return {
          start: +li.dataset.timestamp, end: +li.dataset.endTimestamp,
          show: q('.schedule-item__title'), info: q('.schedule__episode-info'), title: q('.schedule__episode-title'),
          premiere: !!li.querySelector('.schedule__premiere'), synopsis: q('.schedule-item-info__synopsis')
        };
      }));
      for (const it of items) {
        if (seen.has(it.start)) continue; // a tab can repeat a slot that spans midnight
        seen.add(it.start);
        if (!ALL && !it.premiere) continue;
        // Bravo dates a slot's end on the slot's own start date, so a slot that ends after midnight carries an end
        // 24 hours early: 23:30 to 00:45 read as -1365 minutes (Dec 23, 2026), and a negative runtime stops the
        // morning build (check C30/C31). An end at or before the start belongs to the next day.
        const end = it.end && it.end <= it.start ? it.end + 86400 : it.end;
        const s = et(it.start), e = end ? et(end) : null;
        const m = it.info.match(/S(\d+)\s*-\s*E(\d+)/i);
        rows.push({
          night: s.time < '06:00' ? prevDay(s.date) : s.date, date: s.date, time: s.time,
          end: e ? e.time : null, runtime: end ? Math.round((end - it.start) / 60) : null,
          show: it.show, season: m ? +m[1] : null, episode: m ? +m[2] : null, title: it.title,
          premiere: it.premiere, synopsis: it.synopsis
        });
      }
    }
    rows.sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time));
    console.log(JSON.stringify({ source: 'https://www.bravotv.com/schedule', read_at: new Date().toISOString(), page_copy: pageCopy, tabs: dates, not_listed_yet: notListedYet, rows }, null, 1));
  } finally {
    await browser.close();
  }
})().catch(err => { console.error('bravo_grid: could not read Bravo schedule: ' + err.message); process.exit(1); });
