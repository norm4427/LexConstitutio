// Oral argument (docs/app-argument.js): the case tab and the Term page, built from a parsed made-up transcript
// (tests/test_argument_analysis.py's fixture, parsed by scripts/build_argument_analysis.py). Run: node tests/argument.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const { execFileSync } = require('node:child_process');
const path = require('node:path');
global.document = { querySelector: () => null, createElement: () => ({ dataset: {} }), head: { appendChild() {} } };
const esc = s => String(s).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
global.window = { lcUrl: p => p, LexCore: { app: {}, esc, fmt: n => Number(n).toLocaleString('en-US'), loadData() {}, loadScriptOnce() {}, fmtDate: d => d, hashFor: () => '#/' } };
require('../docs/app-argument.js');
const { session, render, who, clock, minutes } = window.LexArgument._test;

const root = path.join(__dirname, '..');
const py = `import sys,json; sys.path.insert(0,'.'); sys.path.insert(0,'scripts')
import scripts.build_argument_analysis as b
from tests.test_argument_analysis import RAW
b.MIN_WORDS=0
s=b.parse(RAW); s['f']='https://www.supremecourt.gov/oral_arguments/argument_transcripts/2024/99-123_abcd.pdf'
s['x']='2024/99-123_abcd'
print(json.dumps(s))`;
const s = JSON.parse(execFileSync('python3', ['-c', py], { cwd: root }).toString());
const TX = s._tx; delete s._tx;

assert.equal(who('CJ:ROBERTS'), 'Chief Justice Roberts');
assert.equal(who("J:O'CONNOR"), "Justice O'Connor");
assert.equal(who('A:John McRae'), 'John McRae');
assert.equal(clock('13:05'), '1:05 p.m.');
assert.equal(minutes(s), 58);

const html = session(s, { t: '2024', d: '99-123' }, 0);
assert.match(html, /about 58 minutes/);
assert.match(html, /oral_arguments\/audio\/2024\/99-123/);
assert.match(html, /99-123_abcd\.pdf#page=4/);                       // turns link to their PDF page
assert.match(html, /<td><a href=\"#\/advocate\/jane-q-doe\">Jane Q\. Doe<\/a><\/td><td>Petitioner<\/td><td>Argument<\/td>/);
assert.match(html, /<td><a href=\"#\/advocate\/john-mcrae\">John McRae<\/a><\/td><td>Respondent<\/td>/);
assert.match(html, /Justice Kagan/);
assert.match(html, /Chief Justice Roberts spoke only to call the case or thank counsel/);
assert.doesNotMatch(html, /statute plainly/);                        // text comes from its own file, after the counts
assert.match(html, /class="arg-q"/);
assert.match(html, /First questions/);
assert.match(html, /<div class="arg-first" data-i="2"><b>Justice Kagan<\/b> to Jane Q\. Doe/);   // first non-procedural bench turn
assert.match(html, /<div class="arg-first" data-i="8"><b>Justice Kagan<\/b> to John McRae/);
assert.match(html, /Cases named at argument[\s\S]*Smith v\. Jones/);
assert.match(html, /Hypo&shy;theticals/);
assert.equal((html.match(/<div class="arg-tx"><\/div>/g) || []).length, s.t.length);
// tags balance
for (const tag of ['table', 'tr', 'td', 'section', 'details', 'ol', 'ul', 'li', 'select', 'div']) {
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

// searching a Term: texts load from their own files, procedural lines are skipped, matches are marked
(async () => {
  const { searchTerm } = window.LexArgument._test;
  const loaded = [];
  window.LexCore.loadScriptOnce = src => { loaded.push(src);
    if (src === 'data/argstats/2024.js') window.ARGSTATS = { '2024/99-123': [s] };
    if (src.endsWith('2024/99-123_abcd.js')) window.ARGTEXT = { '2024/99-123_abcd': TX };
    return Promise.resolve(); };
  window.LexCore.caseNames = () => Promise.resolve({ cases: [{ id: '2024/99-123', n: 'Alpha Corp. v. Beta LLC' }] });
  // the module captured the stubs it was loaded with, so reload it
  delete require.cache[require.resolve('../docs/app-argument.js')];
  require('../docs/app-argument.js');
  const st = window.LexArgument._test.searchTerm;
  const out = {};
  await st('2024', 'the history', '', out);
  assert.ok(loaded.some(u => u.endsWith('argtext/2024/99-123_abcd.js')));   // on the opinions mirror
  assert.match(out.innerHTML, /3 turns in 1 case/);
  assert.match(out.innerHTML, /href="#\/case\/2024\/99-123\?tab=argument">Alpha Corp\. v\. Beta LLC/);
  assert.match(out.innerHTML, /<mark>the history<\/mark>/);
  assert.match(out.innerHTML, /99-123_abcd\.pdf#page=3/);
  await st('2024', 'the history', 'THOMAS', out);
  assert.match(out.innerHTML, /1 turn in 1 case/);
  await st('2024', 'thank you', '', out);                            // the Chief's procedural lines don't count
  assert.match(out.innerHTML, /Nothing found in 1 arguments/);
  window.ARGTEXT_BASE = 'https://mirror.example/argtext/';
  await st('2024', 'history', 'adv', out);
  assert.ok(loaded.includes('https://mirror.example/argtext/2024/99-123_abcd.js'));
  assert.match(out.innerHTML, /2 turns in 1 case/);
  console.log('argument search ok');
})().catch(e => { console.error(e); process.exit(1); });
