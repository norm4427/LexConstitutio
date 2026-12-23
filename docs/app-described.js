/* "How later courts describe it" on a decision's Overview: the one-line descriptions later opinions give when they cite it ("holding
   that ..."), alike ones together, each with the decisions that say so. Data: site-data/described/ (scripts/build_parentheticals.py). */
(function () {
  'use strict';
  const C = window.LexCore, esc = C.esc, SHOWN = 4;
  const shard = id => { let h = 0; for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 65521; return h % 512; };   // shard() there

  // a decision that says so: the site's page when it has one, else CourtListener's
  function source([court, year, name, cite, to]) {
    const parts = String(to).split('/'), own = parts.length > 1;
    const href = !own ? `https://www.courtlistener.com/opinion/${encodeURIComponent(to)}/x/` : parts.length === 3 && /^ca|^cafc/.test(to) ? `#/circuit/${to}` : parts[0] === 'o' ? `#/appeals/${parts[1]}` : `#/case/${to}`;   // o/: a decision the site only describes (app-older.js)
    const when = [court === 'U.S.' || /U\.S\./.test(cite) ? '' : court, year || ''].filter(Boolean).join(' ');
    return `<a href="${esc(href)}"${own ? '' : ' target="_blank" rel="noopener"'}><i>${esc(name || 'A decision')}</i>${cite ? `, ${esc(cite)}` : ''}${when ? ` (${esc(when)})` : ''}${own ? '' : ' ↗'}</a>`;
  }

  function item([text, n, from], i) {
    const more = n - from.length;
    return `<li${i >= SHOWN ? ' hidden' : ''}><p>${esc(text)}</p>
      <div class="m">${source(from[0])}${n > 1 ? ` <details><summary>and ${C.fmt(n - 1)} more</summary>${from.slice(1).map(source).join('; ')}${more > 0 ? `; ${C.fmt(more)} other${more === 1 ? '' : 's'}` : ''}</details>` : ''}</div></li>`;
  }

  function mount(el, id, folder) {
    if (!el) return Promise.resolve();
    const n = shard(id), V = folder === 'described' ? 'DESCRIBED' : 'DESCRIBED_CIR';
    return C.loadScriptOnce(C.bulkUrl(`${folder}/${n}.js`)).then(() => {
      const r = ((window[V] || {})[n] || {})[id];
      if (!r || !r[1].length || !el.isConnected) return;
      el.className = 'described';
      el.innerHTML = `<h2>How later courts describe it</h2>
        <ul>${r[1].map(item).join('')}</ul>
        ${r[1].length > SHOWN ? `<button type="button" class="btn btn-ghost btn-sm">Show all ${r[1].length}</button>` : ''}
        <p class="muted-line">What later opinions say in parentheses when they cite this decision, the most repeated first. These are the later courts’ words, not a statement of current law. Opinions collected by <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a>.</p>`;
      const b = el.querySelector('button');
      if (b) b.onclick = () => { el.querySelectorAll('li[hidden]').forEach(l => { l.hidden = false; }); b.remove(); };
      el.hidden = false;
    }).catch(() => {});
  }
  // the most repeated description of one decision, for the cards on case links (app-preview.js): [text, how many say so, who says so]
  function top(id, folder) {
    const n = shard(id), V = folder === 'described' ? 'DESCRIBED' : 'DESCRIBED_CIR';
    return C.loadScriptOnce(C.bulkUrl(`${folder}/${n}.js`)).then(() => {
      const r = ((window[V] || {})[n] || {})[id], d = r && r[1][0];
      if (!d) return null;
      const [court, year] = d[2][0];
      return [d[0], d[1], d[1] > 1 ? `${C.fmt(d[1])} decisions` : [court, year].filter(Boolean).join(' ')];
    }).catch(() => null);
  }
  window.LexDescribed = { mount, top, item };
})();
