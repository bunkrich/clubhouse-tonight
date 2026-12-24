/* How far a show page moves after it first paints (its layout shift), with the clock frozen. tests/test_shows.py runs it.
     node tests/js/shift.js <site folder> <page> <time with offset> [width]
   Prints {"cls": ..., "label": ..., "ans": ...}. src/ui/show.js arrives 400 ms after the page, as on a phone, so anything
   it changes on the screen counts as a shift (audit PERF-02: 0.111 on /rhoslc at 1 AM). Needs Playwright's Chromium. */
const http = require("http"), fs = require("fs"), path = require("path"), { chromium } = require("playwright");
const [root, page, at, width] = process.argv.slice(2);
const clock = fs.readFileSync(path.join(__dirname, "..", "parity", "freeze", "clock.js"), "utf8");
const TYPES = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml", ".png": "image/png" };
const srv = http.createServer((req, res) => {
  let f = path.join(root, decodeURIComponent(req.url.split("?")[0]));
  if (!path.extname(f)) f += ".html";
  if (!f.startsWith(path.resolve(root)) || !fs.existsSync(f)) { res.writeHead(404); return res.end(); }
  const send = () => { res.writeHead(200, { "Content-Type": TYPES[path.extname(f)] || "application/octet-stream" }); res.end(fs.readFileSync(f)); };
  if (/show\.js$/.test(f)) setTimeout(send, 400); else send();
}).listen(0, "127.0.0.1", async () => {
  const b = await chromium.launch();
  try {
    const ctx = await b.newContext({ viewport: { width: +(width || 390), height: 844 }, serviceWorkers: "block" });
    await ctx.addInitScript(clock + `\nfreezeClock(window, ${Date.parse(at)});`);
    await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
    const pg = await ctx.newPage();
    await pg.addInitScript(() => { window.__cls = 0; new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) window.__cls += e.value; }).observe({ type: "layout-shift", buffered: true }); });
    await pg.goto(`http://127.0.0.1:${srv.address().port}/${page}`, { waitUntil: "load" });
    await pg.waitForTimeout(1500);
    console.log(JSON.stringify(await pg.evaluate(() => ({ cls: +window.__cls.toFixed(4), label: document.querySelector('.next:not([hidden]) [data-fact="label"]').textContent, ans: document.getElementById("ans").textContent }))));
  } finally { await b.close(); srv.close(); }
});
