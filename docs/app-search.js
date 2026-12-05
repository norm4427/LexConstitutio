/* Lex Constitutio: site-wide smart search.
   Guesses what a query refers to (a citation, a docket number, a case name, a justice, an author, a book, a statute, a
   constitutional clause, a Guide or Corner topic) and tailors the results: a "Best match" card first, then typed groups
   with counts. Also drives the live suggestion dropdown under the header search box.
   Everything is local: cases come from data/caseindex.js (loaded on first use), the rest from data/search-index.js
   (built by scripts/build_search_index.py) and the article index already in memory. app.js hands over its helpers as
   window.LexCore and calls LexSmart.wants / LexSmart.view from the #/search route. */
(function () {
  'use strict';
  const core = () => window.LexCore;
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = n => n.toLocaleString('en-US');

  /* ------------------------------------------------------------ text helpers */
  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[’']/g, '').replace(/&/g, ' and ')
    .replace(/[^a-z0-9§ ]+/g, ' ').replace(/\s+/g, ' ').trim();
  const STOP = new Set(['v', 'vs', 'the', 'of', 'and', 'in', 're', 'a', 'an', 'for', 'to', 'on', 'et', 'al', 'by', 'about', 'case', 'cases', 'justice', 'chief', 'mr', 'ms', 'judge', 'us', 'u', 's']);
  const GENERIC = new Set(['clause', 'clauses', 'amendment', 'act', 'law', 'laws', 'rights', 'right', 'constitution', 'constitutional', 'article', 'section', 'power', 'powers']);
  const words = s => norm(s).split(' ').filter(Boolean);
  function lev(a, b, max) {
    if (Math.abs(a.length - b.length) > max) return max + 1;
    let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const cur = [i]; let lo = i;
      for (let j = 1; j <= b.length; j++) {
        const v = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        cur.push(v); if (v < lo) lo = v;
      }
      if (lo > max) return max + 1;
      prev = cur;
    }
    return prev[b.length];
  }
  // how well one query word matches a list of words: 3 exact, 2 starts with, 1 near miss (a typo), 0 none
  function wscore(w, toks, fuzzy) {
    let best = 0;
    for (const t of toks) {
      if (t === w) return 3;
      if (t.length > w.length && t.startsWith(w)) best = Math.max(best, 2);
      else if (fuzzy && w.length >= 4) {
        const m = w.length >= 8 ? 2 : 1;
        if (lev(w, t, m) <= m || (t.length > w.length && lev(w, t.slice(0, w.length), m) <= m)) best = Math.max(best, 1);
      }
    }
    return best;
  }
  function matchAll(ws, toks, fuzzy) {
    let s = 0;
    for (const w of ws) { const k = wscore(w, toks, fuzzy); if (!k) return 0; s += k; }
    return ws.length ? s / ws.length : 0;
  }

  /* ------------------------------------------------------------ data */
  let IDX = null, CI = null, CP = null, AP = null, idxP = null, ciP = null;
  function ensureIndex() {
    if (IDX) return Promise.resolve(IDX);
    return idxP || (idxP = core().loadData('search-index', 'SEARCH_INDEX').then(x => { IDX = prepIndex(x); return IDX; }).catch(e => { idxP = null; throw e; }));
  }
  function ensureCases() {
    if (CP) return Promise.resolve(CP);
    return ciP || (ciP = core().loadData('caseindex', 'CASE_INDEX').then(x => { CI = x; CP = prepCases(x); return CP; }).catch(e => { ciP = null; throw e; }));
  }
  function prepIndex(x) {
    const t = (...p) => words(p.join(' '));
    x.Jp = x.J.map(r => ({ r, toks: t(r[1]), last: norm(r[2]) }));
    x.Sp = x.S.map(r => ({ r, toks: t(r[1], r[2]), n: norm(r[1]).replace(/ /g, '') }));
    x.Bp = x.B.map(r => ({ r, toks: t(r[1], r[2].join(' ')), tt: t(r[1]), title: norm(r[1].split(':')[0]).replace(/^the /, '') }));
    x.Gp = x.G.map(r => ({ r, tt: t(r[1]), toks: t(r[1], r[2]), title: norm(r[1]).replace(/^the /, '') }));
    x.Tp = x.T.map(r => ({ r, tt: t(r[1]), toks: t(r[1], r[2]) }));
    x.Cp = x.C.map(r => ({ r, toks: t(r[1]), name: norm(r[1]).replace(/ clauses?$/, '').replace(/^the /, '') }));
    x.Wp = x.W.map(r => ({ r, tt: t(r[1]), toks: t(r[1], r[2]), title: norm(r[1]).replace(/^the /, '') }));
    x.Cid = Object.fromEntries(x.C.map(r => [r[0], r]));
    return x;
  }
  function prepCases(CIx) {
    const byCite = new Map(), vols = new Map(), byDocket = new Map();
    const rows = CIx.n.map(r => {
      const m = /^(\d+) U\.S\. (\d+)$/.exec(r[2] || '');
      const o = { r, t: words(r[1]).filter(w => !STOP.has(w)), vol: m ? +m[1] : 0, pg: m ? +m[2] : 0, name: norm(r[1]).replace(/ /g, '') };
      if (m) { byCite.set(+m[1] + ' ' + +m[2], o); if (!vols.has(o.vol)) vols.set(o.vol, []); vols.get(o.vol).push(o); }
      const d = r[0].split('/').pop();
      if (/^\d{1,2}-\d{1,5}$/.test(d)) { if (!byDocket.has(d)) byDocket.set(d, []); byDocket.get(d).push(o); }
      return o;
    });
    for (const a of vols.values()) a.sort((x, y) => x.pg - y.pg);
    return { rows, byCite, vols, byDocket };
  }
  function prepAuthors() {
    if (AP) return AP;
    AP = [];
    for (const [k, e] of core().authorIndex) AP.push({ k, name: e.name, n: e.items.length, toks: k.split(' ').filter(Boolean) });
    return AP;
  }

  /* ------------------------------------------------------------ types */
  const SVG = p => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${p}</svg>`;
  const TYPES = {
    case: { label: 'Case', plural: 'Cases', icon: SVG('<path d="M12 4v16M7 20h10M4 7h16M4 7l-2.5 6a2.5 2.5 0 0 0 5 0zM20 7l-2.5 6a2.5 2.5 0 0 0 5 0z"/>') },
    justice: { label: 'Justice', plural: 'Justices', icon: SVG('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>') },
    author: { label: 'Author', plural: 'Authors', icon: SVG('<path d="M4 20l1-4L16.5 4.5l3 3L8 19zM14 7l3 3"/>') },
    book: { label: 'Book', plural: 'Books', icon: SVG('<path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11"/>') },
    statute: { label: 'Statute', plural: 'Statutes', icon: '<svg viewBox="0 0 24 24" aria-hidden="true"><text x="12" y="18" text-anchor="middle" font-size="18" font-family="serif" fill="currentColor">§</text></svg>' },
    clause: { label: 'Constitutional clause', plural: 'Clauses', icon: SVG('<path d="M3 9l9-5 9 5zM5 11v7M10 11v7M14 11v7M19 11v7M3 20h18"/>') },
    guide: { label: 'Guide topic', plural: 'Guide', icon: SVG('<path d="M12 4 2 9l10 5 10-5zM6 11.5V16c0 1.4 2.7 3 6 3s6-1.6 6-3v-4.5"/>') },
    corner: { label: 'Originalist’s Corner', plural: 'Corner', icon: SVG('<path d="M8 4h11v13a3 3 0 0 1-3 3H6a3 3 0 0 0 3-3V6a2 2 0 0 0-2-2zM11 9h5M11 13h5"/>') },
    work: { label: 'Library text', plural: 'Library', icon: SVG('<path d="M4 5h6a2 2 0 0 1 2 2v13a2 2 0 0 0-2-2H4zM20 5h-6a2 2 0 0 0-2 2v13a2 2 0 0 1 2-2h6z"/>') },
    article: { label: 'Article', plural: 'Articles', icon: SVG('<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7"/>') }
  };
  const ORDER = ['case', 'justice', 'author', 'book', 'statute', 'clause', 'guide', 'corner', 'work', 'article'];

  /* ------------------------------------------------------------ finding */
  const ORD = { first: 1, '1st': 1, second: 2, '2nd': 2, third: 3, '3rd': 3, fourth: 4, '4th': 4, fifth: 5, '5th': 5, sixth: 6, '6th': 6, seventh: 7, '7th': 7, eighth: 8, '8th': 8, ninth: 9, '9th': 9, tenth: 10, '10th': 10, fourteenth: 14, '14th': 14 };
  const AMEND = {
    1: ['free-speech', 'free-press', 'establishment', 'free-exercise', 'assembly-petition'], 2: ['second-amendment'], 3: ['third-amendment'], 4: ['fourth-amendment'],
    5: ['due-process-5', 'self-incrimination', 'double-jeopardy', 'takings', 'grand-jury'], 6: ['sixth-trial', 'confrontation', 'counsel'], 7: ['seventh-amendment'],
    8: ['eighth-amendment'], 9: ['ninth-amendment'], 10: ['tenth-amendment'], 14: ['equal-protection', 'due-process-14', 'citizenship-clause', 'privileges-or-immunities']
  };
  const PHRASES = [[/cruel and unusual|death penalty/, ['eighth-amendment']], [/search and seizure|unreasonable search/, ['fourth-amendment']], [/bear arms|gun rights/, ['second-amendment']],
    [/bill of rights/, ['free-speech', 'establishment', 'second-amendment', 'fourth-amendment', 'due-process-5']], [/miranda rights|remain silent|plead the fifth/, ['self-incrimination']],
    [/separation of church|church and state/, ['establishment']], [/freedom of speech|free expression/, ['free-speech']], [/freedom of religion/, ['free-exercise', 'establishment']],
    [/freedom of the press/, ['free-press']], [/eminent domain/, ['takings']], [/income tax/, ['sixteenth-amendment']], [/electoral college/, ['twelfth-amendment', 'electors-appointment']]];

  function lastNum(s) { const m = /(\d+)/.exec(s); return m ? +m[1] : 0; }
  const caseImpact = r => r[3] >= 2012 ? Math.max(r[5], 3000) : r[5];   // citation counts don't reach the newest decisions
  const caseRow = (o, score, note) => ({ type: 'case', id: o.r[0], title: o.r[1], meta: [o.r[2], o.r[3], o.r[4] && 'vote ' + o.r[4]].filter(Boolean).join(' · '), href: '#/case/' + o.r[0], score, note, rec: o.r });

  function findCases(raw, ws, hasV) {
    const out = [], info = {};
    const q = norm(raw);
    // 1. a U.S. Reports citation, with or without a pin page; or a bare volume
    const mc = /(?:^|\s)(\d{1,3}) ?u ?s ?(\d{1,4})?(?:\s|$)/.exec(q.replace(/\bus\b/g, 'u s')) || /^(\d{1,3}) ?u ?s ?(\d{1,4})?$/.exec(q.replace(/\./g, ' '));
    if (mc) {
      const vol = +mc[1], pg = mc[2] ? +mc[2] : 0;
      info.cite = pg ? vol + ' U.S. ' + pg : vol + ' U.S.';
      if (pg) {
        const hit = CP.byCite.get(vol + ' ' + pg);
        if (hit) out.push(caseRow(hit, 100, 'citation'));
        else {
          const list = CP.vols.get(vol) || [];
          let prev = null; for (const o of list) { if (o.pg <= pg) prev = o; else break; }
          if (prev && pg - prev.pg < 200) out.push(caseRow(prev, 90, `page ${pg} falls within this case (it starts at ${prev.pg})`));
        }
      } else for (const o of (CP.vols.get(vol) || []).slice(0, 60)) out.push(caseRow(o, 70, 'volume ' + vol));
      if (out.length) return { list: out, info };
    }
    // 2. a docket number
    const md = /(?:^|\s)(\d{2})[- ](\d{1,5})(?:\s|$)/.exec(q);
    if (md && !/^\d{4}$/.test(md[1] + md[2])) {
      const d = md[1] + '-' + md[2], hits = CP.byDocket.get(d);
      if (hits) { info.docket = d; return { list: hits.map(o => caseRow(o, 97, 'docket ' + d)).slice(0, 12), info }; }
    }
    // 3. a case name, forgiving of "vs.", of dropped words and of misspellings
    let ws2 = ws.filter(w => !STOP.has(w));
    const yr = ws2.find(w => /^(1[78]|20)\d\d$/.test(w));
    if (yr && ws2.length > 1) ws2 = ws2.filter(w => w !== yr);
    else if (yr) return { list: CP.rows.filter(o => String(o.r[3]) === yr).sort((a, b) => b.r[5] - a.r[5]).slice(0, 40).map(o => caseRow(o, 40, 'decided ' + yr)), info };
    if (!ws2.some(w => /^[a-z]{3,}$/.test(w))) return { list: out, info };   // numbers and fragments alone are not a case name
    const run = fuzzy => {
      const res = [];
      for (const o of CP.rows) {
        if (yr && String(o.r[3]) !== yr) continue;
        const m = matchAll(ws2, o.t, fuzzy);
        if (!m) continue;
        res.push([m, o]);
      }
      return res;
    };
    let hits = run(false), fuzzy = false;
    if (!hits.length && ws2.join('').length >= 4) { hits = run(true); fuzzy = true; }
    const scored = hits.map(([m, o]) => {
      const cov = Math.min(1, ws2.length / Math.max(1, o.t.length));
      const imp = Math.log10(caseImpact(o.r) + 1) / 4.5 * 10;
      let s;
      if (hasV && m >= 2.99 && cov >= 0.99) s = 96;
      else if (hasV) s = 78 + (m - 1) * 3 + cov * 6 + imp * 0.3;
      else if (ws2.length === 1 && caseImpact(o.r) >= 800) s = 58 + (m - 1) * 2 + cov * 1.5 + imp * 0.9;
      else if (ws2.length > 1 && m >= 2.99 && cov >= 0.99) s = 90;
      else if (ws2.length > 1) s = 60 + (m - 1) * 3 + cov * 6 + imp * 0.4;
      else s = 45 + (m - 1) * 2 + cov * 4 + imp * 0.4;
      if (fuzzy) s -= 12;
      return [Math.min(99, s) + imp * 0.01, o];
    }).sort((a, b) => b[0] - a[0]);
    info.fuzzy = fuzzy;
    return { list: scored.slice(0, 60).map(([s, o]) => caseRow(o, s, fuzzy ? 'closest spelling' : '')), info, total: scored.length };
  }

  function findJustices(ws0) {
    const ws = ws0.filter(w => !STOP.has(w));
    if (!ws.length) return [];
    const run = fuzzy => IDX.Jp.map(p => [matchAll(ws, p.toks, fuzzy), p]).filter(x => x[0]);
    let hits = run(false), fz = false;
    if (!hits.length && ws.join('').length >= 5) { hits = run(true); fz = true; }
    return hits.map(([m, p]) => {
      const r = p.r; let s;
      if (ws.length >= 2 && m >= 2.99) s = 93;
      else if (ws.length === 1 && p.last === ws[0]) s = 82 + (r[4] === 0 ? 3 : Math.min(2, (r[4] - 1800) / 100));
      else s = 52 + m * 3;
      if (fz) s -= 6;
      const yrs = r[3] ? `${r[3]}–${r[4] || 'present'}` : '';
      return { type: 'justice', id: r[0], title: r[1], meta: [r[5], yrs].filter(Boolean).join(' · '), href: '#/justice/' + r[0], score: s, note: fz ? 'closest spelling' : '' };
    }).sort((a, b) => b.score - a.score).slice(0, 12);
  }

  function findAuthors(ws0) {
    const ws = ws0.filter(w => !STOP.has(w) && w.length > 1);
    if (!ws.length) return [];
    const A = prepAuthors();
    const run = fuzzy => { const o = []; for (const a of A) { const m = matchAll(ws, a.toks, fuzzy); if (m) o.push([m, a]); } return o; };
    let hits = run(false), fz = false;
    if (!hits.length && ws.join('').length >= 5) { hits = run(true); fz = true; }
    return hits.map(([m, a]) => {
      let s;
      const nt = a.toks.filter(t => t.length > 1).length;
      if (ws.length >= 2 && m >= 2.99) s = 88 + (nt === ws.length ? 2 : 0);
      else if (ws.length === 1 && m >= 2.99 && a.toks[a.toks.length - 1] === ws[0]) s = 66 + Math.min(8, Math.log10(a.n + 1) * 5);
      else if (fz && ws.length === 1 && wscore(ws[0], [a.toks[a.toks.length - 1]], true)) s = 66 + Math.min(6, Math.log10(a.n + 1) * 4);   // a misspelt surname
      else s = 45 + m * 3;
      if (fz) s -= 4;
      return { type: 'author', id: a.k, title: a.name, meta: `${a.n} article${a.n === 1 ? '' : 's'} in the index`, href: core().authorHref(a.name), score: s, n: a.n, note: fz ? 'closest spelling' : '' };
    }).sort((a, b) => b.score - a.score || b.n - a.n).slice(0, 20);
  }

  function findBooks(ws0, q) {
    const ws = ws0.filter(w => !STOP.has(w));
    if (!ws.length) return [];
    const qn = ws.join(' ');
    const run = fuzzy => IDX.Bp.map(p => [matchAll(ws, p.toks, fuzzy), p]).filter(x => x[0]);
    let hits = run(false), fz = false;
    if (!hits.length && ws.join('').length >= 5) { hits = run(true); fz = true; }
    return hits.map(([m, p]) => {
      const r = p.r; let s;
      const inTitle = matchAll(ws, p.tt, false) >= 2.99;
      const ttl = p.title.replace(/ and /g, ' ');
      if (ttl === qn || ttl.replace(/^the /, '') === qn) s = 94;
      else if (inTitle && ws.length >= 2) s = 80 + Math.min(6, Math.log10((r[4] || 0) + 1) * 2);
      else if (inTitle) s = 52 + Math.min(8, Math.log10((r[4] || 0) + 1) * 3);
      else s = 46 + m * 2;
      if (fz) s -= 12;
      return { type: 'book', id: r[0], title: r[1], meta: [r[2].slice(0, 2).join(', ') + (r[2].length > 2 ? ' et al.' : ''), r[3]].filter(Boolean).join(' · '), href: '#/book/' + r[0], score: s, note: fz ? 'closest spelling' : '' };
    }).sort((a, b) => b.score - a.score).slice(0, 12);
  }

  function findStatutes(raw, ws0) {
    const out = [], q = norm(raw);
    // "42 U.S.C. 1983", "42 USC § 1983", "section 1983", "§ 1983"
    const mu = /(\d{1,2}) ?u ?s ?c ?§*\s*(\d+[a-z]?)/.exec(q.replace(/§/g, ' § '));
    const ms = /(?:§|section|sec)\s*(\d{3,5})\b/.exec(q.replace(/\bsec\b/, 'section'));
    for (const p of IDX.Sp) {
      const n = norm(p.r[1]).replace(/§/g, ' ');
      if (mu && new RegExp('(^| )' + mu[1] + ' u s c (formerly )?' + mu[1] + '?\\s*' + mu[2] + '( |$)').test(n.replace(/ +/g, ' '))) out.push({ p, s: 100 });
      else if (mu && n.replace(/ +/g, ' ').includes(mu[1] + ' u s c ' + mu[2])) out.push({ p, s: 100 });
      else if (ms && new RegExp('(^| )' + ms[1] + '( |$)').test(n.replace(/ +/g, ' '))) out.push({ p, s: 91 });
    }
    if (!out.length) {
      const ws = ws0.filter(w => !STOP.has(w) && !/^\d+$/.test(w));
      if (ws.length) {
        const specific = ws.filter(w => !GENERIC.has(w));
        const run = fuzzy => IDX.Sp.map(p => [matchAll(ws, p.toks, fuzzy), p]).filter(x => x[0]);
        let hits = run(false), fz = false;
        if (!hits.length && ws.join('').length >= 6) { hits = run(true); fz = true; }
        for (const [m, p] of hits) {
          const ttl = norm(p.r[2] + ' ' + p.r[1]), nm = norm(p.r[1]);
          let s;
          if (nm === ws.join(' ') || norm(p.r[2]) === ws.join(' ')) s = 93;
          else if (specific.length && ws.length >= 2 && m >= 2.99) s = 82;
          else if (specific.length && m >= 2.99) s = 56 + Math.min(6, Math.log10(p.r[3] + 1) * 3);
          else s = 40 + m * 2;
          if (fz) s -= 12;
          out.push({ p, s, fz });
        }
      }
    }
    return out.map(({ p, s, fz }) => ({ type: 'statute', id: p.r[0], title: p.r[1], meta: [p.r[2] && p.r[2] !== p.r[1] ? p.r[2] : '', p.r[3] ? `${p.r[3]} Supreme Court case${p.r[3] === 1 ? '' : 's'}` : ''].filter(Boolean).join(' · '), href: '#/statutes/' + p.r[0], score: s, note: fz ? 'closest spelling' : '' }))
      .sort((a, b) => b.score - a.score).slice(0, 12);
  }

  function findClauses(raw, ws0) {
    const q = norm(raw), out = new Map();
    const add = (id, s, note) => { const r = IDX.Cid[id]; if (!r) return; const o = out.get(id); if (!o || o.score < s) out.set(id, { type: 'clause', id, title: r[1], meta: r[2], href: '#/corner/constitution?c=' + id, score: s, note: note || '' }); };
    const ma = /(\d{1,2}|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|fourteenth|[0-9]+(?:st|nd|rd|th))\s+(?:amendment|amend)\b/.exec(q);
    if (ma) { const k = ORD[ma[1]] || lastNum(ma[1]); (AMEND[k] || []).forEach((id, i) => add(id, 91 - i, 'amendment')); }
    for (const [re, ids] of PHRASES) if (re.test(q)) ids.forEach((id, i) => add(id, 86 - i));
    const ws = ws0.filter(w => !STOP.has(w));
    const specific = ws.filter(w => !GENERIC.has(w) && !/^\d+$/.test(w));
    if (specific.length) {
      const key = ws.filter(w => w !== 'clause' && w !== 'clauses').join(' ');
      const run = fuzzy => IDX.Cp.map(p => [matchAll(ws.filter(w => w !== 'clause' && w !== 'clauses'), p.toks, fuzzy), p]).filter(x => x[0]);
      let hits = run(false), fz = false;
      if (!hits.length && specific.join('').length >= 6) { hits = run(true); fz = true; }
      for (const [m, p] of hits) {
        let s;
        if (p.name === key) s = 93;
        else if (m >= 2.99 && ws.length >= 2) s = 84;
        else if (m >= 2.99) s = 70;
        else s = 50 + m * 4;
        add(p.r[0], fz ? s - 12 : s, fz ? 'closest spelling' : '');
      }
    }
    return [...out.values()].sort((a, b) => b.score - a.score).slice(0, 12);
  }

  function findGuide(ws0) {
    const ws = ws0.filter(w => !STOP.has(w)), specific = ws.filter(w => !GENERIC.has(w));
    if (!specific.length) return [];
    const out = IDX.Gp.map(p => [matchAll(ws, p.toks, false), p]).filter(x => x[0]).map(([m, p]) => {
      const inT = matchAll(ws, p.tt, false) >= 2.99;
      const s = p.title === ws.join(' ') ? 88 : inT ? (ws.length >= 2 ? 76 : 72) : 56 + m;
      return { type: 'guide', id: p.r[0], title: p.r[1], meta: p.r[2], href: '#/guide/' + p.r[0], score: s };
    });
    return out.sort((a, b) => b.score - a.score).slice(0, 8);
  }
  function findCorner(ws0) {
    const ws = ws0.filter(w => !STOP.has(w)), specific = ws.filter(w => !GENERIC.has(w));
    if (!specific.length) return [];
    const out = [];
    for (const p of IDX.Tp) {
      const m = matchAll(ws, p.toks, false); if (!m) continue;
      const inT = matchAll(ws, p.tt, false) >= 2.99;
      out.push({ type: 'corner', id: p.r[0], title: p.r[1], meta: p.r[2], href: '#/corner/' + p.r[0], score: inT ? (ws.length >= 2 ? 70 : 62) : 54 + m });
    }
    for (const p of IDX.Wp) {
      const m = matchAll(ws, p.toks, false); if (!m) continue;
      const inT = matchAll(ws, p.tt, false) >= 2.99;
      const s = p.title === ws.join(' ') ? 86 : inT && ws.length >= 2 ? 78 : inT ? 62 : 52 + m;
      out.push({ type: 'work', id: p.r[0], title: p.r[1], meta: [p.r[2], p.r[3]].filter(Boolean).join(' · '), href: '#/library/book/' + p.r[0], score: s });
    }
    return out.sort((a, b) => b.score - a.score).slice(0, 14);
  }

  /* One query → every kind of hit, ranked. Needs the search index (and the case index for case hits). */
  function analyze(q0, opts) {
    opts = opts || {};
    const raw = String(q0 || '').replace(/[“”]/g, '"').replace(/"/g, ' ').trim();
    const ws = words(raw.replace(/\bvs?\b\.?/gi, ' v '));
    const hasV = /(\s|^)v(s)?\.?(\s|$)/i.test(raw);
    const R = { q: raw, ws, groups: {}, info: {}, best: null };
    if (!raw) return R;
    if (IDX) {
      R.groups.justice = findJustices(ws);
      R.groups.author = findAuthors(ws);
      R.groups.book = findBooks(ws);
      R.groups.statute = findStatutes(raw, ws);
      R.groups.clause = findClauses(raw, ws);
      R.groups.guide = findGuide(ws);
      const cw = findCorner(ws);
      R.groups.corner = cw.filter(x => x.type === 'corner');
      R.groups.work = cw.filter(x => x.type === 'work');
    }
    if (CP) {
      const c = findCases(raw, ws, hasV);
      R.groups.case = c.list; R.info = c.info; R.caseTotal = c.total || c.list.length;
    }
    if (!opts.noArticles && core()) {
      const aq = raw.replace(/(^|\s)vs?\.?(?=\s|$)/gi, ' ').replace(/\s+/g, ' ').trim() || raw;
      const st = { q: aq, topic: '', clause: '', j: [], from: 0, to: 0, sort: 'relevance', unread: 0, page: 1 };
      const res = core().runSearch(st).results;
      R.articles = res;
      R.groups.article = res.slice(0, 8).map(a => ({ type: 'article', id: a.id, title: a.t, meta: [a.a.slice(0, 2).join(', '), a.y].filter(Boolean).join(' · '), href: core().articleHref(a), score: 30, a }));
    }
    // the best guess: the highest score of any typed hit, if it is convincing; a case whose name a word of the query merely
    // appears in does not count unless it is a landmark
    let best = null;
    for (const t of ORDER) for (const c of R.groups[t] || []) if (t !== 'article' && (!best || c.score > best.score)) best = c;
    R.best = best && best.score >= 60 ? best : null;
    return R;
  }

  const KIND = { case: c => c.note && /^docket/.test(c.note) ? 'a docket number' : c.note && c.score >= 90 && /citation|page/.test(c.note) ? 'a case citation' : 'a case name', justice: () => 'a justice', author: () => 'an author', book: () => 'a book', statute: c => c.score >= 91 && c.score <= 100 && /§|u\.s\.c/i.test(c.title) ? 'a statute citation' : 'a statute', clause: () => 'a constitutional clause', guide: () => 'a Guide topic', corner: () => 'an Originalist’s Corner topic', work: () => 'a library text' };
  function interpretation(R) {
    if (!R.best) return R.q ? 'Looks like a topic search; showing articles and anything else that matches.' : '';
    const b = R.best, k = (KIND[b.type] || (() => b.type))(b);
    return `Best guess: you mean ${k}${R.info && R.info.fuzzy && b.type === 'case' ? ' (spelling corrected)' : ''}.`;
  }

  /* ------------------------------------------------------------ dropdown under the header search box */
  function setupDropdown() {
    const input = document.getElementById('topsearch-input'), form = document.getElementById('topsearch');
    if (!input || !form || form.dataset.sx) return;
    form.dataset.sx = '1';
    form.classList.add('sx-host');
    const box = document.createElement('div');
    box.className = 'sx-dd'; box.id = 'sx-dd'; box.setAttribute('role', 'listbox'); box.hidden = true;
    form.appendChild(box);
    input.setAttribute('role', 'combobox'); input.setAttribute('aria-expanded', 'false'); input.setAttribute('aria-controls', 'sx-dd'); input.setAttribute('aria-autocomplete', 'list');
    let items = [], act = -1, tmr = 0, token = 0;
    const close = () => { box.hidden = true; input.setAttribute('aria-expanded', 'false'); act = -1; input.removeAttribute('aria-activedescendant'); };
    const setAct = i => {
      act = i;
      box.querySelectorAll('.sx-item').forEach((el, k) => { el.classList.toggle('on', k === i); el.setAttribute('aria-selected', k === i ? 'true' : 'false'); });
      if (i >= 0) { input.setAttribute('aria-activedescendant', 'sx-i' + i); const el = document.getElementById('sx-i' + i); if (el && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' }); } else input.removeAttribute('aria-activedescendant');
    };
    const hl = (t, ws) => {
      let h = esc(t);
      const needles = ws.filter(w => w.length > 1 && !STOP.has(w)).sort((a, b) => b.length - a.length);
      if (!needles.length) return h;
      return h.replace(new RegExp('\\b(' + needles.map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')', 'gi'), '<mark>$1</mark>');
    };
    function render(R, q) {
      const picks = [];
      if (R.best) picks.push(R.best);
      const per = {};
      const all = [];
      for (const t of ORDER) if (t !== 'article') for (const c of R.groups[t] || []) all.push(c);
      all.sort((a, b) => b.score - a.score);
      for (const c of all) {
        if (picks.length >= 7) break;
        if (picks.includes(c) || c.score < 50) continue;
        per[c.type] = (per[c.type] || 0) + 1;
        if (per[c.type] > 3) continue;
        picks.push(c);
      }
      for (const a of (R.groups.article || []).slice(0, picks.length < 4 ? 3 : 1)) picks.push(a);
      items = picks.slice(0, 8);
      const rows = items.map((c, i) => `<a class="sx-item${i === 0 && R.best === c ? ' best' : ''}" id="sx-i${i}" role="option" aria-selected="false" href="${esc(c.href)}" data-i="${i}">
        <span class="sx-ic sx-${c.type}">${TYPES[c.type].icon}</span>
        <span class="sx-tx"><b>${hl(c.title, R.ws)}</b><small>${esc(c.meta || '')}</small></span>
        <span class="sx-kind">${TYPES[c.type].label}</span></a>`).join('');
      const note = !CP ? '<div class="sx-note">Loading the case index…</div>' : '';
      const ask = window.LexAsk && q.trim().split(/\s+/).length >= 2 ? `<a class="sx-ask" href="#/ask?q=${encodeURIComponent(q)}">Ask the research assistant: “${esc(q)}” →</a>` : '';
      box.innerHTML = rows + note + ask + `<a class="sx-all" id="sx-all" role="option" href="#/search?q=${encodeURIComponent(q)}">All results for “${esc(q)}” <kbd>↵</kbd></a>`;
      box.hidden = false; input.setAttribute('aria-expanded', 'true'); act = -1;
    }
    function update() {
      const q = input.value.trim();
      if (q.length < 2) return close();
      const my = ++token;
      const go = () => { if (my !== token || document.activeElement !== input && box.hidden) return; render(analyze(q, { noArticles: false }), q); };
      ensureIndex().then(() => { if (my === token) go(); }).catch(() => {});
      ensureCases().then(() => { if (my === token) go(); }).catch(() => {});
    }
    input.addEventListener('input', () => { clearTimeout(tmr); tmr = setTimeout(update, 110); });
    input.addEventListener('focus', () => { ensureIndex().catch(() => {}); setTimeout(() => ensureCases().catch(() => {}), 600); if (input.value.trim().length >= 2 && location.hash.indexOf('#/search') !== 0) update(); });
    input.addEventListener('keydown', e => {
      const n = items.length + 1;   // the last row is "All results"
      if (e.key === 'ArrowDown' && !box.hidden) { e.preventDefault(); setAct((act + 1) % n); }
      else if (e.key === 'ArrowUp' && !box.hidden) { e.preventDefault(); setAct(act <= 0 ? n - 1 : act - 1); }
      else if (e.key === 'Escape') { if (!box.hidden) { e.preventDefault(); close(); } }
      else if (e.key === 'Enter' && !box.hidden && act >= 0) {
        e.preventDefault();
        const el = document.getElementById(act < items.length ? 'sx-i' + act : 'sx-all');
        if (el) { close(); input.blur(); location.hash = el.getAttribute('href'); }
      }
    });
    form.addEventListener('submit', () => { clearTimeout(tmr); token++; close(); });
    box.addEventListener('mousedown', e => e.preventDefault());   // keep focus in the field while choosing
    box.addEventListener('click', e => { const a = e.target.closest('a'); if (a) { close(); input.blur(); } });
    document.addEventListener('click', e => { if (!form.contains(e.target)) close(); });
    window.addEventListener('hashchange', () => { token++; close(); });
    input.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== input) close(); }, 150));
  }

  /* ------------------------------------------------------------ results page */
  const SHOW = { case: 6, justice: 4, author: 5, book: 5, statute: 5, clause: 5, guide: 4, corner: 5, work: 4, article: 6 };
  const FULL = 100;
  const href = (q, type) => '#/search?q=' + encodeURIComponent(q) + (type ? '&type=' + type : '');
  const row = c => `<li><a class="sx-row" href="${esc(c.href)}"><span class="sx-ic sx-${c.type}">${TYPES[c.type].icon}</span><span class="sx-tx"><b>${esc(c.title)}</b><small>${esc(c.meta || '')}${c.note && c.type === 'case' && c.note !== 'closest spelling' ? ' · ' + esc(c.note) : ''}</small></span></a></li>`;
  function related(R) {
    const b = R.best, out = [], g = R.groups;
    const L = (label, c) => out.push(`<a class="chip" href="${esc(c.href)}">${esc(label)}: ${esc(c.title)}</a>`);
    if (b.type === 'clause') {
      if (g.guide && g.guide[0]) L('Guide', g.guide[0]);
      for (const c of (g.corner || []).slice(0, 2)) L('Corner', c);
      out.push(`<a class="chip" href="#/search?clause=${esc(b.id)}&sort=cited">Articles on this clause</a>`);
    } else if (b.type === 'case') {
      out.push(`<a class="chip" href="${core().hashFor('search', { q: '"' + b.title.replace(/\s*\(\d\)$/, '') + '"', type: 'articles' })}">Law review articles on this case</a>`);
      if (b.rec && b.rec[6]) out.push(`<a class="chip" href="${esc(b.href)}">Summary and opinion</a>`);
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
  function bestCard(R) {
    const b = R.best, T = TYPES[b.type];
    const extra = b.type === 'justice' && (R.groups.justice || []).length > 1 ? `<p class="sx-also">Also: ${(R.groups.justice || []).slice(1, 4).map(j => `<a href="${esc(j.href)}">${esc(j.title)}</a>`).join(', ')}</p>` : '';
    return `<section class="sx-best" aria-label="Best match"><span class="sx-ic sx-big sx-${b.type}">${T.icon}</span>
      <div class="sx-bt"><div class="sx-bk">Best match · ${esc(T.label)}</div>
        <h2><a href="${esc(b.href)}">${esc(b.title)}</a></h2>
        <div class="sx-bm">${esc(b.meta || '')}${b.note && b.type === 'case' && b.note !== 'closest spelling' ? ' · ' + esc(b.note) : ''}${b.note === 'closest spelling' ? ' · closest spelling' : ''}</div>
        <div class="sx-rel"><a class="btn btn-primary btn-sm" href="${esc(b.href)}">Open →</a>${related(R)}</div>${extra}</div></section>`;
  }
  function renderView(q, type, R) {
    const C = core(), app = C.app;
    const counts = {};
    for (const t of ORDER) counts[t] = t === 'article' ? (R.articles || []).length : t === 'case' ? (R.caseTotal || (R.groups.case || []).length) : (R.groups[t] || []).length;
    const total = ORDER.reduce((n, t) => n + counts[t], 0);
    const tabs = ORDER.filter(t => counts[t] > 0 || t === type);
    const chips = `<div class="sx-types" role="tablist" aria-label="Result type"><a class="chip${!type ? ' on' : ''}" href="${href(q)}">All <span>${fmt(total)}</span></a>${tabs.map(t => `<a class="chip${type === t ? ' on' : ''}" href="${t === 'article' ? C.hashFor('search', { q, type: 'articles' }) : href(q, t)}">${TYPES[t].plural} <span>${fmt(counts[t])}</span></a>`).join('')}</div>`;
    let body = '';
    if (!type) {
      if (R.best) body += bestCard(R);
      for (const t of ORDER) {
        if (t === 'article' || !counts[t]) continue;
        const list = (R.groups[t] || []).filter(c => c !== R.best);
        if (!list.length) continue;
        const n = counts[t], show = list.slice(0, SHOW[t]);
        body += `<section class="sx-group"><div class="sx-gh"><h3><span class="sx-ic sx-${t}">${TYPES[t].icon}</span>${TYPES[t].plural} <small>${fmt(n)}</small></h3>${n > show.length || list.length > show.length ? `<a class="link-arrow" href="${href(q, t)}">Show all ${fmt(n)} →</a>` : ''}</div><ul class="sx-list">${show.map(row).join('')}</ul></section>`;
      }
      if (counts.article) {
        const top = R.articles.slice(0, SHOW.article), pq = C.parseQuery(q);
        body += `<section class="sx-group"><div class="sx-gh"><h3><span class="sx-ic sx-article">${TYPES.article.icon}</span>Articles <small>${fmt(counts.article)}</small></h3><a class="link-arrow" href="${C.hashFor('search', { q, type: 'articles' })}">Show all ${fmt(counts.article)} →</a></div><div class="cards">${top.map(a => C.card(a, pq)).join('')}</div></section>`;
      }
      if (!body) body = `<div class="empty"><h3>Nothing found</h3><p>Try fewer words, a citation such as 410 U.S. 113, a case name such as Roe v. Wade, or the name of a justice, author or clause.</p></div>`;
    } else {
      const list = (R.groups[type] || []);
      body += `<section class="sx-group"><div class="sx-gh"><h3><span class="sx-ic sx-${type}">${TYPES[type].icon}</span>${TYPES[type].plural} <small>${fmt(counts[type])}</small></h3></div>${list.length ? `<ul class="sx-list sx-full">${list.slice(0, FULL).map(row).join('')}</ul>` : `<div class="empty"><h3>No ${TYPES[type].plural.toLowerCase()} match</h3><p>Try fewer words, or <a href="${href(q)}">see every kind of result</a>.</p></div>`}${list.length >= FULL || (type === 'case' && counts.case > list.length) ? `<p class="muted-line" style="font-size:13px;margin-top:10px">Showing the closest ${list.length}. Add another word of the name to narrow it.</p>` : ''}</section>`;
    }
    const interp = interpretation(R);
    app.innerHTML = `<div class="page-head sx-head"><div class="crumbs"><a href="#/">Home</a><span>/</span><span>Search</span></div>
      <h1>Results for “${esc(q)}”</h1>${interp && !type ? `<p class="sx-interp">${esc(interp)}${R.info && R.info.fuzzy ? '' : ''}</p>` : ''}${!type && window.LexAsk ? LexAsk.searchBanner(q) : ''}
      <form class="sx-refine" id="sx-refine"><input class="input" id="sx-refine-q" type="search" value="${esc(q)}" aria-label="Search again" autocomplete="off"><button class="btn btn-primary" type="submit">Search</button></form>
      ${chips}</div>
      <div class="sx-wrap">${body}</div>`;
    document.getElementById('sx-refine').addEventListener('submit', e => { e.preventDefault(); location.hash = href(document.getElementById('sx-refine-q').value.trim(), type); });
  }

  /* ------------------------------------------------------------ hooks for app.js */
  function wants(params) {
    if (!params.get('q')) return false;
    for (const k of ['topic', 'clause', 'j', 'from', 'to', 'sort', 'unread', 'page']) if (params.get(k)) return false;
    return params.get('type') !== 'articles';
  }
  let viewTok = 0;
  function view(params) {
    const C = core(), q = (params.get('q') || '').trim(), type = ORDER.includes(params.get('type')) && params.get('type') !== 'article' ? params.get('type') : '';
    const tok = ++viewTok;
    C.app.innerHTML = `<div class="page-head sx-head"><h1>Results for “${esc(q)}”</h1><p class="sx-interp">Searching…</p></div>`;
    Promise.all([ensureIndex(), ensureCases()]).then(() => {
      if (tok !== viewTok) return;
      renderView(q, type, analyze(q));
      window.scrollTo(0, 0);
    }).catch(e => { if (tok === viewTok) C.app.innerHTML = `<div class="prose"><h1>Search could not load</h1><p>${esc(e.message)}. <a href="${C.hashFor('search', { q, type: 'articles' })}">Search the articles only</a>.</p></div>`; });
  }

  window.LexSmart = { wants, view, analyze, ensureIndex, ensureCases, _norm: norm };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setupDropdown); else setupDropdown();
})();
