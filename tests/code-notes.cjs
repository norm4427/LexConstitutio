// The Code's editors' footnotes are lifted out of the law's own words (docs/app-code-notes.js).
const assert = require('assert'), path = require('path');
global.window = {};
require(path.join(__dirname, '../docs/app-code-notes.js'));
const N = '\u202f', { lift, listHtml } = window.LexCodeNotes;
const run = (...ts) => { const s = lift({ b: ts.map(t => [1, '', t]) }); return { t: s.b.map(x => x[2].replace(/<sup class="usc-fn" data-n="(\d+)"[^>]*><\/sup>/g, '[$1]')), fn: s.fn, s }; };
const same = (ts, want, fn) => { const r = run(...ts); assert.deepStrictEqual(r.t, want); assert.deepStrictEqual(r.fn, fn); };
same([`section 281, 283, or 284 of title 18,11${N}See References in Text note below. or of any other Federal law`], ['section 281, 283, or 284 of title 18,[1] or of any other Federal law'], ['See References in Text note below.']);
same([`with respect the${N}22${N}So in original. Probably should be “with respect to the”. requirements of clause (i)`], ['with respect the[1] requirements of clause (i)'], ['So in original. Probably should be “with respect to the”.']);
// a law number just before the marker, and the law going on with a capital letter
same([`under section 11${N}33${N}See References in Text note below. (relating to`], ['under section 11[1] (relating to'], ['See References in Text note below.']);
same([`(s)${N}11${N}So in original. Two subsecs. (s) have been enacted. The annuity of a Member`], ['(s)[1] The annuity of a Member'], ['So in original. Two subsecs. (s) have been enacted.']);
same([`aged person.11${N}So in original. Probably should be “persons.”`], ['aged person.[1]'], ['So in original. Probably should be “persons.”']);
// one number used again, notes that start over at 1, and fractions
same([`Act of 1977${N}11${N}See References in Text note below. and`, `the Act of 1977 <sup>1</sup> (7 U.S.C.) and section 1007${N}1 (relating`, `reduced by <sup>1</sup>⁄<sub>12</sub> of 1 percent`, `the${N}11${N}So in original. that`],
  ['Act of 1977[1] and', 'the Act of 1977[1] (7 U.S.C.) and section 1007[1] (relating', 'reduced by <sup>1</sup>⁄<sub>12</sub> of 1 percent', 'the[2] that'], ['See References in Text note below.', 'So in original.']);
// text without notes, and a second pass, are left alone
same([`Repealed. Pub. L. 98–620, §${N}402(2), 98 Stat. 3357.`, 'on July 11 See the clerk.'], [`Repealed. Pub. L. 98–620, §${N}402(2), 98 Stat. 3357.`, 'on July 11 See the clerk.'], []);
const s = run(`a${N}11${N}So in original. b`).s, before = s.b[0][2]; lift(s); assert.strictEqual(s.b[0][2], before);
assert(before.replace(/<[^>]+>/g, '') === 'a b' && listHtml(s).includes('<li>So in original.</li>') && listHtml({ fn: [] }) === '');
console.log('code-notes: ok');
