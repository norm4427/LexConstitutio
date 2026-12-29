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

   The U.S. Code ("In the U.S. Code", LexText.code): the same ranking over every section of the Code, from a second index
   in the same format (scripts/build_usc_search.py; meta data/usctext-meta.js USCTEXT_META, files LU_P and LU_D). Snippets
   come from the section text the Code pages show (app-code.js's files on the statutes mirror) and link to the subsection.

   Articles ("In article text", LexText.art): the same again over the articles whose licence allows copying
   (scripts/article_texts.py, scripts/build_article_text_search.py; meta data/arttext-meta.js, files LA_P and LA_D).
*/
(function () {
  'use strict';
  if (window.LexText) return;      // index.html loads this file; pages that ask for it again must not lose the lists already read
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

  /* ------------------------------------------------------------ the opinions */
  // One engine for two indexes in the same format: the federal opinions (LexText) and the state ones (LexText.state). cfg: the meta file and its
  // global; P, D, F the globals of the word, document and full lists; words(meta) the folder of the word list for word! and wo*d, W its global.
  function opinionEngine(cfg) {
  let FT = null, metaP = null;
  const lists = new Map();
  const base = () => (FT && FT.base) || 'data/optext/';
  const ld = f => core().loadScriptOnce(base() + f);
  function ensure() {
    if (FT) return Promise.resolve(FT);
    return metaP || (metaP = core().loadData(cfg.meta, cfg.global).then(m => { FT = m; return m; }).catch(e => { metaP = null; throw e; }));
  }
  function loadShards(terms) {
    const need = [...new Set(terms.map(t => fnv(t) % FT.shards))].filter(n => !(window[cfg.P] && window[cfg.P][n]));
    return Promise.all(need.map(n => ld('p-' + n + '.js')));
  }
  /* A word's list: {df, n (opinions kept), doc: Int32Array, q: Uint8Array, refs: [string]} (refs as stored). */
  function list(t) {
    if (lists.has(t)) return lists.get(t);
    const sh = window[cfg.P] && window[cfg.P][fnv(t) % FT.shards], e = sh && Object.hasOwn(sh, t) && sh[t];
    const L = e ? decode(e) : null;
    lists.set(t, L);
    return L;
  }
  function decode(e) {
    let L = null;
    {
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
    return L;
  }
  // every opinion that holds a word whose list was cut (f/<word>.js; indexes built from Dec 22, 2026 on): a Set, or null
  const fulls = new Map();
  function fullList(w) {
    if (!FT.full) return Promise.resolve(null);
    if (!fulls.has(w)) fulls.set(w, ld('f/' + w + '.js').then(() => {
      const s = window[cfg.F][w], b = atob(s.slice(1)), out = new Set();
      if (s[0] === 'b') { for (let i = 0; i < b.length; i++) for (let v = b.charCodeAt(i), k = 0; v; v >>= 1, k++) if (v & 1) out.add(i * 8 + k); }
      else for (let i = 0, d = 0; i < b.length;) { let g = 0, k = 0, c; do { c = b.charCodeAt(i++); g += (c & 127) * 2 ** k; k += 7; } while (c & 128); d += g; out.add(d); }
      delete window[cfg.F][w];
      return out;
    }).catch(() => { fulls.delete(w); return null; }));
    return fulls.get(w);
  }
  function loadDocs(ds) {
    const need = [...new Set(ds.map(d => Math.floor(d / FT.block)))].filter(b => !(window[cfg.D] && window[cfg.D][b]));
    return Promise.all(need.map(b => ld('d-' + b + '.js')));
  }
  const opList = t => list(t);
  const docRow = d => { const b = window[cfg.D] && window[cfg.D][Math.floor(d / FT.block)]; return b ? b[d % FT.block] : null; };
  // ref "<para>" or "~<footnote>", with "_<part>": {op, para} or {op, fn}
  function parseRef(r) {
    if (!r) return null;
    const u = r.indexOf('_'), op = u < 0 ? 0 : b36(r.slice(u + 1)), p = u < 0 ? r : r.slice(0, u);
    return p.charAt(0) === '~' ? { op, fn: b36(p.slice(1)) } : { op, para: b36(p) };
  }

  /* ------------------------------------------------------------ query */
  // The ranked index omits common words. Check quotes and distances against
  // the original paragraph, where even "of" counts as a word.
  const tokens = s => s.matchAll(/[\p{L}\p{M}0-9]+(?:['’][\p{L}\p{M}0-9]+)*/gu);
  const literal = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/’/g, "'");
  function parse(q) {
    const input = String(q || '').replace(/[“”]/g, '"');
    const parts = [], phrases = [], seq = [];
    if ((input.match(/"/g) || []).length % 2) throw Error('Close the quotation marks around the phrase.');
    let near = 0;
    const invalid = () => { throw Error('Put NEAR/1 through NEAR/100 between two words or quoted phrases.'); };
    for (const [s] of input.matchAll(/"[^"]*"|[^\s"]+/g)) {
      if (/^near\//i.test(s)) {
        if (near || !parts.length || parts.at(-1).right || !/^near\/([1-9]\d?|100)$/i.test(s)) invalid();
        near = Number(s.slice(5));
        continue;
      }
      const phrase = Array.from(tokens(s), m => literal(m[0]));
      if (!phrase.length) {
        if (s.startsWith('"')) throw Error('Enter a phrase between the quotation marks.');
        continue;
      }
      seq.push(...tokenize(s));
      if (near) {
        Object.assign(parts.at(-1), { right: phrase, near });
        near = 0;
      } else parts.push({ left: phrase, quoted: s.startsWith('"') });
    }
    if (near) invalid();
    const tests = parts.filter(x => x.quoted || x.right);
    for (const x of tests) {
      phrases.push(tokenize(x.left.join(' ')));
      if (x.right) phrases.push(tokenize(x.right.join(' ')));
    }
    const words = [...new Set(seq)];
    if (tests.length && !words.length) throw Error('Include a distinctive word. The index omits very common words.');
    const bis = [];
    for (let i = 1; i < seq.length; i++) if (seq[i] !== seq[i - 1]) bis.push(seq[i - 1] + '_' + seq[i]);
    return { words, seq, bis: [...new Set(bis)], phrases, tests };
  }

  /* ------------------------------------------------------------ ranking */
  // ix: the index to rank against (the opinions by default; the U.S. Code passes its own)
  // more: {word: numbers} opinions a cut list leaves out but the search has to look at (a search limited to one state)
  function rank(P, ix, more) {
    const F = ix ? ix.FT : FT, list = ix ? ix.list : opList;
    const N = F.N, LEV = F.levels || 31, K = (F.k1 || 1.2) + 1;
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
    if (more) for (const x of W) for (const d of more[x.w] || []) {
      const c = cand(d);
      if (x.w in c.refs) continue;
      c.s += x.idf * x.L.q[x.L.n - 1] / LEV * K * 0.7;       // weaker than the last one listed
      c.cred += x.idf; c.n++;
      c.refs[x.w] = '';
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
    if (r && r.fn !== undefined) q.push('fn=' + r.fn);
    return (row[2] === 2 ? '#/state-court/' : row[2] === 1 ? '#/circuit/' : '#/case/') + row[3] + '?tab=opinion' + (q.length ? '&' + q.join('&') : '');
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
    if (P.tests.length) return P;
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

  function bound(date, end) {
    if (!date) return '';
    if (/^\d{4}$/.test(date)) return date + (end ? '-12-31' : '-01-01');
    const d = new Date(date + 'T00:00:00Z');
    if (!/^\d{4}-\d\d-\d\d$/.test(date) || isNaN(d) || d.toISOString().slice(0, 10) !== date)
      throw Error('Use a year or a date in YYYY-MM-DD format.');
    return date;
  }

  // The v1 builder writes all Supreme Court rows before circuit rows. Apply
  // court and Supreme Court date limits before taking the highest scoring cases.
  // state opinions are numbered court by court: FT.courts = {court: [first, end), state, level}; the filters st and level pick the spans
  // the courts of appeals too: FT.circuits = {court: [first, end)}, for the filter court
  function spans(filters) {
    if (FT.circuits && FT.circuits[filters.court]) return [FT.circuits[filters.court]];
    if (!FT.courts || !filters.st && !filters.level) return null;
    return Object.values(FT.courts).filter(c => (!filters.st || c[2] === filters.st) && (!filters.level || c[3] === filters.level));
  }
  /* The year of every opinion, and the opinions of the last year with their dates ({year, from, day: opinion -> date; a Supreme Court opinion only by its year}, scripts/build_fulltext_index.py write_recent), so that a search
     limited by date needn't read the row of every match; null when the list belongs to another build of the index. */
  let recentP = null;
  function recent() {
    return recentP || (recentP = core().loadData(cfg.meta.replace('meta', 'recent'), cfg.global.replace('META', 'RECENT')).then(R => {
      if (R.base !== FT.base) return null;
      const day = new Map(), t0 = Date.parse(R.from + 'T00:00:00Z');
      let d = 0;
      for (const e of R.d.split(',')) { const i = e.indexOf('.'); d += b36(e.slice(0, i)); day.set(d, new Date(t0 + b36(e.slice(i + 1)) * 864e5).toISOString().slice(0, 10)); }
      const runs = R.y.split(',').map(e => e.split('.').map(b36)), start = [];
      runs.reduce((n, [k], i) => (start[i] = n) + k, 0);
      const run = o => { let lo = 0, hi = runs.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (start[m] <= o) lo = m; else hi = m - 1; } return lo; };
      return { from: R.from, day, year: o => runs[run(o)][1],
        // how far through its year an opinion probably is: its court's opinions of a year are numbered by date
        part: o => { const i = run(o), t = day.get(o); return t && t.startsWith(runs[i][1]) ? (Date.parse(t) - Date.parse(runs[i][1] + '-01-01')) / 316224e5 : (o - start[i]) / runs[i][0]; } };
    }).catch(() => null));
  }
  // that list, when the search asks for nothing older
  async function recentFor(filters) {
    const a = filters && bound(filters.after, false), R = a ? await recent() : null;
    return R && a >= bound(R.from, false) ? R : null;
  }
  async function candidates(rows, filters, newest) {
    const { court, after, before } = filters;
    if (filters.author && !/[a-z0-9]/.test(fold(filters.author))) throw Error('Enter a justice or judge’s name.');
    const a = bound(after, false), b = bound(before, true);
    if (a && b && a > b) throw Error('The start date must be on or before the end date.');
    const sc = c => c.d < (FT.counts.scotus || 0), span = spans(filters), late = await recentFor(filters), R = (a || b) && await recent();
    if (R) rows = rows.filter(c => { const y = R.year(c.d), s = sc(c) ? 1 : 0; return (!a || y + s >= +a.slice(0, 4)) && (!b || y - s <= +b.slice(0, 4)); });
    if (late) rows = rows.filter(c => late.day.has(c.d) && (sc(c) || late.day.get(c.d) >= a));   // the Supreme Court's exact dates are checked below
    const all = rows.filter(c => span ? span.some(([x, y]) => c.d >= x && c.d < y) : !court || (court === 'scotus') === sc(c));
    const supreme = all.filter(sc);
    const flags = { majority: [1], plurality: [1], concurrence: [2], dissent: [3], part: [2, 3] }[filters.optype];
    const by = fold(filters.author).match(/[a-z0-9]+/g) || [];
    const preferWriter = by.length || (court === 'scotus' && flags);
    let dates;
    const calendar = async () => { const S = await core().caseNames(); dates = new Map(S.cases.map(c => [c.id, c.dec || String(c.y)])); };
    if (newest && supreme.length) await calendar();
    const date = c => { const row = docRow(c.d); return (sc(c) && dates?.get(row[3])) || row[1].split(' · ').at(-1); };
    if (!a && !b && !preferWriter) return { all, eligible: () => true, date };
    if (supreme.length) {
      await loadDocs(supreme.map(c => c.d));
      // Use SCDB writer flags to prioritize likely authors before loading
      // reader text, never to exclude cases or attribute a passage.
      if (preferWriter) {
        const votes = await core().loadData('votes', 'VOTES').catch(() => null);
        if (votes) {
          const authors = votes.j.map(([name]) => {
            const parts = fold(name).match(/[a-z0-9]+/g) || [];
            return by.every(w => ['chief', 'justice', 'mr'].includes(w) || parts.includes(w));
          });
          for (const c of supreme) {
            const v = votes.c[docRow(c.d)[3]];
            if (v && [...v[2], ...v[3]].some(([i, f]) => f && authors[i] && (!flags || flags.includes(f)))) c.writer = 1;
          }
          all.sort((x, y) => (y.writer || 0) - (x.writer || 0));
        }
      }
      if (!dates && (after?.length === 10 || before?.length === 10)) await calendar();
    }
    function inRange(c) {
      if (!a && !b) return true;
      const t = date(c);
      if (!/^\d{4}(-\d\d-\d\d)?$/.test(t)) return false;
      return (!a || bound(t, false) >= a) && (!b || bound(t, true) <= b);
    }
    // Circuit rows span hundreds of remote files. Check them one ranked batch at a time.
    // With whole years and the list of years, every one left is in range.
    const years = R && a.endsWith('-01-01') === !!a && b.endsWith('-12-31') === !!b;
    return { all: all.filter(c => !sc(c) || inRange(c)), eligible: c => sc(c) || inRange(c), date, years };
  }

  async function search(q, opt) {
    opt = opt || {};
    const limit = opt.limit || 10;
    let P = parse(q);
    if (!P.words.length) return Promise.resolve({ list: [], total: 0 });
    const alts = P.tests.length ? [] : (opt.alts || []).map(a => tokenize(a)[0]).filter(Boolean);
    return ensure().then(() => loadShards(P.words.concat(P.bis, alts))).then(() => {
      P = respell(P, alts);
      return P.fixed ? loadShards(P.bis) : null;
    }).then(async () => {
      // within one court or the last year, words whose lists were cut are looked up in full
      const span = spans(opt.filters || {}), late = await recentFor(opt.filters), more = (span || late) && {};
      if (more) await Promise.all(P.words.map(async w => {
        const L = list(w), F = L && L.n < L.df && await fullList(w);
        if (F) more[w] = [...F].filter(d => (!span || span.some(([a, b]) => d >= a && d < b)) && (!late || late.day.has(d)));
      }));
      const R = rank(P, null, more);
      if (!R.list.length || R.W.every(x => x.none)) return { list: [], total: 0 };
      const { all, eligible } = await candidates(R.list, opt.filters || {});
      const page = pager(all, eligible, c => bestRef(c, R.W), R.ideal, limit);
      return { list: await page.next(), next: page.next, more: page.more,
        total: R.total, words: P.words, phrases: P.phrases, fixed: P.fixed || null };
    });
  }
  // the candidates in batches: each batch is re-ranked with the opinions' prominence once their rows have loaded
  const hit = (c, ref, ideal) => ({ type: 'mention', id: c.row[3], title: c.row[0], meta: c.row[1], href: href(c.row, ref), score: Math.min(100, 100 * c.score / ideal), raw: c.score,
    d: c.d, kind: c.row[2], loc: c.row[3], ref, all: c.all, note: c.all ? '' : 'some of the words' });
  /* the same, newest first: a year at a time, so only its rows are read; a long year in steps, by the likely date */
  function newestPager(all, { eligible, date }, R, refOf, limit) {
    const byYear = new Map(), STEP = 200;
    for (const c of all) { const y = R.year(c.d); (byYear.get(y) || byYear.set(y, []).get(y)).push(c); }
    const steps = [...byYear.keys()].sort((x, y) => y - x).flatMap(y => {
      const L = byYear.get(y).map(c => [R.part(c.d), c]).sort((x, z) => z[0] - x[0]).map(x => x[1]), out = [];
      for (let i = 0; i < L.length; i += STEP) out.push(L.slice(i, i + STEP));
      return out;
    });
    let queue = [], rest = all.length;
    async function next() {
      while (queue.length < limit && steps.length) {
        const top = steps.shift();
        rest -= top.length;
        await loadDocs(top.map(c => c.d));
        for (const c of top) c.row = docRow(c.d);
        queue.push(...top.filter(c => c.row && eligible(c)).map(c => Object.assign(hit(c, refOf(c), 1), { date: date(c) })).sort((x, y) => y.date.localeCompare(x.date)));
      }
      return queue.splice(0, limit);
    }
    return { next, more: () => !!queue.length || !!steps.length, left: () => queue.length + rest };
  }
  function pager(all, eligible, refOf, ideal, limit) {
      let cursor = 0, queue = [];
      async function next() {
        if (queue.length) return queue.splice(0, limit);
        const top = all.slice(cursor, cursor + Math.max(limit, T.rerank));
        await loadDocs(top.map(c => c.d));
        cursor += top.length;
        for (const c of top) {
          const row = docRow(c.d);
          if (!row) { c.score = 0; continue; }
          c.row = row;
          c.score *= (1 + T.prior * (row[4] || 0)) * (row[2] === 0 ? T.scotus : 1);
        }
        top.sort((a, b) => (b.writer || 0) - (a.writer || 0) || b.score - a.score || a.d - b.d);
        queue = top.filter(c => c.row && eligible(c)).map(c => hit(c, refOf(c), ideal));
        return queue.splice(0, limit);
      }
      return { next, more: () => !!queue.length || cursor < all.length, left: () => queue.length + all.length - cursor };
  }

  /* ------------------------------------------------------------ terms and connectors */
  const WORDS_MAX = 120;      // words a ! or * is looked up as, commonest first
  let wordFiles = null;
  function wordRows(k) {      // [[word, opinions]] of the index that start with these two characters
    wordFiles = wordFiles || core().loadScriptOnce(cfg.words(FT, 'index')).then(() => new Set(window[cfg.W + '_INDEX'].files));
    return wordFiles.then(F => !F.has(k) ? [] : core().loadScriptOnce(cfg.words(FT, k)).then(() => {
      let prev = '';
      return window[cfg.W][k].split(',').map(e => {
        const sp = e.indexOf(' ');
        prev = prev.slice(0, b36(e[0])) + (sp < 0 ? e.slice(1) : e.slice(1, sp));
        return [prev, sp < 0 ? 1 : b36(e.slice(sp + 1))];
      });
    }));
  }
  /* A search with a quoted phrase or NEAR/n but no other connectors, as an expression bool() can answer in full:
     {q: the phrases and distances, joined by AND, extra: the other words, which only move an opinion up}, or null. */
  function phrases(q) {
    const P = parse(q);
    if (!P.tests.length) return null;
    const w = a => '"' + a.join(' ') + '"', used = new Set(P.phrases.flat());
    return { q: P.tests.map(x => w(x.left) + (x.right ? ` NEAR/${x.near} ` + w(x.right) : '')).join(' AND '), extra: P.words.filter(x => !used.has(x)) };
  }
  // reading order of places in one opinion: its parts, and in each part the paragraphs, then the footnotes
  const placeKey = r => { const x = parseRef(r); return x.op * 1e6 + (x.fn === undefined ? x.para : 5e5 + x.fn); };
  /* Whether words that must share a paragraph can do so in an opinion, from the first places the index keeps for each:
     0 no, 1 perhaps, 2 yes, with the place. A word with fewer than PLACES places has no others in the opinion. */
  const PLACES = 3;
  function together(refs) {
    const G = refs.map(r => r ? r.split('/').filter(Boolean) : []);
    const known = G.filter(g => g.length), whole = known.filter(g => g.length < PLACES);
    if (known.length === G.length) {
      const at = G[0].find(r => G.every(g => g.includes(r)));
      if (at) return [2, at];
    }
    if (!whole.length) return [1];
    const last = new Map(known.filter(g => g.length >= PLACES).map(g => [g, placeKey(g.at(-1))]));
    return [whole[0].some(r => known.every(g => g.includes(r) || last.has(g) && placeKey(r) > last.get(g))) ? 1 : 0];
  }
  /* Every opinion that can match a parsed expression (app-boolean.js), best first, in the same shape as search(), plus
     n: how many there are; exact: each of them does match. {whole: false, common: [words]} without a list when only very
     common words limit the search, so no complete set exists. */
  async function bool(ast, opt) {
    opt = opt || {};
    await ensure();
    const terms = [], seen = new Map(), cut = [];
    (function walk(n) { if (n.t === 'term') terms.push(n); else { walk(n.a); walk(n.b); } })(ast);
    // the index words of each term: [[words standing for its 1st word], [its 2nd], ...], null for a word the index leaves out
    for (const n of terms) {
      const W = [];
      for (let i = 0; i < n.w.length; i++) {
        const w = n.w[i], open = n.wild || n.root && i === n.w.length - 1;
        if (!open) { W.push(tokenize(w)[0] === w ? [w] : null); continue; }
        if (!/^[a-z0-9]{2}/.test(w)) { W.push(null); continue; }
        let rows = window.LexBool.expand(n, await wordRows(w.slice(0, 2)));
        if (rows.length > WORDS_MAX) {
          cut.push(`${n.raw} stands for ${rows.length.toLocaleString('en-US')} words; the ${WORDS_MAX} most common were searched.`);
          rows = rows.sort((a, b) => b[1] - a[1]).slice(0, WORDS_MAX);
        }
        W.push(rows.map(r => r[0]));
      }
      // neighbours in a phrase may have a list of their own ("due_process"), which is shorter than either word's
      const content = n.w.map((w, i) => W[i] && (W[i].length === 1 && W[i][0] === w ? w : '')).filter(w => w !== null);
      n.pairs = content.slice(1).map((w, i) => content[i] && w ? content[i] + '_' + w : '').filter(Boolean);
      seen.set(n, W);
    }
    const extra = opt.extra || [];
    await loadShards([...seen.values()].flat(2).filter(Boolean).concat(terms.flatMap(n => n.pairs), extra));
    const every = new Map();
    await Promise.all([...new Set([...seen.values()].flat(2).filter(Boolean).concat(terms.flatMap(n => n.pairs)))].map(async w => {
      const L = list(w);
      if (L && L.n < L.df) { const F = await fullList(w); if (F) every.set(w, F); }
    }));
    const join = ws => {        // one set for all the words a place in a term can stand for
      if (ws.length === 1 && every.has(ws[0])) return { docs: every.get(ws[0]), whole: true };
      const docs = new Set();
      let whole = true;
      for (const w of ws) {
        const L = list(w);
        if (!L) continue;
        if (L.n < L.df && !every.has(w)) whole = false;
        for (const d of every.get(w) || L.doc) docs.add(d);
      }
      return { docs, whole };
    };
    const S = new Map(terms.map(n => [n, seen.get(n).map(ws => ws && join(ws))]));
    for (const n of terms) for (const p of n.pairs) if (list(p)) S.get(n).push(join([p]));
    const plan = window.LexBool.plan(ast, n => S.get(n)), pos = window.LexBool.positive(ast);
    if (!plan.docs) return { whole: false, common: [...new Set(pos.filter(n => !S.get(n).some(x => x && x.whole)).map(n => n.raw || n.w[0]))] };
    // words that have to share a paragraph: those of each phrase, and of the terms a distance connector joins
    const groups = n => n.t === 'term' ? seen.get(n).filter(ws => ws && ws.length === 1).map(ws => ws[0]).concat(n.pairs)
      : n.t === 'n' || n.t === 's' || n.t === 'p' ? groups(n.a).concat(groups(n.b)) : [];
    const placed = new Map();   // word -> its places by opinion
    const placesOf = w => {
      if (!placed.has(w)) { const L = list(w), m = new Map(); for (let i = 0; i < L.n; i++) if (plan.docs.has(L.doc[i])) m.set(L.doc[i], L.refs[i]); placed.set(w, m); }
      return placed.get(w);
    };
    const near = [];            // nodes every match has to satisfy
    (function walk(n) {
      if (n.t === 'and') { walk(n.a); walk(n.b); }
      else if (n.t === 'not') walk(n.a);
      else { const g = [...new Set(groups(n))].filter(list); if (g.length > 1) near.push(g.map(placesOf)); }
    })(ast);
    const sure = new Map();     // opinion -> a place that holds all the words of a node
    if (near.length) for (const d of [...plan.docs]) {
      for (const g of near) {
        const [can, at] = together(g.map(m => m.get(d)));
        if (!can) { plan.docs.delete(d); break; }
        if (can === 2) (sure.get(d) || sure.set(d, []).get(d)).push(at);
      }
    }
    // rank: each term's best weight in the opinion; terms first found in the same paragraph count extra
    const idf = L => Math.log(1 + (FT.N - L.df + 0.5) / (L.df + 0.5));
    const C = new Map([...plan.docs].map(d => [d, { d, score: 0, places: new Map(), refs: {} }]));
    let ideal = 0;
    pos.forEach((n, ti) => {
      const best = new Map();
      let top = 0;
      for (const w of new Set(seen.get(n).flat().filter(Boolean).concat(n.pairs))) {
        const L = list(w);
        if (!L) continue;
        const v = idf(L);
        top = Math.max(top, v);
        for (let i = 0; i < L.n; i++) {
          const c = C.get(L.doc[i]);
          if (!c) continue;
          const x = v * L.q[i] / (FT.levels || 31);
          if (x > (best.get(c.d) || 0)) best.set(c.d, x);
          for (const r of L.refs[i].split('/')) if (r) { const s = c.places.get(r) || new Set(); s.add(ti); c.places.set(r, s); }
        }
      }
      ideal += top;
      for (const [d, x] of best) C.get(d).score += x;
    });
    for (const w of extra) {
      const L = list(w);
      if (L) for (let i = 0; i < L.n; i++) { const c = C.get(L.doc[i]); if (c) c.score += idf(L) * L.q[i] / (FT.levels || 31); }
    }
    for (const c of C.values()) {
      let k = 0;
      for (const [r, s] of c.places) if (s.size > k) { k = s.size; c.at = r; }
      if (k > 1) c.score *= 1 + 0.5 * (k - 1) / Math.max(1, pos.length - 1);
      const s = sure.get(c.d);
      if (s) { c.score *= 1 + s.length / near.length; if (k < 2) c.at = s[0]; }
      c.all = true;
    }
    const rows = [...C.values()].sort((a, b) => b.score - a.score || a.d - b.d), f = opt.filters || {};
    const newest = opt.newest && await recent(), K = await candidates(rows, f, !!newest), { all, eligible } = K;
    const page = newest ? newestPager(all, K, newest, c => c.at || '', opt.limit || 24) : pager(all, eligible, c => c.at || '', ideal * 1.5 || 1, opt.limit || 24);
    return { whole: !cut.length, note: cut.join(' '), n: all.length, newest: !!newest, exact: plan.exact && !f.optype && !f.author && (!f.after && !f.before || !!K.years),
      list: await page.next(), next: page.next, more: page.more, left: page.left,
      rows: all, pick: (some, limit) => pager(some, eligible, c => c.at || '', ideal * 1.5 || 1, limit) };   // for app-state-survey.js
  }

  /* ------------------------------------------------------------ snippets */
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  function opinionFile(it) {
    if (it.kind === 2) { const [st, , id] = it.loc.split('/'); return { id: `s/${st}/${id}`, file: (FT.cbase || 'https://opinions.lexconstitutio.com/state/op/') + it.loc + '.js' }; }
    if (it.kind === 1) return { id: 'c/' + it.loc.split('/').pop(), file: (FT.cbase || 'https://opinions.lexconstitutio.com/circuit/op/') + it.loc + '.js' };
    const ix = window.OPINION_INDEX || {};
    return { id: it.loc, file: ((ix.ids || []).includes(it.loc) || !ix.base ? 'data/op/' : ix.base) + it.loc.replace('/', '_') + '.js' };
  }
  const types = { majority: 'Opinion of the Court', plurality: 'Plurality', dissent: 'Dissent',
    concurrence: 'Concurrence', part: 'Concurrence and dissent in part', percuriam: 'Per curiam', other: 'Other opinion' };
  function units(d, filters) {
    const out = [], by = fold(filters.author).match(/[a-z0-9]+/g) || [];
    const trim = s => (s || '').replace(/[,.:;\s]+$/, '');
    (d.ops || []).forEach((o, op) => {
      if (filters.optype && filters.optype !== o.k) return;
      const author = trim((o.a || '').split(/,? with whom|,? joined by| (?:delivered|announced) |, dissenting|, concurring/i)[0]);
      const name = fold(author).match(/[a-z0-9]+/g) || [];
      if (by.some(w => !name.includes(w))) return;
      const label = (/^(?:Order|Final order|Reporter’s|Arguments of|Appendix)/.test(author) ? [author] : [types[o.k], author]).filter(Boolean).join(' · ');   // entries no Justice signed (scripts/court_text.py)
      // app-opinion.js suppresses the repeated author heading. Never link there.
      const lead = o.a && trim(o.p[0]?.[0]) === trim(o.a);
      (o.p || []).forEach((p, para) => {
        if (lead && (!para || (para === 1 && p[0].length < 140 && /^(delivered|announced|dissenting|concurring|filed|in which|with whom|per curiam)/i.test(p[0])))) return;
        if (p?.[0]) out.push({ op, para, label, t: p[0] });
      });
      (o.fn || []).forEach(([num, ps], fn) => (ps || []).forEach((p, fp) => {
        if (p?.[0]) out.push({ op, fn, fp, label: label + ' · Footnote ' + num, t: p[0] });
      }));
    });
    return out;
  }

  // Word ranges are half open. Find the first non-overlapping pair in either
  // order. NEAR/1 means adjacent, including two occurrences of the same word.
  function occurrences(words, phrase) {
    const hits = [];
    for (let i = 0; i <= words.length - phrase.length; i++) {
      if (phrase.every((w, j) => w === words[i + j])) hits.push([i, i + phrase.length]);
    }
    return hits;
  }
  function ordered(left, right, near) {
    let j = 0;
    for (const a of left) {
      while (j < right.length && right[j][0] < a[1]) j++;
      if (j === right.length) break;
      if (right[j][0] - a[1] < near) return [a, right[j]];
    }
  }
  function ranges(text, P) {
    const spans = Array.from(tokens(text)), words = spans.map(m => literal(m[0]));
    const marked = [];
    for (const { left, right, near } of P.tests) {
      const a = occurrences(words, left);
      if (!a.length) return null;
      if (!right) { marked.push(a[0]); continue; }
      const b = occurrences(words, right);
      const pair = ordered(a, b, near) || ordered(b, a, near);
      if (!pair) return null;
      marked.push(...pair);
    }
    if (!P.tests.length) {
      const wanted = new Set(P.words);
      spans.forEach((m, i) => { if (wanted.has(fold(m[0]))) marked.push([i, i + 1]); });
    }
    return marked.map(([a, b]) => [spans[a].index, spans[b - 1].index + spans[b - 1][0].length])
      .sort((a, b) => a[0] - b[0]);
  }

  // The stretch of the text where the most of the searched words come close together, rare words counting for more:
  // {at: [start, end), s: weight}. The excerpt shows it, and the paragraph with the best one is chosen.
  const SPAN = 240;
  function focus(text, marks, idf) {
    const ws = marks.map(([a, b]) => fold(text.slice(a, b)));
    let best = null;
    for (let i = 0; i < marks.length; i++) {
      const seen = new Set();
      let s = 0;
      for (let j = i; j < marks.length && (j === i || marks[j][1] - marks[i][0] <= SPAN); j++) {
        if (seen.has(ws[j])) continue;
        seen.add(ws[j]); s += idf(ws[j]);
        const len = marks[j][1] - marks[i][0];
        if (!best || s > best.s + 1e-9 || s > best.s - 1e-9 && len < best.at[1] - best.at[0]) best = { at: [marks[i][0], marks[j][1]], s };
      }
    }
    return best;
  }
  function pickUnit(us, P, idf) {
    let best = null;
    for (const u of us) {
      const tk = tokenize(u.t), set = new Set(tk);
      let s = 0;
      for (const w of P.words) if (set.has(w)) s += idf(w);
      if (!s) continue;
      const exact = P.tests.length > 0 || (P.seq.length > 1 && occurrences(tk, P.seq).length > 0);
      if (exact) s *= 2;
      if (best && s <= best.s) continue;      // the most this paragraph can reach
      const marks = ranges(u.t, P);
      if (!marks?.length) continue;
      if (!P.tests.length) {
        const f = focus(u.t, marks, idf);
        marks.focus = f.at;
        s = (exact ? 2 : 1) * (0.75 * f.s + 0.25 * s / (exact ? 2 : 1));
        if (best && s <= best.s) continue;
      }
      best = { u, s, exact, marks };
    }
    return best;
  }

  // Center the excerpt on the verified occurrence, even if the same word
  // appears earlier. Separate windows keep both sides of a wide NEAR visible.
  function snippetHtml(t, marks, strict) {
    const windows = [];
    for (const [a, b] of strict ? marks : [marks.focus || marks[0]]) {
      let l = Math.max(0, a - 80), r = Math.min(t.length, b + 125);
      if (l) {
        const space = t.indexOf(' ', l);
        if (space >= l && space < a) l = space + 1;
      }
      if (r < t.length) {
        const space = t.lastIndexOf(' ', r);
        if (space > b) r = space;
      }
      const prev = windows.at(-1);
      if (prev && prev[1] >= l) prev[1] = Math.max(prev[1], r);
      else windows.push([l, r]);
    }
    return windows.map(([l, r]) => {
      let html = l ? '… ' : '', last = l;
      for (const [a, b] of marks) if (a >= l && b <= r && b > last) {
        html += esc(t.slice(last, a)) + '<mark>' + esc(t.slice(Math.max(a, last), b)) + '</mark>';
        last = b;
      }
      return html + esc(t.slice(last, r)) + (r < t.length ? ' …' : '');
    }).join(' ').replace(/ … … /g, ' … ');
  }

  // Verify every displayed match. Candidates outside the requested batch and
  // files that failed to load must never appear as confirmed phrase matches.
  // opt.bool: a parsed expression with connectors, which then decides what matches and what is marked.
  async function snippets(items, q, opt = {}) {
    if (!items.length || !FT) return items;
    const fx = opt.fixed || {}, src = parse(opt.bool ? '' : q);
    const P = !src.tests.length && Object.keys(fx).length ? parse(src.seq.map(w => fx[w] || w).join(' ')) : src;
    const idf = w => { const L = list(w); return L ? Math.log(1 + (FT.N - L.df + 0.5) / (L.df + 0.5)) : 1; };
    const batch = items.slice(0, opt.n || 8);
    if (batch.some(it => !it.kind)) await core().loadData('op-index', 'OPINION_INDEX');
    const checked = await Promise.all(batch.map(async it => {
      const f = opinionFile(it);
      if (!window.OPINIONS?.[f.id]) {
        try { await core().loadScriptOnce(f.file); } catch { return { failed: true }; }
      }
      const d = window.OPINIONS?.[f.id];
      if (!d) return { failed: true };
      const us = units(d, opt.filters || {});
      if (it.kind === 2 && !(opt.filters || {}).optype && !(opt.filters || {}).author) us.push({ op: 0, para: 0, label: '', t: it.title + ', ' + it.meta });   // a search for the case itself
      const at = opt.bool && window.LexBool.locate(opt.bool, us.map(u => u.t));
      const best = opt.bool ? at && { u: us[at.at], marks: at.marks, exact: true } : pickUnit(us, P, idf);
      if (!best) return null;
      const { u, marks, exact } = best;
      const ref = (u.fn === undefined ? u.para.toString(36) : '~' + u.fn.toString(36)) + (u.op ? '_' + u.op.toString(36) : '');
      let url = href([it.title, it.meta, it.kind, it.loc], ref) + (u.fp ? '&fp=' + u.fp : '');
      // The reader can verify a unique Supreme Court quotation and preserve
      // the opinion's identity on a later rebuild. Keep the paragraph link
      // for ambiguous passages, and the source footnote index for notes.
      if (it.kind === 0 && u.fn === undefined && window.LC_OPINION?.verify) {
        const strict = P.tests.length || opt.bool, first = strict ? marks[0] : marks.find(m => m[0] === marks.focus[0]);
        const a = first[0], b = strict ? marks[marks.length - 1][1] : first[1];
        const quote = u.t.slice(a, b - a > 400 ? first[1] : b);
        const before = u.t.lastIndexOf(' ', Math.max(0, a - 30)) + 1;
        const after = u.t.indexOf(' ', a + quote.length + 30);
        for (const s of new Set([quote, u.t.slice(before, after < 0 ? undefined : after)])) {
          const hit = await window.LC_OPINION.verify(it.loc, s, core());
          if (hit.href) { url = hit.href; break; }
        }
      }
      const mult = exact ? 1 + T.exact : 1;
      return { ...it, ref, exact, href: url, meta: [it.meta, u.label].filter(Boolean).join(' · '),
        snip: snippetHtml(u.t, marks, P.tests.length || opt.bool), raw: it.raw * mult, score: Math.min(100, it.score * mult) };
    }));
    const hits = checked.filter(it => it && !it.failed).sort((a, b) => b.raw - a.raw);
    items.failedIds = batch.filter((_, i) => checked[i]?.failed).map(it => it.id);
    items.failed = items.failedIds.length;
    items.splice(0, items.length, ...hits);
    return items;
  }

  return { parse, rank, decode, pickUnit, snippetHtml, types, search, bool, phrases, snippets, ensure, units, list, load: loadShards, recent, get FT() { return FT; } };
  }
  const MAIN = opinionEngine({ meta: 'optext-meta', global: 'OPTEXT_META', P: 'LT_P', D: 'LT_D', F: 'LT_F', W: 'OPTEXT_WORDS', words: (m, k) => window.lcUrl('data/optext-words/' + k + '.js') });
  // the state courts' opinions (scripts/build_fulltext_index.py --state)
  const STATE = opinionEngine({ meta: 'statetext-meta', global: 'STATETEXT_META', P: 'LX_P', D: 'LX_D', F: 'LX_F', W: 'STATETEXT_WORDS', words: (m, k) => m.base + 'w/' + k + '.js' });
  const { parse, rank, decode, pickUnit, snippetHtml, types, search, bool, phrases, snippets, ensure } = MAIN;

  /* ------------------------------------------------------------ the U.S. Code */
  // The index (scripts/build_usc_search.py): sections numbered in title order, UC.titles = {title: [first, end)}.
  // A small index of its own: meta file, and its word lists (P) and rows (D) under dir(meta).
  function smallIndex({ meta, global, P, D, dir }) {
    let M = null, metaP = null;
    const lists = new Map();
    const ld = f => core().loadScriptOnce(dir(M) + f+ '.js');
    const need = (ns, G) => [...new Set(ns)].filter(n => !(window[G] && window[G][n]));
    const X = {
      get FT() { return M; },
      ensure() {
        if (M) return Promise.resolve(M);
        return metaP || (metaP = core().loadData(meta, global).then(m => { M = m; return m; }).catch(e => { metaP = null; throw e; }));
      },
      list(t) {
        if (lists.has(t)) return lists.get(t);
        const sh = window[P] && window[P][fnv(t) % M.shards], e = sh && Object.hasOwn(sh, t) && sh[t];
        const L = e ? decode(e) : null;
        lists.set(t, L);
        return L;
      },
      idf(w) { const L = X.list(w); return L ? Math.log(1 + (M.N - L.df + 0.5) / (L.df + 0.5)) : 1; },
      shards: terms => Promise.all(need(terms.map(t => fnv(t) % M.shards), P).map(n => ld('p-' + n))),
      docs: ds => Promise.all(need(ds.map(d => Math.floor(d / M.block)), D).map(b => ld((M.rows || 'd') + '-' + b))),
      row(d) { const b = window[D] && window[D][Math.floor(d / M.block)]; return b ? b[d % M.block] : null; },
      /* The ranked rows for a query, a batch at a time. range: [first, end) limits the rows; item(c) shapes a result;
         pick(rows) keeps some of them before any is loaded; boost(row, words) lifts a loaded row (1 = no change);
         wide: { more(Q), list(word) } reads a word's other endings too. */
      async search(q, range, limit, item, pick, boost, wide) {
        const Q = parse(q);
        if (!Q.words.length) return { list: [], total: 0 };
        await X.shards(Q.words.concat(Q.bis, wide ? wide.more(Q) : []));
        const R = rank(Q, wide ? { FT: M, list: w => w.includes('_') ? X.list(w) : wide.list(w) } : X);
        if (!R.list.length || R.W.every(x => x.none)) return { list: [], total: 0 };
        let all = range ? R.list.filter(c => c.d >= range[0] && c.d < range[1]) : R.list;
        if (pick) all = pick(all);
        let cursor = 0, queue = [];
        async function next() {
          if (queue.length) return queue.splice(0, limit);
          const top = all.slice(cursor, cursor + Math.max(limit, T.rerank));
          await X.docs(top.map(c => c.d));
          cursor += top.length;
          for (const c of top) {
            c.row = X.row(c.d);
            c.score *= c.row ? (1 + T.prior * (c.row[4] || 0)) * (boost ? boost(c.row, Q.words) : 1) : 0;
          }
          top.sort((a, b) => b.score - a.score || a.d - b.d);
          queue = top.filter(c => c.row).map(c => ({ ...item(c), title: c.row[0], meta: c.row[1],
            score: Math.min(100, 100 * c.score / R.ideal), raw: c.score, d: c.d, all: c.all }));
          return queue.splice(0, limit);
        }
        return { list: await next(), next, more: () => !!queue.length || cursor < all.length, total: range ? all.length : R.total, words: Q.words, phrases: Q.phrases };
      }
    };
    return X;
  }
  // keep the checked results, best first; count the ones whose text failed to load
  function settle(items, checked) {
    const hits = checked.filter(it => it && !it.failed).sort((a, b) => b.raw - a.raw);
    items.failedIds = batch.filter((_, i) => checked[i]?.failed).map(it => it.id);
    items.failed = items.failedIds.length;
    items.splice(0, items.length, ...hits);
    return items;
  }

  const UX = smallIndex({ meta: 'usctext-meta', global: 'USCTEXT_META', P: 'LU_P', D: 'LU_D', dir: m => m.base || 'data/usctext/' });
  // "42/1983" and a subsection path "a/1" -> #/code/42/1983/a/1 (app-code.js secHref)
  function codeHref(loc, anchor) {
    const i = loc.indexOf('/');
    return '#/code/' + loc.slice(0, i) + '/' + loc.slice(i + 1).replace(/\//g, '%2F') + (anchor ? '/' + anchor : '');
  }

  /* What a section is called counts beside the words of its text: its heading, how often courts cite it, and, for the sections
     cited most, the everyday names in app-usc-heads.js. A section the search plainly names comes first. */
  const CODE = { head: 2, cited: 3, lead: 0.62, leads: 3 };
  function codeBoost(row, W) {
    if (!row[4]) return 1;   // repealed
    const cited = 1 + CODE.cited * row[4], head = new Set(tokenize(row[1]).map(stem)), by = new Map(W.map(w => [stem(w), UX.idf(w)]));
    let hit = 0, all = 0, n = 0;
    for (const [w, v] of by) { all += v; if (head.has(w)) { hit += v; n++; } }
    return n ? cited * (1 + CODE.head * Math.pow(hit / all, 2) * (0.4 + 0.6 * n / head.size)) : cited;
  }
  const codeCite = loc => { const [t, n] = [loc.slice(0, loc.indexOf('/')), loc.slice(loc.indexOf('/') + 1)]; return `${t} U.S.C. § ${n}`; };
  // the other endings of a word that the Code uses: {word: [forms]} (data/usc-forms.js, scripts/build_usc_heads.py --forms)
  let FORMS = null;
  const forms = () => FORMS ? Promise.resolve(FORMS) : core().loadData('usc-forms', 'USC_FORMS').then(F => {
    FORMS = new Map();
    for (const g of F.split('|')) { const ws = g.split(' '); for (const w of ws) FORMS.set(w, ws.filter(x => x !== w)); }
    return FORMS;
  });
  const formsOf = P => !FORMS || P.phrases.length ? [] : P.words.flatMap(w => FORMS.get(w) || []).filter(w => !P.words.includes(w));
  // one word's list joined with its other endings', which count a little less; at most the best CAP entries, as in the index
  const joined = new Map();
  function joinedList(w) {
    if (joined.has(w)) return joined.get(w);
    const own = UX.list(w), more = (FORMS && FORMS.get(w) || []).map(UX.list).filter(Boolean);
    if (!more.length) { joined.set(w, own); return own; }
    const by = new Map();
    for (const L of own ? [own, ...more] : more) for (let i = 0; i < L.n; i++) {
      const q = L.q[i] * (L === own ? 1 : 0.85), x = by.get(L.doc[i]);
      if (!x) by.set(L.doc[i], { q, r: L.refs[i] }); else { x.q = Math.max(x.q, q) + 0.15 * Math.min(x.q, q); x.r = [x.r, L.refs[i]].filter(Boolean).join('/'); }
    }
    const e = [...by].sort((a, b) => b[1].q - a[1].q || a[0] - b[0]), all = own ? [own, ...more] : more;
    const L = { n: e.length, df: Math.max(e.length, ...all.map(x => x.df)), doc: e.map(x => x[0]), q: e.map(x => x[1].q), refs: e.map(x => x[1].r) };
    joined.set(w, L);
    return L;
  }
  async function codeSearch(q, opt) {
    opt = opt || {};
    const limit = opt.limit || 10, title = String((opt.filters || {}).title || '').trim().toLowerCase().replace(/\s*app(\.|endix)?$/, 'a');
    const UC = await UX.ensure();
    if (title && !(UC.titles || {})[title]) throw Error('Title ' + title + ' isn’t in the U.S. Code index. Enter a title number from 1 to 54.');
    const plain = !parse(q).phrases.length && !/["“”]|\bnear\/\d/i.test(q);
    if (plain && opt.wide) await forms().catch(() => {});
    const [R, named] = await Promise.all([
      UX.search(q, title ? UC.titles[title] : null, limit, c => ({ type: 'code', id: c.row[3], href: codeHref(c.row[3], ''), loc: c.row[3], shard: c.row[5] }), null, codeBoost,
        plain && opt.wide && FORMS ? { more: formsOf, list: joinedList } : null),
      !plain ? [] : Promise.race([core().loadScriptOnce('app-usc-heads.js').then(() => window.LexUscHeads.find(q)), new Promise(f => setTimeout(f, 4000, []))]).catch(() => [])]);
    const lead = named.filter(x => x.score >= CODE.lead && x.score >= named[0].score * 0.8 && !/a\//.test(x.loc) && (!title || x.loc.startsWith(title + '/'))).slice(0, CODE.leads);
    if (!lead.length) return R;
    const at = new Set(lead.map(x => x.loc)), top = R.list.length ? R.list[0].raw : 1, next = R.next;
    const first = lead.map(x => ({ ...(R.list.find(i => i.loc === x.loc) || { type: 'code', id: x.loc, href: codeHref(x.loc, ''), loc: x.loc, title: codeCite(x.loc), meta: x.head }), lead: true, raw: top * (2 + x.score), score: 100 }));
    const rest = L => L.filter(i => !at.has(i.loc));
    return { ...R, list: first.concat(rest(R.list)), total: Math.max(R.total, first.length), words: R.words || [], phrases: R.phrases || [],
      next: next ? async () => rest(await next()) : async () => [], more: R.more || (() => false) };
  }

  /* Snippets from the text the Code pages show: titles.js and the title's outline (which text file holds the section),
     then that file, from the same addresses app-code.js uses, so the browser reuses whichever loaded first. */
  const R2U = 'https://statutes.lexconstitutio.com/usc/';
  const local = () => /^(localhost|127\.0\.0\.1)$/.test(globalThis.location?.hostname || '');
  const upend = {};
  function uscript(url, get) {
    const v = get();
    if (v) return Promise.resolve(v);
    if (!upend[url]) upend[url] = new Promise((res, rej) => {
      const el = document.createElement('script'); el.src = url;
      el.onload = () => { const x = get(); if (x) res(x); else { delete upend[url]; rej(new Error('Empty data file')); } };
      el.onerror = () => { delete upend[url]; rej(new Error('Couldn’t load the section text')); };
      document.body.appendChild(el);
    });
    return upend[url];
  }
  const udata = name => (UX.FT.dbase || (local() ? 'data/usc/' : R2U + 'data/')) + name + '.js?v=' + (window.LC_VER || '');
  let RP = '';
  const uTitles = () => uscript(udata('titles'), () => window.USC_TITLES).then(X => { RP = (X.rp || '') + '&b=' + (X.built || ''); return X; });
  const shardOf = {};
  function shardFor(t, key) {
    if (!shardOf[t]) shardOf[t] = uscript(udata('t' + t), () => (window.USC_T || {})[t]).then(O => {
      const m = new Map();
      const walk = ns => { for (const n of ns || []) { if (Array.isArray(n[3])) walk(n[3]); else m.set(String(n[0]), n[3]); } };
      walk(O.tree);
      return m;
    }).catch(e => { delete shardOf[t]; throw e; });
    return shardOf[t].then(m => m.get(key));
  }
  const uText = (t, n) => uscript((UX.FT.tbase || R2U + 'text/') + t + '/' + n + '.js?rp=' + RP, () => (window.USC_S || {})[t + '/' + n]);
  const strip = h => new DOMParser().parseFromString(String(h), 'text/html').body.textContent.replace(/\s+/g, ' ').trim();

  // Show only matches found in the section's text. A section the Code pages no longer hold is left out;
  // one whose text failed to load is counted in items.failed.
  async function codeSnippets(items, q, opt = {}) {
    if (!items.length || !UX.FT) return items;
    const P = parse(q);
    if (!P.tests.length) P.words = P.words.concat(formsOf(P));
    const batch = items.slice(0, opt.n || 8);
    try { await uTitles(); } catch { /* titles.js only adds the release point to the text files' addresses */ }
    const checked = await Promise.all(batch.map(async it => {
      const i = it.loc.indexOf('/'), t = it.loc.slice(0, i), key = it.loc.slice(i + 1);
      let sec;
      try {
        // the row's text file when the index has it (built from the site's own text), else the title's outline
        if (Number.isInteger(it.shard)) sec = (await uText(t, it.shard))[key];
        if (!sec) {
          const n = await shardFor(t, key);
          if (n === undefined || n === null) return null;
          sec = (await uText(t, n))[key];
        }
      } catch { return { failed: true }; }
      if (!sec) return null;
      await core().loadScriptOnce('app-code-notes.js').then(() => window.LexCodeNotes.lift(sec), () => {});   // the editors' footnotes are not the law
      // the text first; the heading only when the words are in it alone (the row already shows the heading)
      const words = pickUnit((sec.b || []).map(x => ({ anchor: x[1] || '', t: strip(x[2] || '') })), P, UX.idf);
      const best = words || pickUnit([{ anchor: '', t: sec.h || '' }], P, UX.idf);
      // the words are in the heading alone, which the row already shows, or the search names the section another way ("mail fraud"):
      // its opening words
      const first = !words && !P.tests.length && (best || it.lead) && (sec.b || [])[0], open = first ? strip(first[2] || '') : '';
      if (open) return { ...it, exact: false, snip: core().esc(open.length > 260 ? open.slice(0, 260).replace(/\s+\S*$/, '') + ' …' : open) };
      if (!best) return null;
      const { u, marks, exact } = best;
      const sub = u.anchor ? '(' + u.anchor.split('/').join(')(') + ')' : '';
      const at = sub ? (/§/.test(it.title) ? '§ ' + key + sub : it.title + sub) : '';
      const mult = exact ? 1 + T.exact : 1;
      return { ...it, exact, href: codeHref(it.loc, u.anchor), meta: [it.meta, at].filter(Boolean).join(' · '),
        snip: snippetHtml(u.t, marks, P.tests.length), raw: it.raw * mult, score: Math.min(100, it.score * mult) };
    }));
    return settle(items, checked);
  }

  /* ------------------------------------------------------------ articles */
  const AX = smallIndex({ meta: 'arttext-meta', global: 'ARTTEXT_META', P: 'LA_P', D: 'LA_D', dir: m => abase(m) + 'ix/' });
  const abase = m => m.base || core().bulkUrl('article-text/');
  // the articles are numbered by year, so a span of years is a span of numbers
  function yearSpan(M, from, to) {
    for (const y of [from, to]) if (y && !/^\d{4}$/.test(y)) throw Error('Enter a year, such as 1995.');
    if (from && to && from > to) throw Error('The first year must be on or before the last year.');
    if (!from && !to) return null;
    const ys = Object.keys(M.years).filter(y => (!from || y >= from) && (!to || y <= to)).map(y => M.years[y]);
    return ys.length ? [Math.min(...ys.map(y => y[0])), Math.max(...ys.map(y => y[1]))] : [0, 0];
  }
  async function artSearch(q, opt = {}) {
    const f = opt.filters || {}, M = await AX.ensure();
    return AX.search(q, yearSpan(M, (f.from || '').trim(), (f.to || '').trim()), opt.limit || 10,
      c => ({ type: 'arttext', id: c.row[3], href: '#/article/' + encodeURIComponent(c.row[3]), loc: c.row[3], lic: c.row[5] }));
  }
  async function artSnippets(items, q, opt = {}) {
    if (!items.length || !AX.FT) return items;
    const P = parse(q);
    return settle(items, await Promise.all(items.slice(0, opt.n || 8).map(async it => {
      let ps;
      try {
        await core().loadScriptOnce(abase(AX.FT) + 't/' + encodeURIComponent(it.loc) + '.js');
        ps = window.ART_TEXT[it.loc];
      } catch { return { failed: true }; }
      const best = ps && pickUnit(ps.map(t => ({ t })), P, AX.idf);
      if (!best) return null;
      const mult = best.exact ? 1 + T.exact : 1;
      return { ...it, exact: best.exact, meta: it.meta + ' · ' + it.lic,
        snip: snippetHtml(best.u.t, best.marks, P.tests.length), raw: it.raw * mult, score: Math.min(100, it.score * mult) };
    })));
  }

  /* ------------------------------------------------------------ points of law */
  // What later courts say a decision stands for (scripts/build_points_index.py), one row per description; results are cases,
  // each with the descriptions that matched, for #/authority and the article writer (app-authority.js).
  const PX = smallIndex({ meta: 'points-meta', global: 'POINTS_META', P: 'PT_P', D: 'PT_D', dir: () => core().bulkUrl('points/') });
  const PC = smallIndex({ meta: 'points-cir-meta', global: 'POINTS_CIR_META', P: 'PC_P', D: 'PC_D', dir: () => core().bulkUrl('points-cir/') });
  // must match stem() in scripts/build_points_index.py
  const SUFFIX = /^(.{3,}?)(?:izations?|ations?|atory|ating|ated|ates?|itions?|ements?|ments?|ities|ity|ingly|edly|ings?|ives?|ions?|ies|ied|ees?|ers?|ors?|ally|ly|ed|es|s|al|e|y)$/;
  function stem(w) {
    if (w.length < 5 || w === 'police') return /^..[^s]s$/.test(w) ? w.slice(0, -1) : w;
    w = w.replace(/bilit(?:y|ies)$/, 'bl');
    const m = SUFFIX.exec(w);
    return m ? m[1] : w;
  }
  async function pointSearch(q, opt = {}) {
    const X = opt.cir ? PC : PX;   // the courts of appeals have an index of their own
    await X.ensure();
    const R = await X.search(tokenize(q).map(stem).join(' '), null, opt.rows || 120, c => ({ type: 'point', id: c.row[3], n: c.row[2], from: c.row[5], fate: c.row[6], cov: c.cov })), by = new Map();
    for (const x of R.list) {
      const g = by.get(x.id);
      if (g) g.points.push(x); else by.set(x.id, { id: x.id, name: x.meta, raw: x.raw, score: x.score, cov: x.cov, fate: x.fate, points: [x] });
    }
    // a case that several matching descriptions name counts for a little more than one named once
    const list = [...by.values()].map(g => ({ ...g, raw: g.raw * (1 + 0.12 * Math.min(4, g.points.length - 1)) })).sort((a, b) => b.raw - a.raw);
    return { list, words: R.words || [], total: R.total };
  }

  /* ------------------------------------------------------------ state constitutions */
  // Pieces of the sections of the 50 constitutions (scripts/build_const_search.py), stemmed as above. opt.st: one state's; otherwise
  // the best opt.each pieces of every state, chosen before their text is loaded.
  const CX = smallIndex({ meta: 'const-search-meta', global: 'CONST_SEARCH_META', P: 'SC_P', D: 'SC_D', dir: () => core().bulkUrl('const-search/') });
  async function constSearch(q, opt = {}) {
    const M = await CX.ensure(), spans = Object.values(M.states), n = new Map();
    const pick = L => L.filter(c => { const s = spans.findIndex(x => c.d < x[1]), k = n.get(s) || 0; n.set(s, k + 1); return k < (opt.each || 2); });
    const R = await CX.search(tokenize(q).map(stem).join(' '), opt.st ? M.states[opt.st] : null, opt.st ? 60 : 200,
      c => ({ text: c.row[0], label: c.row[1], st: c.row[2], key: c.row[3], head: c.row[5], n: c.row[6], cov: c.cov }), opt.st ? null : pick);
    return { list: R.list, words: R.words || [] };
  }

  // engine: for other indexes in the same format (app-admin-search.js)
  window.LexText = { _code: CODE, engine: { parse, rank, decode, fnv, pickUnit, snippetHtml }, types, search, bool, phrases, snippets, ensure, tokenize, _parse: parse, parse, list: MAIN.list, load: MAIN.load, recent: MAIN.recent, get FT() { return MAIN.FT; }, _debug: { T, units: MAIN.units, get FT() { return MAIN.FT; }, list: MAIN.list, get UC() { return UX.FT; }, ulist: UX.list },
    state: { types, search: STATE.search, bool: STATE.bool, phrases: STATE.phrases, snippets: STATE.snippets, ensure: STATE.ensure, parse: STATE.parse, list: STATE.list, load: STATE.load, recent: STATE.recent, get FT() { return STATE.FT; } },
    points: { search: pointSearch, stem, ensure: PX.ensure },
    consts: { search: constSearch, ensure: CX.ensure },
    code: { search: codeSearch, snippets: codeSnippets, ensure: UX.ensure },
    art: { search: artSearch, snippets: artSnippets, ensure: AX.ensure } };
})();
