// Circuit splits tied to clauses and doctrines (scripts/build_split_links.py -> docs/data/split-links.js): every id
// exists, the copied question and counts match splits.js, and the tags hold for splits a reader would check.
// Run: node tests/split-links.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };

const L = load('data/split-links.js', 'SPLIT_LINKS');
const S = load('data/splits.js', 'SPLITS');
const X = load('data/clause-xwalk.js', 'CLAUSE_XWALK');
const DI = load('data/doctrines-index.js', 'DOCTRINES_INDEX');
const byId = new Map(S.s.map(x => [x.id, x]));
const dids = new Set(DI.d.map(r => r[0])), parent = new Map(DI.d.map(r => [r[0], r[6]]));
const n = Object.keys(L.s).length;
assert.ok(n > 150 && n < S.s.length, 'linked splits: ' + n);
for (const [id, r] of Object.entries(L.s)) {
  const x = byId.get(id);
  assert.ok(x, id);
  assert.equal(r.length, 8, id);
  assert.ok(r[0].length || r[1].length || r[6].length || r[7].length || L.cited[id], id + ' empty');
  for (const u of r[6]) assert.match(u, /^\d{1,2}\/\d+[A-Za-z]?(?:-\d+[A-Za-z]?)?$/, `${id}: section ${u}`);
  for (const a of r[7]) assert.ok(L.acts[a], `${id}: act ${a}`);
  for (const c of r[0]) assert.ok(X.c[c] || X.u[c], `${id}: clause ${c}`);
  for (const c of r[0]) if (X.u[c]) assert.ok(!r[0].some(o => X.u[c].includes(o)), `${id}: ${c} kept beside a clause under it`);
  for (const d of r[1]) assert.ok(dids.has(d), `${id}: doctrine ${d}`);
  for (const d of r[1]) assert.ok(!r[1].includes(parent.get(d)) || !parent.get(d), `${id}: ${d} beside its parent`);
  assert.equal(r[2], x.q, id + ' question');
  assert.equal(r[3], x.sides.filter(s => s.c.length).map(s => s.c.length).join(' to '), id + ' score');
  assert.equal(r[5], x.sc.length ? 1 : 0, id + ' resolved');
}
// Independently verify each reviewed suggestion against the exact decisions and curated doctrine cases.
assert.deepEqual(L.cited, require('../data/split_citations.json'));
const doctrines = load('data/doctrines.js', 'DOCTRINES').d;
for (const [id, tags] of Object.entries(L.cited)) {
  const x = byId.get(id);
  assert.ok(['constitutional', 'procedural'].includes(x.kind));
  const sc = new Set();
  for (const [i, court, date] of x.ds) {
    const key = court + '-' + date.slice(0, 4);
    const row = load('data/circuit-index/' + key + '.js', 'CIRCUIT_IX')[key].find(r => r.i === i);
    for (const c of row.sc) sc.add(c);
  }
  for (const [d, cases] of Object.entries(tags)) {
    assert.ok(dids.has(d) && !L.s[id][1].includes(d), id + ' separate doctrine ' + d);
    assert.ok(new Set(cases).size >= 2);
    const curated = doctrines.find(r => r.id === d).cases.filter(([, bits]) => bits & 1).map(([c]) => c);
    for (const c of cases) assert.ok(sc.has(c) && curated.includes(c), id + ' evidence ' + c);
  }
}
assert.ok(L.cited.sp10732127['school-speech'] && !L.cited.sp10732127['campaign-finance']);
assert.ok(L.cited.sp4899735['digital-privacy'] && L.s.sp4899735[1].includes('fourth-amendment'));
// spot checks, each read against the split's question
const has = (id, c, d) => { const r = L.s[id]; assert.ok(r, id); if (c) assert.ok(r[0].includes(c), `${id} has ${c}: ${r[0]}`); if (d) assert.ok(r[1].includes(d), `${id} has ${d}: ${r[1]}`); };
const lacks = (id, x) => { const r = L.s[id]; assert.ok(!r || (!r[0].includes(x) && !r[1].includes(x)), `${id} lacks ${x}`); };
has('sp10036119', 'fourth-amendment', 'digital-privacy');   // geofence warrants
has('sp4424379', 'establishment', 'establishment');         // legislative prayer
has('sp2784777', 'free-exercise');                          // "First Amendment's free exercise clause": not am1 as well
assert.ok(!L.s.sp2784777[0].includes('am1'));
has('sp9448342', null, 'bivens');
has('sp2833599', 'due-process-5');                          // federal sentencing, § 2255: Fifth, not Fourteenth
lacks('sp3158129', 'standing');                             // "standing" to challenge a search is Fourth Amendment, not Article III
lacks('sp10266389', 'fourth-amendment');                    // Title IX split whose opinions mention the Fourth Amendment in passing
lacks('sp3010558', 'punitive-damages');                     // dischargeability of punitive damages in bankruptcy
// U.S. Code sections and Acts named in the question or sides
const ST = load('data/statutes.js', 'STATUTES');
for (const [a, [n, lead]] of Object.entries(L.acts)) { const x = ST.statutes.find(y => y.id === a); assert.ok(x && x.n === n, a); if (lead) assert.ok(x.link.url.endsWith('/' + lead), a + ' lead'); }
const sec = (id, u) => assert.ok((L.s[id] || [, , , , , , []])[6].includes(u), `${id} cites ${u}`);
sec('sp5044093', '28/2254');            // "28 U.S.C. § 2254(e)(1)"
sec('sp4795622', '28/1291');            // "section 1291 of Title 28"
sec('sp10329207', '42/1983');           // bare "§ 1983"
sec('sp10804324', '8/1252');
assert.ok(!L.s.sp173490 || !L.s.sp173490[6].some(u => /1B1/.test(u)), 'Guidelines sections are not Code sections');
const actsOf = id => (L.s[id] || [, , , , , , , []])[7];
assert.ok(actsOf('sp10266389').includes('title9'), 'Title IX split on the Title IX statute');
assert.ok(!Object.values(L.s).some(r => r[7].includes('commact') && r[7].includes('sca') && /Stored Communications Act/.test(r[2]) && !/[^d] Communications Act/.test(r[2].replace(/Stored Communications Act/g, ''))), 'Stored Communications Act is not the Communications Act');
// the pages that read it
const circ = fs.readFileSync(path.join(D, 'app-circuits.js'), 'utf8'), doc = fs.readFileSync(path.join(D, 'app-doctrines.js'), 'utf8');
assert.ok(circ.includes("loadData('split-links', 'SPLIT_LINKS')") && circ.includes('aboutRow(x)'), 'split page shows the tags');
assert.ok(doc.includes('renderSplits(document.getElementById(\'dc-splits\')'), 'doctrine page lists splits');
const code = fs.readFileSync(path.join(D, 'app-code.js'), 'utf8');
assert.ok(code.includes('mountSplits(document.getElementById(\'code-splits\'), t, k)'), 'Code section page lists splits');
console.log(`split-links ok: ${n} splits tagged`);
