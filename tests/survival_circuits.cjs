// Precedent survival, courts of appeals (scripts/build_survival_circuits.py -> docs/data/survival-circuits.js,
// docs/app-survival.js with ?court=ca). Run: node tests/survival_circuits.cjs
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
new Function('window', fs.readFileSync(path.join(D, 'data', 'survival-circuits.js'), 'utf8'))(window);
new Function('window', fs.readFileSync(path.join(D, 'app-survival.js'), 'utf8'))(window);
const S = window.SURVIVAL_CA, V = window.LexSurvival;

// 1. the data
const ENDS = ['o', 'od', 'odl'], IN = { o: 'rp', od: 'rpds', odl: 'rpdsl' };
assert(fs.statSync(path.join(D, 'data', 'survival-circuits.js')).size < 300000, 'survival-circuits.js should stay small');
assert(S.g.all.o.n > 50000, 'every published decision since 2010 is in the population');
assert.equal(S.courts.length, 13, 'all thirteen courts of appeals');
assert.deepEqual(S.ms, S.g.all.o.m.map(m => m[0]));
for (const [g, byEnd] of Object.entries(S.g)) {
  let prevE = -1;
  for (const ep of ENDS) {
    const x = byEnd[ep];
    assert(x.e <= x.n, `${g}/${ep}: more events than decisions`);
    assert(x.e >= prevE, `${g}/${ep}: a wider endpoint can't have fewer events`);
    prevE = x.e;
    let last = 0;
    for (const [t, p, lo, hi] of x.k || []) {
      assert(t > 0 && p >= last, `${g}/${ep}: the share met the end never falls`);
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
// the circuits add up to all decisions; the periods too
for (const ep of ENDS) {
  const sum = (pre) => Object.keys(S.g).filter(k => k.startsWith(pre)).reduce((a, k) => a + S.g[k][ep].e, 0);
  assert.equal(sum('court:'), S.g.all[ep].e, `${ep}: circuits add up`);
  assert.equal(sum('period:'), S.g.all[ep].e, `${ep}: periods add up`);
  const who = Object.values(S.who[ep]).reduce((a, b) => a + b, 0), dated = Object.values(S.dated[ep]).reduce((a, b) => a + b, 0);
  assert.equal(who, S.g.all[ep].e, `${ep}: who-did-it covers every event`);
  assert.equal(dated, S.g.all[ep].e, `${ep}: every event is dated one way`);
  const count = S.ev.filter(e => Object.keys(e[6]).some(k => IN[ep].includes(k))).length;
  assert.equal(count, S.g.all[ep].e, `${ep}: the list agrees with the counts`);
}
for (const e of S.ev) {
  assert(S.courts.includes(e[4]) && e[3] >= S.from, `${e[1]}: court and date in range`);
  for (const [k, v] of Object.entries(e[6])) {
    assert('rpdsl'.includes(k) && v[0] > e[3] && v[0] <= S.end, `${e[1]}: event after the decision and within the data`);
    assert('sc enbanc same other none'.split(' ').includes(v[1]) && 'nybu'.includes(v[4]), `${e[1]}: who and dating`);
    for (const r of [v[2], v[3]]) if (r) assert(S.by[r], `${e[1]}: later decision ${r} named`);
  }
}
// known cases: Bryant v. Warden (11th Cir. 2013) overruled en banc by McCarthan (2017); Simmons v. Navajo County (9th Cir.
// 2010) overruled in part by Castro v. County of Los Angeles (en banc 2016)
const find = cite => S.ev.find(e => e[2] === cite);
const bryant = find('738 F.3d 1253');
assert(bryant && bryant[6].r && bryant[6].r[1] === 'enbanc' && bryant[6].r[0] === '2017-03-14', 'Bryant: overruled en banc in McCarthan');
assert(/McCarthan/.test(S.by[bryant[6].r[2]][0]));
const simmons = find('609 F.3d 1011');
assert(simmons && simmons[6].p && simmons[6].p[0] === '2016-08-15' && simmons[6].p[1] === 'enbanc', 'Simmons: in part by Castro en banc');
// a Supreme Court reversal of the same case is not an overruling: Hughes v. Kisela (9th Cir. 2016), reversed in 2018
assert(!find('862 F.3d 775'), 'Hughes v. Kisela: Supreme Court review of the same case left out');

// 2. the page renders for every view, with no gaps
for (const end of ENDS) for (const by of ['court', 'period', 'clause']) {
  V.view(new URLSearchParams({ court: 'ca', end, by }));
  const h = app.innerHTML;
  assert(!/undefined|NaN|\[object|Invalid Date/.test(h), `${end}/${by}: a value is missing from the page`);
  assert(/<svg[^>]*viewBox/.test(h) && /class="sv-line sv-base"/.test(h), `${end}/${by}: chart drawn`);
  assert((h.match(/class="sv-line sv-c\d"/g) || []).length >= 1, `${end}/${by}: default groups drawn`);
  assert(!/\sd="[^"]*[^-\d.,MHVLZ "][^"]*"/.test(h.replace(/<title>[^<]*<\/title>/g, '')), `${end}/${by}: path data is clean`);
  assert(h.includes('say nothing about whether any one decision'), 'the page says it is not a verdict on one case');
  assert(h.includes('Who did it') && h.includes('The Supreme Court'), 'who-did-it breakdown');
  assert(h.includes('court=ca'), 'links keep the court');
  if (end === 'odl') assert(h.includes('AI-checked'), 'limited events carry the AI mark');
}
V.view(new URLSearchParams({ court: 'ca', g: 'court:ca9,court:ca11,nope' }));
assert.equal((app.innerHTML.match(/class="sv-line sv-c\d"/g) || []).length, 2);
assert(app.innerHTML.includes('The decisions in Ninth Circuit, Eleventh Circuit'));
assert(/href="#\/circuit\/ca9\/\d{4}\/\d+"/.test(app.innerHTML), 'decisions link to their circuit pages');
V.view(new URLSearchParams({ court: 'ca', by: 'period', g: 'period:2020' }));
assert(app.innerHTML.includes('Decided 2020–'));
console.log('survival (courts of appeals): ok', Object.keys(S.g).length, 'groups,', S.ev.length, 'decisions with an event');
