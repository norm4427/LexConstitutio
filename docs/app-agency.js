/* Statutes > Agency decisions (#/code/agency), called by app-code.js. Built by scripts/build_agency_decisions.py and served
   from the R2 mirror. First collection: Comptroller General (GAO) decisions that GovInfo holds, released 1995 to 2008
   (bid protests, appropriations law, pay and travel claims; U.S. government works, public domain), with GovInfo's scans of
   the printed "Decisions of the Comptroller General" volumes. The other adjudicating agencies are listed with links only.
   Routes: #/code/agency[?y=<year>&t=<type>&o=<outcome>&a=<agency>&q=<words>&b=<B-number>]
           #/code/agency/bia[/<volume>-<page>] /mspb[/<year>-<number>] and /ptab[/<case number>]   (immigration precedent decisions, full text: app-agency-text.js)
           #/code/agency/nlrb   (index of labor board decisions: app-agency-nlrb.js)
           #/code/agency/all   (every agency: what it decides, where the decisions are, what this site has)
   Data: agency/index.js (AG_INDEX), agency/gao/<year>.js (AG_GAO), agency/gao/bnum.js (AG_BNUM). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/agency';
  const BASE = () => window.AG_BASE || 'https://statutes.lexconstitutio.com/agency/';
  const fmtDate = d => (d ? (C.fmtDate ? C.fmtDate(d) : d) : '');
  const pend = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!pend[url]) pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('missing')); };
      document.body.appendChild(s);
    });
    return pend[url];
  }
  const V = () => 'v=' + (window.LC_VER || '');
  const index = () => script(`${BASE()}index.js?${V()}`, () => window.AG_INDEX);
  const gaoYear = y => script(`${BASE()}gao/${y}.js?${V()}`, () => (window.AG_GAO || {})[y]);
  const bnums = () => script(`${BASE()}gao/bnum.js?${V()}`, () => window.AG_BNUM);

  const GI = 'https://www.govinfo.gov/content/pkg/';
  const textLink = (pkg, html) => html ? `${GI}${pkg}/html/${pkg}.htm` : `${GI}${pkg}/pdf/${pkg}.pdf`;
  const pdfLink = pkg => `${GI}${pkg}/pdf/${pkg}.pdf`;
  const href = o => {
    const q = new URLSearchParams();
    Object.entries(o).forEach(([k, v]) => { if (v !== '' && v != null) q.set(k, v); });
    const s = q.toString();
    return `${ROOT}${s ? '?' + s : ''}`;
  };
  // "15.404-1" -> FAR part 15 (48 CFR chapter 1), section 15.404-1, in the site's CFR reader
  const farHref = s => `#/code/cfr/48/${encodeURIComponent(s.split('.')[0])}?s=${encodeURIComponent(s)}`;
  const OUT_CLASS = { sustained: 'win', mixed: 'mixed', denied: '', dismissed: 'end', costs: 'win' };

  function tabs(on) {
    return `<div class="seg fr-tabs"><a href="${ROOT}" class="${on === 'gao' ? 'on' : ''}">GAO decisions</a><a href="${ROOT}/bia" class="${on === 'bia' ? 'on' : ''}">Immigration</a><a href="${ROOT}/nlrb" class="${on === 'nlrb' ? 'on' : ''}">Labor</a><a href="${ROOT}/mspb" class="${on === 'mspb' ? 'on' : ''}">Federal jobs</a><a href="${ROOT}/ptab" class="${on === 'ptab' ? 'on' : ''}">Patents</a><a href="${ROOT}/oshrc" class="${on === 'oshrc' ? 'on' : ''}">Workplace safety</a><a href="${ROOT}/eab" class="${on === 'eab' ? 'on' : ''}">Environment</a><a href="${ROOT}/all" class="${on === 'all' ? 'on' : ''}">All agencies</a></div>`;
  }
  function credit(I) {
    return `<p class="attrib">Decisions of the Comptroller General of the United States (Government Accountability Office), from GovInfo (U.S. Government Publishing Office; public domain)${I && I.built ? `, as listed ${esc(fmtDate(I.built))}` : ''}. Each decision opens GovInfo's copy. Type and outcome are read from the decision's own words by a script and can be wrong for an unusual decision; the decision itself governs. FAR links open today's text of the Federal Acquisition Regulation, which may differ from the version the decision applied.</p>`;
  }
  function unavailable(head) {
    app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><span>Agency decisions</span>`, 'Agency decisions', '')}
      <section class="section">${tabs('gao')}<p>Agency decisions are currently unavailable. GAO's own <a href="https://www.gao.gov/legal" target="_blank" rel="noopener">legal decisions page</a> has every bid protest and appropriations decision ↗.</p></section></div>`;
  }

  /* ------------------------------------------------------------ one decision */
  function cgLink(cite, vols) {
    const v = +cite.split(' ')[0];
    const vol = (vols || []).find(x => x[0] === v);
    return vol ? `<a class="tag" href="${esc(vol[2])}" target="_blank" rel="noopener" title="Volume ${v} of the printed decisions (${esc(vol[1])}), GovInfo scan">${esc(cite)}</a>` : `<span class="tag">${esc(cite)}</span>`;
  }
  // GovInfo's records lost a few characters (shown as \uFFFD): put back those the words make plain, drop the rest
  const mend = s => String(s || '').replace(/(U\.S\.C\.\s*)\uFFFD/g, '$1§ ').replace(/Geb\uFFFDude/g, 'Gebäude')
    .replace(/(\w) \uFFFD (\w)/g, '$1 — $2').replace(/\uFFFD+/g, ' ').replace(/\s+/g, ' ').trim();
  function row(r, I) {
    const [pkg, bn, rawParty, date, type, out, ags, rawDigest, cites, far, redacted, cg, html] = r;
    // a few records have only the decision number where the title should be
    const party = bn.includes(mend(rawParty)) || mend(rawParty) === bn.join('; ') ? 'Decision text' : mend(rawParty), digest = mend(rawDigest);
    const G = I.gao || {};
    const id = 'b-' + String(bn[0] || pkg).replace(/[^\w-]/g, '-');
    const outc = out ? `<span class="fr-chip ag-out ${OUT_CLASS[out] || ''}">${esc(((G.outcomes || {})[out] || [out])[0])}</span>` : '';
    const agn = Object.fromEntries((G.agencies || []).map(a => [a[0], a[1]]));
    const meta = [esc(fmtDate(date)), esc(((G.types || {})[type] || [type])[0]), ags.length ? esc(ags.map(a => agn[a] || a).join('; ')) : ''].filter(Boolean).join(' · ');
    const short = digest.length > 360 ? digest.slice(0, digest.lastIndexOf(' ', 340)) + '…' : '';
    const dig = digest ? `<p class="ag-dig">${short ? `<span>${esc(short)}</span> <button class="linkish" data-full="${esc(id)}">Full digest</button><span hidden>${esc(digest)}</span>` : esc(digest)}</p>` : '';
    const links = [];
    if (cites.length) links.push(`<span class="ag-lab">Cites</span> ` + cites.map(b => `<a class="tag" href="${href({ b })}">${esc(b)}</a>`).join(' '));
    if (far.length) links.push(`<span class="ag-lab">FAR</span> ` + far.map(s => `<a class="tag" href="${farHref(s)}" title="48 CFR ${esc(s)}, current text">${esc(s)}</a>`).join(' '));
    if (cg.length) links.push(`<span class="ag-lab">Comp. Gen.</span> ` + cg.map(c => cgLink(c, G.volumes)).join(' '));
    return `<li class="fr-row" id="${esc(id)}"><div class="fr-h"><b class="fr-num">${esc(bn.join('; '))}</b><a href="${esc(textLink(pkg, html))}" target="_blank" rel="noopener">${esc(party || 'Untitled')}</a>${outc}${redacted ? '<span class="fr-chip end" title="The decision was issued under a GAO protective order; this is the redacted public version">Redacted version</span>' : ''}</div>
      <div class="fr-meta">${meta}${html ? ` · <a href="${esc(pdfLink(pkg))}" target="_blank" rel="noopener">PDF</a>` : ' · PDF only'}<span data-cites="ag/gao/${esc(pkg)}"></span></div>${dig}${links.length ? `<div class="ag-links">${links.join('<br>')}</div>` : ''}</li>`;
  }

  /* ------------------------------------------------------------ the GAO list */
  function coverage(I) {
    const G = I.gao || {};
    const years = Object.entries(G.years || {}).filter(([, c]) => c[0] >= 50).map(([y]) => +y);
    const from = years.length ? Math.min(...years) : G.first, to = years.length ? Math.max(...years) : G.last;
    return `<details class="ag-cov"><summary>What this collection covers</summary>
      <ul>
        <li><b>${fmt(G.total || 0)} decisions released ${esc(from)} to ${esc(to)}</b>, the ones GovInfo holds. That is a selection: GAO decides far more protests each year, and its own <a href="https://www.gao.gov/legal" target="_blank" rel="noopener">legal decisions page</a> has the rest and everything since ${esc(G.last || 2008)}.</li>
        <li><b>Precedential status</b> isn't marked in GovInfo's copies. GAO chose some decisions for its printed <i>Decisions of the Comptroller General</i> (cited "Comp. Gen."); a decision's own Comp. Gen. citations point to that published precedent. Scans of ${fmt((G.volumes || []).length)} early printed volumes are linked below.</li>
        <li><b>Later review</b> isn't tracked here. A protester can also sue in the Court of Federal Claims, and an agency can decline GAO's recommendation.</li>
      </ul></details>`;
  }
  function volumes(I) {
    const vols = (I.gao || {}).volumes || [];
    if (!vols.length) return '';
    return `<details class="ag-cov"><summary>Printed volumes, 1921 to 1956 (${fmt(vols.length)} on GovInfo)</summary>
      <ul class="fr-mini">${vols.map(v => `<li><a href="${esc(v[2])}" target="_blank" rel="noopener">Volume ${esc(v[0])}</a> <em>${esc(v[1])}</em></li>`).join('')}</ul></details>`;
  }
  function viewGAO(head, params) {
    index().then(I => {
      const G = I.gao || {};
      const years = Object.keys(G.years || {}).map(Number).sort((a, b) => b - a);
      const b = (params.get('b') || '').trim().toUpperCase().replace(/^B(\d)/, 'B-$1');
      const t = params.get('t') || '', o = params.get('o') || '', a = params.get('a') || '', q = (params.get('q') || '').trim();
      const yp = params.get('y') || '';
      const opts = (list, cur, all) => `<option value="">${all}</option>` + list.map(([v, l]) => `<option value="${esc(v)}"${String(v) === String(cur) ? ' selected' : ''}>${esc(l)}</option>`).join('');
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><span>Agency decisions</span>`, 'Agency decisions',
          'Decisions that federal agencies make in individual cases, starting with the Comptroller General: bid protests against federal contract awards, and opinions on how agencies may spend appropriated money.')}
        <section class="section fr-wrap">${tabs('gao')}${coverage(I)}
          <form class="code-tools fr-tools" id="ag-f">
            <select class="input" name="y" aria-label="Year">${opts(years.map(x => [x, `${x} (${fmt(G.years[x][0])})`]), yp, 'All years')}</select>
            <select class="input" name="t" aria-label="Kind of decision">${opts(Object.entries(G.types || {}).filter(([, v]) => v[1]).map(([k, v]) => [k, v[0]]), t, 'All kinds')}</select>
            <select class="input" name="o" aria-label="Outcome">${opts(Object.entries(G.outcomes || {}).filter(([, v]) => v[1]).map(([k, v]) => [k, v[0]]), o, 'Any outcome')}</select>
            <select class="input" name="a" aria-label="Agency">${opts((G.agencies || []).map(x => [x[0], `${x[1]} (${fmt(x[2])})`]), a, 'Any agency')}</select>
            <input type="search" class="input" name="q" placeholder="Words in the party or digest" aria-label="Words in the party or digest" value="${esc(q)}">
            <button class="btn btn-ghost">Show</button>
          </form>
          <form class="code-tools" id="ag-b"><input type="search" class="input" name="b" placeholder="Go to a B-number, e.g. B-297215" aria-label="GAO file number" value="${esc(b)}"><button class="btn btn-ghost">Go</button></form>
          <p class="muted-line" id="ag-msg"></p>
          <ul class="fr-list" id="ag-list"><li class="muted-line">Loading…</li></ul>
          ${volumes(I)}
          ${credit(I)}
        </section></div>`;
      const f = document.getElementById('ag-f');
      f.addEventListener('submit', e => { e.preventDefault(); const d = new FormData(f); location.hash = href({ y: d.get('y'), t: d.get('t'), o: d.get('o'), a: d.get('a'), q: (d.get('q') || '').trim() }); });
      f.querySelectorAll('select').forEach(s => s.addEventListener('change', () => f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit'))));
      document.getElementById('ag-b').addEventListener('submit', e => {
        e.preventDefault();
        const n = (new FormData(e.target).get('b') || '').toString().trim();
        if (n) location.hash = href({ b: n });
      });
      const here = location.hash;
      const msg = document.getElementById('ag-msg'), el = document.getElementById('ag-list');
      const pick = b ? bnums().then(M => { const hit = M[b] || M[b.split('.')[0]]; return hit ? [hit[0]] : []; }) : Promise.resolve(yp ? [+yp] : (t || o || a || q ? years : [years[0]]));
      pick.then(want => {
        if (b && !want.length) { msg.textContent = `${b} isn't among the GAO decisions GovInfo holds (1995 to 2008). GAO's own site may have it.`; el.innerHTML = ''; return; }
        return Promise.all(want.map(gaoYear)).then(lists => {
          if (location.hash !== here) return;
          const words = q.toLowerCase().split(/\s+/).filter(Boolean);
          let rows = [].concat(...lists);
          if (!b) rows = rows.filter(r => (!t || r[4] === t) && (!o || r[5] === o) && (!a || r[6].includes(a)) && words.every(w => (r[2] + ' ' + r[7] + ' ' + r[1].join(' ')).toLowerCase().includes(w)));
          rows.sort((x, z) => z[3].localeCompare(x[3]) || z[0].localeCompare(x[0]));
          const span = want.length === 1 ? `in ${want[0]}` : `from ${G.first} to ${G.last}`;
          msg.textContent = b ? `${b}, with the other decisions released that year.` : `${fmt(rows.length)} decision${rows.length === 1 ? '' : 's'} released ${span}, newest first.`;
          const SHOW = 100;
          let shown = Math.min(rows.length, SHOW);
          const at = b ? rows.findIndex(r => r[1].includes(b) || r[1].some(x => x.split('.')[0] === b)) : -1;
          if (at >= shown) shown = at + 1;
          const draw = () => {
            el.innerHTML = rows.length ? rows.slice(0, shown).map(r => row(r, I)).join('') + (shown < rows.length ? `<li><button class="btn btn-ghost" id="ag-more">Show ${fmt(Math.min(SHOW, rows.length - shown))} more</button></li>` : '')
              : '<li class="muted-line">Nothing matches. Try another year, kind or fewer words.</li>';
            C.citeCounts(el);
            const more = document.getElementById('ag-more');
            if (more) more.addEventListener('click', () => { shown += SHOW; draw(); });
            el.querySelectorAll('[data-full]').forEach(btn => btn.addEventListener('click', () => { const p = btn.parentNode; p.textContent = p.lastElementChild.textContent; }));
          };
          draw();
          if (at >= 0) {
            const h = el.children[at];
            if (h) { h.classList.add('fr-hit'); const off = (document.querySelector('header') || {}).offsetHeight || 0; window.scrollTo(0, h.getBoundingClientRect().top + window.scrollY - off - 12); }
          }
        });
      }).catch(() => { if (el) el.innerHTML = '<li class="muted-line">The list couldn\'t be loaded. Please try again later.</li>'; });
    }).catch(() => unavailable(head));
  }

  /* ------------------------------------------------------------ every agency */
  function dirRow(d) {
    const [id, name, what, url, , state] = d;
    const own = { eoir: ['bia', 'Precedent decisions here'], nlrb: ['nlrb', 'Index here'], mspb: ['mspb', 'Precedential decisions here'], ptab: ['ptab', 'Precedential and informative decisions here'], oshrc: ['oshrc', 'Commission decisions here'], eab: ['eab', 'Published decisions here'] }[id];
    const chip = state === 'partial' ? `<a class="fr-chip final" href="${ROOT}">Decisions 1995 to 2008 here</a>` : own ? `<a class="fr-chip final" href="${ROOT}/${own[0]}">${own[1]}</a>` : '<span class="fr-chip end">Link only</span>';
    return `<li class="fr-row" id="ag-${esc(id)}"><div class="fr-h"><a href="${esc(url)}" target="_blank" rel="noopener">${esc(name)}</a>${chip}</div><div class="fr-meta">${esc(what)}</div></li>`;
  }
  function viewAll(head) {
    const draw = I => {
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${ROOT}">Agency decisions</a><span>/</span><span>All agencies</span>`, 'Agencies that decide cases',
          'Federal agencies that decide individual cases, and where each publishes its decisions. Most are not collected on this site yet; each name opens the agency\'s own decisions page.')}
        <section class="section fr-wrap">${tabs('all')}<ul class="fr-list">${((I && I.directory) || []).map(dirRow).join('')}</ul>
        <p class="attrib">Agency decisions are U.S. government works. An agency's own page may also hold material from parties, such as briefs and exhibits, which is not covered by that. A decision may have been reviewed or reversed by a court or by the agency head; check before relying on it.</p></section></div>`;
    };
    index().then(draw).catch(() => unavailable(head));
  }

  function view(seg, head) {
    const params = new URLSearchParams((location.hash.split('?')[1]) || '');
    const at = (seg[2] || '').split('?')[0];
    if (at === 'all') viewAll(head);
    else if (at === 'nlrb') script(`app-agency-nlrb.js?${V()}`, () => window.LexAgencyNLRB).then(f => f(seg, params, head, tabs)).catch(() => unavailable(head));
    else if (at === 'bia' || at === 'mspb' || at === 'ptab' || at === 'oshrc' || at === 'eab') script(`app-agency-text.js?${V()}`, () => window.LexAgencyText).then(f => f(at, seg, params, head, tabs)).catch(() => unavailable(head));
    else viewGAO(head, params);
  }
  window.LexAgency = view;
  window.LexAgency._test = { row, dirRow, href, farHref, textLink, cgLink };
})();
