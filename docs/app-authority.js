/* Find authority for a point (#/authority?q=...): type a legal point and get the cases that later courts cite for it, each
   with the courts' own one-line descriptions ("holding that ..."). Search: LexText.points (app-search-text.js); index:
   scripts/build_points_index.py. Loaded by app.js on first visit.
   c=cir searches the courts of appeals. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, hashFor } = C, PAGE = 15;
  const EXAMPLES = ['a city is not liable for its employees under respondeat superior', 'police may search a car without a warrant', 'student speech outside school',
    'agency must explain a change in policy', 'injury must be concrete for standing'];
  let tok = 0;

  // the words of the query, marked in a description
  function mark(text, words) {
    const T = window.LexText, W = new Set(words);
    return text.split(/([\p{L}\p{N}’'-]+)/u).map((x, i) => i % 2 && T.tokenize(x).some(t => W.has(T.points.stem(t))) ? `<mark>${esc(x)}</mark>` : esc(x)).join('');
  }

  function source(f) {
    const [court, year, name, cite, to] = f, parts = String(to).split('/'), own = parts.length > 1;
    const href = !own ? `https://www.courtlistener.com/opinion/${encodeURIComponent(to)}/x/` : parts.length === 3 ? `#/circuit/${to}` : `#/case/${to}`;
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
    return `<li><a class="t" href="#/${g.id.split('/').length === 3 ? 'circuit' : 'case'}/${esc(g.id)}">${esc(g.name)}</a>${bad ? ` <span class="fap-bad">${esc(bad)}</span>` : ''}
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
  function find(q, cir) {
    return (window.LexText ? Promise.resolve() : C.loadScriptOnce('app-search-text.js')).then(() => window.LexText.points.search(q.replace(/["“”]/g, ' '), { cir }))
      .then(R => ({ ...R, list: R.list.filter(g => g.cov >= (R.words.length > 3 ? .45 : .6)) }));
  }
  // the three best cases for a point, for the results of the site search and the research assistant: '' unless the words of the query
  // are nearly all in one description (everyday questions and case names rarely are, and those have better answers there)
  function box(q) {
    if (/\sv\.?\s|\d\s+(?:U\.? ?S|F\.)|^\W*$/i.test(q)) return Promise.resolve('');
    return Promise.all([find(q), C.loadData('overruled', 'OVERRULED').catch(() => null)]).then(([R, O]) => {
      const top = R.list[0];
      if (!top || R.words.length < 3 || top.cov < .75 || top.raw < 25) return '';
      const fate = fates(O), L = R.list.slice(0, 3).filter(g => g.cov >= .6 && g.raw >= .45 * top.raw).map(g => ({ ...g, points: g.points.slice(0, 1) }));
      return `<section class="fap-box" aria-label="Cases courts cite for this point"><h2>Cases courts cite for this point</h2><ol class="fap-list">${L.map(g => row(g, R.words, fate)).join('')}</ol>
        <p><a class="link-arrow" href="${esc(hashFor('authority', { q }))}">More cases, and what courts say of them →</a></p></section>`;
    }).catch(() => '');
  }
  window.LexAuthority = { view, find, box, source, fates };
})();
