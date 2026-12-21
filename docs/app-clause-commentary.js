/* Annotated Constitution > clause panel > "Outside commentary":
   Verified external links to The Founders' Constitution (University of Chicago Press) and the
   National Constitution Center's Interactive Constitution essays. Link only; no external text reproduced.
   Built by scripts/build_clause_commentary.py -> docs/data/clause-commentary.js. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { esc, loadData } = C;
  const open = () => new URLSearchParams(location.hash.split('?')[1] || '').get('c') || '';

  function mount(id) {
    return loadData('clause-commentary', 'CLAUSE_COMMENTARY').then(D => {
      const panel = document.getElementById('ac-panel');
      const entry = (D.c || {})[id];
      if (!panel || !entry || open() !== id || panel.querySelector('#acs-commentary')) return;
      const items = [];
      for (const [url, lbl] of (entry.f || [])) {
        items.push(`<li><a class="t" href="${esc(url)}" target="_blank" rel="noopener">The Founders’ Constitution: ${esc(lbl)} ↗</a><div class="m">Primary-source anthology edited by Philip B. Kurland &amp; Ralph Lerner (University of Chicago Press).</div></li>`);
      }
      for (const [url, lbl] of (entry.n || [])) {
        items.push(`<li><a class="t" href="${esc(url)}" target="_blank" rel="noopener">Interactive Constitution: ${esc(lbl)} ↗</a><div class="m">Common interpretation &amp; scholarly essays (National Constitution Center).</div></li>`);
      }
      if (!items.length) return;
      const html = `<section class="ac-sec" id="acs-commentary"><h4>Outside commentary</h4>
        <ul class="mini-list">${items.join('')}</ul>
        <p class="attrib">Links only; each external site retains its own terms and copyrights. All links checked ${esc(D.built)}.</p></section>`;
      panel.insertAdjacentHTML('beforeend', html);
      const nav = panel.querySelector('.ac-nav');
      if (nav) {
        const a = document.createElement('a'); a.href = '#'; a.dataset.sec = 'commentary'; a.textContent = 'Commentary';
        nav.appendChild(a);
        a.addEventListener('click', e => { e.preventDefault(); document.getElementById('acs-commentary')?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
      }
    }).catch(() => { /* optional section */ });
  }

  window.LexClauseCommentary = { mount };
})();
