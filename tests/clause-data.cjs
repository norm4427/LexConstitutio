// The per-clause files (scripts/split_clause_data.py) hold exactly what the two full files say. Run: node tests/clause-data.cjs
const assert = require('node:assert/strict');
global.window = global;
for (const f of ['constitution', 'clause-history', 'state-federal-clauses']) require(`../docs/data/${f}.js`);
const H = CLAUSE_HISTORY, S = STATE_FED_CLAUSES;
for (const { id } of CONSTITUTION.clauses) {
  require(`../docs/data/clause-parts/${id}.js`);
  const { h, s } = CLAUSE_PARTS[id], again = `${id}: run python scripts/split_clause_data.py`;
  assert.deepEqual(h ? h.c[id] : undefined, H.c[id], again);
  if (h) assert.deepEqual(h.src, H.src, again);
  assert.deepEqual(s ? s.clauses[id] : undefined, S.clauses[id], again);
  for (const r of s ? s.clauses[id] : []) {
    const k = `${r.st}/${r.k}`;
    assert.deepEqual(s.provisions[k], S.provisions[k], again);
    assert.deepEqual(s.states[r.st], S.states[r.st], again);
  }
}
console.log('clause-data: ok');
