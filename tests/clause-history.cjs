// Run with node tests/clause-history.cjs after scripts/build_clause_history.py. Checks the shipped drafting-history data
// against the library's own texts and the section the clause panel shows (docs/app-clause-history.js).
const assert = require('node:assert/strict');
global.window = global;
require('../docs/data/constitution.js');
require('../docs/data/clause-history.js');
require('../docs/data/lib/madison.js');
require('../docs/data/lib/farrand-1-2.js');
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
global.LexCore = { esc, loadData: async (_, g) => global[g] };
require('../docs/app-clause-history.js');
const H = CLAUSE_HISTORY;
const norm = t => t.normalize('NFKC').replace(/[\u2018\u2019]/g, "'").replace(/[\u201c\u201d]/g, '"').replace(/[\u2013\u2014]/g, '-').replace(/\s+/g, ' ').trim();
const ch = n => { if (!(global.LIB_CHS || {})['madison-' + n]) require(`../docs/data/lib/madison-${n}.js`); return LIB_CHS['madison-' + n]; };
const articles = CONSTITUTION.clauses.filter(c => !c.unit.startsWith('am')).map(c => c.id);
const known = new Set(CONSTITUTION.clauses.map(c => c.id));
let events = 0, notes = 0;
for (const id of Object.keys(H.c)) assert(known.has(id), `${id} is not a clause`);
for (const id of articles) {
  const rows = H.c[id];
  assert(rows && rows.length >= 2, `${id} has no history`);
  assert.equal(rows[rows.length - 1].k, 'final', `${id} ends with the signed text`);
  const dates = rows.map(r => r.d);
  assert.deepEqual(dates, [...dates].sort(), `${id} in date order`);
  for (const r of rows) {
    events++;
    assert(/^1787-0[5-9]-\d\d$/.test(r.d), `${id} date ${r.d}`);
    const para = ch(r.n).b[r.p];
    assert(para && para[0] === 'p', `${id} madison ${r.n}:${r.p}`);
    const q = norm(r.q.replace(/ …$/, ''));
    assert(norm(para[1]).includes(q), `${id} ${r.n}:${r.p} quotation not in Madison's text`);
    assert(r.f >= 1 && r.f <= LIB_BOOKS['farrand-1-2'].toc.length, `${id} Farrand part`);
    const ft = LIB_BOOKS['farrand-1-2'].toc[r.f - 1][0];
    const [, m, d] = r.d.split('-');
    assert(ft.includes(['', '', '', '', '', 'May', 'June', 'July', 'August', 'September'][+m] + ' ' + +d + ','), `${id} Farrand day ${ft} vs ${r.d}`);
  }
  const html = LexClauseHistory.render(H, id);
  assert.equal((html.match(/class="ch-q"/g) || []).length, rows.length, `${id} shows every step`);
  const n = rows.filter(r => r.note).length; notes += n;
  assert.equal((html.match(/class="ch-ai"/g) || []).length, n, `${id} labels every AI note`);
  assert(html.includes('Project Gutenberg') && html.includes('Internet Archive'), `${id} credits its sources`);
  for (const m of html.matchAll(/href="#\/library\/book\/madison\/(\d+)\?p=(\d+)"/g)) assert(ch(+m[1]).b[+m[2]], `${id} link ${m[0]}`);
}
assert.equal(LexClauseHistory.render(H, 'am1-speech'), '', 'amendments have no section');
console.log(`clause history ok: ${articles.length} clauses, ${events} steps, ${notes} AI notes`);
