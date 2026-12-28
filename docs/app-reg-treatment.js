/* What courts have held about federal regulations: struck down, struck down in part, or upheld. Every entry was read by hand
   and its quotation checked against the opinion (scripts/reg_treatment.py, data/reg_treatment.json).
   LexRegTreatment.part(t, p, box, text): the holdings on one CFR part, in `box`, and a mark beside each section in `text`
   (called by app-cfr.js). LexRegTreatment.view(params, head): #/code/admin/validity[?o=v|p|u&t=<title>&q=<words>], all of them.
   Data: data/reg-treatment.js, REG_TREATMENT.rows [title, part, [sections], outcome, court, case id, date, name, citation, quotation, note, later]. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/admin/validity', enc = encodeURIComponent;
  const OUT = { v: ['Struck down', 'rt-v'], p: ['Struck down in part', 'rt-p'], u: ['Upheld', 'rt-u'] };
  const COURT = { sc: 'Supreme Court', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.' };
  const court = c => COURT[c] || c.slice(2) + 'th Cir.';
  const load = () => C.loadData('reg-treatment', 'REG_TREATMENT');
  const caseHref = r => r[4] === 'sc' ? `#/case/${r[5]}` : `#/circuit/${r[4]}/${r[6].slice(0, 4)}/${r[5]}`;
  const chip = o => `<span class="fr-chip ${OUT[o][1]}">${OUT[o][0]}</span>`;
  const secLink = (r, s) => `<a href="#/code/cfr/${r[0]}/${enc(r[1])}?s=${enc(s)}">${esc(r[0])} CFR § ${esc(s)}</a>`;
  function row(r, own) {
    const what = r[2].length ? r[2].map(s => own ? `<a href="#/code/cfr/${r[0]}/${enc(r[1])}?s=${enc(s)}">§ ${esc(s)}</a>` : secLink(r, s)).join(', ') : own ? '' : `<a href="#/code/cfr/${r[0]}/${enc(r[1])}">${esc(r[0])} CFR Part ${esc(r[1])}</a>`;
    return `<li class="fr-row"><div class="fr-h">${chip(r[3])}${what ? `<span class="rt-what">${what}</span>` : ''}</div>
      <p class="ag-dig adm-snip">“${esc(r[9])}”</p>
      <div class="fr-meta"><a href="${esc(caseHref(r))}"><i>${esc(r[7])}</i></a>${[r[8], court(r[4]), C.fmtDate(r[6])].filter(Boolean).map(x => ', ' + esc(x)).join('')}</div>
      ${r[10] ? `<div class="fr-meta">${esc(r[10])}</div>` : ''}${r[11] ? `<div class="fr-meta"><b>Later:</b> ${esc(r[11])}</div>` : ''}</li>`;
  }
  const caution = 'A holding is about the regulation as it read on the date of the decision. The agency may have changed the text since, and other decisions may not be listed.';

  function part(t, p, box, text) {
    return load().then(D => {
      const rows = D.rows.filter(r => r[0] === t && r[1] === p);
      if (!rows.length) return;
      if (box && box.isConnected) {
        box.hidden = false;
        const n = o => rows.filter(r => r[3] === o).length;
        box.innerHTML = `<details class="ag-cov"${rows.some(r => r[3] !== 'u') ? ' open' : ''}><summary>Court rulings on this part’s validity (${fmt(rows.length)}${n('u') < rows.length ? `; ${fmt(rows.length - n('u'))} struck down some or all of a rule` : ''})</summary><ul class="fr-list">${rows.map(r => row(r, true)).join('')}</ul><p class="fr-meta">${caution} <a href="${ROOT}">All rulings →</a></p></details>`;
      }
      const by = {};
      rows.forEach(r => r[2].forEach(s => (by[s] = by[s] || []).push(r)));
      Promise.resolve(text).then(el => { if (el && el.isConnected) Object.entries(by).forEach(([s, L]) => { const h = document.getElementById('s-' + s); if (h && !h.querySelector('.fr-chip')) h.insertAdjacentHTML('beforeend', ' ' + [...new Set(L.map(r => r[3]))].map(o => `<span class="fr-chip ${OUT[o][1]}" title="${esc(L.filter(r => r[3] === o).map(r => `${r[7]} (${court(r[4])} ${r[6].slice(0, 4)})`).join('; '))}">${OUT[o][0]} (${L.find(r => r[3] === o)[6].slice(0, 4)})</span>`).join(' ')); }); });
    }).catch(() => {});
  }

  function view(params, head) {
    const st = { o: params.get('o') || '', t: params.get('t') || '', q: params.get('q') || '' }, hash = location.hash;
    load().then(D => {
      if (location.hash !== hash) return;
      const R = D.rows, n = o => R.filter(r => r[3] === o).length, ts = [...new Set(R.map(r => r[0]))].sort((a, b) => a - b);
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="#/code/admin">Administrative law</a><span>/</span><span>Regulations in court</span>`, 'Regulations in court',
          `${fmt(R.length)} rulings in which the Supreme Court or a court of appeals struck down or upheld a federal regulation, each in the court’s own words.`)}
        <section class="section fr-wrap"><div class="code-tools fr-tools">
          <select class="input" id="rt-o" aria-label="Outcome"><option value="">Every outcome</option>${Object.keys(OUT).map(o => `<option value="${o}"${st.o === o ? ' selected' : ''}>${OUT[o][0]} (${fmt(n(o))})</option>`).join('')}</select>
          <select class="input" id="rt-t" aria-label="Title"><option value="">Every CFR title</option>${ts.map(t => `<option${st.t === t ? ' selected' : ''} value="${esc(t)}">Title ${esc(t)}</option>`).join('')}</select>
          <input type="search" class="input" id="rt-q" placeholder="Case, section or words" aria-label="Filter the rulings" value="${esc(st.q)}"></div>
          <p class="muted-line" id="rt-n" role="status"></p><ul class="fr-list" id="rt-l"></ul>
          <p class="attrib">Read from the opinions on this site, as of ${esc(C.fmtDate(D.built))}. ${caution}</p></section></div>`;
      const draw = () => {
        const w = st.q.toLowerCase().split(/\s+/).filter(Boolean);
        const L = R.filter(r => (!st.o || r[3] === st.o) && (!st.t || r[0] === st.t) && w.every(x => `${r.join(' ')} ${r[0]} cfr`.toLowerCase().includes(x)));
        document.getElementById('rt-n').textContent = `${fmt(L.length)} ruling${L.length === 1 ? '' : 's'}, newest first.`;
        document.getElementById('rt-l').innerHTML = L.map(r => row(r)).join('') || '<li class="muted-line">Nothing matches.</li>';
        const q = new URLSearchParams(Object.entries(st).filter(([, v]) => v)).toString();
        history.replaceState(history.state, '', ROOT + (q ? '?' + q : ''));
      };
      for (const k of ['o', 't', 'q']) document.getElementById('rt-' + k).addEventListener('input', e => { st[k] = e.target.value; draw(); });
      draw();
    }).catch(() => { app.innerHTML = '<div class="empty"><h3>The list could not be loaded</h3></div>'; });
  }
  window.LexRegTreatment = { part, view, _test: { row, court } };
})();
