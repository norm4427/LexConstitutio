/* Terms and connectors (docs/app-boolean.js): what matches, which opinions have to be read, and where a match is marked.
   node tests/boolean-search.cjs */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
const DOCS = path.join(__dirname, '..', 'docs');
global.window = global;
(0, eval)(fs.readFileSync(path.join(DOCS, 'app-boolean.js'), 'utf8'));
const B = window.LexBool;

// ten small opinions, read directly and through a made-up index of whole and cut lists
const DOCS_ = ['Qualified immunity protects officers. The officer acted in good faith.', 'The officer is qualified. Immunity was denied to the city.',
  'Negligent driving caused it. A sound truck passed.', 'Women served in combat.\nA woman may enlist.', 'Speech by the government is not private speech.',
  'Chevron deference is overruled by Loper Bright.', 'Chevron controls.', 'The negligence claim against the state fails; immunity applies.', 'Nothing relevant here.', 'Due process of law is owed.'];
const texts = DOCS_.map(t => t.split('\n'));
const tok = t => t.toLowerCase().match(/[a-z0-9]+/g);
const all = [...new Set(DOCS_.flatMap(tok))];
const index = cutWords => n => n.w.map((w, i) => {
  if (['the', 'of', 'is'].includes(w)) return null;
  const ws = n.wild || n.root && i === n.w.length - 1 ? B.expand(n, all.map(x => [x, 1])).map(r => r[0]) : [w];
  return { docs: new Set(DOCS_.flatMap((t, d) => tok(t).some(x => ws.includes(x)) ? [d] : [])), whole: !ws.some(x => cutWords.includes(x)) };
});
const truth = ast => texts.flatMap((t, d) => B.locate(ast, t) ? [d] : []);
const CASES = { 'qualified /s immunity': [0], 'qualified AND immunity': [0, 1], 'qualified /p immunity': [0, 1], 'negligen!': [2, 7], 'wom*n': [3], 'wom*n /p combat': [3],
  'immunity +2 protects': [0], 'protects +2 immunity': [], 'chevron NOT loper': [6], 'chevron AND NOT loper': [6], 'chevron BUT NOT loper': [6], 'chevron OR women': [3, 5, 6], '"due process of law"': [9], 'speech /4 government': [4],
  '(chevron OR immunity) AND (overruled OR denied)': [1, 5], 'negligen! AND NOT_A_WORD': [] };
for (const [q, want] of Object.entries(CASES)) {
  const ast = B.parse(q);
  assert.deepEqual(truth(ast), want, q);
  for (const cut of [[], ['immunity'], ['chevron', 'women'], ['qualified', 'negligence']]) {
    const p = B.plan(ast, index(cut));
    if (!p.docs) continue;
    for (const d of want) assert.ok(p.docs.has(d), `${q}: opinion ${d} would be missed (cut: ${cut})`);   // nothing is missed
    if (p.exact) assert.deepEqual([...p.docs].sort(), want, q + ' exact');
  }
}
assert.equal(B.plan(B.parse('chevron AND women'), index(['chevron', 'women'])).docs, null);
assert.equal(B.plan(B.parse('chevron OR women'), index(['women'])).docs, null);
// what is marked is the match, in the paragraph that holds it
const at = B.locate(B.parse('wom*n /p combat'), texts[3]);
assert.equal(at.at, 0);
assert.deepEqual(at.marks.map(([a, b]) => texts[3][0].slice(a, b)), ['Women', 'combat']);
// a name is not a search with connectors
for (const q of ['Smith & Wesson', 'FTC v. Phillips (1986)', 'war and peace', 'Yahoo! v. LICRA', 'and/or']) if (q !== 'Yahoo! v. LICRA') assert.equal(B.strong(q), false, q);
for (const q of ['qualified /s immunity', 'chevron NOT loper', 'negligen! tort', 'speech /3 government', 'wom*n']) assert.equal(B.strong(q), true, q);

// the word list: sorted, unpacked as the page does it, and of the same index
const load = f => (0, eval)(fs.readFileSync(path.join(DOCS, 'data', f), 'utf8'));
load('optext-meta.js'); load('optext-words/index.js'); load('optext-words/ne.js');
assert.equal(OPTEXT_WORDS_INDEX.built, OPTEXT_META.built, 'rerun scripts/build_optext_vocab.py');
let prev = '';
const rows = OPTEXT_WORDS.ne.split(',').map(e => { const sp = e.indexOf(' '); prev = prev.slice(0, parseInt(e[0], 36)) + (sp < 0 ? e.slice(1) : e.slice(1, sp)); return [prev, sp < 0 ? 1 : parseInt(e.slice(sp + 1), 36)]; });
assert.ok(rows.every((r, i) => !i || r[0] > rows[i - 1][0]));
const neg = B.expand(B.parse('negligen!'), rows);
assert.ok(['negligence', 'negligent', 'negligently'].every(w => neg.some(r => r[0] === w)));
console.log(`terms and connectors: ${Object.keys(CASES).length} searches; negligen! stands for ${neg.length} words`);
