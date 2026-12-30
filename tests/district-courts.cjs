// District courts (docs/app-district.js): clause names, the printed-reporter test, the label on a decision's authority and the appeals list.
// Run: node tests/district-courts.cjs
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s);
global.window = { LexCore: { app: {}, esc, fmt: String, hashFor: x => '#/' + x, loadData: () => Promise.resolve({}), loadScriptOnce: () => Promise.resolve(), courtSwitch: () => '', fmtDate: esc } };
require('../docs/app-district.js');
const { clause, printed, bench, authority, appeals, review, noOf } = window.LexDistrict._test;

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
// the Supreme Court's review, of this court's judgment or of the appeals court's
assert.match(review({ su: [['2012/12-96', 'Shelby County v. Holder', '570 U.S. 529', '2013-06-25', 'reversed', 'u']] }), /#\/case\/2012\/12-96"[\s\S]*Reversed\.<\/b> The Court reviewed the D\.C\. Circuit/);
assert.match(review({ su: [['ruling/o8986115', 'Coit v. Green', '404 U.S. 997', '1971-12-20', 'affirmed', 'h']] }), /#\/ruling\/o8986115"[\s\S]*this court’s judgment directly/);
assert.equal(review({}), '');
// both directions agree: every decision the Supreme Court pages link to lists that case in the district index
const fs = require('node:fs'), path = require('node:path'), root = path.join(__dirname, '..');
const read = f => { const w = {}; new Function('window', fs.readFileSync(path.join(root, f), 'utf8'))(w); return w; };
const T = read('docs/data/sc-district.js').SC_DISTRICT, back = new Set();
for (const f of fs.readdirSync(path.join(root, 'site-data/district')).filter(f => /^[a-z]+-\d+\.js$/.test(f))) {
  const s = fs.readFileSync(path.join(root, 'site-data/district', f), 'utf8');
  for (const id of Object.keys(T)) if (s.includes(`"su":[["${id}"`) || s.includes(`["${id}",`)) back.add(id);
}
assert.ok(Object.keys(T).length >= 100);
assert.deepEqual(Object.keys(T).filter(id => !back.has(id)), []);
// the Supreme Court pages name each court by its own abbreviation
const circuits = fs.readFileSync(path.join(root, 'docs/app-circuits.js'), 'utf8'), courts = read('docs/data/district-courts.js').DISTRICT_COURTS.courts;
for (const [k, c] of Object.entries(courts)) assert.ok(circuits.includes(`${k}: '${c.bb}'`), k);
console.log('ok');
