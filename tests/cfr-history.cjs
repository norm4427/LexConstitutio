// CFR part history, versions and annual editions (docs/app-cfr-history.js): grouping the eCFR's versions by effective
// date, comparing two versions section by section, word marks, and finding a part's volume in each annual edition.
// Run: node tests/cfr-history.cjs   (the XML reading check also runs when jsdom can be required)
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
global.window = { LexCore: { app: {}, esc, fmt: n => String(n), fmtDate: d => d } };
global.location = { hash: '' };
require('../docs/app-cfr-history.js');
const { changes, compare, lcs, wordDiff, paraDiff, editionRows, sectionsOf, edFor, edDiff, norm, normSecs, annSections } = window.LexCFRMore._test;

// versions: the first version of each section dated before 2017 is the text in force when the history begins;
// later versions group by effective (amendment) date, with the earliest publication date and editorial-only marks
const vs = [
  { identifier: '50.1', name: '§ 50.1', amendment_date: '2016-11-17', issue_date: '2017-01-01', substantive: true, removed: false },
  { identifier: '50.2', name: '§ 50.2', amendment_date: '2010-06-22', issue_date: '2017-01-01', substantive: true, removed: false },
  { identifier: '50.1', name: '§ 50.1', amendment_date: '2016-11-17', issue_date: '2017-07-12', substantive: false, removed: false },
  { identifier: '50.1', name: '§ 50.1', amendment_date: '2024-05-06', issue_date: '2024-03-06', substantive: true, removed: false },
  { identifier: '50.20', name: '§ 50.20', amendment_date: '2024-05-06', issue_date: '2024-03-06', substantive: true, removed: false },
  { identifier: '50.2', name: '§ 50.2', amendment_date: '2031-01-01', issue_date: '2030-12-01', substantive: true, removed: true }
];
const ch = changes(vs);
assert.equal(ch.base.secs.size, 2);
assert.equal(ch.base.last, '2016-11-17');
assert.deepEqual(ch.rows.map(r => r.d), ['2031-01-01', '2024-05-06', '2016-11-17']);
const may = ch.rows[1];
assert.equal(may.issue, '2024-03-06');
assert.equal(may.secs.size, 2);
assert.equal(may.subst, true);
assert.equal(ch.rows[2].subst, false, 'the 2017 republication of § 50.1 is editorial');
assert.equal(ch.rows[0].removed, 1);

// longest common subsequence and word marks
assert.deepEqual(lcs(['a', 'b', 'c'], ['a', 'c', 'd']), [['=', 'a'], ['-', 'b'], ['=', 'c'], ['+', 'd']]);
assert.equal(wordDiff('the limit is 12 ppm', 'the limit is 9 ppm'), 'the limit is <del>12</del> <ins>9</ins> ppm');
assert.equal(wordDiff('a <b>', 'a <i>'), 'a <del>&lt;b&gt;</del> <ins>&lt;i&gt;</ins>');
let h = paraDiff(['(a) one.', '(b) The standard is 12.0 micrograms per cubic meter.', '(c) three.'], ['(a) one.', '(b) The standard is 9.0 micrograms per cubic meter.', '(c) three.']);
assert.match(h, /1 unchanged paragraph<\/p><p>\(b\) The standard is <del>12\.0<\/del> <ins>9\.0<\/ins> micrograms per cubic meter\.<\/p><p class="cfrh-same">1 unchanged paragraph/);
// paragraphs with little in common are shown whole, old then new
h = paraDiff(['Link to an amendment.'], ['(a) The national primary standards are set.']);
assert.equal(h, '<p class="cfrh-del"><del>Link to an amendment.</del></p><p class="cfrh-ins"><ins>(a) The national primary standards are set.</ins></p>');
h = paraDiff(['(a) one.'], ['(a) one.', '(b) new.']);
assert.match(h, /<p class="cfrh-ins"><ins>\(b\) new\.<\/ins><\/p>/);

// sections compared by number: changed, added, removed; unchanged ones only counted
const A = [{ id: '50.1', h: '§ 50.1 Definitions.', paras: ['x'] }, { id: '50.2', h: '§ 50.2 Scope.', paras: ['y'] }, { id: '50.3', h: '§ 50.3 Old.', paras: ['z'] }];
const B = [{ id: '50.1', h: '§ 50.1 Definitions.', paras: ['x'] }, { id: '50.2', h: '§ 50.2 Scope.', paras: ['y2'] }, { id: '50.4', h: '§ 50.4 New.', paras: ['w'] }];
const cmp = compare(A, B);
assert.equal(cmp.same, 1);
assert.deepEqual(cmp.rows.map(r => [r.id, r.k]), [['50.2', 'changed'], ['50.4', 'added'], ['50.3', 'removed']]);

// annual editions: the volumes whose part ranges hold the part, newest first; a part split over volumes lists each
const E = { y: {
  '2019': [[2, 'Parts 50 to 51', [[50, 51]], '2019-07-01'], [3, 'Part 52 (§§ 52.01 to 52.1018)', [[52, 52]], '2019-07-01'], [4, 'Part 52 (§§ 52.1019 to end)', [[52, 52]], '2019-07-01']],
  '2020': [[2, 'Parts 50 to 51', [[50, 51]], '2019-07-01'], [9, 'Parts 60 to End', [[60, 99999]], '2020-07-01']],
  '1996': [[1, '', [], '']]
} };
assert.deepEqual(editionRows(E, '40', '50').map(r => [r.y, r.vols.map(v => v[0])]), [['2020', [2]], ['2019', [2]]]);
assert.deepEqual(editionRows(E, '40', '52').map(r => [r.y, r.vols.map(v => v[0])]), [['2019', [3, 4]]]);
assert.deepEqual(editionRows(E, '40', '1065').map(r => r.y), ['2020']);
assert.deepEqual(editionRows(E, '40', 'Appendix'), []);

// annual editions' text (scripts/build_cfr_annual.py): the edition for a date, what changed between two, typography
const AN = { t: '29', p: '541', ed: [['1997', '1997-07-01', [3], 0], ['1998', '1997-07-01', [3], 0], ['1999', '1999-07-01', [3], 1], ['2000', '2000-07-01', [3], 2]],
  v: [[[0, 1], []], [[0, 2, 3], []], [[0, 2, 3], ['Link to an amendment published at 65 FR 100, Jan. 3, 2000.']]],
  s: [['Authority', 'Authority', ['29 U.S.C. 213.']], ['541.1', '§ 541.1 Terms.', ['(a) Old—text.']], ['541.1', '§ 541.1 Terms.', ['(a) New “text.”']], ['541.2', '§ 541.2 Scope.', ['(a) Scope.']]] };
assert.equal(edFor(AN, '1996-12-31'), null, 'no edition before the first');
assert.deepEqual(edFor(AN, '1998-03-01'), AN.ed[0], 'a reprint (same "as of" date) gives way to the first printing');
assert.deepEqual(edFor(AN, '1999-07-01'), AN.ed[2]);
assert.deepEqual(edFor(AN, '2016-01-01'), AN.ed[3]);
assert.deepEqual(edDiff(AN, 0, 1), { changed: ['541.1'], added: ['541.2'], removed: [] });
assert.deepEqual(edDiff(AN, 1, 2), { changed: [], added: [], removed: [] });
assert.equal(norm('Powers—(1) “In general.” Note:For  it'), 'Powers - (1) "In general." Note: For it');
assert.equal(norm('Powers - (1)'), norm('Powers—(1)'));
annSections('29', '541', AN, AN.ed[3]).then(S => {
  assert.deepEqual(S.map(x => x.id), ['Authority', '541.1', '541.2']);
  assert.deepEqual(S.pending, ['Link to an amendment published at 65 FR 100, Jan. 3, 2000.']);
  const N = normSecs(S);
  assert.deepEqual(N[1].paras, ['(a) New "text."']);
  return annSections('29', '541', AN, AN.ed[0], '541.1');
}).then(S => assert.deepEqual(S.map(x => x.paras[0]), ['(a) Old—text.']));
// a long part keeps headings in sh and loads only the chunk of the section asked for
const LG = { ed: [['2000', '2000-07-01', [1], 0]], v: [[[0, 1], []]], sh: [['1.1', '§ 1.1 A.'], ['1.2', '§ 1.2 B.']], c: [0, 3] };
annSections('26', '1', LG, LG.ed[0]).then(() => assert.fail('a long part needs a section'), e => assert.equal(e.message, 'big'));

// eCFR XML -> sections (needs a DOMParser: jsdom when it is installed)
let JSDOM = null;
try { ({ JSDOM } = require('jsdom')); } catch (e) { console.log('jsdom not installed: XML reading not checked'); }
if (JSDOM) {
  global.DOMParser = new JSDOM('').window.DOMParser;
  const xml = `<?xml version="1.0"?><DIV5 N="50" TYPE="PART"><HEAD>PART 50 - STANDARDS</HEAD>
    <AUTH><HED>Authority:</HED><PSPACE>42 U.S.C. 7401, <I>et seq.</I></PSPACE></AUTH>
    <SOURCE><HED>Source:</HED><PSPACE>36 FR 22384, Nov. 25, 1971, unless otherwise noted.</PSPACE></SOURCE>
    <DIV8 N="50.1" TYPE="SECTION"><HEAD>§ 50.1 Definitions.</HEAD><P>(a) As used in this part.</P><P>(b) <I>Act</I> means the Clean Air Act.</P>
      <CITA>[36 FR 22384, as amended at 89 FR 16202, Mar. 6, 2024]</CITA></DIV8>
    <DIV9 N="Appendix A-1" TYPE="APPENDIX"><HEAD>Appendix A-1 to Part 50</HEAD><GPOTABLE><ROW><ENT>Pollutant</ENT><ENT>Level</ENT></ROW></GPOTABLE></DIV9></DIV5>`;
  const S = sectionsOf(xml);
  assert.deepEqual(S.map(s => s.id), ['Authority', 'Source', '50.1', 'Appendix A-1']);
  assert.equal(S[0].paras[0], '42 U.S.C. 7401, et seq.');
  assert.deepEqual(S[2].paras, ['(a) As used in this part.', '(b) Act means the Clean Air Act.', '[36 FR 22384, as amended at 89 FR 16202, Mar. 6, 2024]']);
  assert.deepEqual(S[3].paras, ['Pollutant | Level']);
  // a section an amendment will add shows as a placeholder before it takes effect: left out, with the note kept
  const P = sectionsOf('<DIV8 N="50.20" TYPE="SECTION"><HEAD>§ 50.20 xxx</HEAD><XREF ID="20240306">Link to an amendment published at 89 FR 16380, Mar. 6, 2024.</XREF></DIV8>');
  assert.deepEqual(P.map(s => s.id), []);
  assert.deepEqual(P.pending, ['Link to an amendment published at 89 FR 16380, Mar. 6, 2024.']);
  assert.deepEqual(compare(P, [{ id: '50.20', h: '§ 50.20 PM2.5.', paras: ['(a) text'] }]).rows.map(r => r.k), ['added']);
  // the eCFR wraps a table in a DIV with its title; header rows are left out, as in the annual editions
  const TB = sectionsOf('<DIV8 N="541.3" TYPE="SECTION"><HEAD>§ 541.3 Acts.</HEAD><P>(a) Text.</P><DIV><DIV class="table_head"><P class="gpotbl_title">Table 1 - Acts</P></DIV><TABLE><TR><TH>Code</TH><TH>Act</TH></TR><TR><TD>100</TD><TD>Killing.</TD></TR></TABLE></DIV></DIV8>');
  assert.deepEqual(TB[0].paras, ['(a) Text.', 'Table 1 - Acts', '100 | Killing.']);
  // one section asked for alone: the section is the root element
  assert.deepEqual(sectionsOf('<DIV8 N="50.1" TYPE="SECTION"><HEAD>§ 50.1 Definitions.</HEAD><P>text</P></DIV8>').map(s => s.id), ['50.1']);
}
console.log('cfr-history: all checks passed');
