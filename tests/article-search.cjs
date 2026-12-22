// The split article index must give the matches and scores of a search through the full article list.
const assert = require('node:assert/strict'), fs = require('fs'), path = require('path'), vm = require('vm');
const docs = path.join(__dirname, '../docs');
global.window = global;
global.Object.hasOwn ||= (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const load = f => vm.runInThisContext(fs.readFileSync(f, 'utf8'));
load(path.join(__dirname, '../site-data/articles/articles.js'));
let asked = [];
const loaded = new Set();
window.LexCore = { loadScriptOnce: async f => { asked.push(f); if (!loaded.has(f)) { loaded.add(f); load(path.join(docs, f)); } } };
load(path.join(docs, 'app-artsearch.js'));
const src = fs.readFileSync(path.join(docs, 'app.js'), 'utf8');
const cut = name => { const at = src.indexOf('  function ' + name + '('); return src.slice(at, src.indexOf('\n  }\n', at) + 4); };
const { parseQuery, scoreArticle } = vm.runInThisContext(`(() => {${cut('parseQuery')}${cut('scoreArticle')} return { parseQuery, scoreArticle }; })()`);
const A = window.CL_DATA.articles;
for (const a of A) {
  a._t = a.t.toLowerCase(); a._a = (a.a || []).join(' ; ').toLowerCase(); a._kw = (a.kw || []).join(' ; ').toLowerCase();
  a._ab = (a.ab || '').toLowerCase() + (a.tf ? ' ' + a.tf.toLowerCase() : '');
}
const FIELDS = ['_t', '_a', '_kw', '_ab'], esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
// scoreArticle, except that a phrase starts at a whole word, one- and two-letter last words are whole, and punctuation in a
// phrase matches any punctuation there ("U.S.C." and "U. S. C.")
function phraseTest(p) {
  const w = [...p.matchAll(/[a-z0-9§](?:[a-z0-9§'-]*[a-z0-9§])?/g)];
  if (w.length < 2) return t => t.includes(p);
  const end = m => m.index + m[0].length, last = w[w.length - 1], no = "(?:[^a-z0-9§'-]|['-]+(?![a-z0-9§'-])|(?<![a-z0-9§'-])['-]+)";
  const re = new RegExp(`(^|${no})` + w.map((m, i) => (!i ? '' : p.slice(end(w[i - 1]), m.index) === ' ' ? ' ' : `(?! [a-z0-9§])${no}+`) + esc(m[0])).join('')
    + (end(last) === p.length && last[0].length > 2 ? '' : `($|${no})`));
  return t => re.test(t);
}
function expected(a, pq, tests) {
  const has = (f, p) => { if (!tests.has(p)) tests.set(p, phraseTest(p)); return tests.get(p)(a[f]); };
  const w = (p, v) => FIELDS.reduce((s, f, i) => s + (has(f, p) ? v[i] : 0), 0);
  let score = 0;
  // a phrase to leave out is matched like any other phrase, up to a whole word ("p." closes its end)
  if (pq.not.some((n, i) => FIELDS.some(f => / /.test(n) ? has(f, n + '.') : pq.notRe[i].test(a[f])))) return 0;
  for (const alts of pq.ors) { const s = Math.max(...alts.map(p => w(p, [12, 10, 5, 3]))); if (!s) return 0; score += s; }
  for (const p of pq.phrases) { const s = w(p, [12, 10, 5, 3]); if (!s) return 0; score += s; }
  for (const t of pq.terms) { const s = FIELDS.reduce((s, f, i) => s + (a[f].includes(t) ? [6, 5, 3, 1][i] : 0), 0); if (!s) return 0; score += s; }
  if (pq.whole) score += has('_t', pq.whole) ? 20 : has('_kw', pq.whole) || has('_ab', pq.whole) ? 6 : 0;
  return score || 1;
}
const QUERIES = ['nondelegation', 'originalism', 'qualified immunity', 'Bruen', 'shadow docket', 'free exercise', 'Article III standing',
  'state', 'originalis', 'constitu', 'freedom of speech', '"freedom of speech"', '"equal protection"', '"legal tender"', '"first amendment"',
  'roe v. wade', '"roe v. wade"', '"42 u.s.c."', 'speech -commercial', '-war powers', 'religion NOT "free exercise"', 'gun OR firearm',
  '"free speech" OR "free press" campus', 'Sunstein', 'cass sunstein', 'akhil amar -bill', "o'connor", 'section 1983', '§ 1983', '14th amendment',
  'constructor', 'hasOwnProperty', 'ati', 'zzzzqq', 'the', 'due process of law', '"due process of law"', 'article i', 'muñoz', '“unitary executive”',
  'separation-of-powers', '"separation of powers" -congress', 'miranda warnings police'];
(async () => {
  let same = 0, full = [];
  for (const q of QUERIES) {
    const pq = parseQuery(q);
    asked = [];
    let score;
    try { score = await window.LexArtSearch.prepare(pq); } catch (e) { full.push(`${q} (${e.message})`); continue; }
    const kb = [...new Set(asked)].reduce((n, f) => n + require('zlib').gzipSync(fs.readFileSync(path.join(docs, f))).length, 0) / 1000;
    const tests = new Map();
    let n = 0, old = 0, bad = [];
    for (let i = 0; i < A.length; i++) {
      const got = score(i), want = expected(A[i], pq, tests);
      if (got !== want) bad.push([A[i].id, got, want]);
      n += !!got; old += !!scoreArticle(A[i], pq);
    }
    assert.equal(bad.length, 0, `${q}: ${bad.length} differ, e.g. ${bad.slice(0, 3)}`);
    same++;
    if (process.argv.includes('-v')) console.log(q.padEnd(36), String(n).padStart(6), old === n ? '' : `(was ${old})`, kb.toFixed(0) + ' KB');
  }
  assert(full.length <= 3, 'left to the full list: ' + full.join('; '));
  console.log(`article search: ${same} queries match the full list; ${full.length} need it (${full.join('; ')})`);
})().catch(e => { console.error(e.message); process.exit(1); });
