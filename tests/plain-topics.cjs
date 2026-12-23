/* The everyday-words table (data/plain_topics.txt, docs/data/plain-topics.js) and its matcher (docs/app-plain.js).
   node tests/plain-topics.cjs */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert'), cp = require('child_process');
const ROOT = path.join(__dirname, '..');
global.window = global;
for (const f of ['docs/data/plain-topics.js', 'docs/app-plain.js']) (0, eval)(fs.readFileSync(path.join(ROOT, f), 'utf8'));
const T = window.PLAIN_TOPICS, find = q => { const b = window.LexPlain._find(T, q); return b ? b.t.t : ''; };

const WANT = [
  ['can the president fire agency heads', 'power to remove'], ['firing jerome powell', 'power to remove'], ['Humphreys independent agencies', 'power to remove'],
  ['is abortion legal', 'Abortion'], ['gay marriage', 'Same-sex marriage'], ['Can same-sex couples marry?', 'Same-sex marriage'],
  ['warrantless search of a cell phone', 'searches of a phone'], ['do cops need a warrant for my phone', 'searches of a phone'],
  ['cops searching my car', 'searches of a car'], ['can police enter my house without a warrant', 'Entering a home'],
  ['gun rights', 'Gun rights'], ['are assault weapons bans constitutional', 'Gun rights'], ['can states ban guns in churches', 'Where guns'],
  ['death penalty', 'The death penalty'], ['death penalty for minors', 'sentences for minors'], ['juvenile life without parole', 'Life sentences for teenagers'],
  ['who can sue in federal court', 'Who can bring'], ['school prayer', 'Prayer and religion'], ['ten commandments in classrooms', 'Prayer and religion'],
  ['affirmative action in college admissions', 'Affirmative action'], ['immunity for police officers', 'Suing the police'], ['can I sue a cop', 'Suing the police'],
  ['excessive force', 'use of force'], ['can the president be prosecuted', 'prosecuting the President'], ['executive orders', 'Executive orders'],
  ['birthright citizenship', 'Birthright'], ['tariffs', 'Tariffs'], ['can the president impose tariffs', 'Tariffs'], ['hate speech', 'Hate speech'],
  ['yelling fire in a crowded theater', 'Threats'], ['flag burning', 'Flag burning'], ['is tiktok ban legal', 'Social media'], ['can the government censor social media', 'Social media'],
  ['eminent domain', 'Eminent domain'], ['civil forfeiture', 'Fines and taking'], ['police took my cash', 'Fines and taking'], ['double jeopardy', 'tried twice'],
  ['right to remain silent', 'remain silent'], ['pleading the fifth', 'remain silent'], ['right to a lawyer', 'right to a lawyer'], ['transgender athletes', 'Transgender'],
  ['nationwide injunctions', 'Nationwide'], ['student loan forgiveness', 'Major questions'], ['obamacare mandate', 'health insurance mandate'], ['can they force me to buy health insurance', 'health insurance mandate'],
  ['sanctuary cities', 'Sanctuary'], ['can states ignore federal law', 'Federal law against'], ['can Texas secede', 'Secession'], ['Citizens United money in politics', 'Money in politics'],
  ['gerrymandering', 'Gerrymandering'], ['can felons vote', 'Voting'], ['voter ID laws', 'Voter ID'], ['stop and frisk', 'Stop and frisk'], ['geofence warrants', 'Tracking'],
  ['vaccine mandates', 'vaccination'], ['book bans', 'Speech at school'], ['teacher fired for facebook post', 'government employees'], ['separation of church and state', 'Church and state'],
  ['homeless camping bans', 'Homelessness'], ['solitary confinement', 'Solitary confinement'], ['major questions doctrine', 'Major questions'], ['stare decisis', 'Overruling'],
  ['does the first amendment apply to private companies', 'private companies'], ['assisted suicide', 'right to die'], ['separation of powers removal power', 'power to remove'],
  ['Can my spouse be forced to testify against me?', 'husband or wife'], ['Can the government read my mail?', 'Opening the mail'], ['Can the government take my passport?', 'Passports'],
  ['Can I sue my state in federal court?', 'Suing a state'], ['Can a state sue the federal government?', 'States suing'], ['Can a tribe prosecute a non-Indian?', 'Crimes on tribal land'],
  ['Can police search my garage?', 'Searching a garage'], ['Can I wear a political shirt to vote?', 'Political clothing'], ['Can TV cameras be in a courtroom?', 'Cameras'],
  ['can congress limit the jurisdiction of the supreme court', 'limiting what courts'], ['can congress ratify an interstate compact', 'Agreements between'], ['i was jailed for not paying a fine', 'can’t pay'],
  ['does the eleventh amendment protect cities', 'Suing cities'], ['can a jury verdict be challenged for racial bias', 'jurors said'], ['can union organizers come onto a farm', 'Union organizers'],
  ['no black people on the grand jury', 'choosing a grand jury'], ['Can my boss at a private company fire me for my political views?', 'private employers'], ['can the police lie during an interrogation', 'police deception']];
// searches that name something else: no card
const NOT = ['Roe v. Wade', '410 U.S. 113', 'Antonin Scalia', 'Marbury', 'Karoline Leavitt', 'bankruptcy', 'patent claim construction', '42 U.S.C. 1983', 'Akhil Amar',
  'Federalist 78', 'maritime lien', 'tax court', 'Miranda Fricker', 'Reconstructing Section 2', 'Harvard Law Review', 'antitrust merger', 'Trademark law', 'unreasonable search law'];
let bad = 0;
for (const [q, w] of WANT) { const g = find(q); if (!g.includes(w)) { bad++; console.log(`  "${q}": ${g || '(none)'}, wanted ${w}`); } }
for (const q of NOT) { const g = find(q); if (g) { bad++; console.log(`  "${q}": ${g}, wanted none`); } }

// the builder's matcher (Python) and this one agree
const qs = WANT.map(x => x[0]).concat(NOT);
const py = cp.spawnSync('python3', ['-c', `import sys,json;sys.path.insert(0,'scripts');import build_plain_topics as b
T=b.load('plain-topics.js');print(json.dumps([(b.match(T,q) or {}).get('t','') for q in json.loads(sys.stdin.read())]))`], { cwd: ROOT, input: JSON.stringify(qs), encoding: 'utf8' });
if (py.status === 0) JSON.parse(py.stdout).forEach((t, i) => { if (t !== find(qs[i])) { bad++; console.log(`  Python and JavaScript differ on "${qs[i]}": ${t} / ${find(qs[i])}`); } });
else console.log('  (python3 not run: ' + py.stderr.split('\n').slice(-2)[0] + ')');
for (const t of T) { assert(t.d.length && t.c.length && t.p.length, t.t); }
// a clause a card quotes is in the Constitution word for word
(0, eval)(fs.readFileSync(path.join(ROOT, 'docs/data/constitution.js'), 'utf8'));
const units = new Map(window.CONSTITUTION.units.map(u => [u.id, u.text])), unitOf = new Map(window.CONSTITUTION.clauses.map(c => [c.id, c.unit]));
for (const t of T) if (t.k) assert((units.get(unitOf.get(t.k[0])) || '').includes(t.k[2].replace(/^… | …$/g, '')), t.t + ': the clause quoted');
if (bad) { console.log(bad + ' failed'); process.exit(1); }
console.log(`plain-topics: ${T.length} topics; ${WANT.length} everyday searches and ${NOT.length} others behave`);
