/* Originalist's Corner > Founding-era word search (#/words?q=...): every use of a word or phrase in the site's founding-era
   library (1640-1840), in context, how often it appears by decade, which works use it most, and the words found near it.
   Loaded on first use by app.js. Data: data/fws-meta.js (works, chapters, words per decade) and the word index shards on R2
   (scripts/build_word_search.py); passage text comes from the library's own chapter files. */
(function () {
  'use strict';
  const C = window.LexCore;
  const { app, esc, fmt, loadData } = C;
  const PAGE = 25, CTX = 14, MIN_DEC = 20000;
  const EXAMPLES = ['general welfare', 'commerce', 'natural born', 'militia', 'cruel and unusual', 'emolument', 'necessary and proper', 'judicial power'];
  let M = null, chStart = null;
  const scripts = {};
  const loadScript = (src) => scripts[src] || (scripts[src] = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = src;
    s.onload = res; s.onerror = () => { delete scripts[src]; rej(new Error('load ' + src)); };
    document.body.appendChild(s);
  }));
  const local = (p) => `${p}?v=${window.LC_VER || ''}`;

  /* ---- tokens: the same rules as build_word_search.py */
  const fold = s => s.replace(/ſ/g, 's').replace(/æ/g, 'ae').replace(/Æ/g, 'Ae').replace(/œ/g, 'oe').replace(/[’‘]/g, "'")
    .normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  const TOK = /[a-z0-9]+(?:'[a-z]+)*/g;
  const tokens = s => fold(s).match(TOK) || [];
  // original-text spans for each index token of a passage: [start, end] in the passage string
  function spans(text) {
    const out = [], re = /[\p{L}\p{N}]+(?:['’][\p{L}]+)*/gu; let m;
    while ((m = re.exec(text))) { const n = (fold(m[0]).match(TOK) || []).length; for (let i = 0; i < n; i++) out.push([m.index, m.index + m[0].length]); }
    return out;
  }
  const shardOf = w => {
    if (M.top.includes(w)) return 'w-' + w;
    let h = 0; for (const ch of w) h = (Math.imul(h, 31) + ch.codePointAt(0)) >>> 0;
    return 'h' + (h % M.nshard);
  };
  const shard = name => (window.FWS && window.FWS[name]) ? Promise.resolve(window.FWS[name])
    : loadScript(`${M.base}${name}.js?v=${M.v}`).then(() => (window.FWS || {})[name] || {});
  function decode(str) {     // -> Map passage -> [positions]
    const out = new Map(); if (!str) return out;
    let p = 0;
    for (const e of str.split(';')) {
      const k = e.indexOf(':'); p += parseInt(e.slice(0, k), 36);
      let q = 0; out.set(p, e.slice(k + 1).split(',').map((x, i) => (q = i ? q + parseInt(x, 36) : parseInt(x, 36))));
    }
    return out;
  }
  const chapterOf = p => { let lo = 0, hi = chStart.length - 1; while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (chStart[mid] <= p) lo = mid; else hi = mid - 1; } return lo; };

  async function find(words) {
    const posts = await Promise.all(words.map(w => shard(shardOf(w)).then(S => decode(S[w]))));
    const hits = [];
    for (const [p, ps] of posts[0]) {
      if (!posts.every(m => m.has(p))) continue;
      const sets = posts.map(m => new Set(m.get(p)));
      for (const x of ps) if (sets.every((s, i) => s.has(x + i))) hits.push([p, x]);
    }
    return hits;
  }

  /* ---- passage text from the library's own files */
  function chapterText(ci) {
    const [wi, key] = M.ch[ci], W = M.works[wi];
    if (W.k === 'book') { const id = `${W.id}-${key}`; return loadScript(local(LexCore.bulkUrl(`lib/${id}.js`))).then(() => (window.LIB_CHS[id].b || []).map(b => b[1])); }
    const [file, glob, f] = W.k === 'federalist' ? ['library-federalist', 'LIB_FEDERALIST', x => x.n === key] : W.k === 'doc' ? ['library-documents', 'LIB_DOCUMENTS', x => x.id === key] : ['library-statutes', 'LIB_STATUTES', x => x.id === key];
    return loadData(file, glob).then(L => (L.find(f) || {}).paras || []);
  }
  function readHref(ci, i) {
    const [wi, key] = M.ch[ci], W = M.works[wi];
    const base = W.k === 'book' ? `#/library/book/${W.id}/${key}` : W.k === 'federalist' ? `#/library/federalist/${key}` : W.k === 'doc' ? `#/library/doc/${key}` : `#/library/statute/${key}`;
    return `${base}?p=${i}`;
  }

  /* ---- page */
  function view(params) {
    const here = location.hash, still = () => location.hash === here;
    const q = (params.get('q') || '').trim();
    if (!M) app.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Loading…</p></div>';
    loadData('fws-meta', 'FWS_META').then(meta => {
      M = meta; chStart = chStart || M.ch.map(c => c[3]);
      if (!still()) return;
      app.innerHTML = `<div class="fade-in"><div class="page-head">
        <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/corner">Originalist's Corner</a><span>/</span><span>Word search</span></div>
        <h1>Founding-era word search</h1>
        <p>Find every use of a word or phrase in ${(M.total / 1e6).toFixed(1)} million words written between ${firstDecade()} and 1840: read each use in context, see how often it appears decade by decade, and which words tend to appear near it.</p>
        <form class="fw-form" role="search"><input type="search" name="q" value="${esc(q)}" placeholder="A word or phrase, e.g. general welfare" aria-label="Word or phrase" autocomplete="off"><button class="btn" type="submit">Search</button></form>
        <div class="suggest fw-ex">${EXAMPLES.map(x => `<a class="chip${x === q.toLowerCase() ? ' on' : ''}" href="#/words?q=${encodeURIComponent(x)}">${esc(x)}</a>`).join('')}</div>
        ${C.cornerTabs ? C.cornerTabs('words') : ''}
      </div><section class="section fw-body" id="fw-body">${q ? '<div class="loading" role="status"><div class="spinner"></div><p>Searching…</p></div>' : intro()}</section></div>`;
      app.querySelector('.fw-form').onsubmit = e => { e.preventDefault(); const v = e.target.q.value.trim(); if (v) location.hash = '#/words?q=' + encodeURIComponent(v); };
      if (q) run(q, still);
    }).catch(() => { if (still()) app.innerHTML = '<div class="prose"><h1>Word search</h1><p>The word search isn’t available right now. Please try again later.</p></div>'; });
  }
  const firstDecade = () => Object.keys(M.dec).map(Number).find(d => M.dec[d] >= MIN_DEC) || 1640;

  function intro() {
    const ws = M.works.slice().sort((a, b) => b.w - a.w);
    return `<div class="fw-intro"><h2>What it searches</h2>
      <p>${M.works.length} works and collections from the site’s library, each dated by when it was written: the Convention records and the state ratifying debates, <i>The Federalist</i> and the Anti-Federalists, the first Congresses, Blackstone, Locke, Montesquieu, Story and more. Spelling is as printed, so try old spellings too (<i>publick</i>, <i>compleat</i>).</p>
      <details><summary>All ${M.works.length} works</summary><ul class="fw-works">${ws.map(w => `<li>${esc(w.t)}${w.a ? ` <span class="muted-line">${esc(w.a)}</span>` : ''} <span class="muted-line">· ${esc(w.y)} · ${fmt(w.w)} words</span></li>`).join('')}</ul></details></div>`;
  }

  async function run(q, still) {
    const body = () => document.getElementById('fw-body');
    const words = tokens(q);
    if (!words.length) { body().innerHTML = '<p>Type a word or phrase.</p>'; return; }
    let hits;
    try { hits = await find(words); } catch (e) { if (still()) body().innerHTML = '<p>The search index couldn’t be reached. Please try again in a moment.</p>'; return; }
    if (!still()) return;
    const label = words.join(' ');
    if (!hits.length) { body().innerHTML = `<p>No uses of <b>“${esc(label)}”</b> in the founding-era library. Try another spelling or a shorter phrase.</p>`; return; }
    const H = hits.map(([p, x]) => { const ci = chapterOf(p); return { p, x, ci, y: M.ch[ci][2], w: M.ch[ci][0] }; });
    H.sort((a, b) => a.y - b.y || a.p - b.p || a.x - b.x);
    const passages = new Set(H.map(h => h.p)).size;
    const byWork = new Map(); H.forEach(h => byWork.set(h.w, (byWork.get(h.w) || 0) + 1));
    const st = { H, words, label, work: null, page: 0, order: 'year' };
    body().innerHTML = `<p class="fw-sum"><b>${fmt(H.length)}</b> use${H.length === 1 ? '' : 's'} of <b>“${esc(label)}”</b> in ${fmt(passages)} passage${passages === 1 ? '' : 's'} across ${byWork.size} work${byWork.size === 1 ? '' : 's'}.</p>
      <h2>By decade</h2>${chart(H)}
      <h2>Works that use it most</h2>${workTable(byWork)}
      <h2>Nearby words</h2><div id="fw-near"><p class="muted-line">Words that appear within five words of “${esc(label)}” more often than they appear overall.</p><button class="btn btn-ghost btn-sm" id="fw-near-go">Find nearby words</button></div>
      <h2 id="fw-uses-h">Uses in context</h2><div id="fw-uses"></div>`;
    wireChart();
    body().querySelectorAll('[data-work]').forEach(a => a.onclick = e => { e.preventDefault(); const w = +a.dataset.work; st.work = st.work === w ? null : w; st.page = 0; body().querySelectorAll('[data-work]').forEach(b => b.classList.toggle('on', +b.dataset.work === st.work)); uses(st, still); document.getElementById('fw-uses-h').scrollIntoView({ behavior: 'smooth', block: 'start' }); });
    document.getElementById('fw-near-go').onclick = () => near(st, still);
    uses(st, still);
  }

  function chart(H) {
    const decs = Object.keys(M.dec).map(Number).filter(d => M.dec[d] >= MIN_DEC).sort((a, b) => a - b);
    const cnt = {}; H.forEach(h => { const d = Math.floor(h.y / 10) * 10; cnt[d] = (cnt[d] || 0) + 1; });
    const rows = decs.map(d => ({ d, n: cnt[d] || 0, r: 1e5 * (cnt[d] || 0) / M.dec[d] }));
    const mx = Math.max(...rows.map(r => r.r)) || 1;
    const Wd = Math.round(Math.min(680, Math.max(300, (document.getElementById('fw-body') || {}).clientWidth || 640))), Hh = Wd < 480 ? 170 : 190, L = 34, B = 26, T = 10, bw = (Wd - L - 6) / rows.length;
    const yv = r => T + (Hh - T - B) * (1 - r / mx);
    const ticks = [0, mx / 2, mx];
    const nf = x => x === 0 ? "0" : x >= 10 ? Math.round(x) : x >= 1 ? x.toFixed(1) : x.toFixed(2);
    return `<div class="fw-chart"><svg viewBox="0 0 ${Wd} ${Hh}" role="img" aria-label="Uses per 100,000 words by decade">
      ${ticks.map(t => `<line x1="${L}" x2="${Wd - 4}" y1="${yv(t).toFixed(1)}" y2="${yv(t).toFixed(1)}" class="fw-grid"/><text x="${L - 5}" y="${(yv(t) + 4).toFixed(1)}" text-anchor="end" class="fw-ax">${nf(t)}</text>`).join('')}
      ${rows.map((r, i) => `<rect class="fw-bar" data-i="${i}" x="${(L + 3 + i * bw).toFixed(1)}" y="${yv(r.r).toFixed(1)}" width="${Math.max(2, bw - 4).toFixed(1)}" height="${(Hh - B - yv(r.r)).toFixed(1)}"/><rect class="fw-hit" data-i="${i}" x="${(L + i * bw).toFixed(1)}" y="${T}" width="${bw.toFixed(1)}" height="${Hh - T - B}"/>`).join('')}
      ${rows.map((r, i) => (i % Math.max(1, Math.ceil(40 / bw))) ? '' : `<text x="${(L + 3 + i * bw + (bw - 4) / 2).toFixed(1)}" y="${Hh - 8}" text-anchor="middle" class="fw-ax">${r.d}s</text>`).join('')}
      </svg><p class="fw-readout" aria-live="polite">Uses per 100,000 words in each decade’s texts. Tap or point at a bar for the numbers.</p>
      <script type="application/json" class="fw-rows">${JSON.stringify(rows)}</script></div>
      <p class="muted-line fw-note">Each text is dated by when it was written, so a decade’s rate depends on which works the library holds for it. Decades with under ${fmt(MIN_DEC)} words of text are left out.</p>`;
  }
  function wireChart() {
    const box = document.querySelector('.fw-chart'); if (!box) return;
    const rows = JSON.parse(box.querySelector('.fw-rows').textContent), out = box.querySelector('.fw-readout');
    const show = i => { const r = rows[i]; box.querySelectorAll('.fw-bar').forEach(b => b.classList.toggle('on', +b.dataset.i === i));
      out.textContent = `${r.d}s: ${fmt(r.n)} use${r.n === 1 ? '' : 's'} in ${fmt(M.dec[r.d])} words, ${r.r >= 1 ? r.r.toFixed(1) : r.r.toFixed(2)} per 100,000 words.`; };
    box.querySelectorAll('.fw-hit').forEach(h => { h.addEventListener('pointerenter', () => show(+h.dataset.i)); h.addEventListener('click', () => show(+h.dataset.i)); });
  }
  function workTable(byWork) {
    const rows = [...byWork].map(([w, n]) => ({ w, n, r: 1e5 * n / (M.works[w].w || 1) })).sort((a, b) => b.n - a.n);
    const row = x => `<tr><td><a href="#" data-work="${x.w}" title="Show only the uses in this work">${esc(M.works[x.w].t)}</a>${M.works[x.w].a ? `<div class="m">${esc(M.works[x.w].a)}</div>` : ''}</td><td>${esc(M.works[x.w].y)}</td><td class="num">${fmt(x.n)}</td><td class="num">${x.r >= 1 ? x.r.toFixed(1) : x.r.toFixed(2)}</td></tr>`;
    const head = '<thead><tr><th>Work</th><th>Written</th><th class="num">Uses</th><th class="num">Per 100,000 words</th></tr></thead>';
    return `<div class="st-scroll"><table class="st-table fw-table">${head}<tbody>${rows.slice(0, 10).map(row).join('')}</tbody></table></div>
      ${rows.length > 10 ? `<details><summary>All ${rows.length} works</summary><div class="st-scroll"><table class="st-table fw-table">${head}<tbody>${rows.slice(10).map(row).join('')}</tbody></table></div></details>` : ''}
      <p class="muted-line">Select a work to see only its uses below.</p>`;
  }

  async function uses(st, still) {
    const el = document.getElementById('fw-uses'); if (!el) return;
    const list = st.work == null ? st.H : st.H.filter(h => h.w === st.work);
    const page = list.slice(st.page * PAGE, (st.page + 1) * PAGE);
    el.innerHTML = '<div class="loading" role="status"><div class="spinner"></div></div>';
    const need = [...new Set(page.map(h => h.ci))];
    const texts = new Map(await Promise.all(need.map(ci => chapterText(ci).then(t => [ci, t]).catch(() => [ci, null]))));
    if (!still() || !el.isConnected) return;
    const pages = Math.ceil(list.length / PAGE);
    el.innerHTML = `${st.work != null ? `<p class="fw-filter">Showing ${fmt(list.length)} use${list.length === 1 ? '' : 's'} in <b>${esc(M.works[st.work].t)}</b>. <a href="#" id="fw-all">Show all works</a></p>` : ''}
      <ol class="fw-kwic" start="${st.page * PAGE + 1}">${page.map(h => kwic(h, texts.get(h.ci), st.words.length)).join('')}</ol>
      ${pages > 1 ? `<div class="fw-pager">${st.page > 0 ? '<button class="btn btn-ghost btn-sm" data-pg="-1">← Earlier</button>' : '<span></span>'}<span class="muted-line">${st.page + 1} of ${fmt(pages)}</span>${st.page < pages - 1 ? '<button class="btn btn-ghost btn-sm" data-pg="1">Later →</button>' : '<span></span>'}</div>` : ''}`;
    el.querySelectorAll('[data-pg]').forEach(b => b.onclick = () => { st.page += +b.dataset.pg; uses(st, still); document.getElementById('fw-uses-h').scrollIntoView({ block: 'start' }); });
    const all = document.getElementById('fw-all'); if (all) all.onclick = e => { e.preventDefault(); st.work = null; st.page = 0; document.querySelectorAll('[data-work]').forEach(b => b.classList.remove('on')); uses(st, still); };
  }
  function kwic(h, blocks, k) {
    const [, , y, start, title] = M.ch[h.ci], W = M.works[h.w], i = h.p - start;
    const where = `<a class="fw-src" href="${readHref(h.ci, i)}"><b>${esc(W.t)}</b> · ${esc(title)} <span class="muted-line">(${y})</span></a>`;
    const text = blocks && blocks[i];
    if (!text) return `<li>${where}</li>`;
    const sp = spans(text);
    if (!sp[h.x] || !sp[h.x + k - 1]) return `<li><p class="fw-ctx">${esc(text.slice(0, 300))}…</p>${where}</li>`;
    const a = sp[Math.max(0, h.x - CTX)][0], b = sp[h.x][0], c = sp[h.x + k - 1][1], d = sp[Math.min(sp.length - 1, h.x + k - 1 + CTX)][1];
    return `<li><p class="fw-ctx">${a > 0 ? '… ' : ''}${esc(text.slice(a, b))}<mark>${esc(text.slice(b, c))}</mark>${esc(text.slice(c, d))}${d < text.length ? ' …' : ''}</p>${where}</li>`;
  }

  async function near(st, still) {
    const box = document.getElementById('fw-near');
    box.innerHTML = '<div class="loading" role="status"><div class="spinner"></div><p>Reading the passages…</p></div>';
    // a sample of up to 40 chapters, spread across the uses in date order, so long runs in one work don't dominate
    const chs = [...new Set(st.H.map(h => h.ci))];
    const pick = chs.length <= 40 ? chs : Array.from({ length: 40 }, (_, i) => chs[Math.floor(i * chs.length / 40)]);
    const [freq, texts] = await Promise.all([shard('freq'), Promise.all(pick.map(ci => chapterText(ci).then(t => [ci, t]).catch(() => [ci, null])))]);
    if (!still() || !box.isConnected) return;
    const T = new Map(texts), stop = new Set(M.stop), own = new Set(st.words), k = st.words.length;
    const cnt = new Map(); let win = 0, used = 0;
    for (const h of st.H) {
      const blocks = T.get(h.ci); if (!blocks) continue;
      const tk = tokens(blocks[h.p - M.ch[h.ci][3]] || ''); used++;
      for (let j = Math.max(0, h.x - 5); j < Math.min(tk.length, h.x + k + 5); j++) {
        if (j >= h.x && j < h.x + k) continue;
        const w = tk[j]; win++;
        if (w.length < 3 || stop.has(w) || own.has(w) || /^\d/.test(w)) continue;
        cnt.set(w, (cnt.get(w) || 0) + 1);
      }
    }
    const minN = used >= 60 ? 3 : 2;
    const scored = [...cnt].filter(([w, n]) => n >= minN && freq[w]).map(([w, n]) => ({ w, n, s: n * Math.log2((n / win) / (freq[w] / M.total)) }))
      .filter(x => x.s > 0).sort((a, b) => b.s - a.s).slice(0, 24);
    box.innerHTML = scored.length ? `<p class="muted-line">From ${fmt(used)} uses in ${pick.length} chapters${chs.length > 40 ? ` (a sample of the ${fmt(chs.length)} chapters that use it)` : ''}: words within five words of “${esc(st.label)}”, ranked by how much more often they appear there than in the library as a whole. Select one to search for it.</p>
      <div class="fw-near">${scored.map(x => `<a class="chip" href="#/words?q=${encodeURIComponent(x.w)}" title="${fmt(x.n)} times nearby">${esc(x.w)} <span>${fmt(x.n)}</span></a>`).join('')}</div>`
      : `<p class="muted-line">Too few uses to say which words tend to appear nearby.</p>`;
  }

  window.LexWords = { view };
})();
