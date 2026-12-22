// State session laws (docs/app-state-laws.js): the JavaScript parser reads data/state_laws/rules.json the same way
// as scripts/state_session_laws.py, checked on real history lines from each state (tests/fixtures/state_law_lines.json,
// written by the Python parser), plus links in a history line and the law and state pages. Run: node tests/state-laws.cjs
const assert = require('node:assert/strict');
const fs = require('fs'), path = require('path');
const els = {};
global.document = { getElementById: id => els[id] || (els[id] = { id, innerHTML: '', isConnected: true, hidden: true }), body: { appendChild() {} }, title: '' };
const app = { innerHTML: '', querySelector: () => ({ addEventListener() {}, y: { addEventListener() {} } }) };
global.location = { hash: '', hostname: 'lexconstitutio.com' };
global.window = global;
window.LexCore = { app };
require('../docs/app-state-laws.js');
const L = window.LexStateLaws;
const R = JSON.parse(fs.readFileSync(path.join(__dirname, '../data/state_laws/rules.json'), 'utf8'));
L.compile(R);
window.USC_STATE_LAW_RULES = R;

// the same laws as the Python parser, on every fixture line
const F = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures/state_law_lines.json'), 'utf8'));
let n = 0;
for (const x of F) { assert.deepEqual(L.parse(x.st, x.text), x.want, `${x.st}: ${x.text}`); n += x.want.length; }
assert.ok(F.length > 300 && n > 500, `${F.length} lines, ${n} laws`);

// hand-checked lines
const P = (st, t) => L.parse(st, t).map(x => [x[0], x[1], x[3]]);
assert.deepEqual(P('il', '(Source: P.A. 102-982, eff. 7-1-23; 103-605, eff. 7-1-24.)'), [['pa-102-982', 'P.A. 102-982', 'a'], ['pa-103-605', 'P.A. 103-605', 'a']]);
assert.deepEqual(P('tx', 'Added by Acts 2023, 88th Leg., R.S., Ch. 765 (H.B. 4504), Sec. 1.001, eff. January 1, 2025.'), [['88-ch765', 'Acts 2023, 88th Leg., R.S., ch. 765', 'e']]);
assert.deepEqual(P('ks', 'History: L. 1947, ch. 103, § 2; Repealed, L. 1975, ch. 47, § 1; July 1'), [['1947-ch103', 'L. 1947, ch. 103', 'e'], ['1975-ch47', 'L. 1975, ch. 47', 'r']]);
assert.deepEqual(P('me', 'PL 1989, c. 536, §§1, 2 (NEW). PL 2017, c. 407, Pt. A, §113 (AMD).'), [['pl-1989-c536', 'PL 1989, c. 536', 'e'], ['pl-2017-c407', 'PL 2017, c. 407', 'a']]);
assert.deepEqual(P('nv', 'Added to NRS by 1975, 1345'), []);

// links in a history line, never inside an existing link
assert.equal(L.linkHist('ks', 'History: L. 1947, ch. 103, § 2; <a href="x">L. 1950, ch. 1</a>'),
  'History: <a class="act-ref" href="#/state-law/ks/1947-ch103" title="L. 1947, ch. 103: the sections it changed">L. 1947, ch. 103</a>, § 2; <a href="x">L. 1950, ch. 1</a>');

(async () => {
  const tick = () => new Promise(r => setTimeout(r, 0));
  // the line under a section's heading
  const line = { innerHTML: '', hidden: true, isConnected: true };
  L.mountSection(line, 'ks', 'ks10', '10-103a', { src: 'History: L. 1947, ch. 103, § 2; L. 1975, ch. 47, § 1; July 1' }, '.0.1');
  for (let i = 0; i < 4; i++) await tick();
  assert.equal(line.hidden, false);
  assert.match(line.innerHTML, /^(?:<span>)?Enacted by <a href="#\/state-law\/ks\/1947-ch103">L\. 1947, ch\. 103<\/a>, amended by 1 later law(?:<\/span>)?$/);
  // a law page and a state's list
  window.USC_STATES = { ks: { name: 'Kansas Statutes Annotated', short: 'Kan. Stat. Ann.', titles: [{ t: 'ks10', num: '10', h: 'Bonds and Warrants' }] } };
  const b = L._test.fnv('1947-ch103') % 64;
  window.USC_STATE_LAWS = { [`ks/${b}`]: { '1947-ch103': { id: '1947-ch103', l: 'L. 1947, ch. 103', y: 1947, s: [['ks10', '10-103a', 'e'], ['ks10', '10-104', 'a']], nm: ['Bond Act'] } } };
  window.USC_STATE_LAWS_INDEX = { ks: { nb: 64, n: 10, parsed: 9, laws: [['1947-ch103', 'L. 1947, ch. 103', 1947, 2, 'Bond Act'], ['1975-ch47', 'L. 1975, ch. 47', 1975, 1]] } };
  L.view(['state-law', 'ks', '1947-ch103'], new URLSearchParams());
  for (let i = 0; i < 4; i++) await tick();
  assert.match(app.innerHTML, /<h1>L\. 1947, ch\. 103<\/h1>/);
  assert.match(app.innerHTML, /Enacted the <b>Bond Act<\/b>/);
  assert.match(app.innerHTML, /<h2>Enacted or added <small>1<\/small><\/h2>.*href="#\/code\/ks10\/10-103a"><b>Kan\. Stat\. Ann\. 10 § 10-103a<\/b>/s);
  assert.match(app.innerHTML, /<h2>Amended <small>1<\/small>/);
  L.view(['state-laws', 'ks'], new URLSearchParams());
  for (let i = 0; i < 4; i++) await tick();
  assert.match(app.innerHTML, /<h2>1975 <small>1<\/small>/);
  assert.match(app.innerHTML, /the history lines of 9 of the 10 sections read/);
  console.log(`state-laws: all checks passed (${F.length} lines, ${n} laws)`);
})().catch(e => { console.error(e); process.exit(1); });
