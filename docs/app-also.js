/* "Also see": links from one subject to the site's pages on the same subject under its other lists of topics (doctrines, guide
   topics, Originalist's Corner, legal tests, the Supreme Court Database's issues, article topics, 50-state surveys).
   Loaded by LexCore.mountAlso when a page holds an element with data-also="kind:id". Data: data/subject-links.js
   (scripts/build_subject_links.py). An element whose subject has no match is left empty. */
(function () {
  'use strict';
  const C = window.LexCore, { esc } = C;
  const SHOW = 5;
  const link = ([, href, label]) => `<a href="${esc(href)}">${esc(label)}</a>`;
  function html(D, key) {
    const rows = D.d[key] || [];
    const lines = Object.entries(D.n).map(([k, h]) => {
      const L = rows.filter(r => r[0] === k);
      if (!L.length) return '';
      const more = L.slice(SHOW);
      return `<div class="also-k"><dt>${esc(h)}</dt><dd>${L.slice(0, SHOW).map(link).join('')}${more.length ? `<details><summary>${more.length} more</summary>${more.map(link).join('')}</details>` : ''}</dd></div>`;
    }).join('');
    return lines ? `<aside class="also" aria-label="Also see"><h2 class="also-h" title="Pages on the same subject elsewhere on the site, matched by AI">Also see</h2><dl>${lines}</dl></aside>` : '';
  }
  function fill(root) {
    const els = [...root.querySelectorAll('[data-also]')].map(el => { const k = el.dataset.also; el.removeAttribute('data-also'); return [el, k]; });
    if (!els.length) return;
    C.loadData('subject-links', 'SUBJECT_LINKS').then(D => { if (D) els.forEach(([el, k]) => { el.innerHTML = html(D, k); }); }).catch(() => {});
  }
  window.LexAlso = { fill, html };
})();
