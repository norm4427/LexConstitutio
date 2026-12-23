// A citation typed in the site search (docs/app-cite-jump.js): how it is read, which words are shown, and which searches are left alone.
// Run: node tests/cite-jump.cjs
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path');
global.window = {};
require('../docs/app-cite-jump.js');
const { readings, passage } = window.LexCiteJump;
assert.deepEqual(readings('title 42 section 1983'), ['42 U.S.C. § 1983']);
assert.deepEqual(readings('Title 18, § 922(g)(1)'), ['18 U.S.C. § 922(g)(1)']);
assert.deepEqual(readings('Rule 12 (b)(6)'), ['Fed. R. Civ. P. 12(b)(6)', 'Fed. R. Crim. P. 12(b)(6)', 'Fed. R. Evid. 12(b)(6)', 'Fed. R. App. P. 12(b)(6)']);
assert.deepEqual(readings('What does rule 403 say?'), readings('rule 403'));
assert.deepEqual(readings('what does the 14th amendment, section 3 mean'), ['14th amendment, section 3']);
assert.deepEqual(readings('article one section eight'), ['article 1 section 8']);
assert.deepEqual(readings('section 5 of the fourteenth amendment'), ['fourteenth amendment, § 5']);
assert.deepEqual(readings('cal penal code 187'), ['cal penal code 187', 'cal penal code § 187']);
assert.deepEqual(readings('Federalist No. 78'), [{ fed: 78 }]);
assert.deepEqual(readings('federalist 86'), []);
assert.deepEqual(readings('ORC 2903.01'), ['Ohio Rev. Code § 2903.01']);
assert.deepEqual(readings('mgl c. 265 s. 1'), ['Mass. Gen. Laws ch. 265, § 1']);
// the words of the subsection cited, or the section's opening
const r = { text: ['Definitions apply.', 'a person who is a fugitive;', 'a person who is adjudicated;'], pins: ['(a)', '(g)(2)', '(g)(4)'] };
assert.equal(passage({ ...r, pin: '(g)(4)' }), '… a person who is adjudicated;');
assert.equal(passage(r), 'Definitions apply. a person who is a fugitive; a person who is adjudicated;');
assert.ok(passage({ text: ['word '.repeat(300)] }).length < 425);
// the search page's own test of what may be a citation
const s = fs.readFileSync(path.join(__dirname, '../docs/app-search.js'), 'utf8');
const looks = new Function(/const CITED = [^\n]+/.exec(s)[0] + '\n' + /const looksCited = [^\n]+/.exec(s)[0] + '\nreturn looksCited;')();
assert.deepEqual(readings('rule 10b-5'), ['17 C.F.R. § 240.10b-5']);
assert.deepEqual(readings('md crim law 4-203'), ['Md. Code Ann., crim law § 4-203']);
for (const q of ['RCW 9A.32.030', 'mcl 750.316', 'rule 10b-5', 'art i sec 8 cl 3', 'Art. I, § 8, cl. 3', 'article one section eight', 'art III', '4th amendment', 'fourteenth amendment', 'u.s. const. amend. xiv', '42 usc 1983', 'title 42 section 1983', 'rule 403', 'FRE 801(d)(2)', 'frcp 56',
  'fed r evid 403', 'supplemental rule G', '21 cfr 1308.11', 'cal penal code 187', '720 ILCS 5/9-1', 'N.Y. C.P.L.R. 3211', 'federalist 10', 'Tex. Const. art. I, § 23']) assert.ok(looks(q), q);
for (const q of ['Marbury v. Madison', '347 U.S. 483', '22-451', 'qualified immunity', 'free speech at school', 'can police search my phone', 'dormant commerce clause', 'Justice Scalia', 'nondelegation', 'miranda warnings 1966', 'title vii', 'Pub. L. 88-352']) assert.ok(!looks(q), q);
console.log('cite-jump: ok');
