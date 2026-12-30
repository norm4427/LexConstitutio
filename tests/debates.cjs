// Where scholars disagree (data/scholar_debates.json -> scripts/build_scholar_debates.py -> docs/data/scholar-debates.js, docs/app-debates.js).
// Run: node tests/debates.cjs
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const app = { innerHTML: '' }, asked = [];
const el = id => ({ scrollIntoView() { asked.push(id); }, focus() {} });
const document = { title: '', head: { appendChild() {} }, createElement: () => ({}), getElementById: id => id === 'sd-css' || app.innerHTML.includes(`id="${id}"`) ? el(id) : null };
const window = {
  lcUrl: f => f,
  LexCore: {
    app, esc, fmtDate: d => d, articleTabs: a => `<nav data-tab="${a}"></nav>`, journalAbbr: () => 'Const. Comment.', journalName: () => 'Constitutional Commentary',
    hashFor: (p, o) => { const q = new URLSearchParams(o).toString(); return '#/' + p + (q ? '?' + q : ''); },
    withData: (list, cb) => cb(...list.map(([, g]) => window[g])),
  },
};
const load = f => new Function('window', 'document', 'requestAnimationFrame', fs.readFileSync(path.join(D, f), 'utf8'))(window, document, f2 => f2());
['data/scholar-debates.js', 'data/scholar-debate-links.js', 'app-debates.js'].forEach(load);
const S = window.SCHOLAR_DEBATES, L = window.SCHOLAR_DEBATE_LINKS, V = window.LexDebates, P = o => new URLSearchParams(o);

// the list: every question, linked, with every position
V.view(['debates'], P());
for (const d of S.d) {
  assert(app.innerHTML.includes(`href="#/debates/${d.id}"`), `${d.id}: on the list`);
  for (const p of d.pos) assert(app.innerHTML.includes(esc(p.t)), `${d.id}: ${p.t}`);
}

assert(app.innerHTML.includes('<dd>Van Alstyne</dd>'), 'a two-word surname is shown whole');
assert(app.innerHTML.includes('<dd>Brown</dd>') && !app.innerHTML.includes('<dd>der '), 'the end of a first name (Alexander Brown) is not taken for part of the surname');

// each question: every article linked, every quotation shown whole, every summary labeled as AI's, nothing undefined
let quotes = 0;
for (const d of S.d) {
  V.view(['debates', d.id], P());
  const h = app.innerHTML;
  assert(!/undefined|\[object|NaN/.test(h), `${d.id}: a missing value shows on the page`);
  assert(d.pos.length >= 2, `${d.id}: needs two sides`);
  for (const p of d.pos) for (const [id, sum, qs] of p.w) {
    assert(S.a[id], `${d.id}: article ${id}`);
    assert(h.includes(`href="#/article/${id}"`), `${d.id}: links ${id}`);
    assert(h.includes(`${esc(sum)} <span class="sd-ai"`), `${d.id}: the summary of ${id} is labeled as AI's`);
    for (const [t] of qs) { quotes++; assert(h.includes(esc(t)), `${d.id}: quotation from ${id}`); }
    assert.equal(L.a[id].includes(d.id), true, `${id}: the article page links ${d.id}`);
  }
  for (const [open, close] of [['<section', '</section>'], ['<article', '</article>'], ['<div', '</div>'], ['<ul', '</ul>'], ['<p', '</p>'], ['<a ', '</a>']])
    assert.equal(h.replace(/<path|<pre/g, '').split(open).length, h.split(close).length, `${d.id}: ${open} left open`);
  for (const x of d.doctrines) assert(L.d[x].includes(d.id) && h.includes(`#/doctrines/${x}`), `${d.id}: doctrine ${x}`);
}
assert(quotes >= 60, 'the first set has at least 60 quotations');

// a link to one article's answer opens at it; an unknown question says so; text is escaped
const d0 = S.d[0], w0 = d0.pos[1].w[0][0];
V.view(['debates', d0.id], P({ a: w0 })); assert.equal(asked.pop(), 'sd-' + w0);
V.view(['debates', d0.id], P({ p: '2' })); assert.equal(asked.pop(), 'sd-p2');
V.view(['debates', 'no-such-question'], P()); assert(app.innerHTML.includes('Question not found'));
const keep = d0.q; d0.q = '<img src=x onerror=1>'; V.view(['debates', d0.id], P()); assert(!app.innerHTML.includes('<img')); d0.q = keep;

console.log(`debates: ${S.d.length} questions, ${quotes} quotations shown`);
