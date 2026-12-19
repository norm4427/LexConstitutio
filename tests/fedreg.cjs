// The Federal Register lists (docs/app-fedreg.js): executive order rows and their relations, rule rows that keep
// proposed rules apart from final ones, and the year lookup for "go to an executive order". Run: node tests/fedreg.cjs
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
global.window = { LexCore: { app: {}, esc, fmt: n => String(n), fmtDate: d => d } };
global.location = { hash: '' };
require('../docs/app-fedreg.js');
const { eoYear, presRow, ruleRow, href } = window.LexFedReg._test;

const I = { eo: [[2021, 13985, 14062], [2025, 14147, 14300]] };
assert.equal(eoYear(I, 14148), 2025);
assert.equal(eoYear(I, 13985), 2021);
assert.equal(eoYear(I, 12000), null);

// an order revoked by a later one: chip, link to the later order, a note that it is no longer in force as a whole
let h = presRow(['2021-01753', 'eo', '13985', 'Advancing Racial Equity & Support', '2021-01-20', '2021-01-25', '86 FR 7009', 'joe-biden', [['revoked', 14148]]], I, { 'joe-biden': 'Joseph R. Biden Jr.' });
assert.match(h, /id="eo-13985"/);
assert.match(h, /<b class="fr-num">EO 13985<\/b>/);
assert.match(h, /href="https:\/\/www\.federalregister\.gov\/d\/2021-01753"/);
assert.match(h, /Advancing Racial Equity &amp; Support/);
assert.match(h, /Revoked by <a href="#\/code\/fedreg\?eo=14148">EO 14148<\/a>/);
assert.match(h, /No longer in force as a whole/);
assert.match(h, /Signed 2021-01-20 · published 2021-01-25 · 86 FR 7009 · Joseph R\. Biden Jr\./);

// an order only amended stays "in force"; an EO outside the data is named without a link
h = presRow(['x', 'eo', '14001', 'T', '2021-01-21', '2021-01-26', '', 'joe-biden', [['amended', 14010], ['see', 12000]]], { eo: [[2021, 14001, 14010]] }, {});
assert.doesNotMatch(h, /No longer in force/);
assert.match(h, /Amended by <a href="#\/code\/fedreg\?eo=14010">EO 14010<\/a>/);
assert.match(h, /See EO 12000<\/span>/);

// a proclamation keeps its number; a memorandum has none
assert.match(presRow(['p', 'proc', '10141', 'Ending Bans', '2021-01-20', '2021-01-25', '', '', []], I, {}), /Proclamation 10141/);
assert.match(presRow(['m', 'memo', '', 'Memo', '', '2021-01-25', '', '', []], I, {}), /<b class="fr-num">Memorandum<\/b>/);
assert.doesNotMatch(presRow(['m', 'memo', '', '<script>', '', '', '', '', []], I, {}), /<script>/);

// rules: a proposed rule says it is not law and shows its comment deadline; a final rule its effective date
const ag = [['environmental-protection-agency', 'Environmental Protection Agency', 0]];
h = ruleRow(['2025-00002', 'P', 'Proposed Standards', [0], '2025-01-10', '', '2025-03-11', '90 FR 50', '40:60', ''], ag);
assert.match(h, /Proposed rule: not law/);
assert.match(h, /comments closed 2025-03-11/);
assert.match(h, /href="#\/code\/cfr\/40\/60"/);
assert.match(h, /Environmental Protection Agency/);
h = ruleRow(['2025-00001', 'R', 'Air Plan Approval', [0], '2025-02-03', '2025-03-05', '', '90 FR 100', '40:52 40:81', '2060-AV00'], ag);
assert.match(h, /Final rule/);
assert.match(h, /effective 2025-03-05/);
assert.match(h, /RIN 2060-AV00/);
assert.equal((h.match(/class="tag"/g) || []).length, 2);
h = ruleRow(['2099-1', 'R', 'Future', [], '2099-01-01', '2099-06-01', '', '', '', ''], ag);
assert.match(h, /Takes effect 2099-06-01/);
assert.doesNotMatch(h, /effective 2099/);
assert.match(ruleRow(['y', 'R', 'No date', [], '2020-01-01', '', '', '', '', ''], ag), /effective date not stated/);

// links
assert.equal(href('pres', { eo: 14148 }), '#/code/fedreg?eo=14148');
assert.equal(href('rules', { y: 2025, k: '', a: 'epa', q: '' }), '#/code/fedreg/rules?y=2025&a=epa');
console.log('fedreg: all checks passed');
