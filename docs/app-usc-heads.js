/* U.S. Code sections a search names by heading or by everyday name: "threatening the president" (18 U.S.C. § 871, "Threats
   against President"), "mail fraud" (§ 1341, "Frauds and swindles"). data/usc-heads.js holds the sections courts cite most
   (scripts/build_usc_heads.py); LexText.code (app-search-text.js) puts a section found here before the word search's results.
   window.LexUscHeads: find(q) -> Promise([{ loc, head, name, score }]), best first. */
(function () {
  'use strict';
  const C = window.LexCore, T = window.LexText;
  let X = null;
  const stems = s => [...new Set(T.tokenize(s).map(T.points.stem))];
  function build(H) {
    const df = new Map(), rows = [];
    for (const [loc, head, n, names] of H.s) {
      const ps = [[head, ''], ...(names || []).map(x => [x, x])].map(([s, name]) => ({ w: stems(s), name })).filter(p => p.w.length);
      for (const w of new Set(ps.flatMap(p => p.w))) df.set(w, (df.get(w) || 0) + 1);
      rows.push({ loc, head, n, ps });
    }
    const idf = w => Math.log(1 + rows.length / (1 + (df.get(w) || 0))), sum = ws => ws.reduce((t, w) => t + idf(w), 0);
    for (const r of rows) for (const p of r.ps) p.sum = sum(p.w);
    X = { rows, idf, sum };
  }
  const ready = () => X ? Promise.resolve() : C.loadData('usc-heads', 'USC_HEADS').then(H => { if (!X) build(H); });
  function rank(q) {
    const Q = stems(q), all = X.sum(Q), out = [];
    if (!Q.length) return out;
    for (const r of X.rows) {
      let best = 0, name = '';
      // the share of the search the section's names cover between them, and the share of one name that the search says
      const asked = X.sum(Q.filter(w => r.ps.some(p => p.w.includes(w)))) / all;
      if (asked) for (const p of r.ps) {
        const score = Math.pow(asked, 1.5) * (0.4 + 0.6 * X.sum(p.w.filter(w => Q.includes(w))) / p.sum);
        if (score > best) { best = score; name = p.name; }
      }
      if (best > 0.3) out.push({ loc: r.loc, head: r.head, name, score: best * (1 + 0.04 * Math.log10(1 + r.n)) });
    }
    return out.sort((a, b) => b.score - a.score);
  }
  window.LexUscHeads = { find: q => ready().then(() => rank(q)) };
})();
