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
