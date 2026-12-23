/* Words the Court has defined (#/defined, #/defined?w=<word>): the sentences of opinions that say what a word or phrase means.
   Data: data/defined/ (scripts/build_defined_words.py). box(q) serves main search and the research assistant: a question about a
   word's meaning, or a search for exactly that word, gets its leading definitions. Loaded by app.js on first use. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc, fmt, hashFor, loadData } = C, PAGE = 12;
  const FROM = { m: '', c: 'Concurring opinion', d: 'Dissenting opinion', x: 'Concurring in part, dissenting in part' };
  const index = () => loadData('defined/index', 'DEFINED').then(D => { D.at ||= new Map(D.t.map(r => [r[0], r[1]])); return D; });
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
  function row(r, w) {
    const [id, name, year, cite, text, page, op, vol] = r, link = `#/case/${id}`;
    return `<li><a class="t" href="${esc(link)}">${esc(name)}</a>
      <div class="m">${[cite, year].filter(Boolean).map(x => esc(x)).join(' · ')}${FROM[op] ? ` · <b>${FROM[op]}</b>` : ''}</div>
      <p class="fap-pt">${mark(text, w)}${page ? ` <a class="usc-pg" href="${esc(link)}?tab=opinion&pg=${page}">${vol ? esc(vol) + ' at' : 'page'} ${page}</a>` : ''}</p></li>`;
  }

  function view(params) {
    const asked = (params.get('w') || '').trim(), letter = /^[a-z]$/.test(params.get('l') || '') ? params.get('l') : '';
    document.title = `${asked ? `“${asked}”: ` : ''}Words the Court has defined · Lex Constitutio`;
    app.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/ask">Tools</a><span>/</span>${asked ? '<a href="#/defined">Words defined</a>' : '<span>Words defined</span>'}</div>
      <h1>Words the Court has defined</h1><p>Look up a word or phrase and read how Supreme Court opinions have defined it.</p></div>
      <div class="section fap-page"><form class="fap-form dw-form" role="search"><input type="search" id="dw-q" list="dw-l" maxlength="80" autocomplete="off" aria-label="Word or phrase" placeholder="For example: navigable waters" value="${esc(asked)}"><datalist id="dw-l"></datalist><button class="btn btn-primary">Look up</button></form>
      <div id="dw-out" aria-live="polite"><p class="muted-line"><span class="spinner sm"></span> Loading…</p></div>
      <p class="muted-line fap-note">A definition is written for one statute or question, and the same word can mean something else in another. Definitions are found by the wording of the sentence, so some are missing.</p></div>`;
    const form = app.querySelector('.dw-form'), box = app.querySelector('#dw-q'), out = app.querySelector('#dw-out');
    index().then(D => {
      if (!out.isConnected) return;
      box.oninput = () => {
        const v = box.value.toLowerCase().trim();
        app.querySelector('#dw-l').innerHTML = v ? D.t.filter(r => r[0].startsWith(v)).concat(D.t.filter(r => r[0].includes(' ' + v))).slice(0, 12).map(r => `<option value="${esc(r[0])}">`).join('') : '';
      };
      form.onsubmit = e => { e.preventDefault(); const v = box.value.trim(); if (v) location.hash = H(filed(D, v) || v); };
      const chips = L => L.map(r => `<a class="chip" href="${esc(H(r[0]))}">${esc(r[0])}${r[1] > 1 ? ` <small>${r[1]}</small>` : ''}</a>`).join('');
      if (!asked) {
        const letters = [...new Set(D.t.map(r => r[0][0]))], top = D.t.filter(r => r[0].length > 3).sort((a, b) => b[1] - a[1]).slice(0, 40).sort((a, b) => a[0] < b[0] ? -1 : 1);
        out.innerHTML = `<div class="suggest dw-az" data-keep-scroll>${letters.map(l => `<a class="chip${l === letter ? ' on' : ''}"${l === letter ? ' aria-current="true"' : ''} href="${esc(hashFor('defined', { l }))}">${l.toUpperCase()}</a>`).join('')}</div>
          <h2>${letter ? letter.toUpperCase() : 'Defined most often'}</h2><div class="suggest dw-words">${chips(letter ? D.t.filter(r => r[0][0] === letter) : top)}</div>
          <p class="muted-line">${fmt(D.t.length)} words and phrases, from ${fmt(D.c)} cases. The number is how many cases define the word.</p>`;
        return;
      }
      const w = filed(D, asked), stem = (w || asked.toLowerCase()).split(' ')[0];
      const near = D.t.filter(r => r[0] !== w && (` ${r[0]} `.includes(` ${w || asked.toLowerCase()} `) || r[0].startsWith(stem.slice(0, Math.max(5, stem.length - 2))))).slice(0, 14);
      const also = `<div class="dw-more">${near.length ? `<h2>Related words</h2><div class="suggest">${chips(near)}</div>` : ''}<h2>Look further</h2><div class="suggest">
        <a class="chip" href="${esc(hashFor('search', { type: 'mention', court: 'scotus', q: `"${w || asked}"` }))}">“${esc(w || asked)}” in opinions</a><a class="chip" href="${esc(hashFor('words', { q: w || asked }))}">Founding-era uses</a><a class="chip" href="${esc(hashFor('code', { q: w || asked }))}">U.S. Code</a></div></div>`;
      if (!w) { out.innerHTML = `<p>No opinion here defines “${esc(asked)}” in so many words.</p>${also}`; return; }
      rowsOf(w).then(R => {
        if (!out.isConnected) return;
        const cases = new Set(R.map(r => r[0])).size;
        out.innerHTML = `<h2 class="dw-w">“${esc(w)}” <small>${fmt(cases)} case${cases === 1 ? '' : 's'}</small></h2><ol class="fap-list">${R.slice(0, PAGE).map(r => row(r, w)).join('')}</ol>${R.length > PAGE ? `<button type="button" class="btn btn-ghost" id="dw-all">Show all ${fmt(R.length)}</button>` : ''}${also}`;
        const b = out.querySelector('#dw-all');
        if (b) b.onclick = () => { out.querySelector('.fap-list').innerHTML = R.map(r => row(r, w)).join(''); b.remove(); };
      });
    }).catch(() => { if (out.isConnected) out.innerHTML = '<p>The word list could not load. Try again in a moment.</p>'; });
  }

  /* the word a question asks the meaning of ("what does 'seaman' mean", "definition of burglary"), else the whole search when it is short */
  const ASK = /^(?:(?:what(?:'s| is| are)? )?(?:the )?(?:legal |statutory |ordinary |plain )?(?:definitions?|meanings?) of|define|what (?:does|do|did)|how (?:does|do|did|has|have) (?:the )?(?:supreme )?(?:court|courts) (?:define[ds]?|interpret(?:ed)?))\s+(.+?)(?:\s+(?:mean|means|refer to))?(?:\s+(?:in|under|for) .+)?\s*\??$/i;
  function box(q) {
    const s = q.replace(/’/g, "'").trim(), m = ASK.exec(s), w0 = m ? m[1] : s;
    if (w0.split(/\s+/).length > 7 || /\d|\sv\.?\s/.test(w0)) return Promise.resolve('');
    return index().then(D => {
      const w = filed(D, w0), n = D.at.get(w) || 0;
      if (!w || !m && n < 2) return '';
      return rowsOf(w).then(R => `<section class="fap-box" aria-label="Definitions"><h2>How opinions define “${esc(w)}”</h2><ol class="fap-list">${R.slice(0, m ? 3 : 2).map(r => row(r, w)).join('')}</ol>
        <p><a class="link-arrow" href="${esc(H(w))}">${n > 1 ? `Definitions from ${fmt(n)} cases` : 'More on this word'} →</a></p></section>`);
    }).catch(() => '');
  }
  window.LexDefined = { view, box, _ask: ASK };
})();
