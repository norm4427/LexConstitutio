// lab only: are finished pages pixel for pixel the same on two copies? also after moving from the home page inside the app
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const T = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const serve = root => new Promise(ok => { const s = http.createServer((q, r) => { let f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream', 'cache-control': 'max-age=600' }); fs.createReadStream(f).pipe(r); }).listen(0, () => ok(`http://localhost:${s.address().port}/`)); });
const R = process.argv[4].split(',');
(async () => {
  const A = await serve(process.argv[2]), B = await serve(process.argv[3]), b = await chromium.launch({ args: ['--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost'] });
  const shot = async (base, route, w, dark, via) => {
    const c = await b.newContext({ viewport: { width: w, height: 900 }, colorScheme: dark ? 'dark' : 'light', reducedMotion: 'reduce' }), p = await c.newPage(), errs = [];
    p.on('pageerror', e => errs.push(String(e).slice(0, 160)));
    await p.goto(base + (via ? '#/' : route)); await p.waitForLoadState('networkidle').catch(() => {}); await p.waitForTimeout(1500);
    if (via) { await p.evaluate(h => { location.hash = h; }, route); await p.waitForTimeout(1000); await p.waitForLoadState('networkidle').catch(() => {}); await p.waitForTimeout(2500); }
    const img = await p.screenshot({ fullPage: true, animations: 'disabled' }), y = await p.evaluate(() => scrollY); await c.close(); return { img, errs, y };
  };
  const lab = await (await b.newContext()).newPage();
  const diff = (x, y) => lab.evaluate(async ([x, y]) => { const L = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return g.getImageData(0, 0, i.width, i.height); };
    const a = await L(x), b = await L(y); let n = 0, top = -1; const rows = new Set(); if (a.width === b.width) for (let i = 0; i < Math.min(a.data.length, b.data.length); i += 4) if (Math.abs(a.data[i] - b.data[i]) + Math.abs(a.data[i + 1] - b.data[i + 1]) + Math.abs(a.data[i + 2] - b.data[i + 2]) > 24) { n++; rows.add(Math.floor(i / 4 / a.width)); if (top < 0) top = Math.floor(i / 4 / a.width); } return `${a.width}x${a.height} / ${b.width}x${b.height}, ${n} pixels differ, first at y=${top}, rows ${(r => { const o = []; for (const y of r) { const l = o[o.length - 1]; if (l && y - l[1] < 12) l[1] = y; else o.push([y, y]); } return o.length + ' bands: ' + o.slice(0, 12).map(x => x.join('-')).join(' '); })([...rows])}`; }, [x.toString('base64'), y.toString('base64')]);
  for (const route of R) await Promise.all([[390, 0, 0], [1280, 0, 0], [1280, 1, 1]].map(async ([w, d, v]) => {
    const [x, y, z, q] = [await shot(A, route, w, d, v), await shot(B, route, w, d, v), await shot(A, route, w, d, v), await shot(B, route, w, d, v)];
    console.log('SHOT main against itself', w, x.img.equals(z.img) ? 'same' : await diff(x.img, z.img), '| branch against itself', y.img.equals(q.img) ? 'same' : await diff(y.img, q.img), '| main 2 against branch 2', z.img.equals(q.img) ? 'same' : await diff(z.img, q.img));
    console.log('SHOT', route, w, d ? 'dark' : 'light', v ? 'from home' : 'opened', x.img.equals(y.img) ? 'same' : await diff(x.img, y.img), x.errs.join('|') === y.errs.join('|') ? '' : 'ERRORS ' + JSON.stringify([x.errs, y.errs]));
  }));
  process.exit(0);
})().catch(e => { console.log('SHOT failed', e); process.exit(1); });
