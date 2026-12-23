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
for (const f of fs.readdirSync(path.join(ROOT, 'data/defined'))) if (/^[a-z]\.js$/.test(f)) (0, eval)(fs.readFileSync(path.join(ROOT, 'data/defined', f), 'utf8'));
for (const [w, k] of window.DEFINED.t) {
  const R = (window['DEFINED_' + w[0]] || {})[w] || [];
  n += R.length;
  if (new Set(R.map(r => r[0])).size !== k) { bad++; console.log(`  ${w}: ${k} cases in the index, not in its file`); }
}
if (n !== window.DEFINED.n) { bad++; console.log(`  ${n} definitions, the index says ${window.DEFINED.n}`); }
// the courts of appeals: every word's file holds it, up to forty decisions, each a decision the site has a page for
const CIR = path.join(ROOT, '..', 'site-data', 'defined-cir');
(0, eval)(fs.readFileSync(path.join(ROOT, 'data/defined/cir.js'), 'utf8'));
for (const f of fs.readdirSync(CIR)) (0, eval)(fs.readFileSync(path.join(CIR, f), 'utf8'));
for (const [w, k] of window.DEFINED_CIR_IX.t) {
  const R = (window.DEFINED_CIR[(w.replace(/[^a-z]/g, '_') + '_').slice(0, 2)] || {})[w] || [];
  if (R.length !== Math.min(40, k)) { bad++; console.log(`  ${w}: ${k} appeals decisions in the index, ${R.length} in its file`); }
  for (const r of R) if (!/^ca(\d+|dc|fc)\/\d{4}\/\w+$/.test(r[0]) || !r[1] || !r[4]) { bad++; console.log(`  ${w}: bad row ${JSON.stringify(r).slice(0, 120)}`); }
}
// and the same definitions by decision, each in the file its id hashes to
const BY = path.join(ROOT, '..', 'site-data', 'defined-by');
let own = 0;
for (let k = 0; k < 128; k++) {
  (0, eval)(fs.readFileSync(path.join(BY, k + '.js'), 'utf8'));
  for (const [id, L] of Object.entries(window.DEFINED_BY[k])) {
    let h = 0; for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 65521;
    own += L.length;
    if (h % 512 % 128 !== k) { bad++; console.log(`  ${id}: in the wrong file`); }
  }
}
if (own !== window.DEFINED_CIR_IX.n) { bad++; console.log(`  ${own} definitions by decision, the index says ${window.DEFINED_CIR_IX.n}`); }
// one definition repeated is one entry; its negative and another definition stay apart
const say = t => ['x', 'A v. B', 2000, '', t, 0, 'm'];
const G = window.LexDefined._alike([say('“Alien” means any person who is not a citizen or national of the United States.'), say('“Seizure” is meaningful interference with property.'),
  say('Congress defined “alien” as “any person not a citizen or national of the United States.” § 1101(a)(3).'), say('“Alien” means any person who is a citizen or national of the United States.')], 'alien');
if (G.length !== 3 || G[0][1].length !== 1 || !/^“Alien” means any person who is not/.test(G[0][0][4])) { bad++; console.log('  repeated definitions are not grouped'); }
console.log(`defined words: ${window.DEFINED.t.length} words, ${n} definitions; ${window.DEFINED_CIR_IX.t.length} words in the courts of appeals${bad ? `; ${bad} problems` : ''}`);
process.exit(bad ? 1 : 0);
