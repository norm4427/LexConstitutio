// Isolated CFR history view in Chromium with synthetic responses. No live API or R2 traffic.
// Run from the root with the same Playwright setup as tests/page-size.cjs.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const path = require('node:path');
const script = path.join(__dirname, '../docs/app-cfr-history.js');
const failures = [];
function check(name, ok) {
  if (!ok) failures.push(name);
  console.log(ok ? 'ok' : 'failed', name);
}
(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', r => r.fulfill({ contentType: 'text/html', body: '<main></main>' }));
    const setup = async (scenario = '') => {
      await page.goto('http://localhost/?' + scenario + '#/code/cfr/40/50/history');
      await page.evaluate(scenario => {
        window.LexCore = { app: document.querySelector('main'), fmt: String, esc(x) {
          const el = document.createElement('span');
          el.textContent = x;
          return el.innerHTML.replace(/"/g, '&quot;');
        } };
        window.CFR_A = { '40/50': {
          ed: [['2001', '2001-07-01', [1, 2], 0], ['2002', '2002-07-01', [2], 1]],
          v: [[[0, 1], []], [[0], []]],
          s: [['50.1', 'First', ['Kept']], ['50.2', 'Second', ['Earlier <rule> & words']]]
        } };
        const json = data => new Response(JSON.stringify(data));
        window.fetch = async url => {
          if (url.endsWith('titles.json')) {
            if (scenario === 'offline') throw new Error('unavailable');
            return json({ titles: [{ number: 40, up_to_date_as_of: '2021-04-01' }] });
          }
          if (url.includes('/versions/')) {
            const dates = scenario === 'future' ? ['2099-01-01'] : ['2020-03-02', '2021-04-10', '2099-01-01'];
            return json(scenario === 'empty' ? {} : { content_versions: dates.map(amendment_date =>
              ({ amendment_date, identifier: '50.1', substantive: true })) });
          }
          const date = url.split('/full/')[1].split('/')[0];
          if (date === '2019-06-01') await new Promise(resolve => { window.release = resolve; });
          if (date === '2019-08-01') return new Response('<unrecognized/>');
          return new Response(`<DIV8 TYPE="SECTION" N="50.1"><HEAD>First</HEAD><P>Version ${date}</P></DIV8>`);
        };
      }, scenario);
      await page.addScriptTag({ path: script });
      await page.evaluate(() => {
        window.LexCFRMore.history('40', '50', new URLSearchParams(), () => '', async () =>
          ({ p: { '50': [] }, y: { 2001: [[1, '50', [[50, 50]], '2001-07-01']] } }));
        window.compare = (a, b, s = '') => {
          const form = document.querySelector('#cfrh-form');
          for (const [name, value] of Object.entries({ a, b, s })) form.elements[name].value = value;
          form.dispatchEvent(new Event('submit', { cancelable: true }));
        };
      });
      await page.waitForFunction(() => !document.querySelector('#cfrh-changes').textContent.includes('Asking'));
    };
    await setup();
    const diff = page.locator('#cfrh-diff');
    const row = page.locator('#cfrh-changes li');
    const run = async (...args) => {
      await page.evaluate(args => window.compare(...args), args);
      await page.waitForFunction(() => !/Loading|Fetching/.test(document.querySelector('#cfrh-diff').textContent));
    };
    check('future change has no substitute snapshot', !await row.nth(0).locator('a[href*="/on/"]').count());
    check('change beyond title currency has no wrong date pair', !await row.nth(1).locator('[data-cmp]').count());
    check('available change retains exact date pair', (await row.nth(2).locator('[data-cmp]').getAttribute('href')).includes('a=2020-03-01&b=2020-03-02'));
    await run('2001-07-01', '2002-07-01');
    check('both earlier volumes and later volume linked', await diff.locator('a[href*="govinfo.gov"]').count() === 3);
    check('deleted paragraph displayed as escaped text', await diff.locator('del').textContent({timeout: 300}).catch(() => '') === 'Earlier <rule> & words');
    await run('2001-07-01', '2002-07-01', '50.999');
    check('absent in both editions is inconclusive', /Neither version/.test(await diff.textContent()));
    await run('2001-07-01', '2019-07-01', '50.1');
    check('mixed comparison links to dated eCFR source', await diff.locator('a[href*="/on/2019-07-01/"]').count() === 1);
    await run('2019-07-01', '2019-08-01');
    check('unrecognized XML is not a deletion', /expected sections/.test(await diff.textContent()) && !await diff.locator('.cfrh-removed').count());
    await page.evaluate(() => window.compare('2019-06-01', '2019-07-01'));
    await page.waitForFunction(() => !!window.release);
    await run('2019-10-01', '2019-11-01');
    await page.evaluate(() => new Promise(resolve => { window.release(); requestAnimationFrame(() => requestAnimationFrame(resolve)); }));
    check('latest comparison survives slow previous request', (await diff.textContent()).includes('2019-10-01'));
    check('each eCFR date has a source link', await diff.locator('a[href*="/on/"]').count() === 2);
    const history = page.locator('#cfrh-changes');
    await setup('offline');
    check('unavailable title currency is explicit', /update date .* unavailable/.test(await history.textContent()));
    await setup('future');
    check('future-only history has no last effective date', !(await history.textContent()).includes('most recently effective'));
    await setup('empty');
    check('missing version list is not a clean history', (await history.textContent()).includes('no usable change history'));
    assert.deepEqual(errors, []);
    assert.deepEqual(failures, []);
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
