/* Everyday words to the law (window.LexPlain): "can the president fire agency heads", "gay marriage", "cops searching my car".
   match(q) gives the topic a search means, from data/plain-topics.js (scripts/build_plain_topics.py, hand-kept table in
   data/plain_topics.txt), or null. The search page shows it as a "Start here" card (card()); the research assistant adds
   the topic's legal words and lifts its leading cases (app-assistant.js). The matching rule is the builder's match():
   every group of a pattern present, on different words, covering at least a third of the search (half for a pattern of one word). */
(function () {
  'use strict';
  const STOP = new Set(('a an and any are am as at be been being but by can could cant did do does dont for from had has have he her his how i if in into is ' +
    'it its may me might my not of on or our she should so than that the their them there they this to up us was we were what when where which ' +
    'who why will with would you your about after again allowed allow law legal legally illegal constitutional constitutionality ' +
    'unconstitutional constitution supreme court case cases rule rules ruling amendment right rights').split(' '));
  const fold = s => String(s || '').toLowerCase().replace(/’/g, "'").replace(/'s/g, 's').replace(/'/g, '').normalize('NFKD').replace(/[^\x00-\x7f]/g, '');
  function tokens(q) {
    const out = [];
    (fold(q).match(/[a-z0-9]+(?:-[a-z0-9]+)*/g) || []).forEach((m, i) => {
      const parts = m.split('-');
      parts.forEach((p, k) => out.push([p, i + k / 10]));
      if (parts.length > 1) out.push([parts.join(''), i]);
    });
    return out;
  }
  const fits = (w, a) => a.endsWith('*') ? w.startsWith(a.slice(0, -1)) : w === a;
  function find(topics, q) {
    const tk = tokens(q);
    if (!tk.length || new Set(tk.map(x => Math.floor(x[1]))).size > 22 || /\sv\.?\s|\d\s+u\.?\s?s\.?\s/i.test(q)) return null;
    const content = new Set(tk.filter(x => !STOP.has(x[0])).map(x => Math.floor(x[1])));
    let best = null;
    for (const t of topics) for (const P of t.p) {
      const sure = P[0] === '!', pat = sure ? P.slice(1) : P;      // distinctive words decide however long the search is
      const used = new Set();
      let ok = true;
      for (const g of pat) {
        const alts = g.split('/'), hit = tk.find(([w, p]) => !used.has(p) && alts.some(a => fits(w, a)));
        if (!hit) { ok = false; break; }
        used.add(hit[1]);
      }
      if (!ok) continue;
      const places = new Set([...used].map(Math.floor)), cov = places.size / Math.max(1, new Set([...content, ...places]).size);
      if (!sure && cov < (pat.length > 1 ? 0.34 : 0.5)) continue;   // one word alone ("tariffs") must be at least half of the search
      const s = cov + 0.12 * pat.length + (t.x ? 0.1 : 0) + (sure ? 0.3 : 0);      // a narrow topic goes before a broad one
      if (!best || s > best.s + 1e-9) best = { s, cov, t };
    }
    return best;
  }
  const ready = () => window.PLAIN_TOPICS ? Promise.resolve(window.PLAIN_TOPICS) : window.LexCore.loadData('plain-topics', 'PLAIN_TOPICS');
  const match = q => ready().then(T => { const b = find(T, q); return b && b.t; }).catch(() => null);

  function card(t, iss) {
    const esc = window.LexCore.esc, d = t.d[0], k = t.k;   // k: the clause to quote, [id, place, words]
    const at = k ? `#/corner/constitution?c=${esc(k[0])}` : `#/doctrines/${esc(d[0])}`;
    const cases = t.c.map(c => `<li><a href="#/case/${esc(c[0])}">${esc(c[1])}</a> <small>${[c[2], c[3]].filter(Boolean).map(esc).join(' · ')}${c[4] ? ` · <span class="sx-over">overruled by <a href="#/case/${esc(c[4][2])}">${esc(c[4][0])}</a> (${c[4][1]})</span>` : ''}</small></li>`).join('');
    const more = t.d.slice(k ? 0 : 1).map(x => `<a class="chip" href="#/doctrines/${esc(x[0])}">Doctrine: ${esc(x[1])}</a>`)
      .concat(t.g ? [`<a class="chip" href="#/guide/${esc(t.g[0])}">Guide: ${esc(t.g[1])}</a>`] : [])
      .concat(iss ? [`<a class="chip" href="${esc(issueHref(iss))}">${esc(window.ISSUE_INDEX.s[iss.k])}: ${esc(iss.t)}</a>`] : [])
      .concat((t.r || []).slice(0, 1).map(r => `<a class="chip" href="#/rights?q=${esc(r[1])}">${esc(r[0])}</a>`));
    return `<section class="sx-best sx-start" aria-label="Suggested subject"><div class="sx-bt"><div class="sx-bk">You may be looking for</div>
      <h2><a href="${at}">${esc(t.t)}</a></h2>
      ${k ? `<blockquote class="sx-lawq">${esc(k[2])}</blockquote><p class="sx-bm">U.S. Constitution, ${esc(k[1])}</p>` : `<p class="sx-bm">${esc(d[2])}</p>`}
      <h3 class="sx-lead">Leading cases</h3><ul class="sx-leadl">${cases}</ul>
      <div class="sx-rel"><a class="btn btn-primary btn-sm" href="${at}">${k ? 'Read about the clause' : 'Open ' + esc(d[1])}</a>${more.join('')}</div></div></section>`;
  }
  /* An issue under a statute with notes of decisions by issue ("class arbitration", "hostile work environment"), from
     data/issue-index.js (scripts/build_issue_index.py): the same matching rule. */
  const issues = () => window.LexCore.loadData('issue-index', 'ISSUE_INDEX');
  const issue = q => issues().then(X => { const b = find(X.t, q); return b && b.t; }).catch(() => null);
  const secName = k => k.startsWith('28a/Civil-') ? 'Fed. R. Civ. P. ' + k.slice(10) : k.replace('/', ' U.S.C. § ');
  const issueHref = t => `#/code/${t.k}?tab=notes-of-decisions&iss=${t.i}`;
  function issueCard(t) {
    const esc = window.LexCore.esc;
    return `<section class="sx-best sx-start" aria-label="Statute and issue"><div class="sx-bt"><div class="sx-bk">${esc(window.ISSUE_INDEX.s[t.k])}, ${esc(secName(t.k))}</div>
      <h2><a href="${esc(issueHref(t))}">${esc(t.t)}</a></h2>
      <h3 class="sx-lead">Supreme Court decisions on this issue</h3>
      <ul class="sx-leadl">${t.c.map(c => `<li><a href="#/case/${esc(c[0])}">${esc(c[1])}</a> <small>${[c[2], c[3]].filter(Boolean).map(esc).join(' · ')}</small></li>`).join('')}</ul>
      <div class="sx-rel"><a class="btn btn-primary btn-sm" href="${esc(issueHref(t))}">${t.n > t.c.length ? `All ${t.n} decisions, quoted` : 'Read the notes'}</a><a class="chip" href="#/code/${esc(t.k)}">Text of ${esc(secName(t.k))}</a></div></div></section>`;
  }
  /* for the research assistant: the issue a question means, with the Court's sentences on it from the notes of decisions */
  const issueBox = q => issue(q).then(t => t && window.LexCore.loadScriptOnce(`data/usc-issues/${t.k.replace('/', '_')}.js`).then(() => {
    const esc = window.LexCore.esc, D = (window.USC_ISS || {})[t.k], rows = D && D.t[t.i] ? D.t[t.i][1].filter(r => r[4]).slice(0, 3) : [];
    if (!rows.length) return '';
    return `<section class="fap-box" aria-label="Notes of decisions"><h2>${esc(window.ISSUE_INDEX.s[t.k])}: ${esc(t.t)}</h2>
      <ul class="usc-ilist">${rows.map(r => `<li><a href="#/case/${esc(r[0])}"><b>${esc(r[1])}</b></a> <span class="m">${[r[3], r[2]].filter(Boolean).map(esc).join(' · ')}</span>
        <blockquote class="usc-snip">${esc(r[4])}${r[5] ? ` <a class="usc-pg" href="#/case/${esc(r[0])}?tab=opinion&pg=${esc(r[5])}">${r[6] ? `${esc(r[6])} at` : 'page'} ${esc(r[5])}</a>` : ''}</blockquote></li>`).join('')}</ul>
      <p><a class="link-arrow" href="${esc(issueHref(t))}">${t.n > 3 ? `All ${t.n} decisions on this issue` : 'Notes of decisions'} under ${esc(secName(t.k))}</a></p></section>`;
  })).then(h => h || '').catch(() => '');
  /* the federal law an everyday question asks about ("what law lets me see government records"), with the Code's own words:
     data/plain-laws.js (scripts/build_plain_laws.py) */
  const laws = () => window.LexCore.loadData('plain-laws', 'PLAIN_LAWS');
  const law = q => laws().then(X => { const b = find(X.t, q); return b && b.t; }).catch(() => null);
  // a question that asks for the law itself, or how a private person is protected, is answered by the statute first
  const asksLaw = q => /\b(?:what|which|is there an?|name of the)\b.{0,30}\b(?:law|laws|act|statute|statutes)\b|\bfederal (?:law|crime|statute)s?\b|\bact\b/i.test(q);
  function lawCard(t) {
    const esc = window.LexCore.esc, [key, cite, head] = t.k[0], at = t.a ? '/' + t.a : '', sub = t.a ? '(' + t.a.split('/').join(')(') + ')' : '';
    return `<section class="sx-best sx-start sx-law" aria-label="Federal law"><div class="sx-bt"><div class="sx-bk">Federal law</div>
      <h2><a href="#/code/${esc(key + at)}">${esc(t.t)}</a></h2>
      <blockquote class="sx-lawq">${esc(t.q)}</blockquote><p class="sx-bm">${esc(cite + sub)} · ${esc(head)}</p>
      <div class="sx-rel"><a class="btn btn-primary btn-sm" href="#/code/${esc(key)}">Read the section</a>${t.k.slice(1).map(k => `<a class="chip" href="#/code/${esc(k[0])}" title="${esc(k[2])}">${esc(k[1])}</a>`).join('')}</div></div></section>`;
  }
  window.LexPlain = { law, asksLaw, lawCard, issueBox, match, card, ready, issues, issue, issueCard, issueHref, secName, _find: find, _tokens: tokens };
})();
