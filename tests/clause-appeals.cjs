// Appeals decisions citing federal clauses on clause pages (item 36).
// Run: node tests/clause-appeals.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const D = path.join(__dirname, '..', 'docs');
const AP_DIR = path.join(D, 'data', 'clause-appeals');

const load = (rel, g) => {
  const w = {};
  new Function('window', fs.readFileSync(path.join(D, rel), 'utf8'))(w);
  return w[g];
};

const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const win = { LexCore: { esc, fmt: String, fmtDate: d => d, loadData: () => Promise.reject(new Error('not in test')), loadScriptOnce: () => Promise.reject(new Error('not in test')), hashFor: p => '#/' + p } };
new Function('window', 'location', 'document', fs.readFileSync(path.join(D, 'app-clause-hub.js'), 'utf8'))(win, { hash: '' }, {});

const CX = load('data/clause-xwalk.js', 'CLAUSE_XWALK');
const IDX = load('data/clause-appeals/index.js', 'CLAUSE_APPEALS');

// 1. Total size strictly under 1 MB
let totalBytes = 0;
const files = fs.readdirSync(AP_DIR);
for (const fn of files) totalBytes += fs.statSync(path.join(AP_DIR, fn)).size;
assert.ok(totalBytes < 1_000_000, `clause-appeals exceeds 1 MB: ${totalBytes} bytes`);

// 2. Shared keys must NOT appear
const SHARED = new Set(['am1', 'am5', 'am6', 'am14s1', 'a2s2c1', 'a2s2c2']);
for (const [cid, arr] of Object.entries(CX.c)) {
  const k = arr && arr[0];
  if (!k || SHARED.has(k) || (CX.u[k] || []).length !== 1) {
    assert.ok(!IDX.c[cid], `Shared/multi-clause key ${k} must be excluded: ${cid}`);
    assert.ok(!fs.existsSync(path.join(AP_DIR, `${cid}.js`)), `Shard must not exist for excluded clause ${cid}`);
  }
}

// 3. Every listed clause has a valid shard, unique opinions, valid links/fields, and solo key
let checkedClauses = 0;
for (const [cid, meta] of Object.entries(IDX.c)) {
  assert.ok(CX.c[cid], `Unknown clause id ${cid}`);
  const key = CX.c[cid][0];
  assert.ok(!SHARED.has(key) && (CX.u[key] || []).length === 1, `Clause ${cid} (${key}) is not unique`);
  const shMap = load(`data/clause-appeals/${cid}.js`, 'CLAUSE_APPEALS_D');
  const sh = shMap && shMap[cid];
  assert.ok(sh && sh.key === key, `Bad shard for ${cid}`);
  assert.ok(sh.rows.length > 0 && sh.rows.length <= meta.n && sh.rows.length === meta.k, `Count mismatch for ${cid}`);
  const seen = new Set();
  const seenDkt = {};
  for (const r of sh.rows) {
    assert.equal(r.length, 7, `Expected 7 fields per row in ${cid}`);
    const [court, year, eid, name, date, cit] = r;
    assert.ok(court && year && eid && name && date, `Missing field in ${cid}: ${JSON.stringify(r)}`);
    const idKey = `${court}/${year}/${eid}`;
    assert.ok(!seen.has(idKey), `Duplicate opinion ${idKey} in ${cid}`);
    seen.add(idKey);
    if (cit && ((cit.includes(' F.') && !cit.includes('___')) || cit.startsWith('No. '))) {
      // the same docket may come back years later with another decision; within a year it is the same one reissued
      const dk = `${court}|${cit}`, near = (seenDkt[dk] || []).filter(d => !cit.startsWith('No. ') || Math.abs(new Date(d) - new Date(date)) <= 365 * 864e5);
      assert.ok(!near.length, `Duplicate cite/docket ${dk} in ${cid}`);
      (seenDkt[dk] = seenDkt[dk] || []).push(date);
    }
  }
  checkedClauses++;
}
assert.ok(checkedClauses >= 90, `Expected >=90 solo-key clauses with decisions, got ${checkedClauses}`);

// "Most cited" needs the counts, and every circuit in the filter needs decisions to show
{
  const rows = load('data/clause-appeals/fourth-amendment.js', 'CLAUSE_APPEALS_D')['fourth-amendment'].rows;
  assert.ok(Math.max(...rows.map(r => r[6])) > 50, 'later citations are missing');
  for (const [ct, n] of IDX.c['fourth-amendment'].ct) assert.ok(rows.filter(r => r[0] === ct).length >= Math.min(n, 12), `too few decisions from ${ct}`);
  const D2 = load('data/doc-appeals/fourth-amendment.js', 'DOC_APPEALS_D')['fourth-amendment'].rows;
  assert.ok(Math.max(...D2.map(r => r[6])) > 50, 'later citations are missing on doctrine pages');
}

// 4. Rendered HTML checks: wording ("cite this clause", never "turn on" or "apply"), controls, links
const sampleCid = 'fourth-amendment';
const sampleShard = load(`data/clause-appeals/${sampleCid}.js`, 'CLAUSE_APPEALS_D')[sampleCid];
const html = win.LexClauseHub.appealsHtml(sampleCid, IDX, sampleShard);
assert.match(html, /cite this clause/i);
assert.doesNotMatch(html, /turn on|apply(?:ing)? this clause/i);
assert.match(html, /data-ap-sort="new"/);
assert.match(html, /data-ap-sort="cited"/);
assert.match(html, /class="ach-ap-ct"/);
assert.match(html, /#\/circuit\/[a-z0-9]+\/\d{4}\//);

// Shared clause renders nothing
assert.equal(win.LexClauseHub.appealsHtml('free-speech', IDX, { rows: [['ca9', 2024, 1, 'X', '2024-01-01', '', 0]] }), '');

console.log(`clause-appeals ok: ${checkedClauses} clauses, ${IDX.totalDecisions} decisions, ${totalBytes} bytes`);
