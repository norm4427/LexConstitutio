/* Statutes > Agency decisions > Labor (NLRB): an index of the National Labor Relations Board's decisions since 1935, each
   entry opening the Board's own copy. Called by app-agency.js.
   Route: #/code/agency/nlrb[?v=<volume>&q=<party, citation or case number>&k=<kind>&c=<page or slip number in the volume>]
   Data on the R2 mirror, agency/nlrb/: index.json, v/<volume>.json, find.json, built by scripts/nlrb_decisions.py. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/agency/nlrb', R2 = 'https://opinions.lexconstitutio.com/agency/nlrb/', HOME = 'https://www.nlrb.gov/cases-decisions/decisions/board-decisions';
  const got = {};
  const json = url => got[url] || (got[url] = fetch(url).then(r => { if (!r.ok) throw new Error('missing'); return r.json(); }).catch(e => { delete got[url]; throw e; }));
  const index = () => json(`${R2}index.json`);
  const data = (I, name) => json(`${R2}${name}.json?d=${I.got}`);
  const day = d => C.fmtDate ? C.fmtDate(d) : d;
  const doc = d => d ? `https://apps.nlrb.gov/link/document.aspx/${encodeURIComponent(d)}` : HOME;
  // the letters in a case number say what kind of case it is
  const KIND = { ca: ['Charge against an employer', /-CA?-/], cb: ['Charge against a union', /-C[BCDEGP]-/], r: ['Election or bargaining unit', /-(R[CDM]?|U[CD]|AC)-/] };
  const kindOf = r => Object.keys(KIND).find(k => r[3].some(c => KIND[k][1].test(c))) || '';
  const href = o => { const q = new URLSearchParams(); Object.entries(o).forEach(([k, v]) => { if (v) q.set(k, v); }); const s = q.toString(); return ROOT + (s ? '?' + s : ''); };
  function row(r) {
    const [cite, date, name, cases, id] = r, k = kindOf(r);
    return `<li class="fr-row"><div class="fr-h"><b class="fr-num">${esc(cite)}</b><a href="${esc(doc(id))}" target="_blank" rel="noopener">${esc(name)} ↗</a></div>
      <div class="fr-meta">${[date && esc(day(date)), k && esc(KIND[k][0]), cases.slice(0, 4).map(c => `<a href="https://www.nlrb.gov/case/${encodeURIComponent(c)}" target="_blank" rel="noopener" title="The case's page at nlrb.gov">${esc(c)}</a>`).join(', ') + (cases.length > 4 ? ` and ${fmt(cases.length - 4)} more` : '')].filter(Boolean).join(' · ')}<span data-cites="ag/nlrb/${esc(cite.replace(' NLRB No. ', '-n').replace(' NLRB ', '-'))}"></span></div></li>`;
  }
  window.LexAgencyNLRB = (seg, params, head, tabs) => {
    const crumbs = '<a href="#/code">Statutes</a><span>/</span><a href="#/code/agency">Agency decisions</a><span>/</span><span>Labor</span>';
    index().then(I => {
      const q = (params.get('q') || '').trim(), kind = KIND[params.get('k')] ? params.get('k') : '';
      const at = /(\d{1,3})\s*N\.?\s*L\.?\s*R\.?\s*B\.?\s*(No\.?\s*)?(\d{1,4})/i.exec(q);
      const v = at ? +at[1] : +params.get('v') || (q ? 0 : I.vols[0][0]);
      const first = I.vols[I.vols.length - 1][2];
      app.innerHTML = `<div class="fade-in">${head(crumbs, 'Labor board decisions',
          `Look up ${fmt(I.total)} decisions of the National Labor Relations Board since ${esc(first)}, by party, citation or case number, and open the Board's copy.`)}
        <section class="section fr-wrap">${tabs('nlrb')}
          <form class="code-tools fr-tools" id="nl-f"><select class="input" name="v" aria-label="Volume"><option value="">All volumes</option>${I.vols.map(x => `<option value="${x[0]}"${x[0] === v ? ' selected' : ''}>Volume ${x[0]} (${x[2] === x[3] ? x[2] : x[2] + '–' + x[3]})</option>`).join('')}</select>
            <select class="input" name="k" aria-label="Kind of case"><option value="">All kinds</option>${Object.entries(KIND).map(([k, x]) => `<option value="${k}"${k === kind ? ' selected' : ''}>${esc(x[0])}</option>`).join('')}</select>
            <input type="search" class="input" name="q" value="${esc(q)}" placeholder="A party, 351 NLRB 1243, or 04-CA-370494" aria-label="Party, citation or case number"><button class="btn btn-ghost">Show</button></form>
          <p class="muted-line" id="nl-msg"></p><ul class="fr-list" id="nl-list"><li class="muted-line"><span class="spinner sm"></span> Loading…</li></ul>
          <p class="attrib">Index: <a href="${HOME}" target="_blank" rel="noopener">National Labor Relations Board ↗</a> (public domain), as listed on ${esc(day(I.got))}. A recent decision is cited by its slip number (375 NLRB No. 78) until its volume is paged. This page doesn't show later history: a court of appeals may have refused to enforce a decision, and the Board may have overruled it.</p></section></div>`;
      const f = document.getElementById('nl-f'), here = location.hash;
      const go = () => { const d = new FormData(f); location.hash = href({ v: d.get('v'), k: d.get('k'), q: (d.get('q') || '').trim() }); };
      f.addEventListener('submit', e => { e.preventDefault(); if (/NLRB/i.test(f.q.value)) f.v.value = ''; go(); });
      f.querySelectorAll('select').forEach(s => s.addEventListener('change', go));
      const msg = document.getElementById('nl-msg'), el = document.getElementById('nl-list');
      const load = v ? (I.vols.some(x => x[0] === v) ? data(I, 'v/' + v) : Promise.resolve([])) : data(I, 'find').then(F => I.vols.flatMap(x => F[x[0]].map(r => [`${x[0]} NLRB ${r[0]}`, r[1], r[2], r[3], r[4]])));
      return load.then(rows => {
        if (location.hash !== here) return;
        let say = '';
        if (at) {
          const n = +at[3], slip = !!at[2], num = r => +(/(\d+)$/.exec(r[0]) || [0, 0])[1], isSlip = r => / No\. /.test(r[0]);
          let hit = rows.filter(r => num(r) === n && (!slip || isSlip(r)));
          if (!hit.length && !slip) {   // a pin cite falls inside the decision that starts before it
            const before = rows.filter(r => !isSlip(r) && num(r) < n).sort((a, b) => num(b) - num(a));
            if (before.length && n - num(before[0]) < 150) { hit = before.filter(r => num(r) === num(before[0])); say = `Page ${n} of volume ${v} falls after the start of ${hit[0][0]}, so it is probably in that decision.`; }
          }
          rows = hit;
        } else if (q) {
          const w = q.toLowerCase().split(/\s+/).filter(Boolean);
          rows = rows.filter(r => { const t = (r[2] + ' ' + r[3].join(' ')).toLowerCase(); return w.every(x => t.includes(x)); });
        }
        if (kind) rows = rows.filter(r => kindOf(r) === kind);
        msg.textContent = say || (rows.length ? `${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'}${v ? ` in volume ${v}` : ''}, latest first.` : 'Nothing matches. Check the number, or try fewer words.');
        let n = 100;
        const draw = () => {
          el.innerHTML = rows.slice(0, n).map(row).join('') + (n < rows.length ? `<li><button class="btn btn-ghost" id="nl-more">Show ${fmt(Math.min(100, rows.length - n))} more</button></li>` : '');
          C.citeCounts(el);
          const b = document.getElementById('nl-more');
          if (b) b.addEventListener('click', () => { n += 100; draw(); });
        };
        draw();
      });
    }).catch(() => { app.innerHTML = `<div class="fade-in">${head(crumbs, 'Labor board decisions', '')}<section class="section">${tabs('nlrb')}<p>The index couldn't be loaded. The Board has <a href="${HOME}" target="_blank" rel="noopener">every decision ↗</a>.</p></section></div>`; });
  };
})();
