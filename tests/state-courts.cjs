// State courts (docs/app-state-courts.js, docs/app-bluebook.js): constitution provision labels, Bluebook citations for the state
// reporters (official reporters name the court, regional ones need it, public-domain cites carry no year) and the landing link.
// Run: node tests/state-courts.cjs
const assert = require('node:assert/strict');
const esc = s => String(s == null ? '' : s);
global.window = { LexCore: { app: {}, esc, fmt: String, hashFor: x => '#/' + x, loadData: () => Promise.resolve({}), loadScriptOnce: () => Promise.resolve(), courtSwitch: () => '', fmtDate: esc } };
global.addEventListener = () => {};
require('../docs/app-bluebook.js');
require('../docs/app-state-courts.js');
const { prov, provHref, citeParts, courtBase, setCourts } = window.LexStateCourts._test;
const LexCite = window.LexCite;

// Illinois as built by PR #50 (no rep or pd in its data yet): unchanged
setCourts({ courts: { il: { bb: 'Ill.' } } });
assert.equal(prov('il', '1970 1.6'), 'Ill. Const. 1970, art. I, § 6');
assert.equal(prov('il', '2.9'), 'Ill. Const. art. II, § 9');
// provisions link to the Illinois Constitution in the state code reader; earlier constitutions (no text on the site) stay unlinked
assert.equal(provHref('il', '1970 1.6', '1985-03-01'), '#/code/ilcons/I-6');
assert.equal(provHref('il', '14.3', '2010-06-01'), '#/code/ilcons/XIV-3');
assert.equal(provHref('il', '2.2', '1960-01-01'), '');
assert.equal(provHref('il', '1870 2.2', '2005-01-01'), '');
assert.equal(provHref('ma', 'pt. 1, art. 14', '2005-01-01'), '');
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
console.log('state-courts: ok');
