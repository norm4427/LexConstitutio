/* State by state: the leading decision of each state on one question, from the full text of the state opinions
   (LexText.state, app-search-text.js). #/search?type=stateop&by=state&q=... (app-search.js); the research assistant
   uses the same reading of a question for one state (app-assistant.js).
   A question in plain words asks for opinions with all of its words, in their usual forms, in one paragraph; quotes and
   connectors are taken as written (app-boolean.js). */
(function () {
  'use strict';
  const C = window.LexCore, esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const fmt = n => Number(n).toLocaleString('en-US'), T = () => window.LexText.state;
  const ready = () => Promise.all([C.loadScriptOnce('app-search-text.js'), C.loadScriptOnce('app-boolean.js')]).then(() => T().ensure());
  // words that frame a question about a state's law but don't say what it is about
  const LOOSE = new Set('without state states law laws court courts supreme constitution constitutional constitutionally allow allows allowed permit permits permitted require requires required recognize recognizes recognized protect protects protected legal illegal lawful unlawful right rights rule rules ruled say says said decide decided hold held case cases decision decisions violate violates need needs get use uses apply applies during after before admissible valid enough'.split(' '));
  /* the words to look for, six at most: "same-sex" and other hyphenated pairs stay together, as a phrase */
  const PAIR = /\b[a-z]{2,}(?:-[a-z]{2,})+\b/gi;
  function wordsOf(q) {
    const pairs = [...new Set((q.match(PAIR) || []).map(x => x.toLowerCase()))], all = T().parse(q.replace(PAIR, ' ')).words, w = all.filter(x => !LOOSE.has(x));
    return pairs.concat(w.length || pairs.length ? w : all).slice(0, 6);
  }

  // the index holds words as written, so each is asked for in its usual forms ("draw" also as draws, drawn, drawing)
  const one = w => /[^s]s$/.test(w) && w.length > 4 ? w.replace(/ies$/, 'y').replace(/(ch|sh|x|ss)es$/, '$1').replace(/s$/, '') : w;
  function forms(w) {
    if (w.includes('-')) return w.split('-');
    const x = one(w);
    return [...new Set([w, x, ...(/[^aeiou]y$/.test(x) ? ['ies', 'ied'].map(e => x.slice(0, -1) + e) : /e$/.test(x) ? ['s', 'd'].map(e => x + e).concat(x.slice(0, -1) + 'ing')
      : ['s', 'ed', 'ing', ...(/w$/.test(x) ? ['n'] : [])].map(e => x + e))])];
  }
  /* reader(words) -> what turns some of the words into a search: ast(ask), typed(ask) as a reader would write it ("landlord! /p evict!"),
     fewer(ask) without the commonest of them */
  async function reader(words) {
    const X = T(), F = new Map(words.map(w => [w, forms(w)]));
    await X.load([...F.values()].flat());
    const df = w => (X.list(w) || { df: 0 }).df, n = w => w.includes('-') ? Math.min(...F.get(w).map(df).filter(Boolean)) : F.get(w).reduce((a, x) => a + df(x), 0);
    const root = w => { if (w.includes('-')) return `"${w}"`; const L = F.get(w).filter(x => x === w || df(x)); return L.length > 1 ? `(${L.join(' OR ')})` : L[0]; };
    const typed = w => { if (w.includes('-')) return `"${w}"`; const x = one(w).replace(/e$/, ''); return x.length > 3 ? x + '!' : one(w); };
    return { ast: ask => window.LexBool.parse(ask.map(root).join(' /p ')), typed: ask => ask.map(typed).join(' /p '),
      fewer: ask => { const common = ask.reduce((a, b) => n(b) > n(a) ? b : a); return ask.filter(w => w !== common); } };
  }
  const isHigh = h => { const c = (T().FT.courts || {})[h.loc.split('/')[0]]; return !!c && c[3] === 'high'; };
  // near the top alike, the state's highest court goes first
  const highFirst = list => list.map((h, i) => [i - (isHigh(h) ? 2.5 : 0), h]).sort((a, b) => a[0] - b[0]).map(x => x[1]);

  /* One state's decisions on a question: { list: up to three, with excerpts, typed: the search a reader could go on with } */
  async function inState(st, text) {
    await ready();
    const X = T(), words = wordsOf(text), filters = { st }, L = [];
    if (!words.length) return { list: L, typed: '' };
    const R = await reader(words);
    let ask = words, typed = '';
    // opinions with every word in one paragraph; when few, those without the commonest word (of five or more words, the two commonest)
    for (let k = 0; k < (words.length > 4 ? 3 : 2) && L.length < (k > 1 ? 1 : 3) && ask.length && (ask.length > 1 || words.length === 1); k++) {
      const ast = R.ast(ask), hits = await X.bool(ast, { limit: 8, filters });
      let got = highFirst(hits.list || []).slice(0, 6);
      // the highest court has its say when only lower courts are near the top
      if (got.length && !k && !got.slice(0, 3).some(isHigh)) got = ((await X.bool(ast, { limit: 1, filters: { st, level: 'high' } })).list || []).slice(0, 1).concat(got);
      const at = new Map(got.map((h, i) => [h.id, i]));
      await X.snippets(got, ask.join(' '), { n: 7, bool: ast, filters });
      got.sort((a, b) => at.get(a.id) - at.get(b.id));
      for (const h of got) if (!L.some(x => x.id === h.id)) L.push(h);
      if (got.length) typed = typed || R.typed(ask);
      ask = R.fewer(ask);
    }
    return { list: L.slice(0, 3), typed };
  }

  /* Every state: { say, typed, states: [{ st, n, exact, rows }], ast, words } ; rows are the state's candidates, best first */
  async function survey(q, filters) {
    await ready();
    const X = T(), B = window.LexBool, spans = Object.values(X.FT.courts);
    const byState = hits => {
      const m = new Map();
      for (const c of hits.rows || []) {
        const k = spans.find(s => c.d >= s[0] && c.d < s[1]);
        if (k) (m.get(k[2]) || m.set(k[2], []).get(k[2])).push(c);
      }
      return m;
    };
    let ast = null, extra = [];
    if (B.detect(q)) { ast = B.parse(q); if (!B.retrieval(ast)) throw Error('Include at least one word to look for outside NOT.'); }
    else { const ph = X.phrases(q); if (ph) { ast = B.parse(ph.q); extra = ph.extra; } }
    if (ast) {
      const hits = await X.bool(ast, { limit: 1, filters, extra });
      if (!hits.rows) throw Error(`${hits.common.map(w => `“${w.replace(/"/g, '')}”`).join(' and ')} ${hits.common.length > 1 ? 'are' : 'is'} in too many opinions to compare the states. Add a less common word.`);
      return { say: B.explain(ast), typed: q, ast, hits, words: '', map: byState(hits) };
    }
    const words = wordsOf(q);
    if (!words.length) throw Error('Enter words that say what the question is about.');
    const R = await reader(words);
    let best = null;
    for (let ask = words, k = 0; k < 2 && ask.length && (ask.length > 1 || words.length === 1); k++, ask = R.fewer(ask)) {
      const a = R.ast(ask), hits = await X.bool(a, { limit: 1, filters }), map = byState(hits);
      if (!best || map.size) best = { say: ask.length > 1 ? `${ask.slice(0, -1).join(', ')} and ${ask.at(-1)} in one paragraph` : ask[0], typed: R.typed(ask), ast: a, hits, words: ask.join(' '), map };
      if (map.size >= 12) break;      // enough states to compare; otherwise the commonest word goes
    }
    return best;
  }
  /* the decision to show for one state: the best few candidates are read until one has the passage */
  async function leading(S, rows, filters) {
    const X = T(), some = rows.slice(0, 3), courts = X.FT.courts;
    const spans = Object.values(courts).filter(c => c[3] === 'high'), hi = rows.find(c => spans.some(s => c.d >= s[0] && c.d < s[1]));
    // the highest court speaks for the state when its best decision comes close
    const first = hi && hi.score > 0.6 * rows[0].score;
    if (first && !some.includes(hi)) some.push(hi);
    for (let at = 0, tries = 0; tries < 4 && at < rows.length; tries++) {
      const batch = tries ? rows.slice(at, at + 4) : some;
      at = tries ? at + 4 : 3;
      const list = await S.hits.pick(batch.map(c => ({ ...c })), 8).next();
      for (const h of !tries && first ? list.filter(isHigh).concat(list.filter(x => !isHigh(x))) : list) {
        const got = [h];
        await X.snippets(got, S.words, { n: 1, bool: S.ast, filters });
        if (got.length) return got[0];
      }
    }
    return null;
  }
  // what later courts did with it (site-data/state-treat, scripts/build_state_citator.py)
  async function mark(loc) {
    const [st, y, id] = loc.split('/'), k = `${st}-${y.slice(0, 3)}0`;
    window.STATE_TREAT = window.STATE_TREAT || {};
    if (!window.STATE_TREAT[k]) await C.loadScriptOnce(`${C.bulkUrl(`state-treat/${k}.js`)}?v=${window.LC_VER || ''}`).catch(() => {});
    const t = (window.STATE_TREAT[k] || {})[id];
    return t && t[0] !== 'g' ? t : null;
  }

  async function mount(root, q, filters) {
    const status = root.querySelector('[role=status]'), box = root.querySelector('.sbs-list'), csv = root.querySelector('[data-csv]');
    if (!q) {
      status.innerHTML = 'Enter a question to see the leading decision of each state on it. Try ' + ['good faith exception to the exclusionary rule', 'same-sex marriage', 'juvenile confession without a parent', 'school funding equality']
        .map(x => `<a class="chip" href="${esc(C.hashFor('search', { type: 'stateop', by: 'state', q: x }))}">${esc(x)}</a>`).join(' ');
      return;
    }
    status.textContent = 'Looking through the decisions of every state…';
    let S;
    try { S = await survey(q, filters); } catch (e) {
      status.textContent = /https?:\/\/|Failed to fetch|NetworkError|load/i.test(e.message) ? 'The opinion text couldn’t load. Try searching again.' : e.message; return;
    }
    if (!root.isConnected) return;
    const all = [...new Set(Object.values(T().FT.courts).map(c => c[2]))].sort(), have = all.filter(s => S.map.has(s)), none = all.filter(s => !S.map.has(s));
    const dated = filters.after || filters.before, exact = S.hits.exact;
    const link = st => C.hashFor('search', { type: 'stateop', q: S.typed, st, level: filters.level, after: filters.after, before: filters.before });
    const dc = have.includes('District of Columbia'), ns = have.length - dc;
    const who = have.length === all.length ? 'Every state has' : !ns ? 'D.C. has' : `${ns} state${ns === 1 ? '' : 's'}${dc ? ' and D.C. have' : ns === 1 ? ' has' : ' have'}`;
    status.innerHTML = have.length ? `<b>${who} decisions ${exact ? 'with' : 'that may have'}</b> <span class="sx-tc">${esc(S.say)}</span>` : 'No state decision has these words together. Try fewer words.';
    box.innerHTML = have.map(st => { const n = S.map.get(st).length;
      return `<li data-st="${esc(st)}"><div class="sbs-st"><h3>${esc(st)}</h3><a href="${esc(link(st))}" title="${exact && !dated ? 'Decisions that match' : 'Decisions that could match; each is read when you open the list'}">${exact && !dated ? '' : 'up to '}${fmt(n)} decision${n === 1 ? '' : 's'}</a></div><div class="sbs-b"><p class="muted-line">Reading…</p></div></li>`; }).join('');
    if (none.length) box.insertAdjacentHTML('afterend', `<p class="sx-op-source sbs-none"><b>Nothing found in</b> ${none.map(esc).join(', ')}.</p>`);
    csv.hidden = !have.length;
    const done = new Map();
    // each state's opinions are read when its row comes near the screen
    const fill = li => {
      const st = li.dataset.st;
      if (!done.has(st)) done.set(st, leading(S, S.map.get(st), filters).then(async h => {
        const b = li.querySelector('.sbs-b');
        if (!h) { b.innerHTML = `<p class="muted-line">No match in the decisions read. <a href="${esc(link(st))}">Read more of them →</a></p>`; return null; }
        const t = await mark(h.loc);
        b.innerHTML = `<a class="sbs-t" href="${esc(h.href)}">${esc(h.title)}</a><div class="sbs-m">${esc(h.meta)}${t ? ` · <span class="sbs-flag sbs-${esc(t[0])}">${esc(t[1])}</span>` : ''}</div><p class="sbs-p">${h.snip}</p>`;
        return { ...h, t };
      }).catch(() => { done.delete(st); li.querySelector('.sbs-b').innerHTML = '<p class="muted-line">This decision couldn’t load.</p>'; return null; }));
      return done.get(st);
    };
    const rows = [...box.children];
    if (window.IntersectionObserver) {
      const io = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) { io.unobserve(e.target); fill(e.target); } }, { rootMargin: '500px 0px' });
      rows.forEach(li => io.observe(li));
    } else rows.forEach(fill);
    csv.onclick = async () => {
      const label = csv.textContent;
      csv.disabled = true;
      let i = 0, k = 0;
      await Promise.all([1, 2, 3, 4].map(async () => { while (i < rows.length) { await fill(rows[i++]); csv.textContent = `Reading ${++k} of ${rows.length} states…`; } }));
      const cell = x => `"${String(x == null ? '' : x).replace(/^([=+@-])/, "'$1").replace(/"/g, '""')}"`, plain = h => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent.trim(); };
      const lines = [['State', 'Decision', 'Court', 'Citation', 'Date', 'Opinion', 'Later treatment', 'Passage', 'Link', 'Decisions that match or could match'].map(cell).join(',')];
      for (const li of rows) {
        const h = await done.get(li.dataset.st); if (!h) continue;
        const p = h.meta.split(' · '), at = p.findIndex(x => /^\d{4}-\d\d-\d\d$/.test(x));
        lines.push([li.dataset.st, h.title, p[0], at > 1 ? p.slice(1, at).join(', ') : '', at > 0 ? p[at] : '', p.slice(at + 1).join(', '), h.t ? h.t[1] : '', plain(h.snip), location.origin + '/' + h.href, S.map.get(li.dataset.st).length].map(cell).join(','));
      }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }));
      a.download = 'state-by-state.csv'; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      csv.textContent = label; csv.disabled = false;
    };
  }
  const html = () => `<p role="status">Looking through the decisions of every state…</p><ol class="sbs-list"></ol>
    <p><button class="btn btn-ghost btn-sm" type="button" data-csv hidden>Download as a spreadsheet (CSV)</button></p>
    <p class="sx-op-source">One decision for each state, chosen by how closely it matches your words, with preference for the state’s highest court. It may not be the state’s latest or controlling word. Decisions on a constitutional question, from CourtListener (Free Law Project); public domain.</p>`;

  window.LexSurvey = { mount, html, inState, _forms: forms };
})();
