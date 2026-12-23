/* Lex Constitutio: the research assistant (#/ask).
   Type a question; get the passages from the site's own sources that answer it (Supreme Court summaries with the source the
   case page credits, the Constitution Annotated, law review abstracts, The Federalist and the Originalist's Corner, statute
   summaries), ranked and linked, and above them "What the sources say": sentences quoted word for word from the best
   passages, each tied to its numbered result. Nothing is generated: no source, no answer. Overruled cases are flagged.
   Everything runs in the browser over data/rs/ (scripts/build_research_index.py): meta.js once, then only the keyword
   shards for the query's words and the text shards for the passages shown. Nothing typed leaves the device.
   The scoring here is mirrored in scripts/research_eval.py (offline checks); keep the two in step. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => Number(n).toLocaleString('en-US');
  const core = () => window.LexCore;
  const ENT = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', rsquo: '’', lsquo: '‘', rdquo: '”', ldquo: '“', mdash: '—', ndash: '–', hellip: '…', sect: '§' };
  const unent = s => String(s || '').replace(/<[^>]+>/g, '').replace(/&(#\d+|[a-z]+);/gi, (m, e) => e[0] === '#' ? String.fromCharCode(+e.slice(1)) : (ENT[e.toLowerCase()] || m));

  /* ------------------------------------------------------------ loading */
  const pending = {};
  function loadScript(src) {
    if (!pending[src]) pending[src] = new Promise((res, rej) => {
      const s = document.createElement('script'); s.src = window.lcUrl(src); s.async = true;
      s.onload = () => res(); s.onerror = () => { delete pending[src]; rej(new Error("Couldn't load " + src)); };
      document.body.appendChild(s);
    });
    return pending[src];
  }
  let M = null;   // the prepared index
  function ready() {
    if (M) return Promise.resolve(M);
    const ci = window.CASE_INDEX ? Promise.resolve() : (window.LexSmart ? LexSmart.ensureCases() : loadScript('data/caseindex.js'));
    // the topic an everyday question means (app-plain.js); the assistant works without it if it can't load
    const plain = loadScript('app-plain.js').then(() => loadScript('data/plain-topics.js')).catch(() => {});
    return Promise.all([loadScript('data/rs/meta.js'), ci, plain]).then(() => {
      if (M) return M;
      const R = window.RS_META, docs = [], p2d = new Int32Array(R.n);
      let p = 0;
      for (const kind of Object.keys(R.G)) for (const r of R.G[kind]) {
        const np = r[r.length - 1];
        docs.push({ k: kind, r, p0: p, np });
        p2d.fill(docs.length - 1, p, p + np); p += np;
      }
      const caseDi = new Map();
      docs.forEach((d, i) => { if (d.k === 'c') caseDi.set(d.r[0], i); });
      const cases = new Map();
      for (const r of (window.CASE_INDEX || { n: [] }).n) cases.set(r[0], r);
      const imps = Float64Array.from([...cases.values()].map(r => r[5] || 0)).sort();
      const arts = new Map();   // filled by texts() with the articles among the results
      M = { R, docs, p2d, caseDi, cases, imps, arts, stop: new Set(R.stop), canon: R.canon, labels: R.labels, L: R.L };
      return M;
    });
  }
  // citation-impact share for a case row; the impact data stops about 2020, so a recent case without a score gets 0.7
  const casePc = c => !c ? 0 : (!c[5] && c[3] >= 2018 ? 0.7 : pctl(c[5] || 0));
  function pctl(v) {   // share of cases with a lower citation-impact score
    const a = M.imps; let lo = 0, hi = a.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] < v) lo = mid + 1; else hi = mid; }
    return a.length ? lo / a.length : 0;
  }
  const shard = i => window.RSX && RSX[i] ? Promise.resolve(RSX[i]) : loadScript('data/rs/x-' + i + '.js').then(() => RSX[i]);
  const textShard = k => window.RST && RST[k] ? Promise.resolve(RST[k]) : loadScript('data/rs/t-' + k + '.js').then(() => RST[k]);
  function texts(pids) {
    const ks = [...new Set(pids.map(p => Math.floor(p / M.R.per)))];
    const ids = [...new Set(pids.map(p => M.docs[M.p2d[p]]).filter(d => d.k === 'a').map(d => d.r[0]))];
    const found = ids.length ? core().articlesFor(ids, true).then(A => { for (const [id, a] of A) M.arts.set(id, a); }) : null;
    return Promise.all([found, ...ks.map(textShard)]).then(() => {
      const out = {};
      for (const p of pids) {
        let t = RST[Math.floor(p / M.R.per)][p % M.R.per];
        if (t === '') { const d = M.docs[M.p2d[p]], a = M.arts.get(d.r[0]); t = a ? (a._long?.trim() || a.ab || a.t || '').slice(0, 1400) : ''; }
        out[p] = unent(t);
      }
      return out;
    });
  }

  /* ------------------------------------------------------------ meaning: vectors (scripts/build_research_vectors.py) + model */
  const TJS = 'https://cdn.jsdelivr.net/npm/@xenova/transformers@2.17.2';
  const BETA = 0.7;   // weight of meaning against words in the blend (tuned on scripts/research_questions.json)
  let VEC = null, EMB = null, vecP = null, embP = null;
  function vectors() {
    if (VEC) return Promise.resolve(VEC);
    if (!vecP) vecP = loadScript('data/rs/vec.js').then(() => {
      const I = window.RS_VEC, files = [];
      for (let i = 0; i < I.files; i++) files.push(fetch(window.lcUrl('data/rs/v-' + i + '.bin')).then(r => { if (!r.ok) throw new Error('vectors ' + r.status); return r.arrayBuffer(); }));
      return Promise.all(files).then(bufs => {
        const Q = new Int8Array(I.n * I.dim);
        let o = 0; for (const b of bufs) { Q.set(new Int8Array(b), o); o += b.byteLength; }
        VEC = { I, Q, P: Float32Array.from(I.P), mean: Float32Array.from(I.mean), scale: Float32Array.from(I.scale) };
        return VEC;
      });
    }).catch(e => { vecP = null; throw e; });
    return vecP;
  }
  function model() {
    if (EMB) return Promise.resolve(EMB);
    if (!embP) embP = import(TJS).then(T => {
      T.env.allowRemoteModels = false;
      T.env.allowLocalModels = true;
      T.env.localModelPath = window.LexCore.bulkUrl('models/');
      T.env.useBrowserCache = false;
      return T.pipeline('feature-extraction', 'bge-small-en-v1.5', { quantized: true });
    }).then(p => (EMB = p)).catch(e => { embP = null; throw e; });
    return embP;
  }
  // CLS vector of each text, normalised (bge-small uses the first token)
  function embedTexts(arr) {
    if (!arr.length) return Promise.resolve([]);
    return model().then(p => p(arr, { pooling: 'none', normalize: false })).then(out => {
      const [n, len, d] = out.dims, res = [];
      for (let i = 0; i < n; i++) {
        const v = out.data.slice(i * len * d, i * len * d + d);
        let z = 0; for (let k = 0; k < d; k++) z += v[k] * v[k];
        z = Math.sqrt(z) || 1; for (let k = 0; k < d; k++) v[k] /= z;
        res.push(v);
      }
      return res;
    });
  }
  // {docs: Map(doc → [score 0..1, closest passage]), qv: query vector}; mirrors semantic() in scripts/research_eval.py
  function semantic(q) {
    return Promise.all([vectors(), embedTexts([(window.RS_VEC ? RS_VEC.qprefix : '') + q])]).then(([X, [qv]]) => {
      const D = X.I.dim, N = X.I.n, qq = new Float32Array(D);
      for (let j = 0; j < D; j++) { let a = 0; for (let k = 0; k < 384; k++) a += (qv[k] - X.mean[k]) * X.P[k * D + j]; qq[j] = a; }
      let z = 0; for (let j = 0; j < D; j++) z += qq[j] * qq[j]; z = Math.sqrt(z) || 1;
      for (let j = 0; j < D; j++) qq[j] = qq[j] / z * X.scale[j];
      const sims = new Float32Array(N), Q = X.Q;
      for (let p = 0, o = 0; p < N; p++, o += D) { let a = 0; for (let j = 0; j < D; j++) a += Q[o + j] * qq[j]; sims[p] = a; }
      const TOP = 300, idx = Array.from(sims.keys()).sort((a, b) => sims[b] - sims[a]).slice(0, TOP);
      const hi = sims[idx[0]], lo = sims[idx[idx.length - 1]], docs = new Map();
      for (const p of idx) { const di = M.p2d[p]; if (!docs.has(di)) docs.set(di, [Math.max(0, (sims[p] - lo) / Math.max(1e-6, hi - lo)), p]); }
      return { docs, qv };
    });
  }

  /* ------------------------------------------------------------ tokenizer (same as scripts/build_research_index.py) */
  const MODEL_TERMS = new Set(['ar15', 'ak47', 'm16', 'b52', 'k12']);
  const HYPH_SKIP = new Set('a an at be by do go he if in is it me my no of on or so to up us we non pre post sub sec mid re jan feb mar apr may jun jul aug sep sept oct nov dec june july'.split(' '));
  const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .replace(/([a-z])\[([a-z]+)\]/g, '$1$2').replace(/\[([a-z]+)\]([a-z])/g, '$1$2')
    .replace(/(\d)[’'`]s\b/g, '$1').replace(/[’'`]/g, '')
    .replace(/[\u2010\u2011\u2012\u2013\u2212]/g, '-')
    .replace(/\b(ar|ak|m|b|k)[ -](15|47|16|52|12)s?\b/g, (m, a, b) => MODEL_TERMS.has(a + b) ? a + b : m)
    .replace(/\bnon-/g, 'non')
    .replace(/\b([a-z]{1,4})-(\d+[a-z]?)\b/g, (m, a, b) => HYPH_SKIP.has(a) ? m : a + b)
    .replace(/[^a-z0-9]+/g, ' ');
  function stem(w) {
    if (/^\d+$/.test(w)) return w;
    if (w.length > 4 && w.endsWith('ies')) w = w.slice(0, -3) + 'y';
    else if (w.length > 4 && w.endsWith('sses')) w = w.slice(0, -2);
    else if (w.length > 3 && w.endsWith('s') && !/(ss|us|is|ous)$/.test(w)) w = w.slice(0, -1);
    return M.canon[w] || w;
  }
  const tok = s => norm(s).split(' ').filter(w => w && !M.stop.has(w) && (w.length >= 2 || /^\d$/.test(w)) && w.length <= 30).map(stem);
  function fnv(s) { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193) >>> 0; return h; }

  // words that frame a question but don't say what it is about
  const QSTOP = new Set(('hold held holds holding say said says decide decided decides rule ruled rules ruling mean means meaning back still ' +
    'today now currently current recently recent case cases court supreme scotus law tell explain doe happen happened think whether question answer go goe far much way summary about').split(' '));
  // lay words → the terms the sources use, added at a lower weight
  const EXPAND = { fire: ['removal', 'remove'], fired: ['removal'], firing: ['removal'], gun: ['firearm', 'arms'], firearm: ['arms'], president: ['executive'],
    agency: ['administrative'], speech: ['expression'], religion: ['religious', 'establishment'], church: ['religious', 'establishment'], prayer: ['establishment'],
    abortion: ['pregnancy'], police: ['search', 'seizure'], phone: ['cell'], warrant: ['search'], race: ['racial'], black: ['racial'], affirmative: ['race', 'admission'],
    gay: ['sexual', 'orientation'], marriage: ['marry'], vote: ['voting', 'electoral'], gerrymander: ['redistricting', 'apportionment'],
    gerrymandering: ['redistricting', 'apportionment'], death: ['capital'], execution: ['capital'], lawyer: ['counsel'], attorney: ['counsel'], jail: ['prison', 'incarceration'],
    prisoner: ['inmate'], immigrant: ['alien', 'immigration'], immigration: ['alien'], tax: ['taxing'], spending: ['spending'], congress: ['legislative'], war: ['military'],
    treaty: ['foreign'], judge: ['judicial'], privacy: ['private'], property: ['taking'], seize: ['taking', 'seizure'], eminent: ['taking'], union: ['labor'],
    corporate: ['corporation'], money: ['campaign', 'contribution'], censorship: ['speech'], flag: ['speech', 'symbolic'], student: ['school'], school: ['education'],
    sue: ['standing', 'suit'], state: [], interstate: ['commerce'], business: ['commerce'], regulate: ['regulation', 'commerce'], nondelegation: ['delegation', 'intelligible'],
    delegate: ['delegation'], impeach: ['impeachment'], pardon: ['clemency'], citizenship: ['citizen', 'naturalization'], slavery: ['slave'], die: ['suicide', 'euthanasia', 'refuse'], dying: ['suicide', 'euthanasia'], force: ['commandeer', 'compel'],
    hate: ['offensive', 'viewpoint'], poor: ['indigent'], indigent: ['counsel'], arrested: ['custodial', 'interrogation', 'miranda'], arrest: ['custodial'],
    silent: ['self', 'incrimination'], executed: ['capital'], execute: ['capital'], child: ['juvenile', 'minor'], children: ['juvenile', 'minor'],
    teen: ['juvenile'], teenager: ['juvenile'], sixteen: ['juvenile'], seventeen: ['juvenile'], kid: ['juvenile', 'minor'], insurance: ['mandate'],
    sex: ['gender'],
    women: ['gender', 'sex'], woman: ['gender', 'sex'], cruel: ['punishment'] };
  function qterms(q) {
    const own = tok(q.replace(/\bgood law\b/gi, ' ')).filter(t => !QSTOP.has(t)), seen = new Set(), out = [];
    for (const t of own) if (!seen.has(t)) { seen.add(t); out.push([t, 1]); }
    for (const t of own) for (const x0 of EXPAND[t] || []) { const x = stem(x0); if (!seen.has(x)) { seen.add(x); out.push([x, 0.45]); } }
    const t = topic(q);
    for (const x of t ? tok(t.w) : []) if (!seen.has(x)) { seen.add(x); out.push([x, TOPIC.w]); }   // the legal words for an everyday question
    return out;
  }
  const TOPIC = { w: 0.3, floor: 0.6, lift: 1.6 };
  // a model name on its own ("AR-15") asks for the passages that name it, so it brings in no topic words
  const lone = q => { const t = tok(q); return t.length === 1 && MODEL_TERMS.has(t[0]); };
  const topic = q => { const b = !lone(q) && window.LexPlain && window.PLAIN_TOPICS ? LexPlain._find(PLAIN_TOPICS, q) : null; return b && b.t; };
  const GENERIC = new Set('united states state america american people city county board commission department co inc company corp corporation ex rel parte re matter of v'.split(' '));
  const NAME_IDF = 4.5;
  const KIND_W = { c: 1.0, n: 1.15, k: 1.1, f: 0.8, o: 0.75, s: 0.95, u: 0.9, a: 0.85, r: 0.85, p: 0.75 };
  const GROUP = { c: 'cases', n: 'commentary', k: 'commentary', a: 'articles', f: 'founding', o: 'founding', s: 'statutes', u: 'statutes', r: 'commentary', p: 'splits' };
  const GROUPS = [['', 'All'], ['cases', 'Cases'], ['commentary', 'Commentary'], ['splits', 'Circuit splits'], ['articles', 'Articles'], ['founding', 'Founding'], ['statutes', 'Statutes']];
  const HOLD_RX = /\b(hold|held|holding|holdings|rule|ruled|ruling|decide|decided|decision)\b/i;
  const RECENT_RX = /\b(back|still|today|now|current(ly)?|recent(ly)?|modern|revived?|revival|good law)\b/i;
  const FOUND_RX = /\b(original|originalism|originalist|founders?|framers?|founding|ratifi\w*|federalist|madison|hamilton|1787|1791)\b/i;

  /* a widely cited case whose first party's name appears in the question as a phrase ("Citizens United ruling") */
  let LANDMARKS = null;
  function phraseCase(q) {
    if (!LANDMARKS) {
      LANDMARKS = [];
      for (const r of M.cases.values()) {
        const pc = casePc(r);
        if (pc < 0.9 && !(r[3] >= 2018 && !r[5])) continue;
        const p1 = norm(r[1].split(' v. ')[0].replace(/\s*\(\d\)$/, '')).trim();
        const w = p1.split(' ').filter(x => x && !GENERIC.has(x) && !M.stop.has(x));
        if (!w.length || p1.length < 4) continue;
        LANDMARKS.push([' ' + p1 + ' ', p1.split(' ').length, r, pc]);
      }
    }
    const nq = ' ' + norm(q).replace(/\s+/g, ' ').trim() + ' ';
    let best = null;
    for (const [ph, nw, r, pc] of LANDMARKS) {
      if (nw < 2 && !/\bv\b|\bvs\b/.test(nq) && ph.trim().length < 6) continue;   // one short word alone is too weak
      if (nq.includes(ph) && (!best || nw > best[1] || (nw === best[1] && pc > best[3]))) best = [ph, nw, r, pc];
    }
    return best && best[1] >= 2 ? { type: 'case', id: best[2][0], title: best[2][1], meta: [best[2][2], best[2][3]].filter(Boolean).join(' · '), href: '#/case/' + best[2][0], score: 75 } : null;
  }

  /* the U.S. Code section a question names ("42 U.S.C. § 1983", "section 1983", "§ 706"): its place in M.docs. Without a
     title it is the most-cited section of that number, which comes first in the index. */
  const SECTION_RX = /(?:\b(\d{1,2})\s*U\.?\s?S\.?\s?C\.?(?:\s?A\.?)?\s*(?:§+|sec(?:tion|\.)?)?|§+|\bsec(?:tion|\.))\s*(\d+[a-z]*(?:-\d+[a-z]*)?)\b/gi;
  function namedSections(q) {
    if (!M.sections) {
      M.sections = new Map();
      M.docs.forEach((d, i) => { if (d.k === 'u') { const [t, s] = d.r[0].toLowerCase().split('/'); for (const k of [t + '/' + s, s]) if (!M.sections.has(k)) M.sections.set(k, i); } });
    }
    return [...q.matchAll(SECTION_RX)].map(m => {
      const di = M.sections.get((m[1] ? m[1] + '/' : '') + m[2].toLowerCase()), sub = /^\s*\(([a-z]{1,2})\)/.exec(q.slice(m.index + m[0].length));
      return di == null ? null : { di, sub: sub && sub[1] };
    }).filter(Boolean).slice(0, 3);
  }

  /* ------------------------------------------------------------ search */
  function search(q, bestCase, sem) {
    const terms = qterms(q), shards = [...new Set(terms.map(([t]) => fnv(t) % M.R.shards))];
    return Promise.all(shards.map(shard)).then(() => {
      const N = M.R.n, sc = new Float32Array(N), hits = new Float32Array(N), touched = [];
      let nt = 0;
      const found = [];
      for (const [t, wt] of terms) {
        const arr = RSX[fnv(t) % M.R.shards][t];
        if (!arr) continue;
        nt += wt; found.push([t, wt, arr[0] / 100]);
        const idf = arr[0] / 100 * wt;
        let pid = 0;
        for (let i = 1; i < arr.length; i += 2) {
          pid += arr[i];
          if (!hits[pid]) touched.push(pid);
          sc[pid] += idf * arr[i + 1] / 14; hits[pid] += wt;
        }
      }
      nt = Math.max(1, nt);
      const hold = HOLD_RX.test(q), recent = RECENT_RX.test(q), founding = FOUND_RX.test(q);
      // a case-name boost needs a distinctive word ("Marbury", not "house" or "city")
      const own = new Set(terms.filter(x => x[1] === 1).map(x => x[0])), rare = new Set(found.filter(x => x[1] === 1 && x[2] >= NAME_IDF).map(x => x[0]));
      const byDoc = new Map();
      for (const pid of touched) {
        const s = sc[pid] * (0.4 + 0.6 * hits[pid] / nt), di = M.p2d[pid];
        let e = byDoc.get(di);
        if (!e) byDoc.set(di, e = []);
        e.push([s, pid]);
      }
      // keyword score per document; with meaning on, both parts are scaled to their best document and blended
      const base = new Map();
      let kmax = 0;
      for (const [di, lst] of byDoc) {
        lst.sort((a, b) => b[0] - a[0]);
        const v = lst[0][0] + (lst.length > 1 ? 0.25 * lst[1][0] : 0);
        base.set(di, v); if (v > kmax) kmax = v;
      }
      if (sem) {
        for (const [di, v] of base) base.set(di, v / (kmax || 1));
        for (const [di, [ss, pid]] of sem) {
          base.set(di, (base.get(di) || 0) + BETA * ss);
          if (!byDoc.has(di)) byDoc.set(di, [[0, pid]]);
          else if (!byDoc.get(di).some(x => x[1] === pid)) byDoc.get(di).push([0, pid]);
        }
      }
      // the leading decisions on the topic the question means are always in the running, in the table's order
      const tp = topic(q), lead = new Map();
      if (tp && base.size) {
        const floor = TOPIC.floor * [...base.values()].reduce((m, v) => Math.max(m, v), 0);
        tp.c.forEach((c, i) => {
          const di = M.caseDi.get(c[0]);
          if (di == null) return;
          lead.set(di, TOPIC.lift - 0.08 * i);
          base.set(di, Math.max(base.get(di) || 0, floor));
          // its own holding and summary go with it, whichever words matched
          const d = M.docs[di], lst = byDoc.get(di) || [];
          for (let p = d.p0; p < d.p0 + d.np; p++) if (/^(Holding|Summary · Oyez|Ruling)/.test(M.labels[M.L[p]]) && !lst.some(x => x[1] === p)) lst.push([1e-6, p]);
          if (!lst.length) lst.push([1e-6, d.p0]);
          byDoc.set(di, lst);
        });
      }
      // a section named in the question leads, in its own words
      const secs = namedSections(q);
      if (secs.length) {
        const top = [...base.values()].reduce((m, v) => Math.max(m, v), 0) || 1;
        secs.forEach(({ di }, i) => { base.set(di, top); lead.set(di, 3.4 - 0.2 * i); if (!byDoc.has(di)) byDoc.set(di, [[1e-6, M.docs[di].p0]]); });
      }
      const askSplit = /\b(circuits?|appeals courts?|courts of appeals)\b.*\b(split|disagree\w*|divided?|conflict\w*|differ\w*)\b|\b(circuit )?split (on|over|about|among|between)\b/i.test(q);
      const res = [];
      for (const [di, lst] of byDoc) {
        const d = M.docs[di];
        let s = base.get(di);
        s *= KIND_W[d.k] * (lead.get(di) || 1);
        if ((d.k === 'f' || d.k === 'o') && founding) s *= 1.35;
        if (d.k === 'p' && askSplit) s *= 3;
        if (d.k === 'r' && d.r[3] < THIS_YEAR - 7) s *= 0.8;   // the law in an old report may have moved on
        let c = null;
        if (d.k === 'c') {
          c = M.cases.get(d.r[0]);
          const pc = casePc(c);
          s *= 1 + 0.25 * pc;
          if (c) {
            const p1 = tok(c[1].split(' v. ')[0]).filter(w => !GENERIC.has(w));
            if (p1.length && p1.every(w => rare.has(w))) s *= 1 + 2.0 * Math.pow(pc, 4);
            const name = new Set(tok(c[1]).filter(w => !GENERIC.has(w)));
            let k = 0; for (const w of name) if (rare.has(w)) k++;
            if (k) s *= 1 + 1.2 * Math.min(1, k / Math.max(1, Math.min(name.size, 2))) * pc * pc;
            if (recent) s *= 1 + 0.35 * Math.max(0, c[3] - 1990) / 36;
          }
          if (M.R.O[d.r[0]]) s *= 0.9;
          if (bestCase && d.r[0] === bestCase) s *= 3;
        }
        // the passage to show: holdings and summaries before the bare question (by meaning: the closest passage)
        if (sem && sem.has(di) && !lst[0][0]) lst[0][0] = 1e-6;
        let show = lst[0];
        for (const x of lst) {
          const lab = M.labels[M.L[x[1]]], pref = /^The question/.test(lab) ? (hold ? 0.45 : 0.75) : /^(Holding|Ruling|Summary|Syllabus)/.test(lab) ? (hold ? 1.4 : 1.1) : 1;
          x[2] = x[0] * pref;
          if (x[2] > (show[2] || show[0])) show = x;
        }
        res.push({ s, di, d, pid: show[1], pids: lst.slice(0, lead.has(di) ? 6 : 3).map(x => x[1]), c });
      }
      res.sort((a, b) => b.s - a.s);
      // a leading case that was overruled brings the case that overruled it along, right after it
      for (let i = 0; i < Math.min(5, res.length); i++) {
        const o = res[i].d.k === 'c' && M.R.O[res[i].d.r[0]];
        if (!o || !o[0] || !M.caseDi.has(o[0])) continue;
        const di = M.caseDi.get(o[0]), at = res.findIndex(r => r.di === di);
        if (at >= 0 && at <= i + 1) continue;
        let r = at >= 0 ? res.splice(at, 1)[0] : null;
        if (!r) {
          const d = M.docs[di], ps = [];
          for (let p = d.p0; p < d.p0 + d.np; p++) ps.push(p);
          const pref = p => /^(Holding|Summary|Ruling|Syllabus)/.test(M.labels[M.L[p]]) ? 0 : 1;
          ps.sort((a, b) => pref(a) - pref(b));
          r = { di, d, pid: ps[0], pids: ps.slice(0, 3), c: M.cases.get(o[0]), via: res[i].di };
        }
        r.s = res[i].s * 0.99;
        res.splice(i + 1, 0, r);
        i++;
      }
      return { q, terms, found, res, secs, askSplit, hold, recent, founding, n: touched.length, bestCase, sem: sem || null, lead: tp && !bestCase ? tp.c.filter(c => !c[4]).map(c => M.caseDi.get(c[0])).filter(x => x != null) : [] };
    });
  }

  /* ------------------------------------------------------------ presenting a result */
  function info(r) {
    const d = r.d, k = d.k;
    if (k === 'c') {
      const c = r.c;
      return { title: c ? c[1] : d.r[0], meta: c ? [c[2], c[3]].filter(Boolean).join(' · ') : '', href: '#/case/' + d.r[0], kind: 'Case', year: c ? c[3] : 0 };
    }
    if (k === 'a') {
      const a = M.arts.get(d.r[0]) || {};
      const au = (a.a || []).slice(0, 2).join(', ') + ((a.a || []).length > 2 ? ' et al.' : '');
      return { title: a.t || d.r[0], meta: [au, a.j && core().journalName(a.j), a.y].filter(Boolean).join(' · '), href: '#/article/' + encodeURIComponent(d.r[0]), kind: 'Article', year: a.y };
    }
    if (k === 'n') { const [ps] = d.r[0].split('#'); return { title: d.r[1], meta: 'Constitution Annotated' + (d.r[2] ? ' · ' + d.r[2] : ''), href: '#/doctrine/' + ps, kind: 'Commentary' }; }
    if (k === 'k') return { title: d.r[1], meta: 'The Constitution and the Constitution Annotated', href: '#/corner/constitution?c=' + encodeURIComponent(d.r[0]), kind: 'Clause' };
    if (k === 'f') return { title: d.r[1], meta: [d.r[2], d.r[3]].filter(Boolean).join(' · '), href: '#/library/federalist/' + d.r[0], kind: 'Founding' };
    if (k === 'o') return { title: d.r[1], meta: "Originalist's Corner" + (d.r[3] ? ' · ' + d.r[3] : ''), href: '#/corner/' + d.r[0].split('|')[0], kind: 'Founding' };
    if (k === 'r') return { title: d.r[1], meta: ['Congressional Research Service', d.r[2] && core().fmtDate(d.r[2])].filter(Boolean).join(' · '), href: '#/library/crs/' + d.r[0], kind: 'Report', year: d.r[3] };
    if (k === 'p') return { title: d.r[1], meta: '', href: '#/split/' + d.r[0], kind: 'Circuit split' };
    if (k === 'u') return { title: d.r[1], meta: d.r[2] || 'United States Code', href: '#/code/' + d.r[0].split('/').map(encodeURIComponent).join('/'), kind: 'Statute' };
    if (k === 's') return { title: d.r[1], meta: 'Statute', href: '#/statutes/' + d.r[0], kind: 'Statute' };
    return { title: d.r[0], meta: '', href: '#/', kind: '' };
  }
  const isAI = lab => /AI-generated/.test(lab);
  function marker(text, terms) {   // wrap the words that match the query
    const want = new Set(terms.map(t => t[0]));
    return esc(text).replace(/\b(?:AR 15|AK 47|M 16|B 52|K 12)s?\b|[A-Za-z0-9’'\u2010-\u2013\u2212\-]+/gi, w => {
      const t = tok(w);
      if (t.length === 1 && want.has(t[0])) return '<mark>' + w + '</mark>';
      if (t.length > 1 && t.some(x => want.has(x))) {
        return w.replace(/\b[A-Za-z]{1,4}[\u2010-\u2013\u2212\-]\d+[A-Za-z]?\b/g, p => { const pt = tok(p); return pt.length === 1 && want.has(pt[0]) ? '<mark>' + p + '</mark>' : p; });
      }
      return w;
    });
  }

  /* sentences: split at . ? ! followed by a capital, but not after v. / U.S. / No. / initials and the like */
  const ABBR = /(?:\b(?:v|vs|U\.S|U\.S\.C|Mr|Mrs|Ms|No|Nos|Art|art|Cl|cl|Sec|sec|e\.g|i\.e|Inc|Co|Corp|St|Jr|Sr|Dr|Gen|Ct|Ed|ed|cf|Cf|al|Stat|Cong|Pet|Wheat|Cranch|Dall|How|Wall|Fed|Supp|ch|pp|p|id|Id|S|F|L)\.|\b[A-Z]\.)$/;
  function sentences(text) {
    const parts = String(text).replace(/\s+/g, ' ').trim().split(/(?<=[.?!][”"’)]?)\s+(?=[A-Z“"(])/);
    const out = [];
    for (const p of parts) {
      const prev = out[out.length - 1];
      if (/^(Yes|No)[.,]$/.test(prev)) out[out.length - 1] = p;   // Oyez rulings open with a bare "Yes." or "No."
      else if (prev && (ABBR.test(prev) || prev.length < 14)) out[out.length - 1] += ' ' + p; else out.push(p);
    }
    return out;
  }
  function snippet(text, terms, cap) {
    cap = cap || 300;
    const ss = sentences(text);
    if (text.length <= cap) return text;
    const want = new Set(terms.map(t => t[0]));
    let best = 0, bi = 0;
    ss.forEach((s, i) => { let k = 0; for (const t of new Set(tok(s))) if (want.has(t)) k++; if (k > best) { best = k; bi = i; } });
    let out = ss[bi], j = bi + 1;
    while (j < ss.length && out.length + ss[j].length < cap) out += ' ' + ss[j++];
    if (out.length > cap + 80) out = out.slice(0, cap).replace(/\s+\S*$/, '') + ' …';
    return (bi > 0 ? '… ' : '') + out + (j < ss.length && !/…$/.test(out) ? ' …' : '');
  }

  /* ------------------------------------------------------------ "What the sources say": quoted sentences only */
  const THIS_YEAR = new Date().getFullYear();
  function authority(lab, S, d) {
    if (d && d.k === 'r' && d.r[3] < THIS_YEAR - 5) return 0;   // an older report is listed with its date, not quoted as the answer
    if (isAI(lab)) return 0;                       // the answer quotes only human-written sources
    if (/^The question|^The facts|^Title|^Abstract/.test(lab)) return 0;   // questions aren't answers; scholars' abstracts are listed, not quoted
    if (/^Holding · supremecourt/.test(lab)) return 1.35;
    if (/^(Holding|Judgment|Key passage) · Opinion of the Court/.test(lab)) return 1.25;
    if (/^Summary · Oyez/.test(lab)) return 1.3;
    if (/^Ruling/.test(lab)) return 1.2;
    if (/^Syllabus/.test(lab)) return 1.1;
    if (/Constitution Annotated/.test(lab)) return 1.15;
    if (/^CRS report/.test(lab)) return 1.0;
    if (/^Text · (Constitution|United States Code)/.test(lab)) return 1.0;
    if (/^Headnotes/.test(lab)) return 0.6;
    if (/Federalist|Originalist/.test(lab)) return S.founding ? 0.9 : 0.35;
    if (/^Summary · Wikipedia/.test(lab)) return 0.7;
    return 0.6;
  }
  const SKIP_SENT = /\bSo in original\b|\btook no part in the\b|\bwas to consider whether\b|\b(writing for|delivered the|opinion of the court)\b.{0,60}\b(reversed|affirmed|vacated|remanded)\.?$/i;
  // who wrote, how the votes fell, what became of the judgment: true, but no answer unless the sentence also says what was decided
  const ROUTINE = /\b(?:Justice|Court|majority|plurality|dissent\w*)\b.{0,80}\b(?:wrote|delivered|authored|filed|joined|writing for|announced)\b|\b(?:judgment|decision|conviction|case) (?:is|was|of .{3,60} (?:is|was)) (?:reversed|affirmed|vacated|remanded|dismissed)\b|\b(?:reversed|affirmed|vacated|remanded) (?:and remanded )?(?:the )?(?:lower court|judgment|decision|court of appeals|case)\b|\bsent (?:it|the case) back\b|\bissue (?:raised|presented) in this case\b/i;
  const DECIDES = /\b(?:held|holds|holding|ruled|concluded|found|reasoned|explained|determined|stated|noted|because|must|may not|cannot|does not|do not|did not|violat\w+|unconstitutional|entitled|requires?|protects?|prohibits?|applies|permits?|allows?)\b/i;
  // the story of the case, as a syllabus or an opinion opens
  const FACTS = /^(?:\(?[a-z0-9]{1,2}[).] )?(?:The )?(?:Petitioners?|Respondents?|Appell\w+|Plaintiffs?|Defendants?|These (?:appeals|cases)|This (?:case|appeal|action|suit)|After|Following|On [A-Z][a-z]+ \d)\b/;
  // the question put, not its answer
  const ASKS = /\bquestions? (?:is |was |presented |petitioner |respondent |raised |here )?.{0,40}\bwhether\b|\bwe (?:must|need not) decide whether\b|\b(?:claims?|contends?|argues?|argued|contended) that\b|\bthe Court (?:will|was asked to) decide\b/i;
  // an opening that leans on a sentence the reader doesn't see
  const DANGLES = /^(?:As such|They|It|This|These|Those|Such|Thus|Moreover|Furthermore|Further|However|Second|Third|Finally|Nor|Rather|But|And|Also|Accordingly|Nevertheless|In that vein|In another case|For (?:example|instance)|By comparison|With respect to the (?:former|latter)|Under th(?:at|is|ese))\b/;
  // headnotes scanned from old volumes can hold stray marks; a passage with them is listed but not quoted as the answer
  const garbled = s => /\b\d{5,} ?-\d\d ?-\d/.test(s) || /[a-z]['’](?!(?:s|t|re|ve|ll|d|m)\b)[A-Za-z]{2}|['’] ?\. ?-|,,|[a-z]-[a-z]+ ['’]|\s-\.|[a-z][A-Z][a-z]+ [a-z]+ [A-Z]?[a-z]*’ \./.test(s) && !/\b[DO]['’][A-Z]/.test(s);
  const okSentence = (s, max = 700) => !(garbled(s) || s.length < 40 || s.length > max || /\?$/.test(s) || SKIP_SENT.test(s) || (ROUTINE.test(s) && !DECIDES.test(s)));
  // the passages of the sections a question names, and the one of each to show: the subsection asked for, else the opening
  const sectionPids = S => S.secs.flatMap(({ di }) => { const d = M.docs[di]; return Array.from({ length: d.np }, (x, i) => d.p0 + i); });
  function sectionWords(S, T) {
    for (const { di, sub } of S.secs) {
      const r = S.res.find(x => x.di === di), d = M.docs[di];
      if (!r) continue;
      let at = d.p0;
      if (sub) for (let p = d.p0; p < d.p0 + d.np; p++) if ((T[p] || '').startsWith('(' + sub + ') ')) { at = p; break; }
      r.pid = at; r.pids = at + 1 < d.p0 + d.np ? [at, at + 1] : [at];
    }
    return T;
  }
  function answer(S, top, T) {
    const want = new Map(S.found.map(([t, w, idf]) => [t, w * idf]));
    const totalW = [...want.values()].reduce((a, b) => a + b, 0) || 1;
    const own = new Set(S.terms.filter(x => x[1] === 1).map(x => x[0]));
    // when the question names a case, other sources are quoted only where they name it too
    const bc = S.bestCase && M.cases.get(S.bestCase), phrase = bc ? bc[1].split(' v. ')[0].toLowerCase().replace(/\s*\(\d\)$/, '') : '';
    const cands = [], lead = new Set(S.lead || []);
    const asksOf = title => { const a = title.split(' v. ')[0].split(/[ ,]+/); return a.some((w, i) => w.length > 3 && !GENERIC.has(norm(w)) && (a.length < 3 || i === 0) && new RegExp('\\b' + w.replace(/[^\w]/g, '.') + '\\b', 'i').test(S.q)); };
    top.forEach((r, rank) => {
      // the federal law card quotes the provision that answers; a stray clause of the Code beside it only distracts
      if (r.d.k === 'u' && S.law && !S.secs.length) return;
      // a case's parties say nothing about its subject ("State Board of Medical Examiners"), so they count only when the question
      // names a case: "What did Marbury hold?"
      // a sentence about the top document (or the case the query names, or the case that overruled it) need not repeat its name
      const tw = (rank === 0 && (r.d.k !== 'c' || S.bestCase || asksOf(info(r).title))) || r.via != null || (S.bestCase && r.d.r[0] === S.bestCase) ? new Set(tok(info(r).title)) : new Set();
      for (const pid of r.pids) {
        const lab = M.labels[M.L[pid]], au = authority(lab, S, r.d);
        if (!au || !T[pid]) continue;
        for (const s of sentences(T[pid])) {
          if (!okSentence(s, r.d.k === 'u' ? 1100 : 700)) continue;   // a section's one sentence can run long
          const ws = new Set(tok(s));
          let w = 0, ownHit = false;
          for (const [t, v] of want) if (ws.has(t) || tw.has(t)) { w += v; if (own.has(t)) ownHit = true; }
          // with meaning on, the holding or summary of a document that is close in meaning may answer in other words
          const sd = S.sem && S.sem.has(r.di) ? S.sem.get(r.di)[0] : 0;
          const semOK = sd >= 0.5 && /^(Holding|Summary|Ruling|Syllabus)|Constitution Annotated/.test(lab);
          if (!ownHit && !semOK) continue;
          if (phrase && r.d.r[0] !== S.bestCase && !(info(r).title + ' ' + s).toLowerCase().includes(phrase)) continue;
          const cov = semOK ? Math.max(w / totalW, 0.45 + 0.3 * sd) : w / totalW;
          let score = Math.pow(cov, 1.4) * au * (1 + 0.5 * sd) / (1 + rank * 0.12);
          if (r.d.k === 'c' && /\b(held|holds|hold that|concluded|ruled|decided)\b/i.test(s)) score *= S.hold ? 1.5 : 1.2;
          if (S.recent && r.c && r.c[3] >= 2015) score *= 1.5;   // "is it back / still good law": the latest word counts most
          if (s.length > 400) score *= 0.85;
          if (DANGLES.test(s)) score *= 0.7;
          if (r.d.k === 'c' && ((FACTS.test(s) && !/\bheld\b/i.test(s)) || (ASKS.test(s) && !/\bheld that\b/i.test(s)))) score *= 0.5;
          if (lead.size && !lead.has(r.di)) score *= 0.75;            // on a known topic its own cases speak before others
          cands.push({ s, score, cov, said: w / totalW, own: [...own].filter(t => ws.has(t)).length, sd, r, rank, lab, ws });
        }
      }
    });
    cands.sort((a, b) => b.score - a.score);
    const pick = [], perDoc = new Map();
    // an everyday question on a known topic: the controlling decision speaks first, in the words of its holding or summary
    // ("What is the dormant commerce clause?" wants the explanation, so there the ordinary order stands)
    // a section named in the question is quoted first: its opening words, or the subsection asked for
    for (const { di, sub } of S.secs) {
      const r = top.find(x => x.di === di), text = r && T[r.pid];
      if (!text) continue;
      const s = text.length <= 1000 ? text : text.slice(0, 900).replace(/[^—;.]*$/, '') || text.slice(0, 900).replace(/\s+\S*$/, '');
      pick.push({ s: s === text ? s : s + ' …', score: (cands[0] || { score: 1 }).score, cov: 1, r, rank: 0, lab: M.labels[M.L[r.pid]], ws: new Set(tok(s)), sub });
      perDoc.set(di, 2);
      break;
    }
    const leads = [];
    for (const di of S.secs.length || /^\s*(what('s| is| are| was| were| does)|define|explain|describe|how do(es)?)\b/i.test(S.q) ? [] : S.lead || []) {
      const r = top.find(x => x.di === di);
      if (!r) continue;
      let b = null;
      for (const pid of r.pids) {
        const lab = M.labels[M.L[pid]], au = authority(lab, S);
        if (au < (leads.length ? 1.2 : 1.1) || !T[pid]) continue;
        for (const s of sentences(T[pid])) {
          if (!okSentence(s)) continue;
          const ws = new Set(tok(s));
          let w = 0;
          for (const [t, v] of want) if (ws.has(t)) w += v;
          if (!w && !(leads.length ? /^(Holding|Summary)/ : /^(Holding|Summary|Ruling)/).test(lab)) continue;   // a case speaks to the question's own words or by its holding
          const score = au * (FACTS.test(s) || (ASKS.test(s) && !/\bheld that\b/i.test(s)) ? 0.4 : 1) * (/^Ruling/.test(lab) ? 0.6 : /^(Key|Syll)/.test(lab) ? (DECIDES.test(s) ? 0.6 : 0.4) : 1) * (DANGLES.test(s) ? 0.6 : 1) * (0.2 + w / totalW) * (/\b(held|holds|hold that|violates?|requires?|may|cannot|unconstitutional)\b/i.test(s) ? 1.2 : 1);
          if (!b || score > b.score) b = { s, score, cov: 1, r, rank: 0, lab, ws, w: w / totalW };
        }
      }
      if (b) leads.push(b);
    }
    // the leading case, then two others on the topic: those that say most about the question, else the next in the topic's order by their holdings
    const rest = leads.slice(1), near = rest.filter(x => x.w >= 0.3).sort((x, y) => y.w - x.w);
    for (const b of leads.slice(0, 1).concat(near, rest.filter(x => !near.includes(x) && /^(Holding|Summary)/.test(x.lab))).slice(0, 3)) {
      b.score = cands[0] ? cands[0].score : 1; pick.push(b); perDoc.set(b.r.di, 1);
    }
    for (const c of cands) {
      if (pick.length >= 5) break;
      // beside a leading case or the federal law card, another source is quoted only when it uses most of the question's words itself,
      // or some of them and is close to it in meaning
      if (c.cov < 0.45 || ((leads.length || (S.law && !S.secs.length)) && !lead.has(c.r.di) && c.said < 0.6 && !(c.sd >= 0.62 && c.own >= 2 && c.said >= 0.35)) || (pick.length && c.score < pick[0].score * 0.35)) continue;
      if ((perDoc.get(c.r.di) || 0) >= 2) continue;
      if (pick.some(p => { let k = 0; for (const w of c.ws) if (p.ws.has(w)) k++; return k / Math.max(1, Math.min(c.ws.size, p.ws.size)) > 0.7; })) continue;
      perDoc.set(c.r.di, (perDoc.get(c.r.di) || 0) + 1);
      pick.push(c);
    }
    return pick;
  }

  /* a sentence from a book or an annotation may rest on a case that has since been overruled: name it */
  let OVER = null;
  function overNames(s) {
    if (!OVER) {
      OVER = [];
      for (const id of Object.keys(M.R.O)) {
        const c = M.cases.get(id); if (!c) continue;
        const [a, b] = c[1].replace(/\s*\(\d\)$/, '').split(' v. ');
        if (!b) continue;
        const words = norm(a).split(' ').filter(w => w && !GENERIC.has(w) && !M.stop.has(w));
        const rx = x => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/['’]/g, '[\'’]');
        // the first party alone only when it is distinctive ("Humphrey’s Executor", "Chevron"); otherwise "Roe v."
        const alone = words.length && a.length >= 7 && a.split(' ').length <= 3 && !/^(state|city|county|board|national|united)\b/i.test(a);
        const first = a.split(/[ ,]/)[0];
        OVER.push([new RegExp(alone ? '\\b' + rx(a.replace(/,.*$| U\. ?S\. ?A\..*$/, '')) + '\\b' : '\\b' + rx(first) + '\\b[^.;]{0,40}\\bv\\.\\s+' + rx(b.split(/[ ,]/)[0]), ''), id, c[1]]);
      }
    }
    return OVER.filter(x => x[0].test(s)).slice(0, 2);
  }

  /* ------------------------------------------------------------ the page */
  const EXAMPLES = ['Is the nondelegation doctrine back?', 'What did Marbury hold?', 'originalism and the Second Amendment', 'Can the president fire agency heads?',
    'Can police search my phone without a warrant?', 'Is Chevron still good law?', 'When can the government take private property?'];
  let viewTok = 0, last = null;
  // A reader link can be opened before the second (semantic) results arrive.
  window.addEventListener('hashchange', () => {
    if (location.hash.split('?')[0] !== '#/ask') viewTok++;
  });
  /* "match by meaning": on by default on wide screens, off on phones and data-saver; the choice is remembered */
  const MKEY = 'lc-ask-meaning';
  function meaningOn() {
    try { const v = localStorage.getItem(MKEY); if (v === '1' || v === '0') return v === '1'; } catch (e) { /* storage blocked */ }
    const c = navigator.connection;
    return innerWidth >= 900 && !(c && c.saveData);
  }
  function modeSwitch() {
    const on = meaningOn();
    return `<div class="ra-mode"><div class="seg" role="group" aria-label="How to match"><button type="button" data-mode="0" class="${on ? '' : 'on'}" aria-pressed="${!on}">Words</button><button type="button" data-mode="1" class="${on ? 'on' : ''}" aria-pressed="${on}">Words + meaning</button></div>
      <span class="ra-mode-note" id="ra-mode-note">${on ? (EMB ? 'Matching by meaning too' : 'First use downloads the meaning model (about 50 MB, once)') : 'Matching your words'}</span></div>`;
  }
  function head(q) {
    return `<div class="page-head ra-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Research assistant</span></div>
      <h1>Research assistant</h1>
      <p class="ra-sub">Ask a question about constitutional law. The answer is built only from this site's sources (Supreme Court summaries, the <i>Constitution Annotated</i>, law review abstracts, CRS reports, circuit splits, founding-era texts), quoted and linked. It does not chat or write text of its own. Not legal advice.</p>
      <form class="ra-form" id="ra-form" role="search"><input class="input" id="ra-q" type="search" value="${esc(q)}" placeholder="e.g. Can the president fire agency heads?" aria-label="Your question" autocomplete="off" enterkeyhint="search"><button class="btn btn-primary" type="submit">Ask</button></form>${modeSwitch()}</div>`;
  }
  function bind() {
    const f = $('ra-form');
    if (f) f.addEventListener('submit', e => { e.preventDefault(); const v = $('ra-q').value.trim(); if (v) location.hash = '#/ask?q=' + encodeURIComponent(v); });
    document.querySelectorAll('.ra-mode [data-mode]').forEach(b => b.addEventListener('click', () => {
      try { localStorage.setItem(MKEY, b.dataset.mode); } catch (e) { /* storage blocked */ }
      last = null;
      view(new URLSearchParams((location.hash.split('?')[1]) || ''));
    }));
  }
  function view(params) {
    const C = core(), app = C ? C.app : $('app');
    const q = (params.get('q') || '').trim(), g = params.get('k') || '';
    const tok0 = ++viewTok;
    document.title = (q ? q + ' · ' : '') + 'Research assistant · Lex Constitutio';
    if (!q) {
      app.innerHTML = head('') + `<div class="ra-wrap"><p class="ra-try">Try:</p><div class="ra-examples">${EXAMPLES.map(e => `<a class="chip" href="#/ask?q=${encodeURIComponent(e)}">${esc(e)}</a>`).join('')}</div>${how(null)}</div>`;
      bind(); return;   // Build the source lookup on the first question.
    }
    const useSem = meaningOn();
    if (last && last.S.q === q && last.semWanted === useSem && (last.S.sem || !useSem || last.semFailed)) { render(app, last, g); return; }
    app.innerHTML = head(q) + `<div class="ra-wrap"><p class="ra-status" role="status">Searching the site's sources…</p></div>`;
    bind();
    const t0 = performance.now();
    ready().then(() => {
      // LexSmart.search answers with a promise (its index loads in pieces on demand)
      const smart = window.LexSmart ? Promise.resolve().then(() => LexSmart.search(q, { noArticles: true })).then(R => (R && R.best) || null).catch(() => null) : Promise.resolve(null);
      return smart.then(b => {
        const best = b && b.score >= 70 ? b : phraseCase(q);
        return search(q, best && best.type === 'case' ? best.id : null).then(S => Promise.resolve(lone(q) || !window.LexPlain ? null : window.LexSmart.cited(q).then(c => c || window.LexPlain.law(q))).then(law => { S.law = law; return { S, best }; }));
      });
    }).then(({ S, best }) => {
      if (tok0 !== viewTok) return;
      S.ms = Math.round(performance.now() - t0);
      const top = S.res.slice(0, 12);
      const need = [...new Set(S.res.slice(0, 20).map(r => r.pid).concat(...top.map(r => r.pids), sectionPids(S)))];
      return texts(need).then(T => {
        if (tok0 !== viewTok) return;
        S.msAll = Math.round(performance.now() - t0);
        last = { S, best, T, ans: answer(S, top, sectionWords(S, T)), semWanted: useSem, pendingSem: useSem };
        render(app, last, g);
        window.scrollTo(0, 0);
        if (useSem) return refine(q, best, T, g, tok0);
      });
    }).catch(e => {
      if (tok0 !== viewTok) return;
      app.innerHTML = head(q) + `<div class="ra-wrap"><div class="empty"><h3>The research index could not load</h3><p>${esc(e.message)}. Try again, or use the <a href="#/search?q=${encodeURIComponent(q)}">site search</a>.</p></div></div>`;
      bind();
    });
  }
  let pointsQ = null, pointsP = null;
  /* A question about one state's law ("Does Texas allow warrantless blood draws?") also gets that state's own decisions on it, from the full text
     of the state opinions (LexText.state). stateOf(q) -> the state's name, or '' when it stands in a case name ("Chisholm v. Georgia"). */
  const STATES = 'West Virginia|North Carolina|South Carolina|North Dakota|South Dakota|New Hampshire|New Jersey|New Mexico|New York|Rhode Island|District of Columbia|Alabama|Alaska|Arizona|Arkansas|California|Colorado|Connecticut|Delaware|Florida|Georgia|Hawaii|Idaho|Illinois|Indiana|Iowa|Kansas|Kentucky|Louisiana|Maine|Maryland|Massachusetts|Michigan|Minnesota|Mississippi|Missouri|Montana|Nebraska|Nevada|Ohio|Oklahoma|Oregon|Pennsylvania|Tennessee|Texas|Utah|Vermont|Virginia|Washington|Wisconsin|Wyoming';
  const NOT_STATE = /\bv(?:s)?\.? |\b(?:new york times|virginia (?:plan|resolutions?|declaration)|kentucky resolutions?|(?:george|president|bushrod|justice|booker) washington|washington(?:'s| administration| post)|missouri compromise|kansas[- ]nebraska|new jersey plan)\b/i;
  function stateOf(q) {
    if (NOT_STATE.test(q)) return '';
    const m = [...new Set([...q.matchAll(new RegExp('\\b(' + STATES + ')(?:n|an|ian)?\\b', 'gi'))].map(x => x[1].toLowerCase()))];
    return m.length === 1 ? STATES.split('|').find(x => x.toLowerCase() === m[0]) : '';
  }
  const stateWords = (q, st) => q.replace(new RegExp('\\b' + st + "(?:n|an|ian)?(?:['’]s)?\\b", 'gi'), ' ').replace(/[^\w\s'’-]/g, ' ').split(/\s+/)
    .filter(w => w && !QSTOP.has(stem(w.toLowerCase())) && !QSTOP.has(w.toLowerCase())).join(' ');
  let statesQ = '', statesP = null;
  function statesFor(q) {
    const st = stateOf(q);
    if (!st) return Promise.resolve('');
    if (q === statesQ) return statesP;
    statesQ = q;
    const words = stateWords(q, st);
    const cons = !words ? '' : window.LexCore.loadScriptOnce('app-const-search.js').then(() => window.LexConst.inState(st, words)).catch(() => '');
    return statesP = Promise.all([cons, !words ? Promise.resolve('') : window.LexCore.loadScriptOnce('app-state-survey.js').then(() => window.LexSurvey.inState(st, words)).then(({ list, typed }) => {
      if (!list.length) return '';
      return `<section class="ra-states" aria-label="State court decisions"><h2>${esc(st)} decisions</h2><ol class="ra-list">${list.map(x => `<li class="ra-item"><div class="ra-body">
        <h3><a href="${esc(x.href)}">${esc(x.title)}</a></h3><div class="ra-k"><span>${esc(x.meta)}</span></div><p class="ra-snip">${x.snip}</p></div></li>`).join('')}</ol>
        <p><a class="link-arrow" href="${esc(window.LexCore.hashFor('search', { type: 'stateop', q: typed, st }))}">Search the text of ${esc(st)} decisions →</a> <a class="link-arrow" href="${esc(window.LexCore.hashFor('search', { type: 'stateop', by: 'state', q: words }))}">Compare every state →</a></p></section>`;
    }).catch(() => '')]).then(x => x.join(''));
  }
  const citedFor = q => {
    if (q !== pointsQ) { pointsQ = q; pointsP = Promise.all([lone(q) || !window.LexPlain ? '' : window.LexPlain.issueBox(q), window.LexCore.loadScriptOnce('app-defined.js').then(() => window.LexDefined.box(q)).catch(() => ''), window.LexCore.loadScriptOnce('app-authority.js').then(() => window.LexAuthority.box(q, { loose: !lone(q) && !topic(q) })).catch(() => '')]).then(x => x.filter(Boolean).join('')); }
    return pointsP;
  };
  /* second stage: blend in meaning, then redraw (the words-only results stay up meanwhile) */
  function refine(q, best, T, g, tok0) {
    const t1 = performance.now();
    return semantic(q).then(sem => {
      if (tok0 !== viewTok) return;
      return search(q, best && best.type === 'case' ? best.id : null, sem.docs).then(S => {
        S.msSem = Math.round(performance.now() - t1);
        const top = S.res.slice(0, 12);
        const need = [...new Set(S.res.slice(0, 20).map(r => r.pid).concat(...top.map(r => r.pids), sectionPids(S)))].filter(p => T[p] == null);
        return texts(need).then(X => {
          Object.assign(T, X);
          if (tok0 !== viewTok) return;
          S.msSemAll = Math.round(performance.now() - t1);
          S.law = last ? last.S.law : null;
          S.msAll = last ? last.S.msAll : 0; S.ms = last ? last.S.ms : 0;
          last = { S, best, T, ans: answer(S, top, sectionWords(S, T)), semWanted: true };
          const y = window.scrollY;
          render(app0(), last, g);
          window.scrollTo(0, y);
        });
      });
    }).catch(e => {
      if (tok0 !== viewTok || !last) return;
      last.semFailed = true; last.pendingSem = false; last.semError = e.message || String(e);
      render(app0(), last, g);
    });
  }
  const app0 = () => (core() ? core().app : $('app'));

  function how(S) {
    const n = window.RS_META ? fmt(RS_META.n) : 'about 67,000';
    return `<details class="ra-how"><summary>How this works</summary>
      <p>Your question is matched, word by word, against ${n} passages from the site's own sources. Lay words are also tried as the terms the sources use (for example "fire" as "removal"). With <b>Words + meaning</b>, a small language model running in your browser (bge-small-en-v1.5, BAAI, MIT licence; run with Transformers.js) also compares what your question means with what each passage means, so a question worded differently from the sources still finds them; it only ranks and picks, it writes nothing. Results are ranked by how well they match, with a lift for widely cited cases and, for questions about whether a doctrine is "still" alive, for recent ones.</p>
      <p>"What the sources say" quotes sentences word for word from the best results and numbers each one to its source; it never rewrites or adds anything. Questions, scholars' abstracts and AI-written text are listed but never quoted there. Cases later overruled or repudiated are flagged (from the site's <a href="#/overruled">overruled precedents</a> list).</p>
      <p>Sources: case summaries credit supremecourt.gov, Oyez (CC BY-NC) or the U.S. Reports syllabus and headnotes as the case pages do; the <i>Constitution Annotated</i> (Congressional Research Service, public domain); article abstracts from their journals; <i>The Federalist</i> and the Originalist's Corner texts; statute summaries from Wikipedia (CC BY-SA). Passages marked AI-generated were written by a model and may contain errors.</p>
      <p>Case summaries often use their own wording. A highlighted passage link means the quoted words match one place in the opinion body, ignoring spacing. “From the opinion” shows the verified words quoted within a summary or a separate excerpt from <a href="#/rights">Your rights</a>. Page links appear when the printed markers identify the start page.</p>
      <p>Everything runs in your browser: nothing you type is sent anywhere or stored.${S ? ` This search looked at ${fmt(S.n)} word-matching passages in ${S.ms} ms (${S.msAll} ms with the text)${S.sem ? `; matching by meaning took ${fmt(S.msSemAll)} ms more` : ''}.` : ''} Index built ${window.RS_META ? esc(RS_META.built) : ''}.</p></details>`;
  }
  function overNote(d) {
    const o = M.R.O[d.r[0]];
    if (!o) return '';
    return `<span class="ra-over" title="From the site's overruled precedents list">${esc(o[4] || 'Overruled')}${o[1] ? ` by ${o[0] ? `<a href="#/case/${esc(o[0])}">${esc(o[1])}</a>` : esc(o[1])}${o[3] ? ' (' + o[3] + ')' : ''}` : ''}</span>`;
  }

  // Only the displayed case quotations need opinion data. Never treat a summary as the Court's own words.
  function checkPassages(app, ans, S) {
    const reader = window.LC_OPINION, ctx = core();
    if (!reader || !reader.verify || !ctx) return;
    const seen = new Set();
    const links = v => `<a href="${esc(v.href)}">Read highlighted passage</a> · ${esc(v.label)}${v.author ? ', ' + esc(v.author) : ''}${v.cite ? ' · ' + esc(v.cite) : ''}` +
      (v.pg ? ` · <a href="${esc(v.pageHref)}">p. ${esc(v.pg)}</a>` : '');
    app.querySelectorAll('[data-ra-check]').forEach(async el => {
      const a = ans[+el.dataset.raCheck], id = a.r.d.r[0];
      const first = !seen.has(id);
      seen.add(id);
      try {
        const result = await reader.verify(id, a.s, ctx);
        if (!el.isConnected) return;
        // a summary in its own words is not an error: show a link only when the sentence is the opinion's own
        el.innerHTML = result.error ? '' : links(result) + ' · ' + esc(result.src);
        if (!result.error || !window.OPINIONS?.[id]) return;
        const excerpt = (text, v) => el.closest('li').insertAdjacentHTML('beforeend',
          `<span class="ra-cite"><b>From the opinion</b></span><q>${marker(text, S.terms)}</q><span class="ra-cite">${links(v)} · ${esc(v.src)}</span>`);
        // A source may quote just a clause. Verify only explicit, contiguous quotations.
        for (const m of a.s.matchAll(/“[^”]{24,}”|"[^"]{24,}"/g)) {
          const text = m[0].slice(1, -1);
          const v = await reader.verify(id, text, ctx);
          if (!el.isConnected) return;
          if (!v.error) return excerpt(text, v);
        }
        if (!first) return;
        // Existing curated quotations are independent evidence, never a replacement for an unmatched sentence.
        const rights = await ctx.loadData('rights', 'RIGHTS');
        const cases = rights.groups.flatMap(g => g.qs).flatMap(q => q.cases);
        const quotes = cases.filter(c => c.id === id && c.op_id === id).flatMap(c => c.quotes);
        const terms = new Set(S.terms.filter(t => t[1] === 1).map(t => t[0]));
        const score = x => [...new Set(tok(x.q))].filter(t => terms.has(t)).length;
        const x = quotes.sort((a, b) => score(b) - score(a))[0];
        const named = S.bestCase === id || norm(S.q).includes(norm(info(a.r).title));
        if (!x || (!score(x) && !named) || !el.isConnected) return;
        const v = await reader.verify(id, x.q, ctx);
        if (!el.isConnected || v.error) return;
        excerpt(x.q, v);
      } catch (e) {
        /* no link when the opinion text can't be loaded */
      }
    });
  }

  function render(app, st, g) {
    const { S, best, T, ans } = st;
    const num = new Map(S.res.map((r, i) => [r.di, i + 1]));
    const counts = { '': S.res.length };
    for (const r of S.res) { const k = GROUP[r.d.k]; counts[k] = (counts[k] || 0) + 1; }
    const list = g ? S.res.filter(r => GROUP[r.d.k] === g) : S.res;
    const limit = +(st.limit && st.limitG === g ? st.limit : 20);
    const missing = list.slice(0, limit).map(r => r.pid).filter(p => T[p] == null);
    if (missing.length && !st.fetching) {   // a filter shows results whose text isn't loaded yet
      st.fetching = true;
      texts(missing).then(X => { Object.assign(T, X); st.fetching = false; if (last === st) render(app, st, g); }).catch(() => { st.fetching = false; });
    }
    const qs = encodeURIComponent(S.q);
    const seg = `<div class="seg ra-seg" role="tablist" aria-label="Kind of source">${GROUPS.filter(([k]) => !k || counts[k]).map(([k, lab]) =>
      `<a role="tab" class="${g === k ? 'on' : ''}" aria-selected="${g === k}" href="#/ask?q=${qs}${k ? '&k=' + k : ''}">${lab} <small>${fmt(counts[k] || 0)}</small></a>`).join('')}</div>`;
    let bestHtml = '';
    if (best && !g) {
      bestHtml = `<p class="ra-best">Looks like you mean <a href="${esc(best.href)}"><b>${esc(best.title)}</b></a>${best.meta ? ` <small>${esc(best.meta)}</small>` : ''} · <a href="#/search?q=${qs}">all site results</a></p>`;
    }
    let ansHtml = '';
    const semNote = st.pendingSem ? `<p class="ra-semnote" role="status"><span class="spinner sm"></span>${EMB ? 'Matching by meaning…' : 'Loading the meaning model (about 50 MB, once; then cached)…'} Word matches shown meanwhile.</p>`
      : st.semFailed ? `<p class="ra-semnote warn">Matching by meaning isn't available here (${esc(st.semError || 'the model did not load')}); showing word matches.</p>` : '';
    if (!g) {
      if (ans.length) {
        const flagged = [...new Set(ans.map(a => a.r.d).filter(d => d.k === 'c' && M.R.O[d.r[0]]))];
        ansHtml = `<section class="ra-answer" aria-label="What the sources say"><h2>What the sources say</h2>
          ${flagged.map(d => `<p class="ra-flag">⚠ ${esc(info({ d, c: M.cases.get(d.r[0]) }).title)}: ${overNote(d)}</p>`).join('')}
          <ol class="ra-quotes">${ans.map((a, i) => {
            const I = info(a.r), n = num.get(a.r.di);
            const check = a.r.d.k === 'c' ? `<span class="ra-cite" data-ra-check="${i}"></span>` : '';
            return `<li><q>${marker(a.s, S.terms)}</q> <span class="ra-cite"><a href="#ra-r${n}" data-jump="${n}">[${n}]</a> <a href="${esc(I.href)}">${esc(I.title)}</a>${I.year && (a.r.d.k === 'c' || a.r.d.k === 'r') ? ' (' + esc(I.year) + ')' : ''} · ${esc(a.lab)}</span>${check}${a.r.d.k === 'c' ? '' : overNames(a.s).map(o => `<p class="ra-flag sm">⚠ ${esc(o[2])}: ${overNote({ r: [o[1]] })}</p>`).join('')}</li>`;
          }).join('')}</ol>
          <p class="ra-fine">Quoted word for word from the numbered sources below and picked by matching your words; read them in context before relying on them. Not legal advice.</p></section>`;
      } else if (S.askSplit && S.res.length && S.res[0].d.k === 'p') {
        const I = info(S.res[0]);
        ansHtml = `<section class="ra-answer"><h2>What the sources say</h2><p>The closest circuit split on the site: ${esc(I.title)}</p><p>${esc(T[S.res[0].pid] || '')}</p><p><a class="btn btn-ghost btn-sm" href="${esc(I.href)}">Open the split</a></p>
          <p class="ra-fine"><span class="ra-ai">AI-generated</span> The question and sides were written by a language model from the opinions. The split’s page quotes them.</p></section>`;
      } else if (S.res.length) {
        ansHtml = S.law ? '' : `<section class="ra-answer ra-none"><h2>What the sources say</h2><p>None of the site's sources answers this directly. The closest passages are below; try other words, or a case or clause name.</p></section>`;
      }
    }
    const items = list.slice(0, limit).map(r => {
      const I = info(r), n = num.get(r.di), lab = M.labels[M.L[r.pid]], t = T[r.pid];
      const ai = isAI(lab);
      return `<li class="ra-item" id="ra-r${n}"><span class="ra-n">${n}</span><div class="ra-body">
        <div class="ra-k"><span class="ra-kind">${esc(I.kind)}</span>${I.meta ? `<span>${esc(I.meta)}</span>` : ''}</div>
        <h3><a href="${esc(I.href)}">${esc(I.title)}</a></h3>
        ${r.d.k === 'c' && M.R.O[r.d.r[0]] ? `<p class="ra-flag sm">⚠ ${overNote(r.d)}</p>` : ''}
        ${t != null ? `<p class="ra-snip">${marker(snippet(t, S.terms), S.terms)}</p>` : ''}
        <div class="ra-src">${ai ? `<span class="ra-ai" title="Written by an AI model from the source; may contain errors">${r.d.k === 'a' ? 'AI-generated summary' : 'AI-generated'}</span>` : ''}${esc(r.d.k === 'a' && ai ? '' : lab.replace(/ · AI-generated.*$/, '').replace(/^Abstract$/, 'Abstract (from the journal)'))}</div>
      </div></li>`;
    }).join('');
    // the same question, one decision for each court (app-state-survey.js)
    const every = lone(S.q) ? '' : `<p class="ra-every">Compare how the courts answer it: <a href="${esc(window.LexCore.hashFor('search', { type: 'mention', by: 'circuit', q: S.q }))}">circuit by circuit</a> · <a href="${esc(window.LexCore.hashFor('search', { type: 'stateop', by: 'state', q: S.q }))}">state by state</a></p>`;
    const more = list.length > limit ? `<button class="btn btn-ghost btn-sm ra-more" id="ra-more">Show more (${fmt(list.length - limit)} left)</button>` : '';
    app.innerHTML = head(S.q) + `<div class="ra-wrap">${semNote}${bestHtml}<div id="ra-law" hidden></div>${ansHtml}<div id="ra-points" hidden></div><div id="ra-states" hidden></div>
      ${every}<div class="ra-lh"><h2>Sources</h2>${seg}</div>
      ${list.length ? `<ol class="ra-list">${items}</ol>${more}` : `<div class="empty"><h3>Nothing found</h3><p>No passage in the site's sources matches these words. Try fewer or different words, or the <a href="#/search?q=${qs}">site search</a> for names, authors and citations.</p></div>`}
      ${how(S)}</div>`;
    bind();
    if (!g && ans.length) checkPassages(app, ans, S);
    // the cases later courts cite for the point, when the question states one (app-authority.js); one look-up a question
    // the federal law a question asks about: first when it asks for a law or no topic answers it, after the answer otherwise
    if (!g && !lone(S.q) && window.LexPlain) window.LexSmart.cited(S.q).then(c => c || window.LexPlain.law(S.q)).then(t => { const el = $('ra-law'); if (!t || !el || st !== last) return; if (t.kicker) { el.innerHTML = window.LexCiteJump.card(t); el.hidden = false; return; } if (topic(S.q) && !window.LexPlain.asksLaw(S.q)) $('ra-points').before(el); el.innerHTML = window.LexPlain.lawCard(t); el.hidden = false; });
    if (!g) citedFor(S.q).then(h => { const el = $('ra-points'); if (h && el && st === last) { el.innerHTML = h; el.hidden = false; } });
    if (!g) statesFor(S.q).then(h => { const el = $('ra-states'); if (h && el && st === last) { el.innerHTML = h; el.hidden = false; } });
    const mb = $('ra-more');
    if (mb) mb.addEventListener('click', () => {
      const nl = limit + 20, need = list.slice(limit, nl).map(r => r.pid).filter(p => T[p] == null);
      const y = window.scrollY;
      (need.length ? texts(need) : Promise.resolve({})).then(X => { Object.assign(T, X); st.limit = nl; st.limitG = g; render(app, st, g); window.scrollTo(0, y); });
    });
    app.querySelectorAll('[data-jump]').forEach(a => a.addEventListener('click', e => {
      e.preventDefault();
      const el = $('ra-r' + a.dataset.jump);
      if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('ra-hit'); setTimeout(() => el.classList.remove('ra-hit'), 1600); }
    }));
  }

  /* a question typed into the site search gets a pointer here (app-search.js calls this) */
  const QUESTION_RX = /^(what|whats|how|why|when|who|whom|which|is|are|was|were|does|do|did|can|could|should|may|must|has|have|will|would)\b|\?\s*$/i;
  function searchBanner(q) {
    if (!q) return '';
    const isQ = QUESTION_RX.test(q.trim()) || q.trim().split(/\s+/).length >= 5;
    return `<p class="ra-banner${isQ ? ' strong' : ''}"><a href="#/ask?q=${encodeURIComponent(q)}">${isQ ? 'This looks like a question: ask the research assistant →' : 'Ask the research assistant instead →'}</a> <small>Quoted answers from the site's sources</small></p>`;
  }

  // _search and _texts also serve the article writer's research pane (app-writer.js)
  window.LexAsk = { view, searchBanner, _stateOf: stateOf, _stateWords: stateWords, _search: q => ready().then(() => search(q)),
    _find: (q, meaning) => ready().then(() => meaning ? semantic(q).then(s => search(q, null, s.docs)) : search(q)), _texts: pids => ready().then(() => texts(pids)) };
})();
