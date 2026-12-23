// Administrative law search (docs/app-admin-search.js) and court rulings on regulations (docs/app-reg-treatment.js).
// Run: node tests/admin-search.cjs
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
global.window = { LexCore: { app: {}, esc: String, fmt: String, fmtDate: d => d } };
global.location = { hash: '' };
require('../docs/app-admin-search.js');
require('../docs/app-reg-treatment.js');
const { goTo, spans, draw } = window.LexAdmin._test, to = q => goTo(q).map(x => x[0]);

// a citation typed into the box opens the record; words that only look like one don't
assert.deepEqual(to('8 CFR 1003.1'), ['#/code/cfr/8/1003?s=1003.1']);
assert.deepEqual(to('40 C.F.R. Part 98'), ['#/code/cfr/40/98']);
assert.deepEqual(to('42 U.S.C. § 7411'), ['#/code/42/7411']);
assert.deepEqual(to('27 I&N Dec. 316'), ['#/code/agency/bia?q=27%20I%26N%20Dec.%20316']);
assert.deepEqual(to('RIN 1870-aa16'), ['#/code/fedreg/rin/1870-AA16']);
assert.deepEqual(to('EPA-HQ-OAR-2023-0234'), ['#/code/fedreg/docket/EPA-HQ-OAR-2023-0234']);
assert.deepEqual(to('WC Docket No. 23-320'), ['#/code/fedreg/docket/23-320']);
assert.deepEqual(to('E.O. 13,769'), ['#/code/fedreg?eo=13769']);
for (const q of ['whistleblower retaliation', '2020 rules', 'covid-2019', 'net neutrality']) assert.deepEqual(to(q), []);

// years narrow a kind's run of records; a year with none still starts at the next one
const F = { ranges: { bia: [0, 100], mspb: [100, 200] }, years: { bia: [[2000, 0], [2002, 40], [2003, 70]] } };
assert.deepEqual(spans(F, ['bia'], 2001, 2002), [[40, 70]]);
assert.deepEqual(spans(F, ['bia'], 2004, 0), [[100, 100]]);
assert.deepEqual(spans(F, ['mspb'], 0, 0), [[100, 200]]);

// a proposed rule is never shown as law
const row = k => draw({ id: 'rules', row: ['Title', k, '2024-1', '2024-05-14', '89 FR 1', 0, 3, ['', 'EPA', ['40/98'], ['2060-AV83'], 'Final rule.']] });
assert.ok(row('P').includes('Proposed rule: not law') && !row('P').includes('>Final rule<'));
assert.ok(row('R').includes('Cited in 3 court decisions') && row('R').includes('#/code/admin/cited/fr/2024-1'));

// state boards' decisions open at their own address
const dec = k => draw({ id: 'decisions', row: ['Name', k, '2024-1', '2024-05-14', 'No. 1', 0, 0, ''] });
assert.ok(dec('wvgb').includes('#/code/state-agency/wvgb/2024-1') && dec('wvgb').includes('West Virginia'));
assert.ok(dec('bia').includes('#/code/agency/bia/2024-1'));

// the published rulings: a known outcome, a quotation, and a case the site can open
const f = path.join(__dirname, '../docs/data/reg-treatment.js');
eval(fs.readFileSync(f, 'utf8'));
const R = window.REG_TREATMENT.rows;
assert.ok(R.length > 20);
for (const r of R) assert.ok(r.length === 12 && 'vpu'.includes(r[3]) && /^(sc|cadc|cafc|ca\d+)$/.test(r[4]) && /^\d{4}-\d\d-\d\d$/.test(r[6]) && r[9].length > 20, r[7]);
console.log(`admin search: ok; ${R.length} rulings on regulations`);
