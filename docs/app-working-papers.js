/* New constitutional-law working papers (#/working-papers, optional ?topic=<id>).
   Loaded on first use by app.js. Data: docs/data/working-papers.js built by
   scripts/fetch_working_papers.py from OpenAlex (CC0 metadata, SSRN Working Paper Series).
   Metadata and links only — no abstracts or PDFs stored. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, fmtDate } = C;

  function view(params) {
    const here = location.hash, still = () => location.hash === here;
    app.innerHTML = `<div class="prose"><h1>New working papers</h1><div class="loading" role="status"><span class="spinner"></span> Loading working papers…</div></div>`;
    loadData('working-papers', 'WORKING_PAPERS').then(W => {
      if (!still()) return;
      if (!W || !W.papers) throw new Error('Working papers data unavailable.');
      const selTopic = (params && params.get && params.get('topic')) || '';
      const q0 = (params && params.get && params.get('q')) || '';
      const tName = new Map((W.topics || []).map(t => [t.id, t.name]));
      const tCounts = new Map();
      W.papers.forEach(p => (p.tp || []).forEach(tid => tCounts.set(tid, (tCounts.get(tid) || 0) + 1)));
      const activeTopics = [...tCounts.entries()].sort((a, b) => b[1] - a[1] || (tName.get(a[0]) || a[0]).localeCompare(tName.get(b[0]) || b[0]));

      app.innerHTML = `<div class="prose">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Articles</a><span>/</span><span>Working papers</span></div>
        <h1>New working papers</h1>
        <p class="lead">Recent constitutional-law preprints on SSRN indexed from OpenAlex (since ${esc(fmtDate(W.from))}). Metadata and links only, tagged with the same topic rules used for journal articles.</p>${C.articleTabs ? C.articleTabs('working') : ''}
        <div class="em-tiles" style="margin:1rem 0 1.2rem">
          <div class="em-tile"><b>${fmt(W.papers.length)}</b><span>working papers</span><small>updated ${esc(fmtDate(W.built))}</small></div>
          <div class="em-tile"><b>${fmt(activeTopics.length)}</b><span>topics covered</span><small>same topics as the articles</small></div>
          <div class="em-tile"><b>CC0</b><span>metadata license</span><small>OpenAlex · SSRN</small></div>
        </div>
        <div style="margin:0 0 1rem">
          <input id="wp-q" class="input" type="search" value="${esc(q0)}" placeholder="Filter by title or author…" aria-label="Filter working papers" style="width:100%;max-width:420px;margin-bottom:.7rem">
          <div style="display:flex;flex-wrap:wrap;gap:.35rem" id="wp-topics">
            <a class="chip${!selTopic ? ' on' : ''}" href="#/working-papers" style="white-space:normal;max-width:100%">All · ${fmt(W.papers.length)}</a>
            ${activeTopics.map(([tid, cnt]) => `<a class="chip${selTopic === tid ? ' on' : ''}" href="#/working-papers?topic=${encodeURIComponent(tid)}" style="white-space:normal;max-width:100%">${esc(tName.get(tid) || tid)} · ${cnt}</a>`).join('')}
          </div>
        </div>
        <div id="wp-count" style="font-size:.86rem;color:var(--ink-3);margin:0 0 .6rem"></div>
        <div id="wp-list"></div>
        <p style="display:block;color:var(--ink-3);font-size:.84rem;margin-top:1.2rem">
          <strong>Source:</strong> ${esc(W.src || 'OpenAlex (CC0 metadata) · SSRN Working Paper Series')}. Links open the paper on SSRN / DOI; no abstracts or PDFs are hosted here.
          Recommended daily refresh: run <code>python scripts/fetch_working_papers.py</code> from <code>scripts/media_daily.ps1</code> (7 AM Windows task).
        </p>
      </div>`;

      const qEl = document.getElementById('wp-q');
      const cEl = document.getElementById('wp-count');
      const lEl = document.getElementById('wp-list');

      const draw = () => {
        const q = (qEl.value || '').trim().toLowerCase();
        const rows = W.papers.filter(p => {
          if (selTopic && !(p.tp || []).includes(selTopic)) return false;
          if (!q) return true;
          return (p.t || '').toLowerCase().includes(q) || (p.a || []).some(a => a.toLowerCase().includes(q));
        });
        cEl.textContent = `${fmt(rows.length)} paper${rows.length === 1 ? '' : 's'}${selTopic ? ` in ${tName.get(selTopic) || selTopic}` : ''}`;
        if (!rows.length) {
          lEl.innerHTML = `<div class="empty"><h3>No matching working papers</h3><p>Clear the filter or pick another topic above.</p></div>`;
          return;
        }
        lEl.innerHTML = `<div class="cards">${rows.map(p => `<article class="card">
          <div class="card-meta"><span>${esc(fmtDate(p.d))}</span><span>SSRN working paper</span>${p.c ? `<span>${fmt(p.c)} citation${p.c === 1 ? '' : 's'}</span>` : ''}</div>
          <h3><a href="${esc(p.u)}" target="_blank" rel="noopener">${esc(p.t)} ↗</a></h3>
          ${p.a && p.a.length ? `<div class="authors">${esc(p.a.join(', '))}</div>` : ''}
          <div class="tags">${(p.tp || []).map(tid => `<a class="tag" href="#/working-papers?topic=${encodeURIComponent(tid)}">${esc(tName.get(tid) || tid)}</a>`).join('')}</div>
        </article>`).join('')}</div>`;
      };
      let tm;
      qEl.addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(draw, 120); });
      draw();
    }).catch(e => {
      if (still()) app.innerHTML = `<div class="prose"><h1>New working papers</h1><div class="empty"><h3>Could not load working papers</h3><p>${esc(e.message)}</p></div></div>`;
    });
  }

  window.LexWorkingPapers = { view };
})();
