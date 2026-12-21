// Clause and doctrine timelines (scripts/build_timelines.py, docs/data/timelines/, docs/app-clause-hub.js, docs/app-doctrines.js).
// Run: node tests/timelines.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const D = path.join(ROOT, 'docs');
const TL = path.join(D, 'data', 'timelines');

const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const window = {
  TIMELINES_D: {},
  LexCore: {
    esc, fmt: n => String(n), fmtDate: d => d,
    loadData: () => Promise.reject(new Error('not in test')),
    hashFor: (p, o) => '#/' + p + '?' + new URLSearchParams(Object.entries(o).filter(([, v]) => v != null)).toString(),
    CORNER_NAMES: {},
  },
};
new Function('window', 'location', 'document', fs.readFileSync(path.join(D, 'app-clause-hub.js'), 'utf8'))(window, { hash: '' }, {});
const H = window.LexClauseHub;

function loadShard(sub, id) {
  const src = fs.readFileSync(path.join(TL, sub, id + '.js'), 'utf8');
  new Function('window', src)(window);
  return window.TIMELINES_D[sub + ':' + id];
}

// 1. Validate every generated shard file
const cFiles = fs.readdirSync(path.join(TL, 'c')).filter(f => f.endsWith('.js'));
const dFiles = fs.readdirSync(path.join(TL, 'd')).filter(f => f.endsWith('.js'));
assert.equal(cFiles.length, 149, 'expected 149 clause shards');
assert.equal(dFiles.length, 125, 'expected 125 doctrine shards');

const validKinds = new Set(['draft', 'amend', 'ratif', 'law', 'statute', 'case', 'overrul', 'test', 'split_open', 'split_close']);
let totalEvents = 0;
let maxBytes = 0;
for (const [sub, files] of [['c', cFiles], ['d', dFiles]]) {
  for (const f of files) {
    const id = f.slice(0, -3);
    const sz = fs.statSync(path.join(TL, sub, f)).size;
    if (sz > maxBytes) maxBytes = sz;
    assert.ok(sz < 32768, `${sub}/${f} too large: ${sz}`);
    const tl = loadShard(sub, id);
    assert.equal(tl.id, id);
    assert.equal(tl.kind, sub === 'c' ? 'clause' : 'doctrine');
    assert.ok(Array.isArray(tl.events));
    assert.ok(Array.isArray(tl.art));
    let prevY = 0;
    for (const e of tl.events) {
      assert.ok(validKinds.has(e.k), `bad kind ${e.k} in ${sub}/${id}`);
      assert.ok(Number.isInteger(e.y) && e.y >= 1200 && e.y <= 2100, `bad year ${e.y} in ${sub}/${id}`);
      assert.ok(e.y >= prevY, `unsorted year in ${sub}/${id}: ${prevY} > ${e.y}`);
      prevY = e.y;
      assert.ok(e.t && e.h, `missing title/href in ${sub}/${id}`);
      assert.ok(e.h.startsWith('#/'), `non-local link in ${sub}/${id}: ${e.h}`);
      for (const h of [e.h, e.r].filter(Boolean)) assert.doesNotMatch(h, /\/(None|null|undefined)$/, `broken link in ${sub}/${id}: ${h}`);
      if (e.k.startsWith('split')) assert.equal(e.ai, 1, `split entry without the AI label in ${sub}/${id}`);
      totalEvents++;
    }
  }
}

// 2. Render checks on rich clauses via LexClauseHub.timelineBody
const second = loadShard('c', 'second-amendment');
const secondHtml = H.timelineBody(second);
assert.match(secondHtml, /id="acs-timeline"/);
assert.match(secondHtml, /Articles by/);
assert.match(secondHtml, /data-tlk="draft"/);
assert.match(secondHtml, /data-tlk="amend"/);
assert.match(secondHtml, /data-tlk="ratif"/);
assert.match(secondHtml, /data-tlk="law"/);
assert.match(secondHtml, /data-tlk="case"/);
assert.match(secondHtml, /data-tlk="test"/);
assert.match(secondHtml, /data-tlk="split_open"/);
assert.match(secondHtml, /stroke="none"/);

const chev = loadShard('d', 'chevron');
assert.ok(chev.events.some(e => e.k === 'overrul'), 'chevron includes overruling');
assert.ok(chev.events.some(e => e.k === 'test'), 'chevron includes test changes');
assert.ok(chev.events.some(e => e.k === 'split_open'), 'chevron includes circuit splits');

console.log(`timelines ok: ${cFiles.length} clause + ${dFiles.length} doctrine shards, ${totalEvents} events, max ${maxBytes} B`);
