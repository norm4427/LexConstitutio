/* Questions about a word's meaning (docs/app-defined.js) and the files behind them (scripts/build_defined_words.py).
   node tests/defined-words.cjs */
'use strict';
const fs = require('fs'), path = require('path'), ROOT = path.join(__dirname, '..', 'docs');
global.window = global;
window.LexCore = {};
for (const f of ['data/defined/index.js', 'app-defined.js']) (0, eval)(fs.readFileSync(path.join(ROOT, f), 'utf8'));
const ASK = window.LexDefined._ask, asked = q => { const m = ASK.exec(q); return m ? m[1].replace(/["“”]/g, '') : ''; };
const WANT = [['what does "seaman" mean?', 'seaman'], ['definition of burglary', 'burglary'], ['define navigable waters', 'navigable waters'], ['what is the meaning of person in the fourteenth amendment', 'person'],
  ['how has the court defined willfully', 'willfully'], ['ordinary meaning of tangible object', 'tangible object'], ['what does commerce mean under the Sherman Act', 'commerce']];
const NOT = ['burglary', 'original public meaning', 'can police search a car', 'what does the eighth amendment forbid', 'who defined commerce'];
let bad = 0;
for (const [q, w] of WANT) if (asked(q) !== w) { bad++; console.log(`  "${q}": ${asked(q) || '(none)'}, wanted ${w}`); }
for (const q of NOT) if (asked(q) && window.DEFINED.t.some(r => r[0] === asked(q))) { bad++; console.log(`  "${q}": ${asked(q)}, wanted none`); }
let n = 0;
for (const f of fs.readdirSync(path.join(ROOT, 'data/defined'))) if (f !== 'index.js') (0, eval)(fs.readFileSync(path.join(ROOT, 'data/defined', f), 'utf8'));
for (const [w, k] of window.DEFINED.t) {
  const R = (window['DEFINED_' + w[0]] || {})[w] || [];
  n += R.length;
  if (new Set(R.map(r => r[0])).size !== k) { bad++; console.log(`  ${w}: ${k} cases in the index, not in its file`); }
}
if (n !== window.DEFINED.n) { bad++; console.log(`  ${n} definitions, the index says ${window.DEFINED.n}`); }
console.log(`defined words: ${window.DEFINED.t.length} words, ${n} definitions${bad ? `; ${bad} problems` : ''}`);
process.exit(bad ? 1 : 0);
