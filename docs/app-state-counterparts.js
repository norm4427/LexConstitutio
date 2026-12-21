/* Annotated Constitution > clause panel > "State constitutions in 1791 & 1868":
   For Bill of Rights and Fourteenth Amendment Section 1 clauses, lists which states had a comparable
   guarantee in force in 1791 (out of 14) and in 1868 (out of 37), with a short excerpt and a link
   to the site's historical state constitution reader (#/historic/<id>).
   Matched automatically by keyword rules (scripts/build_state_counterparts.py) and labelled as such. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, loadData } = C;
  const open = () => new URLSearchParams(location.hash.split('?')[1] || '').get('c') || '';

  function loadShard(id) {
    return new Promise((resolve, reject) => {
      window.STATE_CP_C = window.STATE_CP_C || {};
      if (window.STATE_CP_C[id]) return resolve(window.STATE_CP_C[id]);
      const s = document.createElement('script');
      s.src = `data/state-cp/${encodeURIComponent(id)}.js?v=${window.LC_VER || ''}`;
      s.onload = () => resolve(window.STATE_CP_C[id] || null);
      s.onerror = () => reject(new Error('no shard'));
      document.head.appendChild(s);
    });
  }

  function renderYear(label, rows, total, none) {
    const miss = none && none.length ? `<p class="m" style="margin:4px 0 0">No match found in the scanned text: ${esc(none.join(', '))}.</p>` : '';
    if (!rows || !rows.length) {
      return `<p style="margin:6px 0;color:var(--ink-2)"><strong>${label}:</strong> no match found in the ${total} state constitutions.</p>`;
    }
    const items = rows.map(([, name, eid, edYr, loc, exc]) =>
      `<li><a class="t" href="#/historic/${esc(eid)}">${esc(name)} (${edYr})</a>${loc ? ` · <small>${esc(loc)}</small>` : ''}<div class="m">“${esc(exc)}”</div></li>`
    ).join('');
    return `<details style="margin:8px 0"><summary style="cursor:pointer;font-size:.95rem"><strong>${label}:</strong> found in ${rows.length} of ${total} states</summary>
      <ul class="mini-list" style="margin-top:6px">${items}</ul>${miss}</details>`;
  }

  function mount(id) {
    return loadData('state-counterparts', 'STATE_CP').then(D => {
      const panel = document.getElementById('ac-panel');
      const counts = (D.c || {})[id];
      if (!panel || !counts || open() !== id || panel.querySelector('#acs-statecp')) return;
      const [n91, t91, n68, t68] = counts;
      if (!n91 && !n68) return;
      const html = `<section class="ac-sec" id="acs-statecp"><h4>State constitutions in 1791 &amp; 1868 <small>found in ${n91} of ${t91} · ${n68} of ${t68}</small></h4>
        <p class="ac-intro">Comparable guarantees in the state constitutions in force when the Bill of Rights (1791) and the Fourteenth Amendment (1868) were ratified.</p>
        <div id="acs-statecp-body"></div>
        <p class="attrib">Matched by keyword in Thorpe’s <em>Federal and State Constitutions</em> (<a href="#/historic">Historical state constitutions</a>, public domain). The scans contain errors and some declarations of rights were printed separately, so the true counts may be higher; check the text before citing.</p></section>`;
      const before = panel.querySelector('#acs-founding, #acs-statutes, #acs-usc');
      if (before) before.insertAdjacentHTML('beforebegin', html); else panel.insertAdjacentHTML('beforeend', html);
      const nav = panel.querySelector('.ac-nav');
      if (nav) {
        const a = document.createElement('a'); a.href = '#'; a.dataset.sec = 'statecp'; a.textContent = '1791 & 1868 states';
        const at = before && nav.querySelector(`[data-sec="${before.id.slice(4)}"]`);
        nav.insertBefore(a, at || null);
        a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-statecp')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      }
      loadShard(id).then(sh => {
        const box = document.getElementById('acs-statecp-body');
        if (!box || !sh || open() !== id) return;
        box.innerHTML = renderYear('In 1791 (Bill of Rights)', sh['1791'], t91, sh.x1791)
          + renderYear('In 1868 (Fourteenth Amendment)', sh['1868'], t68, sh.x1868);
      }).catch(() => {});
    }).catch(() => { /* optional section */ });
  }

  window.LexStateCounterparts = { mount };
})();
