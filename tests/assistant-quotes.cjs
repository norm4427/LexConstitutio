// Which sentences the research assistant may quote as an answer (docs/app-assistant.js).
const fs = require('fs'), path = require('path'), assert = require('assert');
const src = fs.readFileSync(path.join(__dirname, '../docs/app-assistant.js'), 'utf8');
const names = ['SKIP_SENT', 'ROUTINE', 'DECIDES', 'FACTS', 'ASKS', 'DANGLES', 'garbled', 'okSentence'];
const code = names.map(n => { const m = src.match(new RegExp(`^  const ${n} = .*;.*$`, 'm')); assert(m, n + ' is gone'); return m[0]; }).join('\n');
const X = new Function(code + `\nreturn { ${names.join(', ')} };`)();
for (const s of ['Justice Byron White wrote the opinion for a 6-3 court.', 'Justice Byron R. White, writing for a 6-3 majority, reversed the lower court.', 'Justice Potter Stewart delivered the opinion of the 6-3 plurality.',
  'On October 20, 2003, without issuing a decision in the case, the Court sent it back to Arizona state court for further consideration.', 'Justice Joseph McKenna took no part in the consideration or decision of the case.',
  'An alien described in paragraph (2) is subject to any applicable grounds of inadmissibility or deportability under section 11 So in original.',
  'The Reconstruction Finance Corporation, a government agency 301335 -41-0 which" is empowered by statute to sue and be sued, must pay.'])
  assert(!X.okSentence(s), 'quoted: ' + s);
for (const s of ['A case in which the Court held that garbage placed on the sidewalk was not protected under the Fourth Amendment.', 'In a 5-4 opinion delivered by Justice Anthony Kennedy, the Court held that both states\' laws violated the commerce clause.',
  'Section 182 violates the Equal Protection Clause of the Fourteenth Amendment.', 'The Privileges or Immunities Clause was the basis for striking down a California law that limited welfare benefits.'])
  assert(X.okSentence(s) && !X.FACTS.test(s) && !X.ASKS.test(s) && !X.DANGLES.test(s), 'left out: ' + s);
assert(X.FACTS.test('Petitioner in this habeas corpus proceeding claims that his rights were violated.') && X.ASKS.test('Second, was the question whether the applicant was participating in illegal conduct.') && X.DANGLES.test('As such, they must be strictly construed.'));
console.log('assistant-quotes: ok');
