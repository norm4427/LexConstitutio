/* Statutes > U.S. Code > a section's "As enacted" tab: the words Congress first enacted, from the Statutes at Large, and a
   word-by-word comparison with today's text.
   Route: #/code/<title>/<section>?tab=enacted[&v=compare] (docs/app-code.js mounts it and adds the tab where there is one)
   Data: usc/enacted/<title>/<section>.js and usc/enacted/i<title>.js on the R2 mirror (scripts/build_enacted.py). */
(function () {
  const C = window.LexCore;
  const { esc, fmt, hashFor, fmtDate } = C;
  const base = () => window.USC_EN_BASE || 'https://statutes.lexconstitutio.com/usc/enacted/';
  const pend = {}, sets = {};
  function script(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    return pend[url] || (pend[url] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = url;
      s.onload = () => { const x = get(); if (x) res(x); else { delete pend[url]; rej(new Error('Empty data file')); } };
      s.onerror = () => { delete pend[url]; rej(new Error('missing')); };
      document.body.appendChild(s);
    }));
  }
  const fileKey = k => String(k).split('/').map(x => encodeURIComponent(x.replace(/~/g, '~~').replace(/:/g, '~3A').replace(/ /g, '_'))).join('/');   // as in app-usc-history.js
  const ver = () => `?v=${window.LC_VER || ''}`;
  const load = (t, k) => script(`${base()}${t}/${fileKey(k)}.js${ver()}`, () => (window.USC_EN || {})[`${t}/${k}`]);
  const has = (t, k) => script(`${base()}i${t}.js${ver()}`, () => (window.USC_EN_I || {})[t])
    .then(x => (sets[t] || (sets[t] = new Set(x.split(' ')))).has(k)).catch(() => false);

  // today's text in the same shape as an enacted one: [[level, text]]
  const plain = h => h.replace(/<[^>]+>/g, '').replace(/&nbsp;|&#160;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim();
  const today = s => ({ p: (s.b || []).map(b => [b[0], plain(b[2] || '')]).filter(p => p[1]) });
  // a heading printed in capitals, in sentence form
  const heading = h => { h = (h || '').replace(/[.\s—]+$/, ''); return h && h === h.toUpperCase() ? h[0] + h.slice(1).toLowerCase() : h; };

  function mount(pane, t, k, s, params, cite) {
    pane.innerHTML = '<p class="muted-line">Loading the enacted text…</p>';
    return Promise.all([load(t, k), C.loadScriptOnce('app-usc-history.js')]).then(([E]) => render(pane, t, k, s, params, cite, E))
      .catch(() => { pane.innerHTML = `<h2>As enacted</h2><p class="muted-line">The enacted text of ${esc(cite)} is not on file. The History &amp; notes tab links to each law that made or changed it.</p>`; });
  }
  function render(pane, t, k, s, params, cite, E) {
    const H = window.LexUSCHistory, cmp = params.get('v') === 'compare';
    const link = v => hashFor(`code/${t}/${k}`, { tab: 'enacted', v });
    const [vol, page] = E.s.split(' Stat. ');
    const gov = `https://www.govinfo.gov/link/statute/${vol}/${page.split('-')[0]}`;
    const same = (s.hist || []).length === 1 && !/\bamended\b/.test(s.src || '');
    const law = `<a href="#/act/${esc(E.law)}">${esc(E.l)}</a>${E.n ? `, § ${esc(E.n)}` : ''}, <a href="${esc(gov)}" target="_blank" rel="noopener">${esc(E.s)} ↗</a>${E.d ? ` (${esc(fmtDate(E.d))})` : ''}`;
    const h = heading(E.h);
    const d = cmp ? H._test.diffHtml(E, today(s)) : null;
    pane.innerHTML = `<h2>As enacted</h2>
      <p class="muted-line"><span>${E.a ? 'Added by' : 'Enacted by'} ${law}</span></p>
      <div class="seg" role="group" aria-label="View"><a class="${cmp ? '' : 'on'}" href="${link()}">Enacted text</a><a class="${cmp ? 'on' : ''}" href="${link('compare')}">Compare with today</a></div>
      ${cmp ? (d ? `<p class="muted-line ush-key"><del>Struck</del> ${fmt(d.nDel)} word${d.nDel === 1 ? '' : 's'} · <ins>Added</ins> ${fmt(d.nIns)} word${d.nIns === 1 ? '' : 's'} since enactment.${same ? ' No later law has amended this section; the Code’s editors made these changes.' : ''}</p><div class="usc-text ush-diff">${d.html}</div>`
        : '<p class="muted-line">This section is too long to compare here.</p>')
        : `<div class="usc-text ush-diff">${h ? `<p class="usc-b ush-h"><b>${E.n ? `§ ${esc(E.n)}. ` : ''}${esc(h)}</b></p>` : ''}${H.paras(E)}</div>`}
      <p class="attrib">Statutes at Large, GovInfo (U.S. Government Publishing Office). Public domain. Volumes before 2003 were digitized from print and can contain misprints; check the official page before quoting. The Code’s editors change some words, such as “this Act” to “this chapter”.</p>`;
  }
  window.LexUSCEnacted = { has, load, mount, _test: { today, heading, render, fileKey } };
})();
