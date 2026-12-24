/* Cases > Shorter rulings: what the Supreme Court or one Justice wrote outside the full decisions. Loaded by app.js for
   #/rulings (the list) and #/ruling/<id> (one ruling, in the opinion reader).
   Data, on the R2 mirror (scripts/build_short_rulings.py): site/rulings/index.js, one row per ruling, newest first:
   [id, kind, name, cite, date, docket, [Justices who wrote], result]; text in site/rulings/t/<00-ff>.js, by a hash of the id. */
(function () {
  const C = window.LexCore;
  const { app, esc, fmt, hashFor, loadData, loadScriptOnce, scotusTabs, fmtDate } = C;
  const KIND = {
    s: { one: 'Summary ruling', many: 'Summary rulings', hint: 'Appeals affirmed, reversed or dismissed in a few lines, without argument' },
    d: { one: 'Opinion on an order', many: 'Opinions on orders', hint: 'Dissents from a denial of review, statements about one, and opinions on stays' },
    c: { one: 'Opinion in chambers', many: 'Opinions in chambers', hint: 'One Justice deciding an application alone' }
  };
  const PAGE = 60;
  const url = p => `${C.bulkUrl('rulings/' + p)}?v=${window.LC_VER || ''}`;
  const load = () => window.RULINGS ? Promise.resolve(window.RULINGS.rows) : loadScriptOnce(url('index.js')).then(() => window.RULINGS.rows);
  // the same sum as shard() in build_short_rulings.py
  const shard = id => { let h = 0; for (const ch of id) h = (Math.imul(h, 31) + ch.charCodeAt(0)) >>> 0; return (h & 255).toString(16).padStart(2, '0'); };
  const loadText = id => { const k = shard(id); return ((window.RULING_TEXT || {})[k] ? Promise.resolve() : loadScriptOnce(url(`t/${k}.js`))).then(() => window.RULING_TEXT[k][id]); };
  const tag = r => r[7] || (r[6].length ? r[6].join(', ') : '');

  function card(r) {
    return `<article class="card case-card">
      <div class="card-meta">${r[3] ? `<span class="jn">${esc(r[3])}</span>` : ''}<span>${esc(fmtDate(r[4]))}</span>${r[5] ? `<span>No. ${esc(r[5])}</span>` : ''}</div>
      <h3><a href="#/ruling/${esc(r[0])}">${esc(r[2])}</a></h3>
      <div class="tags"><span class="tag">${KIND[r[1]].one}</span>${tag(r) ? `<span class="tag">${esc(tag(r))}</span>` : ''}</div>
    </article>`;
  }

  /* #/rulings?k=<kind>&j=<Justice>&d=<decade>&q=&sort=oldest */
  function viewList(params) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    load().then(R => {
      const st = { k: KIND[params.get('k')] ? params.get('k') : '', j: params.get('j') || '', d: params.get('d') || '', q: (params.get('q') || '').trim(), sort: params.get('sort') === 'oldest' ? 'oldest' : '' };
      const go = patch => { location.hash = hashFor('rulings', Object.fromEntries(Object.entries({ ...st, ...patch }).filter(x => x[1]))); };
      const words = st.q.toLowerCase().replace(/[‘’]/g, "'").split(/\s+/).filter(Boolean);
      const fits = (r, skip) => (skip === 'k' || !st.k || r[1] === st.k) && (skip === 'j' || !st.j || r[6].includes(st.j)) && (skip === 'd' || !st.d || r[4].slice(0, 3) + '0' === st.d) &&
        (!words.length || (h => words.every(w => h.includes(w)))([r[2], r[3], r[5], r[7], ...r[6]].join(' ').toLowerCase().replace(/[‘’]/g, "'")));
      const list = R.filter(r => fits(r));
      if (st.sort) list.reverse();
      const count = (skip, key) => { const m = new Map(); for (const r of R) if (fits(r, skip)) for (const v of key(r)) m.set(v, (m.get(v) || 0) + 1); return m; };
      const kinds = count('k', r => [r[1]]), js = [...count('j', r => r[6])].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])), ds = [...count('d', r => [r[4].slice(0, 3) + '0'])].sort().reverse();
      if (st.j && !js.some(x => x[0] === st.j)) js.push([st.j, 0]);
      if (st.d && !ds.some(x => x[0] === st.d)) ds.push([st.d, 0]);
      const sel = (id, label, all, L, on, name = v => v) => `<select class="input" id="${id}" aria-label="${label}"><option value="">${all}</option>${L.map(([v, n]) => `<option value="${esc(v)}"${v === on ? ' selected' : ''}>${esc(name(v))} (${fmt(n)})</option>`).join('')}</select>`;
      app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><span>Shorter rulings</span></div>
        ${scotusTabs('rulings')}<h1>Shorter rulings</h1>
        <p>${fmt(R.length)} rulings and opinions the Supreme Court’s <a href="#/scotus">full decisions</a> leave out, since ${esc(R[R.length - 1][4].slice(0, 4))}: appeals decided in a few lines, one Justice’s rulings on urgent applications, and dissents when the Court declines a case.</p></div>
        <div class="wrap ru-body">
          <div class="ru-tools"><div class="seg" role="group" aria-label="Kind"><button type="button" data-k="" class="${st.k ? '' : 'on'}">All</button>${['s', 'd', 'c'].map(k => `<button type="button" data-k="${k}" class="${st.k === k ? 'on' : ''}" title="${KIND[k].hint}">${KIND[k].many} <span class="n">${fmt(kinds.get(k) || 0)}</span></button>`).join('')}</div>
            <div class="ru-row"><form id="ru-form"><input class="input" id="ru-q" type="search" value="${esc(st.q)}" placeholder="Case name, citation, docket no." aria-label="Search shorter rulings"></form>
              ${sel('ru-j', 'Written by', 'Any Justice', js, st.j)}${sel('ru-d', 'Decade', 'Any decade', ds, st.d, v => v + 's')}</div></div>
          <div class="toolbar"><div class="count"><b>${fmt(list.length)}</b> ruling${list.length === 1 ? '' : 's'}</div>
            <div class="seg" role="group" aria-label="Sort"><button type="button" data-sort="" class="${st.sort ? '' : 'on'}">Newest</button><button type="button" data-sort="oldest" class="${st.sort ? 'on' : ''}">Oldest</button></div></div>
          ${list.length ? `<div class="cards" id="ru-cards">${list.slice(0, PAGE).map(card).join('')}</div>${list.length > PAGE ? '<div class="cc-more"><button class="btn" id="ru-more" type="button"></button></div>' : ''}` : '<div class="empty"><h3>No rulings found</h3><p>Try fewer words or another kind.</p></div>'}
          <p class="muted-line ru-src">Text: <a href="https://www.courtlistener.com/" target="_blank" rel="noopener">CourtListener</a> (Free Law Project), from Harvard Law School Library scans, and <a href="https://www.supremecourt.gov/opinions/USReports.aspx" target="_blank" rel="noopener">supremecourt.gov</a>; public domain. Orders with no opinion, such as a plain “certiorari denied”, are not listed.</p>
        </div></div>`;
      document.getElementById('ru-form').addEventListener('submit', e => { e.preventDefault(); go({ q: document.getElementById('ru-q').value.trim() }); });
      document.getElementById('ru-j').addEventListener('change', e => go({ j: e.target.value }));
      document.getElementById('ru-d').addEventListener('change', e => go({ d: e.target.value }));
      app.querySelectorAll('[data-k]').forEach(b => b.addEventListener('click', () => go({ k: b.dataset.k })));
      app.querySelectorAll('[data-sort]').forEach(b => b.addEventListener('click', () => go({ sort: b.dataset.sort })));
      const more = document.getElementById('ru-more');
      if (more) {
        let shown = PAGE;
        const label = () => { more.textContent = `Show ${fmt(Math.min(PAGE, list.length - shown))} more of ${fmt(list.length - shown)}`; };
        label();
        more.addEventListener('click', () => {
          document.getElementById('ru-cards').insertAdjacentHTML('beforeend', list.slice(shown, shown + PAGE).map(card).join(''));
          shown += PAGE;
          if (shown >= list.length) more.parentNode.remove(); else label();
        });
      }
    }).catch(e => { app.innerHTML = `<div class="prose"><h1>Couldn't load this page</h1><p>${esc(e.message)}</p></div>`; });
  }

  // what kind of ruling this is and what weight it has
  function weight(r) {
    const by = r[6][0] ? 'Justice ' + esc(r[6][0]) : 'One Justice';
    if (r[1] === 'c') return `${by} decided this application alone. It is not a decision of the full Court.`;
    if (r[1] === 'd') return `Written by ${r[6].length > 1 ? 'individual Justices' : r[6].length ? 'one Justice' : 'a Justice'} about an order of the Court. It is not the Court’s opinion.`;
    if (/equally divided/.test(r[7])) return 'The Justices split evenly, so the judgment below stood and no precedent was set.';
    if (/^Affirmed$|no substantial/.test(r[7])) return 'Decided without argument or a full opinion. On an appeal, a ruling like this binds lower courts on the precise question presented (<a href="#/case/1974/74-156"><i>Hicks v. Miranda</i></a>), but does not adopt the reasoning below (<a href="#/case/1976/76-128"><i>Mandel v. Bradley</i></a>).';
    if (/^Dismissed/.test(r[7])) return 'Dismissed without argument or a full opinion. The Court did not decide the merits.';
    return 'Decided without argument or a full opinion.';
  }

  /* #/ruling/<id>?op=N */
  function viewOne(id, params) {
    app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    Promise.all([load(), loadText(id).catch(() => null), C.caseNames().catch(() => ({ cases: [] })), window.LC_OPINION ? null : loadScriptOnce('app-opinion.js')]).then(([R, d, S]) => {
      const r = R.find(x => x[0] === id);
      if (!r || !d) return viewNF();
      const byId = new Map(S.cases.map(c => [c.id, c])), year = r[4].slice(0, 4);
      const pdf = d.u ? 'https://www.supremecourt.gov/opinions/' + d.u : '';
      const short = d.ops.length === 1 && d.ops[0].p.reduce((n, p) => n + p[0].length, 0) < 1500;
      app.innerHTML = `<div class="fade-in"><div class="article article-wide"><div>
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/scotus">Supreme Court</a><span>/</span><a href="#/rulings">Shorter rulings</a><span>/</span><a href="#/rulings?k=${r[1]}">${KIND[r[1]].many}</a></div>
        <h1>${esc(r[2])}</h1>
        <div class="publine">${r[3] ? esc(r[3]) + ' · ' : ''}${esc(fmtDate(r[4]))}${r[5] ? ' · No. ' + esc(r[5]) : ''}</div>
        <div class="case-acts" id="ru-cite">${pdf ? `<a class="btn btn-sm" href="${esc(pdf)}" target="_blank" rel="noopener">PDF at supremecourt.gov ↗</a>` : ''}</div>
        <div class="ru-kind"><b>${KIND[r[1]].one}${r[7] ? ': ' + esc(r[7].charAt(0).toLowerCase() + r[7].slice(1).replace(': ', ', ')) : ''}</b><p>${weight(r)}</p></div>
        ${d.o ? `<p class="ru-order"><b>The order:</b> ${esc(d.o)}</p>` : ''}
        <div id="ru-below" hidden></div>
        <div id="ru-text"${short ? ' class="ru-short"' : ''}></div></div></div></div>`;
      const citeFor = pin => window.LexCite && r[3] ? LexCite.build({ name: r[2], cite: r[3], date: r[4], court: '', pin }) : null;
      if (window.LexCite && r[3]) { LexCite.pinSource = null; const box = document.createElement('span'); document.getElementById('ru-cite').prepend(box); LexCite.button(box, citeFor); }
      loadScriptOnce('app-circuits.js').then(() => window.LexCircuits.mountBelow(document.getElementById('ru-below'), 'ruling/' + id)).catch(() => {});
      const rid = 'r/' + id;
      (window.OPINIONS = window.OPINIONS || {})[rid] = d;
      window.LC_OPINION.show(document.getElementById('ru-text'), { id: rid, n: r[2] }, {
        file: 'rulings', base: '#/ruling/' + id, cite: r[3] || r[5], paren: `(${year})`, citeFor, hashFor, cases: S.cases, caseById: i => byId.get(i),
        articles: C.articleList ? C.articleList() : [], loadScriptOnce, loadData, fallback: 'The text could not be loaded.'
      });
      document.title = `${r[2]} (${year}) · Lex Constitutio`;
    }).catch(() => viewNF());
  }
  function viewNF() {
    app.innerHTML = `<div class="fade-in"><div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/rulings">Shorter rulings</a></div><h1>Ruling not found</h1><p><a href="#/rulings">Browse the shorter rulings →</a></p></div></div>`;
  }

  window.LexRulings = { view(seg, params) { return seg[0] === 'ruling' && seg[1] ? viewOne(seg[1], params) : viewList(params); }, load, card, _test: { shard } };
})();
