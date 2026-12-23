#!/usr/bin/env node
/* The search inside a case's citing decisions (docs/app-citing-search.js): the name later opinions use, and the query it writes. */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
global.window = global; global.document = { addEventListener() {} }; global.addEventListener = () => {};
const run = f => (0, eval)(fs.readFileSync(path.join(__dirname, '../docs', f), 'utf8'));
window.LexCore = { esc: s => s, hashFor: () => '' };
run('app-bluebook.js'); run('app-boolean.js'); run('app-citing-search.js');
const S = window.LexCitingSearch;
for (const [name, short] of [['Tinker v. Des Moines Independent Community School District', 'Tinker'], ['West Virginia State Board of Education v. Barnette', 'Barnette'],
  ['Students for Fair Admissions v. President and Fellows of Harvard College', 'Students for Fair Admissions'], ['Loper Bright Enterprises v. Raimondo', 'Loper Bright'],
  ['United States v. Lopez', 'Lopez'], ['Montana v. United States', '']]) assert.equal(S.shortName(name), short, name);
assert.deepEqual(S.citesOf(['600 U.S. 181', '143 S. Ct. 2141', '600 U.S. 181', 'No. 24-1', '2016-Ohio-5002']), ['600 U.S. 181', '143 S. Ct. 2141', '2016-Ohio-5002']);
const q = S.query('United States v. Lopez', ['514 U.S. 549'], '', 'gun! /p school!');
assert.equal(q, '"514 U.S. 549" AND (Lopez /p gun! /p school!)');
for (const x of [q, S.query('Montana v. United States', ['450 U.S. 544'], '"tribal land" OR fishing'), S.query('X v. Y', ['2016-Ohio-5002'], 'contempt')]) window.LexBool.parse(x);
console.log('citing search: ok');
