// Run with node tests/doctrine-timeline-shards.cjs. The doctrine Timeline tab with the merged shard data
// (docs/data/timelines/d/<id>.js, scripts/build_timelines.py) loaded, as the browser does it.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
global.window = global;
window.lcUrl = p => p;
global.location = { hash: '#/doctrines' };
for (const file of ['articles', 'scotus', 'doctrines', 'doctrine-paths/index', 'overruled']) require(file === 'articles' ? '../site-data/articles/articles.js' : '../docs/data/' + file + '.js');
const list = {};
const body = { querySelector(s) { if (s === 'ol') return list; return null; } };
// The shard loader adds a <script>; run the shard file and fire onload, like the page.
const head = { appendChild(s) {
  const m = /data\/timelines\/(c|d)\/([^?]+)\.js/.exec(s.src);
  const f = m && path.join(__dirname, '..', 'docs', 'data', 'timelines', m[1], decodeURIComponent(m[2]) + '.js');
  if (f && fs.existsSync(f)) { new Function('window', fs.readFileSync(f, 'utf8'))(global); setImmediate(s.onload); }
  else setImmediate(s.onerror);
} };
global.document = { getElementById: () => body, head, createElement: () => ({}) };
global.LexCore = {
  app: {}, articleList: () => CL_DATA.articles, fmt: String,
  esc: s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])),
  hashFor: String, loadData: async () => null, casesOf: async ids => ({ cases: ids.map(i => SCOTUS.cases.find(c => c.id === i)).filter(Boolean) }),
  withData: (specs, fn) => fn(...specs.map(([, name]) => global[name])),
};
require('../docs/app-doctrines.js');
async function run() {
  let tested = 0, extra = 0;
  for (const d of DOCTRINES.d) {
    if (d.minor && !d.cases.some(([, s]) => s & 1)) continue;
    tested++;
    LexDoctrines.view(d.id, new URLSearchParams('by=timeline'));
    for (let k = 0; k < 4; k++) await new Promise(resolve => setImmediate(resolve));
    const html = body.innerHTML;
    assert.ok(window.TIMELINES_D['d:' + d.id], d.id + ': shard not loaded');
    const dates = [...html.matchAll(/<time datetime="([^"]+)"/g)].map(m => m[1].length === 4 ? m[1] + '-98' : m[1]);
    assert.deepEqual(dates, [...dates].sort(), d.id + ': events out of order');
    assert.doesNotMatch(html, /#\/case\/(None|null|undefined)"/, d.id);
    extra += (html.match(/class="dc-shard /g) || []).length;
  }
  assert.ok(extra > 0, 'no shard events merged');
  // Chevron: Loper Bright's overruling shows once (under the decision), not again as an Overruled entry
  LexDoctrines.view('chevron', new URLSearchParams('by=timeline'));
  for (let k = 0; k < 4; k++) await new Promise(resolve => setImmediate(resolve));
  assert.doesNotMatch(body.innerHTML, /dc-shard dc-overrul[^]*?Loper Bright/, 'chevron overruling repeated');
  console.log(`doctrine timeline shards ok: ${tested} doctrines, ${extra} merged entries`);
}
run().catch(e => { console.error(e); process.exitCode = 1; });
