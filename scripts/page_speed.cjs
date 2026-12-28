/* How long the home page, a case and an article take to show, in Chromium on a throttled connection.
   It serves one or more copies of docs/ over HTTP/2 (gzipped, with GitHub Pages' ten-minute cache headers), sends /case/ and
   /article/ addresses through the real Worker code (workers/seo/worker.js), and loads every page several times on a new
   browser profile (a first visit) and once more on the same one (a repeat visit). It prints the medians.
   Needs Playwright with Chromium and openssl. Only this machine is reached: opinions.lexconstitutio.com and other hosts are cut off.
     node scripts/page_speed.cjs --site before=/path/to/old/docs --site after=docs [--net phone|desktop|both] [--pages home,case] [--runs 3]
          [--cache pages|rule]   how a repeat visit finds the cache: "pages" = more than ten minutes later, every file is asked about
                                 again (as GitHub Pages sends it); "rule" = files with ?v= are kept (the Cloudflare rule in PLANS/duet-page-speed.md)
          [--json out.json]
   Columns, in milliseconds from the click: paint = anything at all; content = the page's own heading or search box is on screen;
   whole = the finished page (all tabs) is drawn; busy = main-thread time over 50 ms a task; KB = downloaded before content / in all. */
const { chromium } = require('playwright'), http2 = require('http2'), fs = require('fs'), os = require('os'), path = require('path'), zlib = require('zlib'), crypto = require('crypto');
const { execFileSync } = require('child_process');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const sites = process.argv.flatMap((a, i) => a === '--site' ? [process.argv[i + 1].split('=')] : []);
if (!sites.length) sites.push(['now', path.join(__dirname, '..', 'docs')]);
const RUNS = +arg('runs', 3), CACHE = arg('cache', 'pages');
// Lighthouse's slow 4G phone, and a home broadband line
const NETS = { phone: { down: 1600, up: 750, rtt: 150, cpu: 4, vp: { width: 390, height: 844 } }, desktop: { down: 20000, up: 5000, rtt: 30, cpu: 1, vp: { width: 1366, height: 800 } } };
// address, what counts as its content, what counts as the whole page
const PAGES = {
  home: ['/', '#app .bigsearch input', '#home-doctrines a'],
  case: ['/#/case/1965/759', '#app h1', '#case-article'],
  'case-address': ['/case/1965/759/', '#app h1', '#case-article'],
  article: ['/#/article/hlr-14622', '#app h1', '#app .cite-box'],
  'article-address': ['/article/hlr-14622/', '#app h1', '#app .cite-box'],
};
const TYPE = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
const median = L => { L = L.filter(x => x != null).sort((a, b) => a - b); return L.length ? L[L.length >> 1] : null; };

async function serve(docs, key, cert) {
  docs = path.resolve(docs);
  const memo = new Map();
  const file = p => {
    if (memo.has(p)) return memo.get(p);
    let f = path.join(docs, decodeURIComponent(p).replace(/\/$/, '/index.html')), r = null;
    if (f.startsWith(docs) && fs.existsSync(f) && !fs.statSync(f).isDirectory()) {
      const raw = fs.readFileSync(f), zip = /\.(js|css|html|json|svg|txt|webmanifest)$/.test(f);
      r = { body: zip ? zlib.gzipSync(raw) : raw, raw, zip, type: TYPE[path.extname(f)] || 'application/octet-stream', tag: '"' + crypto.createHash('sha1').update(raw).digest('hex').slice(0, 16) + '"' };
    }
    memo.set(p, r);
    return r;
  };
  // the Worker, with its fetch() and cache pointed at this folder
  const src = fs.readFileSync(path.join(__dirname, '..', 'workers', 'seo', 'worker.js'), 'utf8').replace('export default', 'return');
  const wfetch = async u => { const f = file(new URL(typeof u === 'string' ? u : u.url).pathname); return f ? new Response(f.raw, { headers: { 'content-type': f.type } }) : new Response('', { status: 404 }); };
  const worker = new Function('fetch', 'caches', src)(wfetch, { default: { match: async () => null, put: async () => {} } });
  const made = new Map();
  const server = http2.createSecureServer({ key, cert, allowHTTP1: true }, async (q, r) => {
    const p = q.url.split('?')[0];
    let f = file(p);
    if (/^\/(case|article)\//.test(p)) {
      if (!made.has(p)) {
        const res = await worker.fetch(new Request('https://lexconstitutio.com' + p), {}, { waitUntil() {} }), raw = Buffer.from(await res.arrayBuffer());
        made.set(p, res.ok ? { body: zlib.gzipSync(raw), zip: true, type: TYPE['.html'], tag: '"' + crypto.createHash('sha1').update(raw).digest('hex').slice(0, 16) + '"' } : null);
      }
      f = made.get(p);
    }
    if (!f) { r.writeHead(404); return r.end(); }
    // "no-cache" stands for a visit more than ten minutes later: the copy is kept, but the server is asked whether it is still good
    const kept = CACHE === 'rule' && /[?&]v=/.test(q.url), H = { 'content-type': f.type, etag: f.tag, 'cache-control': kept ? 'public, max-age=31536000, immutable' : 'no-cache' };
    if (q.headers['if-none-match'] === f.tag) { r.writeHead(304, H); return r.end(); }
    if (f.zip) H['content-encoding'] = 'gzip';
    r.writeHead(200, H);
    r.end(f.body);
  });
  await new Promise(d => server.listen(0, d));
  return { base: `https://localhost:${server.address().port}`, close: () => server.close() };
}

const WATCH = ([content, whole]) => {
  const T = window.__t = { busy: 0, shift: 0 };
  const seen = el => { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; };
  const look = () => {
    // the time is taken when the frame that holds it has been handed to the screen
    for (const [k, sel] of [['content', content], ['whole', whole]]) if (!(k in T) && seen(document.querySelector(sel))) { T[k] = null; requestAnimationFrame(() => setTimeout(() => { T[k] = performance.now(); })); }
    if (T.whole == null) requestAnimationFrame(look);
  };
  requestAnimationFrame(look);
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (e.name === 'first-contentful-paint') T.paint = e.startTime; })).observe({ type: 'paint', buffered: true });
  new PerformanceObserver(l => l.getEntries().forEach(e => { T.largest = e.startTime; })).observe({ type: 'largest-contentful-paint', buffered: true });
  new PerformanceObserver(l => l.getEntries().forEach(e => { T.busy += e.duration - 50; })).observe({ type: 'longtask', buffered: true });
  new PerformanceObserver(l => l.getEntries().forEach(e => { if (!e.hadRecentInput) T.shift += e.value; })).observe({ type: 'layout-shift', buffered: true });
};

(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'speed-'));
  execFileSync('openssl', ['req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2', '-subj', '/CN=localhost', '-keyout', dir + '/k.pem', '-out', dir + '/c.pem'], { stdio: 'ignore' });
  const key = fs.readFileSync(dir + '/k.pem'), cert = fs.readFileSync(dir + '/c.pem');
  // trusting this one key, rather than ignoring certificate errors, lets Chromium keep its cache as on a real site
  const spki = crypto.createHash('sha256').update(crypto.createPublicKey(cert).export({ type: 'spki', format: 'der' })).digest('base64');
  const S = [];
  for (const [name, docs] of sites) S.push({ name, ...(await serve(docs, key, cert)) });
  const browser = await chromium.launch({ args: ['--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost', '--ignore-certificate-errors-spki-list=' + spki] });
  const nets = arg('net', 'both') === 'both' ? ['phone', 'desktop'] : [arg('net')], pages = arg('pages', Object.keys(PAGES).join(',')).split(',');
  const load = async (ctx, net, url, marks) => {
    const page = await ctx.newPage(), cdp = await ctx.newCDPSession(page), N = NETS[net], errors = [];
    page.on('pageerror', e => errors.push(String(e).slice(0, 200)));
    const got = [];      // [when it ended, bytes]
    let zero = 0;
    await cdp.send('Network.enable');
    cdp.on('Network.requestWillBeSent', e => { zero ||= e.timestamp; });
    cdp.on('Network.loadingFinished', e => got.push([(e.timestamp - zero) * 1000, e.encodedDataLength]));
    await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: N.rtt, downloadThroughput: N.down * 125, uploadThroughput: N.up * 125 });
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: N.cpu });
    await page.addInitScript(WATCH, marks);
    await page.goto(url, { waitUntil: 'commit', timeout: 60000 });
    await page.waitForFunction(() => window.__t && window.__t.whole, null, { timeout: 45000 }).catch(() => {});
    await page.waitForLoadState('networkidle', { timeout: 6000 }).catch(() => {});
    const t = await page.evaluate(() => window.__t);
    t.kb = Math.round(got.reduce((a, [w, n]) => a + (w <= t.content ? n : 0), 0) / 1024);
    t.all = Math.round(got.reduce((a, [, n]) => a + n, 0) / 1024);
    t.files = got.length;
    t.errors = errors;
    await page.close();
    return t;
  };
  const out = [], F = ['paint', 'content', 'whole', 'largest', 'busy', 'shift', 'kb', 'all', 'files'];
  const pad = (x, n) => String(x == null ? '-' : typeof x === 'number' && x % 1 && x < 5 ? x.toFixed(2) : typeof x === 'number' ? Math.round(x) : x).padStart(n);
  console.log(`cache: ${CACHE}; ${RUNS} loads each, medians, ms\n${'net'.padEnd(8)}${'page'.padEnd(16)}${'visit'.padEnd(8)}${'site'.padEnd(12)}` + F.map(f => f.padStart(9)).join(''));
  for (const net of nets) for (const p of pages) {
    const [url, ...marks] = PAGES[p], got = {};
    for (let i = 0; i < RUNS; i++) for (const s of S) {      // the copies take turns, so a slow spell on the machine hits both
      const ctx = await browser.newContext({ viewport: NETS[net].vp });
      for (const visit of ['first', 'repeat']) (got[visit + '|' + s.name] ||= []).push(await load(ctx, net, s.base + url, marks));
      await ctx.close();
    }
    for (const visit of ['first', 'repeat']) for (const s of S) {
      const L = got[visit + '|' + s.name], row = { net, page: p, visit, site: s.name };
      for (const f of F) row[f] = median(L.map(t => t[f]));
      row.errors = [...new Set(L.flatMap(t => t.errors))];
      out.push(row);
      console.log(net.padEnd(8) + p.padEnd(16) + visit.padEnd(8) + s.name.padEnd(12) + F.map(f => pad(row[f], 9)).join('') + (row.errors.length ? '   ERRORS ' + row.errors.join(' | ') : ''));
    }
  }
  if (arg('json')) fs.writeFileSync(arg('json'), JSON.stringify(out, null, 1));
  await browser.close();
  S.forEach(s => s.close());
  process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
