// Circuit splits tied to clauses and doctrines (scripts/build_split_links.py -> docs/data/split-links.js): every id
// exists, the copied question and counts match splits.js, and the tags hold for splits a reader would check.
// Run: node tests/split-links.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };

const L = load('data/split-links.js', 'SPLIT_LINKS');
const S = load('data/splits.js', 'SPLITS');
const X = load('data/clause-xwalk.js', 'CLAUSE_XWALK');
const DI = load('data/doctrines-index.js', 'DOCTRINES_INDEX');
const byId = new Map(S.s.map(x => [x.id, x]));
const dids = new Set(DI.d.map(r => r[0])), parent = new Map(DI.d.map(r => [r[0], r[6]]));
const n = Object.keys(L.s).length;
assert.ok(n > 150 && n < S.s.length, 'linked splits: ' + n);
for (const [id, r] of Object.entries(L.s)) {
  const x = byId.get(id);
  assert.ok(x, id);
  assert.equal(r.length, 6, id);
  assert.ok(r[0].length || r[1].length, id + ' empty');
  for (const c of r[0]) assert.ok(X.c[c] || X.u[c], `${id}: clause ${c}`);
  for (const c of r[0]) if (X.u[c]) assert.ok(!r[0].some(o => X.u[c].includes(o)), `${id}: ${c} kept beside a clause under it`);
  for (const d of r[1]) assert.ok(dids.has(d), `${id}: doctrine ${d}`);
  for (const d of r[1]) assert.ok(!r[1].includes(parent.get(d)) || !parent.get(d), `${id}: ${d} beside its parent`);
  assert.equal(r[2], x.q, id + ' question');
  assert.equal(r[3], x.sides.filter(s => s.c.length).map(s => s.c.length).join(' to '), id + ' score');
  assert.equal(r[5], x.sc.length ? 1 : 0, id + ' resolved');
}
// spot checks, each read against the split's question
const has = (id, c, d) => { const r = L.s[id]; assert.ok(r, id); if (c) assert.ok(r[0].includes(c), `${id} has ${c}: ${r[0]}`); if (d) assert.ok(r[1].includes(d), `${id} has ${d}: ${r[1]}`); };
const lacks = (id, x) => { const r = L.s[id]; assert.ok(!r || (!r[0].includes(x) && !r[1].includes(x)), `${id} lacks ${x}`); };
has('sp10036119', 'fourth-amendment', 'digital-privacy');   // geofence warrants
has('sp4424379', 'establishment', 'establishment');         // legislative prayer
has('sp2784777', 'free-exercise');                          // "First Amendment's free exercise clause": not am1 as well
assert.ok(!L.s.sp2784777[0].includes('am1'));
has('sp9448342', null, 'bivens');
has('sp2833599', 'due-process-5');                          // federal sentencing, § 2255: Fifth, not Fourteenth
lacks('sp3158129', 'standing');                             // "standing" to challenge a search is Fourth Amendment, not Article III
lacks('sp10266389', 'fourth-amendment');                    // Title IX split whose opinions mention the Fourth Amendment in passing
lacks('sp3010558', 'punitive-damages');                     // dischargeability of punitive damages in bankruptcy
// the pages that read it
const circ = fs.readFileSync(path.join(D, 'app-circuits.js'), 'utf8'), doc = fs.readFileSync(path.join(D, 'app-doctrines.js'), 'utf8');
assert.ok(circ.includes("loadData('split-links', 'SPLIT_LINKS')") && circ.includes('aboutRow(x)'), 'split page shows the tags');
assert.ok(doc.includes('renderSplits(document.getElementById(\'dc-splits\')'), 'doctrine page lists splits');
console.log(`split-links ok: ${n} splits tagged`);
