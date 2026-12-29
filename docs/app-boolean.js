/* Terms and connectors for opinion text search (the "In opinion text" results, app-search.js opinionResults).

   Syntax, as on the large research services:
     space or AND or &     both terms, anywhere in the opinion          "due process" AND liberty
     OR                    either term                                   search OR seizure
     NOT, AND NOT, %       leave out opinions with the term              chevron NOT loper
     /s  +s                same sentence (+s: first term comes first)    qualified /s immunity
     /p  +p                same paragraph (+p: first term comes first)   strict /p scrutiny
     /n  +n  NEAR/n        within n words (+n: first term comes first)   speech /3 government
     "..."                 exact phrase
     word!                 any ending: negligen! finds negligent, negligence
     wo*d                  any one letter in that place (up to three *)
     ( )                   grouping
   Order, tightest first: OR, /n, /s, /p, AND, NOT (as Westlaw orders them). Upper-case AND, OR and NOT are operators; in
   lower case they are ordinary words.

   Which opinions to read: plan() intersects and joins the index's word lists the way the expression says, which gives every
   opinion that can match (LexText.bool, app-search-text.js). A list is cut at 2,500 opinions for the 1 word in 170 that is very
   common, so an expression that rests only on such words has no complete set; then the ranked candidates are read instead
   and the results page says so. Every candidate's text is checked against the whole expression (locate()).
   Pure functions; exported as window.LexBool. */
(function () {
  'use strict';
  const OP_RX = /^(?:\/(?:s|p|\d{1,3})|\+(?:s|p|\d{1,3})|near\/\d{1,3})$/i;
  function detect(q) {
    return /(?:^|\s)(?:AND|OR|NOT|BUT NOT|&|%)(?=\s|$)|(?:^|\s)[/+](?:s|p|\d{1,3})(?=\s|$)|\w!(?=\s|\)|$)|\w\*|\*\w|[()]/.test(String(q || '')) ||
      /(?:^|\s)[/+][sp](?=\s|$)/i.test(String(q || ''));
  }
  function fold(s) {
    return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/(?<=[a-z])['’]s\b/g, '').replace(/['’]/g, '');
  }
  const words = s => fold(s).match(/[a-z0-9]+/g) || [];

  /* ------------------------------------------------------------ parsing */
  function lex(q) {
    const out = [];
    const s = String(q || '').replace(/[“”]/g, '"');
    if ((s.match(/"/g) || []).length % 2) throw Error('Close the quotation marks around the phrase.');
    const rx = /"([^"]*)"|\(|\)|(?:BUT|AND|&)\s+NOT\b|[^\s()"]+/g;
    for (const m of s.matchAll(rx)) {
      const t = m[0];
      if (m[1] != null) { const w = words(m[1]); if (w.length) out.push({ k: 'term', w, phrase: true, raw: t }); continue; }
      if (t === '(' || t === ')') { out.push({ k: t }); continue; }
      if (/^(?:BUT|AND|&)\s+NOT$/.test(t) || t === 'NOT' || t === '%') { out.push({ k: 'op', op: 'not' }); continue; }
      if (t === 'AND' || t === '&') { out.push({ k: 'op', op: 'and' }); continue; }
      if (t === 'OR') { out.push({ k: 'op', op: 'or' }); continue; }
      if (OP_RX.test(t)) {
        const ord = t[0] === '+', v = t.toLowerCase().replace(/^near\//, '/').slice(1);
        out.push({ k: 'op', op: v === 's' ? 's' : v === 'p' ? 'p' : 'n', n: /^\d+$/.test(v) ? Math.max(1, +v) : 0, ord });
        continue;
      }
      // a word, perhaps with ! or *
      const root = /!$/.test(t), body = t.replace(/!+$/, '');
      if (/[*]/.test(body)) {
        if ((body.match(/\*/g) || []).length > 3) throw Error('Use at most three * in one word.');
        const pat = fold(body).replace(/[^a-z0-9*]/g, '');
        if (pat.replace(/\*/g, '').length < 2) throw Error('Put at least two letters with a *.');
        out.push({ k: 'term', w: [pat], wild: true, root, raw: t });
        continue;
      }
      const w = words(body);
      if (!w.length) continue;
      if (root && w.length === 1 && w[0].length < 3) throw Error('Put at least three letters before a !.');
      out.push({ k: 'term', w, phrase: w.length > 1, root, raw: t });
    }
    return out;
  }
  // precedence: higher binds tighter
  const PREC = { not: 1, and: 2, p: 3, s: 4, n: 5, or: 6 };
  function parse(q) {
    const toks = lex(q);
    if (!toks.length) throw Error('Enter a word or a phrase.');
    let i = 0;
    const peek = () => toks[i];
    function primary() {
      const t = toks[i];
      if (!t) throw Error('The search ends with a connector. Add a word after it.');
      if (t.k === '(') {
        i++;
        const e = expr(0);
        if (!toks[i] || toks[i].k !== ')') throw Error('Close the parenthesis.');
        i++;
        return e;
      }
      if (t.k === 'term') { i++; return { t: 'term', w: t.w, wild: !!t.wild, root: !!t.root, raw: t.raw }; }
      if (t.k === ')') throw Error('There is a closing parenthesis without an opening one.');
      throw Error('A connector needs a word on each side.');
    }
    function expr(min) {
      let left = primary();
      for (;;) {
        let t = peek(), op;
        if (!t || t.k === ')') break;
        if (t.k === 'op') op = t;
        else op = { k: 'op', op: 'and', implicit: true };   // two terms side by side: AND
        const p = PREC[op.op];
        if (p < min) break;
        if (!op.implicit) i++;
        const right = expr(p + 1);
        left = { t: op.op, n: op.n, ord: !!op.ord, a: left, b: right };
      }
      return left;
    }
    const ast = expr(0);
    if (i < toks.length) throw Error('There is a closing parenthesis without an opening one.');
    return ast;
  }

  /* ------------------------------------------------------------ the words a ranked search needs */
  // Terms outside any NOT; for words with ! or *, their fixed letters only when no other word is there.
  function retrieval(ast) {
    const plain = [], loose = [];
    (function walk(n, neg) {
      if (!n) return;
      if (n.t === 'term') { if (!neg) (n.wild || n.root ? loose : plain).push(n); return; }
      walk(n.a, neg); walk(n.b, neg || n.t === 'not');
    })(ast, false);
    const out = plain.map(n => n.w.length > 1 ? '"' + n.w.join(' ') + '"' : n.w[0]);
    if (!out.length) for (const n of loose) { const s = n.w[0].split('*')[0]; if (s.length >= 3) out.push(s); }
    return [...new Set(out)].join(' ');
  }
  function explain(ast) {
    const NAME = { and: 'and', or: 'or', not: 'but not', s: 'in the same sentence as', p: 'in the same paragraph as' };
    const show = n => n.t === 'term' ? (n.w.length > 1 ? '“' + n.w.join(' ') + '”' : n.raw || n.w[0]) :
      '(' + show(n.a) + ' ' + (n.t === 'n' ? `within ${n.n} word${n.n === 1 ? '' : 's'} of` : NAME[n.t]) + (n.ord ? ' (in that order)' : '') + ' ' + show(n.b) + ')';
    return show(ast).replace(/^\((.*)\)$/, '$1');
  }

  /* ------------------------------------------------------------ the text, in paragraphs, sentences and words */
  const ABBR = new Set(['v', 'vs', 'u', 's', 'inc', 'co', 'corp', 'mr', 'mrs', 'ms', 'dr', 'jr', 'sr', 'j', 'jj', 'c', 'no', 'nos', 'id', 'e', 'g', 'i', 'cf', 'art', 'amend', 'cl', 'stat', 'ct', 'ed', 'cir', 'f', 'supp', 'app', 'n', 'p', 'pp', 'ann', 'ch', 'sec', 'st', 'ltd', 'gen', 'rev', 'com', 'dept', 'govt', 'l', 'a', 'b', 'd', 'h', 'r', 'k', 'w', 'm', 'ibid', 'op', 'cert', 'reg', 'fed', 'cong', 'sess', 'rep']);
  function paragraph(text) {
    // tokens with sentence numbers
    const out = [];
    let sent = 0, prev = '';
    for (const m of String(text).matchAll(/[A-Za-z0-9À-ɏ'’]+|[.!?]+/g)) {
      const t = m[0];
      if (/^[.!?]+$/.test(t)) {
        const after = text.slice(m.index + t.length, m.index + t.length + 4);
        const abbr = t === '.' && (ABBR.has(prev) || /^\d+$/.test(prev) && /^\s*\d/.test(after));
        if (!abbr && /^["”’)\]]*(?:\s|$)/.test(after)) sent++;
        continue;
      }
      const w = fold(t).replace(/[^a-z0-9]/g, '');
      prev = w;
      if (w) out.push([w, sent, m.index, m.index + t.length]);
    }
    return out;
  }
  // Paragraphs of an opinion (OPINIONS[id]) that pass the filters (opinion type, author), footnotes as their own paragraphs.
  function doc(d, filters) {
    filters = filters || {};
    const by = words(filters.author);
    const paras = [];
    for (const o of d.ops || []) {
      if (filters.optype && filters.optype !== o.k) continue;
      if (by.length) { const name = words((o.a || '').split(/,? with whom|,? joined by| (?:delivered|announced) |, dissenting|, concurring/i)[0]); if (by.some(w => !name.includes(w))) continue; }
      for (const p of o.p || []) if (p && p[0]) paras.push(paragraph(p[0]));
      for (const f of o.fn || []) for (const p of f[1] || []) if (p && p[0]) paras.push(paragraph(p[0]));
    }
    return paras;
  }

  /* ------------------------------------------------------------ matching */
  // A hit is [paragraph, sentence of its first word, first word, last word].
  function termHits(n, D) {
    const out = [];
    const test = n.wild ? (() => { const rx = new RegExp('^' + n.w[0].replace(/\*/g, '[a-z0-9]') + (n.root ? '[a-z0-9]*' : '') + '$'); return w => rx.test(w); })()
      : null;
    const last = n.w.length - 1;
    D.forEach((P, pi) => {
      for (let i = 0; i + last < P.length; i++) {
        let ok = true;
        for (let j = 0; j <= last && ok; j++) {
          const w = P[i + j][0], want = n.w[j];
          ok = test ? test(w) : (j === last && n.root ? w.startsWith(want) : w === want);
        }
        if (ok) out.push([pi, P[i][1], i, i + last, P[i + last][1]]);
      }
    });
    return out;
  }
  function join(a, b, near) {
    const out = [];
    const byP = new Map();
    for (const h of b) { if (!byP.has(h[0])) byP.set(h[0], []); byP.get(h[0]).push(h); }
    // One occurrence cannot supply both operands, including a wildcard
    // and a literal that resolve to the exact same span.
    for (const x of a) for (const y of byP.get(x[0]) || []) if ((x[2] !== y[2] || x[3] !== y[3]) && near(x, y)) out.push([x[0], Math.min(x[1], y[1]), Math.min(x[2], y[2]), Math.max(x[3], y[3]), Math.max(x[4], y[4])]);
    return out;
  }
  function hits(n, D) {
    switch (n.t) {
      case 'term': return termHits(n, D);
      case 'or': return hits(n.a, D).concat(hits(n.b, D));
      case 'and': { const a = hits(n.a, D); if (!a.length) return []; const b = hits(n.b, D); return b.length ? a.concat(b) : []; }
      case 'not': { const a = hits(n.a, D); if (!a.length) return []; return hits(n.b, D).length ? [] : a; }
      case 'p': return join(hits(n.a, D), hits(n.b, D), (x, y) => !n.ord || x[2] < y[2]);
      case 's': return join(hits(n.a, D), hits(n.b, D), (x, y) => (n.ord ? x[2] < y[2] : true) && x[4] >= y[1] && y[4] >= x[1]);
      case 'n': return join(hits(n.a, D), hits(n.b, D), (x, y) => n.ord ? y[2] > x[3] && y[2] - x[3] <= n.n : (y[2] > x[3] ? y[2] - x[3] : x[2] > y[3] ? x[2] - y[3] : 0) <= n.n);
    }
    return [];
  }
  // the expression's terms outside any NOT
  function positive(ast) {
    const out = [];
    (function walk(n, neg) { if (n.t === 'term') { if (!neg) out.push(n); return; } walk(n.a, neg); walk(n.b, neg || n.t === 'not'); })(ast, false);
    return out;
  }
  /* The paragraph (of texts) that shows the match best and the places to mark in it: {at, marks: [[start, end], ...]}, or null
     when the opinion doesn't match. */
  function locate(ast, texts) {
    const D = texts.map(paragraph), H = hits(ast, D);
    if (!H.length) return null;
    const T = positive(ast).map(n => termHits(n, D));
    const inside = (h, whole) => T.map(l => l.filter(x => x[0] === h[0] && (whole || x[2] >= h[2] && x[3] <= h[3]))).filter(l => l.length);
    let best = null;
    const seen = new Map();
    for (const h of H) {
      if (!seen.has(h[0])) seen.set(h[0], inside(h, true).length);
      const near = h[3] > h[2] && T.length > 1 ? inside(h).length : 0;
      const v = [near, seen.get(h[0]), -(h[3] - h[2])];
      if (!best || v[0] > best.v[0] || v[0] === best.v[0] && (v[1] > best.v[1] || v[1] === best.v[1] && v[2] > best.v[2])) best = { h, v };
    }
    const P = D[best.h[0]];
    let sets = inside(best.h);
    if (sets.length < 2) sets = inside(best.h, true);
    const marks = sets.flatMap(l => l.slice(0, 4)).map(x => [P[x[2]][2], P[x[3]][3]]).sort((a, b) => a[0] - b[0]);
    return { at: best.h[0], marks: marks.filter((m, i) => !i || m[0] >= marks[i - 1][1]).slice(0, 8) };
  }

  /* ------------------------------------------------------------ every opinion that can match */
  // the words of the index a term with ! or * stands for: rows are [word, opinions]
  function expand(n, rows) {
    const last = n.w[n.w.length - 1];
    const rx = new RegExp('^' + last.replace(/\*/g, '[a-z0-9]') + (n.root ? '[a-z0-9]*' : '') + '$');
    return rows.filter(r => rx.test(r[0]));
  }
  /* plan(ast, words): words(term) -> [{docs: Set, whole: bool} or null (a word the index leaves out)] for each word of the term.
     Returns {docs: Set or null, exact}: docs holds every opinion that can match (null: no complete list limits it);
     exact means that being in docs is itself a match, so no text has to be read to count. */
  function plan(ast, words) {
    const and = (a, b) => { if (!a) return b; if (!b) return a; const [s, l] = a.size < b.size ? [a, b] : [b, a], o = new Set(); for (const d of s) if (l.has(d)) o.add(d); return o; };
    return (function walk(n) {
      if (n.t === 'term') {
        const L = words(n);
        let docs = null;
        for (const x of L) if (x && x.whole) docs = and(docs, x.docs);
        return { docs, exact: L.length === 1 && !!L[0] && L[0].whole };
      }
      const a = walk(n.a), b = walk(n.b);
      if (n.t === 'or') {
        if (!a.docs || !b.docs) return { docs: null, exact: false };
        return { docs: new Set([...a.docs, ...b.docs]), exact: a.exact && b.exact };
      }
      if (n.t === 'not') {
        if (a.docs && b.exact) return { docs: new Set([...a.docs].filter(d => !b.docs.has(d))), exact: a.exact };
        return { docs: a.docs, exact: false };
      }
      const docs = and(a.docs, b.docs);
      return { docs, exact: n.t === 'and' && a.exact && b.exact };
    })(ast);
  }

  // a search that is plainly written with connectors, not a name such as "Smith & Wesson" or a year in parentheses
  const strong = q => /(?:^|\s)(?:AND|OR|NOT|BUT NOT|%)(?=\s|$)|(?:^|\s)[/+](?:s|p|\d{1,3})(?=\s|$)|\w{3,}!(?=\s|\)|$)|\w\*\w/i.test(String(q || '').replace(/\b(and|or|not|but not)\b/g, ''));

  function match(ast, d, filters) { return hits(ast, doc(d, filters)).length > 0; }

  window.LexBool = { detect, strong, parse, positive, locate, expand, plan, retrieval, explain, match, _test: { lex, paragraph, doc, hits } };
})();
