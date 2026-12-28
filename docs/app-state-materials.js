/* Reviewed state rule sets and constitutional opinions. See PLANS/state-materials.md. */
(function () {

  /* Rules taken from PDFs keep the PDF's line breaks ("... these rules require the\ndefendant ..."). Join a line to the
     next when it runs (nearly) the full measure and the next line doesn't start a new rule, subdivision or note; texts
     whose lines are already paragraphs (West Virginia's HTML) only lose mid-sentence breaks and lone "(a)" labels. */
  const MARK = /^(•\s|\(?[a-z0-9]{1,4}\)\s|\d+(\.\d+)+[A-Za-z]?\b|Subd(ivision|\.)\s|Rule \d|RULE\s|Comment|Advisory|Committee|Note\b|NOTE|\((Amended|Added|Adopted|Renumbered|Repealed|Effective)\b|Section \d|§|[A-Z][A-Z ,.'’-]{6,}$)/;
  function reflow(text) {
    const L = String(text || '').split('\n');
    const lens = L.map(l => l.trim().length).filter(n => n).sort((x, y) => x - y);
    if (lens.length < 2) return text;
    const ref = lens[Math.floor(lens.length * 0.9)];
    const wrapped = ref <= 120 && ref >= 40;   // hard-wrapped PDF text
    const out = [];
    let last = '';   // the previous line as it stood in the PDF
    for (const raw of L) {
      const l = raw.trim(), prev = out.length ? out[out.length - 1] : null;
      const full = wrapped && prev && last.length >= ref * 0.75 && !(/[.:;]$/.test(last) && last.length < ref * 0.9);
      const midSentence = prev && /[a-z,]$/.test(last) && /^[a-z]/.test(l);   // "...the practice and" / "procedure in all courts"
      const label = prev && /^\(?[a-z0-9]{1,4}\)$/.test(last);   // "(a)" alone on its line
      if (l && (label || ((full || midSentence) && !MARK.test(l)))) out[out.length - 1] = /\w-$/.test(prev) ? prev + l : prev + ' ' + l;
      else out.push(l);
      last = l;
    }
    return out.join('\n');
  }
  const { app, esc, fmt } = window.LexCore;
  const labels = { civil: 'Civil procedure', criminal: 'Criminal procedure', appellate: 'Appellate procedure',
    evidence: 'Evidence', ag: 'Attorney general opinions' };
  const external = (state, counts) => [
    counts.rules && [counts.rules, ({sd:'Rule hearings',pa:'Rules committees',ky:'Local rules',co:'Rule changes',la:'District rules',ms:'Appellate rules (PDF)'})[state] || 'Court rules'],
    counts.opinions && [counts.opinions, ({ut:'AG archive inventory',in:'AG opinions guide',ma:'AG reports'})[state] || 'AG opinions']
  ].filter(Boolean).map(([url, title]) => `<a class="tag" href="${esc(url)}" target="_blank" rel="noopener">${title} ↗</a>`).join(' ');

  function directory(index, states) {
    const rows = Object.keys(index).sort((a,b) => states[a].localeCompare(states[b]));
    const local = rows.filter(s => Object.keys(labels).some(k => index[s][k]));
    app.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/code">Statutes</a> / <a href="#/code/states">State codes</a></div>
      <h1>State court rules and attorney general opinions</h1>
      <p>Read selected editions and constitutional opinions here. Official sources below cover additional states and updates.</p>${window.LexCore?.codeTabs ? LexCore.codeTabs() : ''}</div>
      <section class="section code-home"><h2>Available in the reader</h2>
      ${local.map(s => `<h3>${esc(states[s])}</h3><div class="code-titles">${cards(s,index[s])}</div>`).join('')}
      <h2>Official sources</h2><div class="code-titles">${rows.map(s => `<div class="code-title"><b>${s.toUpperCase()}</b><span>${esc(states[s])}</span><div class="tags">${external(s,index[s])}</div></div>`).join('')}</div></section>`;
  }
  function cards(state, counts) {
    return Object.keys(labels).filter(k => counts[k]).map(k =>
      `<a class="code-title" href="#/code/materials/${state}/${k}"><b>${state.toUpperCase()}</b><span>${labels[k]}</span><em>${fmt(counts[k])}</em></a>`).join('');
  }
  function mount(form, state, counts) {
    form.insertAdjacentHTML('afterend',
      `<h2><a href="#/code/materials">State court rules and opinions</a></h2><div class="code-titles">${cards(state,counts)}</div>
       <div class="tags" style="margin:12px 0">${external(state,counts)}</div><h2>State code</h2>`);
  }

  async function view(seg, index, states, script, parseCite, route) {
    const [, , state, kind, key] = seg;
    if (route !== location.hash) return;
    if (!state) return directory(index, states);
    if (!Object.hasOwn(labels, kind) || !Object.hasOwn(index, state) || !Object.hasOwn(index[state], kind) || seg.length > 5)
      throw new Error('Collection unavailable.');
    const docs = await script(window.lcUrl(`data/state-materials/${state}-${kind}.js`),
      () => window['STATE_DOCS_' + state + '_' + kind]);
    if (route !== location.hash) return;
    const base = '#/code/materials/' + state + '/' + kind;
    const title = labels[kind];
    const crumb = `<a href="#/code/materials">Rules and opinions</a> / <a href="#/code/${state}">${esc(states[state])}</a>`;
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
          return `<li><a href="${base}/${id}"><b>${esc(d.number)}</b> <span>${esc(d.title)}</span></a><em>${d.date === d.reviewed ? 'read ' : ''}${d.date}</em></li>`;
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
      <p class="publine">${kind === 'ag' ? 'Issued' : /snapshot/i.test(d.credit) ? 'Snapshot' : d.date === d.reviewed ? 'Text read' : 'Edition'} ${d.date} · <a href="${esc(d.url)}" rel="noopener" target="_blank">${esc(d.credit)} ↗</a></p>
      <div id="code-pane"><div class="usc-text" style="white-space:pre-wrap">${esc(reflow(d.text))}</div></div>
      ${links ? '<h2>Linked citations</h2><div class="code-case">' + links + '</div>' : ''}
      <p class="attrib">Check the official source for updates. <a href="${esc(d.terms)}">Source or reuse guidance</a> reviewed ${d.reviewed}.</p>
      <div class="code-pn">${adjacent(pos - 1, 'Previous')}${adjacent(pos + 1, 'Next')}</div></div></div>`;
  }
  window.LexStateMaterials = { mount, view };
})();
