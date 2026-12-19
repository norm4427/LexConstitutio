// Run with node tests/revisions.cjs after scripts/build_revisions.py --build. Checks the shipped revision files against
// the index and renders each one with the note the Opinion tab shows (docs/app-revisions.js).
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
global.window = global;
const D = path.join(__dirname, '..', 'docs');
require(path.join(D, 'data', 'revisions-index.js'));
require(path.join(D, 'app-revisions.js'));
const IX = REVISIONS_INDEX;
assert.equal(IX.v, 1);
require(path.join(D, 'data', 'op-index.js'));
const reader = new Set([...(OPINION_INDEX.ids || []), ...(OPINION_INDEX.r2 || [])]);
let listed = 0;
for (const [id, [w, p, r, k]] of Object.entries(IX.cases)) {
  const f = path.join(D, 'data', 'revisions', id.replace('/', '_') + '.js');
  const src = fs.readFileSync(f, 'utf8');
  assert.match(src, /^window\.REVISIONS=window\.REVISIONS\|\|\{\};window\.REVISIONS\[".+"\]=\{.*\};$/s, `${id}: one line, one record`);
  assert(!src.includes('\n'), `${id}: single line`);
  require(f);
  const d = REVISIONS[id];
  assert.equal(d.id, id);
  assert(reader.has(id), `${id}: the Opinion tab exists for this case`);
  assert.deepEqual([d.n.w, d.n.p, d.n.r, d.k], [w, p, r, k], `${id}: index matches the file`);
  assert(['pp', 'bv', 'rs'].includes(d.k), `${id}: kind`);
  assert.match(d.slip, /^https:\/\/www\.supremecourt\.gov\/opinions\/\d\dpdf\/[0-9a-z_-]+\.pdf$/);
  assert.match(d.later, /^https:\/\/www\.supremecourt\.gov\/opinions\/[0-9a-z]+\/[0-9A-Za-z_-]+\.pdf(#page=\d+)?$/);
  const W = d.ch.filter(c => c[0] === 'w');
  assert(W.length <= d.n.w, `${id}: no more listed than counted`);
  for (const c of d.ch) {
    assert.equal(c.length, 8, `${id}: change row`);
    assert(['w', 'p'].includes(c[0]) && Number.isInteger(c[1]) && c[1] < d.ops.length, `${id}: change kind and opinion`);
    assert(c[5] || c[6], `${id}: a change has an old or a new text`);
  }
  const html = LexRevisions.html(d);
  assert.equal((html.match(/<li>/g) || []).length, d.ch.length, `${id}: every listed change is shown`);
  assert(!/<script|onerror=/i.test(html), `${id}: text is escaped`);
  assert(html.includes(d.slip) && html.includes(d.later), `${id}: links both PDFs`);
  listed += W.length;
}
for (const [id, u] of Object.entries(IX.pend || {})) assert.match(u, /^https:\/\/www\.supremecourt\.gov\/opinions\/\d\dpdf\//, `${id}: pending slip`);
// escaping
const evil = { id: 'x/1', slip: 'https://www.supremecourt.gov/opinions/18pdf/1-1_abcd.pdf', later: 'https://www.supremecourt.gov/opinions/18pdf/1us1r1_abcd.pdf', k: 'pp', cite: '1 U.S. 1',
  ops: ['<b>Op</b>'], n: { w: 1, p: 0, r: 0, x: 0 }, ch: [['w', 0, 3, 'b', '<img src=x onerror=alert(1)>', 'a', 'b', 'c']] };
const h = LexRevisions.html(evil);
assert(!h.includes('<img') && !h.includes('<b>Op'), 'escaped');
console.log(`ok: ${Object.keys(IX.cases).length} cases, ${listed} wording changes listed, ${Object.keys(IX.pend || {}).length} slips waiting`);
