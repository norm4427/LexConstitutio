// Run with node tests/doctrine-timelines.cjs. Exercise the public route against shipped data.
const assert = require('node:assert/strict');
global.DOCTRINE_PATHS_INDEX = [];
global.window = global;
global.location = { hash: '#/doctrines' };
for (const file of ['articles', 'scotus', 'doctrines', 'overruled']) require(file === 'articles' ? '../site-data/articles/articles.js' : '../docs/data/' + file + '.js');
let toggle;
const list = {};
const body = { querySelector(s) {
  if (s === 'ol') return list;
  if (s === '.dc-kinds' && this.innerHTML.includes('class="seg dc-kinds"')) return {
    addEventListener(_, fn) {
      toggle = k => fn({ preventDefault() {}, target: { closest: () =>
        ({ dataset: { k }, parentNode: { querySelectorAll: () => [] } }) } });
    }
  };
} };
global.document = { getElementById: () => body };
global.LexCore = {
  app: {}, articleList: () => CL_DATA.articles, fmt: String, esc: String, hashFor: String,
  // Exercise the supported offline path without optional pending events.
  loadData: async () => null, casesOf: async ids => ({ cases: ids.map(i => SCOTUS.cases.find(c => c.id === i)).filter(Boolean) }),
  withData: (specs, fn) => fn(...specs.map(([, name]) => global[name])),
};
require('../docs/app-doctrines.js');
const cases = new Map(SCOTUS.cases.map(c => [c.id, c]));
async function run() {
  let decisions = 0, papers = 0, tested = 0;
  for (const d of DOCTRINES.d) {
    if (d.minor && !d.cases.some(([, s]) => s & 1)) continue;
    tested++;
    toggle = null;
    LexDoctrines.view(d.id, new URLSearchParams('by=timeline'));
    await new Promise(resolve => setImmediate(resolve));
    const html = body.innerHTML;
    const dates = [...html.matchAll(/<time datetime="([^"]+)"/g)].map(m => m[1].length === 4 ? m[1] + '-99' : m[1]);
    assert.deepEqual(dates, [...dates].sort(), d.id);
    const ids = new Set();
    for (const m of html.matchAll(/<time datetime="([^"]+)">[^<]+<\/time>\s*<div><h2><a href="#\/case\/([^"]+)"/g)) {
      assert.equal(m[1], cases.get(m[2]).dec);
      assert(!ids.has(m[2]));
      ids.add(m[2]);
    }
    assert(ids.size > 0, d.id);
    if (d.id === 'chevron') {
      assert.equal(ids.size, 5);
      assert.match(html, /Chevron is overruled\./);
    } else {
      assert.deepEqual(ids, new Set(d.cases.filter(([, s]) => s & 1).map(([id]) => id)), d.id);
    }
    const count = dates.length - ids.size;
    assert(count >= 0 && count <= 5);
    if (count) {
      toggle('case');
      assert(!list.innerHTML.includes('dc-paper'));
      assert.equal(list.innerHTML.match(/<time /g).length, ids.size);
      toggle('');
      assert.equal(list.innerHTML.match(/<time /g).length, dates.length);
    }
    decisions += ids.size;
    papers += count;
  }
  console.log(tested, 'timelines,', decisions, 'decisions,', papers, 'article entries');
}
run().catch(e => { console.error(e); process.exitCode = 1; });
