/* Find authority for a point (#/authority?q=...): type a legal point and get the cases that later courts cite for it, each
   with the courts' own one-line descriptions ("holding that ..."). Search: LexText.points (app-search-text.js); index:
   scripts/build_points_index.py. Loaded by app.js on first visit.
   c=cir searches the courts of appeals. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, hashFor } = C, PAGE = 15, FIT = 8;   // FIT: below it a case mostly shares a stray word with the question
  const EXAMPLES = ['a city is not liable for its employees under respondeat superior', 'police may search a car without a warrant', 'student speech outside school',
    'agency must explain a change in policy', 'injury must be concrete for standing'];
  let tok = 0;

  // the words of the query, marked in a description
  function mark(text, words) {
    const T = window.LexText, W = new Set(words);
    return text.split(/([\p{L}\p{N}’'-]+)/u).map((x, i) => i % 2 && T.tokenize(x).some(t => W.has(T.points.stem(t))) ? `<mark>${esc(x)}</mark>` : esc(x)).join('');
  }

  // a decision's page: the Supreme Court's, an appeals court's, or one the site has no opinion for (o/270-F.3d-203, app-older.js)
  const page = id => id.startsWith('o/') ? '#/appeals/' + id.slice(2).replace(':', '/') : `#/${id.split('/').length === 3 ? 'circuit' : 'case'}/${id}`;
  function source(f) {
    const [court, year, name, cite, to] = f, parts = String(to).split('/'), own = parts.length > 1;
    const href = !own ? `https://www.courtlistener.com/opinion/${encodeURIComponent(to)}/x/` : parts.length === 3 ? `#/circuit/${to}` : page(to);
    const when = [court === 'U.S.' || /U\.S\./.test(cite) ? '' : court, year || ''].filter(Boolean).join(' ');
    return `<a href="${esc(href)}"${own ? '' : ' target="_blank" rel="noopener"'}><i>${esc(name || 'A decision')}</i>${cite ? `, ${esc(cite)}` : ''}${when ? ` (${esc(when)})` : ''}${own ? '' : ' ↗'}</a>`;
  }

  // {case id: "Overruled by X"} from the site's list of overruled decisions
  function fates(O) {
    const out = {};
    for (const p of (O && O.pairs) || []) if (!out[p.o[0]] || !p.p) out[p.o[0]] = `Overruled${p.p ? ' in part' : ''} by ${p.g[1]}`;
    return out;
  }

  function row(g, words, fate) {
    const [first, ...rest] = g.points, bad = fate[g.id] || g.fate;
    const point = x => `<p class="fap-pt">${mark(x.title, words)}</p><div class="m">${x.from ? `${source(x.from)}${x.n > 1 ? ` and ${fmt(x.n - 1)} more` : ''}` : `Said in ${fmt(x.n)} decision${x.n === 1 ? '' : 's'}`}</div>`;
    return `<li><a class="t" href="${esc(page(g.id))}">${esc(g.name)}</a>${g.id.startsWith('o/') ? ' <span class="muted-line">opinion not on this site</span>' : ''}${bad ? ` <span class="fap-bad">${esc(bad)}</span>` : ''}
      ${point(first)}${rest.length ? `<details><summary>${rest.length} more matching description${rest.length === 1 ? '' : 's'}</summary>${rest.map(point).join('')}</details>` : ''}</li>`;
  }

  function view(params) {
    const q = (params.get('q') || '').trim(), cir = params.get('c') === 'cir', H = (v, c) => hashFor('authority', { ...(v ? { q: v } : {}), ...(c ? { c: 'cir' } : {}) }), my = ++tok, live = () => my === tok && app.querySelector('#fap-out');
    document.title = 'Find authority · Lex Constitutio';
    app.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/ask">Tools</a><span>/</span><span>Find authority</span></div>
      <h1>Find authority for a point</h1><p>State a legal point and see the cases that later courts cite for it, in those courts’ own words.</p></div>
      <div class="section fap-page"><form class="fap-form" role="search">
        <textarea id="fap-q" rows="2" maxlength="400" aria-label="Legal point" placeholder="For example: ${esc(EXAMPLES[0])}">${esc(q)}</textarea><button class="btn btn-primary">Find cases</button></form>
      <div class="seg" role="group" aria-label="Court"><a href="${esc(H(q, 0))}" class="${cir ? '' : 'on'}"${cir ? '' : ' aria-current="true"'}>Supreme Court</a><a href="${esc(H(q, 1))}" class="${cir ? 'on' : ''}"${cir ? ' aria-current="true"' : ''}>Courts of appeals</a></div>
      <div id="fap-out" aria-live="polite">${q ? '<p class="muted-line"><span class="spinner sm"></span> Searching…</p>' : `<div class="suggest fap-eg">${EXAMPLES.map(x => `<a class="chip" href="${esc(H(x, cir))}">${esc(x)}</a>`).join('')}</div>`}</div>
      <p class="muted-line fap-note">Courts describe a case for their own purposes, and sometimes too broadly. Read the opinion and check that it is still good law before citing it. Opinions collected by <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a>.</p></div>`;
    const form = app.querySelector('.fap-form'), box = app.querySelector('#fap-q');
    const go = () => { const v = box.value.replace(/\s+/g, ' ').trim(); if (v) location.hash = H(v, cir); };
    form.onsubmit = e => { e.preventDefault(); go(); };
    box.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); go(); } };
    if (!q) return;
    Promise.all([find(q, cir), C.loadData('overruled', 'OVERRULED').catch(() => null)]).then(([R, O]) => {
      const out = live();
      if (!out) return;
      if (!R.list.length) { out.innerHTML = `<p>No description matches. Try fewer or plainer words, or search <a href="${esc(hashFor('search', { type: 'mention', q, ...(cir ? { court: 'circuit' } : {}) }))}">the opinions themselves</a>.</p>`; return; }
      const fate = fates(O);
      let n = 0;
      out.innerHTML = '<ol class="fap-list"></ol><button type="button" class="btn btn-ghost">Show more</button>';
      const ol = out.querySelector('ol'), b = out.querySelector('button');
      const more = () => { ol.insertAdjacentHTML('beforeend', R.list.slice(n, n += PAGE).map(g => row(g, R.words, fate)).join('')); b.hidden = n >= R.list.length; };
      b.onclick = more; more();
    }).catch(e => { const out = live(); if (out) out.innerHTML = `<p class="muted-line">The search could not run. ${esc(e.message)}</p>`; });
  }

  // cases for a point, best first; those that hold too little of it are left out
  function find(q, cir, all) {
    return (window.LexText ? Promise.resolve() : C.loadScriptOnce('app-search-text.js')).then(() => window.LexText.points.search(q.replace(/["“”]/g, ' '), { cir, rows: all ? 300 : 0 }))
      .then(R => all ? R : ({ ...R, list: R.list.filter(g => g.cov >= (R.words.length > 3 ? .45 : .6)) }));
  }
  // {case id: times cited by later opinions}, from the case list the search and the assistant already hold
  const cited = () => C.loadData('caseindex', 'CASE_INDEX').then(X => new Map(X.n.map(r => [r[0], r[5] || 0]))).catch(() => new Map());
  // An everyday question shares few words with the descriptions, so the fit alone picks stray cases: weigh in how often each
  // case is cited and how many of its descriptions match. Weights chosen on 100 questions, checked on 80 others.
  function leading(list, n) {
    const top = Math.max(...list.map(g => g.raw)), w = g => g.raw / top;
    return list.map(g => [w(g) * (.5 + .5 * Math.min(1, g.cov)) + .3 * w(g) * Math.min(1, Math.log1p(g.points.length) / 3) + .5 * Math.min(1, Math.log1p(n.get(g.id) || 0) / Math.log(20000)), g])
      .sort((a, b) => b[0] - a[0]).map(x => x[1]);
  }
  // the best cases for a point, for the results of the site search and the research assistant. '' unless the words of the query
  // are nearly all in one description; with loose, a question that nothing else on the page answers gets its leading cases
  function box(q, { loose } = {}) {
    if (/\sv\.?\s|\d\s+(?:U\.? ?S|F\.)|^\W*$/i.test(q)) return Promise.resolve('');
    return Promise.all([find(q, false, loose), C.loadData('overruled', 'OVERRULED').catch(() => null)]).then(async ([R, O]) => {
      const top = R.list[0], exact = top && R.words.length >= 3 && top.cov >= .75 && top.raw >= 25;
      if (!top || !exact && (!loose || R.words.length < 2)) return '';
      const fate = fates(O), L = (exact ? R.list.slice(0, 3).filter(g => g.cov >= .6 && g.raw >= .45 * top.raw) : leading(R.list.slice(0, 150), await cited()).slice(0, 5).filter(g => g.raw >= FIT && g.raw >= .3 * top.raw)).map(g => ({ ...g, points: g.points.slice(0, 1) }));
      if (!L.length) return '';
      const h = exact ? 'Cases courts cite for this point' : 'Cases courts cite on this subject';
      return `<section class="fap-box" aria-label="${h}"><h2>${h}</h2><ol class="fap-list">${L.map(g => row(g, R.words, fate)).join('')}</ol>
        <p><a class="link-arrow" href="${esc(hashFor('authority', { q }))}">More cases, and what courts say of them →</a></p></section>`;
    }).catch(() => '');
  }
  window.LexAuthority = { view, find, box, source, _leading: leading, _cited: cited, fates };
})();
