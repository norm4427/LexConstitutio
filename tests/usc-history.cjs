// Earlier versions and legislative history tabs (docs/app-usc-history.js, docs/app-leghist.js): the version in force on a
// date, the laws between two versions, the word diff and the data file names the builders write.
const assert = require('node:assert/strict');
global.window = { LexCore: { esc: s => String(s), fmt: String, hashFor: (p, o) => '#/' + p, fmtDate: s => s, loadScriptOnce: () => Promise.resolve() } };
global.document = {};
require('../docs/app-usc-history.js');
require('../docs/app-leghist.js');
const { versionAt } = window.LexUSCHistory;
const { diff, diffHtml, unpool, tokens, changedBy, creditIds, fileKey } = window.LexUSCHistory._test;
const { lawFile, plCite, statHref } = window.LexLegHist._test;

const H = {
  ed: [[1994, '19950104'], [1996, '19970106'], [1997, '19980126'], [2023, '20240103']],
  v: [{ y: [1994, 1996], ct: ['19950104', '19970106'], p: [['0', 'The Clerk or the Doorkeeper shall act.']], src: '(June 18, 1929, ch. 28, §22, 46 Stat. 26.)' },
      { y: [1997, 2023], ct: ['19980126', '20240103'], p: [['0', 'The Clerk shall act.'], ['1', '(1) a clause;']],
        src: '(June 18, 1929, ch. 28, §22, 46 Stat. 26; Pub. L. 104–186, title II, §201, Aug. 20, 1996, 110 Stat. 1724.)' }],
  laws: [['1929-06-18 ch. 28', '1929-06-18', '46 Stat. 26', '§22'], ['104-186', '1996-08-20', '110 Stat. 1724', 'title II, §201']],
};
// a date inside the first version's editions, before the amending law
let a = versionAt(H, '1996-01-01');
assert.equal(a.i, 0); assert.equal(a.ct, '19950104'); assert.deepEqual(a.laws, []);
// after the law was approved but before the next edition printed it: the old text, with the law named
a = versionAt(H, '1997-03-01');
assert.equal(a.i, 0); assert.equal(a.ct, '19970106'); assert.deepEqual(a.laws.map(L => L[0]), ['104-186']);   // approved, printed only from the 1997 edition
a = versionAt(H, '1996-10-01');
assert.equal(a.i, 0); assert.equal(a.ct, '19950104'); assert.deepEqual(a.laws.map(L => L[0]), ['104-186']);
// on or after the next edition
assert.equal(versionAt(H, '1998-01-26').i, 1);
assert.equal(versionAt(H, '2025-01-01').after, true);
// before the first edition: the first edition's text, with the later laws named
a = versionAt(H, '1990-05-01');
assert.equal(a.before, true); assert.deepEqual(a.laws.map(L => L[0]), []);
a = versionAt({ ...H, v: [{ ...H.v[0], src: H.v[0].src.replace(')', '; Pub. L. 103–1, Feb. 1, 1993, 107 Stat. 1.)') }, H.v[1]], laws: [...H.laws, ['103-1', '1993-02-01', '107 Stat. 1', '']] }, '1992-05-01');
assert.deepEqual(a.laws.map(L => L[0]), ['103-1']);
assert.deepEqual(changedBy(H, 1).map(L => L[0]), ['104-186']);
assert.deepEqual([...creditIds(H.v[1].src)], ['1929-06-18 ch. 28', '104-186']);

// the word diff reproduces both texts
const A = tokens(H.v[0]), B = tokens(H.v[1]);
const ops = diff(A, B);
assert.equal(ops.filter(o => o[0] !== '+').map(o => o[1]).join(''), A.join(''));
assert.ok(diff(['“a”', '1–2'], ['"a"', '1-2']).every(o => o[0] === '='));     // quote marks and dashes are not changes
assert.equal(ops.filter(o => o[0] !== '-').map(o => o[1]).join(''), B.join(''));
assert.deepEqual(ops.filter(o => o[0] === '-' && o[1].trim()).map(o => o[1]), ['or', 'the', 'Doorkeeper']);
// long sections: only changed paragraphs are compared word by word, unchanged runs are folded, table rows keep their style
const para = i => ['1', `(${i}) paragraph number ${i} of a long section`];
const L1 = { p: Array.from({ length: 5000 }, (_, i) => para(i)).concat([['t', 'Not over $5 | 15%']]) };
const L2 = { p: L1.p.map((p, i) => i === 2500 ? ['1', '(2500) paragraph number 2500 of a very long section'] : p) };
const D = diffHtml(L1, L2);
assert.equal(D.nIns, 1); assert.equal(D.nDel, 0);
assert.match(D.html, /<ins>very <\/ins>/); assert.match(D.html, /2498 unchanged paragraphs/);
const D2 = diffHtml({ p: [para(1)] }, { p: [para(1), ['t', 'Over $5 | 20%']] });
assert.match(D2.html, /ush-row"><ins>Over \$5 \| 20%<\/ins>/);
assert.deepEqual(unpool({ pool: [['0', 'x'], ['1', 'y']], v: [{ p: [0] }, { p: [0, 1] }] }).v.map(v => v.p.length), [1, 2]);
// same as build_usc_history.file_key / build_leg_history.law_file
assert.equal(fileKey('2000e-2'), '2000e-2');
assert.equal(fileKey('44 to 46'), '44_to_46');
assert.equal(lawFile('1929-06-18 ch. 28'), '1929-06-18_ch_28');
assert.equal(lawFile('R.S. §1979'), 'RS__1979');
assert.equal(plCite('104-186'), 'Pub. L. 104–186');
assert.equal(statHref('110 Stat. 1724'), 'https://www.govinfo.gov/link/statute/110/1724');
console.log('usc-history: all checks passed');

// render both tabs into a stand-in pane (no browser here): data preloaded on window, as the R2 script files would set it
(async () => {
  const pane = { innerHTML: '', querySelector: () => ({ addEventListener() {}, scrollIntoView() {}, set innerHTML(v) { pane.cases = v; } }) };
  global.requestAnimationFrame = f => f();
  global.CSS = { escape: s => s };
  global.location = { hash: '' };
  window.USC_HIST = { '2/2a': H };
  window.USC_C = { '2/2a': { rows: [['sc', '1996/95-1', '1996-10-01', 'Example v. Clerk', '', 4, [], 1, 1], ['ca1', '1', '1999-02-01', 'Later v. Clerk', '', 2, [], 1, 0]] } };
  window.USC_LEG = { '104-186': { id: '104-186', title: 'An act to provide for a representational allowance', short: ['House of Representatives Administrative Reform Technical Corrections Act'],
    stat: ['110 Stat. 1718'], pdf: '', bill: { c: 104, type: 'hr', n: 2739, cite: 'H.R. 2739, 104th Cong.' }, reports: [['H. Rept. 104-482', 104, 'H', 482]],
    cr: [['1996-03-19', 'considered and passed House']], secs: ['2/2a', '2/3'] } };
  const P = new Map([['tab', 'versions'], ['on', '1996-10-01']]);
  const params = { get: k => P.get(k) || null, has: k => P.has(k) };
  window.LexUSCHistory.mount(pane, '2', '2a', params, { cite: '2 U.S.C. § 2a' });
  await new Promise(r => setTimeout(r, 0)); await new Promise(r => setTimeout(r, 0));
  assert.match(pane.innerHTML, /2 versions in 4 editions/);
  assert.match(pane.innerHTML, /the text printed in the 1994–1996 editions; the edition for this date is current through 1995-01-04/);   // fmtDate is a stand-in here
  assert.match(pane.innerHTML, /Changed after that edition and by this date: <a href="#\/code\/2\/2a">Pub\. L\. 104–186<\/a>/);
  assert.match(pane.innerHTML, /<del>or the Doorkeeper <\/del>|<del>or<\/del>/);
  assert.match(pane.cases, /Example v\. Clerk.*In force: <a [^>]*>the text of the 1994–1996 editions<\/a> · later change: Pub\. L\. 104–186/s);
  window.LexLegHist.mount(pane, '2', '2a', params, { cite: '2 U.S.C. § 2a' });
  await new Promise(r => setTimeout(r, 0)); await new Promise(r => setTimeout(r, 0));
  assert.match(pane.innerHTML, /Legislative history <small>2 laws/);
  assert.match(pane.innerHTML, /House of Representatives Administrative Reform Technical Corrections Act/);
  assert.match(pane.innerHTML, /CRPT-104hrpt482/);
  assert.match(pane.innerHTML, /CREC-1996-03-19/);
  assert.match(pane.innerHTML, /link\/plaw\/104\/public\/186/);
  assert.match(pane.innerHTML, /Act of 1929-06-18, ch\. 28/);
  assert.match(pane.innerHTML, /Also changed <a href="#\/code\/2\/3\?tab=leghist&law=104-186">2 U\.S\.C\. § 3<\/a>/);
  console.log('usc-history: rendering checks passed');
})().catch(e => { console.error(e); process.exit(1); });
