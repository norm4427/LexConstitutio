// District courts (docs/app-district.js): clause names, the printed-reporter test, the label on a decision's authority and the appeals list.
// Run: node tests/district-courts.cjs
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s);
global.window = { LexCore: { app: {}, esc, fmt: String, hashFor: x => '#/' + x, loadData: () => Promise.resolve({}), loadScriptOnce: () => Promise.resolve(), courtSwitch: () => '', fmtDate: esc } };
require('../docs/app-district.js');
const { clause, printed, bench, authority, appeals, noOf } = window.LexDistrict._test;

assert.equal(clause('am5'), 'Fifth Amendment');
assert.equal(clause('am14s1'), 'Fourteenth Amendment, § 1');
assert.equal(clause('a1s8c3'), 'Art. I, § 8, cl. 3');
assert.equal(clause('a6c2'), 'Supremacy Clause');
assert.ok(printed({ c: '408 F. Supp. 321' }));
assert.ok(printed({ c: '12 F.R.D. 4' }));
assert.ok(!printed({ c: '' }));
assert.equal(noOf('1:17-cv-02770'), 'No. 1:17-cv-02770');
assert.equal(noOf('Civ. A. 74-1852'), 'Civ. A. 74-1852');
assert.equal(bench({ j: 'McGowan, Tamm and Robinson' }), 'Judges');
assert.equal(bench({ j: 'Royce C. Lamberth' }), 'Judge');
// every decision is labelled as not binding; one with no appeal found says so
for (const w of ['', 'm', '3']) assert.match(authority({ w, c: '' }), /not binding on other judges/);
assert.match(authority({ w: '3', c: '1 F. Supp. 2' }), /straight to the Supreme Court/);
assert.match(authority({ c: '1 F. Supp. 2' }), /has not found a D\.C\. Circuit decision/);
const ap = ['1', '2019-01-04', 'Doe v. Roe', '900 F.3d 1', 'reversed', 'n', 1, '2019', 'Published'];
assert.doesNotMatch(authority({ c: '1 F. Supp. 2', ap: [ap] }), /has not found/);
assert.match(appeals({ ap: [ap] }), /#\/circuit\/cadc\/2019\/1"[\s\S]*Reversed\.<\/b> Same case, by its number/);
assert.match(appeals({ ap: [[...ap.slice(0, 4), '', 'c', 0, '2019', '']] }), /courtlistener\.com[\s\S]*The opinion cites this decision/);
assert.equal(appeals({}), '');
console.log('ok');
