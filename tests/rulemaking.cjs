// Rulemakings (docs/app-rulemaking.js): how Federal Register documents are joined, labelled and matched to a section's
// amendment note. Run: node tests/rulemaking.cjs
const assert = require('node:assert/strict');
global.window = { LexCore: { app: {}, esc: String, fmt: String, fmtDate: d => d } };
global.location = { hash: '' };
require('../docs/app-rulemaking.js');
const { docketKeys, group, step, noteCites, sectionNote, holds } = window.LexRulemaking._test;
const doc = (n, type, date, action, rin, docket, page = 1) => ({ document_number: n, type, publication_date: date, action, title: n, regulation_id_numbers: rin ? [rin] : [], docket_ids: docket ? [docket] : [], volume: 89, start_page: page, end_page: page + 9 });

// docket numbers, however the agency prints them
assert.deepEqual(docketKeys(['Docket ID ED-2021-OCR-0166']), ['ED-2021-OCR-0166']);
assert.deepEqual(docketKeys(['WC Docket Nos. 23-320, 17-108']), ['23-320', '17-108']);
assert.deepEqual(docketKeys(['EPA-HQ-OAR-2010-0505', 'FRL-9944-75-OAR', 'Regulation Z']), ['EPA-HQ-OAR-2010-0505']);

// proposal, comment extension and final rule share a RIN; an unrelated rule stays apart
let g = group([
  doc('final', 'Rule', '2020-05-19', 'Final rule.', '1870-AA14', 'ED-2018-OCR-0064'),
  doc('ext', 'Proposed Rule', '2019-01-28', 'Notice of proposed rulemaking; extension of comment period.', '1870-AA14', 'ED-2018-OCR-0064'),
  doc('nprm', 'Proposed Rule', '2018-11-29', 'Notice of proposed rulemaking.', '', 'ED-2018-OCR-0064'),
  doc('wd', 'Proposed Rule', '2024-12-26', 'Notice of proposed rulemaking; withdrawal.', '1870-AA19', ''),
  doc('nprm2', 'Proposed Rule', '2023-04-13', 'Notice of proposed rulemaking (NPRM).', '1870-AA19', '')]);
assert.equal(g.length, 2);
assert.deepEqual(g.map(x => x.state), ['withdrawn', 'final']);
assert.deepEqual(g[1].docs.map(d => d.document_number), ['nprm', 'ext', 'final']);
assert.equal(g[1].proposed.document_number, 'nprm');

// a number an agency reuses for every rule of a kind never joins them; their own dockets do
const ad = [];
for (let i = 0; i < 10; i++) ad.push(doc('p' + i, 'Proposed Rule', '2025-01-0' + (i % 9 + 1), 'Notice of proposed rulemaking (NPRM).', '2120-AA64', `FAA-2025-10${i}`), doc('f' + i, 'Rule', '2025-06-01', 'Final rule.', '2120-AA64', `FAA-2025-10${i}`));
g = group(ad);
assert.equal(g.length, 10);
assert.ok(g.every(x => x.docs.length === 2 && x.state === 'final'));

// labels: only a rule is called one, and an interpretation is not called binding
const lab = (t, a) => step({ type: t, action: a, title: '' });
assert.equal(lab('Proposed Rule', 'Proposed rule.')[1], 'Proposed rule: not law');
assert.equal(lab('Proposed Rule', 'Advance notice of proposed rulemaking.')[0], 'advance');
assert.equal(lab('Proposed Rule', 'Proposed rule; extension of public comment period.')[0], 'comment');
assert.equal(lab('Rule', 'Final rule; correction.')[0], 'fix');
assert.equal(lab('Rule', 'Withdrawal of direct final rule.')[0], 'withdrawn-rule');
assert.equal(lab('Rule', 'Interpretive rule.')[0], 'guide');
assert.equal(lab('Rule', 'Final rule; official interpretation.')[0], 'final');
assert.equal(lab('Rule', 'Final rule; delay of effective date.')[0], 'date');
assert.equal(lab('Rule', 'Interim final rule with request for comments.')[1], 'Interim final rule');

// a section's note: every volume and page with its date, not the extra pages of one rule
const note = '[45 FR 30955, May 9, 1980, as amended at 85 FR 30572, 30579, May 19, 2020; 89 FR 33885, Apr. 29, 2024]';
assert.deepEqual(noteCites(note), [{ v: 45, p: 30955, date: '1980-05-09' }, { v: 85, p: 30572, date: '2020-05-19' }, { v: 89, p: 33885, date: '2024-04-29' }]);
assert.ok(holds({ volume: 89, start_page: 33474, end_page: 33896 }, { v: 89, p: 33885 }));
const re = /^(§\s*([0-9.]+?)[.,]?|(106\.[0-9]+)[.,]?)(\s|$)/;
const items = [['h', 'Source:'], ['p', '45 FR 30955, May 9, 1980, unless otherwise noted.'], ['h', '§ 106.1 A.'], ['p', 'Text.'], ['h', '§ 106.3 B.'], ['p', 'Text.'], ['p', note], ['h', 'Source:'], ['p', '50 FR 1, Jan. 2, 1985.'], ['h', '§ 106.4 C.'], ['p', 'x']];
assert.deepEqual(sectionNote(items, '106.3', re), { note, own: true });
assert.deepEqual(sectionNote(items, '106.1', re), { note: '45 FR 30955, May 9, 1980, unless otherwise noted.', own: false });
assert.equal(sectionNote(items, '106.4', re).note, '50 FR 1, Jan. 2, 1985.');
assert.equal(sectionNote(items, '106.9', re).note, '');
console.log('rulemaking: ok');

// dockets: one entry however many documents name it, a count only for documents that drew comments, comments linked and not copied
const { dockets, docketHtml } = window.LexRulemaking._test;
const dk = (id, n, open) => ({ id: 'ED-2021-OCR-0166', title: 'Title IX', supporting_documents_count: 2, supporting_documents: [{ document_id: 'ED-2021-OCR-0166-0002', title: 'Impact analysis' }], documents: [{ id, comment_count: n, comment_url: 'https://www.regulations.gov/commenton/' + id, regulations_dot_gov_open_for_comment: open }] });
const D = dockets([{ type: 'Proposed Rule', dockets: [dk('ED-2021-OCR-0166-0001', 240203, false)] }, { type: 'Rule', dockets: [dk('ED-2021-OCR-0166-238989', null, false)] },
  { type: 'Rule', docket_ids: ['WC Docket Nos. 23-320, 17-108'], dockets: [], regulations_dot_gov_info: { agency_id: 'FCC', comments_count: 382 } }]);
assert.deepEqual(D.map(x => x.id), ['ED-2021-OCR-0166', '23-320', '17-108']);
const html = docketHtml(D);
assert.ok(html.includes('240203 comments ↗</a> on the proposal') && !html.includes('on the rule') && !html.includes('382') && !html.includes('Send a comment'));
