// Everyday questions and the federal law that answers them (docs/data/plain-laws.js, matched by docs/app-plain.js).
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..'), read = f => fs.readFileSync(path.join(root, f), 'utf8');
const ok = (x, m) => { if (!x) { console.error('FAIL ' + m); process.exit(1); } };
const w = { LexCore: {} }; w.window = w;
for (const f of ['docs/app-plain.js', 'docs/data/plain-laws.js']) new Function('window', read(f))(w);
const T = w.PLAIN_LAWS.t, law = q => { const b = w.LexPlain._find(T, q); return b ? b.t.t : ''; };
for (const [q, name] of [['What federal law lets me get government records?', 'Freedom of Information'], ['Which federal law bans age discrimination at work?', 'Age Discrimination'], ['Can debt collectors call me at work?', 'Fair Debt'],
  ['Can my landlord refuse to rent to me because I have kids?', 'Fair Housing'], ['Can a felon own a gun?', 'Gun Control'], ['Is it illegal to record a phone call?', 'Wiretap'], ['What law stops robocalls?', 'Telephone Consumer'],
  ['Can the president send the army into cities?', 'Insurrection'], ['Can I sue the federal government for an accident?', 'Federal Tort'], ['Is insider trading a crime?', 'Securities Exchange'], ['Can a store refuse a service dog?', 'Americans with']])
  ok(law(q).startsWith(name), `"${q}" gave "${law(q)}", not ${name}`);
// constitutional questions and case names stay with the topics and the cases
for (const q of ['strict scrutiny', 'gerrymandering', 'can police search my car', 'qualified immunity', 'freedom of speech in schools', 'second amendment', 'Can Puerto Rico residents vote for president?', 'Roe v. Wade', '42 U.S.C. 1983', 'due process', 'school prayer'])
  ok(!law(q), `"${q}" should have no law, got "${law(q)}"`);
for (const t of T) ok(t.q.length > 40 && !/<|&[a-z]+;| 11 S|undefined/.test(t.q) && t.k.every(k => /^\d+a?\/\S+$/.test(k[0]) && k[1] && k[2]), 'a bad entry: ' + t.t + ' ' + t.q.slice(0, 80));
ok(w.LexPlain.asksLaw('What law stops robocalls?') && !w.LexPlain.asksLaw('Can a felon own a gun?'), 'asksLaw');
console.log(`plain-laws: ${T.length} laws`);
