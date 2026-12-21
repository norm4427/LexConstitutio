/* Historical laws on doctrine and case pages (docs/data/analogue-links.js from scripts/build_analogue_links.py; the
   case-page panel in docs/app.js and renderAnalogues in docs/app-doctrines.js). Run from the repo root:
   node tests/analogue-links.cjs */
const fs = require('fs'), assert = require('assert');
const load = (f, n) => { const w = {}; new Function('window', fs.readFileSync(f, 'utf8'))(w); return w[n]; };
const L = load('docs/data/analogue-links.js', 'ANALOGUE_LINKS'), A = load('docs/data/analogues.js', 'ANALOGUES');
const X = load('docs/data/doctrines-index.js', 'DOCTRINES_INDEX'), S = load('docs/data/scotus-lite.js', 'SCOTUS_LITE');
const docs = new Set(X.d.map(d => d[0])), cases = new Set(S.cases.map(c => c.id)), subj = new Map(A.subjects.map(s => [s.id, s]));
for (const [k, [name, n]] of Object.entries(L.s)) { assert(subj.has(k), k); assert.strictEqual(name, subj.get(k).name); assert.strictEqual(n, subj.get(k).n); }
for (const [d, ks] of Object.entries(L.d)) { assert(docs.has(d), 'doctrine ' + d); ks.forEach(k => assert(L.s[k], k)); }
for (const [c, ks] of Object.entries(L.c)) { assert(cases.has(c), 'case ' + c); ks.forEach(k => assert(subj.get(k).cases.some(x => x[3] === c), c + ' in ' + k)); }
// every leading case the finder names with a case id is linked back
for (const s of A.subjects) for (const x of s.cases || []) if (x[3]) assert((L.c[x[3]] || []).includes(s.id), 'back-link ' + x[3]);
// the pairs that matter most
assert.deepStrictEqual(L.d['second-amendment'], ['militia', 'arms', 'dangerous', 'peace']);
assert.deepStrictEqual(L.c['2023/22-915'], ['arms', 'dangerous', 'peace']);   // Rahimi
assert(!L.d['self-incrimination'] && !L.d['equal-protection'], 'loose corner-topic pairs left out');
const app = fs.readFileSync('docs/app.js', 'utf8'), dc = fs.readFileSync('docs/app-doctrines.js', 'utf8');
assert(/id="case-analogues"/.test(app) && /loadData\('analogue-links', 'ANALOGUE_LINKS'\)/.test(app), 'case hook');
assert(/renderAnalogues\(d\);/.test(dc) && /function renderAnalogues/.test(dc), 'doctrine hook');
console.log(`analogue-links: ok (${Object.keys(L.d).length} doctrine pages, ${Object.keys(L.c).length} case pages)`);
