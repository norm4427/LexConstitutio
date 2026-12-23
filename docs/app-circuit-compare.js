/* #/circuits/compare?case=1968%2F21&a=ca2&b=ca9
   The reverse index keeps up to 40 decisions per precedent across all courts.
   Load only the two selected decisions and their reader files. */
(function () {
  const { app, esc, fmt, fmtDate, hashFor, courtSwitch, loadData, loadScriptOnce } = window.LexCore;
  const R2 = 'https://opinions.lexconstitutio.com/circuit/op/';
  const COURTS = {
    ca1: 'First', ca2: 'Second', ca3: 'Third', ca4: 'Fourth', ca5: 'Fifth', ca6: 'Sixth',
    ca7: 'Seventh', ca8: 'Eighth', ca9: 'Ninth', ca10: 'Tenth', ca11: 'Eleventh', cadc: 'D.C.', cafc: 'Federal'
  };
  const KINDS = { percuriam: 'Per curiam', plurality: 'Plurality', concurrence: 'Concurrence',
    part: 'Concurring in part, dissenting in part', dissent: 'Dissent' };
  const examples = [['1968/21', 'Tinker'], ['1965/759', 'Miranda'], ['1967/67', 'Terry'], ['1983/82-1554', 'Strickland']];
  const href = (id, pair = {}) => hashFor('circuits/compare', { case: id, ...pair });
  const cite = c => [c.cit, (c.dec || '').slice(0, 4) || c.y].filter(Boolean).join(' · ');
  const norm = s => s.toLowerCase().replace(/[.\u2019']/g, '').replace(/[^a-z0-9]+/g, ' ').replace(/\bu s\b/g, 'us').trim();
  const loading = '<p class="muted-line"><span class="spinner sm"></span> Loading…</p>';

  function byCourt(refs) {
    const groups = new Map();
    for (const [key, id] of refs) {
      const [court, year] = key.split('-');
      if (!Object.hasOwn(COURTS, court) || !/^\d{4}$/.test(year) || !/^[a-z0-9]+$/i.test(id)) continue;
      if (!groups.has(court)) groups.set(court, []);
      groups.get(court).push({ court, year, key, id: String(id) });
    }
    return groups;
  }

  // Keep exact text and reader paragraph numbers. Combined files can contain separate
  // opinions, so never describe an unmarked passage as the holding of the court.
  function passages(doc, c, path) {
    const found = [];
    const reporter = /^(\d+) (U\. ?S\.|S\. ?Ct\.) (\d+)$/.exec(c.cit || '');
    const full = reporter && new RegExp('\\b' + reporter[1] + '\\s+' +
      (reporter[2][0] === 'U' ? 'U\\.\\s*S\\.' : 'S\\.\\s*Ct\\.') + '\\s+' + reporter[3] + '\\b');
    doc.ops.forEach((op, oi) => op.p.forEach((p, pi) => {
      const text = p[0], link = p[4].find(x => x[2] === 'c' && x[3] === c.id);
      const match = full && full.exec(text);
      if (!link && !match) return;
      const from = match ? match.index : link[0], to = match ? from + match[0].length : link[1];
      const start = from > 340 ? text.lastIndexOf(' ', from - 290) + 1 : 0;
      const end = to + 340 < text.length ? text.indexOf(' ', to + 290) : -1;
      const url = hashFor(path, { tab: 'opinion', op: oi, para: pi });
      found.push(`<div class="cmp-passage">
        <blockquote>${start ? '…' : ''}${esc(text.slice(start, from))}<mark>${esc(text.slice(from, to))}</mark>${esc(text.slice(to, end < 0 ? undefined : end))}${end < 0 ? '' : '…'}</blockquote>
        <a href="${esc(url)}">${KINDS[op.k] || 'Opinion text'} · Read paragraph ${pi + 1} →</a>
      </div>`);
    }));
    if (!found.length) return '<p class="cmp-note">The index records a citation, but no matching paragraph was found in the opinion body. Check the full text and footnotes.</p>';
    return found[0] + (found.length > 1 ? `<details><summary>${found.length - 1} more matching paragraph${found.length === 2 ? '' : 's'}</summary>${found.slice(1).join('')}</details>` : '');
  }

  // Only quote a report from this decision. Machine-assigned sides in the splits
  // index cannot establish that these courts disagree about this precedent.
  function splitReport(el, ref) {
    loadData('splits', 'SPLITS').then(data => {
      if (!el.isConnected) return;
      const reports = [];
      for (const x of data.s) {
        const row = x.ds.find(r => String(r[0]) === ref.id && r[1] === ref.court && r[6]);
        if (row) reports.push(`<blockquote class="sp-quote">${esc(row[6])}</blockquote><a href="#/split/${esc(x.id)}">Check the split record →</a>`);
      }
      if (reports.length) el.innerHTML = `<h4>Discussion of a split</h4><p>This decision also discusses a split. It may involve other circuits or a different issue.</p>${reports.join('')}`;
    }).catch(() => { if (el.isConnected) el.textContent = 'The circuit splits index could not be loaded.'; });
  }

  async function decision(el, ref, c) {
    const { court, year, key, id } = ref;
    const path = `circuit/${court}/${year}/${id}`;
    try {
      await loadScriptOnce(`data/circuit-index/${key}.js`);
      if (!el.isConnected) return;
      const e = window.CIRCUIT_IX[key].find(x => String(x.i) === id);
      if (!e) throw new Error('Missing decision');
      el.innerHTML = `<div class="cmp-case">
        <p>${esc([fmtDate(e.d), e.c || (e.no && (/^[A-Za-z]/.test(e.no) ? '' : 'No. ') + e.no)].filter(Boolean).join(' · '))}</p>
        <h3><a href="#/${path}">${esc(e.n)}</a></h3>
        <a href="#/${path}?tab=opinion">Full opinion</a> · <a href="#/${path}">Case details</a>
        ${e.u && /^https?:\/\//.test(e.u) ? ` · <a href="${esc(e.u)}" target="_blank" rel="noopener">Court’s copy ↗</a>` : ''}
      </div><div class="cmp-text">${loading}</div><div class="cmp-split"></div>`;
    } catch {
      el.innerHTML = `<p>Couldn’t load this decision. <a href="#/circuit/${court}?y=${year}">Browse the court’s ${year} decisions →</a></p>`;
      return;
    }
    splitReport(el.querySelector('.cmp-split'), ref);
    const box = el.querySelector('.cmp-text');
    try {
      await loadScriptOnce(`${R2}${court}/${year}/${id}.js`);
      if (box.isConnected) box.innerHTML = passages(window.OPINIONS['c/' + id], c, path);
    } catch {
      box.innerHTML = '<p class="cmp-note">The opinion text could not be loaded. Check the original source in Case details.</p>';
    }
  }

  let shared;
  function search(root) {
    const input = root.querySelector('input'), results = root.querySelector('.cmp-results');
    // the list of cases loads when the reader turns to the box
    const load = () => shared || (shared = Promise.all([window.LexCore.caseNames(), loadData('circuit-sc/shared', 'CSC_SHARED')]).then(([sc, ids]) => {
      const both = new Set(ids.split(' '));
      return sc.cases.filter(c => both.has(c.id)).map(c => ({ c, key: norm(c.n + ' ' + cite(c)) }));
    }).catch(e => { shared = null; throw e; }));
    input.onfocus = () => load().catch(() => {});
    input.oninput = async () => {
      const q = norm(input.value);
      results.hidden = !q;
      if (!q) return;
      let shared;
      try { shared = await load(); } catch { results.innerHTML = '<p>Couldn’t load the list of cases. Check your connection and type again.</p>'; return; }
      if (norm(input.value) !== q) return;
      const words = q.split(' ');
      const hits = shared.filter(x => words.every(w => x.key.includes(w)));
      hits.sort((a, b) => Number(b.key.includes(q)) - Number(a.key.includes(q)));
      results.innerHTML = hits.length ? hits.slice(0, 8).map(({ c }) =>
        `<a href="${esc(href(c.id))}"><i>${esc(c.n)}</i> · ${esc(cite(c))}</a>`).join('') +
        (hits.length > 8 ? `<p>Showing 8 of ${fmt(hits.length)} matches. Type more to narrow the list.</p>` : '') :
        '<p>No matching case has citations from two circuits in this index.</p>';
    };
    input.onkeydown = ev => {
      if (ev.key === 'Escape') { input.value = ''; results.hidden = true; }
      if (ev.key === 'Enter' && !results.hidden) results.querySelector('a')?.click();
    };
  }

  function compare(root, c, refs, params) {
    const groups = byCourt(refs), courts = [...groups.keys()];
    root.innerHTML = `<h2><a href="#/case/${esc(c.id)}">${esc(c.n)}</a> <span>${esc(cite(c))}</span></h2>
      <p class="cmp-note">Shows up to 40 recent decisions that cite this case, so counts are a sample. Citing the same case doesn’t mean the circuits disagree.</p>`;
    if (courts.length < 2) {
      root.insertAdjacentHTML('beforeend', '<p>Fewer than two circuits appear for this case in the index. Choose another precedent above.</p>');
      return;
    }
    const a = groups.has(params.get('a')) ? params.get('a') : courts[0];
    const b = groups.has(params.get('b')) && params.get('b') !== a ? params.get('b') : courts.find(k => k !== a);
    const pair = { a, b };
    if (['a', 'b'].some(side => (params.has(side) && params.get(side) !== pair[side]) ||
        (params.has(side + 'id') && !groups.get(pair[side]).some(r => r.id === params.get(side + 'id'))))) {
      root.insertAdjacentHTML('beforeend', '<p role="status">The requested pair is unavailable in this sample. Showing available decisions instead.</p>');
    }
    root.insertAdjacentHTML('beforeend', '<div class="cmp-pair"><section></section><section></section></div>');
    const columns = [...root.querySelectorAll('section')];
    const updateUrl = () => history.replaceState(history.state, '', href(c.id, pair));
    function column(side, pos) {
      const col = columns[side === 'a' ? 0 : 1], other = side === 'a' ? 'b' : 'a';
      const group = groups.get(pair[side]), ref = group[pos];
      pair[side + 'id'] = ref.id;
      col.innerHTML = `<div class="cmp-tools">
        <select class="select" aria-label="${side === 'a' ? 'First' : 'Second'} court">${Object.keys(COURTS).filter(k => groups.has(k)).map(k =>
          `<option value="${k}"${k === ref.court ? ' selected' : ''}${k === pair[other] ? ' disabled' : ''}>${COURTS[k]} Circuit (${groups.get(k).length})</option>`).join('')}</select>
        <div class="cmp-pager"><button class="btn btn-ghost btn-sm" aria-label="Newer decision" ${pos ? '' : 'disabled'}>‹</button>
        ${pos + 1} of ${group.length}<button class="btn btn-ghost btn-sm" aria-label="Older decision" ${pos + 1 < group.length ? '' : 'disabled'}>›</button></div>
      </div><div class="cmp-decision" aria-live="polite">${loading}</div>`;
      col.querySelector('select').onchange = ev => {
        pair[side] = ev.target.value;
        column(side, 0);
        for (const option of columns[side === 'a' ? 1 : 0].querySelectorAll('option')) option.disabled = option.value === pair[side];
        col.querySelector('select').focus();
        updateUrl();
      };
      col.querySelectorAll('button').forEach((button, i) => {
        button.onclick = () => {
          column(side, pos + (i ? 1 : -1));
          const next = col.querySelectorAll('button');
          next[next[i].disabled ? 1 - i : i].focus();
          updateUrl();
        };
      });
      decision(col.querySelector('.cmp-decision'), ref, c);
    }
    for (const side of ['a', 'b']) column(side, Math.max(0, groups.get(pair[side]).findIndex(r => r.id === params.get(side + 'id'))));
    updateUrl();
  }

  async function view(seg, params) {
    document.title = 'Compare circuits · Lex Constitutio';
    app.innerHTML = `<div class="fade-in"><div class="page-head">
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/circuits">Circuit courts</a><span>/</span>Compare</div>
      ${courtSwitch('compare')}<h1>Compare circuits</h1>
      <p>Read how two courts of appeals cite the same Supreme Court decision, or <a href="#/search?type=mention&by=circuit">compare every circuit on your own question</a>.</p></div>
      <div class="wrap cc-body cmp"><div class="cmp-search"><input type="search" class="input" aria-label="Find a Supreme Court precedent" placeholder="Search Supreme Court cases by name or citation">
        <div class="cmp-examples">${examples.map(([id, name]) => `<a class="tag" href="${esc(href(id))}">${name}</a>`).join('')}</div></div>
        <div class="cmp-results" aria-live="polite" hidden></div><div class="cmp-view">${loading}</div>
        <p class="cmp-source">Public-domain opinions from <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project) and the courts’ own feeds. Passages can include arguments or separate opinions. Check the full text for context. <a href="#/splits">Browse reported splits →</a></p>
      </div></div>`;
    const root = app.querySelector('.cmp'), target = root.querySelector('.cmp-view');
    try {
      search(root);
      const id = params.get('case') || examples[0][0];
      const [sc, refs] = await Promise.all([window.LexCore.casesOf([id]), window.LexCore.circuitCites(id)]);
      if (!root.isConnected) return;
      const c = sc.cases.find(x => x.id === id);
      if (!c) { target.innerHTML = '<p>That precedent was not found. Search for another case above.</p>'; return; }
      compare(target, c, refs, params);
      const title = () => { if (root.isConnected) document.title = `${c.n} · Compare circuits · Lex Constitutio`; };
      if (document.readyState === 'complete') requestAnimationFrame(title);
      else window.addEventListener('load', title, { once: true });
    } catch {
      if (root.isConnected) target.innerHTML = '<p>Couldn’t load the citation index. Reload the page to try again.</p>';
    }
  }
  window.LexCircuitCompare = { view };
})();
