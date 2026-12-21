/* Learning to research doctrine pages (docs/app.js doctrineLearn / researchLinks, docs/data/doctrine-learn.js from
   scripts/build_doctrine_learn.py): every key is a real Guide topic or Advanced doctrine section, every doctrine is in the
   index, and the links read right. Run from the repo root:  node tests/doctrine-learn.cjs */
const fs = require('fs'), assert = require('assert');
const load = (f, n) => { const w = {}; new Function('window', fs.readFileSync(f, 'utf8'))(w); return w[n]; };
const DL = load('docs/data/doctrine-learn.js', 'DOCTRINE_LEARN'), X = load('docs/data/doctrines-index.js', 'DOCTRINES_INDEX');
const G = load('docs/data/guide.js', 'GUIDE'), A = load('docs/data/advanced.js', 'ADVANCED');
const secs = new Set(A.parts.flatMap(p => p.sections.map(s => p.id + '/' + s.id))), topics = new Set(G.topics.map(t => t.id)), docs = new Set(X.d.map(d => d[0]));
for (const [k, ids] of Object.entries(DL.a)) { assert(secs.has(k), 'section ' + k); ids.forEach(id => assert(docs.has(id), id)); }
for (const [k, ids] of Object.entries(DL.g)) { assert(topics.has(k), 'guide ' + k); ids.forEach(id => assert(docs.has(id), id)); }
// both ways: every pair here is one the doctrine page itself links (doctrines.js guide/adv lists)
const D = load('docs/data/doctrines.js', 'DOCTRINES');
for (const d of D.d) {
  (d.adv || []).forEach(([a]) => assert((DL.a[a] || []).includes(d.id), 'back-link ' + a + ' ' + d.id));
  (d.guide || []).forEach(([g]) => assert((DL.g[g] || []).includes(d.id), 'back-link ' + g + ' ' + d.id));
}
// the helpers in app.js
const src = fs.readFileSync('docs/app.js', 'utf8');
const fn = src.match(/  const researchLinks = [\s\S]*?\.join\(' · '\);\n/)[0];
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const researchLinks = new Function('esc', 'fmt', fn + 'return researchLinks;')(esc, n => Number(n).toLocaleString('en-US'));
const html = researchLinks(DL.a['fundamental-rights/other-fundamental'], X);
assert(/#\/doctrines\/second-amendment/.test(html) && /#\/doctrines\/voting/.test(html) && /cases · /.test(html), html);
assert.strictEqual(researchLinks(['no-such'], X), '');
assert(/id="guide-doctrines"/.test(src) && /doc-research/.test(src), 'hooks in app.js');
console.log(`doctrine-learn: ok (${Object.keys(DL.a).length} sections, ${Object.keys(DL.g).length} Guide topics)`);
