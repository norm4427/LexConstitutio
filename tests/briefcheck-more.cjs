// Brief checker, third pass (docs/app-briefcheck-more.js): what "Id." and short forms stand for, regulation and state cites.
// Run: node tests/briefcheck-more.cjs
const assert = require('node:assert/strict');
global.window = {}; global.document = undefined;
require('../docs/app-briefcheck.js');
require('../docs/app-briefcheck-more.js');
const { cites, quotes, regs, sameName } = window.LexBriefMore._test;

const text = 'Mantena v. Johnson, 809 F.3d 721, 727 (2d Cir. 2015). The court said "the petition was denied without any notice." Id. at 729. ' +
  'Marbury v. Madison, 5 U.S. 137, 177 (1803). "a law repugnant to the constitution is void." Id. at 180. ' +
  'Later, "notice must be given to the affected party." 809 F.3d at 730. "nor shall any State deprive any person of life." U.S. Const. amend. XIV, § 1.';
const C = cites(text), Q = quotes(text, C);
assert.deepEqual(Q.map(q => [q.src.k, q.src.vol || q.src.prov, q.src.page, q.pin]), [['fed', '809', 721, 729], ['us', 5, 137, 180], ['fed', '809', 721, 730], ['const', 'amend. XIV, § 1', undefined, undefined]]);
// an "Id." with nothing before it is left alone
assert.equal(quotes('"this quotation has nothing before it at all." Id. at 5.', cites('"this quotation has nothing before it at all." Id. at 5.')).length, 0);
assert.deepEqual(regs('8 C.F.R. § 103.3(a); 40 C.F.R. pt. 60; 8 CFR 103.3').map(r => [r.tt, r.s, r.n]), [['8', '103.3', 2], ['40', '60', 1]]);
// the name in front of a state citation against the decision's own
assert.ok(sameName('State v. McDonald', 'State v. McDonald') && sameName('Smith v. State', 'SMITH v. THE STATE') && sameName('State v. R.J.', 'State v. Jones'));
assert.ok(!sameName('Harper v. State', 'Lovett v. State'));

// statutes and rules: only what the parser knows counts, "§ 922(g)(2)" stands for the section cited before it, "Id. § 187(b)" keeps its subsection
const typed = s => { const m = /^(18 U\.S\.C\.|Fed\. R\. Civ\. P\.|Cal\. Penal Code) (?:§ )?([\d.]+)((?:\(\w+\))*)$/.exec(s); return m && { x: { k: 's', s: m[2], id: m[1] + m[2] }, pin: m[3] }; };
const law = '"who is a fugitive from justice of any kind" 18 U.S.C. § 922(d)(4). "it shall be unlawful for any person" § 922(g)(2). See § 555(a) and Fed. R. Civ. P. 8(a)(2). ' +
  '"Murder is the unlawful killing of a human being" Cal. Penal Code § 187(a). "This section shall not apply here" Id. § 187(b).';
const L = cites(law, typed);
assert.deepEqual(L.filter(c => c.k === 'law').map(c => [c.x.s, c.sub]), [['922', '(d)(4)'], ['922', '(g)(2)'], ['8', '(a)(2)'], ['187', '(a)'], ['187', '(b)']]);
assert.equal(L.find(c => c.k === 'id').sub, '(b)');
assert.deepEqual(quotes(law, L).map(q => [q.src.k, q.src.x.s]), [['law', '922'], ['law', '922'], ['law', '187'], ['law', '187']]);
assert.equal(cites(law).filter(c => c.k === 'law').length, 0);

// which opinion a quotation comes from, and whether the brief says so
const T = window.LexBriefCheck._test;
const at = (t, c) => { const i = t.indexOf('"'); return T.signal(t, i, t.indexOf(c) + c.length); };
assert.equal(at('He wrote "this wolf comes as a wolf." 487 U.S. 654, 699 (1988) (Scalia, J., dissenting).', '654, 699'), 'dissent');
assert.equal(at('As Justice Scalia put it in dissent, "this wolf comes as a wolf." 487 U.S. at 699.', 'at 699'), 'dissent');
assert.equal(at('See id. (Thomas, J., concurring). The Court held "that the Act is valid." 487 U.S. at 660.', 'at 660'), null);
assert.equal(at('"This opinion is split." 1 U.S. 2, 3 (1990) (O’Connor, J., concurring in part and dissenting in part)', '2, 3'), 'part');
const D = { first: 1, ops: [{ k: 'majority', a: 'Mr. Justice HARLAN', p: [['The statute is valid in every one of its parts today.', []]] },
  { k: 'dissent', a: 'Justice Scalia', p: [['But this wolf comes as a wolf, and it frightens nobody.', []], ['The statute is valid in every one of its parts, says the Court.', []]] }] };
const wolf = T.matchQuote(D, 'this wolf comes as a wolf');
assert.equal(wolf.k, 'dissent');
assert.equal(T.mislabeled(wolf, null), 'It comes from Scalia’s dissent, and the cite doesn’t say so.');
assert.equal(T.mislabeled(wolf, 'dissent'), '');
const both = 'The statute is valid in every one of its parts';
assert.equal(T.matchQuote(D, both).k, 'majority');
assert.equal(T.matchQuote(D, both, 'dissent').k, 'dissent');
assert.match(T.mislabeled(T.matchQuote(D, 'valid in every one of its parts today', 'dissent'), 'dissent'), /found in the opinion of the Court/);
assert.equal(T.matchQuote(D, 'valid in every one of its parts today ... this wolf comes as a wolf').status, 'partial');   // two opinions are not one quotation
assert.equal(T.partOf({ k: 'dissent', a: 'Justice Breyer, Justice Sotomayor, and Justice Kagan, dissenting' }), 'the joint dissent');
assert.equal(T.partOf({ k: 'concurrence', a: 'Mr. Justice O’CONNOR, concurring' }), 'O’Connor’s concurrence');
console.log('briefcheck-more: ok');
