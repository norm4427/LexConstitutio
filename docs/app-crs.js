// A searchable report shelf. Only plain CRS summary text is rendered here.
(() => {
  const {app, esc, hashFor, withData} = window.LexCore;
  const base = 'library/crs';
  const crumb = '<div class="crumbs"><a href="#/library">Library</a> / <a href="#/library/crs">CRS legal reports</a></div>';
  const label = s => s.replace('/', ' U.S.C. § ');
  const kinds = {d: 'Doctrine', c: 'Constitution', u: 'U.S. Code'};
  const target = (k, v) => ({d: '#/doctrines/' + v, c: '#/corner/constitution?c=' + v, u: '#/code/' + v})[k];
  window.LexCRS = (id, params) => withData([['crs-legal','CRS_LEGAL']], data => {
    const docs = data.reports;
    const names = {d:data.doctrines, c:data.clauses, u:Object.fromEntries([...new Set(docs.flatMap(r => r.u))].sort((a,b) => a.localeCompare(b,'en',{numeric:true})).map(x => [x,label(x)]))};
    if (id) {
      const r = docs.find(x => x.id === id);
      if (!r) { app.innerHTML = crumb + '<p>Report unavailable.</p>'; return; }
      const tags = Object.keys(kinds).filter(k => r[k].length).map(k =>
        `<h3>${kinds[k]}</h3><div class="tags">${r[k].map(v => `<a class="tag" href="${target(k,v)}">${esc(names[k][v])}</a>`).join(' ')}</div>`).join('');
      app.innerHTML = `<div class="reader">${crumb}<h1>${esc(r.title)}</h1>
        <p class="publine">Congressional Research Service · ${r.id} · ${r.date}</p>
        <p><a class="btn btn-primary" href="https://www.everycrsreport.com/${esc(r.path)}" target="_blank" rel="noopener">Read full report ↗</a>
        <a class="btn btn-ghost" href="https://www.congress.gov/crs-product/${r.id}" target="_blank" rel="noopener">Congress.gov ↗</a></p>
        ${r.summary.length ? '<h2>CRS summary</h2><div class="reader-body">' + r.summary.map(p => '<p>' + esc(p) + '</p>').join('') + '</div>' : ''}
        <p class="attrib">Source: Congressional Research Service via EveryCRSReport. Check the full report for notes and subsequent developments.</p>
        <h2>Related materials</h2><p class="muted-line">Automatic matches from the title and summary for doctrines, and from the report text for constitutional provisions and code sections. References may be historical.</p>${tags}<div id="crs-cases"></div></div>`;
      Promise.all([window.LexCore.loadData('crs-cases', 'CRS_CASES'), window.LexCore.caseNames()]).then(([R, S]) => {
        const el = document.getElementById('crs-cases'), by = new Map(S.cases.map(c => [c.id, c]));
        const rows = (R[id] || []).map(([k, n]) => [by.get(k), n]).filter(x => x[0]);
        if (!el || !rows.length) return;
        const li = ([c, n]) => `<li><a class="t" href="#/case/${esc(c.id)}">${esc(c.n)}</a><div class="m">${esc([c.cit, c.y].filter(Boolean).join(' · '))}${n > 1 ? ` · cited ${n} times` : ''}</div></li>`;
        el.innerHTML = `<h3>Supreme Court cases it cites <small>${rows.length}</small></h3><ul class="mini-list">${rows.slice(0, 12).map(li).join('')}</ul>${rows.length > 12 ? `<details><summary>${rows.length - 12} more</summary><ul class="mini-list">${rows.slice(12).map(li).join('')}</ul></details>` : ''}`;
      }).catch(() => {});
      return;
    }
    const filters = Object.keys(kinds).map(k => `<label>${kinds[k]} <select class="select" name="${k}" style="max-width:100%"><option value="">All</option>${Object.entries(names[k]).map(([v,title]) =>
      `<option value="${v}"${params.get(k) === v ? ' selected' : ''}>${esc(title)}</option>`).join('')}</select></label>`).join('');
    app.innerHTML = `<div class="page-head">${crumb}<h1>CRS legal reports</h1>
      <p>Longer reports on constitutional law and separation of powers. The most recent edition per report number in this selection appears first.</p></div>
      <section class="section code-home"><form id="crs-filters">
      <input type="search" class="input" name="q" aria-label="Filter by report number, title or summary" placeholder="Report number, title or summary" value="${esc(params.get('q') || '')}">
      <div class="toolbar" style="display:flex;flex-wrap:wrap;gap:12px">${filters}<a href="#/library/crs">Reset</a></div></form>
      <p aria-live="polite" class="muted-line" id="crs-count"></p><div class="jgrid" id="crs-results"></div><p class="muted-line">Source: Congressional Research Service, via EveryCRSReport.</p></section>`;
    const form = app.querySelector('#crs-filters');
    function draw(update) {
      const values = Object.fromEntries(new FormData(form));
      if (update) history.replaceState(history.state, '', hashFor(base, Object.fromEntries(Object.entries(values).filter(([,v]) => v))));
      const q = values.q.trim().toLowerCase();
      const hits = docs.filter(r => Object.keys(kinds).every(k => !values[k] || r[k].includes(values[k])) &&
        (!q || [r.id,r.title,...r.summary].join(' ').toLowerCase().includes(q)));
      app.querySelector('#crs-count').textContent = hits.length + ' of ' + docs.length + ' reports';
      app.querySelector('#crs-results').innerHTML = hits.map(r => `<a class="jcard" href="#/${base}/${r.id}"><div class="abbr">${r.id} · ${r.date}</div><h3>${esc(r.title)}</h3><div class="foot">${r.summary.length ? 'Summary and sources' : 'Sources and references'} →</div></a>`).join('');
    }
    form.oninput = () => draw(true);
    form.onsubmit = e => { e.preventDefault(); draw(true); };
    draw(false);
  });
})();
