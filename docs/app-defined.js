/* Words the courts have defined (#/defined, #/defined?w=<word>): the sentences of Supreme Court and courts of appeals opinions
   that say what a word or phrase means. Data: data/defined/ and site-data/defined-cir/ (scripts/build_defined_words.py). box(q) serves main search and the research assistant: a question about a
   word's meaning, or a search for exactly that word, gets its leading definitions. Loaded by app.js on first use. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, hashFor, loadData } = C, PAGE = 12;
  const FROM = { m: '', c: 'Concurring opinion', d: 'Dissenting opinion', x: 'Concurring in part, dissenting in part' };
  const index = () => loadData('defined/index', 'DEFINED').then(D => { D.at ||= new Map(D.t.map(r => [r[0], r[1]])); return D; });
  // the same for the courts of appeals, whose sentences are in storage by the word's first two letters
  const appeals = () => loadData('defined/cir', 'DEFINED_CIR_IX').then(D => { D.at ||= new Map(D.t.map(r => [r[0], r[1]])); return D; });
  const appealsOf = w => {
    const k = (w.replace(/[^a-z]/g, '_') + '_').slice(0, 2);
    return C.loadScriptOnce(C.bulkUrl(`defined-cir/${k}.js`)).then(() => window.DEFINED_CIR[k][w] || []);
  };
  // every word: [word, Supreme Court cases, appeals decisions]
  const both = () => Promise.all([index(), appeals().catch(() => ({ t: [], at: new Map(), c: 0 }))]).then(([S, A]) => S.all ||= {
    sc: S, cir: A, at: new Map([...S.at, ...A.t.filter(r => !S.at.has(r[0]))]),
    t: S.t.map(([w, n]) => [w, n, A.at.get(w) || 0]).concat(A.t.filter(r => !S.at.has(r[0])).map(([w, n]) => [w, 0, n])).sort((a, b) => a[0] < b[0] ? -1 : 1) });
  const CIR = { cadc: 'D.C. Cir.', cafc: 'Fed. Cir.', ca1: '1st Cir.', ca2: '2d Cir.', ca3: '3d Cir.' };
  const courtOf = id => { const c = id.split('/'); return c.length === 3 && /^ca/.test(c[0]) ? CIR[c[0]] || c[0].slice(2) + 'th Cir.' : ''; };
  const rowsOf = w => loadData('defined/' + w[0], 'DEFINED_' + w[0]).then(S => S[w] || []);
  const H = w => hashFor('defined', w ? { w } : {});

  // the word as the index files it: lower case, straight article and edge marks off, "employees" under "employee"
  function filed(D, q) {
    const w = q.toLowerCase().replace(/[“”"‘]/g, '').replace(/['’](?=\s|$)/g, '').replace(/\s+/g, ' ').trim().replace(/^(?:the|an?) /, '').replace(/[?.,;:]+$/, '');
    for (const x of [w, w.replace(/s$/, ''), w + 's', w.replace(/ies$/, 'y')]) if (x && D.at.has(x)) return x;
    return '';
  }

  // the sentence, with the defined word in bold where it first stands in quotation marks
  function mark(s, w) {
    const rx = new RegExp(`([“"‘]\\s?)(${w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/ /g, '\\s+')}\\w{0,2})(?![\\w])`, 'i'), m = rx.exec(s);
    return m ? `${esc(s.slice(0, m.index) + m[1])}<b>${esc(m[2])}</b>${esc(s.slice(m.index + m[0].length))}` : esc(s);
  }
  /* Opinions often repeat one definition. alike(rows, w) -> [[row, others that say the same], ...]: the words of the definition itself, without
     "is defined as", section numbers and the word being defined, are nearly the same, and both or neither are negative ("does not mean"). */
  const PLAIN = new Set('a an the of or and to in is as that by for with on be it its are was which this also have has we our court courts supreme congress statute statutes statutory act section sections title usc id see eg quoting citing internal quotation marks omitted alteration term terms word words phrase define defined defines defining definition mean means meant meaning include includes including refer refers ie under relevant part context used'.split(' '));
  function gist(text, w) {
    const own = new Set(w.split(/\W+/)), all = text.toLowerCase().replace(/[’']s\b/g, '').replace(/[[\]’'‘]/g, '').replace(/\b\d+ (?:u\.s\.c\.|u\.s\.|f\.\S*).*?(?=[“”"]|$)/g, ' ').match(/[a-z]+/g) || [];
    return { no: all.some(x => x === 'not' || x === 'neither' || x === 'cannot'), set: new Set(all.filter(x => x.length > 1 && !PLAIN.has(x) && !own.has(x))) };
  }
  function alike(R, w) {
    const out = [];
    for (const r of R) {
      const g = gist(r[4], w);
      const at = g.set.size < 3 ? null : out.find(([, , h]) => {
        if (h.no !== g.no || h.set.size < 3) return false;
        let n = 0; for (const x of g.set) if (h.set.has(x)) n++;
        const small = Math.min(g.set.size, h.set.size), all = g.set.size + h.set.size - n;
        return n / all >= 0.7 || small >= 6 && n / small >= 0.9 && n / all >= 0.5;
      });
      if (at) at[1].push(r); else out.push([r, [], g]);
    }
    return out.sort((a, b) => b[1].length - a[1].length);       // the most repeated first, else in the order given
  }
  const same = L => L.length ? `<details class="dw-same"><summary>The same definition in ${L.length === 1 ? 'another decision' : fmt(L.length) + ' other decisions'}</summary><ul>${L.map(([id, name, year, cite, , page]) => {
    const court = courtOf(id), link = `#/${court ? 'circuit' : 'case'}/${id}`;
    return `<li><a href="${esc(link)}${page ? `?tab=opinion&pg=${page}` : ''}">${esc(name)}</a> <span class="m">${[cite, court, year].filter(Boolean).map(x => esc(x)).join(' · ')}</span></li>`; }).join('')}</ul></details>` : '';
  function row(r, w, others) {
    const [id, name, year, cite, text, page, op, vol] = r, court = courtOf(id), link = `#/${court ? 'circuit' : 'case'}/${id}`;
    return `<li><a class="t" href="${esc(link)}">${esc(name)}</a>
      <div class="m">${[cite, court, year].filter(Boolean).map(x => esc(x)).join(' · ')}${FROM[op] ? ` · <b>${FROM[op]}</b>` : ''}</div>
      <p class="fap-pt">${mark(text, w)}${page ? ` <a class="usc-pg" href="${esc(link)}?tab=opinion&pg=${page}">${vol ? esc(vol) + ' at' : 'page'} ${page}</a>` : ''}</p>${others ? same(others) : ''}</li>`;
  }

  function view(params) {
    const asked = (params.get('w') || '').trim(), letter = /^[a-z]$/.test(params.get('l') || '') ? params.get('l') : '';
    document.title = `${asked ? `“${asked}”: ` : ''}Words the courts have defined · Lex Constitutio`;
    app.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/ask">Tools</a><span>/</span>${asked ? '<a href="#/defined">Words defined</a>' : '<span>Words defined</span>'}</div>
      <h1>Words the courts have defined</h1><p>Look up a word or phrase and read how the Supreme Court and the courts of appeals have defined it.</p></div>
      <div class="section fap-page"><form class="fap-form dw-form" role="search"><input type="search" id="dw-q" list="dw-l" maxlength="80" autocomplete="off" aria-label="Word or phrase" placeholder="For example: navigable waters" value="${esc(asked)}"><datalist id="dw-l"></datalist><button class="btn btn-primary">Look up</button></form>
      <div id="dw-out" aria-live="polite"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div>
      <p class="muted-line fap-note">A definition is written for one statute or question, and the same word can mean something else in another. Definitions are found by the wording of the sentence, so some are missing.</p></div>`;
    const form = app.querySelector('.dw-form'), box = app.querySelector('#dw-q'), out = app.querySelector('#dw-out');
    both().then(D => {
      if (!out.isConnected) return;
      box.oninput = () => {
        const v = box.value.toLowerCase().trim();
        app.querySelector('#dw-l').innerHTML = v ? D.t.filter(r => r[0].startsWith(v)).concat(D.t.filter(r => r[0].includes(' ' + v))).slice(0, 12).map(r => `<option value="${esc(r[0])}">`).join('') : '';
      };
      form.onsubmit = e => { e.preventDefault(); const v = box.value.trim(); if (v) location.hash = H(filed(D, v) || v); };
      const chips = L => L.map(r => `<a class="chip" href="${esc(H(r[0]))}">${esc(r[0])}${r[1] + r[2] > 1 ? ` <small>${fmt(r[1] + r[2])}</small>` : ''}</a>`).join('');
      if (!asked) {
        const letters = [...new Set(D.t.map(r => r[0][0]))], top = D.t.filter(r => r[0].length > 3).sort((a, b) => b[1] + b[2] - a[1] - a[2]).slice(0, 40).sort((a, b) => a[0] < b[0] ? -1 : 1);
        const mine = letter ? D.t.filter(r => r[0][0] === letter) : [], few = mine.filter(r => r[1] || r[2] > 1);
        out.innerHTML = `<div class="suggest dw-az" data-keep-scroll>${letters.map(l => `<a class="chip${l === letter ? ' on' : ''}"${l === letter ? ' aria-current="true"' : ''} href="${esc(hashFor('defined', { l }))}">${l.toUpperCase()}</a>`).join('')}</div>
          <h2>${letter ? letter.toUpperCase() : 'Defined most often'}</h2><div class="suggest dw-words">${chips(letter ? few : top)}</div>
          ${letter && few.length < mine.length ? `<button type="button" class="btn btn-ghost" id="dw-every">Show all ${fmt(mine.length)}, with those one appeals decision defines</button>` : ''}
          <p class="muted-line">${fmt(D.t.length)} words and phrases, from ${fmt(D.sc.c)} Supreme Court cases and ${fmt(D.cir.c)} appeals decisions. The number is how many define the word.</p>`;
        const b = out.querySelector('#dw-every');
        if (b) b.onclick = () => { out.querySelector('.dw-words').innerHTML = chips(mine); b.remove(); };
        return;
      }
      const w = filed(D, asked), stem = (w || asked.toLowerCase()).split(' ')[0];
      const near = D.t.filter(r => r[0] !== w && (` ${r[0]} `.includes(` ${w || asked.toLowerCase()} `) || r[0].startsWith(stem.slice(0, Math.max(5, stem.length - 2))))).slice(0, 14);
      const also = `<div class="dw-more">${near.length ? `<h2>Related words</h2><div class="suggest">${chips(near)}</div>` : ''}<h2>Look further</h2><div class="suggest">
        <a class="chip" href="${esc(hashFor('search', { type: 'mention', q: `"${w || asked}"` }))}">“${esc(w || asked)}” in opinions</a><a class="chip" href="${esc(hashFor('words', { q: w || asked }))}">Founding-era uses</a><a class="chip" href="${esc(hashFor('code', { q: w || asked }))}">U.S. Code</a></div></div>`;
      if (!w) { out.innerHTML = `<p>No opinion here defines “${esc(asked)}” in so many words.</p>${also}`; return; }
      const nSc = D.sc.at.get(w) || 0, nCir = D.cir.at.get(w) || 0, sections = [];
      const part = (head, R, n, unit) => {
        if (!R.length) return;
        const L = alike(R, w), some = R.length < n && unit === 'decision';
        sections.push([L, `<section><h2 class="dw-w">${head} <small>${fmt(n)} ${unit}${n === 1 ? '' : 's'}</small></h2><ol class="fap-list">${L.slice(0, PAGE).map(x => row(x[0], w, x[1])).join('')}</ol>${L.length > PAGE ? `<button type="button" class="btn btn-ghost">Show ${some ? 'the' : 'all'} ${fmt(L.length)}${some ? ' most cited' : ''}</button>` : ''}</section>`]);
      };
      return Promise.all([nSc ? rowsOf(w) : [], nCir ? appealsOf(w).catch(() => null) : []]).then(([S, A]) => {
        if (!out.isConnected) return;
        part('Supreme Court', S, nSc, 'case');
        part('Courts of appeals', A || [], nCir, 'decision');
        out.innerHTML = `<h2 class="dw-word">“${esc(w)}”</h2>${sections.map(x => x[1]).join('')}${A ? '' : '<p>The appeals courts’ definitions could not load. Try again in a moment.</p>'}${also}`;
        out.querySelectorAll('section').forEach((el, i) => {
          const b = el.querySelector('button');
          if (b) b.onclick = () => { el.querySelector('ol').innerHTML = sections[i][0].map(x => row(x[0], w, x[1])).join(''); b.remove(); };
        });
      });
    }).catch(() => { if (out.isConnected) out.innerHTML = '<p>The word list could not load. Try again in a moment.</p>'; });
  }

  /* the word a question asks the meaning of ("what does 'seaman' mean", "definition of burglary"), else the whole search when it is short */
  const ASK = /^(?:(?:what(?:'s| is| are)? )?(?:the )?(?:legal |statutory |ordinary |plain )?(?:definitions?|meanings?) of|define|what (?:does|do|did)|how (?:does|do|did|has|have) (?:the )?(?:supreme )?(?:court|courts) (?:define[ds]?|interpret(?:ed)?))\s+(.+?)(?:\s+(?:mean|means|refer to))?(?:\s+(?:in|under|for) .+)?\s*\??$/i;
  const boxed = (w, R, n, unit) => `<section class="fap-box" aria-label="Definitions"><h2>How opinions define “${esc(w)}”</h2><ol class="fap-list">${R.map(r => row(r, w)).join('')}</ol>
        <p><a class="link-arrow" href="${esc(H(w))}">${n > 1 ? `Definitions from ${fmt(n)} ${unit}s` : 'More on this word'} →</a></p></section>`;
  function box(q) {
    const s = q.replace(/’/g, "'").trim(), m = ASK.exec(s), w0 = m ? m[1] : s;
    if (w0.split(/\s+/).length > 7 || /\d|\sv\.?\s/.test(w0)) return Promise.resolve('');
    return index().then(D => {
      const w = filed(D, w0), n = D.at.get(w) || 0;
      if (!w && m) return appeals().then(A => {       // only the appeals courts have defined it
        const v = filed(A, w0);
        return v ? appealsOf(v).then(R => boxed(v, R.slice(0, 3), A.at.get(v), 'decision')) : '';
      });
      if (!w || !m && n < 2) return '';
      return rowsOf(w).then(R => boxed(w, R.slice(0, m ? 3 : 2), n, 'case'));
    }).catch(() => '');
  }
  /* for the article writer: {w, rows} of the definitions in opinions of the court that can be cited to a reporter, the Supreme Court's
     first, when q is a defined word or asks what one means; else null. A row's court is '' for the Supreme Court. */
  function quotes(q, max) {
    const s = q.replace(/’/g, "'").trim(), m = ASK.exec(s), w0 = m ? m[1] : s;
    if (w0.split(/\s+/).length > 7 || /\d|\sv\.?\s/.test(w0)) return Promise.resolve(null);
    return both().then(D => {
      const w = filed(D, w0);
      if (!w) return null;
      return Promise.all([D.sc.at.has(w) ? rowsOf(w) : [], D.cir.at.has(w) ? appealsOf(w).catch(() => []) : []]).then(([S, A]) => {
        const seen = new Set(), same = t => t.toLowerCase().replace(/[^a-z]/g, '');
        const rows = S.concat(A).filter(r => r[6] === 'm' && /^\d+ /.test(r[3]) && !seen.has(same(r[4])) && seen.add(same(r[4]))).slice(0, max || 4)
          .map(([id, name, year, cite, text, page, , vol]) => ({ id, name, year: String(year || ''), cite, text, page: vol ? '' : page || '', court: courtOf(id) }));
        return rows.length ? { w, rows } : null;
      });
    }).catch(() => null);
  }
  /* on an appeals decision's own Overview: the words it defines, from site-data/defined-by/ */
  function mount(el, id) {
    let h = 0; for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) % 65521;   // shard() in scripts/build_parentheticals.py
    const k = h % 512 % 128;
    return C.loadScriptOnce(C.bulkUrl(`defined-by/${k}.js`)).then(() => {
      const L = (window.DEFINED_BY[k] || {})[id];
      if (!L || !el || !el.isConnected) return;
      const li = ([w, text, page, op], i) => `<li${i > 2 ? ' hidden' : ''}><p>${mark(text, w)}</p>
        <div class="m"><a href="${esc(H(w))}">How courts define “${esc(w)}”</a>${page ? ` · <a href="#/circuit/${esc(id)}?tab=opinion&pg=${page}">page ${page}</a>` : ''}${FROM[op] ? ` · ${FROM[op]}` : ''}</div></li>`;
      el.className = 'described';
      el.innerHTML = `<h2>${L.length === 1 ? 'A word' : 'Words'} this decision defines</h2><ul>${L.map(li).join('')}</ul>${L.length > 3 ? `<button type="button" class="btn btn-ghost btn-sm">Show all ${L.length}</button>` : ''}`;
      const b = el.querySelector('button');
      if (b) b.onclick = () => { el.querySelectorAll('li[hidden]').forEach(l => { l.hidden = false; }); b.remove(); };
      el.hidden = false;
    }).catch(() => {});
  }
  window.LexDefined = { mount, view, box, quotes, _ask: ASK, _alike: alike };
})();
