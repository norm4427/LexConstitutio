// The "Connected" panel (docs/app-connected.js) and its data (docs/data/cx/, scripts/build_connected.py).
// Run: node tests/connected.cjs
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const D = path.join(__dirname, '../docs/data');
global.window = { LexCore: { esc: s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;'), fmt: String, loadData: () => Promise.resolve({}) } };
require('../docs/app-connected.js');
const { html, merge, shard, fileFor } = window.LexConnected._test;

// every record sits in the file the page asks for, and every internal link leads to a record that exists
const cases = new Set(), clauses = new Set(), get = f => { new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(window); };
for (const f of fs.readdirSync(D + '/case')) { get('case/' + f); Object.keys(window['CASE_S_' + f.slice(0, -3)]).forEach(k => cases.add(k)); }
['clause-xwalk.js', 'doctrines-index.js', 'splits.js', 'crs-legal.js', 'state-issues.js', 'rights.js'].forEach(get);
global.window.EXECUTIVE = {}; new Function('window', fs.readFileSync(path.join(__dirname, '../site-data/executive/index.js'), 'utf8'))(window);
const ok = {
  corner: x => x.startsWith('constitution?c=') && window.CLAUSE_XWALK.c[x.slice(15)],
  split: x => window.SPLITS.s.some(s => s.id === x), doctrines: x => window.DOCTRINES_INDEX.d.some(d => d[0] === x.split('?')[0]),
  library: x => window.CRS_LEGAL.reports.some(r => 'crs/' + r.id === x), states: x => window.STATE_ISSUES.issues[x],
  executive: x => exec.has(x.split('?')[0]), 'rights?q=': () => true };
const exec = new Set(window.EXECUTIVE.index.rows.map(r => r.id));
const docket = fs.readFileSync(D + '/docket.js', 'utf8');   // pending cases have no case file yet
const memo = new Map(); let n = 0;
for (const f of fs.readdirSync(D + '/cx')) {
  get('cx/' + f);
  const name = f.slice(0, -3);
  for (const [id, R] of Object.entries(window['CX_' + name.replace(/-/g, '_')])) {
    const kind = name.split('-')[0];
    assert.equal(fileFor(kind, id), name, id);
    if (kind === 'case') assert.ok(cases.has(id) || docket.includes('"' + id + '"'), id);
    for (const [k, rows] of Object.entries(R)) if (Array.isArray(rows)) for (const [href, label] of rows) {
      n++;
      assert.ok(label && !/undefined|null/.test(href), href);
      if (memo.has(href)) continue;
      const m = /^#\/(\w+)(?:\/|\?)(.+)$/.exec(href);
      assert.ok(m && (m[1] === 'rights' || ok[m[1]](m[2])), href);
      memo.set(href, 1);
    }
  }
}
assert.ok(n > 15000);
// Buckley v. Valeo, by the citation printed in the reports
assert.ok(window['CX_case_' + shard('1975/75-436')]['1975/75-436'].crs.length > 5);
// Title VI's first section reaches its clauses
assert.ok(window.CX_usc_42['42/1983'].clause.length > 3);

const row = i => ['#/library/crs/R' + i, 'Report ' + i, `R${i}, 2020; cites it 3 times`];
let h = html({ crs: [1, 2, 3, 4, 5].map(row), n_crs: 60, split: [['#/split/a', 'Q <b>', 'Unresolved']] }, ['split']);
assert.match(h, /Reports to Congress <small>60<\/small>/); assert.match(h, /1 more of the 60/); assert.doesNotMatch(h, /Circuit splits/);
assert.match(html({ split: [['#/split/a', 'Q <b>']] }), /Q &lt;b/);
assert.equal(html({}), '');
const M = merge([{ crs: [row(1), row(2)] }, { crs: [row(2)] }]);
assert.deepEqual(M.crs, [['#/library/crs/R2', 'Report 2', 'R2, 2020; cites 2 of its sections'], ['#/library/crs/R1', 'Report 1', 'R1, 2020']]);
console.log(`connected: ok (${n} links)`);
