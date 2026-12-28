import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { chromium } from 'playwright';
const root = path.resolve(process.argv[2]), out = process.argv[3]; fs.mkdirSync(out, { recursive: true });
const plan = JSON.parse(fs.readFileSync('plan.json')), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.json': 'application/json', '.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.webmanifest': 'application/json' };
const srv = http.createServer((q, r) => {
  let p = decodeURIComponent(q.url.split('?')[0]); if (p.endsWith('/')) p += 'index.html';
  const f = path.join(root, p); if (!f.startsWith(root) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { 'content-type': (T[path.extname(f)] || 'application/octet-stream') + ';charset=utf-8' }); fs.createReadStream(f).pipe(r);
}); await new Promise(k => srv.listen(8090, '127.0.0.1', k));
const b = await chromium.launch({ args: ['--disable-web-security'] });
const audit = () => {
  const px = v => parseFloat(v) || 0, vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const rgb = c => { const x = document.createElement('canvas').getContext('2d', { willReadFrequently: true }); x.fillStyle = '#000'; x.fillStyle = c; x.fillRect(0, 0, 1, 1); return null; };
  const cache = {}, cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', { willReadFrequently: true });
  const parse = c => cache[c] ||= (() => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1); const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; })();
  const over = (a, u) => [0, 1, 2].map(i => a[i] * a[3] + u[i] * (1 - a[3])).concat(1);
  const lum = c => { const f = c.slice(0, 3).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
  const bgOf = e => { const st = []; for (let n = e; n; n = n.parentElement) { const s = getComputedStyle(n); if (s.backgroundImage !== 'none' && /gradient|url/.test(s.backgroundImage) && !/svg/.test(s.backgroundImage)) return null; const c = parse(s.backgroundColor); st.push(c); if (c[3] === 1) break; } let u = [255, 255, 255, 1]; for (const c of st.reverse()) u = over(c, u); return u; };
  const R = { h: document.documentElement.scrollHeight, overflowX: document.documentElement.scrollWidth - innerWidth, shadow: 0, radius8: 0, pill: 0, upper: 0, tiny: 0, serif: 0, leftbar: 0, gradient: 0, arrows: 0, low: [], fonts: {}, sizes: {}, small24: 0 };
  for (const e of document.body.querySelectorAll('*')) {
    if (!vis(e)) continue; const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (s.boxShadow !== 'none') R.shadow++;
    if (px(s.borderTopLeftRadius) >= 8 && (s.backgroundColor !== 'rgba(0, 0, 0, 0)' || px(s.borderTopWidth))) { if (px(s.borderTopLeftRadius) >= r.height / 2 || px(s.borderTopLeftRadius) > 90) R.pill++; else R.radius8++; }
    if (px(s.borderLeftWidth) >= 2 && !px(s.borderRightWidth)) R.leftbar++;
    if (/gradient/.test(s.backgroundImage)) R.gradient++;
    const t = [...e.childNodes].filter(n => n.nodeType === 3 && n.data.trim()).map(n => n.data.trim()).join(' '); if (!t || e.closest('svg')) continue;
    if (s.textTransform === 'uppercase') R.upper++;
    if (/→\s*$/.test(t)) R.arrows++;
    if (px(s.fontSize) < 12) R.tiny++;
    R.fonts[s.fontFamily.split(',')[0]] = (R.fonts[s.fontFamily.split(',')[0]] || 0) + 1; R.sizes[s.fontSize] = (R.sizes[s.fontSize] || 0) + 1;
    const bg = bgOf(e); if (bg) { let op = 1; for (let n = e; n; n = n.parentElement) op *= +getComputedStyle(n).opacity; const f = parse(s.color).slice(); f[3] *= op; const c = over(f, bg), a = lum(c), d = lum(bg), k = (Math.max(a, d) + .05) / (Math.min(a, d) + .05), big = px(s.fontSize) >= 24 || (px(s.fontSize) >= 18.66 && +s.fontWeight >= 700); if (k < (big ? 3 : 4.5) && !e.disabled && R.low.length < 25) R.low.push([+k.toFixed(2), (e.className || e.tagName) + '', t.slice(0, 40)]); }
  }
  R.text = document.body.innerText.length; return R;
};
const report = [], jobs = [];
for (const r of plan.routes) for (const w of (r.widths || plan.widths)) for (const th of (r.themes || plan.themes)) jobs.push([r, w, th]);
const work = async () => {
  for (let j; (j = jobs.shift());) {
    const [r, w, th] = j, name = `${r.name}-${w}-${th}`;
    const c = await b.newContext({ viewport: { width: w, height: w < 600 ? 780 : 900 }, colorScheme: th, deviceScaleFactor: w < 600 ? 1.5 : 1, reducedMotion: 'reduce' });
    const p = await c.newPage(), errs = []; p.on('pageerror', e => errs.push(String(e).slice(0, 200)));
    if (r.media) await p.emulateMedia({ media: r.media });
    let bytes = 0; p.on('response', async x => { try { if (/\.(css|woff2)(\?|$)/.test(x.url()) || /fonts\.g/.test(x.url())) bytes += (await x.body()).length; } catch {} });
    try {
      await p.goto('http://127.0.0.1:8090/' + r.url, { waitUntil: 'load', timeout: 45000 });
      if (r.wait) await p.waitForSelector(r.wait, { timeout: 15000 }).catch(() => errs.push('wait: ' + r.wait));
      await p.waitForLoadState('networkidle', { timeout: 12000 }).catch(() => {});
      if (r.do) for (const s of r.do) { try { if (s.click) await p.click(s.click, { timeout: 5000 }); if (s.fill) await p.fill(s.fill, s.text); if (s.key) await p.keyboard.press(s.key); if (s.hover) await p.hover(s.hover); if (s.scroll != null) await p.evaluate(y => scrollTo(0, y), s.scroll); if (s.eval) errs.push('eval ' + JSON.stringify(await p.evaluate(s.eval))); await p.waitForTimeout(s.ms || 500); } catch (e) { errs.push('do ' + JSON.stringify(s) + ' ' + String(e).slice(0, 120)); } }
      await p.waitForTimeout(500);
      const a = await p.evaluate(audit);
      report.push({ name, ...a, cssFontBytes: bytes, errs });
      if (r.view) await p.screenshot({ path: `${out}/${name}.jpg`, type: 'jpeg', quality: 80 });
      else await p.screenshot({ path: `${out}/${name}.jpg`, type: 'jpeg', quality: 78, fullPage: true, clip: { x: 0, y: 0, width: w, height: Math.min(a.h, r.max || (w < 600 ? 2600 : 2400)) } });
    } catch (e) { report.push({ name, fail: String(e).slice(0, 300), errs }); }
    await c.close();
  }
};
await Promise.all([1, 2, 3, 4].map(work)); fs.writeFileSync(`${out}/report.json`, JSON.stringify(report.sort((a, b) => a.name < b.name ? -1 : 1), null, 1)); await b.close(); srv.close();
