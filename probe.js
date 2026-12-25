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
  for (const d of dates) {
    await p.click(`a.schedule-nav__item[data-date="${d}"]`);
    let ok = true;
    try { await p.waitForSelector(`.schedule__date[data-date="${d}"] li.schedule__item`, { timeout: 12000 }); } catch (e) { ok = false; }
    const s = await p.evaluate(d => { const box = document.querySelector(`.schedule__date[data-date="${d}"]`);
      return { box: !!box, attached: box ? box.querySelectorAll('li.schedule__item').length : 0,
        visible: box ? [...box.querySelectorAll('li.schedule__item')].filter(e => e.offsetParent).length : 0,
        cls: box ? box.className : '', text: box && !box.querySelector('li.schedule__item') ? box.innerText.replace(/\s+/g, ' ').slice(0, 120) : '' }; }, d);
    console.log('PROBE', d, ok ? 'listed' : 'EMPTY', JSON.stringify(s));
  }
  await b.close();
})().catch(e => { console.log('PROBE error', e.message); process.exit(1); });
