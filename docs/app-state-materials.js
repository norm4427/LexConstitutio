/* Reviewed state rule sets and constitutional opinions. See PLANS/state-materials.md. */
(function () {
  const { app, esc, fmt } = window.LexCore;
  const labels = { civil: 'Civil procedure', criminal: 'Criminal procedure', appellate: 'Appellate procedure',
    evidence: 'Evidence', ag: 'Attorney general opinions' };
  function mount(form, state, counts) {
    const cards = Object.keys(labels).filter(k => counts[k]).map(k =>
      `<a class="code-title" href="#/code/materials/${state}/${k}"><span>${labels[k]}</span><em>${fmt(counts[k])}</em></a>`);
    if (cards.length) form.insertAdjacentHTML('afterend',
      `<h2>State court rules and opinions</h2><div class="code-titles">${cards.join('')}</div><h2>State code</h2>`);
  }

  async function view(seg, index, states, script, parseCite, route) {
    const [, , state, kind, key] = seg;
    if (!Object.hasOwn(index, state) || !Object.hasOwn(index[state], kind) || seg.length > 5)
      throw new Error('Collection unavailable.');
    const docs = await script(`data/state-materials/${state}-${kind}.js?v=${window.LC_VER}`,
      () => window['STATE_DOCS_' + state + '_' + kind]);
    if (route !== location.hash) return;
    const base = '#/code/materials/' + state + '/' + kind;
    const title = labels[kind];
    const crumb = `<a href="#/code/states">State codes</a> / <a href="#/code/${state}">${esc(states[state])}</a>`;
    const ids = Object.keys(docs).sort((a, b) => kind === 'ag'
      ? docs[b].date.localeCompare(docs[a].date)
      : docs[a].number.localeCompare(docs[b].number, 'en', { numeric: true }));
    if (!key) {
      app.innerHTML = `<section class="section code-body"><div class="crumbs">${crumb}</div>
        <h1>${esc(states[state])} · ${title}</h1><p>${fmt(ids.length)} entries in this collection. Check each official source for updates.</p>
        <input type="search" class="input" aria-label="Filter by number, heading or date" placeholder="Number, heading or date">
        <ul class="code-leaves"></ul></section>`;
      const input = app.querySelector('input');
      const render = () => {
        const query = input.value.trim().toLowerCase();
        app.querySelector('ul').innerHTML = ids.map(id => {
          const d = docs[id];
          if (![d.number, d.title, d.date].join(' ').toLowerCase().includes(query)) return '';
          return `<li><a href="${base}/${id}"><b>${esc(d.number)}</b> <span>${esc(d.title)}</span></a><em>${d.date}</em></li>`;
        }).join('') || '<li>No matches.</li>';
      };
      input.addEventListener('input', render);
      render();
      return;
    }
    if (!Object.hasOwn(docs, key)) throw new Error('Document unavailable.');
    const d = docs[key], pos = ids.indexOf(key);
    const adjacent = (i, label) => ids[i] ? `<a class="btn btn-ghost" href="${base}/${ids[i]}">${label} ${esc(docs[ids[i]].number)}</a>` : '<span></span>';
    const links = [...Object.entries(d.cites), ...d.statutes.map(label => [label, parseCite(label)])]
      .filter(([, url]) => url).map(([label, url]) => `<a class="tag" href="${esc(url)}">${esc(label)}</a>`).join(' ');
    app.innerHTML = `<div class="article code-sec"><div>
      <div class="crumbs">${crumb} / <a href="${base}">${title}</a></div>
      <h1><span class="code-cite">${esc(d.number)}</span> ${esc(d.title)}</h1>
      <p class="publine">${kind === 'ag' ? 'Issued' : 'Edition'} ${d.date} · <a href="${esc(d.url)}" rel="noopener" target="_blank">${esc(d.credit)} ↗</a></p>
      <div id="code-pane"><div class="usc-text" style="white-space:pre-wrap">${esc(d.text)}</div></div>
      ${links ? '<h2>Linked citations</h2><div class="code-case">' + links + '</div>' : ''}
      <p class="attrib">Check the official source for updates. <a href="${esc(d.terms)}">Reuse terms</a> reviewed ${d.reviewed}.</p>
      <div class="code-pn">${adjacent(pos - 1, 'Previous')}${adjacent(pos + 1, 'Next')}</div></div></div>`;
  }
  window.LexStateMaterials = { mount, view };
})();
