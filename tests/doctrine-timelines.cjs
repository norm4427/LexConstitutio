// Run with node tests/doctrine-timelines.cjs. Exercise the public route against shipped data.
const assert = require('node:assert/strict');
global.window = global;
for (const file of ['articles', 'scotus', 'doctrines', 'overruled']) require('../docs/data/' + file + '.js');
let toggle;
const list = {};
const body = { querySelector(s) {
  if (s === 'ol') return list;
  if (s === '.dc-filter input') return { addEventListener(_, fn) { toggle = fn; } };
} };
global.document = { getElementById: () => body };
global.LexCore = {
  app: {}, articleList: () => CL_DATA.articles, fmt: String, esc: String, hashFor: String,
  withData: (specs, fn) => fn(...specs.map(([, name]) => global[name])),
};
require('../docs/app-doctrines.js');
const cases = new Map(SCOTUS.cases.map(c => [c.id, c]));
let decisions = 0, papers = 0;
for (const d of DOCTRINES.d) {
  LexDoctrines.view(d.id, new URLSearchParams('by=timeline'));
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
    toggle({ target: { checked: true } });
    assert(!list.innerHTML.includes('dc-paper'));
    assert.equal(list.innerHTML.match(/<time /g).length, ids.size);
    toggle({ target: { checked: false } });
    assert.equal(list.innerHTML.match(/<time /g).length, dates.length);
  }
  decisions += ids.size;
  papers += count;
}
console.log(DOCTRINES.d.length, 'timelines,', decisions, 'decisions,', papers, 'article entries');
