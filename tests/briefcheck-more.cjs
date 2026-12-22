// Brief checker, third pass (docs/app-briefcheck-more.js): what "Id." and short forms stand for, regulation and state cites.
// Run: node tests/briefcheck-more.cjs
const assert = require('node:assert/strict');
global.window = {}; global.document = undefined;
require('../docs/app-briefcheck.js');
require('../docs/app-briefcheck-more.js');
const { cites, quotes, regs, stateCites } = window.LexBriefMore._test;

const text = 'Mantena v. Johnson, 809 F.3d 721, 727 (2d Cir. 2015). The court said "the petition was denied without any notice." Id. at 729. ' +
  'Marbury v. Madison, 5 U.S. 137, 177 (1803). "a law repugnant to the constitution is void." Id. at 180. ' +
  'Later, "notice must be given to the affected party." 809 F.3d at 730. "nor shall any State deprive any person of life." U.S. Const. amend. XIV, § 1.';
const C = cites(text), Q = quotes(text, C);
assert.deepEqual(Q.map(q => [q.src.k, q.src.vol || q.src.prov, q.src.page, q.pin]), [['fed', '809', 721, 729], ['us', 5, 137, 180], ['fed', '809', 721, 730], ['const', 'amend. XIV, § 1', undefined, undefined]]);
// an "Id." with nothing before it is left alone
assert.equal(quotes('"this quotation has nothing before it at all." Id. at 5.', cites('"this quotation has nothing before it at all." Id. at 5.')).length, 0);
assert.deepEqual(regs('8 C.F.R. § 103.3(a); 40 C.F.R. pt. 60; 8 CFR 103.3').map(r => [r.tt, r.s, r.n]), [['8', '103.3', 2], ['40', '60', 1]]);
const SC = { courts: { il: { rep: ['Ill.', 'Ill. 2d'] }, ma: { rep: ['Mass.'] } } };
assert.deepEqual(stateCites('People v. A, 12 Ill. 2d 34, 40 (1957); 406 Mass. 343 (1989); 406 Mass. 343; 3 Mass. App. Ct. 5 (1975)', SC),
  [{ st: 'il', cite: '12 Ill. 2d 34', year: 1957 }, { st: 'ma', cite: '406 Mass. 343', year: 1989 }]);
console.log('briefcheck-more: ok');
