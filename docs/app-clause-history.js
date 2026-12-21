/* Annotated Constitution > clause panel > Drafting history:
   - Articles I–VII: how the clause took shape at the 1787 Convention (Madison's notes + Farrand's Records).
   - Amendments I–X (Bill of Rights): state ratifying convention proposals (Elliot's Debates), Madison's June 8, 1789
     proposals and House debates (Annals of Congress, Vol. 1), House-passed 17 articles, Senate changes and conference
     report (Journal of the First Session of the Senate, 1789), and the ratified text (Dec. 15, 1791).
   Every quotation is checked word for word by scripts/build_clause_history.py -> data/clause-history.js.
   One-line notes are AI-written and labelled AI. Loaded by renderConstitution in app.js when a clause panel opens. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, loadData } = C;
  const MON = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'June', 'July', 'Aug', 'Sept', 'Oct', 'Nov', 'Dec'];
  const FLOOR = { motion: 1, debate: 1, vote: 1 };
  let css = false;

  const day = (d, withYear) => { const [y, m, x] = d.split('-'); return `${MON[+m]} ${+x}${withYear ? ', ' + y : ''}`; };
  const yearOf = d => d.slice(0, 4);
  const open = () => { const q = (location.hash.split('?')[1] || ''); return new URLSearchParams(q).get('c') || ''; };

  function step(r, multiYear) {
    const links = [];
    const sr = r.src || 'madison';
    if (sr === 'madison') {
      links.push(`<a href="#/library/book/madison/${r.n}?p=${r.p}">Madison’s notes</a>`);
      if (r.f) links.push(`<a href="#/library/book/farrand-1-2/${r.f}">Farrand’s Records, ${day(r.d, false)}</a>`);
    } else if (sr === 'elliot') {
      links.push(`<a href="#/library/book/elliot-debates/${r.n}?p=${r.p}">Elliot’s Debates</a>`);
    } else if (sr === 'annals') {
      links.push(`<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.loc || 'Annals of Congress')} ↗</a>`);
    } else if (sr === 'senate') {
      links.push(`<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.loc || 'Senate Journal (1789)')} ↗</a>`);
    } else if (sr === 'globe38' || sr === 'globe39' || sr === 'globe40') {
      links.push(`<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.loc || 'Congressional Globe')} ↗</a>`);
    } else if (sr === 'cooley') {
      if (r.n) links.push(`<a href="#/library/book/cooley-limitations-1868/${r.n}">Cooley (1868) in library</a>`);
      links.push(`<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.loc || 'Internet Archive')} ↗</a>`);
    } else if (sr === 'pomeroy') {
      if (r.n) links.push(`<a href="#/library/book/pomeroy-constitutional-1868/${r.n}">Pomeroy (1868) in library</a>`);
      links.push(`<a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.loc || 'Internet Archive')} ↗</a>`);
    } else if (sr === 'final' || sr === 'final13' || sr === 'final14' || sr === 'final15') {
      links.push(`<a href="${esc(r.url)}" target="_blank" rel="noopener">National Archives ↗</a>`);
    }
    return `<li class="ch-step ch-${esc(r.k)}"><div class="ch-when"><time datetime="${esc(r.d)}">${day(r.d, multiYear)}</time><span>${esc(r.s)}</span></div>
      <blockquote class="ch-q">“${esc(r.q)}”</blockquote>
      ${r.note ? `<p class="ch-note"><span class="ch-ai" title="Written by an AI model from the quoted passage; may contain errors">AI</span> ${esc(r.note)}</p>` : ''}
      <div class="ch-links">${links.join('<span aria-hidden="true"> · </span>')}</div></li>`;
  }

  // Drafts and committee reports stand alone; a day's floor motions, debate and votes fold under one line when there are several
  function timeline(rows, multiYear) {
    const out = [];
    for (let i = 0; i < rows.length;) {
      const r = rows[i];
      if (!FLOOR[r.k]) { out.push(step(r, multiYear)); i++; continue; }
      let j = i; while (j < rows.length && FLOOR[rows[j].k] && rows[j].d === r.d) j++;
      const g = rows.slice(i, j);
      out.push(g.length === 1 ? step(r, multiYear) : `<li class="ch-day"><details><summary><time datetime="${esc(r.d)}">${day(r.d, multiYear)}</time> Floor debate <small>${g.length} entries: ${[...new Set(g.map(x => x.s.toLowerCase()))].join(', ')}</small></summary><ol class="ch-tl ch-sub">${g.map(x => step(x, multiYear)).join('')}</ol></details></li>`);
      i = j;
    }
    return out.join('');
  }

  function attrib(src, rows) {
    const used = new Set(rows.map(r => r.src || 'madison'));
    if (used.has('madison') && rows.some(r => r.f)) used.add('farrand');
    const cite = k => {
      const s = src[k];
      if (!s) return '';
      return `${esc(s.t)} (${esc(s.ed)}; <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.via)}</a>)`;
    };
    const parts = ['madison', 'farrand', 'elliot', 'annals', 'senate', 'final', 'globe38', 'globe39', 'globe40', 'cooley', 'pomeroy', 'final13', 'final14', 'final15'].filter(k => used.has(k) && src[k]).map(cite);
    const join = parts.length > 1 ? parts.slice(0, -1).join(', ') + ' and ' + parts[parts.length - 1] : (parts[0] || '');
    const borNote = used.has('senate') || used.has('annals') || used.has('elliot')
      ? ' Historical scan OCR retains occasional printer quirks; the 1789 Senate Journal long s (printed as f) is restored for readability and verified character for character against the scan.'
      : (used.has('globe38') || used.has('globe39') || used.has('globe40') || used.has('cooley') || used.has('pomeroy'))
        ? ' Historical scan OCR retains occasional printer quirks and is verified closely against the downloaded archive.org scans.'
        : " with Madison’s own spelling and abbreviations.";
    return `<p class="attrib">From ${join}, all public domain. Every quotation is checked word for word against its source${borNote} Long passages are shortened at the end (…). Notes marked AI are AI-generated summaries and may contain errors.</p>`;
  }

  function section(H, rows) {
    const y0 = yearOf(rows[0].d), y1 = yearOf(rows[rows.length - 1].d);
    const multiYear = y0 !== y1;
    const isRecon = rows.some(r => r.src && /^(globe|cooley|pomeroy|final1[345])/.test(r.src));
    const has1868 = rows.some(r => /^(cooley|pomeroy)$/.test(r.src || ''));
    const isBor = !isRecon && rows.some(r => r.src && r.src !== 'madison');
    const span = multiYear ? `${day(rows[0].d, true)} to ${day(rows[rows.length - 1].d, true)}` : `${day(rows[0].d, false)} to ${day(rows[rows.length - 1].d, false)}, ${y0}`;
    const intro = isRecon
      ? `How this provision took shape in Congress, in the words of the Congressional Globe, through ratification${has1868 ? ', with commentary from 1868' : ''}.`
      : isBor
        ? 'How this provision took shape from state ratifying convention proposals through the First Congress (1789) to ratification in 1791.'
        : 'How this clause took shape at the Constitutional Convention, from the first proposals through committee drafts and votes to the signed text, in the words of Madison’s notes.';
    return `<section class="ac-sec" id="acs-drafting"><h4>${has1868 ? 'Drafting history &amp; 1868 commentary' : 'Drafting history'} <small>${rows.length} steps, ${span}</small></h4>
      <p class="ac-intro">${intro}</p>
      <ol class="ch-tl">${timeline(rows, multiYear)}</ol>
      ${attrib(H.src, rows)}</section>`;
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
