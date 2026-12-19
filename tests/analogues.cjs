// Historical analogue finder (docs/app-analogues.js, docs/data/analogues.js): the data hangs together, every excerpt is
// word for word in the library text, and the pages render with working links. Run: node tests/analogues.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const D = path.join(__dirname, '..', 'docs');
const load = (f, g) => { const w = {}; new Function('window', fs.readFileSync(path.join(D, f), 'utf8'))(w); return w[g]; };

const A = load('data/analogues.js', 'ANALOGUES');
const ST = load('data/library-statutes.js', 'LIB_STATUTES');
const DOCS = load('data/library-documents.js', 'LIB_DOCUMENTS');
const text = k => k.startsWith('doc:') ? DOCS.find(d => d.id === k.slice(4)).paras : ST.find(s => s.id === k).paras;

// data: every listed act exists, counts agree, every subject has its excerpt file and every excerpt is verbatim
assert.ok(A.subjects.length >= 15);
assert.equal(new Set(A.subjects.map(s => s.id)).size, A.subjects.length);
let checked = 0;
for (const S of A.subjects) {
  assert.ok(A.groups.some(([g]) => g === S.g), S.id + ' group');
  assert.ok(S.note && S.note.length < 400, S.id + ' note');
  const rows = A.list[S.id];
  assert.equal(rows.length, S.n, S.id + ' count');
  const X = load(`data/analogues/${S.id}.js`, 'ANALOGUES_' + S.id);
  assert.deepEqual(Object.keys(X).sort(), rows.map(r => r[0]).sort(), S.id + ' excerpt keys');
  for (const [k, n] of rows) {
    assert.ok(A.acts[k], k);
    assert.ok(A.acts[k].sub.includes(S.id), k + ' sub');
    assert.ok(X[k].length <= Math.min(n, 3));
    const P = text(k);
    for (const [i, sec, t] of X[k]) {
      assert.ok(P[i].includes(t.replace(/^…|…$/g, '')), `${S.id} ${k} ${i} not verbatim`);
      if (sec) assert.ok(P[i].trimStart().startsWith(sec.split(' ')[0]) || /^Sect?/.test(P[i].trimStart()), `${k} ${i} section label`);
      checked++;
    }
  }
  for (const c of S.cases) assert.equal(c.length, 4);
}
assert.ok(checked > 500, 'excerpts checked: ' + checked);
// a few acts that must be where a reader would look for them
const has = (s, re) => A.list[s].some(([k]) => re.test(A.acts[k].t));
assert.ok(has('militia', /more effectually to provide for the National Defence/));
assert.ok(has('arms', /Exportation of Arms and Ammu/i));
assert.ok(has('dangerous', /Alien Enemies/));
assert.ok(has('speech', /punishment of certain crimes/i));   // the Sedition Act's title
assert.ok(has('religion', /Religious Freedom/));
assert.ok(has('slavery', /fugitives from justice/));
assert.ok(!has('ip', /Sale of the Lands/), 'letters patent for land are not patents for inventions');

// render: a tiny stand-in for the page and the app core
const els = {};
const el = id => els[id] || (els[id] = { id, innerHTML: '', addEventListener() {}, querySelectorAll: () => [], querySelector: () => null, value: '' });
global.document = { getElementById: el, createElement: () => ({}), head: { appendChild() {} }, querySelectorAll: () => [] };
global.location = { hash: '#/analogues' };
const app = { innerHTML: '' };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const hashFor = (p, o) => { const q = new URLSearchParams(); for (const [k, v] of Object.entries(o || {})) if (v) q.set(k, v); const s = q.toString(); return '#/' + p + (s ? '?' + s : ''); };
const pending = [];
global.window = { ANALOGUES: A, LIB_STATUTES: ST, LIB_DOCUMENTS: DOCS, LexCore: { app, esc, fmt: n => String(n), hashFor,
  loadData: (n, g) => Promise.resolve(window[g]), loadScriptOnce: src => { const p = Promise.resolve(); pending.push(p); return p; } } };
require(path.join(D, 'app-analogues.js'));

(async () => {
  window.LexAnalogues.view(new URLSearchParams(''));
  await new Promise(r => setTimeout(r, 0));
  for (const S of A.subjects) assert.ok(app.innerHTML.includes(`href="#/analogues?s=${S.id}"`), 'index links ' + S.id);
  assert.ok(app.innerHTML.includes('firearmslaw.duke.edu/repository-of-historical-gun-laws/advanced-search'));

  location.hash = '#/analogues?s=militia';
  window.LexAnalogues.view(new URLSearchParams('s=militia'));
  await new Promise(r => setTimeout(r, 0));
  assert.ok(app.innerHTML.includes('AI-written note'));
  assert.ok(app.innerHTML.includes('Militia Regulations'));
  assert.ok(app.innerHTML.includes('href="#/library/statute/'));
  assert.ok(/#\/case\/[^"]+"><i>District of Columbia v. Heller/.test(app.innerHTML));
  assert.ok(app.innerHTML.includes(`<b>${A.subjects.find(s => s.id === 'militia').n}</b>`));

  location.hash = '#/analogues?s=militia&c=1';
  window.LexAnalogues.view(new URLSearchParams('s=militia&c=1'));
  await new Promise(r => setTimeout(r, 0));
  const first = A.list.militia.filter(([k]) => A.acts[k].c === 1).length;
  assert.ok(app.innerHTML.includes(`<b>${first}</b> acts of`), 'Congress filter');

  location.hash = '#/analogues?q=gunpowder';
  window.LexAnalogues.view(new URLSearchParams('q=gunpowder'));
  await new Promise(r => setTimeout(r, 10));
  const res = els['an-res'].innerHTML;
  assert.ok(/<mark>gun-?powder<\/mark>/i.test(res), 'search marks the word');
  assert.ok(/href="#\/library\/statute\/[^"?]+\?p=\d+"/.test(res), 'search links paragraphs');
  console.log(`analogues: ${A.subjects.length} subjects, ${Object.keys(A.acts).length} acts, ${checked} excerpts verbatim; pages render`);
})().catch(e => { console.error(e); process.exit(1); });
