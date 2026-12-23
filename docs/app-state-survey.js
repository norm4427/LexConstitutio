/* State by state, and circuit by circuit: the leading decision of each court on one question, from the full text of the
   opinions (LexText.state and LexText, app-search-text.js). #/search?type=stateop&by=state&q=... and
   #/search?type=mention&by=circuit&q=... (app-search.js); the research assistant uses the same reading of a question for
   one state (app-assistant.js).
   A question in plain words asks for opinions with all of its words, in their usual forms, in one paragraph; quotes and
   connectors are taken as written (app-boolean.js). */
(function () {
  'use strict';
  const C = window.LexCore, esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const fmt = n => Number(n).toLocaleString('en-US'), T = () => window.LexText.state;
  const ready = (X = T) => Promise.all([C.loadScriptOnce('app-search-text.js'), C.loadScriptOnce('app-boolean.js')]).then(() => X().ensure());
  const CIRC = [['ca1', 'First Circuit'], ['ca2', 'Second Circuit'], ['ca3', 'Third Circuit'], ['ca4', 'Fourth Circuit'], ['ca5', 'Fifth Circuit'], ['ca6', 'Sixth Circuit'], ['ca7', 'Seventh Circuit'],
    ['ca8', 'Eighth Circuit'], ['ca9', 'Ninth Circuit'], ['ca10', 'Tenth Circuit'], ['ca11', 'Eleventh Circuit'], ['cadc', 'D.C. Circuit'], ['cafc', 'Federal Circuit']];
  /* what is compared. courts(FT): [first, end, name, 1 for a state's highest court]; best(hit): decisions that go first when they match about as well */
  const MODES = {
    state: { X: T, type: 'stateop', courts: FT => Object.values(FT.courts).map(c => [c[0], c[1], c[2], c[3] === 'high' ? 1 : 0]), order: names => names.sort(), best: h => isHigh(h), to: name => ({ st: name }),
      head: 'State', who: have => { const dc = have.includes('District of Columbia'), n = have.length - dc; return !n ? 'D.C. has' : `${n} state${n === 1 ? '' : 's'}${dc ? ' and D.C. have' : n === 1 ? ' has' : ' have'}`; }, every: 'Every state has',
      ask: 'Enter a question to see the leading decision of each state on it.', eg: ['good faith exception to the exclusionary rule', 'same-sex marriage', 'juvenile confession without a parent', 'school funding equality'],
      note: 'One decision for each state, chosen by how closely it matches your words, with preference for the state’s highest court. It may not be the state’s latest or controlling word. Decisions on a constitutional question, from CourtListener (Free Law Project); public domain.' },
    circuit: { X: () => window.LexText, type: 'mention', courts: FT => [[0, FT.counts.scotus, 'Supreme Court', 0], ...CIRC.filter(([k]) => FT.circuits[k]).map(([k, n]) => [...FT.circuits[k], n, 0])], order: names => names,
      // a published opinion speaks for the circuit before one in the Federal Appendix or without a reporter
      best: h => h.kind === 0 || / F\. ?(?:2d|3d|4th) \d/.test(h.meta), to: name => ({ court: name === 'Supreme Court' ? 'scotus' : (CIRC.find(c => c[1] === name) || [])[0] }),
      head: 'Court', who: have => { const sc = have.includes('Supreme Court'), n = have.length - sc; return !n ? 'The Supreme Court has' : `${sc ? 'The Supreme Court and ' : ''}${n} circuit${n === 1 ? '' : 's'}${sc || n > 1 ? ' have' : ' has'}`; }, every: 'The Supreme Court and every circuit have',
      ask: 'Enter a question to see the leading decision of each circuit on it.', eg: ['border search of a cell phone', 'right to record police', 'legislative prayer', 'public employee social media speech'],
      note: 'One decision for each court, chosen by how closely it matches your words, with preference for published opinions. It may not be the circuit’s latest or controlling word. Text from Harvard’s Caselaw Access Project, the Supreme Court and CourtListener (Free Law Project).' }
  };
  // words that frame a question about a state's law but don't say what it is about
  const LOOSE = new Set('without state states law laws court courts supreme constitution constitutional constitutionally allow allows allowed permit permits permitted require requires required recognize recognizes recognized protect protects protected legal illegal lawful unlawful right rights rule rules ruled say says said decide decided hold held case cases decision decisions violate violates need needs get use uses apply applies during after before admissible valid enough'.split(' '));
  /* the words to look for, six at most: "same-sex" and other hyphenated pairs stay together, as a phrase */
  const PAIR = /\b[a-z]{2,}(?:-[a-z]{2,})+\b/gi;
  function wordsOf(q, X = T()) {
    const pairs = [...new Set((q.match(PAIR) || []).map(x => x.toLowerCase()))], all = X.parse(q.replace(PAIR, ' ')).words, w = all.filter(x => !LOOSE.has(x));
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
  async function reader(words, X = T()) {
    const F = new Map(words.map(w => [w, forms(w)]));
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

  // published opinions of the courts of appeals first, the same way
  const publishedFirst = list => list.map((h, i) => [i - (MODES.circuit.best(h) ? 2.5 : 0), h]).sort((a, b) => a[0] - b[0]).map(x => x[1]);

  /* The decisions on a question, from one state ({ st }), every state, or the courts of appeals (by 'circuit', { court }):
     { list: up to max, with excerpts, typed: the search a reader could go on with } */
  async function leaders(by, filters, text, max = 3) {
    await ready(MODES[by].X);
    const X = MODES[by].X(), state = by === 'state', order = state ? highFirst : publishedFirst, L = [];
    if (window.LexBool.detect(text)) {      // quotes and connectors, as written
      const ast = window.LexBool.parse(text), hits = window.LexBool.retrieval(ast) ? await X.bool(ast, { limit: max * 3, filters }) : {}, got = (hits.list || []).slice();
      await X.snippets(got, '', { n: max * 2, bool: ast, filters });
      return { list: order(got).slice(0, max), typed: text };
    }
    const words = wordsOf(text, X);
    if (!words.length) return { list: L, typed: '' };
    const R = await reader(words, X);
    let ask = words, typed = '';
    // opinions with every word in one paragraph; when few, those without the commonest word (of five or more words, the two commonest)
    for (let k = 0; k < (words.length > 4 ? 3 : 2) && L.length < (k > 1 ? 1 : max) && ask.length && (ask.length > 1 || words.length === 1); k++) {
      const ast = R.ast(ask), hits = await X.bool(ast, { limit: max + 5, filters });
      let got = order(hits.list || []).slice(0, max * 2);
      // the highest court has its say when only lower courts are near the top
      if (state && got.length && !k && !got.slice(0, 3).some(isHigh)) got = ((await X.bool(ast, { limit: 3, filters: { ...filters, level: 'high' } })).list || []).slice(0, 3).concat(got);
      const at = new Map(got.map((h, i) => [h.id, i]));
      await X.snippets(got, ask.join(' '), { n: max * 2 + 3, bool: ast, filters });
      got.sort((a, b) => at.get(a.id) - at.get(b.id));
      for (const h of got) if (!L.some(x => x.id === h.id)) L.push(h);
      if (got.length) typed = typed || R.typed(ask);
      ask = R.fewer(ask);
    }
    return { list: L.slice(0, max), typed };
  }
  /* A question in plain words as a search that every match has to satisfy (app-follow-search.js): { ast, words }, or null */
  async function every(text, X) {
    const words = wordsOf(text, X);
    if (!words.length) return null;
    const R = await reader(words, X), ask = words.length > 4 ? R.fewer(words) : words;
    return { ast: R.ast(ask), words: ask };
  }
  // plain words as a reader would write them with connectors, every one in the same paragraph: "student! /p speech!"
  async function typed(text, X) {
    const words = wordsOf(text, X);
    if (!words.length) throw Error('Enter a word that says what to look for.');
    return (await reader(words, X)).typed(words);
  }
  const inState = (st, text) => leaders('state', { st }, text);

  /* Every state or circuit: { say, typed, ast, hits, words, map: court's name -> its candidates, best first } */
  async function survey(q, filters, mode) {
    await ready(mode.X);
    const X = mode.X(), B = window.LexBool, spans = mode.courts(X.FT);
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
      if (!hits.rows) throw Error(`${hits.common.map(w => `“${w.replace(/"/g, '')}”`).join(' and ')} ${hits.common.length > 1 ? 'are' : 'is'} in too many opinions to compare the courts. Add a less common word.`);
      return { say: B.explain(ast), typed: q, ast, hits, words: '', map: byState(hits) };
    }
    const words = wordsOf(q, X);
    if (!words.length) throw Error('Enter words that say what the question is about.');
    const R = await reader(words, X);
    let best = null;
    for (let ask = words, k = 0; k < 2 && ask.length && (ask.length > 1 || words.length === 1); k++, ask = R.fewer(ask)) {
      const a = R.ast(ask), hits = await X.bool(a, { limit: 1, filters }), map = byState(hits);
      if (!best || map.size) best = { say: ask.length > 1 ? `${ask.slice(0, -1).join(', ')} and ${ask.at(-1)} in one paragraph` : ask[0], typed: R.typed(ask), ast: a, hits, words: ask.join(' '), map };
      if (map.size >= (mode === MODES.state ? 12 : 8)) break;      // enough courts to compare; otherwise the commonest word goes
    }
    return best;
  }
  /* the decision to show for one court: the best few candidates are read until one has the passage */
  async function leading(S, rows, filters, mode) {
    const X = mode.X(), deep = mode === MODES.state ? 3 : 8, some = rows.slice(0, deep), spans = mode.courts(X.FT).filter(c => c[3]), hi = rows.find(c => spans.some(s => c.d >= s[0] && c.d < s[1]));
    const near = h => mode.best(h);
    // the highest court speaks for the state when its best decision comes close
    const first = hi && hi.score > 0.6 * rows[0].score;
    if (first && !some.includes(hi)) some.push(hi);
    for (let at = 0, tries = 0; tries < 4 && at < rows.length; tries++) {
      const batch = tries ? rows.slice(at, at + 4) : some;
      at = tries ? at + 4 : deep;
      const list = await S.hits.pick(batch.map(c => ({ ...c })), 8).next();
      for (const h of tries ? list : mode === MODES.state ? (first ? list.filter(near).concat(list.filter(x => !near(x))) : list)
        : list.map((x, i) => [i - (near(x) ? 3.5 : 0), x]).sort((a, b) => a[0] - b[0]).map(x => x[1])) {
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

  async function mount(root, q, filters, by = 'state') {
    const mode = MODES[by];
    const status = root.querySelector('[role=status]'), box = root.querySelector('.sbs-list'), csv = root.querySelector('[data-csv]');
    const asof = C.app.querySelector('[data-asof="optext"]');
    ready(mode.X).then(m => { if (asof && m.built) asof.textContent = 'Opinion index updated ' + C.fmtDate(m.built); }).catch(() => {});
    if (!q) {
      status.innerHTML = mode.ask + ' Try ' + mode.eg
        .map(x => `<a class="chip" href="${esc(C.hashFor('search', { type: mode.type, by, q: x }))}">${esc(x)}</a>`).join(' ');
      return;
    }
    let S;
    try { S = await survey(q, filters, mode); } catch (e) {
      status.textContent = /https?:\/\/|Failed to fetch|NetworkError|load/i.test(e.message) ? 'The opinion text couldn’t load. Try searching again.' : e.message; return;
    }
    if (!root.isConnected) return;
    const all = mode.order([...new Set(mode.courts(mode.X().FT).map(c => c[2]))]), have = all.filter(s => S.map.has(s)), none = all.filter(s => !S.map.has(s));
    const dated = filters.after || filters.before, exact = S.hits.exact;
    const link = st => C.hashFor('search', { type: mode.type, q: S.typed, ...filters, ...mode.to(st) });
    const who = have.length === all.length ? mode.every : mode.who(have);
    status.innerHTML = have.length ? `<b>${who} decisions ${exact ? 'with' : 'that may have'}</b> <span class="sx-tc">${esc(S.say)}</span>` : 'No decision has these words together. Try fewer words.';
    box.innerHTML = have.map(st => { const n = S.map.get(st).length;
      return `<li data-st="${esc(st)}"><div class="sbs-st"><h3>${esc(st)}</h3><a href="${esc(link(st))}" title="${exact && !dated ? 'Decisions that match' : 'Decisions that could match; each is read when you open the list'}">${exact && !dated ? '' : 'up to '}${fmt(n)} decision${n === 1 ? '' : 's'}</a></div><div class="sbs-b"><p class="muted-line">Reading…</p></div></li>`; }).join('');
    if (none.length) box.insertAdjacentHTML('afterend', `<p class="sx-op-source sbs-none"><b>Nothing found in</b> ${none.map(esc).join(', ')}.</p>`);
    csv.hidden = !have.length;
    const done = new Map();
    // each state's opinions are read when its row comes near the screen
    const fill = li => {
      const st = li.dataset.st;
      if (!done.has(st)) done.set(st, leading(S, S.map.get(st), filters, mode).then(async h => {
        const b = li.querySelector('.sbs-b');
        if (!h) { b.innerHTML = S.map.get(st).length <= 15 ? '<p class="muted-line">None of its decisions has the words together.</p>' : `<p class="muted-line">No match in the decisions read. <a href="${esc(link(st))}">Read more of them →</a></p>`; return null; }
        const t = by === 'state' ? await mark(h.loc) : null;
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
      await Promise.all([1, 2, 3, 4].map(async () => { while (i < rows.length) { await fill(rows[i++]); csv.textContent = `Reading ${++k} of ${rows.length} courts…`; } }));
      const cell = x => `"${String(x == null ? '' : x).replace(/^([=+@-])/, "'$1").replace(/"/g, '""')}"`, plain = h => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent.trim(); };
      const lines = [[mode.head, 'Decision', 'Court', 'Citation', 'Date', 'Opinion', 'Later treatment', 'Passage', 'Link', 'Decisions that match or could match'].map(cell).join(',')];
      for (const li of rows) {
        const h = await done.get(li.dataset.st); if (!h) continue;
        const p = h.meta.split(' · '), at = p.findIndex(x => /^\d{4}-\d\d-\d\d$/.test(x));
        lines.push([li.dataset.st, h.title, p[0], at > 1 ? p.slice(1, at).join(', ') : '', at > 0 ? p[at] : '', p.slice(at + 1).join(', '), h.t ? h.t[1] : '', plain(h.snip), location.origin + '/' + h.href, S.map.get(li.dataset.st).length].map(cell).join(','));
      }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' }));
      a.download = `${by}-by-${by}.csv`; document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      csv.textContent = label; csv.disabled = false;
    };
  }
  const html = (by = 'state') => `<p role="status">Looking through the decisions of every ${by}…</p><ol class="sbs-list lcf-auto"></ol>
    <p><button class="btn btn-ghost btn-sm" type="button" data-csv hidden>Download as a spreadsheet (CSV)</button></p>
    <p class="sx-op-source">${MODES[by].note}</p>`;

  window.LexSurvey = { mount, html, inState, leaders, every, typed, _forms: forms };
})();
