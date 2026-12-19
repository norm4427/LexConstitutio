/* Opinion revisions: a note at the top of the Opinion tab listing what the Court changed between its first slip opinion
   and the later print of the case (the preliminary print, the bound volume, or a revised slip opinion). Data:
   data/revisions-index.js (which cases have a comparison) and data/revisions/<id with / as _>.js, built by
   scripts/build_revisions.py from the Court's own PDFs (PLANS/duet-opinion-revisions.md). app-opinion.js loads this file
   when the index lists the case and calls LexRevisions.mount(reader, case, ctx). */
(function () {
  'use strict';
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const LATER = { pp: 'the preliminary print', bv: 'the bound volume', rs: 'the revised slip opinion' };
  const LATER_PDF = { pp: 'Preliminary print', bv: 'Bound volume', rs: 'Revised slip opinion' };
  const plural = (n, one, many) => `${n} ${n === 1 ? one : many}`;

  if (typeof document !== 'undefined' && !document.querySelector('link[data-rev-css]')) {
    const l = document.createElement('link');
    l.rel = 'stylesheet'; l.href = `styles-revisions.css?v=${window.LC_VER || ''}`; l.dataset.revCss = '1';
    document.head.appendChild(l);
  }

  function item(c, d) {
    // [kind, opinion, page, part ('b' text, 'f' footnotes), before, old, new, after]
    const [, , pg, part, before, oldT, newT, after] = c;
    const at = [pg && d.k !== 'rs' ? `p. ${pg}` : '', part === 'f' ? 'footnote' : ''].filter(Boolean).join(', ');
    const what = oldT && newT ? `<del>${esc(oldT)}</del> <ins>${esc(newT)}</ins>` : oldT ? `<del>${esc(oldT)}</del>` : `<ins>${esc(newT)}</ins>`;
    const label = oldT && newT ? 'Changed' : oldT ? 'Deleted' : 'Added';
    return `<li>${at ? `<span class="rev-at">${esc(at)}</span>` : ''}<span class="rev-what"><span class="rev-sr">${label}: </span>${before ? '…' + esc(before) + ' ' : ''}${what}${after ? ' ' + esc(after) + '…' : ''}</span></li>`;
  }

  function group(list, d) {
    const by = new Map();
    list.forEach(c => { if (!by.has(c[1])) by.set(c[1], []); by.get(c[1]).push(c); });
    return [...by.entries()].sort((a, b) => a[0] - b[0]).map(([oi, cs]) =>
      `<h4>${esc(d.ops[oi] || 'Opinion')}</h4><ol class="rev-list">${cs.map(c => item(c, d)).join('')}</ol>`).join('');
  }

  function html(d) {
    const W = d.ch.filter(c => c[0] === 'w'), P = d.ch.filter(c => c[0] === 'p');
    const nw = d.n.w, np = d.n.p, nr = d.n.r;
    const later = LATER[d.k] || 'the later print';
    const cite = /U\.S\./.test(d.cite || '') ? ` (${esc(d.cite)})` : '';
    const sum = nw ? `${plural(nw, 'change', 'changes')} in wording${np ? `, ${plural(np, 'in punctuation or capitals', 'in punctuation or capitals')}` : ''}`
      : np ? `No change in wording; ${plural(np, 'change', 'changes')} in punctuation or capitals` : 'No change in wording or punctuation';
    const more = nw > W.length ? `<p class="rev-more">${nw - W.length} more ${nw - W.length === 1 ? 'change is' : 'changes are'} not listed here; compare the PDFs.</p>` : '';
    return `<details class="rev-box">
      <summary><span class="rev-t">Changed since the slip opinion</span> <span class="rev-n">${esc(sum)}</span></summary>
      <div class="rev-body">
        <p class="rev-intro">What changed between the Court’s first slip opinion and ${esc(later)}${cite}, found by comparing the two PDFs word by word.
          Not listed: ${plural(nr, 'routine update', 'routine updates')} (page numbers filled in, “slip op.” pin cites replaced, line-end hyphens). The syllabus is not compared.
          <a href="${esc(d.slip)}" target="_blank" rel="noopener">Slip opinion (PDF)</a> · <a href="${esc(d.later)}" target="_blank" rel="noopener">${esc(LATER_PDF[d.k] || 'Later print')} (PDF)</a></p>
        ${W.length ? group(W, d) : '<p class="rev-none">No change in wording was found.</p>'}
        ${more}
        ${P.length ? `<details class="rev-minor"><summary>${plural(np, 'change', 'changes')} in punctuation or capitals${np > P.length ? ` (first ${P.length} shown)` : ''}</summary>${group(P, d)}</details>` : ''}
        <p class="rev-note">Found by a computer comparison of the two PDFs’ text, so a listed change can come from how a PDF’s text was read rather than from the Court. Check the PDFs before relying on one.</p>
      </div>
    </details>`;
  }

  window.LexRevisions = {
    html,
    mount(root, c, ctx) {
      if (!root || !root.isConnected || root.querySelector('.rev-wrap')) return Promise.resolve();
      const id = c.id, file = `data/revisions/${id.replace('/', '_')}.js`;
      return ctx.loadScriptOnce(file).then(() => {
        const d = (window.REVISIONS || {})[id];
        if (!d || !root.isConnected || root.querySelector('.rev-wrap')) return;
        const box = document.createElement('div');
        box.className = 'rev-wrap';
        const at = root.querySelector('.op-text');
        root.insertBefore(box, at || null);
        box.innerHTML = html(d);
      }).catch(() => {});
    }
  };
})();
