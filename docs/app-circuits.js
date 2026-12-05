/* Cases > Circuit courts (PLANS/circuit-courts.md): the thirteen federal courts of appeals, published opinions from 2010 on that
   turn on a constitutional question. Loaded on first visit to #/circuits or #/circuit/... by app.js.
   Data (scripts/build_circuits.py, from CourtListener's bulk data): data/circuits.js (counts per court and year),
   data/circuit-index/<court>-<year>.js (one entry per case), opinion text on the R2 mirror (circuit/op/<court>/<year>/<id>.js,
   public-domain federal opinions) shown with the Supreme Court opinion reader (app-opinion.js). */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, loadScriptOnce, courtSwitch, fmtDate } = C;
  const R2 = 'https://pub-089c6ee41cc346d297cba419495a243c.r2.dev/circuit/op/';
  const COURTS = {
    ca1: ['First Circuit', 'Maine, Massachusetts, New Hampshire, Rhode Island, Puerto Rico'],
    ca2: ['Second Circuit', 'Connecticut, New York, Vermont'],
    ca3: ['Third Circuit', 'Delaware, New Jersey, Pennsylvania, Virgin Islands'],
    ca4: ['Fourth Circuit', 'Maryland, North Carolina, South Carolina, Virginia, West Virginia'],
    ca5: ['Fifth Circuit', 'Louisiana, Mississippi, Texas'],
    ca6: ['Sixth Circuit', 'Kentucky, Michigan, Ohio, Tennessee'],
    ca7: ['Seventh Circuit', 'Illinois, Indiana, Wisconsin'],
    ca8: ['Eighth Circuit', 'Arkansas, Iowa, Minnesota, Missouri, Nebraska, North Dakota, South Dakota'],
    ca9: ['Ninth Circuit', 'Alaska, Arizona, California, Hawaii, Idaho, Montana, Nevada, Oregon, Washington, Guam, Northern Mariana Islands'],
    ca10: ['Tenth Circuit', 'Colorado, Kansas, New Mexico, Oklahoma, Utah, Wyoming'],
    ca11: ['Eleventh Circuit', 'Alabama, Florida, Georgia'],
    cadc: ['D.C. Circuit', 'District of Columbia; most challenges to federal agency action'],
    cafc: ['Federal Circuit', 'Nationwide: patents, claims against the United States, veterans, trade']
  };
  const ORDER = Object.keys(COURTS);
  const courtName = k => (COURTS[k] || [k])[0];
  const ORD = ['First', 'Second', 'Third', 'Fourth', 'Fifth', 'Sixth', 'Seventh', 'Eighth', 'Ninth', 'Tenth', 'Eleventh', 'Twelfth', 'Thirteenth',
    'Fourteenth', 'Fifteenth', 'Sixteenth', 'Seventeenth', 'Eighteenth', 'Nineteenth', 'Twentieth', 'Twenty-first', 'Twenty-second', 'Twenty-third',
    'Twenty-fourth', 'Twenty-fifth', 'Twenty-sixth', 'Twenty-seventh'];
  const ROM = ['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII'];
  function clause(id) {
    let m = /^am(\d+)(?:s(\d+))?$/.exec(id);
    if (m) return `${ORD[m[1] - 1] || 'Amendment ' + m[1]} Amendment${m[2] ? ', § ' + m[2] : ''}`;
    m = /^a(\d)s(\d+)(?:c(\d+))?$/.exec(id);
    if (m) return `Art. ${ROM[m[1]]}, § ${m[2]}${m[3] ? ', cl. ' + m[3] : ''}`;
    m = /^a(\d)c(\d+)$/.exec(id);
    if (m) return m[1] === '6' && m[2] === '2' ? 'Supremacy Clause' : `Art. ${ROM[m[1]]}, cl. ${m[2]}`;
    return id;
  }
  const SRC = 'Opinions and case data from <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project) bulk data; federal court opinions are in the public domain.';

  const loadCircuits = () => loadData('circuits', 'CIRCUITS').catch(() => null);
  function loadYear(court, y) {
    const key = `${court}-${y}`;
    window.CIRCUIT_IX = window.CIRCUIT_IX || {};
    if (window.CIRCUIT_IX[key]) return Promise.resolve(window.CIRCUIT_IX[key]);
    return loadScriptOnce(`data/circuit-index/${key}.js`).then(() => window.CIRCUIT_IX[key] || []);
  }
  const years = (CI, court) => Object.keys(((CI && CI.courts[court]) || {}).y || {}).sort().reverse();

  function head(crumbs, title, blurb) {
    return `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span>${crumbs}</div>
      ${courtSwitch('circuits')}<h1>${title}</h1>${blurb ? `<p>${blurb}</p>` : ''}</div>`;
  }
  const caseHref = (court, e) => `#/circuit/${court}/${(e.d || '').slice(0, 4)}/${e.i}`;
  function card(court, e, showCourt) {
    return `<article class="card case-card cc-card">
      <div class="card-meta">${showCourt ? `<span class="jn">${esc(courtName(court))}</span>` : ''}${e.c ? `<span${showCourt ? '' : ' class="jn"'}>${esc(e.c)}</span>` : ''}<span>Decided ${esc(fmtDate(e.d))}</span>${e.no ? `<span>No. ${esc(e.no)}</span>` : ''}</div>
      <h3><a href="${caseHref(court, e)}">${esc(e.n)}</a></h3>
      ${e.a || e.x ? `<p class="abs">${e.a ? 'Opinion by ' + esc(e.a) + '. ' : ''}${e.x ? esc(e.x) : ''}</p>` : ''}
      <div class="tags">${e.au && e.au.length ? '<span class="tag tag-audio">▶ Argument audio</span>' : ''}${(e.k || []).slice(0, 4).map(k => `<span class="tag">${esc(clause(k))}</span>`).join('')}${(e.op || []).includes('dissent') ? '<span class="tag">Dissent</span>' : ''}${e.sc && e.sc.length ? `<span class="tag" title="Supreme Court decisions this opinion cites">Cites ${e.sc.length} Supreme Court case${e.sc.length === 1 ? '' : 's'}</span>` : ''}</div>
    </article>`;
  }
  function notYet(title) {
    app.innerHTML = `<div class="fade-in">${head('<a href="#/scotus">Cases</a><span>/</span><span>Circuit courts</span>', title,
      'The courts of appeals section is being built from CourtListener\'s bulk data: published opinions since 2010 that turn on a constitutional question. Cases appear here as each court and year is processed.')}
      <div class="wrap cc-body"><div class="cc-grid">${ORDER.map(k => `<div class="cc-court"><b>${esc(COURTS[k][0])}</b><span>${esc(COURTS[k][1])}</span></div>`).join('')}</div></div></div>`;
  }

  /* #/circuits: the thirteen courts and the latest decisions across them */
  function viewHome() {
    loadCircuits().then(CI => {
      if (!CI || !CI.total) return notYet('Federal courts of appeals');
      const ys = ORDER.map(k => [k, years(CI, k)[0]]).filter(x => x[1]);
      app.innerHTML = `<div class="fade-in">${head('<a href="#/scotus">Cases</a><span>/</span><span>Circuit courts</span>', 'Federal courts of appeals',
        `${fmt(CI.total)} published decisions of the thirteen federal courts of appeals since ${esc(String(Math.min(...ORDER.flatMap(k => years(CI, k).map(Number)))))} that turn on a constitutional question (the opinion relies on a constitutional provision or a Supreme Court constitutional decision). Each has the full opinion, the panel and the Supreme Court cases it cites. ${SRC}`)}
        <div class="wrap cc-body"><div class="cc-grid">${ORDER.map(k => { const n = (CI.courts[k] || {}).n || 0; return `<a class="cc-court" href="#/circuit/${k}"><b>${esc(COURTS[k][0])}</b><span>${esc(COURTS[k][1])}</span><em>${n ? fmt(n) + ' decisions' : 'Not processed yet'}</em></a>`; }).join('')}</div>
        <div class="section-head"><div><h2>Latest decisions</h2></div></div><div id="cc-latest"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>`;
      Promise.all(ys.map(([k, y]) => loadYear(k, y).then(L => L.slice(0, 12).map(e => [k, e])).catch(() => []))).then(R => {
        const all = R.flat().sort((a, b) => (b[1].d || '').localeCompare(a[1].d || '')).slice(0, 24);
        const el = document.getElementById('cc-latest');
        if (el) el.innerHTML = all.length ? `<div class="cards">${all.map(([k, e]) => card(k, e, true)).join('')}</div>` : '<p class="muted-line">No decisions loaded.</p>';
      });
    });
  }

  /* #/circuit/<court>?y=&q=&k=: one court, one year at a time */
  function viewCourt(court, params) {
    if (!COURTS[court]) return viewNF();
    loadCircuits().then(CI => {
      const ys = years(CI, court);
      if (!ys.length) return notYet(esc(courtName(court)));
      const y = ys.includes(params.get('y')) ? params.get('y') : ys[0];
      const q = (params.get('q') || '').trim(), kf = params.get('k') || '';
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/scotus">Cases</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span><span>${esc(courtName(court))}</span>`,
        `Court of Appeals for the ${esc(courtName(court))}`, `${esc(COURTS[court][1])}. ${fmt(CI.courts[court].n)} published constitutional decisions since ${esc(ys[ys.length - 1])}. ${SRC}`)}
        <div class="wrap cc-body"><div class="cc-tools"><div class="seg cc-years" role="group" aria-label="Year" data-keep-scroll>${ys.map(v => `<a href="${hashFor('circuit/' + court, { y: v === ys[0] ? undefined : v, q: q || undefined })}" class="${v === y ? 'on' : ''}">${v}</a>`).join('')}</div>
          <form id="cc-form" class="cc-search"><input class="input" id="cc-q" type="search" value="${esc(q)}" placeholder="Case name, judge, docket…" aria-label="Search this year"></form></div>
        <div id="cc-list"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div></div></div>`;
      document.getElementById('cc-form').addEventListener('submit', ev => { ev.preventDefault(); location.hash = hashFor('circuit/' + court, { y: y === ys[0] ? undefined : y, q: document.getElementById('cc-q').value.trim() || undefined }); });
      loadYear(court, y).then(L => {
        const words = q.toLowerCase().split(/\s+/).filter(Boolean);
        const list = L.filter(e => (!kf || (e.k || []).includes(kf)) && words.every(w => [e.n, e.no, e.j, e.a, e.c, e.x].join(' ').toLowerCase().includes(w)));
        const kc = {}; L.forEach(e => (e.k || []).forEach(k => { kc[k] = (kc[k] || 0) + 1; }));
        const el = document.getElementById('cc-list'); if (!el) return;
        el.innerHTML = `<div class="cc-clauses">${Object.entries(kc).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, n]) => `<a class="tag${k === kf ? ' on' : ''}" href="${hashFor('circuit/' + court, { y: y === ys[0] ? undefined : y, q: q || undefined, k: k === kf ? undefined : k })}">${esc(clause(k))} <span class="n">${fmt(n)}</span></a>`).join('')}</div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> decision${list.length === 1 ? '' : 's'} in ${esc(y)}</div></div>
          ${list.length ? `<div class="cards">${list.map(e => card(court, e)).join('')}</div>` : '<div class="empty"><h3>No decisions found</h3><p>Try another year or fewer words.</p></div>'}`;
      }).catch(e => { const el = document.getElementById('cc-list'); if (el) el.innerHTML = `<p class="muted-line">${esc(e.message)}</p>`; });
    });
  }

  /* #/circuit/<court>/<year>/<id>?tab=opinion|sc */
  function viewCase(court, y, id, params) {
    if (!COURTS[court]) return viewNF();
    app.innerHTML = '<div class="loading"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([loadYear(court, y), loadData('scotus', 'SCOTUS').catch(() => ({ cases: [] })), loadData('circuit-judges', 'CIRCUIT_JUDGES').catch(() => ({}))]).then(([L, S, JD]) => {
      const e = L.find(x => String(x.i) === String(id));
      if (!e) return viewNF();
      const byId = new Map(S.cases.map(c => [c.id, c]));
      const judge = i => { const j = JD[i]; if (!j) return ''; const u = j[1] || j[2]; return u ? `<a href="${esc(u)}" target="_blank" rel="noopener" title="${j[1] ? 'Federal Judicial Center biography' : 'CourtListener judge page'}">${esc(j[0])}</a>` : esc(j[0]); };
      const sc = (e.sc || []).map(i => byId.get(i)).filter(Boolean);
      let tab = params.get('tab') || '';
      const TABS = [['', 'Overview'], ['opinion', 'Opinion'], ...(sc.length ? [['sc', 'Supreme Court cases cited']] : [])];
      if (!TABS.some(t => t[0] === tab)) tab = '';
      const href = k => `#/circuit/${court}/${y}/${id}${k ? '?tab=' + k : ''}`;
      const cl = `https://www.courtlistener.com/opinion/${encodeURIComponent(id)}/x/`;
      app.innerHTML = `<div class="fade-in"><div class="article${tab ? ' article-wide' : ''}">
        <div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span><a href="#/circuit/${court}">${esc(courtName(court))}</a><span>/</span><a href="${hashFor('circuit/' + court, { y })}">${esc(y)}</a></div>
        <h1>${esc(e.n)}</h1>
        <div class="publine">${e.c ? esc(e.c) + ' · ' : ''}${esc(courtName(court))} · Decided ${esc(fmtDate(e.d))}${e.no ? ' · No. ' + esc(e.no) : ''}</div>
        <div class="subtabs case-tabs" role="tablist">${TABS.map(([k, l]) => `<a href="${esc(href(k))}" data-tab="${k}" role="tab" class="${k === tab ? 'on' : ''}">${l}</a>`).join('')}</div>
        <div class="case-panel" data-panel=""${tab ? ' hidden' : ''}>
          <dl class="kv cc-meta">
            ${(e.pi || []).some(i => JD[i]) ? `<dt>Panel</dt><dd>${e.pi.map(judge).filter(Boolean).join(', ')}</dd>` : e.j ? `<dt>Panel</dt><dd>${esc(e.j)}</dd>` : ''}
            ${e.ai && JD[e.ai] ? `<dt>Opinion by</dt><dd>${judge(e.ai)}</dd>` : e.a ? `<dt>Opinion by</dt><dd>${esc(e.a)}</dd>` : ''}
            ${e.op && e.op.length ? `<dt>Opinions</dt><dd>${e.op.map(o => esc({ majority: 'Opinion of the court', percuriam: 'Per curiam', plurality: 'Plurality', concurrence: 'Concurrence', part: 'Concurring in part, dissenting in part', dissent: 'Dissent' }[o] || 'Other')).join(', ')}</dd>` : ''}
            ${e.x ? `<dt>Disposition</dt><dd>${esc(e.x)}</dd>` : ''}
            ${e.f ? `<dt>Appeal from</dt><dd>${esc(e.f)}</dd>` : ''}
            ${(e.k || []).length ? `<dt>Constitution</dt><dd>${e.k.map(k => `<a class="tag" href="${esc(hashFor('corner/constitution', { c: k }))}">${esc(clause(k))}</a>`).join(' ')}</dd>` : ''}
            ${sc.length ? `<dt>Supreme Court</dt><dd>Cites ${sc.length} Supreme Court decision${sc.length === 1 ? '' : 's'}, among them ${sc.slice(0, 3).map(c => `<a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a>`).join(', ')}</dd>` : ''}
          </dl>
          ${e.au && e.au.length ? `<h2 class="cc-h2">Oral argument</h2>${e.au.map(a => `<div class="cc-audio"><audio controls preload="none" src="${esc(a[2])}" title="${esc(e.n)}: oral argument"></audio><span class="muted">${a[1] ? Math.round(a[1] / 60) + ' min · ' : ''}<a href="${esc(a[3])}" target="_blank" rel="noopener">CourtListener ↗</a>${a[4] ? ` · <a href="${esc(a[4])}" target="_blank" rel="noopener">Court's file ↗</a>` : ''}</span></div>`).join('')}<p class="muted-line" style="font-size:13px">Recording made by the court (a federal government work, public domain), as mirrored by CourtListener.</p>` : ''}
          <div class="briefs">
            <a class="brief" href="${esc(href('opinion'))}"><b>Read the opinion</b><span>Full text with the cited Supreme Court cases and constitutional provisions linked</span><em>Opinion →</em></a>
            ${e.u ? `<a class="brief" href="${esc(e.u)}" target="_blank" rel="noopener"><b>Court's copy</b><span>The opinion as the court published it</span><em>PDF ↗</em></a>` : ''}
            ${e.src === 'court' ? '' : `<a class="brief" href="${esc(cl)}" target="_blank" rel="noopener"><b>CourtListener</b><span>Docket, citing opinions and related filings</span><em>courtlistener.com ↗</em></a>`}
          </div>
          <p class="muted-line cc-src">${e.src === 'court' ? 'Added from the court\'s own opinion feed; the text comes from the court\'s PDF (public domain) and is replaced by CourtListener\'s copy at the next quarterly update.' : SRC}</p>
        </div>
        <div class="case-panel" data-panel="opinion"${tab === 'opinion' ? '' : ' hidden'}></div>
        ${sc.length ? `<div class="case-panel" data-panel="sc"${tab === 'sc' ? '' : ' hidden'}><p class="muted-line">Supreme Court decisions this opinion cites, most cited first.</p><ul class="cc-sclist">${sc.map(c => `<li><a href="#/case/${esc(c.id)}"><i>${esc(c.n)}</i></a> <span class="muted">${esc([c.cit, (c.dec || '').slice(0, 4) || c.y].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul></div>` : ''}
        </div></div></div>`;
      let opShown = false;
      const showTab = k => {
        app.querySelectorAll('.case-panel').forEach(p => { p.hidden = p.dataset.panel !== k; });
        app.querySelectorAll('.case-tabs [data-tab]').forEach(a => a.classList.toggle('on', a.dataset.tab === k));
        app.querySelector('.article').classList.toggle('article-wide', !!k);
        if (k === 'opinion' && !opShown && window.LC_OPINION) {
          opShown = true;
          window.LC_OPINION.show(app.querySelector('[data-panel="opinion"]'), { id: 'c/' + id, n: e.n }, {
            file: `${R2}${court}/${y}/${id}`, hashFor, caseById: i => byId.get(i), articles: C.articleList ? C.articleList() : [], loadScriptOnce, loadData,
            fallback: 'The court\'s copy and CourtListener are linked on the Overview tab.'
          });
        }
      };
      app.querySelectorAll('.case-tabs [data-tab]').forEach(a => a.addEventListener('click', ev => { ev.preventDefault(); history.replaceState(null, '', a.getAttribute('href')); showTab(a.dataset.tab); }));
      if (tab) showTab(tab);
      document.title = `${e.n} (${courtName(court)} ${y}) · Lex Constitutio`;
    }).catch(() => viewNF());
  }

  function viewNF() {
    app.innerHTML = `<div class="prose"><h1>Not found</h1><p>That court of appeals page doesn't exist (yet). <a href="#/circuits">All circuit courts →</a></p></div>`;
  }

  /* Supreme Court case page, Citations tab: published constitutional decisions of the courts of appeals that cite the case */
  function mountCited(el, scId) {
    if (!el) return;
    loadData('circuit-sc-cites', 'CIRCUIT_SC').then(M => {
      const refs = (M && M[scId]) || [];
      if (!refs.length || !el.isConnected) return;
      const keys = [...new Set(refs.map(r => r[0]))];
      return Promise.all(keys.map(k => { const i = k.lastIndexOf('-'); return loadYear(k.slice(0, i), k.slice(i + 1)).catch(() => []); })).then(() => {
        const rows = refs.map(([k, id]) => { const e = (window.CIRCUIT_IX[k] || []).find(x => String(x.i) === String(id)); return e && [k.slice(0, k.lastIndexOf('-')), e]; }).filter(Boolean);
        if (!rows.length || !el.isConnected) return;
        const li = ([court, e]) => `<li><a href="${caseHref(court, e)}"><i>${esc(e.n)}</i></a> <span class="muted">${esc([courtName(court), e.c, (e.d || '').slice(0, 4)].filter(Boolean).join(' · '))}</span></li>`;
        el.innerHTML = `<div class="panel cc-cited"><h4>Cited by the federal courts of appeals</h4>
          <p class="muted-line">Published constitutional decisions since 2010 that cite this case${refs.length >= 40 ? ' (the 40 most recent)' : ''}. <a href="#/circuits">Circuit courts →</a></p>
          <ul class="cc-sclist">${rows.slice(0, 10).map(li).join('')}</ul>
          ${rows.length > 10 ? `<details><summary>${rows.length - 10} more</summary><ul class="cc-sclist">${rows.slice(10).map(li).join('')}</ul></details>` : ''}</div>`;
      });
    }).catch(() => {});
  }

  window.LexCircuits = {
    mountCited,
    view(seg, params) {
      if (seg[0] === 'circuits' || !seg[1]) return viewHome();
      if (seg[3]) return viewCase(seg[1], seg[2], seg[3], params);
      return viewCourt(seg[1], params);
    }
  };
})();
