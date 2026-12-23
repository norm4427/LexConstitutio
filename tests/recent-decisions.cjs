#!/usr/bin/env node
/* The lists of recent decisions (docs/data/optext-recent.js, statetext-recent.js) that date-limited and followed searches rely on:
   they must belong to the index now on the site and name opinions it holds. */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
const data = f => JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/data', f + '.js'), 'utf8').replace(/^window\.\w+=/, '').replace(/;\s*$/, ''));
for (const k of ['optext', 'statetext']) {
  const m = data(k + '-meta'), r = data(k + '-recent');
  assert.equal(r.base, m.base, `${k}: the recent list belongs to another build of the index`);
  const runs = r.y.split(',').map(e => e.split('.').map(x => parseInt(x, 36)));
  assert.equal(runs.reduce((a, [c]) => a + c, 0), m.N, `${k}: the years don't cover the index`);
  assert(runs.every(([, y]) => y > 1750 && y < 2100));
  let d = 0, n = 0, last = 0;
  for (const e of r.d.split(',')) {
    const [gap, days] = e.split('.').map(x => parseInt(x, 36));
    assert(gap > 0 || !n, `${k}: opinions out of order`);
    assert(days >= 0 && days <= 366, `${k}: a date outside the year`);
    d += gap; n++; last = Math.max(last, days);
  }
  assert(d < m.N && n > 1000 && last >= 365, `${k}: ${n} opinions, the last one number ${d}`);
  console.log(`${k}: ${n} recent decisions since ${r.from}`);
}
