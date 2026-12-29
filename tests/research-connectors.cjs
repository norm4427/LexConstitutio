// The Boolean verifier is used by opinion search, saved searches and state surveys.
const assert = require('node:assert/strict');
global.window = global;
require('../docs/app-boolean.js');
const B = LexBool;
const checks = [
  ['court /3 court', 'The court held.', false],
  ['court NEAR/1 court', 'court order', false],
  ['court +2 court', 'court order court', true],
  ['court /s court', 'One court. Another court.', false],
  ['court /p court', 'One court. Another court.', true],
  ['court /p court', 'One court.', false],
  ['vote! /1 votes', 'Count the votes.', false],
  ['vote! /1 votes', 'vote votes', true],
  ['"due process" /1 "due process"', 'due process', false],
  ['"due process" /1 "due process"', 'due process due process', true],
  ['court +S rules', 'The court rules.', true],
  ['court +P rules', 'The court adjourns. It rules.', true],
  ['court +P rules', 'The rules of court.', false],
  ['court /S rules', 'The court adjourns. It rules.', false],
  ['court /S rules', 'The court in Roe v. Wade rules.', true],
  ['"speech OR press"', 'speech or press', true],
];
let n = 0;
for (const [q, txt, expected] of checks) {
  const ast = B.parse(q);
  const match = B.match(ast, { ops: [{ p: [[txt]] }] });
  assert.equal(!!B.locate(ast, [txt]), match);
  if (match === expected && (q.includes('NEAR') || B.detect(q))) n++;
  else console.log('miss', q, txt);
}
console.log(n + '/' + checks.length + ' connector probes passed');
assert.equal(n, checks.length);
