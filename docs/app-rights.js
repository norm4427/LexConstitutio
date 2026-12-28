/* Learning > Your rights (#/rights, #/rights?q=<question>): everyday questions about constitutional rights, answered only
   with the Supreme Court's own words. Every quotation is checked verbatim against the opinion text when the data is built
   (scripts/build_rights_questions.py -> data/rights.js) and links to its paragraph, or to the official print. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, loadData } = C;

  function view(params) {
    const here = location.hash, still = () => location.hash === here;
    if (!window.RIGHTS) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('rights', 'RIGHTS').then(R => { if (still()) render(R, params.get('q') || ''); })
      .catch(() => { if (still()) app.innerHTML = '<div class="prose"><h1>Your rights</h1><p>This page isn’t available right now. Please try again later.</p></div>'; });
  }

  function quote(c, x) {
    const href = c.pdf ? c.pdf : `#/case/${esc(c.op_id || c.id)}?tab=opinion${x.op ? '&op=' + x.op : ''}&para=${x.para}`;
    const ext = c.pdf ? ' target="_blank" rel="noopener"' : '';
    return `<blockquote class="rq-quote"><p>“${esc(x.q)}”</p><footer>${esc(x.author)} · <a href="${href}"${ext}>${c.pdf ? 'Read the opinion (official print)' : 'Read it in the opinion'} →</a></footer></blockquote>`;
  }
  function caseBlock(c) {
    return `<div class="rq-case"><div class="rq-case-h"><a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a><span class="muted-line">${esc(c.cit)}${c.y ? ` (${c.y})` : ''}</span></div>
      ${c.quotes.map(x => quote(c, x)).join('')}</div>`;
  }

  function render(R, open) {
    const all = R.groups.flatMap(g => g.qs), n = all.length;
    app.innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/learn">Learning</a><span>/</span><span>Your rights</span></div>
      <h1>Your rights, in the Court’s words</h1>
      <p>Everyday questions about your constitutional rights, answered with the Supreme Court’s own words. Open a question to read what the Court said in its leading cases, with a link to each passage in the opinion.</p>
      <p class="muted-line">General information, not legal advice. Your state’s constitution and laws may give you more protection, and the details of a situation matter.</p>
      <div class="rq-find"><input type="search" id="rq-find" placeholder="Filter the ${n} questions, e.g. phone, school, jury" aria-label="Filter the questions"></div>
      ${C.learnTabs ? C.learnTabs('rights') : ''}
    </div>
    <section class="section rq-wrap">
      ${R.groups.map(g => `<div class="rq-group"><h2>${esc(g.g)}</h2>
        ${g.qs.map(q => `<details class="rq-q" id="rq-${esc(q.slug)}"${q.slug === open ? ' open' : ''} data-text="${esc((q.q + ' ' + q.cases.map(c => c.n + ' ' + c.quotes.map(x => x.q).join(' ')).join(' ')).toLowerCase())}">
          <summary><span>${esc(q.q)}</span><span class="rq-n">${q.cases.length} ${q.cases.length === 1 ? 'case' : 'cases'}</span></summary>
          <div class="rq-body">${q.cases.map(caseBlock).join('')}
            <div data-also="rights:${esc(q.slug)}"></div>
            <p class="rq-link"><a href="#/rights?q=${esc(q.slug)}" data-copy-q="${esc(q.slug)}">Link to this question</a></p></div></details>`).join('')}</div>`).join('')}
      <p class="attrib">Quotations from the Court’s opinions as published in the United States Reports and the Supreme Court Reporter (texts from the Caselaw Access Project, Harvard Law School Library, and the Library of Congress). The questions and the choice of cases are this site’s. Opinions are public domain.</p>
    </section></div>`;
    const f = document.getElementById('rq-find');
    f.oninput = () => {
      const v = f.value.trim().toLowerCase();
      app.querySelectorAll('.rq-q').forEach(d => { d.hidden = v && !d.dataset.text.includes(v); });
      app.querySelectorAll('.rq-group').forEach(g => { g.hidden = ![...g.querySelectorAll('.rq-q')].some(d => !d.hidden); });
    };
    app.querySelectorAll('[data-copy-q]').forEach(a => a.onclick = e => {
      e.preventDefault();
      const url = location.origin + location.pathname + '#/rights?q=' + a.dataset.copyQ;
      (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(() => { const t = document.getElementById('toast'); if (t) { t.textContent = 'Link copied'; t.classList.add('show'); setTimeout(() => t.classList.remove('show'), 1600); } }).catch(() => { history.replaceState(null, '', '#/rights?q=' + a.dataset.copyQ); });
    });
    if (open) { const d = document.getElementById('rq-' + open); if (d) requestAnimationFrame(() => d.scrollIntoView({ block: 'start' })); }
  }

  window.LexRights = { view };
})();
