/* Issue spotter (#/spotter): paste facts, get the doctrines they may raise, the words that raise them, and cases to start with.
   Loaded by app.js on first visit. Two signals, added up in rank():
     facts   hand-kept word patterns, each weighed by how often it is right (data/issue-facts.js, scripts/build_issue_facts.py)
     cases   the doctrines of the Supreme Court cases closest to the text in the research assistant's index (app-assistant.js),
             by words and, when the reader keeps it on, by meaning
   Everything runs in the browser. Scored by scripts/issue_spotter_eval.py, which mirrors rank(): keep the two in step. */
(function () {
  'use strict';
  const C = window.LexCore, { app, esc } = C;
  const NEAR = 16, CASES = 20, W_CASES = 0.4, POW = 0.45, SHOW = 5, MAX = 6000;
  const MKEY = 'lc-ask-meaning';   // the research assistant's own setting
  const EXAMPLES = [
    ['A traffic stop', 'State troopers stopped Luis for speeding and kept him on the shoulder for forty minutes until a drug dog arrived. The dog alerted, and they searched the back seat. At the station he asked for a lawyer, but a detective kept asking questions until he confessed.'],
    ['A fired clerk', 'A county clerk was fired after she wrote a letter to the local newspaper saying that her department wasted money. Her supervisor gave her no hearing before the job ended.'],
    ['A building permit', 'The city will approve the permit only if the owner gives the public a path across her land. A new zoning rule has also cut the lot’s value by ninety percent.']];
  let P = null, tok = 0, text = '';

  const sentences = t => t.replace(/\s+/g, ' ').trim().split(/(?<=[.?!][”"’)]?)\s+(?=\S)/).filter(Boolean);
  function patterns() {
    if (!P) P = Object.entries(window.ISSUE_FACTS.p).map(([d, rows]) => [d, rows.map(([p, w]) => [p.split(' ').map(g => g.split('/').map(a => a.endsWith('*') ? [a.slice(0, -1), true] : [a, false])), w])]);
    return P;
  }
  // the places of the words that match every group near one another, or null
  function hit(groups, tk) {
    const pos = groups.map(g => tk.filter(([w]) => g.some(([a, stem]) => stem ? w.startsWith(a) : w === a)).map(x => x[1]));
    if (pos.some(p => !p.length)) return null;
    let best = null;
    const span = u => Math.max(...u) - Math.min(...u);
    for (const p0 of pos[0]) {
      const used = [p0];
      let ok = true;
      for (const ps of pos.slice(1)) {
        const c = ps.filter(p => !used.includes(p) && Math.abs(p - p0) <= NEAR);
        if (!c.length) { ok = false; break; }
        used.push(c.reduce((a, b) => Math.abs(b - p0) < Math.abs(a - p0) ? b : a));
      }
      if (ok && (!best || span(used) < span(best))) best = used;
    }
    return best;
  }
  /* doctrine -> { v: how sure its patterns are, at: { sentence: matched words } }, over every pair of neighbouring sentences */
  function facts(ss) {
    const out = new Map(), toks = s => window.LexPlain._tokens(s);
    for (let i = 0; i < ss.length; i++) {
      const own = toks(ss[i]), base = new Set(own.map(x => Math.floor(x[1]))).size;
      const tk = i + 1 < ss.length ? toks(ss[i] + ' ' + ss[i + 1]) : own;
      for (const [d, rows] of patterns()) rows.forEach(([g, w], j) => {
        let r = out.get(d);
        if (r && r.w[j]) return;
        const u = hit(g, tk);
        if (!u) return;
        if (!r) out.set(d, r = { w: {}, at: {} });
        r.w[j] = w;
        for (const p of u) {
          const k = Math.floor(p) < base ? i : i + 1, word = tk.find(x => x[1] === p)[0];
          (r.at[k] ||= new Set()).add(word);
        }
      });
    }
    for (const r of out.values()) r.v = 1 - Object.values(r.w).reduce((m, w) => m * (1 - Math.min(0.95, w)), 1);
    return out;
  }
  const bucket = id => { let h = 0x811c9dc5; for (let i = 0; i < id.length; i++) { h ^= id.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return (h % 256).toString(16).padStart(2, '0')[0]; };
  async function rank(t, meaning) {
    const f = facts(sentences(t)), R = await window.LexAsk._find(t, meaning);
    const cs = R.res.filter(r => r.d.k === 'c').slice(0, 90), ks = [...new Set(cs.map(r => bucket(r.d.r[0])))];
    const T = Object.assign({}, ...await Promise.all(ks.map(k => C.loadData('case-doctrines/' + k, 'CASE_DOC_' + k))));
    const raw = new Map(), near = new Map();
    let n = 0, top = 0;
    for (const r of cs) {
      const id = r.d.r[0], ds = T[id];
      if (!ds) continue;
      top = top || r.s;
      for (const [d] of ds) {
        raw.set(d, (raw.get(d) || 0) + r.s / top / (1 + n * 0.05) / Math.pow(window.ISSUE_FACTS.n[d] || 1, POW));
        if (!near.has(d)) near.set(d, []);
        near.get(d).push(r.c);
      }
      if (++n === CASES) break;
    }
    const mx = Math.max(...raw.values(), 1e-9), score = new Map([...f].map(([d, r]) => [d, r.v]));
    for (const [d, v] of raw) score.set(d, (score.get(d) || 0) + W_CASES * v / mx);
    return [...score].sort((a, b) => b[1] - a[1]).slice(0, SHOW).map(([d, s]) => ({ d, s, f: f.get(d), seen: new Set(cs.map(r => r.d.r[0])), near: (near.get(d) || []).filter(Boolean).slice(0, 3) }));
  }

  const meaningOn = () => { try { const v = localStorage.getItem(MKEY); if (v) return v === '1'; } catch (e) { /* storage blocked */ } return innerWidth > 760 && !navigator.connection?.saveData; };
  const mark = (s, words) => esc(s).replace(/[A-Za-z0-9’'-]+/g, w => window.LexPlain._tokens(w).some(([x]) => words.has(x)) ? `<mark>${w}</mark>` : w);
  const topicsOf = d => (window.PLAIN_TOPICS || []).filter(t => t.d[0][0] === d);
  const broad = d => topicsOf(d).length > 1 || (window.ISSUE_FACTS.n[d] || 0) >= 400;
  function leading(x) {
    return topicsOf(x.d).flatMap(t => t.c).filter(c => !c[4] && (!broad(x.d) || x.seen.has(c[0]))).slice(0, 3);
  }
  const ready = () => Promise.all([C.loadData('doctrines-index', 'DOCTRINES_INDEX'), C.loadData('issue-facts', 'ISSUE_FACTS'),
    C.loadScriptOnce('app-assistant.js'), C.loadScriptOnce('app-plain.js').then(() => window.LexPlain.ready())]).then(([X]) => new Map(X.d.map(d => [d[0], d])));
  /* for the article writer: the doctrines a passage may raise, from its own words first: [{id, name, blurb, why, cases}] */
  async function spot(t) {
    const names = await ready(), ss = sentences(t);
    return (await rank(t, false)).filter(x => names.has(x.d)).map(x => {
      const d = names.get(x.d), lead = leading(x), at = x.f ? Object.keys(x.f.at).map(Number).sort((a, b) => a - b)[0] : null;
      return { id: x.d, name: d[1], blurb: d[3], why: at == null ? '' : mark(ss[at], x.f.at[at]), cases: lead.concat(x.near.filter(c => !lead.some(l => l[0] === c[0]))).slice(0, 3) };
    });
  }
  function issueHtml(x, i, ss, names) {
    const d = names.get(x.d);
    if (!d) return '';
    // a broad doctrine has several everyday topics (searches of a car, use of force): only leading cases near these facts then
    const lead = leading(x);
    const link = (id, n, cite, y) => `<li><a href="#/case/${esc(id)}">${esc(n)}</a> <small>${[cite, y].filter(Boolean).map(esc).join(' · ')}</small></li>`;
    const near = x.near.filter(c => !lead.some(l => l[0] === c[0]));
    const at = x.f ? Object.keys(x.f.at).map(Number).sort((a, b) => a - b).slice(0, 3) : [];
    return `<li class="is-item"><div class="is-n" aria-hidden="true">${i + 1}</div><div class="is-body">
      <h3><a href="#/doctrines/${esc(x.d)}">${esc(d[1])}</a></h3><p class="is-blurb">${esc(d[3])}</p>
      ${at.length ? `<div class="is-why"><b>Raised by</b>${at.map(k => `<q>${mark(ss[k], x.f.at[k])}</q>`).join('')}</div>` : '<p class="is-why"><b>Raised in cases with similar facts</b></p>'}
      <div class="is-cases">${lead.length ? `<div><h4>Leading cases</h4><ul>${lead.map(c => link(c[0], c[1], c[2], c[3])).join('')}</ul></div>` : ''}
      ${near.length ? `<div><h4>Closest cases to these facts</h4><ul>${near.map(c => link(c[0], c[1], c[2], c[3])).join('')}</ul></div>` : ''}</div></div></li>`;
  }

  function view() {
    document.title = 'Issue spotter · Lex Constitutio';
    const on = meaningOn();
    app.innerHTML = `<div class="page-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/ask">Tools</a><span>/</span><span>Issue spotter</span></div>
      <h1>Issue spotter</h1><p>Paste the facts of a problem and see which constitutional doctrines they may raise, the words that raise them, and cases to start with.</p></div>
      <section class="section"><div class="is-page"><form id="is-form">
        <textarea id="is-text" class="input" aria-label="Facts" rows="7" maxlength="${MAX}" placeholder="What happened, in a few sentences">${esc(text)}</textarea>
        <div class="is-bar"><button class="btn btn-primary" type="submit">Find the issues</button>
          <label class="check"><input type="checkbox" id="is-mean"${on ? ' checked' : ''}> Match by meaning too <small>(finds more; about 50 MB the first time)</small></label></div>
        <div class="is-try">Try: ${EXAMPLES.map(([n], i) => `<button type="button" class="chip" data-ex="${i}">${esc(n)}</button>`).join('')}</div></form>
      <div id="is-out" aria-live="polite"></div>
      <details class="ra-how"><summary>How this works</summary>
        <p>The text is compared with word patterns for each doctrine, and with the summaries of Supreme Court cases. A doctrine ranks higher when its pattern is usually right and when the closest cases carry it.</p>
        <p>It can miss an issue or list a wrong one. On 40 test problems it listed the main issue among its five 34 times with matching by meaning, and 29 times without. State law, statutes and procedure are not covered.</p>
        <p>What you paste stays in this browser: it is not sent or saved anywhere. Not legal advice.</p></details></div></section>`;
    const $ = id => document.getElementById(id), box = $('is-text');
    box.addEventListener('input', () => { text = box.value; });
    $('is-mean').onchange = e => { try { localStorage.setItem(MKEY, e.target.checked ? '1' : '0'); } catch (x) { /* storage blocked */ } };
    app.querySelectorAll('[data-ex]').forEach(b => { b.onclick = () => { text = box.value = EXAMPLES[+b.dataset.ex][1]; run(); }; });
    $('is-form').onsubmit = e => { e.preventDefault(); text = box.value; run(); };
    async function run() {
      const t = text.trim(), my = ++tok, out = $('is-out'), live = () => my === tok && out.isConnected;
      if (t.split(/\s+/).length < 6) { out.innerHTML = '<p class="is-note">Write at least a sentence about what happened.</p>'; return; }
      out.innerHTML = '<p class="is-note" role="status"><span class="spinner sm"></span> Reading the facts…</p>';
      const ss = sentences(t);
      const list = (rows, from) => `<ol class="is-list">${rows.map((x, i) => issueHtml(x, from + i, ss, names)).join('')}</ol>`;
      const draw = (rows, note) => {
        const sure = rows.filter(x => x.f), rest = rows.filter(x => !x.f);   // the facts themselves, then only similar cases
        out.innerHTML = (sure.length ? `<h2>Issues these facts may raise</h2>${note || ''}${list(sure, 0)}` : note || '') +
          (rest.length ? `<h2>${sure.length ? 'Also worth checking' : 'Issues these facts may raise'}</h2>${list(rest, sure.length)}` : '');
      };
      let names;
      try {
        names = await ready();
        const words = await rank(t, false);
        if (!live()) return;
        const mean = $('is-mean').checked;
        draw(words, mean ? '<p class="is-note" role="status"><span class="spinner sm"></span> Now matching by meaning…</p>' : '');
        if (!mean) return;
        const both = await rank(t, true).catch(() => null);
        if (live()) draw(both || words, both ? '' : '<p class="is-note">Matching by meaning could not load, so these come from the words alone.</p>');
      } catch (e) { if (live()) out.innerHTML = `<p class="is-note">The issue spotter could not load. Check the connection and try again.</p>`; }
    }
    if (text.trim()) run();
  }
  window.LexIssues = { view, spot, rank, facts, sentences };
})();
