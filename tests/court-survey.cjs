#!/usr/bin/env node
/* The court spans that circuit by circuit, state by state and the Court filter rely on (docs/app-state-survey.js): they must cover the index without gaps. */
'use strict';
const fs = require('fs'), path = require('path'), assert = require('assert');
const meta = f => JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/data', f + '.js'), 'utf8').replace(/^window\.\w+=/, '').replace(/;\s*$/, ''));
function covers(spans, from, to, what) {
  let at = from;
  for (const [a, b] of spans.sort((x, y) => x[0] - y[0])) { assert.equal(a, at, `${what}: gap or overlap at ${a}`); assert(b > a); at = b; }
  assert.equal(at, to, `${what}: the last court ends at ${at}, the index at ${to}`);
}
const o = meta('optext-meta'), s = meta('statetext-meta');
assert.equal(Object.keys(o.circuits).length, 13);
covers(Object.values(o.circuits), o.counts.scotus, o.N, 'courts of appeals');
covers(Object.values(s.courts), 0, s.N, 'state courts');
console.log(`court spans: ok; 13 circuits, ${Object.keys(s.courts).length} state courts`);
