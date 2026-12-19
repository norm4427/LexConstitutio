/* Annotated Constitution > clause panel > Drafting history: how the clause took shape at the 1787 Convention, from the
   first plans through committee drafts, floor motions and votes to the signed text. Each step quotes Madison's notes
   as the site's library holds them (checked word for word by scripts/build_clause_history.py -> data/clause-history.js)
   and links the paragraph there and the same day in Farrand's Records. One-line notes are AI-written and labelled so.
   Loaded by renderConstitution in app.js when a clause panel opens; adds a section and a nav link to the panel. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, loadData } = C;
  const MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'June', 'July', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec'];
  const FLOOR = { motion: 1, debate: 1, vote: 1 };
  let css = false;

  const day = d => { const [, m, x] = d.split('-'); return `${MON[+m]} ${+x}`; };
  const open = () => { const q = (location.hash.split('?')[1] || ''); return new URLSearchParams(q).get('c') || ''; };

  function step(r) {
    const links = [`<a href="#/library/book/madison/${r.n}?p=${r.p}">Madison’s notes</a>`];
    if (r.f) links.push(`<a href="#/library/book/farrand-1-2/${r.f}">Farrand’s Records, ${day(r.d)}</a>`);
    return `<li class="ch-step ch-${esc(r.k)}"><div class="ch-when"><time datetime="${esc(r.d)}">${day(r.d)}</time><span>${esc(r.s)}</span></div>
      <blockquote class="ch-q">“${esc(r.q)}”</blockquote>
      ${r.note ? `<p class="ch-note"><span class="ch-ai" title="Written by an AI model from the quoted passage; may contain errors">AI</span> ${esc(r.note)}</p>` : ''}
      <div class="ch-links">${links.join('<span aria-hidden="true"> · </span>')}</div></li>`;
  }

  // Drafts and committee reports stand alone; a day's floor motions, debate and votes fold under one line when there are several
  function timeline(rows) {
    const out = [];
    for (let i = 0; i < rows.length;) {
      const r = rows[i];
      if (!FLOOR[r.k]) { out.push(step(r)); i++; continue; }
      let j = i; while (j < rows.length && FLOOR[rows[j].k] && rows[j].d === r.d) j++;
      const g = rows.slice(i, j);
      out.push(g.length === 1 ? step(r) : `<li class="ch-day"><details><summary><time datetime="${esc(r.d)}">${day(r.d)}</time> Floor debate <small>${g.length} entries: ${[...new Set(g.map(x => x.s.toLowerCase()))].join(', ')}</small></summary><ol class="ch-tl ch-sub">${g.map(step).join('')}</ol></details></li>`);
      i = j;
    }
    return out.join('');
  }

  function section(H, rows) {
    const src = H.src;
    return `<section class="ac-sec" id="acs-drafting"><h4>Drafting history <small>${rows.length} steps, ${day(rows[0].d)} to ${day(rows[rows.length - 1].d)}, 1787</small></h4>
      <p class="ac-intro">How this clause took shape at the Constitutional Convention, from the first proposals through committee drafts and votes to the signed text, in the words of Madison’s notes.</p>
      <ol class="ch-tl">${timeline(rows)}</ol>
      <p class="attrib">From ${esc(src.madison.t)} (${esc(src.madison.ed)}; <a href="${esc(src.madison.url)}" target="_blank" rel="noopener">${esc(src.madison.via)}</a>) and ${esc(src.farrand.t)} (${esc(src.farrand.ed)}; <a href="${esc(src.farrand.url)}" target="_blank" rel="noopener">${esc(src.farrand.via)}</a>), both public domain. Every quotation is checked word for word against the library’s text, with Madison’s own spelling and abbreviations; long passages are shortened at the end (…). Notes marked AI are AI-generated summaries and may contain errors.</p></section>`;
  }

  function mount(id) {
    if (!css) { css = true; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = `styles-clause-history.css?v=${window.LC_VER || ''}`; document.head.appendChild(l); }
    return loadData('clause-history', 'CLAUSE_HISTORY').then(H => {
      const panel = document.getElementById('ac-panel');
      const rows = (H.c || {})[id];
      if (!panel || !rows || !rows.length || open() !== id || panel.querySelector('#acs-drafting')) return;
      const before = panel.querySelector('#acs-founding, #acs-statutes, #acs-usc');
      const html = section(H, rows);
      if (before) before.insertAdjacentHTML('beforebegin', html); else panel.insertAdjacentHTML('beforeend', html);
      const nav = panel.querySelector('.ac-nav');
      if (nav) {
        const a = document.createElement('a'); a.href = '#'; a.dataset.sec = 'drafting'; a.textContent = 'Drafting history';
        const at = before && nav.querySelector(`[data-sec="${before.id.slice(4)}"]`);
        nav.insertBefore(a, at || null);
        a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-drafting')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      }
    }).catch(() => { /* the panel works without this section */ });
  }

  window.LexClauseHistory = { mount, render: (H, id) => ((H.c || {})[id] || []).length ? section(H, H.c[id]) : '' };
})();
