// "At oral argument" on justice pages (docs/app-argument.js mountJustice), drawn from the real docs/data/argstats-terms.js
// into a stand-in element. Run from the repo root: node tests/justice-argument.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
global.document = { querySelector: () => null, createElement: () => ({ dataset: {} }), head: { appendChild() {} } };
global.location = { hash: '#/justice/x' };
const esc = s => String(s).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
const load = (file, name) => { const w = {}; new Function('window', fs.readFileSync(file, 'utf8'))(w); return w[name]; };
const T = load('docs/data/argstats-terms.js', 'ARGSTATS_TERMS');
const J = load('docs/data/justices.js', 'JUSTICES');
global.window = { lcUrl: p => p, LexCore: { app: {}, esc, fmt: n => Number(n).toLocaleString('en-US'), loadData: () => Promise.resolve(T), loadScriptOnce() {}, fmtDate: d => d,
  hashFor: (r, p) => '#/' + r + '?' + new URLSearchParams(p) } };
require('../docs/app-argument.js');
const { mountJustice, _test: { justiceRows } } = window.LexArgument;
const el = () => ({ isConnected: true, innerHTML: '', removed: false, remove() { this.removed = true; } });
const tick = () => new Promise(r => setTimeout(r, 10));
const J_ = id => J.justices.find(j => j.id === id);

(async () => {
  // Jackson (Ketanji Brown): from October Term 2022 on, every Term she spoke; her figures match the Term table
  let e = el(); mountJustice(e, J_('ketanji-brown-jackson')); await tick();
  assert(!e.removed && /At oral argument/.test(e.innerHTML), 'Jackson shown');
  assert.match(e.innerHTML, /from October Term 2022/);
  const r25 = justiceRows(T, 'JACKSON').find(r => r.t === '2025'), a = T['2025'].j.JACKSON;
  assert.equal(Math.round(r25.wpa), Math.round(a[1] / a[0]));
  assert.equal(r25.rank, 1, 'most words per argument in OT 2025');
  assert.match(e.innerHTML, new RegExp('<td>' + Math.round(a[1] / a[0]).toLocaleString('en-US') + ' <small>1st of 9</small>'));
  // the 1940s Justice Robert H. Jackson must not match the same surname
  e = el(); mountJustice(e, J_('robert-h-jackson')); await tick();
  assert(e.removed, 'Robert H. Jackson: no section');
  // Thomas: the Terms on the bench without a word at argument are rows too (0 of N), not left out
  const th = justiceRows(T, 'THOMAS', J_('clarence-thomas'));
  assert.equal(th[0].t, '2004'); assert.equal(th[0].spoke, 0); assert.equal(th.filter(r => !r.spoke).length, 11);
  e = el(); mountJustice(e, J_('clarence-thomas')); await tick();
  assert.match(e.innerHTML, /did not speak at argument in 11 of these Terms/);
  // Rehnquist: only October Term 2004, as Chief Justice
  const rr = justiceRows(T, 'REHNQUIST');
  assert.deepEqual(rr.map(r => r.t), ['2004']); assert(rr[0].chief);
  // O'Connor's apostrophe and the parser's stray labels (BREYRE, PRELOGAR) stay out of the bench ranking
  const oc = justiceRows(T, "O'CONNOR"); assert(oc.length >= 1 && oc[0].of <= 9, "O'Connor rows");
  for (const t of Object.keys(T).filter(k => /^\d{4}$/.test(k))) {
    const bench = Object.entries(T[t].j).filter(([, b]) => b[0] >= T[t].n / 3).map(([k]) => k);
    assert(bench.length <= 9 && !bench.some(k => /PRELOGAR|BREYRE|GINSBERG|JUSTICE|BENNETT|PHILLIPS/.test(k)), 'bench ' + t + ': ' + bench);
  }
  // every justice who sat since 2004 gets a section; no earlier justice does
  for (const j of J.justices) {
    const recent = j.roles.some(r => !r.end || +String(r.end).slice(-4) >= 2004);
    e = el(); mountJustice(e, j); await tick();
    assert.equal(!e.removed, recent && !['Burger', 'Blackmun'].includes(j.last), j.id);
  }
  console.log('justice-argument: ok');
})().catch(e => { console.error(e); process.exit(1); });
