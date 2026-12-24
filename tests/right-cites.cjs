/* The Federal Reporter cites of appeals decisions once shown with another reporter's or none (scripts/circuit_right_cites.py): the
   index carries them, a citation leads to them, and no label still shows the old one. Run: node tests/right-cites.cjs */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert/strict');
const D = path.join(__dirname, '..', 'docs', 'data');
global.window = global;
const run = f => (0, eval)(fs.readFileSync(path.join(D, f), 'utf8'));
for (const k of ['f2d', 'f3d', 'f4th']) run(`circuit-cites/${k}.js`);
for (const f of fs.readdirSync(path.join(D, 'circuit-index'))) run('circuit-index/' + f);
const at = (k, v, p) => { const C = CIRCUIT_CITES[k], x = (C.v[v] || []).find(x => x[0] === p); return x && CIRCUIT_IX[C.f[x[1]]][x[2]]; };
for (const [k, v, p, id] of [['f3d', 689, 776, 807353], ['f3d', 923, 472, 4606482], ['f3d', 603, 1002, 7914441], ['f3d', 738, 63, 2645104], ['f2d', 814, 720, 7904201]]) {
  const e = at(k, v, p);
  assert.equal(e && e.i, id, `${v} ${k} ${p}`);
}
const right = JSON.parse(fs.readFileSync(path.join(D, '..', '..', 'data', 'circuit_right_cites.json'), 'utf8'));
let n = 0, other = 0;
for (const L of Object.values(CIRCUIT_IX)) for (const e of L) {
  if (right[e.i]) { n++; assert.equal(e.c, right[e.i], String(e.i)); }
  if (/App\. D\.C\.|V\.I\./.test(e.c || '')) other++;
}
assert(n > 1150 && other < 120, `${n} corrected, ${other} still shown with a local reporter`);
console.log(`right-cites: ${n} corrected cites, ${other} known only by a local reporter`);
