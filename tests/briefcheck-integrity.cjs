// Run in the checkout with node tests/briefcheck-integrity.cjs.
// --audit also enumerates every local court of appeals reporter index entry.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
global.window = {};
require('../docs/app-briefcheck.js');
require('../docs/app-briefcheck-more.js');
require('../docs/app-writer-sources.js');
const T = window.LexBriefCheck._test, M = window.LexBriefMore._test;
const typed = window.LexWriterSources.typed;
const entries = [[113, ['a', 'Roe v. Wade']], [179, ['b', 'Doe v. Bolton']], [224, ['c', 'Railway']]];
const I = { vol: new Map([[410, entries]]), byCite: new Map(entries.map(([page, e]) => [`410 U.S. ${page}`, e])) };
const failures = [];
let count = 0;
function check(input, actual, expected) {
  count++;
  try { assert.deepEqual(actual, expected); }
  catch { failures.push({input, actual, expected}); }
}

// Each result records checked pins, potential problems and pins left for the reader.
for (const [text, expected] of [
  ['410 U.S. 113, 153 (1973)', [1, 0, 0]],
  ['410 U.S. 113, 93 S. Ct. 705 (1973)', [0, 0, 0]],
  ['410 U.S. 113, 35 L. Ed. 2d 147', [0, 0, 0]],
  ['410 U.S. 113, 410 U.S. 179', [0, 0, 0]],
  ['410 U.S. 113, 180.', [1, 1, 0]],
  ['410 U.S. 113, 151–53.', [1, 0, 0]],
  ['410 U.S. 113, 153–141.', [1, 1, 0]],
  ['410 U.S. 113, 153–80.', [1, 1, 0]],
  ['410 U.S. 113, 179 (1973)', [0, 0, 1]],
  ['410 U.S. 224, 999 (1973)', [0, 0, 1]],
  ['410 U.S. 113. 410 U. S., at 182.', [1, 1, 0]],
  ['410 U.S. 113. 410 U.S. at 112.', [1, 1, 0]],
  ['410 U.S. at 153. 410 U.S. 113, 155 (1973).', [1, 0, 1]],
  ['410 U.S. 113. 410 U.S. 179. 410 U.S. at 153.', [1, 0, 0]]
]) {
  const P = T.pinIssues(text, I);
  check(text, [P.checked, P.issues.length, P.unchecked?.length ?? 0], expected);
}

const sections = [
  ['42 U.S.C. § 1983', '42/1983'],
  ['42 USC 1983', '42/1983'],
  ['5 U.S.C. 552(a)(1)', '5/552'],
  ['18 usc § 922(g)(1)', '18/922'],
  ['42 U.S.C. § 2000bb-1(a)', '42/2000bb-1'],
  ['42 U.S.C. § 300gg–91(b)(1)', '42/300gg-91'],
  ['42 U.S.C. § 1396a(a)(10)', '42/1396a'],
  ['42 U.S.C. § 2000e-2(a)', '42/2000e-2'],
  ['42 U.S.C. § 123abcd', null],
  ['42 U.S.C. §§ 1981–1983', null],
  ['410 U.S. 113', null]
];
for (const [text, key] of sections)
  check(text, T.uscCites(text).map(u => u.title + '/' + u.sec), key ? [key] : []);

const q = '"The language used in this passage." ';
for (const [text, expected] of [
  ['809 F.3d 721. ' + q + '809 F.3d at 729.', 721],
  ['809 F.3d 721. 809 F.3d 101. ' + q + '809 F.3d at 729.', null],
  ['809 F.3d 721. 809 F.3d 101. ' + q + '809 F.3d at 111.', 101],
  ['809 F.3d 721. 809 F.3d 721. ' + q + '809 F. 3d, at 729.', 721],
  ["350 F. App'x 11. " + q + '350 F. App’x at 15.', 11],
  ['410 U.S. 113. 410 U.S., at 153. ' + q + 'Id. at 160.', 113],
  ['410 U.S. 113. ' + q + 'Id. at 10.', null],
  ['410 U.S. 113. ' + q + 'Id. at 180.', null],
  ['410 U.S. 113. ' + q + 'Id. at 170–80.', null],
  ['410 U.S. 113. 410 U.S. at 180. ' + q + 'Id. at 160.', null],
  ['410 U.S. 113. ' + q + 'Id. at ¶ 9.', null],
  ['410 U.S. 113. Smith, supra note 3. ' + q + 'Id. at 155.', null],
  ['410 U.S. 113. 90 F. Supp. 2d 100. ' + q + 'Id. at 155.', null],
  ['18 U.S.C. § 922. ' + q + 'Id. § 924(b).', null],
  ['18 U.S.C. § 922. ' + q + 'Id. § 922(b).', '18/922'],
  ['18 U.S.C. § 1001. 26 U.S.C. § 1001. ' + q + '§ 1001(a).', null],
  ['18 USC 922. ' + q + '§ 922(g)(1).', '18/922']
]) {
  const rows = M.quotes(text, M.cites(text, typed, I));
  check(text, rows.map(r => r.src.x?.id ?? r.src.page), expected == null ? [] : [expected]);
}
check('parallel reporter', T.quotesIn(q + '410 U.S. 113, 93 S. Ct. 705.', I).map(x => x.pin), [null]);
check('intervening Id.', T.quotesIn(q + 'Id. at 151. See also 410 U.S. 179.', I).length, 0);
check('intervening circuit', T.quotesIn(q + '809 F.3d 721. See 410 U.S. 113.', I).length, 0);
const opinion = {ops:[{p:[['unconstitutional limits extend beyond the courts.']]}]};
for (const [phrase, status] of [['constitutional limits extend', 'missing'], ['limits extend bey', 'missing'], ['limits extend beyond', 'found']])
  check(phrase, T.matchQuote(opinion, phrase).status, status);
const CC = {f4th: {f:['ca3-2021','ca4-2021'], v:{4:[[213,0,0],[213,1,1],[290,1,2],[290,1,3],[300,0,4]]}}};
for (const [cite, expected] of [['4 F.4th 213', '?'], ['4 F.4th 213 (4th Cir. 2021)', 'ca4-2021'],
  ['4 F.4th 213 (3d Cir. 2021)', 'ca3-2021'], ['4 F.4th 213 (9th Cir. 2021)', '?'],
  ['4 F.4th 290 (4th Cir. 2021)', '?'], ['4 F.4th 300', 'ca3-2021']]) {
  const h = T.lookupLower(T.parseLower({cite}), CC);
  check(cite, h.ambiguous ? '?' : h.fy, expected);
}
console.log(`Brief checker: ${count-failures.length}/${count} targeted cases passed.`);
if (failures.length) { console.error(failures); process.exitCode = 1; }

function audit() {
  const dir = path.join(__dirname, '../docs/data/circuit-cites');
  const totals = {rows:0, unique:0, shared:0, firstMatch:0, qualified:0};
  for (const file of fs.readdirSync(dir).filter(f => f.endsWith('.js'))) require(path.join(dir,file));
  for (const [key, R] of Object.entries(window.CIRCUIT_CITES)) {
    let collisions = 0;
    for (const [vol, pages] of Object.entries(R.v)) {
      const groups = new Map();
      for (const [page, i, j] of pages) {
        totals.rows++;
        if (!groups.has(page)) groups.set(page, []);
        groups.get(page).push([R.f[i],j]);
      }
      for (const [page, rows] of groups) {
        const p = {key,vol,page}, h = T.lookupLower(p,window.CIRCUIT_CITES);
        if (rows.length === 1) {
          assert.deepEqual([h.fy,h.ei,h.exact], [...rows[0],true]);
          totals.unique++;
          continue;
        }
        collisions++; totals.shared++;
        if (h.exact) totals.firstMatch++;
        for (const fy of new Set(rows.map(x => x[0]))) {
          const [court, year] = fy.split('-'), candidates = rows.filter(x => x[0] === fy);
          const a = T.lookupLower({...p, court, year:+year},window.CIRCUIT_CITES);
          if (candidates.length === 1 && a.exact && a.fy === fy && a.ei === candidates[0][1]) totals.qualified++;
          if (!h.exact) assert.equal(!!a.exact, candidates.length === 1);
        }
      }
    }
    console.log(key, collisions, 'shared citations');
  }
  console.log(totals);
  assert.equal(totals.firstMatch, 0, 'a shared citation was treated as an exact match');
}
if (process.argv.includes('--audit')) audit();
