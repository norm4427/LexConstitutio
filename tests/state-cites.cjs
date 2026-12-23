// State court citations (docs/app-state-cites.js): what counts as a citation in a text and in the search box.
// Run: node tests/state-cites.cjs
const assert = require('node:assert/strict'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..'), js = f => (0, eval)(fs.readFileSync(path.join(ROOT, f), 'utf8'));
global.window = global;
js('docs/data/state-cites.js');
global.LexCore = { loadData: async () => window.STATE_CITE_REPS, bulkUrl: p => 'site-data/' + p, loadScriptOnce: async p => js(p.split('?')[0]) };
js('docs/app-state-cites.js');
(async () => {
  await LexStateCites._load();
  const keys = t => LexStateCites._scan(t).map(c => c.file + ' ' + c.key);
  assert.deepEqual(keys('State v. McDonald, 661 S.W.2d 497 (Mo. banc 1983); High v. State, 247 Ga. 289 (276 SE2d 5) (1981); Gose, 2008 WY 126, ¶ 15'),
    ['sw2d-66 661|497', 'ga-24 247|289', 'se2d-27 276|5', 'wy-2008 2008|126']);
  assert.deepEqual(keys('State v. Tyler, 77 Wn.2d 726, 466 P. 2d 120 (1970); State v. Gwynne, 2022-Ohio-4607'), ['wash2d-7 77|726', 'p2d-46 466|120', 'ohio-2022 2022|4607']);
  assert.deepEqual(keys('42 U.S.C. § 1983; 410 U.S. 113; 133 F.4th 114; 12 In 5; on May 4, 1999, at 10 Or 12; 28 U.S. 5'), []);
  const at = async q => (await LexStateCites.find(q)).map(x => x[1].split('/')[0]);
  assert.deepEqual(await at('661 sw2d 497'), ['mo']);
  assert.deepEqual(await at('Gose v. City of Douglas, 2008 WY 126'), ['wy']);
  assert.deepEqual(await at('section 1983 or 42 states'), []);
  // the file list matches the files, and every address is one the site has
  const files = new Set(fs.readdirSync(path.join(ROOT, 'site-data/state-cites')));
  let n = 0;
  for (const [rep, s] of Object.entries(STATE_CITE_REPS)) for (const r of s.split(',')) { const [a, z = a] = r.split('-').map(Number); for (let b = a; b <= z; b++, n++) assert.ok(files.has(`${rep}-${b}.js`), `${rep}-${b}`); }
  assert.equal(n, files.size);
  console.log(`state citations: ok; ${n} files`);
})().catch(e => { console.error(e); process.exit(1); });
