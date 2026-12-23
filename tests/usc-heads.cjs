/* U.S. Code sections found by heading or everyday name (docs/app-usc-heads.js, docs/data/usc-heads.js, data/usc_names.txt), and
   the word endings (docs/data/usc-forms.js). Run: node tests/usc-heads.cjs */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert/strict');
const ROOT = path.join(__dirname, '..', 'docs'), run = f => vm.runInThisContext(fs.readFileSync(path.join(ROOT, f), 'utf8'), { filename: f });
global.window = global;
global.location = { hostname: 'example.org', hash: '' };
for (const f of ['data/usc-heads.js', 'data/usc-forms.js']) run(f);
global.LexCore = { loadData: (n, g) => Promise.resolve(window[g]) };
for (const f of ['app-search-text.js', 'app-usc-heads.js']) run(f);
(async () => {
  const FIRST = { 'mail fraud': '18/1341', 'threatening the president': '18/871', 'automatic stay': '11/362', 'overtime pay': '29/207', 'minimum wage': '29/206', 'section 230 immunity for websites': '47/230',
    'lying to the FBI': '18/1001', 'statute of limitations for federal crimes': '18/3282', 'compassionate release': '18/3582', 'jurors fired for jury duty': '28/1875', 'monopolies': '15/2' };
  for (const [q, want] of Object.entries(FIRST)) { const r = await LexUscHeads.find(q); assert.equal(r[0] && r[0].loc, want, q); assert(r[0].score >= 0.62, `${q}: ${r[0].score}`); }
  // a search about something else names no section
  for (const q of ['equal protection of the laws', 'originalism', 'Marbury v. Madison']) { const r = await LexUscHeads.find(q); assert(!r[0] || r[0].score < 0.62, `${q}: ${r[0] && r[0].loc}`); }
  const F = new Map(USC_FORMS.split('|').flatMap(g => { const ws = g.split(' '); return ws.map(w => [w, ws]); }));
  assert(F.get('counterfeit').includes('counterfeiting') && F.get('cancel').includes('cancellation'));
  assert(!(F.get('state') || []).includes('statement') && !(F.get('general') || []).includes('generation') && !(F.get('nation') || []).includes('native'));
  console.log(`usc-heads: ok (${USC_HEADS.s.length} sections)`);
})();
