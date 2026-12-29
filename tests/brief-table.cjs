// A possible short cite must not become an unverified entry in the export.
const assert = require('node:assert/strict');
global.window = { addEventListener() {} };
global.document = {};
global.location = { origin: 'https://example.org', pathname: '/' };
require('../docs/data/caseindex.js');
require('../docs/app-research.js');
const read = window.LexResearch.extract;
const roe = '410 U.S. 113';
const test = [
  ['410 U.S. at 153', [], 1],
  ['410 U.S. at 153. 410 U.S. 113.', [1], 1],
  ['410 U.S. 113. 410 U.S. at 153.', [2], 0],
  ['410 U.S. 113. 410 U. S., at 153.', [2], 0],
  ['410 U.S. 113. 410 U.S. at 180.', [1], 1],
  ['410 U.S. 113. 410 U.S. at 179.', [1], 1],
  ['410 U.S. 113. 410 U.S. 179. 410 U.S. at 153.', [2, 1], 0],
  ['591 U.S. 894. 591 U.S. at 900.', [2], 0]
];
let passed = 0;
for (const [text, counts, misses] of test) {
  const result = read(text);
  const ns = result.found.map(x => x.n);
  if (JSON.stringify(ns) === JSON.stringify(counts) && result.unmatched.length === misses) passed++;
  else console.log(text, ns, result.unmatched.length);
}
console.log('Table of authorities:', passed, 'of', test.length);
assert.equal(passed, test.length);
assert.equal(read('591 U.S. 894').found[0].e[0], '2019/18-9526');
assert.equal(read(roe + '. 410 U.S. at 180.').found[0].e[2], roe);

// A case name may distinguish companion dockets. Bare citations must never
// pick the last one encountered. Keep the index's deliberate sp exclusions.
const groups = new Map();
for (const e of window.CASE_INDEX.n) {
  if (e[8]) continue;
  for (const code of new Set([e[2], e[7]])) {
    if (!/^\d+ (U\.S\.|S\. Ct\.) \d+$/.test(code)) continue;
    if (!groups.has(code)) groups.set(code, []);
    groups.get(code).push(e[0]);
  }
}
let shared = 0, singletons = 0;
for (const [code, ids] of groups) {
  if (ids.length === 1) {
    if (process.argv.includes('--audit')) {
      assert.deepEqual(read(code).found.map(x => x.e[0]), ids, code);
      singletons++;
    }
    continue;
  }
  const r = read(code);
  assert.equal(r.found.length, 0, code);
  assert.deepEqual(r.unmatched[0].cands.map(e => e[0]).sort(), ids.slice().sort(), code);
  shared++;
}
assert.ok(shared > 0);
assert.equal(read('Roe v. Wade, 410 U.S. 113. See 410 U.S. 113.').found[0].n, 2);
const named = read('Greer v. United States, 593 U.S. 503. See 593 U.S. 503.');
assert.deepEqual(named.found.map(x => x.e[0]), ['2020/19-8709']);
assert.equal(named.unmatched.length, 1);
assert.equal(read('600 U.S. 181. 600 U.S. at 192.').found.length, 0);
const fs = require('node:fs'), path = require('node:path');
const table = fs.readFileSync(path.join(__dirname, 'scotus-opinions-2018-25.tsv'), 'utf8');
let selected = 0, held = 0;
for (const line of table.trim().split(/\r?\n/).slice(1)) {
  const [, , , , code, , printed] = line.split('\t');
  const ids = groups.get(code), r = read(printed);
  assert.ok(ids?.length, code);
  if (ids.length > 1) {
    assert.equal(r.found.length, 0, code);
    assert.equal(r.unmatched[0].cands.length, ids.length, code);
    held++;
  } else {
    assert.deepEqual(r.found.map(x => x.e[0]), ids, code);
    selected++;
  }
}
console.log({ shared, selected, held });
if (singletons) console.log('Unique reporter keys checked:', singletons);
