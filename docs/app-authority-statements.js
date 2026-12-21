/* Annotated Constitution > clause panel > "Cited by Congress":
   House bills' Constitutional Authority Statements (since 2011, 112th–119th Congresses, GovInfo BILLSTATUS bulk XML,
   public domain): total times cited, counts by Congress (inline SVG chart), and enacted Public Laws that relied
   on the clause (loaded lazily from small per-clause shards docs/data/auth-stmt/<clause>.js).
   Built by scripts/build_authority_statements.py -> docs/data/authority-statements.js. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt, loadData, fmtDate } = C;
  const open = () => new URLSearchParams(location.hash.split('?')[1] || '').get('c') || '';

  const billLink = (cg, bill) => `<a href="https://www.congress.gov/bill/${cg}th-congress/house-bill/${encodeURIComponent(bill.replace(/\D/g, ''))}" target="_blank" rel="noopener">${esc(bill)}</a>`;

  function byCongressChart(by) {
    if (!by || by.length < 2) return '';
    const maxV = Math.max(1, ...by.map(x => x[1]));
    const W = 270, H = 100, padL = 36, padR = 8, padT = 10, padB = 22;
    const iw = W - padL - padR, ih = H - padT - padB;
    const bw = Math.max(10, Math.min(34, iw / by.length - 6));
    const bars = by.map(([cg, v], i) => {
      const h = Math.round((v / maxV) * ih);
      const x = padL + i * (iw / by.length) + (iw / by.length - bw) / 2;
      const y = padT + ih - h;
      return `<rect x="${x.toFixed(1)}" y="${y}" width="${bw.toFixed(1)}" height="${Math.max(v ? 2 : 0, h)}" rx="1" fill="var(--accent)" stroke="none"><title>${cg}th Congress: ${fmt(v)} bill${v === 1 ? '' : 's'}</title></rect>`
        + `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="var(--ink-2)" stroke="none">${cg}</text>`;
    }).join('');
    return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;max-width:340px;display:block;margin:8px 0" role="img" aria-label="House bills citing this clause by Congress">`
      + `<text x="${padL - 4}" y="${padT + 9}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">${fmt(maxV)}</text>`
      + `<text x="${padL - 4}" y="${padT + ih}" text-anchor="end" font-size="11" fill="var(--ink-2)" stroke="none">0</text>`
      + `<line x1="${padL}" y1="${padT + ih}" x2="${W - padR}" y2="${padT + ih}" stroke="var(--line)" stroke-width="1"/>${bars}</svg>`;
  }

  function loadShard(id) {
    return new Promise((resolve, reject) => {
      window.AUTH_STMT_C = window.AUTH_STMT_C || {};
      if (window.AUTH_STMT_C[id]) return resolve(window.AUTH_STMT_C[id]);
      const s = document.createElement('script');
      s.src = `data/auth-stmt/${encodeURIComponent(id)}.js?v=${window.LC_VER || ''}`;
      s.onload = () => resolve(window.AUTH_STMT_C[id] || null);
      s.onerror = () => reject(new Error('no shard'));
      document.head.appendChild(s);
    });
  }

  function mount(id) {
    return loadData('authority-statements', 'AUTH_STMTS').then(D => {
      const panel = document.getElementById('ac-panel');
      const info = (D.c || {})[id];
      if (!panel || !info || !info.n || open() !== id || panel.querySelector('#acs-congress')) return;
      const html = `<section class="ac-sec" id="acs-congress"><h4>Cited by Congress <small>${fmt(info.n)} House bill${info.n === 1 ? '' : 's'}${info.e ? ` · ${fmt(info.e)} enacted law${info.e === 1 ? '' : 's'}` : ''}</small></h4>
        <p class="ac-intro">Since 2011, House bills carry a constitutional authority statement naming the clause(s) the sponsor relies on.</p>
        ${info.by && info.by.length > 1 ? '<div class="m">Bills by Congress</div>' : ''}${byCongressChart(info.by)}
        <div id="acs-congress-laws"></div>
        <p class="attrib">Source: <a href="${esc(D.src)}" target="_blank" rel="noopener">GovInfo BILLSTATUS bulk XML ↗</a> (${D.congresses[0]}th–${D.congresses[D.congresses.length - 1]}th Congresses, ${fmt(D.totals.withStmt)} statements), public domain. Counts statements that name this clause by number; many bills name only Article I, Section 8, and are not counted.</p></section>`;
      const before = panel.querySelector('#acs-founding, #acs-statutes, #acs-usc');
      if (before) before.insertAdjacentHTML('beforebegin', html); else panel.insertAdjacentHTML('beforeend', html);
      const nav = panel.querySelector('.ac-nav');
      if (nav) {
        const a = document.createElement('a'); a.href = '#'; a.dataset.sec = 'congress'; a.textContent = 'Cited by Congress';
        const at = before && nav.querySelector(`[data-sec="${before.id.slice(4)}"]`);
        nav.insertBefore(a, at || null);
        a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-congress')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      }
      if (info.e) {
        loadShard(id).then(sh => {
          const box = document.getElementById('acs-congress-laws');
          if (!box || !sh || !sh.laws || !sh.laws.length || open() !== id) return;
          const items = sh.laws.slice(0, 12).map(([cg, bill, pl, dt, title]) =>
            `<li><strong>${esc(pl)}</strong> (${billLink(cg, bill)}, ${cg}th Cong.)${dt ? ` · ${esc(fmtDate(dt))}` : ''}<div class="m">${esc(title)}</div></li>`
          ).join('');
          const more = sh.laws.length > 12 ? sh.laws.slice(12).map(([cg, bill, pl, dt, title]) =>
            `<li><strong>${esc(pl)}</strong> (${billLink(cg, bill)}, ${cg}th Cong.)${dt ? ` · ${esc(fmtDate(dt))}` : ''}<div class="m">${esc(title)}</div></li>`
          ).join('') : '';
          box.innerHTML = `<h5 style="margin:12px 0 4px">Enacted laws citing this clause <small>${fmt(sh.total)}${sh.total > sh.laws.length ? ` (showing ${sh.laws.length} most recent)` : ''}</small></h5>
            <ul class="mini-list">${items}</ul>
            ${more ? `<details style="margin-top:6px"><summary style="cursor:pointer;font-size:.92rem">More enacted laws (${sh.laws.length - 12})</summary><ul class="mini-list" style="margin-top:6px">${more}</ul></details>` : ''}`;
        }).catch(() => {});
      }
    }).catch(() => { /* optional section */ });
  }

  window.LexAuthorityStatements = { mount };
})();
