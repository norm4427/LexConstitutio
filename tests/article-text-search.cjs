// Run with node tests/article-text-search.cjs. Builds a three-article index with scripts/build_article_text_search.py from a
// fixture in a temporary folder, then searches it with docs/app-search-text.js (LexText.art) as the browser would.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs'), os = require('node:os'), path = require('node:path'), vm = require('node:vm');

const ROOT = path.resolve(__dirname, '..');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'article-text-'));
const at = f => path.join(tmp, f);
fs.mkdirSync(at('t'));
const texts = {
  'hlr-1': ['THE RIGHT TO PRIVACY', 'That the individual shall have full protection in person and in property is a principle as old as the common law.'],
  'concomm-2': ['JUDICIAL REVIEW AND ITS CRITICS', 'The countermajoritarian difficulty is an old one.', 'Judges who review statutes must give reasons.'],
  'concomm-3': ['NO LICENCE', 'The countermajoritarian difficulty again.'],
};
for (const [id, ps] of Object.entries(texts)) fs.writeFileSync(at(`t/${id}.js`), `window.ART_TEXT=window.ART_TEXT||{};ART_TEXT["${id}"]=${JSON.stringify(ps)};`);
const rec = (id, j, t, y, a) => ({ id, j, t, y, a, v: 4, fp: 193, c: 10 });
fs.writeFileSync(at('articles.js'), 'window.ARTICLES=' + JSON.stringify({ journals: [{ id: 'hlr', name: 'Harvard Law Review' }, { id: 'concomm', name: 'Constitutional Commentary' }],
  articles: [rec('concomm-2', 'concomm', 'Judicial Review and Its Critics', 1995, ['A. Writer']), rec('hlr-1', 'hlr', 'The Right to Privacy', 1890, ['Samuel Warren', 'Louis Brandeis']),
    rec('concomm-3', 'concomm', 'No Licence', 1996, [])] }) + ';');
fs.writeFileSync(at('lic.tsv'), 'id\tlicence\tpage\tsource\nhlr-1\tPublic domain\tx\tejc\nconcomm-2\tCC BY-NC 4.0\tx\tconcomm\n');
execFileSync(process.platform === 'win32' ? 'python' : 'python3', [path.join(ROOT, 'scripts', 'build_article_text_search.py'), '--text', at('t'), '--out', at('ix'),
  '--meta', at('meta.js'), '--articles', at('articles.js'), '--licences', at('lic.tsv')], { cwd: ROOT, stdio: 'pipe' });

global.window = global;
global.location = { hostname: 'example.org', hash: '' };
const run = f => vm.runInThisContext(fs.readFileSync(f, 'utf8'), { filename: f });
global.LexCore = {
  bulkUrl: p => p,
  loadData: (name, g) => { run(at('meta.js')); return Promise.resolve(window[g]); },
  loadScriptOnce: src => new Promise((res, rej) => { try { run(at(src.replace('article-text/', ''))); res(); } catch (e) { rej(e); } }),
};
run(path.join(ROOT, 'docs', 'app-search-text.js'));
const art = window.LexText.art;
const find = async (q, filters) => { const h = await art.search(q, { limit: 10, filters }); await art.snippets(h.list, q, { n: 10 }); return h.list; };

(async () => {
  const M = await art.ensure();
  assert.equal(M.N, 2);                       // the article without a licence on file is left out
  assert.deepEqual(M.years, { 1890: [0, 1], 1995: [1, 2] });

  let r = await find('countermajoritarian difficulty');
  assert.deepEqual(r.map(x => x.id), ['concomm-2']);
  assert.equal(r[0].href, '#/article/concomm-2');
  assert.equal(r[0].meta, 'A. Writer · 4 Constitutional Commentary 193 (1995) · CC BY-NC 4.0');
  assert.match(r[0].snip, /<mark>countermajoritarian<\/mark> <mark>difficulty<\/mark>/);

  r = await find('"common law"');
  assert.deepEqual(r.map(x => x.id), ['hlr-1']);
  assert.equal((await find('"law common"')).length, 0);
  assert.equal((await find('individual NEAR/4 protection'))[0].id, 'hlr-1');

  assert.equal((await find('old', { from: '1900' }))[0].id, 'concomm-2');
  assert.equal((await find('old', { to: '1900' }))[0].id, 'hlr-1');
  assert.equal((await find('old', { from: '1900', to: '1950' })).length, 0);
  await assert.rejects(art.search('old', { filters: { from: 'x' } }), /year/);
  fs.rmSync(tmp, { recursive: true });
  // the excerpt shows where the searched words come together, not the first place one of them stands
{
  const E = LexText.engine, P = E.parse('warrantless blood draw'), far = 'The blood test came later. ' + 'Nothing else was said about it at trial. '.repeat(12);
  const best = E.pickUnit([{ t: far + 'A draw of straws.' }, { t: far + 'The officer ordered a warrantless blood draw at the hospital.' }], P, () => 1);
  assert.ok(best.u.t.endsWith('at the hospital.'));
  assert.match(E.snippetHtml(best.u.t, best.marks, false), /<mark>warrantless<\/mark> <mark>blood<\/mark> <mark>draw<\/mark>/);
}
console.log('article-text-search: ok');
})().catch(e => { console.error(e); process.exit(1); });
