// Visits the live site (or a local preview) page by page and reports what a script can see is wrong, with no model use:
// sideways scrolling on a phone (with the element causing it), script errors, failed requests, and broken-looking text.
// It starts from every page in the menu and follows links, a few of each kind of page.
//
//   node scripts/site_sweep.cjs [--base URL] [--per 4] [--depth 2] [--text DIR] [--width 375]
//
// --text DIR also saves the visible text of each page (first 2,500 characters), the input for the text-spotter agent
// (.claude/agents/text-spotter.md). Exit code 1 when something was found. Needs Playwright.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const arg = (name, or) => { const i = process.argv.indexOf('--' + name); return i > 0 ? process.argv[i + 1] : or; };
const BASE = arg('base', 'https://lexconstitutio.com/'), PER = +arg('per', 4), DEPTH = +arg('depth', 2), WIDTH = +arg('width', 375), TEXT = arg('text', '');
global.window = {};
require(path.join(__dirname, '../docs/site-menu.js'));
// words that legal text uses are left out on purpose ("no such law", "an undefined term"): only what code would print
const BROKEN = /\ba undefined\b|\bundefined (decision|case|court)\b|\bNaN\b|\[object Object\]|Invalid Date|\uFFFD|â€|Ã©|&(amp|quot|nbsp|#\d+);/;
const shape = h => h.split('?')[0].replace(/\/[^/]*\d[^/]*/g, '/N').replace(/(#\/(judge|author|topic|journal|justice|advocate|state|doctrines?)\/).*/, '$1X');

(async () => {
  const proxy = process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY, bypass: 'localhost,127.0.0.1' } : undefined;
  const browser = await chromium.launch({ proxy });
  const links = new Map(), seen = new Set(), found = [];
  let count = 0, saved = 0;
  if (TEXT) fs.mkdirSync(TEXT, { recursive: true });
  const visit = async list => {
    let next = 0;
    await Promise.all([1, 2, 3, 4].map(async () => {
      const page = await (await browser.newContext({ viewport: { width: WIDTH, height: 800 } })).newPage();
      let errors = [];
      page.on('pageerror', e => errors.push('script error: ' + e.message));
      page.on('response', r => r.status() >= 400 && errors.push(r.status() + ' ' + r.url()));
      await page.goto(BASE, { waitUntil: 'load', timeout: 60000 });
      while (next < list.length) {
        const hash = list[next++];
        errors = [];
        try {
          await page.evaluate(h => { location.hash = h.slice(1); }, hash);
          await page.waitForTimeout(600);
          await page.waitForLoadState('networkidle', { timeout: 12000 }).catch(() => {});
          await page.waitForTimeout(700);
          const r = await page.evaluate(() => {
            const main = document.querySelector('main') || document.body, W = document.documentElement.clientWidth;
            const over = document.documentElement.scrollWidth - W, wide = [];
            if (over > 1) for (const el of document.querySelectorAll('body *')) {
              const box = el.getBoundingClientRect();
              if (box.right <= W + 2 || !box.width || el.parentElement.getBoundingClientRect().right > W + 2) continue;
              let up = el, clipped = false;
              while ((up = up.parentElement) && up !== document.body) if (/auto|scroll|hidden/.test(getComputedStyle(up).overflowX)) clipped = true;
              if (!clipped && wide.length < 3) wide.push(`${el.tagName.toLowerCase()}.${el.className} to ${Math.round(box.right)}px`);
            }
            return { text: main.innerText, over, wide, links: [...main.querySelectorAll('a[href^="#/"]')].map(a => a.getAttribute('href')) };
          });
          count++;
          r.links.forEach(h => { const s = shape(h); if (!links.has(s)) links.set(s, new Set()); links.get(s).add(h); });
          if (TEXT) fs.writeFileSync(path.join(TEXT, String(saved++).padStart(4, '0') + '.txt'), hash + '\n\n' + r.text.slice(0, 2500));
          const bad = BROKEN.exec(r.text);
          const problems = [];
          if (r.over > 1) problems.push(`scrolls sideways by ${r.over}px ${r.wide.join('; ')}`);
          if (bad) problems.push('broken text: ' + r.text.slice(Math.max(0, bad.index - 40), bad.index + 60).replace(/\s+/g, ' '));
          problems.push(...[...new Set(errors)].slice(0, 3));
          if (r.text.length < 60) problems.push('page is nearly empty');
          if (problems.length) found.push([hash, problems]);
        } catch (e) {
          found.push([hash, ['could not be checked: ' + e.message.slice(0, 120)]]);
        }
      }
      await page.context().close();
    }));
  };
  const top = window.LexMenu.all().map(x => x.page[1]);
  top.forEach(h => seen.add(h));
  await visit(top);
  for (let d = 0; d < DEPTH; d++) {
    const more = [];
    for (const [s, set] of links) {
      let have = [...seen].filter(h => shape(h) === s).length;
      const all = [...set], step = Math.max(1, Math.floor(all.length / PER));
      for (let i = 0; i < all.length && have < PER; i += step) if (!seen.has(all[i])) { seen.add(all[i]); more.push(all[i]); have++; }
    }
    await visit(more);
  }
  await browser.close();
  for (const [hash, problems] of found) console.log(hash + '\n  ' + problems.join('\n  '));
  console.log(`${count} pages checked at ${WIDTH}px, ${found.length} with something to look at`);
  process.exit(found.length ? 1 : 0);
})();
