/* Checks the doctrine page's Material tab (docs/app-doctrines.js renderMaterial / drawMaterial: Most cited and Newest order,
   source filters and "All N" from data/doctrine-lists/) and the article page's Doctrines section (docs/app.js
   mountArticleDoctrines, data/art-doctrines/) against the built data, with stand-in elements, no browser.
   Run from the repo root:  node tests/doctrine-lists.cjs */
const fs = require('fs'), assert = require('assert');
const load = (path, name) => { const w = {}; new Function('window', fs.readFileSync(path, 'utf8'))(w); return w[name]; };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = n => Number(n).toLocaleString('en-US');
const hashFor = (path, params) => { const p = new URLSearchParams(); for (const [k, v] of Object.entries(params || {})) if (v !== '' && v != null) p.set(k, v); const s = p.toString(); return '#/' + path + (s ? '?' + s : ''); };
const tick = () => new Promise(r => setTimeout(r, 30));

// ---------------------------------------------------------------- the doctrine page's Material tab
const dsrc = fs.readFileSync('docs/app-doctrines.js', 'utf8');
const grabD = re => { const m = dsrc.match(re); assert(m, 'missing ' + re); return m[0]; };
const matText = grabD(/  \/\* The Material tab\.[\s\S]*?\n  function drawMaterial[\s\S]*?\n  }\n/);
const helpers = [/  const SRC = \{[^\n]*\n  const QP_NOTE = [^\n]*\n/, /  const caseLi = [^\n]*\n/, /  function artLi\(a\) \{[\s\S]*?\n  }\n/, /  const more = [^\n]*\n/].map(grabD).join('');
const D = load('docs/data/doctrines.js', 'DOCTRINES');
const win = {};
const loadData = (name, g) => Promise.resolve(win[g] = load(`docs/data/${name}.js`, g));
const ARTS = load('site-data/articles/articles.js', 'CL_DATA').articles;
const artById = new Map(ARTS.map(a => [a.id, a]));
const C = { articleList: () => ARTS, journalName: j => j };
const els = {};
const document = { getElementById: id => els[id] || (els[id] = { id, innerHTML: '', isConnected: true }) };
const make = new Function('C', 'esc', 'fmt', 'hashFor', 'loadData', 'window', 'document', 'location', 'renderPending', 'renderSplits', 'renderAppeals', 'renderRules',
  `${helpers}\n${matText}\nreturn { renderMaterial };`);
const location = { hash: '' };
const { renderMaterial } = make(C, esc, fmt, hashFor, loadData, win, document, location, () => {}, () => {}, () => {}, () => {});
const body = () => ({ innerHTML: '', isConnected: true, addEventListener() {} });
const names = html => [...html.matchAll(/<a class="t" href="#\/(case|article)\/([^"]+)">/g)].map(m => decodeURIComponent(m[2]));
const section = (html, h) => html.split('<h2>' + h + '</h2>')[1] || '';

(async () => {
  const fsp = D.d.find(d => d.id === 'free-speech');
  // the first view: unchanged lists, with the "All N" links
  let b = body(); location.hash = '#/doctrines/free-speech';
  renderMaterial(b, D, fsp, artById, new URLSearchParams(''));
  assert(new RegExp(`All ${fmt(fsp.nCases)} cases`).test(b.innerHTML), 'All N cases link');
  assert(new RegExp(`All ${fmt(fsp.nArticles)} articles`).test(b.innerHTML), 'All N articles link');
  assert(/aria-current="true">Most cited/.test(b.innerHTML), 'Most cited is the default order');
  assert(!win.DOCL_free_speech, 'first view needs no full list');
  // Newest: loads the full list; cases newest first, articles newest first and mostly from recent years
  b = body(); location.hash = '#/doctrines/free-speech?sort=new';
  renderMaterial(b, D, fsp, artById, new URLSearchParams('sort=new'));
  assert(/Loading the full lists/.test(b.innerHTML), 'spinner while the full list loads');
  await tick();
  assert(win.DOCL_free_speech, 'full list loaded');
  const L = win.DOCL_free_speech, rec = id => D.cases[id] || L.r[id];
  const cs = names(section(b.innerHTML, 'Cases')).slice(0, 25), as = names(section(b.innerHTML, 'Articles'));
  const ys = cs.map(id => +rec(id)[2]);
  assert(ys.every((y, i) => !i || y <= ys[i - 1]), 'cases newest first');
  assert.strictEqual(ys[0], Math.max(...L.c.map(([id]) => +rec(id)[2])), 'newest case first');
  const ay = as.map(id => +artById.get(id).y);
  assert(ay.every((y, i) => !i || y <= ay[i - 1]), 'articles newest first');
  const newOnFirst = fsp.articles.filter(a => +(artById.get(a) || {}).y >= 2020).length;
  const newAll = L.a.filter(([a]) => +(artById.get(a) || {}).y >= 2020).length;
  assert(ay.slice(0, 20).every(y => y >= 2020), 'Newest leads with recent articles');
  // All: every case from the full list (the list grows 50 at a time), back link, Key cases kept
  b = body(); location.hash = '#/doctrines/free-speech?all=1';
  renderMaterial(b, D, fsp, artById, new URLSearchParams('all=1'));
  assert(new RegExp(`All ${fmt(fsp.nCases)} of ${fmt(fsp.nCases)} cases`).test(b.innerHTML), 'All N shown');
  assert(/Key cases/.test(b.innerHTML) && /Back to the most cited/.test(b.innerHTML), 'All keeps Key cases, links back');
  // a source filter reads the full list: every Supreme Court Database case, not only those in the first 400
  b = body(); location.hash = '#/doctrines/free-speech?src=4';
  renderMaterial(b, D, fsp, artById, new URLSearchParams('src=4'));
  const n4 = L.c.filter(([, s]) => s & 4).length;
  assert(new RegExp(`All ${fmt(n4)} from this source`).test(b.innerHTML), 'filter counts the full list');
  // Citation matches have a distinct filter and link to the actual leading cases.
  b = body(); location.hash = '#/doctrines/free-speech?src=128';
  renderMaterial(b, D, fsp, artById, new URLSearchParams('src=128'));
  const matches = names(section(b.innerHTML, 'Cases').split('<h2>Articles</h2>')[0]);
  assert.deepStrictEqual(matches, L.c.filter(([, s]) => s & 128).slice(0, 25).map(([id]) => id));
  assert(matches.length && b.innerHTML.includes('Matched by citations'));
  for (const id of matches) for (const lead of fsp.cited[id]) assert(b.innerHTML.includes('href="#/case/' + lead + '"'));
  // a doctrine under its caps draws at once, with no full-list file
  const small = D.d.find(d => d.nCases <= d.cases.length && d.nArticles <= d.articles.length && d.cases.length > 3);
  b = body(); renderMaterial(b, D, small, artById, new URLSearchParams('sort=new'));
  assert(!/Loading/.test(b.innerHTML) && /Newest first/.test(b.innerHTML), 'uncapped doctrine: Newest from doctrines.js');
  // the question-presented chips show only where such rows exist
  const withQ = D.d.find(d => (d.nSrc || {})[64]);
  if (withQ) { b = body(); renderMaterial(b, D, withQ, artById, new URLSearchParams('')); assert(/Question presented names it/.test(b.innerHTML), 'chip for bit 64'); }
  b = body(); renderMaterial(b, D, small, artById, new URLSearchParams(''));
  assert(!/Question presented names it/.test(b.innerHTML.split('class="attrib"')[0]) || (small.nSrc || {})[64], 'no chip without rows');
  console.log(`doctrine page: ok (Free speech: ${fmt(newOnFirst)} articles from 2020 on in the first view, ${fmt(newAll)} in the full list; ${fmt(fsp.cases.length)} of ${fmt(fsp.nCases)} cases first)`);

  // ---------------------------------------------------------------- the article page's Doctrines section
  const src = fs.readFileSync('docs/app.js', 'utf8').replace(/\r\n/g, '\n');
  const grab = re => { const m = src.match(re); assert(m, 'missing ' + re); return m[0]; };
  const fnText = grab(/  const ART_DOC_WHY = [\s\S]*?\n  function mountArticleDoctrines[\s\S]*?\n  }\n/);
  const shardText = grab(/  const articleShard = \(id, n = 2\) => \{[^\n]*\};/);
  const mk = new Function('esc', 'loadData', `${shardText}\n${fnText}\nreturn { mountArticleDoctrines, articleShard };`);
  const { mountArticleDoctrines, articleShard } = mk(esc, (name, g) => Promise.resolve(load(`docs/data/${name}.js`, g)));
  const el = () => ({ hidden: true, isConnected: true, innerHTML: '' });
  // an article past Free speech's first 300: the panel still names the doctrine
  const past = L.a.slice(fsp.articles.length).map(([a]) => a).find(a => artById.has(a));
  let e = el(); mountArticleDoctrines(e, { id: past }); await tick();
  assert(!e.hidden && /#\/doctrines\/free-speech/.test(e.innerHTML), 'article past the cap names Free speech');
  // grouped by kind: a reading-list article shows "Reading list"
  const curated = L.a.find(([, b]) => b & 1)[0];
  e = el(); mountArticleDoctrines(e, { id: curated }); await tick();
  assert(/Reading list<\/span>[^]*free-speech/.test(e.innerHTML), 'reading list group');
  // an article on no doctrine page, without "dj", stays hidden; with "dj" it falls back to it
  e = el(); mountArticleDoctrines(e, { id: 'no-such-article' }); await tick();
  assert(e.hidden && !e.innerHTML, 'unlisted article hidden');
  e = el(); mountArticleDoctrines(e, { id: 'no-such-article', dj: ['takings'] }); await tick();
  assert(/#\/doctrines\/takings/.test(e.innerHTML), 'dj fallback');
  // the hash agrees with the build script's for sample ids
  const { execSync } = require('child_process');
  const ids = ['hlr-14493', 'ylj-16572', 'pennlrs-c03f3b25', 'mlr_mich-246'];
  const py = execSync(`python3 -c "import sys;sys.path.insert(0,'scripts');from build_article_shards import bucket;print(' '.join(bucket(i) for i in sys.argv[1:]))" ${ids.join(' ')}`).toString().trim().split(' ');
  ids.forEach((id, i) => assert.strictEqual(articleShard(id), py[i], 'shard ' + id));
  let rows = 0;
  for (const f of fs.readdirSync('docs/data/art-doctrines')) {
    const k = f[0], R = load('docs/data/art-doctrines/' + f, 'ART_DOC_' + k);
    for (const id of Object.keys(R)) { assert.strictEqual(articleShard(id)[0], k, 'file ' + id); rows += R[id].length; }
  }
  console.log('article page: ok (' + fmt(rows) + ' rows)');
})().catch(e => { console.error(e); process.exit(1); });
