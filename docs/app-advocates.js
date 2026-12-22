/* Advocate pages (#/advocates directory and #/advocate/<slug>): public Supreme Court oral argument record
   built by scripts/build_advocates.py from docs/data/argstats/*.js (October Term 2004 on), scotus.js, votes.js,
   and docket.js. Loaded on first use by app.js. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData, loadScriptOnce, fmtDate, scotusTabs } = C;
  const SIDE = ['Petitioner', 'Respondent'];
  const SHARDS = 32;

  const slugify = name => String(name || '').replace(/^\s*(?:by|general|mr\.?|ms\.?|mrs\.?|miss|dr\.?|prof\.?|hon\.?)\s+/i, '')
    .toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

  function shardOf(slug) {
    let h = 0x811c9dc5;
    const b = new TextEncoder().encode(slug);
    for (let i = 0; i < b.length; i++) { h ^= b[i]; h = Math.imul(h, 0x01000193) >>> 0; }
    return (h % SHARDS).toString(16).padStart(2, '0');
  }

  function fmtMin(m) {
    if (!m || m <= 0) return '—';
    const mins = Math.round(m);
    if (mins < 60) return `~${mins} min`;
    const h = Math.floor(mins / 60), r = mins % 60;
    return `~${h} hr${r ? ` ${r} min` : ''}`;
  }

  function fmtPages(segs, pdf) {
    if (!segs || !segs.length) return '—';
    return segs.map(([a, b]) => {
      const label = a === b ? `p. ${a}` : `pp. ${a}–${b}`;
      return pdf ? `<a href="${esc(pdf)}#page=${a}" target="_blank" rel="noopener">${label}</a>` : label;
    }).join(', ');
  }

  function viewDirectory(params) {
    const here = location.hash, still = () => location.hash === here;
    if (!window.ADVOCATES_INDEX) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('advocates-index', 'ADVOCATES_INDEX').then(I => {
      if (!still()) return;
      if (!I || !I.list || !I.list.length) {
        app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Advocates</span></div><h1>Advocates</h1>${scotusTabs ? scotusTabs('advocates') : ''}</div><section class="section"><div class="empty"><h3>Not published yet</h3><p>No oral argument advocate index is available yet.</p></div></section></div>`;
        return;
      }
      const q0 = (params.get('q') || '').trim();
      const sort0 = params.get('sort') || 'n';
      const render = (q, sort) => {
        const ql = q.toLowerCase();
        let rows = ql ? I.list.filter(x => x[1].toLowerCase().includes(ql)) : I.list.slice();
        if (sort === 'min') rows.sort((a, b) => (b[5] - a[5]) || (b[2] - a[2]));
        else if (sort === 'name') rows.sort((a, b) => a[1].localeCompare(b[1]));
        else rows.sort((a, b) => (b[2] - a[2]) || (b[5] - a[5]));
        const shown = rows.slice(0, 200);
        const body = shown.length
          ? `<div class="st-scroll"><table class="st-table st-num"><thead><tr><th style="text-align:left">Advocate</th><th>Arguments</th><th>Terms</th><th>Est. time at lectern</th><th>Words spoken</th></tr></thead><tbody>${shown.map(r => `<tr><td style="text-align:left"><a href="#/advocate/${esc(r[0])}">${esc(r[1])}</a></td><td>${fmt(r[2])}</td><td>${r[3] === r[4] ? esc(r[3]) : `${esc(r[3])}–${esc(r[4])}`}</td><td>${esc(fmtMin(r[5]))}</td><td>${fmt(r[6])}</td></tr>`).join('')}</tbody></table></div>${rows.length > shown.length ? `<p class="muted-line" style="margin-top:10px">Showing the first ${fmt(shown.length)} of ${fmt(rows.length)}. Filter by name to narrow the list.</p>` : ''}`
          : `<div class="empty"><h3>No advocates match</h3><p>Try another name.</p></div>`;
        document.getElementById('adv-list').innerHTML = body;
      };
      app.innerHTML = `<div class="fade-in">
        <div class="page-head">
          <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/arguments">Oral argument</a><span>/</span><span>Advocates</span></div>
          <h1>Supreme Court advocates</h1>
          <p>${fmt(I.n)} lawyers named in the Court’s official oral argument transcripts since October Term 2004, limited to the public court record. Select an advocate to see every argument, the side argued, recorded disposition/vote split, and estimated time at the lectern.</p>
          ${scotusTabs ? scotusTabs('advocates') : ''}
        </div>
        <section class="section" style="padding-top:20px;padding-bottom:48px">
          <div class="cc-tools" style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:16px">
            <input type="search" class="input" id="adv-q" placeholder="Filter by advocate name" aria-label="Filter advocates by name" value="${esc(q0)}" style="flex:1 1 240px;max-width:360px">
            <label style="display:inline-flex;align-items:center;gap:6px;font-size:14px">Sort <select class="select" id="adv-sort" style="width:auto">
              <option value="n"${sort0 === 'n' ? ' selected' : ''}>Most arguments</option>
              <option value="min"${sort0 === 'min' ? ' selected' : ''}>Most time at lectern</option>
              <option value="name"${sort0 === 'name' ? ' selected' : ''}>Name (A–Z)</option>
            </select></label>
          </div>
          <div id="adv-list"></div>
          <p class="attrib">Public court record: Supreme Court of the United States official oral argument transcripts (October Term 2004 on), prepared by its official reporters. Time at the lectern is estimated from transcript start/end timestamps and page share. Built ${esc(I.built)}.</p>
        </section>
      </div>`;
      const qi = document.getElementById('adv-q'), si = document.getElementById('adv-sort');
      const upd = () => render(qi.value.trim(), si.value);
      qi.addEventListener('input', upd);
      si.addEventListener('change', upd);
      upd();
    }).catch(() => {
      if (still()) app.innerHTML = `<div class="prose"><h1>Couldn’t load advocates</h1><p>Please try again later.</p><p><a href="#/arguments">All oral argument statistics →</a></p></div>`;
    });
  }

  function viewAdvocate(slug) {
    const clean = slugify(slug);
    if (!clean) {
      app.innerHTML = '<div class="prose"><h1>Advocate not found</h1><p><a href="#/advocates">Browse all advocates →</a></p></div>';
      return;
    }
    const here = location.hash, still = () => location.hash === here;
    const sh = shardOf(clean);
    if (!((window.ADVOCATES_S || {})[sh])) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadScriptOnce(`data/advocates/${sh}.js`).then(() => {
      if (!still()) return;
      const A = ((window.ADVOCATES_S || {})[sh] || {})[clean];
      if (!A) {
        app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/advocates">Advocates</a></div><h1>Advocate not found</h1></div><section class="section"><div class="empty"><h3>No transcript record found</h3><p>This index covers lawyers named in official Supreme Court oral argument transcripts since October Term 2004. <a href="#/advocates">Browse all advocates →</a></p></div></section></div>`;
        return;
      }
      document.title = `${A.name} · Advocates · Lex Constitutio`;
      const rows = A.cases.map(([cid, name, cit, dt, term, side, reb, pages, words, jturns, mins, out, pdf]) => {
        const sideLabel = side >= 0 ? `${SIDE[side]}${reb ? ' (+ rebuttal)' : ''}` : (reb ? 'Rebuttal' : '—');
        return `<tr>
          <td style="text-align:left"><a href="#/case/${esc(cid)}"><b>${esc(name)}</b></a>${cit ? `<div class="muted-line" style="font-size:12.5px">${esc(cit)}</div>` : ''}</td>
          <td>${dt ? esc(fmtDate(dt)) : esc(term)}</td>
          <td style="text-align:left">${esc(sideLabel)}</td>
          <td style="text-align:left">${out ? esc(out) : '—'}</td>
          <td>${fmtPages(pages, pdf)}</td>
          <td>${fmtMin(mins)}</td>
          <td>${fmt(words)}</td>
          <td>${fmt(jturns)}</td>
        </tr>`;
      }).join('');
      const span = A.t0 && A.t1 ? (A.t0 === A.t1 ? `OT ${A.t0}` : `OT ${A.t0}–${A.t1}`) : '—';
      app.innerHTML = `<div class="fade-in">
        <div class="page-head">
          <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/arguments">Oral argument</a><span>/</span><a href="#/advocates">Advocates</a></div>
          <h1>${esc(A.name)}</h1>
          <p>Supreme Court oral argument record from the Court’s official transcripts (limited to the public court record, October Term 2004 on).</p>
        </div>
        <section class="section" style="padding-top:20px;padding-bottom:48px">
          <div class="em-tiles">
            <div class="em-tile"><b>${fmt(A.n)}</b><span>argument${A.n === 1 ? '' : 's'}</span><small>${esc(span)}</small></div>
            <div class="em-tile"><b>${esc(fmtMin(A.min))}</b><span>estimated time at the lectern</span><small>from transcript clock &amp; page share</small></div>
            <div class="em-tile"><b>${fmt(A.w)}</b><span>words spoken</span></div>
            <div class="em-tile"><b>${fmt(A.pet)} / ${fmt(A.res)}</b><span>petitioner / respondent</span><small>times argued by side</small></div>
          </div>
          <h2 class="section-h">Cases argued</h2>
          <div class="st-scroll">
            <table class="st-table st-num">
              <thead><tr>
                <th style="text-align:left">Case</th>
                <th>Argued</th>
                <th style="text-align:left">Side</th>
                <th style="text-align:left">Outcome / vote</th>
                <th>Pages</th>
                <th>Est. time</th>
                <th>Words</th>
                <th>Justices’ turns</th>
              </tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
          <p class="attrib">Limited strictly to the public court record: Supreme Court of the United States official oral argument transcripts (October Term 2004 on), vote splits from the Supreme Court Database (Spaeth et al.), and disposition text where stated in the Court’s holding/summary (not every case carries an automated disposition label; click a case for its full record). Time at the lectern is estimated from transcript start/end timestamps proportioned by segment page span. <a href="#/advocates">All advocates →</a></p>
        </section>
      </div>`;
    }).catch(() => {
      if (still()) app.innerHTML = `<div class="prose"><h1>Couldn’t load advocate</h1><p>Please try again later.</p><p><a href="#/advocates">All advocates →</a></p></div>`;
    });
  }

  function view(seg, params) {
    if (seg[0] === 'advocate' && seg[1]) return viewAdvocate(decodeURIComponent(seg.slice(1).join('/')));
    return viewDirectory(params);
  }

  window.LexAdvocates = { view, slugify };
})();
