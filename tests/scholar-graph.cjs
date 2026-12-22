// Checks docs/data/snb/ and docs/data/snb-clauses.js (scripts/build_scholar_graph.py): every neighbour and suggestion is an
// article of the index, no article is its own neighbour, each record sits in its decade's file, a suggestion was cited by at
// least two neighbours, is not cited by the article (footnotes or reference list) and is not newer than it (when the article
// has a year), and every clause's leading cases are Supreme Court cases on the site.
// Run from the repo root:  node tests/scholar-graph.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
global.window = {};
require('../site-data/articles/articles.js');
require('../docs/data/oa-refs.js');
require('../docs/data/snb-index.js');
require('../docs/data/snb-clauses.js');
require('../docs/data/scotus.js');
require('../docs/data/clause-articles.js');
const byId = new Map(window.CL_DATA.articles.map(a => [a.id, a]));
const I = window.SNB_INDEX;
assert.match(I.asof, /^\d{4}-\d{2}-\d{2}$/);
let arts = 0, sugg = 0;
for (const d of I.d) {
  window.SNB = {}; window.FT_ART = {};
  require(`../docs/data/snb/art-${d}.js`);
  if (fs.existsSync(`docs/data/ft/art-${d}.js`)) require(`../docs/data/ft/art-${d}.js`);
  for (const [id, r] of Object.entries(window.SNB)) {
    const a = byId.get(id);
    assert(a, 'unknown article ' + id);
    assert.equal(String(Math.floor((a.y || 0) / 10) * 10), d, `${id} is in the wrong decade file`);
    assert(r.n && r.n.length, 'no neighbours for ' + id);
    for (const [b, n] of r.n) { assert(byId.has(b), 'unknown neighbour ' + b); assert.notEqual(b, id); assert(n >= 3, 'too few shared works'); }
    const cites = new Set([...(window.OA_REFS.r[id] || []), ...((window.FT_ART[id] || {}).a || []).map(x => x[0])]);
    for (const [x, v] of r.r || []) {
      const b = byId.get(x);
      assert(b, 'unknown suggestion ' + x);
      assert.notEqual(x, id);
      assert(!cites.has(x), `${id} already cites its suggestion ${x}`);
      assert(v >= 2 && v <= I.k, 'vote count out of range for ' + x);
      assert(!b.rv && !b.cx, 'book review or stub suggested: ' + x);
      if (a.y) assert((b.y || 0) <= a.y, `${id} (${a.y}) is given a later article ${x} (${b.y})`);
      sugg++;
    }
    arts++;
  }
}
const cases = new Set(window.SCOTUS.cases.map(c => c.id));
for (const k of Object.keys(window.CLAUSE_ARTS.ids)) assert(window.SNB_CLAUSES[k], 'clause missing from snb-clauses: ' + k);
for (const [k, [name, , cs]] of Object.entries(window.SNB_CLAUSES)) { assert(name, 'clause without a name ' + k); for (const c of cs) assert(cases.has(c), `unknown case ${c} for ${k}`); }
assert(arts > 0 && sugg > 0);
console.log(`scholar-graph: ${arts} articles with neighbours, ${sugg} suggestions, ${Object.keys(window.SNB_CLAUSES).length} clauses: ok`);
