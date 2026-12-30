/* Where scholars disagree (#/debates, #/debates/<id>): constitutional questions with the answers named articles give, each in
   a short AI summary and the article's own words. Loaded on first use by app.js.
   Data: data/scholar-debates.js, written from data/scholar_debates.json by scripts/build_scholar_debates.py, which checks every
   quotation word for word. One article: [id, summary, [[quotation, lead-in]...], what it grants, disclosure, how much was
   read, ids of the articles here it answers]; its title, authors, year and address are in S.a. Case summaries are the
   sources' own (supremecourt.gov or Oyez).
   Links from doctrine and article pages (LexDebates.link): data/scholar-debate-links.js. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, hashFor } = C;
  const AI = '<span class="sd-ai" title="Written by AI from the articles’ own text; may contain errors.">AI</span>';
  const artHref = id => '#/article/' + encodeURIComponent(id);
  const list = a => a.length < 3 ? a.join(' and ') : a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1];
  const last = n => n.replace(/,? (Jr\.?|Sr\.?|II|III|IV)$/, '').match(/(?:\b(?:van|von|de|der|la) )*\S+$/i)[0];   // Van Alstyne, not Alstyne; Alexander Brown is Brown
  const short = a => list(a[1].map(last));
  const cite = a => `${a[4] ? a[4] + ' ' : ''}${C.journalAbbr(a[3]) || C.journalName(a[3]) || ''}${a[5] ? ' ' + a[5] : ''} (${a[2]})`;
  const same = (S, id, inside) => inside.filter(x => x !== id && short(S.a[x]) === short(S.a[id]));
  const who = (S, p) => esc([...new Set(p.w.map(w => short(S.a[w[0]])))].join('; '));
  const tags = (S, d) => `<p class="sd-tags">${d.doctrines.map(x => `<a href="#/doctrines/${esc(x)}">${esc(S.dn[x])}</a>`).join('')}</p>`;
  // a quotation that starts or stops inside a sentence says so
  const quoted = t => `“${/^[a-z]/.test(t) ? '… ' : ''}${esc(t)}${/[.!?]["”]?$/.test(t) ? '' : ' …'}”`;

  function css() {
    if (document.getElementById('sd-css')) return;
    const l = document.createElement('link'); l.id = 'sd-css'; l.rel = 'stylesheet'; l.href = window.lcUrl('styles-debates.css');
    document.head.appendChild(l);
  }

  function index(S) {
    document.title = 'Where scholars disagree · Lex Constitutio';
    const arts = Object.keys(S.a).filter(id => S.d.some(d => d.pos.some(p => p.w.some(w => w[0] === id)))).length;
    app.innerHTML = `<div class="fade-in sd"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Scholarship</a><span>/</span><span>Where scholars disagree</span></div>
      <h1>Where scholars disagree</h1>
      <p>${S.d.length} questions about the Constitution, with the answers ${arts} articles give and the authors’ own words for each. The questions and the short answers are worded by ${AI}</p>
      ${C.articleTabs('debates')}</div>
      <section class="section">
        <ul class="sd-list">${S.d.map(d => `<li><div><h2><a href="${hashFor('debates/' + d.id, {})}">${esc(d.q)}</a></h2>${tags(S, d)}</div>
          <dl>${d.pos.map((p, i) => `<div><dt><a href="${hashFor('debates/' + d.id, { p: i + 1 })}">${esc(p.t)}</a></dt><dd>${who(S, p)}</dd></div>`).join('')}</dl></li>`).join('')}</ul>
        ${about(S)}
      </section></div>`;
  }

  const about = S => `<p class="attrib">The questions, positions and summaries are written by AI from the articles’ own text and may contain errors; read the article before relying on one. Every quotation is checked word for word against the site’s copy of the article. That copy is a scan, so a dash may print as a hyphen. The articles are from Constitutional Commentary, which licenses them <a href="https://creativecommons.org/licenses/by-nc/4.0/" target="_blank" rel="noopener">CC BY-NC 4.0</a>. This is a small set, chosen where authors answer the same question, and not a survey of the field. Updated ${esc(C.fmtDate(S.updated))}.</p>`;

  function work(S, d, w, inside) {
    const [id, sum, qs, grants, note, read, ans] = w, a = S.a[id];
    const names = x => { const n = short(S.a[x]); return `<a href="${inside.includes(x) ? hashFor('debates/' + d.id, { a: x }) : artHref(x)}">${esc(n)}${same(S, x, inside).length || !inside.includes(x) ? `, <i>${esc(S.a[x][0])}</i>` : ''}</a>`; };
    return `<article class="sd-work" id="sd-${esc(id)}" tabindex="-1">
      <h3><a href="${artHref(id)}">${esc(a[0])}</a></h3>
      <p class="sd-by">${esc(list(a[1]))}, ${esc(cite(a))}</p>
      <p>${esc(sum)} ${AI}</p>
      ${qs.map(([t, lead]) => `<figure class="sd-q">${lead ? `<figcaption>${esc(lead)}</figcaption>` : ''}<blockquote>${quoted(t)}</blockquote></figure>`).join('')}
      ${grants ? `<p class="sd-x"><b>What it grants</b> ${esc(grants)} ${AI}</p>` : ''}
      ${ans.length ? `<p class="sd-x"><b>Answers</b> ${ans.map(names).join('; ')}</p>` : ''}
      ${note ? `<p class="sd-x"><b>Worth knowing</b> ${esc(note)}</p>` : ''}
      ${read ? `<p class="sd-x"><b>How much was read</b> ${esc(read)}</p>` : ''}
    </article>`;
  }

  function one(S, d, params) {
    document.title = `${d.q} · Lex Constitutio`;
    const inside = d.pos.flatMap(p => p.w.map(w => w[0]));
    const caseLi = id => { const c = S.c[id]; return `<li><a href="#/case/${esc(id)}"><i>${esc(c[0])}</i></a>, ${esc(c[1])} (${c[2]})${c[3] ? `<span>${esc(c[3])} <small>${esc(c[4])}</small></span>` : ''}</li>`; };
    app.innerHTML = `<div class="fade-in sd"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Scholarship</a><span>/</span><a href="#/debates">Where scholars disagree</a></div>
      <h1>${esc(d.q)}</h1>
      <p>${esc(d.intro)} ${AI}</p>
      ${tags(S, d)}</div>
      <section class="section">
        <div class="sd-crux"><h2>What it turns on</h2><p>${esc(d.crux)} ${AI}</p></div>
        ${d.caution ? `<p class="sd-caution"><b>A caution about sources.</b> ${esc(d.caution.t)} <a href="${esc(d.caution.u)}" target="_blank" rel="noopener">${esc(d.caution.n)}</a></p>` : ''}
        <div class="sd-sides">${d.pos.map((p, i) => `<section class="sd-pos" id="sd-p${i + 1}" tabindex="-1"><h2>${esc(p.t)}</h2><p class="sd-in">${esc(p.s)} ${AI}</p>${p.w.map(w => work(S, d, w, inside)).join('')}</section>`).join('')}</div>
        ${d.since.length ? `<h2 class="sd-h">Decided since these articles</h2><ul class="sd-cases">${d.since.map(caseLi).join('')}</ul>` : ''}
        ${d.cases.length ? `<h2 class="sd-h">Cases they discuss</h2><ul class="sd-cases">${d.cases.map(caseLi).join('')}</ul>` : ''}
        <h2 class="sd-h">About this set</h2>
        <p class="sd-set">${esc(d.chosen)}</p>
        ${d.related.length ? `<p class="sd-rel">Related articles, not read for this page: ${d.related.map(id => `<a href="${artHref(id)}">${esc(short(S.a[id]) || 'Unsigned')}, <i>${esc(S.a[id][0])}</i> (${S.a[id][2]})</a>`).join('; ')}.</p>` : ''}
        ${about(S)}
      </section></div>`;
    const p = params.get('p'), a = params.get('a');
    const el = /^\d$/.test(p || '') ? document.getElementById('sd-p' + p) : a ? document.getElementById('sd-' + a) : null;
    if (el) requestAnimationFrame(() => { el.scrollIntoView({ block: 'start' }); el.focus({ preventScroll: true }); });
  }

  function view(seg, params) {
    css();
    C.withData([['scholar-debates', 'SCHOLAR_DEBATES']], S => {
      if (!seg[1]) return index(S);
      const d = S.d.find(x => x.id === seg[1]);
      if (!d) { app.innerHTML = '<div class="prose"><h1>Question not found</h1><p><a href="#/debates">All questions</a></p></div>'; return; }
      one(S, d, params);
    });
  }
  window.LexDebates = { view };
})();
