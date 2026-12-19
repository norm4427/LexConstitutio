/* Scholarship map (#/scholarship). One graph mixing law review articles, Supreme Court cases, scholars and clauses of the
   Constitution around a focus you pick, plus "articles its neighbours cite that it doesn't".
   Data: data/snb/ and data/snb-index.js (scripts/build_scholar_graph.py: nearest neighbours by shared citations and the
   suggestions they give), data/snb-clauses.js (the same script: clause names and leading cases), and data already on the
   site: data/ft/ (citations read from the articles' footnotes), data/oa-refs.js (OpenAlex reference lists), data/xl/
   (cases named in titles, abstracts and keywords, and Supreme Court opinions citing articles), data/clause-articles.js.
   Every edge records where it came from, drawn as a solid line (full text), a dashed line (reference list) or a dotted line
   (title or abstract only).
   Hooks: app.js routes #/scholarship to LexScholarMap.view(app, params) and calls LexScholarMap.mountArticle(el, a) on
   article pages (the Citations tab). */
(function () {
  'use strict';
  const L = () => window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const normName = s => s.toLowerCase().replace(/[.,]/g, '').replace(/\s+/g, ' ').trim();
  const clip = (s, n) => (s = String(s || '')).length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…' : s;
  const decade = y => String(Math.floor((+y || 0) / 10) * 10);
  const mapHref = f => '#/scholarship?f=' + encodeURIComponent(f);
  const phone = () => window.matchMedia('(max-width: 700px)').matches;

  // ---- data
  const data = (name, glob) => L().loadData(name, glob);
  const script = src => L().loadScriptOnce(src).catch(() => null);
  const shard = (ixName, ixGlob, list, path, glob) => key => data(ixName, ixGlob).catch(() => null)
    .then(ix => ix && (list(ix) || []).includes(String(key)) ? script(path(key)) : null).then(() => window[glob] || {});
  const ftArt = shard('ft-index', 'FT_INDEX', ix => ix.art, d => `data/ft/art-${d}.js`, 'FT_ART');
  const ftCase = shard('ft-index', 'FT_INDEX', ix => ix.case, y => `data/ft/case-${y}.js`, 'FT_CASE');
  const xlArt = shard('xl-index', 'XL_INDEX', ix => ix.art, j => `data/xl/art/${j}.js`, 'XL_ART');
  const xlCase = shard('xl-index', 'XL_INDEX', ix => ix.case, y => `data/xl/case/${y}.js`, 'XL_CASE');
  const snb = shard('snb-index', 'SNB_INDEX', ix => ix.d, d => `data/snb/art-${d}.js`, 'SNB');
  let core = null;
  function ensureCore() {
    if (core) return core;
    core = (async () => {
      await L().ensureArticles(false);
      const byId = new Map(L().articles.map(a => [a.id, a]));
      const [O, CA, KC] = await Promise.all([data('oa-refs', 'OA_REFS').catch(() => ({ r: {} })), data('clause-articles', 'CLAUSE_ARTS').catch(() => ({ ids: {}, names: {} })), data('snb-clauses', 'SNB_CLAUSES').catch(() => ({}))]);
      const oaBy = new Map();
      for (const [s, ds] of Object.entries(O.r || {})) for (const d of ds) { if (!oaBy.has(d)) oaBy.set(d, []); oaBy.get(d).push(s); }
      const clausesOf = new Map();
      for (const [k, ids] of Object.entries(CA.ids || {})) for (const id of ids) { if (!clausesOf.has(id)) clausesOf.set(id, []); clausesOf.get(id).push(k); }
      return { byId, O: O.r || {}, oaBy, CA: CA.ids || {}, clausesOf, KC };
    })();
    core.catch(() => { core = null; });
    return core;
  }
  let casesP = null;
  const cases = () => casesP || (casesP = data('scotus', 'SCOTUS').then(S => new Map(S.cases.map(c => [c.id, c]))).catch(e => { casesP = null; throw e; }));
  // the stylesheet is loaded by the module itself so index.html needs no new line
  (function css() {
    if (document.getElementById('sm-css')) return;
    const l = document.createElement('link'); l.id = 'sm-css'; l.rel = 'stylesheet'; l.href = `styles-scholar-map.css?v=${window.LC_VER || ''}`;
    document.head.appendChild(l);
  })();

  // ---- labels and links for each kind of node
  const KINDS = { a: 'Articles', c: 'Supreme Court cases', s: 'Scholars', k: 'Clauses' };
  const SRC = { f: 'full text', r: 'reference list', t: 'title or abstract only' };
  function nodeOf(K, cs, t, id) {
    if (t === 'a') {
      const a = K.byId.get(id); if (!a) return null;
      return { t, id, label: a.t, sub: [L().journalName(a.j), a.y].filter(Boolean).join(' · '), href: L().articleHref(a), w: a.c || 0 };
    }
    if (t === 'c') {
      const c = cs && cs.get(id); if (!c) return null;
      return { t, id, label: c.n, sub: [c.cit, c.y].filter(Boolean).join(' · '), href: '#/case/' + c.id, w: 0 };
    }
    if (t === 's') {
      const e = L().authorIndex.get(id); if (!e) return null;
      return { t, id, label: e.name, sub: `${e.items.length} article${e.items.length === 1 ? '' : 's'} in the index`, href: '#/author/' + encodeURIComponent(id), w: e.items.length };
    }
    if (t === 'k') {
      const k = K.KC[id]; if (!k) return null;
      return { t, id, label: k[0], sub: k[1], href: '#/corner/constitution?c=' + encodeURIComponent(id), w: (K.CA[id] || []).length };
    }
    return null;
  }

  // ---- graph builder: nodes keyed "t:id"; edges [from, to, kind, src, note]
  function Graph(K, cs) {
    const nodes = new Map(), edges = new Map();
    const g = {
      nodes, edges,
      add(t, id, rel, ring) {
        const key = t + ':' + id;
        if (nodes.has(key)) { const n = nodes.get(key); if (rel && !n.rel.includes(rel)) n.rel.push(rel); return n; }
        const n = nodeOf(K, cs, t, id); if (!n) return null;
        n.key = key; n.rel = rel ? [rel] : []; n.ring = ring == null ? 1 : ring;
        nodes.set(key, n); return n;
      },
      link(a, b, kind, src, note) {
        if (!a || !b || a === b || !nodes.has(a) || !nodes.has(b)) return;
        const k = a + '>' + b + '>' + kind;
        const old = edges.get(k);
        // keep the strongest evidence: full text over reference list over title or abstract
        if (old && 'frt'.indexOf(old[3] || 'f') <= 'frt'.indexOf(src || 'f')) return;
        edges.set(k, [a, b, kind, src || '', note || '']);
      }
    };
    return g;
  }
  // a person, not a journal or a board credited as author ("Michigan Law Review", "The Editors")
  const NOT_PERSON = /\b(review|journal|editors?|editorial|association|staff|students?|committee|board|school|university|college|society|institute|cent(er|re)|comments?|notes?|faculty|law|anonymous|symposium)\b/i;
  const person = k => k.includes(' ') && !NOT_PERSON.test(k);
  const authorsOf = a => (a && a.a || []).map(normName).filter(k => person(k) && L().authorIndex.has(k));
  const byCites = K => (x, y) => ((K.byId.get(y) || {}).c || 0) - ((K.byId.get(x) || {}).c || 0);

  // links among the nodes already on the map (authorship, clauses, citations from whatever data is loaded)
  async function crossLinks(g, K) {
    const arts = [...g.nodes.values()].filter(n => n.t === 'a');
    const FT = window.FT_ART || {};
    for (const n of arts) {
      const a = K.byId.get(n.id);
      for (const k of authorsOf(a)) g.link('s:' + k, n.key, 'au');
      for (const k of K.clausesOf.get(n.id) || []) g.link(n.key, 'k:' + k, 'cl');
      for (const d of K.O[n.id] || []) g.link(n.key, 'a:' + d, 'ci', 'r');
      const f = FT[n.id];
      if (f) {
        for (const [d] of f.a || []) g.link(n.key, 'a:' + d, 'ci', 'f');
        for (const [c] of f.c || []) g.link(n.key, 'c:' + c, 'ci', 'f');
      }
    }
    for (const n of g.nodes.values()) if (n.t === 'k') for (const c of (K.KC[n.id] || [])[2] || []) g.link(n.key, 'c:' + c, 'lc');
  }

  const CAP = () => phone() ? { a: 3, nb: 2, c: 4, s: 3, k: 2, sg: 4 } : { a: 6, nb: 5, c: 8, s: 6, k: 5, sg: 6 };

  async function buildArticle(K, id) {
    const a = K.byId.get(id); if (!a) return null;
    const cap = CAP();
    const [cs, F, XA, N] = await Promise.all([cases(), ftArt(decade(a.y)), xlArt(a.j), snb(decade(a.y))]);
    const g = Graph(K, cs), me = 'a:' + id;
    const f = F[id] || {}, xl = XA[id] || {}, nb = N[id] || {};
    g.add('a', id, '', 0);
    for (const k of authorsOf(a)) g.add('s', k, 'Author');
    const ftCited = (f.a || []).map(x => x[0]), oaCited = (K.O[id] || []).filter(x => !ftCited.includes(x));
    const cited = [...ftCited, ...oaCited.sort(byCites(K))].filter(x => K.byId.has(x)).slice(0, cap.a);
    cited.forEach(x => { g.add('a', x, 'Cited by this article'); g.link(me, 'a:' + x, 'ci', ftCited.includes(x) ? 'f' : 'r'); });
    const ftBy = (f.b || []).filter(x => K.byId.has(x)), oaBy = (K.oaBy.get(id) || []).filter(x => !ftBy.includes(x) && K.byId.has(x));
    [...ftBy.sort(byCites(K)), ...oaBy.sort(byCites(K))].slice(0, cap.a).forEach(x => { g.add('a', x, 'Cites this article'); g.link('a:' + x, me, 'ci', ftBy.includes(x) ? 'f' : 'r'); });
    (nb.n || []).slice(0, cap.nb).forEach(([x, n]) => { if (g.add('a', x, `Cites ${n} of the same works`, 2)) g.link(me, 'a:' + x, 'nb', '', n + ' works in common'); });
    (nb.r || []).slice(0, Math.max(2, cap.sg - 2)).forEach(([x, v]) => { if (g.add('a', x, `Cited by ${v} of its neighbours, not by it`, 2)) g.link(me, 'a:' + x, 'sg'); });
    const ftCases = (f.c || []).map(x => x[0]);
    const xlCases = (xl.c || []).map(x => x[0]).filter(x => !ftCases.includes(x));
    [...ftCases.slice(0, cap.c), ...xlCases].slice(0, cap.c).forEach(c => { if (g.add('c', c, 'Cited by this article')) g.link(me, 'c:' + c, 'ci', ftCases.includes(c) ? 'f' : 't'); });
    (xl.cb || []).slice(0, 3).forEach(([c]) => { if (g.add('c', c, 'Cites this article')) g.link('c:' + c, me, 'ci', 'f'); });
    (K.clausesOf.get(id) || []).slice(0, cap.k).forEach(k => g.add('k', k, 'Clause this article is about'));
    await crossLinks(g, K);
    return { g, focus: me, title: a.t, kind: 'article', node: g.nodes.get(me) };
  }

  async function buildCase(K, id) {
    const cs = await cases(), c = cs.get(id); if (!c) return null;
    const cap = CAP(), y = c.y || parseInt(c.dec, 10);
    const [FC, XC] = await Promise.all([ftCase(y), xlCase(y)]);
    const g = Graph(K, cs), me = 'c:' + id;
    g.add('c', id, '', 0);
    const ft = (FC[id] || []).filter(([x]) => K.byId.has(x));
    const ftIds = ft.map(x => x[0]);
    const xl = ((XC[id] || {}).a || []).map(x => x[0]).filter(x => K.byId.has(x) && !ftIds.includes(x));
    // the articles that discuss it most (footnote mentions), then the most cited of the rest
    const top = ft.slice().sort((p, q) => q[1] - p[1] || ((K.byId.get(q[0]) || {}).c || 0) - ((K.byId.get(p[0]) || {}).c || 0)).map(x => x[0]);
    top.slice(0, cap.a + 2).forEach(x => { g.add('a', x, 'Cites this case'); g.link('a:' + x, me, 'ci', 'f'); });
    xl.sort(byCites(K)).slice(0, 3).forEach(x => { g.add('a', x, 'Names this case in its title or abstract'); g.link('a:' + x, me, 'ci', 't'); });
    const sc = new Map();
    for (const x of [...ftIds, ...xl]) for (const k of authorsOf(K.byId.get(x))) sc.set(k, (sc.get(k) || 0) + 1);
    [...sc].filter(([, n]) => n >= 2).sort((p, q) => q[1] - p[1]).slice(0, cap.s).forEach(([k, n]) => g.add('s', k, `Wrote ${n} articles citing this case`));
    for (const [k, v] of Object.entries(K.KC)) if ((v[2] || []).includes(id)) g.add('k', k, 'A leading case on this clause');
    await crossLinks(g, K);
    // scholars who wrote about the case but whose articles aren't drawn still get a line to it
    for (const n of g.nodes.values()) if (n.t === 's' && ![...g.edges.values()].some(e => e[0] === n.key)) g.link(n.key, me, 'sw');
    const total = ft.length + xl.length;
    return { g, focus: me, title: c.n, kind: 'case', node: g.nodes.get(me), note: total ? `${fmt(total)} article${total === 1 ? '' : 's'} in the index cite or name this case.` : 'No article in the index cites this case in the data so far.' };
  }

  async function buildScholar(K, key) {
    const e = L().authorIndex.get(key); if (!e) return null;
    const cap = CAP(), cs = await cases();
    const items = e.items.slice();
    // footnote data for the decades they wrote in (at most four, the busiest first)
    const dec = new Map(); for (const a of items) dec.set(decade(a.y), (dec.get(decade(a.y)) || 0) + 1);
    await Promise.all([...dec].sort((p, q) => q[1] - p[1]).slice(0, 4).map(([d]) => ftArt(d)));
    const FT = window.FT_ART || {};
    const g = Graph(K, cs), me = 's:' + key;
    g.add('s', key, '', 0);
    items.sort((x, y) => (y.c || 0) - (x.c || 0)).slice(0, cap.a + 2).forEach(a => g.add('a', a.id, 'Written by this scholar'));
    const co = new Map(), cites = new Map(), citedBy = new Map(), caseN = new Map(), clauseN = new Map();
    const bump = (m, k, src) => { const v = m.get(k) || [0, 'r']; v[0]++; if (src === 'f') v[1] = 'f'; m.set(k, v); };
    for (const a of items) {
      for (const k of authorsOf(a)) if (k !== key) bump(co, k);
      const f = FT[a.id] || {};
      const out = new Map([...(K.O[a.id] || []).map(x => [x, 'r']), ...(f.a || []).map(x => [x[0], 'f'])]);
      for (const [x, s] of out) for (const k of authorsOf(K.byId.get(x))) if (k !== key) bump(cites, k, s);
      const inn = new Map([...(K.oaBy.get(a.id) || []).map(x => [x, 'r']), ...(f.b || []).map(x => [x, 'f'])]);
      for (const [x, s] of inn) for (const k of authorsOf(K.byId.get(x))) if (k !== key) bump(citedBy, k, s);
      for (const [c] of f.c || []) caseN.set(c, (caseN.get(c) || 0) + 1);
      for (const k of K.clausesOf.get(a.id) || []) clauseN.set(k, (clauseN.get(k) || 0) + 1);
    }
    const top = (m, n) => [...m].sort((p, q) => q[1][0] - p[1][0]).slice(0, n);
    top(co, 3).forEach(([k, [n]]) => { if (g.add('s', k, `Co-author of ${n} article${n === 1 ? '' : 's'}`)) g.link(me, 's:' + k, 'co'); });
    top(cites, cap.s - 2).filter(([, [n]]) => n >= 2).forEach(([k, [n, s]]) => { if (g.add('s', k, `Cited ${n} times by this scholar`, 2)) g.link(me, 's:' + k, 'ci', s, n + ' citations'); });
    top(citedBy, cap.s - 2).filter(([, [n]]) => n >= 2).forEach(([k, [n, s]]) => { if (g.add('s', k, `Cites this scholar ${n} times`, 2)) g.link('s:' + k, me, 'ci', s, n + ' citations'); });
    [...caseN].sort((p, q) => q[1] - p[1]).slice(0, cap.c - 2).forEach(([c, n]) => g.add('c', c, `Cited in ${n} of this scholar's articles`));
    [...clauseN].sort((p, q) => q[1] - p[1]).slice(0, cap.k).forEach(([k, n]) => g.add('k', k, `Subject of ${n} of this scholar's articles`));
    await crossLinks(g, K);
    return { g, focus: me, title: e.name, kind: 'scholar', node: g.nodes.get(me) };
  }

  async function buildClause(K, id) {
    if (!K.KC[id]) return null;
    const cap = CAP(), cs = await cases();
    const g = Graph(K, cs), me = 'k:' + id;
    g.add('k', id, '', 0);
    const ids = (K.CA[id] || []).filter(x => K.byId.has(x)).sort(byCites(K));
    ids.slice(0, cap.a + 4).forEach(x => g.add('a', x, 'About this clause'));
    const sc = new Map();
    for (const x of ids) for (const k of authorsOf(K.byId.get(x))) sc.set(k, (sc.get(k) || 0) + 1);
    [...sc].filter(([, n]) => n >= 2).sort((p, q) => q[1] - p[1]).slice(0, cap.s).forEach(([k, n]) => { if (g.add('s', k, `Wrote ${n} articles on this clause`)) g.link('s:' + k, me, 'sw'); });
    ((K.KC[id] || [])[2] || []).slice(0, cap.c).forEach(c => g.add('c', c, 'A leading case on this clause'));
    const mine = new Set(ids), rel = [];
    for (const [k, v] of Object.entries(K.CA)) if (k !== id) { const n = v.filter(x => mine.has(x)).length; if (n >= 3) rel.push([k, n]); }
    rel.sort((p, q) => q[1] - p[1]).slice(0, Math.min(4, cap.k)).forEach(([k, n]) => { if (g.add('k', k, `${n} articles on both clauses`, 2)) g.link(me, 'k:' + k, 'kk', '', n + ' articles in common'); });
    await crossLinks(g, K);
    const note = `${fmt(ids.length)} article${ids.length === 1 ? '' : 's'} in the index are about this clause.`;
    return { g, focus: me, title: K.KC[id][0], kind: 'clause', node: g.nodes.get(me), note };
  }

  // "your neighbours": the saved list (★ My list) as the focus
  const savedIds = () => { try { return JSON.parse(localStorage.getItem('cl-saved') || '[]'); } catch (e) { return []; } };
  async function suggestFor(K, ids) {
    const mine = new Set(ids);
    const decs = [...new Set(ids.map(x => decade((K.byId.get(x) || {}).y)))];
    await Promise.all(decs.map(d => snb(d)));
    const N = window.SNB || {}, votes = new Map();
    for (const x of ids) for (const [s, v] of (N[x] || {}).r || []) if (!mine.has(s)) { const e = votes.get(s) || [0, 0, []]; e[0]++; e[1] += v; e[2].push(x); votes.set(s, e); }
    return [...votes].sort((p, q) => q[1][0] - p[1][0] || q[1][1] - p[1][1]);
  }
  async function buildList(K) {
    const ids = savedIds().filter(x => K.byId.has(x));
    if (!ids.length) return { empty: true };
    const cap = CAP(), cs = await cases();
    const g = Graph(K, cs);
    const shown = ids.slice().sort(byCites(K)).slice(0, phone() ? 8 : 14);
    shown.forEach(x => g.add('a', x, 'On your list', 0));
    const sg = await suggestFor(K, ids);
    sg.slice(0, cap.sg + 2).forEach(([x, [n]]) => g.add('a', x, `Suggested from ${n} of your saved articles`, 2));
    for (const [x, [, , from]] of sg.slice(0, cap.sg + 2)) for (const s of from) g.link('a:' + s, 'a:' + x, 'sg');
    const sc = new Map(), kc = new Map();
    for (const x of ids) { for (const k of authorsOf(K.byId.get(x))) sc.set(k, (sc.get(k) || 0) + 1); for (const k of K.clausesOf.get(x) || []) kc.set(k, (kc.get(k) || 0) + 1); }
    [...sc].filter(([, n]) => n >= 2).sort((p, q) => q[1] - p[1]).slice(0, cap.s).forEach(([k, n]) => g.add('s', k, `Wrote ${n} of your saved articles`));
    [...kc].sort((p, q) => q[1] - p[1]).slice(0, cap.k).forEach(([k, n]) => g.add('k', k, `Subject of ${n} of your saved articles`));
    await Promise.all([...new Set(shown.map(x => decade(K.byId.get(x).y)))].map(d => ftArt(d)));
    await crossLinks(g, K);
    return { g, focus: null, title: 'Your saved articles', kind: 'list', sg, ids };
  }

  // ---- layout: the focus in the middle, everything else on two ellipses (direct links inside, neighbours and suggestions
  // outside), grouped by kind around the clock so each kind sits together and labels point outward; then a short
  // relaxation pushes apart points that landed on top of one another
  const GROUP = n => n.t === 's' ? 0 : n.t === 'k' ? 1 : n.t === 'c' ? 4 : n.ring === 2 ? 3 : /^Cites this|^On your list/.test(n.rel[0] || '') ? 2 : 5;
  function layout(nodes, edges, W, H, focus) {
    const cx = W / 2, cy = H / 2, ph = W < 500;
    const rx = W / 2 - (ph ? 26 : Math.min(190, W * 0.17)), ry = H / 2 - 24;
    const ns = [...nodes.values()].filter(n => n.key !== focus);
    ns.sort((p, q) => GROUP(p) - GROUP(q) || (q.w || 0) - (p.w || 0));
    const gap = 0.6;   // empty space between groups, in slots
    const slots = ns.length + gap * new Set(ns.map(GROUP)).size || 1;
    let pos = 0, last = null;
    ns.forEach(n => {
      const g = GROUP(n);
      if (last !== null && g !== last) pos += gap;
      last = g;
      const ang = -Math.PI / 2 + (pos++ + 0.5) / slots * Math.PI * 2;
      const k = n.ring === 2 ? 1 : (focus ? 0.68 : 0.82);
      n.tx = cx + Math.cos(ang) * rx * k; n.ty = cy + Math.sin(ang) * ry * k;
      n.x = n.tx; n.y = n.ty;
    });
    const f = focus && nodes.get(focus); if (f) { f.x = cx; f.y = cy; }
    const min = ph ? 22 : 30;
    for (let it = 0; it < 160; it++) {
      for (let p = 0; p < ns.length; p++) for (let q = p + 1; q < ns.length; q++) {
        const dx = ns[q].x - ns[p].x, dy = ns[q].y - ns[p].y, d = Math.sqrt(dx * dx + dy * dy) || 0.01;
        if (d >= min) continue;
        const m = (min - d) / 2 / d;
        ns[p].x -= dx * m; ns[p].y -= dy * m; ns[q].x += dx * m; ns[q].y += dy * m;
      }
      for (const n of ns) {
        n.x += (n.tx - n.x) * 0.05; n.y += (n.ty - n.y) * 0.05;
        n.x = Math.max(12, Math.min(W - 12, n.x)); n.y = Math.max(14, Math.min(H - 14, n.y));
      }
    }
    void edges;
  }

  // ---- drawing
  const size = n => n.ring === 0 ? 11 : n.t === 'a' ? 5 + Math.min(6, Math.log2(1 + (n.w || 0)) / 1.6) : n.t === 's' ? 6 + Math.min(5, Math.log2(1 + n.w) / 1.4) : 7;
  function shape(n) {
    const r = size(n), x = n.x.toFixed(1), y = n.y.toFixed(1);
    if (n.t === 'c') return `<rect x="${(n.x - r * 0.9).toFixed(1)}" y="${(n.y - r * 0.9).toFixed(1)}" width="${(r * 1.8).toFixed(1)}" height="${(r * 1.8).toFixed(1)}" rx="2"/>`;
    if (n.t === 's') return `<polygon points="${x},${(n.y - r * 1.2).toFixed(1)} ${(n.x + r * 1.2).toFixed(1)},${y} ${x},${(n.y + r * 1.2).toFixed(1)} ${(n.x - r * 1.2).toFixed(1)},${y}"/>`;
    if (n.t === 'k') return `<polygon points="${[0, 1, 2, 3, 4, 5].map(i => `${(n.x + r * 1.1 * Math.cos(Math.PI / 3 * i)).toFixed(1)},${(n.y + r * 1.1 * Math.sin(Math.PI / 3 * i)).toFixed(1)}`).join(' ')}"/>`;
    return `<circle cx="${x}" cy="${y}" r="${r.toFixed(1)}"/>`;
  }
  const EDGE_NOTE = { ci: 'cites', au: 'wrote', cl: 'is about', lc: 'leading case', nb: 'cites the same works as', sg: 'neighbours cite', co: 'co-author', kk: 'shares articles with', sw: 'wrote about' };
  function draw(stage, res, shownKinds, onSelect) {
    const { g, focus } = res;
    const W = Math.max(300, stage.clientWidth || 900), H = phone() ? 440 : 560;
    const nodes = new Map([...g.nodes].filter(([, n]) => n.key === focus || shownKinds.has(n.t)));
    const edges = [...g.edges.values()].filter(e => nodes.has(e[0]) && nodes.has(e[1]));
    layout(nodes, edges, W, H, focus);
    // labels: the focus and the heaviest nodes of each kind, fewer on phones
    const per = phone() ? 1 : 3, lab = new Set([focus]);
    for (let gi = 0; gi < 6; gi++) [...nodes.values()].filter(n => n.key !== focus && GROUP(n) === gi).sort((p, q) => (q.w || 0) - (p.w || 0)).slice(0, gi === 0 && !phone() ? 4 : per).forEach(n => lab.add(n.key));
    const line = e => {
      const a = nodes.get(e[0]), b = nodes.get(e[1]), arrow = (e[2] === 'ci' || e[2] === 'sg') && (!focus || e[0] === focus || e[1] === focus);
      const dx = b.x - a.x, dy = b.y - a.y, d = Math.sqrt(dx * dx + dy * dy) || 1, rb = size(b) + 3;
      return `<line class="sm-e sm-${e[2]} ${e[3] ? 'src-' + e[3] : ''}${focus && e[0] !== focus && e[1] !== focus ? ' x' : ''}" data-a="${esc(e[0])}" data-b="${esc(e[1])}" x1="${a.x.toFixed(1)}" y1="${a.y.toFixed(1)}" x2="${(b.x - dx / d * (arrow ? rb : 0)).toFixed(1)}" y2="${(b.y - dy / d * (arrow ? rb : 0)).toFixed(1)}"${arrow ? ' marker-end="url(#sm-ah)"' : ''}/>`;
    };
    const label = n => {
      const r = size(n) + 4, t = clip(n.label, n.key === focus ? (phone() ? 30 : 46) : phone() ? 16 : 30), tw = t.length * (phone() ? 5.9 : 6.5);
      // outward from the centre, unless the label would run off the drawing on that side
      let right = n.x >= W / 2;
      if (right && n.x + r + tw > W - 4) right = n.x - r - tw < 4 ? n.x < W / 2 : false;
      else if (!right && n.x - r - tw < 4) right = true;
      // a label that would overlap one already placed is left off (the point's card and the list still name it)
      const box = n.key === focus ? [n.x - tw / 2, n.y + r, tw, 16] : [right ? n.x + r : n.x - r - tw, n.y - 9, tw, 15];
      if (placed.some(b => box[0] < b[0] + b[2] && b[0] < box[0] + box[2] && box[1] < b[1] + b[3] && b[1] < box[1] + box[3])) return '';
      placed.push(box);
      if (n.key === focus) return `<text class="sm-lbl ctr" x="${n.x.toFixed(1)}" y="${(n.y + r + 13).toFixed(1)}" text-anchor="middle">${esc(t)}</text>`;
      return `<text class="sm-lbl" x="${(n.x + (right ? r : -r)).toFixed(1)}" y="${(n.y + 4).toFixed(1)}" text-anchor="${right ? 'start' : 'end'}">${esc(t)}</text>`;
    };
    const placed = [];
    const labelOrder = [...nodes.values()].filter(n => lab.has(n.key)).sort((p, q) => (q.key === focus) - (p.key === focus) || (q.w || 0) - (p.w || 0));
    stage.querySelector('.sm-svg-wrap').innerHTML = `<svg class="sm-svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Scholarship map around ${esc(res.title)}: ${nodes.size} items. The same links are listed below the map.">
      <defs><marker id="sm-ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path class="sm-ah" d="M0,0 L10,5 L0,10 z"/></marker></defs>
      <g class="sm-edges">${edges.map(line).join('')}</g>
      <g class="sm-nodes">${[...nodes.values()].map(n => `<g class="sm-node sm-${n.t}${n.key === focus ? ' ctr' : ''}${n.rel.some(r => /^Suggested|^Cited by \d+ of its neighbours/.test(r)) ? ' sugg' : ''}" tabindex="0" role="button" data-k="${esc(n.key)}" aria-label="${esc(KINDS[n.t].replace(/s$/, ''))}: ${esc(n.label)}">${shape(n)}</g>`).join('')}</g>
      <g class="sm-lbls">${labelOrder.map(label).join('')}</g>
    </svg><div class="sm-tip" hidden></div>`;
    const svg = stage.querySelector('svg'), tip = stage.querySelector('.sm-tip'), wrap = stage.querySelector('.sm-svg-wrap');
    const hl = key => {
      svg.querySelectorAll('.sm-node').forEach(x => x.classList.toggle('sel', x.dataset.k === key));
      svg.querySelectorAll('.sm-e').forEach(x => x.classList.toggle('hl', !!key && (x.dataset.a === key || x.dataset.b === key)));
    };
    const showTip = (el, ev) => {
      const n = nodes.get(el.dataset.k); if (!n) return;
      tip.textContent = n.label + (n.sub ? ' · ' + n.sub : ''); tip.hidden = false;
      if (window.LexPlaceTip) window.LexPlaceTip(tip, wrap, el, ev);
    };
    svg.querySelectorAll('.sm-node').forEach(el => {
      el.addEventListener('mouseenter', ev => showTip(el, ev));
      el.addEventListener('mousemove', ev => showTip(el, ev));
      el.addEventListener('mouseleave', () => { tip.hidden = true; });
      const pick = () => { tip.hidden = true; hl(el.dataset.k); onSelect(nodes.get(el.dataset.k)); };
      el.addEventListener('click', pick);
      el.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); pick(); } });
    });
    return { hl };
  }

  // ---- the list under the map (the same links, readable on any screen)
  function listHtml(res, shownKinds) {
    const { g, focus } = res;
    const groups = {};
    for (const n of g.nodes.values()) if (n.key !== focus && (!focus || n.ring !== 0 || res.kind === 'list')) (groups[n.t] = groups[n.t] || []).push(n);
    const srcOf = n => {
      const e = [...g.edges.values()].find(e => (e[0] === focus && e[1] === n.key) || (e[1] === focus && e[0] === n.key));
      return e && e[3] ? ` <span class="sm-src src-${e[3]}" title="Where this link comes from">${SRC[e[3]]}</span>` : '';
    };
    return ['s', 'a', 'c', 'k'].filter(t => groups[t] && shownKinds.has(t)).map(t => `<section class="sm-group"><h3><i class="sm-key sm-${t}"></i>${KINDS[t]} <small>${groups[t].length}</small></h3><ul class="mini-list">${groups[t].sort((p, q) => (p.ring || 0) - (q.ring || 0) || (q.w || 0) - (p.w || 0)).map(n => `<li><a class="t" href="${esc(n.href)}">${esc(n.label)}</a><div class="m">${esc(n.rel.join(' · '))}${n.sub ? ' · ' + esc(n.sub) : ''}${focus ? srcOf(n) : ''} · <a class="sm-centre" href="${mapHref(n.t + ':' + n.id)}">Map →</a></div></li>`).join('')}</ul></section>`).join('');
  }

  // article cards: the site's own card where the full record is loaded (article pages), a compact line otherwise (the map
  // page loads only the light index)
  function itemsHtml(xs) {
    xs = xs.filter(([b]) => b);
    if (!xs.length) return '';
    if (xs.every(([b]) => Array.isArray(b.tp))) return `<div class="cards">${xs.map(([b, note]) => `<div>${L().card(b)}<div class="muted-line" style="font-size:12px;margin:4px 2px 0">${esc(note)}</div></div>`).join('')}</div>`;
    return `<ul class="mini-list sm-items">${xs.map(([b, note]) => `<li><a class="t" href="${esc(L().articleHref(b))}">${esc(b.t)}</a><div class="m">${esc([(b.a || []).slice(0, 2).join(', ') + ((b.a || []).length > 2 ? ' et al.' : ''), L().journalName(b.j), b.y, b.c ? fmt(b.c) + ' citations' : ''].filter(Boolean).join(' · '))}<br>${esc(note)} · <a class="sm-centre" href="${mapHref('a:' + b.id)}">Map →</a></div></li>`).join('')}</ul>`;
  }
  function suggestionsHtml(K, list, note) {
    return itemsHtml(list.map(([x, n]) => [K.byId.get(x), note(n)]));
  }

  // ---- the page
  async function view(app, params) {
    const f = params.get('f') || '';
    const hash = location.hash;
    app.innerHTML = `<div class="fade-in"><div class="article article-wide sm-page"><div>
      <div class="crumbs"><a href="#/">Home</a><span>/</span><a href="#/search">Articles</a><span>/</span><span>Scholarship map</span></div>
      <h1>Scholarship map</h1>
      <p class="sm-intro">One map of the articles, Supreme Court cases, scholars and clauses of the Constitution around whatever you pick. Choose something to centre the map on, then tap any point to move there.</p>
      <div class="sm-pick"><input class="sm-search" type="search" placeholder="Find an article, case, scholar or clause" aria-label="Find an article, case, scholar or clause" autocomplete="off"><ul class="sm-results" hidden></ul></div>
      <div id="sm-body"><p class="muted-line"><span class="spinner sm"></span> Loading the map…</p></div>
    </div></div></div>`;
    let K;
    try { K = await ensureCore(); } catch (e) { if (location.hash === hash) document.getElementById('sm-body').innerHTML = `<p>The map's data couldn't load. <button class="btn btn-ghost btn-sm" onclick="location.reload()">Try again</button></p>`; return; }
    if (location.hash !== hash) return;
    bindSearch(app, K);
    const body = document.getElementById('sm-body');
    if (!f) return startPage(body, K);
    const [t, ...rest] = f.split(':'), id = rest.join(':');
    let res = null;
    try {
      res = t === 'a' ? await buildArticle(K, id) : t === 'c' ? await buildCase(K, id) : t === 's' ? await buildScholar(K, id) : t === 'k' ? await buildClause(K, id) : t === 'list' ? await buildList(K) : null;
    } catch (e) { res = null; }
    if (location.hash !== hash) return;
    if (!res) { body.innerHTML = `<p>That item isn't in the index. <a class="link-arrow" href="#/scholarship">Start again →</a></p>`; return; }
    if (res.empty) { body.innerHTML = `<p>Your list is empty. Save articles with ☆ Save to my list, and the map shows them with what their neighbours cite.</p>`; return; }
    render(body, K, res);
  }

  function render(body, K, res) {
    const shown = new Set(['a', 'c', 's', 'k']);
    const n = res.node;
    const kindWord = { article: 'Article', case: 'Supreme Court case', scholar: 'Scholar', clause: 'Clause', list: 'Your list' }[res.kind];
    body.innerHTML = `
      <div class="sm-focus"><span class="sm-kicker">${kindWord}</span><h2><a href="${esc(n ? n.href : '#/saved')}">${esc(res.title)}</a></h2>${n && n.sub ? `<div class="sm-sub">${esc(n.sub)}</div>` : ''}${res.note ? `<div class="sm-sub">${esc(res.note)}</div>` : ''}</div>
      <div class="sm-controls" role="group" aria-label="Show on the map">${['a', 'c', 's', 'k'].map(t => `<label class="sm-tog"><input type="checkbox" data-t="${t}" checked><i class="sm-key sm-${t}"></i>${KINDS[t]}</label>`).join('')}</div>
      <div class="sm-stage"><div class="sm-svg-wrap"></div></div>
      <div class="sm-legend"><span><i class="sm-ln src-f"></i>Full text (footnotes, opinions)</span><span><i class="sm-ln src-r"></i>Reference list (OpenAlex)</span><span><i class="sm-ln src-t"></i>Title or abstract only</span><span><i class="sm-ln sm-x"></i>Authorship, clause or shared citations</span><span><i class="sm-ln sm-sgl"></i>Suggested reading</span></div>
      <div class="sm-card" id="sm-card" hidden></div>
      ${res.kind === 'article' ? '<div id="sm-nbrs"></div>' : ''}
      ${res.kind === 'list' ? `<div id="sm-list-sg">${res.sg.length ? `<h2>Articles your saved articles' neighbours cite</h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">Not on your list. Each is cited by several articles that cite the same works as one of yours.</p>${suggestionsHtml(K, res.sg.slice(0, 12).map(([x, [n]]) => [x, n]), n => `Suggested from ${n} of your saved article${n === 1 ? '' : 's'}`)}` : '<p class="muted-line">None of your saved articles has enough citation data for suggestions yet.</p>'}</div>` : ''}
      <h2 class="sm-h">On this map</h2>
      <div class="sm-list"></div>
      <p class="attrib">Citations come from the free full texts linked on this site (footnotes and reference lists), from the reference lists that <a href="https://openalex.org" target="_blank" rel="noopener">OpenAlex</a> holds, and from case names in titles and abstracts; Supreme Court citations of articles come from the opinions (Caselaw Access Project, to about 2020). Clause links come from the site's annotated Constitution. Neighbours are articles that cite many of the same works; rare works count for more. Coverage is partial: many law reviews have no free full text and deposit no reference lists.</p>`;
    const stage = body.querySelector('.sm-stage'), card = body.querySelector('#sm-card');
    const select = n => {
      if (!n) { card.hidden = true; return; }
      card.hidden = false;
      card.innerHTML = `<span class="sm-kicker"><i class="sm-key sm-${n.t}"></i>${esc(KINDS[n.t].replace(/s$/, ''))}</span><div class="sm-card-t">${esc(n.label)}</div><div class="sm-card-m">${esc([n.sub, ...n.rel].filter(Boolean).join(' · '))}</div><div class="sm-card-a"><a class="btn btn-primary btn-sm" href="${esc(n.href)}">Open</a>${n.key !== res.focus ? `<a class="btn btn-ghost btn-sm" href="${mapHref(n.t + ':' + n.id)}">Centre the map here</a>` : ''}</div>`;
    };
    const redraw = () => { draw(stage, res, shown, select); body.querySelector('.sm-list').innerHTML = listHtml(res, shown); };
    redraw();
    body.querySelectorAll('.sm-tog input').forEach(i => i.addEventListener('change', () => { i.checked ? shown.add(i.dataset.t) : shown.delete(i.dataset.t); card.hidden = true; redraw(); }));
    let w = stage.clientWidth;
    const ro = new ResizeObserver(() => { if (!stage.isConnected) return ro.disconnect(); if (Math.abs(stage.clientWidth - w) > 40) { w = stage.clientWidth; redraw(); } });
    ro.observe(stage);
    if (res.kind === 'article') mountArticle(body.querySelector('#sm-nbrs'), K.byId.get(res.node.id), true);
  }

  function startPage(body, K) {
    const saved = savedIds().filter(x => K.byId.has(x));
    // examples worked out from the data: the scholar with the most articles, the most cited article that has neighbours,
    // the clause with the most articles
    const topScholar = [...L().authorIndex].filter(([k]) => person(k)).sort((p, q) => q[1].items.length - p[1].items.length)[0];
    const topClause = Object.entries(K.CA).sort((p, q) => q[1].length - p[1].length)[0];
    const topArt = [...K.byId.values()].filter(a => (K.O[a.id] || []).length || K.oaBy.has(a.id)).sort((p, q) => (q.c || 0) - (p.c || 0))[0];
    const ex = [topArt && ['a:' + topArt.id, clip(topArt.t, 60)], topScholar && ['s:' + topScholar[0], topScholar[1].name], topClause && ['k:' + topClause[0], K.KC[topClause[0]] ? K.KC[topClause[0]][0] : topClause[0]], ['c:1789-1850/5us137', 'Marbury v. Madison']].filter(Boolean);
    body.innerHTML = `<div class="sm-start">
      ${saved.length ? `<a class="sm-mine" href="${mapHref('list')}"><b>Your saved articles</b><span>${fmt(saved.length)} article${saved.length === 1 ? '' : 's'}, with the articles their neighbours cite that aren't on your list →</span></a>` : ''}
      <div class="sm-try"><span>Try:</span>${ex.map(([f, l]) => `<a class="tag" href="${mapHref(f)}">${esc(l)}</a>`).join('')}</div>
    </div>`;
  }

  function bindSearch(app, K) {
    const inp = app.querySelector('.sm-search'), out = app.querySelector('.sm-results');
    let t = null;
    inp.addEventListener('input', () => { clearTimeout(t); t = setTimeout(run, 180); });
    async function run() {
      const q = inp.value.trim().toLowerCase();
      if (q.length < 3) { out.hidden = true; return; }
      const res = [];
      for (const [k, e] of L().authorIndex) if (k.includes(q)) res.push(['s:' + k, e.name, `Scholar · ${e.items.length} article${e.items.length === 1 ? '' : 's'}`, e.items.length]);
      res.sort((p, q2) => q2[3] - p[3]); res.splice(4);
      const ks = Object.entries(K.KC).filter(([, v]) => v[0].toLowerCase().includes(q)).slice(0, 3).map(([k, v]) => ['k:' + k, v[0], 'Clause · ' + v[1]]);
      const arts = []; for (const a of K.byId.values()) if (a.t.toLowerCase().includes(q)) arts.push(a);
      arts.sort((p, q2) => (q2.c || 0) - (p.c || 0));
      let cs = [];
      try { const C = await cases(); for (const c of C.values()) if (c.n.toLowerCase().includes(q)) cs.push(c); } catch (e) { /* cases unavailable */ }
      cs = cs.sort((p, q2) => p.n.length - q2.n.length).slice(0, 4).map(c => ['c:' + c.id, c.n, 'Case · ' + [c.cit, c.y].filter(Boolean).join(' · ')]);
      const all = [...ks, ...res, ...cs, ...arts.slice(0, 5).map(a => ['a:' + a.id, a.t, 'Article · ' + [L().journalName(a.j), a.y].filter(Boolean).join(' · ')])];
      if (inp.value.trim().toLowerCase() !== q) return;
      out.innerHTML = all.length ? all.map(([f, l, m]) => `<li><a href="${mapHref(f)}">${esc(l)}</a><span>${esc(m)}</span></li>`).join('') : '<li><span>Nothing found.</span></li>';
      out.hidden = false;
    }
  }

  // ---- article page: nearest neighbours and what they cite (Citations tab), loaded when the tab first opens
  function mountArticle(el, a, inMap) {
    if (!el || !a) return;
    const go = async () => {
      const N = await snb(decade(a.y)).catch(() => ({}));
      const ix = window.SNB_INDEX || {};
      const r = N[a.id];
      if (!el.isConnected) return;
      const K = inMap ? await ensureCore() : null;
      const byId = K ? K.byId : new Map((L().articles || []).map(b => [b.id, b]));
      const list = (xs, note) => itemsHtml(xs.map(([x, n]) => [byId.get(x), note(n)]));
      let h = '';
      if (r && r.r && r.r.length) h += `<h2>Articles its neighbours cite</h2><p class="muted-line" style="font-size:13px;margin:-4px 0 10px">Its neighbours are the ${ix.k || 15} articles that cite the most of the same works. Each article below is cited by at least two of them, and this article doesn't cite it.</p>` + list(r.r, n => `Cited by ${n} of its neighbours`);
      if (!inMap && r && r.n && r.n.length) h += `<h2>Neighbours <small>(cite the same works)</small></h2>` + list(r.n.slice(0, 4), n => `${n} works in common`);
      if (!inMap) h += `<p><a class="link-arrow" href="${mapHref('a:' + a.id)}">Open in the scholarship map →</a></p>`;
      if (h && (r || !inMap)) h += r ? `<p class="attrib">Worked out from the citations in the footnotes and the OpenAlex reference lists${ix.asof ? ', as of ' + esc(ix.asof) : ''}; rare works count for more than often-cited ones.</p>` : '';
      el.innerHTML = h; el.hidden = !h;
    };
    const pane = el.parentElement && el.parentElement.closest('[hidden]');   // the Citations tab, until it is opened
    if (!pane || inMap) { go(); return; }
    const mo = new MutationObserver(() => { if (!pane.hidden) { mo.disconnect(); go(); } });
    mo.observe(pane, { attributes: true, attributeFilter: ['hidden'] });
  }

  window.LexScholarMap = { view, mountArticle, suggestFor };
})();
