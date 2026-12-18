// Oral argument tab (docs/app-argument.js): the session view built from a parsed made-up transcript
// (tests/test_argument_analysis.py's fixture, parsed by scripts/build_argument_analysis.py). Run: node tests/argument.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
global.document = { querySelector: () => null, createElement: () => ({ dataset: {} }), head: { appendChild() {} } };
const esc = s => String(s).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
global.window = { LexCore: { app: {}, esc, fmt: n => Number(n).toLocaleString('en-US'), loadData() {}, loadScriptOnce() {}, fmtDate: d => d, hashFor: () => '#/' } };
require('../docs/app-argument.js');
const { session, render, who, clock, minutes } = window.LexArgument._test;

const root = path.join(__dirname, '..');
const py = `import sys,json; sys.path.insert(0,'.'); sys.path.insert(0,'scripts')
import scripts.build_argument_analysis as b
from tests.test_argument_analysis import RAW
b.MIN_WORDS=0
s=b.parse(RAW); s['f']='https://www.supremecourt.gov/oral_arguments/argument_transcripts/2024/99-123_abcd.pdf'
print(json.dumps(s))`;
const s = JSON.parse(execFileSync('python3', ['-c', py], { cwd: root }).toString());

assert.equal(who('CJ:ROBERTS'), 'Chief Justice Roberts');
assert.equal(who("J:O'CONNOR"), "Justice O'Connor");
assert.equal(who('A:John McRae'), 'John McRae');
assert.equal(clock('13:05'), '1:05 p.m.');
assert.equal(minutes(s), 58);

const html = session(s, { t: '2024', d: '99-123' }, 0);
assert.match(html, /about 58 minutes/);
assert.match(html, /oral_arguments\/audio\/2024\/99-123/);
assert.match(html, /99-123_abcd\.pdf#page=4/);                       // turns link to their PDF page
assert.match(html, /<td>Jane Q\. Doe<\/td><td>Petitioner<\/td><td>Argument<\/td>/);
assert.match(html, /<td>John McRae<\/td><td>Respondent<\/td>/);
assert.match(html, /Justice Kagan/);
assert.match(html, /Chief Justice Roberts spoke only to call the case or thank counsel/);
assert.doesNotMatch(html, /statute|history|clause/i);                 // no transcript words
// tags balance
for (const tag of ['table', 'tr', 'td', 'section', 'details', 'ol', 'li', 'select']) {
  const open = (html.match(new RegExp(`<${tag}[\\s>]`, 'g')) || []).length, close = (html.match(new RegExp(`</${tag}>`, 'g')) || []).length;
  assert.equal(open, close, tag);
}
console.log('argument tab ok');

// the Term page
const terms = { '2024': { n: 2, j: { ROBERTS: [2, 900, 30, 10, 2, 1], KAGAN: [2, 1500, 40, 22, 5, 0], THOMAS: [1, 80, 2, 1, 0, 0] }, adv: [['Jane Q. Doe', 2]] },
  '2023': { n: 1, j: { KAGAN: [1, 700, 20, 9, 1, 0] }, adv: [] }, _adv: [['Jane Q. Doe', 3, '2023', '2024']] };
let ev = null;
window.LexCore.app.innerHTML = '';
global.document.getElementById = () => ({ addEventListener: (t, f) => { ev = f; } });
window.LexCore.scotusTabs = () => '';
render(terms, new URLSearchParams('term=2024'));
const page = window.LexCore.app.innerHTML;
assert.match(page, /<option selected>2024<\/option>/);
assert.match(page, /Chief Justice Roberts<\/td><td>2 of 2<\/td><td>450<\/td>/);   // the Chief first, words per argument spoken in
assert.match(page, /Justice Thomas<\/td><td>1 of 2<\/td>/);
assert.match(page, /2023–2024/);
assert.ok(ev);
console.log('argument page ok');
