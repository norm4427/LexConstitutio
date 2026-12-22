/* Research guides (docs/app-practice-guides.js, docs/data/practice-guides.js from scripts/build_practice_guides.py):
   drafts stay hidden without ?preview=1, every token renders as a link, and the route is in app.js.
   Run from the repo root:  node tests/practice-guides.cjs */
const fs = require('fs'), assert = require('assert');
const w = {};
new Function('window', fs.readFileSync('docs/data/practice-guides.js', 'utf8'))(w);
const G = w.PRACTICE_GUIDES;
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const app = { innerHTML: '' };
const document = { getElementById: () => null, createElement: () => ({}), head: { appendChild() {} } };
const win = { PRACTICE_GUIDES: G, LexCore: { app, esc, loadScriptOnce: () => Promise.resolve() } };
new Function('window', 'document', fs.readFileSync('docs/app-practice-guides.js', 'utf8'))(win, document);
const P = win.LexPracticeGuides;
const params = q => new URLSearchParams(q);
const flush = () => new Promise(r => setImmediate(r));

(async () => {
  // every guide is a draft until the owner approves it, so nothing shows without ?preview=1
  const drafts = G.guides.filter(g => g.status !== 'approved');
  P.view(['research-guides'], params(''));
  await flush();
  if (drafts.length === G.guides.length) assert(/Page not found/.test(app.innerHTML), 'drafts hidden on the index');
  if (drafts.length) {
    P.view(['research-guides', drafts[0].id], params(''));
    await flush();
    assert(/Page not found/.test(app.innerHTML), 'a draft guide is hidden at its own address');
  }
  // approved guides show to everyone
  const live = G.guides.filter(g => g.status === 'approved');
  if (live.length) {
    P.view(['research-guides'], params(''));
    await flush();
    for (const g of live) assert(app.innerHTML.includes(`href="#/research-guides/${g.id}"`), 'live on the index: ' + g.id);
    assert(!/Draft preview/.test(app.innerHTML) || drafts.length, 'no draft note when all are approved');
    P.view(['research-guides', live[0].id], params(''));
    await flush();
    assert(app.innerHTML.includes(esc(live[0].title)), 'live guide at its address');
  }

  P.view(['research-guides'], params('preview=1'));
  await flush();
  for (const g of G.guides) assert(app.innerHTML.includes(`#/research-guides/${g.id}?preview=1`), 'index lists ' + g.id);
  if (drafts.length) assert(/Draft preview/.test(app.innerHTML));

  let links = 0;
  for (const g of G.guides) {
    P.view(['research-guides', g.id], params('preview=1'));
    await flush();
    const h = app.innerHTML;
    assert(!h.includes('[['), g.id + ': unrendered token');
    assert(h.includes(esc(g.title)) && /education, not legal advice/.test(h), g.id);
    for (const [, href] of h.matchAll(/href="([^"]+)"/g)) {
      links++;
      assert(/^#\/(case\/[\w./-]+|code\/(\d+a?|cfr|guidance|agency)(\/[\w.-]+)*|doctrines\/[\w-]+|doctrine\/[\w-]+\/[\w-]+|library\/(crs|court|book\/scotus-(rules|guides))|research-guides(\/[\w-]+)?(\?preview=1)?|check|splits|petitions|guide|learn|)$/.test(href)
        || /^https:\/\/www\.govinfo\.gov\/content\/pkg\/USCODE-2024-title28\/html\/USCODE-2024-title28-app-federalru-form\w+\.htm$/.test(href), g.id + ': link ' + href);
    }
  }
  // the token formats
  assert.strictEqual(P.render('[[usc:28/1292/a/1]]', G), '<a href="#/code/28/1292/a/1">28 U.S.C. § 1292(a)(1)</a>');
  assert.strictEqual(P.render('[[rule:Crim-52/b]]', G), '<a href="#/code/18a/Crim-52/b">Fed. R. Crim. P. 52(b)</a>');
  assert.strictEqual(P.render('[[rule:Civil-5.1/d]]', G), '<a href="#/code/28a/Civil-5.1/d">Fed. R. Civ. P. 5.1(d)</a>');
  assert(/<i>Monroe v\. Pape<\/i><\/a>, 365 U\.S\. 167 \(1961\)/.test(P.render('[[case:1960/39]]', G)));
  // the route in app.js
  const src = fs.readFileSync('docs/app.js', 'utf8');
  assert(/case 'research-guides':[^\n]*app-practice-guides\.js[^\n]*LexPracticeGuides\.view\(seg, params\)/.test(src), 'route');
  // linked from the Learning menu and the Guide once approved; not linked anywhere while all are drafts
  if (drafts.length === G.guides.length) for (const f of fs.readdirSync('docs').filter(f => /\.(js|html)$/.test(f) && f !== 'app-practice-guides.js'))
    assert(!/#\/research-guides/.test(fs.readFileSync('docs/' + f, 'utf8')), 'linked from ' + f);
  if (live.length) {
    assert(/\['research-guides', '#\/research-guides', 'Research guides'/.test(fs.readFileSync('docs/site-menu.js', 'utf8')), 'Learning menu');
    assert(/href="#\/research-guides">Research guides</.test(src) && /'research-guides': 'quiz'/.test(src), 'Guide chip and nav');
  }
  console.log(`practice-guides: ok (${G.guides.length} guides, ${Object.keys(G.cases).length} cases, ${links} links)`);
})().catch(e => { console.error(e); process.exit(1); });
