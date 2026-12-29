// Legislative history must resolve an act by ID, never by title or order in the credits.
const assert = require('node:assert/strict');
global.window = { LexCore: { esc: String, fmt: String, fmtDate: String, loadData: async () => window.ACT_NAMES } };
require('../docs/data/act-names.js');
require('../docs/app-leghist.js');
const index = window.ACT_NAMES.n;
const ids = [...new Set(index.map(x => x[1]).filter(Boolean))];
const credits = ids.map(key => key.replace(/^pl-/, '').replace('-ch', ' ch. '));
const law = '92-318';
const render = async ids => {
  window.USC_HIST = { '20/1681': { laws: ids.map(id => [id]), am: { [law]: [] } } };
  window.USC_LEG = Object.fromEntries(ids.map(id => [id, {}]));
  const pane = {};
  window.LexLegHist.mount(pane, '20', '1681', new URLSearchParams());
  await new Promise(resolve => setImmediate(resolve));
  return pane.innerHTML;
};
(async () => {
  const html = await render(credits);
  const targets = [...html.matchAll(/href="#\/act\/([^"]+)"/g)].map(m => m[1]).sort();
  console.log('Distinct act IDs linked in synthetic source credits:', new Set(targets).size, 'of', ids.length);
  assert.deepEqual(targets, ids.slice().sort());
  assert.doesNotMatch(html, />enacted<|>amended</);
  const sample = await render([law, '111-148', '1890-07-02 ch. 647', '999-999', 'R.S. §1979']);
  assert.match(sample, /#\/act\/pl-92-318"/);
  assert.doesNotMatch(sample, /#\/act\/pl-92-318">Title IX/);
  assert.match(sample, /#\/act\/pl-111-148">Patient Protection and Affordable Care Act/);
  assert.match(sample, /#\/act\/1890-07-02-ch647">Sherman Act/);
  assert.doesNotMatch(sample, /#\/act\/(?:pl-999-999|rs)/);
  window.LEX_ACTS_OFF = true;
  assert.doesNotMatch(await render([law]), /#\/act\//);
  window.LEX_ACTS_OFF = false;
  window.LexCore.loadData = async () => { throw new Error('offline'); };
  const fallback = await render(['111-148']);
  assert.match(fallback, /link\/plaw\/111\/public\/148/);
  assert.doesNotMatch(fallback, /#\/act\//);
})().catch(e => { console.error(e); process.exitCode = 1; });
