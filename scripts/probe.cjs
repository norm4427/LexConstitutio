// lab only: load a page several times on both copies and name the first element whose place differs from the first load on main
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const T = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const serve = root => new Promise(ok => { const s = http.createServer((q, r) => { let f = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, () => ok(`http://localhost:${s.address().port}/`)); });
(async () => {
  const S = [['main', await serve(process.argv[2])], ['branch', await serve(process.argv[3])]], b = await chromium.launch({ args: ['--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost'] });
  let ref = null;
  for (let i = 0; i < 6; i++) for (const [name, base] of S) {
    const c = await b.newContext({ viewport: { width: 1280, height: 900 }, reducedMotion: 'reduce' }), p = await c.newPage();
    await p.goto(base + process.argv[4]); await p.waitForLoadState('networkidle').catch(() => {}); await p.waitForTimeout(1500);
    const L = await p.evaluate(() => [...document.querySelectorAll('#app *')].map(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return [e.tagName + '.' + (e.className.baseVal ?? e.className) + '#' + e.id, Math.round(r.top + scrollY), Math.round(r.height), Math.round(r.width), s.fontSize + s.color + s.backgroundColor + s.padding + s.margin, (e.textContent || '').slice(0, 50)]; }));
    const H = await p.evaluate(() => document.documentElement.scrollHeight); 
    console.log('SHOT flags', name, i, JSON.stringify(await p.evaluate(() => [...document.querySelectorAll('#app a[data-lcf]')].filter(a => LexFlags.flagOf(decodeURIComponent((a.getAttribute('href') || '').slice(7).split('?')[0]))).map(a => [a.getAttribute('href').slice(7), a.closest('[id]')?.id, a.closest('[data-panel]')?.dataset.panel, a.nextElementSibling?.className?.slice?.(0, 9)]).filter(x => !/^lcf/.test(x[3] || '')).slice(0, 8).concat([['spans', document.querySelectorAll('#app .lcf').length, 'marked', document.querySelectorAll('#app a[data-lcf]').length]]))));
    await c.close(); ref ||= L; { const k = x => x[0] + '|' + x[5].replace(/\s+/g, ' '), M = new Map(); for (const x of ref) M.set(k(x), (M.get(k(x)) || 0) + 1); for (const x of L) M.set(k(x), (M.get(k(x)) || 0) - 1); console.log('SHOT counts', name, i, JSON.stringify([...M].filter(([, n]) => n)).slice(0, 1500)); }
    const d = L.findIndex((x, j) => !ref[j] || x.some((v, k) => v !== ref[j][k]));
    let leaf = -1; for (let j = 0; j < L.length; j++) if (ref[j] && (L[j][2] !== ref[j][2] || L[j][4] !== ref[j][4] || L[j][0] !== ref[j][0])) leaf = j;
    const own = L.map((x, j) => j).filter(j => ref[j] && L[j][0] === ref[j][0] && (L[j][2] !== ref[j][2] || L[j][3] !== ref[j][3] || L[j][4] !== ref[j][4]));
    console.log('SHOT', name, i, 'height', H, 'elements', L.length, d < 0 ? 'as main 0' : 'first ' + JSON.stringify([ref[d], L[d]]).slice(0, 420) + ' changed ' + own.length + ' last ' + JSON.stringify(own.slice(-2).map(j => [ref[j], L[j]])).slice(0, 700));
  }
  process.exit(0);
})().catch(e => { console.log('SHOT failed', e); process.exit(1); });
