// Simulate a failed opinion load and retry against the SAME build. Never alert twice.
const assert = require('node:assert/strict');
global.window = global;
require('../docs/app-boolean.js');
const key = 'q:type=mention&q=court+AND+order';
let store = JSON.stringify({[key]: { t: 1, b: { base: 'old', from: '2025-01-01', seen: [], fresh: [] } }});
global.localStorage = {getItem() { return store; }, setItem(k, v) { store = v; }};
let attempts = 0;
global.LexCore = {loadScriptOnce: async () => {}, loadData: async () => ({base: 'new'})};
global.LexText = {
  FT: {base: 'new'}, ensure: async () => {}, recent: async () => ({from: '2025-01-01'}),
  bool: async () => ({whole: true, list: ['a', 'b', 'c'].map(id => ({id, href: '#/' + id, title: id, meta: '2025-12-01'}))}),
  snippets: async items => {
    attempts++;
    if (attempts === 1) { items.splice(1, 2); items.failed = 1; items.failedIds = ['b']; } // b failed, c was a non-match
    else assert.deepEqual(items.map(r => r.id), ['b']); // b now matches
  }
};
require('../docs/app-follow-search.js');
(async () => {
  const current = () => JSON.parse(store)[key].b;
  await LexFollowSearch.update();
  assert.equal(current().fresh.length, 1);
  await LexFollowSearch.update();
  assert.equal(current().fresh.length, 2);
  assert.deepEqual(current().fresh.map(r => r[1]), ['b', 'a']);
  await LexFollowSearch.update();
  assert.equal(attempts, 2);
  // A truncated wildcard expansion must not be silently recorded as complete.
  LexText.FT.base = 'v3';
  LexCore.loadData = async () => ({base: 'v3'});
  LexText.bool = async () => ({whole: false, list: [], note: 'truncated'});
  assert.equal((await LexFollowSearch.update()).failed, 1);
  assert.equal(current().base, 'new');
  console.log('follow retries, deduplication and incomplete indexes passed');
})().catch(e => { console.error(e); process.exitCode = 1; });
