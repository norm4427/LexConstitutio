// Clause crosswalk (scripts/build_clause_xwalk.py -> docs/data/clause-xwalk.js): every clause, key, doctrine and Corner
// topic exists, every constitution key the circuit splits use resolves, and the Annotated Constitution takes those keys
// in ?c= (docs/app.js renderConstitution). Run: node tests/clause-xwalk.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };

const X = load('data/clause-xwalk.js', 'CLAUSE_XWALK');
const K = load('data/constitution.js', 'CONSTITUTION');
const DOC = load('data/doctrines.js', 'DOCTRINES');
const C = load('data/corner.js', 'CORNER');
const SP = load('data/splits.js', 'SPLITS');

const units = new Set(K.units.map(u => u.id));
const dids = new Set(DOC.d.map(d => d.id));
const topics = new Set(C.topics.map(t => t.id));
assert.equal(Object.keys(X.c).length, K.clauses.length, 'one row per clause panel');
for (const cl of K.clauses) {
  const r = X.c[cl.id];
  assert.ok(r, cl.id);
  assert.equal(r[0], cl.unit, cl.id + ' key');
  assert.equal(r[1], cl.name, cl.id + ' name');
  for (const d of r[3]) assert.ok(dids.has(d), `${cl.id}: doctrine ${d}`);
  for (const t of r[4]) assert.ok(topics.has(t), `${cl.id}: topic ${t}`);
  assert.ok(X.u[cl.unit].includes(cl.id), cl.id + ' in u');
}
for (const u of units) assert.ok(X.u[u], 'key with no clause: ' + u);
for (const [al, k] of Object.entries(X.a)) assert.ok(units.has(k) && !units.has(al), 'alias ' + al);
const resolve = k => X.u[k] ? k : X.a[k] || '';
let n = 0;
for (const s of SP.s) for (const k of s.k) { assert.ok(resolve(k), `split ${s.id}: key ${k}`); n++; }
assert.ok(n > 1000, 'split keys checked: ' + n);
// spot checks a reader would notice
assert.equal(X.c.commerce[0], 'a1s8c3');
assert.ok(X.c.commerce[3].includes('dormant-commerce'));
assert.ok(X.c['fourth-amendment'][3][0] === 'fourth-amendment');
assert.ok(X.c['second-amendment'][4].includes('arms'));
assert.equal(X.u.am1.length, 5);
assert.ok(!X.c.habeas[3].includes('younger-abstention'), 'dropped inherited doctrine');
// the constitution page resolves a key in ?c= (same rules as renderConstitution)
const byUnit = {}; for (const c of K.clauses) (byUnit[c.unit] = byUnit[c.unit] || []).push(c);
const pick = sel => { const al = K.units.find(u => u.alias === sel); const key = byUnit[sel] ? sel : al ? al.id : byUnit[sel + 's1'] ? sel + 's1' : '';
  return !key ? null : byUnit[key].length === 1 ? { clause: byUnit[key][0].id } : { unit: key }; };
assert.deepEqual(pick('a1s8c3'), { clause: 'commerce' });
assert.deepEqual(pick('am4'), { clause: 'fourth-amendment' });
assert.deepEqual(pick('am1'), { unit: 'am1' });
assert.deepEqual(pick('a1s1'), { clause: 'legislative-vesting' });
assert.deepEqual(pick('am14'), { unit: 'am14s1' });
const app = fs.readFileSync(path.join(D, 'app.js'), 'utf8');
assert.ok(app.includes("byUnit[sel + 's1'] ? sel + 's1'"), 'renderConstitution takes keys');
console.log(`clause-xwalk ok: ${K.clauses.length} clauses, ${n} split keys resolve`);
