/* Searches that mean an issue under a statute (data/issue_patterns.txt, docs/data/issue-index.js), matched by docs/app-plain.js.
   node tests/issue-index.cjs */
'use strict';
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..');
global.window = global;
for (const f of ['docs/data/issue-index.js', 'docs/app-plain.js']) (0, eval)(fs.readFileSync(path.join(ROOT, f), 'utf8'));
const by = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/issue_cases.json'), 'utf8'));
const X = window.ISSUE_INDEX, find = q => { const b = window.LexPlain._find(X.t, q); return b ? `${b.t.k} ${b.t.t}` : ''; };
const WANT = [
  ['class arbitration', '9/2 Class'], ['who decides arbitrability', '9/2 Who'], ['arbitration agreements unconscionable state law', '9/2 State'], ['motion to compel arbitration', '9/2 Stays'],
  ['hostile work environment', '42/2000e-2 Harassment'], ['disparate impact', '42/2000e-2 Practices'], ['mixed motive discrimination', '42/2000e-2 Mixed'], ['religious accommodation at work', '42/2000e-2 Religion'],
  ['fraud on the market', '15/78j Reliance'], ['insider trading', '15/78j Insider'], ['scienter', '15/78j Scienter'], ['loss causation', '15/78j Loss'],
  ['discretionary function exception', '28/2680 Discretionary'], ['Feres doctrine', '28/2680 Service'], ['can I sue the federal government for negligence', '28/2680 State law'],
  ['Monell liability', '42/1983 Cities'], ['failure to train', '42/1983 Supervisors'], ['absolute immunity', '42/1983 Absolute'], ['Younger abstention', '42/1983 Federal courts'],
  ['lodestar', '42/1988 Calculating'], ['prevailing party', '42/1988 Prevailing parties'], ['overtime exemption for salaried employees', '29/207 White'], ['donning and doffing', '29/207 Hours'],
  ['armed career criminal act', '18/924 Violent'], ['categorical approach', '18/924 Burglary'], ['honest services fraud', '18/1341 Honest'], ['wire fraud', '18/1341 A scheme'],
  ['price fixing', '15/1 Price'], ['tying arrangements', '15/1 Tying'], ['rule of reason', '15/1 The rule'], ['arbitrary and capricious', '5/706 Arbitrary'], ['notice and comment rulemaking', '5/706 Notice'],
  ['vote dilution', '52/10301 Vote'], ['procedural default', '28/2254 Procedural'], ['actual innocence', '28/2254 Actual'], ['duty to bargain in good faith', '29/158 The duty'], ['secondary boycott', '29/158 Secondary'],
  ['ERISA preemption', '29/1132 Preemption'], ['withdrawal liability', '29/1132 Terminating'],
  ['Rooker-Feldman doctrine', '28/1257 Lower'], ['adequate and independent state grounds', '28/1257 Adequate'], ['collateral order doctrine', '28/1291 Collateral'], ['final judgment rule', '28/1291 What'],
  ['well-pleaded complaint rule', '28/1331 The well'], ['supplemental jurisdiction', '28/1331 Supplemental'], ['complete diversity', '28/1332 Complete'], ['amount in controversy', '28/1332 The amount'], ['Erie doctrine', '28/1332 State law'],
  ['FOIA exemption 5', '5/552 Internal'], ['deliberative process privilege', '5/552 Internal'], ['reasonable accommodation for a disabled employee', '42/12112 Reasonable'], ['patent eligibility abstract ideas', '35/101 What'],
  ['doctrine of equivalents', '35/101 Equivalents'], ['patent claim construction', '35/101 Reading'], ['class certification', '28a/Civil-23 Common'], ['class action settlement', '28a/Civil-23 Settlement'],
  ['fair use', '17/106 Fair'], ['work made for hire', '17/106 Authors'], ['first sale doctrine', '17/106 Resale'], ['likelihood of confusion', '15/1125 Likelihood'], ['trade dress', '15/1125 Trade'], ['secondary meaning', '15/1125 What'],
  ['false advertising', '15/1125 False'], ['plausibility pleading', '28a/Civil-12 What'], ['genuine issue of material fact', '28a/Civil-56 When'], ['light most favorable to the nonmoving party', '28a/Civil-56 Facts'], ['suspension clause', '28/2241 Suspension'], ['enemy combatants', '28/2241 Executive'],
  ['good time credits', '28/2241 Conditions'], ['crime involving moral turpitude', '8/1227 Aggravated'], ['asylum', '8/1227 Asylum'], ['cancellation of removal', '8/1227 Cancellation'], ['illegal reentry', '8/1227 Illegal'], ['RICO enterprise', '18/1962 What'],
  ['civil RICO injury', '18/1962 Who'], ['pattern of racketeering activity', '18/1962 A pattern'], ['seaman status', '45/51 Who'], ['mandatory retirement age', '29/623 Age limits'], ['age discrimination disparate impact', '29/623 Policies'], ['fraudulent joinder', '28/1441 Diversity'],
  ['complete preemption removal', '28/1441 Federal claims'], ['federal officer removal', '28/1441 Federal officers'], ['automatic stay', '11/523 The automatic'], ['student loans in bankruptcy', '11/523 Student'], ['fraudulent transfer', '11/523 Preferences'], ['absolute priority rule', '11/523 Reorganization'],
  ['environmental impact statement', '42/4332 When'], ['section 1981 retaliation', '42/1981 Retaliation']];
// searches that name something else: no card
const NOT = ['Roe v. Wade', '410 U.S. 113', 'Antonin Scalia', 'Marbury', 'abortion', 'free speech', 'commerce clause', 'property', 'equal protection race', 'original meaning', 'Federalist 78', 'second amendment history',
  'bankruptcy', 'standing', 'due process', 'jury trial', 'separation of powers', 'privacy', 'Harvard Law Review', 'nondelegation', 'takings clause', 'religious freedom', 'death penalty',
  'immigration', 'copyright', 'habeas corpus', 'removal of executive officers', 'fair trial', 'age', 'Korematsu', 'presidential removal power'];
let bad = 0;
for (const [q, w] of WANT) { const g = find(q); if (!g.startsWith(w)) { bad++; console.log(`  "${q}": ${g || '(none)'}, wanted ${w}`); } }
for (const q of NOT) { const g = find(q); if (g) { bad++; console.log(`  "${q}": ${g}, wanted none`); } }
// every issue and case the index names is in the notes it points to
for (const [i, t] of X.t.entries()) {
  const s = fs.readFileSync(path.join(ROOT, 'docs/data/usc-issues', t.k.replace('/', '_') + '.js'), 'utf8'), d = JSON.parse(s.slice(s.indexOf(']=') + 2).trim().replace(/;$/, ''));
  const [h, rows] = d.t[t.i];
  if (h !== t.t || rows.length !== t.n || rows.some(r => !by[r[0]].includes(i))) { bad++; console.log(`  out of date: ${t.k} ${t.t} (run scripts/build_issue_index.py)`); }
}
console.log(`issue index: ${WANT.length + NOT.length} searches, ${X.t.length} issues${bad ? `; ${bad} wrong` : ''}`);
process.exit(bad ? 1 : 0);
