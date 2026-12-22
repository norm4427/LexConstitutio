// Run the site's actual search code against the files served by GitHub Pages.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = require('node:path');
const docs = path.resolve(__dirname, '../docs');
const ctx = vm.createContext({
  addEventListener() {},
  document: {
    createElement: () => ({}),
    body: { appendChild(script) {
      load(script.src.split('?')[0]);
      script.onload();
    } },
  },
});
ctx.window = ctx; ctx.lcUrl = p => p;
function load(name) {
  vm.runInContext(fs.readFileSync(path.join(docs, name), 'utf8'), ctx, { filename: name });
}
load('../site-data/articles/articles.js');
ctx.LexCore = { articlesFor: async ids => new Map(ctx.CL_DATA.articles.filter(a => ids.includes(a.id)).map(a => [a.id, a])), journalName: id => id };
load('app-assistant.js');

(async () => {
  const ask = ctx.LexAsk;
  const result = await ask._search('AR-15');
  const keys = r => r.res.map(row => row.d.r[0]).join(',');
  assert.ok(result.res.length);
  assert.equal(result.terms.map(t => t[0]).join(','), 'ar15');
  for (const alias of ['AR15', 'AR 15', 'AR-15s', 'AR‑15', 'AR–15', 'AR-15’s']) {
    assert.equal(keys(await ask._search(alias)), keys(result), alias);
  }
  const first = result.res[0].pid;
  assert.match((await ask._texts([first]))[first], /AR[-‑]?15/i);
  for (const [query, expected] of [['AK-47', 'ak47'], ['K–12', 'k12'], ['M-16', 'm16'], ['B-52', 'b52'], ['ar[o]se', 'arose']]) {
    assert.equal((await ask._search(query)).terms.map(t => t[0]).join(','), expected, query);
  }
  assert.ok((await ask._search('15 U.S.C.')).terms.some(([term]) => term === '15'));
  assert.ok((await ask._search('Marbury')).res.length);
  const R = ctx.RS_META;
  assert.equal(R.n, R.L.length);
  assert.equal(Object.values(R.G).flat().reduce((n, row) => n + row.at(-1), 0), R.n);
  load('data/rs/vec.js');
  const V = ctx.RS_VEC;
  assert.equal(V.n, R.n);
  let n = 0;
  for (let k = 0; k < V.files; k++) {
    const bytes = fs.readFileSync(path.join(docs, 'data/rs/v-' + k + '.bin'));
    assert.equal(bytes.length, Math.min(V.shard, V.n - n) * V.dim);
    for (let j = 0; j < bytes.length; j += V.dim, n++) {
      assert.ok(bytes.subarray(j, j + V.dim).some(Boolean), 'Missing vector at passage ' + n);
    }
  }
  assert.equal(n, R.n);
  console.log('Research search passed with', n, 'passage vectors.');
})().catch(error => { console.error(error); process.exitCode = 1; });
