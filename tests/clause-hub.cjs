// Clause panel > Connected (docs/app-clause-hub.js): renders the doctrines, Corner topics, splits, pending cases and
// early laws for a clause from the real data files, and leaves the section out when nothing connects.
// Run: node tests/clause-hub.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const window = { LexCore: { esc, fmt: n => String(n), fmtDate: d => d, loadData: () => Promise.reject(new Error('not in test')),
  hashFor: (p, o) => '#/' + p + '?' + new URLSearchParams(Object.entries(o).filter(([, v]) => v != null)).toString(), CORNER_NAMES: { search: 'Searches & Warrants' } } };
new Function('window', 'location', 'document', fs.readFileSync(path.join(D, 'app-clause-hub.js'), 'utf8'))(window, { hash: '' }, {});
const H = window.LexClauseHub;
const X = load('data/clause-xwalk.js', 'CLAUSE_XWALK'), DI = load('data/doctrines-index.js', 'DOCTRINES_INDEX'), L = load('data/split-links.js', 'SPLIT_LINKS');
const P = load('data/pending.js', 'PENDING'), A = load('data/analogues.js', 'ANALOGUES');
const fourth = H.body('fourth-amendment', X, DI, L, P, A);
assert.match(fourth, /id="acs-connected"/);
assert.match(fourth, /href="#\/doctrines\/fourth-amendment">Search &amp; seizure</);
assert.match(fourth, /href="#\/corner\/search">Searches &amp; Warrants</);
assert.match(fourth, /Circuit splits <small>\d+/);
assert.match(fourth, /href="#\/split\/sp\d+"/);
assert.match(fourth, /#\/splits\?cl=fourth-amendment/, 'link to all splits');
assert.match(fourth, /#\/analogues\?s=search/, 'early laws');
const second = H.body('second-amendment', X, DI, L, P, A);
assert.match(second, /Pending at the Supreme Court/);
// Amendment I splits tagged only "am1" stay off the five First Amendment clause panels
const am1Only = Object.entries(L.s).filter(([, r]) => r[0].includes('am1')).map(([id]) => id);
assert.ok(am1Only.length > 0);
for (const c of X.u.am1) for (const id of am1Only) assert.ok(!H.body(c, X, DI, L, P, A).includes(`#/split/${id}"`), `${c} lists ${id}`);
// a clause with nothing connected gets no section
assert.equal(H.body('twentieth-effective', X, DI, null, null, null), '');
assert.ok(fs.readFileSync(path.join(D, 'app.js'), 'utf8').includes("loadScriptOnce('app-clause-hub.js')"), 'panel loads it');
console.log('clause-hub ok');
