#!/usr/bin/env node
/* A case page opened first (docs/app.js viewCaseLite): a decided case is drawn from its small file without the list of all
   cases or the docket; a pending one waits for both; the preload in docs/index.html asks for the same files. */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
const read = f => fs.readFileSync(path.join(__dirname, '../docs', f), 'utf8'), js = read('app.js');
const text = js.match(/\n  function viewCaseLite[\s\S]*?\n  }\n/)[0];
const D = { 'a/1': { n: 'A v. B', dec: '1966-06-13', m: [1, 0.5, 9] }, 'a/2': { n: 'C v. D' } };
async function open(id, had) {
  const asked = [], drawn = [], window = had ? { SCOTUS_LITE: had } : {};
  const loadData = (n, g) => { asked.push(n); return Promise.resolve(window[g] || (n === 'scotus-lite' ? { cases: [{ id: 'a/1', n: 'A v. B' }, { id: 'a/3', n: 'E v. F' }] } : n === 'docket' ? { cases: [{ id: 'a/9' }] } : n.startsWith('case/') ? D : [])); };
  new Function('window', 'loadData', 'renderCase', `let routeToken = 1, first = null; const app = {}, caseShard = () => '00', casePreview = () => {}, scdbLinks = () => {},
    caseMap = S => new Map(S.cases.map(c => [c.id, c])), viewCase = () => { throw new Error('the full list'); }; ${text}; viewCaseLite(${JSON.stringify(id)});`)(window, loadData, (...a) => drawn.push(a));
  await new Promise(r => setTimeout(r, 20));
  assert.equal(drawn.length, 1, id + ' drawn once');
  return { asked, S: drawn[0][0], K: drawn[0][2], I: drawn[0][3] };
}
(async () => {
  let r = await open('a/1');
  assert(!r.asked.includes('scotus-lite') && !r.asked.includes('docket'), 'a decided case waits for neither list');
  assert(r.S.part && r.S.lite); assert.deepEqual(r.S.cases, [{ id: 'a/1', n: 'A v. B', dec: '1966-06-13', full: true }]); assert.deepEqual(r.I.c['a/1'], [1, 0.5, 9]);
  for (const id of ['a/2', 'a/9']) { r = await open(id); assert(r.asked.includes('scotus-lite') && r.asked.includes('docket') && !r.S.part && r.K.cases.length, id + ' pending: the list and the docket'); }
  r = await open('a/1', { cases: [{ id: 'a/1' }, { id: 'a/3' }] });
  assert(!r.S.part && r.S.cases.length === 2 && r.S.cases[0].full, 'the list is used when it is there');
  assert(!/cm \? \[[^\]]*scotus-lite/.test(read('index.html')), 'the list is not preloaded for a case page');
  console.log('case page first: ok');
})().catch(e => { console.error(e); process.exit(1); });
