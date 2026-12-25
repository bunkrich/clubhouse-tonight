// Temporary: how many shows does each date tab hold? Same page, clock and clicks as bravo_grid.js. Writes nothing.
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await (await b.newContext({ timezoneId: 'America/New_York', locale: 'en-US' })).newPage();
  const r = await p.goto('https://www.bravotv.com/schedule', { waitUntil: 'domcontentloaded', timeout: 45000 });
  console.log('PROBE http', r.status(), 'utc', new Date().toISOString(), 'age', r.headers()['age'], 'modified', r.headers()['last-modified']);
  await p.waitForSelector('a.schedule-nav__item[data-date]', { timeout: 30000 });
  const dates = await p.$$eval('a.schedule-nav__item[data-date]', e => e.map(x => x.dataset.date));
  console.log('PROBE tabs', dates.join(' '));
  const dump = d => p.evaluate(d => { const box = document.querySelector(`.schedule__date[data-date="${d}"]`); if (!box) return 'no box';
    const f = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return { w: Math.round(r.width), h: Math.round(r.height), disp: c.display, vis: c.visibility, op: c.opacity, cls: e.className, style: e.getAttribute('style') }; };
    return { boxes: document.querySelectorAll(`.schedule__date[data-date="${d}"]`).length, box: f(box), items: [...box.querySelectorAll('li.schedule__item')].map(e => ({ ...f(e), t: new Date(e.dataset.timestamp * 1000).toISOString(), end: new Date(e.dataset.endTimestamp * 1000).toISOString(), show: (e.querySelector('.schedule-item__title')?.textContent || '').trim().slice(0, 30), np: !!e.querySelector('.schedule__premiere') })) }; }, d);
  const show = async (k, d) => { const x = await dump(d); if (typeof x === 'string') return console.log('PROBE', k, d, x); console.log('PROBE', k, d, x.boxes, JSON.stringify(x.box)); x.items.forEach((i, n) => console.log('PROBE   ', n, JSON.stringify(i))); };
  await show('before any click', dates[0]); await show('before any click', dates[1]);
  for (const d of [dates[0], dates[1], dates[0]]) {
    await p.click(`a.schedule-nav__item[data-date="${d}"]`); await p.waitForTimeout(5000); await show('5 s after click', d);
  }
  await b.close();
})().catch(e => { console.log('PROBE error', e.message); process.exit(1); });
