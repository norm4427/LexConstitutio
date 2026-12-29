/* Statutes > Agency guidance (#/code/guidance), called by app-code.js: documents in which federal agencies say how they read
   or enforce the law, each labelled by what it says about its own force. Built by scripts/build_guidance.py from the
   Federal Register API (public domain).
   Routes: #/code/guidance/court[?q=<words>&o=<outcome>&w=<why>]: court decisions that set guidance aside, a hand-read list
   (scripts/guidance_court.py, data/guidance_court.json); each also shows on its document, Code sections and CFR parts.
   #/code/guidance/lists: guidance on agencies' own websites (app-guidance-lists.js).
   #/code/guidance[?q=<words>&a=<agency>&k=<kind>&f=<force>&s=<stage>&y=<year>&c=<title>:<part>&u=<title>:<section>&d=<document>]
   Data: data/guidance/index.js (GD_INDEX), <year>.js (GD_TEXT), refs.js (GD_REFS);
   data/guidance-court.js (GD_COURT.rows [document, agency, issued, FR number, [refs], outcome, why, court, address, date, name, citation, quotation, note, later]).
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
  const court = () => { const v = window.GD_COURT; return v ? Promise.resolve(v) : C.loadScriptOnce(window.lcUrl('data/guidance-court.js')).then(() => window.GD_COURT); };
  const lists = () => (window.LexGuidanceLists ? Promise.resolve(window.LexGuidanceLists) : C.loadScriptOnce(window.lcUrl('app-guidance-lists.js')).then(() => window.LexGuidanceLists));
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

  /* ---- court decisions that set guidance aside ---- */
  const OUT = { v: ['Set aside', 'rt-v', 'The court vacated it or affirmed an order that did'], p: ['Set aside in part', 'rt-p', 'The court set aside some of it and left the rest'],
    b: ['Held unlawful', 'rt-v', 'The court held it unlawful, but its order covered only the parties or left the remedy to the trial court'] };
  const WHY = { p: 'No public comment', s: 'Against the statute', r: 'Against the agency’s own regulation', a: 'Arbitrary and capricious' };
  const COURT = { sc: 'Supreme Court', cadc: 'D.C. Cir.', cafc: 'Fed. Cir.', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.', dcd: 'D.D.C.', nysd: 'S.D.N.Y.' };
  const courtName = c => COURT[c] || c.slice(2) + 'th Cir.';
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const issued = d => !d ? '' : 'issued ' + (d.length === 10 ? fmtDate(d) : d.length === 7 ? `${MONTHS[+d.slice(5) - 1]} ${d.slice(0, 4)}` : d);
  const AI = '<span class="dc-ai" title="Written by AI from the opinion; may contain errors. The quotation is the court’s own words.">AI</span>';
  function courtRow(r) {
    const [doc, agency, when, fr, refs, o, why, c, at, date, name, cite, quote, note, later] = r;
    return `<li class="fr-row"><div class="fr-h">${fr ? `<a href="${href({ d: fr })}">${esc(doc)}</a>` : esc(doc)}</div>
      <div class="fr-meta">${[agency, issued(when)].filter(Boolean).map(esc).join(' · ')}</div>
      <div class="gd-chips"><span class="fr-chip ${OUT[o][1]}" title="${esc(OUT[o][2])}">${OUT[o][0]}</span>${[...why].map(w => `<span class="fr-chip">${WHY[w]}</span>`).join('')}</div>
      <p class="ag-dig adm-snip">“${esc(quote)}”</p>
      <div class="fr-meta gd-case"><a href="#/${esc(at)}"><i>${esc(name)}</i></a>${[cite, courtName(c), fmtDate(date)].map(x => ', ' + esc(x)).join('')}</div>
      ${note || later ? `<div class="gd-note">${AI} ${esc(note)}${later ? `${note ? ' ' : ''}<b>Later:</b> ${esc(later)}` : ''}</div>` : ''}
      ${refs.length ? `<div class="ag-links">${refs.map(x => refLink(x.split(':'))).join(' ')}</div>` : ''}</li>`;
  }
  const caution = 'Each ruling is about the document as it stood then. The agency may have replaced it or won a later case, and other decisions may not be listed.';

  function courtView(head) {
    const params = new URLSearchParams(location.hash.split('?')[1] || ''), st = { q: params.get('q') || '', o: params.get('o') || '', w: params.get('w') || '' }, here = location.hash;
    return court().then(D => {
      if (location.hash !== here) return;
      const R = D.rows, n = (i, k) => R.filter(r => r[i].includes(k)).length;
      const opts = (list, i, cur, all) => `<option value="">${all}</option>` + Object.entries(list).map(([k, v]) => `<option value="${k}"${cur === k ? ' selected' : ''}>${Array.isArray(v) ? v[0] : v} (${fmt(n(i, k))})</option>`).join('');
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><a href="${ROOT}">Agency guidance</a><span>/</span><span>Set aside in court</span>`, 'Guidance set aside in court',
        `${fmt(R.length)} rulings in which a federal court set aside an agency’s guidance or held it unlawful, each in the court’s own words.`)}
        <section class="section fr-wrap"><div class="code-tools fr-tools">
          <input type="search" class="input" id="gc-q" placeholder="Document, agency or case" aria-label="Filter the rulings" value="${esc(st.q)}">
          <select class="input" id="gc-w" aria-label="Why">${opts(WHY, 6, st.w, 'Every reason')}</select>
          <select class="input" id="gc-o" aria-label="Outcome">${opts(OUT, 5, st.o, 'Every outcome')}</select></div>
          <p class="muted-line" id="gc-n" role="status"></p><ul class="fr-list" id="gc-l"></ul>
          <p class="attrib">Read from the opinions on this site, as of ${esc(fmtDate(D.built))}. For ${fmt(R.filter(r => r[8].startsWith('appeals/')).length)} older decisions the opinion was read at <a href="https://law.resource.org/" target="_blank" rel="noopener">Public.Resource.Org</a>, and the link opens this site’s page of how later courts describe the case. “Held unlawful” means the order covered only the parties, or left the remedy to the trial court. Orders that only pause guidance while a case goes on aren’t listed. ${caution} Notes marked AI are AI-written.</p></section></div>`;
      const draw = () => {
        const w = st.q.toLowerCase().split(/\s+/).filter(Boolean);
        const L = R.filter(r => (!st.o || r[5] === st.o) && (!st.w || r[6].includes(st.w)) && w.every(x => `${r[0]} ${r[1]} ${r[10]} ${r[11]} ${courtName(r[7])} ${r[9].slice(0, 4)}`.toLowerCase().includes(x)));
        document.getElementById('gc-n').textContent = `${fmt(L.length)} ruling${L.length === 1 ? '' : 's'}, newest first.`;
        document.getElementById('gc-l').innerHTML = L.map(courtRow).join('') || '<li class="muted-line">Nothing matches.</li>';
        const q = new URLSearchParams(Object.entries(st).filter(([, v]) => v)).toString();
        history.replaceState(history.state, '', ROOT + '/court' + (q ? '?' + q : ''));
      };
      for (const k of ['q', 'w', 'o']) document.getElementById('gc-' + k).addEventListener('input', e => { st[k] = e.target.value; draw(); });
      draw();
    });
  }

  function row(r, I, K) {
    const [doc, title, a, date, k, s, f, cite, later] = r;
    const held = K ? K.rows.filter(x => x[3] === doc) : [];
    const L = later != null && I.rows[later];
    const gone = s === 'w' ? '<span class="fr-chip end">Withdrawal notice</span>' : s === 'd' ? '<span class="fr-chip prop">Draft or proposed</span>' : '';
    return `<li class="fr-row" id="gd-${esc(doc)}"><div class="fr-h"><a href="${frLink(doc)}" target="_blank" rel="noopener">${esc(title)}</a></div>
      <div class="gd-chips">${CHIP[f] ? `<span class="fr-chip gd-f ${CHIP[f][1]}" title="${esc(TIP[f])}">${CHIP[f][0]}</span>` : ''}${gone}${held.map(x => `<a class="fr-chip ${OUT[x[5]][1]}" href="#/${esc(x[8])}" title="${esc(x[10])} (${esc(courtName(x[7]))} ${x[9].slice(0, 4)})">${OUT[x[5]][0]} by a court (${x[9].slice(0, 4)})</a>`).join('')}</div>
      ${held.map(x => `<p class="gd-q"><b><i>${esc(x[10])}</i>:</b> “${esc(x[12])}”</p>`).join('')}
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
    </ul><p>A label reports the document’s words or type. Courts sometimes find that a document called guidance works as a binding rule and set it aside: <a href="${ROOT}/court">see the rulings</a>.</p></details>`;

  function view(seg, head) {
    const sub = (seg[2] || '').split('?')[0];
    if (sub === 'court') return courtView(head);
    if (sub === 'lists') return lists().then(L => L.view(head));
    const params = new URLSearchParams((location.hash.split('?')[1] || ''));
    const here = location.hash;
    const P = Object.fromEntries(['q', 'a', 'k', 'f', 's', 'y', 'c', 'u', 'd'].map(k => [k, (params.get(k) || '').trim()]));
    const refKey = P.c ? 'c:' + P.c : P.u ? 'u:' + P.u : '';
    return Promise.all([index(), refKey ? refsMap() : null, court().catch(() => null)]).then(([I, R, K]) => {
      if (location.hash !== here) return;
      const opts = (list, cur, all) => `<option value="">${all}</option>` + list.map(([v, l]) => `<option value="${esc(v)}"${String(v) === cur ? ' selected' : ''}>${esc(l)}</option>`).join('');
      const tally = (i, key) => I.rows.reduce((n, r) => n + (r[i] === key), 0);
      const years = [...new Set(I.rows.map(r => r[3].slice(0, 4)))];
      app.innerHTML = `<div class="fade-in">${head(`<a href="#/code">Statutes</a><span>/</span><span>Agency guidance</span>`, 'Agency guidance',
        `How federal agencies say they read and enforce the law: ${fmt(I.rows.length)} guidance documents, policy statements, interpretive rules and rulings announced in the Federal Register since ${esc(I.first)}, labelled by whether they bind anyone.`)}
        <section class="section fr-wrap">${legend}
          ${K ? `<p class="gd-court"><a href="${ROOT}/court">Guidance set aside in court: ${fmt(K.rows.length)} rulings</a></p>` : ''}
          <p class="gd-court"><a href="${ROOT}/lists">Agencies’ own lists: EPA, FDA, HUD, labor board and EEOC guidance</a></p>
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
          <p class="attrib">From the Federal Register (Office of the Federal Register, National Archives; public domain), as of ${esc(fmtDate(I.built))}. Titles open the notice on federalregister.gov, which links to the document. A label is set by a script from the notice’s words. Later changes to a document may not be shown, and guidance that agencies post only on their own sites isn’t here: some of it is on <a href="${ROOT}/lists">their own lists</a>.</p>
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
        el.insertAdjacentHTML('beforeend', rows.slice(shown, shown + 50).map(r => row(r, I, K)).join(''));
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
  /* a short list for a regulation's or statute's page: the rulings on guidance about it, then the newest documents that name it */
  function mountRef(el, key) {
    if (!el) return Promise.resolve();
    const put = (at, html) => { if (el.isConnected) { el.hidden = false; el.insertAdjacentHTML(at, html); } };
    const ruled = court().then(D => {
      const L = D.rows.filter(r => r[4].includes(key));
      if (L.length) put('afterbegin', `<details class="ag-cov"><summary>Guidance set aside in court (${fmt(L.length)})</summary><ul class="fr-list">${L.map(courtRow).join('')}</ul><p class="fr-meta">${caution} <a href="${ROOT}/court">All rulings</a></p></details>`);
    }).catch(() => {});
    const named = refsMap().then(R => R[key] && load('top', () => window.GD_TOP).then(T => {
      const list = R[key];
      const [k, t, s] = key.split(':');
      put('beforeend', `<details class="ag-cov"><summary>Agency guidance (${fmt(list.length)})</summary><ul class="fr-mini">${list.slice(0, 6).map(i => T[i]).map(r => `<li><a href="${href({ d: r[0] })}">${esc(r[1])}</a> <em>${CHIP[r[6]] ? CHIP[r[6]][0] : 'Withdrawal notice'}${r[5] === 'd' ? ', draft or proposed' : ''} · ${esc(fmtDate(r[3]))}</em></li>`).join('')}</ul>${list.length > 6 ? `<p><a href="${href({ [k]: `${t}:${s}` })}">All ${fmt(list.length)}</a></p>` : ''}</details>`);
    })).catch(() => {});
    const listed = lists().then(L => L.countFor(key)).then(x => x && Promise.all([ruled, named]).then(() =>
      put('beforeend', `<p class="fr-meta gd-listed"><a href="${esc(x.href)}">${fmt(x.n)} more document${x.n === 1 ? '' : 's'} on agencies’ own guidance lists</a></p>`))).catch(() => {});
    return Promise.all([ruled, named, listed]);
  }
  window.LexGuidance = { view, mountRef, _test: { row, courtRow, courtName, issued } };
})();
