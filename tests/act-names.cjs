/* The act a U.S. Code section belongs to (docs/data/act-names.js, scripts/build_act_names.py). node tests/act-names.cjs */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
global.window = {};
(0, eval)(fs.readFileSync(path.join(__dirname, '../docs/data/act-names.js'), 'utf8'));
const A = window.ACT_NAMES, of = r => { const i = r.indexOf('/'), x = (A.s[r.slice(0, i)] || {})[r.slice(i + 1)]; return x == null ? null : A.n[x]; };
const WANT = { '42/2000e-2': 'Title VII of the Civil Rights Act of 1964', '20/1681': 'Title IX of the Education Amendments of 1972', '5/706': 'Administrative Procedure Act',
  '29/158': 'National Labor Relations Act', '18/922': 'Gun Control Act of 1968', '8/1252': 'Immigration and Nationality Act', '21/841': 'Controlled Substances Act',
  '20/1415': 'Individuals with Disabilities Education Act', '33/1311': 'Clean Water Act', '15/78j': 'Securities Exchange Act of 1934', '52/10301': 'Voting Rights Act of 1965' };
for (const [r, n] of Object.entries(WANT)) assert.equal((of(r) || [])[0], n, r);
// sections with no act of their own to name
for (const r of ['42/1983', '28/1331', '28/1291', '18/371', '11/362', '28a/Civil-12']) assert.equal(of(r), null, r);
let n = 0;
for (const v of Object.values(A.s)) for (const i of Object.values(v)) { n++; assert(A.n[i] && A.n[i][0].length > 2 && !/^(Pub\. L\.|Act of)/.test(A.n[i][0]), JSON.stringify(A.n[i])); }
for (const x of A.n) assert(!x[1] || /^(pl-\d+-\d+|\d{4}-\d\d-\d\d-(ch\d+[a-z]?|\w+)|res-.+)$/.test(x[1]), x[1]);
console.log(`act-names: ${n} sections, ${A.n.length} names`);
