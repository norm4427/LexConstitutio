// State decisions citing a Supreme Court case (docs/app-citator.js, site-data/sts from scripts/build_state_sc_cites.py).
// Run: node tests/state-sc-cites.cjs
const assert = require('node:assert/strict'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..'), read = f => (0, eval)(fs.readFileSync(path.join(ROOT, f), 'utf8'));
global.window = global;
read('docs/app-citator.js');
const { stateRows } = window.LexCitator._test;
const files = fs.readdirSync(path.join(ROOT, 'site-data/sts'));
let n = 0;
for (const f of files.filter((f, i) => f.startsWith('n') && i % 7 === 0)) {
  const y = f.slice(1, -3); window.STS_N = {}; window.STS = {}; read('site-data/sts/' + f);
  for (const [id, k] of Object.entries(window.STS_N)) {
    if (!window.STS[id]) read(`site-data/sts/${y}-${[...id].reduce((a, x) => a + x.charCodeAt(0), 0) % 8}.js`);
    const X = window.STS[id];                       // the page finds every case in the part it computes, and the counts agree
    assert.equal(X[0], k); assert.equal(Object.values(X[1]).reduce((a, v) => a + v[0], 0), k);
    for (const v of Object.values(X[1])) assert.equal(Object.values(v[1]).reduce((a, b) => a + b, 0), v[0]);
    n++;
  }
}
const X = [3, { Ohio: [2, {}, [['oh', 1990, 1, 'State v. Smith', '', 5], ['oh', 2001, 2, 'State v. Jones', '', 9]]], Iowa: [1, {}, [['ia', 1980, 3, 'State v. Smith', '', 7]]] }];
assert.deepEqual(stateRows(X, { sort: 'depth' }).map(r => r[2]), [2, 3, 1]);
assert.deepEqual(stateRows(X, { sort: 'old', q: 'smith' }).map(r => r[2]), [3, 1]);
assert.deepEqual(stateRows(X, { sort: 'date', court: 'Ohio', from: 1995 }).map(r => r[2]), [2]);
console.log(`state decisions citing Supreme Court cases: ok; ${n} cases read`);
