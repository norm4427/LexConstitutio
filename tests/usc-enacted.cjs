// The "As enacted" tab (docs/app-usc-enacted.js): today's text as paragraphs, headings, the enacted text and the comparison. Run: node tests/usc-enacted.cjs
const assert = require('node:assert/strict');
global.window = global; global.document = { body: { appendChild() {} } }; global.location = { hash: '' };
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
window.LexCore = { esc, fmt: n => String(n), fmtDate: d => d, loadScriptOnce: () => Promise.resolve(),
  hashFor: (r, o) => { const q = Object.entries(o || {}).filter(x => x[1] !== undefined).map(x => x.join('=')).join('&'); return `#/${r}${q ? '?' + q : ''}`; } };
require('../docs/app-usc-history.js'); require('../docs/app-usc-enacted.js');
const T = window.LexUSCEnacted._test;
assert.deepEqual(T.today({ b: [[1, 'a', '<b>(a)</b> Tom &amp; <i>Co.</i>'], [1, 'b', ' ']] }).p, [[1, '(a) Tom & Co.']]);
assert.equal(T.heading('COMMISSION PROCEDURES.'), 'Commission procedures');
assert.equal(T.heading('Veterans’ preference'), 'Veterans’ preference');
const E = { law: 'pl-88-352', l: 'Pub. L. 88–352', d: '1964-07-02', s: '78 Stat. 255', n: '703', h: 'DISCRIMINATION.', a: 0, p: [[1, '(a) It shall be unlawful for an employer to limit his employees in any way.']] };
const s = { src: '(Pub. L. 88–352, § 703, July 2, 1964, 78 Stat. 255.)', hist: [[]], b: [[1, 'a', '(a) It shall be unlawful for an employer to limit his employees or applicants in any way.']] };
const pane = { innerHTML: '' };
T.render(pane, '42', '2000e-2', s, new Map(), '42 U.S.C. § 2000e-2', E);
assert(pane.innerHTML.includes('href="#/act/pl-88-352"') && pane.innerHTML.includes('https://www.govinfo.gov/link/statute/78/255') && pane.innerHTML.includes('§ 703. Discrimination'));
T.render(pane, '42', '2000e-2', s, new Map([['v', 'compare']]), '42 U.S.C. § 2000e-2', E);
assert(/<ins>\s*or applicants\s*<\/ins>/.test(pane.innerHTML) && pane.innerHTML.includes('No later law has amended this section'));
console.log('usc-enacted: all checks passed');
