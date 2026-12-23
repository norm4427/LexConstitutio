// Bills that did not become law (docs/app-failed-bills.js): the file a bill or law is in (same as
// scripts/build_failed_bills.py), links, the list filter, the list and bill pages and the act-page panel rendered into
// stand-in panes with stand-in data, and the pages staying hidden until the data is live. Run: node tests/failed-bills.cjs
const assert = require('node:assert/strict');
const els = {};
let loaded = [];
global.document = {
  getElementById: id => els[id] || (els[id] = { id, innerHTML: '', isConnected: true, querySelector: () => null }),
  body: { appendChild(s) { loaded.push(s.src); const f = global.__serve && global.__serve(s.src); setTimeout(() => (f ? s.onload() : s.onerror()), 0); } },
  title: '',
  createElement: () => ({}),
};
global.TextEncoder = require('node:util').TextEncoder;
const app = { innerHTML: '', querySelector: () => ({ addEventListener() {}, querySelectorAll: () => [] }) };
global.location = { hash: '#/bills', hostname: 'lexconstitutio.com' };
global.window = global;
global.FormData = class { get() { return ''; } };
const SUM = { v: 1, built: '2026-12-22', live: false, nb: 64, current: 119, stages: [], congress: [
  { c: 118, all: 16565, enacted: 274, failed: 16291, stage: [14185, 1418, 672, 3, 13] },
  { c: 119, all: 18113, enacted: 167, failed: 17946, stage: [15463, 1468, 810, 203, 2] }],
  pa: { Energy: 10, Health: 20 }, clause: { commerce: 5 }, names: { commerce: 'Commerce Clause' } };
window.LexCore = { app, fmtDate: d => d, codeTabs: () => '', loadData: () => Promise.resolve(window.LC_BILLS_SUM) };
require('../docs/app-failed-bills.js');
const F = window.LexFailedBills, T = F._test;
const tick = () => new Promise(r => setTimeout(r, 5));

(async () => {
  // the same file numbers as build_failed_bills.bucket (tests/test_failed_bills.py)
  const fnv = s => { let h = 0x811c9dc5; for (const b of Buffer.from(s)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; };
  assert.equal(T.bucketOf('118-hr-21'), fnv('118-hr-21') % 64);
  assert.equal(fnv('pl-92-318') % 256, 78);   // the act pages' own check value

  // links
  assert.equal(T.reportUrl('H. Rept. 108-749'), 'https://www.govinfo.gov/app/details/CRPT-108hrpt749');
  assert.equal(T.reportUrl('H. Rept. 115-123,Part 1'), 'https://www.govinfo.gov/app/details/CRPT-115hrpt123-pt1');
  assert.equal(T.reportUrl('S. Rept. 117-12'), 'https://www.govinfo.gov/app/details/CRPT-117srpt12');
  assert.equal(T.reportUrl('H. Rept. 103-1'), '');
  assert.equal(T.cgUrl(118, 'hjres', '11'), 'https://www.congress.gov/bill/118th-congress/house-joint-resolution/11');
  assert.equal(T.amdtUrl(117, 'hamdt', '23'), 'https://www.congress.gov/amendment/117th-congress/house-amendment/23');
  assert.equal(T.amdtUrl(117, 'suamdt', '2'), '');
  assert.equal(T.plText('pl-117-58'), 'Pub. L. 117–58');
  assert.equal(T.plUrl('pl-117-58'), 'https://www.govinfo.gov/link/plaw/117/public/58?link-type=html');
  assert.equal(T.years(118), '2023–2024');
  assert.equal(T.ended(118), '2025-01-03');
  assert.equal(T.listHref({ c: 118, pa: 'Energy', q: '' }), '#/bills?c=118&pa=Energy');

  // the filter
  const I = { pa: ['Energy', 'Health'], sj: ['Oil and gas', 'Russia'] };
  const row = ['hr-21', 'Strategic Production Response Act', 2, 0, '2023-01-09', 'McMorris Rodgers, Cathy [R-WA-5]', 40, ['commerce'], [0], ''];
  const f = (o) => Object.assign({ st: 0, pa: '', cl: '', sj: '', words: [] }, o);
  assert.ok(T.matches(row, I, f({})));
  assert.ok(T.matches(row, I, f({ st: 2, pa: 'Energy', cl: 'commerce', sj: 'oil and gas', words: ['strategic', 'h.r. 21'] })));
  assert.ok(T.matches(row, I, f({ words: ['rodgers'] })));
  assert.ok(!T.matches(row, I, f({ st: 3 })));
  assert.ok(!T.matches(row, I, f({ pa: 'Health' })));
  assert.ok(!T.matches(row, I, f({ sj: 'Russia' })));
  assert.ok(!T.matches(row, I, f({ hg: 1 })));                       // not named on a hearing's cover
  assert.ok(T.matches(row.slice(0, 9).concat(['h']), I, f({ hg: 1 })));
  assert.equal(T.hearUrl('CHRG-118hhrg51692'), 'https://www.govinfo.gov/app/details/CHRG-118hhrg51692');
  assert.equal(T.hearPdf('CHRG-118hhrg51692'), 'https://www.govinfo.gov/content/pkg/CHRG-118hhrg51692/pdf/CHRG-118hhrg51692.pdf');

  // hidden until live: the list, a bill page and the act panel
  window.LC_BILLS_SUM = SUM;
  F.view(['bills'], new URLSearchParams(''));
  await tick();
  assert.match(app.innerHTML, /not ready yet/);
  F.view(['bill', '118', 'hr', '21'], new URLSearchParams(''));
  await tick();
  assert.match(app.innerHTML, /not ready yet/);
  const panel = { innerHTML: '', isConnected: true };
  F.actPanel(panel, 'pl-118-5');
  await tick();
  assert.equal(panel.innerHTML, '');
  assert.equal(loaded.length, 0);

  // live: stand-in data files
  SUM.live = true;
  const rec = { id: '118-hr-21', c: 118, type: 'hr', n: '21', cite: 'H.R. 21', title: 'Strategic Production Response Act', short: '', official: 'To provide for a plan.',
    sponsor: 'Rep. McMorris Rodgers, Cathy [R-WA-5]', intro: '2023-01-09', cosp: 40, pa: 'Energy', subj: ['Oil and gas'], committees: ['House Energy and Commerce Committee'],
    stage: 2, latest: ['2023-01-30', 'Received in the Senate.'], actions: [['2023-01-09', 'Introduced in House'], ['2023-01-27', 'Passed/agreed to in House']], nact: 2,
    text: [['Introduced in House', '2023-01-09', '118hr21ih']], reports: ['H. Rept. 118-3'], cbo: [['2023-01-20', 'https://www.cbo.gov/publication/58900', 'As ordered reported']],
    amdt: [['hamdt', '18', 'An amendment to <strike> things', 'Rep. Levin', '2023-01-26', 'Failed by recorded vote']], summary: { d: '2023-01-27', v: 'Passed House', t: 'This bill limits drawdowns.' },
    rel: [[118, 'hr-2', 'Secure the Border Act', 'Related bill'], [118, 'hr-1', 'Lower Energy Costs Act', 'Related bill', 'pl-118-5']], clauses: ['commerce'], stmt: 'Article I, Section 8, Clause 3', flags: ['heard'],
    hear: { on: [['CHRG-118hhrg50001', 'LEGISLATIVE HEARING ON H.R. 21 <AND> OTHER BILLS', '2023-01-18', 'House Committee on Energy and Commerce, Subcommittee on Energy', 64]],
      in: [['CHRG-118shrg50002', 'ENERGY MARKETS', '2023-03-02', 'Senate Committee on Energy and Natural Resources', 120]], nin: 1 } };
  const id = '118-hr-21', b = T.bucketOf(id);
  global.__serve = src => {
    if (src.includes(`/rec/118/${b}.js`)) { window.LC_BILLS = { [`118/${b}`]: { [id]: rec } }; return true; }
    if (src.includes('/idx/118.js')) { window.LC_BILLS_IDX = { 118: { c: 118, pa: I.pa, sj: I.sj, rows: [row.slice(0, 9).concat(['h']), ['s-5', 'A Senate bill', 0, 1, '2023-02-01', 'Doe, Jane [D-NY]', 0, [], [], 'a']] } }; return true; }
    const lb = T.bucketOf('pl-118-5');
    if (src.includes(`/bylaw/${lb}.js`)) { window.LC_BILLS_BYLAW = { [lb]: { 'pl-118-5': [[118, 'hr-21', 'Strategic Production Response Act', 'Related bill', 2]] } }; return true; }
    return false;
  };

  location.hash = '#/bill/118/hr/21';
  F.view(['bill', '118', 'hr', '21'], new URLSearchParams(''));
  await tick(); await tick();
  const h = app.innerHTML;
  assert.match(h, /A proposal, not law/);
  assert.match(h, /died when the 118th Congress ended on 2025-01-03/);
  assert.match(h, /Passed one chamber/);
  assert.match(h, /href="#\/act\/pl-118-5">Pub\. L\. 118–5</);
  assert.match(h, /BILLS-118hr21ih/);
  assert.match(h, /CRPT-118hrpt3/);
  assert.match(h, /&lt;strike&gt;/);                         // escaped, never markup
  assert.match(h, /href="#\/bill\/118\/hr\/2"/);              // a related bill that did not pass links to its page
  assert.match(h, /#\/corner\/constitution\?c=commerce/);
  assert.match(h, /https:\/\/www.congress.gov\/bill\/118th-congress\/house-bill\/21/);
  assert.match(h, /Hearings on it <small>1/);
  assert.match(h, /CHRG-118hhrg50001/);
  assert.match(h, /&lt;AND&gt;/);                            // hearing titles are escaped too
  assert.match(h, /held 2023-01-18 · House Committee on Energy and Commerce, Subcommittee on Energy · 64 pages/);
  assert.match(h, /Mentioned in other hearings <small>1/);
  assert.match(h, /CHRG-118shrg50002\/pdf\/CHRG-118shrg50002\.pdf/);
  assert.doesNotMatch(h, /lists no committee step/);
  rec.flags = ['heard', 'stage-from-hearing']; rec.stage = 1;
  F.view(['bill', '118', 'hr', '21'], new URLSearchParams(''));
  await tick(); await tick();
  assert.match(app.innerHTML, /lists no committee step/);
  rec.flags = ['heard']; rec.stage = 2;

  location.hash = '#/bills?c=118';
  F.view(['bills'], new URLSearchParams('c=118'));
  await tick(); await tick();
  assert.match(app.innerHTML, /Bills that did not become law/);
  assert.match(app.innerHTML, /34,237 proposals/);
  assert.match(els['fb-results'].innerHTML, /2 bills/);
  assert.match(els['fb-results'].innerHTML, /Constitutional amendment/);
  assert.match(els['fb-results'].innerHTML, /href="#\/bill\/118\/hr\/21"/);
  assert.doesNotMatch(app.innerHTML, /Had a printed hearing/);      // no hearing data in this build: no filter, no column
  assert.match(els['fb-results'].innerHTML, /<span class="tag">Hearing<\/span>/);

  SUM.hsrc = 'https://www.govinfo.gov/sitemap/CHRG_sitemap_index.xml'; SUM.congress[0].heard = 1;
  F.view(['bills'], new URLSearchParams('c=118&hg=1'));
  await tick(); await tick();
  assert.match(app.innerHTML, /Had a printed hearing/);
  assert.match(app.innerHTML, /href="#\/bills\?c=118&amp;hg=1"|href="#\/bills\?c=118&hg=1"/);
  assert.match(els['fb-results'].innerHTML, /1 bill </);

  F.view(['bills'], new URLSearchParams('c=118&st=2'));
  await tick(); await tick();
  assert.match(els['fb-results'].innerHTML, /1 bill </);

  F.actPanel(panel, 'pl-118-5');
  await tick(); await tick();
  assert.match(panel.innerHTML, /Bills that did not pass/);
  assert.match(panel.innerHTML, /href="#\/bill\/118\/hr\/21"/);
  const none = { innerHTML: '', isConnected: true };
  F.actPanel(none, '1946-06-11-ch324');
  await tick();
  assert.equal(none.innerHTML, '');

  console.log('failed-bills: all checks passed');
})().catch(e => { console.error(e); process.exit(1); });
