/* Lex Constitutio: site-wide search (search v2).
   One ranked index over every kind of record: Supreme Court cases, federal court of appeals decisions, appeals judges,
   justices, authors, books, statutes, clauses, Guide and Corner topics, library texts and law review articles, and,
   on the results page, the opinions that mention the words (app-search-text.js, when its index is published), and the
   sections of the U.S. Code whose text uses them (LexText.code, scripts/build_usc_search.py).

   How a query is read (parse): citations ("133 F.4th 114", "410 U.S. 113"), docket numbers, statutes ("42 U.S.C.
   § 1983", "section 1983"), courts ("9th Cir."), years, quoted phrases and the two sides of "A v. B" are recognised;
   the rest are words. Each word is also tried as its singular or plural, as the start of a longer word (while typing)
   and, for words of four letters or more, with one typo (two for long words), at a discount.

   How records are ranked (rank, rerank): BM25F (Robertson & Zaragoza 2009) over the record's fields (the two parties of
   a case, other names, people such as counsel and panel judges), with a lower bound per matched word (BM25+, Lv & Zhai
   2011); multiplied by how much of the query the record covers (weighted by how rare each word is), so a record holding
   every word, or the rare ones, outranks one holding only common ones; plus bonuses for words found next to each other
   in the query's order (after Metzler & Croft's sequential dependence model), for a party or name matched in full (the
   "exactness" rule of Algolia and Meilisearch, and Westlaw's title search) and for "A v. B" sides that line up; plus a
   factor for prominence (citations for Supreme Court cases; publication and Supreme Court review for appeals), so that
   among records the words fit equally well the one people mean most often comes first.
   Scores are scaled to 0-100: 60 or more is a confident match.

   The index is built by scripts/build_search_v2.py into data/sx/ (meta, vocabulary, hashed posting shards loaded only
   for the words a query needs, display blocks loaded only for the records shown). Articles and authors are in that index
   too (title, authors, keywords and heading; abstract words at a low weight), so a search never waits for the article
   list; the Articles tab (app.js runSearch) still searches the full list with its filters. Offline checks:
   node scripts/search_eval.js. */
(function () {
  'use strict';
  const core = () => window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => n.toLocaleString('en-US');

  /* ------------------------------------------------------------ text (must match scripts/build_search_v2.py) */
  const STOP = new Set(['v', 'vs', 'versus', 'the', 'of', 'and', 'in', 'a', 'an', 'for', 'to', 'on', 'at', 'by', 'et', 'al', 'its', 'as', 'jr', 'sr',
    'inc', 'incorporated', 'corp', 'corporation', 'co', 'company', 'llc', 'ltd', 'llp', 'lp', 'plc', 'usa']);
  const ABBR = Object.assign(Object.create(null), {
    assn: 'association', assoc: 'association', dept: 'department', dep: 'department', govt: 'government',
    natl: 'national', intl: 'international', commn: 'commission', commr: 'commissioner', commrs: 'commissioners',
    univ: 'university', bd: 'board', educ: 'education', dist: 'district', hosp: 'hospital',
    mfg: 'manufacturing', corp: 'corporation', secy: 'secretary', admr: 'administrator', admin: 'administration',
    envtl: 'environmental', fedn: 'federation', fed: 'federal', sys: 'system', servs: 'services', serv: 'service',
    twp: 'township', cnty: 'county', mun: 'municipal', emps: 'employees', empl: 'employee', ins: 'insurance',
    mut: 'mutual', tel: 'telephone', transp: 'transportation', auth: 'authority', agcy: 'agency', ctr: 'center',
    cmty: 'community', pub: 'public', prods: 'products', indus: 'industries', elec: 'electric'
  });
  // Keep model numbers together before the query parser splits on whitespace.
  const models = s => s.replace(/\b(ar[ \u2010-\u2013\u2212-]15|ak[ \u2010-\u2013\u2212-]47|m[ \u2010-\u2013\u2212-]16|b[ \u2010-\u2013\u2212-]52|k[ \u2010-\u2013\u2212-]12)s?\b/gi,
    (_, id) => id.slice(0, -3) + id.slice(-2));
  const norm = s => models(String(s || '').toLowerCase().normalize('NFD')).replace(/[̀-ͯ]/g, '')
    .replace(/\bu\.\s?s\.\s?a\./g, ' usa ').replace(/\bu\.\s?s\.(?!\s?c\b)/g, ' united states ').replace(/[’']/g, '').replace(/&/g, ' and ')
    .replace(/[^a-z0-9]+/g, ' ').trim();
  const toks = s => norm(s).split(' ').filter(Boolean).map(t => ABBR[t] || t);
  // words a query may carry that name the kind of thing wanted rather than the thing
  const QHINT = { justice: 'justice', justices: 'justice', judge: 'judge', judges: 'judge', case: '', cases: '', decision: '', opinion: '', ruling: '', mr: '', ms: '' };

  /* ------------------------------------------------------------ the index */
  const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_', B64I = new Int16Array(128).fill(-1);
  for (let i = 0; i < 64; i++) B64I[B64.charCodeAt(i)] = i;
  const B36 = '0123456789abcdefghijklmnopqrstuvwxyz';
  const TYPE_LIST = ['case', 'circuit', 'justice', 'judge', 'statute', 'clause', 'guide', 'corner', 'book', 'work', 'author', 'article',
                     'doctrine', 'issue', 'split', 'stateconst', 'cfr', 'fedreg', 'analogue', 'journal', 'ruling'];
  const HREF = { case: '#/case/', circuit: '#/circuit/', justice: '#/justice/', judge: '#/circuits/judge/', statute: '#/statutes/',
                 clause: '#/corner/constitution?c=', guide: '#/guide/', corner: '#/corner/', book: '#/book/', work: '#/library/book/',
                 doctrine: '#/doctrines/', issue: '#/issue/i', split: '#/split/', stateconst: '#/state-constitution/',
                 cfr: '#/code/cfr/', fedreg: '#/code/fedreg', analogue: '#/analogues?s=', journal: '#/search?j=', ruling: '#/ruling/', author: '#/author/', article: '#/article/' };
  let M = null, metaP = null, CP = null, ciP = null;
  const base = () => window.SX_BASE || 'data/sx/';
  const ld = f => core().loadScriptOnce(base() + f);

  function ensureIndex() {
    if (M) return Promise.resolve(M);
    return metaP || (metaP = Promise.all([ld('meta.js'), ld('vocab.js')]).then(() => { prep(); return M; }).catch(e => { metaP = null; throw e; }));
  }
  // the Supreme Court case list (the research assistant uses it; here only for "page 120 of 410 U.S." look-ups)
  function ensureCases() {
    if (CP) return Promise.resolve(CP);
    return ciP || (ciP = core().loadData('caseindex', 'CASE_INDEX').then(x => { CP = prepCases(x); return CP; }).catch(e => { ciP = null; throw e; }));
  }
  function prepCases(CIx) {
    const byCite = new Map(), vols = new Map();
    for (const r of CIx.n) {
      const m = /^(\d+) U\.S\. (\d+)$/.exec(r[7] || r[2] || '');
      if (!m || r[8]) continue;   // r[8]: another case begins on that page, and the citation means that one
      const o = { r, vol: +m[1], pg: +m[2] };
      byCite.set(o.vol + ' ' + o.pg, o);
      if (!vols.has(o.vol)) vols.set(o.vol, []);
      vols.get(o.vol).push(o);
    }
    for (const a of vols.values()) a.sort((x, y) => x.pg - y.pg);
    return { byCite, vols };
  }

  function prep() {
    const m = window.SX_META, N = m.N;
    const typeOf = new Uint8Array(N), prior = new Float32Array(N), two = new Uint8Array(N);
    for (const [t, [a, b]] of Object.entries(m.types)) typeOf.fill(TYPE_LIST.indexOf(t), a, b);
    for (let i = 0; i < N; i++) { const v = B64I[m.prior.charCodeAt(i)]; prior[i] = (v >> 1) / 31; two[i] = v & 1; }
    const words = [], df = new Map();
    addWords(window.SX_VOCAB, words, df);
    M = { N, Ntot: N, shards: m.shards, block: m.block, types: Object.assign({}, m.types),
      avg: [0, 1, 2, 3, 4, 5, 6, 7].map(f => +(m.avg[f] || 1)), typeOf, prior, two, words, df, byLen: [], post: new Map(), authors: [], apost: new Map() };
    // authors, from the articles in memory (an index built before authors were in it): records N .. N + number of authors - 1
    const C = core();
    if (!m.types.author && C && C.authorIndex && C.authorIndex.size) {
      const A = [...C.authorIndex.values()].sort((a, b) => b.items.length - a.items.length);
      const aType = TYPE_LIST.indexOf('author'), Nt = N + A.length;
      const tO = new Uint8Array(Nt), pr = new Float32Array(Nt), tw = new Uint8Array(Nt);
      tO.set(typeOf); pr.set(prior); tw.set(two);
      A.forEach((e, k) => {
        const d = N + k, tk = toks(e.name), len = Math.min(15, tk.filter(t => !STOP.has(t)).length);
        tO[d] = aType; pr[d] = Math.min(1, 0.25 + Math.log10(e.items.length + 1) * 0.3);
        const seen = new Set();
        tk.forEach((t, pos) => {
          if (STOP.has(t)) return;
          let P = M.apost.get(t); if (!P) M.apost.set(t, P = { docs: [], codes: [] });
          P.docs.push(d); P.codes.push((Math.min(pos, 31) << 4) | len);
          if (!seen.has(t)) { seen.add(t); if (!df.has(t)) { words.push(t); df.set(t, 0); } df.set(t, df.get(t) + 1); }
        });
        M.authors.push({ d, name: e.name, n: e.items.length });
      });
      M.typeOf = tO; M.prior = pr; M.two = tw; M.Ntot = Nt;
      M.types.author = [N, Nt];
    }
    wordLists();
    M.cS = []; M.cM = []; M.mark = new Uint8Array(M.Ntot); M.pre = new Float32Array(M.Ntot);
  }
  // vocabulary: front-coded "<prefix length><rest>,<df base 36>;..."
  function addWords(str, words, df) {
    let prev = '';
    for (const p of str.split(';')) {
      const c = p.lastIndexOf(','), w = prev.slice(0, B36.indexOf(p[0])) + p.slice(1, c);
      if (!df.has(w)) words.push(w);
      df.set(w, (df.get(w) || 0) + parseInt(p.slice(c + 1), 36)); prev = w;
    }
  }
  function wordLists() {
    const words = M.words.sort();
    M.byLen = []; M.mask = new Int32Array(words.length);
    for (let i = 0; i < words.length; i++) { const L = words[i].length; (M.byLen[L] || (M.byLen[L] = [])).push(i); M.mask[i] = lmask(words[i]); }
    M.exp = new Map();
  }
  // the first word at or after t in the sorted list
  function wordAt(t) { const W = M.words; let lo = 0, hi = W.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (W[mid] < t) lo = mid + 1; else hi = mid; } return lo; }
  // words in only one or two records have their own file (vocab-rare.js), read when a query word is not among the others
  let rareP = null;
  function rareFor(P) {
    const n = P.words.length - 1;
    if (!P.words.some((w, i) => !dfOf(w.t) && !(P.typeahead && i === n && (M.words[wordAt(w.t)] || '').startsWith(w.t)))) return Promise.resolve();
    return rareP || (rareP = ld('vocab-rare.js').then(() => {
      if (window.SX_RARE) { addWords(window.SX_RARE, M.words, M.df); wordLists(); window.SX_RARE = null; }
    }).catch(() => { rareP = null; }));
  }
  const dfOf = t => (M.df.get(t) || 0);
  const idf = n => Math.log(1 + (M.Ntot - n + 0.5) / (n + 0.5));

  function fnv(s) {
    let h = 0x811c9dc5;
    for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; }
    return h >>> 0;
  }
  function decode(str) {
    const docs = [], codes = [];
    let i = 0, last = 0;
    while (i < str.length) {
      let g = 0, mul = 1, v;
      do { v = B64I[str.charCodeAt(i++)]; g += (v & 31) * mul; mul *= 32; } while (v & 32);
      last += g; docs.push(last);
      codes.push((B64I[str.charCodeAt(i)] << 6) | B64I[str.charCodeAt(i + 1)]); i += 2;
    }
    return { docs, codes };
  }
  // postings for these terms (static shards plus authors), decoded once and kept
  function loadTerms(terms) {
    const need = [...new Set(terms)].filter(t => !M.post.has(t));
    const shards = [...new Set(need.map(t => fnv(t) % M.shards))].filter(s => !(window.SX_P && window.SX_P[s]));
    return Promise.all(shards.map(s => ld('p-' + s + '.js').catch(() => null))).then(() => {
      for (const t of need) {
        const s = window.SX_P && window.SX_P[fnv(t) % M.shards];
        const P = s && s[t] ? decode(s[t]) : { docs: [], codes: [] };
        const A = M.apost.get(t);
        if (A) { P.docs = P.docs.concat(A.docs); P.codes = P.codes.concat(A.codes); }
        M.post.set(t, { docs: Int32Array.from(P.docs), codes: Uint16Array.from(P.codes) });
      }
    });
  }
  function loadBlocks(ds) {
    const need = [...new Set(ds.filter(d => d < M.N).map(d => Math.floor(d / M.block)))].filter(b => !(window.SX_D && window.SX_D[b]));
    return Promise.all(need.map(b => ld('d-' + b + '.js').catch(() => null)));
  }
  function show(d) {
    const t = TYPE_LIST[M.typeOf[d]];
    if (t === 'author' && d >= M.N) { const a = M.authors[d - M.N]; return { type: t, title: a.name, meta: `${a.n} article${a.n === 1 ? '' : 's'} in the index`, href: core().authorHref(a.name), id: a.name, n: a.n }; }
    const b = window.SX_D && window.SX_D[Math.floor(d / M.block)], r = b && b[d % M.block];
    if (!r) return null;
    const tail = r[2], href = tail.charAt(0) === '#' ? tail : HREF[t] + tail;
    return { type: t, title: r[0], meta: r[1], href, id: tail.split('?')[0], flag: r[3] || 0 };
  }

  /* ------------------------------------------------------------ edit distance (optimal string alignment), bounded */
  // the letters a word has, as bits: one edit changes at most two of them, so most words are ruled out before any
  // distance is computed
  function lmask(w) { let m = 0; for (let i = 0; i < w.length; i++) { const c = w.charCodeAt(i) - 97; m |= 1 << (c >= 0 && c < 26 ? c : 26 + (c & 3)); } return m; }
  function pop(x) { x -= (x >>> 1) & 0x55555555; x = (x & 0x33333333) + ((x >>> 2) & 0x33333333); return (((x + (x >>> 4)) & 0x0f0f0f0f) * 0x01010101) >>> 24; }
  function osa(a, b, max) {
    const la = a.length, lb = b.length;
    if (Math.abs(la - lb) > max) return max + 1;
    let p2 = null, p1 = new Array(lb + 1), cur;
    for (let j = 0; j <= lb; j++) p1[j] = j;
    for (let i = 1; i <= la; i++) {
      cur = new Array(lb + 1); cur[0] = i; let lo = i;
      for (let j = 1; j <= lb; j++) {
        const c = a.charCodeAt(i - 1) === b.charCodeAt(j - 1) ? 0 : 1;
        let v = Math.min(p1[j] + 1, cur[j - 1] + 1, p1[j - 1] + c);
        if (i > 1 && j > 1 && a.charCodeAt(i - 1) === b.charCodeAt(j - 2) && a.charCodeAt(i - 2) === b.charCodeAt(j - 1)) v = Math.min(v, p2[j - 2] + 1);
        cur[j] = v; if (v < lo) lo = v;
      }
      if (lo > max) return max + 1;
      p2 = p1; p1 = cur;
    }
    return p1[lb];
  }

  /* ------------------------------------------------------------ reading the query */
  const ORDN = { first: 1, '1st': 1, second: 2, '2d': 2, '2nd': 2, third: 3, '3d': 3, '3rd': 3, fourth: 4, '4th': 4, fifth: 5, '5th': 5, sixth: 6, '6th': 6, seventh: 7, '7th': 7, eighth: 8, '8th': 8, ninth: 9, '9th': 9, tenth: 10, '10th': 10, eleventh: 11, '11th': 11 };
  const REP = "u\\.?\\s?s\\.?(?:\\s?app\\.?\\s?d\\.?\\s?c\\.?)?|s\\.?\\s?ct\\.?|l\\.?\\s?ed\\.?(?:\\s?2d)?|f\\.?\\s?supp\\.?(?:\\s?[23]d)?|fed\\.?\\s?app['’]?x\\.?|f\\.?\\s?app['’]?x\\.?|f\\.?\\s?(?:2d|3d|4th)|b\\.?\\s?r\\.?|f\\.?\\s?r\\.?\\s?d\\.?|f\\.(?=\\s)";
  const CITE_RE = new RegExp('(?:^|[^\\w.])(\\d{1,4})\\s*(' + REP + ')\\s*(\\d{1,5})(?:\\s*,\\s*\\d{1,5}(?:[-–]\\d{1,5})?)?(?![\\w])', 'gi');
  const USVOL_RE = /(?:^|\s)(\d{1,3})\s*u\.?\s?s\.?(?:\s|$)/i;
  function citeKey(vol, rep, page) {
    let r = rep.toLowerCase().replace(/[^a-z0-9]/g, '');
    r = { fedappx: 'fappx', fedapp: 'fappx', fapp: 'fappx' }[r] || r;
    return '#c' + (+vol) + r + (+page);
  }
  function parse(q0, typeahead) {
    let s = ' ' + models(String(q0 || '')).replace(/[“”„]/g, '"').replace(/\s+/g, ' ') + ' ';
    const P = { raw: String(q0 || '').trim(), keys: [], words: [], opt: [], info: {}, pref: '', typeahead };
    const cut = m => { s = s.replace(m, ' '); };
    let m;
    // citations: "133 F.4th 114", "410 U.S. 113, 153", "543 U. S. 631"
    CITE_RE.lastIndex = 0;
    const cites = [];
    while ((m = CITE_RE.exec(s))) cites.push(m);
    for (const c of cites) {
      const key = citeKey(c[1], c[2], c[3]);
      P.keys.push({ key, W: 14, kind: 'cite' });
      if (/^#c\d+us\d+$/.test(key)) P.usCite = [+c[1], +c[3]];
      P.info.cite = c[0].trim().replace(/^[^\d]+/, '');
      cut(c[0]);
    }
    // statutes: "42 U.S.C. § 1983", "section 1983", "§ 1983"
    if ((m = /(\d{1,2})\s*u\.?\s?s\.?\s?c\.?\s*(?:a\.?\s*)?(?:§+|sec(?:tion)?\.?)?\s*(\d{1,6}[a-z]?)\b/i.exec(s))) {
      P.keys.push({ key: '#usc' + +m[1] + ':' + m[2].toLowerCase(), W: 12, kind: 'statute', alt: '#sec' + m[2].toLowerCase() });
      cut(m[0]);
    } else if ((m = /(?:§+|\bsec(?:tion)?\.?)\s*(\d{3,5}[a-z]?)\b/i.exec(s))) {
      P.keys.push({ key: '#sec' + m[1].toLowerCase(), W: 9, kind: 'statute' });
      cut(m[0]);
    } else if (!cites.length && USVOL_RE.test(s) && !/[a-z]{3,}/i.test(s.replace(USVOL_RE, ' '))) {
      P.usVol = +USVOL_RE.exec(s)[1]; cut(USVOL_RE);
    }
    // docket numbers: "No. 24-5004", "02-1472", "19-35420"
    while (!/\b(?:pub(?:lic)?\.?\s*l(?:aw|\.)?|p\.\s?l\.)\s*(?:no\.?\s*)?\d/i.test(s) && (m = /(?:\bnos?\.?\s*)?(?:^|[^\w-])(\d{1,2}-\d{1,6}(?:-[a-z]{1,4})?)(?![\w-])/i.exec(s))) {
      const d = m[1].toLowerCase(), z = d.replace(/^(\d{2})-0+(\d)/, '$1-$2');
      P.keys.push({ key: '#d' + d, W: 11, kind: 'docket', alt: z !== d ? '#d' + z : '' });
      P.info.docket = m[1];
      cut(m[0]);
    }
    // courts
    if ((m = /\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|1st|2d|2nd|3d|3rd|4th|5th|6th|7th|8th|9th|10th|11th)\s+cir(?:cuit|\.|\b)(?:\s+court)?(?:\s+of\s+appeals)?/i.exec(s))) { P.keys.push({ key: '#ct:ca' + ORDN[m[1].toLowerCase()], W: 1.6, kind: 'court' }); cut(m[0]); }
    else if ((m = /\bd\.?\s?c\.?\s+cir(?:cuit|\.|\b)/i.exec(s))) { P.keys.push({ key: '#ct:cadc', W: 1.6, kind: 'court' }); cut(m[0]); }
    else if ((m = /\bfed(?:eral|\.)?\s+cir(?:cuit|\.|\b)/i.exec(s))) { P.keys.push({ key: '#ct:cafc', W: 1.6, kind: 'court' }); cut(m[0]); }
    else if ((m = /\bca(\d{1,2}|dc|fc)\b/i.exec(s)) && (/^(dc|fc)$/i.test(m[1]) || +m[1] <= 11)) { P.keys.push({ key: '#ct:ca' + m[1].toLowerCase(), W: 1.6, kind: 'court' }); cut(m[0]); }
    // "Supreme Court": prefer its cases; the words still count where a title has them ("Judicial Review & the Supreme Court")
    else if ((m = /\b(?:the\s+)?(?:u\.?s\.?\s+)?supreme\s+court\b|\bscotus\b/i.exec(s)) && s.replace(m[0], ' ').trim()) { P.pref = 'case'; if (/supreme/i.test(m[0])) P.opt.push('supreme', 'court'); cut(m[0]); }
    // quoted phrases
    let nph = 0;
    s = s.replace(/"([^"]+)"/g, (x, p) => ' \u0001' + (nph++) + ' ' + p + ' \u0002 ');
    // a year, when there is more than the year
    const yr = /(?:^|\s)(17[89]\d|18\d\d|19\d\d|20[0-3]\d)(?=\s|$)/.exec(s);
    if (yr) { P.keys.push({ key: '#y' + yr[1], W: 1.4, kind: 'year' }); P.info.year = yr[1]; s = s.replace(yr[0], ' '); }
    // "A v. B"
    const vs = s.split(/\s(?:v|vs|versus)\.?\s/i);
    const sides = vs.length === 2 ? [vs[0], vs[1]] : [s];
    let pos = 0, phrase = -1;
    sides.forEach((part, si) => {
      for (const raw of part.split(/\s+/)) {
        if (raw === '\u0002') { phrase = -1; continue; }
        if (raw.charAt(0) === '\u0001') { phrase = +raw.slice(1); continue; }
        for (const t of toks(raw)) {
          if (STOP.has(t)) { pos++; continue; }
          P.words.push({ t, pos: pos++, side: sides.length === 2 ? (si ? 'B' : 'A') : '', phrase });
        }
      }
      pos += 2;
    });
    // words that only say what kind of thing is wanted ("Justice Scalia", "Judge Pan", "Leavitt case")
    if (P.words.length > 1) {
      const keep = P.words.filter(w => !(w.t in QHINT));
      const hint = P.words.find(w => QHINT[w.t]);
      if (keep.length) { if (hint) { P.pref = QHINT[hint.t]; P.opt.push(hint.t); } P.words = keep; }
    }
    P.ws = P.words.map(w => w.t);
    return P;
  }

  /* each query word, with what else it may match in the index */
  function plurals(t) {
    const o = [];
    if (t.length < 4 || /\d/.test(t)) return o;
    if (/ies$/.test(t)) o.push(t.slice(0, -3) + 'y');
    if (/(s|x|z|ch|sh)es$/.test(t)) o.push(t.slice(0, -2));
    if (/s$/.test(t) && !/ss$/.test(t)) o.push(t.slice(0, -1));
    if (!/s$/.test(t)) { o.push(t + 's'); if (/[^aeiou]y$/.test(t)) o.push(t.slice(0, -1) + 'ies'); if (/(x|z|ch|sh)$/.test(t)) o.push(t + 'es'); }
    return o;
  }
  function expand(w, last, typeahead) {
    const key = w.t + (last && typeahead ? '\u0001' : '');
    let r = M.exp.get(key);
    if (!r) { r = expand0(w.t, last, typeahead); if (M.exp.size > 2000) M.exp.clear(); M.exp.set(key, r); }
    return r.map(a => Object.assign({}, a));
  }
  function expand0(t, last, typeahead) {
    const df0 = dfOf(t), alts = [];
    const have = new Set();
    const add = (term, wt, k, extra) => { if (have.has(term)) return; have.add(term); alts.push(Object.assign({ term, w: wt, k }, extra || {})); };
    if (df0) add(t, 1, 0);
    for (const v of plurals(t)) if (dfOf(v)) add(v, 0.86, 1);
    const isNum = /^\d+$/.test(t);
    // the start of a longer word: the last word while typing, or any word the index lacks
    if (!isNum && t.length >= 2 && ((last && typeahead) || (!df0 && t.length >= 3))) {
      const W = M.words;
      const c = [];
      for (let i = wordAt(t); i < W.length && W[i].startsWith(t) && c.length < 4000; i++) if (W[i] !== t) c.push(W[i]);
      c.sort((a, b) => dfOf(b) - dfOf(a));
      for (const v of c.slice(0, t.length <= 2 ? 6 : 12)) add(v, 0.6 + 0.3 * t.length / v.length, 2);
    }
    // a typo: one edit for words of 4-7 letters, two for 8 or more; not for words the index has many times
    if (!isNum && !/^[a-z]+\d+$/.test(t) && t.length >= 4 && df0 < 400) {
      const max = t.length >= 8 ? 2 : 1, c = [], tm = lmask(t);
      for (let L = t.length - max; L <= t.length + max; L++) for (const i of M.byLen[L] || []) {
        if (pop(M.mask[i] ^ tm) > 2 * max) continue;
        const v = M.words[i];
        if (v === t || have.has(v)) continue;
        const d = osa(t, v, max);
        if (d <= max) c.push([d, v]);
      }
      c.sort((a, b) => a[0] - b[0] || dfOf(b[1]) - dfOf(a[1]));
      for (const [d, v] of c.slice(0, T.typoN)) add(v, d === 1 ? 0.64 : 0.46, 3, { dist: d });
    }
    return alts;
  }

  /* ------------------------------------------------------------ ranking */
  const W_F = [1, 1, 0.45, 0.35, 0.3, 0.12, 0.22, 1];      // field weights: party/name, second party, other names, people, article keywords, abstract, case about, keys
  const COV_F = [1, 1, 0.85, 0.7, 0.6, 0.45, 0.6, 1];      // how fully a word found in that field counts as found
  const B_F = [0.75, 0.75, 0.6, 0.3, 0.3, 0.5, 0.4, 0];
  const K1 = 1.2, DELTA = 0.25;
  const T = { cov: 2, prior: 0.6, prox: 0.45, near: 0.2, exact: 0.7, whole: 0.6, people: 0.35, side: 0.3, swap: 0.15, pref: 1.15, phrase: 0.45, surname: 1, prefPerson: 1.3, initials: 0.9, caseW: 1, typoN: 16, typoEx: 0.6, swapEx: 0.5, optW: 0.5, subjW: 0.5, subjC: 0.85 };
  const TOPK = 220, T_CASE = TYPE_LIST.indexOf('case');
  // how much each kind of record is wanted when the words fit equally well: on this site a surname most often means the
  // justice, and a one-word byline ("Scalia") is usually that person writing
  const TYPEW = { justice: 1.08, judge: 1, author: 0.9, case: 1 };

  function concepts(P) {
    const C = [];
    P.words.forEach((w, i) => {
      const alts = expand(w, i === P.words.length - 1, P.typeahead);
      const W = dfOf(w.t) ? idf(dfOf(w.t)) : alts.reduce((mx, a) => Math.max(mx, idf(dfOf(a.term)) * a.w), 0);
      C.push({ kind: 'word', q: w.t, pos: w.pos, side: w.side, phrase: w.phrase, alts, W: alts.length ? Math.max(0.6, W) : 0, Wq: dfOf(w.t) ? idf(dfOf(w.t)) : Infinity });
    });
    // words that help where present but are not required (see parse)
    P.opt.forEach((t, i) => { if (dfOf(t)) C.push({ kind: 'word', opt: true, q: t, pos: 90 + i, side: '', phrase: -1, alts: [{ term: t, w: 1, k: 0 }], W: idf(dfOf(t)), Wq: idf(dfOf(t)) }); });
    for (const k of P.keys) {
      const alts = [{ term: k.key, w: 1, k: 0 }];
      if (k.alt) alts.push({ term: k.alt, w: k.kind === 'statute' ? 0.8 : 1, k: 0 });
      C.push({ kind: k.kind, q: k.key, pos: -1, side: '', phrase: -1, alts, W: k.W });
    }
    return C;
  }

  function bsearch(a, x) { let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] < x) lo = m + 1; else hi = m; } return lo; }

  // every occurrence of concept c in record d: [{f, pos, len, w, k}]
  function occ(c, d) {
    const o = [];
    for (const a of c.alts) {
      const P = M.post.get(a.term); if (!P) continue;
      for (let j = bsearch(P.docs, d); j < P.docs.length && P.docs[j] === d; j++) { const code = P.codes[j]; o.push({ f: code >> 9, pos: (code >> 4) & 31, len: code & 15, w: a.w, k: a.k }); }
    }
    return o;
  }

  function rank(P) {
    const C = concepts(P).filter(c => c.W > 0), nC = C.length;
    if (!nC) return { C, hits: [], counts: {} };
    const req = C.filter(c => !c.opt), Wsum = req.reduce((s, c) => s + c.W, 0) || 1, Wavg = Wsum / (req.length || 1);
    const N = M.Ntot, mark = M.mark, pre = M.pre, touched = [];
    while (M.cS.length < nC) { M.cS.push(new Float32Array(N)); M.cM.push(new Float32Array(N)); }
    C.forEach((c, i) => {
      const cS = M.cS[i], cM = M.cM[i];
      for (const a of c.alts) {
        const P = M.post.get(a.term); if (!P || !P.docs.length) continue;
        // another form of the word is never worth more than the word itself ("smiths" for "smith")
        const id = c.kind === 'word' ? Math.min(idf(Math.max(1, dfOf(a.term))), c.Wq) : c.W, docs = P.docs, codes = P.codes;
        a.df = docs.length;
        for (let p = 0; p < docs.length;) {
          const d = docs[p]; let tf = 0, fm = 0;
          while (p < docs.length && docs[p] === d) {
            const code = codes[p++], f = code >> 9;
            if (f === 7) { tf += 1; fm = 1; }
            else if (!(code & 15)) { tf += W_F[f] * T.initials; if (COV_F[f] * T.initials > fm) fm = COV_F[f] * T.initials; }   // initials ("FEC")
            else if (f === 5 && M.typeOf[d] === T_CASE) { const v = 0.4 + 0.04 * (code & 15); tf += T.subjW * v; if (T.subjC * v > fm) fm = T.subjC * v; }   // a case's subject words, by strength
            else { tf += W_F[f] / (1 - B_F[f] + B_F[f] * (code & 15) / M.avg[f]); if (COV_F[f] > fm) fm = COV_F[f]; }
          }
          const sc = a.w * id * ((tf * (K1 + 1)) / (tf + K1) + DELTA), mm = a.w * fm;
          if (!mark[d]) { mark[d] = 1; touched.push(d); }
          if (sc > cS[d]) cS[d] = sc;
          if (mm > cM[d]) cM[d] = mm;
        }
      }
    });
    // first pass: coverage x BM25F + prior; the best TOPK of each kind go on to the second
    const per = {}, counts = {}, hits = [];
    for (const d of touched) {
      let cov = 0, sc = 0;
      for (let i = 0; i < nC; i++) { const m = M.cM[i][d]; if (m > 0) { if (C[i].opt) sc += T.optW * M.cS[i][d]; else { cov += C[i].W * m; sc += M.cS[i][d]; } } }
      const cv = cov / Wsum, t = M.typeOf[d];
      pre[d] = Math.pow(cv, T.cov) * sc * (1 + T.prior * M.prior[d]);
      (per[t] || (per[t] = [])).push(d);
      if (cv >= (nC > 1 ? 0.5 : 0.99)) counts[TYPE_LIST[t]] = (counts[TYPE_LIST[t]] || 0) + 1;
    }
    for (const t in per) {
      const L = per[t];
      L.sort((a, b) => pre[b] - pre[a]);
      for (const d of L.slice(0, TOPK)) hits.push(rerank(P, C, d, Wsum, Wavg));
    }
    // clear the scratch arrays
    for (const d of touched) { mark[d] = 0; for (let i = 0; i < nC; i++) { M.cS[i][d] = 0; M.cM[i][d] = 0; } }
    hits.sort((a, b) => b.s - a.s);
    return { C, hits, counts, Wsum };
  }

  // where a word was found, in the reader's words; '' for the title itself, which shows the match (fields: build_search_v2.py)
  const PLACE = (tp, f) => f <= 1 ? '' : f === 3 ? (tp === 'article' || tp === 'book' || tp === 'work' ? '' : tp === 'circuit' ? 'judges or lawyers' : 'lawyers') : f === 4 ? 'keywords'
    : f === 5 ? (tp === 'case' ? 'summary or topics' : 'abstract') : f === 6 ? 'summary or topics' : '';
  function rerank(P, C, d, Wsum, Wavg) {
    const nC = C.length, O = C.map(c => occ(c, d));
    let cov = 0, sc = 0, typo = false, keyKind = '';
    for (let i = 0; i < nC; i++) {
      const m = M.cM[i][d]; if (!(m > 0)) continue;
      if (C[i].opt) { sc += T.optW * M.cS[i][d]; continue; }
      cov += C[i].W * m; sc += M.cS[i][d];
      if (C[i].kind !== 'word') { if (C[i].kind === 'cite' || C[i].kind === 'docket' || C[i].kind === 'statute') keyKind = keyKind || C[i].kind; continue; }
      const best = O[i].reduce((b, o) => (!b || o.w > b.w ? o : b), null);
      if (best && best.k === 3) typo = true;
    }
    const cv = cov / Wsum;
    // proximity: neighbouring query words found next to each other, in order, in the same field
    let prox = 0, phraseOk = true;
    const words = C.map((c, i) => [c, i]).filter(([c]) => c.kind === 'word');
    for (let x = 0; x + 1 < words.length; x++) {
      const [ci, i] = words[x], [cj, j] = words[x + 1];
      const inPhrase = ci.phrase >= 0 && ci.phrase === cj.phrase;
      if (!O[i].length || !O[j].length) { if (inPhrase) phraseOk = false; continue; }
      const dq = cj.pos - ci.pos;
      let best = 0;
      for (const a of O[i]) for (const b of O[j]) {
        if (a.f !== b.f || a.f > 3 || a.pos >= 31 || b.pos >= 31) continue;
        const dp = b.pos - a.pos;
        const v = dp === dq ? 1 : (dp > 0 && Math.abs(dp - dq) <= 1) ? 0.8 : (dp !== 0 && Math.abs(dp) <= 3) ? T.near / T.prox : 0;
        if (v * Math.min(a.w, b.w) > best) best = v * Math.min(a.w, b.w);
      }
      prox += T.prox * best * Math.min(ci.W, cj.W);
      if (inPhrase && best < 0.8) phraseOk = false;
    }
    // exactness: a party or name every word of which the query holds (counting singular/plural, not typos or prefixes)
    const inF = [new Set(), new Set(), new Set()], flen = [0, 0, 0], ppl = [], ini = [false, false];
    const tp = TYPE_LIST[M.typeOf[d]], person = tp === 'justice' || tp === 'judge' || tp === 'author';
    let surname = false, exTypo = false;
    for (let i = 0; i < nC; i++) {
      if (C[i].kind !== 'word') continue;
      for (const o of O[i]) {
        if (o.k === 3 && o.w >= 0.6) exTypo = true;   // one typo still names the party, at a discount
        else if (o.k > 1 && !(o.k === 2 && P.typeahead && i === nC - 1)) continue;
        if (o.f <= 1 && o.len === 0) { ini[o.f] = true; continue; }
        if (o.f <= 2) { inF[o.f].add(i); flen[o.f] = o.len; if (person && o.f === 0 && o.len > 1 && o.pos === o.len - 1) surname = true; }
        else if (o.f === 3) ppl.push([o.pos, i, o.len]);
      }
    }
    const twoParty = M.two[d] === 1;
    let ex = 0, whole = false;
    const cov0 = (flen[0] > 0 && inF[0].size >= flen[0]) || (ini[0] && !inF[0].size), cov1 = (flen[1] > 0 && inF[1].size >= flen[1]) || (ini[1] && !inF[1].size);
    if (cov0 || cov1) ex += T.exact;
    // both parties named in full: the query must name them apart ("Marshall" alone fills Marshall v. Marshall only once)
    let both = cov0 && cov1;
    if (both && !P.words.some(w => w.side)) { const u = new Set([...inF[0], ...inF[1]]); both = u.size >= 2; }
    if ((cov0 && !twoParty) || both) { ex += T.whole; whole = true; }
    // a person named by surname alone ("Scalia", "Judge Pan") is named as people usually name them
    else if (surname && !cov0) { ex += T.exact + T.whole * T.surname; whole = true; }
    if (!cov0 && !cov1 && flen[2] && inF[2].size >= flen[2]) ex += T.exact * 0.6;
    if (ppl.length) {
      ppl.sort((a, b) => a[0] - b[0]);
      let run = new Set([ppl[0][1]]), need = ppl[0][2];
      for (let k = 1; k <= ppl.length; k++) {
        if (run.size >= need) { ex += T.people; break; }
        if (k === ppl.length) break;
        if (ppl[k][0] === ppl[k - 1][0]) continue;
        if (ppl[k][0] - ppl[k - 1][0] <= 2) run.add(ppl[k][1]); else { run = new Set([ppl[k][1]]); need = ppl[k][2]; }
      }
    }
    if (exTypo) ex *= T.typoEx;
    // "A v. B": the sides line up with the parties (or are swapped, as captions sometimes are)
    let side = 0;
    if (P.words.some(w => w.side)) {
      let ok = 0, sw = 0, n = 0;
      for (let i = 0; i < nC; i++) {
        const c = C[i]; if (!c.side || !O[i].length) continue;
        n++;
        if (O[i].some(o => o.f === (c.side === 'A' ? 0 : 1))) ok++;
        else if (O[i].some(o => o.f === (c.side === 'A' ? 1 : 0))) sw++;
      }
      if (n && ok === n) side = T.side;
      // the parties the other way round are usually another case ("United States v. Katz" for "Katz v. United States")
      else if (n && ok + sw === n) { side = T.swap; ex *= T.swapEx; }
    }
    let s = Math.pow(cv, T.cov) * (sc + (prox + side * Wavg) * (cv > 0.99 ? 1 : 0.5) + ex * Wavg * cv) * (1 + T.prior * M.prior[d]);
    if (!phraseOk) s *= T.phrase;
    s *= (TYPEW[tp] || 1) * (tp === 'case' ? T.caseW : 1);
    if (P.pref && P.pref === tp) s *= (tp === 'justice' || tp === 'judge') ? T.prefPerson : T.pref;
    // 0-100: an exact, complete, prominent match scores about 100
    const ideal = (Wsum * (1 + DELTA) * 1.05 + (C.some(c => c.kind === 'word') ? (T.exact + T.whole) * Wavg : 0)) * (1 + T.prior * 0.75);
    const score = Math.max(1, Math.min(100, 100 * s / ideal));
    let all = true;
    for (let i = 0; i < nC; i++) if (!C[i].opt && !(M.cM[i][d] > 0)) all = false;
    // why it is here, for the results page: the words found only outside the title, by place, and the words not found at all
    const why = {}, miss = [];
    if (!P.typeahead) for (let i = 0; i < nC; i++) {
      if (C[i].kind !== 'word' || C[i].opt) continue;
      if (!O[i].length) { miss.push(C[i].q); continue; }
      const f = Math.min(...O[i].map(o => o.f)), pl = PLACE(tp, f);
      if (pl) (why[pl] || (why[pl] = [])).push(C[i].q);
    }
    return { d, s, score, cov: cv, all, typo, whole, keyKind, tp, ex, prox, why, miss };
  }

  /* ------------------------------------------------------------ the clause shortcuts of the old search, kept */
  const AMEND = {
    1: ['free-speech', 'free-press', 'establishment', 'free-exercise', 'assembly-petition'], 2: ['second-amendment'], 3: ['third-amendment'], 4: ['fourth-amendment'],
    5: ['due-process-5', 'self-incrimination', 'double-jeopardy', 'takings', 'grand-jury'], 6: ['sixth-trial', 'confrontation', 'counsel'], 7: ['seventh-amendment'],
    8: ['eighth-amendment'], 9: ['ninth-amendment'], 10: ['tenth-amendment'], 14: ['equal-protection', 'due-process-14', 'citizenship-clause', 'privileges-or-immunities']
  };
  const PHRASES = [[/cruel and unusual(?: punishments?)?|death penalty/, ['eighth-amendment']], [/search and seizure|unreasonable search/, ['fourth-amendment']], [/bear arms|gun rights/, ['second-amendment']],
    [/bill of rights/, ['free-speech', 'establishment', 'second-amendment', 'fourth-amendment', 'due-process-5']], [/miranda rights|remain silent|plead the fifth/, ['self-incrimination']],
    [/separation of church|church and state/, ['establishment']], [/freedom of speech|free expression/, ['free-speech']], [/freedom of religion/, ['free-exercise', 'establishment']],
    [/freedom of the press/, ['free-press']], [/eminent domain/, ['takings']], [/income tax/, ['sixteenth-amendment']], [/electoral college/, ['twelfth-amendment', 'electors-appointment']]];
  const AORD = Object.assign({ fourteenth: 14, '14th': 14 }, ORDN);
  // the clauses a phrase means, and whether the query is little more than that phrase (then they go first)
  function clauseHints(raw) {
    const q = norm(raw), out = new Map(), nq = q.split(' ').filter(w => w && !STOP.has(w)).length;
    let used = 0;
    const ma = /(?:^|\s)(\d{1,2}|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|fourteenth|\d+(?:st|nd|rd|th))\s+(?:amendment|amend)\b/.exec(q);
    // not "twenty fifth amendment"
    if (ma && !/(twenty|thirty)\s*$/.test(q.slice(0, ma.index + (ma[0].charAt(0) === ' ' ? 1 : 0)))) {
      (AMEND[AORD[ma[1]] || parseInt(ma[1], 10)] || []).forEach((id, i) => out.set(id, 91 - i));
      used = 2;
    }
    for (const [re, ids] of PHRASES) { const m = re.exec(q); if (m) { ids.forEach((id, i) => { if (!out.has(id)) out.set(id, 86 - i); }); used = Math.max(used, m[0].split(' ').filter(w => !STOP.has(w)).length); } }
    out.lead = out.size > 0 && nq - used <= 0;
    return out;
  }

  /* ------------------------------------------------------------ one query -> every kind of hit */
  const ORDER = ['case', 'ruling', 'circuit', 'statecase', 'doctrine', 'issue', 'split', 'statute', 'act', 'stateact', 'cfr', 'fedreg', 'clause', 'stateconst', 'analogue', 'justice', 'judge', 'author', 'journal', 'book', 'guide', 'corner', 'work', 'mention', 'stateop', 'code', 'arttext', 'article'];
  const SHOW = { case: 6, ruling: 4, circuit: 6, statecase: 6, doctrine: 5, issue: 4, split: 4, statute: 5, act: 5, stateact: 4, cfr: 5, fedreg: 4, clause: 5, stateconst: 4, analogue: 4, justice: 4, judge: 4, author: 5, journal: 4, book: 5, guide: 4, corner: 5, work: 4, mention: 6, stateop: 4, code: 4, arttext: 3, article: 6 };
  // text searches: their own page with filters, no count in the tab, never the best guess
  const TEXT = new Set(['mention', 'stateop', 'code', 'arttext']);
  const FULL = 100;

  function search(q0, opts) {
    opts = opts || {};
    const raw = String(q0 || '').replace(/[“”]/g, '"').trim();
    const R = { q: raw, ws: [], groups: {}, info: {}, best: null, counts: {} };
    if (!raw) return Promise.resolve(R);
    const P = parse(raw, !!opts.typeahead);
    return ensureIndex().then(() => rareFor(P)).then(() => {
      R.info = P.info; R.ws = P.ws.slice();
      const C = concepts(P), hints = clauseHints(raw), terms = [];
      for (const c of C) for (const a of c.alts) terms.push(a.term);
      for (const id of hints.keys()) terms.push('#cl:' + id);
      const fallback = (P.usCite || P.usVol) ? ensureCases().catch(() => null) : Promise.resolve();
      return Promise.all([loadTerms(terms), fallback]).then(() => {
        const r = rank(P);
        R.rank = r; R.parsed = P;
        // highlight what matched: the query words and the spellings the index had
        for (const c of r.C) for (const a of c.alts) if (c.kind === 'word' && a.w >= 0.6 && a.df && !R.ws.includes(a.term)) R.ws.push(a.term);
        // what to show: the best of each kind
        const take = {}, list = [], floor = r.C.length > 1 ? 0.34 : 0.5;
        // A model number may appear only in the abstract. Allow an exact
        // match there without admitting fuzzy matches for ordinary words.
        const modelQuery = r.C.length === 1 && /^(?:ar15|ak47|m16|b52|k12)$/.test(r.C[0].q);
        for (const h of r.hits) {
          if (h.cov < floor && !(modelQuery && h.tp === 'article' && h.cov >= COV_F[5] - 1e-6)) continue;
          const n = take[h.tp] || 0;
          const cap = opts.type ? (h.tp === opts.type ? FULL : 1) : opts.typeahead ? 4 : SHOW[h.tp] + 1;
          if (n >= cap) continue;
          take[h.tp] = n + 1; list.push(h);
        }
        // clause shortcuts ("First Amendment", "cruel and unusual")
        const top = list.reduce((m, x) => Math.max(m, x.s || 0), 0), topSc = list.reduce((m, x) => Math.max(m, x.score || 0), 0);
        for (const [id, sc] of hints) {
          const p = M.post.get('#cl:' + id);
          if (!p || !p.docs.length) continue;
          const d = p.docs[0], h = list.find(x => x.d === d);
          // a curated meaning of the phrase ("cruel and unusual" is the Eighth Amendment) goes first when the query is
          // that phrase; inside a longer query ("The Bill of Rights: Creation and Reconstruction") it only joins in
          if (!hints.lead && !h) continue;
          const s2 = hints.lead ? top + (sc - 80) / 100 : (h ? h.s : 0), sc2 = hints.lead ? Math.max(sc, topSc) : sc;
          if (h) { h.score = Math.max(h.score, sc2); h.s = Math.max(h.s, s2); if (hints.lead) h.keyKind = 'clause'; }
          else list.push({ d, s: s2, score: sc2, cov: 1, all: true, tp: 'clause', keyKind: 'clause' });
        }
        return loadBlocks(list.map(h => h.d)).then(() => {
          for (const h of list) {
            const v = show(h.d); if (!v) continue;
            v.score = h.score; v.s = h.s; v.d = h.d;
            v.note = h.keyKind === 'cite' ? 'citation' : h.keyKind === 'docket' ? 'docket ' + (P.info.docket || '') : h.typo ? 'closest spelling' : '';
            v.whole = !!h.whole; v.exact = h.ex > 0; v.key = !!h.keyKind && h.keyKind !== 'clause'; v.cov = h.cov || 0; v.all = !!h.all; v.typo = !!h.typo; v.why = h.why; v.miss = h.miss;
            (R.groups[v.type] || (R.groups[v.type] = [])).push(v);
          }
          for (const t in R.groups) R.groups[t].sort(byRank);
          R.counts = Object.assign({}, r.counts);
          for (const t in R.groups) R.counts[t] = Math.max(R.counts[t] || 0, R.groups[t].length);
          // a U.S. Reports citation the index lacks: a page inside a case, or a whole volume (from the case list)
          if (CP && (P.usCite || P.usVol) && !(R.groups.case || []).some(c => c.note === 'citation')) usFallback(P, R);
          R.caseTotal = R.counts.case || 0;
          return Promise.all([actsMerge(R, raw, P, opts), stateCite(R, raw)]).then(() => {
            pickBest(R);
            if (opts.noArticles) { delete R.groups.article; delete R.counts.article; }
            return R;
          });
        });
      });
    });
  }
  // "661 S.W.2d 497": the state decision at that citation (app-state-cites.js)
  function stateCite(R, raw) {
    if (!/\d{1,4}[ -][a-z][a-z.’' \d]{0,24}[ -]\d{1,6}\b/i.test(raw) || !core().bulkUrl) return Promise.resolve();
    return core().loadScriptOnce('app-state-cites.js').then(() => LexStateCites.find(raw)).then(hits => Promise.all(hits.slice(0, 6).map(h => LexStateCites.decision(h[1])))).then(ds => {
      const list = ds.filter(Boolean).map(d => ({ type: 'statecase', id: d.href, title: d.n, meta: [d.court, d.c, d.d.slice(0, 4), d.flag && d.label].filter(Boolean).join(' · '), href: d.href,
        score: 100, s: 1, note: 'citation', key: true, all: true }));
      if (list.length) { R.groups.statecase = list; R.counts.statecase = list.length; }
    }).catch(() => {});
  }
  /* Acts of Congress by short title, popular name or initials ("Title IX", "Obamacare", "RFRA", "Pub. L. 92-318") and
     any U.S. Code citation as the Code section itself. Their names come from app-acts.js (usc/data/acts-find.js on the
     statutes mirror, scripts/build_acts.py), not from this index. Only an exact name can be the best guess. */
  function actsMerge(R, raw, P, opts) {
    const keyKinds = new Set((P.keys || []).map(k => k.kind));
    const sec = (P.keys || []).find(k => /^#usc\d+:/.test(k.key));
    const add = (list, c) => { (R.groups.act || (R.groups.act = [])).push(c); R.counts.act = R.groups.act.length; };
    if (sec) {
      const m = /^#usc(\d+):(.+)$/.exec(sec.key);
      add(null, { type: 'act', title: `${m[1]} U.S.C. § ${m[2]}`, meta: 'The section in the U.S. Code: text, history, citing decisions', href: `#/code/${m[1]}/${encodeURIComponent(m[2])}`, score: 96, s: 0.96, key: true, all: true, whole: true, exact: true });
    }
    if (raw.length < 2 || keyKinds.has('cite') || keyKinds.has('docket') || /\sv\.?\s/i.test(raw) || opts.noActs || window.LEX_ACTS_OFF) return Promise.resolve();
    return core().loadScriptOnce('app-acts.js').then(() => Promise.all([window.LexActs.lookup(raw, opts.type === 'act' ? 60 : 8),
      // a state's own acts, when the query names a state ("Illinois Human Rights Act", "Texas Penal Code")
      window.LexActs.stateOf && window.LexActs.stateOf(raw) ? window.LexActs.lookupState(raw, opts.type === 'stateact' ? 60 : 6) : []])).then(([list, slist]) => {
      for (const a of list) {
        if (!a.exact && a.score < 62) continue;
        if ((R.groups.act || []).some(x => x.href === a.href)) continue;
        // an exact name is a confident match, just below a Major statutes record of the same name (that page leads to the act)
        const sc = a.exact ? 97 : Math.min(58, Math.round(a.score * 0.6));
        add(null, { type: 'act', title: a.name, meta: a.meta, href: a.href, score: sc, s: sc / 100, key: a.exact, all: true, whole: a.exact, exact: a.exact });
      }
      for (const a of slist) {
        if (!a.exact && a.score < 55) continue;
        const sc = a.exact ? 96 : Math.min(57, Math.round(a.score * 0.6));
        (R.groups.stateact || (R.groups.stateact = [])).push({ type: 'stateact', title: a.name, meta: a.meta, href: a.href, score: sc, s: sc / 100, key: a.exact, all: true, whole: a.exact, exact: a.exact });
        R.counts.stateact = R.groups.stateact.length;
      }
    }).catch(() => {});
  }
  function usFallback(P, R) {
    const add = (o, score, note) => {
      const r = o.r;
      (R.groups.case || (R.groups.case = [])).push({ type: 'case', id: r[0], title: r[1], meta: [[r[7], r[2]].filter(Boolean).join(', '), r[3], r[4] && 'vote ' + r[4]].filter(Boolean).join(' · '), href: '#/case/' + r[0], score, note, flag: r[6] ? 1 : 0, key: true });
    };
    if (P.usCite) {
      const [vol, pg] = P.usCite, list = CP.vols.get(vol) || [];
      const hit = CP.byCite.get(vol + ' ' + pg);
      if (hit) add(hit, 100, 'citation');
      else { let prev = null; for (const o of list) { if (o.pg <= pg) prev = o; else break; } if (prev && pg - prev.pg < 200) add(prev, 90, `page ${pg} falls within this case (it starts at ${prev.pg})`); }
    } else if (P.usVol) for (const o of (CP.vols.get(P.usVol) || []).slice(0, 60)) add(o, 70, 'volume ' + P.usVol);
    if (!R.groups.case) return;
    R.groups.case.sort((a, b) => b.score - a.score);
    R.counts.case = Math.max(R.counts.case || 0, R.groups.case.length);
    if (P.usVol) R.info.cite = P.usVol + ' U.S.';
  }
  const nameKey = t => toks(String(t).replace(/\s*\(\d\)\s*$/, '').replace(/\(in re [^)]*\)/i, '')).filter(w => !STOP.has(w)).join(' ');
  // two results that are one thing seen twice: the same name, or one name inside the other, between kinds that can be the
  // same thing (a case and its appeal, a clause and its Guide topic, a judge who became a justice and the byline they wrote)
  const KIN = [['statute', 'act'], ['case', 'circuit'], ['clause', 'guide'], ['clause', 'corner'], ['guide', 'corner'], ['justice', 'judge'], ['justice', 'author'], ['judge', 'author']];
  const kin = (a, b) => a === b || KIN.some(([x, y]) => (a === x && b === y) || (a === y && b === x));
  const PERSON_T = { justice: 1, judge: 1, author: 1 };
  const yearOf = c => { for (const part of String(c.meta || '').split(' · ')) { const m = /^(1[6-9]\d\d|20\d\d)(?:-\d\d-\d\d)?$/.exec(part.trim()); if (m) return +m[1]; } return 0; };
  function sameThing(a, b) {
    if (!kin(a.type, b.type)) return false;
    // decisions years apart are different cases, whatever their names ("United States v. Smith")
    if ((a.type === 'case' || a.type === 'circuit') && (b.type === 'case' || b.type === 'circuit')) {
      const ya = yearOf(a), yb = yearOf(b);
      if (!ya || !yb || Math.abs(ya - yb) > (a.type === b.type ? 3 : 6)) return false;
    }
    const ka = nameKey(a.title).replace(/ clause$/, ''), kb = nameKey(b.title).replace(/ clause$/, '');
    if (ka === kb) return true;
    const A = new Set(ka.split(' ')), B = new Set(kb.split(' ')), [sm, bg] = A.size <= B.size ? [A, B] : [B, A];
    if (sm.size < 2 && !(PERSON_T[a.type] && PERSON_T[b.type])) return false;
    for (const w of sm) if (!bg.has(w)) return false;
    return true;
  }
  // order: the shown score, then the unrounded one (scores of 100 are capped)
  const byRank = (a, b) => b.score - a.score || (b.s || 0) - (a.s || 0);
  // the best guess: a convincing top hit that stands clear of the next one (or matches a citation, docket or whole name)
  function pickBest(R) {
    const all = [];
    for (const t of ORDER) if (t !== 'article' && !TEXT.has(t)) for (const c of R.groups[t] || []) all.push(c);
    all.sort(byRank);
    let top = all[0];
    R.best = null;
    if (!top) return;
    // the Supreme Court's decision of the same case goes before the appeal below it ("Planned Parenthood v. Casey")
    if (top.type === 'circuit') { const sc = all.find(c => c.type === 'case' && c.score >= top.score - 15 && sameThing(c, top)); if (sc) top = sc; }
    // other decisions in the same case (Brown I and II, rehearings, the appeal below) and the same thing under another
    // kind are not rivals
    const next = all.find(c => c !== top && c.href !== top.href && !sameThing(c, top));
    // the lead over the next, in points of the shown score or (where both are capped at 100) of the raw one
    const gap = !next ? 100 : Math.max(top.score - next.score, top.s && next.s ? 100 * (top.s - next.s) / top.s : 0);
    if (top.key && top.all && top.score >= 40) R.best = top;
    else if (top.score >= 60) { if (top.key || gap >= 4 || (top.whole && gap >= 1.5 && !(next && next.exact))) R.best = top; }
    // every word found and nothing else comes near: "Brown v Board of Educaton", "Caroline Leavitt"
    else if (top.all && top.score >= 45 && gap >= 8) R.best = top;
    else if (top.typo && top.all && top.score >= 25 && (!next || next.score < top.score * 0.6)) R.best = top;
    // Never show a best-guess card for a circuit split question unless the query quotes it
    if (R.best && R.best.type === 'split' && !/"/.test(R.q)) R.best = null;
    R.info.fuzzy = !!(R.best && R.best.note === 'closest spelling');
  }
  // the old name (it returns a promise now)
  const analyze = (q, opts) => search(q, opts);

  /* ------------------------------------------------------------ types */
  const SVG = p => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
  const SCALES = SVG('<path d="M12 4v16M7 20h10M4 7h16M4 7l-2.5 6a2.5 2.5 0 0 0 5 0zM20 7l-2.5 6a2.5 2.5 0 0 0 5 0z"/>');
  const PERSON = SVG('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>');
  const TYPES = {
    case: { label: 'Supreme Court', plural: 'Supreme Court cases', icon: SCALES },
    ruling: { label: 'Shorter ruling', plural: 'Shorter Supreme Court rulings', icon: SCALES },
    statecase: { label: 'State court decision', plural: 'State court decisions by citation', icon: SCALES },
    circuit: { label: 'Court of appeals', plural: 'Courts of appeals', icon: SCALES },
    justice: { label: 'Justice', plural: 'Justices', icon: PERSON },
    judge: { label: 'Appeals judge', plural: 'Appeals judges', icon: PERSON },
    author: { label: 'Author', plural: 'Authors', icon: SVG('<path d="M4 20l1-4L16.5 4.5l3 3L8 19zM14 7l3 3"/>') },
    book: { label: 'Book', plural: 'Books', icon: SVG('<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11"/>') },
    stateact: { label: 'State act', plural: 'State acts', icon: SVG('<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h6M9 17h4"/>') },
    act: { label: 'Act of Congress', plural: 'Acts of Congress', icon: SVG('<path d="M6 3h9l4 4v14H6zM14 3v5h5"/><text x="12.5" y="17" text-anchor="middle" font-size="8" font-family="serif" stroke="none" fill="currentColor">§</text>') },
    statute: { label: 'Statute', plural: 'Statutes', icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><text x="12" y="18" text-anchor="middle" font-size="18" font-family="serif" fill="currentColor">§</text></svg>' },
    clause: { label: 'Constitutional clause', plural: 'Clauses', icon: SVG('<path d="M3 9l9-5 9 5zM5 11v7M10 11v7M14 11v7M19 11v7M3 20h18"/>') },
    guide: { label: 'Guide topic', plural: 'Guide', icon: SVG('<path d="M12 4 2 9l10 5 10-5zM6 11.5V16c0 1.4 2.7 3 6 3s6-1.6 6-3v-4.5"/>') },
    corner: { label: 'Originalist’s Corner', plural: 'Corner', icon: SVG('<path d="M8 4h11v13a3 3 0 0 1-3 3H6a3 3 0 0 0 3-3V6a2 2 0 0 0-2-2zM11 9h5M11 13h5"/>') },
    work: { label: 'Library text', plural: 'Library', icon: SVG('<path d="M4 5h6a2 2 0 0 1 2 2v13a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v13a2 2 0 0 1 2-2h6z"/>') },
    stateop: { label: 'State court decision', plural: 'State court decisions', icon: SCALES },
    mention: { label: 'In opinion text', plural: 'In opinion text', icon: SVG('<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5M8 10.5h5"/>') },
    code: { label: 'In the U.S. Code', plural: 'In the U.S. Code', icon: SVG('<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/><text x="10.5" y="14" text-anchor="middle" font-size="9" font-family="serif" stroke="none" fill="currentColor">§</text>') },
    arttext: { label: 'In article text', plural: 'In article text', icon: SVG('<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5M8 9h5M8 12h5"/>') },
    article: { label: 'Article', plural: 'Articles', icon: SVG('<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7"/>') },
    doctrine: { label: 'Doctrine', plural: 'Doctrines', icon: SVG('<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5"/>') },
    issue: { label: 'Legal issue', plural: 'Legal issues', icon: SVG('<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z"/><circle cx="7.5" cy="7.5" r="1.2"/>') },
    split: { label: 'Circuit split', plural: 'Circuit splits', icon: SVG('<circle cx="18" cy="18" r="2.5"/><circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><path d="M6 8.5V15.5M18 15.5c0-4-6-3-12-7"/>') },
    stateconst: { label: 'State constitution', plural: 'State constitutions', icon: SVG('<path d="M3 10h18M5 10v8M9 10v8M15 10v8M19 10v8M12 3l9 5H3zM3 21h18"/>') },
    cfr: { label: 'CFR part', plural: 'Federal regulations', icon: SVG('<path d="M4 6h16M4 12h16M4 18h10"/>') },
    fedreg: { label: 'Federal Register', plural: 'Federal Register', icon: SVG('<path d="M4 5h16v14H4zM8 9h8M8 13h8M8 16h5"/>') },
    analogue: { label: 'Historical analogue', plural: 'Historical analogues', icon: SVG('<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>') },
    journal: { label: 'Journal', plural: 'Journals', icon: SVG('<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z"/>') }
  };

  const KIND = {
    case: c => c.note && /^docket/.test(c.note) ? 'a docket number' : c.note && /citation|page/.test(c.note) ? 'a case citation' : 'a Supreme Court case',
    statecase: () => 'a case citation',
    circuit: c => c.note && /^docket/.test(c.note) ? 'a docket number' : c.note === 'citation' ? 'a case citation' : 'a federal court of appeals decision',
    ruling: () => 'a shorter Supreme Court ruling', justice: () => 'a justice', judge: () => 'a federal appeals judge', author: () => 'an author', book: () => 'a book',
    statute: () => 'a statute', act: c => /U\.S\.C\./.test(c.title) ? 'a section of the U.S. Code' : 'an act of Congress', stateact: () => 'a state act', clause: () => 'a constitutional clause', guide: () => 'a Guide topic', corner: () => 'an Originalist’s Corner topic', work: () => 'a library text',
    doctrine: () => 'a constitutional doctrine', issue: () => 'a legal issue', split: () => 'a circuit split',
    stateconst: () => 'a state constitution section', cfr: () => 'a federal regulation (CFR)', fedreg: () => 'a Federal Register document',
    analogue: () => 'a historical analogue subject', journal: () => 'a law journal'
  };
  function interpretation(R) {
    if (R.cited) return 'Reading this as a citation.';
    if (!R.best || (R.plain && !(R.best.key || R.best.whole))) return R.q ? 'Showing everything that matches, closest first.' : '';
    const b = R.best, k = (KIND[b.type] || (() => b.type))(b);
    return `Best guess: you mean ${k}${R.info && R.info.fuzzy ? ' (spelling corrected)' : ''}.`;
  }

  /* ------------------------------------------------------------ dropdown under the header search box */
  const hl = (t, ws) => {
    const h = esc(t);
    const needles = (ws || []).filter(w => w.length > 1 && !STOP.has(w)).sort((a, b) => b.length - a.length);
    if (!needles.length) return h;
    return h.replace(new RegExp('\\b(' + needles.map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'gi'), '<mark>$1</mark>');
  };
  function attachTypeahead(input, form, boxId) {
    if (!input || !form || form.dataset.sx) return;
    form.dataset.sx = '1';
    form.classList.add('sx-host');
    const id = boxId || 'sx-dd';
    const box = document.createElement('div');
    box.className = 'sx-dd'; box.id = id; box.setAttribute('role', 'listbox'); box.hidden = true;
    form.appendChild(box);
    input.setAttribute('role', 'combobox'); input.setAttribute('aria-expanded', 'false'); input.setAttribute('aria-controls', id); input.setAttribute('aria-autocomplete', 'list');
    let items = [], act = -1, tmr = 0, token = 0;
    const close = () => { box.hidden = true; input.setAttribute('aria-expanded', 'false'); act = -1; input.removeAttribute('aria-activedescendant'); };
    const setAct = i => {
      act = i;
      box.querySelectorAll('.sx-item, .sx-all').forEach((el, k) => { el.classList.toggle('on', k === i); el.setAttribute('aria-selected', k === i ? 'true' : 'false'); });
      if (i >= 0) { input.setAttribute('aria-activedescendant', id + '-i' + i); const el = document.getElementById(id + '-i' + i); if (el && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' }); } else input.removeAttribute('aria-activedescendant');
    };
    function render(R, q) {
      const picks = [];
      if (R.cited) picks.push({ type: 'clause', kind: R.cited.kicker, title: R.cited.h2, meta: R.cited.meta || R.cited.text, href: R.cited.href });
      if (R.best) picks.push(R.best);
      const per = {}, all = [];
      for (const t of ORDER) if (t !== 'article' && !TEXT.has(t)) for (const c of R.groups[t] || []) all.push(c);
      all.sort(byRank);
      for (const c of all) {
        if (picks.length >= 7) break;
        if (picks.includes(c) || c.score < 40) continue;
        per[c.type] = (per[c.type] || 0) + 1;
        if (per[c.type] > 3) continue;
        picks.push(c);
      }
      for (const a of (R.groups.article || []).slice(0, picks.length < 4 ? 3 : 1)) picks.push(a);
      items = picks.slice(0, 8);
      const rows = items.map((c, i) => `<a class="sx-item${i === 0 && (R.cited || R.best === c) ? ' best' : ''}" id="${id}-i${i}" role="option" aria-selected="false" href="${esc(c.href)}" data-i="${i}">
        <span class="sx-ic sx-${c.type}">${TYPES[c.type].icon}</span>
        <span class="sx-tx"><b>${hl(c.title, R.ws)}</b><small>${esc(c.meta || '')}</small></span>
        <span class="sx-kind">${esc(c.kind || TYPES[c.type].label)}</span></a>`).join('');
      // a page of the site with that name ("petitions", "flashcards")
      const pages = (window.LexMenu ? LexMenu.find(q, true) : []).slice(0, 2).map(x => `<a class="sx-ask sx-page" href="${esc(x.page[1])}"><b>${esc(x.page[2])}</b> page in ${esc(x.section.label)} →</a>`).join('');
      const ask = window.LexAsk && q.trim().split(/\s+/).length >= 2 ? `<a class="sx-ask" href="#/ask?q=${encodeURIComponent(q)}">Ask the research assistant: “${esc(q)}” →</a>` : '';
      box.innerHTML = pages + rows + ask + `<a class="sx-all" id="${id}-i${items.length}" role="option" aria-selected="false" href="#/search?q=${encodeURIComponent(q)}">All results for “${esc(q)}” <kbd>↵</kbd></a>`;
      box.hidden = false; input.setAttribute('aria-expanded', 'true'); act = -1;
    }
    function update() {
      const q = input.value.trim();
      if (q.length < 2) return close();
      const my = ++token;
      search(q, { typeahead: true }).then(R => { if (my !== token || (document.activeElement !== input && box.hidden)) return; render(R, q);
        // a typed citation: its provision goes first, unless the reader is already on a row
        cited(q).then(c => { if (c && my === token && !box.hidden && act < 0) { R.cited = c; render(R, q); } });
      }).catch(() => {});
    }
    input.addEventListener('input', () => { clearTimeout(tmr); tmr = setTimeout(update, 90); });
    // start the word list (sx/vocab.js) while the first letters are typed
    input.addEventListener('focus', () => { ensureIndex().catch(() => {}); }, { once: true });
    input.addEventListener('focus', () => { if (input.value.trim().length >= 2 && location.hash.indexOf('#/search') !== 0) update(); });
    input.addEventListener('keydown', e => {
      const n = items.length + 1;   // the last row is "All results"
      if (e.key === 'ArrowDown' && !box.hidden) { e.preventDefault(); setAct((act + 1) % n); }
      else if (e.key === 'ArrowUp' && !box.hidden) { e.preventDefault(); setAct(act <= 0 ? n - 1 : act - 1); }
      else if (e.key === 'Escape') { if (!box.hidden) { e.preventDefault(); close(); } }
      else if (e.key === 'Enter' && !box.hidden && act >= 0) {
        e.preventDefault();
        const el = document.getElementById(id + '-i' + act);
        if (el) { close(); input.blur(); location.hash = el.getAttribute('href'); }
      }
    });
    form.addEventListener('submit', () => { clearTimeout(tmr); token++; close(); });
    box.addEventListener('mousedown', e => e.preventDefault());   // keep focus in the field while choosing
    box.addEventListener('click', e => { const a = e.target.closest('a'); if (a) { close(); input.blur(); } });
    const onDocClick = e => { if (!form.isConnected) { document.removeEventListener('click', onDocClick); return; } if (!form.contains(e.target)) close(); };
    const onHash = () => { if (!form.isConnected) { window.removeEventListener('hashchange', onHash); return; } token++; close(); };
    document.addEventListener('click', onDocClick);
    window.addEventListener('hashchange', onHash);
    input.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== input) close(); }, 150));
  }
  function setupDropdown() {
    attachTypeahead(document.getElementById('topsearch-input'), document.getElementById('topsearch'), 'sx-dd');
  }

  /* ------------------------------------------------------------ results page */
  // every article match, with the Articles page's filters and sorting, is on that page (app.js)
  const href = (q, type) => type === 'article' ? core().hashFor('search', { q, type: 'articles' }) : '#/search?q=' + encodeURIComponent(q) + (type ? '&type=' + type : '');
  const whyLine = c => {
    const w = Object.entries(c.why || {}).map(([pl, l]) => `<i>${esc(l.join(', '))}</i> in the ${pl}`), m = c.miss || [];
    if (!w.length && !m.length) return '';
    return `<span class="sx-why">${w.length ? 'Found ' + w.join('; ') : ''}${m.length ? `${w.length ? ' · ' : ''}Missing: ${m.map(x => `<s>${esc(x)}</s>`).join(' ')}` : ''}</span>`;
  };
  const row = (c, ws) => `<li><a class="sx-row" href="${esc(c.href)}"><span class="sx-ic sx-${c.type}">${TYPES[c.type].icon}</span><span class="sx-tx"><b>${hl(c.title, ws)}</b><small>${esc(c.meta || '')}${c.note && c.note !== 'closest spelling' && !TEXT.has(c.type) ? ' · ' + esc(c.note) : ''}</small>${c.snip ? `<span class="sx-snip">${c.snip}</span>` : whyLine(c)}</span></a></li>`;
  function related(R) {
    const b = R.best, out = [], g = R.groups;
    const L = (label, c) => out.push(`<a class="chip" href="${esc(c.href)}">${esc(label)}: ${esc(c.title)}</a>`);
    if (b.type === 'clause') {
      if (g.guide && g.guide[0]) L('Guide', g.guide[0]);
      for (const c of (g.corner || []).slice(0, 2)) L('Corner', c);
      out.push(`<a class="chip" href="#/search?clause=${esc(b.id)}&sort=cited">Articles on this clause</a>`);
    } else if (b.type === 'case') {
      out.push(`<a class="chip" href="${core().hashFor('search', { q: '"' + b.title.replace(/\s*\(\d\)$/, '') + '"', type: 'articles' })}">Law review articles on this case</a>`);
      if (b.flag) out.push(`<a class="chip" href="${esc(b.href)}">Summary and opinion</a>`);
    } else if (b.type === 'justice') {
      out.push(`<a class="chip" href="${core().hashFor('search', { q: '"' + b.title + '"', type: 'articles' })}">Articles mentioning ${esc(b.title.split(' ').pop())}</a>`);
    } else if (b.type === 'statute' || b.type === 'guide' || b.type === 'book') {
      for (const c of (g.clause || []).slice(0, 1)) L('Clause', c);
      for (const c of (g.guide || []).filter(x => x !== b).slice(0, 1)) L('Guide', c);
    } else if (b.type === 'author') {
      out.push(`<a class="chip" href="${esc(b.href)}">All their articles</a>`);
    }
    return out.join('');
  }
  // a search that may be a citation to a provision, not to a case (app-cite-jump.js reads it): "art i sec 8", "rule 12(b)(6)", "Cal. Penal Code 187"
  const CITED = /§|\b(?:const|art(?:icle)?|am(?:end(?:ment)?|dt)|rules?|fr(?:cp|crp|crmp|e|ap)|fed(?:\. ?|eral |eralist\b| )(?:r|papers?|no|\d)?|federalist|title|sec(?:tion)?|u\.? ?s\.? ?c|c\.? ?f\.? ?r|code|r\.?c\.?w|m\.?c\.?[la]|o\.?r\.?[sc]|[khn]\.?r\.?s|rsmo|[mg]\.?g?\.?l|a\.?r\.?s|o\.?c\.?g\.?a|sdcl|nmsa|ndcc|laws?|stat(?:utes?)?|ilcs|c\.?p\.?l\.?r|[a-z]\.?[a-z]\.?s\.?a?|pmbl|preamble)\b/i;
  const looksCited = q => q.length < 90 && q.split(/\s+/).length <= 11 && !/"|\sv\.?\s/i.test(q) && CITED.test(q) && (/\d/.test(q) || /\b(?:art(?:icle)?|am(?:end(?:ment)?|dt))\b\.? *(?:[ivx]+\b|one|two|three|four|five|six|seven)|preamble|pmbl|supp.*\br/i.test(q) || /^(?:the )?[a-z-]+(?:th|st|nd|rd|first|second|third) amendment$/i.test(q));
  // the provision a typed citation names (app-cite-jump.js find()), or null
  const cited = q => !looksCited(q) ? Promise.resolve(null) : Promise.race([core().loadScriptOnce('app-cite-jump.js').then(() => window.LexCiteJump.find(q)), new Promise(f => setTimeout(f, 4000, null))]).catch(() => null);
  function bestCard(R) {
    const b = R.best, T0 = TYPES[b.type];
    const same = (R.groups[b.type] || []).filter(x => x !== b);
    const extra = (b.type === 'justice' || b.type === 'judge') && same.length ? `<p class="sx-also">Also: ${same.slice(0, 3).map(j => `<a href="${esc(j.href)}">${esc(j.title)}</a>`).join(', ')}</p>` : '';
    return `<section class="sx-best" aria-label="Best match"><span class="sx-ic sx-big sx-${b.type}">${T0.icon}</span>
      <div class="sx-bt"><div class="sx-bk">Best match · ${esc(T0.label)}</div>
        <h2><a href="${esc(b.href)}">${esc(b.title)}</a></h2>
        <div class="sx-bm">${esc(b.meta || '')}${b.note ? ' · ' + esc(b.note) : ''}</div>
        <div class="sx-rel"><a class="btn btn-primary btn-sm" href="${esc(b.href)}">Open →</a>${related(R)}</div>${extra}</div></section>`;
  }
  function group(t, R, q, list, n) {
    const shown = list.slice(0, SHOW[t]);
    const more = t === 'mention' ? 'Search and filter opinions' : t === 'stateop' ? 'Search state court decisions' : t === 'code' ? 'Search the U.S. Code' : t === 'arttext' ? 'Search article texts' : n > shown.length || list.length > shown.length ? `Show all ${fmt(n)}` : '';
    return `<section class="sx-group" data-sx-group="${t}"><div class="sx-gh"><h3><span class="sx-ic sx-${t}">${TYPES[t].icon}</span>${TYPES[t].plural} <small>${fmt(n)}</small></h3>${more ? `<a class="link-arrow" href="${href(q, t)}">${more} →</a>` : ''}</div><ul class="sx-list">${shown.map(c => row(c, R.ws)).join('')}</ul></section>`;
  }
  // best guesses a "Start here" card says better: a subject, not one named record
  const START_OVER = new Set(['doctrine', 'clause', 'guide', 'corner', 'issue']);
  const CIRCUITS = { ca1: 'First Circuit', ca2: 'Second Circuit', ca3: 'Third Circuit', ca4: 'Fourth Circuit', ca5: 'Fifth Circuit', ca6: 'Sixth Circuit', ca7: 'Seventh Circuit',
    ca8: 'Eighth Circuit', ca9: 'Ninth Circuit', ca10: 'Tenth Circuit', ca11: 'Eleventh Circuit', cadc: 'D.C. Circuit', cafc: 'Federal Circuit' };
  function opinionFilters(params) {
    const field = (label, k, placeholder) => `<label>${label}<input class="input" form="sx-refine" name="${k}" placeholder="${placeholder}" value="${esc(params.get(k) || '')}"></label>`;
    const select = (label, k, options) => `<label>${label}<select class="select" form="sx-refine" name="${k}">${Object.entries(options).map(([value, name]) =>
      `<option value="${value}"${params.get(k) === value ? ' selected' : ''}>${esc(name)}</option>`).join('')}</select></label>`;
    return `<div class="sx-op-filters">
        ${select('Court', 'court', { '': 'All courts', scotus: 'Supreme Court', circuit: 'Courts of appeals', ...CIRCUITS })}
        ${select('Opinion type', 'optype', { '': 'All opinions', ...window.LexText.types })}
        ${field('Author', 'author', 'Surname')}
        ${field('Decided from', 'after', 'Year or YYYY-MM-DD')}
        ${field('Decided to', 'before', 'Year or YYYY-MM-DD')}
      </div><div class="sx-op-help"><span>Use quotes for a phrase. NEAR/5 finds words up to five positions apart in one paragraph, in either order. Terms and connectors work too: AND, OR, NOT, /s (same sentence), /p (same paragraph), /3 (within three words), word! for any ending and ( ) to group, as in <i>qualified /s immunity NOT police</i>.</span>
        <a href="${href(params.get('q') || '', 'mention')}">Clear filters</a> <a href="${href(params.get('q') || '', 'stateop')}">Search state courts instead</a></div>`;
  }
  let STC = null;       // data/state-courts.js, for the names in the State list
  const stateNames = () => STC ? [...new Set(Object.values(STC.courts).map(c => c.state))].sort() : [];
  function stateFilters(params) {
    const st = params.get('st') || '', lv = params.get('level') || '';
    const field = (label, k) => `<label>${label}<input class="input" form="sx-refine" name="${k}" placeholder="Year or YYYY-MM-DD" value="${esc(params.get(k) || '')}"></label>`;
    return `<div class="sx-op-filters sx-op-four">
        <label>State<select class="select" form="sx-refine" name="st"><option value="">All states</option>${(stateNames().length ? stateNames() : [st].filter(Boolean)).map(n => `<option${n === st ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>
        <label>Court<select class="select" form="sx-refine" name="level">${[['', 'All courts'], ['high', 'Highest court'], ['app', 'Appeals courts']].map(([v, n]) => `<option value="${v}"${v === lv ? ' selected' : ''}>${n}</option>`).join('')}</select></label>
        ${field('Decided from', 'after')}
        ${field('Decided to', 'before')}
      </div><div class="sx-op-help"><span>Searches the names and full text of the state decisions on this site. Use quotes for a phrase. NEAR/5, AND, OR, NOT, /s, /p, word! and ( ) work as in the search of federal opinions.</span>
        <a href="${href(params.get('q') || '', 'stateop')}">Clear filters</a> <a href="${href(params.get('q') || '', 'mention')}">Search federal opinions instead</a></div>`;
  }
  function codeFilters(params) {
    return `<div class="sx-op-filters sx-code-filters">
        <label>Title<input class="input" form="sx-refine" name="title" inputmode="text" placeholder="1 to 54, or 28a" value="${esc(params.get('title') || '')}"></label>
      </div><div class="sx-op-help"><span>Use quotes for a phrase. NEAR/5 finds words up to five positions apart in one paragraph, in either order. Each section is searched by its heading and text; its notes and history are left out.</span>
        <a href="${href(params.get('q') || '', 'code')}">Clear filters</a></div>`;
  }
  function artFilters(params) {
    const field = (label, k) => `<label>${label}<input class="input" form="sx-refine" name="${k}" inputmode="numeric" placeholder="Year" value="${esc(params.get(k) || '')}"></label>`;
    return `<div class="sx-op-filters">${field('Published from', 'from')}${field('Published to', 'to')}
      </div><div class="sx-op-help"><span>Searches every word of the articles whose license allows it, not every article on the site. Use quotes for a phrase. NEAR/5 finds words up to five positions apart in one paragraph, in either order.</span>
        <a href="${href(params.get('q') || '', 'arttext')}">Clear filters</a></div>`;
  }
  const SMALL = {
    code: { index: () => window.LexText && LexText.code, name: 'The U.S. Code index', one: 'section', empty: 'Enter words or a phrase to search the text of the U.S. Code.', off: 'U.S. Code search',
      asof: m => { const ed = Object.values(m.editions || {})[0]; return ed ? ed + '. ' : ''; } },
    arttext: { index: () => window.LexText && LexText.art, name: 'The article texts', one: 'article', empty: 'Enter words or a phrase to search inside the articles.', off: 'Article text search',
      asof: m => { const y = Object.keys(m.years); return `${fmt(m.N)} articles, ${y[0]} to ${y.at(-1)}. `; } }
  };
  // As opinionResults: ranked sections or articles, each shown only once its own text confirms the match.
  async function smallResults(type, root, q, filters) {
    const S = SMALL[type], text = S.index(), status = root.querySelector('[role=status]'), more = root.querySelector('button');
    const asof = core().app.querySelector(`[data-asof="${type}text"]`);
    if (!text) { status.textContent = S.off + ' couldn’t load. Try searching again.'; return; }
    text.ensure().then(meta => {
      if (asof && meta.built) asof.textContent = S.asof(meta) + 'Index updated ' + core().fmtDate(meta.built) + '.';
    }).catch(() => {});
    if (!q) { status.textContent = S.empty; return; }
    if (window.LexBool && LexBool.detect(q)) { status.textContent = 'Terms and connectors work in opinion text. Here, use words, a quoted phrase or NEAR/5.'; return; }
    let checked = 0, matched = 0, failed = 0, hits;
    const found = [];
    const error = e => { status.textContent = /https?:\/\/|Failed to fetch|NetworkError|load/i.test(e.message) ? S.name + ' couldn’t load. Try searching again.' : e.message; };
    async function show(batch) {
      if (!root.isConnected) return;
      checked += batch.length;
      await text.snippets(batch, q, { n: batch.length });
      if (!root.isConnected) return;
      failed += batch.failed || 0;
      matched += batch.length;
      if (type === 'arttext') { found.push(...batch.map(c => [c.href, c.title])); core().review({ label: `${q} · in article text`, rows: found, total: found.length }); }
      root.querySelector('ul').insertAdjacentHTML('beforeend', batch.map(c => row(c, [])).join(''));
      status.textContent = (matched ? `${fmt(matched)} ${S.one}${matched === 1 ? '' : 's'} match` : 'No verified matches') +
        ` in ${fmt(checked - failed)} ranked ${S.one}${checked - failed === 1 ? '' : 's'} checked.` + (failed ? ` ${fmt(failed)} could not be loaded.` : '');
      more.hidden = !hits.more?.();
      more.disabled = false;
    }
    more.onclick = async () => {
      more.disabled = true;
      status.textContent = `Checking more ${S.one}s…`;
      try { await show(await hits.next()); } catch (e) { error(e); }
    };
    try {
      hits = await text.search(q, { limit: 12, filters, wide: true });
      await show(hits.list);
      // a phrase may first turn up below the first dozen
      while (root.isConnected && !matched && hits.more?.() && checked < 96) await show(await hits.next());
    } catch (e) { error(e); }
  }
  // Keep the ranked candidate count separate from the matches verified in the
  // reader. A filter may rule out every opinion in one batch but not the next.
  async function opinionResults(root, q, filters, R, type = 'mention') {
    const text = type === 'stateop' ? window.LexText && LexText.state : window.LexText, status = root.querySelector('[role=status]'), more = root.querySelector('button');
    const asof = core().app.querySelector('[data-asof="optext"]');
    if (!text) { status.textContent = 'The opinion text couldn’t load. Try searching again.'; return; }
    text.ensure().then(meta => {
      if (asof && meta.built) asof.textContent = (meta.courts ? `${fmt(meta.N)} decisions of ${Object.keys(meta.courts).length} state courts. ` : '') + 'Opinion index updated ' + core().fmtDate(meta.built);
    }).catch(() => {});
    let checked = 0, matched = 0, failed = 0, hits;
    const found = [];
    const s1 = (n, w) => `${fmt(n)} ${w}${n === 1 ? '' : 's'}`;
    // Terms and connectors (app-boolean.js): the index says which opinions can match, then each one is read against all of it.
    let ast = null, sq = q, all = false, weak = '', extra = [], said = '';
    const newest = root.dataset.newest !== undefined;
    if (q && window.LexBool && LexBool.detect(q)) {
      try {
        ast = LexBool.parse(q);
        sq = LexBool.retrieval(ast);
        if (!sq) throw Error('Include at least one word to look for outside NOT.');
      } catch (e) { status.textContent = e.message; return; }
    } else if (q && window.LexBool) {
      // a quoted phrase or NEAR/n on its own is answered in full too; other words only move an opinion up
      try {
        const ph = text.phrases(q);
        if (ph) { ast = LexBool.parse(ph.q); sq = q; extra = ph.extra; }
      } catch (e) { status.textContent = e.message; return; }
    }
    const error = e => { status.textContent = /https?:\/\/|Failed to fetch|NetworkError|load/i.test(e.message) ? 'The opinion text couldn’t load. Try searching again.' : e.message; };
    // newest first lists every match, so plain words have to stand together in one paragraph
    if (newest && q && !ast) try {
      await core().loadScriptOnce('app-state-survey.js');
      await text.ensure();
      const e = await LexSurvey.every(q, text);
      if (!e) throw Error('Enter a word that says what to look for.');
      ast = e.ast;
      sq = e.words.join(' ');
      said = e.words.length > 1 ? `${e.words.slice(0, -1).join(', ')} and ${e.words.at(-1)}, in any form, in one paragraph` : e.words[0];
    } catch (e) { error(e); return; }
    // whether the number of matches is every one there is
    const label = (exact, why) => `<span class="sx-lab${exact ? ' on' : ''}" title="${esc(why)}">${exact ? 'Exact' : 'Approximate'}</span> `;
    function say() {
      const lost = failed ? ` ${fmt(failed)} could not be loaded.` : '';
      if (!all) {
        status.innerHTML = label(false, 'The opinions most likely to match were checked. Others may match too.') + esc((ast ? said ? 'Looking for ' + said + '. ' : 'Terms and connectors: ' + LexBool.explain(ast) + '. ' : '') + (matched ? `${fmt(matched)} match${matched === 1 ? '' : 'es'}` : 'No verified matches') +
          ` in ${s1(checked - failed, 'ranked opinion')} checked.` + lost + weak + (hits.fixed ? ' Searched for ' + Object.values(hits.fixed).join(', ') + '.' : ''));
        return;
      }
      const left = hits.left();
      const found = hits.exact ? `${s1(hits.n, 'opinion')} match${hits.n === 1 ? 'es' : ''}.` : !left ? `${matched ? s1(matched, 'opinion') + ' match' + (matched === 1 ? 'es' : '') : 'No opinion matches'}. Every one of the ${fmt(hits.n)} that could match was read.`
        : `${fmt(matched)} match${matched === 1 ? '' : 'es'} in the first ${fmt(checked)} opinions read, of ${fmt(hits.n)} that could match.`;
      const why = failed ? 'Some opinions couldn’t be loaded.' : hits.note ? hits.note : !hits.exact && left ? 'More opinions could match and haven’t been read yet.' : '';
      status.innerHTML = label(!why, why || (hits.exact ? 'The word index lists every opinion that matches.' : 'Every opinion that could match was read.')) + `<b>${found}</b> <span class="sx-tc">${esc(said || LexBool.explain(ast))}</span>${esc(lost)}${hits.note ? ' ' + esc(hits.note) : ''}`;
    }
    const seenAll = root.querySelector('[data-all]');
    async function show(batch) {
      if (!root.isConnected) return;
      checked += batch.length;
      await text.snippets(batch, sq, { n: batch.length, fixed: hits.fixed, filters, bool: ast });
      if (!root.isConnected) return;
      if (hits.newest) batch.sort((x, y) => y.date.localeCompare(x.date));
      failed += batch.failed || 0;
      matched += batch.length;
      found.push(...batch.map(c => [c.href, c.title]));
      root.querySelector('ul').insertAdjacentHTML('beforeend', batch.map(c => row(c, R.ws)).join(''));
      core().review({ label: `${q} · in opinion text`, rows: found, total: found.length });
      const hasMore = !!hits.more?.(), left = all && hasMore ? hits.left() : 0;
      say();
      more.hidden = !hasMore;
      more.disabled = false;
      if (all) more.textContent = hits.exact ? 'Show more' : 'Read more opinions';
      seenAll.hidden = !(left > 24 && left <= 600 && !hits.exact);
      seenAll.textContent = `Read all ${fmt(left)} left`;
      seenAll.disabled = false;
    }
    // reading goes on until a screenful of matches turns up (for a ranked search, the first one), or a hundred more opinions have
    // been read (three hundred while a complete list has shown no match)
    async function some(upTo) {
      more.disabled = seenAll.disabled = true;
      const m0 = matched, c0 = checked;
      do {
        status.textContent = all ? `Reading opinions: ${fmt(checked)} of ${fmt(hits.n)}, ${fmt(matched)} match${matched === 1 ? '' : 'es'} so far…` : 'Checking more opinions…';
        await show(await hits.next());
        more.disabled = seenAll.disabled = true;
      } while (root.isConnected && hits.more() && (all && upTo || matched - m0 < (all ? 10 : 1) && checked - c0 < (all && matched === m0 ? 312 : 96)));
      more.disabled = seenAll.disabled = false;
    }
    more.onclick = () => some(false).catch(error);
    seenAll.onclick = () => some(true).catch(error);
    if (!q) { status.textContent = 'Enter words or a phrase to search opinion text and footnotes.'; return; }
    try {
      if (ast) {
        hits = await text.bool(ast, { limit: 24, filters, extra, newest });
        if (hits.list) all = true;
        else weak = ` ${hits.common.length === 1 ? `“${hits.common[0].replace(/"/g, '')}” is` : hits.common.map(w => `“${w.replace(/"/g, '')}”`).join(' and ') + ' are'} in too many opinions to list them all, so a match can be missed. Add a less common word to search every opinion.`;
      }
      if (!all) hits = await text.search(sq, { limit: ast ? 24 : 12, alts: ast ? [] : R.ws, filters });
      await show(hits.list);
      if (hits.more?.() && matched < (all ? 10 : 1)) await some(false);
    } catch (e) { error(e); }
  }
  function renderView(q, type, R, params) {
    const C = core(), app = C.app;
    const counts = {};
    for (const t of ORDER) counts[t] = Math.max(R.counts[t] || 0, (R.groups[t] || []).length);
    const total = ORDER.reduce((n, t) => n + counts[t], 0);
    const tabs = !q ? [] : ORDER.filter(t => counts[t] > 0 || t === type || TEXT.has(t));
    const chips = !q ? '' : `<div class="sx-types" role="group" aria-label="Result type"><a class="chip${!type ? ' on' : ''}" href="${href(q)}">All${TEXT.has(type) ? '' : ` <span>${fmt(total)}</span>`}</a>${tabs.map(t => `<a class="chip${type === t ? ' on' : ''}" href="${t === 'article' ? C.hashFor('search', { q, type: 'articles' }) : href(q, t)}">${TYPES[t].plural}${TEXT.has(t) ? '' : ` <span>${fmt(counts[t])}</span>`}</a>`).join('')}</div>`;
    // one decision for each state or circuit (app-state-survey.js) instead of a ranked list
    const by = type === 'stateop' ? 'state' : type === 'mention' ? 'circuit' : '', survey = by && params.get('by') === by && !params.get('st') && !params.get('court');
    let body = '';
    if (!type) {
      // an everyday question opens with its doctrine and leading cases, unless the search names one record outright
      const start = R.plain && !(R.best && (R.best.key || R.best.whole) && !START_OVER.has(R.best.type)) ? R.plain : null;
      if (start && R.best && START_OVER.has(R.best.type)) R.best = null;
      // a search written with connectors is a search of the opinions' text: say how it was read, and put those results first
      let tc = null, tcBad = '';
      if (window.LexBool && LexBool.strong(q)) try { tc = LexBool.parse(q); } catch (e) { tcBad = e.message; }
      if (tc || tcBad) {
        body += `<section class="sx-best sx-tcard" aria-label="Terms and connectors"><span class="sx-ic sx-big sx-mention">${TYPES.mention.icon}</span>
          <div class="sx-bt"><div class="sx-bk">Terms and connectors</div><h2>${tc ? esc(LexBool.explain(tc)) : esc(tcBad)}</h2>
          <div class="sx-rel"><a class="btn btn-primary btn-sm" href="${href(q, 'mention')}">Search the opinions →</a></div></div></section>`;
        if ((R.groups.mention || []).length) body += group('mention', R, q, R.groups.mention, counts.mention);
      } else {
        if (R.cited) body += window.LexCiteJump.card(R.cited);
        const law = R.law && !R.cited && !(R.best && (R.best.key || R.best.whole)) ? window.LexPlain.lawCard(R.law) : '', lawFirst = law && (!start || window.LexPlain.asksLaw(q));
        if (lawFirst) body += law;
        // the topic goes before a record that only shares the search's words ("interstate compact" and a case named for one)
        if (start) body += window.LexPlain.card(start, R.issue);
        if (R.best) body += bestCard(R);
        if (!start && R.issue && !R.best) body += window.LexPlain.issueCard(R.issue);
        if (law && !lawFirst) body += law;
        if (R.older) body += R.older;
      }
      for (const t of ORDER) {
        if (t === (R.best || R.cited || start || tc ? 'mention' : ORDER[0]) && R.points) body += R.points;   // first when nothing else answers outright
        if (!counts[t] || (tc || tcBad) && t === 'mention') continue;
        // under a "Start here" card, leave out records that only share a stray word with the question
        const list = (R.groups[t] || []).filter(c => c !== R.best && !(start && !TEXT.has(t) && c.score < 6));
        if (!list.length) continue;
        body += group(t, R, q, list, counts[t]);
      }
      if (body && (counts.cfr || counts.fedreg || counts.code || counts.statute)) body += `<p><a class="link-arrow" href="#/code/admin?q=${encodeURIComponent(q)}">Search regulations, rulemaking and agency decisions →</a></p>`;
      if (!body) body = `<div class="empty"><h3>Nothing found</h3><p>Try fewer words, a citation such as 410 U.S. 113 or 133 F.4th 114, a case name such as Roe v. Wade, or the name of a justice, judge, author or clause.</p></div>`;
    } else if (type === 'mention' || type === 'stateop') {
      const one = params.get('st') || params.get('court');
      body = `<nav class="seg sbs-seg" aria-label="Show">${[['', 'Best matches'], ['new', 'Newest first'], ...(one ? [] : [[by, by === 'state' ? 'State by state' : 'Circuit by circuit']])].map(([v, n]) => `<a class="${(params.get('by') || '') === v ? 'on' : ''}"${(params.get('by') || '') === v ? ' aria-current="true"' : ''} href="${C.hashFor('search', { ...Object.fromEntries(params), type, by: v || undefined })}">${n}</a>`).join('')}</nav>`;
      if (survey) body += '<section aria-label="Court by court" class="sx-group sbs" data-ss><p role="status">Looking through the decisions…</p></section>';
      else body += `<section aria-label="Opinion results" class="sx-group" data-sx-group="${type}"${params.get('by') === 'new' ? ' data-newest' : ''}>
        <p role="status">Checking opinion text…</p><div data-fs></div>
        <ul class="sx-list sx-full"></ul><button class="btn btn-ghost btn-sm" type="button" hidden>Check more opinions</button> <button class="btn btn-ghost btn-sm" type="button" data-all hidden></button>
        <p class="sx-op-source">${q && window.LexBool && LexBool.detect(q) ? '' : 'Ranked results may omit cases for common terms. '}${type === 'stateop' ? 'Decisions on a constitutional question, from CourtListener (Free Law Project); public domain. <a href="#/state-courts">Browse the state courts →</a>' : `Text from Harvard’s Caselaw Access Project, the Supreme Court and CourtListener. Case and authorship data from the Supreme Court Database and Oyez.`}</p>
        </section>`;
    } else if (type === 'code') {
      body = `<section aria-label="U.S. Code results" class="sx-group" data-sx-group="code">
        <p role="status">Checking the U.S. Code…</p>
        <ul class="sx-list sx-full"></ul><button class="btn btn-ghost btn-sm" type="button" hidden>Check more sections</button>
        <p class="sx-op-source">Ranked results may omit sections for very common words. Text: United States Code, Office of the Law Revision Counsel; public domain.</p>
        </section>`;
    } else if (type === 'arttext') {
      body = `<section aria-label="Article text results" class="sx-group" data-sx-group="arttext">
        <p role="status">Checking the article texts…</p>
        <ul class="sx-list sx-full"></ul><button class="btn btn-ghost btn-sm" type="button" hidden>Check more articles</button>
        <p class="sx-op-source">Looking for a newer or different article? <a href="${C.hashFor('search', { q, type: 'articles' })}">Search the titles, authors and abstracts of every article</a>.</p>
        <p class="sx-op-source">Texts: Constitutional Commentary, University of Minnesota (<a href="https://creativecommons.org/licenses/by-nc/4.0/" target="_blank" rel="noopener">CC BY-NC 4.0</a>); JSTOR Early Journal Content, through the Internet Archive (public domain); and single articles under the Creative Commons license shown with each. Excerpts come from scans and can hold reading errors.</p>
        </section>`;
    } else {
      const list = (R.groups[type] || []);
      if (R.older) body += R.older;
      if (type !== 'circuit' || list.length || !R.older) body += `<section class="sx-group" data-sx-group="${type}"><div class="sx-gh"><h3><span class="sx-ic sx-${type}">${TYPES[type].icon}</span>${TYPES[type].plural} <small>${fmt(counts[type])}</small></h3></div>${list.length ? `<ul class="sx-list sx-full">${list.slice(0, FULL).map(c => row(c, R.ws)).join('')}</ul>` : `<div class="empty"><h3>No ${TYPES[type].plural.toLowerCase()} match</h3>${type === 'circuit' ? `<p>The site has the opinions of the federal courts of appeals since 2010, and earlier ones the Supreme Court reviewed. <a href="https://www.courtlistener.com/?type=o&q=${encodeURIComponent(q)}" target="_blank" rel="noopener">Look for an older one on CourtListener ↗</a></p>` : ''}<p>Try fewer words, or <a href="${href(q)}">see every kind of result</a>.</p></div>`}${counts[type] > list.length ? `<p class="muted-line" style="font-size:13px;margin-top:10px">Showing the closest ${list.length} of ${fmt(counts[type])}. Add another word to narrow it.</p>` : ''}</section>`;
    }
    const interp = interpretation(R);
    app.innerHTML = `<div class="page-head sx-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Search</span></div>
      <h1>${type === 'mention' ? 'Search opinion text' : type === 'stateop' ? 'Search state court decisions' : type === 'code' ? 'Search the U.S. Code' : type === 'arttext' ? 'Search article texts' : `Results for “${esc(q)}”`}</h1>${type === 'mention' || type === 'stateop' ? '<p class="asof" data-asof="optext"></p>' : SMALL[type] ? `<p class="asof" data-asof="${type}text"></p>` : ''}${interp && !type ? `<p class="sx-interp">${esc(interp)}</p>` : ''}${!type && window.LexAsk ? LexAsk.searchBanner(q) : ''}
      <form class="sx-refine" id="sx-refine"><input class="input" id="sx-refine-q" type="search" name="q" ${TEXT.has(type) ? 'placeholder="Words or a quoted phrase" required' : ''} value="${esc(q)}" aria-label="Search again" autocomplete="off"><button class="btn btn-primary" type="submit">Search</button></form>
      ${type === 'mention' ? opinionFilters(params) : type === 'stateop' ? stateFilters(params) : type === 'code' ? codeFilters(params) : type === 'arttext' ? artFilters(params) : ''}
      ${chips}${q ? '<div id="review-bar"></div>' : ''}</div>
      <div class="sx-wrap">${body}</div>`;
    if (q && !TEXT.has(type)) C.review({ label: `“${q}”${type ? ' · ' + TYPES[type].plural : ''}`, total: type ? counts[type] : total,
      rows: (type ? [type] : ORDER).flatMap(t => (R.groups[t] || []).map(c => [c.href, c.title])) });
    const form = document.getElementById('sx-refine');
    const values = () => Object.fromEntries([...new FormData(form)].map(([name, value]) => [name, value.trim()]));
    form.addEventListener('submit', e => {
      e.preventDefault();
      const target = C.hashFor('search', { ...values(), type, by: params.get('by') || undefined });
      if (target === location.hash) view(new URLSearchParams(target.split('?')[1]));
      else location.hash = target;
    });
    if (q && !survey && (type === 'mention' || type === 'stateop') && !params.get('before')) C.loadScriptOnce('app-follow-search.js').then(() => {
      const el = app.querySelector('[data-fs]');
      if (el) LexFollowSearch.mount(el, { ...values(), type, q }, [...app.querySelectorAll('.sx-op-filters select, .sx-op-filters input')].filter(x => x.value && x.name !== 'before').map(x => x.name === 'after' ? 'from ' + x.value : x.tagName === 'SELECT' ? x.selectedOptions[0].textContent : x.value));
    }).catch(() => {});
    if (survey) C.loadScriptOnce('app-state-survey.js').then(() => { const el = app.querySelector('[data-ss]'); if (!el) return; el.innerHTML = LexSurvey.html(by); LexSurvey.mount(el, q, values(), by); }).catch(() => { const el = app.querySelector('[data-ss] [role=status]'); if (el) el.textContent = 'The decisions couldn’t load. Try searching again.'; });
    else if (type === 'mention' || type === 'stateop') opinionResults(app.querySelector(`[data-sx-group=${type}]`), q, values(), R, type);
    if (type === 'stateop' && !STC) C.loadData('state-courts', 'STATE_COURTS').then(D => {
      STC = D;
      const sel = app.querySelector('select[name=st]'), v = params.get('st') || '';
      if (sel) sel.innerHTML = '<option value="">All states</option>' + stateNames().map(n => `<option${n === v ? ' selected' : ''}>${esc(n)}</option>`).join('');
    }).catch(() => {});
    if (SMALL[type]) smallResults(type, app.querySelector(`[data-sx-group=${type}]`), q, values());
  }

  // The best opinions for the mixed results: federal ('mention') or state ('stateop'). An index error shows on the type's own page only.
  async function opinionMixed(type, text, q, R, active, redraw) {
    const n = SHOW[type];
    try {
      const conn = window.LexBool && LexBool.detect(q), ph = !conn && window.LexBool ? text.phrases(q) : null;
      const ast = conn ? LexBool.parse(q) : ph ? LexBool.parse(ph.q) : null, sq = ast ? LexBool.retrieval(ast) : q;
      if (!sq) return;
      let hits = ast ? await text.bool(ast, { limit: n * 3, extra: ph ? ph.extra : [] }) : null;
      if (!hits || !hits.list) hits = await text.search(sq, { limit: ast ? n * 2 : n, alts: ast ? [] : R.ws });
      if (!active() || !hits.list.length) return;
      await text.snippets(hits.list, sq, { n: ast ? n * 3 : n, fixed: hits.fixed, bool: ast });
      hits.list.splice(n);
      if (!active() || !hits.list.length || document.getElementById('sx-refine-q')?.value !== q) return;
      R.groups[type] = hits.list;
      R.counts[type] = hits.list.length;
      redraw();
    } catch { /* The type's own page reports index errors without obscuring record results. */ }
  }

  // The first few U.S. Code sections or article passages for the mixed results, verified in their text like the opinions.
  async function smallMixed(type, q, R, active, redraw) {
    try {
      const text = SMALL[type].index(), hits = await text.search(q, { limit: SHOW[type] });
      if (!active() || !hits.list.length) return;
      await text.snippets(hits.list, q, { n: SHOW[type] });
      if (!active() || !hits.list.length || document.getElementById('sx-refine-q')?.value !== q) return;
      R.groups[type] = hits.list;
      R.counts[type] = hits.list.length;
      redraw();
    } catch { /* The tab itself reports index errors without obscuring record results. */ }
  }

  /* ------------------------------------------------------------ hooks for app.js */
  function wants(params) {
    if (TEXT.has(params.get('type'))) return true;
    if (!params.get('q')) return false;
    for (const k of ['topic', 'clause', 'j', 'from', 'to', 'sort', 'unread', 'page']) if (params.get(k)) return false;
    return params.get('type') !== 'articles';
  }
  let viewTok = 0;
  window.addEventListener('hashchange', () => { viewTok++; });
  function view(params) {
    const C = core(), q = (params.get('q') || '').trim(), type = ORDER.includes(params.get('type')) && params.get('type') !== 'article' ? params.get('type') : '';
    const tok = ++viewTok;
    C.app.innerHTML = `<div class="page-head sx-head"><h1>Results for “${esc(q)}”</h1><p class="sx-interp">Searching…</p></div>`;
    const hash = location.hash, active = () => tok === viewTok && hash === location.hash;
    const plain = type || !q ? Promise.resolve(null) : C.loadScriptOnce('app-plain.js').then(() => Promise.all([window.LexPlain.match(q), window.LexPlain.issue(q), window.LexPlain.law(q)])).catch(() => null);
    // the provision a typed citation names; the results don't wait long for it
    const cite = type || !q ? null : cited(q);
    search(q, { type: TEXT.has(type) ? '' : type }).then(async R => {
      [R.plain, R.issue, R.law] = await plain || [];
      const cj = await cite;
      if (cj) { if (R.best && /^(?:clause|statute)$/.test(R.best.type)) cj.rel = related(R); R.cited = cj; R.plain = R.issue = R.best = null; }
      if (!active()) return;
      renderView(q, type, R, params);
      window.scrollTo(0, 0);
      // an appeals decision the site has no opinion for ("Hopwood v. Texas", "578 F.2d 1197"), unless the search names a record outright
      if (type === 'circuit' || !type && !R.cited && !(R.best && (R.best.key || R.best.type === 'case' && R.best.whole)) && /\sv(?:s?\.|s)?\s|^in re |\d F\.? ?(?:2d|3d)\b/i.test(q)) {
        C.loadScriptOnce('app-older.js').then(() => window.LexOlder.find(q)).then(L => {
          if (!L.length || !active()) return;
          R.older = window.LexOlder.group(L);
          const y = window.scrollY;
          renderView(q, type, R, params);
          window.scrollTo(0, y);
        }).catch(() => {});
      }
      if (type || !window.LexText) return;
      if (!(window.LexBool && LexBool.detect(q))) for (const t of Object.keys(SMALL)) if (SMALL[t].index()) smallMixed(t, q, R, active, () => {
        const y = window.scrollY;
        renderView(q, type, R, params);
        window.scrollTo(0, y);
      });
      // how opinions define the word, and the cases later courts cite for the point the words state
      if (!(window.LexBool && LexBool.detect(q))) Promise.all([C.loadScriptOnce('app-defined.js').then(() => window.LexDefined.box(q)).catch(() => ''), C.loadScriptOnce('app-authority.js').then(() => window.LexAuthority.box(q, { loose: !R.plain && !R.best && !R.cited })).catch(() => '')]).then(([d, p]) => {
        const h = d + p;
        if (!h || !active() || document.getElementById('sx-refine-q')?.value !== q) return;
        R.points = h;
        const y = window.scrollY;
        renderView(q, type, R, params);
        window.scrollTo(0, y);
      }).catch(() => {});
      if (LexText.state) opinionMixed('stateop', LexText.state, q, R, active, () => { const y = window.scrollY; renderView(q, type, R, params); window.scrollTo(0, y); });
      // Only put verified snippets in the mixed results. Never count the
      // index's estimated candidates as confirmed phrase or NEAR matches.
      opinionMixed('mention', LexText, q, R, active, () => { const y = window.scrollY; renderView(q, type, R, params); window.scrollTo(0, y); });
    }).catch(e => { if (active()) C.app.innerHTML = `<div class="prose"><h1>Search could not load</h1><p>${esc(e.message)}. <a href="${C.hashFor('search', { q, type: 'articles' })}">Search the articles only</a>.</p></div>`; });
  }

  window.LexSmart = { cited, wants, view, search, analyze, ensureIndex, ensureCases, attachTypeahead, TYPES, _norm: norm, _toks: toks, _parse: parse,
    _debug: { get M() { return M; }, T, W_F, B_F, COV_F } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupDropdown); else setupDropdown();
})();
