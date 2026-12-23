// Precedent survival (scripts/build_survival.py -> docs/data/survival.js, docs/app-survival.js).
// Run: node tests/survival.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const D = path.join(__dirname, '..', 'docs');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const app = { innerHTML: '' };
const window = {
  LexCore: {
    app, esc, fmt: n => Number(n).toLocaleString('en-US'),
    hashFor: (p, o) => '#/' + p + '?' + new URLSearchParams(Object.entries(o).filter(([, v]) => v != null)).toString(),
    scotusTabs: a => `<nav data-tab="${a}"></nav>`,
    withData: (list, cb) => cb(...list.map(([, g]) => window[g])),
  },
};
new Function('window', fs.readFileSync(path.join(D, 'data', 'survival.js'), 'utf8'))(window);
new Function('window', fs.readFileSync(path.join(D, 'app-survival.js'), 'utf8'))(window);
const S = window.SURVIVAL, V = window.LexSurvival;

// 1. the data: every group, every endpoint
const ENDS = ['o', 'od', 'odl'];
assert(fs.statSync(path.join(D, 'data', 'survival.js')).size < 200000, 'survival.js should stay small');
assert(S.g.all.o.n > 25000, 'every decision on the site is in the population');
for (const [g, byEnd] of Object.entries(S.g)) {
  let prevE = -1;
  for (const ep of ENDS) {
    const x = byEnd[ep];
    assert(x.e <= x.n, `${g}/${ep}: more events than decisions`);
    assert(x.e >= prevE, `${g}/${ep}: a wider endpoint can't have fewer events`);
    prevE = x.e;
    let last = 0;
    for (const [t, p, lo, hi] of x.k || []) {
      assert(t >= 0 && p >= last, `${g}/${ep}: the share met the end never falls`);
      assert(lo <= p && p <= hi && hi <= 10000, `${g}/${ep}: interval around the estimate`);
      last = p;
    }
    if (x.k) assert(x.e >= 3, `${g}/${ep}: curve drawn for too few events`);
    for (const [t, v, r] of x.m) {
      if (r === 0) assert.equal(v, null, `${g}/${ep}: no estimate past the longest follow-up`);
      else if (x.k) {
        const step = x.k.filter(s => s[0] <= t).pop();
        assert.equal(v, step ? step[1] : 0, `${g}/${ep}: the table agrees with the curve at ${t} years`);
      }
    }
  }
}
// events list agrees with the group counts
const count = kinds => S.ev.filter(e => Object.keys(e[7]).some(k => kinds.includes(k))).length;
assert.equal(count('rp'), S.g.all.o.e);
assert.equal(count('rpd'), S.g.all.od.e);
assert.equal(count('rpdl'), S.g.all.odl.e);
// known cases: Plessy (1896) overruled by Brown (1954), decided by the Fuller Court
const plessy = S.ev.find(e => e[0] === '1850-1900/163us537');
assert(plessy && plessy[4] === 'Fuller' && plessy[7].r[0] === 1954, 'Plessy v. Ferguson: Fuller Court, overruled 1954');
assert.equal(S.by[plessy[7].r[1]][0], 'Brown v. Board of Education');
// every event names an existing area, court and doctrine
const courts = new Set(S.courts.map(c => c[0])), docs = new Set(S.docs.map(d => d[0]));
for (const e of S.ev) {
  assert(courts.has(e[4]), `${e[1]}: unknown court ${e[4]}`);
  assert(!e[5] || S.areas[e[5]], `${e[1]}: unknown area`);
  for (const d of e[6]) assert(docs.has(d), `${e[1]}: unknown doctrine ${d}`);
  for (const [k, v] of Object.entries(e[7])) assert(v[0] >= e[3] && 'rpdl'.includes(k), `${e[1]}: event before the decision`);
}

// 2. the page renders for every view, with no gaps
for (const end of ENDS) for (const by of ['court', 'area', 'doc']) {
  V.view(new URLSearchParams({ end, by }));
  const h = app.innerHTML;
  assert(!/undefined|NaN|\[object/.test(h), `${end}/${by}: a value is missing from the page`);
  assert(/<svg[^>]*viewBox/.test(h) && /class="sv-line sv-base"/.test(h), `${end}/${by}: chart drawn`);
  assert((h.match(/class="sv-line sv-c\d"/g) || []).length >= 1, `${end}/${by}: default groups drawn`);
  assert(!/\sd="[^"]*[^-\d.,MHVLZ "][^"]*"/.test(h.replace(/<title>[^<]*<\/title>/g, '')), `${end}/${by}: path data is clean`);
  assert(h.includes('says nothing') || h.includes('say nothing'), 'the page says it is not a verdict on one case');
  if (end === 'odl') assert(h.includes('AI-checked'), 'limited events carry the AI mark');
  assert(h.includes('href="#/survival?court=ca"'), 'a switch to the courts of appeals');
}
// picking groups: up to four, unknown keys ignored
V.view(new URLSearchParams({ by: 'area', g: 'area:1,area:3,nope' }));
assert.equal((app.innerHTML.match(/class="sv-line sv-c\d"/g) || []).length, 2);
assert(app.innerHTML.includes('The decisions in Criminal Procedure, First Amendment'));
V.view(new URLSearchParams({ g: '' }));
assert.equal((app.innerHTML.match(/class="sv-line sv-c\d"/g) || []).length, 0, 'an empty pick draws only all decisions');
assert.equal(V._test.niceMax(130), 200);
assert.equal(V._test.pc(0), '0.00%');
assert.equal(V._test.pc(1234), '12.3%');
console.log('survival: ok', Object.keys(S.g).length, 'groups,', S.ev.length, 'decisions with an event');
