/* Appeals decisions the site only describes (docs/app-older.js, scripts/build_older_appeals.py): found by cite and by name, and the
   data whole. Run: node tests/older-appeals.cjs */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert/strict');
const ROOT = path.join(__dirname, '..'), run = f => vm.runInThisContext(fs.readFileSync(f, 'utf8'), { filename: f });
global.window = global;
const seen = new Set();
global.LexCore = {
  esc: s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), fmt: n => String(n), bulkUrl: p => path.join(ROOT, 'site-data', p),
  loadScriptOnce: async f => { if (!seen.has(f)) { seen.add(f); run(f); } },
  loadData: async (n, g) => { run(path.join(ROOT, 'docs', 'data', n + '.js')); return window[g]; },
};
run(path.join(ROOT, 'docs', 'app-older.js'));
const { find, key, at } = window.LexOlder;
(async () => {
  assert.equal(key('578 F.2d 1197'), '578-F.2d-1197');
  assert.equal(key('collin v smith 578 f2d 1197'), '578-F.2d-1197');
  assert.equal(key('270 F. 3d 203 (5th Cir. 2001)'), '270-F.3d-203');
  assert.equal(key('410 U.S. 113'), '');
  assert.equal(key("12 F. App'x 34"), '');
  for (const [q, want] of [['578 F.2d 1197', '578-F.2d-1197'], ['collin v smith', '578-F.2d-1197'], ['Collin v. Smith (7th Cir. 1978)', '578-F.2d-1197'],
    ['united states v. emerson', '270-F.3d-203'], ['silveira v lockyer', '312-F.3d-1052']]) {
    const L = await find(q);
    assert.equal(L[0] && L[0].key, want, q);
  }
  // a name on the other side, a common word or a name nobody has finds nothing
  for (const q of ['zyzzyx v smith', 'qualified immunity', '1 F.2d 1']) assert.equal((await find(q)).length, 0, q);
  // an amended opinion keeps the year it is cited by
  for (const [k, y] of [['312-F.3d-1052', '2002'], ['181-F.3d-1017', '1999'], ['154-F.3d-865', '1998']]) assert.equal((await at(k))[0][2].slice(0, 4), y, k);
  // every record: the parts the page shows, a whole description with its source
  let n = 0, d = 0;
  for (let i = 0; i < 512; i++) {
    run(path.join(ROOT, 'site-data', 'older', 'r', i + '.js'));
    for (const [k, L] of Object.entries(OLDER_R[i])) for (const r of L) {
      n++;
      assert.match(k, /^\d+-F\.(2d|3d|4th)?-\d+$/);
      assert(r[0] && /Cir\.$/.test(r[1]) && /^\d{4}-\d\d-\d\d$/.test(r[2]) && /^\d+$/.test(r[3]) && r[4] >= 3, k);
      for (const x of r[5]) { d++; assert(/^[A-Z].{40,}[.”]$/s.test(x[0]) && x[1] >= 1 && x[2].length && x[2][0][4], `${k}: ${x[0]}`); }
    }
  }
  assert.equal(n, OLDER_META.n);
  assert(at && d > 80000, `${d} descriptions`);
  console.log(`older-appeals: ok (${n} decisions, ${d} descriptions)`);
})().catch(e => { console.error(e); process.exitCode = 1; });
