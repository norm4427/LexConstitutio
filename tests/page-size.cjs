/* Size budget: what a first visit to each kind of page downloads from the site itself (gzipped), against a limit.
   A page over its limit fails, so a change that makes readers download much more shows up before it is published.
   Fonts have a budget of their own: they used to come from Google, where this test did not count them.
   Needs Playwright with Chromium. Run: node tests/page-size.cjs [--set]   (--set prints new limits: today's size plus 15%) */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), zlib = require('zlib');
const ROOT = path.join(__dirname, '..', 'docs');
// address: limit in KB, files the page asks for within six seconds of opening
const LIMITS = {
  '#/': 610, '#/scotus': 2590, '#/case/1965/759': 1770, '#/case/1965/759?tab=opinion': 2070, '#/compare?a=1965%2F759&b=1999%2F99-5525': 1500, '#/search': 810, '#/circuits/compare': 950,
  '#/search?q=qualified+immunity': 1250, '#/article/hlr-14622': 770, '#/doctrines': 960, '#/doctrines/standing': 1100, '#/doctrines/standing?by=path': 1030,
  '#/code': 610, '#/code/42/1983': 800, '#/code/cfr/21/10': 790, '#/splits': 930, '#/justices': 620, '#/justice/antonin-scalia': 860, '#/overruled': 610, '#/circuit/ca2/1990/8989389': 910, '#/split/sp10669325': 980, '#/ask': 570, '#/spotter': 570, '#/write': 650, '#/saved': 1010, '#/corner': 570, '#/corner/arms': 590, '#/books': 850,
  '#/corner/constitution': 580, '#/learn': 620, '#/stats': 770, '#/docket': 600, '#/circuits': 1020, '#/state-courts': 590, '#/district-courts': 590,
  '#/guide/standing': 930, '#/statutes/ina': 800, '#/statutes': 760, '#/book/federalist': 570, '#/doctrine/gateway': 730, '#/syllabi': 590, '#/syllabi/conlaw1/2': 1150, '#/corner/constitution?c=recess-appointments': 810
};
const FONTS = 75;      // KB of docs/fonts/ on any one page
const TYPE = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const size = new Map();
const gz = f => { if (!size.has(f)) size.set(f, /\.(js|css|html|json|svg|txt)$/.test(f) ? zlib.gzipSync(fs.readFileSync(f)).length : fs.statSync(f).size); return size.get(f); };

(async () => {
  let got = [];
  const server = http.createServer((q, r) => {
    const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
    if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
    got.push(f);
    r.writeHead(200, { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(r);
  }).listen(0);
  const base = `http://localhost:${server.address().port}/`, browser = await chromium.launch();
  const over = [], out = {};
  for (const [route, limit] of Object.entries(LIMITS)) {
    got = [];
    const ctx = await browser.newContext(), page = await ctx.newPage();
    await page.route(u => !u.href.startsWith(base), r => r.abort());      // the site's own files only
    await page.goto(base + route);
    await page.waitForTimeout(6000);
    const files = [...new Set(got)], font = f => /[\\/]fonts[\\/]/.test(f), sum = L => Math.round(L.reduce((a, f) => a + gz(f), 0) / 1024), kb = sum(files.filter(f => !font(f))), fkb = sum(files.filter(font));
    out[route] = kb;
    const big = files.map(f => [gz(f), path.relative(ROOT, f)]).sort((a, b) => b[0] - a[0]).slice(0, 3).map(([n, f]) => `${f} ${Math.round(n / 1024)}`).join(', ');
    console.log(`${String(kb).padStart(6)} KB of ${String(limit).padStart(5)}  ${route}   fonts ${fkb}   largest: ${big}`);
    if (kb > limit) over.push(route);
    if (fkb > FONTS) over.push(`${route} (fonts ${fkb} KB of ${FONTS})`);
    await ctx.close();
  }
  await browser.close();
  server.close();
  if (process.argv.includes('--set')) console.log(JSON.stringify(Object.fromEntries(Object.entries(out).map(([r, kb]) => [r, Math.ceil(kb * 1.15 / 10) * 10]))));
  else if (over.length) { console.error('over the limit: ' + over.join(', ')); process.exit(1); }
  else console.log('every page is within its limit');
})();
