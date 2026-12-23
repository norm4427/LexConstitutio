// Run with node tests/usc-search.cjs. Builds a three-section U.S. Code index with scripts/build_usc_search.py from a
// fixture in a temporary folder, then searches it with docs/app-search-text.js (LexText.code) as the browser would.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path'), vm = require('node:vm');

const ROOT = path.resolve(__dirname, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'usc-search-'));
const shards = path.join(tmp, 'shards'), ix = path.join(tmp, 'ix'), metaFile = path.join(tmp, 'meta.js');
const sec = (n, h, b) => ({ n: '§ ' + n + '.', h, b });
const T1 = {
  '1': sec('1', 'Words denoting number', [[1, '', 'In determining the meaning of any Act of Congress, words importing the singular include the plural.']]),
  '2': sec('2', 'Repealed. Pub. L. 1, § 1', []),
};
const T42 = {
  '1983': sec('1983', 'Civil action for deprivation of rights', [
    [1, 'a', '<b class="usc-num">(a)</b> Every person who, under color of any statute of any State, subjects any citizen to the deprivation of any rights shall be liable to the party injured.'],
    [1, 'b', '<b class="usc-num">(b)</b> For the purposes of this section, any Act of Congress applicable exclusively to the District of Columbia shall be considered a statute.']]),
  '1985': sec('1985', 'Conspiracy to interfere with civil rights', [
    [1, '', 'If two or more persons conspire to deprive any person of the equal protection of the laws, the party so injured may have an action for damages.']]),
};
for (const [t, obj] of [['1', T1], ['42', T42]]) {
  fs.mkdirSync(path.join(shards, t), { recursive: true });
  fs.writeFileSync(path.join(shards, t, '0.js'), `window.USC_S=window.USC_S||{};window.USC_S["${t}/0"]=${JSON.stringify(obj)};`);
}
// the title's outline, for a row without its text file (an index built from govinfo)
fs.mkdirSync(path.join(tmp, 'data'));
fs.writeFileSync(path.join(tmp, 'data', 't42.js'), 'window.USC_T=window.USC_T||{};window.USC_T["42"]=' +
  JSON.stringify({ t: '42', tree: [['chapter', '21', 'CIVIL RIGHTS', [['1983', 'Civil action', '', 0], ['1985', 'Conspiracy', '', 0]]]] }) + ';');
const py = process.platform === 'win32' ? 'python' : 'python3';
execFileSync(py, [path.join(ROOT, 'scripts', 'build_usc_search.py'), '--site', shards, '--out', ix, '--meta', metaFile, '--base', ''],
  { cwd: ROOT, stdio: 'pipe' });

// a browser stand-in: script tags run the files they name, from the index or the fixture's text
global.window = global;
global.location = { hostname: 'example.org', hash: '' };
const run = f => vm.runInThisContext(fs.readFileSync(f, 'utf8'), { filename: f });
const where = src => {
  const u = src.replace(/\?.*$/, '');
  if (u.startsWith('IX/')) return path.join(ix, u.slice(3));
  if (u.startsWith('TEXT/')) return path.join(shards, u.slice(5));
  if (u.startsWith('DATA/')) return path.join(tmp, 'data', u.slice(5));
  throw Error('unexpected file ' + src);
};
global.document = { createElement: () => ({}), body: { appendChild(el) {
  setImmediate(() => { try { run(where(el.src)); el.onload(); } catch { el.onerror(); } });
} } };
global.DOMParser = class { parseFromString(h) { return { body: { textContent: h.replace(/<[^>]+>/g, '') } }; } };
global.LexCore = {
  esc: s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])),
  loadData: (name, g) => { run(metaFile); Object.assign(window[g], { base: 'IX/', tbase: 'TEXT/', dbase: 'DATA/' }); return Promise.resolve(window[g]); },
  loadScriptOnce: src => new Promise((res, rej) => { try { run(where(src)); res(); } catch (e) { rej(e); } }),
};
run(path.join(ROOT, 'docs', 'app-search-text.js'));
const code = window.LexText.code;
const find = async (q, filters) => { const h = await code.search(q, { limit: 10, filters }); await code.snippets(h.list, q, { n: 10 }); return h.list; };

(async () => {
  const M = await code.ensure();
  assert.equal(M.N, 4);
  assert.deepEqual(M.titles, { '1': [0, 2], '42': [2, 4] });

  // the section with every word comes first, and the link goes to the subsection that holds them
  let r = await find('deprivation of rights color statute');
  assert.equal(r[0].title, '42 U.S.C. § 1983');
  assert.equal(r[0].href, '#/code/42/1983/a');
  assert.match(r[0].meta, /§ 1983\(a\)$/);
  assert.match(r[0].snip, /<mark>deprivation<\/mark>/);
  assert.equal(r[0].shard, 0);

  // a quoted phrase must occur as typed
  r = await find('"equal protection"');
  assert.deepEqual(r.map(x => x.loc), ['42/1985']);
  r = await find('"protection equal"');
  assert.equal(r.length, 0);

  // the title filter, and an unknown title
  r = await find('Act of Congress', { title: '1' });
  assert.deepEqual(r.map(x => x.loc), ['1/1']);
  await assert.rejects(code.search('Act', { filters: { title: '99' } }), /Title 99/);

  // without the row's text file, the outline says where the section is
  const h = await code.search('conspire', { limit: 5 });
  delete h.list[0].shard;
  await code.snippets(h.list, 'conspire', { n: 5 });
  assert.equal(h.list[0].loc, '42/1985');
  assert.match(h.list[0].snip, /<mark>conspire<\/mark>/);

  // a repealed section ranks with no prominence; a word in no section finds nothing
  assert.equal(window.LU_D[0][1][4], 0);
  assert.equal((await find('zyzzyva')).length, 0);
  console.log('usc-search: ok');
})().catch(e => { console.error(e); process.exitCode = 1; }).finally(() => (process.env.KEEP ? console.log(tmp) : fs.rmSync(tmp, { recursive: true, force: true })));
