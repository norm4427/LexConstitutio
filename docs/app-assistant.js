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
  const V = window.LC_VER || '';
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
      const s = document.createElement('script'); s.src = src + '?v=' + V; s.async = true;
      s.onload = () => res(); s.onerror = () => { delete pending[src]; rej(new Error("Couldn't load " + src)); };
      document.body.appendChild(s);
    });
    return pending[src];
  }
  let M = null;   // the prepared index
  function ready() {
    if (M) return Promise.resolve(M);
    const ci = window.CASE_INDEX ? Promise.resolve() : (window.LexSmart ? LexSmart.ensureCases() : loadScript('data/caseindex.js'));
    return Promise.all([loadScript('data/rs/meta.js'), ci]).then(() => {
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
      const arts = new Map();
      for (const a of (window.CL_DATA && CL_DATA.articles) || []) arts.set(a.id, a);
      const jn = {};
      const J = window.CL_DATA && CL_DATA.journals;
      if (Array.isArray(J)) J.forEach(j => { jn[j.id] = j.name; }); else if (J) for (const k in J) jn[k] = J[k].name || J[k];
      M = { R, docs, p2d, caseDi, cases, imps, arts, jn, stop: new Set(R.stop), canon: R.canon, labels: R.labels, L: R.L };
      return M;
    });
  }
  function pctl(v) {   // share of cases with a lower citation-impact score
    const a = M.imps; let lo = 0, hi = a.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (a[mid] < v) lo = mid + 1; else hi = mid; }
    return a.length ? lo / a.length : 0;
  }
  const shard = i => window.RSX && RSX[i] ? Promise.resolve(RSX[i]) : loadScript('data/rs/x-' + i + '.js').then(() => RSX[i]);
  const textShard = k => window.RST && RST[k] ? Promise.resolve(RST[k]) : loadScript('data/rs/t-' + k + '.js').then(() => RST[k]);
  function texts(pids) {
    const ks = [...new Set(pids.map(p => Math.floor(p / M.R.per)))];
    return Promise.all(ks.map(textShard)).then(() => {
      const out = {};
      for (const p of pids) {
        let t = RST[Math.floor(p / M.R.per)][p % M.R.per];
        if (t === '') { const d = M.docs[M.p2d[p]], a = M.arts.get(d.r[0]); t = a ? (a.ab || a.t || '').slice(0, 1400) : ''; }
        out[p] = unent(t);
      }
      return out;
    });
  }

  /* ------------------------------------------------------------ tokenizer (same as scripts/build_research_index.py) */
  const norm = s => String(s || '').toLowerCase().normalize('NFKD').replace(/[̀-ͯ]/g, '').replace(/[’'`]/g, '')
    .replace(/\bnon-/g, 'non').replace(/[^a-z0-9]+/g, ' ');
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
    hate: ['offensive', 'viewpoint'], sex: ['gender'],
    women: ['gender', 'sex'], woman: ['gender', 'sex'], cruel: ['punishment'] };
  function qterms(q) {
    const own = tok(q.replace(/\bgood law\b/gi, ' ')).filter(t => !QSTOP.has(t)), seen = new Set(), out = [];
    for (const t of own) if (!seen.has(t)) { seen.add(t); out.push([t, 1]); }
    for (const t of own) for (const x0 of EXPAND[t] || []) { const x = stem(x0); if (!seen.has(x)) { seen.add(x); out.push([x, 0.45]); } }
    return out;
  }
  const GENERIC = new Set('united states state america american people city county board commission department co inc company corp corporation ex rel parte re matter of v'.split(' '));
  const KIND_W = { c: 1.0, n: 1.15, k: 1.1, f: 0.8, o: 0.75, s: 0.95, a: 0.85 };
  const GROUP = { c: 'cases', n: 'commentary', k: 'commentary', a: 'articles', f: 'founding', o: 'founding', s: 'statutes' };
  const GROUPS = [['', 'All'], ['cases', 'Cases'], ['commentary', 'Commentary'], ['articles', 'Articles'], ['founding', 'Founding'], ['statutes', 'Statutes']];
  const HOLD_RX = /\b(hold|held|holding|holdings|rule|ruled|ruling|decide|decided|decision)\b/i;
  const RECENT_RX = /\b(back|still|today|now|current(ly)?|recent(ly)?|modern|revived?|revival|good law)\b/i;
  const FOUND_RX = /\b(original|originalism|originalist|founders?|framers?|founding|ratifi\w*|federalist|madison|hamilton|1787|1791)\b/i;

  /* ------------------------------------------------------------ search */
  function search(q, bestCase) {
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
      const own = new Set(terms.filter(x => x[1] === 1).map(x => x[0]));
      const byDoc = new Map();
      for (const pid of touched) {
        const s = sc[pid] * (0.4 + 0.6 * hits[pid] / nt), di = M.p2d[pid];
        let e = byDoc.get(di);
        if (!e) byDoc.set(di, e = []);
        e.push([s, pid]);
      }
      const res = [];
      for (const [di, lst] of byDoc) {
        lst.sort((a, b) => b[0] - a[0]);
        const d = M.docs[di];
        let s = lst[0][0] + (lst.length > 1 ? 0.25 * lst[1][0] : 0);
        s *= KIND_W[d.k];
        if ((d.k === 'f' || d.k === 'o') && founding) s *= 1.35;
        let c = null;
        if (d.k === 'c') {
          c = M.cases.get(d.r[0]);
          const pc = pctl(c ? c[5] || 0 : 0);
          s *= 1 + 0.25 * pc;
          if (c) {
            const p1 = tok(c[1].split(' v. ')[0]).filter(w => !GENERIC.has(w));
            if (p1.length && p1.every(w => own.has(w))) s *= 1 + 2.0 * Math.pow(pc, 4);
            const name = new Set(tok(c[1]).filter(w => !GENERIC.has(w)));
            let k = 0; for (const w of name) if (own.has(w)) k++;
            if (k) s *= 1 + 1.2 * Math.min(1, k / Math.max(1, Math.min(name.size, 2))) * pc * pc;
            if (recent) s *= 1 + 0.35 * Math.max(0, c[3] - 1990) / 36;
          }
          if (M.R.O[d.r[0]]) s *= 0.9;
          if (bestCase && d.r[0] === bestCase) s *= 3;
        }
        // the passage to show: holdings and summaries before the bare question
        let show = lst[0];
        for (const x of lst) {
          const lab = M.labels[M.L[x[1]]], pref = /^The question/.test(lab) ? (hold ? 0.45 : 0.75) : /^(Holding|Ruling|Summary|Syllabus)/.test(lab) ? (hold ? 1.4 : 1.1) : 1;
          x[2] = x[0] * pref;
          if (x[2] > (show[2] || show[0])) show = x;
        }
        res.push({ s, di, d, pid: show[1], pids: lst.slice(0, 3).map(x => x[1]), c });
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
      return { q, terms, found, res, hold, recent, founding, n: touched.length, bestCase };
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
      return { title: a.t || d.r[0], meta: [au, M.jn[a.j], a.y].filter(Boolean).join(' · '), href: '#/article/' + encodeURIComponent(d.r[0]), kind: 'Article', year: a.y };
    }
    if (k === 'n') { const [ps] = d.r[0].split('#'); return { title: d.r[1], meta: 'Constitution Annotated' + (d.r[2] ? ' · ' + d.r[2] : ''), href: '#/doctrine/' + ps, kind: 'Commentary' }; }
    if (k === 'k') return { title: d.r[1], meta: 'The Constitution and the Constitution Annotated', href: '#/corner/constitution?c=' + encodeURIComponent(d.r[0]), kind: 'Clause' };
    if (k === 'f') return { title: d.r[1], meta: [d.r[2], d.r[3]].filter(Boolean).join(' · '), href: '#/library/federalist/' + d.r[0], kind: 'Founding' };
    if (k === 'o') return { title: d.r[1], meta: "Originalist's Corner" + (d.r[3] ? ' · ' + d.r[3] : ''), href: '#/corner/' + d.r[0].split('|')[0], kind: 'Founding' };
    if (k === 's') return { title: d.r[1], meta: 'Statute', href: '#/statutes/' + d.r[0], kind: 'Statute' };
    return { title: d.r[0], meta: '', href: '#/', kind: '' };
  }
  const isAI = lab => /AI-generated/.test(lab);
  function marker(text, terms) {   // wrap the words that match the query
    const want = new Set(terms.map(t => t[0]));
    return esc(text).replace(/[A-Za-z0-9’'\-]+/g, w => {
      const t = tok(w);
      return t.length === 1 && want.has(t[0]) ? '<mark>' + w + '</mark>' : w;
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
  function authority(lab, S) {
    if (isAI(lab)) return 0;                       // the answer quotes only human-written sources
    if (/^The question|^The facts|^Title|^Abstract/.test(lab)) return 0;   // questions aren't answers; scholars' abstracts are listed, not quoted
    if (/^Holding · supremecourt/.test(lab)) return 1.35;
    if (/^Summary · Oyez/.test(lab)) return 1.3;
    if (/^Ruling/.test(lab)) return 1.2;
    if (/^Syllabus/.test(lab)) return 1.1;
    if (/Constitution Annotated/.test(lab)) return 1.15;
    if (/^Text · Constitution/.test(lab)) return 1.0;
    if (/^Headnotes/.test(lab)) return 0.8;
    if (/Federalist|Originalist/.test(lab)) return S.founding ? 0.9 : 0.35;
    if (/^Summary · Wikipedia/.test(lab)) return 0.7;
    return 0.6;
  }
  function answer(S, top, T) {
    const want = new Map(S.found.map(([t, w, idf]) => [t, w * idf]));
    const totalW = [...want.values()].reduce((a, b) => a + b, 0) || 1;
    const cands = [];
    top.forEach((r, rank) => {
      // a sentence about the top document (or the case the query names, or the case that overruled it) need not repeat its name
      const tw = rank === 0 || r.via != null || (S.bestCase && r.d.r[0] === S.bestCase) ? new Set(tok(info(r).title)) : new Set();
      for (const pid of r.pids) {
        const lab = M.labels[M.L[pid]], au = authority(lab, S);
        if (!au || !T[pid]) continue;
        for (const s of sentences(T[pid])) {
          if (s.length < 40 || s.length > 700 || /\?$/.test(s) || /\b(writing for|delivered the|opinion of the court)\b.{0,60}\b(reversed|affirmed|vacated|remanded)\.?$/i.test(s)) continue;
          const ws = new Set(tok(s));
          let w = 0; for (const [t, v] of want) if (ws.has(t) || tw.has(t)) w += v;
          if (!w) continue;
          const cov = w / totalW;
          let score = Math.pow(cov, 1.4) * au / (1 + rank * 0.12);
          if (r.d.k === 'c' && /\b(held|holds|hold that|concluded|ruled|decided)\b/i.test(s)) score *= S.hold ? 1.5 : 1.2;
          if (S.recent && r.c && r.c[3] >= 2015) score *= 1.5;   // "is it back / still good law": the latest word counts most
          if (s.length > 400) score *= 0.85;
          cands.push({ s, score, cov, r, rank, lab, ws });
        }
      }
    });
    cands.sort((a, b) => b.score - a.score);
    const pick = [], perDoc = new Map();
    for (const c of cands) {
      if (pick.length >= 5) break;
      if (c.cov < 0.34 || (pick.length && c.score < pick[0].score * 0.35)) continue;
      if ((perDoc.get(c.r.di) || 0) >= 2) continue;
      if (pick.some(p => { let k = 0; for (const w of c.ws) if (p.ws.has(w)) k++; return k / Math.max(1, Math.min(c.ws.size, p.ws.size)) > 0.7; })) continue;
      perDoc.set(c.r.di, (perDoc.get(c.r.di) || 0) + 1);
      pick.push(c);
    }
    return pick;
  }

  /* ------------------------------------------------------------ the page */
  const EXAMPLES = ['Is the nondelegation doctrine back?', 'What did Marbury hold?', 'originalism and the Second Amendment', 'Can the president fire agency heads?',
    'Can police search my phone without a warrant?', 'Is Chevron still good law?', 'When can the government take private property?'];
  let viewTok = 0, last = null;
  function head(q) {
    return `<div class="page-head ra-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Research assistant</span></div>
      <h1>Research assistant</h1>
      <p class="ra-sub">Ask a question about constitutional law. The answer is built only from this site's sources (Supreme Court summaries, the <i>Constitution Annotated</i>, law review abstracts, founding-era texts), quoted and linked. It does not chat or write text of its own. Not legal advice.</p>
      <form class="ra-form" id="ra-form" role="search"><input class="input" id="ra-q" type="search" value="${esc(q)}" placeholder="e.g. Can the president fire agency heads?" aria-label="Your question" autocomplete="off" enterkeyhint="search"><button class="btn btn-primary" type="submit">Ask</button></form></div>`;
  }
  function bind() {
    const f = $('ra-form');
    if (f) f.addEventListener('submit', e => { e.preventDefault(); const v = $('ra-q').value.trim(); if (v) location.hash = '#/ask?q=' + encodeURIComponent(v); });
  }
  function view(params) {
    const C = core(), app = C ? C.app : $('app');
    const q = (params.get('q') || '').trim(), g = params.get('k') || '';
    const tok0 = ++viewTok;
    document.title = (q ? q + ' · ' : '') + 'Research assistant · Lex Constitutio';
    if (!q) {
      app.innerHTML = head('') + `<div class="ra-wrap"><p class="ra-try">Try:</p><div class="ra-examples">${EXAMPLES.map(e => `<a class="chip" href="#/ask?q=${encodeURIComponent(e)}">${esc(e)}</a>`).join('')}</div>${how(null)}</div>`;
      bind(); ready().catch(() => {}); return;
    }
    if (last && last.S.q === q) { render(app, last, g); return; }
    app.innerHTML = head(q) + `<div class="ra-wrap"><p class="ra-status" role="status">Searching the site's sources…</p></div>`;
    bind();
    const t0 = performance.now();
    ready().then(() => {
      let best = null;
      try {
        if (window.LexSmart && window.SEARCH_INDEX !== undefined) best = LexSmart.analyze(q, { noArticles: true }).best;
      } catch (e) { best = null; }
      const smart = window.LexSmart ? LexSmart.ensureIndex().then(() => { try { return LexSmart.analyze(q, { noArticles: true }).best; } catch (e) { return null; } }).catch(() => null) : Promise.resolve(best);
      return smart.then(b => {
        best = b && b.score >= 70 ? b : null;
        return search(q, best && best.type === 'case' ? best.id : null).then(S => ({ S, best }));
      });
    }).then(({ S, best }) => {
      if (tok0 !== viewTok) return;
      S.ms = Math.round(performance.now() - t0);
      const top = S.res.slice(0, 12);
      const need = [...new Set(S.res.slice(0, 20).map(r => r.pid).concat(...top.map(r => r.pids)))];
      return texts(need).then(T => {
        if (tok0 !== viewTok) return;
        S.msAll = Math.round(performance.now() - t0);
        last = { S, best, T, ans: answer(S, top, T) };
        render(app, last, g);
        window.scrollTo(0, 0);
      });
    }).catch(e => {
      if (tok0 !== viewTok) return;
      app.innerHTML = head(q) + `<div class="ra-wrap"><div class="empty"><h3>The research index could not load</h3><p>${esc(e.message)}. Try again, or use the <a href="#/search?q=${encodeURIComponent(q)}">site search</a>.</p></div></div>`;
      bind();
    });
  }
  function how(S) {
    const n = window.RS_META ? fmt(RS_META.n) : 'about 67,000';
    return `<details class="ra-how"><summary>How this works</summary>
      <p>Your question is matched, word by word, against ${n} passages from the site's own sources. Lay words are also tried as the terms the sources use (for example "fire" as "removal"). Results are ranked by how well they match, with a lift for widely cited cases and, for questions about whether a doctrine is "still" alive, for recent ones.</p>
      <p>"What the sources say" quotes sentences word for word from the best results and numbers each one to its source; it never rewrites or adds anything. Questions, scholars' abstracts and AI-written text are listed but never quoted there. Cases later overruled or repudiated are flagged (from the site's <a href="#/overruled">overruled precedents</a> list).</p>
      <p>Sources: case summaries credit supremecourt.gov, Oyez (CC BY-NC) or the U.S. Reports syllabus and headnotes as the case pages do; the <i>Constitution Annotated</i> (Congressional Research Service, public domain); article abstracts from their journals; <i>The Federalist</i> and the Originalist's Corner texts; statute summaries from Wikipedia (CC BY-SA). Passages marked AI-generated were written by a model and may contain errors.</p>
      <p>Everything runs in your browser: nothing you type is sent anywhere or stored.${S ? ` This search looked at ${fmt(S.n)} matching passages in ${S.ms} ms (${S.msAll} ms with the text).` : ''} Index built ${window.RS_META ? esc(RS_META.built) : ''}.</p></details>`;
  }
  function overNote(d) {
    const o = M.R.O[d.r[0]];
    if (!o) return '';
    return `<span class="ra-over" title="From the site's overruled precedents list">${esc(o[4] || 'Overruled')}${o[1] ? ` by ${o[0] ? `<a href="#/case/${esc(o[0])}">${esc(o[1])}</a>` : esc(o[1])}${o[3] ? ' (' + o[3] + ')' : ''}` : ''}</span>`;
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
    if (!g) {
      if (ans.length) {
        const flagged = [...new Set(ans.map(a => a.r.d).filter(d => d.k === 'c' && M.R.O[d.r[0]]))];
        ansHtml = `<section class="ra-answer" aria-label="What the sources say"><h2>What the sources say</h2>
          ${flagged.map(d => `<p class="ra-flag">⚠ ${esc(info({ d, c: M.cases.get(d.r[0]) }).title)}: ${overNote(d)}</p>`).join('')}
          <ol class="ra-quotes">${ans.map(a => {
            const I = info(a.r), n = num.get(a.r.di);
            return `<li><q>${marker(a.s, S.terms)}</q> <span class="ra-cite"><a href="#ra-r${n}" data-jump="${n}">[${n}]</a> <a href="${esc(I.href)}">${esc(I.title)}</a>${I.year && a.r.d.k === 'c' ? ' (' + esc(I.year) + ')' : ''} · ${esc(a.lab)}</span></li>`;
          }).join('')}</ol>
          <p class="ra-fine">Quoted word for word from the numbered sources below and picked by matching your words; read them in context before relying on them. Not legal advice.</p></section>`;
      } else if (S.res.length) {
        ansHtml = `<section class="ra-answer ra-none"><h2>What the sources say</h2><p>None of the site's sources answers this directly. The closest passages are below; try other words, or a case or clause name.</p></section>`;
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
        <div class="ra-src">${ai ? '<span class="ra-ai" title="Written by an AI model from the source; may contain errors">AI-generated</span>' : ''}${esc(lab.replace(/ · AI-generated.*$/, '').replace(/^Abstract$/, 'Abstract (from the journal)'))}</div>
      </div></li>`;
    }).join('');
    const more = list.length > limit ? `<button class="btn btn-ghost btn-sm ra-more" id="ra-more">Show more (${fmt(list.length - limit)} left)</button>` : '';
    app.innerHTML = head(S.q) + `<div class="ra-wrap">${bestHtml}${ansHtml}
      <div class="ra-lh"><h2>Sources</h2>${seg}</div>
      ${list.length ? `<ol class="ra-list">${items}</ol>${more}` : `<div class="empty"><h3>Nothing found</h3><p>No passage in the site's sources matches these words. Try fewer or different words, or the <a href="#/search?q=${qs}">site search</a> for names, authors and citations.</p></div>`}
      ${how(S)}</div>`;
    bind();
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

  window.LexAsk = { view, searchBanner, _search: q => ready().then(() => search(q)) };
})();
