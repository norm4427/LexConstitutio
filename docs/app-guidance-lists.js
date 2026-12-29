/* Statutes > Agency guidance > Agencies' own lists (#/code/guidance/lists), called by app-guidance.js: documents an agency lists
   on its own website as guidance, many never announced in the Federal Register. Titles link to the agency's copy.
   Route: #/code/guidance/lists[?l=<agency>&q=<words>&o=<office>&k=<kind>&s=<d draft|w withdrawn>&c=<title>:<part>&u=<title>:<section>]
   Data (scripts/build_guidance_lists.py): data/guidance-lists/index.js (GL_INDEX), <agency>.js (GL_ROWS: title, address, office,
   date, kind, number, topics, status), <agency>-<n>.js (GL_NOTES: descriptions, 400 rows a file), refs.js (GL_REFS). */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt } = C;
  const HOME = '#/code/guidance', ROOT = HOME + '/lists', STEP = 400, PAGE = 50;
  const file = (name, get) => { const v = get(); return v ? Promise.resolve(v) : C.loadScriptOnce(window.lcUrl(`data/guidance-lists/${name}.js`)).then(get); };
  const index = () => file('index', () => window.GL_INDEX);
  const refs = () => file('refs', () => window.GL_REFS);
  const rowsOf = k => file(k, () => (window.GL_ROWS || {})[k]);
  const notes = (k, n) => file(`${k}-${n}`, () => (window.GL_NOTES || {})[`${k}-${n}`]);
  const href = o => { const q = new URLSearchParams(Object.entries(o).filter(([, v]) => v)).toString(); return ROOT + (q ? '?' + q : ''); };
  const refName = (c, u) => (c ? c.replace(':', ' CFR part ') : u.replace(':', ' U.S.C. § '));
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const when = d => (d.length === 10 ? C.fmtDate(d) : d.length === 7 ? `${MONTHS[+d.slice(5) - 1]} ${d.slice(0, 4)}` : d);

  function row(I, k, i, r, many) {
    const [title, at, office, date, kind, num, topics, st] = r;
    const link = at[0] === '~' ? new URL(I[k].list).origin + at.slice(1) : at;
    return `<li class="fr-row"><div class="fr-h"><a href="${esc(link)}" target="_blank" rel="noopener">${esc(title)}</a></div>
      ${st ? `<div class="gd-chips">${st === 'd' ? '<span class="fr-chip prop">Draft</span>' : '<span class="fr-chip end">Listed as withdrawn or replaced</span>'}</div>` : ''}
      <div class="fr-meta">${[many ? I[k].name : '', office.split('; ').join(', '), kind, date ? when(date) : 'No date given', num].filter(Boolean).map(esc).join(' · ')}</div>
      <div class="gl-note" data-k="${k}" data-i="${i}" data-t="${esc(topics)}"></div></li>`;
  }
  function fill(el) {
    el.querySelectorAll('.gl-note:empty').forEach(x => {
      const i = +x.dataset.i, put = n => { x.innerHTML = (n ? `<p class="ag-dig">${esc(n)}</p>` : '') + (x.dataset.t ? `<div class="fr-meta">Topics: ${esc(x.dataset.t)}</div>` : ''); };
      put('');
      notes(x.dataset.k, Math.floor(i / STEP)).then(N => put(N[i])).catch(() => {});
    });
  }
  function pick(rows, P, only) {
    const words = P.q.toLowerCase().split(/\s+/).filter(Boolean), out = [];
    for (const i of only || rows.keys()) {
      const r = rows[i];
      if (P.o && !r[2].split('; ').includes(P.o) || P.k && !r[4].split('; ').includes(P.k) || P.s && r[7] !== P.s) continue;
      if (words.length) { const t = `${r[0]} ${r[5]} ${r[6]} ${r[3].slice(0, 4)}`.toLowerCase(); if (!words.every(w => t.includes(w))) continue; }
      out.push(i);
    }
    return out;
  }

  function view(head) {
    const params = new URLSearchParams(location.hash.split('?')[1] || ''), here = location.hash;
    const P = Object.fromEntries(['l', 'q', 'o', 'k', 's', 'c', 'u'].map(k => [k, (params.get(k) || '').trim()]));
    const key = P.c ? 'c:' + P.c : P.u ? 'u:' + P.u : '';
    return Promise.all([index(), key ? refs() : null]).then(([I, R]) => {
      if (location.hash !== here) return null;
      if (!I[P.l]) P.l = '';
      const all = Object.keys(I), A = I[P.l], hit = key ? (R[key] || {}) : null;
      const use = (P.l ? [P.l] : P.q || key ? all : []).filter(k => !hit || hit[k]);
      const total = all.reduce((n, k) => n + I[k].n, 0);
      const opts = (list, cur, any) => `<option value="">${any}</option>` + list.map(([v, l]) => `<option value="${esc(v)}"${v === cur ? ' selected' : ''}>${esc(l)}</option>`).join('');
      const select = (name, label, list, cur, any) => (list.length > 1 ? `<select class="input" name="${name}" aria-label="${label}">${opts(list.map(([v, c]) => [v, `${v} (${fmt(c)})`]), cur, any)}</select>` : '');
      const says = k => (I[k].says ? `<p class="gd-q"><b>On their force, the agency says:</b> “${esc(I[k].says)}”</p>` : '');
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${HOME}">Agency guidance</a><span>/</span><span>Agencies’ own lists</span>`, 'Agencies’ own guidance lists',
        `${fmt(total)} memos, letters, manuals and other guidance that ${all.length} agencies list on their own websites, many never announced in the Federal Register.`)}
        <section class="section fr-wrap">
          <form class="code-tools fr-tools" id="gl-f">
            <input type="search" class="input" name="q" placeholder="Title, number or topic" aria-label="Title, number or topic" value="${esc(P.q)}">
            <select class="input" name="l" aria-label="Agency">${opts(all.map(k => [k, `${I[k].name} (${fmt(I[k].n)})`]), P.l, 'Every agency')}</select>
            ${A ? select('o', 'Office', A.offices, P.o, 'Every office') + select('k', 'Kind of document', A.kinds, P.k, 'Every kind') : ''}
            <button class="btn btn-ghost">Show</button>
          </form>
          ${A ? says(P.l) : ''}
          <p class="muted-line" id="gl-msg" role="status">${use.length ? 'Loading…' : key ? 'Nothing on these lists names it.' : ''}</p>
          <ul class="fr-list" id="gl-list">${use.length || key ? '' : all.map(k => `<li class="fr-row"><div class="fr-h"><a href="${href({ l: k })}">${esc(I[k].name)}</a></div><div class="fr-meta">${fmt(I[k].n)} documents</div>${says(k)}</li>`).join('')}</ul>
          <p class="attrib">From the lists at ${all.map(k => `<a href="${esc(I[k].list)}" target="_blank" rel="noopener">${esc(new URL(I[k].list).hostname.replace('www.', ''))}</a>`).join(', ')} (U.S. government works), as of ${esc(C.fmtDate(all.map(k => I[k].checked).sort()[0]))}. Titles open the agency’s own copy, and dates and descriptions are the agency’s. A document can stay on a list after it is out of date. Other agencies aren’t included. See also <a href="${HOME}">guidance announced in the Federal Register</a>.</p>
        </section></div>`;
      const f = document.getElementById('gl-f');
      f.addEventListener('submit', e => {
        e.preventDefault();
        const d = new FormData(f), l = d.get('l'), same = l === P.l;
        location.hash = href({ l, q: (d.get('q') || '').trim(), o: same ? d.get('o') : '', k: same ? d.get('k') : '', c: P.c, u: P.u });
      });
      f.querySelectorAll('select').forEach(s => s.addEventListener('change', () => f.requestSubmit()));
      if (!use.length) return null;
      return Promise.all(use.map(rowsOf)).then(T => {
        if (location.hash !== here) return;
        const L = [];
        use.forEach((k, n) => pick(T[n], P, hit && hit[k]).forEach(i => L.push([k, i, T[n][i]])));
        L.sort((a, b) => (a[2][3] < b[2][3] ? 1 : a[2][3] > b[2][3] ? -1 : 0));
        const el = document.getElementById('gl-list'), msg = document.getElementById('gl-msg');
        msg.innerHTML = `${fmt(L.length)} document${L.length === 1 ? '' : 's'}${key ? ` naming ${esc(refName(P.c, P.u))}` : ''}, newest first. <a href="${ROOT}">Show all agencies</a>`;
        let shown = 0;
        const more = () => {
          const b = document.getElementById('gl-more');
          if (b) b.parentNode.remove();
          el.insertAdjacentHTML('beforeend', L.slice(shown, shown + PAGE).map(([k, i, r]) => row(I, k, i, r, use.length > 1)).join(''));
          shown = Math.min(shown + PAGE, L.length);
          if (shown < L.length) {
            el.insertAdjacentHTML('beforeend', `<li><button class="btn btn-ghost" id="gl-more">Show ${fmt(Math.min(PAGE, L.length - shown))} more</button></li>`);
            document.getElementById('gl-more').addEventListener('click', more);
          }
          fill(el);
        };
        if (L.length) more(); else el.innerHTML = '<li class="muted-line">Nothing matches. Try fewer words or another agency.</li>';
      });
    });
  }
  /* for a regulation's or statute's page: how many listed documents name it */
  function countFor(key) {
    return refs().then(R => { const h = R[key]; return h ? { n: Object.values(h).reduce((n, v) => n + v.length, 0), href: href({ [key[0]]: key.slice(2) }) } : null; });
  }
  window.LexGuidanceLists = { view, countFor, _test: { row, pick, when, href } };
})();
