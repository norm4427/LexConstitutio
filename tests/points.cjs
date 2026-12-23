// Find authority: the search page and the index builder must cut words the same way, and the built files must hold what they promise.
const fs = require('fs'), vm = require('vm'), path = require('path'), { execFileSync } = require('child_process');
const root = path.join(__dirname, '..'), read = f => fs.readFileSync(path.join(root, f), 'utf8');
const ok = (x, m) => { if (!x) { console.error('FAIL ' + m); process.exit(1); } };
const js = read('docs/app-search-text.js');
const py = /SUFFIX = re\.compile\(r'(.*?)'\)/.exec(read('scripts/build_points_index.py'))[1];
ok(js.includes(py), 'the endings cut off words differ between app-search-text.js and build_points_index.py');
const w = { }; w.window = w; vm.createContext(w);
vm.runInContext(read('docs/data/points-meta.js'), w);
const M = w.POINTS_META;
ok(M.N > 50000 && M.cases > 8000, 'the index is too small');
if (fs.existsSync(path.join(root, 'site-data/points/r-0.js'))) {
  const last = Math.floor((M.N - 1) / M.block);
  vm.runInContext(read('site-data/points/r-0.js') + read(`site-data/points/r-${last}.js`), w);
  ok(w.PT_D[last].length === M.N - last * M.block, 'the last block is short');
  for (const d of w.PT_D[0]) ok(/^[A-Z][^]*[.”]$/.test(d[0]) && (d[0].match(/“/g) || []).length === (d[0].match(/”/g) || []).length && d[2] > 0 && d[3].includes('/'), 'a bad description: ' + d[0]);
}
const C = JSON.parse(read('docs/data/points-cir-meta.js').replace(/^[^=]*=/, '').replace(/;$/, ''));
ok(C.N > 170000 && C.cases > 70000 && C.k1 === M.k1 && C.shards === M.shards, 'the courts of appeals index is too small');
console.log(`points: ${M.N} descriptions of ${M.cases} cases; ${C.N} of ${C.cases} appeals decisions`);
