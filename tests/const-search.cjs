// Search the state constitutions: runs docs/app-const-search.js on the built index (site-data/const-search) as the browser would.
const fs = require('fs'), vm = require('vm'), path = require('path');
const root = path.join(__dirname, '..'), read = f => fs.readFileSync(path.join(root, f), 'utf8');
const ok = (x, m) => { if (!x) { console.error('FAIL ' + m); process.exit(1); } };
if (!fs.existsSync(path.join(root, 'site-data/const-search/d-0.js'))) { console.log('const-search: no index here, skipped'); process.exit(0); }
const w = { console, setTimeout, TextEncoder, URLSearchParams, location: { hash: '', hostname: 'localhost' }, addEventListener() {}, document: { addEventListener() {}, body: {} } };
w.window = w; w.globalThis = w; vm.createContext(w);
const run = f => vm.runInContext(read(f), w, { filename: f }), done = new Set();
w.lcUrl = p => p;
w.LexCore = { app: {}, esc: String, fmt: String, hashFor: (r, o) => `#/${r}?${new URLSearchParams(o)}`, bulkUrl: p => 'site-data/' + p,
  loadData: async (f, g) => { if (!w[g]) run(`docs/data/${f}.js`); return w[g]; },
  loadScriptOnce: async f => { if (!done.has(f)) { done.add(f); run(f.startsWith('site-data') ? f : 'docs/' + f); } } };
(async () => {
  run('docs/app-const-search.js');
  const F = (q, st) => w.LexConst.find(q, st).then(x => x.rows.map(r => `${r.st}/${r.key}`));
  const has = async (q, st, key) => { const L = await F(q, st); ok(L.slice(0, 2).includes(`${st}/${key}`), `"${q}" in ${st}: expected ${key}, got ${L.slice(0, 4)}`); };
  await has('abortion', 'mi', 'I-28'); await has('privacy', 'ca', 'I-1'); await has('right to privacy', 'mt', 'II-100');
  await has('warrantless car search', 'tx', 'I-9'); await has('gun rights', 'pa', 'I-21'); await has('school funding', 'ks', 'VI-6');
  const guns = await F('guns'), fish = await F('right to hunt and fish'), quoted = await F('"cruel or unusual"');
  ok(guns.length >= 40 && guns.length <= 46, 'arms provisions: ' + guns.length);
  ok(fish.length >= 20 && new Set(fish.map(x => x.slice(0, 2))).size === fish.length, 'one section for each state');
  ok(quoted.length >= 12 && quoted.length <= 30, 'quoted words: ' + quoted.length);
  ok(!(await F('cryptocurrency zebra')).length, 'words no constitution has');
  ok(/Art\. II, § 10/.test((await w.LexConst.find('right to privacy', 'mt')).rows[0].label), 'Montana’s sections by their own numbers');
  ok((await w.LexConst.inState('Texas', 'police search my car without a warrant')).includes('#/code/txcons/I-9'), 'the assistant’s box');
  console.log(`const-search: ${w.CONST_SEARCH_META.sections} sections; ${guns.length} states on arms, ${fish.length} on hunting and fishing`);
})().catch(e => { console.error(e); process.exit(1); });
