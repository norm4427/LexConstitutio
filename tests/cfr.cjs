const assert = require('node:assert/strict');
const app = {};
global.window = { LexCore: { app, esc: s => s.replaceAll('<', '&lt;') } };
global.location = { hash: '#/code/cfr' };
require('../docs/app-cfr.js');
const data = {
  'cfr/t1': { parts: [['1', 'Part 1'], ['2', 'Part 2']] },
  'cfr/1/p1': [['h', 'Heading'], ['p', '<script>'], ['row', ['A', 'B']]]
};

async function run(t, p) {
  await window.LexCFR(['code', 'cfr', t, p], Array(51).fill('Example'),
    (...x) => x.join(''), k => data[k]);
  return app.innerHTML;
}
(async () => {
  assert.ok((await run()).includes('#/code/cfr/1'));
  assert.ok((await run('1')).includes('#/code/cfr/1/2'));
  const part = await run('1', '1');
  assert.ok(part.includes('&lt;script>'));
  assert.ok(part.includes('#/code/cfr/1/2'));
  assert.ok((await run('1', '2')).includes('title-1/part-2'));
  assert.ok((await run('35')).includes('Reserved.'));
})().catch(e => { console.error(e); process.exitCode = 1; });
