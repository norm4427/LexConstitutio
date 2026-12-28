/* Statutes > 50-state surveys (#/states, #/states/<issue>?st=XX&view=map|table, #/states?st=XX): issues grouped by category,
   each with a color-coded map of where the states stand. A state's stance rests on the code sections quoted for it, which
   link to the sections on this site; the panel also lists the federal appeals decisions that cite those sections and the
   decisions of the state's circuit that apply the issue's leading Supreme Court cases. States whose stance could not be read
   from the statute text are left unclassified.
   Data: data/state-issues.js (window.STATE_ISSUES), built by scripts/build_state_issues.py. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData } = C;

  // square tile map: [abbr, column, row]
  const TILES = [['AK', 0, 0], ['ME', 11, 0], ['WI', 6, 1], ['VT', 10, 1], ['NH', 11, 1],
    ['WA', 1, 2], ['ID', 2, 2], ['MT', 3, 2], ['ND', 4, 2], ['MN', 5, 2], ['IL', 6, 2], ['MI', 7, 2], ['NY', 9, 2], ['MA', 10, 2],
    ['OR', 1, 3], ['NV', 2, 3], ['WY', 3, 3], ['SD', 4, 3], ['IA', 5, 3], ['IN', 6, 3], ['OH', 7, 3], ['PA', 8, 3], ['NJ', 9, 3], ['CT', 10, 3], ['RI', 11, 3],
    ['CA', 1, 4], ['UT', 2, 4], ['CO', 3, 4], ['NE', 4, 4], ['MO', 5, 4], ['KY', 6, 4], ['WV', 7, 4], ['VA', 8, 4], ['MD', 9, 4], ['DE', 10, 4],
    ['AZ', 2, 5], ['NM', 3, 5], ['KS', 4, 5], ['AR', 5, 5], ['TN', 6, 5], ['NC', 7, 5], ['SC', 8, 5], ['DC', 9, 5],
    ['OK', 4, 6], ['LA', 5, 6], ['MS', 6, 6], ['AL', 7, 6], ['GA', 8, 6],
    ['HI', 0, 7], ['TX', 4, 7], ['FL', 9, 7]];
  const CIRC = { ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', ca4: '4th Cir.', ca5: '5th Cir.', ca6: '6th Cir.', ca7: '7th Cir.', ca8: '8th Cir.',
    ca9: '9th Cir.', ca10: '10th Cir.', ca11: '11th Cir.', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.', sc: 'Supreme Court' };
  const CIRC_LONG = { ca1: 'First Circuit', ca2: 'Second Circuit', ca3: 'Third Circuit', ca4: 'Fourth Circuit', ca5: 'Fifth Circuit', ca6: 'Sixth Circuit',
    ca7: 'Seventh Circuit', ca8: 'Eighth Circuit', ca9: 'Ninth Circuit', ca10: 'Tenth Circuit', ca11: 'Eleventh Circuit', cadc: 'D.C. Circuit' };
  // stance color slots, in fixed order; the "none found" stance is neutral gray
  const slot = (I, sid) => { const s = I.st.find(x => x.id === sid); return !s ? 'x' : s.none ? 'n' : String(I.st.filter(x => !x.none).indexOf(s) + 1); };

  function view(seg, params) {
    const here = location.hash, still = () => location.hash === here;
    if (!window.STATE_ISSUES) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('state-issues', 'STATE_ISSUES').then(D => {
      if (!still()) return;
      const id = decodeURIComponent(seg[1] || '');
      if (id && D.issues[id]) viewIssue(D, id, params);
      else if (params.get('st') && D.states[params.get('st').toUpperCase()]) viewState(D, params.get('st').toUpperCase());
      else viewIndex(D);
    }).catch(() => { if (still()) app.innerHTML = '<div class="prose"><h1>50-state surveys</h1><p>This page isn’t available right now. Please try again later.</p></div>'; });
  }

  function tileMap(D, I, opts) {
    const o = opts || {}, sel = o.sel || '';
    const cells = TILES.map(([a, x, y]) => {
      const r = I.s[a], sl = D.states[a] && D.states[a].key ? (r ? slot(I, r[0]) : 'u') : 'z';
      const st = r ? I.st.find(s => s.id === r[0]) : null;
      const tip = `${D.states[a] ? D.states[a].n : a}: ${st ? st.n : sl === 'z' ? 'state code not on this site yet' : 'not classified'}`;
      return o.mini ? `<span class="si-t si-s${sl}" style="grid-column:${x + 1};grid-row:${y + 1}" title="${esc(tip)}"></span>`
        : `<a class="si-t si-s${sl}${a === sel ? ' on' : ''}" style="grid-column:${x + 1};grid-row:${y + 1}" href="#/states/${esc(I.id)}?st=${a}" data-st="${a}" title="${esc(tip)}" aria-label="${esc(tip)}">${a}</a>`;
    }).join('');
    return `<div class="si-map${o.mini ? ' mini' : ''}" ${o.mini ? 'aria-hidden="true"' : 'role="group" aria-label="Map of the states; choose a state to see its statutes"'}>${cells}</div>`;
  }
  function counts(I) {
    const c = {}; for (const a in I.s) c[I.s[a][0]] = (c[I.s[a][0]] || 0) + 1; return c;
  }
  function legend(D, I, interactive) {
    const c = counts(I), n = Object.keys(I.s).length, total = Object.values(D.states).filter(s => s.key).length;
    return `<ul class="si-legend">${I.st.map(s => `<li${interactive ? ` data-hl="${esc(s.id)}" tabindex="0" role="button" aria-pressed="false"` : ''} title="${esc(s.d || '')}"><span class="si-sw si-s${slot(I, s.id)}"></span>${esc(s.n)} <b>${c[s.id] || 0}</b></li>`).join('')}
      ${total - n > 0 ? `<li title="The statute text didn’t settle this state’s stance, so it is left out rather than guessed."><span class="si-sw si-su"></span>Not classified <b>${total - n}</b></li>` : ''}
      <li title="This state’s code isn’t on the site yet."><span class="si-sw si-sz"></span>Code not on the site <b>${Object.values(D.states).filter(s => !s.key).length}</b></li></ul>`;
  }

  /* ------------------------------------------------------------ #/states */
  function viewIndex(D) {
    const nIss = Object.keys(D.issues).length;
    const opts = Object.entries(D.states).filter(([, s]) => s.key).sort((a, b) => a[1].n.localeCompare(b[1].n)).map(([a, s]) => `<option value="${a}">${esc(s.n)}</option>`).join('');
    app.innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/code">Statutes</a><span>/</span><span>50-state surveys</span></div>
      <h1>50-state surveys</h1>
      <p>Compare how the states handle ${nIss} contested issues. Each map shows where every state stands under its own code; choose a state to read the sections behind its color and the federal appeals decisions that apply them.</p>
      <div class="si-pick"><label for="si-state">Or see one state on every issue</label><select id="si-state" class="input"><option value="">Choose a state…</option>${opts}</select></div>
      <form class="si-pick si-ask" id="si-ask"><label for="si-q">Or compare the courts of every state on your own question</label><input id="si-q" class="input" type="search" required placeholder="good faith exception"><button class="btn btn-primary" type="submit">Compare</button></form>
      ${C.codeTabs ? C.codeTabs() : ''}
    </div>
    <section class="section si-cats si-first">${D.cats.map(g => `<div class="si-cat"><h2>${esc(g.n)}</h2><div class="si-cards">${g.issues.map(id => {
      const I = D.issues[id]; if (!I) return '';
      const c = counts(I), top = I.st.filter(s => !s.none && c[s.id]).map(s => `${c[s.id]} ${esc(s.short || s.n.toLowerCase())}`).join(' · ');
      return `<a class="si-card" href="#/states/${esc(id)}">${tileMap(D, I, { mini: true })}<div><h3>${esc(I.n)}</h3><p>${esc(I.q)}</p><p class="muted-line">${top}</p></div></a>`;
    }).join('')}</div></div>`).join('')}
    <p class="attrib">Statute text from each state’s code as published on this site (sources are credited on each code’s page). Stances are this site’s reading of the quoted sections; a court may have blocked a law, and codes change, so check the current code before relying on one.</p></section></div>`;
    document.getElementById('si-ask').onsubmit = e => { e.preventDefault(); location.hash = C.hashFor('search', { type: 'stateop', by: 'state', q: document.getElementById('si-q').value.trim() }); };
    document.getElementById('si-state').onchange = e => { if (e.target.value) location.hash = '#/states?st=' + e.target.value; };
  }

  // issues some state constitutions speak to: the words that find those sections (#/code/constitutions)
  const CONST_Q = { 'assault-weapons': 'right to bear arms', 'red-flag': 'right to bear arms', 'permitless-carry': 'right to bear arms', 'death-penalty': 'death penalty', rfra: 'religious freedom', 'anti-slapp': 'freedom of speech', marijuana: 'marijuana' };

  /* ------------------------------------------------------------ #/states/<issue> */
  function viewIssue(D, id, params) {
    const I = D.issues[id], sel = (params.get('st') || '').toUpperCase(), tab = params.get('view') === 'table' ? 'table' : 'map';
    const cat = D.cats.find(g => g.issues.includes(id));
    const H = q => { const p = new URLSearchParams(); if (q.view) p.set('view', q.view); if (q.st) p.set('st', q.st); const s = p.toString(); return `#/states/${esc(id)}${s ? '?' + s : ''}`; };
    app.innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/code">Statutes</a><span>/</span><a href="#/states">50-state surveys</a><span>/</span><span>${esc(cat ? cat.n : '')}</span></div>
      <h1>${esc(I.n)}</h1>
      <p>${esc(I.d)}</p>
      <div class="seg" role="group" aria-label="View"><a class="${tab === 'map' ? 'on' : ''}" href="${H({ st: sel })}">Map</a><a class="${tab === 'table' ? 'on' : ''}" href="${H({ view: 'table', st: sel })}">Table</a></div>
    </div>
    <section class="section si-first">
      ${tab === 'map' ? `<div class="si-wrap">${tileMap(D, I, { sel })}${legend(D, I, true)}</div>
        <div id="si-panel" class="si-panel">${sel && D.states[sel] ? statePanel(D, I, sel) : '<p class="muted-line si-hint">Choose a state on the map to see its statutes and the appeals decisions on this issue.</p>'}</div>`
        : tableView(D, I)}
    </section>
    ${CONST_Q[id] ? `<section class="section si-first"><a class="link-arrow" href="${esc(LexCore.hashFor('code/constitutions', { q: CONST_Q[id] }))}">What the state constitutions say →</a></section>` : ''}
    ${I.sc && I.sc.length ? `<section class="section"><h2>Supreme Court decisions</h2><ul class="si-sc">${I.sc.map(c => `<li><a href="#/case/${esc(c[0])}"><i>${esc(c[1])}</i></a> <span class="si-yr">(${esc(String(c[2]))})</span>${c[3] ? `<p>${esc(c[3])}</p>` : ''}</li>`).join('')}</ul>
      ${I.doc ? `<p><a class="btn btn-ghost" href="#/doctrines/${esc(I.doc[0])}">${esc(I.doc[1])} doctrine page →</a></p>` : ''}</section>` : ''}
    ${relatedHtml(D, id)}
    <section class="section si-first"><div data-also="states:${esc(id)}"></div></section>
    <section class="section"><p class="attrib">How states were sorted: ${esc(I.how || '')} States are placed only on the wording of the sections quoted; where the text didn’t settle a stance, the state is left unclassified. A court may have blocked a law, and codes change, so check the current code. Appeals decisions come from CourtListener (Free Law Project).</p></section></div>`;
    if (tab === 'map') wireMap(D, I);
    else wireTable(D, I);
    if (window.LexCore && LexCore.follow) LexCore.follow(app.querySelector('.page-head .seg'), 'i', id, I.n);
    if (sel && tab === 'map') requestAnimationFrame(() => { const p = document.getElementById('si-panel'); if (p && innerWidth < 900) p.scrollIntoView({ block: 'start', behavior: 'smooth' }); });
  }

  function relatedHtml(D, id) {
    const g = D.cats.find(x => x.issues.includes(id)), rest = g ? g.issues.filter(x => x !== id && D.issues[x]) : [];
    return rest.length ? `<section class="section"><h2>More in ${esc(g.n)}</h2><div class="si-chips">${rest.map(x => `<a class="chip" href="#/states/${esc(x)}">${esc(D.issues[x].n)}</a>`).join('')}</div></section>` : '';
  }

  function secLink(x) {   // [t, k, cite, heading, quote, year]
    return `<li><a href="#/code/${esc(x[0])}/${encodeURIComponent(x[1]).replace(/%2F/g, '/')}"><b>${esc(x[2])}</b>${x[3] ? ` ${esc(x[3])}` : ''}</a>${x[5] ? ` <span class="si-yr">last amended ${esc(String(x[5]))}</span>` : ''}${x[4] ? `<blockquote>“${/^[A-Z(“"]/.test(x[4]) ? '' : '…'}${esc(x[4])}${/[.:;)]$/.test(x[4]) ? '' : '…'}”</blockquote>` : ''}</li>`;
  }
  const caseRow = r => `<li><a href="#/circuit/${esc(r[0])}/${esc(String(r[2]).slice(0, 4))}/${esc(String(r[1]))}"><i>${esc(r[3])}</i></a> <span class="si-yr">${esc(CIRC[r[0]] || r[0])}${r[4] ? ', ' + esc(r[4]) : ''} (${esc(String(r[2]).slice(0, 4))})</span></li>`;

  function statePanel(D, I, a) {
    const S = D.states[a], r = I.s[a];
    if (!S.key) return `<h2>${esc(S.n)}</h2><p class="muted-line">${esc(S.n)}’s code isn’t on this site yet, so it isn’t classified.</p>`;
    const st = r && I.st.find(s => s.id === r[0]);
    const cc = (I.cc || {})[a] || [], cw = (I.cw || {})[S.cir] || [];
    return `<div class="si-ph"><h2>${esc(S.n)}</h2>${st ? `<span class="si-badge si-s${slot(I, st.id)}">${esc(st.n)}</span>` : '<span class="si-badge si-su">Not classified</span>'}</div>
      ${st && st.d ? `<p class="muted-line">${esc(st.d)}</p>` : ''}
      ${S.ed ? `<p class="si-ed">${esc(S.ed)}</p>` : ''}
      ${r && r[2] ? `<p>${esc(r[2])}</p>` : ''}
      ${r && r[1] && r[1].length ? `<h3>${st && st.none ? 'What the code says' : 'Statutes'}</h3><ul class="si-secs">${r[1].map(secLink).join('')}</ul>`
        : st && st.none ? `<p>No section of the ${esc(S.short || 'state code')} on this site matched this issue’s statute language${I.miss ? ` (${esc(I.miss)})` : ''}.</p>` : !r ? `<p class="muted-line">${esc((I.u || {})[a] || 'The statute text didn’t settle where this state stands, so it is left out rather than guessed.')}</p>` : ''}
      ${cc.length ? `<h3>Appeals decisions citing these sections</h3><ul class="si-cases">${cc.map(caseRow).join('')}</ul>` : ''}
      ${cw.length ? `<h3>${esc(CIRC_LONG[S.cir] || '')} decisions on the issue <small>(applying ${esc(I.anchorsLabel || 'the leading Supreme Court cases')})</small></h3><ul class="si-cases">${cw.map(caseRow).join('')}</ul>
        <p class="muted-line">The ${esc(CIRC_LONG[S.cir] || 'circuit')} hears federal appeals from ${esc(D.circuits[S.cir] || '')}.</p>` : ''}
      <p class="si-more"><a href="#/states?st=${a}">${esc(S.n)} on every issue →</a> <a href="#/code/${esc(S.key)}">Browse ${esc(S.code || S.short || 'the state code')} →</a></p>`;
  }

  function wireMap(D, I) {
    const panel = document.getElementById('si-panel'), map = app.querySelector('.si-map');
    map.addEventListener('click', e => {
      const t = e.target.closest('[data-st]'); if (!t) return;
      e.preventDefault();
      map.querySelectorAll('.on').forEach(x => x.classList.remove('on')); t.classList.add('on');
      panel.innerHTML = statePanel(D, I, t.dataset.st);
      history.replaceState(null, '', `#/states/${I.id}?st=${t.dataset.st}`);
      if (innerWidth < 900) panel.scrollIntoView({ block: 'start', behavior: 'smooth' });
    });
    app.querySelectorAll('[data-hl]').forEach(li => {
      const go = () => {
        const on = li.getAttribute('aria-pressed') !== 'true';
        app.querySelectorAll('[data-hl]').forEach(x => x.setAttribute('aria-pressed', 'false'));
        li.setAttribute('aria-pressed', String(on));
        map.classList.toggle('hl', on);
        map.querySelectorAll('[data-st]').forEach(t => t.classList.toggle('dim', on && (!I.s[t.dataset.st] || I.s[t.dataset.st][0] !== li.dataset.hl)));
      };
      li.onclick = go; li.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } };
    });
  }

  function tableRows(D, I) {
    return Object.entries(D.states).sort((a, b) => a[1].n.localeCompare(b[1].n)).map(([a, S]) => {
      const r = I.s[a], st = r && I.st.find(s => s.id === r[0]);
      return { a, S, r, st, label: st ? st.n : S.key ? 'Not classified' : 'Code not on the site', secs: r && r[1] ? r[1].map(x => x[2]).join('; ') : '' };
    });
  }
  function tableView(D, I) {
    const rows = tableRows(D, I);
    return `<div class="si-tbar"><input type="search" id="si-filter" class="input" placeholder="Filter states or stances" aria-label="Filter the table"><button class="btn btn-ghost btn-sm" id="si-csv" type="button">Download CSV</button></div>
      <div class="si-table-wrap"><table class="si-table"><thead><tr><th>State</th><th>Stance</th><th>Sections</th><th>Appeals decisions</th></tr></thead><tbody>
      ${rows.map(x => `<tr data-q="${esc((x.S.n + ' ' + x.label + ' ' + x.secs).toLowerCase())}"><td><a href="#/states/${esc(I.id)}?st=${x.a}">${esc(x.S.n)}</a></td><td><span class="si-sw si-s${x.st ? slot(I, x.st.id) : x.S.key ? 'u' : 'z'}"></span>${esc(x.label)}</td>
        <td>${x.r && x.r[1] ? x.r[1].map(s => `<a href="#/code/${esc(s[0])}/${encodeURIComponent(s[1]).replace(/%2F/g, '/')}">${esc(s[2])}</a>`).join('<br>') : ''}</td><td>${fmt(((I.cc || {})[x.a] || []).length)}</td></tr>`).join('')}
      </tbody></table></div>`;
  }
  function wireTable(D, I) {
    const f = document.getElementById('si-filter');
    f.oninput = () => { const v = f.value.trim().toLowerCase(); app.querySelectorAll('.si-table tbody tr').forEach(tr => { tr.hidden = v && !tr.dataset.q.includes(v); }); };
    document.getElementById('si-csv').onclick = () => {
      const q = s => `"${String(s).replace(/"/g, '""')}"`;
      const lines = [['State', 'Stance', 'Sections', 'Quoted text'].map(q).join(',')].concat(tableRows(D, I).map(x => [x.S.n, x.label, x.secs, x.r && x.r[1] ? x.r[1].map(s => s[4]).join(' | ') : ''].map(q).join(',')));
      const b = new Blob([lines.join('\r\n')], { type: 'text/csv' }), u = URL.createObjectURL(b), el = document.createElement('a');
      el.href = u; el.download = `${I.id}-50-state-survey.csv`; document.body.appendChild(el); el.click(); el.remove(); setTimeout(() => URL.revokeObjectURL(u), 1000);
    };
  }

  /* ------------------------------------------------------------ #/states?st=XX */
  function viewState(D, a) {
    const S = D.states[a];
    app.innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/code">Statutes</a><span>/</span><a href="#/states">50-state surveys</a><span>/</span><span>${esc(S.n)}</span></div>
      <h1>${esc(S.n)} on every issue</h1>
      <p>Where ${esc(S.n)} stands on each issue in the 50-state surveys, with the code sections behind it.</p>
      ${S.ed ? `<p class="si-ed">${esc(S.ed)}</p>` : ''}
    </div>
    <section class="section si-first">${D.cats.map(g => `<h2>${esc(g.n)}</h2><ul class="si-prof">${g.issues.filter(id => D.issues[id]).map(id => {
      const I = D.issues[id], r = I.s[a], st = r && I.st.find(s => s.id === r[0]);
      return `<li><a href="#/states/${esc(id)}?st=${a}">${esc(I.n)}</a><span class="si-badge si-s${st ? slot(I, st.id) : S.key ? 'u' : 'z'}">${esc(st ? st.n : S.key ? 'Not classified' : 'Code not on the site')}</span>
        ${r && r[1] && r[1].length ? `<span class="muted-line">${r[1].map(x => esc(x[2])).join('; ')}</span>` : ''}</li>`;
    }).join('')}</ul>`).join('')}
    ${S.key ? `<p><a class="btn btn-ghost" href="#/code/${esc(S.key)}">Browse ${esc(S.code || S.short || 'the state code')} →</a></p>` : ''}</section></div>`;
  }

  window.LexStates = { view };
})();
