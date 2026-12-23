// Current state constitution provisions mapped to federal clauses (item 32).
// Run: node tests/state-federal-clauses.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const window = { LexCore: { esc, fmt: String, fmtDate: d => d, loadData: () => Promise.reject(new Error('not in test')), hashFor: p => '#/' + p } };
new Function('window', 'location', 'document', fs.readFileSync(path.join(D, 'app-clause-hub.js'), 'utf8'))(window, { hash: '' }, {});
const SFC = load('data/state-federal-clauses.js', 'STATE_FED_CLAUSES');
const CX = load('data/clause-xwalk.js', 'CLAUSE_XWALK');
const expectedStates = ['il', 'ma', 'nh', 'vt', 'nj', 'va', 'ga', 'sc', 'de'];
for (const st of expectedStates) {
  assert.ok(SFC.states[st], `${st.toUpperCase()} metadata present`);
  assert.ok(SFC.states[st].code === `${st}cons`, `${st.toUpperCase()} code matches`);
}
const seenByState = {};
for (const [slug, rows] of Object.entries(SFC.clauses)) {
  assert.ok(CX.c[slug], `Unknown federal slug: ${slug}`);
  for (const r of rows) {
    assert.equal(r.fk, CX.c[slug][0], `Mismatched federal key for ${slug}`);
    assert.ok(r.q && r.loc && r.t && (r.m === 'checked' || r.m === 'rule'));
    assert.ok(SFC.states[r.st], `Unknown state metadata for ${r.st}`);
    seenByState[r.st] = (seenByState[r.st] || 0) + 1;
  }
}
for (const st of expectedStates) {
  assert.ok(seenByState[st] >= 30, `Expected at least 30 mapped provisions for ${st.toUpperCase()}, got ${seenByState[st] || 0}`);
}
const html = window.LexClauseHub.statesTodayBody('second-amendment', SFC);
assert.match(html, /id="acs-states-today"/);
assert.match(html, /How the states word this/);
assert.match(html, /Illinois · Art\. I, § 22/);
assert.match(html, /#\/code\/ilcons\/I-22/);
assert.match(html, /Subject only to the police power/);
assert.match(html, /Massachusetts · Pt\. 1, Art\. 17/);
assert.match(html, /New Hampshire · Pt\. I, Art\. 2-a/);
assert.match(html, /Vermont · Ch\. I, Art\. 16/);
assert.match(html, /Virginia · Art\. I, § 13/);
assert.match(html, /Georgia · Art\. I, § 1, ¶ 8/);
assert.match(html, /South Carolina · Art\. I, § 20/);
assert.match(html, /Delaware · Art\. I, § 20/);
assert.match(window.LexClauseHub.statesTodayBody('religious-test', SFC), /New Jersey · Art\. I, ¶ 4/);
assert.match(window.LexClauseHub.statesTodayBody('thirteenth-amendment', SFC), /Vermont · Ch\. I, Art\. 1/);
assert.match(window.LexClauseHub.statesTodayBody('pardon', SFC), /Georgia · Art\. IV, § 2, ¶ 2/);
assert.match(window.LexClauseHub.statesTodayBody('free-speech', SFC), /#\/code\/macons\/AM-77/);
assert.equal(window.LexClauseHub.statesTodayBody('twentieth-effective', SFC), '');
console.log('state-federal-clauses ok:', Object.keys(SFC.clauses).length, 'federal clauses,', expectedStates.length, 'states');
