/* Focus mode in the side-by-side view (app-focus.js, app-split.js): Focus in one side takes the whole screen, not just that
   side, and leaving it (× or the browser's own way out of full screen) brings both sides back. Also: Focus on a page that
   isn't side by side, at desktop and phone widths, still works as before.
   Needs Playwright with Chromium. Run: node tests/focus-split.cjs   (CHROMIUM_PATH=… to use another Chromium) */
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', 'docs');
const TYPE = { '.html': 'text/html', '.js': 'application/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml' };
const ROUTE = 'corner/constitution';   // a reader with a Focus button whose text is in the repository
let failed = 0;
const check = (ok, what) => { console.log((ok ? 'ok   ' : 'FAIL ') + what); if (!ok) failed++; };

(async () => {
  const server = http.createServer((q, r) => {
    const f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html'));
    if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'Content-Type': TYPE[path.extname(f)] || 'application/octet-stream' });
    fs.createReadStream(f).pipe(r);
  }).listen(0);
  const base = `http://localhost:${server.address().port}/`;
  const launch = () => chromium.launch(process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH, args: ['--no-sandbox', '--no-zygote', '--single-process'] } : {});
  const errors = [];
  let browser = null;
  // a browser of its own for each case (the ctx returned closes it)
  const open = async (w, h, route) => {
    browser = await launch();
    const b = browser, ctx = await b.newContext({ viewport: { width: w, height: h } }), page = await ctx.newPage();
    ctx.close = () => b.close();
    await page.route(u => !u.href.startsWith(base), r => r.abort());      // the site's own files only
    page.on('pageerror', e => errors.push(`${w}px: ${e.message}`));
    await page.goto(base + '#/' + route);
    return [ctx, page];
  };
  try {
    /* side by side, desktop */
    const [ctx, page] = await open(1400, 900, '');
    await page.waitForFunction(() => window.LexSplit && window.LexSplit.focusFrame);
    await page.evaluate(r => window.LexSplit.open(r), ROUTE);
    await page.waitForSelector('.ws-pane:nth-of-type(2) iframe.on');
    const right = page.frameLocator('.ws-pane:nth-of-type(2) iframe.on');
    await right.locator('.lf-btn').first().waitFor({ timeout: 20000 });
    const before = await page.evaluate(() => [...document.querySelectorAll('.ws-pane')].map(p => Math.round(p.getBoundingClientRect().width)));
    check(before.length === 2 && before.every(w => w > 300 && w < 1100), `two sides before focus mode (${before})`);
    await right.locator('.lf-btn').first().click();
    await right.locator('.lf-bar').waitFor();
    await page.waitForTimeout(400);
    const on = await page.evaluate(() => {
      const p = document.querySelector('.ws-pane.fx'), f = p && p.querySelector('iframe.on'), r = f && f.getBoundingClientRect();
      const vis = el => !!el && getComputedStyle(el).visibility !== 'hidden' && getComputedStyle(el).display !== 'none';
      return { body: document.body.classList.contains('ws-fx'), r: r && [r.left, r.top, r.width, r.height].map(Math.round), w: innerWidth, h: innerHeight,
        bar: vis(p && p.querySelector('.ws-bar')), other: vis(document.querySelector('.ws-pane:not(.fx)')), top: vis(document.querySelector('body > .topbar')),
        fs: !!document.fullscreenElement };
    });
    check(on.body && on.r && on.r[0] === 0 && on.r[1] === 0 && on.r[2] === on.w && on.r[3] === on.h, `focus mode fills the window (${on.r} of ${on.w}×${on.h})`);
    check(!on.bar && !on.other && !on.top, 'the tab bar, the other side and the site header are hidden');
    console.log(`     full screen: ${on.fs ? 'yes' : 'not granted by this browser'}`);
    const notes = await right.locator('.lf-notes').isVisible();
    check(notes, 'the notes panel opens beside the text at full width');
    await right.locator('.lf-x').click();
    await page.waitForTimeout(400);
    const off = await page.evaluate(() => ({ fx: document.body.classList.contains('ws-fx') || !!document.querySelector('.ws-pane.fx'), panes: [...document.querySelectorAll('.ws-pane')].map(p => Math.round(p.getBoundingClientRect().width)), fs: !!document.fullscreenElement, ws: document.body.classList.contains('ws-on') }));
    check(!off.fx && off.ws && off.panes.join() === before.join(), `× brings both sides back as they were (${off.panes})`);
    check(!off.fs, 'leaving focus mode leaves full screen');
    check(!(await right.locator('.lf-bar').count()), 'focus mode is off in the side');
    // the browser's own way out of full screen leaves focus mode too
    await right.locator('.lf-btn').first().click();
    await right.locator('.lf-bar').waitFor();
    if (on.fs) await page.waitForFunction(() => !!document.fullscreenElement, null, { timeout: 5000 });   // full screen comes a moment after the click
    if (on.fs) {
      await page.evaluate(() => document.exitFullscreen());
      await page.waitForTimeout(500);
      check(!(await right.locator('.lf-bar').count()) && !(await page.evaluate(() => document.body.classList.contains('ws-fx'))), 'leaving full screen leaves focus mode and brings the sides back');
    } else {
      await right.locator('.lf-x').click();
      console.log('     (full screen not granted here: the browser-exit check is skipped)');
    }
    if (on.fs) {
      // left again at once, before the browser has gone full screen: it must not stay in full screen
      await page.waitForTimeout(400);
      const f = page.frames().find(x => /embed=1#\/corner\/constitution/.test(x.url()));
      await right.locator('.lf-btn').first().click();
      await f.evaluate(() => window.LexFocus.exit());
      await page.waitForTimeout(1000);
      check(!(await page.evaluate(() => !!document.fullscreenElement || document.body.classList.contains('ws-fx'))), 'leaving at once does not leave the browser in full screen');
      // the page in the side is replaced while in focus mode: the sides come back
      await right.locator('.lf-btn').first().click();
      await right.locator('.lf-bar').waitFor();
      await f.evaluate(() => location.reload());
      await right.locator('.lf-btn').first().waitFor({ timeout: 20000 });
      await page.waitForTimeout(500);
      check(!(await page.evaluate(() => !!document.fullscreenElement || document.body.classList.contains('ws-fx'))), 'a page replaced while in focus mode brings the sides back');
    }
    await ctx.close();

    /* a page on its own: desktop, then phone */
    for (const [w, h] of [[1400, 900], [390, 844]]) {
      const [c2, p2] = await open(w, h, ROUTE);
      await p2.locator('.lf-btn').first().waitFor({ timeout: 20000 });
      await p2.locator('.lf-btn').first().click();
      await p2.locator('.lf-bar').waitFor();
      const s = await p2.evaluate(() => ({ on: document.body.classList.contains('lf-on'), fs: !!document.fullscreenElement, hdr: getComputedStyle(document.querySelector('body > .topbar')).display }));
      check(s.on && !s.fs && s.hdr === 'none', `${w}px wide, not side by side: focus mode as before (no full screen)`);
      await p2.locator('.lf-x').click();
      check(!(await p2.evaluate(() => document.body.classList.contains('lf-on'))), `${w}px wide: × leaves focus mode`);
      await c2.close();
    }
  } catch (e) { console.error(e); failed++; }
  check(!errors.length, 'no script errors' + (errors.length ? ': ' + errors.join(' | ') : ''));
  if (browser) await browser.close().catch(() => {});
  server.close();
  if (failed) { console.error(failed + ' failed'); process.exit(1); }
  console.log('all focus mode checks passed');
})();
