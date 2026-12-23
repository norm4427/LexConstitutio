#!/usr/bin/env node
/* Which questions to the research assistant (docs/app-assistant.js) are about one state's law. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm'), assert = require('assert');
const ctx = { console, setTimeout, clearTimeout, URLSearchParams, location: { hash: '', hostname: 'localhost' }, addEventListener() {}, navigator: {},
  document: { readyState: 'complete', getElementById: () => null, addEventListener() {}, querySelector: () => null },
  LexCore: { app: {}, loadScriptOnce: () => Promise.resolve(), loadData: () => Promise.resolve({}), hashFor: () => '' } };
ctx.window = ctx;
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../docs/app-assistant.js'), 'utf8'), ctx);
const { _stateOf: of } = ctx.LexAsk;
for (const [q, st] of [['Can police draw blood without a warrant in Texas?', 'Texas'], ["Does Oregon's constitution protect nude dancing?", 'Oregon'],
  ['May a West Virginia court order it?', 'West Virginia'], ['What is the holding of McCulloch v. Maryland?', ''], ['What did George Washington say about parties?', ''],
  ['Do Ohio and Iowa differ on takings?', ''], ['What is strict scrutiny?', '']]) assert.equal(of(q), st, q);
console.log('assistant states: ok');
