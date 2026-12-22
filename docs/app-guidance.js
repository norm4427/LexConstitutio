/* Statutes > Agency guidance (#/code/guidance), called by app-code.js: documents in which federal agencies say how they read
   or enforce the law, each labelled by what it says about its own force. Built by scripts/build_guidance.py from the
   Federal Register API (public domain).
   Route: #/code/guidance[?q=<words>&a=<agency>&k=<kind>&f=<force>&s=<stage>&y=<year>&c=<title>:<part>&u=<title>:<section>&d=<document>]
   Data: data/guidance/index.js (GD_INDEX), <year>.js (GD_TEXT), refs.js (GD_REFS).
   LexGuidance.forRef('c:21:10') lists the documents that name a CFR part or Code section. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const ROOT = '#/code/guidance';
  const load = (name, get) => { const v = get(); return v ? Promise.resolve(v) : C.loadScriptOnce(window.lcUrl(`data/guidance/${name}.js`)).then(get); };
  const index = () => load('index', () => window.GD_INDEX);
  const refsMap = () => load('refs', () => window.GD_REFS);
  const year = y => load(y, () => (window.GD_TEXT || {})[y]);
  const fmtDate = d => (d ? C.fmtDate(d) : '');
  const frLink = doc => `https://www.federalregister.gov/d/${encodeURIComponent(doc)}`;
  const PEREZ = '#/case/2014/13-1041';

  const CHIP = { n: ['Not binding', ''], p: ['Partly binding', 'part'], s: ['Binds agency staff', 'staff'], t: ['Not binding by type', ''], u: ['Force not stated', 'none'] };
  const TIP = {
    n: 'The document says it doesn’t bind the public', p: 'The document says some of its provisions are binding', s: 'The document says the agency’s own staff must follow it',
    t: 'An interpretive rule or policy statement doesn’t have the force of law', u: 'The Federal Register notice doesn’t say whether the document binds anyone'
  };
  const href = o => {
    const q = new URLSearchParams();
    Object.entries(o).forEach(([k, v]) => { if (v !== '' && v != null) q.set(k, v); });
    const s = q.toString();
    return ROOT + (s ? '?' + s : '');
  };
  const refLink = ([k, t, s]) => k === 'c' ? `<a class="tag" href="#/code/cfr/${esc(t)}/${esc(s)}">${esc(t)} CFR part ${esc(s)}</a>` : `<a class="tag" href="#/code/${esc(t)}/${esc(s)}">${esc(t)} U.S.C. § ${esc(s)}</a>`;

  function row(r, I) {
    const [doc, title, a, date, k, s, f, cite, later] = r;
    const L = later != null && I.rows[later];
    const gone = s === 'w' ? '<span class="fr-chip end">Withdrawal notice</span>' : s === 'd' ? '<span class="fr-chip prop">Draft or proposed</span>' : '';
    return `<li class="fr-row" id="gd-${esc(doc)}"><div class="fr-h"><a href="${frLink(doc)}" target="_blank" rel="noopener">${esc(title)}</a></div>
      <div class="gd-chips">${CHIP[f] ? `<span class="fr-chip gd-f ${CHIP[f][1]}" title="${esc(TIP[f])}">${CHIP[f][0]}</span>` : ''}${gone}</div>
      <div class="fr-meta">${[esc(I.agencies[a][0]), esc(I.kinds[k]), esc(fmtDate(date)), esc(cite)].filter(Boolean).join(' · ')}${L ? ` · <a href="${href({ d: L[0] })}">Issued ${esc(fmtDate(L[3]))}</a>` : ''}<span data-cites="fr/${esc(doc)}"></span></div>
      <div class="gd-more" data-doc="${esc(doc)}" data-y="${date.slice(0, 4)}"></div></li>`;
  }
  function fill(el) {
    const by = {};
    el.querySelectorAll('.gd-more:empty').forEach(x => { (by[x.dataset.y] = by[x.dataset.y] || []).push(x); });
    Object.entries(by).forEach(([y, list]) => year(y).then(T => list.forEach(x => {
      const t = T && T[x.dataset.doc];
      if (!t) return;
      const [sum, quote, refs] = t;
      x.innerHTML = `${quote ? `<p class="gd-q"><b>On its own force:</b> “${esc(quote)}”</p>` : ''}${sum ? `<p class="ag-dig">${esc(sum)}</p>` : ''}${refs.length ? `<div class="ag-links">${refs.map(refLink).join(' ')}</div>` : ''}`;
    })).catch(() => {}));
  }
  const legend = `<details class="ag-cov"><summary>What the labels mean</summary><ul>
      <li><b>Not binding.</b> The document says so, and its sentence is quoted. It still shows how the agency expects to act.</li>
      <li><b>Not binding by type.</b> An interpretive rule or policy statement. An agency can issue one without public comment, and it lacks the force of law. See <a href="${PEREZ}"><i>Perez v. Mortgage Bankers Association</i></a> (2015).</li>
      <li><b>Binds agency staff.</b> The agency’s own employees and judges must follow it, as with Social Security Rulings. Courts are not bound by it.</li>
      <li><b>Partly binding.</b> The document says some of its provisions are requirements, usually because a statute lets the agency set them this way.</li>
      <li><b>Force not stated.</b> The Federal Register notice doesn’t say. The document itself may.</li>
    </ul><p>A label reports the document’s words or type. Courts sometimes find that a document called guidance works as a binding rule and set it aside.</p></details>`;

  function view(seg, head) {
    const params = new URLSearchParams((location.hash.split('?')[1] || ''));
    const here = location.hash;
    const P = Object.fromEntries(['q', 'a', 'k', 'f', 's', 'y', 'c', 'u', 'd'].map(k => [k, (params.get(k) || '').trim()]));
    const refKey = P.c ? 'c:' + P.c : P.u ? 'u:' + P.u : '';
    return Promise.all([index(), refKey ? refsMap() : null]).then(([I, R]) => {
      if (location.hash !== here) return;
      const opts = (list, cur, all) => `<option value="">${all}</option>` + list.map(([v, l]) => `<option value="${esc(v)}"${String(v) === cur ? ' selected' : ''}>${esc(l)}</option>`).join('');
      const tally = (i, key) => I.rows.reduce((n, r) => n + (r[i] === key), 0);
      const years = [...new Set(I.rows.map(r => r[3].slice(0, 4)))];
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><span>Agency guidance</span>`, 'Agency guidance',
        `How federal agencies say they read and enforce the law: ${fmt(I.rows.length)} guidance documents, policy statements, interpretive rules and rulings announced in the Federal Register since ${esc(I.first)}, labelled by whether they bind anyone.`)}
        <section class="section fr-wrap">${legend}
          <form class="code-tools fr-tools" id="gd-f">
            <input type="search" class="input" name="q" placeholder="Words in the title" aria-label="Words in the title" value="${esc(P.q)}">
            <select class="input" name="a" aria-label="Agency">${opts(I.agencies.map(([n, c], i) => [i, `${n} (${fmt(c)})`]), P.a, 'Any agency')}</select>
            <select class="input" name="f" aria-label="Binding or not">${opts(Object.keys(CHIP).map(x => [x, `${CHIP[x][0]} (${fmt(tally(6, x))})`]), P.f, 'Binding or not')}</select>
            <select class="input" name="k" aria-label="Kind of document">${opts(Object.entries(I.kinds), P.k, 'All kinds')}</select>
            <select class="input" name="s" aria-label="Draft or issued">${opts(Object.entries(I.stages), P.s, 'Drafts and issued')}</select>
            <select class="input" name="y" aria-label="Year">${opts(years.map(y => [y, y]), P.y, 'All years')}</select>
            <button class="btn btn-ghost">Show</button>
          </form>
          <p class="muted-line" id="gd-msg" role="status"></p>
          <ul class="fr-list" id="gd-list"></ul>
          <p class="attrib">From the Federal Register (Office of the Federal Register, National Archives; public domain), as of ${esc(fmtDate(I.built))}. Titles open the notice on federalregister.gov, which links to the document. A label is set by a script from the notice’s words. Later changes to a document may not be shown, and guidance that agencies post only on their own sites isn’t included.</p>
        </section></div>`;
      const f = document.getElementById('gd-f');
      f.addEventListener('submit', e => { e.preventDefault(); const d = new FormData(f); location.hash = href({ q: (d.get('q') || '').trim(), a: d.get('a'), f: d.get('f'), k: d.get('k'), s: d.get('s'), y: d.get('y'), c: P.c, u: P.u }); });
      f.querySelectorAll('select').forEach(s => s.addEventListener('change', () => f.requestSubmit()));
      const words = P.q.toLowerCase().split(/\s+/).filter(Boolean);
      const base = refKey ? ((R || {})[refKey] || []).map(i => I.rows[i]) : I.rows;
      const rows = P.d ? I.rows.filter(r => r[0] === P.d) : base.filter(r => (!P.a || r[2] === +P.a) && (!P.k || r[4] === P.k) && (!P.s || r[5] === P.s) && (!P.f || r[6] === P.f) && (!P.y || r[3].startsWith(P.y))
        && words.every(w => (r[1] + ' ' + I.agencies[r[2]][0]).toLowerCase().includes(w)));
      const about = refKey ? ` naming ${P.c ? P.c.replace(':', ' CFR part ') : P.u.replace(':', ' U.S.C. § ')}` : '';
      const any = Object.values(P).some(Boolean);
      document.getElementById('gd-msg').innerHTML = `${fmt(rows.length)} document${rows.length === 1 ? '' : 's'}${esc(about)}, newest first.${any ? ` <a href="${ROOT}">Show all</a>` : ''}`;
      const el = document.getElementById('gd-list');
      let shown = 0;
      const more = () => {
        const b = document.getElementById('gd-more');
        if (b) b.parentNode.remove();
        el.insertAdjacentHTML('beforeend', rows.slice(shown, shown + 50).map(r => row(r, I)).join(''));
        shown = Math.min(shown + 50, rows.length);
        if (shown < rows.length) {
          el.insertAdjacentHTML('beforeend', `<li><button class="btn btn-ghost" id="gd-more">Show ${fmt(Math.min(50, rows.length - shown))} more</button></li>`);
          document.getElementById('gd-more').addEventListener('click', more);
        }
        fill(el);
        C.citeCounts(el);
      };
      if (rows.length) more(); else el.innerHTML = '<li class="muted-line">Nothing matches. Try fewer words or another agency.</li>';
    });
  }
  /* a short list for a regulation's or statute's page: the newest documents that name it */
  function mountRef(el, key) {
    if (!el) return Promise.resolve();
    return Promise.all([refsMap(), index()]).then(([R, I]) => {
      const list = (R[key] || []).map(i => I.rows[i]);
      if (!list.length || !el.isConnected) return;
      const [k, t, s] = key.split(':');
      el.hidden = false;
      el.innerHTML = `<details class="ag-cov"><summary>Agency guidance (${fmt(list.length)})</summary><ul class="fr-mini">${list.slice(0, 6).map(r => `<li><a href="${href({ d: r[0] })}">${esc(r[1])}</a> <em>${CHIP[r[6]] ? CHIP[r[6]][0] : 'Withdrawal notice'}${r[5] === 'd' ? ', draft or proposed' : ''} · ${esc(fmtDate(r[3]))}</em></li>`).join('')}</ul>${list.length > 6 ? `<p><a href="${href({ [k]: `${t}:${s}` })}">All ${fmt(list.length)}</a></p>` : ''}</details>`;
    }).catch(() => {});
  }
  window.LexGuidance = { view, mountRef };
})();
