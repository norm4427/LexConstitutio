// State courts (docs/app-state-courts.js, docs/app-bluebook.js): constitution provision labels, Bluebook citations for the state
// reporters (official reporters name the court, regional ones need it, public-domain cites carry no year) and the landing link.
// Run: node tests/state-courts.cjs
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s);
global.window = { LexCore: { app: {}, esc, fmt: String, hashFor: x => '#/' + x, loadData: () => Promise.resolve({}), loadScriptOnce: () => Promise.resolve(), courtSwitch: () => '', fmtDate: esc } };
global.addEventListener = () => {};
require('../docs/app-bluebook.js');
require('../docs/app-state-courts.js');
const { prov, provHref, citeParts, courtBase, setCourts, setCons } = window.LexStateCourts._test;
const LexCite = window.LexCite;

// Illinois as built by PR #50 (no rep or pd in its data yet): unchanged
setCourts({ courts: { il: { bb: 'Ill.' } } });
assert.equal(prov('il', '1970 1.6'), 'Ill. Const. 1970, art. I, § 6');
assert.equal(prov('il', '2.9'), 'Ill. Const. art. II, § 9');
// provisions link to their section in the state code reader when the opinion means the current constitution and its present numbering
setCons({
  il: { year: '1970', from: '1971-07-01', und: '1974-01-01', cut: {}, k: { 'I-6': 3, 'XIV-3': 1, 'II-2': 1 } },
  ma: { year: '1780', from: '1780-10-25', und: '1783-01-01', cut: {}, k: { 'P1-14': 5, 'AM-89': 1, 'P2C1S1-4': 2 } },
  ga: { year: '1983', from: '1983-07-01', und: '1986-01-01', cut: {}, k: { 'I-1.13': 2, 'VI-2.4': 1 } },
  nj: { year: '1947', from: '1948-01-01', und: '1951-01-01', cut: {}, k: { 'I-7': 2, 'II-1.7': 1, 'VI-2.3': 4 } },
  sc: { year: '1895', from: '1896-01-01', und: '1899-01-01', cut: { I: '1974-01-01', 'V-21': '1989-01-01' }, k: { 'I-3': 9, 'III-17': 2, 'V-21': 1 } },
  vt: { year: '1793', from: '1793-07-09', und: '1796-01-01', cut: { II: '1977-01-01' }, k: { 'I-11': 9, 'II-40': 2 } } });
assert.equal(provHref('il', '1970 1.6', '1972-03-01'), '#/code/ilcons/I-6');
assert.equal(provHref('il', '14.3', '2010-06-01'), '#/code/ilcons/XIV-3');
assert.equal(provHref('il', '2.2', '1972-01-01'), '');      // undated and soon after 1970: could be the 1870 constitution
assert.equal(provHref('il', '1870 2.2', '2005-01-01'), '');
assert.equal(provHref('il', '9.9', '2005-01-01'), '');      // no such section in the reader
assert.equal(provHref('ma', 'pt. 1, art. 14', '2005-01-01'), '#/code/macons/P1-14');
assert.equal(provHref('ma', 'amend. art. 89', '1970-01-01'), '#/code/macons/AM-89');
assert.equal(provHref('ma', 'pt. 2, c. 1, § 1, art. 4', '1930-01-01'), '#/code/macons/P2C1S1-4');
assert.equal(provHref('ga', 'art. I, § I, ¶ XIII', '1999-01-01'), '#/code/gacons/I-1.13');
assert.equal(provHref('ga', '1945 art. VI, § II, ¶ IV', '1999-01-01'), '');
assert.equal(provHref('nj', 'art. I, ¶ 7', '1999-01-01'), '#/code/njcons/I-7');
assert.equal(provHref('nj', 'art. II, ¶ 7', '1980-01-01'), '#/code/njcons/II-1.7');
assert.equal(provHref('nj', 'art. VI, § 2, ¶ 3', '1980-01-01'), '#/code/njcons/VI-2.3');
assert.equal(provHref('sc', '1.3', '1960-01-01'), '');      // article I was renumbered in 1971
assert.equal(provHref('sc', '1.3', '1980-01-01'), '#/code/sccons/I-3');
assert.equal(provHref('sc', '5.21', '1980-01-01'), '');
assert.equal(provHref('sc', '3.17', '1930-01-01'), '#/code/sccons/III-17');
assert.equal(provHref('vt', 'ch. I, art. 11', '1930-01-01'), '#/code/vtcons/I-11');
assert.equal(provHref('vt', 'ch. II, § 40', '1960-01-01'), '');
assert.equal(provHref('de', '1.7', '1999-01-01'), '');
assert.deepEqual(citeParts('il', '2015 IL 117000'), { pd: true, court: '' });
assert.deepEqual(citeParts('il', '78 Ill. 2d 511'), { pd: false, court: '' });
assert.deepEqual(citeParts('il', '387 N.E.2d 1'), { pd: false, court: 'Ill.' });
assert.equal(courtBase('il'), 'state-courts');

setCourts({ courts: {
  il: { bb: 'Ill.', rep: ['Ill.', 'Ill. 2d'], pd: 'IL' }, ma: { bb: 'Mass.', rep: ['Mass.'], pd: '' }, vt: { bb: 'Vt.', rep: ['Vt.'], pd: 'VT' },
  va: { bb: 'Va.', rep: ['Va.'], pd: '' }, de: { bb: 'Del.', rep: ['Del.'], pd: '' }, nj: { bb: 'N.J.', rep: ['N.J.'], pd: '' }, ga: { bb: 'Ga.', rep: ['Ga.'], pd: '' } } });
assert.equal(courtBase('ma'), 'state-court/ma');
assert.equal(prov('ma', 'pt. 1, art. 14'), 'Mass. Const. pt. 1, art. 14');
assert.equal(prov('ma', 'amend. art. 89'), 'Mass. Const. amend. art. 89');
assert.equal(prov('va', '1.12'), 'Va. Const. art. I, § 12');
assert.equal(prov('va', '1902 4.52'), 'Va. Const. of 1902, art. IV, § 52');
assert.equal(prov('nj', 'art. I, ¶ 7'), 'N.J. Const. art. I, ¶ 7');
assert.equal(prov('ga', '1945 art. I, § I, ¶ II'), 'Ga. Const. of 1945, art. I, § I, ¶ II');
assert.deepEqual(citeParts('vt', '2011 VT 12'), { pd: true, court: '' });
assert.deepEqual(citeParts('vt', '189 Vt. 345'), { pd: false, court: '' });
assert.deepEqual(citeParts('ma', '429 Mass. 1'), { pd: false, court: '' });
assert.deepEqual(citeParts('ma', '706 N.E.2d 1'), { pd: false, court: 'Mass.' });
assert.deepEqual(citeParts('de', '700 A.2d 1'), { pd: false, court: 'Del.' });

// the citations the case page copies
const cite = (name, c, date, court) => LexCite.build({ name, cite: c, date, court }).text;
assert.equal(cite('Commonwealth v. Early', '429 Mass. 1', '1999-03-04', ''), 'Commonwealth v. Early, 429 Mass. 1 (1999)');
assert.equal(cite('Doe v. State', '700 A.2d 1', '1997-07-08', 'Del.'), 'Doe v. State, 700 A.2d 1 (Del. 1997)');
assert.equal(cite('State v. Brown', '211 N.J. 1', '2012-01-01', ''), 'State v. Brown, 211 N.J. 1 (2012)');
assert.equal(cite('Smith v. Commonwealth', '280 Va. 1', '2010-01-01', ''), 'Smith v. Commonwealth, 280 Va. 1 (2010)');
assert.equal(cite('Doe v. Roe', '700 S.E.2d 1', '2010-01-01', 'Ga.'), 'Doe v. Roe, 700 S.E.2d 1 (Ga. 2010)');
assert.equal(cite('State v. Hill', '160 N.H. 1', '2010-01-01', ''), 'State v. Hill, 160 N.H. 1 (2010)');
assert.equal(cite('State v. Bauer', '420 S.C. 1', '2017-01-01', ''), 'State v. Bauer, 420 S.C. 1 (2017)');
assert.equal(cite('People v. Later', '78 Ill. 2d 511', '1979-01-01', ''), 'People v. Later, 78 Ill. 2d 511 (1979)');
setCourts({ courts: { nm: { bb: 'N.M.', rep: ['N.M.'], hyphen: 'NMSC' }, sd: { bb: 'S.D.', rep: ['S.D.'], pd: 'S.D.' }, tx: { bb: 'Tex.', rep: ['Tex.'] },
  txcr: { bb: 'Tex. Crim. App.', cbb: 'Tex.', base: 'tx', rep: ['Tex. Crim.'] }, ky: { bb: 'Ky.', rep: ['Ky.'] }, ak: { bb: 'Alaska', rep: [] } } });
assert.deepEqual(citeParts('nm', '2013-NMSC-009'), { pd: true, court: '' });
assert.deepEqual(citeParts('sd', '2011 S.D. 82'), { pd: true, court: '' });
assert.deepEqual(citeParts('ak', '951 P.2d 851'), { pd: false, court: 'Alaska' });
assert.deepEqual(citeParts('txcr', '101 S.W.2d 247'), { pd: false, court: 'Tex. Crim. App.' });
assert.equal(prov('txcr', '5.3-b'), 'Tex. Const. art. V, § 3-b');
assert.equal(prov('ky', '§ 171'), 'Ky. Const. § 171');
setCourts({ courts: { txapp: { bb: 'Tex. App.', cbb: 'Tex.', base: 'tx', level: 'app', rep: ['Tex. Civ. App.'], bbold: ['1981-09-01', 'Tex. Civ. App.'] },
  ilapp: { bb: 'Ill. App. Ct.', cbb: 'Ill.', base: 'il', level: 'app', rep: ['Ill. App. 3d'], pdrx: 'IL App \\(\\d\\w+\\)' } } });
assert.deepEqual(citeParts('txapp', '700 S.W.2d 1', { d: '1985-01-01', x: 'Tex. App.—Dallas' }), { pd: false, court: 'Tex. App.—Dallas' });
assert.deepEqual(citeParts('txapp', '300 S.W.2d 1', { d: '1955-01-01' }), { pd: false, court: 'Tex. Civ. App.' });
assert.deepEqual(citeParts('ilapp', '2025 IL App (1st) 240088'), { pd: true, court: '' });
console.log('state-courts: ok');
