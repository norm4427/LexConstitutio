/* Checks the "Doctrines" panel on case pages (docs/app.js mountCaseDoctrines) against the built data
   (docs/data/case-doctrines/, scripts/build_case_doctrines.py) with a stand-in element, no browser.
   Run from the repo root:  node tests/case-doctrines.cjs */
const fs = require('fs'), assert = require('assert');
const src = fs.readFileSync('docs/app.js', 'utf8');
const grab = re => { const m = src.match(re); assert(m, 'missing ' + re); return m[0]; };
const fnText = grab(/  const DOC_WHY = [\s\S]*?\n  function mountCaseDoctrines[\s\S]*?\n  }\n/);
const shardText = grab(/const caseShard = id => \{[^\n]*\};/);
const load = (path, name) => { const w = {}; new Function('window', fs.readFileSync(path, 'utf8'))(w); return w[name]; };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const loadData = (name, g) => Promise.resolve(load(`docs/data/${name}.js`, g));
const make = new Function('esc', 'loadData', `let routeToken = 1; ${shardText}\n${fnText}\nreturn { mountCaseDoctrines, caseShard };`);
const { mountCaseDoctrines, caseShard } = make(esc, loadData);
const el = () => ({ hidden: true, isConnected: true, innerHTML: '' });

(async () => {
  const tick = () => new Promise(r => setTimeout(r, 20));
  // Bruen: Second Amendment with its side first; the shared fundamental-rights section rows only under "Also listed on"
  let e = el(); mountCaseDoctrines(e, '2021/20-843'); await tick();
  assert(!e.hidden, 'Bruen panel shown');
  const [main, rest] = e.innerHTML.split('Also listed on');
  assert(/Second Amendment/.test(main) && /Side: Individual right/.test(main), 'Bruen: Second Amendment side');
  assert(!/Voting/.test(main) && /Voting/.test(rest), 'Bruen: Voting only under Also listed on');
  // Morrison v. Olson: both separation-of-powers camps, the dissent named
  e = el(); mountCaseDoctrines(e, '1987/87-1279'); await tick();
  assert(/Scalia, J., dissenting: Formalism/.test(e.innerHTML) && /Functionalism/.test(e.innerHTML), 'Morrison sides');
  // a case on no doctrine page stays hidden
  e = el(); mountCaseDoctrines(e, 'no/such-case'); await tick();
  assert(e.hidden && !e.innerHTML, 'unknown case hidden');
  // the hash agrees with the build script's bucket for a sample of ids
  const { execSync } = require('child_process');
  const ids = ['2021/20-843', '1957/1_misc', 'scdb/1931-120', '1789-1850/5us137', '1940-1955/319us624'];
  const py = execSync(`python3 -c "import sys;sys.path.insert(0,'scripts');from build_case_shards import bucket;print(' '.join(bucket(i)[0] for i in sys.argv[1:]))" ${ids.map(i => `'${i}'`).join(' ')}`).toString().trim().split(' ');
  ids.forEach((id, i) => assert.strictEqual(caseShard(id)[0], py[i], 'shard ' + id));
  // every row's doctrine exists in the index
  const X = load('docs/data/doctrines-index.js', 'DOCTRINES_INDEX'), known = new Set(X.d.map(d => d[0]));
  let rows = 0;
  for (const f of fs.readdirSync('docs/data/case-doctrines')) {
    const k = f[0], R = load('docs/data/case-doctrines/' + f, 'CASE_DOC_' + k);
    for (const [id, rs] of Object.entries(R)) { assert.strictEqual(caseShard(id)[0], k, 'file ' + id); rs.forEach(r => { rows++; assert(known.has(r[0]), 'doctrine ' + r[0]); }); }
  }
  console.log('case-doctrines: ok (' + rows + ' rows)');
})().catch(e => { console.error(e); process.exit(1); });
