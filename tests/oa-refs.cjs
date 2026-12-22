// Checks docs/data/oa-refs.js (scripts/oa_article_refs.py): every link joins two different articles of the index, no
// article cites one published more than a year after it, and no list repeats an article.
// Run from the repo root:  node tests/oa-refs.cjs
const assert = require('node:assert/strict');
global.window = {};
require('../site-data/articles/articles.js');
require('../docs/data/oa-refs.js');
const byId = new Map(window.CL_DATA.articles.map(a => [a.id, a]));
const O = window.OA_REFS;
assert.match(O.asof, /^\d{4}-\d{2}-\d{2}$/);
let links = 0;
for (const [src, dsts] of Object.entries(O.r)) {
  const a = byId.get(src);
  assert(a, 'unknown citing article ' + src);
  assert(!a.rv && !a.cx, 'book review or Court-cited stub as a citing article: ' + src);
  assert.equal(new Set(dsts).size, dsts.length, 'repeated target in ' + src);
  for (const d of dsts) {
    const b = byId.get(d);
    assert(b, 'unknown cited article ' + d);
    assert.notEqual(src, d);
    assert(!b.rv && !b.cx, 'book review or Court-cited stub as a cited article: ' + d);
    assert((b.y || 0) <= (a.y || 0) + 1, `${src} (${a.y}) cites a later article ${d} (${b.y})`);
    links++;
  }
}
assert(links > 0);
console.log(`oa-refs: ${Object.keys(O.r).length} citing articles, ${links} links: ok`);
