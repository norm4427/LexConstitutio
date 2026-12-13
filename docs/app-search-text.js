/* Lex Constitutio: search inside the opinions ("In opinion text" on the search page).

   app-search.js finds records (a case by its name, citation, docket, judges and counsel). This module finds the opinions whose
   text mentions the words, across every Supreme Court and court of appeals opinion the site can show.

   Index: scripts/build_fulltext_index.py, described there. Meta in data/optext-meta.js (OPTEXT_META); postings and the
   documents table load from OPTEXT_META.base (the R2 mirror; data/optext/ when base is empty), one hashed file per word, only for the words
   asked. Nothing loads until a search asks for it, and when OPTEXT_META is missing every search answers with an empty list.

   Ranking (rank()):
   - BM25 (Robertson & Zaragoza 2009): each (word, opinion) carries its BM25 weight without idf, quantized to 31 "impact"
     levels at build time (Anh & Moffat 2005); idf is added here from the word's true document count.
   - Lists are impact-ordered and cut at OPTEXT_META.cap opinions (Lin & Trotman 2015), so a common word costs no more than a rare
     one. An opinion missing from a cut list may still hold the word: it gets the chance (df - kept) / (N - kept) of holding it,
     where a complete list gives a definite no.
   - Coverage: the score is multiplied by the square of the idf-weighted share of the query the opinion holds, so opinions
     with every word (or the rare ones) come first, as in the record search.
   - Phrases: adjacent pairs of content words that are common legal phrases ("qualified immunity", "freedom [of] speech")
     have their own lists and add to the score; for other words, being in the same paragraph counts (proximity, Metzler &
     Croft 2005 in spirit), from the first places of each word that the index keeps.
   - The top results are re-ranked with the opinion's prominence (citations, from the case index) and, once their text has
     loaded for the snippet (snippets()), by whether the words occur together exactly as typed. A quoted phrase must occur.
*/
(function () {
  'use strict';
  const core = () => window.LexCore;
  // must match scripts/build_fulltext_index.py (STOP and words())
  const STOP = new Set(('a an and are as at be been but by for from had has have he her his i if in into is it its may might more must ' +
    'no nor not of on or our shall should so such than that the their them then there these they this those to under upon was we ' +
    'were which who whom will with would you your all any can could do does did him me my other same some only own very also ' +
    'being every each made make much now out up what when where while how us said here there thus see id ibid supra infra ' +
    'cf eg ie').split(' '));
  const T = { cov: 2, bi: 0.6, para: 0.35, exact: 0.5, prior: 0.4, scotus: 1.1, rerank: 60 };
  const B36 = '0123456789abcdefghijklmnopqrstuvwxyz';

  function fold(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
      .replace(/(?<=[a-z])['’]s\b/g, '').replace(/['’]/g, '');
  }
  function tokenize(s) {
    return (fold(s).match(/[a-z0-9]+/g) || []).filter(t => (t.length > 1 || /^\d$/.test(t)) && !STOP.has(t) && t.length <= 40);
  }
  function fnv(s) {
    let h = 0x811c9dc5;
    for (const b of new TextEncoder().encode(s)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }
  const b36 = s => parseInt(s, 36);

  /* ------------------------------------------------------------ the index */
  let FT = null, metaP = null;
  const lists = new Map();
  const base = () => (FT && FT.base) || 'data/optext/';
  const ld = f => core().loadScriptOnce(base() + f);
  function ensure() {
    if (FT) return Promise.resolve(FT);
    return metaP || (metaP = core().loadData('optext-meta', 'OPTEXT_META').then(m => { FT = m; return m; }).catch(e => { metaP = null; throw e; }));
  }
  function loadShards(terms) {
    const need = [...new Set(terms.map(t => fnv(t) % FT.shards))].filter(n => !(window.LT_P && window.LT_P[n]));
    return Promise.all(need.map(n => ld('p-' + n + '.js').catch(() => null)));
  }
  /* A word's list: {df, n (opinions kept), doc: Int32Array, q: Uint8Array, refs: [string]} (refs as stored). */
  function list(t) {
    if (lists.has(t)) return lists.get(t);
    const sh = window.LT_P && window.LT_P[fnv(t) % FT.shards], e = sh && sh[t];
    let L = null;
    if (e) {
      const doc = [], q = [], refs = [];
      for (const g of e[1].split(';')) {
        const c = g.indexOf(':'), lv = b36(g.slice(0, c));
        let d = 0;
        for (const ent of g.slice(c + 1).split(',')) {
          const s = ent.indexOf('/');
          d += b36(s < 0 ? ent : ent.slice(0, s));
          doc.push(d); q.push(lv); refs.push(s < 0 ? '' : ent.slice(s + 1));
        }
      }
      L = { df: e[0], n: doc.length, doc: Int32Array.from(doc), q: Uint8Array.from(q), refs };
    }
    lists.set(t, L);
    return L;
  }
  function loadDocs(ds) {
    const need = [...new Set(ds.map(d => Math.floor(d / FT.block)))].filter(b => !(window.LT_D && window.LT_D[b]));
    return Promise.all(need.map(b => ld('d-' + b + '.js').catch(() => null)));
  }
  const docRow = d => { const b = window.LT_D && window.LT_D[Math.floor(d / FT.block)]; return b ? b[d % FT.block] : null; };
  // ref "<para>" or "~<footnote>", with "_<part>": {op, para} or {op, fn}
  function parseRef(r) {
    if (!r) return null;
    const u = r.indexOf('_'), op = u < 0 ? 0 : b36(r.slice(u + 1)), p = u < 0 ? r : r.slice(0, u);
    return p.charAt(0) === '~' ? { op, fn: b36(p.slice(1)) } : { op, para: b36(p) };
  }

  /* ------------------------------------------------------------ query */
  function parse(q) {
    const phrases = [];
    const rest = String(q || '').replace(/["“”]([^"“”]+)["“”]/g, (_, p) => { const w = tokenize(p); if (w.length > 1) phrases.push(w); return ' ' + p + ' '; });
    const seq = tokenize(rest), words = [...new Set(seq)];
    const bis = [];
    for (let i = 1; i < seq.length; i++) if (seq[i] !== seq[i - 1]) bis.push(seq[i - 1] + '_' + seq[i]);
    return { words, seq, bis: [...new Set(bis)], phrases };
  }

  /* ------------------------------------------------------------ ranking */
  function rank(P) {
    const N = FT.N, LEV = FT.levels || 31, K = (FT.k1 || 1.2) + 1;
    const idf = df => Math.log(1 + (N - df + 0.5) / (df + 0.5));
    const W = [];
    for (const w of P.words) {
      const L = list(w);
      if (!L) { W.push({ w, L: null, idf: idf(0.5), none: true }); continue; }
      W.push({ w, L, idf: idf(L.df), cut: L.n < L.df, p: L.n < L.df ? (L.df - L.n) / Math.max(1, N - L.n) : 0 });
    }
    const Wsum = W.reduce((a, x) => a + x.idf, 0) || 1;
    const C = new Map();   // doc -> {s, have: Float32 credit, refs: {word: refs}}
    const cand = d => { let c = C.get(d); if (!c) C.set(d, c = { d, s: 0, cred: 0, n: 0, refs: {} }); return c; };
    for (const x of W) {
      if (!x.L) continue;
      const L = x.L;
      for (let i = 0; i < L.n; i++) {
        const c = cand(L.doc[i]);
        c.s += x.idf * L.q[i] / LEV * K;
        c.cred += x.idf; c.n++;
        c.refs[x.w] = L.refs[i];
      }
    }
    for (const t of P.bis) {
      const L = list(t);
      if (!L) continue;
      const wi = idf(L.df) * T.bi;
      for (let i = 0; i < L.n; i++) { const c = C.get(L.doc[i]); if (c) { c.s += wi * L.q[i] / LEV * K; c.bi = (c.bi || 0) + 1; } }
    }
    const must = new Set(P.phrases.flat());
    const out = [];
    for (const c of C.values()) {
      // words this opinion is not listed under: a definite no when the list is complete, otherwise a chance
      let cred = c.cred, ok = true;
      for (const x of W) if (!(x.w in c.refs)) { if (x.cut) cred += x.idf * x.p; else if (must.has(x.w)) ok = false; }
      if (!ok) continue;
      const cov = cred / Wsum;
      let s = c.s * Math.pow(cov, T.cov);
      // the words in the same paragraph (from the first places each list keeps)
      const ws = Object.keys(c.refs);
      if (ws.length > 1) {
        const seen = new Map();
        for (const w of ws) for (const r of c.refs[w].split('/')) if (r) seen.set(r, (seen.get(r) || 0) + 1);
        let best = 0, at = '';
        for (const [r, k] of seen) if (k > best) { best = k; at = r; }
        if (best > 1) { s *= 1 + T.para * (best - 1) / (W.length - 1); c.at = at; }
      }
      c.all = W.every(x => x.w in c.refs || x.cut);   // every word whose list is complete (a cut list can't say no)
      c.cov = cov; c.score = s;
      out.push(c);
    }
    out.sort((a, b) => b.score - a.score || a.d - b.d);
    const ideal = W.reduce((a, x) => a + x.idf * K, 0) * (1 + T.para) || 1;
    return { list: out, ideal, W, total: out.filter(c => c.all).length || out.length };
  }

  function href(row, ref) {
    const r = parseRef(ref), q = [];
    if (r && r.op) q.push('op=' + r.op);
    if (r && r.para !== undefined) q.push('para=' + r.para);
    return (row[2] === 1 ? '#/circuit/' : '#/case/') + row[3] + '?tab=opinion' + (q.length ? '&' + q.join('&') : '');
  }
  // where to send the reader: the paragraph holding most of the words, else the rarest word's first place
  function bestRef(c, W) {
    if (c.at) return c.at;
    const ws = W.filter(x => x.L && c.refs[x.w]).sort((a, b) => b.idf - a.idf);
    return ws.length ? c.refs[ws[0].w].split('/')[0] : '';
  }

  // optimal string alignment distance, stopping early past max
  function edits(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let p2 = null, p1 = Array.from({ length: b.length + 1 }, (_, j) => j);
    for (let i = 1; i <= a.length; i++) {
      const c = [i];
      let lo = i;
      for (let j = 1; j <= b.length; j++) {
        let v = Math.min(p1[j] + 1, c[j - 1] + 1, p1[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (p2 && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) v = Math.min(v, p2[j - 2] + 1);
        c.push(v); if (v < lo) lo = v;
      }
      if (lo > max) return max + 1;
      p2 = p1; p1 = c;
    }
    return p1[b.length];
  }
  /* A word no opinion contains is replaced by the record search's spelling correction (opt.alts, the words it matched),
     when one is within two edits and the opinions do contain it ("Caroline Leavitt" -> karoline). */
  function respell(P, alts) {
    const fixed = {};
    for (const w of P.words) {
      if (list(w) || w.length < 4 || /\d/.test(w)) continue;
      const max = w.length >= 8 ? 2 : 1;
      const a = alts.find(x => x !== w && !P.words.includes(x) && edits(w, x, max) <= max && list(x));
      if (a) fixed[w] = a;
    }
    if (!Object.keys(fixed).length) return P;
    return Object.assign(parse(P.seq.map(w => fixed[w] || w).join(' ')), { fixed });
  }

  /* search(q, {limit, alts}) -> Promise<{list: [{type:'mention', title, meta, href, score, ...}], total, fixed}> */
  function search(q, opt) {
    opt = opt || {};
    const limit = opt.limit || 10;
    let P = parse(q);
    if (!P.words.length) return Promise.resolve({ list: [], total: 0 });
    const alts = (opt.alts || []).map(a => tokenize(a)[0]).filter(Boolean);
    return ensure().then(() => loadShards(P.words.concat(P.bis, alts))).then(() => {
      P = respell(P, alts);
      return P.fixed ? loadShards(P.bis) : null;
    }).then(() => {
      const R = rank(P);
      if (!R.list.length || R.W.every(x => x.none)) return { list: [], total: 0 };
      const top = R.list.slice(0, Math.max(limit, T.rerank));
      return loadDocs(top.map(c => c.d)).then(() => {
        for (const c of top) {
          const row = docRow(c.d);
          if (!row) { c.score = 0; continue; }
          c.row = row;
          c.score *= (1 + T.prior * (row[4] || 0)) * (row[2] === 0 ? T.scotus : 1);
        }
        top.sort((a, b) => b.score - a.score || a.d - b.d);
        const list = top.filter(c => c.row).slice(0, limit).map(c => {
          const ref = bestRef(c, R.W);
          return { type: 'mention', id: c.row[3], title: c.row[0], meta: c.row[1], href: href(c.row, ref), score: Math.min(100, 100 * c.score / R.ideal), raw: c.score,
            d: c.d, kind: c.row[2], loc: c.row[3], ref, all: c.all, note: c.all ? '' : 'some of the words' };
        });
        return { list, total: R.total, words: P.words, phrases: P.phrases, fixed: P.fixed || null };
      });
    }).catch(() => ({ list: [], total: 0 }));
  }

  /* ------------------------------------------------------------ snippets */
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  function opinionFile(it) {
    if (it.kind === 1) return { id: 'c/' + it.loc.split('/').pop(), file: (FT.cbase || 'https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/circuit/op/') + it.loc + '.js' };
    const ix = window.OPINION_INDEX || {};
    return { id: it.loc, file: ((ix.ids || []).includes(it.loc) || !ix.base ? 'data/op/' : ix.base) + it.loc.replace('/', '_') + '.js' };
  }
  function units(d) {
    const out = [];
    (d.ops || []).forEach((o, oi) => {
      (o.p || []).forEach((p, pi) => { if (p && p[0]) out.push({ op: oi, para: pi, t: p[0] }); });
      (o.fn || []).forEach((f, fi) => { const t = (f[1] || []).map(q => q && q[0]).filter(Boolean).join(' '); if (t) out.push({ op: oi, fn: fi, t: 'Footnote ' + f[0] + '. ' + t }); });
    });
    return out;
  }
  // the passage to show: most of the query's words (rare ones weigh more), the phrase as typed counting most
  function pickUnit(us, words, seqs, idf) {
    let best = null;
    for (const u of us) {
      const tk = tokenize(u.t);
      if (!tk.length) continue;
      const set = new Set(tk);
      let s = 0;
      for (const w of words) if (set.has(w)) s += idf(w);
      if (s === 0) continue;
      let ex = 0;
      for (const sq of seqs) if (sq.length > 1 && hasSeq(tk, sq)) ex++;
      s *= 1 + ex;
      if (!best || s > best.s) best = { u, s, ex };
    }
    return best;
  }
  function hasSeq(tk, sq) {
    outer: for (let i = 0; i + sq.length <= tk.length; i++) { for (let j = 0; j < sq.length; j++) if (tk[i + j] !== sq[j]) continue outer; return true; }
    return false;
  }
  function snippetHtml(t, words) {
    const rx = new RegExp('\\b(' + words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?:[\'’]s)?\\b', 'gi');
    const src = String(t);
    const m = rx.exec(src);
    const at = m ? m.index : 0, W = 260;
    let a = Math.max(0, at - 90), b = Math.min(src.length, a + W);
    if (a > 0) { const sp = src.indexOf(' ', a); if (sp > 0 && sp < at) a = sp + 1; }
    if (b < src.length) { const sp = src.lastIndexOf(' ', b); if (sp > at) b = sp; }
    const seg = src.slice(a, b);
    rx.lastIndex = 0;
    let html = '', last = 0, mm;
    while ((mm = rx.exec(seg))) { html += esc(seg.slice(last, mm.index)) + '<mark>' + esc(mm[0]) + '</mark>'; last = mm.index + mm[0].length; if (!mm[0].length) rx.lastIndex++; }
    html += esc(seg.slice(last));
    return (a > 0 ? '… ' : '') + html + (b < src.length ? ' …' : '');
  }
  /* snippets(list, q, {n}) fills in .snip (HTML with <mark>) and points .href at the passage shown, for the first n results;
     an item whose text lacks a quoted phrase is removed, and those whose passage has the words together as typed move up. */
  function snippets(items, q, opt) {
    const n = Math.min(items.length, (opt && opt.n) || 8);
    if (!n || !FT) return Promise.resolve(items);
    const fx = (opt && opt.fixed) || items.fixed || {};
    const P = parse(Object.keys(fx).length ? parse(q).seq.map(w => fx[w] || w).join(' ') : q), seqs = P.phrases.length ? P.phrases : (P.seq.length > 1 ? [P.seq] : []);
    const idf = w => { const L = list(w); return L ? Math.log(1 + (FT.N - L.df + 0.5) / (L.df + 0.5)) : 1; };
    const ixP = core().loadData('op-index', 'OPINION_INDEX').catch(() => null);
    return ixP.then(() => Promise.all(items.slice(0, n).map(it => {
      const f = opinionFile(it);
      const got = () => (window.OPINIONS || {})[f.id];
      return (got() ? Promise.resolve() : core().loadScriptOnce(f.file)).then(() => {
        const d = got();
        if (!d) return;
        const best = pickUnit(units(d), P.words, seqs, idf);
        if (!best) return;
        it.snip = snippetHtml(best.u.t, P.words);
        it.exact = best.ex > 0;
        if (P.phrases.length && best.ex < P.phrases.length) it.miss = true;
        const row = [it.title, it.meta, it.kind, it.loc];
        it.href = href(row, best.u.fn !== undefined ? '~' + best.u.fn.toString(36) + (best.u.op ? '_' + best.u.op.toString(36) : '') : best.u.para.toString(36) + (best.u.op ? '_' + best.u.op.toString(36) : ''));
      }).catch(() => {});
    }))).then(() => {
      const head = items.slice(0, n).filter(it => !it.miss), tail = items.slice(n);
      head.forEach(it => { if (it.exact) { it.raw *= 1 + T.exact; it.score = Math.min(100, it.score * (1 + T.exact)); } });
      head.sort((a, b) => b.raw - a.raw);
      items.length = 0;
      items.push(...head, ...tail);
      return items;
    });
  }

  window.LexText = { search, snippets, ensure, tokenize, _parse: parse, _debug: { T, get FT() { return FT; }, list } };
})();
