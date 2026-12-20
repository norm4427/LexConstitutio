/* Annotated Constitution > clause panel > "Connected": what else on the site turns on this clause, gathered through the
   clause crosswalk (data/clause-xwalk.js, scripts/build_clause_xwalk.py):
     - doctrines that rest on the clause (the doctrine pages' "The text" picks, with hand-checked additions)
     - Originalist's Corner topics
     - circuit splits whose question or sides name the clause (data/split-links.js, scripts/build_split_links.py)
     - cases pending at the Supreme Court on those doctrines (data/pending.js)
     - early federal laws sorted under the clause in the historical analogue finder (data/analogues.js)
   Loaded by renderConstitution in app.js when a clause panel opens; adds a section and a nav link after the scholarship
   (brainstorm idea 9; PLANS/duet-clause-hubs.md). Every part is optional: a part with nothing behind it is left out. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, fmt, hashFor, loadData, fmtDate } = C;
  const open = () => new URLSearchParams(location.hash.split('?')[1] || '').get('c') || '';
  const PSTAGE = { argued: 'Argued', granted: 'Review granted', petition: 'Petition filed' };

  function body(id, X, DI, L, P, A) {
    const r = X.c[id];
    if (!r) return '';
    const [key, , , dids, topics] = r;
    const dname = new Map((DI ? DI.d : []).map(d => [d[0], d[1]]));
    const parts = [];
    // doctrines: main doctrines first, narrower ones after their parent (as listed in the crosswalk)
    const ds = dids.filter(d => dname.has(d));
    if (ds.length) parts.push(`<h5>Doctrines</h5><div class="tags ach-tags">${ds.map(d => `<a class="tag" href="#/doctrines/${esc(d)}">${esc(dname.get(d))}</a>`).join('')}</div>`);
    if (topics.length) parts.push(`<h5>Originalist's Corner</h5><div class="tags ach-tags">${topics.map(t => `<a class="tag corner-tag" href="#/corner/${esc(t)}">${esc((C.CORNER_NAMES || {})[t] || t)}</a>`).join('')}</div>`);
    // circuit splits: tagged with this clause, or with its constitution key when the key holds only this clause
    const only = (X.u[key] || []).length === 1;
    const sp = L ? Object.entries(L.s).filter(([, x]) => x[0].includes(id) || (only && x[0].includes(key)))
      .sort((a, b) => a[1][5] - b[1][5] || String(b[1][4]).localeCompare(String(a[1][4]))) : [];
    if (sp.length) {
      const open = sp.filter(([, x]) => !x[5]).length;
      parts.push(`<h5>Circuit splits <small>${fmt(sp.length)}${open < sp.length ? `, ${fmt(open)} unresolved` : ''}</small></h5>
        <ul class="mini-list">${sp.slice(0, 5).map(([sid, x]) => `<li><a class="t" href="#/split/${esc(sid)}">${esc(x[2])}</a><div class="m">${x[5] ? 'Resolved by the Supreme Court' : 'Unresolved'} · circuits split ${esc(x[3])}${x[4] ? ' · latest ' + esc(x[4]) : ''}</div></li>`).join('')}</ul>
        ${sp.length > 5 ? `<a class="link-arrow" href="${hashFor('splits', { cl: id })}">All ${fmt(sp.length)} splits →</a>` : ''}`);
    }
    // pending at the Supreme Court on the clause's doctrines (one row per docket)
    const seen = new Set(), pend = [];
    for (const d of ds) for (const p of ((P && P.d) || {})[d] || []) if (!seen.has(p[0])) { seen.add(p[0]); pend.push([p, d]); }
    if (pend.length) {
      pend.sort((a, b) => ({ argued: 0, granted: 1 }[a[0][2]] ?? 2) - ({ argued: 0, granted: 1 }[b[0][2]] ?? 2) || String(b[0][3]).localeCompare(String(a[0][3])));
      parts.push(`<h5>Pending at the Supreme Court <small>${fmt(pend.length)}</small></h5>
        <ul class="mini-list">${pend.slice(0, 5).map(([p, d]) => `<li><a class="t" href="${esc(p[5])}"${/^https?:/.test(p[5]) ? ' target="_blank" rel="noopener"' : ''}>${esc(p[1])}</a><div class="m">No. ${esc(p[0])} · ${esc(PSTAGE[p[2]] || p[2])} ${esc(fmtDate(p[3]))} · ${esc(dname.get(d))}</div></li>`).join('')}</ul>`);
    }
    const an = A ? A.subjects.filter(s => (s.cl || []).some(c => c[0] === id)) : [];
    if (an.length) parts.push(`<h5>Early federal laws</h5><ul class="mini-list">${an.map(s => `<li><a class="t" href="${hashFor('analogues', { s: s.id })}">${esc(s.name)}</a><div class="m">${fmt(s.n)} acts of the first Congresses</div></li>`).join('')}</ul>`);
    if (!parts.length) return '';
    return `<section class="ac-sec ach" id="acs-connected"><h4>Connected</h4>
      <p class="ac-intro">Doctrines, circuit splits, pending cases and early laws on this site that turn on this clause.</p>
      ${parts.join('')}
      <p class="attrib">Doctrines: the clauses each doctrine page names under "The text". Circuit splits: found in the courts of appeals' published opinions (CourtListener) and listed when their question or a side names this clause; questions summarized by AI. Pending cases: supremecourt.gov dockets matched to the doctrines by AI. Early laws: the historical analogue finder's subjects for this clause.</p></section>`;
  }

  function mount(id) {
    const opt = (n, g) => loadData(n, g).catch(() => null);
    return Promise.all([loadData('clause-xwalk', 'CLAUSE_XWALK'), opt('doctrines-index', 'DOCTRINES_INDEX'), opt('split-links', 'SPLIT_LINKS'),
      opt('pending', 'PENDING'), opt('analogues', 'ANALOGUES')]).then(([X, DI, L, P, A]) => {
      const panel = document.getElementById('ac-panel');
      if (!panel || open() !== id || panel.querySelector('#acs-connected')) return;
      const html = body(id, X, DI, L, P, A);
      if (!html) return;
      // after the scholarship (or the cases), before the drafting history and founding-era material
      const before = panel.querySelector('#acs-drafting, #acs-founding, #acs-statutes, #acs-usc');
      if (before) before.insertAdjacentHTML('beforebegin', html); else panel.insertAdjacentHTML('beforeend', html);
      const nav = panel.querySelector('.ac-nav');
      if (nav) {
        const a = document.createElement('a'); a.href = '#'; a.dataset.sec = 'connected'; a.textContent = 'Connected';
        nav.insertBefore(a, (before && nav.querySelector(`[data-sec="${before.id.slice(4)}"]`)) || null);
        a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-connected')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      }
    }).catch(() => { /* the panel works without this section */ });
  }

  window.LexClauseHub = { mount, body };
})();
